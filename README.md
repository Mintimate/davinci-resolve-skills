<p align="center">
  <img src="assets/logo.png" width="128" height="128" alt="DaVinci Resolve Skills 项目图标">
</p>

<h1 align="center">DaVinci Resolve Skills</h1>

<p align="center">
  让 AI 助手帮你操作达芬奇（DaVinci Resolve）剪视频的中文技能包<br>
  覆盖选素材、粗剪、花字动效、配音混音、调色、字幕，一直到导出成片
</p>

<p align="center">
  <a href="#这是什么"><strong>这是什么</strong></a> ·
  <a href="#技能总览全部-17-个技能"><strong>技能总览</strong></a> ·
  <a href="#前置条件连接达芬奇-mcp"><strong>连接 MCP</strong></a> ·
  <a href="#快速开始"><strong>快速开始</strong></a> ·
  <a href="#常见玩法复制就能用"><strong>常见玩法</strong></a> ·
  <a href="https://github.com/Mintimate/davinci-resolve-skills">GitHub 仓库</a> ·
  <a href="README.en.md">English</a>
</p>

<p align="center">
  <a href="START.md">任务入口</a> ·
  <a href="examples/mcp-only.md">纯 MCP 演练</a> ·
  <a href="examples/interview.md">从零开始剪辑</a> ·
  <a href="examples/operator.md">修改已有工程</a> ·
  <a href="#mcp-连接自检">连接自检</a> ·
  <a href="DEVELOPMENT.md">辅助脚本与开发</a>
</p>

## 这是什么

这是一套写给 AI 助手（Codex、Claude Code、CodeBuddy 等）的**达芬奇剪辑技能包**，作者 **Mintimate**。

它需要和达芬奇 MCP 搭配使用，两者分工如下：

- **MCP 负责“动手”**：连接 DaVinci Resolve，读取和修改工程。
- **技能负责“怎么做”**：告诉 AI 每类剪辑任务该按什么步骤做、在哪里检查，避免它乱改工程、覆盖原时间线或凭空猜参数。

所有技能都遵循三条原则：

- **先看再改，改前留底**：修改已有工程前，先建一份工作副本；改完后回读状态并抽帧看画面，确认真的生效才算完成。
- **用到哪个加载哪个**：每次只加载当前任务需要的技能。听音频先截短样，看画面先看缩略拼图，尽量节省上下文。长任务可以用[交接卡](skills/resolve-session/references/state.md)分阶段换新对话。
- **只装在当前项目**：技能安装在项目目录里，不改动全局配置。常规剪辑只需要 MCP；只有批量查模板、按帧对齐字幕、生成透明动效、调用 Blender 渲染或严格验收成片时，才会用到附带的 Python 脚本。

## 技能总览（全部 17 个技能）

不用全部记住。找到你要做的事，在对话里用 `$技能名` 点名即可。如果不确定该用哪个，直接描述需求，或者让 AI 先读 [START.md](START.md) 自己挑选。

### 连接与备份（建议第一步）

| 技能 | 能帮你做什么 | 你会拿到 |
|---|---|---|
| [resolve-session](skills/resolve-session/SKILL.md) | 检查 MCP 是否连上达芬奇（支持免费版和中文界面），排查连接问题，开改前备份并建工作副本 | 当前工程和时间线的真实规格、可用的连接方式、安全的工作副本 |

### 选素材与粗剪

| 技能 | 能帮你做什么 | 你会拿到 |
|---|---|---|
| [resolve-podcast](skills/resolve-podcast/SKILL.md) | 访谈、播客选段，拆分上下集，挑预告金句 | 带原声时间点的选段表、预告方案和画面建议 |
| [resolve-rough-cut](skills/resolve-rough-cut/SKILL.md) | 从一堆零散原片开始粗剪，剔除重录片段，处理变帧率素材 | 初剪清单、预览小样、FCPXML 文件及导入核对结果 |
| [resolve-conform](skills/resolve-conform/SKILL.md) | 配音定稿后，按字幕时间点重新排列镜头和拟音 | 本地剪辑表、同步后的字幕与章节、改动前后差异 |
| [resolve-tutorial](skills/resolve-tutorial/SKILL.md) | 剪录屏教程，让讲解和屏幕操作对上 | 操作提示框、局部放大位置，并避开字幕区域 |

### 精剪与包装

| 技能 | 能帮你做什么 | 你会拿到 |
|---|---|---|
| [resolve-edit](skills/resolve-edit/SKILL.md) | 补镜头、原位替换等长片段、修复转场提前穿帮 | 精确到帧的落点、媒体 ID、备选镜头和前后帧对照 |
| [resolve-template-library](skills/resolve-template-library/SKILL.md) | 在内置或第三方模板包里找标题、转场、动态背景 | 模板类型、同名模板区分、能否改字、转场余量是否够用 |
| [resolve-fusion-templates](skills/resolve-fusion-templates/SKILL.md) | 修改时间线上已有 Fusion 模板的文字、字号或位置，并保留原动画 | 目标节点和控件名、修改前的旧值、写入后的回读与截图核对 |
| [resolve-fusion-recipes](skills/resolve-fusion-recipes/SKILL.md) | 给 Fusion 标题从零做动画：逐字出现、滑入停留、弹跳、淡入淡出 | 按当前帧率算好的关键帧参数和抽帧检查清单 |
| [resolve-motion](skills/resolve-motion/SKILL.md) | 制作骨架屏片头、三连片尾、姓名条、说明页、流程图、进度条 | 成品 MOV（支持透明背景）、抽查帧和上轨放置参数 |
| [resolve-blender](skills/resolve-blender/SKILL.md) | 在本机渲染 Blender 三维镜头，试帧、断点续渲、检查透明边缘 | PNG 帧序列、透明 ProRes 4444 或全幅 422 HQ 视频，可选上轨参数 |
| [resolve-captions](skills/resolve-captions/SKILL.md) | 加片头或删段后，整体平移 SRT 字幕并更新章节时间 | 时间换算表、更新后的字幕和章节，可选生成新时间线 |

### 声音与画面

| 技能 | 能帮你做什么 | 你会拿到 |
|---|---|---|
| [resolve-audio](skills/resolve-audio/SKILL.md) | 对比多版配音，平衡人声和背景音乐，保护响指等短音效不被压掉 | 响度（LUFS）和峰值数据、音效位置、[分段试听与多版对比](skills/resolve-audio/references/listen.md#短样与多版对比) |
| [resolve-color](skills/resolve-color/SKILL.md) | 统一不同机位的亮度、白平衡和肤色 | 参考帧、单镜头试调结果、相邻镜头衔接和导出前后对比 |

### 审片、导出与归档

| 技能 | 能帮你做什么 | 你会拿到 |
|---|---|---|
| [resolve-qc](skills/resolve-qc/SKILL.md) | 只读检查成片：卡顿、鼠标跳帧、闪帧、偏色、局部噪点 | 异常帧和画面突变清单，以及逐帧复核结论 |
| [resolve-delivery](skills/resolve-delivery/SKILL.md) | 试渲片段、整片导出，检查音视频流和章节是否完整，压缩成片 | 渲染进度、编码规格、全片解码与音视频流校验结果 |
| [resolve-archive](skills/resolve-archive/SKILL.md) | 工程归档，检查跨版本的素材依赖 | DRP、DRT 文件、恢复包和可清理文件清单 |

### 常见组合

一个完整项目通常会依次用到多个技能，可以参考下面的顺序：

| 场景 | 推荐顺序 |
|---|---|
| 从零剪一期访谈或播客 | `resolve-session` → `resolve-podcast` / `resolve-rough-cut` → `resolve-edit` → `resolve-captions` → `resolve-audio` → `resolve-color` → `resolve-qc` → `resolve-delivery` |
| 只想改花字、加转场 | `resolve-template-library` → `resolve-fusion-templates` 或 `resolve-fusion-recipes` |
| 剪录屏教程 | `resolve-session` → `resolve-tutorial` / `resolve-conform` → `resolve-captions` → `resolve-delivery` |
| 做片头片尾动效 | `resolve-motion` → `resolve-edit`（放上轨道）→ `resolve-captions`（字幕整体后移） |
| 插入三维装配演示 | `resolve-blender` → `resolve-edit` 或 `resolve-conform` → `resolve-qc` |
| 项目收尾 | `resolve-qc` → `resolve-delivery` → `resolve-archive` |

**更多文档与演练**

- **上手演练**：[纯 MCP 演练](examples/mcp-only.md) · [从零开始剪辑](examples/interview.md) · [带辅助脚本的完整演练](examples/operator.md) · [录屏教程演练](examples/tutorial.md)
- **常见专题**：[片头与字幕同步](skills/resolve-captions/references/retime.md) · [压缩已有成片](skills/resolve-delivery/references/compact.md) · [修改模板内部文字](skills/resolve-fusion-templates/references/controls.md) · [制作可复用的宏](skills/resolve-fusion-templates/references/insert.md) · [分层动画参数](skills/resolve-motion/references/render.md)

## 前置条件：连接达芬奇 MCP

推荐使用 **[Mintimate/davinci-resolve-mcp-free](https://github.com/Mintimate/davinci-resolve-mcp-free)** 的 `main` 分支。它提供 `resolve-pilot` 服务，支持中文控制台、放置原生 Fusion 模板和检查节点。

> 注意：后面“快速开始”里的命令只安装技能，MCP 服务需要你按本节单独配置。

**第一次安装 MCP**：需要 Python 3.11+、FFmpeg 和 ffprobe，详见[从源码安装](https://github.com/Mintimate/davinci-resolve-mcp-free#install-this-fork)。以 macOS 为例，在你存放代码的目录执行一次：

```sh
git clone --branch main https://github.com/Mintimate/davinci-resolve-mcp-free.git
cd davinci-resolve-mcp-free
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[ui]"
```

然后在 AI 客户端的 MCP 配置里，把 `resolve-pilot` 的启动命令设为 `.venv/bin/resolve-pilot` 的**绝对路径**（Windows 为 `.venv\Scripts\resolve-pilot.exe`），工具集保持默认的 `full`。其他平台、语音转录依赖和[各客户端配置示例](https://github.com/Mintimate/davinci-resolve-mcp-free#connecting-your-agent)请看 MCP 仓库。

**已经装过 MCP**：先做一次[连接自检](#mcp-连接自检)。PyPI 上的同名包和本分支可能显示相同版本号，自检可以确认你用的是哪一个。

**其他说明**：

- 使用其他 MCP 或 Studio 版接口也可以，AI 会根据实际可用的工具和参数调整做法。
- 只做剪辑规划、试听短样或压缩文件时，不连接达芬奇也能离线完成。
- [Mintimate MCP 主分支](https://github.com/Mintimate/davinci-resolve-mcp-free)已支持批量剪辑、指定渲染任务和工程归档。先核对客户端实际列出的工具。单独渲染 Blender 素材时可以离线完成。

## 快速开始

### 方式一：把仓库链接发给 AI，安装到当前项目（推荐）

在你的剪辑项目目录里打开 AI 客户端，把下面这段话发给它。技能只会装到当前项目，不影响全局配置：

```text
帮我把 https://github.com/Mintimate/davinci-resolve-skills.git 里的达芬奇剪辑技能安装到当前项目（只做项目级安装，不要全局安装）。
装好后列出已安装的技能名，先不要修改达芬奇工程。
```

如果只想先试几个技能（比如只改 Fusion 花字），说清楚要哪几个即可：

```text
帮我从 https://github.com/Mintimate/davinci-resolve-skills.git 只安装模板相关的 3 个技能到当前项目：
resolve-template-library、resolve-fusion-templates、resolve-fusion-recipes（不要全局安装）。
```

**习惯自己敲命令？** 在**项目根目录**执行以下命令即可，效果相同（需要 Git 和带 `npx` 的 Node.js，只影响当前项目）：

```sh
# 列出仓库里全部 17 个技能
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --list

# 只安装一个技能
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --skill resolve-fusion-templates --agent codex -y

# 为 Codex 安装全部 17 个技能
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --agent codex -y

# 为 CodeBuddy 和 Claude Code 安装模板/花字相关的 3 个技能
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --skill resolve-template-library --skill resolve-fusion-templates --skill resolve-fusion-recipes --agent codebuddy --agent claude-code -y
```

安装后可以用 `npx skills list` 确认。然后**新开一个对话**，就能用 `$resolve-...` 点名调用了。（更新技能前，如果你改过同名技能，建议先备份。）

**示例 1：手里有一堆原片，想先出个粗剪方案**（完整流程见[从零开始剪辑](examples/interview.md)）

```text
用 $resolve-rough-cut 看一下当前目录的原始素材（画面和原声），整理出开场候选、重录片段该留哪条，以及需要我确认的地方。先别改工程。
```

**示例 2：想改时间线里的花字，又怕弄坏动画**

```text
用 $resolve-fusion-templates 查一下 V2 轨道上第二个同名标题，告诉我能不能直接改字并保留原来的动画。先只检查，不要修改。
```

### 方式二：不装依赖，直接让 AI 读 `START.md`

如果电脑上没有 Node.js / `npx`，或者只想临时试用，可以把本仓库下载到项目旁边（例如 `davinci-resolve-skills/`，保留其中的 `skills/` 目录），然后让 AI 读取 [START.md](START.md)：

```text
先读 davinci-resolve-skills/START.md，只加载这次任务需要的技能。
帮我检查 V2 上第二个同名标题能否改字并保留原动画。先只查不改，也不要安装任何工具。
```

> 提示：仓库已经下载到本地时，`npx skills add` 后面的 GitHub 链接也可以换成本地路径，例如 `./davinci-resolve-skills`。如果 AI 无法访问本地目录，直接把对应技能的 `SKILL.md` 内容粘贴给它即可。

## 常见玩法（复制就能用）

### 玩法 A：离线做一组骨架屏片头和三连片尾

想先试试动画节奏，又不想用真实账号和素材？可以参考[骨架屏小样](skills/resolve-motion/references/skeleton.md)。它用色块、占位线和自绘按钮离线生成两段无声 MOV，节奏满意后再换成真实文字和配色，放进正片。把下面这段发给 AI：

```text
读 START.md，用 resolve-motion 做两段各 4 秒的匿名小样，24 fps，640×360。
片头：从骨架屏推进，三层依次落位。
片尾：镜头拉回，点赞、投币、收藏分别在第 31、50、71 帧点亮，叠在动态背景上。
只生成素材，检查落点、透明区域和首尾帧，不要改工程。
加上 --public-summary，输出放到仓库外。不要使用真实账号、截图或项目素材。
```

### 玩法 B：用 Fusion 模板做花字、动态背景和转场

经常折腾花字、背景和转场的话，建议同时安装 `resolve-template-library`、`resolve-fusion-templates`、`resolve-fusion-recipes` 这三个技能。下表右列可以直接作为第一句话发给 AI：

| 你想做什么 | 直接发给 AI 的话 |
|---|---|
| [给片头片尾加动态背景和转场](skills/resolve-template-library/references/operation.md) | 用 `$resolve-template-library` 在效果库里找一个动态背景和一个彩虹类转场。在工作副本里把背景放到透明骨架层下方，检查剪点位置和两侧余量，再把转场放到剪点上。完成后回读并截图核对。 |
| [从 .drfx 模板包里挑能改字的花字](skills/resolve-template-library/references/reuse.md) | 用 `$resolve-template-library` 检查我给的 .drfx，找出能换字的气泡和短标题，跳过装饰贴纸。先别安装。 |
| [把标题和图表放到上层轨道，并保持可编辑](skills/resolve-fusion-templates/references/native.md) | 用 `$resolve-fusion-templates` 在副本里把笔刷标题和图表生成器分别放到两个上层轨道。主副标题和标签都要能在检查器里直接改。截图检查中文显示是否正常、有没有挡住人脸。 |
| [给花字换文案，同时保留逐字动画](skills/resolve-fusion-templates/references/first-title.md) | 用 `$resolve-fusion-templates` 新建一条试验时间线，把文案换成“灵感从哪来？”，对比换字前后相同的六帧。 |
| [从零给 Text+ 做弹跳入场和退场](skills/resolve-fusion-recipes/references/recipes.md) | 用 `$resolve-fusion-recipes` 在试验标题上做“弹跳入场 → 停留 → 缩小退场”，核对峰值帧和最后一帧，关键帧要保持可编辑。 |
| [排查章节转场时机和花字对不上原声](skills/resolve-template-library/references/cue.md) | 只读检查从章节卡切回人物的那段两秒转场：列出真正的剪点、叠加层和重复效果，再核对花字和原声差了多少时间。 |

### 玩法 C：录屏教程 + 定稿配音

把下面这段发给 AI 即可。想了解从预检到恢复验证的完整过程，可以看[教程演练](examples/tutorial.md)。

```text
读 START.md。按定稿配音和 SRT 字幕对齐录屏操作，给双行字幕和章节条留出位置。
先生成本地剪辑表，列出缺少的素材和需要我回看的操作，暂时不要改工程。
```

> 小技巧：新版 resolve-pilot 可以设置 `RESOLVE_PILOT_TOOLSET=timeline`，适合只用现成素材拼接和导出的任务；需要找模板、操作 Fusion 或转录原片时，请用完整工具集。轨道很长时，让 AI 先看汇总再按页查看。旧版 MCP 缺少批量接口时，可以单独使用各技能附带的离线脚本。

### 玩法 D · 把 Blender 三维动画渲成剪辑素材

可以直接使用已有的 .blend，也可以从[弹簧按钮样例](skills/resolve-blender/references/scene.md)开始。本地脚本使用 Python 和 Blender，封装无声 MOV 还需要带 `prores_ks` 的 FFmpeg 和 ffprobe。只渲染素材时无需连接 Blender 插件或达芬奇。

```text
用 $resolve-blender 检查场景，先试渲首帧、接触点和回弹帧。
按场景帧率输出透明 ProRes 4444，在深浅两种背景上看边缘。
给出 V2 第 600 帧的放置参数，暂不修改达芬奇工程。
```

详见[试帧与断点续渲](skills/resolve-blender/references/render.md)和[封装与放置](skills/resolve-blender/references/resolve.md)。

## MCP 连接自检

以下调用都由 AI 通过 MCP 完成，你只需要让它照做：

1. **确认工具可见**：客户端里能看到 `resolve_pilot_status` 和 `get_resolve_state`。如果要用本分支的完整功能，还应看到 `inspect_fusion`、`insert_fusion_template` 和 `reset_console`。缺少工具时，检查启动路径和 `RESOLVE_PILOT_TOOLSET`，重启 MCP 服务后刷新工具列表。
2. **确认连上工程**：先在达芬奇里打开目标工程（停留在项目管理器时需要先进入工程），再让 AI 调用 `resolve_pilot_status({})`。macOS 免费版 21.1.2 及以上如果返回 `channel="console"`，接着用 `get_resolve_state({})` 读出项目名即可。
3. **（可选）验证控制台**：调用 `setup_bridge({"action":"start"})`。中文版入口是「工作区 → 控制台」。返回 `console_ready=true` 且 `bridge_running=false` 表示控制台已正常响应。

> 我们已在 Mac App Store 免费版 **21.2.2.9** 上以只读方式验证了版本号、中文项目名和空时间线列表。遇到其他情况请看[连接排错](skills/resolve-session/references/connect.md)。如果返回的是 `manual` 模式下的 Lua 代码，需要你手动执行并确认结果。

**两条只读体检指令，可以直接复制**（没安装技能时，把 `$技能名` 换成对应 `SKILL.md` 的路径）：

```text
用 $resolve-session 只读核对当前工程、时间线帧率和画幅，说明有哪些可用的连接方式。不要写入。
```

```text
用 $resolve-fusion-templates 查看 V2 第二个同名标题有哪些公开的文字控件。
只报告能否安全改字以及判断依据，暂不写入。
```

## 常见问题

- **还需要单独安装 Python 吗？** 如果 AI 客户端已经连上可用的 MCP，日常使用不需要。自己部署推荐的 MCP 需要 Python 3.11+。批量扫描、制作透明动效或严格验收成片需要的额外依赖，见[辅助脚本与维护](DEVELOPMENT.md)。
- **长视频剪到一半触发上下文压缩怎么办？** 建议按阶段拆分对话，例如「粗剪」→「花字动效」→「音频/调色」→「审片导出」。每个阶段结束时，让 AI 按[交接卡](skills/resolve-session/references/state.md)总结当前副本名、时间区间和待确认事项，新开对话贴进去继续。
- **素材和隐私要注意什么？** 模板、字体、视频素材和插件需要自己准备；加密、缺少依赖或只在界面里注册的模板，有时需要在达芬奇检查器里手动微调。请不要把真实工程素材、访问令牌或含本机私有路径的日志提交到公开仓库。
- **开源协议**：本项目基于 [MIT License](LICENSE) 开源。
