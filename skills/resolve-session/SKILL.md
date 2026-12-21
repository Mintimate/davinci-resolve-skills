---
name: resolve-session
description: 用 resolve-pilot MCP 连接 DaVinci Resolve，确认工程和时间线、备份并创建工作副本，排查免费版或 Studio 通道、中文控制台、弹窗和超时。已有工程多步修改从这里开始。
metadata:
  author: Mintimate
---

# 连接并保护剪辑现场

只检查时不写工程。下面按宿主实际工具名逐步调用，替换示例名 Cut、Cut_work。

## 只读起步

1. 首次连接调 `resolve_pilot_status({})`，记录 `channel`、`resolve_running`。无同名工具只查相关 MCP 定义，不猜写法。
2. `get_resolve_state({"include_clips":false,"include_markers":false})` 确认项目和 `current_timeline.name`。断连、只返回 Lua 或没有时间线时查[连接排错](references/connect.md)。
3. `manage_timelines({"action":"list"})` 核实时间线实际画幅、帧率、起始帧与长度，勿套用项目默认值。仅定位目标轨时取该轨 `include_clips`。
4. 只有原片或已确认目标工程为空时用 `resolve-rough-cut`。可离线规划和生成 FCPXML。用 `manage_projects` 核实目标，获准后导入并检查画幅、源与帧率。无原时间线无需备份，不写无关工程。

## 修改已有时间线

核实授权、服务器要求、在渲任务及需保留的原声、调色、打码、手调转场等。已有核实过的副本就沿用。否则按顺序执行，名称冲突先核对，不覆盖。

1. `export_timeline({"format":"drt","timeline":"Cut","overwrite":false})`。检查路径、文件非空及 `verified`（若有）。DRT 不打包媒体。
2. `manage_timelines({"action":"duplicate","name":"Cut","new_name":"Cut_work"})`。
3. `manage_timelines({"action":"open","name":"Cut_work"})`。复制后当前时间线可能不同，重读项目、副本、长度与帧率。需要时 `open_page({"page":"edit"})`。
4. 每次修改一个可验证目标。切换、超时或恢复会话后先回读现场，禁止盲重试插入、复制和提交渲染。验图后保存并另导 DRT。失败保留原件及副本。

## 长会话交接

- 只打开当前技能及相关参考小节。复用已读说明和工具定义。[交接卡](references/state.md)记录目标区间、验证值、异常、缺失项和下一步，完整日志留在本地。
- 转录按段号定位。多版对比先听同一句或改动附近 6–12 秒，记下已听范围和结论，避免反复回传整轨。通听时连续覆盖。`timeline_frames` 先用 `layout="grid"` 看关键帧，字形、噪点再看原尺寸。
- 按当前步骤选一项。访谈选段 `resolve-podcast`，落轨 `resolve-edit`，字幕章节 `resolve-captions`，调色 `resolve-color`，声音 `resolve-audio`，审片 `resolve-qc`，交付 `resolve-delivery`。
- 查模板 `resolve-template-library`，改控件 `resolve-fusion-templates`，原生关键帧 `resolve-fusion-recipes`，外部动效 `resolve-motion`。
