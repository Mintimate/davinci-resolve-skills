<p align="center">
  <img src="assets/logo.png" width="128" height="128" alt="DaVinci Resolve Skills 项目图标">
</p>

<h1 align="center">DaVinci Resolve Skills</h1>

<p align="center">
  面向 AI 助手的达芬奇（DaVinci Resolve）中文剪辑技能集<br>
  从原始素材初剪，到动效、调色、字幕与章节交付
</p>

<p align="center">
  <a href="#快速开始"><strong>快速开始</strong></a> ·
  <a href="#前置条件连接达芬奇-mcp"><strong>免费版 MCP 推荐</strong></a> ·
  <a href="#技能总览全部-13-个技能"><strong>技能总览</strong></a> ·
  <a href="START.md"><strong>任务入口</strong></a> ·
  <a href="https://github.com/Mintimate/davinci-resolve-skills">GitHub 仓库</a>
</p>

<p align="center">
  <a href="#功能概览">功能概览</a> ·
  <a href="examples/mcp-only.md">纯 MCP 演练</a> ·
  <a href="examples/interview.md">从零开始剪辑</a> ·
  <a href="examples/operator.md">已有工程修改</a> ·
  <a href="#mcp-连接自检">连接自检</a> ·
  <a href="DEVELOPMENT.md">辅助脚本与开发</a>
</p>

## 功能概览

这是一套写给 AI 编程助手（如 Codex、Claude Code、CodeBuddy 等）的**达芬奇剪辑操作规范与工作流技能集**（作者 **Mintimate**）。

本仓库把剪辑任务拆成 **13 个独立技能**。从原始素材开始，可以先让模型列出重录与保留片段，批准剪辑后再生成预览、导入时间线并交付成片。

- MCP 服务负责连接并操控达芬奇。技能文档说明如何选择工具、核对结果和处理异常。
- 修改已有剪辑前核对备份与副本。新工程可直接从素材建立第一条时间线。写入后回读参数并核对画面。
- 把 `START.md` 交给 AI 即可按需读取技能，无需全局安装。
- 已有 MCP 可完成基础剪辑。批量扫描模板、按帧重排字幕、生成透明动效或严格核验成片时，可按需使用 Python 脚本。

## 前置条件：连接达芬奇 MCP

本仓库仅提供技能文档与可选辅助脚本，**不内置 MCP 服务端**，也不会修改宿主的凭据或网络设置。要让 AI 实际操控达芬奇工程，需要先在你的 AI 客户端中配置并启用达芬奇 MCP 服务：

- **达芬奇免费版用户（推荐）**：由于 DaVinci Resolve 免费版限制了外部脚本 API，推荐使用开源项目 **[davinci-resolve-mcp-free](https://github.com/emircbngl/davinci-resolve-mcp-free)**（提供 `resolve-pilot` 工具集，支持免费版连接、Lua 桥接与界面辅助）。
- **其他 MCP 服务**：如果你使用的是 Studio 版内置/其他达芬奇 MCP，也可以配合本技能集使用，按服务端公开的参数定义映射工具调用即可。

实际写入前启动 DaVinci Resolve 并确认目标工程。只做离线计划、调整字幕或压缩已有文件时，可直接使用本地能力。

## 快速开始

### 方式一：直接让 AI 读取仓库（推荐，零安装）

将本仓库放到当前剪辑项目目录下（或放在 AI 可访问的本地路径），**无需安装 Python 或 Node.js，也无需注册技能**。只需把 [START.md](START.md) 交给 AI，保留同级的 `skills/` 目录，AI 会按任务自动查找并加载对应技能。

**从原始素材开始剪辑**　建议先看[完整示例](examples/interview.md)。模型每次只读当前步骤的技能，按返回值决定下一步。

```text
先读 davinci-resolve-skills/START.md。
先检查原始素材的画面与原声，给出开场候选、重录取舍和待核项，暂不修改工程。
```

**调整已有工程**

```text
先读 davinci-resolve-skills/START.md，只加载与这次任务相关的技能。
用已有的 MCP 检查 V2 上第二个同名标题，告诉我能否改字并保留原动画。
先不要修改工程，也不要安装任何工具。
```

> 提示：如果本仓库就是当前工作目录，路径直接写 `START.md`。如果 AI 无法访问本地目录，可先把对应的 `SKILL.md` 发给它，再按需补充其引用的参考文档。

### 方式二：安装到当前项目供客户端点名调用（可选）

如果希望在客户端里直接用 `$resolve-...` 点名调用技能，可在**目标项目根目录**运行以下命令（需要 Git 与带 `npx` 的 Node.js）。以下命令均只安装在当前项目内，不会改动用户全局目录：

```sh
# 查看仓库中的全部 13 个技能
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --list

# 仅安装当前要用的单个技能
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --skill resolve-fusion-templates --agent codex -y

# 在当前项目为 Codex 安装全部 13 个技能
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --agent codex -y

# 在当前项目为 CodeBuddy 和 Claude Code 安装模板相关的 3 个技能
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --skill resolve-template-library --skill resolve-fusion-templates --skill resolve-fusion-recipes --agent codebuddy --agent claude-code -y
```

如果已将仓库下载或解压到项目下的 `davinci-resolve-skills/`，可将命令中的 GitHub 地址替换为 `./davinci-resolve-skills`。安装后可用 `npx skills list` 检查结果，并新开会话使其生效。更新前建议先备份对同名技能的本地修改。

## 让模型制作骨架屏片头和片尾

先从[骨架屏小样](skills/resolve-motion/references/skeleton.md)开始。匿名模式用占位线、抽象图形和自绘按钮，离线生成两段无声 MOV。下面这段可以直接交给模型。

```text
读 START.md，用 resolve-motion 做两段各 4 秒的匿名小样，24 fps，640×360。
片头从骨架屏推进，三层依次落位。片尾拉回，点赞、投币、收藏分别在第 31、50、71 帧点亮。
片尾要叠在动态背景上。只生成素材并检查落点、透明区域和首尾帧，不改工程。
用 --public-summary，输出放在仓库外。不要使用真实账号、截图或项目素材。
```

## Fusion 花字和转场怎么用

模板相关的三个技能可以一起安装。已有仓库时直接打开对应步骤。下列任务都可以作为发给模型的第一句话。

| 想做的事 | 可以直接交给模型的任务 |
|---|---|
| [套用动态背景和转场](skills/resolve-template-library/references/operation.md) | 用 `$resolve-template-library` 在效果库核实动态背景和一个彩虹类转场。在工作副本把背景放到透明骨架层下方，检查实际剪点与两侧余量，再把转场放在剪点上。回读并验图。 |
| [复用包里的花字](skills/resolve-template-library/references/reuse.md) | 用 `$resolve-template-library` 检查我给的 .drfx，找能换字的气泡和短标题，跳过装饰贴纸，先别安装。 |
| [原生标题和生成器分轨](skills/resolve-fusion-templates/references/native.md) | 用 `$resolve-fusion-templates` 在副本上把笔刷标题和图表生成器放在两个上层轨。主副标题和标签都要能在检查器直接改，验图检查中文和人脸遮挡。 |
| [保留逐字动画](skills/resolve-fusion-templates/references/first-title.md) | 用 `$resolve-fusion-templates` 在独立试验时间线试一条，把文案换成“灵感从哪来？”，看换字前后同样的六帧。 |
| [新做 Text+ 动画](skills/resolve-fusion-recipes/references/recipes.md) | 用 `$resolve-fusion-recipes` 在试验标题上做弹跳、停留、缩小退场，核对峰值帧和最后一帧，保留可编辑关键帧。 |
| [核对章节切换和花字时机](skills/resolve-template-library/references/cue.md) | 只读检查从章节卡回到人物的两秒转场。列出真正的剪点、叠加层和重复效果，再核对花字与原声的时间差。 |

## 技能总览（全部 13 个技能）

按你要完成的剪辑任务选择对应技能，每次聚焦一项任务即可：

| 适用场景 | 技能入口 | 完成后可验证的结果 |
|---|---|---|
| 访谈选段、上下集取舍、开场和话题规划 | [resolve-podcast](skills/resolve-podcast/SKILL.md) | 有原声依据的选段表、预告与示意画面安排 |
| 从原始文件建立初剪、处理重录和变帧率 | [resolve-rough-cut](skills/resolve-rough-cut/SKILL.md) | 初剪计划、试片、FCPXML 与导入核对 |
| 确认免费版连接状态、中文菜单与工程副本备份 | [resolve-session](skills/resolve-session/SKILL.md) | 当前工程名、实际时间线规格、可用通道与备份副本 |
| 插入补片、旧卡原位换等长动画、修复转场提前露页 | [resolve-edit](skills/resolve-edit/SKILL.md) | 精确帧区间、媒体 ID、备选镜头与前后关键帧 |
| 查找本机内置、第三方或共享的标题/转场/效果模板 | [resolve-template-library](skills/resolve-template-library/SKILL.md) | 模板分类、同名候选、公开控件线索与剪点余量 |
| 修改已有 Fusion 模板/宏实例的文字、数值或位置 | [resolve-fusion-templates](skills/resolve-fusion-templates/SKILL.md) | 合成名、节点与输入 ID、修改前旧值与写入后回读 |
| 制作原生逐字出现、滑入停留与渐变等 Fusion 动画 | [resolve-fusion-recipes](skills/resolve-fusion-recipes/SKILL.md) | 按实际帧率生成的关键帧参数与对应验图帧号 |
| 生成骨架屏片头、三连片尾、姓名条、说明页、流程图和分段导航 | [resolve-motion](skills/resolve-motion/SKILL.md) | MOV 文件、动作落点与抽查帧，可选透明背景和 MCP 放置参数 |
| 加标志片头、修订 SRT、按帧同步章节 | [resolve-captions](skills/resolve-captions/SKILL.md) | 时间映射、修订字幕、章节数据与可选的前插时间线 |
| 匹配不同机位的曝光、白平衡与肤色 | [resolve-color](skills/resolve-color/SKILL.md) | 参考帧、单镜头试调、相邻剪点与导出对照 |
| 调整人声与配乐平衡，同时保护响指等短促音效 | [resolve-audio](skills/resolve-audio/SKILL.md) | LUFS、真峰值、音效位置、[分段试听和多版对比](skills/resolve-audio/references/listen.md#短样与多版对比) |
| 排查画面卡顿、拖影、局部偏色或噪点问题 | [resolve-qc](skills/resolve-qc/SKILL.md) | 时间戳异常与画面运动候选分列及逐帧复核结论 |
| 试渲片段、整片渲染，校验音轨保留与章节信息 | [resolve-delivery](skills/resolve-delivery/SKILL.md) | 指定渲染任务状态、编码参数、完整解码与音视频流校验 |

**实用参考与演练**　[片头与字幕同步](skills/resolve-captions/references/retime.md) · [压缩已有成片](skills/resolve-delivery/references/compact.md) · [纯 MCP 演练](examples/mcp-only.md) · [带辅助脚本的完整演练](examples/operator.md) · [已有内部模板改字](skills/resolve-fusion-templates/references/controls.md) · [制作可复用的宏](skills/resolve-fusion-templates/references/insert.md) · [分层动画参数](skills/resolve-motion/references/render.md)

## MCP 连接自检

启用 MCP 并打开达芬奇工程后，建议先发送一条**只读检查**指令，确认工具连接正常再进行任何修改：

1. 在宿主工具列表中确认能看到 `resolve_pilot_status` 和 `get_resolve_state`（若带有命名空间前缀则保留）。若看不到，先检查 MCP 服务端是否已在客户端中启用。
2. 如需操作内部 Fusion 模板，顺带确认 `run_lua`、`add_title`、`keyframe_fusion`、`timeline_frames` 等工具是否可用。若当前环境不支持 Lua 桥接，可按参考文档在达芬奇检查器中手动核对。
3. 文档中的 `tool_name({...})` 表示调用对应 MCP 工具并将括号内的 JSON 作为参数传入，请勿当作终端命令粘贴执行。如果 MCP 返回的是手动 Lua 文本（`manual` 通道），需实际执行并回读后再确认结果。

**只读自检示例**（直接读取文件时，将 `$技能名` 替换为对应 `SKILL.md` 路径）：

```text
用 $resolve-session 只读核对当前工程、时间线帧率和画幅。说明可用通道，不要写入。
```

```text
用 $resolve-fusion-templates 查看 V2 第二个同名标题的公开文字控件。
只报告能否安全改字和判断依据，暂不写入。
```

## 辅助脚本与注意事项

- **按需使用本地脚本**：查找模板、改字、剪辑等基础工作可直接通过 MCP 完成；批量扫描本机模板包、渲染透明 MOV、瞬态保护音频试听和严格媒体校验需要 Python / FFmpeg / Pillow 等依赖，详见 [辅助脚本与维护](DEVELOPMENT.md)。
- **素材与隐私边界**：模板文件、字体、媒体素材和插件均由使用者自行提供。加密、缺少依赖或仅注册到界面的模板可能需要在达芬奇检查器中手动操作。请勿将真实工程媒体、访问令牌或包含私有路径的日志提交到公开仓库。
