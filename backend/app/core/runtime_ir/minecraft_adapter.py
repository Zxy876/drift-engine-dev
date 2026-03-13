from __future__ import annotations

from typing import Any, Dict, List

from .runtime_action import RuntimeAction
from .runtime_adapter import RuntimeAdapter


def _copy_mapping(value: Any) -> Dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def _copy_entries(value: Any) -> List[Dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [dict(entry) for entry in value if isinstance(entry, dict)]


def _set_optional_field(target: Dict[str, Any], key: str, raw_value: Any) -> None:
    if raw_value is None:
        return
    if isinstance(raw_value, str):
        value = raw_value.strip()
        if not value:
            return
        target[key] = value
        return
    target[key] = raw_value


def _merge_tell(existing: Any, message: Any) -> Any:
    if message is None:
        return existing
    if existing is None:
        return message
    if isinstance(existing, list):
        merged = list(existing)
        merged.append(message)
        return merged
    return [existing, message]


class MinecraftAdapter(RuntimeAdapter):
    def compile(self, actions: List[RuntimeAction]) -> Dict[str, Any]:
        if not isinstance(actions, list) or not actions:
            return {}

        spawn_multi: list[Dict[str, Any]] = []
        build_multi: list[Dict[str, Any]] = []
        blocks: list[Dict[str, Any]] = []
        structures: list[Dict[str, Any]] = []
        feedback_ops: Dict[str, Any] = {}
        teleport_op: Dict[str, Any] | None = None

        for action in actions:
            if not isinstance(action, RuntimeAction):
                continue

            action_type = str(action.type or "").strip().lower()
            payload = _copy_mapping(action.payload)
            event_id = str(payload.get("event_id") or "").strip()
            world_name = str(payload.get("world") or "").strip()

            if action_type == "spawn_entity":
                directive: Dict[str, Any] = {
                    "type": str(payload.get("entity_type") or "villager").strip() or "villager",
                    "offset": _copy_mapping(payload.get("position")),
                }
                _set_optional_field(directive, "name", payload.get("name"))
                _set_optional_field(directive, "_scene_event_id", event_id)
                _set_optional_field(directive, "world", world_name)
                spawn_multi.append(directive)
                continue

            if action_type == "place_block":
                block_type = str(payload.get("block_type") or "oak_planks").strip() or "oak_planks"
                position = _copy_mapping(payload.get("position"))
                block_directive: Dict[str, Any] = {
                    "type": block_type,
                    "offset": position,
                }
                _set_optional_field(block_directive, "_scene_event_id", event_id)
                _set_optional_field(block_directive, "world", world_name)
                blocks.append(block_directive)

                build_directive = _copy_mapping(payload.get("build_directive"))
                if not build_directive:
                    build_directive = {
                        "shape": "line",
                        "size": 1,
                        "material": str(payload.get("material") or "OAK_PLANKS").strip() or "OAK_PLANKS",
                        "offset": position,
                    }
                _set_optional_field(build_directive, "_scene_event_id", event_id)
                if world_name and "world" not in build_directive:
                    build_directive["world"] = world_name
                build_multi.append(build_directive)
                continue

            if action_type == "place_structure":
                structure_id = str(payload.get("structure_id") or "camp_small").strip() or "camp_small"
                position = _copy_mapping(payload.get("position"))
                structure_directive: Dict[str, Any] = {
                    "template": structure_id,
                    "offset": position,
                }
                _set_optional_field(structure_directive, "scene_variant", payload.get("scene_variant"))
                _set_optional_field(structure_directive, "_scene_event_id", event_id)
                _set_optional_field(structure_directive, "world", world_name)
                structures.append(structure_directive)

                for build_directive in _copy_entries(payload.get("build_directives")):
                    _set_optional_field(build_directive, "_scene_event_id", event_id)
                    if world_name and "world" not in build_directive:
                        build_directive["world"] = world_name
                    build_multi.append(build_directive)
                continue

            if action_type == "teleport_player":
                teleport_payload = _copy_mapping(payload.get("teleport"))
                if not teleport_payload:
                    teleport_payload = _copy_mapping(payload.get("position"))
                _set_optional_field(teleport_payload, "player_id", payload.get("player_id"))
                _set_optional_field(teleport_payload, "world", world_name)
                if teleport_payload:
                    teleport_op = teleport_payload
                continue

            if action_type == "feedback":
                channel = str(payload.get("channel") or "tell").strip().lower() or "tell"
                message = payload.get("message")
                if channel == "tell":
                    feedback_ops["tell"] = _merge_tell(feedback_ops.get("tell"), message)
                elif channel == "actionbar":
                    if message is not None:
                        feedback_ops["actionbar"] = str(message)
                elif channel == "title":
                    title_payload = _copy_mapping(payload.get("title"))
                    if not title_payload and message is not None:
                        title_payload = {"title": str(message)}
                    if title_payload:
                        feedback_ops["title"] = title_payload
                elif channel in {"sound", "particle"}:
                    channel_payload = _copy_mapping(payload.get("config"))
                    if not channel_payload and message is not None:
                        channel_payload = {"type": str(message)}
                    if channel_payload:
                        feedback_ops[channel] = channel_payload
                elif channel == "effect":
                    effect_payload = payload.get("config")
                    if effect_payload is None and message is not None:
                        effect_payload = str(message)
                    if effect_payload is not None:
                        feedback_ops["effect"] = effect_payload

        mc_patch: Dict[str, Any] = {}
        if spawn_multi:
            mc_patch["spawn_multi"] = spawn_multi
        if build_multi:
            mc_patch["build_multi"] = build_multi
        if blocks:
            mc_patch["blocks"] = blocks
        if structures:
            mc_patch["structure"] = structures
        if teleport_op:
            mc_patch["teleport"] = teleport_op
        for key, value in feedback_ops.items():
            if value in (None, "", [], {}):
                continue
            mc_patch[key] = value

        if not mc_patch:
            return {}

        return {"mc": mc_patch}