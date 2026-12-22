---
name: resolve-fusion-recipes
description: 用达芬奇 Fusion 制作可编辑的 Text+ 弹跳花字、逐字显示、位置缓入停留和渐变动画。按片段帧号生成 resolve-pilot MCP 写键与验图参数，保留节点可编辑性。需要找模板、改静态文案或导出透明影片时另选相应操作。
metadata:
  author: Mintimate
---

# 制作可编辑的 Fusion 动画

要从空白时间线做新动画，连接后跳到下方“从零做一条弹跳花字”。已有实例按顺序检查。

## 先认对象

- 首次连接调用 `resolve_pilot_status({})`，检查本机是否有 `keyframe_fusion` 和 `timeline_frames`。手动通道须等操作者实际执行并取得结果。只要方案就停在生成参数。
- 例中项目 Demo，原时间线 Cut，已验证的工作副本 Cut_work。使用 `get_resolve_state({"include_clips":true,"track_type":"video","track_index":2})` 确认当前项目、工作副本、帧率、目标轨、片段名、起点、长度与 0 起算索引。实际轨号替换示例中的 2。没有副本时先备份并复制，参见 `resolve-session`。
- 确认片段直接暴露一个合成。读取节点实例名、注册类型和输入 ID、类型、旧值、现有驱动。优先用 `inspect_fusion` 核对 `clip_id`，按实际 `fusion_tool`、`input` 查询 `driver`，需要旧值时传 `include_values=true`。缺工具时用 `resolve-fusion-templates` 的只读探查或 Fusion 检查器。已有关键帧、表达式、修改器、连接、共享实例或状态不明时，保留原动画。在副本增设独立节点后再探查，或转入检查器。
- 上述检查通过后，才对效果库中的 Fusion 标题实例或 Fusion Composition 写键。特效、转场、复合片段和普通视频先看[节点与对象分流](references/nodes.md)。

## 从零做一条弹跳花字

装有三项模板技能时，直接走 `resolve-fusion-templates` 的 `references/first-title.md`。先在空时间线试插 `Text+`，改字，再读真实节点的 `Size`。将只读返回的 `result.pop` 作为 `python3 scripts/recipe.py` 的标准输入。只把输出的两个同名子对象传给 `timeline_frames` 和 `keyframe_fusion`。先验图，再写键，再验图。已包装成复合片段的 `add_title` 要进入内部时间线才能改内部节点。

只有本技能时，可在空白试验线上从效果库拖入 Text+，按[参数配方](references/recipes.md)确认实际值。模板已有逐字动画时，先保留它，只改文案。

## 一次只做一个输入

1. 直接准备 `keyframe_fusion` 参数。`keys[].seconds` 等于片段内帧号除以实际帧率。只有验图时才加片段的时间线相对起帧。键不能超出片段。下面假设 30 fps，V2 首个标题占片内 [120,210)，节点 Caption 是 Text+，Write On 的 Start 固定为 0，End 固定为 1。目标是在 1 秒内逐字出现。

```json
{"track":2,"index":0,"fusion_tool":"Caption","input":"End","easing":"linear","keys":[{"seconds":0,"value":0},{"seconds":1,"value":1}]}
```

2. 用 `timeline_frames` 保存改前参照。本例查看 119、120、135、150、179、209、210 帧，跳过越界帧。确认起始隐藏文字符合预期。需要滑入或渐变时看[参数配方](references/recipes.md)。可选的 `python3 scripts/recipe.py` 能帮忙计算写键与验图参数。
3. 获准编辑后重读工作副本、片段索引、时长及驱动状态。确认未变，才向 `keyframe_fusion` 发送一次已核实的参数。工具操作当前时间线，不接收工程名或时间线名。若用了计算脚本，只取返回的 `keyframe_fusion` 对象。
4. 核实 `ok`、`mismatched` 和实际键值。再用同一组 `timeline_frames` 比较进出动作、停留、前后镜头与可读性，核对漏帧和异常重复帧。回读通过仍要看实际出画。超时先核对当前曲线，勿直接重试或使用 `clear:true`。
