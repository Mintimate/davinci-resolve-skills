# 对齐替代轨并防止双声

以下例子假定项目 `Demo`、时间线 `Cut`。A1 是完整旁白，A2 是音乐，A3 是独立响指。仅在实际结构相符时使用对应编号。下例的新 WAV 已含完整旁白和音乐，没有响指，起点与整片相同。

## 先查，后写

1. 用 `get_resolve_state` 确认项目、时间线、起点和时长。逐轨检查。写下原来启用的 A 轨、各轨是否含别的声音、已有总线处理和用户希望保留的声音。检查混音器中的独奏、总线输出与轨道声道映射。
2. 用 `manage_timelines({"action":"list"})` 找可用的新名字，调用 `manage_timelines({"action":"duplicate","name":"Cut","new_name":"Cut_work"})`，再调用 `manage_timelines({"action":"open","name":"Cut_work"})`。若已有明确指定的工作副本，直接核对它。确认当前项目和工作副本正确再继续。
3. 用 `import_media({"paths":["NEW_MIX_WAV"]})` 导入最终位置的新文件，检查实际返回的路径与 `media_pool_id`。短试听文件不能替代整条人声。
4. 若原来只有三条音轨，新文件是立体声，可调用 `set_tracks({"add":[{"track_type":"audio","sub_type":"stereo"}]})`。核对新增轨号、声道和空闲范围。单声道人声使用适配的轨型。
5. 将下列参数交给 `append_clips`，替换媒体 ID 和实际轨号。整片起点用相对秒数 0，即便达芬奇时间线起始码非零也一样。若只替代独立片段，按原片段位置设置 `record_seconds`，按新文件内容设置 `in_seconds` 及 `duration_seconds`。

```json
{
  "timeline": "Cut_work",
  "clips": [
    {"media_pool_id": "NEW_MEDIA_ID", "media": "audio", "track": 4, "record_seconds": 0}
  ]
}
```

6. 看 `warnings`，检查返回的实际轨号、起止位置和时长，再用 `get_resolve_state({"include_clips":true,"track_type":"audio","track_index":4})` 复核。若失败、部分成功或落点有误，先让新轨静音，检查已插入内容，勿直接重试。确认当前工作副本后才切换音轨，`set_tracks` 作用于当前时间线。

## 确定该静音哪条

| 加入的内容 | 工作副本中的操作 |
|---|---|
| 只含替代旁白 | 只静音旧旁白，音乐和独立响指保留。 |
| 含旁白和音乐 | 静音对应旧旁白和旧音乐，保留单独的响指。 |
| 已包含全部声音的总混 | 静音总混已覆盖的原轨，包括重复响指。 |
| 仅补几秒或原轨混有其他声音 | 不要整轨静音。在副本中用 Fairlight 自动化只切换受影响的区间，或先按原长度重建完整分轨。 |

对应第二种情况，使用 `set_tracks` 的示例参数如下。

```json
{
  "changes": [
    {"track_type": "audio", "index": 1, "enabled": false},
    {"track_type": "audio", "index": 2, "enabled": false},
    {"track_type": "audio", "index": 4, "enabled": true}
  ]
}
```

检查每项 `actual`、`ok`、`mismatched`。工具没有报告启用状态时，若可运行 `run_lua`，传入下方只读代码作为 `code` 字段复核。若无该能力，使用混音器检查。

```lua
local p, t = rp.project(), rp.timeline()
assert(p:GetName() == "Demo" and t:GetName() == "Cut_work")
local result = {}
for i = 1, t:GetTrackCount("audio") do
    result[i] = {index=i, enabled=t:GetIsTrackEnabled("audio", i)}
end
return result
```

对比前、中、尾三段，特别听开口、呼吸、响指和音乐尾部。检查总线是否再次叠加降噪或压缩。输出后复测，若出现回声、提前截尾或静音，先还原记录的轨道状态、关闭新轨，也可切回原时间线。不要删除旧素材。
