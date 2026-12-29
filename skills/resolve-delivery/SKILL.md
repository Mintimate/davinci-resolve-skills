---
name: resolve-delivery
description: 达芬奇试渲、整片直出、队列排错、成片验收及 FFmpeg 压缩。
metadata:
  author: Mintimate
---

# 达芬奇交付

先确认交付方式。**整片直出**保留达芬奇单次完整任务生成的文件，字幕与章节可另附。**无损重封装**核对音视频流。补渲拼接或外部转码要说明处理范围。用户指定直出时，失败后解决原因再整片重渲。

- 试渲或整片走[排队与核对](references/render.md)。核对工程、时间线、轨道、范围、空间与输出。先用新文件名排队，按 ID 启动和查询。同一任务超时后先查状态。只回传状态变化。若有 `reset`，核对交付页的恢复结果。
- 只查成片，直接做[交付校验](references/verify.md)。分开报告设置、实测、已检验项和缺口。先用拼图定位，疑点看原尺寸。复查开头、关键动作、剪点和淡出末帧，通听按顺序覆盖。
- 只压缩文件走[转码](references/compact.md)。已有工程保持原状。

本地可用 [verify.py](references/verify.md#本地检查)。核对检查项齐全且 `ok=true`，`info_only` 只列信息。
