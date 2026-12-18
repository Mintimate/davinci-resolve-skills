---
name: resolve-qc
description: 只读检查达芬奇时间线、录屏与导出成片。用于鼠标跳动、滚动不连贯、转场抢先露页、拖动卡顿、4K 清晰度、偏色、噪点和隐私检查，按时间点输出证据及修复建议。
metadata:
  author: Mintimate
---

# 先定位，再判断

只要求审片时不要改工程、重新发布或替换素材。优先确认用户指的是哪个文件、哪个播放器标签页和哪个时间点。抽检和逐帧全检要分开报告。

1. 只查本地成片时不必连接 Resolve。第一次连接先用 `resolve_pilot_status({})`。用 `probe_media({"path":"INPUT"})` 取得文件信息；工程用 `get_resolve_state({"include_clips":true,"track_type":"video","track_index":1})` 起步。INPUT 用本机绝对路径。
2. 先看异常点前后的原速运动，再逐帧看。示例以 60 fps，片内 10 秒为中心。用 `timeline_frames({"positions":[{"frame":598},{"frame":599},{"frame":600},{"frame":601},{"frame":602}],"width":640,"layout":"grid"})`。核对返回丢帧列表。成片用 `grab_frames` 或本地解码，别只看预览缓存。
3. 选择下方分支。每个点记录起止、帧号、实际看到的变化、对照证据和仍未知的原因。
4. 要求修复时，先在副本试一段，再比较画面位置、头尾衔接、手势、声音和遮挡。适合用 `resolve-edit` 执行。渲染后复查原问题位置及邻接帧。

## 可选的时间戳和鼠标分析

从本技能目录运行，依赖 Python 3、FFmpeg 与 ffprobe。

```sh
python3 scripts/inspect_video.py input.mp4
python3 scripts/inspect_video.py input.mp4 --roi 200,180,420,220 --start 570 --frames 90
```

- 第一条读视频包。先看 `cadence_status`、`missing_pts`、`non_increasing_dts` 与 `step_histogram`。`irregular_steps` 是偏离平均帧距的次数，不能当作丢帧数。若提示 `review_vfr_or_timestamps`，先按[显示时间复核](references/diagnose.md#显示时间与变帧率)。包数未必等于解码帧数，关键包标志也不能证明每处都可独立解码。
- 第二条对相对帧 570 起的 90 帧做局部亮度变化统计。矩形为左上角 x,y,宽,高，按实际动作区替换。避开进度条、弹幕和背景动画。没看见鼠标先别选区。脚本基于普通恒定帧率视频。变量 `--delta` 和 `--pixels` 是候选阈值，不是质量标准。
- `quiet_then_change` 仅表示静止后突变。对照 `before_frame` 和前一帧，确认同一光标在同一页面的两个位置。悬停阅读、图标变成手形、输入光标闪烁和硬切不等于掉帧。详见 [审片分支](references/diagnose.md)。

## 画质与声音

检查 4K 来源、发绿、服装与皮肤噪点、过早切页、用输出文件复查或线上抽看，按 [审片分支](references/diagnose.md) 走。声音问题用 `resolve-audio` 的测量与试听路径。
