# 归档检查和恢复

适用于 `archive_project` 生成的目录。以下命令在技能目录运行，`backup`、`previous`、`bundle` 均为示例。清单含真实本地路径，按私有资料处理。

```sh
python3 scripts/archive.py check backup
python3 scripts/archive.py pack backup --out bundle
python3 scripts/archive.py verify bundle
python3 scripts/archive.py review backup --also previous --keep originals --candidate draft.mov --report review.json
```

- `check` 验证导出的四份文件摘要，比对源文件存在性、大小和修改时间。媒体池可能包括未使用素材。
- `pack` 按清单复制文件到新目录，按序号分隔同名文件，保留原始文件名，另记媒体映射表的摘要。复制前检查清单和剩余空间，确认所有来源都属于本次备份范围。中断时可能留下不完整目录。
- `verify` 从包内的映射和摘要独立复核，不依赖原盘。用新名称导入 DRP，或在测试工程导入 DRT，按 `media.json` 顺序与 `dependencies.json` 对照重连。同名文件逐一核对，另查序列帧、外部合成、代理、字体和插件。
- `review` 可重复传入 `--also`、`--keep` 和 `--candidate`。清单引用、同一文件的别名、依赖所在目录与保留路径列为保护项。未解析来源、其他多链接文件、目录和软链接需另查。未被所给清单引用的文件仍可能属于其他工程。此命令只生成报告，不能据此直接删除。
