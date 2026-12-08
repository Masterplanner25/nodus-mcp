"""The error raised when the official `mcp` SDK is not installed.

nodus-mcp does not depend on `mcp`: consumers install it and choose the major
(1.x or 2.x both work). Every class that needs the SDK raises this one message,
so the install hint cannot drift between them (#27).
"""
from __future__ import annotations


def missing_sdk_error(what: str) -> ImportError:
    return ImportError(
        f"the mcp package is required for {what}, and nodus-mcp does not install it. "
        "Install with: pip install mcp  (1.x or 2.x)"
    )
