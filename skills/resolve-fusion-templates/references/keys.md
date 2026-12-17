# 已有 Fusion 标题的关键帧

适用于从效果库拖入且直接暴露 Fusion 合成的标题，以及时间线上的 Fusion Composition。查到 `add_title` 生成的复合片段时，保留原内容，使用创建时动画或打开复合片段检查内部时间线。普通视频的推拉用 `animate_clip`，有些环境中脚本写入普通视频的 Fusion 键能读回却不出画。

## 先校对三个坐标

- `get_resolve_state` 中的片段 `index` 从 0 开始，按目标轨且跳过转场。Lua 的列表通常从 1 开始，且可能另含转场，不能直接加一互换。
- `keyframe_fusion.keys[].seconds` 从目标片段的可见起点算；`timeline_frames.positions[].frame` 从时间线起点算。直接用 Fusion 脚本时还要检查合成的渲染起点、源偏移和变速，不能直接使用时间线绝对帧。
- 点坐标原点在左下角。画面坐标若从左上算，先按实际宽高归一化，再用 `1 - y / height` 转换纵坐标。

## 例：三秒标题向上滑入

1. 按 [控件探查](controls.md) 确认唯一标题与节点，检查输入为 Point、无表达式和连接。已有驱动或标题多合成时停止自动替换。检查器中选择现有 Spline 或修改器，先记录所有键、时间和插值。对直接连着曲线的输入，可沿 `input:GetConnectedOutput():GetTool()` 找到驱动；仅对支持读键的曲线用 `GetKeyFrames()`。不要把取值失败理解为没有关键帧。
2. 重读轨道确认索引没变。以下仅演示从时间线相对帧 120 开始、持续 90 帧、30 fps、V2 上第一个标题、目标节点名为 Caption 的情况。向 `keyframe_fusion` 传入：

```json
{"track":2,"index":0,"fusion_tool":"Caption","input":"Center","easing":"ease_in_out","keys":[{"seconds":0,"point":[0.5,0.10]},{"seconds":0.4,"point":[0.5,0.20]},{"seconds":2.5,"point":[0.5,0.20]},{"seconds":2.966667,"point":[0.5,0.10]}]}
```

3. 数值型输入改用 `value`。逐字显现可对确实存在的 Text+ `End` 用 0 到 1 的两键，在写入前确认其 `Start` 允许该区间。要让字完全隐去需另设合适的透明度动画；以上位置例子不会自动淡出。
4. 核对 `ok`、`mismatched` 和实际回读的键。用 `timeline_frames` 验证首帧、移动、停留和最后一帧：

```json
{"positions":[{"frame":120},{"frame":126},{"frame":132},{"frame":165},{"frame":195},{"frame":209}],"width":480,"layout":"grid"}
```

若报输入不存在，按工具给出的候选和控件探查结果校正。不要使用 `clear:true` 碰运气。动画应在镜头 [120, 210) 内完成，特别注意末帧是 209。
