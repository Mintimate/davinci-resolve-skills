---
name: resolve-fusion-recipes
description: 制作达芬奇 Fusion 可编辑关键帧动画，如弹跳花字、逐字显示和滑入停留。
metadata:
  author: Mintimate
---

# 制作可编辑的 Fusion 动画

在工作副本核实轨道、片段索引、起帧和长度。用 `inspect_fusion` 核实 `clip_id`、合成、节点、输入类型与 `driver`。要查旧值时加 `include_values=true`。已有曲线、表达式、连接或共享实例时，改用独立节点并保留原动画。复合片段、特效和转场见[节点分流](references/nodes.md)。

新做弹跳花字可在试验线上插入 Text+，改字后读取 `Size`。用[配方](references/recipes.md)或 `scripts/recipe.py` 生成参数。键时间按片段内帧除以实际帧率，验图帧另加片段相对起帧。

下例为 30 fps 的 V2 首个标题，片内 [120,210)，已确认节点 Caption 的 Write On Start 为 0、End 为静态 1。用 `keyframe_fusion` 在一秒内逐字显示。

```json
{"track":2,"index":0,"fusion_tool":"Caption","input":"End","easing":"linear","keys":[{"seconds":0,"value":0},{"seconds":1,"value":1}]}
```

比较 119、120、135、150、179、209、210 帧，跳过越界帧。写前重读当前副本和驱动，写后检查 `ok`、`mismatched`、实际键值及同帧画面。超时先查曲线。
