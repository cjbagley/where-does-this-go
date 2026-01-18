#!/usr/bin/env python
import sys
import requests
import argparse
import urllib.parse


def get_url_end_location(url=''):
    try:
        # Using a timeout and a common User-Agent to avoid being blocked
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.head(url=url, allow_redirects=True, timeout=10, headers=headers)
        response.raise_for_status()
        return response.url.strip('/')
    except requests.exceptions.RequestException as e:
        return f"Error: Could not resolve URL ({e})"


def sanitise_url(url) -> str:
    trim_after = [';', '`', '*', '!', '\'']
    trimmed_url = url.strip()

    for char in trim_after:
        if char in trimmed_url:
            trimmed_url = trimmed_url.split(char)[0]

    parsed = urllib.parse.quote(trimmed_url.strip(), safe='/:?\\&')
    return urllib.parse.unquote(parsed)


def is_valid_url(url) -> bool:
    try:
        parsed = urllib.parse.urlparse(url)
        return all([parsed.scheme, parsed.netloc])
    except Exception:
        return False


def __get_args():
    parser = argparse.ArgumentParser(
        prog="Where Does This Go?",
        description="Find out where a given url redirects to",
    )

    parser.add_argument(
        'url',
        help='The URL to follow',
    )
    return parser.parse_args()


def main() -> int:
    args = __get_args()
    url = sanitise_url(args.url)
    if not is_valid_url(url):
        print("Invalid URL. Note: include scheme, e.g. https://bbc.co.uk")
        return 1
    result = get_url_end_location(url)
    print(result)
    return 0


if __name__ == '__main__':
    sys.exit(main())
