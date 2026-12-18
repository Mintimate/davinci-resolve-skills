# 用已有成片输出 1080p 轻量版

用户只要求转码时，不新建工程或提交达芬奇渲染。先确定输入版本、输出位置、播放设备和大小目标。检查 `ffprobe` 的视频流、旋转、帧率、色彩、时长、声道、字幕及章节。下例适用于 16∶9 横屏、SDR、单音轨、画面已有字幕的成片。其他比例保留原比例，不能随意拉伸；有额外音轨、独立字幕或 HDR 时先决定交付映射。

从技能目录运行，替换环境变量为真实本地路径。先用代表性运动、最小字幕和暗部试压几秒，根据画质和平均码率选择。目标大小严格时按时长预估总比特率，预留音频和容器开销；CRF 不保证容量。

```sh
ffmpeg -nostdin -n -i "$MASTER" -map 0:v:0 -map 0:a:0 -map_chapters 0 -map_metadata:g -1 -vf "scale=1920:1080:flags=lanczos,setsar=1" -c:v libx265 -preset fast -crf 27 -pix_fmt yuv420p -tag:v hvc1 -g 120 -force_key_frames chapters -c:a aac -b:a 112k -movflags +faststart "$SMALL_MP4"
```

若播放器更适合 H.264，用 `-c:v libx264 -preset medium -crf 24` 并去掉 `-tag:v hvc1`。没有章节就略去 `-force_key_frames chapters`。帧率从源保留，不要硬设 30。`-g 120` 以帧为单位，实际寻址体验用播放器检查。

```sh
python3 scripts/verify.py "$SMALL_MP4" --size 1920x1080 --fps 30000/1001 --frames 51393 --audio --chapters 16 --same-chapters "$MASTER" --decode
```

帧率、帧数和章节数仅为示例，换成实测值。无章节时不用 `--same-chapters`。检查 `status=passed` 和所有要求的检查项。若标题丢失，按[章节核验](verify.md)改用筛过的 ffmetadata。重新编码后不要要求编码包哈希相同；另查时长、音画同步和实际体积。抽看开场、片中小字与结尾，保留 4K 原件。
