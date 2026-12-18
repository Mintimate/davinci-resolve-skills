---
name: resolve-fusion-templates
description: 在达芬奇上层轨直接放置原生 Fusion 标题花字和生成器特效，复用 Vicco、Text+ 模板，修改主副标题、多行图表标签和中文字体，保留动画。用 MCP 探查节点与宏，修改静态文字、数值或二维位置，应用标题、发生器、效果或转场。
metadata:
  author: Mintimate
---

# Resolve 内部模板

先读用户任务，只走对应的一条分支。下列均为 Resolve Pilot 的工具短名。以宿主列出的实际参数为准。

1. 调用 `resolve_pilot_status({})`。首次使用 `console` 先提醒用户暂时别同时输入。用 `get_resolve_state({"include_clips":true,"track_type":"video","track_index":2})` 查目标轨，将 2 换成实际轨号。动画工具用法不明时再读 `get_workflow_guide({"name":"animation"})`。确认项目、当前时间线、时间线帧率、轨号和目标区间。
2. 只问现状时保持只读。修改前在工作副本核对身份。例：项目 Demo，原时间线 Cut。若副本名未占用，用 `manage_timelines({"action":"duplicate","name":"Cut","new_name":"Cut_work"})`。重读状态，必要时用 `manage_timelines({"action":"open","name":"Cut_work"})`。遇到同名旧副本不要猜测归属。
3. **标题花字和生成器特效** 先看[原生分轨放置](references/native.md)。用标题库和生成器库分别放到工作副本上层。只有 MCP 时用 `native.py`，验证 `NATIVE` 和公开控件。单条换字或自制 Text+ 动画看[先做一条](references/first-title.md)。已有可编辑实例从第 2 步开始。`request.py` 加 `caption` 先只读，确认 `CAPTION_READY` 的旧值与身份，再用 `result.request` 生成写入请求。不要拆组或改内部 Follower。其余任务按下表选一行。

| 用户要什么 | 首选路径 |
|---|---|
| 找已安装的模板或同名候选 | 用 `resolve-template-library` 在效果库核对名称和预览，需要时再查本机目录和包 |
| 接受复合片段的普通动画文字 | [新标题与模板选择](references/insert.md) 中的 `add_title` |
| 调用指定模板、改转场、保存自己的宏 | [模板库与空时间线试插](references/insert.md) |
| 要直接在检查器里编辑标题或生成器 | [按层放置](references/native.md)，用 [native.py](scripts/native.py) 生成请求，勿将临时嵌套作为交付 |
| 修改已公开的静态文字、数值、二维位置 | [找控件、读旧值、写一次](references/controls.md)，用 [只读起步的 Lua](scripts/fusion.lua) |
| 让已有 Fusion 标题的参数动起来 | [关键帧与时间坐标](references/keys.md) 中的 `keyframe_fusion`，或用 `resolve-fusion-recipes` 生成参数 |

4. 重读目标轨和总时长，检查写入结果与前后镜头。用 `timeline_frames` 看入场、停留、退场与边界。模板带字体或特效时再试渲短片。不要把读取成功、Lua 无报错或关键帧已存当作出画证明。
5. `manual` 通道只生成操作方案，须在 Resolve 中执行返回的脚本并取回结果。写入超时或命令无回执，先复查状态再决定是否重试。

宏、特效、转场和普通素材的接口不同。若没有可见的合成或控件，切到对应的检查器，保留原参数。需要独立透明素材时可调用 `$resolve-motion`。
