# 用 MCP 放置和复核

以下工具名以 resolve-pilot 为例。先看本机工具清单和 schema。没有同名工具时按功能匹配，不猜测缺失字段。示例使用 Demo 项目的 Cut 时间线、Cut_work 副本、30 fps；位置默认从时间线开头算。

## 写入前

1. 会话首次调用 `resolve_pilot_status({})`，若用 console 通道先提醒用户避免同时输入。读取 `get_workflow_guide({"name":"animation"})`，再给 `get_resolve_state` 传 `{"include_clips":true,"include_markers":false}`。确认项目、目标时间线、时基、上层字幕和打码、下层视频，标记可用的轨道和帧区间。若通道为 manual，不可将返回的代码当作执行结果。
2. 已获编辑授权时，在已确认的副本操作。需要新建时用 `manage_timelines` 传 `{"action":"duplicate","name":"Cut","new_name":"Cut_work"}`，若重名则先核对现有副本。再读状态，必要时 `manage_timelines` 传 `{"action":"open","name":"Cut_work"}` 后确认。
3. 按下面一条路径执行。示例中选定 V3 为空，不可照搬到被占用的区间。

## 任选一条路径

### 竖屏素材铺模糊底

需要独立背景文件时，可用 `create_blurred_background({"path":"SOURCE_VIDEO","output_path":"NEW_BACKGROUND_MP4","width":1920,"height":1080,"blur":20})`。替换为实际绝对路径与目标偶数画幅。新文件用 `.mp4` 生成无声视频，或用 `.png` 取单帧。`status=running` 时按原参数续查。确认输出画幅和时长后，按需在副本中放到主体下方，保持源入点和时长一致。不要重复铺原声。

### 简单数字

给 `make_overlay` 传如下参数。例子展示从零到示例读数的计数器。展示真实数据前核对原值。

```json
{"kind":"counter","start_value":0,"end_value":120,"decimals":0,"suffix":" views","duration_seconds":5,"animation_seconds":0.4,"position":[0.5,0.6],"color":[0.9,1,1],"place":{"start_seconds":3,"track":3},"overwrite":false}
```

`position` 原点在左下。也支持 `lower_third`、`text_pop`、`progress_bar`。中文用实际存在的字体文件 `font_path`。省略 `place` 时只生成素材，要匹配目标尺寸和 fps。指定 `place` 时成功后已上轨，不再追加。

### 单行标题

给 `add_title` 传 `{"text":"Data flow","start_seconds":3,"duration_seconds":5,"track":3,"animation":"slide_up","animation_seconds":0.4,"position":[0.5,0.3]}`。要输入中文，`font` 用 Fusion 字体家族名，核对样式，遇到字体不可用时只从可用清单中选择。

### 镜头推拉

当用户只想给静帧加轻推，先核对 `get_resolve_state` 返回的片段列表。V1 是第 1 轨，索引 0 是该轨列表的第一个片段，不能把时间线总序号或包含转场的 Lua 下标拿来用。

`animate_clip` 示例为 `{"mode":"render","track":1,"index":0,"zoom_from":1,"zoom_to":1.05,"center_to":[0.5,0.5],"easing":"ease_in_out","overwrite":false}`。该模式从源媒体生成覆盖层，核对它是否漏掉原片已有的调色、裁切、遮挡或标题。若选择 `dynamic_zoom`，它直接改变片段，固定运动不接受自定义中心、倍率和缓动。需要多层独立运动时用生成器或 Fusion。

### 自制透明 MOV

先用 `--start 90 --track 3 --timeline Cut_work` 生成成品和工具参数。如已通过 `import_media` 导入，用成功返回的 `media_pool_id` 替换下例的 `MEDIA_ID`，再调用 `append_clips`。文件路径与媒体 ID 二选一。

```json
{"timeline":"Cut_work","clips":[{"media_pool_id":"MEDIA_ID","in_seconds":0,"duration_seconds":5,"media":"video","record_seconds":3,"track":3}]}
```

## 旧图与重试处理

- 覆盖旧静态卡时，透明头尾会透出旧卡。优先在副本中使用等长备选镜头替换，或只禁用已核准的旧卡并使用空轨。若确认 V2 第一个片段就是单独旧卡，可用 `set_clip_properties` 传 `{"track_type":"video","track":2,"indices":[0],"enabled":false}`。切勿整轨关闭其他遮挡。若文字已烧在底片上，需要干净底片才能做真实透明进出场。
- 如果任务返回 `running`，按照已安装工具的轮询约定检查。只有工具明确要求用相同参数轮询时才这么做。写入超时先重读片段与当前位置，避免重复放置。

## 读回标准

`get_resolve_state` 传 `{"include_clips":true,"track_type":"video","track_index":3}`。核对名称、入点、长度、轨道及全片长度。若返回绝对帧，先减去时间线起帧。然后 `timeline_frames` 传 `{"positions":[{"frame":89},{"frame":90},{"frame":96},{"frame":165},{"frame":233},{"frame":239},{"frame":240}],"layout":"grid","width":384}`。只取总帧数以内的相对帧位置，紧邻的 89、240 帧用于看前后衔接，不增加素材时长。核对遮挡、渐入渐出、文字和尾帧，试听与旁白同步。若失败，保留副本并停止后续输出，先查明错位、透明度或混合模式的问题。
