# fowan design notes

These design notes explain why fowan keeps its auth count report sorted, small and free of runtime dependencies.

Scope: auth count for HTTP exchanges, nothing else.

- Deterministic output: findings are sorted before printing.
- No network access and no dependencies.
- Header names are case-insensitive but some proxies still mangle them, so the parser treats that case explicitly.
