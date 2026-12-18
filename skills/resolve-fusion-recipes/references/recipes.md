# 帧号和配方

每例只处理一个已确认的空闲控件。下方 JSON 是计算用的配方。直接使用 MCP 时，把 `tool` 映射到 `fusion_tool`，保留 `track`、`index`、`input`，按[入口](../SKILL.md)填写 `easing` 与 `keys`。滑入和渐变在 0 帧写 `from`，在 `enter` 帧写 `to`。需要退出时，在 `duration - 1 - exit` 帧保持 `to`，最后一帧回到 `from`。每个帧号都换成片段内秒数。数值键使用 `value`，二维位置键使用 `point` 数组。不要把配方直接发送给工具。

可选的计算方式是把一段 JSON 存成工作目录中的 `plan.json`，在技能目录执行 `python3 scripts/recipe.py < plan.json`。也可把 JSON 直接交给进程标准输入。输出为两个工具参数对象和核对摘要。仅使用 Python 标准库。

以下示例均为 Demo 项目 Cut_work 工作副本中的独立试验，V2 上第一个片段从片内第 120 帧起，长 90 帧，时间线总长 900 帧。示例节点名不能直接当作模板名称。

- `track` 从 1 开始，`index` 用实际 MCP 片段列表的索引，从 0 开始。若有重名，用相对起帧和时长定位后读索引，原生 Lua 列表可能另含转场。
- `start` 与 `timeline_frames` 分别是相对时间线首帧的偏移与全片帧数。实际时间线起始时码不加到这里。`fps` 接受正整数或精确分数，例如 `"30000/1001"`。变速、带源偏移或异常合成范围需先在检查器校时。
- `enter` 指到达目标值的局部帧号，`exit` 是退出所用的帧间隔数。不写或填 0 就停在目标。退出时回到原始起点。有退出时，至少为停留留一个帧间隔。位置与数值默认 `ease_in_out`，也可用 `linear`。
- `driver`、`existing_keys` 和 `comps` 来自人工或 MCP 核实。生成器不验证现场，未知时不要填入示例值。接口中的文字、数值与点不能混用。

## 弹跳花字

`recipe=pop` 只用于 TextPlus 的静态 Size。`size` 为实测原字号，峰值为它的 1.1 倍，停留时回原字号，退出时回 0。默认用约半秒入场、三分之一秒退出。显式 `exit=0` 会保持到尾帧。

```json
{"recipe":"pop","kind":"title","track":2,"index":0,"start":120,"duration":90,"timeline_frames":900,"fps":30,"tool":"Caption","reg":"TextPlus","input":"Size","type":"Number","size":0.08,"driver":"static","existing_keys":0,"comps":1,"enter":15,"exit":10}
```

## 逐字显示

仅用于已验证的 Text+，注册类型 TextPlus，Write On 的 Start 已核实为静态 0，目标 End 原本允许全句显示。只修改 End，保留文字和排版。用检查器确认这个模板实际使用此输入。若设置退出，文字会反向收回。

```json
{"recipe":"write_on","kind":"title","track":2,"index":0,"start":120,"duration":90,"timeline_frames":900,"fps":30,"tool":"Caption","reg":"TextPlus","input":"End","type":"Number","write_start":0,"driver":"static","existing_keys":0,"comps":1,"enter":30}
```

此例让可见比例在 1 秒内从 0 到 1。中文断字或连字效果要在画面里确认。

## 滑入、停留、退出

```json
{"recipe":"slide","kind":"composition","track":2,"index":0,"start":120,"duration":90,"timeline_frames":900,"fps":30,"tool":"Motion","input":"Center","type":"Point","driver":"static","existing_keys":0,"comps":1,"enter":12,"exit":14,"from":[0.5,0.1],"to":[0.5,0.2]}
```

点坐标从左下角归一化。示例局部键为 0、12、75、89。最后一键在片段起点后 89/30 秒，对应时间线相对帧 209。该动作有位移，不自动改变透明度。需要保留原构图时，把原中心作为停留位置。

## 标量渐变

```json
{"recipe":"scalar","kind":"composition","track":2,"index":0,"start":120,"duration":90,"timeline_frames":900,"fps":30,"tool":"Composite","input":"Blend","type":"Number","driver":"static","existing_keys":0,"comps":1,"enter":10,"exit":10,"limits":[0,1],"from":0,"to":1}
```

该例假定目标合成暴露独立的 Merge 混合量，背景为透明。先在检查器确认对应 ID 和取值范围。换成其他数值输入时同时替换 `limits`、`from`、`to` 和 `input`。多个参数需要联动时，写完第一个先检查连接与出画，再决定下一步。
