-- Prepare an append, check the newly placed nest, or unpack only that instance.
local p,t=rp.project(),rp.timeline()
assert(p:GetName()==q.project and t:GetName()==q.timeline and q.track>=2,"WRONG_WORK")
assert(resolve:GetCurrentPage()=="edit" and not p:IsRenderingInProgress(),"NEED_EDIT")
local function named(name)
    local found
    for i=1,p:GetTimelineCount() do
        local candidate=p:GetTimelineByIndex(i)
        if candidate:GetName()==name then
            assert(not found,"AMBIGUOUS_TIMELINE")
            found=candidate
        end
    end
    return assert(found,"NO_TIMELINE")
end
local src=named(q.source)
local tid,sid,oid=t:GetUniqueId(),src:GetUniqueId(),named(q.original):GetUniqueId()
assert(tid and sid and oid and tid~=sid and tid~=oid and sid~=oid and
       named(q.timeline):GetUniqueId()==tid,"SAME_TIMELINE")
for _,k in ipairs({"timelineFrameRate","timelineResolutionWidth","timelineResolutionHeight"}) do
    local value=t:GetSetting(k)
    assert(value and value~="" and value==src:GetSetting(k),"FORMAT_MISMATCH")
end
local function each(timeline,kind,track,visit)
    local items=timeline:GetItemListInTrack(kind,track)
    assert(type(items)=="table","UNAVAILABLE_TRACK")
    for key,item in pairs(items) do
        if key~="__flags" then visit(item) end
    end
end
local clip
for _,kind in ipairs({"video","audio","subtitle"}) do
    for i=1,src:GetTrackCount(kind) do
        each(src,kind,i,function(item)
            assert(not clip and kind=="video" and i==1,"EXPECT_SINGLE_V1")
            clip=item
        end)
    end
end
assert(clip and src:GetIsTrackEnabled("video",1) and clip:GetClipEnabled() and
       clip:GetStart()==src:GetStartFrame() and clip:GetEnd()==src:GetEndFrame() and
       clip:GetFusionCompCount()==1 and not clip:GetMediaPoolItem(),"NEED_DIRECT_TEMPLATE")
assert(type(clip.DecomposeInPlace)=="function","USE_EFFECTS_LIBRARY")
local media=assert(src:GetMediaPoolItem(),"NO_SOURCE_MEDIA")
local base,last=t:GetStartFrame(),t:GetEndFrame()
local duration=clip:GetDuration()
local start=base+q.start
assert(q.start>=0 and duration>0 and start+duration<=last,"OUT_OF_RANGE")
local rate=tostring(t:GetSetting("timelineFrameRate"))
local fps=assert(tonumber(rate),"CHECK_RATE")
local ntsc={[23.976]=24000,[29.97]=30000,[47.952]=48000,[59.94]=60000,[119.88]=120000}
if ntsc[fps] then fps=ntsc[fps]/1001 end
assert(fps>0,"CHECK_RATE")
local observed={project_id=p:GetUniqueId(),timeline_id=tid,source_id=sid,source_clip=clip:GetUniqueId(),
                pool_id=media:GetUniqueId(),duration=duration,origin=base,fps=rate,name=clip:GetName()}
assert(observed.project_id and observed.pool_id and observed.source_clip and observed.name,"NO_ID")
local verify=q.project_id~=nil
for k,v in pairs(observed) do
    if verify then assert(q[k]==v,"STALE_"..k) else q[k]=v end
end
local function atTarget()
    if t:GetTrackCount("video")<q.track then return nil end
    assert(t:GetIsTrackLocked("video",q.track)==false and t:GetIsTrackEnabled("video",q.track),"TRACK")
    local match
    each(t,"video",q.track,function(item)
        if item:GetEnd()>start and item:GetStart()<start+duration then
            assert(not match and item:GetStart()==start and item:GetEnd()==start+duration,"OVERLAP")
            match=item
        end
    end)
    return match
end
local item=atTarget()
-- The same work-timeline samples can be inspected before and after placement.
local pictures={positions={},layout="grid",width=400}
local first,span=q.start,duration-1
local previous
for _,f in ipairs({first-1,first,first+math.floor(span/8),first+math.floor(span/2),
                   first+math.floor(7*span/8),first+span,first+duration}) do
    if f>=0 and f<last-base and f~=previous then
        table.insert(pictures.positions,{frame=f})
        previous=f
    end
end
if not verify then
    assert(not q.apply and not item,"OCCUPIED")
    return {status="PLACE",request=q,timeline_frames=pictures,append_clips={timeline=q.timeline,clips={{
        media_pool_id=q.pool_id,media="video",track=q.track,record_seconds=q.start/fps,
        in_seconds=0,duration_seconds=duration/fps}}}}
end
assert(item and item:GetClipEnabled(),"CHECK_PLACEMENT")
local function native(x)
    return x and x:GetName()==q.name and not x:GetMediaPoolItem() and x:GetFusionCompCount()==1
end
local function report(x)
    return {status="NATIVE",name=x:GetName(),clip_id=x:GetUniqueId(),track=q.track,
            start=q.start,duration=duration,comps=x:GetFusionCompCount(),timeline_frames=pictures}
end
if native(item) and q.apply~=true then return report(item) end
local pool=assert(item:GetMediaPoolItem(),"NOT_A_NEST")
assert(pool:GetUniqueId()==q.pool_id and item:GetFusionCompCount()==0 and
       item:GetLeftOffset()==0 and item:GetDuration()==duration,"WRONG_NEST")
local nid=assert(item:GetUniqueId(),"NO_NEST_ID")
if q.apply~=true then
    q.apply,q.nested_id=true,nid
    return {status="CHECK_NEST",request=q}
end
assert(nid==q.nested_id and rp.timeline():GetUniqueId()==tid and
       atTarget():GetUniqueId()==nid and not p:IsRenderingInProgress(),"STALE_NEST")
local ok,done=pcall(function() return item:DecomposeInPlace() end)
local result=atTarget()
assert(ok and done==true and native(result) and result:GetClipEnabled() and
       t:GetEndFrame()==last and result:GetUniqueId()~=nid,"INSPECT_BEFORE_RETRY")
return report(result)
