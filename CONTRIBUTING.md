# Contributing

**English** | [简体中文](CONTRIBUTING.zh-CN.md)

Contributions are welcome — especially new tracking parameters found
in the wild, with a real example link attached. A few rules below are
load-bearing; the rest is ordinary small-project process.

## Development setup

You need Python 3.11 or newer.

```sh
python3 -m venv .venv
.venv/bin/pip install -e . pytest
.venv/bin/python -m pytest -q
```

All 71 tests should pass before you change anything. If they don't,
that's a bug report worth filing on its own.

## The one rule that matters

This tool's whole value is *not breaking links*. When you propose a
new parameter for the rule set, the bar is:

- Show a real link where the parameter is share/ad tracking.
- Show, or argue convincingly, that no page uses that parameter to
  address content on the sites the rule applies to.
- If it is only tracking on one site, it goes in `DOMAIN_PARAMS`,
  never in the global list. (`ref` on Amazon vs. everywhere else is
  the standing example.)

New rules land in `src/link_cleaner/rules.py` as commented data, with
a test in `tests/test_link_cleaner.py` proving both directions: the
tracker is removed, and a lookalike legitimate parameter survives.

## Pull requests

- One concern per PR: a new domain, a new wrapper, a bug fix.
- Run the tests; add tests for what you changed.
- If behaviour changes, update both READMEs (English and 简体中文)
  and the changelogs. The two language versions are kept in sync on
  purpose.
- Commit messages in plain words: what changed and why, not just
  "update".

## Reporting a broken link

If link-cleaner mangled a link, open an issue with the original link
(redact anything private in it first) and what came out. Those reports
are the most valuable input this project gets.
