# 搜索规则与边界

## 找到真正的根目录

先试默认扫描，再用界面效果库的 Show Folder 或本机 Fusion 路径映射确认自定义目录。Mac、Windows 与 Linux 的常用目录不同，程序包内置资源与用户安装文件都可能存在。可显式传目录、单个压缩包或单个文件，不要扫描整个主目录或磁盘。

```sh
python3 scripts/catalog.py --root "Templates" --root "Shared/Motion.drfx" --query "标题" --limit 8
python3 scripts/catalog.py --root "Templates" --root "Shared/Motion.drfx" --id LOCAL_ID
```

- `--query` 在文件主名、包名和相对分类中匹配全部空格分词，兼容中文和全半角。用 `--exact` 按主名精确匹配，去掉扩展名。名称不一定与本地化菜单相同。
- `--kind` 可选 title、generator、transition、effect、fusion、macro、composition 等。默认每页 12 项，`--offset 12` 读下一页。用 `total` 判断是否唯一，不能只看一页的行数。
- 默认先看 `--summary`。条目中的 root 是扫描根序号。ID 由本机文件位置、成员和序号派生，换机、移动或更新包后重新检索。不能当作内容签名或安全凭据。
- `controls.pins` 只从简单的 InstanceInput 声明读取候选 ID 及其来源。SourceOp 是内部来源线索，Source 可能指向内部输入。写入时以实例实际公开的控件为准。脚本不解释 Lua、默认值或表达式。嵌套语法、动态发布、编码差异可能造成漏报或误报。默认最多返回 32 个候选。
- 普通节点图可能没有公开引脚。此时看 `node_types` 和 `input_names`，它们只列文件中识别出的常见类型与输入名，不保证相互对应。即使有 StyledText 也不能认定它是可写的公开文字控件。必须先探查时间线实例，核对节点、连接和表达式。
- 跳过链接、危险成员名和常见系统辅助文件。压缩包上限 512 MiB、5 万成员，单个声明只读至 2 MiB。文件损坏、加密或未知编码时看 warnings、protected 与 unavailable；零警告不代表模板能执行。只处理来源可信的文件。文件名、包名、分类和控件名也可能敏感，只在本机使用，不随代码发布。

## 识别类型

| 来源 | 实际入口 |
|---|---|
| `Edit/Titles`、`Edit/Generators` | 剪辑页的标题或发生器。核对能否透明叠加及所在轨 |
| `Edit/Transitions` | 剪辑页转场，确认切点、左右余量和对齐方式 |
| `Edit/Effects` | 剪辑页效果，先确认目标片段，再在检查器查对应实例 |
| `Fusion`、`Macros`、`.comp` | 合成页、宏或合成文件。检查图像端口，避免替换主合成 |
| `.drt`、`.drp`、`.drb` | 时间线、工程或媒体箱。只按类型标记，使用相应的导入流程，不能作为标题插入 |
| `.drx`、`.cube`、`.fuse` | 调色、LUT 或可执行扩展。仅识别文件种类，不加载，不当作图文模板 |

普通转场、OFX 插件、仅通过界面注册的项目和不可读取的资源可能没有独立的 setting 文件。优先核对本机效果库和当前 MCP 能力。不要为追求匹配而解包、重分发或运行未知脚本。
