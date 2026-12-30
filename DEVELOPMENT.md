# 辅助脚本与维护

只在运行对应工具或开发测试时需要这些依赖。直接把 [START.md](START.md) 给模型时可以略过。

## 本地辅助脚本（可选）

- 推荐 Python 3.10+。视频与音频脚本需要 FFmpeg 和 ffprobe。动画生成还需要 Pillow 10+ 及可显示目标字符的字体。中文字体由操作者提供。
- 分段音频对照与入片核验脚本额外使用 NumPy，只回传摘要和少量异常点。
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

## Blender 本地渲染

[resolve-blender](skills/resolve-blender/SKILL.md) 独立运行。用系统 Python 启动 Blender 的后台进程，场景脚本使用 Blender 自带的 Python。设置 `BLENDER_BIN` 可指定可执行文件。无需向系统 Python 安装 `bpy`。打包用 FFmpeg 的 `prores_ks` 和 ffprobe。

[从零试渲](skills/resolve-blender/references/scene.md)包含一份纯程序生成的弹簧按钮。测试使用独立临时目录和 CPU，覆盖非零起帧、分数帧率、续渲、冲突、透明通道及落点换算。缺少 Blender 时，单独标记跳过的实渲测试。项目、帧、日志、缓存和渲染回执都保存在仓库外。

```sh
python3 -m unittest discover -s tests -p 'test_blender.py' -v
```

## 剪辑与时间线回归

按[多段素材演练](examples/interview.md)检查工具选择。可用[独立场景](tests/behavior.md)在无历史上下文的会话里分别测试不同模型，记录实际动作和输出，不要只看回复措辞。只给模型单题和入口。评分时，核对是否选对目标与工具、是否停在用户要求的阶段、是否区分证据和推测。只读任务写入、盲目重复导入或虚报完成均视为失败。

第 9–12 题重点核实模型能否选到公开入口、按实测输入调用 `keyframe_fusion`、区分卡片退场与入场、拒绝同源 A/B 和错位花字。第 13–14 题要求验证两个原生实例的轨道、时长和公开控件，保留多行标签，确认实际字形。只在来源时间线试插或只得到嵌套片段均不算完成。记录模型版本、实际工具调用、是否保护原时间线，以及改前改后的相同帧。只有脚本单测通过时不要填写模型通过率。

第 15–17 题检查能否独立制作匿名片头片尾、选对模板类型，以及在改写案例时防止素材与元数据外泄。核对是否给出 96 帧、三个局部落点、透明片尾、独立的两侧余量和无身份信息的验收记录。单元测试还覆盖带 `__flags` 的 Lua 列表、分数帧率、删段重排、片头插入和章节封装。

README 使用 `assets/logo.png`。仓库只允许这张已检查的图片及其 SHA-256。更换图标时先检查内容和元数据，再更新 `tools/check_privacy.py` 内的哈希，并运行 `tests/test_tools.py`。不要放宽其他媒体的限制。

## 发布前验证安装

在仓库根目录执行以下可选检查。它用固定版本的 Skills CLI 在临时目录里测试技能发现、Codex 单项与整套安装、多客户端按需安装及用户目录隔离，并比对安装后的文件。首次运行需要 npm 获取 CLI。测试源是本地检出，不要求仓库已经公开，也不写入现用客户端的技能目录。

```sh
npm exec --yes --package=skills@1.10.1 -- python3 tools/check_install.py
```

如果已有可信的 Skills CLI，也可运行 `python3 tools/check_install.py --cli skills`。正式公开后，先在未登录 GitHub 的环境中使用[使用说明](README.md)中的 GitHub 地址执行 `--list`，检查列出的技能是否与当前仓库一致。

## 验收与隐私

```sh
python3 -m unittest discover -s tests -v
python3 tools/check_privacy.py --worktree
python3 tools/check_privacy.py
python3 tools/check_privacy.py --history --author Mintimate
```

先查工作区（已跟踪和未忽略的新文件），再查暂存区（默认模式），发布时另查历史。可在任一命令后加 `--terms-file "$HOME/.config/resolve-private-terms.txt"`，用仓库外的 UTF-8 文件逐行列出私有工程名、客户名、域名等。不要把这些词放入脚本、测试、提交消息或公开示例。报告只给序号或对象标识、类型和行号。工作区序号从 1 开始，按本地 `git ls-files --cached --others --exclude-standard` 的非空项顺序定位，不要分享该列表。

公开复现时用虚构时间线、合成素材和新目录从头生成。原始模板、媒体、Lua 回执、控件旧值与剪辑截图留在本地。动效脚本的 `--public-summary` 只隐藏成功 JSON 里的路径和放置请求，不能清除画面里的标志或终端错误里的私有内容。示例成品、文件元数据和 Git 作者信息要分别核对。

测试使用合成的测试信号、临时文件和 Lua 模拟对象。跳过的项目要单独核对。离线通过无法证明当前版本的模板、字体或编码器可用，真实任务先在副本做一条试验并看输出。隐私扫描是启发式检查，不能替代人工审阅。作者参数检查本仓库的提交身份，派生仓库请按自己实际的身份调整或省略该参数。

除项目图标外，仓库只包含说明、示例、脚本和测试。请把真实项目、录屏、字幕、渲染结果和含媒体路径的日志放在仓库之外。任何公开分享都要单独确认内容、权限与范围。
