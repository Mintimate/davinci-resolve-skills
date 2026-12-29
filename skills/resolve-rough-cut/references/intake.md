# 选源与时间基

以下命令从工作目录执行。路径均替换为用户提供的本地媒体。只在需要时启用已安装的工具。

```sh
ffprobe -v error -select_streams v:0 -show_entries stream=r_frame_rate,avg_frame_rate,time_base,duration,nb_frames,color_transfer,color_primaries:stream_tags=timecode -of json "$SOURCE"
```

标称帧率和平均帧率相差较大时，查实际 PTS 分布。可用 resolve-qc 的 inspect_video.py。源时间按播放秒定位，勿用包序号除以标称帧率。固定帧率转换只在目标工作流需要时进行。先看可用空间和编码器。以下例子针对单视频、单音频、同起点、已确认 SDR 的素材，目标为 30000/1001。输出到一个未占用的新路径。

```sh
ffmpeg -nostdin -n -i "$SOURCE" -map 0:v:0 -map 0:a:0 -vf fps=30000/1001 -c:v prores_ks -profile:v 1 -pix_fmt yuv422p10le -c:a pcm_s24le -ar 48000 work-cfr.mov
```

该中间格式占用空间较大。多音轨、旋转、不同音频起点或 HDR 需另行核实映射及转换。不能只更改帧率标签或改变播放速度。保留原件，记录原时码与副本零点。转换后重新检查显示间隔、声道、头中尾口型、总时长和画面。补出的重复帧不能恢复原来没有拍到的动作。

## 按两份转录顺序组装

用实际返回的 ID 替换示例。记录源别名、源秒区间、段号和取舍理由，验片看输出时间。

```text
plan_from_transcript({"transcript_id":"TRANSCRIPT_A","segment_indices":[2,3,4],"title":"Interview_v1"})
plan_from_transcript({"transcript_id":"TRANSCRIPT_B","segment_indices":[14,15,16,17,18,19],"append_to":"PLAN_ID"})
render_preview({"plan_id":"PLAN_ID","height":540,"wait_seconds":10})
```

## 显式剪辑表

仅在源起止已复核时把以下示例作为 `create_plan` 参数。每个 `source_path` 替换为实际本地绝对路径。源时间区间为左闭右开。

```json
{
  "title":"Interview_v1",
  "clips":[
    {"source_path":"SOURCE_A","in_seconds":2.4,"out_seconds":12.8,"rationale":"完整导语"},
    {"source_path":"SOURCE_B","in_seconds":21.6,"out_seconds":43.2,"rationale":"重录后的问答"}
  ]
}
```

输出时长应约为 32 秒。以返回的帧边界为准。外置配乐、已有画中画和旧字幕需要另行保留。导入前要验证计划使用的确是新副本，不能把副本的帧号直接用回 VFR 原件。
