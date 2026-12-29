---
name: resolve-qc
description: 只读检查达芬奇画面，定位卡顿、闪帧、模糊、偏色、隐私与素材缺失。
metadata:
  author: Mintimate
---

# 只读审片

确认版本、播放器和具体时间点。用 `probe_media` 核对本地成片，查时间线时用 `timeline_frames` 取问题前后帧并核对丢帧列表。先用 `layout="grid"` 拼图，疑点再取原尺寸。复用同版已核实结果，通检连续覆盖。先原速看动作，再逐帧比较。检查成片要从导出文件解码。

- 卡顿、变帧率、色偏、4K 来源和噪点见[审片分支](references/diagnose.md)。鼠标区域统计避开进度条、背景动画和硬切。`quiet_then_change` 只标出静止后突变，和时间戳异常分开报告。
- 动画分段入片、替换镜头核对见[逐帧比对](references/match.md)。音画问题分别看口型与参考音轨。

[时间戳和鼠标分析](references/diagnose.md#时间戳和鼠标分析)可检查帧间隔和局部亮度。按相对帧记录观察、对照、待核项和实际覆盖范围。要求修复时在副本试改，导出后再查问题区间与相邻帧。
