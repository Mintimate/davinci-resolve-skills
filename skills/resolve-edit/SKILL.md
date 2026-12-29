---
name: resolve-edit
description: 达芬奇时间线精确落位、等长替换、剪点与转场修复。
metadata:
  author: Mintimate
---

# 时间线落位与等长替换

先核实工作副本、轨道开关、上下层遮挡和目标剪点。用 `get_resolve_state` 读目标轨，`timeline_frames` 看改前画面。导入时核对媒体 ID、真实路径、帧率和帧数。

- 移动已有片段看[移动预演](references/cuts.md#移动预演)。省略 `record_seconds` 时核对目标轨尾。若支持 `close_gaps`，只对同批次同轨且应连续的混合帧率镜头启用，固定对词落点和有意留白保持原位。
- 空轨叠加用 `append_clips`，同位置等长替换用备选镜头。改构图或轨道看[剪点处理](references/cuts.md)，精确换算看[落位工具](references/placement.md)。改模板内部参数走 `resolve-fusion-templates`。
- 分清同轨两镜头、卡片单边过渡和覆盖素材。转场保留真实 A/B、剪点和两侧余量，分别核对章节卡进场与退场。

下例在 60 fps 副本的 V3 空区间 [600,780) 放入同帧率素材前 180 帧，用实际媒体 ID 替换占位符。

```json
{"timeline":"Cut_work","clips":[{"media_pool_id":"MEDIA_ID","media":"video","track":3,"in_seconds":0,"record_seconds":10,"duration_seconds":3}]}
```

轨号从 1、片段索引从 0 开始。片内帧相对时间线首帧，原生绝对帧需减起帧。源秒与落位秒分别按各自帧率换算。用实际分数帧率处理丢帧时码。

写后查 `warnings`、总长、来源及边界。对比 599、600、690、779、780 帧，跳过越界帧。透明层另看进出场内侧，回听动作。部分成功或超时时先查落位。
