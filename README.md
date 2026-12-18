# DaVinci Resolve Skills

面向中文剪辑任务的九个 Agent Skills。配合 **resolve-pilot MCP** 操作 DaVinci Resolve，也可以离线制作透明动画、试听音频和检查成片。作者 **Mintimate**。

给小模型的用法很简单。先确认工程和权限，每次只读一个技能入口，遇到分支再打开对应参考。工具调用后根据返回值决定下一步。

## 快速安装

安装 [Node.js](https://nodejs.org/)（含 npm 和 npx）与 [Git](https://git-scm.com/) 后，可通过 [Skills CLI](https://github.com/vercel-labs/skills) 直接从 GitHub 安装全部 9 个技能。仓库公开后无需仓库成员权限，私有期间需要已获授权的 Git 访问方式。

```sh
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git -g -y
```

`-g` 安装到用户级目录，省略时安装到当前项目。`-y` 跳过 Skills CLI 的交互确认。首次使用 npx 可能还会提示获取 CLI。默认按检测到的客户端安装。如需指定目标，请选下方一条命令。更新前先备份同名技能的本地改动。

### 按需安装

```sh
# 只列出技能
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --list

# 全局安装到 Codex
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git -g --agent codex -y

# 在当前项目同时供 CodeBuddy 和 Claude Code 使用
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --agent codebuddy --agent claude-code -y

# 只安装模板检索、实例编辑和原生动画配方，供当前项目的 Codex 使用
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --skill resolve-template-library --skill resolve-fusion-templates --skill resolve-fusion-recipes --agent codex -y

# 只需要其中一个技能时，保留一个 --skill 即可
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --skill resolve-template-library --agent codex -y
```

已有本地仓库或解压包时，进入包含本 README 的目录，用 `npx skills add . --list` 检查后执行 `npx skills add . -g -y`。没有 Node.js 时可以用 [Python 安装器](#python-安装器)。两种方式选一种即可。

### 验证与首次调用

1. 全局安装后运行 `npx skills list -g`，项目级安装后运行 `npx skills list`。核对所选技能后，新开客户端会话。
2. 如需操控达芬奇，另行[连接 MCP](#连接-mcp)。只生成动效或分析本地媒体时，按[离线试跑](#离线试跑)准备依赖。安装技能不会自动安装 Resolve、MCP 服务、FFmpeg、字体或 Python 包。

### 交给 AI 安装

```text
请用 npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --list 列出技能。
确认来源正确且没有同名本地修改后，用 npx skills add https://github.com/Mintimate/davinci-resolve-skills.git -g -y 安装。
用 npx skills list -g 核对结果。告诉我发现了哪些技能，先不要改动达芬奇工程。
```

## 从任务开始

| 我想做什么 | 先加载 | 可验证的结果 |
|---|---|---|
| 确认免费版连接、中文菜单和工程副本 | [resolve-session](skills/resolve-session/SKILL.md) | 工程、实际时间线规格、通道和备份 |
| 插入补片，给旧卡换等长动画，修提前露页 | [resolve-edit](skills/resolve-edit/SKILL.md) | 帧区间、媒体 ID、备选镜头、前后关键画面 |
| 查找本机内置、第三方或共享模板 | [resolve-template-library](skills/resolve-template-library/SKILL.md) | 分类、同名候选、公开控件线索、剪点余量 |
| 操作模板实例和宏，改文字、数值或位置 | [resolve-fusion-templates](skills/resolve-fusion-templates/SKILL.md) | 合成、节点、输入 ID、旧值与回读结果 |
| 制作原生逐字、滑入停留和渐变动画 | [resolve-fusion-recipes](skills/resolve-fusion-recipes/SKILL.md) | 按实际帧率生成关键帧和对应验图参数 |
| 生成姓名条、逐条说明页或流程图 | [resolve-motion](skills/resolve-motion/SKILL.md) | 带 Alpha 的 MOV、逐帧验证与 MCP 放置参数 |
| 调人声和配乐，保留响指等短音效 | [resolve-audio](skills/resolve-audio/SKILL.md) | LUFS、真峰、音效位置、试听版、混音对比 |
| 查卡顿、拖动、局部偏色或噪点 | [resolve-qc](skills/resolve-qc/SKILL.md) | 时间戳与运动候选分列，逐帧复看 |
| 试渲、全片渲染、保留音轨与章节 | [resolve-delivery](skills/resolve-delivery/SKILL.md) | 指定任务状态、文件参数、完整解码与流校验 |

[跟着做一次完整演练](examples/operator.md) · [已有内部模板改字](skills/resolve-fusion-templates/references/controls.md) · [制作可复用的宏](skills/resolve-fusion-templates/references/insert.md) · [分层动画参数](skills/resolve-motion/references/render.md)

## 使用模板

模板按类型和实际能力分流。先查本机安装项，再确认效果库中的显示名和当前时间线实例。技能不包含第三方模板本体、字体、媒体或许可证。下列示例从仓库根目录执行。

```sh
python3 skills/resolve-template-library/scripts/catalog.py --summary
python3 skills/resolve-template-library/scripts/catalog.py --kind transition --query "圆形"
```

| 任务 | 最短操作 |
|---|---|
| 找一个已安装的标题或发生器 | [扫描、筛选和核对候选](skills/resolve-template-library/references/catalog.md)，在已确认的空白试验时间线上试插 |
| 转场或片段效果 | [探查剪点余量或效果实例](skills/resolve-template-library/references/operation.md)，核实后用安装版支持的接口或检查器操作 |
| 改现有宏的参数 | [先回读，后写入](skills/resolve-fusion-templates/references/controls.md)。保留有表达式、关键帧或连接的输入 |
| 动画需要继续编辑 | [生成原生关键帧](skills/resolve-fusion-recipes/references/recipes.md)，保留 Fusion 节点并验图 |

```text
用 $resolve-template-library 查找本机的转场。先列出同名候选，核对目标剪点的前后余量。
使用当前环境支持的方式操作，只在副本里修改。不能确认效果时，告诉我缺哪一步。
```

扫描器读取常用路径和自定义目录中的文件与包。仅在界面注册、加密、依赖插件或资源不全的模板，可能只能列出名称或在检查器中操作。找到文件不代表已安装、授权或能直接写入。

## Python 安装器

在仓库根目录运行。脚本默认复制到 CODEX_HOME 下的 skills 目录，未设置时使用当前用户的 Codex 技能目录。已有同名目录会跳过，不会覆盖本地改动。

```sh
python3 tools/install.py --list
python3 tools/install.py --dry-run
python3 tools/install.py
```

其他技能宿主可用 `--dest` 指定扫描目录，或复制所需的整个技能文件夹。下例仅安装连接和模板技能。

```sh
python3 tools/install.py --dest ./local-skills resolve-session resolve-fusion-templates
```

重新加载宿主的技能列表或新开会话。更新前先检查本地修改，可以先装到另一个目录再比较。所有示例以仓库根或当前技能文件夹为工作目录，注意示例上方的说明。

## 连接 MCP

安装技能只添加说明和本地脚本。要控制真实工程，在宿主中启用受信任的 resolve-pilot MCP 服务，启动达芬奇并打开目标工程。本仓库不安装服务端、不修改宿主的凭据或网络设置。

1. 用宿主工具列表查找 `resolve_pilot_status` 和 `get_resolve_state`。若看到命名空间，保留它。若未出现，先检查服务端是否在宿主中启用。
2. 在新会话中输入下方的只读任务。返回结果应包含真实通道和当前工程。返回 Lua 文本时按手动流程核实，不能直接汇报执行成功。
3. 要使用内部模板，另外检查 `run_lua`、`add_title`、`keyframe_fusion`、`timeline_frames`。能力依版本与通道而异。没有 Lua 时，可在达芬奇检查器中按参考文档核对。
4. 工具示例用 `tool_name({...})` 表示调用。选择实际工具，把括号里的 JSON 对象作为参数发送。不要把整行粘贴到终端。若用别的 MCP 服务器，应根据公开的参数定义映射，不能只换工具名。

```text
用 $resolve-session 只读核对当前工程、时间线帧率和画幅。说明可用通道，不要写入。
```

```text
用 $resolve-fusion-templates 查看 V2 第二个同名标题的公开文字控件。
如果文字由关键帧或表达式控制，先告诉我。只在确认的副本里改静态文案。
```

## 离线试跑

- 推荐 Python 3.10+。视频与音频脚本需要 FFmpeg 和 ffprobe。动画生成还需要 Pillow 10+ 及可显示目标字符的字体。中文字体由操作者提供。
- Lua 由 Resolve 或桥接通道执行。离线测试可选 Lua 5.1+ 或 LuaJIT。PyYAML 只用于仓库结构测试。
- 推荐在虚拟环境安装开发依赖。示例采用虚构输入、无声动画和独立输出文件。高清生成前先跑小样。

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements-dev.txt
python3 skills/resolve-motion/scripts/render.py example.mov --style flow --frames 150 --fps 30 --track 3 --start 90 --timeline Cut_work
python3 skills/resolve-delivery/scripts/verify.py example.mov --size 1280x720 --fps 30 --frames 150 --decode
```

生成器输出的是放置请求参数。它不会自动连接达芬奇。流程图和说明页在阅读阶段会遮住全屏，转场边缘会透出下方画面。姓名条只占局部。需要进入 Fusion 二次编辑时，使用模板技能。

## 发布前验证安装

在仓库根目录执行以下可选检查。它用固定版本的 Skills CLI 在临时目录里测试技能发现、Codex 全局安装和多客户端按需安装，并比对安装后的文件。首次运行需要 npm 获取 CLI。测试源是本地检出，不要求仓库已经公开，也不写入现用客户端的技能目录。

```sh
npm exec --yes --package=skills@1.10.1 -- python3 tools/check_install.py
```

如果已有可信的 Skills CLI，也可运行 `python3 tools/check_install.py --cli skills`。正式公开后，先在未登录 GitHub 的环境中使用上面的 GitHub 地址执行 `--list`，应当列出九项。

## 验收与隐私

```sh
python3 -m unittest discover -s tests -v
python3 tools/check_privacy.py
python3 tools/check_privacy.py --history --author Mintimate
```

测试使用合成的测试信号、临时文件和 Lua 模拟对象。跳过的项目要单独核对。离线通过无法证明当前版本的模板、字体或编码器可用，真实任务先在副本做一条试验并看输出。隐私扫描是启发式检查，不能替代人工审阅。作者参数检查本仓库的提交身份，派生仓库请按自己实际的身份调整或省略该参数。

仓库只包含说明、示例、脚本和测试。请把真实项目、录屏、字幕、渲染结果和含媒体路径的日志放在仓库之外。任何公开分享都要单独确认内容、权限与范围。
