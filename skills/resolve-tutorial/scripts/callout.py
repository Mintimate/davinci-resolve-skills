#!/usr/bin/env python3
"""Map a source control through a crop and aspect-fit viewport. Optionally render its outline."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys


def rect(value):
    try:
        x, y, w, h = map(int, value.split(","))
        if min(x,y) < 0 or min(w,h) <= 0:
            raise ValueError
        return x,y,w,h
    except ValueError:
        raise argparse.ArgumentTypeError("Expected x,y,width,height") from None


def size(value):
    try:
        w,h = map(int, value.lower().split("x"))
        if min(w,h) <= 0:
            raise ValueError
        return w,h
    except ValueError:
        raise argparse.ArgumentTypeError("Expected widthxheight") from None


def inside(inner, outer):
    x,y,w,h = inner
    a,b,c,d = outer
    return a <= x and b <= y and x+w <= a+c and y+h <= b+d


def layout(source, canvas, box, crop=None, viewport=None, pad=0, bottom=0):
    crop = crop or (0,0,*source)
    viewport = viewport or (0,0,*canvas)
    if not inside(crop,(0,0,*source)) or not inside(box,crop):
        raise ValueError("Control or crop is outside the visible source")
    if not inside(viewport,(0,0,*canvas)) or not 0 <= bottom < canvas[1] or pad < 0:
        raise ValueError("Invalid viewport or reserved area")
    cx,cy,cw,ch = crop
    vx,vy,vw,vh = viewport
    x,y,w,h = box
    scale = min(Fraction(vw,cw), Fraction(vh,ch))
    left = vx + (vw-cw*scale)/2 + (x-cx)*scale
    top = vy + (vh-ch*scale)/2 + (y-cy)*scale
    x0,y0 = round(left)-pad, round(top)-pad
    x1,y1 = round(left+w*scale)+pad, round(top+h*scale)+pad
    if x1 <= x0 or y1 <= y0:
        raise ValueError("Control is smaller than a pixel")
    result = [x0,y0,x1-x0,y1-y0]
    return {"box":result,"scale":float(scale),"off_canvas":not inside(result,(0,0,*canvas)),
            "overlaps_reserve":bottom > 0 and y1 > canvas[1]-bottom}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=size, required=True)
    p.add_argument("--canvas", type=size, required=True)
    p.add_argument("--box", type=rect, required=True)
    p.add_argument("--crop", type=rect)
    p.add_argument("--viewport", type=rect)
    p.add_argument("--pad", type=int, default=0)
    p.add_argument("--bottom", type=int, default=0)
    p.add_argument("--png", type=Path)
    p.add_argument("--stroke", type=int, default=4)
    args = p.parse_args()
    info = layout(args.source,args.canvas,args.box,args.crop,args.viewport,args.pad,args.bottom)
    info["ok"] = not (info["off_canvas"] or info["overlaps_reserve"])
    if args.png and info["ok"]:
        from PIL import Image, ImageDraw
        x,y,w,h = info["box"]
        if not 0 < 2*args.stroke < min(w,h):
            raise ValueError("Outline is too thick for the target")
        image = Image.new("RGBA",args.canvas)
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((x,y,x+w-1,y+h-1),radius=min(16,w//4,h//4),
                               outline=(255,190,48,255),width=args.stroke)
        with args.png.open("xb") as handle:
            image.save(handle,"PNG")
    print(json.dumps(info))
    return 0 if info["ok"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
