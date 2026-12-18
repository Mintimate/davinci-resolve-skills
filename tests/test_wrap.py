from pathlib import Path
import shutil
import subprocess
import unittest

SCRIPT = Path(__file__).parents[1]/"skills/resolve-fusion-templates/scripts/wrap.lua"
MOCK = """
local made=0
local function id(n) return function() return n end end
local item={GetStart=id(1000),GetName=id("Test"),GetDuration=id(90),GetUniqueId=id("title"),
            GetFusionCompCount=id(1)}
local work={GetName=id("Cut_work"),GetUniqueId=id("work"),GetSetting=id("30")}
local t={GetName=id("Title_scratch"),GetUniqueId=id("scratch"),GetSetting=id("30"),
         GetIsTrackEnabled=id(true),GetIsTrackLocked=id(false),GetStartFrame=id(1000),
         GetTrackCount=id(1),GetItemListInTrack=function(_,k) if k=="video" then return {item,__flags=4194304} end
            if k=="audio" and double then return {item,__flags=4194304} end return {__flags=4194304} end,
         CreateCompoundClip=function(_,items,opts)
            assert(items[1]==item and opts.name=="Chapter_01")
            made=made+1
            return {GetDuration=id(90),GetMediaPoolItem=id({GetUniqueId=id("pool")})}
         end}
local p={GetName=id("Demo"),GetUniqueId=id("project"),GetTimelineCount=id(1),
         IsRenderingInProgress=id(false),GetTimelineByIndex=id(work)}
resolve={GetCurrentPage=id("edit")}
rp={project=id(p),timeline=id(t)}
"""


class NativeTitle(unittest.TestCase):
    def test_isolated_compound(self):
        lua = shutil.which("luajit") or shutil.which("lua")
        if not lua:
            self.skipTest("Lua needed")
        src = SCRIPT.read_text(encoding="utf-8")
        cfg = 'apply=true,project_id="project",timeline_id="scratch",clip_id="title",expected="Test",duration=90'
        apply = src.replace("apply=false", cfg)
        commands = (MOCK + "\nlocal function read()\n" + src + "\nend\nlocal function write()\n" +
                    apply + "\nend\n" + """
assert(not read().wrapped and made==0)
double=true
assert(not pcall(write) and made==0)
double=false
assert(write().media_pool_id=="pool" and made==1)
""")
        subprocess.run([lua,"-"],input=commands,text=True,check=True)
