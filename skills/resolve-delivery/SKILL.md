---
name: resolve-delivery
description: 用 DaVinci Resolve MCP 试渲或整片渲染，选择交付设置、核实队列任务、保留音轨与章节、检查 4K60 成片和外挂字幕。适用于 FFmpeg 压缩已有成片、导出 1080p 轻量版和排查只导出入出点区间、提交失败、码率或关键帧不符。
metadata:
  author: Mintimate
---

# 达芬奇交付

如果只需将已有视频压缩成轻量版，直接走 [FFmpeg 转码与验收](references/compact.md)，无需打开工程或排队。新增片头或重排后的时间映射由 `resolve-captions` 处理。

区分试片、局部重渲和整片重渲。用户说“整体重新渲染”时，整条时间线通过达芬奇渲染。之后可以无损封装章节。用户只要求检查时，停在校验。

1. 首次连接用 `resolve_pilot_status({})`。用 `get_resolve_state({})`、`manage_timelines({"action":"list"})` 核对当前副本、实际分辨率、帧率、长度、在用音轨及字幕方式。用 `timeline_frames` 看改动点与衔接。
2. 打开 `open_page({"page":"deliver"})`，确认单个片段输出模式、渲染范围、音频总线、编码、色彩标签、字幕烧录和目标文件。核对空间和现有队列。使用新目录和文件名，避免覆盖。详见 [短试和整片](references/render.md)。
3. `queue_render` 先保留 `start:false`，默认不清理任务。检查 `reset` 对交付页设置的影响，核对实际任务的时间线、输出文件、画幅、声音与范围。已存在的任务不要再排队。用 [指定任务启动方法](references/render.md) 只启动核对过的任务。
4. 用 `render_status({"wait_seconds":30})` 追踪对应 job ID。渲染中等待后再查，只回传该任务状态变化、进度和错误。队列空闲、返回代码或文件开始增长都不等于完成。遇到失败、取消、任务消失或无进度，先读取状态与错误，查空间、离线媒体、弹窗和输出权限，不能无限重新提交。
5. 用 `probe_media` 核对实际输出的画幅、帧率、时长和音轨。成片用 `grab_frames` 拼图检查，疑点取原尺寸。在本地测量全轨，回听改动处和同步点。要求通听时连续覆盖全片。抽帧不能证明全片可解码。完整解码、时间戳和音轨一致性检查见[交付校验](references/verify.md)。复看成片的开头、中间、结尾和关键动作。交付新文件与备份，说明测试范围和限制。按开始时记录恢复工作页、临时轨道开关与临时渲染范围。

需要本地核验时用 [verify.py](references/verify.md#本地检查)。要求的检查项齐全且 `ok=true` 才算通过，`info_only` 只列信息。
