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

No runtime dependencies, only the standard library. Tested with Python 3.10+. The tool is the single file `src/main.py`, so you can also run it from a checkout:

```sh
python3 src/main.py exchanges.http
```

## Input format

A plain text file of HTTP exchanges. Blocks are separated by a line that is exactly `---` or that starts with `###`. Inside a block:

- Leading lines starting with `#` are comments.
- The first real line is either a status line (`HTTP/1.1 304 Not Modified`) or a request line (`OPTIONS /api HTTP/1.1`).
- Header lines follow, up to the first blank line. Header names are matched case-insensitively.
- Anything after the blank line is the body.

Empty blocks are skipped. Here is a sample `exchanges.http`:

```
# cached asset
HTTP/1.1 200 OK
ETag: "v1"
---
HTTP/1.1 304 Not Modified
ETag: "v1"

<html>oops</html>
---
HTTP/1.1 200 OK
Access-Control-Allow-Origin: *
Access-Control-Allow-Credentials: true
---
HTTP/1.1 302 Found
Location: /login
---
HTTP/1.1 200 OK
Access-Control-Allow-Origin: https://app.example
---
OPTIONS /api HTTP/1.1
Host: api.example
```

## Usage

```sh
python3 src/main.py exchanges.http
```

```
fowan: request 1: ok - no problems found
fowan: request 2: fix - a 304 response carries no body, so validators matter
fowan: request 3: warn - Access-Control-Allow-Origin cannot be '*' when credentials are included
fowan: request 4: warn - 302 may turn POST into GET; 307 and 308 keep the method
fowan: request 5: fix - Vary: Origin is needed when the allowed origin depends on the request
fowan: request 6: warn - a CORS preflight is only sent for non-simple methods or headers
```

Blocks are numbered from 1 in file order. The run above exits with status 1.

### The checks

| Status | Rule |
|---|---|
| `fix` | a 304 response that has a body |
| `fix` | `Access-Control-Allow-Origin` names one origin but `Vary` does not include `Origin` |
| `warn` | a 304 with neither `ETag` nor `Last-Modified` |
| `warn` | `Access-Control-Allow-Origin: *` together with `Access-Control-Allow-Credentials: true` |
| `warn` | a 301 or 302 response, which clients may turn from POST into GET |
| `warn` | an `OPTIONS` request without `Access-Control-Request-Method`, so not a real preflight |
| `warn` | a first line that is neither a request line nor a status line |
| `ok` | everything else |

`fix` means the tool knows how to correct the block when you pass `--fix`. `warn` means a person has to decide: for example, fowan cannot know which origin should replace the wildcard. Only the first matching rule is reported for a block.

## Options

| Flag | What it does |
|---|---|
| `--stdin` | read from standard input instead of a file |
| `--quiet` | print nothing, only set the exit code |
| `--fix` | write a corrected copy next to the input |
| `--max N` | stop after N exchanges |

A lone `-` also selects standard input.

### Fixing

```sh
python3 src/main.py --fix exchanges.http
cat exchanges.http.fixed
```

The corrected copy is `exchanges.http.fixed`. It drops the body of the 304 and adds `Vary: Origin` to the block that lacked it. The result:

```
# cached asset
HTTP/1.1 200 OK
ETag: "v1"
---
HTTP/1.1 304 Not Modified
ETag: "v1"
---
HTTP/1.1 200 OK
Access-Control-Allow-Origin: *
Access-Control-Allow-Credentials: true
---
HTTP/1.1 302 Found
Location: /login
---
HTTP/1.1 200 OK
Access-Control-Allow-Origin: https://app.example
Vary: Origin
---
OPTIONS /api HTTP/1.1
Host: api.example
```

Blocks are rejoined with `---` lines, whatever separator they used before. The original file is never modified. With `--stdin` the corrected text goes to stdout, after any report lines.

### Limiting and silencing

`--max N` looks at the first N exchanges only, and the exit status reflects just those. This is handy when you are working through a long capture from the top:

```sh
python3 src/main.py --max 2 exchanges.http
```

```
fowan: request 1: ok - no problems found
fowan: request 2: fix - a 304 response carries no body, so validators matter
```

With `--max 1` the same file passes with status 0, because the first block is fine. `--quiet` prints nothing at all and leaves only the exit code, for example `python3 src/main.py --quiet --max 3 exchanges.http` exits 1. `--quiet` still writes the `.fixed` file when combined with `--fix`.

## Using it from code

```python
import sys
sys.path.insert(0, "src")
from main import run, check

status = run(["--fix", "exchanges.http"])
print(status)

state, note, fixed = check("HTTP/1.1 304 Not Modified\n\nbody")
print(state, note)
```

`run(argv)` takes the argument list without the program name and returns the exit status. It does not call `sys.exit`. `check(block)` returns a tuple of status, note and the corrected block.

## In CI and pipelines

Fail a build when a recorded response is suspect, without printing anything:

```sh
python3 src/main.py --quiet fixtures/responses.http || echo "responses need attention"
```

Check a single response from a pipe:

```sh
printf 'HTTP/1.1 304 Not Modified\n\nbody\n' | python3 src/main.py -
```

```
fowan: request 1: fix - a 304 response carries no body, so validators matter
```

## Exit status

| Code | Meaning |
|---|---|
| 0 | every exchange is `ok`, or the input has no blocks |
| 1 | at least one `fix` or `warn` was reported |
| 2 | bad input: no file, unreadable file, unknown flag, or a bad `--max` |

## Why

Two details cause most bugs here. First, a 304 response carries no body, so validators matter. Second, Access-Control-Allow-Origin cannot be '*' when credentials are included.

## Edge cases it handles

- Redirects drop or keep the method depending on the status code.
- Vary: Origin is needed when the allowed origin depends on the request.
- A CORS preflight is only sent for non-simple methods or headers.
- Windows line endings are accepted and the corrected copy uses plain newlines.
- Header names are matched without regard to case, so `etag:` and `ETag:` are the same.

## Troubleshooting

**`usage: fowan FILE`.** No input was named. Pass a path, `-` or `--stdin`.

**`cannot read`.** The file is missing, a directory, or not valid UTF-8.

**Everything is `warn - first line is neither...`.** The block does not start with a request or status line. Check that comment lines begin with `#` and that your separator is exactly `---`.

**A `301` is reported although the client uses GET.** The rule is deliberately cautious, since the file holds only the response. Ignore it when the method is known to be safe.

## FAQ

**Does it change my HTTP exchanges?**
Only with `--fix`, and then it writes a new file; the input is never modified in place.

**What about very large inputs?**
The file is read in one go, so memory grows with its size.

**Why not use a bigger library?**
Use one if you already depend on it. This is for scripts and CI jobs where a single file is easier to audit.

## Testing

Tests are doctests inside `src/main.py`:

```sh
python3 -m doctest src/main.py
```

No output means every example passed.

Run the doctests before sending a change, and add one for every new rule so its message is pinned down.

## Contributing

Please include the exact input that misbehaves; edge cases are the whole point of this tool.

## Design choices

Findings follow input order so output is stable. The parser never guesses silently; it reports ambiguity. Defaults are strict; flags relax them.

## Changelog

- 0.1.0: first release.
