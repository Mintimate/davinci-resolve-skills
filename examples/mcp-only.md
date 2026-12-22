# 只读说明，直接用 MCP

推荐先按[安装说明](../README.md#前置条件连接达芬奇-mcp)连接 [Mintimate 的 resolve-pilot](https://github.com/Mintimate/davinci-resolve-mcp-free)（`main`，`full`）。以下演练不调用本地辅助脚本。每次只发送一条工具请求，示例中的参数先按实际返回值替换。

## 只检查同名标题

1. 调用 `resolve_pilot_status({})` 和 `get_resolve_state({"include_clips":true,"track_type":"video","track_index":2})`。核对项目、时间线和目标轨。若为 `manual` 通道，不能直接用 `timeline_frames` 验图。先核对手动执行的结果，改用界面查看对应帧。
2. 将同名标题按片内起帧排序。假设第二个标题从 360 帧开始，持续 90 帧，查看 `timeline_frames({"positions":[{"frame":360},{"frame":405},{"frame":449}],"layout":"grid"})`。画面只能帮助定位，能否安全改字还要读控件。
3. 取目标片段在 V2 全轨的真实 `index`。用 `inspect_fusion` 先列节点，再按[控件探查](../skills/resolve-fusion-templates/references/controls.md)读取公开输入及驱动。缺工具时用文中的只读 Lua。只报告是否能改和判断依据。

## 在副本上加新标题

若用户要求新增标题，按[连接技能](../skills/resolve-session/SKILL.md)确认备份和工作副本。假定时间线为 30 fps，V3 的 [120,210) 可用，中文字体已经核实。向 `add_title` 传入以下参数。

```json
{"track":3,"text":"准备工作","font":"Noto Sans CJK SC","start_seconds":4,"duration_seconds":3,"animation":"slide_up","animation_seconds":0.4}
```

核对标题已放上 V3 且总长不变。用 `timeline_frames` 看 119、126、165、204 和 210 帧（先剔除越界帧）。这个方法会生成复合标题。若用户点名已安装的模板，先从[模板库](../skills/resolve-template-library/SKILL.md)匹配，再用 [`insert_fusion_template`](../skills/resolve-fusion-templates/references/native.md) 放置原生实例。

## 检查声音和交付

- 用 `measure_loudness` 读整体响度，`analyze_quality` 定位异常音量与静音，回听人声、配乐和短音效。需要试听混音时按[音频示例](../skills/resolve-audio/references/listen.md)生成独立输出。不要为检查而改轨道。
- 按[交付步骤](../skills/resolve-delivery/references/render.md)核实任务，完成后用 `probe_media` 和 `grab_frames` 检查实际文件。只抽帧就报告抽查，没做全片解码或音轨哈希比较就不声称通过。
