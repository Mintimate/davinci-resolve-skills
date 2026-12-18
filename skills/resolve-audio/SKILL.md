---
name: resolve-audio
description: 用 DaVinci Resolve 和 resolve-pilot MCP 检查与改善口播、配乐和响指等短音效。适用于响度测量、保留同期声、音乐避让、替换音轨、防双声及验证视频改版后原声是否一致。
metadata:
  author: Mintimate
---

# 达芬奇口播与混音

先确定用户要检查、改善还是保持原音。示例使用 `Demo` 项目、`Cut` 时间线和 `Cut_work` 副本。按实际名称执行，调用前检查当前 MCP 工具参数。

| 用户目标 | 最短路线 |
|---|---|
| 只查问题 | 读音轨 → 测量 → 听异常点。保持工程不变。 |
| 只改画面，保留声音 | 跳过增强和归一化，直接比较旧、新成片。 |
| 让人声清楚，保留响指 | 用单独的人声轨做一版局部保护的试听，比较再回填。 |
| 给人声配乐 | 用独立声音文件试混，已有混音先确认配乐是否已经包含。 |

## 1. 先辨认信号

- 会话首次使用先调用 `resolve_pilot_status({})`。在 `manual` 通道可先检查本地文件，未在达芬奇执行的步骤标明待执行。
- 调用 `probe_media({"path":"INPUT"})`。将 `INPUT` 换成实际绝对路径。工程中用 `get_resolve_state({"include_clips":true,"track_type":"audio","track_index":1})` 逐轨核对来源、起点、长度、静音和轨道用途。
- 区分原始长录音、已经按剪点排好的人声、音乐床和总混。带删减的时间线不能直接换成原始长录音。缺少干声时，只对现有混音做测量和试听，别给它再铺同一首配乐。

## 2. 测量并保留参照

先按[测量与试听](references/listen.md)调用 `analyze_quality`，检查静音、突响和过轻片段，回听候选处与动作前后。需要试混时直接用第 3 步的 `mix_audio`。相对音量检测无法代替 LUFS、真峰测量或瞬态对齐。

以下本地命令均为可选项，在技能目录运行，依赖 Python 3 标准库、FFmpeg 与 ffprobe。文件名换为本机路径。示例中 `2.5` 是指定音轨相对开头的事件秒数，无需定位时去掉 `--cue`。

```sh
python3 scripts/audio.py measure voice.wav --cue 2.5
```

读取 `integrated_lufs`、`true_peak_dbtp`、`range_lu` 和声道数。异常段检查、音乐避让、等响度试听和数值解释见 [测量与试听](references/listen.md)。

## 3. 只走需要的一条处理路径

- **可选的局部保护**　先对人声试用 `python3 scripts/audio.py enhance voice.wav candidate.wav --cue 2.5`。输出独立 48 kHz 浮点 WAV，指定事件前后各 80 毫秒保留原声。原声已满意时跳过。
- **人声和配乐一起混**　按 [混音示例](references/listen.md) 调用 `mix_audio`，先用代表性片段评估。此工具生成新文件，不能直接在时间线上改推子。它会处理整体响度，需重新核对短音效。
- **回填工程**　确认试听合适且任务包含剪辑后，按 [对齐替代轨](references/replace.md) 操作。新轨与其覆盖的旧声音只保留一份可闻。任务只要试听时交付试听文件即可。

## 4. 用导出文件复核

先用 `probe_media` 核对两份成片的音轨与时长，回听相同片段。若有下方工具可进一步比较音频数据。只试听过时不能声称音轨完全相同。

```sh
python3 scripts/audio.py compare before.mp4 after.mp4 --cue 2.5
```

比较声道、起始时间、时长和瞬态位置。要求原音不变时同时看 `same_audio_payload`。明确报告已测的文件、听到的变化、响指是否与手势同步、是否有双声和未核对项。不能试听时只报告检测值。
