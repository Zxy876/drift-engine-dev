# RuntimeAction IR (Phase2 Step1)

## 目标

本阶段只完成一件事：

Scene Plan
-> RuntimeAction IR
-> RuntimeAdapter
-> Minecraft Patch

当前仍然保留原有 world_patch 和 Minecraft Plugin Executor，插件代码与 API 都不改。

## 1. RuntimeAction 设计

新增目录：backend/app/core/runtime_ir

核心文件：
- backend/app/core/runtime_ir/runtime_action.py
- backend/app/core/runtime_ir/runtime_adapter.py
- backend/app/core/runtime_ir/minecraft_adapter.py

当前最小动作集合：
- spawn_entity
- place_structure
- place_block
- teleport_player
- feedback

设计原则：
- RuntimeAction 只表达叙事层需要执行的运行时意图。
- 现阶段为了保持 Minecraft 行为完全一致，payload 里保留了编译所需的附加上下文，比如 world、event_id、build_directives。
- 核心叙事代码不再直接组装 mc.spawn_multi、mc.structure、mc.blocks 这些 patch key。

## 2. Adapter 架构

抽象接口：
- RuntimeAdapter.compile(actions) -> dict

当前接入方式：
- story_api 先把 scene_event_plan 转成 RuntimeAction 列表
- 再交给 MinecraftAdapter.compile(actions)
- 最终得到与现有行为一致的 world_patch.mc

兼容策略：
- 保留 _scene_event_plan_to_world_patch 作为兼容包装器
- 现有 world_api、story_api 调用点继续拿到原格式 patch
- spawnfragment、rule-event、predict_scene、/world/state API 不变

## 3. MinecraftAdapter 工作方式

MinecraftAdapter 当前负责把 RuntimeAction 编译回现有 patch：
- spawn_entity -> mc.spawn_multi
- place_structure -> mc.structure + mc.build_multi
- place_block -> mc.blocks + mc.build_multi
- teleport_player -> mc.teleport
- feedback -> mc.tell 或其他反馈通道

关键点：
- place_structure 会保留并展开 build_directives，因此结构类场景仍然生成和以前一致的 build_multi。
- place_block 同时生成 blocks 和 build_multi，保持插件侧离散方块放置与可执行构建兼容。
- story_api 中旧的 Minecraft patch 生成逻辑已被拆成两步：
  1. _scene_event_plan_to_runtime_actions
  2. MinecraftAdapter.compile

## 4. 当前收益

Phase2 Step1 完成后，系统结构变为：

Narrative Engine
-> Scene Planner
-> RuntimeAction IR
-> RuntimeAdapter
-> Minecraft Adapter
-> WorldPatchExecutor

这一步的意义不是接入 Godot，而是先把核心叙事层从“直接拼 Minecraft patch”改成“先生成运行时中间表示”。

## 5. 边界说明

本阶段没有做的事情：
- 没有删除 world_patch
- 没有修改 plugin/src/main/java
- 没有修改现有 API 路径或返回主结构
- 没有引入 Godot 运行时实现

本阶段确认保留的行为：
- spawnfragment 路径仍然返回原来的 scene + world_patch
- rule-event 路径仍然通过 scene patch merge 回当前 Minecraft patch
- predict_scene 不受影响，因为它本来就只做预测不做 patch 编译