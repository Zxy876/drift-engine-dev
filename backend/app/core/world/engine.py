from __future__ import annotations
from typing import Any, Dict


class WorldEngine:
    """Stub WorldEngine: manages world state and patch application."""

    def __init__(self) -> None:
        self._state: Dict[str, Any] = {}

    def apply(self, action: Any) -> Dict[str, Any]:
        return dict(self._state)

    def apply_patch(self, patch: Dict[str, Any]) -> Dict[str, Any]:
        return dict(self._state)

    def get_state(self) -> Dict[str, Any]:
        return dict(self._state)
