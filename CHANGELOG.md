# Changelog

## 0.0.4.0 - 2027.01

- Require Python 3.11+ and migrate lint tooling from yapf to ruff
- Breaking: rename `E_STATUS` to `ContestProblemStatus`, `parseStandingHtml` to `parse_standing_html`, `soup_find_bs4Tag` to `soup_find_bs4tag`, and `AioHttpHelper.py` to `aiohttp_helper.py`
- Fix RCPC cookie handling, async sleep, type annotations and logging; add comments for non-obvious behavior

## 0.0.3.3 - 2026.12

- Map Codeforces testing verdict `Loading presents for flight ...` to `SubmissionStatus.RUNNING`

## 0.0.3.2 - 2026.12

- Add `SubmissionStatus` enum field (`status`) to submission page and websocket results while keeping raw `verdict` / `msg` fields
- Map `Happy New Year!` verdict to `SubmissionStatus.AC`

## 0.0.0 - 2023.01

### 0.0.2 - 2023.07

- url tools
- enhance and async + yield
- replace codeforces code in oiterminal

### 0.0.1 - 2023.01

- New project based from github.com/zshchun/cftools and github.com/cromarmot/yxr-atcoder-core
- Use aiohttp
- Remove requirement.txt use pyproject.toml
- Extract http as class and make it injectable
- Add type hint
- Structured function result
- Add auto doc
- Add auto test(e2e, unit, coverage report)
- Add vscode-docker container support in dev
- Reconstruct submit, separate the function as submit / websocket listening / polling submission page
- Contest register / list / meta
- Problems
