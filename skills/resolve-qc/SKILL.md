---
name: resolve-qc
description: 只读检查达芬奇时间线、录屏与导出成片。用于鼠标跳动、滚动不连贯、转场抢先露页、拖动卡顿、4K 清晰度、偏色、噪点和隐私检查，按时间点输出证据及修复建议。
metadata:
  author: Mintimate
---

# 先定位，再判断

只要求审片时不要改工程、重新发布或替换素材。优先确认用户指的是哪个文件、哪个播放器标签页和哪个时间点。首轮用小幅拼图定位，疑点再取原尺寸或局部。相同版本、相同位置沿用已核实的结果。音频先定位再听相邻短段。需要全检时按范围连续检查，分别报告抽检和全检。

1. 只查本地成片时不必连接 Resolve。第一次连接先用 `resolve_pilot_status({})`。用 `probe_media({"path":"INPUT"})` 取得文件信息；工程用 `get_resolve_state({"include_clips":true,"track_type":"video","track_index":1})` 起步。INPUT 用本机绝对路径。
2. 先看异常点前后的原速运动，再逐帧看。示例以 60 fps，片内 10 秒为中心。用 `timeline_frames({"positions":[{"frame":598},{"frame":599},{"frame":600},{"frame":601},{"frame":602}],"width":400,"layout":"grid"})`。核对返回丢帧列表。成片用 `grab_frames` 或本地解码，别只看预览缓存。
3. 选择下方分支。每个点记录起止、帧号、实际看到的变化、对照证据和仍未知的原因。
4. 要求修复时，先在副本试一段，再比较画面位置、头尾衔接、手势、声音和遮挡。适合用 `resolve-edit` 执行。渲染后复查原问题位置及邻接帧。

遇到帧间隔异常、鼠标跳动或滚动卡顿时用 [inspect_video.py](references/diagnose.md#时间戳和鼠标分析) 检查包时间和局部亮度。突变与帧距偏差只能定位疑点，需回看原画面判断。

## 画质与声音

检查 4K 来源、发绿、服装与皮肤噪点、过早切页、用输出文件复查或线上抽看，按 [审片分支](references/diagnose.md) 走。声音问题用 `resolve-audio` 的测量与试听路径。
