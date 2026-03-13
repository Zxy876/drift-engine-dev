from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class TriggerPoint:
    trigger_id: str
    level_id: str
    x: float
    y: float
    z: float
    radius: float = 3.0
    world: str = "world"


class _TriggerEngine:
    """Stub TriggerEngine: manages spatial triggers."""

    def __init__(self) -> None:
        self.triggers: List[TriggerPoint] = []

    def check(self, player_id: str, x: float, y: float, z: float) -> Optional[TriggerPoint]:
        return None

    def reset_player(self, player_id: str) -> None:
        pass


trigger_engine = _TriggerEngine()
