---
name: resolve-template-library
description: 查找并复用 DaVinci Resolve 和 Vicco 等第三方模板文件。区分花字与贴纸，检查章节卡转场落点、时长和花字对词。扫描本机 .drfx、.zip、.setting 和宏，按名字、分类或包名检索，区分标题、发生器、转场、效果和 Fusion 素材，检查剪点余量，在空时间线试插。要改已有控件时转到 resolve-fusion-templates。
metadata:
  author: Mintimate
---

# 通用模板库

先判断用户要找模板、试用模板，还是修改时间线上已有实例。已有实例可直接检查控件。只问库里有什么时只做第 1 步。

## 先选任务

- **有 .drfx 或 .setting，要复用花字**　用[文件复用](references/reuse.md)里的 `catalog.py --inspect` 比较候选。`probe_caption` 提示单一文案。主副标题常返回 `inspect_controls`，按多个入口核实后可以试插。先确认 `kind`，生成器也可能带文字。已有实例直接交给 `resolve-fusion-templates`。需要单独文件时用 `variant.py` 另存。
- **转场偏早、做两秒转场、花字对不上原声**　先用[画面与原声对齐](references/cue.md)里的 `cue.py` 检查帧区间，再查剪点与余量。同一 MediaIn 接两次不能形成双镜头切换。

## 1　找候选

有界面权限时，直接在剪辑页的效果库按类型和名称查找，核对完整显示名、分类和预览。同名时用包名与预览区分。已确认唯一目标就进入第 2 步。只有 MCP 时先查是否提供模板检索接口。`scan_folder` 只列媒体，不能用来断言模板不存在。缺少检索能力时用已知的模板名或请用户提供效果库截图。

### 可选的批量检索

已有 Python 3 时，可在本技能目录运行以下只读命令。不启动 Resolve。以下三种状态只适用于脚本。

```sh
python3 scripts/catalog.py --summary
python3 scripts/catalog.py --kind transition --query "圆形"
python3 scripts/catalog.py --root "Templates" --kind title --exact "示例标题"
```

不指定路径时检查常用目录。指定 `--root` 后只查指定项，可重复。对照本机的[搜索规则与边界](references/catalog.md)。

- `empty` 时先核对模板路径、本地化名称和筛选条件，再查效果库。不能推断用户没装。
- `choose` 时用分类、包名和效果库预览消歧。若仍不清楚，只请用户在最相关的几项中选。
- `single` 时用 `python3 scripts/catalog.py --id LOCAL_ID` 复查一项，沿用相同根目录参数。这个 ID 只供本地检索，不是 Resolve 里的媒体、工具或控件 ID。

## 2　核对可用性

调用 `resolve_pilot_status({})`，确认有可用通道，再用 `get_resolve_state({})` 核对项目与时间线。模板文件存在、效果库能预览、工程里能正常出画是三个独立结论。核对字体、插件、媒体和版本依赖。未获授权不安装模板包或改工程。

## 3　按类型只走一个分支

| 检索结果 | 下一步 |
|---|---|
| title / generator | 核实效果库显示名。按[试插和剪点检查](references/operation.md)只在空白试验时间线上试插。要在正片上直接改字，走 `resolve-fusion-templates` 的 `references/native.md` |
| transition | 确认切点、两侧素材余量、现有转场和对齐方式。在剪辑页对准剪点应用 |
| effect | 确认目标片段和效果实例，在检查器核对参数 |
| fusion / macro / composition | 在 Fusion 页从模板或宏入口加载到独立合成，核对输入输出连线 |
| 其他或 unknown | 读[类型分流](references/catalog.md)，不猜插入方法 |

## 4　验收

改现有控件用 `resolve-fusion-templates`，需要写键时用 `resolve-fusion-recipes`。修改仅限已确认的工作副本。用 `timeline_frames` 验证前一帧、入场、中间、退场及后一帧。报告实际插入的对象、是否仍可编辑、改了哪些值、未核实的依赖。未执行时只报告候选或准备好的请求。
