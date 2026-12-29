---
name: resolve-session
description: 连接达芬奇 MCP，核对工程、备份副本与控制台状态，处理超时。
metadata:
  author: Mintimate
---

# 连接与工作副本

首次用 `resolve_pilot_status` 看版本、运行状态和通道。使用 `console` 时提醒操作者暂时别在控制台输入，再用 `get_resolve_state` 读当前工程和时间线。用 `manage_timelines(action="list")` 核对实际画幅、帧率、起帧与长度。多轨先看汇总，按需读单轨。未连接、弹窗、超时或只返回 Lua 时看[连接排错](references/connect.md)。

- 只做检查就报告现状。无当前时间线时先查列表，确认为空才建首条时间线，先用 `manage_projects` 确认目标。离线可做计划和 FCPXML。
- 修改已有剪辑时沿用核实过的工作副本。没有副本时，用 `export_timeline` 将原时间线备份为新的非空 DRT，再用 `manage_timelines` 的 `duplicate`、`open` 依次复制并打开，回读副本名与长度。DRT 另需源媒体。
- 写入前查渲染状态，记录要保留的轨道、遮罩和转场。超时先回读，确认画面再保存。跨步骤只传[必要状态](references/state.md)。
