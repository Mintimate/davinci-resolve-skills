---
name: resolve-fusion-recipes
description: 在已确认的可编辑 Fusion 标题或合成中，用原生关键帧实现 Text+ 逐字显示、位置缓入停留、数值渐变。按片段帧号生成 resolve-pilot MCP 写键与验图参数，保留节点可编辑性。需要找模板、改静态文案或导出透明影片时另选相应操作。
metadata:
  author: Mintimate
---

# 从已有控件制作 Fusion 动画

## 先认对象

- 首次连接调用 `resolve_pilot_status({})`，检查本机是否有 `keyframe_fusion` 和 `timeline_frames`。手动通道须等操作者实际执行并取得结果。只要方案就停在生成参数。
- 例中项目 Demo，原时间线 Cut，已验证的工作副本 Cut_work。使用 `get_resolve_state({"include_clips":true,"track_type":"video","track_index":2})` 确认当前项目、工作副本、帧率、目标轨、片段名、起点、长度与 0 起算索引。实际轨号替换示例中的 2。没有副本时先备份并复制，参见 `resolve-session`。
- 确认片段直接暴露一个合成。读取节点实例名、注册类型和输入 ID、类型、旧值、现有驱动。可用 `resolve-fusion-templates` 的只读探查或 Fusion 检查器。已有关键帧、表达式、修改器、连接、共享实例或状态不明时，保留原动画。在副本增设独立节点后再探查，或转入检查器。
- 从效果库加入的标题和 Fusion Composition 可用下方脚本。特效、转场、复合片段和普通视频先看[节点与对象分流](references/nodes.md)。

## 一次只做一个输入

1. 读[三种参数配方](references/recipes.md)，选一段 JSON，换成当前实例的实测值。在本技能目录运行 `python3 scripts/recipe.py`，从标准输入传入 JSON。脚本只在本地计算，不读取工程。
2. 先将输出的 `timeline_frames` 对象传给同名工具，保存改前参照。检查 `check.range` 与 `check.local_key_frames`。把 `from` 与原值对照，确认不会让画面瞬跳。
3. 获准编辑后重读工作副本、片段索引、时长及驱动状态。确认未变，才将输出的 `keyframe_fusion` 对象作为同名工具的参数发送一次。工具操作当前时间线，不接收工程名或时间线名。不要传整个输出。
4. 核实 `ok`、`mismatched` 和实际键值。再用同一组 `timeline_frames` 比较进出动作、停留、前后镜头与可读性，核对漏帧和异常重复帧。回读通过仍要看实际出画。超时先核对当前曲线，勿直接重试或使用 `clear:true`。
