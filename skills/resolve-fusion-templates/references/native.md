# 把标题和生成器放到正片上方

目标是选中时间线片段就能在检查器改模板参数。用户做了示范时，先记录当前页、播放头、原时间线。用 `get_resolve_state` 逐轨核对示范片段，在示范的入点、中间和尾部看画面。识别标题、生成器、片段效果和复合片段，区分素材库悬停预览与已落轨的实例。只要求看时停在这里。

## 先复现一种，再加另一种

1. 在工作副本确定空闲轨。标题用标题库，动态背景、图表用生成器库。**背景应在透明标题下方**。例如 V2 放「星幕」、V3 放字，只有允许遮住 V1 的片头才用全屏不透明背景。若人物也要可见，核实人物层在背景上方且有透明区域或遮罩。片段效果和转场另走[分类处理](insert.md)。
2. **按目标选一种方法**。在已有节目区间内放置新实例，优先用下方专用工具。需要保留已经改过的来源实例时，直接走分步放置的 B，或在界面复制实例。仅要求试插时留在获准的试验时间线。

## 用 MCP 放置一个原生实例

[Mintimate 的 resolve-pilot](https://github.com/Mintimate/davinci-resolve-mcp-free#native-fusion-templates) 在 Resolve 21.2.1+ 提供 `insert_fusion_template`。它使用已安装模板的默认值，自行处理临时时间线与就地分解。目标范围须完全落在现有剪辑内。空时间线试插用下方 A。

例如，确认当前工作副本至少 5 秒，V3 的 [2,5) 秒已启用、未锁且空闲。将核实的效果库显示名交给 `insert_fusion_template`。

```json
{"kind":"title","template_name":"Text+","track":3,"start_seconds":2,"duration_seconds":3}
```

- 生成器用 `kind="generator"`。轨号从 2 开始。省略 `track` 时工具挑选可用上层轨，背景有明确层级时指定轨道。特效与转场不能用此工具。
- 核对 `ok=true`、`native=true`、`track`、`start_frame` 和 `duration_frames`。将返回的 `track`、`index` 交给 [`inspect_fusion`](controls.md)，确认 `clip_id` 一致。改字前再核对公开入口和旧值。验图时检查首中尾、遮挡和总时长。
- 超时、`check_before_retry` 或 `restore_failed` 时先核对当前时间线、目标区间和残留嵌套。保留返回的 `scratch_timeline`，它可能仍被引用。不要直接换方法再插一次。

## 缺少专用工具时分步放置

有界面时可将模板直接拖到副本空轨，调起点和长度，再检查实际片段与出画。只有 Lua 通道时按以下步骤做。

原生放置方式曾在 Resolve 21.2.1 的编辑页实测。只有本技能时，试插改走[手工试插](insert.md)。先核对本机 `TimelineItem.DecomposeInPlace`、`run_lua` 和 `append_clips` 可用。缺少能力时走界面。以下命令在技能目录的共同上级运行。Python 读取 JSON 或命令行参数，输出完整的 `run_lua` 参数。只有实际调用 MCP 并取得结果才进入下一步。

**A　试插。** 用 `append_clips({"new_timeline":"Title_src","new_timeline_fps":24,"clips":[]})` 创建空时间线，核实与副本同帧率、同画幅，在编辑页定位到首帧。第一条命令返回 `EMPTY` 后，替换回读的 ID、实测帧率和模板名，再执行第二条。

```sh
python3 resolve-template-library/scripts/prepare.py title --project Demo --timeline Title_src
python3 resolve-template-library/scripts/prepare.py title --project Demo --timeline Title_src --project-id PROJECT_ID --timeline-id TIMELINE_ID --fps 24 --name "示例标题" --insert-into-empty
```

做生成器时用独立的 `Sky_src` 或 `Chart_src`，两条命令的 `title` 都换成 `generator`。`CHECK_INSERT` 后重读各轨，确认仅 V1 有一个原生模板，核对名称、`clip_id`、`start=0`、`frames` 和 `comps=1`。在这里定好长度，先看动态。不能调到计划长度时改用界面。不要包装成复合片段。

**B　定位。** 用 `manage_timelines({"action":"open","name":"Cut_work"})` 回副本。把下面的 JSON 交给 `python3 resolve-fusion-templates/scripts/native.py`，执行生成的 `run_lua` 请求。

```json
{"project":"Demo","original":"Cut","timeline":"Cut_work","source":"Title_src","track":3,"start":36}
```

要放背景时用 `"source":"Sky_src","track":2`，起点按实际计划替换。下表的 `request` 每次交给 `native.py` 的标准输入，输出交给 `run_lua`。另两个子对象直接交给各自同名的 MCP 工具。

**C　按返回状态操作。** 每次只用当前这一步的返回值。

| `result.status` | 下一步 |
|---|---|
| `PLACE` | 保存只读的 `result.request`。核对来源实例 ID、名称、目标轨、位置和时长。用 `result.timeline_frames` 看改前画面。只把 `result.append_clips` 交给 `append_clips` 一次。确认只新增一个视频片段、总长未变。将保存的 `request` 交给 `native.py` 再探查 |
| `CHECK_NEST` | 核对刚插入的嵌套实例 ID、媒体 ID、区间和目标副本，确认它没有额外调速、变换或特效。只对本次刚放入的临时实例，将此步的 `result.request` 交给 `native.py` 并执行一次。此步会就地分解该实例 |
| `NATIVE` | 核对原位置出现预期模板名、新片段 ID、一个 Fusion 合成，已无媒体池包装。用 `request.py` 读真实节点，再看检查器。用 `result.timeline_frames` 在工作副本看同一组帧 |

超时先用 **B 返回的只读 `request`** 重查，不重发插入或分解。检查失败时保留现场，缺少原生结果不能报成功。只能接受复合片段时才考虑[复合片段方案](compound.md)。

需要同步图表时，用 `source=Chart_src`、`track=4` 和同一相对起点重复 B、C。24 fps 下 120 帧占 [36,156)。脚本给出 35、36、50、95、140、155、156 帧，自动跳过片外帧。动态背景应在多个中间帧可见变化。检查上层文字、前后原画面和总长。`same_picture` 与预期不符时补抽中间帧或播放核实。

## 改字与排版

将下面的 JSON 送入 `python3 resolve-fusion-templates/scripts/request.py`。`CAPTION_READY` 后核对旧值，再将 `result.request` 交回同一脚本生成写入。要求 `READ_BACK`。

```json
{"project":"Demo","original":"Cut","timeline":"Cut_work","track":3,"start":36,"caption":"主题"}
```

- **主副标题**　`CHECK_CAPTION` 返回多个 `candidates` 时，按旧文案、画面和节点来源区分主副标题。原 JSON 增加 `"caption_id":"Input17"` 再探查，改完一处再改另一处。同名的“样式文本”可能对应不同 ID。不要按返回顺序猜。
- **其他公开参数**　保留项目、工作副本、轨号和起帧，去掉 `caption` 和 `original`。用 `request.py` 列出顶层组或宏，再加实测 `tool` 与 `"filter":"字号"`。从返回的 `rows` 取实际 `id`，去掉筛选并加 `input` 读旧值。仅对静态且类型、范围明确的数值或位置按[公开控件](controls.md)写入。关键帧或表达式驱动的参数保留原连接。
- **一个文本框驱动多个标签**　按旧值的行序一起写，如 `"caption":"读代码\n写代码\n跑测试"`。`CHECK_LINES` 表示行数变了。检查三行是否分别显示，保留派生节点。没有真实数据时，不把模板自带比例当成采访里的统计值。
- **中文方框或空白**　查 `catalog.py --inspect` 的 `controls.font_pairs` 与检查器。核实字体和字重属于同一文字组。生成器可能由首个派生标签统一设字体。按下面的示例传实际工具名、字体 ID 和样式 ID。脚本只接受 Fusion 字体列表中已有的组合。`FONT_READY` 后核对原字体，再将 `result.request` 交回 `request.py`。要求 `FONT_READ_BACK` 并验图。中途失败需回读两项，字体和字重分两次设置。

```json
{"project":"Demo","original":"Cut","timeline":"Cut_work","track":3,"start":36,"tool":"TitleGroup","input":"Input18","style_id":"Input19","font":"Source Han Sans SC","style":"Bold"}
```

- **布局**　先用检查器或 `set_clip_properties` 分别调两层的整体位置和缩放。索引用本轨实际回读值。优先让出人物脸部、字幕和进度条。上层遮住下层时调位置或错开时间。看进场、最大尺寸、完整文字和尾帧。最后核对主片时长、原声、轨道锁与用户示范，恢复原页和播放头。
