# 演练：字幕条改字，旧图换说明卡，旁白和响指不动

每次只加载当前小节的技能。例中为 1920×1080、25 fps，帧号从片头 0 算。先核对实测值。写入超时先回读，别重复提交。

## 1　resolve-session · 留好原版

调用 `resolve_pilot_status({})`。若为 `console`，先提醒操作者暂停输入。若为 `manual`，等返回的脚本实际执行并取回结果再继续。

用 `get_resolve_state({"include_clips":true})` 和 `manage_timelines({"action":"list"})` 确认 Demo、Cut、画幅、帧率、总长和音轨。获准修改且副本名空闲时逐条执行，先验明 DRT 非空。

```text
export_timeline({"format":"drt","timeline":"Cut","overwrite":false})
manage_timelines({"action":"duplicate","name":"Cut","new_name":"Cut_work"})
manage_timelines({"action":"open","name":"Cut_work"})
```

重读确认 Demo / Cut_work。后续沿用这一份副本。

## 2　resolve-fusion-templates · 只改文字

读 `get_workflow_guide({"name":"animation"})`。假设字幕条在 V2 的 [120,210)。先保存入场、停留、退场的参照画面。

```text
timeline_frames({"positions":[{"frame":125},{"frame":165},{"frame":204}],"layout":"grid"})
```

以下命令均从仓库根目录运行。

```sh
echo '{"project":"Demo","timeline":"Cut_work","track":2,"start":120}' | python3 skills/resolve-fusion-templates/scripts/request.py
```

把输出整个传给 `run_lua`。按[控件探查](../skills/resolve-fusion-templates/references/controls.md)从 `LIST` 找节点和输入。仅在 `READ` 确认独立静态文字时，填回实际 ID、时长、旧值和新文案，带 `"apply":true` 写一次。遇到表达式、连接或多个合成，转检查器核对，保留原动画。查 `ok`、`READ_BACK` 和新值，再抽相同三帧对比动画。

## 3　resolve-motion · 做无声说明卡

假设旧图在 [300,425)，V4 同段空闲。将字体和输出名换成本机中文字体与持久媒体目录中的新文件。

```sh
python3 skills/resolve-motion/scripts/render.py card.mov --style card --title "操作步骤" --item "导出副本" --item "核对结果" --font "CJK.ttf" --size 1920x1080 --fps 25 --frames 125 --start 300 --track 4 --timeline Cut_work
```

## 4　resolve-edit · 原位替换

用 `open_page({"page":"edit"})` 回剪辑页。用下面的参数读 V3，换成 4 再读 V4。

```text
get_resolve_state({"include_clips":true,"track_type":"video","track_index":3})
```

旧图已烧入底片时先找干净底片。确认副本、V3 索引 0 是该段独立旧图、V4 空闲且全屏卡不挡字幕或打码。把脚本输出的 `append_clips` 值传给同名工具一次。确认 V4 从 12 秒起，长 5 秒，才禁用旧图。

```text
set_clip_properties({"track_type":"video","track":3,"indices":[0],"enabled":false})
```

重读 V3、V4 与总长。用脚本的 `timeline_frames` 参数查首尾透明处、前后帧和中段，剔除越界帧。旧图闪回或落点错就停在副本排查。

## 5　resolve-audio · 验原声

不动音轨。交给 `resolve-qc` 检查衔接，按授权交给 `resolve-delivery` 输出新文件。有同范围的新旧导出后，假设响指在音轨第 1 秒：

```sh
python3 skills/resolve-audio/scripts/audio.py compare before.mp4 after.mp4 --cue 1
```

核对 `same_audio_payload`、起点、时长和 `candidate_delta_ms`。重编码可能改变哈希，回听旁白并对照响指手势。分别报告副本、出画、导出和原声验证结果，未验证项明说。
