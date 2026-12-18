# 按同一份帧表调整字幕和章节

适用于一条已对齐的恒定帧率正文及其 UTF-8 单轨 SRT。先从实际文件读取源帧数与帧率，填入计划。帧率应使用整数或精确分数字符串。脚本在技能目录运行，使用 Python 3.10+。写入新的输出目录，不打开达芬奇。

将下列示例保存为 `plan.json`。旧正文 300 帧，先插入 84 帧片头，输出 384 帧。源章节使用**插入前**的帧号，不要预先加 84。

```json
{
  "fps": "30000/1001",
  "source_frames": 300,
  "intro_frames": 84,
  "intro_title": "片头",
  "chapters": [{"frame": 0, "title": "访谈"}, {"frame": 180, "title": "建议"}]
}
```

```sh
python3 scripts/retime.py plan.json --srt before.srt --out review
```

- 输出 `mapping.json`、`captions.srt`，提供章节时还有 `chapters.txt` 和 `chapters.ffmeta`。只需字幕时可省略两个标题字段 `intro_title` 与 `chapters`。只需章节时省略 `--srt`。没有时间线输出时，仅按映射表准备旁挂文件。
- 需要删段或重排时，可以在计划里增加 `"keep": [[180,300],[0,120]]`。按数组顺序拼接，每对数字是源相对帧区间，允许刻意复用。示例得到 324 帧。字幕先与保留区间相交，映射后按新顺序编号。`review_split_cues` 是原 SRT 文件中的条目顺序，从 1 算。它们仅裁了时间，务必按听到的语句修正文案。检查被删的条数、`removed_chapter_frames`，需要补章时调整计划。若要章节，首个输出章节必须从 0 开始。
- 时间按帧计算，最后才四舍五入为毫秒。84 帧约为 2.803 秒，不能给每条字幕固定加 2803 毫秒。按实际帧率复核，不能对 30000/1001 使用 29.97 作精确比较。

## 可选的片头插入

只有在保持全部正文顺序和长度时，才能同时输出 `timeline.fcpxml`。在上一条命令基础上使用另一个空闲目录。

```sh
python3 scripts/retime.py plan.json --srt before.srt --out with-intro --fcpxml before.fcpxml --intro opener.mov --timeline Interview_v2
```

- 只支持单工程、单序列、主线由连续等速 asset-clip 或 gap 组成的本地 FCPXML 1.8 或 1.10。需要 ffprobe，片头须同尺寸、同帧率、零时码且只有一条视频和至多一条同步音频。静音片头要另配音效。含变速或原生转场、复合序列、离线源时转到达芬奇副本操作。
- 仅平移主线 offset，源 start 和挂接的音频、图层、原有标记的父级局部坐标保持不变。脚本不重绘旧版烧录字幕或进度条，不会把新的章节名单回写到所有原有标记。若新增字幕与章节覆盖了原版本，应单独替换旧层，重新核对节目总长。
- `imported=false` 表示仅输出文件。导入新时间线后核实新总帧数、片头尾帧、第一句对白、旧版中间和结尾的同步点。原片尾为第 299 帧时，新位置应为第 383 帧。多个版本的编辑点不相同时不能复用旧章节。

## 封装章节

先检查成片和计划时长。下例适用于一条视频、一个混音和已带画面字幕的源文件。使用新文件名，额外音轨和软字幕按目标另行映射。

```sh
ffmpeg -nostdin -n -i render.mp4 -f ffmetadata -i review/chapters.ffmeta -map 0:v:0 -map 0:a:0 -map_metadata 1 -map_chapters 1 -c copy -movflags +faststart final.mp4
ffprobe -v error -show_chapters -of json final.mp4
```

比对输出与 `mapping.json` 中每个标题及起点，允许半帧以内的容器取整。旧时间线有过增删时，不能拿旧片直接做 `--same-chapters` 对照。
