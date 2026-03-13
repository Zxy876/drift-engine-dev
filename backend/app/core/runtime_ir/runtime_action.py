from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict


def _normalized_mapping(value: Dict[str, Any] | None) -> Dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def _normalized_position(position: Dict[str, float] | None) -> Dict[str, float]:
    payload = position if isinstance(position, dict) else {}
    normalized: Dict[str, float] = {}
    for key in ("x", "y", "z", "dx", "dy", "dz"):
        if key not in payload:
            continue
        try:
            normalized[key] = float(payload.get(key, 0.0))
        except (TypeError, ValueError):
            normalized[key] = 0.0
    if not normalized:
        return {"dx": 0.0, "dy": 0.0, "dz": 0.0}
    return normalized


@dataclass
class RuntimeAction:
    type: str
    payload: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type,
            "payload": dict(self.payload),
        }


@dataclass(init=False)
class SpawnEntity(RuntimeAction):
    entity_type: str
    position: Dict[str, float]

    def __init__(self, entity_type: str, position: Dict[str, float], payload: Dict[str, Any] | None = None):
        normalized_entity_type = str(entity_type or "villager").strip() or "villager"
        normalized_position = _normalized_position(position)
        merged_payload = _normalized_mapping(payload)
        merged_payload["entity_type"] = normalized_entity_type
        merged_payload["position"] = normalized_position
        super().__init__(type="spawn_entity", payload=merged_payload)
        self.entity_type = normalized_entity_type
        self.position = normalized_position


@dataclass(init=False)
class PlaceStructure(RuntimeAction):
    structure_id: str
    position: Dict[str, float]

    def __init__(self, structure_id: str, position: Dict[str, float], payload: Dict[str, Any] | None = None):
        normalized_structure_id = str(structure_id or "camp_small").strip() or "camp_small"
        normalized_position = _normalized_position(position)
        merged_payload = _normalized_mapping(payload)
        merged_payload["structure_id"] = normalized_structure_id
        merged_payload["position"] = normalized_position
        super().__init__(type="place_structure", payload=merged_payload)
        self.structure_id = normalized_structure_id
        self.position = normalized_position


@dataclass(init=False)
class PlaceBlock(RuntimeAction):
    block_type: str
    position: Dict[str, float]

    def __init__(self, block_type: str, position: Dict[str, float], payload: Dict[str, Any] | None = None):
        normalized_block_type = str(block_type or "oak_planks").strip() or "oak_planks"
        normalized_position = _normalized_position(position)
        merged_payload = _normalized_mapping(payload)
        merged_payload["block_type"] = normalized_block_type
        merged_payload["position"] = normalized_position
        super().__init__(type="place_block", payload=merged_payload)
        self.block_type = normalized_block_type
        self.position = normalized_position


@dataclass(init=False)
class TeleportPlayer(RuntimeAction):
    player_id: str
    position: Dict[str, float]

    def __init__(self, player_id: str, position: Dict[str, float], payload: Dict[str, Any] | None = None):
        normalized_player_id = str(player_id or "player").strip() or "player"
        normalized_position = _normalized_position(position)
        merged_payload = _normalized_mapping(payload)
        merged_payload["player_id"] = normalized_player_id
        merged_payload["position"] = normalized_position
        super().__init__(type="teleport_player", payload=merged_payload)
        self.player_id = normalized_player_id
        self.position = normalized_position


@dataclass(init=False)
class Feedback(RuntimeAction):
    channel: str
    message: str

    def __init__(self, channel: str, message: str, payload: Dict[str, Any] | None = None):
        normalized_channel = str(channel or "tell").strip().lower() or "tell"
        normalized_message = str(message or "")
        merged_payload = _normalized_mapping(payload)
        merged_payload["channel"] = normalized_channel
        merged_payload["message"] = normalized_message
        super().__init__(type="feedback", payload=merged_payload)
        self.channel = normalized_channel
        self.message = normalized_message