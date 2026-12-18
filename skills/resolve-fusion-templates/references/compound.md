# 仅在接受复合片段时使用

要直接选中标题或生成器改字时，先走[原生分轨放置](native.md)。

适用于用户允许建立临时工作时间线、允许复合片段，且当前服务支持 Lua 的情形。希望在工作副本的检查器中直接看到模板控件时，优先从效果库直接拖入副本的目标轨。此路线的模板在复合片段内部，修改时需要打开内部时间线。

1. 先按[原生试插](insert.md)在空白的 Title_scratch 上插入一个 Fusion 标题。确认只有这个标题，且工作副本 Cut_work 仍在。检查标题时长、透明背景和起止动画。需要变更长度，先在试验时间线把两端调整到计划时长，再检查关键帧。在这个阶段完成[控件修改](controls.md)。如果脚本要求提供可恢复的原时间线，则先复制一份仅含已插标题的试验时间线，在复制品上改字并将复制品名作为后续 scratch。
2. 读取 [wrap.lua](../scripts/wrap.lua)，只改开头的配置表。把全篇作为 `run_lua.code` 传入。首次用 `apply=false`，获取 `project_id`、`timeline_id`、`clip_id`、`title`、`duration`。验证这是刚才的单标题试验时间线。找不到工作副本、混有其他片段、规格不同或主机不支持时停下。
3. 确认复合片段名未使用。举例，90 帧的标题可能得到下方配置。标识和旧名只能使用上步回读值，普通字符串中的引号与反斜杠必须按 Lua 转义。若不确定转义方式，不直接拼接用户文案。

```lua
local q={project="Demo",scratch="Title_scratch",work="Cut_work",name="Chapter_01",
  apply=true,project_id="demo-id",timeline_id="scratch-id",clip_id="title-id",
  expected="Example title",duration=90}
```

4. 只在试验时间线上应用一次。核对 `wrapped=true`、`media_pool_id` 和帧数。回到工作副本，调用 `manage_timelines({"action":"open","name":"Cut_work"})`。读回工程、当前副本、V3 空闲范围和全片长度。若复合片段已存在，不再次包装。主机不接受该 ID 时保留试验时间线，改用界面放置。
5. 仅当两个时间线都是 30 fps、标题为 90 帧且 V3 的 [120,210) 可用时，按此示例向 `append_clips` 发送参数。把 MEDIA_ID 替换为上步返回值。

```json
{"timeline":"Cut_work","clips":[{"media_pool_id":"MEDIA_ID","media":"video","track":3,"record_seconds":4,"in_seconds":0,"duration_seconds":3}]}
```

6. 回读落点和长度，使用 `timeline_frames` 核实 119、120、127、165、202、209、210 帧，排除超出全片边界的位置。若遮住下层、文字无变化或时长不符，停止继续批量操作。不要删除临时时间线或共用媒体。复合片段可能被多个位置引用，今后修改前先核对共享关系。
