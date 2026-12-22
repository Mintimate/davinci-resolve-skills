# 先短试，再按要求输出

下例假设 60 fps、3840 × 2160、片内 10 秒起。使用服务端真实支持的编码名。只传本机可写绝对目录，并把文件主名换成唯一的新名称。在同一个变量里保存任务 ID，避免把其他任务的完成状态当成本次结果。

## 短试

先读 `render_status({"wait_seconds":0})`。输出路径未占用时，给 `queue_render` 传：

```json
{"target_dir":"OUTPUT_DIR","custom_name":"motion_check_01","format":"mp4","codec":"H264","width":3840,"height":2160,"start_seconds":10,"end_seconds":16,"export_audio":true,"start":false}
```

预期约 6 秒，以实际 MarkIn、MarkOut 和导出帧数核对端点。小片必须能看到文字入场、主体动作、遮挡层及切点。无声图层可独立试验，有对白的成片要查声音。

## 从头到尾

在交付页选整个时间线。若上次试片留下标记，先记录用户原有入出点，只撤销本次临时范围。重新查询剪辑页或交付页的入点、出点与全长。不要用局部的时长当作全片。

```json
{"target_dir":"OUTPUT_DIR","custom_name":"full_01","format":"mp4","codec":"H264","width":3840,"height":2160,"export_audio":true,"start":false}
```

在 [Mintimate 的 resolve-pilot](https://github.com/Mintimate/davinci-resolve-mcp-free) 中，省略 `preset` 会加载 `H.264 Master`。需沿用当前设置时，先确认客户端允许透传 `preset=null`，并省略不需要的覆盖字段。不能传空值时在交付页手动核对。加载预设、换编码或硬件编码器可能重置画幅、关键帧和色彩设置。短试后确认。工具缺少帧率或 GOP 字段时不要杜撰参数，改在交付页设置并抽检真实输出。导出分辨率、素材原生分辨率、平均码率和可随机解码的间距各自独立。

## 核对队列和交付页

`queue_render` 的 `settings` 描述已添加的任务。`reset` 描述提交后尝试把交付页尺寸和帧率设回时间线，并在可读取时恢复格式与编码。核对 `settings_ok`、`format_ok` 及警告。自定义导出尺寸可能需要手动恢复，不能据此认定先前所有选项都已还原。

默认保留队列。只有明确要求立即启动并在成功后清理本次新任务、且客户端超时允许超过 630 秒时，才同时传 `start=true` 和 `cleanup_after_render=true`。核对 `render_status`、`job_deleted` 和输出文件。若未启动、渲染失败、取消或超时，先按任务 ID 查队列，保留其他任务，不重复提交。

## 启动一条已经存在的任务

从队列结果获取 ID。若当前界面和工具不能安全选择单个任务，请在交付页只选这条任务并检查按钮含义。避免点击渲染全部。能运行 Lua 时，可将以下内容通过 `run_lua.code` 发送。替换项目、时间线、ID、目录、文件及预期参数。示例只适用于新建、确认尚未启动的全片任务。局部试片必须改为相应的绝对入点和预期末帧。遇到未知字段时停止自动操作，改为手动核对。

```lua
local id, dir, file = "JOB_ID", "OUTPUT_DIR", "full_01.mp4"
local p, t = rp.project(), rp.timeline()
assert(p:GetName()=="Demo" and t:GetName()=="Cut_work")
assert(not p:IsRenderingInProgress() and id~="JOB_ID" and dir~="OUTPUT_DIR")
local target
for _, job in ipairs(p:GetRenderJobList()) do
  if job.JobId == id then target = job end
end
assert(target and target.TimelineName == t:GetName())
assert(target.TargetDir == dir and target.OutputFilename == file)
assert(target.IsExportVideo and target.IsExportAudio)
assert(target.FormatWidth==3840 and target.FormatHeight==2160 and tonumber(target.FrameRate)==60)
assert(target.MarkIn==t:GetStartFrame())
local last=t:GetEndFrame()
assert(target.MarkOut==last-1 or target.MarkOut==last)
local status = p:GetRenderJobStatus(id)
assert(status and status.JobStatus=="Ready", "CHECK_STATUS_IN_QUEUE")
return {job=id, started=p:StartRendering(id)}
```

部分版本整片任务的 MarkOut 显示为时间线尾边界，有的显示最后一帧。试片确认并逐个校验最终帧数。脚本没有文件覆盖保护能力，执行前用本机文件工具再次核对目标不存在。队列返回与预期不符时，不要调用无参数的 `StartRendering()`。

## 短 GOP 怎么选

把 60 fps、每 8 帧一个关键帧当作拖动响应测试的一种组合，和 30 帧间隔的短试片对比。更密的关键帧可能增大文件，也可能放大服装暗部的周期性纹理变化。检查导出像素、音频同步和目标播放器寻址。保留平台要求或用户指定的参数。顺播时光标缺少中间位置仍需修画面。
