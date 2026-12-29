# 给下一步的最小状态

将下例留在当前工作上下文中，避免把整份工程枚举、原素材路径、截图或账号数据写进仓库。未知字段填 null，只有从返回值验证过的事实才能填 true。

```json
{
  "project": "Demo",
  "source": "Cut",
  "timeline": "Cut_work",
  "channel": "console",
  "fps": "60",
  "start_frame": 216000,
  "duration_frames": 36000,
  "resolution": [3840, 2160],
  "range_relative_half_open": [600, 780],
  "original_drt_verified": true,
  "keep": ["audio", "chapter bar", "masks"],
  "next": "inspect track 3 before inserting the overlay"
}
```

- 审听只记版本、源或输出时间、已听范围、结论与待核项。例如 `v2 输出 12–20 s，词尾完整，20 s 后未听`。可附转录 ID、段号或短样 ID。换版、变速或重排后重新确认对应关系。恢复时从待核项继续，不重复回传已有证据。
- 读取长轨道时保持同一目标和轨号，用 `include_clips:true` 和 `limit` 取一页。若 `truncated=true`，将 `next_offset` 作为下一页的 `offset`。片段索引沿用整条轨道的序号。旧版若 `clip_count` 大于明细数，只能报告已读部分。
- 若任务从已验证副本继续，核对状态后沿用它，避免每个技能都再复制一份。
- 检查例中 `[600,780)` 对应片内 10–13 秒。绝对起帧为 216600，绝对最后一帧为 216779。用相对帧喂 `timeline_frames`。
- 每次变更只记操作对象、预期、实际和下一步。复杂批次先做一条；如果目标改变、长度意外变化或回读不符，停在当前副本上。
- 若用户只给一个时间位置，先从附近几帧和对应轨道内容定位，不假定播放器显示时间等于工程时间码。
