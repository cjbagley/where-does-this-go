# where-does-this-go

Find out where that marketing URL actually goes!

## What is it?

I sometimes get emails with links to follow, but if you hover over them, you get
something like:

https://clickymail.drop.io/25s23523w1235qt/as325q2wtgasgasgwat

I'm never sure about clicking those... it's *probably* okay, but who knows?

This little CLI tool will follow the header redirects to find out where the link
actually goes, and print out each step in the redirect chain along with the final URL.

## Setup And Usage

### Prerequisites
UV is required to run this tool. Please see the [UV Github](https://github.com/astral-sh/uv)

### Clone the repository

```bash
git clone https://github.com/cjbagley/where-does-this-go.git
cd where-does-this-go
```

### Initialise UV

```bash
uv sync
```

### Run it!

```bash
uv run wdtg [url]
```

Example:

```bash
$ uv run wdtg bbc.co.uk
Redirect chain:
  1. https://bbc.co.uk (301)

Final URL: https://www.bbc.co.uk/
```

If no scheme is given, `https://` is assumed.

Only response headers are read: the redirects are followed one hop at a time and
no page content is downloaded along the way.

### Run the tests

```bash
uv run python -m unittest discover -s tests
```
