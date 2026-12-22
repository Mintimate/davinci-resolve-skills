---
name: resolve-fusion-templates
description: 在达芬奇工作副本分轨放置原生 Fusion 动态背景生成器、标题花字和图表，复用 Vicco、Text+ 模板，修改主副标题、多行标签和中文字体。用 MCP 定位宏公开参数，改静态文字、数值或二维位置并保留动画。区分片段效果与剪点转场。
metadata:
  author: Mintimate
---

# Resolve 内部模板

原始控件值、工程标识、路径和截图只用于本地核对。发布操作示例时用虚构台词和合成画面重新演示，不复制工程、模板包或工具回执。

## 1　确认现场

使用 Resolve Pilot 时先调用 `resolve_pilot_status({})`。首次使用 `console` 提醒用户暂时别同时输入。用 `get_resolve_state({"include_clips":true,"track_type":"video","track_index":2})` 逐轨核对项目、当前时间线、帧率、总长和目标区间。轨号换为实际值。

只问现状时保持只读。写入前备份并核实工作副本。例中原时间线为 Cut。副本名空闲时用 `manage_timelines({"action":"duplicate","name":"Cut","new_name":"Cut_work"})`，再用 `manage_timelines({"action":"open","name":"Cut_work"})` 打开并重读。遇到同名旧副本先查归属。用 `timeline_frames` 记录改前画面。

## 2　选择最短路径

| 用户要什么 | 下一步 |
|---|---|
| 点名效果库里的模板 | 用 `resolve-template-library` 按分类、名称、包与预览确认。已知完整显示名就直接按下面的类型操作 |
| 动态背景、标题花字、带文字的生成器 | [原生分轨放置](references/native.md)。背景用生成器，透明标题放在上面。优先用 `insert_fusion_template`，缺工具时用界面或 [native.py](scripts/native.py) 分步放置 |
| 只查已有标题或合成 | 用 [`inspect_fusion`](references/controls.md) 读取节点、公开控件与驱动。只查不改时到此为止 |
| 已有模板换字、换字体 | 跳过试插。[换字第 2 步](references/first-title.md)用 `request.py` 加 `caption` 只读。核实 `CAPTION_READY` 的身份和旧值，再用 `result.request` 生成一次写入，核对 `READ_BACK`。多入口和字体看[改字与排版](references/native.md) |
| 改公开字号、位置等静态参数 | [读控件、核对旧值、写一次](references/controls.md)。先查顶层组或宏，保留内部 Follower 和已有驱动 |
| 彩虹等视频转场 | 走 `resolve-template-library` 的 `references/operation.md`，在同轨真实相邻 A/B 的剪点上应用。单独安装本技能时看[按类型放置](references/insert.md) |
| 普通动画文字、片段效果或保存宏 | [模板入口](references/insert.md)。用户接受复合片段时用 `add_title` 做通用文字，`duplicate_title` 复用已有标题 |
| 让参数动起来 | [先做一条 Text+](references/first-title.md)，已有实例看[关键帧与时间坐标](references/keys.md)，需要配方时用 `resolve-fusion-recipes` |

## 3　回到副本验收

重读目标轨、前后镜头和全片时长。用 `timeline_frames` 对比入场、停留、退场与边界，核实可见动画、实际字形和遮挡。必要时试渲短片。只在来源时间线试插、只得到嵌套或只回读参数时，明确仍缺的步骤。

`manual` 只返回操作方案。有界面权限时可按同一路径手动操作，否则需取回实际执行结果。超时先查现场。用户要求原生可编辑时，不用烘焙素材替代。
