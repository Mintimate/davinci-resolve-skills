# 先做对一条花字

目标是一个能在 Resolve 里改字的标题。需要上层原生标题、生成器或多文本框时先看[分轨放置](native.md)。已有直接可编辑的副本实例从第 2 步开始。只有文件时先用 `resolve-template-library` 的 `catalog.py --inspect` 分清贴纸、标题和转场。使用可信来源，勿运行模板附带的命令或点击外链按钮。

以下工作目录为三个技能所在的共同上级。命令只生成参数，将它的 JSON 输出交给 `run_lua` 才会在 Resolve 执行。每次先看外层 `ok` 再看 `result`。只有方案需求时不执行写入。

## 1　先试插一次

记下原时间线和页，备份。确认项目 Demo，原时间线 Cut，帧率 24，试验名未占用。先调用 `open_page({"page":"edit"})`、`append_clips({"new_timeline":"Title_scratch","new_timeline_fps":24,"clips":[]})`。核实当前时间线、空轨和播放头位于首帧。

```sh
python3 resolve-template-library/scripts/prepare.py title --project Demo --timeline Title_scratch
```

仅当 `EMPTY`，使用实际返回的项目 ID、时间线 ID、帧率。把“示例花字”换为已核实的效果库显示名。要自制弹跳标题就填 `Text+`。

```sh
python3 resolve-template-library/scripts/prepare.py title --project Demo --timeline Title_scratch --project-id PROJECT_ID --timeline-id TIMELINE_ID --fps 24 --name "示例花字" --insert-into-empty
```

`CHECK_INSERT` 后重读 V1，核实只有一个片段、`start=0`、`comps=1` 和实际帧长。在这里调好长度再探查。先用 `timeline_frames` 看默认文案和动画。没有试插脚本时用效果库拖入空轨。切勿在正片 V1 试插。

## 2　先读，确认后只改一个入口

把这段 JSON 交给 `python3 resolve-fusion-templates/scripts/request.py` 的标准输入，再交给 `run_lua`。`original` 为保留的原时间线，`timeline` 为试验时间线或工作副本，`start` 为相对时间线首帧的偏移。这个请求只读。

```json
{"project":"Demo","original":"Cut","timeline":"Title_scratch","track":1,"start":0,"caption":"灵感从哪来？"}
```

- `CAPTION_READY` 时确认片段 ID、唯一节点和输入、`request.expected` 与改前画面一致。把 **`result.request` 原样** 再交给同一个 Python 脚本，核对后把输出传给 `run_lua` 一次。仅当 `READ_BACK` 和新文案一致再验图。不要把整个结果对象传回去。
- `CHECK_CAPTION` 时看 `candidates`。多个入口按旧文案和检查器选定，用 `caption_id` 再探查。多行标签保留行数，见[改字与排版](native.md)。找不到入口先查是否是装饰贴纸。`NO_COMP` 时若为复合片段，打开内部时间线。不要为解决这个状态新加一个空合成。
- 组中公开的“文本”可能连向 Follower.Text，再驱动 Text+.StyledText。只改组的静态入口。未识别的自定义标签、富文本、共用实例或动态控件用检查器确认，不断开连线。不同模板的 Input 编号可能完全不同。
- 试插后用实际长度采样。例中若为 120 帧，看 0、6、20、58、105、119 帧。换字后对照相同帧，首尾透明可能正常。长文案需另查逐字显示是否在退出前完整、字形是否缺失、背景是否透明。

## 3　按目标收尾

模板自带动画已合适时直接保留。需要自己做原生弹跳才继续。仅适用于刚插入、未裁切、V1 独占整条试验时间线的 Text+。用 `request.py` 只读实际节点，`tool` 取上步 `result.request.tool`。

```json
{"project":"Demo","timeline":"Title_scratch","track":1,"start":0,"tool":"Template","input":"Size"}
```

将 **`result.pop` 原样** 传入 `python3 resolve-fusion-recipes/scripts/recipe.py`。它给出两组工具参数。先用 `timeline_frames` 存改前画面。再确认当前副本、唯一 V1 标题的索引 0、片段 ID、长度、`Size` 旧值均未变，才将 `keyframe_fusion` 子对象交给同名工具一次。回读 `mismatched` 为空，再用同一组位置对比动作。写键后 `Size` 变成 `connected` 时不再写。没有 `pop` 用检查器核查，不手填空闲状态。

实测配方按半秒入场、约三分之一秒退出计算。24 fps、120 帧、字号 0.09 时，第 0、8、12、111、119 帧对应 0、0.099、0.09、0.09、0。先放大到原字号的 110%，回落后保持，再缩小退场。峰值也要检查安全区。其他动画见 `resolve-fusion-recipes`。

上正片前在副本找空闲上层，复制试验标题到已核对的位置，或按[原生放置](native.md)操作。最终验图要包含下层人物、字幕和章节条。记录真实交付对象。只完成试插就报告试插，未获得其他操作授权时恢复原时间线与页。
