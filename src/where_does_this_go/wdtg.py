import argparse
import sys
import urllib.parse
from dataclasses import dataclass

import requests

# A realistic browser User-Agent: some redirectors refuse obvious bots.
USER_AGENT = (
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
    '(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36'
)
TIMEOUT_SECONDS = 10
MAX_REDIRECTS = 20
REDIRECT_CODES = {301, 302, 303, 307, 308}


@dataclass
class Hop:
    url: str
    # None when the link redirects to a non-web address (e.g. mailto:),
    # which is recorded but never visited.
    status_code: int | None


@dataclass
class TraceResult:
    # Every URL visited, in order. The last entry is the final destination.
    hops: list[Hop]

    @property
    def final_url(self) -> str:
        return self.hops[-1].url

    @property
    def status_code(self) -> int | None:
        return self.hops[-1].status_code


def _follow(method, url) -> TraceResult:
    """
    Follow redirects one hop at a time, reading only the response headers.

    Redirects are followed manually rather than by requests itself, because
    requests reads the body of every redirect response it follows. Here each
    response is opened with stream=True and closed without its body ever
    being read, so no page content is downloaded at any step.
    """
    hops = []
    # A session keeps cookies between hops, as some redirectors rely on them.
    with requests.Session() as session:
        session.headers['User-Agent'] = USER_AGENT
        for _ in range(MAX_REDIRECTS + 1):
            with session.request(
                method,
                url,
                allow_redirects=False,
                stream=True,
                timeout=TIMEOUT_SECONDS,
            ) as response:
                status_code = response.status_code
                location = response.headers.get('Location')

            hops.append(Hop(url=url, status_code=status_code))
            if status_code not in REDIRECT_CODES or not location:
                return TraceResult(hops=hops)

            # Location may be relative to the current URL
            url = urllib.parse.urljoin(url, location)
            if not is_valid_url(url):
                hops.append(Hop(url=url, status_code=None))
                return TraceResult(hops=hops)

    raise requests.exceptions.TooManyRedirects(
        f'Gave up after {MAX_REDIRECTS} redirects'
    )


def trace_url(url) -> TraceResult:
    """
    Follow the redirects for a URL and return every hop.

    HEAD is tried first as it's lightest, but some redirectors reject it or
    only redirect real page requests, so fall back to GET if HEAD gets an
    error response. Raises requests.RequestException on network failures.
    """
    result = _follow('HEAD', url)
    if result.status_code is not None and result.status_code >= 400:
        result = _follow('GET', url)
    return result


def sanitise_url(url) -> str:
    """
    Tidy up a URL pasted from an email: trim whitespace, drop anything after
    the first space, and remove wrapping <> or quotes.
    """
    parts = url.strip().split()
    if not parts:
        return ''
    return parts[0].strip('<>"\'')


def add_default_scheme(url) -> str:
    if '://' not in url:
        return f'https://{url}'
    return url


def is_valid_url(url) -> bool:
    try:
        parsed = urllib.parse.urlparse(url)
        return parsed.scheme in ('http', 'https') and bool(parsed.netloc)
    except ValueError:
        return False


def format_result(result: TraceResult) -> str:
    lines = []
    if len(result.hops) > 1:
        lines.append('Redirect chain:')
        for i, hop in enumerate(result.hops[:-1], start=1):
            lines.append(f'  {i}. {hop.url} ({hop.status_code})')
        lines.append('')
    lines.append(f'Final URL: {result.final_url}')
    return '\n'.join(lines)


def __get_args():
    parser = argparse.ArgumentParser(
        prog='wdtg',
        description='Find out where a given url redirects to',
    )

    parser.add_argument(
        'url',
        help='The URL to follow (https:// is assumed if no scheme is given)',
    )
    return parser.parse_args()


def main() -> int:
    args = __get_args()
    url = add_default_scheme(sanitise_url(args.url))
    if not is_valid_url(url):
        print(f'Invalid URL: {args.url}', file=sys.stderr)
        return 1

    try:
        result = trace_url(url)
    except requests.exceptions.RequestException as e:
        print(f'Error: could not resolve URL ({e})', file=sys.stderr)
        return 1

    print(format_result(result), flush=True)
    if result.status_code is None:
        print(
            'Note: the link ends at a non-web address, which was not visited.',
            file=sys.stderr,
        )
    elif result.status_code >= 400:
        print(
            f'Note: the final page returned HTTP {result.status_code}, '
            'but the URL above is where the link leads.',
            file=sys.stderr,
        )
    return 0


if __name__ == '__main__':
    sys.exit(main())
