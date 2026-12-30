# 从场景到渲染任务

## 已有工程

用保存好的工作副本。先确定场景和渲染相机，核对可见集合、分辨率百分比、时间重映射、色彩管理、运动模糊与输出范围。带模拟的场景先烘焙，检查链接库、贴图、字体及缓存能否在新进程读取。相机切换时逐个检查边界。视口显示与最终渲染可能不同。

## Blender MCP

连接的是正在打开的 Blender。优先用 `get_addon_status`、`get_scene_info` 核实版本和少量目标对象，用 `look` 的相机模式看构图。工具名和参数按宿主实际定义。

需要修改时，在授权的场景副本用 `execute_blender_code` 分步操作。用节点类型识别材质、读取当前版本支持的参数。检查初始姿态、遮挡和动作落点，保存新的 .blend 后交给后台进程。仅在内存中的改动不会随文件进入后台。插件未连接时，已保存的场景仍可本地渲染。云端渲染可能上传项目并收费，需另行确认。

## 从零做可复用样片

在本技能目录的终端运行。示例用临时目录创建可编辑的弹簧按钮、正交相机、三点布光和按压回弹关键帧。只做小样时运行到 `preview` 即可。正式项目可将 `WORK` 换成持久的素材目录。

```sh
(
  set -e
  tool="$PWD/scripts/render.py"
  WORK="$(mktemp -d)"
  echo "$WORK"
  cd "$WORK"
  python3 "$tool" demo switch.blend --size 640x360 --fps 24 --frames 48
  python3 "$tool" inspect switch.blend
  python3 "$tool" preview switch.blend proof --scale 50 --frames 1 15 25 29 34 48
  python3 "$tool" render switch.blend take --expect-fps 24
  python3 "$tool" pack take switch.mov
)
```

[样例源码](../scripts/demo_scene.py)只在新的空白后台进程运行。第 15、25、29 帧对应落座、按下、释放。修改片长后用 `inspect` 的 `markers` 读取新落点，最多列出范围内前 8 个标记。用实物做装配参考时，核实零件数量、操作顺序、插槽可达性、接触点及拟音位置。更换题材时保留布光与动作验证方法，按真实结构建模。
