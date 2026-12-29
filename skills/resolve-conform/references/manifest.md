# 从定稿 SRT 生成剪辑表

在本技能目录运行。输入 SRT 编号为正整数，时间相对成片开头。素材路径相对配表，输出清单含绝对路径，放在工程私有目录。

```sh
python3 scripts/conform.py edit.json --srt voice.srt --out cut-02
```

假设 24 fps，两句台词，第二句时切到操作画面，音效晚 3 帧。示例的片长为 240 帧。

```json
{
  "project":"Demo","timeline":"Cut 02","fps":24,"duration_frames":240,
  "track_names":{"V1":"画面","A1":"口播","A2":"拟音"},
  "clips":[
    {"source":"voice.wav","track":"A1","cue":0,"until_cue":"end"},
    {"source":"speaker.mov","track":"V1","cue":0,"until_cue":2},
    {"source":"detail.mov","track":"V1","cue":2,"until_cue":"end","bin":"Shots"},
    {"source":"click.wav","track":"A2","cue":2,"offset_frames":3,"duration_frames":6}
  ],
  "chapters":[{"cue":0,"title":"开场"},{"cue":2,"title":"操作"}]
}
```

`cue:0` 表示节目开头。正数对应 SRT 编号。未给长度或结束锚点的镜头持续到该句结束。按源素材帧指定 `source_in_frame`，其余帧数均相对时间线。帧率可用 `"30000/1001"`。脚本检查范围、重叠和素材存在性，实际源长度与帧率还需探测。

`timeline.json` 交给 `build_timeline`。先用 `mode:"preview"`，确认新工程副本和目标后用 `create`。返回 `partial` 时读回同一时间线，只有缺失且无冲突才用 `resume`。另用 `captions.srt` 和 `chapters.json` 处理字幕和章节。换录音后核对编号对应的台词，再用新目录重新生成。
