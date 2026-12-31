# Lint

Auto formatting

```bash
ruff format codeforces_core tests
ruff check --fix codeforces_core tests
```

## Docstring policy

This project is a small black-box API library: function/method signatures and returned Pydantic types already convey most behavior, so:

- Globally ignore `D100`~`D107` (do not require a docstring for every symbol); tests and internal helpers do not need docstrings either
- Keep `D205` enabled to require a blank line between an existing docstring's summary and body
- Add docs only for non-obvious conventions: edge cases, side effects, exception semantics, HTML parsing quirks, etc.; do not restate parameters or return types
- User-facing usage docs live in the `docs/user/` RST examples and API reference
