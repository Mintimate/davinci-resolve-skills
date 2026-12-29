# 原生渲染

先看工具参数。支持时用 `render_capabilities({"format":"mp4"})` 读取当前机器的编码器 ID。省略 `preset` 会加载默认的 `H.264 Master`。`keep_settings:true` 跳过预设，显式参数仍覆盖相应设置。

## 试渲

下例按 60 fps 试渲片内 [600,960)，共 360 帧。用可写绝对目录替换占位符。选择能覆盖运动、文字、拟音或暗场淡出的片段，按交付目标调整参数。

```json
{"target_dir":"OUTPUT_DIR","custom_name":"test_01","format":"mp4","codec":"H265","keep_settings":true,"width":3840,"height":2160,"export_audio":true,"start":false,"options":{"start_frame":600,"end_frame":960,"single_clip":true,"bitrate_kbps":80000,"profile":"Main10","export_subtitles":false}}
```

1. 比对 `requested`、`settings` 和 `mismatched`。检查输出、时间线、音频和范围。`unverified` 表示队列未给出的字段，按需从交付页或试片验证。不同机器对编码配置和多遍选项的支持可能不同。
2. 用 `start_render` 传 `job_id`、预期 `timeline` 与绝对 `output`，只启动这一条。用 `render_status({"job_id":"JOB_ID","wait_seconds":30})` 读进度。`done` 包括失败和取消，确认 `succeeded=true` 才验片。若任务丢失、未启动或超时，查目标与队列再决定下一步。
3. 整片沿用核实过的配置和新文件名，去掉帧范围与秒范围。核对整条时间线长度、单文件模式和实际输出帧数。记录交付路径及原始文件摘要，恢复本次临时设置。

省略 `job_id` 时，`done=true` 只说明队列空闲，空队列和未启动任务也会返回这个值。

旧版可用 `start_seconds`、`end_seconds` 试渲，在交付页核对自定义设置，按[单任务启动](start-lua.md)操作。没有按 ID 查询时，按返回的任务列表匹配同一 ID。

## 核对队列和交付页

`queue_render` 的 `settings` 描述已添加的任务。`reset` 描述提交后尝试把交付页尺寸和帧率设回时间线，并在可读取时恢复格式与编码。核对 `settings_ok`、`format_ok` 及警告。自定义导出尺寸可能需要手动恢复，不能据此认定先前所有选项都已还原。

默认保留队列。只有明确要求立即启动并在成功后清理本次新任务、且客户端超时允许超过 630 秒时，才同时传 `start=true` 和 `cleanup_after_render=true`。核对 `render_status`、`job_deleted` 和输出文件。若未启动、渲染失败、取消或超时，先按任务 ID 查队列，保留其他任务，不重复提交。

## 短 GOP 怎么选

把 60 fps、每 8 帧一个关键帧当作拖动响应测试的一种组合，和 30 帧间隔的短试片对比。更密的关键帧可能增大文件，也可能放大服装暗部的周期性纹理变化。检查导出像素、音频同步和目标播放器寻址。保留平台要求或用户指定的参数。顺播时光标缺少中间位置仍需修画面。
