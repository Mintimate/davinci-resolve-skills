---
name: resolve-fusion-templates
description: 达芬奇 Fusion 标题与生成器分轨，修改宏控件、中文文字和字体并保留动画。
metadata:
  author: Mintimate
---

# 编辑 Fusion 实例

只查现状时读轨道和控件。写入前核对工程、工作副本、目标区间与同名实例，取一组改前参照帧。

- 新增标题、背景或图表看[原生分轨](references/native.md)。优先用 `insert_fusion_template`，透明标题在上，背景在下。用 `inspect_fusion` 核对驱动，复用已有标题可用 `duplicate_title`。需保留原生可编辑性时，核对[放置脚本](scripts/native.py)的 `PLACE → CHECK_NEST → NATIVE` 各阶段，区分嵌套和原生对象。
- 已有实例按[换字步骤](references/first-title.md)用 `request.py` 的 `caption` 查询，核实 `CAPTION_READY` 身份、输入与旧值，再发一次写入并检查 `READ_BACK`。字体和多行标签见[排版](references/native.md)。
- 字号、数值与位置按[公开控件](references/controls.md)处理，保留内部 Follower 和已有驱动。需要动画时看[时间坐标与关键帧](references/keys.md)。转场、普通花字或宏见[按类型插入](references/insert.md)。

重读轨道、时长和相邻镜头，用 `timeline_frames` 对照进出场、字形和遮挡。超时先查实例，手动通道需确认实际执行结果。
