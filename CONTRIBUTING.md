# Contributing to nodus-mcp

## Setup

```bash
git clone https://github.com/Masterplanner25/nodus-mcp.git
cd nodus-mcp
pip install -e ".[dev]"
```

`dev` brings pytest, pytest-asyncio (`tests/test_server.py` is async), and the
`mcp` SDK with uvicorn. Those two are not runtime dependencies of the package, but
without them the `nodus_mcp_aindy` tests skip silently. nodus-lang comes in as a
dependency. To test against a nodus-lang checkout instead, put its `src` on
`PYTHONPATH` (separate several entries with `:` on Linux/macOS, `;` on Windows):

```bash
PYTHONPATH="C:/dev/Coding Language/src" pytest tests/ -q
```

`NodusServer` takes a different branch for each mcp major (`_SDK_V2`). A change to it
or to the client adapter is tested only once it has run under both: install
`"mcp>=1,<2"` and `"mcp>=2,<3"` in turn. CI does both.

## Running tests

```bash
pytest tests/ -q -rs     # -rs lists any skip; with the dev extra there are none
```

Two transport tests in `test_phase_m.py` bind ports and fail when another process
holds them, for example another test suite running at the same time. Run one suite
at a time, and re-run the whole suite serially before calling a failure a flake.

## Lint

```bash
pip install ruff==0.17.6 mypy
ruff check .            # rule set stated in pyproject.toml
mypy src/nodus_mcp src/nodus_mcp_aindy --ignore-missing-imports
```

Both packages ship `py.typed`, so their annotations reach users' type checkers. Run
mypy with mcp 1.x installed and again with mcp 2.x: each major lacks APIs the other
has, and CI checks both.

## Test structure

Tests are organised by implementation phase (A–N). Each phase file is
self-contained:

| File | Phase | Coverage |
|---|---|---|
| `test_phase_a.py` | A | Foundation: JSON-RPC, lifecycle |
| `test_phase_b.py` | B | Stdio transport |
| `test_phase_c.py` | C | Client tools |
| `test_phase_de.py` | D–E | Client resources + prompts |
| `test_phase_f.py` | F | Client advanced (sampling, elicitation) |
| `test_phase_g.py` | G | HTTP transports |
| `test_phase_h.py` | H | Server foundation |
| `test_phase_i.py` | I | Server tools |
| `test_phase_jk.py` | J–K | Server resources + prompts |
| `test_phase_l.py` | L | Server advanced |
| `test_phase_m.py` | M | Server transports (has port-conflict sensitivity) |
| `test_invariants.py` | — | Standing architectural assertions |

## Code style

- Python 3.10+ (not 3.11+)
- MCP spec version: 2026-07-28 RC
- No new nodus-lang opcodes: this is a library, and nothing here depends on
  nodus-lang's `BYTECODE_VERSION` (5 since nodus-lang 5.17.0)
- Bearer token auth only in v0.1 — OAuth 2.0 is v0.2

## Submitting changes

`main` is protected: every change, the maintainer's included, goes through a pull
request, and nothing merges until the `test` check passes on a branch up to date with
`main`.

1. Create a branch from `main` (or from a fork).
2. Add tests for any new behaviour.
3. Add an entry under `[Unreleased]` in `CHANGELOG.md` in the same pull request, for
   any change a user could notice. Reference the issue number.
4. Bump the version only in a release, in **all three** places: `pyproject.toml`,
   `src/nodus_mcp/__init__.py` and `src/nodus_mcp/nd/index.nd`. The tests fail if they
   differ.
5. Open a pull request saying what changes and why. CI (`.github/workflows/ci.yml`)
   runs ruff, the suite under mcp 1.x on Python 3.10-3.13 and under mcp 2.x on
   3.13, a build with `twine check`, and a smoke test of the installed wheel.

## Security

Report vulnerabilities privately; see [SECURITY.md](SECURITY.md).
