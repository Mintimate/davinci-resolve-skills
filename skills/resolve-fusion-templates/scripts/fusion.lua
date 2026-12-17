local q = {project="Demo", timeline="Cut_work", track=2, start=120}
-- run_lua code. The first line is the ONLY per-call configuration. Start read-only.
local project, tl = rp.project(), rp.timeline()
assert(project:GetName() == q.project and tl:GetName() == q.timeline, "WRONG_CONTEXT")
local origin = tl:GetStartFrame()
local found
for _, clip in pairs(tl:GetItemListInTrack("video", q.track)) do
    if clip:GetStart() == origin + q.start then
        assert(not found, "AMBIGUOUS_START")
        found = clip
    end
end
assert(found, "NO_ITEM")
local count = found:GetFusionCompCount()
local result = {project_id=project:GetUniqueId(), timeline_id=tl:GetUniqueId(),
                clip_id=found:GetUniqueId(), duration=found:GetDuration(), comps=count}
if not count or count < 1 then
    result.status = "NO_COMP"
    return result
end
if count > 1 and not q.comp then
    result.status = "CHOOSE_COMP"
    result.names = found:GetFusionCompNameList()
    return result
end
local comp = assert(found:GetFusionCompByIndex(q.comp or 1), "BAD_COMP")
local attrs = comp:GetAttrs()
result.render_start = attrs.COMPN_RenderStart
result.render_end = attrs.COMPN_RenderEnd
local rows, node, target, kind = {}
for _, tool in pairs(comp:GetToolList(false)) do
    local a = tool:GetAttrs()
    local name, reg = a.TOOLS_Name, a.TOOLS_RegID
    if q.tool and q.tool == name then
        assert(not node, "AMBIGUOUS_NODE")
        node = tool
        result.reg = reg
    end
    if name and not q.tool then
        rows[#rows+1] = {id=name, reg=reg}
    end
end
local function state(input)
    local ok, connection = pcall(function() return input:GetConnectedOutput() end)
    local read, expression = pcall(function() return input:GetExpression() end)
    if not ok or not read then return "unknown" end
    local connected = input:GetAttrs().INPB_Connected
    if connection or (connected and connected ~= 0) then return "connected" end
    if expression ~= nil then return "expression" end
    return "static"
end
if q.tool then
    assert(node, "NO_NODE")
    for _, pin in pairs(node:GetInputList()) do
        local a = pin:GetAttrs()
        local id = a.INPS_ID
        if id and q.input == id then
            assert(not target, "AMBIGUOUS_INPUT")
            target, kind = pin, a.INPS_DataType
        elseif id and not q.input and
            (not q.filter or string.find(string.lower(id),string.lower(q.filter),1,true)) then
            rows[#rows+1] = {id=id, label=a.INPS_Name, type=a.INPS_DataType}
        end
    end
end
if not q.input then
    table.sort(rows,function(a,b) return a.id < b.id end)
    result.total, result.rows = #rows, {}
    local first = 1 + (q.skip or 0)
    for i=first,math.min(first+15,#rows) do result.rows[#result.rows+1] = rows[i] end
    result.status = "LIST"
    return result
end
assert(target, "NO_INPUT")
result.id, result.type, result.driver = q.input, kind, state(target)
if kind == "Text" or kind == "Number" then
    local value = node:GetInput(q.input)
    if type(value) == "string" or type(value) == "number" then result.value = value end
end
result.status = "READ"
if q.apply ~= true then return result end
-- Compare-and-set only a static text field. Do not alter curves or connections.
assert(q.original and q.original ~= q.timeline and not project:IsRenderingInProgress(), "NO_WORK_COPY")
local original
for i=1,project:GetTimelineCount() do
    local other=project:GetTimelineByIndex(i)
    if other:GetName() == q.original then
        assert(not original, "AMBIGUOUS_ORIGINAL")
        original=other:GetUniqueId()
    end
end
assert(original and original ~= result.timeline_id, "NO_ORIGINAL")
assert(result.project_id and result.timeline_id and result.clip_id and
       result.project_id == q.project_id and result.timeline_id == q.timeline_id and
       result.clip_id == q.clip_id and result.reg and result.reg == q.reg and
       result.duration == q.duration, "STALE_SELECTION")
assert(count == 1 and tl:GetIsTrackLocked("video", q.track) == false, "LOCKED_OR_MULTI_COMP")
assert(result.driver == "static" and kind == "Text" and type(q.expected) == "string" and
       type(q.value) == "string" and q.value ~= q.expected and result.value == q.expected,
       "DYNAMIC_WRONG_TYPE_OR_CHANGED")
assert(q.input == "StyledText" or q.published_text == true, "CHECK_PUBLIC_TEXT_CONTROL")
assert(tl:GetUniqueId() == rp.timeline():GetUniqueId() and state(target) == "static" and
       node:GetInput(q.input) == q.expected, "RECHECK_SELECTION")
local accepted = node:SetInput(q.input, q.value)
assert(accepted ~= false and node:GetInput(q.input) == q.value and state(target) == "static",
       "WRITE_UNVERIFIED_CHECK_COPY")
result.status, result.value = "READ_BACK", q.value
return result
