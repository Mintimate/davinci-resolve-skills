# DaVinci Resolve Skills

配合 resolve-pilot MCP 使用的中文剪辑技能集。作者 **Mintimate**。

## 直接交给模型（推荐）

将仓库放在当前剪辑项目里，或让模型访问已有的本地仓库。**只需把 [START.md](START.md) 交给模型**，保留旁边的 `skills/` 目录。模型按任务读一个入口，需要时再看参考文件。手动读取无需注册技能，也不用安装 Python 或 Node.js。

可以直接把这段话交给能读取本地文件的模型。

```text
先读 davinci-resolve-skills/START.md，只加载与这次任务相关的技能。
用已有的 MCP 检查 V2 上第二个同名标题，告诉我能否改字并保留原动画。
先不要修改工程，也不要安装任何工具。
```

如果仓库本身就是当前工作目录，路径写 `START.md` 即可。模型无法访问本地目录时，先把对应的 `SKILL.md` 发给它，再按需提供引用的文件。实际操控达芬奇需要[连接 MCP](#连接-mcp)。[纯 MCP 演练](examples/mcp-only.md)展示如何在不运行本地辅助脚本的情况下完成操作。

## 让客户端在当前项目里发现技能（可选）

希望在客户端点名调用技能时，在**目标项目根目录**执行以下命令。需要 Git 和带 npx 的 Node.js。仓库私有期间需有读取权限。以下命令都只装在项目内，按需选择一种即可。

```sh
# 查看可选技能
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --list

# 仅安装当前要用的一个技能
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --skill resolve-fusion-templates --agent codex -y

# 在当前项目为 Codex 安装全部 9 个技能
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --agent codex -y

# 在当前项目给 CodeBuddy 和 Claude Code 安装模板相关的三项
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --skill resolve-template-library --skill resolve-fusion-templates --skill resolve-fusion-recipes --agent codebuddy --agent claude-code -y
```

若已将仓库解压到项目下的 `davinci-resolve-skills/`，可用 `./davinci-resolve-skills` 替换命令中的 GitHub 地址。用 `npx skills list` 检查项目中的安装结果，再新开会话。更新前先备份同名技能的本地改动。已有用户级安装不会因项目级安装自动移除。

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

[带辅助脚本的完整演练](examples/operator.md) · [已有内部模板改字](skills/resolve-fusion-templates/references/controls.md) · [制作可复用的宏](skills/resolve-fusion-templates/references/insert.md) · [分层动画参数](skills/resolve-motion/references/render.md)

## 连接 MCP

要控制真实工程，在宿主中启用受信任的 resolve-pilot MCP 服务，启动达芬奇并打开目标工程。本仓库不安装服务端、不修改宿主的凭据或网络设置。

1. 用宿主工具列表查找 `resolve_pilot_status` 和 `get_resolve_state`。若看到命名空间，保留它。若未出现，先检查服务端是否在宿主中启用。
2. 已安装技能的客户端可在新会话中输入下方的只读任务。直接读取文件时，用相应的 SKILL.md 路径替代技能名。返回结果应包含真实通道和当前工程。返回 Lua 文本时按手动流程核实，不能直接汇报执行成功。
3. 要使用内部模板，另外检查 `run_lua`、`add_title`、`keyframe_fusion`、`timeline_frames`。能力依版本与通道而异。没有 Lua 时，可在达芬奇检查器中按参考文档核对。
4. 工具示例用 `tool_name({...})` 表示调用。选择实际工具，把括号里的 JSON 对象作为参数发送。不要把整行粘贴到终端。若用别的 MCP 服务器，应根据公开的参数定义映射，不能只换工具名。

```text
用 $resolve-session 只读核对当前工程、时间线帧率和画幅。说明可用通道，不要写入。
```

```text
用 $resolve-fusion-templates 查看 V2 第二个同名标题的公开文字控件。
只报告能否安全改字和判断依据，暂不写入。
```

## 可选能力

- 找模板可以直接查效果库。批量扫描本机模板包、生成透明 MOV、保护瞬态的音频试听和精确的媒体包校验，可按需使用技能附带的 Python 脚本。依赖只针对相应功能，详见[辅助脚本与维护](DEVELOPMENT.md)。
- 模板文件、字体、媒体和插件由使用者提供。加密、缺失依赖或仅注册到界面的模板，可能需要在检查器中操作。不要上传真实媒体、令牌或含私有路径的日志。
