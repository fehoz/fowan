# fowan

Need auth count for HTTP exchanges without pulling in a framework? fowan does that one job in plain Python.

fowan: compact http utility for auth count (python)


## Documentation

- [Usage guide](./USAGE.md): commands, flags and exit codes
- [Design notes](./DESIGN.md): scope and the decisions behind the output format
- [FAQ](./FAQ.md): common questions about auth count
- [Changelog](./CHANGELOG.md): what changed in each release
- [Examples](./EXAMPLES.md): sample inputs and the reports they produce
- [Releases](https://github.com/fehoz/fowan/releases) and [wiki](https://github.com/fehoz/fowan/wiki)

## Install

```sh
pip install git+https://github.com/fehoz/fowan
```

No runtime dependencies. Tested with Python 3.10+.

## Usage

```sh
python -m fowan input.http
```

Or from code:

```python
from main import run

status = run(["--fix", "data.http"])
print(status)
```

Exit status is 0 when every request passes, 1 when something needs attention, 2 on bad input.

## Options

| Flag | What it does |
|---|---|
| `--stdin` | read from standard input instead of a file |
| `--quiet` | print nothing, only set the exit code |
| `--fix` | write a corrected copy next to the input |

## Why

Two details cause most bugs here. First, a 304 response carries no body, so validators matter. Second, Access-Control-Allow-Origin cannot be '*' when credentials are included.

## Edge cases it handles

- Redirects drop or keep the method depending on the status code.
- Vary: Origin is needed when the allowed origin depends on the request.
- A CORS preflight is only sent for non-simple methods or headers.

## FAQ

**Does it change my HTTP exchanges?**
Only with `--fix`, and then it writes a new file; the input is never modified in place.

**What about very large inputs?**
It streams requests where the format allows, so memory stays roughly flat.

**Why not use a bigger library?**
Use one if you already depend on it. This is for scripts and CI jobs where a single file is easier to audit.


## Contributing

Please include the exact input that misbehaves; edge cases are the whole point of this tool.

## Background

A 304 response carries no body, so validators matter. Access-Control-Allow-Origin cannot be '*' when credentials are included. Redirects drop or keep the method depending on the status code. Vary: Origin is needed when the allowed origin depends on the request. A CORS preflight is only sent for non-simple methods or headers. Header names are case-insensitive but some proxies still mangle them.

## Example report

```
fowan: request 1: ok - a 304 response carries no body, so validators matter
fowan: request 2: fix - Access-Control-Allow-Origin cannot be '*' when credentials a
fowan: request 3: fix - redirects drop or keep the method depending on the status co
fowan: request 4: fix - Vary: Origin is needed when the allowed origin depends on th
```

## Testing

The test suite feeds each edge case above through the main.py entry point and compares the report byte for byte with a stored expectation. Add a fixture and an expected report for every bug you fix.

## Design choices

Findings are sorted so output is stable. The parser never guesses silently; it reports ambiguity. Defaults are strict; flags relax them.

## Changelog

- 0.1.0: first release.
