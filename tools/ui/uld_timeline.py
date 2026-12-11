"""Parse the raw .uld (uldh/atkh/tlhd/cohd/wdhd) for timelines, labels, node flags and every widget.

Why: the Lumina route (tools/engine_route/AssetBridge --uld, tools/ui/uld_export.py) returns only the
first widget, drops the timeline section and reports Visible=false for every node. This tool reads the raw
bytes (fetched with `AssetBridge <sqpack> ui/uld/<name>.uld <dir> --raw`, which writes native-lumina.mdl)
and writes data/ui/uld/<name>.timeline.json.

Layout, with provenance (see docs/ui-windows.md "Timelines"):
  * Public community knowledge used as the starting point (from memory, nothing downloaded): the
    uldh/atkh/ashd/tphd/cohd/tlhd/wdhd chunk names, the node base header with NodeSize, the keyframe group
    usage/type vocabulary (Position, Rotation, Scale, Alpha, NodeColor ...; Float1..UInt3, Color, Label) and
    the "label" jump behaviours.
  * Verified on these five files by size arithmetic (no leftover bytes anywhere, every group/frameset/
    timeline ends exactly where its size field says) and by comparison with the Lumina JSON: timeline list
    layout, frameset layout, keyframe header (frame u32, size u16, interpolation u8, u8, accel f32,
    decel f32), the type -> payload table, and the node base header offsets.
  * Not verified against the game runtime: the meaning of usage 5 (see USAGE5 below), the behaviour byte of
    a label keyframe, and the ULD flag byte (field1) bit meaning.

Run: python tools/ui/uld_timeline.py [name ...]    (default: the five quest windows that have a ULD)
Reads work/uld/<name>.uld (fetched on demand from the installed sqpack, read-only).
"""
import hashlib
import json
import struct
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
ENGINE = PROJECT / "work/engine_route"
SQPACK = Path("D:/Download/FINAL FANTASY XIV TC/game/sqpack")
RAW = PROJECT / "work/uld"
OUT = PROJECT / "data/ui/uld"
NAMES = ["talk", "selectstring", "journalaccept", "journalresult", "todolist"]

NODE_TYPES = {1: "Res", 2: "Image", 3: "Text", 4: "NineGrid", 5: "Counter", 8: "Collision"}
USAGE = {0: "position", 1: "rotation", 2: "scale", 3: "alpha", 4: "nodeColor", 5: "usage5", 6: "edgeColor"}
# group value types (payload bytes after the 16 byte keyframe header; padded to 4)
TYPE_NAMES = {0: "Float1", 1: "Float2", 2: "Float3", 3: "SByte1", 4: "SByte2", 5: "SByte3", 6: "Byte1", 7: "Byte2",
              8: "Byte3", 9: "Short1", 10: "Short2", 11: "Short3", 12: "UShort1", 13: "UShort2", 14: "UShort3",
              15: "Int1", 16: "Int2", 17: "Int3", 18: "UInt1", 19: "UInt2", 20: "UInt3", 21: "Bool", 24: "Color",
              25: "Label"}
JUMP = {0: "none", 1: "stop", 2: "jump"}  # label keyframe behaviour byte (0 none, 1 end/stop observed, 2 loop to label)


def u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def u16(b, o):
    return struct.unpack_from("<H", b, o)[0]


def i16(b, o):
    return struct.unpack_from("<h", b, o)[0]


def fetch(name):
    path = RAW / f"{name}.uld"
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        subprocess.run([ENGINE / "dotnet10/dotnet.exe", ENGINE / "cane-bridge/AssetBridge.dll", SQPACK,
                        f"ui/uld/{name}.uld", RAW, "--raw"], check=True)
        (RAW / "native-lumina.mdl").replace(path)
    return path.read_bytes()


def atkh_offsets(b, at):
    if b[at:at + 4] != b"atkh":
        raise ValueError("no atkh at %d" % at)
    return [u32(b, at + 8 + 4 * i) for i in range(7)]  # assets, parts, components, timelines, widgets, ?, count


def flags_view(f):
    """Raw flag byte plus both candidate readings. See docs/ui-windows.md for which one is used."""
    return {"raw": f, "hex": "0x%02x" % f}


def parse_node(b, o):
    n = {"id": u32(b, o), "parent": u32(b, o + 4), "next": u32(b, o + 8), "prev": u32(b, o + 12),
         "child": u32(b, o + 16), "type": u32(b, o + 20)}
    size = u16(b, o + 24)
    n.update(size=size, tab=u16(b, o + 26), x=i16(b, o + 44), y=i16(b, o + 46), w=u16(b, o + 48), h=u16(b, o + 50),
             rotation=struct.unpack_from("<f", b, o + 52)[0], scaleX=struct.unpack_from("<f", b, o + 56)[0],
             scaleY=struct.unpack_from("<f", b, o + 60)[0], originX=i16(b, o + 64), originY=i16(b, o + 66),
             priority=u16(b, o + 68), flags=b[o + 70], flags2=b[o + 71],
             multiply=[i16(b, o + 72), i16(b, o + 74), i16(b, o + 76)], add=[i16(b, o + 78), i16(b, o + 80), i16(b, o + 82)],
             alpha=b[o + 84], clipCount=b[o + 85], timelineId=u16(b, o + 86))
    t = n["type"]
    n["typeName"] = NODE_TYPES.get(t, "Component" if t >= 1000 else "Unknown")
    ex = b[o + 88:o + size]
    if t in (2, 4) and len(ex) >= 8:
        n["partList"] = u32(ex, 0)
        n["part"] = u32(ex, 4)
    if t == 2 and len(ex) >= 10:
        n["flipH"], n["flipV"] = bool(ex[8]), bool(ex[9])
    if t == 4 and len(ex) >= 18:  # offsets verified against 33 Lumina nine-grids
        n["grid"] = {"top": i16(ex, 10), "bottom": i16(ex, 12), "left": i16(ex, 14), "right": i16(ex, 16),
                     "partsType": ex[8], "renderType": ex[9]}
    if t == 3 and len(ex) >= 24:  # offsets verified against 90 Lumina text nodes
        n["textId"] = u32(ex, 0)
        n["text"] = {"textId": u32(ex, 0), "color": u32(ex, 4), "alignment": ex[8], "font": ex[10], "size": ex[11],
                     "edge": u32(ex, 12), "flags": ex[16], "charSpacing": ex[18], "lineSpacing": ex[19], "flags2": ex[20]}
    if t >= 1000 and len(ex) == 16:
        n["instanceTextId"] = u32(ex, 12)  # Button instances: Addon row of the label (460/461 in JournalAccept)
    flag = n["flags"]
    n["flagBits"] = {"low": flag & 0x0f, "anchorTop": bool(flag & 0x10), "anchorBottom": bool(flag & 0x20),
                     "anchorLeft": bool(flag & 0x40), "anchorRight": bool(flag & 0x80)}
    n["extraHex"] = ex.hex()
    return n, o + size


def parse_nodes(b, o, count):
    nodes = []
    for _ in range(count):
        n, o = parse_node(b, o)
        nodes.append(n)
    return nodes, o


def parse_timelines(b, at):
    if b[at:at + 4] != b"tlhd":
        raise ValueError("no tlhd")
    count = u32(b, at + 8)
    p = at + 16
    out = []
    for _ in range(count):
        tid, size, na, nb = u32(b, p), u32(b, p + 4), u16(b, p + 8), u16(b, p + 10)
        q, end = p + 12, p + size
        tl = {"id": tid, "frameSets": [], "labelSets": []}
        for k in range(na + nb):
            start, stop, fsz = u32(b, q), u32(b, q + 4), u32(b, q + 8)
            groups_n, spare = u16(b, q + 12), u16(b, q + 14)
            fs = {"start": start, "end": stop, "groups": []}
            if spare:
                fs["spare"] = spare
            g = q + 16
            for _ in range(groups_n):
                usage, typ, gsz, kc = (u16(b, g + 2 * j) for j in range(4))
                uname = USAGE.get(usage, "usage%d" % usage)
                if usage == 5:  # observed only as UShort1 on Image/NineGrid nodes (part id) and UInt1 on Text nodes
                    uname = "partId" if typ == 12 else "textRaw"
                grp = {"usage": usage, "usageName": uname, "type": typ,
                       "typeName": TYPE_NAMES.get(typ, "type%d" % typ), "keyframes": []}
                kk = g + 8
                for _ in range(kc):
                    ksz = u16(b, kk + 4)
                    kf = {"frame": u32(b, kk), "interp": b[kk + 6], "unk": b[kk + 7],
                          "accel": round(struct.unpack_from("<f", b, kk + 8)[0], 6),
                          "decel": round(struct.unpack_from("<f", b, kk + 12)[0], 6)}
                    pay = b[kk + 16:kk + ksz]
                    kf.update(decode(typ, usage, pay))
                    grp["keyframes"].append(kf)
                    kk += ksz
                if kk != g + gsz:
                    raise ValueError("group size mismatch in timeline %d" % tid)
                fs["groups"].append(grp)
                g += gsz
            if g != q + fsz:
                raise ValueError("frameset size mismatch in timeline %d" % tid)
            (tl["frameSets"] if k < na else tl["labelSets"]).append(fs)
            q += fsz
        if q != end:
            raise ValueError("timeline size mismatch %d" % tid)
        out.append(tl)
        p = end
    return out


def decode(typ, usage, pay):
    if typ in (0, 1, 2):
        return {"value": [round(v, 6) for v in struct.unpack_from("<%df" % (typ + 1), pay)]}
    if typ in (3, 4, 5):
        return {"value": list(struct.unpack_from("<%db" % (typ - 2), pay))}
    if typ in (6, 7, 8):
        return {"value": list(pay[:typ - 5])}
    if typ in (9, 10, 11):
        return {"value": list(struct.unpack_from("<%dh" % (typ - 8), pay))}
    if typ in (12, 13, 14):
        return {"value": list(struct.unpack_from("<%dH" % (typ - 11), pay))}
    if typ in (15, 16, 17):
        return {"value": list(struct.unpack_from("<%di" % (typ - 14), pay))}
    if typ in (18, 19, 20):
        return {"value": list(struct.unpack_from("<%dI" % (typ - 17), pay))}
    if typ == 21:
        return {"value": bool(pay[0])}
    if typ == 24:  # NodeColor: multiply RGB, add RGB (int16, 100 = 100 %)
        v = struct.unpack_from("<6h", pay)
        return {"multiply": list(v[:3]), "add": list(v[3:])}
    if typ == 25:
        label, behaviour, jump = u16(pay, 0), pay[2], pay[3]
        return {"label": label, "behaviour": behaviour, "behaviourName": JUMP.get(behaviour, "b%d" % behaviour),
                "jumpTo": jump}
    return {"hex": pay.hex()}


def label_segments(label_sets):
    """Label keyframes -> segments {label, start, end, behaviour, jumpTo}. A keyframe with label 0 and behaviour 2
    is the loop-back keyframe of the previous segment (it carries the end frame)."""
    kfs = sorted((kf for fs in label_sets for g in fs["groups"] for kf in g["keyframes"]), key=lambda k: k["frame"])
    segs = []
    for kf in kfs:
        if kf["label"]:
            segs.append({"label": kf["label"], "start": kf["frame"], "end": None, "behaviour": kf["behaviourName"],
                         "jumpTo": kf["jumpTo"]})
        elif segs:
            segs[-1].update(end=kf["frame"], endBehaviour=kf["behaviourName"], endJumpTo=kf["jumpTo"])
    for i, s in enumerate(segs):
        if s["end"] is None:
            s["end"] = (segs[i + 1]["start"] - 1) if i + 1 < len(segs) else None
    return segs


def parse_assets(b, at):
    if b[at:at + 4] != b"ashd":
        return []
    out, q = [], at + 16
    for _ in range(u32(b, at + 8)):
        out.append({"id": u32(b, q), "path": b[q + 4:q + 52].split(bytes([0]))[0].decode("latin1")})
        q += 56
    return out


def parse_parts(b, at):
    if b[at:at + 4] != b"tphd":
        return []
    out, p = [], at + 16
    for _ in range(u32(b, at + 8)):
        pid, cnt, size = u32(b, p), u32(b, p + 4), u32(b, p + 8)
        parts = []
        for k in range(cnt):
            tex, u, v, w, h = struct.unpack_from("<IHHHH", b, p + 12 + 12 * k)
            parts.append({"index": k, "texture": tex, "u": u, "v": v, "w": w, "h": h})
        out.append({"id": pid, "parts": parts})
        p += size
    return out


def parse(name):
    b = fetch(name)
    out = {"name": name, "uld": f"ui/uld/{name}.uld", "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}
    if b[:8] != b"uldh0100":
        raise ValueError("not uldh0100")
    a1, a2 = u32(b, 8), u32(b, 12)
    offs = atkh_offsets(b, a1)
    out["header"] = {"atkhOffsets": [hex(o) for o in offs], "widgetAtkh": a2}
    out["assets"] = parse_assets(b, a1 + offs[0])
    out["partLists"] = parse_parts(b, a1 + offs[1])
    # components
    comps = []
    co = a1 + offs[2]
    if b[co:co + 4] == b"cohd":
        p = co + 16
        for _ in range(u32(b, co + 8)):
            nn, size, dofs = u32(b, p + 8), u16(b, p + 12), u16(b, p + 14)
            comp = {"id": u32(b, p), "ignoreInput": b[p + 4], "dragArrow": b[p + 5], "dropFocus": b[p + 6], "type": b[p + 7],
                    "dataHex": b[p + 16:p + dofs].hex()}
            comp["nodes"], end = parse_nodes(b, p + dofs, nn)
            if end != p + size:
                raise ValueError("component %d size mismatch" % comp["id"])
            comps.append(comp)
            p += size
    out["components"] = comps
    # widgets (every wdhd entry)
    widgets = []
    woffs = atkh_offsets(b, a2)
    wl = a2 + woffs[4]
    if woffs[4] and b[wl:wl + 4] == b"wdhd":
        p = wl + 16
        for _ in range(u32(b, wl + 8)):
            nn, size = u16(b, p + 12), u16(b, p + 14)
            w = {"id": u32(b, p), "alignmentType": u32(b, p + 4), "x": i16(b, p + 8), "y": i16(b, p + 10), "nodeCount": nn}
            w["nodes"], end = parse_nodes(b, p + 16, nn)
            widgets.append(w)
            p = end if end > p else p + size
    out["widgets"] = widgets
    # timelines
    tls = []
    if offs[3]:
        tls = parse_timelines(b, a1 + offs[3])
    for tl in tls:
        tl["labels"] = label_segments(tl["labelSets"])
    out["timelines"] = tls
    out["timelineOwners"] = {}
    for kind, groups in (("widget", [(w["id"], w["nodes"]) for w in widgets]), ("component", [(c["id"], c["nodes"]) for c in comps])):
        for owner, nodes in groups:
            for n in nodes:
                if n["timelineId"]:
                    out["timelineOwners"].setdefault(str(n["timelineId"]), []).append({"in": kind, "id": owner, "node": n["id"], "nodeType": n["typeName"]})
    return out


def descendants(nodes, root_id):
    kids = {}
    for n in nodes:
        kids.setdefault(n["parent"], []).append(n["id"])
    out, stack = [], list(kids.get(root_id, []))
    while stack:
        k = stack.pop()
        out.append(k)
        stack.extend(kids.get(k, []))
    return sorted(out)


def value_at(tl, frame):
    """Frame-set values of a node timeline at `frame`: None when the node's timeline does not cover it."""
    for fs in tl["frameSets"]:
        if fs["start"] <= frame <= fs["end"]:
            vals = {}
            for g in fs["groups"]:
                cur = None
                for kf in g["keyframes"]:
                    if kf["frame"] <= frame:
                        cur = kf
                if cur is not None:
                    vals[g["usageName"]] = cur.get("value", {k: cur[k] for k in ("multiply", "add") if k in cur})
            return vals
    return None


def analyze(scope_nodes, timelines):
    """Per label holder: which descendants are shown in each label, with the property values at the label's frame.

    Rule (inferred, consistent over 5 files, not runtime-verified): a node whose timeline has frame sets is shown
    only while the current frame is inside one of them; a node without frame sets is always shown. The flag byte
    carries no visibility information (bit 0x01/0x02 are set on every node)."""
    by_tl = {t["id"]: t for t in timelines}
    states = []
    for n in scope_nodes:
        tl = by_tl.get(n["timelineId"])
        if not tl or not tl["labels"]:
            continue
        sub = descendants(scope_nodes, n["id"])
        nodes = {m["id"]: m for m in scope_nodes}
        for lab in tl["labels"]:
            f = lab["start"]
            shown, hidden, props = [], [], {}
            for k in sub:
                t2 = by_tl.get(nodes[k]["timelineId"])
                if t2 and t2["frameSets"]:
                    v = value_at(t2, f)
                    if v is None:
                        hidden.append(k)
                        continue
                    if v:
                        props[str(k)] = v
                shown.append(k)
            states.append({"holder": n["id"], "timeline": tl["id"], "label": lab["label"], "frame": f, "end": lab["end"],
                           "behaviour": lab["behaviour"], "jumpTo": lab["jumpTo"], "shown": shown, "hidden": hidden,
                           "props": props})
    return states


def finish(data):
    tls = data["timelines"]
    for w in data["widgets"]:
        w["states"] = analyze(w["nodes"], tls)
    for c in data["components"]:
        c["states"] = analyze(c["nodes"], tls)
    return data


def lumina_differences(name, data):
    """Compare with the Lumina layout JSON (data/ui/uld/<name>.json) node by node; list what differs."""
    path = OUT / f"{name}.json"
    if not path.exists():
        return None
    lum = json.loads(path.read_text("utf-8"))
    if not str(lum.get("status")).startswith("parsed"):
        return None
    lw = {("w", n["id"]): n for n in lum["widget"]["nodes"]}
    for c in lum["components"]:
        for n in c["nodes"]:
            lw[(c["id"], n["id"])] = n
    mine = [(("w", n["id"]), n) for w in data["widgets"][:1] for n in w["nodes"]] + \
           [((c["id"], n["id"]), n) for c in data["components"] for n in c["nodes"]]
    diff = {"compared": 0, "geometry": 0, "flagByte": 0, "anchorsLumina": {}, "anchorsHere": {}, "notes": []}
    for key, n in mine:
        l = lw.get(key)
        if not l:
            continue
        diff["compared"] += 1
        if (l["x"], l["y"], l["w"], l["h"], l["timelineId"]) != (n["x"], n["y"], n["w"], n["h"], n["timelineId"]):
            diff["geometry"] += 1
        if l["flagsRaw"] != n["flags"]:
            diff["flagByte"] += 1
        la = "".join(k[0].upper() for k, v in l["anchor"].items() if v) or "-"
        ha = "".join(k[6].upper() for k, v in n["flagBits"].items() if k.startswith("anchor") and v) or "-"
        diff["anchorsLumina"][la] = diff["anchorsLumina"].get(la, 0) + 1
        diff["anchorsHere"][ha] = diff["anchorsHere"].get(ha, 0) + 1
    diff["widgetCountLumina"] = 1
    diff["widgetCountHere"] = len(data["widgets"])
    return diff


def merge_into_layout(name, data):
    """Add `flagBits`, `anchorFromFlags` and `visibleDefault` to every node of data/ui/uld/<name>.json without
    touching Lumina's own `anchor` / `flagsRaw` fields."""
    path = OUT / f"{name}.json"
    if not path.exists():
        return
    lum = json.loads(path.read_text("utf-8"))
    if not str(lum.get("status")).startswith("parsed"):
        return
    def first_states(scope):
        hid, props, seen = set(), {}, set()
        for st in scope.get("states", []):
            if st["holder"] in seen:
                continue
            seen.add(st["holder"])
            hid.update(st["hidden"])
            props.update({int(k): v for k, v in st["props"].items()})
        return hid, props
    mine = {}
    for w in data["widgets"][:1]:
        hid, props = first_states(w)
        for n in w["nodes"]:
            mine[("w", n["id"])] = (n, n["id"] not in hid, props.get(n["id"]))
    for c in data["components"]:
        hid, props = first_states(c)
        for n in c["nodes"]:
            mine[(c["id"], n["id"])] = (n, n["id"] not in hid, props.get(n["id"]))
    def patch(key, node):
        got = mine.get(key)
        if not got:
            return
        n, vis, props = got
        if props:
            node["defaultProps"] = props
        node["flagBits"] = n["flagBits"]
        node["anchorFromFlags"] = {k[6:].lower(): v for k, v in n["flagBits"].items() if k.startswith("anchor")}
        node["visibleDefault"] = vis
    for n in lum["widget"]["nodes"]:
        patch(("w", n["id"]), n)
    for c in lum["components"]:
        for n in c["nodes"]:
            patch((c["id"], n["id"]), n)
    lum["timelineJson"] = f"data/ui/uld/{name}.timeline.json"
    lum["limits"] = [x for x in lum.get("limits", []) if "Lumina exposes only" not in x and "Visible" not in x] + [
        "Lumina exposes only the first widget and no timelines; see timelineJson (tools/ui/uld_timeline.py) for the raw parse.",
        "anchor = Lumina's reading of the low flag nibble; anchorFromFlags = high nibble (top 0x10, bottom 0x20, left 0x40, right 0x80), "
        "see docs/ui-windows.md. visibleDefault = shown in the first label of the nearest label holder (timeline frame sets), not a flag."]
    path.write_text(json.dumps(lum, indent=1, ensure_ascii=False), "utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or NAMES:
        data = finish(parse(name))
        data["luminaDifferences"] = lumina_differences(name, data)
        (OUT / f"{name}.timeline.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), "utf-8")
        merge_into_layout(name, data)
        print(name, "widgets", len(data["widgets"]), "components", len(data["components"]), "timelines", len(data["timelines"]),
              data["luminaDifferences"] and {k: v for k, v in data["luminaDifferences"].items() if k in ("compared", "geometry", "flagByte")})


if __name__ == "__main__":
    main()
