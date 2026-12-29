---
name: resolve-audio
description: 达芬奇口播、配乐与拟音混音，定位口型偏移、双声和瞬态丢失。
metadata:
  author: Mintimate
---

# 口播与混音

用 `probe_media` 和轨道状态分清干声、按剪点排好的人声、音乐、同期声和总混。先听原声和用户指出的位置。只改画面时保留声音，避免给已有总混再铺同一份配乐。

- [多版试听](references/listen.md#短样与多版对比)先对齐同一句，听改动附近 6–12 秒，复用相同 `preview_id` 的结论。通听时连续覆盖并记录范围。可用 `measure_loudness` 测整轨，[人声和音乐分轨处理](references/listen.md#独立音轨)后再试听。
- 查安静、突响或响指等事件，按[测量与试听](references/listen.md)结合 LUFS、真峰值和原速回听。短促高频峰只作候选。
- 做独立试听时，可用 `mix_audio` 试音乐避让，或局部保护原声。试听合适后再按[替代轨](references/replace.md)回填工作副本，检查只保留一份可闻声音。
- 主麦、口型和导出偏移见[分段同步](references/sync.md)。原音需不变时核对 `same_audio_payload`、起点、时长、采样率、声道和动作。

以下为可选命令，`--cue` 是距所选音轨开头的秒数。

```sh
python3 scripts/audio.py preview voice.wav sample.wav --start 12
python3 scripts/audio.py measure voice.wav --cue 2.5
python3 scripts/audio.py enhance voice.wav candidate.wav --cue 2.5
python3 scripts/audio.py compare before.mp4 after.mp4 --cue 2.5
```
