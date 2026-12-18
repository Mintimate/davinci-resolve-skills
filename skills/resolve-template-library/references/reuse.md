# 从模板文件找到能换字的实例

## 选一个能完成任务的模板

在本技能目录执行。将示例路径换为用户给出的本机文件。单个文件可用 `--root "Label.setting" --inspect`。同名时核对包、分类和预览。一次最多比较 12 项，`--offset` 翻页。

```sh
python3 scripts/catalog.py --root "Pack.drfx" --kind title --query "花字" --inspect
python3 scripts/catalog.py --root "Pack.drfx" --id LOCAL_ID
```

| `controls.route` | 如何处理 |
|---|---|
| `probe_caption` | 发现一个已发布文案入口和一个主输出。核对 `captions`，在已安装的实例上只读探查 |
| `inspect_controls` | 有多个候选或结构不完整。按画面选择主标题、副标题等具体字段 |
| `no_published_caption_found` | 可能是贴纸、装饰或未识别的图。核查检查器，不能凭标题分类承诺能换字 |
| `check_transition` / `check_effect` | 检查主图像端口与效果库分类。转场放在剪点，效果放在片段。两者都跳过标题试插 |

看 `candidate_id` 与 `SourceOp`、`Source` 的对应关系。`StyledTextFollower.Text` 常是逐字动画的文案来源，`TextPlus.StyledText` 也可能直接公开。`animation_hints` 仅表示识别到相关节点，查找表还可能用于其他用途。`script_markers` 只提示部分回调，无法证明安全。扫描不执行脚本，不打印默认文案。

优先使用已安装的可信模板。按[空轨试插](operation.md)插入，转到 `resolve-fusion-templates` 的 `caption` 探查。核对实例标签、旧字、连接和实际动画。若文件与已安装版本不一致，以实例为准。第一次先完成一条，批量前至少再试最长文案。不同语义分开选型，例如提问用气泡、关键词用短花字、数据用卡片。不要给所有句子套同一个贴纸。

## 只有文件，且确实要另存一份

对用户有权复用的简单模板，用 `variant.py` 在已有的私人工作目录创建一个全新的 `.setting`。沿用同一组 `--root`，填入该项 `id`、`controls.sha256` 及从预览或本地核实的旧文案。输出目录不要选安装目录或公共仓库。

```sh
python3 scripts/variant.py --root "Pack.drfx" --id LOCAL_ID --sha256 DIGEST --expected "原文案" --caption "第一步" --out "Work/Label_A.setting"
```

- 只支持唯一公开入口、简单单行静态文字、直接值或空样式数组。拒绝旧值不符、内容变更、有表达式、非空样式或目标已存在。不会全局替换，也不会打包字体、依赖或媒体。
- 发现回调标记默认停下。优先在已安装实例上操作。只有在来源可信、已检查相关代码并确实需要原样保留时才加 `--keep-reviewed-scripts`。副本会保留原有脚本，工具不会执行或清理它们。
- `COPY_ONLY` 只证明已另存文件。需要使用时先确认依赖，在获准的独立 Fusion 合成中从界面导入可信副本，检查输出连到该试验合成的 MediaOut。不要自动安装、替换原模板、覆盖已有节点图或执行文件内容。预览入场、停留、退场后再决定是否复用。
