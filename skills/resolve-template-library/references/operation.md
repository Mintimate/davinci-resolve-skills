# 试放模板和应用转场

以下名称和数字均为演示。先核实效果库分类、完整显示名、工作副本和要修改的范围。相对帧从时间线首帧 0 算起，`[S,E)` 不含 E。

**有界面**时可直接按对应小节操作。**使用下方备用脚本**时，命令在本技能目录运行。只有 `prepare.py` 的完整输出交给 `run_lua`，检查外层结果和 `result.status`。`cue.py` 只算帧位。没有 Python 时可将下列一行加在 [probe.lua](../scripts/probe.lua) 正文之前，合并后作为 `run_lua.code`。每次只选一行，均为只读。

```lua
local q = {kind="generator", project="Demo", timeline="Sky_src", insert_into_empty=false}
local q = {kind="transition", project="Demo", timeline="Cut_work", track=1, frame=240, frames=30}
local q = {kind="effect", project="Demo", timeline="Cut_work", track=2, frame=120}
```

## 动态背景与标题

例中要在片头用「星幕」作背景，V3 有透明标题。背景可以没有公开文字入口。先核对 V2 在目标区间内空闲、启用、未锁，且此段允许盖住 V1。若要保留人物，人物层须在背景上方并有透明区域或遮罩。全屏不透明背景会挡住下层，放在不透明画面下又看不到。

**有界面**　在剪辑页从生成器把已核实的模板拖到副本 V2，吸附到入点，调整尾端。先做一条，选中时间线实例核对检查器与实际动画。标题从标题库拖到上方空轨。如果任务只要求试用，停在获准的试验时间线。

**专用工具**　确认副本有足够时长后，Resolve 21.2.1+ 可用 `insert_fusion_template({"kind":"generator","template_name":"星幕","track":2,"start_seconds":0,"duration_seconds":4})`。替换成已安装模板的准确显示名。标题用 `kind="title"`。检查 `ok`、`native`、落点和总长，再用返回的 `track`、`index` 调 `inspect_fusion` 对照 `clip_id`。超时或部分失败先查目标，保留残留的 `scratch_timeline`，不要重复插入。

**缺少专用工具或需要独立试插**　下列步骤只适用于已有准确名称的 Fusion 生成器或 Fusion 标题。上正片还要核实 `append_clips`、`run_lua` 与本机就地分解能力。普通生成器、OFX 与转场不走此插入方法。

1. 使用未占用的名字，调用 `append_clips({"new_timeline":"Sky_src","clips":[],"new_timeline_fps":30})`。核实新建的空时间线与副本同画幅、同帧率，在剪辑页把播放头放到首帧。原生插入可能切开 V1 并推移节目。
2. 先运行第一行并发送请求。只有返回 `EMPTY`、项目和身份正确、V1 可写时，再把实测 ID、十进制帧率及准确名称代入第二行并执行一次。

```sh
python3 scripts/prepare.py generator --project Demo --timeline Sky_src
python3 scripts/prepare.py generator --project Demo --timeline Sky_src --project-id PROJECT_ID --timeline-id TIMELINE_ID --fps 30 --name "星幕" --insert-into-empty
```

3. `NOT_EMPTY` 时重新核对目标。收到 `CHECK_INSERT` 或调用超时，先重读各轨。确认 V1 仅有一个预期名称的片段，核实 `clip_id`、`start=0`、`frames` 和 `comps=1`。调整到计划长度并在来源时间线上看动态。无调整能力且长度不符时转界面，不改变节目来迁就模板。
4. 要上正片就回到 Cut_work，进入 `resolve-fusion-templates` 的 `references/native.md` **B**，使用刚试好的 `source=Sky_src` 和 `track=2`，不重复试插。标题需独立来源时间线，两条命令都换成 `title`，在工作副本上层放好再探查公开参数。
5. 在副本对比同帧画面。例中若实际放在 `[60,150)`，看 59、60、71、104、137、149、150 帧。确认星幕在动、标题清晰，出入点外未变。`same_picture` 与预期运动冲突时重取中间帧或播放短片。

## 彩虹类视频转场

例中「彩虹」是分类，假设预览后选中「光桥」。必须使用实际显示名。用户指定某一款时核对名称与包。只需一种风格且允许代选时，选一款匹配的预览继续。

**先找真实剪点。** 在工作副本核实同一启用视频轨 V1 上 A 结束和 B 开始都在相对帧 240，两个实例均启用，切前切后确实显示不同的源画面。检查上层是否盖住剪点，检查现有转场。卡片落在连续主画面上时先看[卡片边界](cue.md)。不要把一个 MediaIn 接两次。

**算范围，留改前画面。** 例中 30 fps，居中 1 秒。把下面 JSON 交给 `python3 scripts/cue.py`。计划应为 30 帧、`[225,255)`。将返回的 `timeline_frames` 子对象交给同名工具。随后按实测轨道、剪点和帧长运行只读探针。

```json
{"fps":30,"timeline_frames":900,"method":"native_ab","cut":240,"seconds":1}
```

```sh
python3 scripts/prepare.py transition --project Demo --timeline Cut_work --track 1 --frame 240 --frames 30
```

| 探针结果 | 下一步 |
|---|---|
| `CHECK_CUT` 或 `AMBIGUOUS_LEFT` / `AMBIGUOUS_RIGHT` | 核实相邻 A/B、空隙、同轨重叠与已有转场。对照 `nearby` 查上层，`truncated` 时另查未列出的片段 |
| `CHECK_TRACK` | 核实轨道开关、锁和镜头启用状态。未经授权不解锁、不改变开关 |
| `POSSIBLE_SHORT_HANDLES` / `UNKNOWN_HANDLES` | 核实 A 尾 `left_tail` 和 B 头 `right_head` 的额外可用源帧。例中各需 15 帧。缺值到修剪界面核实，余量不足时不接受自动修剪提示 |
| `CHECK_CLIP_LENGTH` | 检查实际片段长度是否够放居中转场，避免越过另一剪点 |
| `CHECK_TRIM_AND_RATE` | 对照 `left_id`、`right_id` 与两侧源画面，缺 ID 时到界面核实。检查变速、混合帧率和居中对齐。奇数长度按两侧向上取整保守预警，以实际分配复核 |

**应用一次。** 以上结果都没有写转场。两侧条件满足时，在剪辑页把视频转场拖到两镜头接缝中心，选中转场，在检查器设居中和 30 帧。若余量确实不足，只有用户允许缩短时才换用较短时长重算，否则保留剪点并说明短缺。仅 MCP 时须有本机明确支持该模板、时长和对齐的接口，按已核实签名执行。若没有，转有权限的界面。两者都缺时交代准确名称、剪点、余量和待执行动作。不要调用标题插入、叠加扫光或试猜转场方法。

**验收。** 回读该剪点的实际实例名、对齐和长度。把实际范围加到前面的 JSON，如 `"observed":[[225,255]]`，重跑 `cue.py`。`REVIEW` 先查偏移或重复。`CHECK_PICTURES` 时用返回的 `timeline_frames` 再看一次，核对 224 帧纯 A、225 帧起过渡、239 和 240 帧附近切换、254 帧收尾、255 帧纯 B，补看实际最大遮挡帧。排除黑帧、提前露出或卡住。核实全片时长、前后剪点和原声没有被推移。

## 片段效果

```sh
python3 scripts/prepare.py effect --project Demo --timeline Cut_work --track 2 --frame 120
```

这里的 frame 是目标片段的相对起帧。返回 `CHECK_EFFECT_INSTANCE` 后核对 clip_id、可用合成数和效果实例。没有 effect_count 时不推断效果为空。将效果应用到目标片段，在效果检查器记录原值。若只有界面支持的控件，使用界面核对并修改，不能直接向同名 Fusion 节点写值。无法操作时明确告知停在哪一步。
