"""Mock only the calls used by the upper-track native placement workflow."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).parents[1]/"skills/resolve-fusion-templates/scripts/native.py"
LUA = shutil.which("luajit") or shutil.which("lua")
Q = dict(project="Demo", original="Cut", timeline="Cut_work", source="Scratch", track=4, start=36)
VERIFY = dict(Q, project_id="project", timeline_id="work", source_id="source", source_clip="leaf",
              pool_id="media", duration=120, origin=86400, fps="24", name="Sample")
WRITE = dict(VERIFY, apply=True, nested_id="nest")
MOCK = """
local function val(x)return function()return x end end
local pool={GetUniqueId=val("media")}
local function clip(id,frame,media,comps)
    return {GetUniqueId=val(id), GetName=val("Sample"),GetStart=val(frame),GetEnd=val(frame+120),
            GetDuration=val(120),GetLeftOffset=val(0),GetClipEnabled=val(true),
            GetFusionCompCount=val(comps),GetMediaPoolItem=val(media),DecomposeInPlace=val(false)}
end
local leaf=clip("leaf",1000,nil,1)
local nest=clip("nest",86436,pool,0)
local direct=clip("native",86436,nil,1)
local placed,extra,writes=nil,nil,0
nest.DecomposeInPlace=function()
    writes=writes+1
    placed=direct
    return true
end
local source={GetName=val("Scratch"),GetUniqueId=val("source"),GetMediaPoolItem=val(pool),
    GetSetting=val("24"),GetStartFrame=val(1000),GetEndFrame=val(1120),GetTrackCount=val(1),
    GetIsTrackEnabled=val(true),GetItemListInTrack=function(_,kind)
        if kind=="video" then return {leaf,__flags=1} end
        return {extra,__flags=1}
    end}
local work={GetName=val("Cut_work"),GetUniqueId=val("work"),GetSetting=val("24"),
    GetStartFrame=val(86400),GetEndFrame=val(86592),GetTrackCount=val(4),
    GetIsTrackLocked=val(false),GetIsTrackEnabled=val(true),
    GetItemListInTrack=function(_,kind,i)
        assert(kind=="video" and i==4)
        return {placed,__flags=1}
    end}
local original={GetName=val("Cut"),GetUniqueId=val("orig")}
local p={GetName=val("Demo"),GetUniqueId=val("project"),GetTimelineCount=val(3),
         IsRenderingInProgress=val(false),GetTimelineByIndex=function(_,i)
             return ({original,source,work})[i] end}
rp={project=val(p),timeline=val(work)}
resolve={GetCurrentPage=val("edit")}
"""


def generate(q):
    return subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(q),
                          text=True, capture_output=True)


class Placement(unittest.TestCase):
    def test_reject_missing_context_or_main_track(self):
        for q in [dict(Q, track=1), dict(Q, start=-1), dict(Q, track=True), dict(Q, apply=True),
                  dict(Q, source="Cut"), dict(Q, timeline="Cut"), dict(VERIFY, apply=True),
                  dict(WRITE, apply=False), dict(WRITE, fps=24), dict(WRITE, duration=0)]:
            self.assertNotEqual(generate(q).returncode, 0)

    def run_lua(self, body):
        if not LUA:
            self.skipTest("requires Lua")
        parts = [MOCK]
        for name, q in [("read", Q), ("verify", VERIFY), ("write", WRITE)]:
            out = generate(q)
            self.assertEqual(out.returncode, 0, out.stderr)
            parts += ["local function "+name+"()", json.loads(out.stdout)["code"], "end"]
        subprocess.run([LUA, "-"], input="\n".join(parts+[body]), text=True, check=True)

    def test_place_verify_unpack_and_recheck(self):
        self.run_lua("""
local a=read()
assert(a.status=="PLACE" and a.request.source_clip=="leaf" and not a.request.apply)
local x=a.append_clips.clips[1]
assert(x.track==4 and x.media=="video" and x.duration_seconds==5 and x.record_seconds==1.5)
assert(not pcall(verify) and writes==0)
placed=nest
assert(not pcall(read))
local b=verify()
assert(b.status=="CHECK_NEST" and b.request.nested_id=="nest" and b.request.apply and writes==0)
local c=write()
assert(c.status=="NATIVE" and c.clip_id=="native" and c.start==36 and writes==1)
assert(verify().status=="NATIVE" and not pcall(write) and writes==1)
""")

    def test_stale_or_occupied_never_unpack(self):
        self.run_lua("""
placed=clip("overlap",86435,pool,0)
assert(not pcall(read) and not pcall(write))
placed=nest
extra=leaf
assert(not pcall(write))
extra=nil
work.GetIsTrackLocked=val(true)
assert(not pcall(write))
work.GetIsTrackLocked=val(false)
work.GetEndFrame=val(86555)
assert(not pcall(write))
work.GetEndFrame=val(86592)
nest.GetLeftOffset=val(1)
assert(not pcall(write))
nest.GetLeftOffset=val(0)
nest.GetUniqueId=val("stale")
assert(not pcall(write))
nest.GetUniqueId=val("nest")
pool.GetUniqueId=val("wrong")
assert(not pcall(write))
pool.GetUniqueId=val("media")
leaf.DecomposeInPlace=nil
assert(not pcall(write) and writes==0)
""")

    def test_api_success_without_native_object_fails(self):
        self.run_lua("""
placed=nest
nest.DecomposeInPlace=function() writes=writes+1 return true end
assert(not pcall(write) and writes==1)
""")
