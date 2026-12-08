# nodus-mcp

Model Context Protocol (MCP) library for [Nodus](https://github.com/Masterplanner25/Nodus)
— bidirectional client and server, implementing the 2026-07-28 RC specification.

**Status: v0.1.9 — published on [PyPI](https://pypi.org/project/nodus-mcp/).**

---

## Authentication warning

**v0.1 does not support OAuth 2.0.** Only bearer-token authentication is implemented.
Servers that require OAuth 2.0 / OIDC authentication (including many production MCP
deployments) cannot be used with nodus-mcp v0.1. OAuth support is planned for v0.2.

To connect to a server with a bearer token:
```python
from nodus_mcp import HttpTransport, McpClient

client = McpClient()
transport = HttpTransport("https://server/mcp", bearer_token="sk-...")
conn = client.connect(transport, alias="srv")
```

---

## Installation

```bash
pip install nodus-mcp

# Development install (both repos checked out):
pip install -e . --no-deps
# Set PYTHONPATH to nodus-lang source:
# PYTHONPATH="path/to/nodus-lang/src" python ...
```

---

## Quick start

### Run an MCP server

```bash
# Spawned-child stdio mode (parent process connects to our stdin/stdout)
nodus-mcp serve --stdio

# HTTP mode
nodus-mcp serve --http --port 8080 --bearer-token my-api-key
```

To expose tools, use the Python API before serving. `McpServer(runtime=...)`
serves the tools in that runtime's `tool_registry` (names must be dotted, e.g.
`demo.double`); resources and prompts come from handlers you set:

```python
from nodus.runtime.embedding import NodusRuntime
from nodus_mcp import McpServer, HttpServerTransport

rt = NodusRuntime()
rt.tool_registry.register({
    "name": "demo.double",
    "handler": lambda args: {"doubled": args["x"] * 2},
    "description": "Doubles x",
    "schema": {"type": "object", "properties": {"x": {"type": "number"}}, "required": ["x"]},
})

server = McpServer(runtime=rt)
server.set_resource_list_handler(lambda: [
    {"uri": "file:///data", "name": "Data Directory"}
])

transport = HttpServerTransport("localhost", 8080, bearer_token="my-api-key")
transport.serve(server.dispatch)   # blocks until transport.close() is called from another thread
```

### Connect to a server

```bash
nodus-mcp connect http://localhost:8080 --bearer-token my-api-key
```

Interactive REPL:
```
Connected. Server: my-server 1.0. Tools: 3. Type 'help' for commands.
mcp> list
  my.tool — Does something useful
mcp> call my.tool {"x": 42}
{"content": [{"type": "text", "text": "done"}]}
mcp> quit
```

### Use from a Nodus script

The host connects and passes its runtime; each server tool is then registered
in that runtime's tool registry as `mcp.<alias>.<tool name>`, and `.nd` code
calls it through `std:tool`:

```python
from nodus.runtime.embedding import NodusRuntime
from nodus_mcp import HttpTransport, McpClient

rt = NodusRuntime()
client = McpClient()
conn = client.connect(
    HttpTransport("http://localhost:8080/mcp", bearer_token="my-api-key"),
    alias="srv",
    runtime=rt,
)
print(conn.registered_tools)   # ['mcp.srv.demo.double'] against the server above

result = rt.run_source("""
import "std:tool" as tool
print(tool.invoke("mcp.srv.demo.double", {x: 21}))
""")
print(result["stdout"], end="")
```

Output, against the server in the previous example:

```
['mcp.srv.demo.double']
record {"content": [record {"type": "text", "text": "{\"doubled\": 42}"}]}
```

`import "nodus-mcp"` resolves (see the entry-point contract below), but the
`.nd` module it loads defines nothing besides `_version`, the package version;
the client and server are Python APIs.

### Serve a `ToolRegistry` over the official SDK (`nodus_mcp_aindy`)

`NodusServer` wraps the `mcp` SDK (1.x or 2.x; install it yourself) and has three
transports: stdio, SSE (`run_sse_app()`), and streamable HTTP, the one ChatGPT and
claude.ai use for remote servers:

```python
import uvicorn
from nodus_mcp_aindy import NodusServer

server = NodusServer(registry, auth_hook=check)   # check(name, args, context)
app = server.streamable_http_app(                  # MCP endpoint at /mcp
    routes=[...],       # your own routes, e.g. an OAuth authorization server
    middleware=[...],   # e.g. a bearer check; scope["user"/"auth"] reach context
)
uvicorn.run(app, host="127.0.0.1", port=8000)
```

Add your routes through `routes=`, and do not `Mount` the app inside another.
Starlette does not run a mounted app's lifespan, so the SDK session manager would
never start. Stateless by default. Pass `security_settings=` to turn on the SDK's
`Host`/`Origin` checking: with `None` it is off on both SDK majors. For a quick
script, use `server.run(transport="streamable-http", port=8000)`. On a loopback
bind, that turns the checking on for loopback names by default.

---

## Entry-point contract

```python
# nodus-mcp registers itself in the nodus.nd entry-point group:
# nodus-mcp = "nodus_mcp.nd:get_nd_root"
#
# After pip install nodus-mcp, any Nodus script can:
#   import "nodus-mcp"
# without additional configuration. The module carries only the package
# version, as _version; MCP tools reach .nd code through std:tool, as above.
# See docs/guide/library-entry-points.md in nodus-lang for the contract.
```

---

## Deprecated features (Roots + Sampling)

nodus-mcp v0.1 includes Roots and Sampling despite their deprecation in the
2026-07-28 RC, because existing MCP servers in the ecosystem use them (real
interop need) and the RC's 12-month deprecation window extends to at least
2027-07-28.

**Do not remove Roots or Sampling before:**
1. The protocol has actually removed them, AND
2. nodus-mcp has shipped a replacement

The removal gate is 2027-07-28 at the earliest. See `docs/governance/TECH_DEBT.md`
(TD-001, TD-002) and `docs/design/05-deprecated-features.md §C1`.

---

## Known limitations

| Limitation | Details |
|---|---|
| No OAuth support | Bearer token only; see auth warning above |
| `resources/subscribe` not implemented | Server-push deferred to v0.2 |
| Server-initiated requests (HTTP) | `roots/list`, `sampling/createMessage`, `elicitation/create` are stdio-only; HTTP has no push channel (TD-007) |
| Partial JSON Schema validation | `_validate_args` checks required fields and primitive types; `enum`, `pattern`, `minLength` etc. are not enforced server-side (TD-008) |
| Resource handler `KeyError` convention | Resource read handlers must raise `KeyError(uri)` for unknown URIs (TD-009) |
| `requestState` is on the wire | Server-issued elicitation state travels to the client; never checkpoint secrets (TD-010) |

---

## Spec target

[2026-07-28 RC](https://spec.modelcontextprotocol.io/) — stateless (no session
initialization handshake, no `Mcp-Session-Id`). Capabilities travel in `_meta`
per-request. `server/discover` replaces capability exchange.
