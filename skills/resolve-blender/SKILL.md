---
name: resolve-blender
description: 用 Blender 为达芬奇制作三维插片或透明叠层。相机试帧、后台渲染、断点续渲、封装 ProRes MOV 与入片核对。
metadata:
  author: Mintimate
---

# Blender 三维镜头

先确认是看场景、做小样、渲染素材还是放进正片。只做素材时可全程离线。

1. 有 .blend 时用 `python3 scripts/render.py inspect shot.blend` 核对相机、帧率、分辨率、设备和外部文件。要新建场景或使用 Blender MCP 时看[场景与样例](references/scene.md)。
2. [先试帧，再续渲](references/render.md)。查看首中尾、关键接触和切镜前后。用小图看整体，疑点再查原尺寸。记录任务目录、进度和待核帧。
3. [封装与放置](references/resolve.md)。透明层用 ProRes 4444，全幅用 422 HQ。核对解码、帧数和边缘。需要上轨时再用达芬奇工作副本，按帧回读并抽看导出文件。

脚本从本技能目录运行。需要本机 Blender，封装另需 FFmpeg 和 ffprobe。完整日志和媒体保存在仓库外。
