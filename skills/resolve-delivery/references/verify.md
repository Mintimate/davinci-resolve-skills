# 成片与章节核验

## 编码与直出

```sh
python3 scripts/verify.py output.mp4 --codec hevc --profile "Main 10" --pix-fmt yuv420p10le --sample-rate 48000 --subtitles 0 --requested-kbps 80000 --decode
```

`--requested-kbps` 只记录设置。实际平均视频码率见 `metrics.video_kbps`，仅在有明确下限时用 `--min-video-kbps`。静态录屏与高速动作可有很大差异。音轨结束时间差可能来自编码填充，需用参考音轨与口型另验同步。字幕流数为零也要检查有无烧录。

直出同时保留完整任务范围、成功回执和导出时的 SHA-256，交付时可用 `--sha256` 比对。文件摘要只能证明两次核验之间文件相同，编码器标签无法单独证明整片一次导出。

## 保留已有章节

仅当新旧时间线时长、编辑点和起点相同且章节仍然对应时沿用。若剪过时间，用实际标记重新生成章节。可按主机的 `export_chapters` 工具导出章节文字，先核对零点和顺序。文本清单与文件内可跳转章节是两份不同的产物。

假设新渲染文件包含一条需要保留的视频和一条已经混好的音轨，目标容器是 MP4。先检查输入流和目标路径，确认目录可写、新文件名未占用。以下命令只从旧片取章节，避免顺带移入旧注释和定位元数据。它不会携带额外音轨、数据轨或嵌入字幕。多语言音轨、字幕流与时间码需要根据目标逐一映射。

```sh
ffmpeg -nostdin -v error -n -i render.mp4 -i previous.mp4 -map 0:v:0 -map 0:a:0 -map_metadata:g -1 -map_chapters 1 -c copy -write_tmcd 0 -movflags +faststart final.mp4
python3 scripts/verify.py final.mp4 --same-video render.mp4 --same-audio render.mp4 --same-chapters previous.mp4 --decode
```

部分 FFmpeg 版本在清空元数据时也会清空章节标题。比对失败时不要交付空标题章节。用 `ffmpeg -v error -n -i previous.mp4 -f ffmetadata chapters.ffmeta` 导出后，检查并移除不应复制的元数据，仅保留格式签名、章节时间基、起止和标题。把整理过的文件作为第二路输入，改用 `-map_metadata 1 -map_chapters 1`，写入另一个新文件并复核。只要音轨首尾偏差超出容差，先查编码延时、编辑列表和采样起点，勿机械裁齐。

## 校验原则

- `--same-audio` 对照明确要求不变的音源。检查编码包、流起点、时长、采样率和声道数。包哈希相同也应抽听响指等同步点。完整重渲若有重新编码，包哈希可能不同，不能直接声称声音逐字节一致。
- `--same-video` 仅适合无损封装后的流核对，不能拿重新渲染过动效的成片与旧版逐包比较。
- `--chapters` 核对数量；`--same-chapters` 还要求旧片有章节，比较每段的标题、起点和结束。边界容差是半个平均视频帧。时间信息不足时按未通过处理。
- `--decode` 读到文件末尾。平均帧率通过不代表每帧间距正确。检查寻址和局部停顿时可使用 `resolve-qc`。
- 无硬字幕成片先检查字幕轨是否被烧录，再核对每种 SRT 的语言、编码、条数、时长和边界。没改时间线仍应抽查第一句、最后一句和长停顿。给外挂字幕使用与 MP4 相同的主名。
- 保存 DRT，确认依赖的源文件、字体、插件和新生成的图层仍可访问。不要把临时目录当长期媒体库。只交付授权的文件，用户没要求发布时停在本地。

## 本地检查

在技能目录运行，示例为 10 秒、60 fps、有声音的 UHD。按实际要求替换。只用 Python 标准库、FFmpeg 和 ffprobe。

```sh
python3 scripts/verify.py output.mp4 --size 3840x2160 --fps 60 --frames 600 --audio --decode
```

查看 `checks`。任一检查失败时命令返回非零。只有 `ok=true` 且所需检查项齐全才算通过。无条件运行时是 `info_only`，退出码为 0 但 `ok=null`，不可报告通过。分数帧率传实际值如 `30000/1001`。脚本不上传、不改写文件。
