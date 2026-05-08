from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from betfolio.auth import AuthError

MCP_READ_META = {"securitySchemes": [{"type": "oauth2", "scopes": ["betfolio.read"]}]}
MCP_WRITE_META = {
    "securitySchemes": [{"type": "oauth2", "scopes": ["betfolio.read", "betfolio.write"]}]
}
MCP_READ_ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "openWorldHint": False,
}
MCP_WRITE_ANNOTATIONS = {
    "readOnlyHint": False,
    "destructiveHint": False,
    "openWorldHint": False,
}

_CURRENT_MCP_SCOPES: ContextVar[frozenset[str] | None] = ContextVar(
    "betfolio_mcp_scopes",
    default=None,
)


@contextmanager
def mcp_scope_context(scopes: tuple[str, ...]) -> Iterator[None]:
    token = _CURRENT_MCP_SCOPES.set(frozenset(scopes))
    try:
        yield
    finally:
        _CURRENT_MCP_SCOPES.reset(token)


def require_mcp_write_scope() -> None:
    scopes = _CURRENT_MCP_SCOPES.get()
    if scopes is not None and "betfolio.write" not in scopes:
        raise AuthError("MCP tool requires betfolio.write scope.", error="insufficient_scope")
