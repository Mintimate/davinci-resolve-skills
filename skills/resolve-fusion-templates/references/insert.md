# 选对模板入口

## 只要动画文字

确认标题范围内有可见的空闲上层轨、字体已安装且能显示全部汉字。例：30 fps，4 秒开始、保留 3 秒，让 `add_title` 选择可用的上层轨。

```json
{"text":"准备工作","font":"Noto Sans CJK SC","size":0.055,"position":[0.5,0.18],"start_seconds":4,"duration_seconds":3,"animation":"slide_up","animation_seconds":0.4}
```

按本机字体族替换示例字体；若返回 `similar_fonts` 或可用字重，选实际存在的组合。动画还可选 `fade`、`pop` 或 `typewriter`，逐字显示的时长取决于文字。核对 `animation.keys`、轨道和落点。这个工具会生成复合片段，并不加载某个指定的内置模板。

## 用户点名某款模板

若能读取 `resolve-template-library`，先按类别和名称查询，遇到重名按安装包与分类消歧。下列手工路线也可单独使用。文件中声明的控件名只是线索，修改前必须回读实际实例。

有界面操作能力时，在剪辑页进入效果库，按类型查找并核对预览和完整显示名。名称可能本地化，按本机所见取值。没有直接的搜索工具时，使用有权限的界面或用户给出的已安装模板名称。不要猜 API、自动购买插件或改动全局设置。

| 类型 | 放置和修改方式 |
|---|---|
| 字幕条、标题、发生器 | 将选中的模板拖至空闲上层轨并对齐入点，拖动两端设时长。打开检查器修改公开参数。全屏发生器会覆盖下层。 |
| Fusion Effect | 把效果加到工作副本的目标片段，在检查器的效果页找到对应效果实例。支持 `GetEffects` 与 `GetFusionComp` 的版本还可按当前脚本说明从效果实例取得合成。 |
| 转场 | 拖到两镜头的剪点，核对两侧可用余量及对齐方式；选中转场，检查器调时长和公开参数。支持时可从右键打开 Fusion 页。 |
| 已有模板 | 先选时间线实例并查看检查器。需要输入 ID 时读 [控件探查](controls.md)。媒体池里已经渲染好的透明片不含原 Fusion 节点。 |

`run_lua` 可检查运行版本已暴露的能力。以下只读调用中，`video` 特效列表不等于标题目录。有的版本还支持在转场对象上查询 `TransitionType`、`TransitionDuration`、`TransitionAlignment` 等属性。只使用当前版本文档列出的属性，优先在实例检查器中调整。

```lua
local ok, entries = pcall(function() return resolve:GetEffectsList("video") end)
if not ok or type(entries) ~= "table" then return {available=false} end
local total, names = 0, {}
for key, value in pairs(entries) do
    if key ~= "__flags" then
        total = total + 1
        local label = type(value) == "string" and value or (type(key) == "string" and key)
        if label and #names < 12 then names[#names+1] = label end
    end
end
return {available=true, total=total, sample=names}
```

### 仅 MCP 时的原生试插

原生 `InsertFusionTitleIntoTimeline` 可能切开 V1 并推移其余剪辑。方法不接受指定轨道和时长。只在获准新建且确认空白的试验时间线测试。先记录原工作副本名。示例让 `append_clips` 建一个空时间线；如已存在不复用。

```json
{"new_timeline":"Title_scratch","clips":[],"new_timeline_fps":30}
```

重读状态确认名称与帧率。在剪辑页把播放头放在开头。将模板名替换成已查到的准确名称，作为 `run_lua.code` 发送。检查返回对象和时间线实际变化，返回空也要先回读，避免重复插入。

```lua
local p, t = rp.project(), rp.timeline()
assert(p:GetName() == "Demo" and t:GetName() == "Title_scratch")
assert(not p:IsRenderingInProgress() and resolve:GetCurrentPage() == "edit")
for _, k in ipairs({"video","audio","subtitle"}) do
    for i=1,t:GetTrackCount(k) do
        local items = t:GetItemListInTrack(k,i)
        assert(type(items)=="table", "UNAVAILABLE_TRACK")
        for key in pairs(items) do
            assert(key=="__flags", "REQUIRES_EMPTY_TIMELINE")
        end
    end
end
assert(t:GetCurrentTimecode() == t:GetStartTimecode(), "GO_TO_START")
local exact = ""
assert(exact ~= "", "VERIFY_TEMPLATE_NAME")
local clip = t:InsertFusionTitleIntoTimeline(exact)
assert(clip, "CHECK_TRACKS_BEFORE_RETRY")
return {name=clip:GetName(),start=clip:GetStart()-t:GetStartFrame(),
        duration=clip:GetDuration(),comps=clip:GetFusionCompCount()}
```

若目标是普通标题、Fusion 发生器、空 Fusion 合成，分别确认可用 `InsertTitleIntoTimeline(name)`、`InsertFusionGeneratorIntoTimeline(name)`、`InsertFusionCompositionIntoTimeline()`。不要挨个尝试。转场不能用标题插入法。部分版本提供 `TimelineItem.AddTransition`，必须以安装版本的签名、适用转场及有效余量为依据。Resolve Pilot 的片段列表可能跳过转场，不能把相邻片段索引当转场索引。

只有 MCP 时先用[原生分轨放置](native.md)。旧版缺少分解能力且用户接受复合片段时，可走[复合片段路线](compound.md)。有界面时，试插成功后从试验时间线复制该片段，切回工作副本，在已确认的空闲上层轨粘贴并核对落点。若无 UI 也无能保留模板实例的工具，报告仅完成试插。若用户接受烘焙结果，可将标题单独导出为带 Alpha 的影片，回到工作副本通过 `append_clips` 放上层。检查透明通道和上下层内容。若用户要求原生可编辑，保留试插对象，不把烘焙稿当替代品。

## 做成自己的模板

在独立合成先搭出可预览的节点树。比如 Text+ 经过 Transform 送到 MediaOut，文字在透明背景上显示。制作宏时选需要封装的工具，保留合成的 MediaOut 在宏外。节点右键进入 Macro → Create Macro，选择允许剪辑者调整的文字、大小、颜色等。需要以后展开节点时，选可编辑组的保存方式。按用途核对图像端口：

- 标题和发生器对外保留一路图像输出，标题公开文案控件。
- 效果需要一个图像输入和一个图像输出。
- 转场需要两个图像输入和一个输出。让 Dissolve 的混合控制使用 Modify With → Anim Curves。用 Duration 随长度缩放，或用 Transition 响应剪辑页转场曲线。至少拿两种长度验证。

需要共享时，用 Fusion 页效果库目标分类的 Show Folder 确认本机目录；可先另存到工作目录。按类型选 `Edit/Titles`、`Edit/Generators`、`Edit/Effects`、`Edit/Transitions` 子目录。已有名字别覆盖。素材用相对映射，如 `Setting:logo.png`。检查依赖、嵌入脚本和授权后再打包，别携带私有绝对路径或原项目。安装前确认任务是否要求改动用户模板库，刷新后以新实例验证。

## 本机核对

优先看当前安装包中 `Developer/Scripting` 的 README、接口定义和 CHANGELOG，`Developer/Fusion/FusionToolReference.md` 中的控件 ID，以及 `Developer/Fusion Templates` 的说明。有些构建没有全部文件，旧版能力也可能缺失。
