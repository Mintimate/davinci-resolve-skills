local q = {project="Demo", timeline="Cut_work", track=2, start=120}
-- run_lua code. The first line is the ONLY per-call configuration. Start read-only.
-- Skip only Resolve's list metadata. Preserve keyed and sparse entries.
local function entries(list)
    assert(type(list)=="table", "UNAVAILABLE_LIST")
    local key
    return function()
        repeat key=next(list,key) until key~="__flags"
        if key~=nil then return key,list[key] end
    end
end
local project, tl = rp.project(), rp.timeline()
assert(project:GetName() == q.project and tl:GetName() == q.timeline, "WRONG_CONTEXT")
local origin = tl:GetStartFrame()
local found,items = nil,0
for _, clip in entries(tl:GetItemListInTrack("video", q.track)) do
    items=items+1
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
local rows, node, target, kind, attr, stylePin = {}
local tools = comp:GetToolList(false)
for _, tool in entries(tools) do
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
-- Only published text controls on groups, or a direct, ungrouped Text+.
-- Never pick comments, script editors, file choosers or a nested Follower.
local function group(reg) return reg=="GroupOperator" or reg=="MacroOperator" end
local function captionPin(reg,a)
    if a.INPS_DataType~="Text" then return false end
    if reg=="TextPlus" then return a.INPS_ID=="StyledText" end
    if not group(reg) or a.INPID_InputControl~="TextEditControl" then return false end
    local label=string.lower(a.INPS_Name or "")
    local names={["文本"]=true,["样式文本"]=true,["标题"]=true,["文字"]=true,
                 ["花字"]=true,text=true,["styled text"]=true,title=true,caption=true,
                 ["主标题"]=true,["副标题"]=true,["main title"]=true,subtitle=true}
    return names[label] and (a.INPS_ID:match("^Input%d+$") or
           a.INPS_ID=="StyledText" or a.INPS_ID=="Text")
end
local function sameRows(old,new)
    local _,a=old:gsub("\r\n","\n"):gsub("[\r\n]","")
    local _,b=new:gsub("\r\n","\n"):gsub("[\r\n]","")
    return a==0 or a==b
end
if q.caption then
    assert(not q.apply and q.original and q.original~=q.timeline,"PROBE_ONLY")
    local grouped=false
    for _,r in ipairs(rows) do if group(r.reg) then grouped=true end end
    local choices,selected={},nil
    for _,tool in entries(tools) do
        local a=tool:GetAttrs()
        local reg=a.TOOLS_RegID
        if group(reg) or (not grouped and reg=="TextPlus") then
            for _,pin in entries(tool:GetInputList()) do
                local b=pin:GetAttrs()
                if b.INPS_ID and captionPin(reg,b) and
                   (not q.caption_id or b.INPS_ID==q.caption_id) then
                    selected=tool
                    local row={tool=a.TOOLS_Name,reg=reg,input=b.INPS_ID,
                               label=b.INPS_Name,driver=state(pin)}
                    if row.driver=="static" then
                        local v=tool:GetInput(row.input)
                        if type(v)=="string" and #v<=256 then row.value=v end
                    end
                    choices[#choices+1]=row
                end
            end
        end
    end
    result.candidates=choices
    result.status="CHECK_CAPTION"
    if #choices~=1 or choices[1].driver~="static" then return result end
    q.tool,q.input=choices[1].tool,choices[1].input
    node,result.reg=selected,choices[1].reg
end
if q.tool then
    assert(node, "NO_NODE")
    for _, pin in entries(node:GetInputList()) do
        local a = pin:GetAttrs()
        local id = a.INPS_ID
        if id and q.font and id==q.style_id then
            assert(not stylePin,"AMBIGUOUS_STYLE")
            stylePin=pin
        elseif id and q.input == id then
            assert(not target, "AMBIGUOUS_INPUT")
            target, kind, attr = pin, a.INPS_DataType, a
        elseif id and not q.input and
            (not q.filter or string.find(string.lower(id),string.lower(q.filter),1,true)
             or string.find(string.lower(a.INPS_Name or ""),string.lower(q.filter),1,true)) then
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
result.id, result.label, result.type, result.driver = q.input, attr.INPS_Name, kind, state(target)
local function finite(n)
    return type(n)=="number" and n==n and math.abs(n)<math.huge
end
local function point(v)
    if type(v)~="table" or not finite(v[1]) or not finite(v[2]) then return nil end
    for k, val in pairs(v) do
        if k~="__flags" and k~=1 and k~=2 and not (k==3 and val==0) then return nil end
    end
    return {v[1],v[2]}
end
local function clean(v)
    if kind=="Text" and type(v)=="string" then return v end
    if kind=="Number" and finite(v) then return v end
    if kind=="Point" then return point(v) end
end
local function equal(a,b)
    if a==nil or b==nil then return false end
    if kind=="Text" then return a==b end
    if kind=="Number" then return math.abs(a-b)<=1e-6 end
    return math.abs(a[1]-b[1])<=1e-6 and math.abs(a[2]-b[2])<=1e-6
end
local control = tostring(attr.INPID_InputControl or "")
result.control = control
local sensitive = false
local key = string.lower(q.input .. " " .. control)
for _,word in ipairs({"file","path","script","command","execute","button","browse","folder","password","url"}) do
    if key:find(word,1,true) then sensitive=true end
end
if not sensitive and (kind=="Text" or kind=="Number" or kind=="Point") then
    result.value = clean(node:GetInput(q.input))
end
if kind=="Number" then
    if finite(attr.INPN_MinAllowed) then result.hard_min=attr.INPN_MinAllowed end
    if finite(attr.INPN_MaxAllowed) then result.hard_max=attr.INPN_MaxAllowed end
end
result.status = "READ"
-- Short path for a freshly inserted, untrimmed Text+ on an empty test timeline.
-- Record facts only. The planner converts frame offsets to tool arguments.
if not q.apply and q.track==1 and q.start==0 and items==1 and count==1 and
   result.reg=="TextPlus" and q.input=="Size" and result.driver=="static" and
   result.value and result.render_start==0 and result.render_end==result.duration-1 then
    local ok,keys=pcall(function() return target:GetKeyFrames() end)
    if ok and type(keys)=="table" and found:GetName()=="Text+" and
       tl:GetEndFrame()-origin==result.duration then
        local n=0
        for _ in entries(keys) do n=n+1 end
        result.existing_keys=n
        if n==0 then
            result.pop={recipe="pop",kind="title",track=1,index=0,start=0,comps=1,
                reg=result.reg,tool=q.tool,input=q.input,type=kind,driver=result.driver,
                existing_keys=n,size=result.value,duration=result.duration,
                timeline_frames=result.duration,fps=tl:GetSetting("timelineFrameRate")}
        end
    end
end
if q.caption then
    result.status="CHECK_CAPTION"
    if result.driver=="static" and type(result.value)=="string" and
       result.value~=q.caption and count==1 and captionPin(result.reg,attr) then
        if group(result.reg) and not sameRows(result.value,q.caption) then
            result.status="CHECK_LINES"
            return result
        end
        result.status="CAPTION_READY"
        result.request={project=q.project,timeline=q.timeline,track=q.track,start=q.start,
            project_id=result.project_id,timeline_id=result.timeline_id,clip_id=result.clip_id,
            original=q.original,duration=result.duration,tool=q.tool,reg=result.reg,
            input=q.input,expected=result.value,value=q.caption,published_text=true,apply=true}
    end
    return result
end
-- FontFileControl is excluded from generic writes. Only accept installed family/style pairs.
local function checkFont()
    local family,style=target:GetAttrs(),stylePin:GetAttrs()
    local function published(a,labels)
        return a.INPS_DataType=="Text" and a.INPID_InputControl=="FontFileControl"
               and a.INPS_ID:match("^Input%d+$") and labels[string.lower(a.INPS_Name or "")]
    end
    assert(group(result.reg) and published(family,{font=true,["字体"]=true})
           and published(style,{style=true,["font style"]=true,["样式"]=true,["字型"]=true})
           and state(target)=="static" and state(stylePin)=="static","CHECK_FONT_PAIR")
    local fonts=resolve:Fusion().FontManager:GetFontList()
    assert(type(fonts[q.font])=="table" and q.style~="__flags" and
           fonts[q.font][q.style]~=nil,"CHECK_INSTALLED_FONT_AND_STYLE")
end
if q.font then
    assert(stylePin and count==1,"CHECK_STYLE_ID")
    checkFont()
    local family,style=node:GetInput(q.input),node:GetInput(q.style_id)
    assert(type(family)=="string" and type(style)=="string","UNKNOWN_FONT")
    if not q.apply then
        if family==q.font and style==q.style then result.status="FONT_UNCHANGED";return result end
        q.expected,q.expected_style=family,style
        q.project_id,q.timeline_id,q.clip_id=result.project_id,result.timeline_id,result.clip_id
        q.duration,q.reg,q.apply=result.duration,result.reg,true
        result.status,result.request="FONT_READY",q
        return result
    end
end
if q.apply ~= true then return result end
-- One static control. Connections, expressions and ambiguous inputs stay untouched.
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
if q.font then
    assert(tl:GetUniqueId()==rp.timeline():GetUniqueId() and
           node:GetInput(q.input)==q.expected and node:GetInput(q.style_id)==q.expected_style,
           "STALE_FONT")
    checkFont()
    if q.expected~=q.font then
        assert(node:SetInput(q.input,q.font)~=false and node:GetInput(q.input)==q.font,
               "CHECK_FONT_IN_COPY")
    end
    checkFont()
    if node:GetInput(q.style_id)~=q.style then
        assert(node:SetInput(q.style_id,q.style)~=false,"CHECK_STYLE_IN_COPY")
    end
    assert(node:GetInput(q.input)==q.font and node:GetInput(q.style_id)==q.style,
           "CHECK_FONT_IN_COPY")
    result.status,result.family,result.style="FONT_READ_BACK",q.font,q.style
    return result
end
local expected, new = clean(q.expected), clean(q.value)
assert(not sensitive and result.driver=="static" and equal(result.value,expected)
       and new~=nil and not equal(expected,new), "DYNAMIC_WRONG_TYPE_OR_CHANGED")
if kind=="Text" then
    assert(not group(result.reg) or sameRows(expected,new),"CHECK_LINES")
    assert(not q.write_type and captionPin(result.reg,attr)
           and (result.reg=="TextPlus" or q.published_text==true),
           "CHECK_PUBLIC_TEXT_CONTROL")
else
    assert(q.write_type==kind and q.confirm_numeric==true and not q.published_text,
           "CHECK_NUMERIC_CONTROL")
    local valid = {SliderControl=true, ScrewControl=true, RangeControl=true,
                   ColorControl=true, OffsetControl=true, PointControl=true,
                   AngleControl=true, PositionControl=true}
    assert(control=="" or valid[control], "CHECK_WIDGET_IN_INSPECTOR")
    local lo, hi = clean(q.min), clean(q.max)
    assert(lo and hi, "MISSING_BOUNDS")
    if kind=="Number" then
        assert(new>=lo and new<=hi, "USER_RANGE")
        assert((attr.INPN_MinAllowed==nil or (result.hard_min and new>=result.hard_min))
            and (attr.INPN_MaxAllowed==nil or (result.hard_max and new<=result.hard_max)),
            "HARD_LIMIT")
    else
        for i=1,2 do assert(lo[i]<=new[i] and new[i]<=hi[i], "USER_RANGE") end
    end
end
assert(tl:GetUniqueId()==rp.timeline():GetUniqueId() and state(target)=="static" and
       equal(clean(node:GetInput(q.input)),expected), "RECHECK_SELECTION")
local accepted = node:SetInput(q.input,new)
local observed = clean(node:GetInput(q.input))
assert(accepted~=false and equal(observed,new) and state(target)=="static" and
       equal(clean(node:GetInput(q.input)),new), "WRITE_UNVERIFIED_CHECK_COPY")
result.status,result.value = "READ_BACK",observed
return result
