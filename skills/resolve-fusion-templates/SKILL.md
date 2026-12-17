---
name: resolve-fusion-templates
description: 在达芬奇中查找和使用内置标题、发生器、转场与 Fusion 模板。需要用 MCP 改已有模板文字、检查宏的公开参数、给 Text+ 打关键帧或制作可复用模板时加载。
metadata:
  author: Mintimate
---

# Resolve 内部模板

先读用户任务，只走对应的一条分支。下列均为 Resolve Pilot 的工具短名。以宿主列出的实际参数为准。

1. 调用 `resolve_pilot_status({})`。首次使用 `console` 先提醒用户暂时别同时输入。读取 `get_workflow_guide({"name":"animation"})` 和 `get_resolve_state({"include_clips":true})`。确认项目、当前时间线、时间线帧率、轨号和目标区间。
2. 只问现状时保持只读。修改前在工作副本核对身份。例：项目 Demo，原时间线 Cut。若副本名未占用，用 `manage_timelines({"action":"duplicate","name":"Cut","new_name":"Cut_work"})`。重读状态，必要时用 `manage_timelines({"action":"open","name":"Cut_work"})`。遇到同名旧副本不要猜测归属。
3. 按对象分流。

| 用户要什么 | 首选路径 |
|---|---|
| 新加文字、打字机、淡入、滑入 | [新标题与模板选择](references/insert.md) 中的 `add_title` |
| 调用指定的内置模板、改转场、保存自己的宏 | [模板库与空时间线试插](references/insert.md) |
| 只有 MCP，试插后要保留可编辑的标题 | [包装为复合片段再上轨](references/compound.md) |
| 修改现有 Text+ 或宏中的文字 | [找控件、读旧值、写一次](references/controls.md)，用 [只读起步的 Lua](scripts/fusion.lua) |
| 让已有 Fusion 标题的参数动起来 | [关键帧与时间坐标](references/keys.md) 中的 `keyframe_fusion` |

4. 重读目标轨和总时长，检查写入结果与前后镜头。用 `timeline_frames` 看入场、停留、退场与边界。模板带字体或特效时再试渲短片。不要把读取成功、Lua 无报错或关键帧已存当作出画证明。
5. `manual` 通道只生成操作方案，须在 Resolve 中执行返回的脚本并取回结果。写入超时或命令无回执，先复查状态再决定是否重试。

宏、特效、转场和普通素材的接口不同。若没有可见的合成或控件，切到对应的检查器，保留原参数。需要独立透明素材时可调用 `$resolve-motion`。
