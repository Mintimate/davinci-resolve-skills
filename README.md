<p align="center">
  <img src="assets/logo.png" width="128" height="128" alt="DaVinci Resolve Skills 项目图标">
</p>

<h1 align="center">DaVinci Resolve Skills</h1>

<p align="center">
  让 AI 帮你用达芬奇（DaVinci Resolve）剪视频的中文技能包<br>
  从筛选原片、粗剪上轨，到花字动效、配音混音、调色、字幕与成品导出
</p>

<p align="center">
  <a href="#快速开始"><strong>快速开始</strong></a> ·
  <a href="#前置条件连接达芬奇-mcp"><strong>免费版 MCP 推荐</strong></a> ·
  <a href="#常见玩法复制就能用"><strong>常见玩法</strong></a> ·
  <a href="#技能总览全部-16-个技能"><strong>技能总览</strong></a> ·
  <a href="START.md"><strong>任务入口</strong></a> ·
  <a href="https://github.com/Mintimate/davinci-resolve-skills">GitHub 仓库</a>
</p>

<p align="center">
  <a href="#这是什么">这是什么</a> ·
  <a href="examples/mcp-only.md">纯 MCP 演练</a> ·
  <a href="examples/interview.md">从零开始剪辑</a> ·
  <a href="examples/operator.md">已有工程修改</a> ·
  <a href="#mcp-连接自检">连接自检</a> ·
  <a href="DEVELOPMENT.md">辅助脚本与开发</a>
</p>

## 这是什么

这是一套给 AI 编程助手（如 Codex、Claude Code、CodeBuddy 等）准备的**达芬奇剪辑操作手册与工具包**（作者 **Mintimate**）。

你可以这样理解它和 MCP 的分工：

- **达芬奇 MCP** 是 AI 的“手脚”，负责连上 DaVinci Resolve 并点击、读取、修改工程。
- **本技能包** 是 AI 的“剪辑 SOP”，教它先看清现场再动手，减少乱改工程、覆盖原时间线或盲目猜参数的情况。

全套按常见剪辑环节拆成了 **16 个独立技能**，主打几件实用原则：

- **先看再改，改前留底**：修改已有工程前先确认备份并建工作副本；每次改完都会回读状态并抽帧看画面，确认真生效了才算完。
- **按需加载，不撑爆上下文**：每次只加载当前步骤对应的技能；听配音先截短样、看画面先看小拼图、长任务可用[交接卡](skills/resolve-session/references/state.md)分阶段换新对话。
- **上手简单，按项目隔离**：把仓库链接直接丢给 AI，就能把技能装到当前项目里（不动全局环境）；不想装依赖也可以直接让 AI 读本地的 `START.md`。常规剪辑直接走 MCP，只有批量查模板、按帧同步字幕、生成透明动效或严格验收成片时，才按需用到随附的 Python 脚本。

## 前置条件：连接达芬奇 MCP

推荐搭配 **[Mintimate/davinci-resolve-mcp-free](https://github.com/Mintimate/davinci-resolve-mcp-free)** 的 `main` 分支。它提供 `resolve-pilot` 服务，支持中文控制台、原生 Fusion 模板放置和节点检查。下面的技能安装命令只安装技能，MCP 服务需另行配置。

**首次安装 MCP** 时，按[从源码安装本分支](https://github.com/Mintimate/davinci-resolve-mcp-free#install-this-fork)准备 Python 3.11+、FFmpeg 和 ffprobe。以下是 macOS 示例，在存放代码的目录运行一次。

```sh
git clone --branch main https://github.com/Mintimate/davinci-resolve-mcp-free.git
cd davinci-resolve-mcp-free
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[ui]"
```

将客户端的 `resolve-pilot` 启动命令指向检出目录中 `.venv/bin/resolve-pilot` 的**绝对路径**，保留默认 `full` 工具集。Windows 使用 `.venv\Scripts\resolve-pilot.exe`。其他平台、转录依赖和[各客户端配置示例](https://github.com/Mintimate/davinci-resolve-mcp-free#connecting-your-agent)见 MCP 仓库。

**已经安装过 MCP** 时，先做[连接自检](#mcp-连接自检)。PyPI 同名包和我们的分支可能显示相同版本号。使用其他 MCP 或 Studio 接口也可以，按实际工具列表和参数选择路径。只做剪辑规划、听短样或压缩文件时可离线操作。

本分支的批量剪辑、指定渲染任务与归档接口见 [MCP 教程工作流分支](https://github.com/Mintimate/davinci-resolve-mcp-free/tree/feat/tutorial-workflows)。如需这些功能，检出相应分支后再安装。技能也可直接从本地检出目录安装，避免默认分支版本不同。

## 快速开始

### 方式一：把仓库链接丢给 AI，项目级安装（推荐）

在你的剪辑项目目录里打开 AI 客户端（Codex、Claude Code、CodeBuddy 等），**直接把仓库 URL 发给它**，让它把技能安装到**当前项目**即可（不会改动你的全局配置）：

```text
帮我把 https://github.com/Mintimate/davinci-resolve-skills.git 里的达芬奇剪辑技能安装到当前项目（只做项目级安装，不要全局安装）。
装好后列出已安装的技能名，先不要修改达芬奇工程。
```

如果你只想先试用某几个技能（比如只改 Fusion 花字），也可以直接说清楚：

```text
帮我从 https://github.com/Mintimate/davinci-resolve-skills.git 只安装模板相关的 3 个技能到当前项目：
resolve-template-library、resolve-fusion-templates、resolve-fusion-recipes（不要全局安装）。
```

**如果你习惯自己敲命令**，在**项目根目录**执行以下等效命令即可（需要 Git 和带 `npx` 的 Node.js，全部仅作用于当前项目）：

```sh
# 查看仓库里全部 16 个技能
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --list

# 只安装当前要用到的单个技能
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --skill resolve-fusion-templates --agent codex -y

# 为 Codex 在当前项目安装全部 16 个技能
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --agent codex -y

# 为 CodeBuddy 和 Claude Code 安装模板/花字相关的 3 个技能
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --skill resolve-template-library --skill resolve-fusion-templates --skill resolve-fusion-recipes --agent codebuddy --agent claude-code -y
```

装好后可用 `npx skills list` 确认，**新开一次对话**即可直接用 `$resolve-...` 点名调用（更新前建议先备份自己改过的同名技能）：

**示例 1：手里有一堆原片，想先出初剪方案**（完整流程见[从零开始剪辑示例](examples/interview.md)）

```text
用 $resolve-rough-cut 先帮我看当前目录原始素材的画面和原声，整理出开场候选、重录怎么取舍和需要我确认的地方，先别改工程。
```

**示例 2：想改现有时间线里的花字，但不想弄坏动画**

```text
用 $resolve-fusion-templates 查一下 V2 轨道上第二个同名标题，告诉我能不能直接改字并保留原来的动画。先只检查不修改。
```

### 方式二：不想安装依赖时，直接让 AI 读本地 `START.md`

如果本机没装 Node.js / `npx`，或者你只想临时试用，可以把本仓库放到项目旁边（如 `davinci-resolve-skills/`），保留同级的 `skills/` 目录，直接让 AI 读取 [START.md](START.md)：

```text
先读 davinci-resolve-skills/START.md，只加载这次任务需要的技能。
帮我检查 V2 上第二个同名标题能否改字并保留原动画，先只查不改，也不要安装任何工具。
```

> 提示：如果本仓库已下载到本地（如 `./davinci-resolve-skills`），上面 `npx skills add` 里的 GitHub 链接也可以直接替换成 `./davinci-resolve-skills`。如果 AI 无法访问本地目录，直接把对应技能的 `SKILL.md` 内容发给它即可。

## 常见玩法（复制就能用）

### 玩法 A：离线做一对骨架屏片头和三连片尾

想先看动画节奏又不想暴露真实账号和素材？可以从[骨架屏小样](skills/resolve-motion/references/skeleton.md)入手。它用简洁的色块、占位线和自绘按钮离线生成两段无声 MOV 小样，确认节奏没问题后再换文字、配色或套进正片。直接复制下面这段发给 AI：

```text
读 START.md，用 resolve-motion 做两段各 4 秒的匿名小样，24 fps，640×360。
片头从骨架屏推进，三层依次落位。片尾拉回，点赞、投币、收藏分别在第 31、50、71 帧点亮。
片尾要叠在动态背景上。只生成素材并检查落点、透明区域和首尾帧，不改工程。
用 --public-summary，输出放在仓库外。不要使用真实账号、截图或项目素材。
```

### 玩法 B：用 Fusion 模板做花字、动态背景和转场

如果平时常折腾花字、背景和转场，建议一起用 `resolve-template-library`、`resolve-fusion-templates`、`resolve-fusion-recipes` 这三个技能。下面这些句子都可以直接作为开场指令发给 AI：

| 你想做什么 | 可以直接发给 AI 的话 |
|---|---|
| [给片头片尾套动态背景和转场](skills/resolve-template-library/references/operation.md) | 用 `$resolve-template-library` 在效果库核实动态背景和一个彩虹类转场。在工作副本把背景放到透明骨架层下方，检查实际剪点与两侧余量，再把转场放在剪点上。回读并验图。 |
| [从 .drfx 模板包里挑能改字的花字](skills/resolve-template-library/references/reuse.md) | 用 `$resolve-template-library` 检查我给的 .drfx，找能换字的气泡和短标题，跳过装饰贴纸，先别安装。 |
| [把标题和图表放到上层轨且保留可编辑](skills/resolve-fusion-templates/references/native.md) | 用 `$resolve-fusion-templates` 在副本上把笔刷标题和图表生成器放在两个上层轨。主副标题和标签都要能在检查器直接改，验图检查中文和人脸遮挡。 |
| [给花字换文案同时保留逐字动画](skills/resolve-fusion-templates/references/first-title.md) | 用 `$resolve-fusion-templates` 在独立试验时间线试一条，把文案换成“灵感从哪来？”，看换字前后同样的六帧。 |
| [从零给 Text+ 加弹跳入场/退场动画](skills/resolve-fusion-recipes/references/recipes.md) | 用 `$resolve-fusion-recipes` 在试验标题上做弹跳、停留、缩小退场，核对峰值帧和最后一帧，保留可编辑关键帧。 |
| [排查章节转场时机和花字对词偏差](skills/resolve-template-library/references/cue.md) | 只读检查从章节卡回到人物的两秒转场。列出真正的剪点、叠加层和重复效果，再核对花字与原声的时间差。 |

### 玩法 C：录屏教程与定稿配音

可以直接交给助手这段任务。需要了解从预检到恢复验证的完整过程时，读[教程演练](examples/tutorial.md)。

```text
读 START.md。按定稿配音和 SRT 对齐操作录屏，给双行字幕和章节条留位置。
先生成本地剪辑表，列出缺少的素材和需要回看的动作，暂不改工程。
```

新版 resolve-pilot 可选 `RESOLVE_PILOT_TOOLSET=timeline`，适合以现成素材组接和交付为主的任务。找模板、操作 Fusion 或转录原片时用完整工具集。长轨道先看汇总，按需取页。旧版缺少批量接口时，可独立使用各技能的离线脚本。

## 技能总览（全部 16 个技能）

不用一次全看，按你当下要做的事选一个就行：

| 你想解决什么问题 | 对应技能 | AI 会帮你交付什么 |
|---|---|---|
| 访谈/播客选段、拆分上下集、挑预告金句 | [resolve-podcast](skills/resolve-podcast/SKILL.md) | 带原声时间依据的选段表、预告和画面建议 |
| 从一堆零散原片开始粗剪、剔除重录、修变帧率 | [resolve-rough-cut](skills/resolve-rough-cut/SKILL.md) | 初剪清单、预览试片、FCPXML 及导入核对 |
| 配音对版、按字幕锚点重排镜头和拟音 | [resolve-conform](skills/resolve-conform/SKILL.md) | 本地剪辑表、同步字幕与章节、回读差异 |
| 教程剪辑、把讲解与录屏操作对齐 | [resolve-tutorial](skills/resolve-tutorial/SKILL.md) | 可读的操作指引、高亮位置与字幕避让 |
| 确认免费版连没连上、中文界面排错、开改前做备份副本 | [resolve-session](skills/resolve-session/SKILL.md) | 当前项目/时间线真实规格、可用通道与安全工作副本 |
| 补镜头、原位替换等长片段、修复转场提前穿帮 | [resolve-edit](skills/resolve-edit/SKILL.md) | 精确落点帧区间、媒体 ID、备选镜头与前后帧对照 |
| 在内置或第三方包里找标题、转场、效果模板 | [resolve-template-library](skills/resolve-template-library/SKILL.md) | 模板类型、同名区分、能否改字及转场余量检查 |
| 修改时间线上已有 Fusion 模板/宏的文字、字号或位置 | [resolve-fusion-templates](skills/resolve-fusion-templates/SKILL.md) | 目标节点与控件名、改前旧值、写入后回读与验图 |
| 给 Fusion 标题做原生逐字出现、滑入停留、淡入淡出 | [resolve-fusion-recipes](skills/resolve-fusion-recipes/SKILL.md) | 按当前帧率算好的关键帧参数和抽帧验证清单 |
| 做骨架屏片头、三连片尾、姓名条、说明页、流程图或进度条 | [resolve-motion](skills/resolve-motion/SKILL.md) | 成品 MOV（支持透明通道）、抽查帧及上轨放置参数 |
| 加完片头后同步平移 SRT 字幕、更新章节时间点 | [resolve-captions](skills/resolve-captions/SKILL.md) | 时间换算表、更新后的字幕与章节，以及可选的前插时间线 |
| 拉齐不同机位的亮度、白平衡和肤色 | [resolve-color](skills/resolve-color/SKILL.md) | 参考帧、单镜头试调结果、相邻镜头衔接与导出对比 |
| 对比多版配音、平衡人声和 BGM、保护响指等短音效 | [resolve-audio](skills/resolve-audio/SKILL.md) | 响度（LUFS）与峰值数据、音效位置、[分段试听和多版对比](skills/resolve-audio/references/listen.md#短样与多版对比) |
| 排查画面卡顿、鼠标跳帧、偏色或局部噪点 | [resolve-qc](skills/resolve-qc/SKILL.md) | 帧间隔异常与画面突变清单，以及逐帧复核结论 |
| 试渲片段、整片导出、检查音画流和章节是否完整 | [resolve-delivery](skills/resolve-delivery/SKILL.md) | 渲染任务进度、编码规格、全片解码与音视频流校验 |
| 归档、跨版本依赖检查 | [resolve-archive](skills/resolve-archive/SKILL.md) | DRP、DRT、恢复包与清理候选报告 |

**更多实用文档与演练**

- **上手演练**：[纯 MCP 演练](examples/mcp-only.md) · [带辅助脚本的完整演练](examples/operator.md)
- **常见专题**：[片头与字幕同步](skills/resolve-captions/references/retime.md) · [压缩已有成片](skills/resolve-delivery/references/compact.md) · [已有内部模板改字](skills/resolve-fusion-templates/references/controls.md) · [制作可复用的宏](skills/resolve-fusion-templates/references/insert.md) · [分层动画参数](skills/resolve-motion/references/render.md)

## MCP 连接自检

1. 在客户端确认 `resolve_pilot_status` 和 `get_resolve_state` 可见。若要用本分支的完整功能，再查 `inspect_fusion`、`insert_fusion_template` 和 `reset_console`。缺工具时核对启动路径和 `RESOLVE_PILOT_TOOLSET`，重启 MCP 服务后刷新工具列表。
2. 打开目标工程。在 macOS 免费版 21.1.2 及以上，先让 AI 调用 `resolve_pilot_status({})`。`channel="console"` 时，直接用 `get_resolve_state({})` 回读项目名。仅看到项目管理器时，先进入工程。
3. 需要验证控制台时调用 `setup_bridge({"action":"start"})`。中文版入口是「工作区 → 控制台」。`console_ready=true` 且 `bridge_running=false` 表示控制台已应答。我们在 Mac App Store 免费版 **21.2.2.9** 上只读核实了版本、中文项目名和空时间线列表。更多情况见[连接排错](skills/resolve-session/references/connect.md)。

以上调用由 AI 通过 MCP 执行。`manual` 返回的 Lua 需要另外执行并核实结果。

**两条可以直接复制的“只读体检”指令**（如果不安装技能，把 `$技能名` 换成对应的 `SKILL.md` 路径）：

```text
用 $resolve-session 只读核对当前工程、时间线帧率和画幅。说明可用通道，不要写入。
```

```text
用 $resolve-fusion-templates 查看 V2 第二个同名标题的公开文字控件。
只报告能否安全改字和判断依据，暂不写入。
```

## 常见问题与注意事项

- **技能还需要单独安装 Python 吗？** 如果宿主已连接可用的 MCP，常规调用无需再装辅助脚本依赖。自行部署推荐的 MCP 需要 Python 3.11+。批量扫描、制作透明动效或严格验收的额外依赖见 [辅助脚本与维护](DEVELOPMENT.md)。
- **长视频剪着剪着容易触发上下文压缩怎么办？** 推荐按阶段拆开对话（比如「粗剪」→「花字动效」→「音频/调色」→「审片交付」），每个阶段结束让 AI 按 [交接卡](skills/resolve-session/references/state.md) 总结当前副本名、时间区间和待核项，新开对话贴进去接着做即可。
- **素材与隐私边界**：模板文件、字体、视频素材和插件均需自行准备；加密、缺依赖或只注册在界面的模板有时需要在达芬奇检查器中手动微调。请不要把真实工程素材、访问令牌或带本机私有路径的日志提交到公开仓库。
