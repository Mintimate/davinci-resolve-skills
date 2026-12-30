<p align="center">
  <img src="assets/logo.png" width="128" height="128" alt="DaVinci Resolve Skills project logo">
</p>

<h1 align="center">DaVinci Resolve Skills</h1>

<p align="center">
  A skill pack that lets AI assistants edit video in DaVinci Resolve<br>
  Covers picking footage, rough cutting, titles and motion graphics, voice and audio mixing, color, captions, and final export
</p>

<p align="center">
  <a href="#what-is-this"><strong>What is this</strong></a> ·
  <a href="#skills-overview-all-17-skills"><strong>Skills overview</strong></a> ·
  <a href="#prerequisites-connect-davinci-resolve-mcp"><strong>Connect MCP</strong></a> ·
  <a href="#quick-start"><strong>Quick start</strong></a> ·
  <a href="#common-workflows-copy-and-use"><strong>Workflows</strong></a> ·
  <a href="https://github.com/Mintimate/davinci-resolve-skills">GitHub</a> ·
  <a href="README.md">中文</a>
</p>

<p align="center">
  <a href="START.md">Task entry (Chinese)</a> ·
  <a href="examples/mcp-only.md">MCP-only walkthrough (Chinese)</a> ·
  <a href="examples/interview.md">Edit from scratch (Chinese)</a> ·
  <a href="examples/operator.md">Edit an existing project (Chinese)</a> ·
  <a href="#mcp-connection-check">Connection check</a> ·
  <a href="DEVELOPMENT.md">Helper scripts and development (Chinese)</a>
</p>

> The skill files, `START.md`, and examples are currently written in Chinese. This page is an English guide to the same content.

## What is this

This is a **DaVinci Resolve editing skill pack** for AI assistants (Codex, Claude Code, CodeBuddy, etc.), by **Mintimate**.

It works together with a DaVinci Resolve MCP server, and the two split the job:

- **The MCP does the hands**: it connects to DaVinci Resolve and reads or modifies projects.
- **The skills explain how**: they tell the AI what steps to follow for each kind of editing task and where to check its work, so it doesn't wreck your project, overwrite your timeline, or guess parameters.

Every skill follows three principles:

- **Look before you change; back up before you edit**: before touching an existing project, make a working copy; after every change, read the state back and check frames to confirm it actually took effect.
- **Load only what you need**: each task loads just the skill it uses. Listen to short clips first, look at small contact sheets first, and keep context small. For long jobs, use the [handoff card](skills/resolve-session/references/state.md) to split work across fresh chats.
- **Install per project**: skills are installed into the project folder and never change global settings. Everyday editing only needs the MCP; the bundled Python scripts are only used for bulk template searches, frame-accurate caption sync, transparent motion graphics, local Blender renders, or strict final checks.

## Skills overview (all 17 skills)

You don't need to remember all of them. Find what you want to do and call a skill by name with `$skill-name` in chat. If you're unsure which one fits, just describe the task, or let the AI read [START.md](START.md) and pick one.

### Connect and back up (recommended first step)

| Skill | What it helps with | What you get |
|---|---|---|
| [resolve-session](skills/resolve-session/SKILL.md) | Check whether the MCP is connected to Resolve (free version and Chinese UI supported), troubleshoot connections, back up and create a working copy before editing | The real specs of the current project and timeline, available connection channels, a safe working copy |

### Pick footage and rough cut

| Skill | What it helps with | What you get |
|---|---|---|
| [resolve-podcast](skills/resolve-podcast/SKILL.md) | Pick segments from interviews or podcasts, split into episodes, choose trailer highlights | A segment list with audio timestamps, trailer plan and visual suggestions |
| [resolve-rough-cut](skills/resolve-rough-cut/SKILL.md) | Rough cut from scattered raw clips, drop retakes, handle variable frame rate footage | A first-cut list, preview sample, FCPXML file and import verification |
| [resolve-conform](skills/resolve-conform/SKILL.md) | After narration is final, re-arrange shots and foley against caption timestamps | A local edit list, synced captions and chapters, before/after differences |
| [resolve-tutorial](skills/resolve-tutorial/SKILL.md) | Edit screen-recording tutorials so narration lines up with on-screen actions | Callout boxes, zoom positions, and subtitle-safe placement |

### Fine cut and graphics

| Skill | What it helps with | What you get |
|---|---|---|
| [resolve-edit](skills/resolve-edit/SKILL.md) | Add cutaway shots, replace clips in place with equal length, fix transitions that show up too early | Frame-accurate placement, media IDs, alternate shots and before/after frames |
| [resolve-template-library](skills/resolve-template-library/SKILL.md) | Find titles, transitions and motion backgrounds in built-in or third-party template packs | Template types, same-name disambiguation, whether text is editable, transition handle checks |
| [resolve-fusion-templates](skills/resolve-fusion-templates/SKILL.md) | Change text, font size or position in existing Fusion templates on the timeline while keeping their animation | Target node and control names, old values, read-back and screenshot checks after writing |
| [resolve-fusion-recipes](skills/resolve-fusion-recipes/SKILL.md) | Build Fusion title animations from scratch: character-by-character reveal, slide-in hold, bounce, fade | Keyframe values calculated for the current frame rate and a frame-sampling checklist |
| [resolve-motion](skills/resolve-motion/SKILL.md) | Make skeleton-screen intros, like/subscribe outros, name tags, explainer cards, flowcharts, progress bars | Finished MOV files (with alpha), sampled frames and track placement parameters |
| [resolve-blender](skills/resolve-blender/SKILL.md) | Render a Blender scene locally, review key poses and resume interrupted work | Verified PNG sequence, ProRes 4444 with alpha or 422 HQ, optional timeline placement |
| [resolve-captions](skills/resolve-captions/SKILL.md) | Shift SRT captions as a whole and update chapter times after adding an intro or cutting a segment | A time-shift table, updated captions and chapters, optionally a new timeline |

### Sound and picture

| Skill | What it helps with | What you get |
|---|---|---|
| [resolve-audio](skills/resolve-audio/SKILL.md) | Compare multiple narration takes, balance voice and background music, protect short effects like snaps | Loudness (LUFS) and peak data, effect positions, [segment previews and take comparison](skills/resolve-audio/references/listen.md#短样与多版对比) |
| [resolve-color](skills/resolve-color/SKILL.md) | Match brightness, white balance and skin tones across cameras | Reference frames, single-shot test grade, neighbor-shot matching and before/after export comparison |

### Review, export and archive

| Skill | What it helps with | What you get |
|---|---|---|
| [resolve-qc](skills/resolve-qc/SKILL.md) | Read-only review of the cut: stutter, cursor jumps, flicker, color cast, local noise | A list of abnormal frames and picture jumps, with frame-by-frame conclusions |
| [resolve-delivery](skills/resolve-delivery/SKILL.md) | Test renders, full exports, check audio/video streams and chapters, compress the final file | Render progress, encoding specs, full decode and audio/video stream checks |
| [resolve-archive](skills/resolve-archive/SKILL.md) | Archive projects, check media dependencies across versions | DRP and DRT files, recovery packages and a cleanup candidate list |

### Common combinations

A full project usually uses several skills in order. You can follow these sequences:

| Scenario | Recommended order |
|---|---|
| Edit an interview or podcast from scratch | `resolve-session` → `resolve-podcast` / `resolve-rough-cut` → `resolve-edit` → `resolve-captions` → `resolve-audio` → `resolve-color` → `resolve-qc` → `resolve-delivery` |
| Only change titles or add transitions | `resolve-template-library` → `resolve-fusion-templates` or `resolve-fusion-recipes` |
| Edit a screen-recording tutorial | `resolve-session` → `resolve-tutorial` / `resolve-conform` → `resolve-captions` → `resolve-delivery` |
| Make intro/outro motion graphics | `resolve-motion` → `resolve-edit` (place on a track) → `resolve-captions` (shift captions) |
| Insert a 3D assembly shot | `resolve-blender` → `resolve-edit` / `resolve-conform` → `resolve-qc` |
| Wrap up a project | `resolve-qc` → `resolve-delivery` → `resolve-archive` |

**More docs and walkthroughs** (in Chinese)

- **Walkthroughs**: [MCP-only walkthrough](examples/mcp-only.md) · [Edit from scratch](examples/interview.md) · [Full walkthrough with helper scripts](examples/operator.md) · [Tutorial editing walkthrough](examples/tutorial.md)
- **Topic guides**: [Intro and caption sync](skills/resolve-captions/references/retime.md) · [Compress an existing video](skills/resolve-delivery/references/compact.md) · [Edit text inside a template](skills/resolve-fusion-templates/references/controls.md) · [Build reusable macros](skills/resolve-fusion-templates/references/insert.md) · [Layered animation parameters](skills/resolve-motion/references/render.md)

## Prerequisites: connect DaVinci Resolve MCP

We recommend the `main` branch of **[Mintimate/davinci-resolve-mcp-free](https://github.com/Mintimate/davinci-resolve-mcp-free)**. It provides the `resolve-pilot` service, which supports the Chinese console, placing native Fusion templates and inspecting nodes.

> Note: the install commands in "Quick start" only install skills. The MCP server has to be set up separately, as described here.

**First-time MCP setup**: you need Python 3.11+, FFmpeg and ffprobe; see [install from source](https://github.com/Mintimate/davinci-resolve-mcp-free#install-this-fork). On macOS, run this once in the folder where you keep your code:

```sh
git clone --branch main https://github.com/Mintimate/davinci-resolve-mcp-free.git
cd davinci-resolve-mcp-free
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[ui]"
```

Then, in your AI client's MCP configuration, set the `resolve-pilot` launch command to the **absolute path** of `.venv/bin/resolve-pilot` (Windows: `.venv\Scripts\resolve-pilot.exe`), keeping the default `full` toolset. See the MCP repo for other platforms, transcription dependencies and [client configuration examples](https://github.com/Mintimate/davinci-resolve-mcp-free#connecting-your-agent).

**Already have an MCP installed?** Run the [connection check](#mcp-connection-check) first. The same-named PyPI package and this branch may show the same version number, so the check tells you which one you're using.

**Other notes**:

- Other MCP servers or the Studio API also work; the AI adapts to the tools and parameters actually available.
- Editing plans, listening to short samples and compressing files all work offline without Resolve.
- The [Mintimate MCP main branch](https://github.com/Mintimate/davinci-resolve-mcp-free) includes bulk timeline assembly, per-job rendering and project exports. Check the connected tool list before use. Local Blender renders can run without either MCP service.

## Quick start

### Option 1: Send the repo link to your AI and install into the current project (recommended)

Open your AI client in your editing project folder and send it this message. Skills are installed into the current project only and don't touch global settings:

```text
帮我把 https://github.com/Mintimate/davinci-resolve-skills.git 里的达芬奇剪辑技能安装到当前项目（只做项目级安装，不要全局安装）。
装好后列出已安装的技能名，先不要修改达芬奇工程。
```

(Translation: "Install the DaVinci Resolve editing skills from https://github.com/Mintimate/davinci-resolve-skills.git into the current project — project-level install only, no global install. When done, list the installed skill names and don't modify the DaVinci Resolve project yet.")

If you only want to try a few skills (for example, only Fusion titles), name them:

```text
帮我从 https://github.com/Mintimate/davinci-resolve-skills.git 只安装模板相关的 3 个技能到当前项目：
resolve-template-library、resolve-fusion-templates、resolve-fusion-recipes（不要全局安装）。
```

(Translation: "From https://github.com/Mintimate/davinci-resolve-skills.git, install only the 3 template-related skills into the current project: resolve-template-library, resolve-fusion-templates, resolve-fusion-recipes — no global install.")

**Prefer the command line?** Run these in the **project root** for the same result (needs Git and Node.js with `npx`; affects the current project only):

```sh
# List all 17 skills in the repo
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --list

# Install a single skill
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --skill resolve-fusion-templates --agent codex -y

# Install all 17 skills for Codex
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --agent codex -y

# Install the 3 template/title skills for CodeBuddy and Claude Code
npx skills add https://github.com/Mintimate/davinci-resolve-skills.git --skill resolve-template-library --skill resolve-fusion-templates --skill resolve-fusion-recipes --agent codebuddy --agent claude-code -y
```

Confirm with `npx skills list`. Then **start a new chat** and call skills by name with `$resolve-...`. (Back up any skill you've modified before updating it.)

**Example 1: You have a pile of raw clips and want a rough-cut plan** (full flow in [Edit from scratch](examples/interview.md))

```text
用 $resolve-rough-cut 看一下当前目录的原始素材（画面和原声），整理出开场候选、重录片段该留哪条，以及需要我确认的地方。先别改工程。
```

(Translation: "Use $resolve-rough-cut to look at the raw footage in this folder — picture and audio. List candidate openings, which retake to keep, and anything I need to confirm. Don't modify the project yet.")

**Example 2: You want to change a title on the timeline without breaking its animation**

```text
用 $resolve-fusion-templates 查一下 V2 轨道上第二个同名标题，告诉我能不能直接改字并保留原来的动画。先只检查，不要修改。
```

(Translation: "Use $resolve-fusion-templates to inspect the second same-name title on track V2 and tell me whether its text can be changed directly while keeping the original animation. Check only, don't modify.")

### Option 2: No dependencies, just let the AI read `START.md`

If you don't have Node.js / `npx`, or just want to try it temporarily, download this repo next to your project (e.g. `davinci-resolve-skills/`, keeping its `skills/` folder) and ask the AI to read [START.md](START.md):

```text
先读 davinci-resolve-skills/START.md，只加载这次任务需要的技能。
帮我检查 V2 上第二个同名标题能否改字并保留原动画。先只查不改，也不要安装任何工具。
```

(Translation: "First read davinci-resolve-skills/START.md and load only the skills this task needs. Check whether the second same-name title on V2 can have its text changed while keeping the animation. Read-only, no edits, and don't install anything.")

> Tip: if the repo is already on your disk, you can replace the GitHub URL in `npx skills add` with the local path, e.g. `./davinci-resolve-skills`. If the AI can't access the local folder, paste the contents of the relevant `SKILL.md` into the chat instead.

## Common workflows (copy and use)

### Workflow A: Make an anonymous skeleton-screen intro and a like/subscribe outro offline

Want to check the animation pacing without exposing real accounts or footage? Start with the [skeleton sample](skills/resolve-motion/references/skeleton.md). It generates two silent MOV clips offline using simple color blocks, placeholder lines and drawn buttons; once the pacing feels right, swap in real text and colors for the final video. Send this to your AI:

```text
读 START.md，用 resolve-motion 做两段各 4 秒的匿名小样，24 fps，640×360。
片头：从骨架屏推进，三层依次落位。
片尾：镜头拉回，点赞、投币、收藏分别在第 31、50、71 帧点亮，叠在动态背景上。
只生成素材，检查落点、透明区域和首尾帧，不要改工程。
加上 --public-summary，输出放到仓库外。不要使用真实账号、截图或项目素材。
```

(Translation: "Read START.md and use resolve-motion to make two 4-second anonymous samples at 24 fps, 640×360. Intro: push in from a skeleton screen, three layers settle into place one by one. Outro: pull back, with like/coin/favorite lighting up on frames 31, 50 and 71 over a motion background. Generate the assets only, check landing points, transparent areas and first/last frames, don't modify the project. Add --public-summary and put outputs outside the repo. Don't use real accounts, screenshots or project footage.")

### Workflow B: Titles, motion backgrounds and transitions with Fusion templates

If you often work with titles, backgrounds and transitions, install all three skills: `resolve-template-library`, `resolve-fusion-templates`, `resolve-fusion-recipes`. Each prompt in the right column below can be your first message to the AI:

| What you want to do | Send this to the AI |
|---|---|
| [Add motion backgrounds and transitions to intro and outro](skills/resolve-template-library/references/operation.md) | 用 `$resolve-template-library` 在效果库里找一个动态背景和一个彩虹类转场。在工作副本里把背景放到透明骨架层下方，检查剪点位置和两侧余量，再把转场放到剪点上。完成后回读并截图核对。 |
| [Pick text-editable titles from a .drfx pack](skills/resolve-template-library/references/reuse.md) | 用 `$resolve-template-library` 检查我给的 .drfx，找出能换字的气泡和短标题，跳过装饰贴纸。先别安装。 |
| [Put titles and charts on upper tracks, still editable](skills/resolve-fusion-templates/references/native.md) | 用 `$resolve-fusion-templates` 在副本里把笔刷标题和图表生成器分别放到两个上层轨道。主副标题和标签都要能在检查器里直接改。截图检查中文显示是否正常、有没有挡住人脸。 |
| [Change title text while keeping the character-by-character animation](skills/resolve-fusion-templates/references/first-title.md) | 用 `$resolve-fusion-templates` 新建一条试验时间线，把文案换成“灵感从哪来？”，对比换字前后相同的六帧。 |
| [Build bounce in/out animation on Text+ from scratch](skills/resolve-fusion-recipes/references/recipes.md) | 用 `$resolve-fusion-recipes` 在试验标题上做“弹跳入场 → 停留 → 缩小退场”，核对峰值帧和最后一帧，关键帧要保持可编辑。 |
| [Fix chapter transition timing and titles that miss the audio](skills/resolve-template-library/references/cue.md) | 只读检查从章节卡切回人物的那段两秒转场：列出真正的剪点、叠加层和重复效果，再核对花字和原声差了多少时间。 |

<details>
<summary>English translations of the prompts above</summary>

- **Add motion backgrounds and transitions**: "Use `$resolve-template-library` to find a motion background and a rainbow-style transition in the effects library. In a working copy, place the background under the transparent skeleton layer, check the edit points and handles on both sides, then put the transition on the edit point. Read back and verify with screenshots."
- **Pick text-editable titles from a .drfx**: "Use `$resolve-template-library` to inspect the .drfx I gave you, find speech bubbles and short titles whose text can be changed, skip decorative stickers. Don't install yet."
- **Put titles and charts on upper tracks**: "Use `$resolve-fusion-templates` to place the brush title and the chart generator on two upper tracks in a copy. Main title, subtitle and labels must all be editable directly in the Inspector. Check in screenshots that Chinese text renders properly and nothing covers faces."
- **Change title text, keep animation**: "Use `$resolve-fusion-templates` to create a test timeline, change the text to '灵感从哪来？' (Where does inspiration come from?), and compare the same six frames before and after."
- **Build bounce animation on Text+**: "Use `$resolve-fusion-recipes` on a test title to do bounce in → hold → shrink out; check the peak frame and the last frame, and keep keyframes editable."
- **Fix chapter transition timing**: "Read-only check of the two-second transition from the chapter card back to the person: list the real edit points, overlays and duplicate effects, then check how far the titles are off from the original audio."

</details>

### Workflow C: Screen-recording tutorial with final narration

Send this to the AI. For the full process from pre-check to recovery verification, see the [tutorial walkthrough](examples/tutorial.md).

```text
读 START.md。按定稿配音和 SRT 字幕对齐录屏操作，给双行字幕和章节条留出位置。
先生成本地剪辑表，列出缺少的素材和需要我回看的操作，暂时不要改工程。
```

(Translation: "Read START.md. Align the screen recording with the final narration and SRT captions, leaving room for two-line subtitles and chapter bars. First produce a local edit list, list missing footage and actions I need to review, and don't modify the project for now.")

> Tip: newer resolve-pilot versions accept `RESOLVE_PILOT_TOOLSET=timeline`, which suits tasks that mainly assemble existing footage and deliver. Use the full toolset when you need to find templates, work with Fusion or transcribe footage. For very long tracks, let the AI read a summary first and page through details. With older MCP versions that lack bulk endpoints, you can use each skill's bundled offline scripts on their own.

### Workflow D · Render a Blender shot for Resolve

Use a saved .blend file or start with the [editable spring switch](skills/resolve-blender/references/scene.md). The local helper uses Python and Blender. Creating the silent MOV also requires FFmpeg with `prores_ks` and ffprobe. A live Blender connection is optional.

```text
Use $resolve-blender to inspect the scene, then preview the first frame, contact pose and release.
Render a transparent ProRes 4444 MOV at the scene frame rate. Check both light and dark backgrounds.
Return placement parameters for V2 at frame 600. Leave the Resolve project unchanged.
```

See [resumable rendering](skills/resolve-blender/references/render.md) and [Resolve handoff](skills/resolve-blender/references/resolve.md).

## MCP connection check

The AI performs all calls below through MCP; you just tell it to go ahead:

1. **Check the tools are visible**: the client shows `resolve_pilot_status` and `get_resolve_state`. For the full feature set of this branch, it should also show `inspect_fusion`, `insert_fusion_template` and `reset_console`. If tools are missing, check the launch path and `RESOLVE_PILOT_TOOLSET`, restart the MCP server and refresh the tool list.
2. **Check it reaches the project**: open the target project in Resolve first (if you're on the Project Manager, enter a project), then have the AI call `resolve_pilot_status({})`. On macOS free edition 21.1.2 and later, if it returns `channel="console"`, call `get_resolve_state({})` next to read the project name.
3. **(Optional) Verify the console**: call `setup_bridge({"action":"start"})`. In the Chinese UI the entry is 「工作区 → 控制台」 (Workspace → Console). A result of `console_ready=true` with `bridge_running=false` means the console responded.

> We verified the version, a Chinese project name and an empty timeline list read-only on Mac App Store free edition **21.2.2.9**. For other cases see [connection troubleshooting](skills/resolve-session/references/connect.md). If the result is `manual`-mode Lua code, you need to run it yourself and confirm the result.

**Two read-only check prompts you can copy** (if skills aren't installed, replace `$skill-name` with the path to the matching `SKILL.md`):

```text
用 $resolve-session 只读核对当前工程、时间线帧率和画幅，说明有哪些可用的连接方式。不要写入。
```

```text
用 $resolve-fusion-templates 查看 V2 第二个同名标题有哪些公开的文字控件。
只报告能否安全改字以及判断依据，暂不写入。
```

(Translations: "Use $resolve-session to read-only check the current project, timeline frame rate and resolution, and explain which connection channels are available. Don't write." / "Use $resolve-fusion-templates to inspect which text controls are exposed on the second same-name title on V2. Only report whether it can be safely edited and why; don't write yet.")

## FAQ

- **Do I need to install Python separately?** If your AI client is already connected to a working MCP, no. Deploying the recommended MCP yourself needs Python 3.11+. For extra dependencies used by bulk scanning, transparent motion graphics or strict final checks, see [helper scripts and maintenance](DEVELOPMENT.md).
- **What if a long edit triggers context compaction halfway through?** Split the chat by stage, e.g. rough cut → titles and motion → audio/color → review and export. At the end of each stage, have the AI write a [handoff card](skills/resolve-session/references/state.md) summarizing the working copy name, time ranges and open items, then paste it into a new chat to continue.
- **What about assets and privacy?** Templates, fonts, footage and plugins are up to you to provide; encrypted templates, ones with missing dependencies, or ones only registered in the UI may need manual tweaks in the Resolve Inspector. Don't commit real project assets, access tokens or logs containing private local paths to a public repo.
- **License**: this project is open source under the [MIT License](LICENSE).
