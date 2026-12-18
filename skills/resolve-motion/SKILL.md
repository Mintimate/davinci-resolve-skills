---
name: resolve-motion
description: 为 DaVinci Resolve 制作动态姓名条、分步说明页和流程图。也适用于配合 MCP 制作计数器、进度条或给静帧做推拉。若要求保留模板的可编辑参数，先选择 Fusion 模板方案。
metadata:
  author: Mintimate
---

# 给已有剪辑加动效

用户指定 Fusion、模板花字或可编辑动画时，先走 `resolve-fusion-templates` 的 `references/first-title.md`。从文件找候选用 `resolve-template-library`，自己做逐字或弹跳动画用 `resolve-fusion-recipes`。保留原节点与入退场，先完成一条并验图。

1. **选路线**。普通单行标题用 `add_title`，简单计数、进度条用 `make_overlay`，推拉用 `animate_clip`。需要修改现有模板控件时可用 `$resolve-fusion-templates`。看[MCP 工具示例和回读](references/mcp.md)。多层文字可用独立标题在不同空轨错开入场，逐条核对位置和旁白。需要独立影片时再看下方生成器。
2. **定范围**。确认时间线、画幅、帧率、起帧 S、结束帧 E 和轨道，使用相对时间线起点的半开区间 [S,E)。叠加时不改原始人声、转场和总时长。新增片头导致总时长改变时，按 `resolve-captions` 重算时间线和字幕。标志开场与分段导航见[包装检查](references/render.md#标志片头与分段导航)。只制作素材时无需连接 Resolve。
3. **排节奏**。纸面先列每个信息点对应的旁白时间。标题先出现，重点依次亮起，最后留出读完的时间。姓名条避开脸、手势、章节条和字幕。长文案应拆分，避免边移动边读小字。
4. **交付前**。在工作副本检查进出场、各重点和尾部，确认没有闪黑、叠字、黑边或挡住进度条。生成文件、放入时间线、完成渲染是三个不同状态，只报告已验证的状态。

## 可选的本地 MOV 生成器

`chapters` 按时间映射生成全画幅透明分段导航，随播放位置高亮。`flow` 流程图和 `card` 说明页在阅读中段全屏不透明，仅在首尾淡入淡出。`lower` 姓名条只覆盖局部，其余区域始终透明。

从本技能目录执行。需要 Python 3.9+、Pillow 10+、可在 PATH 中调用的 FFmpeg 和 ffprobe。缺依赖时优先使用已有的 MCP 能力，不自动安装。传入的中文字体须由用户或运行环境提供。

```sh
python3 scripts/render.py flow.mov --style flow --size 1280x720 --fps 30 --frames 150 --start 90 --track 3 --timeline Cut_work
```

这是 5 秒无声流程图，计划放在工作副本 `Cut_work` 的 V3 第 90 帧。命令只写新文件，不操作 Resolve。按实际任务改参数，用[布局、时间和编码说明](references/render.md)定制。

脚本返回 JSON。省略 `--timeline` 时先确认当前时间线就是工作副本。只有确认可写、工作副本正确、轨道区间空闲且上下层关系合适时，才把 `append_clips` 字段的值作为工具参数调用一次。再用 `timeline_frames` 字段验图。相邻的 S−1 与 E 帧只供检查。调用前去掉超出时间线范围的位置。返回的绝对路径只在本地使用。若替换静态图，先看[旧图与重试处理](references/mcp.md)，透明帧会露出底层。
