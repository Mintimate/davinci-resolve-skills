"""Exercise generated run_lua payloads against a disposable Fusion double."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

BASE = Path(__file__).resolve().parents[1] / "skills" / "resolve-fusion-templates"
LUA = shutil.which("luajit") or shutil.which("lua")
READ = dict(project="Demo", timeline="Cut_work", track=2, start=120)
WRITE = dict(READ, original="Cut", project_id="p-demo", timeline_id="tl-copy",
             clip_id="title-a", duration=90, expected="第一章", value="准备工作",
             reg="TextPlus", tool="Caption", input="StyledText", apply=True)
NUMBER = dict(WRITE, input="Size", write_type="Number", min=0, max=1,
              confirm_numeric=True, expected=.2, value=.4)
POINT = dict(NUMBER, input="Center", write_type="Point", min=[0,0], max=[1,1],
             expected=[.5,.5], value=[.45,.8])
MOCK = """
local writes, value = 0, "第一章"
local pin = {
 GetAttrs=function() return {INPS_ID="StyledText", INPS_DataType="Text"} end,
 GetConnectedOutput=function() if connected then return {} end end,
 GetExpression=function() return expr end
}
local text = {
 GetAttrs=function() return {TOOLS_Name="Caption", TOOLS_RegID="TextPlus"} end,
 GetInputList=function() return {x=pin,__flags=4194304} end,
 GetInput=function() return value end,
 SetInput=function(self, name, v)
  writes=writes+1
  assert(name=="StyledText")
  if not ignore then value=v end
 end
}
local comp = {
 GetAttrs=function() return {COMPN_RenderStart=24} end,
 GetToolList=function() return {named=text,__flags=4194304} end
}
local item = {
 GetStart=function() return 1120 end,
 GetUniqueId=function() return "title-a" end,
 GetDuration=function() return 90 end,
 GetFusionCompCount=function() return count or 1 end,
 GetFusionCompByIndex=function(self,i) assert(i==1) return comp end,
 GetFusionCompNameList=function() return {"A","B"} end
}
local copy = {
 GetName=function() return "Cut_work" end,
 GetStartFrame=function() return 1000 end,
 GetUniqueId=function() return "tl-copy" end,
 GetItemListInTrack=function(self,k,t)
  assert(k=="video" and t==2)
  return {{GetStart=function() return 1001 end},item,duplicate and item or nil,__flags=4194304}
 end,
 GetIsTrackLocked=function() return locked or false end
}
local original = {
 GetName=function() return "Cut" end,
 GetUniqueId=function() return "tl-old" end
}
local project = {
 GetName=function() return "Demo" end,
 GetUniqueId=function() return "p-demo" end,
 GetTimelineCount=function() return 2 end,
 GetTimelineByIndex=function(self,i) return ({copy,original})[i] end,
 IsRenderingInProgress=function() return busy or false end
}
local rp={project=function() return project end,timeline=function() return copy end}
"""


def build(obj):
    return subprocess.run([sys.executable, str(BASE / "scripts/request.py")],
                          input=json.dumps(obj), text=True, capture_output=True)


class Fusion(unittest.TestCase):
    def test_guarded_payload(self):
        for obj in [dict(READ, start=-1), dict(READ, track=0), dict(READ, apply=True),
                    dict(READ, apply="false"), dict(WRITE, original="Cut_work"),
                    dict(WRITE, value="bad\x00text"), dict(READ, extra="x")]:
            self.assertNotEqual(build(obj).returncode, 0)

    def test_caption_probe_is_read_only(self):
        probe = dict(READ, caption="新文案", original="Cut")
        for data in [dict(probe, apply=True), dict(probe, tool="T"), dict(probe, caption="  "),
                     dict(probe, original="Cut_work"), dict(READ, caption="a")]:
            self.assertNotEqual(build(data).returncode, 0)

    def test_fonts_need_two_distinct_public_pins(self):
        q = dict(READ, original="Cut", tool="Group", input="Input1", font="Local", style="Bold")
        for data in [q, dict(q, style_id="Input1"), dict(q, style_id="Input2", value="x"),
                     dict(q, style_id="Input2", published_text=True), dict(READ, caption_id="Input2")]:
            self.assertNotEqual(build(data).returncode, 0)

    def test_numeric_validation(self):
        for obj in [dict(NUMBER, value=True), dict(NUMBER, min=.5),
                    dict(NUMBER, expected=float("nan")), dict(NUMBER, value=float("inf")),
                    dict(NUMBER, value="0.4"), dict(NUMBER, confirm_numeric=False),
                    dict(NUMBER, published_text=True), dict(POINT, min=0),
                    dict(POINT, value=[.3]), dict(POINT, value=[0,1,0]),
                    dict(POINT, expected=[.2,True]), dict(POINT, value=[.5,-.2]),
                    dict(POINT, expected={"x":1, "y":2}), dict(WRITE, value=.4)]:
            with self.subTest(obj=obj):
                self.assertNotEqual(build(obj).returncode, 0)

    @unittest.skipUnless(LUA, "requires lua or luajit")
    def test_lua(self):
        attack = 'Line "1"\n"} error("must not execute") --'
        cases = [
            (READ, "", 'r.status=="LIST" and r.rows[1].id=="Caption"', 0),
            (dict(READ,tool="Caption"), "", 'r.rows[1].id=="StyledText"', 0),
            (dict(WRITE,apply=False), "", 'r.status=="READ" and r.value=="第一章"', 0),
            (WRITE, "", 'r.status=="READ_BACK" and value=="准备工作"', 1),
            (dict(WRITE,value=attack), "", 'r.status=="READ_BACK" and value==' + json.dumps(attack), 1),
            (WRITE,"count=0",'r.status=="NO_COMP"',0),
            (WRITE,"count=2",'r.status=="CHOOSE_COMP"',0),
        ]
        for flag in ["expr='time'", "expr=''", "connected=true",
                     "pin.GetExpression=nil", "busy=true", "duplicate=true", "locked=true"]:
            cases.append((WRITE,flag,None,0))
        for key in ["project", "timeline", "input", "tool", "project_id", "timeline_id",
                    "clip_id", "expected", "reg", "original"]:
            cases.append((dict(WRITE,**{key:"other"}),"",None,0))
        cases.append((WRITE,"ignore=true",None,1))
        probe = dict(READ, caption="新文案", original="Cut")
        macro = """
local published = {
    GetAttrs=function() return {INPS_ID="Input27", INPS_DataType="Text",
        INPID_InputControl=widget or "TextEditControl", INPS_Name=label or "文本"} end,
    GetConnectedOutput=pin.GetConnectedOutput, GetExpression=pin.GetExpression
}
local group = {
    GetAttrs=function() return {TOOLS_Name="Group",TOOLS_RegID="GroupOperator"} end,
    GetInputList=function() return {published,extra and published or nil,__flags=1} end,
    GetInput=text.GetInput, SetInput=function(self,k,v)
        assert(k=="Input27")
        writes=writes+1
        value=v
    end
}
comp.GetToolList=function() return {named=text, g=group, __flags=1} end
"""
        direct = """
copy.GetItemListInTrack=function() return {item,__flags=1} end
item.GetStart=function() return 1000 end
item.GetName=function() return "Text+" end
copy.GetEndFrame=function() return 1090 end
copy.GetSetting=function() return "30" end
comp.GetAttrs=function() return {COMPN_RenderStart=0, COMPN_RenderEnd=89} end
pin.GetKeyFrames=function() return {__flags=3, [5]=hasKey and 1 or nil} end
pin.GetAttrs=function() return {INPS_ID="Size",INPS_DataType="Number"} end
value=0.08
"""
        size = dict(READ, track=1, start=0, tool="Caption", input="Size")
        ready = dict(WRITE, input="Input27", tool="Group", reg="GroupOperator", published_text=True)
        cases.extend([
            (probe, "", 'r.status=="CAPTION_READY" and r.request.expected=="第一章"', 0),
            (probe, macro, 'r.request.input=="Input27" and r.request.tool=="Group" '
             'and r.request.apply and r.request.clip_id=="title-a" and r.request.value=="新文案"', 0),
            (ready, macro, 'r.status=="READ_BACK" and value=="准备工作"', 1),
            (size, direct, 'r.pop.tool=="Caption" and r.pop.size==0.08 and r.pop.index==0', 0),
            (size, direct+"hasKey=true", "not r.pop", 0),
            (size, direct+"connected=true", "not r.pop", 0),
        ])
        for condition in ["extra=true", "connected=true", 'expr="time"', 'label="脚本"',
                          'widget="FontFileControl"', 'label="Comments"']:
            cases.append((probe, macro+condition, 'r.status=="CHECK_CAPTION" and not r.request', 0))
            cases.append((ready, macro+condition, None, 0))
        two = macro + """
local another={GetAttrs=function() return {INPS_ID="Input12",INPS_Name="样式文本",
               INPID_InputControl="TextEditControl",INPS_DataType="Text"} end,
               GetConnectedOutput=pin.GetConnectedOutput, GetExpression=pin.GetExpression}
group.GetInputList=function()return {published,another}end
group.GetInput=function(_,id) if id=="Input12" then return "副标题" end return value end
"""
        multiline = macro + 'value="A\\nB\\nC"'
        cases.extend([
            (probe, two, 'r.status=="CHECK_CAPTION" and #r.candidates==2 and not r.request', 0),
            (dict(probe,caption_id="Input12"), two, 'r.request.expected=="副标题"', 0),
            (dict(probe,caption_id="Input9"), two, 'not r.request', 0),
            (probe, multiline, 'r.status=="CHECK_LINES" and not r.request', 0),
            (dict(probe,caption="甲\n乙\n丙"), multiline, 'r.status=="CAPTION_READY"', 0),
            (dict(ready,expected="A\nB\nC"), multiline, None, 0),
            (dict(ready,expected="A\nB\nC",value="甲\n乙\n丙"), multiline, 'r.status=="READ_BACK"', 1),
        ])
        fonts = macro + """
local function fontPin(id,label)
    return {GetAttrs=function() return {INPS_ID=id, INPS_Name=label,
                     INPID_InputControl="FontFileControl", INPS_DataType="Text"} end,
            GetConnectedOutput=pin.GetConnectedOutput, GetExpression=pin.GetExpression}
end
local current={Input8="Original",Input13="Regular"}
group.GetInputList=function() return {fontPin("Input8","字体"),fontPin("Input13",label or "字型")} end
group.GetInput=function(_,k)return current[k] end
group.SetInput=function(_,k,v) writes=writes+1;current[k]=v end
resolve={Fusion=function() return {FontManager={GetFontList=function()
            return {Local={Bold="installed"}} end}} end}
"""
        fq = dict(READ,original="Cut",tool="Group",input="Input8",style_id="Input13",
                  font="Local",style="Bold")
        fw = dict(fq,apply=True,project_id="p-demo",timeline_id="tl-copy",clip_id="title-a",
                  duration=90,reg="GroupOperator",expected="Original",expected_style="Regular")
        cases.extend([
            (fq, fonts, 'r.status=="FONT_READY" and r.request.expected_style=="Regular"', 0),
            (fw, fonts, 'r.status=="FONT_READ_BACK" and current.Input13=="Bold"', 2),
            (fw, fonts+'label="路径"', None, 0),
            (fw, fonts+"connected=true", None, 0),
            (dict(fw,font="Missing"), fonts, None, 0),
            (dict(fw,style="Missing"), fonts, None, 0),
            (dict(fw,expected_style="Other"), fonts, None, 0),
        ])
        scalar = """
value=.2
pin.GetAttrs=function()
    return {INPS_ID="Size",INPS_DataType="Number",INPN_MinAllowed=0,
            INPN_MaxAllowed=.7,INPID_InputControl=widget or "SliderControl"}
end
text.SetInput=function(self,k,v)
    writes=writes+1
    assert(k=="Size" and type(v)=="number")
    value=v+1e-8
    if reject then return false end
end
"""
        point = """
value={.5,.5,0,__flags=4194304}
pin.GetAttrs=function()
    return {INPS_ID="Center",INPS_DataType="Point",INPID_InputControl="OffsetControl"}
end
text.SetInput=function(self,k,v)
    writes=writes+1
    assert(k=="Center" and #v==2 and v[1]==.45)
    value={v[1],v[2],0}
end
"""
        path = """
pin.GetAttrs=function() return {INPS_ID="FileName",INPS_DataType="Text"} end
"""
        cases.extend([
            (dict(NUMBER, apply=False), scalar, 'r.status=="READ" and r.hard_max==.7', 0),
            (NUMBER, scalar, 'r.status=="READ_BACK" and math.abs(r.value-.4)<1e-6', 1),
            (dict(NUMBER, value=.8), scalar, None, 0),
            (dict(NUMBER, expected=.1), scalar, None, 0),
            (NUMBER, scalar + 'widget="ComboControl"', None, 0),
            (NUMBER, scalar + 'widget="ActionButton"', None, 0),
            (NUMBER, scalar + 'reject=true', None, 1),
            (dict(NUMBER, input="StyledText"), "", None, 0),
            (dict(POINT, apply=False), point, 'r.status=="READ" and #r.value==2', 0),
            (POINT, point, 'r.status=="READ_BACK" and r.value[2]==.8', 1),
            (POINT, point + 'value={.5,.5,3}', None, 0),
            (POINT, point + 'value={.5,.5,x=1}', None, 0),
            (POINT, point + 'value={.5,0/0}', None, 0),
            (POINT, point + 'connected=true', None, 0),
            (NUMBER, scalar + 'expr="time"', None, 0),
            (POINT, point + 'item.GetUniqueId=function()return "new" end', None, 0),
            (dict(WRITE,input="FileName",published_text=True),path,None,0),
            (dict(WRITE,input="FileName",apply=False),path,'r.value==nil',0),
            (NUMBER, scalar + """
local i=0
text.GetInput=function() i=i+1 if i>=4 then return .1 end return value end
""", None, 1),
        ])
        for data, flags, cond, expected in cases:
            with self.subTest(data=data, flags=flags):
                payload=build(data)
                self.assertEqual(payload.returncode,0,payload.stderr)
                code=json.loads(payload.stdout)["code"]
                check="assert(ok and "+cond+",tostring(r))" if cond else "assert(not ok)"
                script=(MOCK+"\n"+flags+"\nlocal ok,r=pcall(function()\n"+code+"\nend)\n"
                        +check+f"\nassert(writes=={expected})")
                r=subprocess.run([LUA,"-"],input=script,text=True,capture_output=True)
                self.assertEqual(r.returncode,0,r.stderr)


if __name__ == "__main__":
    unittest.main()
