# 旧版单任务启动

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
