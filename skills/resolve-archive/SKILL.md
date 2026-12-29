---
name: resolve-archive
description: 达芬奇工程归档、媒体依赖核验、恢复包与旧版清理清单。
metadata:
  author: Mintimate
---

# 工程归档与换机

先确定要工程副本、可迁移素材包还是清理评估。盘点时用 `inspect_timeline` 看汇总，需要完整媒体池路径时加 `include_pool:true` 和本地 `report_path`。

导出时用 `archive_project` 指明当前工程、时间线和新目录。仅在需要保存现场时开 `save_first`。旧版可用 `checkpoint` 导出 DRP、`export_timeline` 导出 DRT，另查媒体依赖。DRP 是工程，DRT 是单条时间线，两者都要另外保留源媒体。

用[归档脚本](references/package.md)查清单、复制素材或评估旧版。报告缺失路径、跨版本依赖及尚未验证的字体、插件、图像序列和外部合成。换机后在副本试恢复，核对轨道、时长、关键画面和声音，再决定是否清理。上传和删除按用户指定范围另行处理。
