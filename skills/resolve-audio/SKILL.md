---
name: resolve-audio
description: 对比达芬奇多版配音，检查口播、配乐和响指的响度与同步。适用于短样试听、混音、替换音轨、防双声和保留原音。
metadata:
  author: Mintimate
---

# 达芬奇口播与混音

## 先定位再听

本地文件无需连接。首次连接用 `resolve_pilot_status({})`，`manual` 时区分本地检查和工程待执行项。用 `probe_media` 查文件。工程用 `get_resolve_state({"include_clips":true,"track_type":"audio","track_index":1})` 逐轨核实片段来源、偏移、静音、时长及用途。区分原录音、剪好的人声、音乐床和总混。勿用原长录音直接替换剪过的轨，勿给总混重复铺乐。

- 先用转录、剪点和[异常检测](references/listen.md#找位置)定位。测量全轨时保留本地报告，优先回传异常时间、响度和待核项。只查问题时保持工程不变。
- 多版配音先对齐同一句。每版先听改动附近约 6–12 秒，保留语气、停顿和动作前后。合并重叠区间，记下版本、时间、听感和未核项。`preview_id` 相同时沿用已听结论，避免每轮把整轨送入对话。需要通听时按顺序覆盖全片，记录进度，明确区分抽听和通听。
- 从技能目录运行下列可选命令，需要 Python 3、FFmpeg 和 ffprobe。`preview` 默认从所选音流的 `--start` 秒起截 8 秒到新文件。只将所需短样交给试听工具。生成文件不代表听过。详见[短样与多版对比](references/listen.md#短样与多版对比)。

```sh
python3 scripts/audio.py preview voice.wav sample.wav --start 12
python3 scripts/audio.py measure voice.wav --cue 2.5
```

## 按目标处理

有对应工具时，整体响度用 `measure_loudness`。要分别回填人声和配乐，用 [`prepare_dialogue_audio` 与 `prepare_music_audio`](references/listen.md#独立音轨)。需要保留短瞬态时先做局部试听。

- **只改画面**　保留原音，跳过增强与归一化。用 `python3 scripts/audio.py compare before.mp4 after.mp4 --cue 2.5` 比较声道、起点、时长、瞬态与 `same_audio_payload`。示例 `--cue` 是已定位的事件秒数，无事件时省略。[数值解释](references/listen.md#读脚本结果)
- **人声与响指**　仅对独立人声试 `python3 scripts/audio.py enhance voice.wav candidate.wav --cue 2.5`。生成独立 48 kHz 浮点 WAV，保护事件前后各 80 毫秒。原声满意则跳过。
- **配乐**　按[混音示例](references/listen.md#选择听感)调用 `mix_audio` 生成试混文件，复查归一化后的短音效。多话筒先核对[声道与延迟](references/listen.md#多段访谈与延迟)。
- **回填**　只要试听时交付文件即可。要改工程时按[对齐替代轨](references/replace.md)在副本操作。新旧声音只留一份可闻。

核对实际导出文件的音轨和时长，回听对应片段，对照手势、口型、双声与异常点。不能试听时只报检测值。仅听感相似不能证明音轨完全相同。
