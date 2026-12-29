---
name: resolve-template-library
description: 检索达芬奇内置或第三方模板包，核实动态背景、转场余量和花字落点。
metadata:
  author: Mintimate
---

# 查找和试用模板

在效果库按分类搜索，核对完整显示名、包与预览。同名用分类和预览消歧。只查目录时停在候选清单。已有实例改参数走 `resolve-fusion-templates`。

- 有文件包时按[复用流程](references/reuse.md)只读检查。查本机可用 `python3 scripts/catalog.py --kind title --query "纸笺" --inspect`。文件 ID 用于复查，插入时用显示名。空结果、候选太多或分类未知时看[搜索范围](references/catalog.md)。
- 标题、生成器和片段效果按[类型试放](references/operation.md)。已核实显示名的 Fusion 模板优先用 `insert_fusion_template`。在核实过的副本上将动态背景放到透明标题下方。需要原生可编辑时检查实际对象与公开控件。
- 剪点转场核对同轨相邻 A/B 和两侧余量，先分清章节卡进场与退场。原声和花字时间见[落点检查](references/cue.md)。

用 `timeline_frames` 对比相同的边界与动作帧，报告实际位置、遮挡和可编辑性。来源时间线试插完成后还要核实目标副本。
