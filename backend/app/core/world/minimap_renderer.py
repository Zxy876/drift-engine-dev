from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple


class MiniMapRenderer:
    """Stub MiniMapRenderer: renders minimap to PNG."""

    def render(
        self,
        nodes: List[Any],
        player_pos: Optional[Tuple[float, float, float]] = None,
        current_level: Optional[str] = None,
    ) -> str:
        return "/tmp/minimap_stub.png"
