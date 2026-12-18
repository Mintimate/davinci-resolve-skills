"""Plan or audit one visible edit or caption using final timeline-relative [start,end) frames."""
from fractions import Fraction
import json
import sys


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique(pairs):
    check(len(pairs) == len(dict(pairs)), "duplicate field")
    return dict(pairs)


def audit(q):
    check(isinstance(q, dict), "expected JSON object")
    total = q.get("timeline_frames")
    check(type(total) is int and total > 0, "invalid timeline_frames")
    rate = Fraction(str(q.get("fps")))
    check(rate > 0, "invalid fps")
    issues = []
    frames = set()

    def span(pair):
        check(isinstance(pair, list) and len(pair) == 2 and all(type(i) is int for i in pair)
              and 0 <= pair[0] < pair[1] <= total, "check relative [start,end) frames")
        lo, hi = pair
        frames.update([lo-1, lo, hi-1, hi])
        return lo, hi

    common = {"timeline_frames", "fps"}
    if "speech" in q:
        check(set(q) == common | {"speech", "caption"}, "supply speech and caption")
        a, b = span(q["speech"])
        s, e = span(q["caption"])
        overlap = max(0, min(e, b) - max(s, a))
        if not overlap:
            issues.append("NO_SPEECH_OVERLAP")
        result = {"offset_frames": s-a, "offset_seconds": float((s-a)/rate),
                  "overlap_frames": overlap}
        frames.update([(a+b-1)//2, (s+e-1)//2])
    else:
        check(set(q) <= common | {"method", "card", "edge", "cut", "seconds", "observed", "inputs"},
              "unexpected transition field")
        method = q.get("method")
        check(method in ("overlay", "native_ab", "fusion_ab", "native_edge"), "check method")
        seconds = Fraction(str(q.get("seconds")))
        length = int(seconds * rate + Fraction(1, 2))
        check(length >= 2, "transition too short")
        if "card" in q:
            check("cut" not in q and q.get("edge") in ("in", "out"), "choose card edge in or out")
            a, b = span(q["card"])
            cut = a if q["edge"] == "in" else b
        else:
            check("edge" not in q and method != "native_edge", "edge requires card")
            cut = q.get("cut")
        check(type(cut) is int and 0 < cut < total, "need a visible cut inside the timeline")
        # One-sided Edit transitions live within the card. Overlays and A/B use a centered plan.
        start = cut - length // 2
        if method == "native_edge":
            start = cut if q["edge"] == "in" else cut - length
        end = start + length
        span([start, end])
        if "card" in q and (start < a if q["edge"] == "out" else end > b):
            issues.append("CROSSES_OTHER_CARD_EDGE")
        frames.update([cut-1, cut, start+length//4, start+length//2, start+length*3//4])
        inputs = q.get("inputs")
        if inputs is not None:
            check(method in ("native_ab", "fusion_ab") and isinstance(inputs, list)
                  and len(inputs) == 2 and all(isinstance(x, str) and x.strip() for x in inputs),
                  "inputs are two observed output identifiers for A/B only")
            if inputs[0].strip() == inputs[1].strip():
                issues.append("SAME_AB_SOURCE")
        elif method == "fusion_ab":
            issues.append("CHECK_AB_INPUTS")
        if "observed" in q:
            ranges = q["observed"]
            check(isinstance(ranges, list) and 1 <= len(ranges) <= 2,
                  "give one or two observed effect ranges for this cut")
            actual = [span(pair) for pair in ranges]
            if any(pair != (start, end) for pair in actual):
                issues.append("WRONG_RANGE")
            if method != "native_edge" and any(not s < cut < e for s, e in actual):
                issues.append("MISSES_CUT")
            if len(actual) > 1 and max(s for s, e in actual) < min(e for s, e in actual):
                issues.append("STACKED_EFFECTS")
        result = {"method": method, "cut": cut, "frames": length, "range": [start, end]}
    result["issues"] = issues
    result["status"] = "REVIEW" if issues else (
        "CHECK_PICTURES" if "observed" in q or "speech" in q else "PLAN")
    result["timeline_frames"] = {"positions": [{"frame": i} for i in sorted(frames) if 0 <= i < total],
                                 "layout": "grid", "width": 400}
    return result


if __name__ == "__main__":
    try:
        print(json.dumps(audit(json.load(sys.stdin, object_pairs_hook=unique)), allow_nan=False))
    except (ValueError, TypeError, ZeroDivisionError, OverflowError) as exc:
        sys.exit(f"Cannot prepare cue: {exc}")
