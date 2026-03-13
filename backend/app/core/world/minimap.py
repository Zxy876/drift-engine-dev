from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple


class MiniMap:
    """Stub MiniMap: tracks player positions and level progression."""

    def __init__(self, graph: Any = None) -> None:
        self.graph = graph
        self.positions: List[Any] = []
        self._player_data: Dict[str, Any] = {}

    def refresh(self) -> None:
        pass

    def reset_player(self, player_id: str) -> None:
        self._player_data.pop(player_id, None)

    def enter_level(self, player_id: str, level_id: str) -> None:
        self._player_data.setdefault(player_id, {})["current_level"] = level_id

    def mark_unlocked(self, player_id: str, level_id: str) -> None:
        data = self._player_data.setdefault(player_id, {})
        unlocked = data.setdefault("unlocked", [])
        if level_id not in unlocked:
            unlocked.append(level_id)

    def update_player_pos(self, player_id: str, pos: Tuple[float, float, float]) -> None:
        self._player_data.setdefault(player_id, {})["pos"] = pos

    def to_dict(self, player_id: str) -> Dict[str, Any]:
        return {
            "player_id": player_id,
            "positions": self.positions,
            **self._player_data.get(player_id, {}),
        }

    def to_dict_global(self) -> Dict[str, Any]:
        return {"positions": self.positions}
