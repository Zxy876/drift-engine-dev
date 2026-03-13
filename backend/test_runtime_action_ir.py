from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parent
PARENT_ROOT = BACKEND_ROOT.parent
for candidate in (str(BACKEND_ROOT), str(PARENT_ROOT)):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from app.api.story_api import _scene_event_plan_to_runtime_actions, _scene_event_plan_to_world_patch
from app.core.runtime_ir.minecraft_adapter import MinecraftAdapter
from app.main import app


def test_runtime_action_ir_compiles_scene_events_to_existing_world_patch_shape():
    scene_output = {
        "patch_mode": "full",
        "event_plan": [
            {
                "event_id": "npc_1",
                "type": "spawn_npc",
                "data": {"npc_template": "merchant"},
                "anchor": {"ref": "camp_center", "world": "world"},
            },
            {
                "event_id": "block_1",
                "type": "spawn_block",
                "data": {"block": "campfire"},
                "anchor": {"ref": "camp_center", "world": "world"},
            },
            {
                "event_id": "structure_1",
                "type": "spawn_structure",
                "data": {"template": "camp_small", "scene_variant": "night"},
                "anchor": {"ref": "camp_edge", "world": "world"},
            },
        ],
    }

    actions = _scene_event_plan_to_runtime_actions(scene_output)

    assert [action.type for action in actions] == [
        "spawn_entity",
        "place_block",
        "place_structure",
    ]

    compiled_patch = MinecraftAdapter().compile(actions)
    expected_patch = {
        "mc": {
            "spawn_multi": [
                {
                    "type": "villager",
                    "name": "商人",
                    "offset": {"dx": 0.0, "dy": 0.0, "dz": 0.0},
                    "_scene_event_id": "npc_1",
                    "world": "world",
                }
            ],
            "build_multi": [
                {
                    "shape": "line",
                    "size": 1,
                    "material": "CAMPFIRE",
                    "offset": {"dx": 0.0, "dy": 0.0, "dz": 0.0},
                    "world": "world",
                    "_scene_event_id": "block_1",
                },
                {
                    "shape": "platform",
                    "size": 2,
                    "material": "OAK_PLANKS",
                    "offset": {"dx": 2.0, "dy": 0.0, "dz": 1.0},
                    "_scene_event_id": "structure_1",
                    "world": "world",
                },
                {
                    "shape": "line",
                    "size": 2,
                    "material": "OAK_FENCE",
                    "offset": {"dx": 1.0, "dy": 0.0, "dz": 0.0},
                    "_scene_event_id": "structure_1",
                    "world": "world",
                },
            ],
            "blocks": [
                {
                    "type": "campfire",
                    "offset": {"dx": 0.0, "dy": 0.0, "dz": 0.0},
                    "_scene_event_id": "block_1",
                    "world": "world",
                }
            ],
            "structure": [
                {
                    "template": "camp_small",
                    "offset": {"dx": 2.0, "dy": 0.0, "dz": 1.0},
                    "scene_variant": "night",
                    "_scene_event_id": "structure_1",
                    "world": "world",
                }
            ],
        }
    }

    assert compiled_patch == expected_patch
    assert _scene_event_plan_to_world_patch(scene_output) == expected_patch


def test_runtime_action_ir_prefers_incremental_scene_plan_when_present():
    scene_output = {
        "patch_mode": "incremental",
        "event_plan": [
            {
                "event_id": "full_npc",
                "type": "spawn_npc",
                "data": {"npc_template": "wanderer"},
                "anchor": {"ref": "camp_center"},
            }
        ],
        "incremental_event_plan": [
            {
                "event_id": "inc_block",
                "type": "spawn_fire",
                "data": {},
                "anchor": {"ref": "camp_edge"},
            }
        ],
    }

    actions = _scene_event_plan_to_runtime_actions(scene_output)

    assert len(actions) == 1
    assert actions[0].type == "place_block"
    compiled_patch = MinecraftAdapter().compile(actions)

    assert compiled_patch == {
        "mc": {
            "build_multi": [
                {
                    "shape": "line",
                    "size": 1,
                    "material": "CAMPFIRE",
                    "offset": {"dx": 2.0, "dy": 0.0, "dz": 1.0},
                    "_scene_event_id": "inc_block",
                }
            ],
            "blocks": [
                {
                    "type": "campfire",
                    "offset": {"dx": 2.0, "dy": 0.0, "dz": 1.0},
                    "_scene_event_id": "inc_block",
                }
            ],
        }
    }


def test_spawnfragment_route_preserves_world_patch_shape_through_runtime_action_ir():
    scene_output = {
        "scene_plan": {
            "fragments": [{"fragment_id": "market_stall_alpha"}],
        },
        "event_plan": [
            {
                "event_id": "npc_1",
                "type": "spawn_npc",
                "data": {"npc_template": "merchant"},
                "anchor": {"ref": "camp_center", "world": "world"},
            },
            {
                "event_id": "block_1",
                "type": "spawn_block",
                "data": {"block": "campfire"},
                "anchor": {"ref": "camp_center", "world": "world"},
            },
        ],
    }
    expected_patch = {
        "mc": {
            "spawn_multi": [
                {
                    "type": "villager",
                    "name": "商人",
                    "offset": {"dx": 0.0, "dy": 0.0, "dz": 0.0},
                    "_scene_event_id": "npc_1",
                    "world": "world",
                }
            ],
            "build_multi": [
                {
                    "shape": "line",
                    "size": 1,
                    "material": "CAMPFIRE",
                    "offset": {"dx": 0.0, "dy": 0.0, "dz": 0.0},
                    "world": "world",
                    "_scene_event_id": "block_1",
                }
            ],
            "blocks": [
                {
                    "type": "campfire",
                    "offset": {"dx": 0.0, "dy": 0.0, "dz": 0.0},
                    "_scene_event_id": "block_1",
                    "world": "world",
                }
            ],
        }
    }

    with (
        patch("app.api.world_api._scene_generation_for_player", return_value={"scene_theme": "camp"}),
        patch("app.api.world_api._scene_hints_from_scene_generation", return_value={}),
        patch("app.api.story_api.build_scene_events", return_value=scene_output),
    ):
        with TestClient(app) as client:
            response = client.post(
                "/world/story/runtime_ir_phase2_player/spawnfragment",
                json={"scene_theme": "camp"},
            )

    assert response.status_code == 200
    body = response.json()
    assert body.get("status") == "ok"
    assert body.get("fragment_count") == 1
    assert body.get("event_count") == 2
    assert body.get("world_patch") == expected_patch
    runtime_actions = body.get("runtime_actions")
    assert isinstance(runtime_actions, list)
    assert len(runtime_actions) == 2
    assert runtime_actions[0]["type"] == "spawn_entity"
    assert "payload" in runtime_actions[0]
    assert runtime_actions[0]["payload"].get("entity_type") == "villager"
    assert runtime_actions[1]["type"] == "place_block"
    assert "payload" in runtime_actions[1]


def test_debug_runtime_actions_endpoint_returns_ir():
    scene_output = {
        "scene_plan": {
            "fragments": [{"fragment_id": "forest_camp_alpha"}],
        },
        "event_plan": [
            {
                "event_id": "npc_debug_1",
                "type": "spawn_npc",
                "data": {"npc_template": "wanderer"},
                "anchor": {"ref": "camp_center", "world": "world"},
            },
            {
                "event_id": "structure_debug_1",
                "type": "spawn_structure",
                "data": {"template": "camp_small"},
                "anchor": {"ref": "camp_edge", "world": "world"},
            },
        ],
    }

    with (
        patch("app.api.world_api._scene_generation_for_player", return_value={"scene_theme": "camp"}),
        patch("app.api.story_api.build_scene_events", return_value=scene_output),
    ):
        with TestClient(app) as client:
            response = client.get(
                "/world/debug/runtime_actions/debug_player",
                params={"scene_theme": "camp"},
            )

    assert response.status_code == 200
    body = response.json()
    assert body.get("status") == "ok"
    assert body.get("player_id") == "debug_player"
    assert body.get("scene_theme") == "camp"
    runtime_actions = body.get("runtime_actions")
    assert isinstance(runtime_actions, list)
    assert body.get("action_count") == len(runtime_actions)
    assert len(runtime_actions) == 2
    assert runtime_actions[0]["type"] == "spawn_entity"
    assert "payload" in runtime_actions[0]
    assert runtime_actions[1]["type"] == "place_structure"
    assert "payload" in runtime_actions[1]