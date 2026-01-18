# where-does-this-go

Find out where that marketing URL actually goes!

## What is it?

I sometimes get emails with links to follow, but if you hover over them, you get
something like:

https://clickymail.drop.io/25s23523w1235qt/as325q2wtgasgasgwat

I'm never sure about clicking those... it's *probably* okay, but who knows?

This little CLI tool will follow the header redirects to find out where the link
actually goes, and print out the final URL.

## Setup And Usage

### Clone the repository

### Prerequisites
UV is required to run this tool. Please see the [UV Github](https://github.com/astral-sh/uv) 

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
uv run wdtg https://github.com
```

[!NOTE]
The given URL needs to be the full path, including http:// or https://.