# 选对模板入口

## 只要动画文字

确认标题范围内有可见的空闲上层轨、字体已安装且能显示全部汉字。例：30 fps，4 秒开始、保留 3 秒，让 `add_title` 选择可用的上层轨。

```json
{"text":"准备工作","font":"Noto Sans CJK SC","size":0.055,"position":[0.5,0.18],"start_seconds":4,"duration_seconds":3,"animation":"slide_up","animation_seconds":0.4}
```

按本机字体族替换示例字体；若返回 `similar_fonts` 或可用字重，选实际存在的组合。动画还可选 `fade`、`pop` 或 `typewriter`，逐字显示的时长取决于文字。核对 `animation.keys`、轨道和落点。这个工具会生成复合片段，并不加载某个指定的内置模板。

## 复制已有标题

需要复用复合标题或接受重建 Text+ 基础样式时，可用 `duplicate_title({"track":2,"index":0,"at_seconds":12,"to_track":3})`。先核对副本和源标题，确认目标区间空闲。核对 `reused_compound`、实际落点和首中尾。复用复合片段时留意共享内容，重建 Text+ 不保证保留动画。要求独立、原生可编辑或完整复制复杂动画时，用界面复制并核实，或按[原生放置](native.md)选择来源实例。

## 用户点名某款模板

若能读取 `resolve-template-library`，先按类别和名称查询，遇到重名按安装包与分类消歧。下列手工路线也可单独使用。文件中声明的控件名只是线索，修改前必须回读实际实例。

有界面操作能力时，在剪辑页进入效果库，按类型查找并核对预览和完整显示名。名称可能本地化，按本机所见取值。没有直接的搜索工具时，使用有权限的界面或用户给出的已安装模板名称。不要猜 API、自动购买插件或改动全局设置。

| 类型 | 放置和修改方式 |
|---|---|
| 字幕条、标题、发生器 | 将选中的模板拖至副本空轨并对齐入点，拖动两端设时长。打开检查器修改公开参数。全屏动态背景放在透明标题下，核实允许遮住更低的轨道。 |
| Fusion Effect | 把效果加到工作副本的目标片段，在检查器的效果页找到对应效果实例。支持 `GetEffects` 与 `GetFusionComp` 的版本还可按当前脚本说明从效果实例取得合成。 |
| 转场 | 按下方步骤检查真实相邻镜头、可用余量及对齐方式。在剪辑页应用到剪点。 |
| 已有模板 | 先选时间线实例并查看检查器。需要输入 ID 时读 [控件探查](controls.md)。媒体池里已经渲染好的透明片不含原 Fusion 节点。 |

### 彩虹类转场

1. 在视频转场中搜索“彩虹”或“Rainbow”，核实具体预览和完整显示名。检查副本中同一启用轨上的真实相邻 A、B，确保无空隙、已有转场或上层遮挡。用 `timeline_frames` 看切前和切后。
2. 例如 30 fps、相对帧 240 居中 1 秒，范围为 `[225,255)`。两段各要容纳 15 帧，另需 A 尾和 B 头各 15 帧素材余量。变速或混合帧率时在修剪界面复核。余量不够不自动修剪。可用 `resolve-template-library` 的 `prepare.py transition` 做只读检查。
3. 拖到副本剪点中心，选中实例在检查器核对名称、居中和 30 帧。复查 224、225、239、240、254、255 帧及最大遮挡处，确认从 A 切到 B，原声、总长和前后剪点未变。只具备 MCP 时，仅使用本机明确支持这款转场的接口。无此能力时说明待执行的界面操作。片段列表可能跳过转场，不要按相邻片段索引猜转场对象。

### 缺少专用工具或需要空白试验线时的原生试插

原生标题和生成器插入可能切开 V1 并推移其余剪辑。方法不接受指定轨道和时长。只在获准新建且确认空白的试验时间线测试。先记录原工作副本名。示例让 `append_clips` 建一个空时间线；如已存在不复用。

```json
{"new_timeline":"Title_scratch","clips":[],"new_timeline_fps":30}
```

重读状态确认名称与帧率。在剪辑页把播放头放在开头。把 kind 填成 `title` 或 `generator`，exact 填为已核实的效果库显示名。字符串先按 Lua 转义，把完整代码作为 `run_lua.code` 发送。检查返回对象和时间线实际变化，返回空也要先回读，避免重复插入。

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
assert(t:GetTrackCount("video")>=1 and t:GetIsTrackEnabled("video",1)
       and t:GetIsTrackLocked("video",1)==false, "CHECK_V1")
local kind, exact = "", ""
assert(exact ~= "", "VERIFY_TEMPLATE_NAME")
local clip
if kind=="title" then clip=t:InsertFusionTitleIntoTimeline(exact)
elseif kind=="generator" then clip=t:InsertFusionGeneratorIntoTimeline(exact)
else error("CHECK_FUSION_TEMPLATE_TYPE") end
assert(clip, "CHECK_TRACKS_BEFORE_RETRY")
return {name=clip:GetName(),clip_id=clip:GetUniqueId(),start=clip:GetStart()-t:GetStartFrame(),
        duration=clip:GetDuration(),comps=clip:GetFusionCompCount()}
```

这里只支持 Fusion 标题和 Fusion 生成器。普通标题、非 Fusion 生成器、转场和空合成应另查对应入口，不逐一试插。

仅 MCP 时用[原生分轨放置](native.md)从 B 继续。旧版缺少分解能力且用户接受复合片段时，可走[复合片段路线](compound.md)。有界面时，试插成功后从试验时间线复制该片段，切回工作副本，在已确认的空闲上层轨粘贴并核对落点。若无 UI 也无能保留模板实例的工具，报告仅完成试插。若用户接受烘焙结果，可将标题单独导出为带 Alpha 的影片，回到工作副本通过 `append_clips` 放上层。检查透明通道和上下层内容。若用户要求原生可编辑，保留试插对象，不把烘焙稿当替代品。

## 做成自己的模板

在独立合成先搭出可预览的节点树。比如 Text+ 经过 Transform 送到 MediaOut，文字在透明背景上显示。制作宏时选需要封装的工具，保留合成的 MediaOut 在宏外。节点右键进入 Macro → Create Macro，选择允许剪辑者调整的文字、大小、颜色等。需要以后展开节点时，选可编辑组的保存方式。按用途核对图像端口：

- 标题和发生器对外保留一路图像输出，标题公开文案控件。
- 效果需要一个图像输入和一个图像输出。
- 转场需要两个图像输入和一个输出。让 Dissolve 的混合控制使用 Modify With → Anim Curves。用 Duration 随长度缩放，或用 Transition 响应剪辑页转场曲线。至少拿两种长度验证。

需要共享时，用 Fusion 页效果库目标分类的 Show Folder 确认本机目录；可先另存到工作目录。按类型选 `Edit/Titles`、`Edit/Generators`、`Edit/Effects`、`Edit/Transitions` 子目录。已有名字别覆盖。素材用相对映射，如 `Setting:logo.png`。检查依赖、嵌入脚本和授权后再打包，别携带私有绝对路径或原项目。安装前确认任务是否要求改动用户模板库，刷新后以新实例验证。

## 本机核对

优先看当前安装包中 `Developer/Scripting` 的 README、接口定义和 CHANGELOG，`Developer/Fusion/FusionToolReference.md` 中的控件 ID，以及 `Developer/Fusion Templates` 的说明。有些构建没有全部文件，旧版能力也可能缺失。
