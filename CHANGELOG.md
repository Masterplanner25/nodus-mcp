# nodus-mcp Changelog

## [Unreleased]

---

## [0.1.9] — 2026-12-07

A patch with three fixes: an unauthenticated HTTP request always gets its 401 (#25),
`StdioTransport` handles a pipe closed by `close()` the same on every write (#26), and the
missing-SDK error says to install `mcp` (#27).

### Fixed

- **#25: a request with a missing or wrong bearer token always gets its 401.**
  `HttpServerTransport` answered without reading the request body. On Windows, closing a
  socket that still holds unread data sends a reset, so a client sometimes saw
  `WinError 10053` (connection aborted) instead of the 401: about 1 request in 10, and
  nearly always with a 64 KiB body. The body is now read first, up to 1 MiB, so an
  unauthenticated client cannot make the server read an arbitrarily large one. A
  malformed `Content-Length` on that path is treated as no body. Authenticated requests
  are unchanged.
- **#26: `StdioTransport` treats a pipe closed by `close()` the same on every write.**
  Only `send_request` checked that the server's stdin was still open. If `close()` ran
  between a caller's check and its write, `send_notification` raised a bare
  `ValueError: write to closed file` instead of `TransportError`, and a reply to a
  server-initiated request raised it in a daemon thread, printing a traceback. All three
  now write through one helper that checks under the write lock and turns `OSError` and
  `ValueError` into `TransportError`. A reply that cannot be sent is still dropped.
- **#27: without the `mcp` SDK, `NodusServer` and `MCPClientAdapter` say to install `mcp`.**
  Both said `pip install nodus-mcp`, which does not install it: nodus-mcp leaves the SDK
  undeclared so you can choose the major. `NodusServer`'s message also called mcp "a
  required dependency". Both now raise one shared message:
  `pip install mcp  (1.x or 2.x)`.

---

## [0.1.8] — 2026-12-06

A patch: both packages ship `py.typed`, so their annotations reach users' type
checkers, and mypy is clean against mcp 1.x and 2.x. No runtime change.

### Added

- **`py.typed` for `nodus_mcp` and `nodus_mcp_aindy`.** Their annotations now reach the
  type checkers of projects that use them. mypy is clean against mcp 1.x, mcp 2.x and
  no mcp, and CI runs it under both majors.

### Fixed

- **27 type errors, found when mypy was first run.** None changed runtime behaviour;
  the full suite passes unchanged under both mcp majors. Two are visible to typed
  callers: `McpServerTransport.serve`'s handler is typed `Callable[[str, dict, Any],
  dict]`, as `McpServer.dispatch` ("always returns a dict") and both transports
  already required; it said `dict | None`. And `ToolRegistry.names()` is annotated
  with the builtin `list`, which the class's own `list` method had shadowed.

---

## [0.1.7] — 2026-12-06

A patch: `import "nodus-mcp"` reports the right version (#17), a `dev` extra for the
test suite, SPDX packaging metadata, and CI. No behaviour change in the Python API.

### Added

- **A `dev` extra:** pytest, pytest-asyncio, mcp and uvicorn, what the test suite
  needs. `CONTRIBUTING.md` already told contributors to `pip install -e ".[dev]"`,
  but no such extra existed, so that command installed the package alone: the async
  tests in `tests/test_server.py` then failed and the `nodus_mcp_aindy` tests skipped.

### Changed

- **Packaging metadata.** The license is an SPDX expression (`MIT`) with the license
  file listed, replacing the `License ::` classifier; keywords and an Issues link are
  added.

### Fixed

- **#17: `import "nodus-mcp"` reports the package version.** The `.nd` module said
  `_version` was `0.1.0` in every release from 0.1.1 through 0.1.6, and the roundtrip
  test pinned that stale value. A test now checks `index.nd`, `__init__.py` and
  `pyproject.toml` agree. The module still exports only the version, by decision, and
  now says so: MCP tools reach `.nd` code through `std:tool` once a host connects them.

---

## [0.1.6] — 2026-11-09

### Added

- **`NodusServer.streamable_http_app()`: streamable HTTP for `nodus_mcp_aindy`.**
  It returns a Starlette app with the MCP endpoint at `path` (default `/mcp`),
  handled by the SDK's `StreamableHTTPSessionManager`. This is the transport
  ChatGPT and claude.ai use for remote MCP servers; before this release,
  `NodusServer` only had stdio and SSE. Asked for by aindy-runtime (FR-66,
  DEC-125). Additive.
  - The session manager runs inside the app's lifespan. A Starlette app mounted
    inside another does not get its lifespan run, so a mounted copy would fail
    every request. Hosts therefore pass their own `routes=` and `middleware=` to
    this app rather than mounting it.
  - Stateless by default (`stateless=True`), so it needs no sticky sessions
    behind a proxy. `json_response=` is passed through.
  - `security_settings=` is passed through to the SDK. With `None`, both SDK
    majors do **no** `Host`/`Origin` checking.
  - The endpoint is an exact route, so `/mcp` is not redirected to `/mcp/`.
- **`auth_hook`'s context now carries `user` and `auth`** when host middleware
  set `scope["user"]` / `scope["auth"]`, for example Starlette's
  `AuthenticationMiddleware`. They are read from the ASGI scope of the HTTP
  request that carried the call, not from a contextvar. This works over SSE as
  well as streamable HTTP. When no such middleware ran, the keys are absent.
- **`run(transport="streamable-http", host=, port=, path=, security_settings=)`**
  serves that app under uvicorn and blocks. The default bind is `127.0.0.1:8000`.
  **On a loopback bind, DNS-rebinding protection is on by default**: only
  loopback `Host` and `Origin` values are accepted, on any port. That is the
  same default as the SDK's own FastMCP, and a local server is what a
  rebinding attack targets. On any other bind, `None` leaves protection off,
  because the public name is not known; pass settings that list it. Explicit
  `security_settings` always win. `streamable_http_app()` itself stays
  pass-through.

### Why the identity comes from the scope, not a contextvar

The tests settle the question, and the answer depends on the SDK major and the
mode. A contextvar set by request middleware reaches the tool handler with the
**right** request's value in stateless mode, on both majors, and in stateful
mode on mcp 2.x. On **mcp 1.x in stateful mode, it is stale**: the session's
server task starts inside the request that opened the session and keeps that
request's context. Every later call then sees the opener's value, not `None`.
An identity carried that way would belong to whoever opened the session. The
scope is right on every major and mode, and
`test_middleware_contextvar_vs_scope` asserts both halves.

### Tests

- `tests/test_streamable_http_end_to_end.py` serves the app under uvicorn and
  drives it with the SDK's `streamable_http_client`. It covers stateless and
  stateful modes, the tool schema, error results, a client header seen by the
  hook, host routes and middleware in one app (a `401` with `WWW-Authenticate`
  on `/mcp` before any MCP message, then `user`/`auth` in the hook), both
  directions of `security_settings`, a custom `path`, and `run()`, including
  a forged `Host` and a foreign `Origin` refused by `run()`'s loopback default.
  The full suite, 376 tests, passes under both mcp 1.27.2 and 2.3.0.

## [0.1.5] — 2026-09-25

### Fixed

- **`--version` and the serve banners report the real version again.** 0.1.4
  shipped with `src/nodus_mcp/__init__.py` still on `"0.1.3"` while
  `pyproject.toml` said `0.1.4`, so the published 0.1.4 printed `nodus-mcp 0.1.3`
  from `nodus-mcp version` and from both the stdio and HTTP serve banners. The
  package itself was 0.1.4 in every other respect; only the string it reports was
  wrong.

  `3966a56` — the mcp SDK 2.x port, released as 0.1.4 — bumped `pyproject.toml`
  and left `__init__.py` on the value the 0.1.3 release commit had set. PyPI is
  immutable, so 0.1.4 keeps its wrong banner; 0.1.5 exists to correct it.

  **Found by a dependent's release gate, not by this repo.** nodus-lang's Gate
  10a runs every dependent suite before it publishes, and cutting nodus-lang
  5.15.0 turned `tests/test_invariants.py::test_version_is_not_dev` red here —
  the invariant that asserts the two version sources agree. It has been in this
  repo the whole time and nothing ran it between the 0.1.4 tag and that gate.

  No behaviour change beyond the reported string. If you are on 0.1.4, upgrading
  is optional unless you read the version programmatically.

## [0.1.4] — 2026-09-18

### Fixed

- **`nodus_mcp_aindy` works with the mcp SDK 2.x** (#11). `NodusServer`
  registered its handlers through the 1.x decorator API (`@server.list_tools()`
  / `@server.call_tool()`), which mcp 2.0 removed, so with mcp ≥ 2.0 installed
  constructing a `NodusServer` raised `'Server' object has no attribute
  'list_tools'`. aindy-runtime — whose `mcp-server` command is this class —
  had capped `mcp<2` as `MCP-SDK-2X-1` waiting on this release.

  The server has one implementation with a branch per SDK major, chosen once
  at import (`_SDK_V2`): on 2.x handlers are registered with
  `add_request_handler`, take `(ctx, params)`, and build the `isError` result
  the 1.x decorator used to build from a raised exception; the per-call
  context `auth_hook` receives (#8) comes from `ctx` rather than the SDK's
  contextvar. 1.x is unchanged. Both branches are driven by the same tests
  through a real `ClientSession`, and the run names the branch it exercised.

- **`MCPClientAdapter` / `discover_tools` no longer lose every tool's schema
  under mcp 2.x.** The SDK renamed `Tool.inputSchema` to `input_schema`; a
  `getattr` on the old name defaulted to `{}` for every discovered tool, with
  no error. Read under either name now.

- **The SSE endpoint returned `None` after each session**, which Starlette
  reports as `TypeError: 'NoneType' object is not callable` once the stream
  closes — every connection, on current Starlette. It returns an empty
  `Response`, as the SDK's own SSE example does. This is the defect
  nodus-mcp-server's 0.1.11 message described; it had never been driven here.

### Added

- `tests/test_sse_end_to_end.py`: `run_sse_app()` under uvicorn on a free
  port, driven by the package's own `discover_tools` and `MCPClientAdapter`
  through a real `initialize` → `tools/list` → `tools/call`, with the schema,
  an error result and the auth-hook context (headers included) asserted over
  the wire. Nothing had run the SSE transport before; the route test
  inspected the app's routes.

## [0.1.3] — 2026-08-17

### Changed

- **Floated the `nodus-lang` dependency to `>=4.0.0`** (was `>=4.0.0,<5.0.0`).
  The upper bound made this package uninstallable alongside nodus-lang 5.0.0:
  `pip install "nodus-lang==5.0.0" "nodus-mcp>=0.1.2"` failed with
  `ResolutionImpossible`. Nothing in the code was incompatible — the full suite
  (363 tests) passes against 5.0.0 unchanged.

  The cap was prophylactic rather than earned; no 5.x break was ever recorded
  here. A hard upper bound on a first-party dependency turns every nodus-lang
  major into a two-repo release train with downstream consumers frozen in
  between — which is exactly what happened: aindy-runtime pins nodus-lang
  exactly and ships an optional `[mcp]` extra, so this cap held it on 4.2.0.
  This package's own suite is the check that catches a real break; a cap earns
  its place once a break is known.

## [0.1.2] — 2026-07-12

### Fixed

- **`NodusServer.run_sse_app()` omitted the `/messages/` POST mount** (#7). The
  SSE transport is two-endpoint — clients open the GET event stream at `/sse`
  and POST messages back to `/messages/` — but only `/sse` was mounted, so a
  client's post-back 404'd and the session never initialised. Now mounts
  `sse.handle_post_message` at `/messages/`. Server-side SSE only; the client
  adapter was unaffected.
- **`auth_hook` received an empty context `{}`** (#8), so it could not
  distinguish callers or map a session to an identity. It now receives a
  best-effort per-call context built from the MCP SDK's `RequestContext`:
  `request_id`, `session` (the MCP `ServerSession`), client `_meta`, and — over
  SSE/HTTP — the transport `request` and its `headers` (e.g. the bearer token).
  Unblocks per-session identity mapping for multi-tenant MCP servers. `{}` is
  still returned when no request context is active (e.g. stdio pre-session).

## [0.1.1] — 2026-07-11

### Fixed

- **Packaging: `nodus_mcp_aindy` adapters were excluded from the built wheel**
  (#5). The AINDY adapter layer (`tool`, `naming`, `schema`, `adapters.syscall`,
  `client`, `server`) lived at the repo root, but `[tool.setuptools.packages.find]`
  only discovers packages under `where = ["src"]`, so `pip install nodus-mcp`
  shipped the MCP wire stack without the adapters. Moved `nodus_mcp_aindy/` under
  `src/` so it is discovered by the existing configuration and included in the
  wheel. Unblocks downstream consumers (e.g. `aindy-runtime`'s client-side MCP
  plugin) that depend on `nodus_mcp_aindy` as a pip dependency. No API changes.

## [0.1.0] — 2026-06-10


### Summary

First release of nodus-mcp — the MCP (Model Context Protocol) adapter library
for Nodus. Implements the 2026-07-28 RC specification. Bidirectional: both
MCP client (A–G) and MCP server (H–M).

### Features

**Client (Phases A–G)**
- Foundation: JSON-RPC 2.0 core, MCP message types, McpConnection handle,
  ActiveElicitationRegistry with teardown sentinel (Phase A)
- StdioTransport: persistent reader thread, pending map, all five failure
  modes including process-death-fails-waiters (Phase B)
- Client tools: `tools/call` + full MRTR elicitation loop, five terminal
  conditions, alias strip, requestState opaque echo (Phase C)
- Client resources: `resources/list` + `resources/read` (Phase D)
- Client prompts: `prompts/list` + `prompts/get` (Phase E)
- Client advanced: Roots/Sampling servicing, inbound `elicitation/create`
  routing via reader-thread third-case (Phase F)
- HttpTransport: synchronous `.post()`, bearer auth, capability suppression
  for HTTP (server-initiated paths are stdio-only in v0.1, TD-007) (Phase G)

**Server (Phases H–M)**
- McpServer foundation: transport-agnostic stateless dispatch,
  `server/discover` with capability gating, `tools/list` with relay
  enumeration (Phase H)
- Server tools: inbound `tools/call` → registry invoke, validate-before-invoke
  ordering, producer-side error table (Phase I)
- Server resources and prompts: handler-configured (no language-side registry)
  (Phases J, K)
- Server-issued elicitation/sampling: stateless re-call engine via sentinels,
  one engine / two sentinels, requestState encode/decode in one place (Phase L)
- Concrete transports: `StdioServerTransport`, `HttpServerTransport` with
  bearer auth (Phase M)

**CLI** (Phase N)
- `nodus-mcp serve --stdio | --http [--port N] [--bearer-token T]`
- `nodus-mcp connect <url>` (interactive REPL)

**Deprecated features included** (Decision 12)
- Roots (TD-001, functional ≥ 2027-07-28)
- Sampling (TD-002, functional ≥ 2027-07-28)

### Known limitations and documented contracts

- **OAuth not supported** (Decision 15): bearer-token auth only in v0.1.
  Servers requiring OAuth 2.0/OIDC cannot be used until v0.2.
- `resources/subscribe` not implemented (TD-006): server-push deferred.
- Server-initiated requests over HTTP not supported (TD-007): stdio-only.
- `_validate_args` enforces top-level type checking only (TD-008): deeper
  JSON Schema constraints are not enforced server-side.
- Resource read handler must raise `KeyError` for unknown-URI (TD-009).
- `requestState` travels to the client; never checkpoint secrets (TD-010).
- No relay loop detection (TD-004).

### Spec target

2026-07-28 RC (stateless; no session init handshake). `BYTECODE_VERSION` 4.

## [Unreleased]

<!-- Future entries -->
