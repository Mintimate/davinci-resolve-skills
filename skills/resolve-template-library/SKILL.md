---
name: resolve-template-library
description: 在达芬奇效果库查找并使用已安装的动态背景、标题花字、彩虹等视频转场和片段效果。检索 Vicco 等第三方 .drfx、.zip、.setting 与宏，区分生成器、贴纸和标题，核对相邻 A/B、剪点余量与原声落点。在副本试用并验图，改公开参数时衔接 resolve-fusion-templates。
metadata:
  author: Mintimate
---

# 通用模板库

模板包、路径、工程标识、预览图和探针原始回执留在本地。对外示例只保留虚构名称、相对帧和必要的操作步骤。

**只问有哪些**，查到后停在第 1 步。**只要求试用**，在获准的试验时间线验图后停下。**要求应用**，选定一款就继续做到副本出画。**已经落轨只需改参数**，直接用 `resolve-fusion-templates` 探查实例。

## 1　确认分类和名称

先在剪辑页效果库选分类，再搜关键词、看预览，记下完整显示名。只有 MCP 时查工具列表是否支持模板检索。`scan_folder` 查的是媒体。也可在本技能目录运行下面一条只读命令，替换虚构关键词。

| 用户说 | 效果库 | 本机检索示例 |
|---|---|---|
| 动态背景 | 生成器 / Generators | `python3 scripts/catalog.py --kind generator --query "星幕"` |
| 彩虹类转场 | 视频转场 / Video Transitions | `python3 scripts/catalog.py --kind transition --query "彩虹"` |
| 可改字的花字 | 标题 / Titles | `python3 scripts/catalog.py --kind title --query "纸笺" --inspect` |

- **有包或文件**　按[文件复用](references/reuse.md)加 `--root`，核对分类、包和公开输入。仅在本机读取可信文件，不安装或执行模板附带脚本。
- **empty**　换用库中实际语言再搜，例如单独搜 `Rainbow`。多个空格分词要全部命中。检查[搜索范围](references/catalog.md)，未扫到文件仍可从效果库使用。
- **choose**　分类名和包名也能命中。用户要某类风格且允许代选，按预览选一款符合要求的继续。用户点名时按完整名称、分类和预览消歧，仍无法区分才请用户选择。
- **single**　必要时用 `python3 scripts/catalog.py --id LOCAL_ID` 复查，沿用相同根目录。插入用已核实的显示名，不能用文件 ID、包名或分类名。没有预览能力时可用用户明确提供的已安装名称做受控试插，再核对实际对象。

## 2　确认工作副本

使用 Resolve Pilot 时先调 `resolve_pilot_status({})`。用 `get_resolve_state({"include_clips":true,"track_type":"video","track_index":1})` 逐轨核对项目、时间线、帧率、总长、轨道锁和目标区间。写入前备份并确认工作副本。需要新副本时，确认名字空闲，调用 `manage_timelines({"action":"duplicate","name":"Cut","new_name":"Cut_work"})`，再用 `manage_timelines({"action":"open","name":"Cut_work"})` 打开并重读。记录改前画面。

## 3　只走匹配的一行

| 类型 | 实际操作 |
|---|---|
| generator / title | [试放一个实例](references/operation.md)。有界面直接拖到副本空轨。仅 MCP 时在独立空时间线试插，再用 `resolve-fusion-templates` 的 `references/native.md` 放到副本。动态背景放在透明标题下方 |
| transition | [在真实 A/B 剪点应用转场](references/operation.md)。先检查同轨相邻镜头和两侧余量。章节卡退场、花字对词先看[画面与原声对齐](references/cue.md) |
| effect | [片段效果](references/operation.md)，选择对应片段上的效果实例 |
| fusion / macro / composition | 在独立 Fusion 合成加载可信模板或宏，核对连线 |
| 其他或 unknown | 读[类型分流](references/catalog.md)，不猜插入方法 |

## 4　验收

回到工作副本，用 `timeline_frames` 对比同一组帧，检查边界、动作、字幕和前后镜头。没有出图能力时在界面播放核实。报告实际模板名、轨道和区间、能否直接编辑、可见结果。只生成了请求、只在来源时间线试插或缺少图像证据时，说清已到哪一步及还缺哪项能力。超时先核对现场，勿重复写入。
