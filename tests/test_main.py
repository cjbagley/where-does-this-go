import unittest
from unittest import mock

import requests

from where_does_this_go.wdtg import (
    MAX_REDIRECTS,
    Hop,
    TraceResult,
    add_default_scheme,
    format_result,
    is_valid_url,
    sanitise_url,
    trace_url,
)


def fake_response(status_code=200, location=None):
    response = mock.MagicMock()
    response.status_code = status_code
    response.headers = {'Location': location} if location else {}
    response.__enter__.return_value = response
    return response


class TestTraceUrl(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch('where_does_this_go.wdtg.requests.Session')
        session_class = patcher.start()
        self.addCleanup(patcher.stop)
        self.session = session_class.return_value.__enter__.return_value
        self.session.headers = {}

    def calls(self):
        return [(c.args[0], c.args[1]) for c in self.session.request.call_args_list]

    def test_records_every_hop(self):
        self.session.request.side_effect = [
            fake_response(302, 'https://short.example/y'),
            fake_response(301, '/page'),  # relative Location
            fake_response(200),
        ]
        result = trace_url('https://tracker.example/x')
        self.assertEqual(result.hops, [
            Hop('https://tracker.example/x', 302),
            Hop('https://short.example/y', 301),
            Hop('https://short.example/page', 200),
        ])
        self.assertEqual({method for method, _ in self.calls()}, {'HEAD'})

    def test_never_reads_bodies_or_lets_requests_redirect(self):
        self.session.request.side_effect = [
            fake_response(302, 'https://final.example/'),
            fake_response(200),
        ]
        trace_url('https://tracker.example/x')
        for c in self.session.request.call_args_list:
            self.assertIs(c.kwargs['stream'], True)
            self.assertIs(c.kwargs['allow_redirects'], False)

    def test_falls_back_to_get_when_head_rejected(self):
        self.session.request.side_effect = [
            fake_response(405),
            fake_response(302, 'https://final.example/'),
            fake_response(200),
        ]
        result = trace_url('https://tracker.example/x')
        self.assertEqual(result.final_url, 'https://final.example/')
        self.assertEqual(result.status_code, 200)
        self.assertEqual([m for m, _ in self.calls()], ['HEAD', 'GET', 'GET'])

    def test_error_status_still_returns_final_url(self):
        # 403 on both HEAD and the GET retry
        self.session.request.side_effect = [
            fake_response(302, 'https://final.example/'),
            fake_response(403),
            fake_response(302, 'https://final.example/'),
            fake_response(403),
        ]
        result = trace_url('https://tracker.example/x')
        self.assertEqual(result.final_url, 'https://final.example/')
        self.assertEqual(result.status_code, 403)

    def test_non_web_redirect_is_recorded_but_not_visited(self):
        self.session.request.side_effect = [
            fake_response(302, 'mailto:someone@example.com'),
        ]
        result = trace_url('https://tracker.example/x')
        self.assertEqual(result.final_url, 'mailto:someone@example.com')
        self.assertIsNone(result.status_code)
        self.assertEqual(self.session.request.call_count, 1)

    def test_redirect_loop_gives_up(self):
        self.session.request.return_value = fake_response(302, 'https://loop.example/')
        with self.assertRaises(requests.exceptions.TooManyRedirects):
            trace_url('https://loop.example/')
        self.assertEqual(self.session.request.call_count, MAX_REDIRECTS + 1)

    def test_network_errors_raise(self):
        self.session.request.side_effect = requests.exceptions.ConnectionError('nope')
        with self.assertRaises(requests.exceptions.RequestException):
            trace_url('https://unreachable.example')


class TestLive(unittest.TestCase):
    def test_live_redirect(self):
        # Hits the network: bbc.co.uk redirects to www.bbc.co.uk
        result = trace_url('https://bbc.co.uk')
        self.assertTrue(result.final_url.startswith('https://www.bbc.co.uk'))
        self.assertGreater(len(result.hops), 1)


class TestHelpers(unittest.TestCase):
    def test_sanitise_url(self):
        self.assertEqual(sanitise_url('https://bbc.co.uk'), 'https://bbc.co.uk')
        self.assertEqual(sanitise_url('  https://bbc.co.uk?test=2&3 and more text'),
                         'https://bbc.co.uk?test=2&3')
        self.assertEqual(sanitise_url('<https://bbc.co.uk>'), 'https://bbc.co.uk')
        # Legal URL characters must survive
        self.assertEqual(sanitise_url("https://site.example/#!/it's;here*"),
                         "https://site.example/#!/it's;here*")
        self.assertEqual(sanitise_url('   '), '')

    def test_add_default_scheme(self):
        self.assertEqual(add_default_scheme('bbc.co.uk'), 'https://bbc.co.uk')
        self.assertEqual(add_default_scheme('http://bbc.co.uk'), 'http://bbc.co.uk')

    def test_is_valid_url(self):
        self.assertTrue(is_valid_url('https://bbc.co.uk'))
        self.assertTrue(is_valid_url('http://bbc.co.uk'))
        self.assertFalse(is_valid_url('bbc.co.uk'))
        self.assertFalse(is_valid_url('ftp://bbc.co.uk'))
        self.assertFalse(is_valid_url('https://'))

    def test_format_result(self):
        self.assertEqual(
            format_result(TraceResult(hops=[Hop('https://a.example', 200)])),
            'Final URL: https://a.example',
        )
        self.assertEqual(
            format_result(TraceResult(hops=[
                Hop('https://a.example', 301),
                Hop('https://b.example', 302),
                Hop('https://c.example', 200),
            ])),
            'Redirect chain:\n'
            '  1. https://a.example (301)\n'
            '  2. https://b.example (302)\n'
            '\n'
            'Final URL: https://c.example',
        )


if __name__ == '__main__':
    unittest.main()
