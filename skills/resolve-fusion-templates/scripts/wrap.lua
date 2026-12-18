-- Replace this one table locally. Inspect first. Only for a disposable, single-title timeline.
local q={project="Demo", scratch="Title_scratch", work="Cut_work", name="Chapter_01", apply=false}
local p, t = rp.project(), rp.timeline()
assert(q.scratch ~= q.work and p:GetName() == q.project and t:GetName() == q.scratch, "WRONG_CONTEXT")
assert(resolve:GetCurrentPage()=="edit" and not p:IsRenderingInProgress(), "EDIT_REQUIRED")
local work
for i=1,p:GetTimelineCount() do
    local candidate=p:GetTimelineByIndex(i)
    if candidate:GetName()==q.work then
        assert(not work, "AMBIGUOUS_WORK")
        work=candidate
    end
end
assert(work and work:GetUniqueId()~=t:GetUniqueId(), "NO_WORK_COPY")
for _,key in ipairs({"timelineFrameRate","timelineResolutionWidth","timelineResolutionHeight"}) do
    local setting=t:GetSetting(key)
    assert(setting and setting~="" and setting==work:GetSetting(key), "FORMAT_MISMATCH")
end
local clip
for _,kind in ipairs({"video","audio","subtitle"}) do
    for i=1,t:GetTrackCount(kind) do
        local items=t:GetItemListInTrack(kind,i)
        assert(type(items)=="table", "TRACK_UNAVAILABLE")
        for key,item in pairs(items) do
            if key~="__flags" then
                assert(not clip and kind=="video" and i==1, "NOT_A_SINGLE_V1_TITLE")
                clip=item
            end
        end
    end
end
assert(clip and clip:GetStart()==t:GetStartFrame() and clip:GetFusionCompCount()==1, "CHECK_TITLE")
assert(t:GetIsTrackLocked("video",1)==false and t:GetIsTrackEnabled("video",1), "CHECK_TRACK")
local info={project_id=p:GetUniqueId(),timeline_id=t:GetUniqueId(),clip_id=clip:GetUniqueId(),
            title=clip:GetName(),duration=clip:GetDuration(),wrapped=false}
if q.apply~=true then return info end
assert(q.project_id and q.timeline_id and q.clip_id and q.project_id==info.project_id and
       q.timeline_id==info.timeline_id and q.clip_id==info.clip_id and
       q.expected==info.title and q.duration==info.duration, "STALE_CONTEXT")
assert(type(q.name)=="string" and #q.name>0 and info.duration>0, "CHECK_NAME_OR_LENGTH")
local compound=t:CreateCompoundClip({clip},{name=q.name,startTimecode="00:00:00:00"})
assert(compound and compound:GetDuration()==info.duration,"INSPECT_SCRATCH")
local media=assert(compound:GetMediaPoolItem(),"CHECK_POOL_BEFORE_RETRY")
info.media_pool_id=assert(media:GetUniqueId(),"CHECK_MEDIA_ID")
info.wrapped=true
return info
