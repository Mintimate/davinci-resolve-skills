"""Prefix a contiguous FCPXML spine. Never import into Resolve or edit the source."""
from fractions import Fraction
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit
from urllib.request import url2pathname
from xml.etree import ElementTree as ET


def check(ok, why):
    if not ok:
        raise ValueError(why)


def seconds(text):
    check(text.endswith("s"), "expected FCPXML seconds")
    return Fraction(text[:-1])


def time(value):
    return str(value)+"s"


def inspect_intro(path, fmt, rate, frames):
    path = path.resolve(strict=True)
    check(path.is_file(), "expected a local intro movie")
    cmd = ["ffprobe", "-v", "error", "-protocol_whitelist", "file", "-show_entries",
           "stream=codec_type,width,height,avg_frame_rate,nb_frames,start_time,duration,channels,"
           "sample_rate:stream_tags=timecode:format_tags=timecode", "-of", "json", str(path)]
    try:
        meta = json.loads(subprocess.check_output(cmd))
    except subprocess.CalledProcessError as exc:
        raise ValueError("cannot probe intro") from exc
    video = [s for s in meta["streams"] if s["codec_type"] == "video"]
    audio = [s for s in meta["streams"] if s["codec_type"] == "audio"]
    check(len(video) == 1 and len(audio) <= 1, "expected one video and at most one audio stream")
    v = video[0]
    check(Fraction(v["avg_frame_rate"]) == rate and int(v["nb_frames"]) == frames,
          "intro frame rate or length mismatch")
    check(all(int(fmt[k]) == v[k] for k in ("width", "height")), "intro dimensions mismatch")
    for stream in meta["streams"] + [meta.get("format", {})]:
        tc = stream.get("tags", {}).get("timecode", "00:00:00:00")
        check(tc in ("00:00:00:00", "00:00:00;00"), "intro requires zero timecode")
    for s in video + audio:
        check(Fraction(s["start_time"]) == 0 and abs(Fraction(s["duration"])*rate-frames) <= 1,
              "intro has an offset or different stream lengths")
    # Average fps alone does not prove constant presentation intervals.
    ticks = subprocess.check_output(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
        "-select_streams", "v:0", "-show_entries", "packet=pts_time", "-of", "json", str(path)])
    pts = sorted(Fraction(row["pts_time"]) for row in json.loads(ticks)["packets"])
    check(len(pts) == frames and all(abs(p*rate-i) < Fraction(1, 20) for i,p in enumerate(pts)),
          "intro requires regular frame timestamps")
    fields = dict(name=path.name, src=path.as_uri(), start="0s", duration=time(frames/rate),
                  hasVideo="1", format=fmt["id"])
    if audio:
        fields.update(hasAudio="1", audioSources="1", audioChannels=str(audio[0]["channels"]),
                      audioRate=audio[0]["sample_rate"])
    return fields


def prepend(path, movie, name, rate, total, intro, points):
    data = path.read_text(encoding="utf-8-sig")
    check(not re.search(r"<!ENTITY|<!DOCTYPE(?!\s+fcpxml\s*>)", data, re.I),
          "unsupported XML declaration")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        raise ValueError("invalid FCPXML") from exc
    projects = root.findall(".//project")
    check(root.tag == "fcpxml" and root.get("version") in ("1.8", "1.10") and
          len(projects) == 1 and len(root.findall(".//sequence")) == 1,
          "expected one FCPXML 1.8 or 1.10 project and one sequence")
    project = projects[0]
    seq, res = project.find("sequence"), root.find("resources")
    check(name != project.get("name"), "use a new timeline name")
    check(seq is not None and res is not None and seq.find("spine") is not None,
          "missing sequence, resources or spine")
    fmt = next((f.attrib for f in res.findall("format") if f.get("id") == seq.get("format")), None)
    check(fmt and seconds(fmt["frameDuration"])*rate == 1 and seconds(seq.attrib["duration"])*rate == total,
          "sequence time base or length mismatch")
    check(not root.findall(".//timeMap") and not root.findall(".//transition"),
          "use the editor for retiming or transitions")
    assets = {m.get("id") for m in res.findall("asset")}
    check(all(clip.get("ref") in assets for clip in root.iter("asset-clip")),
          "missing asset reference")
    for media in res.findall("asset"):
        locations = [media.get("src")] + [m.get("src") for m in media.findall("media-rep")]
        check(any(locations), "expected file-backed assets")
        for src in filter(None, locations):
            url = urlsplit(src)
            check(url.scheme == "file" and url.netloc in ("", "localhost") and
                  Path(url2pathname(url.path)).is_absolute() and Path(url2pathname(url.path)).is_file(),
                  "relink missing or relative media before prefixing")
    spine = seq.find("spine")
    start = seconds(seq.get("tcStart", "0s"))
    cursor, delta = start, intro/rate
    # Only the direct spine offsets live in sequence time. Connected titles,
    # audio, markers and effects stay at their original parent-relative offsets.
    for child in spine:
        check(child.tag in ("asset-clip", "gap") and child.get("lane", "0") == "0",
              "unsupported primary storyline")
        duration = seconds(child.attrib["duration"])
        check(seconds(child.attrib["offset"]) == cursor and duration > 0 and
              (duration*rate).denominator == 1, "non-contiguous or fractional primary edit")
        child.set("offset", time(cursor+delta))
        cursor += duration
    check(cursor-start == total/rate, "spine length mismatch")
    fields = inspect_intro(movie, fmt, rate, intro)
    ref = "prefix"
    used = {node.get("id") for node in res}
    while ref in used:
        ref += "_"
    if root.get("version") == "1.10":
        src = fields.pop("src")
        asset = ET.SubElement(res, "asset", id=ref, **fields)
        ET.SubElement(asset, "media-rep", kind="original-media", src=src)
    else:
        ET.SubElement(res, "asset", id=ref, **fields)
    clip = ET.Element("asset-clip", name=fields["name"], ref=ref, start="0s",
                      offset=time(start), duration=time(delta))
    if points and points[0][0] == 0:
        ET.SubElement(clip, "marker", start="0s", duration=time(1/rate), value=points[0][1])
    spine.insert(0, clip)
    seq.set("duration", time(cursor-start+delta))
    # A new edit must not claim the original project's identity.
    project.attrib.pop("uid", None)
    project.attrib.pop("modDate", None)
    project.set("name", name)
    ET.indent(root)
    return '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n'+ET.tostring(root, encoding="unicode")+"\n"
