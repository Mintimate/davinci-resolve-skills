---
name: resolve-session
description: 通过 resolve-pilot MCP 连接 DaVinci Resolve、识别免费版或 Studio 通道、确认工程和时间线、开工前备份并创建工作副本，处理中文控制台、弹窗和超时。已有工程多步骤修改先用本技能。只读审片不创建副本。
metadata:
  author: Mintimate
---

# 连接并保护剪辑现场

先分清任务是检查、试片、修改还是完整交付。用户只要求检查时，停在检查结果。示例工程名为 Demo，原时间线为 Cut，工作副本为 Cut_work。替换成实测值。每行是一个工具调用，先等返回，再决定下一步。工具名以宿主实际公布的前缀为准。

## 只读起步

1. 调用 `resolve_pilot_status({})`。记录 `channel`、`resolve_running` 和可用工具。没有同名工具时，先读现有 MCP 的工具列表及参数定义，不能猜出写入方法。
2. 调用 `get_resolve_state({"include_clips":false,"include_markers":false})`。确认项目和 `current_timeline.name`。未连接、只返回 Lua 或没有时间线，读 [连接排错](references/connect.md)。
3. 调用 `manage_timelines({"action":"list"})` 核实实际画幅、帧率、起始帧和长度。项目的默认分辨率可能与当前时间线不同。只为定位某轨才请求该轨的 `include_clips`。
4. 记下要保留的内容，如原人声、调色、章节条、打码、手调转场和片尾。下一个技能只传必要的状态，见 [交接卡](references/state.md)。

## 没有时间线时

先区分断连与已连接的空工程。只有原片或目标工程为空时转 `resolve-rough-cut`。可先在本地做剪辑计划和 FCPXML。用 `manage_projects` 核实目标，获准后在指定工程导入新时间线，再查真实画幅、源和帧率。无需导出不存在的原时间线。不要向无关的当前工程写入。

## 要改工程时

在工程、原时间线和工作名都确定后，先检查是否有同名副本。执行前核对用户授权和服务器对破坏性操作的要求。

1. `export_timeline({"format":"drt","timeline":"Cut","overwrite":false})`。核对返回路径、非空文件和 `verified`（如果有）。DRT 不打包媒体。
2. `manage_timelines({"action":"duplicate","name":"Cut","new_name":"Cut_work"})`。有同名项就先确认状态，不覆盖。
3. `manage_timelines({"action":"open","name":"Cut_work"})`。重新读状态，确认当前项目、工作副本、长度与帧率。原生 Lua 复制和 MCP 复制后当前时间线可能不同。
4. 修改前如有正在渲染的任务，先查清影响。需要切换工作页时调用 `open_page({"page":"edit"})`。每次只修改一个可验证的目标。超时后先回读，禁止盲重试插入、复制或提交渲染。
5. 核对时间线画面后再保存并导出新的 DRT。失败保留原件和可检查的副本，不自动删除或替换。

## 下一步只加载一个技能

| 任务 | 技能 |
|---|---|
| 访谈策划、原片初剪 | `resolve-podcast` 或 `resolve-rough-cut` |
| 字幕对齐、章节、前插片头 | `resolve-captions` |
| 镜头匹配、白平衡 | `resolve-color` |
| 剪点、插入补片、换镜头、层级、回退 | `resolve-edit` |
| 本机模板检索、同名消歧、类型与可用性 | `resolve-template-library` |
| 内置或第三方模板的节点、宏和静态参数 | `resolve-fusion-templates` |
| 给现有 Fusion 合成加原生关键帧 | `resolve-fusion-recipes` |
| 外部透明动画、姓名条、流程图 | `resolve-motion` |
| 人声、音乐、响指与音量 | `resolve-audio` |
| 卡顿、偏色、噪点、衔接 | `resolve-qc` |
| 试渲、整片渲染、章节和交付 | `resolve-delivery` |
