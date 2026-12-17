# 精确落位工具

在本技能目录运行。脚本只打印计划，不会连接工程。将示例值全部替换成实测值。选择普通等速、视频单轨、已对齐时间线帧率且有明确帧长的素材。嵌套、变速、联动音频和多机位优先在检查器确认，勿假定一帧对一帧。

## 在空轨添加图层

示例的时间线长 36000 帧，起始绝对帧 216000。V3 第 600–779 帧经检查可用，180 帧的透明素材从源第 0 帧用起。空轨也要检查更高层是否遮住它。

```sh
python3 scripts/plan.py --project Demo --original Cut --timeline Cut_work --fps 60 --timeline-start 216000 --timeline-frames 36000 --track 3 --start 600 --frames 180 --pool-id MEDIA_ID --source-frames 180 append --free
```

`--free` 是操作者依据实际状态作出的声明，脚本无法判断轨道是否空闲。将返回的 `request.tool` 对应到宿主工具，仅传 `request.arguments`，随后核实 `appended`、`failed`、`clips[].items[]` 与 warnings。示例预期 `record_seconds=10`、`duration_seconds=3`、绝对入点 216600、出点不含 216780。不要把同一份素材再导入或追加一次。

## 备选镜头替换

若静态旧图要变成透明进出动画，直接叠上去会让旧图透出来。选择同一剪点的备选项，原镜头可以保留。以下示例使用同帧率的 204 帧补片，前后各留 12 帧作为转场余量。

```sh
python3 scripts/plan.py --project Demo --original Cut --timeline Cut_work --fps 60 --timeline-start 216000 --timeline-frames 36000 --track 3 --start 600 --frames 180 --pool-id MEDIA_ID --source-frames 204 --source-in 12 take --old Original.mov
```

1. 先审查 [take.lua](../scripts/take.lua)。将上方命令生成的 `request.arguments` 传给 `run_lua`。要求项目、时间线、原名、轨号、起点、帧数和媒体 ID 全部吻合。确认结果是 `written=false`，核实源区间 12 至 191（末帧含）以及目标名称。
2. 仅在确认需要实际替换后，给同一命令末尾增加 `--apply`。检查生成参数中只有应用标记改变，发送给 `run_lua` 一次。脚本用唯一媒体 ID 找素材，检查区间后调用 `AddTake`、`SelectTakeByIndex`，再检查 `GetTakeByIndex`、起点、源偏移和时长。
3. 看返回表中的 `written` 和 `take`，再抽帧。若当前 MCP 没有真实 Lua 通道，可在副本中使用 Resolve 的备选镜头选择器手工操作；不把输出 JSON 当作成功。
4. 超时、报错或已经存在备选时，读取备选数量、当前编号和各自来源。添加可能已成功。保留原始项，不调用 `FinalizeTake`。需要回退时仅在确认原编号及授权后切回该项，或切回原时间线。

如果已有的标题是原生 Fusion 生成器，可能没有可替换的媒体池项；改用 Fusion 控件。若只需在空轨叠图，使用前一种方式。
