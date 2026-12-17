# 生成分层动效

从技能目录运行 `python3 scripts/render.py --help` 查看参数。输出至持久媒体目录，使用新的 MOV 文件名。先以同宽高比和同帧率做低分辨率预览，定稿按时间线原尺寸重做。字体文件名示例需换成当地可用的字体。

## 三种布局

**讲者条**。先展开色块，再依次滑入名字和身份，阅读时停止移动，末尾滑出。

```sh
python3 scripts/render.py host.mov --style lower --title "讲者" --subtitle "本节导览" --font "CJK.ttf" --frames 120 --fps 30
```

**说明页**。标题、两至三条短句逐步进入，当前行高亮，旧行留在原位。全屏说明页中间帧会完全遮住低轨，应置于需保留的角标和字幕下方。

```sh
python3 scripts/render.py steps.mov --style card --title "数据迁移" --item "先导出本地副本" --item "再核对记录条数" --font "CJK.ttf" --fps 60 --frames 480 --size 3840x2160 --cue 42 --cue 210 --codec prores
```

**流程图**。节点随连接线依次点亮。对话中先确认节点和方向，不能自行添加用户没说过的动作或数据。

```sh
python3 scripts/render.py diagram.mov --style flow --title "Data flow" --item "Browser" --item "Service" --item "Database" --fps 30000/1001 --frames 180 --cue 18 --cue 55 --cue 96
```

## 帧数与参数

- `--frames` 填 E − S。例中 S = 90、E = 240，生成 150 帧，尾帧是 239。时间线的起始时码不加进 S。分数帧率直接传分数，按 Resolve 读回的实际帧率检查。
- `--cue` 是每一行或每个节点**开始出现**的局部帧。按旁白起帧减 S，必要时提前几帧。每项一个，严格递增。不传则自动错峰。出入场各约 0.4 秒，短片段自动缩短，脚本拒绝装不下基本进退场的时间。若剪点前来不及读完，先缩短文案或减少节点。
- `--start` 与 `--track` 一起用才生成 MCP 参数。可加 `--timeline Cut_work` 在 `append_clips` 中指定已经确认的工作副本，省略时脚本会提示核对当前时间线。`timeline_frames` 还包含紧邻的前后帧（例如 89 和 240）。S 为 0 时自动跳过前一帧。脚本无法知道时间线总长，调用前去掉大于等于总帧数的位置。默认英文样例可用常见系统字体。出现缺字方框时换支持目标语言的 TTF 或 OTF，重新生成并验图。首尾透明，单行太长会失败。
- 默认 `qtrle` 使用 ARGB。可选 `prores` 用 ProRes 4444 和 BT.709 视频范围，更适合渐变和半透明边缘。两条路径都从直通 Alpha 输出，对应 Resolve 素材属性的 Straight。在编辑软件中检查实际解码结果，特别关注半透明边缘。用 `ffmpeg -encoders` 确认本机包含 `qtrle` 或 `prores_ks`。
- 每次生成会核对帧率、尺寸、帧数、音轨数量及抽小后的逐帧透明度。生成过程需要临时空间，预留约两份成品容量。透明度检查不能替代在实际画面上核对颜色、错字、遮挡和节奏。

需自定义计数翻牌或日历标注时，复制脚本后改 `painter()` 的局部绘制。每帧根据局部帧号计算位置，最终数值和强调的时间点均取自用户内容。渲染多版本时保留文本、字体选择、起帧、时长和生成参数，便于下一轮复现。
