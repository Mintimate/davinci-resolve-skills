-- Prepend a literal q table directly or via prepare.py. No evaluation of template files.
-- Skip only Resolve's list metadata. Preserve keyed and sparse entries.
local function entries(list)
    assert(type(list)=="table", "UNAVAILABLE_LIST")
    local key
    return function()
        repeat key=next(list,key) until key~="__flags"
        if key~=nil then return key,list[key] end
    end
end
local p, t = rp.project(), rp.timeline()
assert(p and t and t:GetName()==q.timeline and p:GetName()==q.project,"WRONG_CONTEXT")
local base=t:GetStartFrame()
local report={project_id=p:GetUniqueId(),timeline_id=t:GetUniqueId(),fps=t:GetSetting("timelineFrameRate"),
              kind=q.kind,written=false}
local function number(fn)
    local ok,n=pcall(fn)
    if ok and type(n)=="number" then return n end
end
if q.kind=="title" or q.kind=="generator" then
    for _,kind in ipairs({"video","audio","subtitle"}) do
        for i=1,t:GetTrackCount(kind) do
            local list=t:GetItemListInTrack(kind,i)
            assert(type(list)=="table","UNAVAILABLE_TRACK")
            for _ in entries(list) do report.status="NOT_EMPTY";return report end
        end
    end
    report.status="EMPTY"
    if not q.insert_into_empty then return report end
    assert(q.project_id and q.timeline_id and q.project_id==report.project_id and
           q.timeline_id==report.timeline_id and q.name and q.name~="", "STALE_SCRATCH")
    assert(tonumber(report.fps) and math.abs(tonumber(report.fps)-q.fps)<0.005,"RATE_CHANGED")
    assert(t:GetTrackCount("video")>=1 and t:GetIsTrackLocked("video",1)==false and
           t:GetIsTrackEnabled("video",1) and not p:IsRenderingInProgress(),"TRACK_OR_RENDER")
    assert(resolve:GetCurrentPage()=="edit" and t:GetCurrentTimecode()==t:GetStartTimecode(),"GO_TO_START")
    assert(rp.timeline():GetUniqueId()==report.timeline_id,"STALE_SCRATCH")
    local added
    if q.kind=="title" then added=t:InsertFusionTitleIntoTimeline(q.name)
    else added=t:InsertFusionGeneratorIntoTimeline(q.name) end
    assert(added,"NO_RESPONSE_CHECK_BEFORE_RETRY")
    report.status="CHECK_INSERT"
    report.written=true
    report.start=added:GetStart()-base
    report.frames=added:GetDuration()
    report.clip_id=added:GetUniqueId()
    report.comps=number(function()return added:GetFusionCompCount()end)
    return report
end
assert(q.frame>=0 and q.track<=t:GetTrackCount("video"),"CHECK_POSITION")
local target=base+q.frame
assert(target<t:GetEndFrame(),"OUTSIDE_TIMELINE")
local clips=t:GetItemListInTrack("video",q.track)
assert(type(clips)=="table","UNAVAILABLE_TRACK")
if q.kind=="transition" then
    -- A card may sit above continuous footage. Show every nearby edge, even
    -- when the selected track is missing one side or contains a transition.
    local left,right
    report.overlaps=0
    report.cut=q.frame
    report.timeline_frames=t:GetEndFrame()-base
    report.nearby={}
    for track=1,t:GetTrackCount("video") do
        if t:GetIsTrackEnabled("video",track) then
            for _,item in entries(t:GetItemListInTrack("video",track)) do
                local s,e=item:GetStart()-base,item:GetEnd()-base
                if s<=q.frame+q.frames and e>=q.frame-q.frames then
                    local row={track=track,start=s,finish=e}
                    local ok,enabled=pcall(function() return item:GetClipEnabled() end)
                    if ok and type(enabled)=="boolean" then row.enabled=enabled end
                    if #report.nearby<48 then table.insert(report.nearby,row)
                    else report.truncated=true end
                end
            end
        end
    end
    for _,item in entries(clips) do
        if item:GetEnd()==target then assert(not left,"AMBIGUOUS_LEFT");left=item end
        if item:GetStart()==target then assert(not right,"AMBIGUOUS_RIGHT");right=item end
        if item:GetStart()<target and item:GetEnd()>target then report.overlaps=report.overlaps+1 end
    end
    report.status="CHECK_CUT"
    if not left or not right then return report end
    report.left_tail=number(function()return left:GetRightOffset()end)
    report.right_head=number(function()return right:GetLeftOffset()end)
    report.required_each=math.ceil(q.frames/2)
    report.status="CHECK_TRIM_AND_RATE"
    if report.left_tail and report.right_head and
       math.min(report.left_tail,report.right_head)<report.required_each then
        report.status="POSSIBLE_SHORT_HANDLES"
    end
    return report
end
assert(q.kind=="effect","UNSUPPORTED_KIND")
local selected
for _,item in entries(clips) do
    if item:GetStart()==target then assert(not selected,"AMBIGUOUS_START");selected=item end
end
assert(selected,"NO_ITEM")
report.clip_id=selected:GetUniqueId()
report.comps=number(function()return selected:GetFusionCompCount()end)
local ok,fx=pcall(function()return selected:GetEffects()end)
if ok and type(fx)=="table" then
    report.effect_count=0
    for _ in entries(fx) do report.effect_count=report.effect_count+1 end
end
report.status="CHECK_EFFECT_INSTANCE"
return report
