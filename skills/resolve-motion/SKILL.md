---
name: resolve-motion
description: 为达芬奇生成透明动效、骨架屏片头、三连片尾、流程图和章节条。
metadata:
  author: Mintimate
---

# 片头、片尾与说明动效

- [骨架屏与三连](references/skeleton.md)支持匿名小样，叠加动态背景时用透明片尾。实物三维演示看[动作与入片核对](references/assembly.md)。
- 可编辑动画用 Fusion。竖屏铺模糊背景可用 `create_blurred_background`。简单标题、计数和推拉见[MCP 动效](references/mcp.md)。独立 MOV 的姓名条、卡片、流程图和分段导航看[布局与编码](references/render.md)。

先按旁白安排动作和阅读停留，核对实际画幅、帧率和相对帧区间。透明边缘会露出下层，避开脸、手势、字幕和章节条。可先做一条无声小样。

```sh
python3 scripts/render.py flow.mov --style flow --size 1280x720 --fps 30 --frames 150 --start 90 --track 3 --timeline Cut_work
```

脚本只生成素材和请求。核对目标副本与空轨后再用返回的 `append_clips` 参数，`timeline_frames` 查边界和重点帧。只要素材时交付检查过的文件。`--public-summary` 隐藏成功回执中的路径，画面内容另查。
