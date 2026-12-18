import json
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile, ZipInfo

BASE = Path(__file__).parents[1] / "skills/resolve-template-library/scripts"
CAT = [sys.executable, str(BASE / "catalog.py")]
PREP = [sys.executable, str(BASE / "prepare.py")]
LUA = shutil.which("luajit") or shutil.which("lua")


def call(*args):
    return json.loads(subprocess.check_output([*CAT, *map(str, args)]))


class Catalog(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.folder = self.base / "Edit/Titles/案 例"
        self.folder.mkdir(parents=True)
        (self.folder / "Label.setting").write_text("{}", encoding="utf-8")
        with ZipFile(self.base / "Box.drfx", "w") as z:
            z.writestr("Edit/Titles/Labels/Label.setting", '''
            { Test = MacroOperator {
                Input1 = InstanceInput { SourceOp = "Text1", Source = "StyledText" },
                Custom = InstanceInput { SourceOp = "Size1", Source = "Size" },
                Note = "private_sample_value"
            } }''')
            z.writestr("Edit/Transitions/Label.setting", "{}")
            z.writestr("Edit/Effects/Shadow.setting", "{}")
            z.writestr("Edit/Generators/Background.setting", "{}")
            z.writestr("Fusion/Tools/Grid.setting", "{}")
            z.writestr("Edit/Titles/Hidden.png", b"")
            z.writestr("__MACOSX/._Ignore.setting", b"")
            z.writestr("../../escape.setting", b"")
            z.writestr(r"Z:\Folder\unsafe.setting", b"")
            link = ZipInfo("Edit/Titles/Symbol.setting")
            link.external_attr = (stat.S_IFLNK | 0o777) << 16
            z.writestr(link, "Hidden.setting")

    def read(self, *args):
        return call("--root", self.base, *args)

    def test_names_are_scoped_and_searchable(self):
        summary = self.read("--summary")
        self.assertNotIn("items", summary)
        self.assertEqual(summary["kinds"], dict(title=2, generator=1, transition=1,
                                                 fusion=1, effect=1))
        self.assertEqual(self.read("--query", "案 例")["total"], 1)
        hit = self.read("--kind", "title", "--exact", "Ｌａｂｅｌ")
        self.assertEqual(hit["status"], "choose")
        self.assertEqual(len({i["id"] for i in hit["items"]}), 2)
        self.assertNotIn(str(self.base), json.dumps(hit))
        self.assertEqual(self.read("--kind", "transition", "--exact", "label")["status"], "single")
        self.assertEqual(self.read("--offset", 1, "--limit", 2)["items"],
                         self.read()["items"][1:3])
        self.assertEqual(self.read("--query", "absent")["status"], "empty")
        self.assertFalse((self.base.parent/"escape.setting").is_file())

    def test_no_private_values_or_execution(self):
        src = self.read("--query", "box labels")["items"][0]
        info = self.read("--id", src["id"])
        self.assertEqual(info["controls"]["pins"][0]["Source"], "StyledText")
        self.assertTrue(info["controls"]["macro_or_group"])
        self.assertNotIn("private_sample_value", str(info))
        self.assertEqual(self.read("--id","0000")["status"], "empty")

    def test_plain_graph_exposes_names_but_not_text(self):
        f = self.folder/"Plain.setting"
        f.write_text('Title = TextPlus { Inputs = { StyledText = Input { Value = "demo_only" }, '
                     'Size = Input { Value = 0.08 } } }', encoding="utf-8")
        ident = self.read("--exact","Plain")["items"][0]["id"]
        item = self.read("--id",ident)
        self.assertEqual(item["controls"]["pins"], [])
        self.assertEqual(item["controls"]["node_types"], ["TextPlus"])
        self.assertEqual(item["controls"]["input_names"], ["StyledText","Size"])
        self.assertNotIn("demo_only", str(item))

    def test_container_subfolder_and_single_file(self):
        item = call("--root", self.folder)["items"][0]
        self.assertEqual((item["kind"], item["category"]), ("title","案 例"))
        self.assertEqual(call("--root",self.folder/"Label.setting")["items"][0]["id"], item["id"])
        f = self.base / "edit/Documents/subfolder/Local.setting"
        f.parent.mkdir(parents=True)
        f.write_text("{}")
        hit = call("--root", f)
        self.assertEqual(hit["items"][0]["kind"],"unknown")
        self.assertNotIn("subfolder", str(hit))

    def test_limits_zip_and_opaque_inputs(self):
        (self.base/"Broken.drfx").write_bytes(b"no zip")
        d = self.base/"Macros"
        d.mkdir()
        (d/"Private.setting").write_bytes(b"\0a")
        with ZipFile(self.base/"Other.zip", "w") as z:
            z.writestr("Edit/Titles/Level.setting",b"x"*(2*1024*1024+1))
        self.assertEqual(self.read("--summary")["warnings"]["unreadable_package"],1)
        for label in ("Private", "Level"):
            entry=self.read("--exact",label)["items"][0]
            self.assertEqual(self.read("--id",entry["id"])["controls"]["status"], "unavailable")
        self.assertEqual(self.read("--kind","macro")["total"], 1)
        self.assertNotEqual(subprocess.run(CAT+["--root",str(self.base),"--limit","0"],
                                          capture_output=True).returncode,0)


MOCK = """
local function val(v) return function() return v end end
local clip={ GetEffects=val({__flags=4194304,style={}}), GetStart=val(1000),GetEnd=val(1070),GetRightOffset=val(2),
  GetFusionCompCount=val(1), GetDuration=val(70), GetUniqueId=val('c') }
local second={ GetStart=val(1070),GetEnd=val(1130),GetLeftOffset=val(6) }
local count=0
local t={ GetName=val('Title_scratch'),GetUniqueId=val('t'), GetStartFrame=val(1000),
  GetEndFrame=val(1130),GetSetting=val('30'), GetTrackCount=val(1),
  GetItemListInTrack=function(_,k) if k=='video' and busy then return {second,clip,__flags=4194304} end return {__flags=4194304} end,
  GetIsTrackEnabled=val(true),GetIsTrackLocked=val(false),GetCurrentTimecode=val('0'),GetStartTimecode=val('0'),
  InsertFusionTitleIntoTimeline=function(_,name) count=count+1 return clip end,
  InsertFusionGeneratorIntoTimeline=function(_,name) count=count+1 return clip end }
local p={GetName=val('Demo'),GetUniqueId=val('p'),IsRenderingInProgress=val(false)}
rp={project=val(p),timeline=val(t)}
resolve={GetCurrentPage=val('edit')}
"""
def code(*args):
    return json.loads(subprocess.check_output(PREP+list(args)+[
        "--project","Demo","--timeline","Title_scratch"]))["code"]


@unittest.skipUnless(LUA,"Lua or LuaJIT required")
class Prepare(unittest.TestCase):
    def check(self, payload, snippet):
        subprocess.run([LUA,"-"],input=MOCK+"\nlocal function run()\n"+payload+"\nend\n"+snippet,
                       text=True,check=True)

    def test_unexpected_track_keys_cannot_permit_writes(self):
        payload = code("title", "--name", "Test", "--fps", "30", "--project-id", "p",
                       "--timeline-id", "t", "--insert-into-empty")
        self.check(payload, "t.GetItemListInTrack=val({__flags=1,other=2}); "
                   "assert(run().status=='NOT_EMPTY' and count==0); "
                   "t.GetItemListInTrack=val(nil); assert(not pcall(run) and count==0)")

    def test_empty_only(self):
        for kind in ("title","generator"):
            self.check(code(kind), "assert(run().status=='EMPTY' and count==0)")
            args = [kind,"--name",'An "example" 标题',"--fps","30","--project-id","p",
                    "--timeline-id","t","--insert-into-empty"]
            self.check(code(*args), "busy=true; assert(run().status=='NOT_EMPTY' and count==0); "
                       "busy=false; assert(run().written and count==1)")
            self.check(code(*args,"--timeline-id","stale"),"assert(not pcall(run) and count==0)")

    def test_transition_and_effect_are_read_only(self):
        self.check(code("transition","--frame","70","--frames","9"),
                   "busy=true; local d=run();assert(d.status=='POSSIBLE_SHORT_HANDLES' "
                   "and d.required_each==5 and #d.nearby==2 and d.nearby[1].start==70 "
                   "and d.nearby[2].finish==70 and d.cut==70 and not d.written and count==0)")
        self.check(code("effect","--frame","0"),
                   "busy=true;local d=run();assert(d.clip_id=='c' and d.effect_count==1 "
                   "and not d.written and count==0)")
        bad = PREP+["transition","--project","Demo","--timeline","Title_scratch",
                    "--frame","70","--frames","8","--insert-into-empty"]
        self.assertNotEqual(subprocess.run(bad,capture_output=True).returncode,0)
