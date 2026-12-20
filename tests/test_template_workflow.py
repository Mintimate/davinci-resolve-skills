"""Run the named-template paths offline with the same doubles as the individual tools."""
import json
import subprocess
import unittest

if __package__:
    from . import test_cue as cue, test_fusion as fusion, test_library as library, test_native as native
else:
    import test_cue as cue
    import test_fusion as fusion
    import test_library as library
    import test_native as native


def payload(process):
    if process.returncode:
        raise AssertionError(process.stderr)
    return json.loads(process.stdout)["code"]


class Workflow(unittest.TestCase):
    def check(self, mock, checks, **scripts):
        if not library.LUA:
            self.skipTest("requires Lua or LuaJIT")
        body = [mock]
        for name, code in scripts.items():
            body.extend(["local function " + name + "()", code, "end"])
        subprocess.run([library.LUA, "-"], input="\n".join(body + [checks]), text=True, check=True)

    def test_generator_reads_back_the_actual_name(self):
        insert = library.code("generator", "--name", "星幕", "--fps", "30", "--project-id", "p",
                              "--timeline-id", "t", "--insert-into-empty")
        self.check(library.MOCK, """
t.InsertFusionTitleIntoTimeline=nil
clip.GetName=val("另一款")
assert(probe().status=="EMPTY" and count==0)
local r=insert()
assert(r.status=="CHECK_INSERT" and r.name=="另一款" and r.clip_id=="c")
assert(r.start==0 and r.frames==70 and r.comps==1 and count==1)
busy=true
assert(insert().status=="NOT_EMPTY" and count==1)
""", probe=library.code("generator"), insert=insert)

    def test_compare_identical_relative_positions_across_placement(self):
        self.check(native.MOCK, """
local before=plan()
assert(before.status=="PLACE" and not before.request.timeline_frames)
placed=nest
local after=unpackOne()
assert(after.status=="NATIVE" and writes==1)
for _,r in ipairs({before,after}) do
    local positions=r.timeline_frames.positions
    assert(#positions==7)
    for i,f in ipairs({35,36,50,95,140,155,156}) do assert(positions[i].frame==f) end
end
placed=nil
work.GetEndFrame=val(86520)
local limited=atStart().timeline_frames.positions
assert(#limited==5 and limited[1].frame==0 and limited[5].frame==119)
""", plan=payload(native.generate(native.Q)), unpackOne=payload(native.generate(native.WRITE)),
                   atStart=payload(native.generate(dict(native.Q, start=0))))

    def test_transition_probe_does_not_apply_by_name(self):
        cmd = library.PREP + ["transition", "--project", "Demo", "--timeline", "Cut_work",
                              "--frame", "240", "--frames", "30", "--name", "光桥"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("read-only", result.stderr)

    def test_adjacent_ab_needs_two_enabled_clips_and_both_handles(self):
        plan = cue.call(dict(fps=30, timeline_frames=900, method="native_ab", cut=240, seconds=1))
        self.assertEqual(plan["range"], [225, 255])
        samples = {p["frame"] for p in plan["timeline_frames"]["positions"]}
        self.assertTrue({224, 225, 239, 240, 254, 255} <= samples)
        probe = library.code("transition", "--frame", str(plan["cut"]), "--frames", str(plan["frames"]))
        self.check(library.MOCK, """
busy=true
t.GetEndFrame=val(1900)
clip.GetEnd,second.GetStart,second.GetEnd=val(1240),val(1240),val(1900)
clip.GetClipEnabled,second.GetClipEnabled=val(true),val(true)
clip.GetRightOffset,second.GetLeftOffset=val(15),val(15)
second.GetUniqueId=val("b")
local r=probe()
assert(r.status=="CHECK_TRIM_AND_RATE" and not r.written and r.required_each==15)
assert(r.left_id=="c" and r.right_id=="b" and r.left_frames==240 and r.right_frames==660)
second.GetLeftOffset=nil
assert(probe().status=="UNKNOWN_HANDLES")
clip.GetRightOffset=val(14)
assert(probe().status=="POSSIBLE_SHORT_HANDLES")
clip.GetRightOffset,second.GetLeftOffset=val(15),val(15)
second.GetEnd=val(1254)
assert(probe().status=="CHECK_CLIP_LENGTH")
second.GetEnd=val(1900)
second.GetClipEnabled=val(false)
assert(probe().status=="CHECK_TRACK")
second.GetClipEnabled=val(true)
t.GetIsTrackLocked=val(true)
assert(probe().status=="CHECK_TRACK")
t.GetIsTrackLocked=val(false)
t.GetIsTrackEnabled=val(false)
assert(probe().status=="CHECK_TRACK")
t.GetIsTrackEnabled=val(true)
second.GetUniqueId=clip.GetUniqueId
assert(probe().status=="CHECK_CUT")
second.GetUniqueId=val("b")
second.GetStart=val(1241)
assert(probe().status=="CHECK_CUT")
second.GetStart=val(1240)
t.GetItemListInTrack=val({clip,second,{GetStart=val(1225),GetEnd=val(1255)}})
assert(probe().status=="CHECK_CUT" and probe().overlaps==1 and count==0)
""", probe=probe)

    def test_filter_by_label_and_only_offer_static_published_text(self):
        read = dict(fusion.READ, tool="Caption")
        probe = dict(fusion.READ, original="Cut", caption="新篇")
        self.check(fusion.MOCK, """
text.GetAttrs=function() return {TOOLS_Name="Caption",TOOLS_RegID="MacroOperator"} end
local attrs={INPS_ID="Input8",INPS_Name="主标题",INPS_DataType="Text",
             INPID_InputControl="TextEditControl"}
pin.GetAttrs=function()return attrs end
local row=list().rows[1]
assert(row.id=="Input8" and row.label=="主标题")
assert(read().label=="主标题" and read().value=="第一章")
local ready=caption()
assert(ready.status=="CAPTION_READY" and ready.request.input=="Input8")
assert(ready.request.expected=="第一章" and ready.request.value=="新篇")
attrs.INPS_Name="副标题"
assert(list().total==0 and caption().status=="CAPTION_READY")
connected=true
assert(not caption().request)
connected=false
attrs.INPS_Name="副标题脚本"
assert(not caption().request and writes==0)
""", list=payload(fusion.build(dict(read, filter="主标题"))),
                   read=payload(fusion.build(dict(read, input="Input8"))),
                   caption=payload(fusion.build(probe)))
