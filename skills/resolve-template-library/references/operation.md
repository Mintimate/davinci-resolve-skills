# 试插与剪点检查

直接使用 MCP 时，先读 [probe.lua](../scripts/probe.lua)。选下方一行，换成已核实的值，放在该文件正文之前。把合并后的 Lua 作为 `run_lua` 的 `code` 发送。每次只选一行，检查 `result`。以下探查均不写入。

```lua
local q = {kind="title", project="Demo", timeline="Title_scratch", insert_into_empty=false}
local q = {kind="transition", project="Demo", timeline="Cut_work", track=1, frame=240, frames=30}
local q = {kind="effect", project="Demo", timeline="Cut_work", track=2, frame=120}
```

发生器用 `kind="generator"`。探查后按下方同类步骤判断结果。需要试插时，在获准的空时间线上从效果库操作，或用下方已核实 ID 的请求。不要把未转义的外部内容拼入代码。

下方 Python 命令是可选的参数生成方式，在技能目录运行，把输出的完整 JSON 交给 `run_lua`。与直接方式二选一。若只有待执行的 Lua，先取得真实执行结果。

## 标题或发生器

1. 从效果库核对名称、类型和字体。只接受已信任且允许使用的模板。普通标题、非 Fusion 发生器、宏和转场不走此插入方式。
2. 记录当前工作副本，确认试验名未占用。任务允许创建时间线时，用 `append_clips({"new_timeline":"Title_scratch","clips":[],"new_timeline_fps":30})` 新建空时间线。按实际帧率设置。使用 `manage_timelines` 核实画幅。在剪辑页把播放头放到首帧。
3. 先运行以下只读探针并发送生成的请求。把名称换成实测值。

```sh
python3 scripts/prepare.py title --project Demo --timeline Title_scratch
```

4. 只有 `status=EMPTY`、工程和 ID 正确、V1 可写时，才在获准的试验时间线上试插。使用回读的 ID 和十进制帧率。发生器把两次命令里的 title 都改为 generator。

```sh
python3 scripts/prepare.py title --project Demo --timeline Title_scratch --project-id PROJECT_ID --timeline-id TIMELINE_ID --fps 30 --name "示例标题" --insert-into-empty
```

5. `NOT_EMPTY` 不会写入。出现 `CHECK_INSERT` 或命令超时都先读回轨道，不能重复试插。核对首帧、长度、合成数量和可见效果。要在正片检查器直接修改，先用界面拖到空闲上层，或走 `resolve-fusion-templates` 的 `references/native.md` 做原生放置。原生插入可能推移时间线，不在正片上试。

## 转场

卡片覆盖主画面或已有扫光时，先定位[实际可见的剪点](cue.md)。检查返回的 `nearby` 各层边界。以 V1 上片内第 240 帧的剪点为例，计划居中放 30 帧的转场。先检查工作副本。

```sh
python3 scripts/prepare.py transition --project Demo --timeline Cut_work --track 1 --frame 240 --frames 30
```

- `CHECK_CUT` 表示没有同时匹配到左右镜头。检查相对起帧、空隙与轨道。若有 overlaps，检查是否已有转场或其它覆盖。
- `POSSIBLE_SHORT_HANDLES` 表示左镜头尾部或右镜头头部的可用余量不足。示例中左右各需 15 帧。奇数长度按两侧都向上取整做保守预警。变速、混合帧率或余量未知时必须在界面复核。
- `CHECK_TRIM_AND_RATE` 仍要确认两侧素材与实际对齐模式。探针不写转场。先在副本效果库预览，拖到剪点并在检查器选择居中和时长。若本机提供专门的转场接口，按该版本签名和实际模板名调用一次。
- 示例应核对 224、225、239、240、254、255 帧。最大遮挡点可能偏离几何中心。若后一页提前出现，再看出画素材是否已经切页。

## 片段效果

```sh
python3 scripts/prepare.py effect --project Demo --timeline Cut_work --track 2 --frame 120
```

这里的 frame 是目标片段的相对起帧。返回 `CHECK_EFFECT_INSTANCE` 后核对 clip_id、可用合成数和效果实例。没有 effect_count 时不推断效果为空。将效果应用到目标片段而非相邻剪点，在效果检查器记录原值。若只有界面支持的控件，使用界面核对并修改，不能直接向同名 Fusion 节点写值。无法操作时明确告知停在哪一步。
