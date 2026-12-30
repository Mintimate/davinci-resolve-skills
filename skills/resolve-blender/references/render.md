# 试帧与断点续渲

在本技能目录运行。脚本优先使用 `--blender` 指定的程序，其次查 `BLENDER_BIN` 和 PATH，macOS 也检查标准应用目录。使用 Blender 后台进程、出厂启动配置和离线模式，不保存对输入工程的更改。仅打开可信文件，自动执行的内嵌脚本和部分驱动会被禁用。

本地验证版本为 Blender 5.3.1。旧版可先用 `blender --help` 确认支持 `--offline-mode`。下面示例的 `shot.blend`、`proof` 和 `take` 应替换为工程与输出目录的实际路径。

## 核对与预演

```sh
python3 scripts/render.py inspect shot.blend
python3 scripts/render.py preview shot.blend proof --start 101 --end 148 --scale 50 --frames 101 116 127 148
```

- Blender 的 `--start`、`--end` 都包含端点，省略时用场景范围。脚本逐帧输出，不沿用跳帧步长。文件从 `frame_000000.png` 开始，序号等于场景帧减首帧。预演保留相对编号，默认取首中尾、25% 尺寸和少量采样。
- 用 `--scene` 指定场景。默认沿用引擎，可用 `--engine cycles` 或 `--engine eevee` 试验。Cycles 默认自动选可用设备，找不到 GPU 则用 CPU。指定 `--device metal` 等后若不可用会报错。不同执行环境能看到的设备可能不同，检查返回的 `device`。
- 只看画面时检查是否存在覆盖相机的序列编辑器片段、裁剪、景深和切镜拖影。按动作、入出场和相机切换追加试帧。正式出片前再试一小段连续运动。
- 目标是单视图、方形像素的相机动画。工作副本中的合成器文件输出节点会在后台临时静音，避免旁路写入。复杂多层 EXR、立体视图或依赖自定义启动插件时另行配置。

## 正式渲染

```sh
python3 scripts/render.py render shot.blend take --start 101 --end 148 --expect-fps 30000/1001 --scale 100 --samples 32 --transparent --limit 8
python3 scripts/render.py status take --deep
python3 scripts/render.py render shot.blend take --start 101 --end 148 --expect-fps 30000/1001 --scale 100 --samples 32 --transparent --resume
```

- `--expect-fps` 只核对，不改速。正式渲染默认沿用场景分辨率百分比和采样，输出 16 位 PNG。按需指定 `--transparent` 或 `--opaque`。保留原场景的视图变换，预演、正式版和不同版本用独立目录。
- `--limit` 只限制本批新帧。用 `--reserve-gb` 指定磁盘余量，`--threads` 调节线程数。需要排错时，`--log` 指向新的本地日志。
- `status` 读取目录中的 `blender-job.json`，只返回进度与少量待补帧，`--deep` 另查逐帧摘要。部分完成时状态为 `partial`，查询命令退出码为 1。分批渲染正常结束也可能仍是 `partial`。
- 续渲用原配置追加 `--resume`。脚本核对场景文件摘要、可枚举的外部路径及其大小和修改时间、设备、帧区间与渲染设置。有效帧跳过，只补未完成和已登记但校验失败的帧。若遇到未登记的同名文件，先确认归属，保留原件。模拟缓存或未列出的依赖变更时，另开目录。
