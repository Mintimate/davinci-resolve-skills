# 剪一段录屏教程

示例有一段人物出镜、一段操作录屏、一条定稿主麦和一次按键音。总长 10 秒，24 fps。以下步骤可以分次进行，每次只给助手当前任务和本地文件位置。

## 先做计划

按[配音对版](../skills/resolve-conform/references/manifest.md)的示例准备剪辑表。假设第二句口播从 4 秒开始，那么切到操作画面是第 96 帧，拟音落在第 99 帧。把第二句改到 5 秒时，两处应分别变成 120 和 123。按素材真实长度确认还有足够余量。

需要高亮操作按钮时，用[坐标换算](../skills/resolve-tutorial/references/callout.md)把裁切后的录屏控件映射到成片。另按[字幕定位](../skills/resolve-captions/references/position.md)检查双行字幕和章节条。

## 组装与续接

先读 `resolve_pilot_status` 和当前目标。支持批量接口时，将下列参数传给 `build_timeline`，把占位符换成生成的剪辑表绝对路径。

```json
{"manifest":"MANIFEST_PATH","mode":"preview"}
```

预期为 4 段、3 轨、240 帧。预检通过说明文件能读、计划成立。获准创建后确认目标名空闲，用 `create` 建新时间线。用同一清单调用 `verify_timeline`。如果只缺一段且没有冲突，用 `resume` 补齐。出现同名异源、轨道锁定或时间线变化先看差异。字幕与章节另查。

## 试渲、交付和恢复

按[交付](../skills/resolve-delivery/references/render.md)用不同文件名试渲与直出。按任务编号等到成功，再检查导出文件、音轨与片尾。需要证明一段动画分两处出现时，用[入片核验](../skills/resolve-qc/references/match.md)对比导出结果。

需要迁移时，用 `archive_project` 导出新目录并按[归档检查](../skills/resolve-archive/references/package.md)复制源文件，在隔离位置验证。只向对话传递任务编号、数量、差异和仍待核对的事项。清单、路径和完整日志保存在本地。
