# 改一个已有的模板参数

只换文案优先走[自动探查](first-title.md)第 2 步。脚本只接受 TextPlus.StyledText 或组和宏上有明确文字标签的公开文本框。特殊标签和未识别的自定义控件用检查器。下方步骤适用于只读核对、显式选择或数值修改。

## 先用 inspect_fusion 只读定位

先从 `get_resolve_state` 核实目标轨、片段起帧与长度。同名标题按起帧排序，再取目标在全轨中的真实 `index`。下面假设 V2 的目标索引是 4，节点名和输入 ID 均按上一步返回替换。每行单独调用。

```text
inspect_fusion({"track":2,"index":4})
inspect_fusion({"track":2,"index":4,"fusion_tool":"Caption"})
inspect_fusion({"track":2,"index":4,"fusion_tool":"Caption","input":"StyledText","include_values":true})
```

- 多个合成按 `compositions` 中的 `comp_index`（从 1 起）选定并沿用。返回 `next_offset` 时传给下一次的 `offset`。每次确认 `clip_id` 未变。复合标题未暴露合成时，先核实内部时间线。
- 先看组和宏公开的输入。`driver=static` 只说明未查到驱动，还要确认输入用途、旧值和授权。`expression`、`connected`、`keyed` 或 `unknown` 时保留原驱动。只查现状到此结束。
- 缺少工具、需核实完整旧值或已获准修改时用下方路径。Lua 脚本按片内相对起帧定位，不能把 `index` 或 `start_frame` 的绝对帧直接填进 `start`。

## Lua 调用约定

先读 [fusion.lua](../scripts/fusion.lua)。直接调用 MCP 时，只替换文件首行的 `local q` 表。把完整 Lua 放进 `run_lua` 的 `code` 字段。每次根据上一步的返回添加必要字段。前 3 步省略 `apply`，保持只读。

例如第 2 步已经查到节点名后，第 3 步用这样的首行。下方各例的 JSON 键值要写成 Lua 表，不能直接粘贴 JSON 到 Lua。

```lua
local q = {project="Demo", timeline="Cut_work", track=2, start=120, tool="Caption", input="StyledText"}
```

也可在本技能目录用 `python3 scripts/request.py` 读取下方 JSON 标准输入，把输出的整个对象作为 `run_lua` 参数。此生成器不连接 Resolve。文字含引号、换行等内容时优先用生成器或在检查器修改，避免向脚本拼入未转义的文本。仅向可信的本机服务传递参数。

例如，同名两段在 V2 的片内第 120 与 360 帧起，用户要第二段就传 360。

以下假设 V2 上目标标题从相对帧 120 开始。在 `get_resolve_state({"include_clips":true,"track_type":"video","track_index":2})` 的结果中核对片段名、时长、位置。项目不一定和时间线同帧率。脚本内部按 `tl:GetStartFrame() + start` 定位，只接受一个匹配对象，避免转场导致的索引错位。若对象重名、开头重叠、无效，先定位再继续。

用户说「第二个同名标题」时，先把目标轨上的同名片段按实际起帧从早到晚排，再取得第二个的相对起帧。不要把索引 1 或其它动画的起帧当作这里的 start。

## 依次调用

**1. 找合成与节点。**

```json
{"project":"Demo","timeline":"Cut_work","track":2,"start":120}
```

读取 `result.status`。遇到 `NO_COMP` 时检查它是否是普通标题、复合片段、特效或烘焙进视频的图层。有多个合成时 `CHOOSE_COMP` 会列出名称，按实际的 1 起算 `comp` 索引继续探查。写入走检查器核准当前合成。不要自动添加新合成来“修复”缺失。

`LIST` 每页返回至多 16 个对象，`total` 更大时传 `"skip":16` 继续。节点的 `id` 是实例名，`reg` 是工具类型。先看顶层发布控件，再看对应的 Text+。下面的 `Caption` 只是假设查询结果，不能照搬。

**2. 找输入 ID。**

```json
{"project":"Demo","timeline":"Cut_work","track":2,"start":120,"tool":"Caption","filter":"text"}
```

`filter` 匹配输入 ID 或显示标签。比如检查器叫“字号”，可用 `"filter":"字号"` 找到 `Input8` 这样的公开 ID。无匹配时去掉筛选逐页查。核对 `label`、`type` 与画面，再用该行 `id` 读取。原生 Text+ 常见类型为 `TextPlus`，文字 ID 常为 `StyledText`。宏下的文字可能由主控驱动，此时只选主控。对封装宏只用公开控件。脚本仅遍历合成公开返回的节点，不猜递归接口、不解包模板。

**3. 只查这一项。**

```json
{"project":"Demo","timeline":"Cut_work","track":2,"start":120,"tool":"Caption","input":"StyledText"}
```

`READ` 返回确认写入要用的身份、`duration`、`reg`、`type`、`driver` 与可序列化的当前文字、数值或二维点。涉及文件、路径、按钮或脚本的部分 ID 会隐藏值，避免自动写入。不要回显私有字段。只有已确认无修饰器、无表达式的 `static` 输入才可继续。驱动检查报错、连接对象不明、表达式返回空字符串、使用逐字符样式、共享或引用合成、文字类型不明时，在检查器核查，保留已有动画和格式。没有输出值时不可当作空字符串。

**4. 只在确认的副本上选择一种写入方式。**

### 静态文字

示例中的标识、旧值、名称、帧数都须以第 3 步的回读替换。若目标是发布的自定义文本控件，还需核实它是标题文案而非路径、字体、脚本等字段，显式提供 `"published_text":true`。不要用于参数联动或有驱动的输入。

```json
{"project":"Demo","timeline":"Cut_work","original":"Cut","track":2,"start":120,"tool":"Caption","input":"StyledText","project_id":"p-demo","timeline_id":"tl-copy","clip_id":"title-a","reg":"TextPlus","duration":90,"expected":"第一章","value":"准备工作","apply":true}
```

### 静态数值或二维点

先去掉 `apply`、`expected`、`value`、`write_type`、`confirm_numeric`、`min`、`max`，按第 3 步只读。下例假设工具名为 Mover，类型为 Transform。以刚刚读回的身份、控件 ID 和旧值为准。

- 只对已核实的连续数值或位置使用。确认这是要调整的公开控件并核对单位，再传 `confirm_numeric=true` 和与 `type` 完全相同的 `write_type`。缺少控件界面类型时，手动确认。禁止用于复选框、枚举、按钮、素材路径、脚本或未知控件。
- `min`、`max` 是本次允许的新值范围，包含端点。按用户要求和检查器确定，不放宽限制来绕过失败。数值还要满足已返回的 `hard_min`、`hard_max`。仅接受有限 JSON 数字。
- 位置用 `[x,y]`。常见二维中心控件以左下为原点。读取时忽略第三项 0，拒绝非零第三项、缺轴或额外字段。点控件的上下界各有两个分量。示例的 0 到 1 仅限画面内操作。

**数值示例**　将静态大小从 1 调为 1.05，允许范围为 0.9 至 1.1。

```json
{"project":"Demo","timeline":"Cut_work","original":"Cut","track":2,"start":120,"tool":"Mover","input":"Size","project_id":"p-demo","timeline_id":"tl-copy","clip_id":"title-a","reg":"Transform","duration":90,"expected":1,"value":1.05,"write_type":"Number","confirm_numeric":true,"min":0.9,"max":1.1,"apply":true}
```

**二维点示例**　仅当查明 Center 是静态 Point 时才发送。切勿把位置动画改成静态值。

```json
{"project":"Demo","timeline":"Cut_work","original":"Cut","track":2,"start":120,"tool":"Mover","input":"Center","project_id":"p-demo","timeline_id":"tl-copy","clip_id":"title-a","reg":"Transform","duration":90,"expected":[0.5,0.5],"value":[0.5,0.4],"write_type":"Point","confirm_numeric":true,"min":[0,0],"max":[1,1],"apply":true}
```

### 复核

数值按分量允许绝对误差 0.000001。两次写后回读必须符合目标，精度不足时改用检查器核实。检查 MCP 外层 `ok`、内部 `result.status == "READ_BACK"` 与 `value`。用第 3 步只读重查再抽帧。脚本比较身份和旧值，无法证明时间线是怎样复制来的，也没有事务回滚。若读取失败、写后不符、效果变空或发生并发修改，停止写入，查看副本；必要时从完好的原时间线另建副本。不要以批量改名、清空关键帧或覆盖源模板补救。
