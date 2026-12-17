-- plan.py prepends the local configuration. Lua 5.1+.
local p, t = rp.project(), rp.timeline()
assert(p and t and p:GetName()==cfg.project, "wrong project")
assert(t:GetName()==cfg.timeline and cfg.timeline~=cfg.original, "wrong timeline")
assert(t:GetStartFrame()==cfg.base and t:GetEndFrame()==cfg.base+cfg.timeline_frames, "timeline changed")
assert(resolve:GetCurrentPage()=="edit" and not p:IsRenderingInProgress(), "open Edit and check render status")
assert(t:GetIsTrackEnabled("video",cfg.track), "disabled track")
local original
for i=1,p:GetTimelineCount() do
  local item=p:GetTimelineByIndex(i)
  if item:GetName()==cfg.original then
    assert(not original, "ambiguous original")
    original=item:GetUniqueId()
  end
end
assert(original and original~=t:GetUniqueId(), "original required")
assert(t:GetIsTrackLocked("video",cfg.track)==false, "locked track")
local z
for _,item in ipairs(t:GetItemListInTrack("video",cfg.track) or {}) do
  if item:GetStart()==cfg.start and item:GetDuration()==cfg.length and item:GetName()==cfg.old then
    assert(not z, "ambiguous target")
    z=item
  end
end
assert(z and z:GetMediaPoolItem(), "no matching media clip")
assert(z:GetTakesCount()==0, "inspect existing takes before retry")
local function lookup(bin)
  for _,m in ipairs(bin:GetClipList() or {}) do
    if m:GetUniqueId()==cfg.uid then return m end
  end
  for _,child in ipairs(bin:GetSubFolderList() or {}) do
    local m=lookup(child)
    if m then return m end
  end
end
local src=assert(lookup(p:GetMediaPool():GetRootFolder()), "missing pool ID")
assert(z:GetMediaPoolItem():GetUniqueId()~=cfg.uid, "already this source")
local function rate(x)
  local n=tonumber(x)
  return n and math.abs(n-cfg.rate)<0.005
end
assert(rate(t:GetSetting("timelineFrameRate")) and rate(src:GetClipProperty("FPS")), "rate mismatch")
assert(tonumber(src:GetClipProperty("Frames"))==cfg.source_frames, "source changed")
local first,last=cfg.source_in,cfg.source_in+cfg.length-1
assert(first>=0 and last<cfg.source_frames, "short source")
local result={old=z:GetName(),new=src:GetName(),first=first,last=last,absolute=cfg.start,written=false}
if not cfg.apply then return result end
assert(z:AddTake(src,first,last), "AddTake failed; re-read before retry")
local n=z:GetTakesCount()
assert(n==2 and z:SelectTakeByIndex(n), "inspect possible partial take")
local selected=z:GetTakeByIndex(n)
assert(selected and selected.mediaPoolItem:GetUniqueId()==cfg.uid and z:GetSelectedTakeIndex()==n, "readback mismatch")
assert(z:GetStart()==cfg.start and z:GetDuration()==cfg.length and z:GetLeftOffset()==first, "timing changed")
assert(t:GetEndFrame()==cfg.base+cfg.timeline_frames, "timeline length changed")
result.written=true
result.take=n
return result
