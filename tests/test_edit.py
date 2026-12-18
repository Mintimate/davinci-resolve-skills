import subprocess
import sys
import unittest
import json
import shutil
from pathlib import Path

PLAN = Path(__file__).parents[1] / "skills" / "resolve-edit" / "scripts" / "plan.py"
LUA = shutil.which("luajit") or shutil.which("lua")
BASE = [sys.executable, str(PLAN), "--project", "Demo", "--original", "Cut",
        "--timeline", "Cut_work", "--fps", "60", "--timeline-start", "216000",
        "--timeline-frames", "36000", "--track", "3", "--start", "600",
        "--frames", "180", "--source-frames", "204", "--source-in", "12", "--pool-id", "source"]
MOCK = """
local new = {
  GetUniqueId=function() return 'source' end,
  GetName=function() return 'New.mov' end,
  GetClipProperty=function(_, name) return name=='Frames' and '204' or '60' end
}
local old={GetUniqueId=function() return 'untouched' end}
local selected = 0
local item={
 GetName=function() return 'Old.mov' end, GetMediaPoolItem=function() return old end,
 GetDuration=function() return 180 end, GetStart=function() return 216600 end,
 GetTakesCount=function() return selected end, GetSelectedTakeIndex=function() return selected end,
 SelectTakeByIndex=function(_,n) selected=n return true end,
 AddTake=function(_,m,a,b) assert(m==new and a==12 and b==191) selected=2 return true end,
 GetLeftOffset=function() return 12 end, GetTakeByIndex=function() return {mediaPoolItem=new} end
}
local t={
 GetName=function() return 'Cut_work' end, GetUniqueId=function() return 'work' end,
 GetStartFrame=function() return 216000 end, GetEndFrame=function() return 252000 end,
 GetIsTrackEnabled=function() return true end, GetIsTrackLocked=function() return false end,
 GetSetting=function() return '60' end, GetItemListInTrack=function() return {item} end
}
local p={
 GetName=function() return 'Demo' end, IsRenderingInProgress=function() return false end,
 GetTimelineCount=function() return 1 end,
 GetTimelineByIndex=function() return {GetName=function() return 'Cut' end,GetUniqueId=function() return 'base' end} end,
 GetMediaPool=function() return {GetRootFolder=function() return {GetClipList=function() return {new} end} end} end
}
rp={project=function() return p end,timeline=function() return t end}
resolve={GetCurrentPage=function() return 'edit' end}
"""

def plan(*args):
    return json.loads(subprocess.check_output(BASE + list(args)))


class Edit(unittest.TestCase):
    def test_mcp_example_matches_plan(self):
        entry = (PLAN.parents[1] / "SKILL.md").read_text(encoding="utf-8")
        args = json.loads(entry.split("```json\n", 1)[1].split("```", 1)[0])
        p = plan("--source-in", "0", "--source-frames", "180", "--pool-id", "MEDIA_ID",
                 "append", "--free")
        self.assertEqual(args, p["request"]["arguments"])

    def test_boundaries(self):
        p = plan("append", "--free")
        self.assertEqual((216600, 216779), (p["absolute_first"], p["absolute_last"]))
        self.assertEqual(p["request"]["arguments"]["clips"][0]["duration_seconds"], 3)
        self.assertEqual(plan("--fps", "30000/1001", "append", "--free")
                         ["request"]["arguments"]["clips"][0]["record_seconds"], 20.02)
        for args in [["append"], ["--start", "35999", "append", "--free"],
                     ["--source-frames", "191", "take", "--old", "Old.mov"],
                     ["--timeline", "Cut", "take", "--old", "Old.mov"]]:
            self.assertNotEqual(0, subprocess.run(BASE+args, capture_output=True).returncode)

    @unittest.skipUnless(LUA, "Lua or LuaJIT required")
    def test_preflight_apply_and_retry(self):
        for flag in [[], ["--apply"]]:
            p = plan("take", "--old", "Old.mov", *flag)
            code = p["request"]["arguments"]["code"]
            check = ("assert(result.written and selected==2 and not pcall(run))" if flag
                     else "assert(not result.written and selected==0)")
            script = MOCK + "\nlocal function run()\n" + code + "\nend\nlocal result=run()\n" + check
            subprocess.run([LUA, "-"], input=script, check=True, text=True)
