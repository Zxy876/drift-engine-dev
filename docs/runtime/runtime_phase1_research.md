# Runtime Phase1 Research (Read-Only)

## Scope and Method
- Task: Phase1 runtime abstraction research for Drift runtime decoupling from Minecraft.
- Constraint: read-only repository analysis, no code edits, no behavior changes.
- Output: architecture and migration documentation only.
- Date: 2026-03-13.

Scanned scope (full repository pass, with focus modules):
- backend/app/core
- backend/app/api
- backend/app/content
- backend/app/core/runtime (note: backend/app/runtime does not exist in this repo)
- backend/tools
- plugin/src/main/java

Key evidence anchors:
- world API router prefix `/world`: backend/app/api/world_api.py:19
- predict scene endpoint: backend/app/api/world_api.py:2150
- spawn fragment endpoint: backend/app/api/world_api.py:2290
- rule-event endpoint: backend/app/api/world_api.py:1930
- scene assembly entry: backend/app/api/story_api.py:845
- scene assembler core: backend/app/core/narrative/scene_assembler.py:114

---

## 1. Current Execution Architecture

### 1.1 Planning path: predict_scene
1. Plugin debug/tooling calls `GET /world/story/{player}/predict_scene`.
   - Reference: plugin/src/main/java/com/driftmc/commands/TaskDebugCommand.java:170
2. Backend route `story_predict_scene` resolves player scene state and calls `_predict_scene_payload_for_player`.
   - Reference: backend/app/api/world_api.py:2150
   - Reference: backend/app/api/world_api.py:634
3. `_predict_scene_payload_for_player` performs semantic/resource scoring and fragment candidate ranking via `select_fragments_with_debug`.
   - Reference: backend/app/core/narrative/scene_library.py:1370
4. Output is a prediction payload (candidate scores, selected root hint, semantic rationale), not a final runtime patch.

### 1.2 Materialization path: spawnfragment -> scene_assembler -> world patch
1. Plugin runtime tool calls `POST /world/story/{player}/spawnfragment`.
   - Reference: plugin/src/main/java/com/driftmc/commands/StoryRuntimeToolCommand.java:114
2. Backend `story_spawn_fragment` invokes `build_scene_events(...)`.
   - Reference: backend/app/api/world_api.py:2290
   - Reference: backend/app/api/story_api.py:845
3. `build_scene_events` calls `assemble_scene(...)`.
   - Reference: backend/app/api/story_api.py:877
   - Reference: backend/app/core/narrative/scene_assembler.py:114
4. `assemble_scene` performs:
   - fragment selection: `select_fragments_with_debug(...)`
   - event generation: `build_event_plan(...)`
   - Reference: backend/app/core/narrative/scene_assembler.py:128
   - Reference: backend/app/core/narrative/scene_assembler.py:143
5. Scene state then evolves via `evolve_scene_state(...)` to produce incremental/full event plans.
   - Reference: backend/app/core/narrative/scene_evolution.py:46
6. Backend maps scene events to executable `world_patch.mc` keys through `_scene_event_plan_to_world_patch(...)`.
   - Reference: backend/app/api/story_api.py:2499
   - Event mapping:
     - `spawn_npc` -> `mc.spawn_multi` (backend/app/api/story_api.py:2531, :2598)
     - `spawn_block|spawn_fire` -> `mc.blocks` + `mc.build_multi` (backend/app/api/story_api.py:2547, :2600, :2602)
     - `spawn_structure` -> `mc.structure` + synthesized `mc.build_multi` (backend/app/api/story_api.py:2571, :2604)
7. Plugin executes returned patch via `WorldPatchExecutor`.
   - Reference: plugin/src/main/java/com/driftmc/commands/StoryRuntimeToolCommand.java:198

### 1.3 Event ingestion loop: player action -> backend -> world execution
1. Inbound player actions in plugin:
   - chat: `PlayerChatListener.onAsyncChat` -> `ruleEvents.emitTalk(...)`
     - plugin/src/main/java/com/driftmc/listeners/PlayerChatListener.java:46
     - plugin/src/main/java/com/driftmc/listeners/PlayerChatListener.java:60
   - block/entity interactions and pickup: `RuleEventListener`
     - plugin/src/main/java/com/driftmc/scene/RuleEventListener.java:28
     - plugin/src/main/java/com/driftmc/scene/RuleEventListener.java:44
     - plugin/src/main/java/com/driftmc/scene/RuleEventListener.java:54
     - plugin/src/main/java/com/driftmc/scene/RuleEventListener.java:64
   - npc interactions/triggers: `NearbyNPCListener`
     - plugin/src/main/java/com/driftmc/listeners/NearbyNPCListener.java:150
     - plugin/src/main/java/com/driftmc/listeners/NearbyNPCListener.java:176
     - plugin/src/main/java/com/driftmc/listeners/NearbyNPCListener.java:418
2. Plugin sends rule-event HTTP request:
   - `POST /world/story/rule-event`
   - Reference: plugin/src/main/java/com/driftmc/scene/RuleEventBridge.java:142
3. Backend route `story_rule_event` processes:
   - quest runtime trigger handling
   - TRNG interaction event ingestion (`talk/collect/trigger`)
   - scene evolution merge into world patch
   - References:
     - backend/app/api/world_api.py:1930
     - backend/app/api/world_api.py:270
     - backend/app/api/world_api.py:289
     - backend/app/api/world_api.py:302
     - backend/app/api/story_api.py:2723
4. Plugin handles backend response, applies patch, renders nodes/tasks, executes commands.
   - `handleRuleEventResponse` -> `applyRuleEventResult` -> `worldPatcher.execute`
   - References:
     - plugin/src/main/java/com/driftmc/scene/RuleEventBridge.java:408
     - plugin/src/main/java/com/driftmc/scene/RuleEventBridge.java:452
     - plugin/src/main/java/com/driftmc/scene/RuleEventBridge.java:528
     - plugin/src/main/java/com/driftmc/scene/RuleEventBridge.java:584

### 1.4 World execution surface in plugin (Minecraft executor)
`WorldPatchExecutor.processOperationMap` executes Minecraft-facing operations:
- tell/weather/time/teleport/trigger_zones
- build/build_multi/structure/blocks
- spawn/spawn_multi
- effect/particle/sound/title/actionbar

Evidence:
- plugin/src/main/java/com/driftmc/world/WorldPatchExecutor.java:343
- plugin/src/main/java/com/driftmc/world/WorldPatchExecutor.java:423
- plugin/src/main/java/com/driftmc/world/WorldPatchExecutor.java:452
- plugin/src/main/java/com/driftmc/world/WorldPatchExecutor.java:468
- plugin/src/main/java/com/driftmc/world/WorldPatchExecutor.java:500

---

## 2. Minecraft Dependency Map

### 2.1 Backend modules tightly coupled to Minecraft patch semantics
| Module | Coupling Type | Evidence |
|---|---|---|
| backend/app/api/story_api.py | Hardcoded `mc` patch envelope and keys (`spawn_multi`, `build_multi`, `blocks`, `structure`) | :2499, :2598-:2604 |
| backend/app/core/executor/plugin_payload_v1.py | Minecraft block command model (`setblock`) | plugin_payload_v1 command generation |
| backend/app/core/executor/plugin_payload_v2.py | Minecraft-oriented command/entity model (`setblock`, villager summon template) | payload_v2 canonicalization inputs |
| backend/app/api/world_api.py | Plugin-facing `/world/*` surface naming and rule-event shape assumptions | router prefix and story endpoints |

### 2.2 Plugin modules tightly coupled to Bukkit/Minecraft runtime
| Module | Coupling Type | Evidence |
|---|---|---|
| plugin/src/main/java/com/driftmc/world/WorldPatchExecutor.java | Direct Bukkit world/entity/block API usage; Minecraft operation execution | processOperationMap and handlers |
| plugin/src/main/java/com/driftmc/scene/RuleEventBridge.java | Rule-event transport + response-driven world execution + server command dispatch | :142, :452, :528, :584 |
| plugin/src/main/java/com/driftmc/scene/RuleEventListener.java | Minecraft event listeners (interact/pickup) to rule events | :28, :44, :54 |
| plugin/src/main/java/com/driftmc/listeners/PlayerChatListener.java | Minecraft chat event to runtime event and intent dispatch | :46, :60, :74 |
| plugin/src/main/java/com/driftmc/listeners/NearbyNPCListener.java | NPC interaction/combat/proximity to rule events | :150, :176, :388-:421 |
| plugin/src/main/java/com/driftmc/DriftPlugin.java | Wiring of all Minecraft-side runtime bridges/executors/listeners | :129-:185 |

### 2.3 Event ingress coupling (required Phase1 checks)
- rule-event ingress exists and is central:
  - plugin emitter: RuleEventBridge `POST /world/story/rule-event` (plugin/.../RuleEventBridge.java:142)
  - backend consumer: world_api.story_rule_event (backend/app/api/world_api.py:1930)
- chat ingress exists:
  - PlayerChatListener -> emitTalk (plugin/.../PlayerChatListener.java:46, :60)
- inventory/pickup ingress exists:
  - EntityPickupItemEvent -> emitCollect (plugin/.../RuleEventListener.java:54, :64)
  - backend inventory reconstruction from persisted collect resources and recent rule events (backend/app/api/story_api.py:703, backend/app/core/quest/runtime.py:355, :388)

---

## 3. Runtime Action Catalog

Action | Current Implementation | Notes
---|---|---
spawn_fragment | world_api.story_spawn_fragment -> story_api.build_scene_events | Produces scene + world_patch, not directly a Minecraft call.
predict_scene | world_api.story_predict_scene -> _predict_scene_payload_for_player | Planning-only, no world mutation.
spawn_entity | scene event `spawn_npc` -> `_scene_event_plan_to_world_patch` -> `mc.spawn_multi` -> `WorldPatchExecutor.handleSpawn` | Currently entity type assumptions are Minecraft/Bukkit specific.
place_structure | scene event `spawn_structure` -> `mc.structure` + `mc.build_multi` -> `handleStructureEntries`/`handleBuild` | Template names map to Minecraft materials/shapes.
place_block | scene event `spawn_block|spawn_fire` -> `mc.blocks`/`mc.build_multi` -> `handleBlocks`/`handleBuild` | Uses Minecraft `Material` IDs.
emit_event | plugin RuleEventBridge.emit -> `POST /world/story/rule-event` | Primary player->backend event channel.
get_player_state | plugin ExitIntentDetector `GET /world/state/{player}` -> backend world_state | Returns world/story snapshot for flow control.
get_inventory | quest_runtime.get_inventory_resources + story_api._scene_inventory_state_from_event_log | Derived from collect events + persistent inventory store.
get_quest_log | plugin QuestLogHud `GET /world/story/{player}/quest-log` | Used for HUD updates.
run_server_command | rule-event response `commands[]` -> `Bukkit.dispatchCommand` | Backend can request command execution.
teleport_player | world patch `teleport` -> safe teleport resolver/executor | Uses Minecraft world/chunk safety semantics.
render_feedback | `tell/title/actionbar/sound/particle/effect` patch keys | Presentation layer is Minecraft-specific.

Minimum set requested for Runtime Interface v1 (confirmed present):
- spawn_fragment
- spawn_entity
- emit_event
- get_player_state

---

## 4. Proposed Runtime Interface (Draft)

Goal: make Drift core runtime-agnostic and move Minecraft-specific behavior behind an adapter.

```python
class RuntimeAdapter:
    # world mutation
    def spawn_fragment(self, fragment_spec: dict, context: dict) -> dict: ...
    def spawn_entity(self, entity_spec: dict, context: dict) -> dict: ...
    def place_structure(self, structure_spec: dict, context: dict) -> dict: ...
    def place_block(self, block_spec: dict, context: dict) -> dict: ...
    def teleport_player(self, player_id: str, target: dict) -> dict: ...

    # event ingress/egress
    def emit_event(self, event: dict) -> dict: ...
    def push_ui_updates(self, player_id: str, updates: list[dict]) -> None: ...
    def run_commands(self, commands: list[str], context: dict) -> dict: ...

    # state queries
    def get_player_state(self, player_id: str) -> dict: ...
    def get_inventory(self, player_id: str) -> dict: ...
    def get_quest_log(self, player_id: str) -> dict: ...

    # capability / compatibility
    def capabilities(self) -> dict: ...
```

Recommended intermediate representation (IR):
- Replace direct `world_patch.mc.*` emission in core with runtime-neutral `RuntimeAction[]`.
- Let each adapter compile `RuntimeAction[]` to engine-native commands.

---

## 5. Adapter Layer Proposal

### 5.1 Target architecture
- Current:
  - Scene Plan -> world_patch(mc keys) -> Minecraft plugin executor
- Proposed:
  - Scene Plan -> RuntimeAction IR -> RuntimeAdapter(Minecraft | Godot)

### 5.2 Minecraft as adapter (not execution center)
- Keep existing plugin and WorldPatchExecutor as `MinecraftAdapterV1` implementation.
- Move conversion logic currently in `story_api._scene_event_plan_to_world_patch` into adapter compiler boundaries.
- Keep API compatibility while introducing runtime-neutral contracts.

### 5.3 Godot readiness
- Godot adapter consumes the same RuntimeAction IR.
- Godot handles entity spawn, structure instantiation, signals/events, and UI separately.
- Drift story/quest/narrative code remains unchanged.

---

## 6. Migration Strategy

1. Contract freeze (Phase1 close)
- Freeze current action/event contracts documented in this file.
- Add regression checks for `predict_scene`, `spawnfragment`, `rule-event` flow.

2. Introduce RuntimeAction IR (no behavior change)
- Keep existing endpoints.
- Generate IR alongside existing `world_patch` to validate parity.

3. Add RuntimeAdapter boundary in backend
- Add adapter interface and default Minecraft adapter implementation.
- Route runtime mutation through adapter API internally.

4. Isolate Minecraft patch compiler
- Move `_scene_event_plan_to_world_patch` into adapter-specific layer.
- Keep core narrative/quest logic independent of `mc.*` keys.

5. Event ingress normalization
- Introduce runtime-neutral event envelope (`talk`, `collect`, `trigger`, metadata).
- Keep `/world/story/rule-event` compatibility via Minecraft adapter gateway.

6. Dual-run verification
- For a transition period, execute both old and new pipelines in shadow mode.
- Compare patch hashes / action counts / quest progression.

7. Enable Godot adapter (Phase2 entry)
- Implement Godot adapter for the same RuntimeAction IR.
- Reuse scene/quest/narrative pipeline unchanged.

8. Decommission direct MC coupling from core
- Remove direct `mc.*` assumptions from backend core modules after parity is proven.

---

## Phase1 Completion Check

Required checks requested by task:
- Execution pipeline includes `predict_scene`, `spawnfragment`, `scene_assembler`: yes.
- Plugin coupling includes `rule-event`, `chat`, `inventory`: yes.
- Runtime actions include `spawn_fragment`, `spawn_entity`, `emit_event`, `get_player_state`: yes.

Phase1 completion statement:
- The repository now has a concrete answer to "What is the minimal Drift Runtime API?" in Section 4.
- This is sufficient to proceed to Phase2 (Godot Runtime adapter implementation).
