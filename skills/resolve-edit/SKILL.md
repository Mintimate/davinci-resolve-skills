---
name: resolve-edit
description: 用 DaVinci Resolve MCP 剪辑或修补时间线，预演片段移动或多轨平移、原位换视频、保留转场与时长、隐藏错误调色层、修正录屏错位。适用于已有剪辑上的精准落位与回读。编辑 Fusion 模板内部文字请用 resolve-fusion-templates。
metadata:
  author: Mintimate
---

# 对齐时间线和素材

本技能处理已有时间线的落位、替换和移动。只有原片时用 `resolve-rough-cut`，在节目开头新增时长用 `resolve-captions`。不要用 `append --free` 冒充整体后移。

以 resolve-pilot 为例。首次调用 `resolve_pilot_status({})`。先确认读写通道、当前工程和原片的工作副本。没有副本先用 `resolve-session` 的步骤。只检查时不要复制或写入。

1. 读 `get_resolve_state({"include_clips":true,"track_type":"video","track_index":3})`，逐轨检查目标附近。核实片段名、来源、起帧、帧数、轨道开关及上方遮挡。先用 `timeline_frames` 看画面。空隙以实际位置判断。
2. **选一种方法**。在空轨增加图层用 `append_clips`。移动已有片段先看[移动预演](references/cuts.md#移动预演)，无需重新导入。原位等长替换用备选镜头。关掉调色或改变构图见 [轨道与剪点](references/cuts.md)。若要改模板里的控件，查看 `resolve-fusion-templates`。
3. 需要新素材时，用 `import_media({"bin":"Motion","paths":["LOCAL_MOV"]})` 导入允许使用的素材，先将 LOCAL_MOV 换为本机绝对路径。检查成功项、帧率、帧数、实际路径和 `media_pool_id`，拒绝离线素材或错版本。静帧与不同帧率片段要先确认持续时间处理方式。
4. 可直接按下方示例准备请求。需要自动换算帧号时，可选用 [精确落位工具](references/placement.md)。写之前打开 `open_page({"page":"edit"})` 并再次检查副本名。每次只发一个请求，出现部分成功先查现场。
5. 比较前后总长度、该段起止、原上下层和左右剪点。用 `timeline_frames` 看前一帧、首帧、中间、尾帧、后一帧。首尾透明的图层还要检查进入后与退出前。再听声音是否跟动作对齐。

省略 `record_seconds` 时，[Mintimate 的 resolve-pilot](https://github.com/Mintimate/davinci-resolve-mcp-free) 会接在目标轨最后一个片段之后。混合帧率使同轨连续镜头出现一帧空隙时，若工具支持，可在 `append_clips` 的顶层加 `close_gaps=true`。只对同批次同轨、请求时间相邻的镜头按实际尾帧衔接。保留有意间隔和固定对词落点时关闭此项。

## 转场和叠加层

先分清同轨两镜头切换、卡片单边转场和单独的覆盖素材。使用 `resolve-template-library` 的 `scripts/cue.py` 对照实际剪点与上层片段。章节卡入场和退出是两个不同剪点。参考中已有手调实例时，先记录轨道、落点、名称、时长和对齐方式，保留供对照。不要用同一 MediaIn 接两个输入模拟 A/B，也不要把叠加影片报告为剪辑页转场。

## 直接调用 MCP 的例子

以 60 fps 副本为例，V3 的 [600,780) 已确认空闲且在时间线范围内。把 `MEDIA_ID` 换成同帧率素材的真实 ID。只取素材开头 180 帧视频。向 `append_clips` 传入下列参数，检查实际位置与 `warnings`。用 `timeline_frames` 核对 599、600、690、779、780 帧，剔除越界帧。原位替换已有片段时改用备选镜头，不能照搬此例。

```json
{"timeline":"Cut_work","clips":[{"media_pool_id":"MEDIA_ID","media":"video","track":3,"in_seconds":0,"record_seconds":10,"duration_seconds":3}]}
```

## 坐标速查

- 随时说明单位。轨号从 1 开始，`set_clip_properties.indices` 沿用状态工具的 0 起片段索引。Lua 的数组和备选编号从 1 开始，原生轨道列表还可能包含转场。
- 约定相对帧区间为 [S,E)，时长 N = E − S。播放器位置换秒后乘实际帧率。分数帧率用有理数。丢帧时间码按时间线换算，不能把显示的分号时间码直接当秒数。
- `timeline_frames.positions.frame` 从时间线首帧算。`append_clips.record_seconds` 是片内秒，`in_seconds` 是源素材秒。原生 `GetStart()` 返回绝对帧时需减 `GetStartFrame()`。不要重复加一小时。
