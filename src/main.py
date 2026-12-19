"""fowan: auth count.

Reads HTTP exchanges (one block each, split by a line of ``---``) and reports
caching, CORS and redirect traps.

>>> check("HTTP/1.1 200 OK\\nETag: \\"a\\"")[0]
'ok'
>>> check("HTTP/1.1 304 Not Modified\\n\\nbody")[0]
'fix'
>>> check("HTTP/1.1 200 OK\\nAccess-Control-Allow-Origin: *\\nAccess-Control-Allow-Credentials: true")[0]
'warn'
>>> run([])
2
"""
import re
import sys

VERSION = "0.3.6"


def split_blocks(text):
    """Split text into non-empty blocks at lines that are '---' or start with '###'.

    >>> split_blocks("a\\n---\\n\\n###\\nb")
    ['a', 'b']
    """
    blocks, cur = [], []
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.strip() == "---" or line.startswith("###"):
            blocks.append("\n".join(cur))
            cur = []
        else:
            cur.append(line)
    blocks.append("\n".join(cur))
    return [b.strip("\n") for b in blocks if b.strip()]


def parse(block):
    """Return (first_line, headers dict lower-cased, body)."""
    lines = [l for l in block.split("\n")]
    while lines and lines[0].startswith("#"):
        lines.pop(0)
    first = lines[0].strip() if lines else ""
    headers, i = {}, 1
    while i < len(lines) and lines[i].strip():
        k, _, v = lines[i].partition(":")
        headers[k.strip().lower()] = v.strip()
        i += 1
    return first, headers, "\n".join(lines[i + 1:]).strip()


def check(block):
    """Return (status, note, fixed_block) for one exchange."""
    first, h, body = parse(block)
    m = re.match(r"HTTP/\S+\s+(\d{3})", first)
    if not m:
        if first.upper().startswith("OPTIONS ") and "access-control-request-method" not in h:
            return "warn", "a CORS preflight is only sent for non-simple methods or headers", block
        if re.match(r"[A-Z]+ \S+", first):
            return "ok", "request line", block
        return "warn", "first line is neither a request line nor a status line", block
    code = int(m.group(1))
    if code == 304:
        if body:
            return "fix", "a 304 response carries no body, so validators matter", block.split("\n\n", 1)[0]
        if "etag" not in h and "last-modified" not in h:
            return "warn", "304 without ETag or Last-Modified gives the client no validator", block
    if code in (301, 302):
        return "warn", f"{code} may turn POST into GET; 307 and 308 keep the method", block
    if h.get("access-control-allow-origin") == "*" and h.get("access-control-allow-credentials", "").lower() == "true":
        return "warn", "Access-Control-Allow-Origin cannot be '*' when credentials are included", block
    ao = h.get("access-control-allow-origin")
    if ao and ao != "*" and "origin" not in h.get("vary", "").lower():
        head, sep, rest = block.partition("\n\n")
        return "fix", "Vary: Origin is needed when the allowed origin depends on the request", head + "\nVary: Origin" + sep + rest
    return "ok", "no problems found", block


def run(argv):
    """Check the inputs named in argv and return an exit code."""
    quiet = fix = stdin = False
    limit, files, i = None, [], 0
    while i < len(argv):
        a = argv[i]
        if a == "--quiet":
            quiet = True
        elif a == "--fix":
            fix = True
        elif a in ("--stdin", "-"):
            stdin = True
        elif a == "--max":
            i += 1
            if i >= len(argv) or not argv[i].isdigit() or int(argv[i]) < 1:
                print("fowan: --max needs a positive integer", file=sys.stderr)
                return 2
            limit = int(argv[i])
        elif a.startswith("--"):
            print("fowan: unknown flag " + a, file=sys.stderr)
            return 2
        else:
            files.append(a)
        i += 1
    if not files and not stdin:
        print("usage: fowan FILE", file=sys.stderr)
        return 2
    try:
        text = sys.stdin.read() if stdin else open(files[0], encoding="utf-8").read()
    except (OSError, UnicodeDecodeError):
        print("fowan: cannot read " + ("stdin" if stdin else files[0]), file=sys.stderr)
        return 2
    code, out = 0, []
    for n, block in enumerate(split_blocks(text)[:limit], 1):
        status, note, fixed = check(block)
        out.append(fixed)
        if status != "ok":
            code = 1
        if not quiet:
            print("fowan: request %d: %s - %s" % (n, status, note))
    if fix:
        data = "\n---\n".join(out) + "\n"
        if stdin:
            sys.stdout.write(data)
        else:
            with open(files[0] + ".fixed", "w", encoding="utf-8") as f:
                f.write(data)
    return code


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
