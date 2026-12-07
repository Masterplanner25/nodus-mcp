"""What a user without the `mcp` SDK is told (#27).

nodus-mcp does not depend on `mcp`, so `pip install nodus-mcp` cannot be the fix.
These run with or without the SDK installed: each test hides it by clearing the
module's `_MCP_AVAILABLE` flag.
"""
from __future__ import annotations

import pytest

import nodus_mcp_aindy.client as client_module
import nodus_mcp_aindy.server as server_module
from nodus_mcp_aindy import MCPClientAdapter, NodusServer, ToolRegistry

_CASES = [
    (client_module, "MCPClientAdapter", lambda: MCPClientAdapter("http://127.0.0.1:1/sse")),
    (server_module, "NodusServer", lambda: NodusServer(ToolRegistry())),
]


# closes: #27
@pytest.mark.parametrize("module, name, build", _CASES, ids=[c[1] for c in _CASES])
def test_missing_sdk_error_names_the_mcp_package(monkeypatch, module, name, build):
    monkeypatch.setattr(module, "_MCP_AVAILABLE", False)
    with pytest.raises(ImportError) as info:
        build()
    message = str(info.value)
    assert name in message
    assert "pip install mcp " in message
    assert "pip install nodus-mcp" not in message
    assert "required dependency" not in message


# closes: #27
def test_both_classes_say_the_same_thing():
    """One shared message, so the hints cannot drift apart again."""
    messages = []
    for module, name, build in _CASES:
        with pytest.MonkeyPatch.context() as mp:
            mp.setattr(module, "_MCP_AVAILABLE", False)
            with pytest.raises(ImportError) as info:
                build()
        messages.append(str(info.value).replace(name, "<class>"))
    assert messages[0] == messages[1]
