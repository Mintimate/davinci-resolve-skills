---
name: resolve-rough-cut
description: 从原片或文件夹建立达芬奇初剪，筛重录、按转录选段并预览或导入 FCPXML。
metadata:
  author: Mintimate
---

# 从原片到第一条时间线

1. 用 `probe_media` 或 `scan_folder` 盘点指定素材，用拼图看首中尾，分清原片、重录、同一事件的多个机位与参考片。时间戳不稳时看[变帧率与显式剪辑表](references/intake.md)，转录和剪辑使用同一份工作文件。
2. 用 `transcribe_audio` 分页读取，保留 `transcript_id` 和段号，只调取候选段及上下文。重叠试听区间合并，`scan_speech` 标出疑似重录和长停顿。回听上下句，保留完整问答与更正。以源别名、段号、源秒区间、取舍理由和待核项列选段表。只要计划时到此为止。
3. 用 `plan_from_transcript` 选择真实段号，多文件用 `append_to` 接入原计划。同步机位的对白只放一次。用 `render_preview` 检查剪口、吞字和跳音，`edit_plan` 修正。超时先 `get_plan`，预览运行中按回执续查。字幕跟随最终 `plan_id`。
4. `export_fcpxml` 后核对目标工程，`import_timeline` 传新名称与原计划 ID。检查 `plan_check`、帧率、源入点、剪点与总帧数，再抽看试听。超时先查同名时间线。离线时交付文件并说明导入状态。
