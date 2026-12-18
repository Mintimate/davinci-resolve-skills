"""Exercise the offline file path with synthetic templates, never load Lua assets."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

BASE = Path(__file__).parents[1] / "skills/resolve-template-library/scripts"
TITLE = '''{Tools=ordered() {Group=GroupOperator {
    Inputs={Input47 = InstanceInput { SourceOp="Letters", Source="Text", }},
    Outputs={MainOutput1=InstanceOutput { SourceOp="T", Source="Output" }},
    T=TextPlus { Inputs={ StyledText=Input { SourceOp="Letters", Source="StyledText" }} },
    Letters=StyledTextFollower {Inputs={Text=Input {
        Value=StyledText {Array={}, Value="old_caption"}, }, Delay=Input {Value=2}}},
    Note="old_caption", Curve=AnimCurves {},
    -- Ghost = InstanceInput { SourceOp="Letters", Source="Text" }
    BTNCS_Execute=[=[error("NEVER_RUN") Other=InstanceInput {SourceOp="Letters",Source="Text"}]=]
}}}'''
PLAIN = '''{G=MacroOperator{
    Input12=InstanceInput{SourceOp="T",Source="StyledText"},
    MainOutput1=InstanceOutput{SourceOp="T",Source="Output"},
    T=TextPlus{Inputs={StyledText=Input{Value="old_caption",}}}
}}'''


class Reuse(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.pack = self.root / "Local.drfx"
        self.out = self.root / "Copy.setting"
        with ZipFile(self.pack, "w") as z:
            z.writestr("Edit/Titles/Label.setting", TITLE)
            z.writestr("Edit/Titles/Sticker.setting", "G=GroupOperator{B=Background{}}")
            z.writestr("Edit/Transitions/Wipe.setting",
                       "MainInput1=InstanceInput{} MainInput2=InstanceInput{} MainOutput1=InstanceOutput{}")

    def catalog(self, root):
        r = subprocess.check_output([sys.executable, str(BASE/"catalog.py"), "--root", str(root),
                                     "--inspect"], text=True)
        self.assertNotIn("NEVER_RUN", r)
        self.assertNotIn("old_caption", r)
        return {i["name"]: i for i in json.loads(r)["items"]}

    def copy(self, source, item, *options, expected="old_caption", good=True):
        args = [sys.executable, str(BASE/"variant.py"), "--root", str(source), "--id", item["id"],
                "--sha256", item["controls"]["sha256"], "--expected", expected, "--caption",
                '新 "标题" \\', "--out", str(self.out), *options]
        reply = subprocess.run(args, capture_output=True, text=True)
        self.assertEqual(reply.returncode == 0, good, reply.stderr)
        if good:
            self.assertEqual(json.loads(reply.stdout)["status"], "COPY_ONLY")

    def test_select_title_not_sticker_or_transition(self):
        rows = self.catalog(self.pack)
        label = rows["Label"]["controls"]
        self.assertEqual(label["caption_count"], 1)
        self.assertEqual(label["captions"][0]["candidate_id"], "Input47")
        self.assertEqual(label["animation_hints"], ["AnimCurves", "StyledTextFollower"])
        self.assertTrue(label["script_markers"])
        self.assertEqual(rows["Sticker"]["controls"]["route"], "no_published_caption_found")
        self.assertEqual(rows["Wipe"]["controls"]["route"], "check_transition")

    def test_pair_text_and_style_by_source_not_input_order(self):
        src = self.root/"Pair.setting"
        src.write_text(PLAIN.replace("T=TextPlus", """
            Input9=InstanceInput{SourceOp="T",Source="Font"},
            Input10=InstanceInput{SourceOp="B",Source="Style"},
            Input72=InstanceInput{SourceOp="T",Source="Style"},
            Sub=InstanceInput{SourceOp="B",Source="StyledText"},
            B=TextPlus{},T=TextPlus"""))
        data = self.catalog(src)["Pair"]["controls"]
        self.assertEqual(data["route"], "inspect_controls")
        self.assertEqual(data["caption_count"], 2)
        self.assertEqual(data["font_pairs"], [{"SourceOp":"T", "input":"Input9", "style_id":"Input72"}])

    def test_one_literal_in_archive_preserves_scripts_and_other_text(self):
        initial = self.pack.read_bytes()
        item = self.catalog(self.pack)["Label"]
        self.copy(self.pack, item, good=False)
        self.assertFalse(self.out.exists())
        self.copy(self.pack, item, "--keep-reviewed-scripts")
        self.assertEqual(self.out.read_text(), TITLE.replace("old_caption", r'新 \"标题\" \\', 1))
        self.assertEqual(initial, self.pack.read_bytes())
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["Copy.setting", "Local.drfx"])

    def test_standalone_setting_pin_old_text_and_bytes(self):
        src = self.root/"Plain.setting"
        raw = b"\xef\xbb\xbf" + PLAIN.replace("\n", "\r\n").encode()
        src.write_bytes(raw)
        item = self.catalog(src)["Plain"]
        self.copy(src, item, expected="other", good=False)
        src.write_bytes(raw+b" ")
        self.copy(src, item, good=False)
        src.write_bytes(raw)
        self.copy(src, item)
        self.assertEqual(self.out.read_bytes(), raw.replace(b"old_caption", r'新 \"标题\" \\'.encode()))
        self.out.write_text("KEEP")
        self.copy(src, item, good=False)
        self.assertEqual(self.out.read_text(), "KEEP")
        self.assertEqual(src.read_bytes(), raw)

    def test_ambiguous_or_driven_title_never_copied(self):
        src = self.root/"Plain.setting"
        for contents in [PLAIN.replace('Value="old_caption"', 'Value="old_caption",Expression="x"'),
                         PLAIN.replace("T=TextPlus", 'I=InstanceInput{SourceOp="T",Source="StyledText"}, T=TextPlus'),
                         PLAIN.replace("T=TextPlus", "MainInput1=InstanceInput{Default={1,2}}, T=TextPlus"),
                         PLAIN.replace('Value="old_caption"', 'SourceOp="Driver", Source="Text"')]:
            src.write_text(contents)
            self.copy(src, self.catalog(src)["Plain"], good=False)
            self.assertFalse(self.out.exists())
        src.write_text("invalid [[")
        self.assertEqual(self.catalog(src)["Plain"]["controls"]["status"], "unavailable")
