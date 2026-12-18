"""Conservative hints for simple Fusion declarations. Never evaluate a setting."""
import re

# Preserve offsets, but hide quoted code, labels, comments and Lua long strings.
OPEN = re.compile(r"""--(?=\[=*\[)|--[^\n]*|\[(=*)\[|["']""")
PUBLISHED = re.compile(r'(?<![\w.])(\w{1,96})\s*=\s*Instance(Input|Output)\s*\{([^{}]{0,2048})\}')
NODE = re.compile(r'(?<![\w.])(\w{1,96})\s*=\s*(TextPlus|StyledTextFollower)\s*\{')
TARGET = {"TextPlus": "StyledText", "StyledTextFollower": "Text"}


def mask(source):
    result, pos = [], 0
    while (m := OPEN.search(source, pos)) is not None:
        result.append(source[pos:m.start()])
        pos = m.end()
        if m[1] is not None:
            close = "]" + m[1] + "]"
            end = source.find(close, pos)
            if end < 0:
                raise ValueError("unclosed long string")
            pos = end + len(close)
        elif m[0] in ('"', "'"):
            while pos < len(source) and source[pos] != m[0]:
                pos += 2 if source[pos] == "\\" else 1
            if pos >= len(source):
                raise ValueError("unclosed quote")
            pos += 1
        result.append(" " * (pos - m.start()))
    result.append(source[pos:])
    return "".join(result)


def published(source, code):
    pins = []
    for m in PUBLISHED.finditer(code):
        if m[2] != "Input":
            continue
        pin = {"candidate_id": m[1]}
        # Match keys in masked code. Only retrieve simple identifiers, never Value.
        for key in ("SourceOp", "Source"):
            found = list(re.finditer(r'\b' + key + r'\s*=', m[3]))
            if len(found) == 1:
                start = m.start(3) + found[0].end()
                value = re.match(r'\s*"([\w .-]{1,96})"\s*(?:,|$)', source[start:m.end(3)])
                if value:
                    pin[key] = value[1]
        pins.append(pin)
    nodes = {}
    for m in NODE.finditer(code):
        nodes.setdefault(m[1], []).append(m[2])
    captions = []
    for pin in pins:
        types = nodes.get(pin.get("SourceOp"), [])
        if len(types) == 1 and pin.get("Source") == TARGET[types[0]]:
            captions.append(dict(pin, node_type=types[0]))
    pairs = {}
    for pin in pins:
        op, field = pin.get("SourceOp"), pin.get("Source")
        if nodes.get(op) == ["TextPlus"] and field in ("Font", "Style"):
            pairs.setdefault(op, {"Font": [], "Style": []})[field].append(pin["candidate_id"])
    fonts = [{"SourceOp": op, "input": pair["Font"][0], "style_id": pair["Style"][0]}
             for op, pair in pairs.items() if len(pair["Font"]) == len(pair["Style"]) == 1]
    # Count image ports even when their bodies contain nested tables.
    inputs = re.findall(r'\b(MainInput\d+)\s*=\s*InstanceInput\s*\{', code)
    out = re.findall(r'\b(MainOutput\d+)\s*=\s*InstanceOutput\s*\{', code)
    if len(inputs) >= 2:
        route = "check_transition"
    elif inputs:
        route = "check_effect"
    elif len(captions) == 1 and len(out) == 1:
        route = "probe_caption"
    elif captions:
        route = "inspect_controls"
    else:
        route = "no_published_caption_found"
    return {"font_pairs": fonts[:8], "pins": pins[:32], "limit_reached": len(pins) > 32,
            "main_inputs": inputs[:8], "main_outputs": out[:8],
            "captions": captions[:8], "caption_count": len(captions), "route": route,
            "script_markers": bool(re.search(
                r'\b(?:BTNCS_Execute|[A-Za-z]*RenderScript|OnChanged|OnClicked)\s*=', code))}


def literal_span(source, caption):
    """Find a single static Text/StyledText literal. Reject links, styles and expressions."""
    code = mask(source)
    candidates = [m for m in NODE.finditer(code) if m[1] == caption["SourceOp"]]
    if len(candidates) != 1:
        raise ValueError("ambiguous source node")
    start = candidates[0].end()
    depth = 1
    for token in re.finditer(r'[{}]', code[start:]):
        depth += 1 if token[0] == "{" else -1
        if not depth:
            end = start + token.start()
            break
    else:
        raise ValueError("unbalanced node")
    fields = list(re.finditer(r'\b' + caption["Source"] + r'\s*=\s*Input\s*\{', code[start:end]))
    if len(fields) != 1:
        raise ValueError("ambiguous caption input")
    # Accept just Value="..." or Value=StyledText{ [Array={},] Value="..." }.
    head = start + fields[0].end()
    m = re.compile(r'\s*Value\s*=\s*(?:(StyledText)\s*\{\s*(?:Array\s*=\s*\{\s*\}\s*,\s*)?Value\s*=\s*)?'
                   r'"([^"\\\r\n]*)"\s*,?\s*(?(1)\}\s*,?\s*)\}').match(source, head, end)
    if not m:
        raise ValueError("use the live inspector for linked, styled or nonliteral text")
    return m.span(2)
