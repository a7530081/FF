"""CUTB cutscene timeline parser (WP02 round 4). Standard library only; run with `py -B`.

Reads the cutscene subtitle export (data/story/cutscenes/<id>.json, written by build_cutscenes.py) for the list of
cutscenes and their raw CUTB path, a local copy of each CUTB (work/cutb/<id>.cutb; copied once from the read-only
nj4h96 pack when missing), ENpcResident / BGM sheets and the quest / cut_scene text sheets.

Writes data/story/cutscenes/<id>.timeline.json (local, git-ignored) and patches the matching <id>.json lines with the
play order, play time and the owner-actor speaker (idempotent post-pass: run AFTER build_cutscenes.py). Evidence and
coverage: evidence/story/cutb-timeline.json. Record meanings and confidence labels: docs/quest-scenes.md "CUTB timeline".

Format summary (all little-endian):
  file    'CUTB', u32 file size, u32 directory count, then 16-byte entries {tag, u32 16, u32 offset, u32 size};
          absolute section start = (12 + 16*i + 8) + offset, i.e. relative to the entry's own offset field.
  CTTL    a TMB timeline: TMLB {u32 size, u32 count}, then `count` entries {tag, u32 size, ...}: TMDH (duration in
          frames at +12), TMAL, TMAC (actor: +16 actor id, +20/+24 track id list), TMTR (track: +12/+16 entry id list),
          C### payload records (+8 id, +10 local frame, +12 duration), TMFC curve blocks. Id lists and string
          offsets are relative to entry start + 8 (same rule as the action TMB parser in native_vfx.py).
  CTAL    actor table: {u32 16, u32 0, u32 16, u32 n}, n offsets (relative to the list start), records
          {u32 type, u32 actor id 0xff0000nn, u32 name offset, pos3, rot3, scale3, u32 a, u32 kind, u32 flags,
          u32 layout instance, u32 ENpc id, ...}.
  CTCB    play graph: n 24-byte nodes {u32 name offset, u32 kind, u32 timeline ordinal, u16 0xffff, u16 in-degree,
          u32 payload offset, u32 edge count}; payload = edges {condOff, condCount, succOff, succCount} (offsets
          relative to the edge), conditions = 12-byte tokens, successors = node indices. kind 0 start, 1 end,
          2 timeline, 3 join. The directory 'size' of CTCB is the node count, the section runs to end of file.
"""
from __future__ import annotations
import argparse, bisect, collections, hashlib, json, math, re, shutil, sqlite3, struct, sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
PACK = Path("D:/Download/nj4h96")
EXPORT = PROJECT / "data/story/cutscenes"
CACHE = PROJECT / "work/cutb"
EVID = PROJECT / "evidence/story/cutb-timeline.json"
FPS = 30
FPS_BASIS = ("C010 animation records: duration == frame-range end - start, and the Havok clip duration stored in the "
             "referenced .pap equals end/30 s (sample join in evidence/story/cutb-timeline.json 'frameRate'); the "
             "project's action TMB and AVFX clocks are also 30 per second (docs/skill-vfx-reference.md).")

# ---------------------------------------------------------------- record table (meaning, confidence)
VERIFIED, CONSISTENT, GUESS = "verified (data join)", "consistent across files", "guess"
RECORDS = {
    "C048": ("text line (subtitle/balloon): text key; speaker = the actor that owns the track", VERIFIED),
    "C098": ("choice / question prompt: question key and the option (A) keys", CONSISTENT),
    "C045": ("text line without a track owner (older format, prologue narration): key and duration", CONSISTENT),
    "C064": ("end of the preceding text line on the same track (balloon close / advance)", GUESS),
    "C065": ("end of text display, variant of C064 (last line of a block?)", GUESS),
    "C002": ("lip-sync: plays a chara/action/speak/* mouth timeline on the owner actor", CONSISTENT),
    "C010": ("body animation clip on the owner actor (clip name, frame range)", VERIFIED),
    "C040": ("base / idle (loop) animation set on the owner actor", CONSISTENT),
    "C090": ("facial expression clip (cfxf_*) on the owner actor", CONSISTENT),
    "C039": ("look-at / turn toward another actor (target actor id, two angles, blend frames)", GUESS),
    "C018": ("placement transform of the owner actor (position, rotation radians, scale)", CONSISTENT),
    "C019": ("visibility / presence toggle of the owner actor (flag bytes)", GUESS),
    "C049": ("effect (.avfx) on the owner actor, optional bind actor", CONSISTENT),
    "C063": ("sound effect: .scd path and sound index", VERIFIED),
    "C070": ("BGM change: BGM sheet row, fade value", VERIFIED),
    "C004": ("camera cut: camera name, curve block id, near/far, bind actor", CONSISTENT),
    "C016": ("screen fade on the camera track (duration, mode flags)", GUESS),
    "C071": ("camera / post-effect parameter (u16 id, u16 value, float)", GUESS),
    "C013": ("curve-driven property on the owner actor (TMFC id)", GUESS),
    "C026": ("curve-driven camera property (TMFC id)", GUESS),
    "C114": ("sampled key list on the scene root actors (index, offset, count, float)", GUESS),
}


def cstr(b, q, lim):
    if not 0 <= q < lim:
        return None
    e = b.find(b"\0", q, lim)
    if e < 0:
        return None
    s = b[q:e]
    try:
        s = s.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return s if s and s.isprintable() else None


def f3(b, p):
    return [round(x, 5) for x in struct.unpack_from("<3f", b, p)]


def aid(x):
    return None if x in (0, 0xFFFFFFFF, -1) else "0x%08x" % (x & 0xFFFFFFFF)


# ---------------------------------------------------------------- container
def directory(b):
    if b[:4] != b"CUTB":
        raise ValueError("not CUTB")
    n = struct.unpack_from("<I", b, 8)[0]
    out = []
    for i in range(n):
        t, h, o, s = struct.unpack_from("<4sIII", b, 12 + 16 * i)
        out.append({"index": i, "tag": t.decode("ascii"), "offset": 20 + 16 * i + o, "size": s})
    return out


def parse_ctal(b, a, end):
    h = struct.unpack_from("<4I", b, a)
    L, n = a + h[2], h[3]
    offs = struct.unpack_from("<%dI" % n, b, L)
    actors = []
    for k, o in enumerate(offs):
        p = L + o
        ty, ident, so = struct.unpack_from("<3I", b, p)
        nxt = L + offs[k + 1] if k + 1 < n else None
        rec = {"id": aid(ident), "index": k, "type": ty, "name": cstr(b, p + so, end) or None,
               "position": f3(b, p + 12), "rotation": f3(b, p + 24), "scale": f3(b, p + 36)}
        if ty == 15:
            a48, kind, flags, lay, eid = struct.unpack_from("<5I", b, p + 48)
            rec.update({"kind": kind, "flag48": a48, "layoutBound": bool(flags & 0x10000),
                        "layoutInstanceId": lay or None, "enpcId": eid or None})
        rec["bytes"] = (nxt - p) if nxt else None
        actors.append(rec)
    return actors


KIND_LABEL = {(0, 4): "enpc", (1, 4): "enpc", (0, 2): "player", (1, 2): "player", (1, 0): "camera/director",
              (0, 0): "scene root / locator", (0, 8): "bg object", (0, 10): "object (kind 10)", (0, 9): "kind 9",
              (0, 3): "kind 3", (0, 5): "kind 5"}


def parse_ctcb(b, a, n):
    nodes = []
    for i in range(n):
        p = a + 24 * i
        so, kind, idx, mark, indeg, po, ne = struct.unpack_from("<iiiHHii", b, p)
        P = p + po
        edges = []
        for e in range(ne):
            E = P + 16 * e
            co, cc, xo, xc = struct.unpack_from("<4i", b, E)
            toks = [list(struct.unpack_from("<iii", b, E + co + 12 * t)) for t in range(cc)]
            succ = list(struct.unpack_from("<%di" % xc, b, E + xo)) if xc else []
            edges.append({"condition": toks, "always": toks == [[20, 0, 0]], "successors": succ})
        nodes.append({"node": i, "kind": kind, "timelineOrdinal": idx if kind in (0, 1, 2) else None,
                      "kindLabel": {0: "start", 1: "end", 2: "timeline", 3: "join"}.get(kind, "?"),
                      "inDegree": indeg, "edges": edges})
    return nodes


def ids(b, p, field):
    o, c = struct.unpack_from("<ii", b, p + field)
    return list(struct.unpack_from("<%dh" % c, b, p + 8 + o)) if c > 0 else []


def decode(tag, b, p, ln, end):
    """Decoded fields for a C record; None when the tag has no decoder (kept as hex)."""
    I = lambda o: struct.unpack_from("<i", b, p + o)[0]
    F = lambda o: round(struct.unpack_from("<f", b, p + o)[0], 5)
    S = lambda o: cstr(b, p + 8 + I(o), end)
    d = {"duration": I(12)}
    if tag == "C048":
        d.update({"key": S(44), "style": I(20), "variant": I(24), "flags": "%08x" % (I(28) & 0xFFFFFFFF),
                  "actorField": aid(I(32) & 0xFFFFFFFF)})
    elif tag == "C098":
        lst, n = p + 8 + I(24), I(28)
        opts = [cstr(b, lst + 4 * k + struct.unpack_from("<i", b, lst + 4 * k)[0], end) for k in range(max(0, min(n, 16)))]
        d.update({"key": S(20), "options": opts})
    elif tag == "C045":
        d.update({"key": S(20)})
    elif tag in ("C064", "C065"):
        pass
    elif tag == "C002":
        d.update({"path": S(24)})
    elif tag == "C010":
        d.update({"clip": S(32), "timeControl": bool(b[p + 20]), "flags": "%08x" % (I(20) & 0xFFFFFFFF), "frameStart": F(24), "frameEnd": F(28)})
    elif tag == "C040":
        d.update({"clip": S(20), "blend": I(24) & 0xFFFF})
    elif tag == "C090":
        d.update({"clip": S(20), "blend": I(24), "field28": I(28)})
    elif tag == "C039":
        d.update({"mode": I(20), "target": aid(I(24) & 0xFFFFFFFF), "field28": I(28), "angles": [F(32), F(36)], "field40": I(40)})
    elif tag == "C018":
        d.update({"position": f3(b, p + 20), "rotation": f3(b, p + 32), "scale": f3(b, p + 44)})
    elif tag == "C019":
        d.update({"flagBytes": list(b[p + 20:p + 24])})
    elif tag == "C049":
        d.update({"path": S(24), "field20": I(20), "bindActor": aid(I(28) & 0xFFFFFFFF)})
    elif tag == "C063":
        d.update({"path": S(20), "soundIndex": I(24), "field28": I(28)})
    elif tag == "C070":
        d.update({"flags": I(24), "bgm": I(28), "fade": I(32)})
    elif tag == "C004":
        d.update({"camera": S(24), "curveId": I(20), "near": F(28), "far": F(32), "bindActor": aid(I(36) & 0xFFFFFFFF), "field40": I(40)})
    elif tag == "C016":
        d.update({"mode": I(20), "flags": I(24)})
    elif tag == "C071":
        v = I(20) & 0xFFFFFFFF
        d.update({"param": v & 0xFFFF, "value": v >> 16, "float": F(24)})
    elif tag in ("C013", "C026"):
        d.update({"curveId": I(20), "field24": I(24)})
    elif tag == "C114":
        d.update({"index": I(16), "offset": I(20), "count": I(24), "field28": I(28), "float": F(36)})
    else:
        return None
    return d


def parse_cttl(b, a, size, ordinal, section):
    end = a + size
    if b[a:a + 4] != b"TMLB":
        raise ValueError("CTTL without TMLB")
    _, count = struct.unpack_from("<II", b, a + 4)
    p = a + 12
    ents, byid = [], {}
    for _ in range(count):
        tag = b[p:p + 4].decode("ascii")
        ln = struct.unpack_from("<I", b, p + 4)[0]
        ents.append((tag, p, ln))
        if tag[0] == "C" or tag in ("TMAC", "TMTR", "TMFC"):
            byid[struct.unpack_from("<h", b, p + 8)[0]] = (tag, p, ln)
        p += ln
    dur = next(struct.unpack_from("<h", b, q + 12)[0] for t, q, l in ents if t == "TMDH")
    owner = {}
    actors = []
    for i, (tag, q, ln) in byid.items():
        if tag != "TMAC":
            continue
        act = aid(struct.unpack_from("<I", b, q + 16)[0])
        actors.append(act)
        for tr in ids(b, q, 20):
            for e in ids(b, byid[tr][1], 12):
                owner[e] = (act, tr)
    recs = []
    for tag, q, ln in ents:
        if tag[0] != "C":
            continue
        rid, t = struct.unpack_from("<hh", b, q + 8)
        act, tr = owner.get(rid, (None, None))
        d = decode(tag, b, q, ln, end)
        r = {"tag": tag, "size": ln, "id": rid, "frame": t, "actor": act, "track": tr}
        if d is None:
            r["hex"] = b[q + 8:q + ln].hex()
        else:
            r["fields"] = d
        recs.append(r)
    tmfc = [{"id": struct.unpack_from("<h", b, q + 8)[0], "channels": struct.unpack_from("<i", b, q + 16)[0]}
            for t, q, l in ents if t == "TMFC"]
    return {"ordinal": ordinal, "section": section, "durationFrames": dur, "actors": actors, "records": recs, "curveBlocks": tmfc}


# ---------------------------------------------------------------- play graph scheduling
def schedule(nodes, durations, choose_default=True):
    """Start frame per node. Successors start when the node's timeline ends (join: when all reached inputs end).
    choose_default: at a conditional node follow only the 'always' edge (else the last edge); otherwise follow all."""
    start, finish = {}, {}
    preds = collections.defaultdict(set)
    for n in nodes:
        for e in n["edges"]:
            for s in e["successors"]:
                preds[s].add(n["node"])
    arrivals = collections.defaultdict(list)
    start[0] = 0
    queue = [0]
    seen = set()
    while queue:
        queue.sort(key=lambda k: start[k])
        k = queue.pop(0)
        if k in seen:
            continue
        seen.add(k)
        n = nodes[k]
        d = durations.get(n["timelineOrdinal"], 0) if n["kind"] in (0, 1, 2) else 0
        finish[k] = start[k] + d
        edges = n["edges"]
        if choose_default and len(edges) > 1:
            al = [e for e in edges if e["always"]]
            edges = al[:1] or edges[-1:]
        for e in edges:
            for s in e["successors"]:
                if s >= len(nodes):
                    continue
                arrivals[s].append(finish[k])
                if nodes[s]["kind"] == 3:
                    # join: wait for every predecessor that is reachable on this pass
                    if all(p in finish or not reachable(nodes, p, choose_default) for p in preds[s]):
                        start[s] = max(arrivals[s]); queue.append(s)
                elif s not in start:
                    start[s] = finish[k]; queue.append(s)
    return start, finish


_reach_cache = {}


def reachable(nodes, target, choose_default):
    key = (id(nodes), choose_default)
    if key not in _reach_cache:
        r, st = set(), [0]
        while st:
            k = st.pop()
            if k in r or k >= len(nodes):
                continue
            r.add(k)
            edges = nodes[k]["edges"]
            if choose_default and len(edges) > 1:
                al = [e for e in edges if e["always"]]
                edges = al[:1] or edges[-1:]
            for e in edges:
                st.extend(e["successors"])
        _reach_cache.clear(); _reach_cache[key] = r
    return target in _reach_cache[key]


# ---------------------------------------------------------------- sheets
class Sheets:
    def __init__(self):
        self.files = {}
        for sub in ("cut_scene", "quest"):
            for f in (PACK / "tables" / sub).rglob("*.json"):
                self.files[f.stem.upper()] = f
        self.cache = {}

    def row(self, key):
        m = re.match(r"TEXT_([A-Z0-9]+_\d+)_", key or "")
        if not m:
            return None
        nat = m.group(1)
        if nat not in self.cache:
            f = self.files.get(nat)
            self.cache[nat] = {r[1]: r[0] for r in json.loads(f.read_text(encoding="utf8"))["rows"] if len(r) > 2 and r[1]} if f else {}
        r = self.cache[nat].get(key)
        return None if r is None else (nat, r)


def load_cutb(doc):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / ("%d.cutb" % doc["cutsceneId"])
    if not f.exists() or f.stat().st_size != doc["bytes"]:
        shutil.copyfile(PACK / doc["raw"], f)  # read-only source, local copy
    return f.read_bytes()


# ---------------------------------------------------------------- one cutscene
def parse_file(cid, b, enpc, bgm):
    secs = directory(b)
    out = {"schemaVersion": 1, "cutsceneId": cid, "sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b),
           "frameRate": {"fps": FPS, "basis": FPS_BASIS},
           "sections": [{"index": s["index"], "tag": s["tag"], "offset": s["offset"], "size": s["size"]} for s in secs]}
    actors, nodes, timelines = [], [], []
    ordinal = 0
    for s in secs:
        if s["tag"] == "CTAL":
            nxt = min([x["offset"] for x in secs if x["offset"] > s["offset"]] + [len(b)])
            actors = parse_ctal(b, s["offset"], nxt)
        elif s["tag"] == "CTCB":
            nodes = parse_ctcb(b, s["offset"], s["size"])
        elif s["tag"] == "CTTL":
            timelines.append(parse_cttl(b, s["offset"], s["size"], ordinal, s["index"]))
            ordinal += 1
    for a in actors:
        k = (a.get("flag48"), a.get("kind"))
        a["kindLabel"] = KIND_LABEL.get(k, "kind %s/%s" % k)
        if a.get("enpcId"):
            a["enpcName"] = enpc.get(a["enpcId"]) or None
    amap = {a["id"]: a for a in actors}
    dur = {t["ordinal"]: t["durationFrames"] for t in timelines}
    s_def, f_def = schedule(nodes, dur, True)
    s_all, f_all = schedule(nodes, dur, False)
    tl_start = {}
    for n in nodes:
        if n["kind"] in (0, 1, 2):
            o = n["timelineOrdinal"]
            if n["node"] in s_def:
                n["startFrame"], n["path"] = s_def[n["node"]], "default"
            elif n["node"] in s_all:
                n["startFrame"], n["path"] = s_all[n["node"]], "branch"
            else:
                n["startFrame"], n["path"] = None, "unreached"
            tl_start[o] = (n["startFrame"], n["path"], n["node"])
        elif n["node"] in s_def or n["node"] in s_all:
            n["startFrame"] = s_def.get(n["node"], s_all.get(n["node"]))
            n["path"] = "default" if n["node"] in s_def else "branch"
    events, lines, cameras = [], [], []
    for t in timelines:
        st, path, node = tl_start.get(t["ordinal"], (None, "no graph node", None))
        t.update({"startFrame": st, "path": path, "graphNode": node})
        for r in t["records"]:
            ev = dict(r)
            ev["timeline"] = t["ordinal"]
            ev["absFrame"] = None if st is None else st + r["frame"]
            ev["seconds"] = None if st is None else round((st + r["frame"]) / FPS, 3)
            ev["path"] = path
            if r["tag"] in RECORDS:
                ev["confidence"] = RECORDS[r["tag"]][1]
            events.append(ev)
            fl = r.get("fields") or {}
            if r["tag"] in ("C048", "C098", "C045") and fl.get("key"):
                a = amap.get(r["actor"]) or {}
                sp = None
                if a.get("kindLabel") == "enpc":
                    sp = {"actor": r["actor"], "enpcId": a.get("enpcId"), "name": a.get("enpcName")}
                elif a.get("kindLabel") == "player":
                    sp = {"actor": r["actor"], "player": True, "name": None}
                elif r["actor"]:
                    sp = {"actor": r["actor"], "kind": a.get("kindLabel"), "name": None}
                lines.append({"key": fl["key"], "tag": r["tag"], "timeline": t["ordinal"], "localFrame": r["frame"],
                              "absFrame": ev["absFrame"], "seconds": ev["seconds"], "path": path, "speaker": sp, "recordId": r["id"]})
                for k, o in enumerate(fl.get("options") or []):
                    if o:
                        lines.append({"key": o, "tag": "C098 option", "optionIndex": k, "timeline": t["ordinal"], "localFrame": r["frame"],
                                      "absFrame": ev["absFrame"], "seconds": ev["seconds"], "path": path, "speaker": None, "recordId": r["id"]})
            if r["tag"] == "C004":
                cameras.append({"timeline": t["ordinal"], "localFrame": r["frame"], "absFrame": ev["absFrame"], "path": path,
                                "name": fl.get("camera"), "durationFrames": fl.get("duration"), "curveId": fl.get("curveId"),
                                "bindActor": fl.get("bindActor"), "ownerActor": r["actor"], "near": fl.get("near"), "far": fl.get("far")})
            if r["tag"] == "C070":
                fl["bgmPath"] = bgm.get(fl.get("bgm"))
    big = 10 ** 9
    srt = lambda e: (e["absFrame"] if e["absFrame"] is not None else big, e["timeline"], e.get("localFrame", e.get("frame", 0)))
    events.sort(key=srt)
    lines.sort(key=lambda e: (0 if e["path"] == "default" else 1,) + srt(e))
    for i, l in enumerate(lines):
        l["playOrder"] = i
    cameras.sort(key=srt)
    for t in timelines:
        del t["records"]
    out.update({"actors": actors, "playGraph": nodes, "timelines": timelines, "lines": lines, "cameras": cameras,
                "events": events, "recordTable": {k: {"meaning": v[0], "confidence": v[1]} for k, v in RECORDS.items()}})
    return out


# ---------------------------------------------------------------- driver
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*", type=int)
    ap.add_argument("--no-patch", action="store_true")
    ap.add_argument("--pap-check", type=int, default=40, help="number of C010 clips to join against .pap durations")
    args = ap.parse_args()
    tb = PACK / "tables"
    enpc = {r[0]: r[1] for r in json.loads((tb / "ENpcResident.json").read_text(encoding="utf8"))["rows"]}
    bgm = {r[0]: r[1] for r in json.loads((tb / "BGM.json").read_text(encoding="utf8"))["rows"]}
    sheets = Sheets()
    docs = sorted((p for p in EXPORT.glob("*.json") if p.stem.isdigit()), key=lambda p: int(p.stem))
    if args.ids:
        docs = [p for p in docs if int(p.stem) in set(args.ids)]
    tot = collections.Counter()
    per_tag = collections.Counter()
    conf = collections.Counter()
    order = collections.Counter()
    spk = collections.Counter()
    disagree = []
    c010 = collections.Counter()
    close = collections.Counter()
    joins = collections.Counter()
    pap_samples = []
    fails = []
    for dp in docs:
        doc = json.loads(dp.read_text(encoding="utf8"))
        cid = doc["cutsceneId"]
        try:
            b = load_cutb(doc)
            tl = parse_file(cid, b, enpc, bgm)
        except Exception as e:  # keep going, record the failure
            fails.append({"cutsceneId": cid, "error": repr(e)})
            continue
        tl["cutb"] = doc["cutb"]
        (EXPORT / ("%d.timeline.json" % cid)).write_text(json.dumps(tl, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
        tot["files"] += 1
        # record coverage
        for ev in tl["events"]:
            tot["records"] += 1
            per_tag[ev["tag"]] += 1
            conf[RECORDS[ev["tag"]][1] if ev["tag"] in RECORDS else "undecoded"] += 1
            tot["withAbsTime"] += ev["absFrame"] is not None
            f = ev.get("fields") or {}
            if ev["tag"] == "C010" and f.get("frameEnd") is not None:
                eq = abs((f["frameEnd"] - f["frameStart"]) - f["duration"]) < 0.51
                tc = "timeControlOn" if f["timeControl"] else "timeControlOff"
                c010[tc] += 1
                c010[tc + "_durationEqualsRange"] += eq
                if len(pap_samples) < 4000 and f.get("clip") and f["frameStart"] == 0 and not f["timeControl"] and f["frameEnd"] == int(f["frameEnd"]) and f["frameEnd"] > 1:
                    pap_samples.append((cid, f["clip"], f["frameEnd"]))
        # C064/C065 placement check: preceded by a C048 on the same actor track in the same timeline
        last = {}
        for ev in sorted(tl["events"], key=lambda e: (e["timeline"], e["frame"])):
            k = (ev["timeline"], ev["actor"], ev["track"])
            if ev["tag"] == "C048":
                last[k] = True
            elif ev["tag"] in ("C064", "C065"):
                close[ev["tag"] + (" after C048 on same track" if last.get(k) else " without C048 before")] += 1
        # join consistency: parallel branches of equal length
        nodes = tl["playGraph"]
        for n in nodes:
            if n["kind"] == 3 and n.get("startFrame") is not None:
                ends = []
                for m in nodes:
                    for e in m["edges"]:
                        if n["node"] in e["successors"] and m.get("startFrame") is not None:
                            d = next((t["durationFrames"] for t in tl["timelines"] if t["ordinal"] == m["timelineOrdinal"]), 0) if m["kind"] in (0, 1, 2) else 0
                            ends.append(m["startFrame"] + d)
                if len(ends) > 1:
                    joins["joins"] += 1
                    joins["allInputsEndTogether"] += len(set(ends)) == 1
        # order versus sheet rows and versus byte order
        old = doc.get("lines") or []
        dl = [l for l in tl["lines"] if l["path"] == "default" and l["tag"] == "C048"]
        rows = [sheets.row(l["key"]) for l in dl]
        tot["timelineLines"] += len(tl["lines"])
        tot["exportLines"] += len(old)
        if len(dl) >= 2 and all(rows) and len({r[0] for r in rows}) == 1:
            mono = all(x[1] <= y[1] for x, y in zip(rows, rows[1:]))
            order["comparable"] += 1
            order["timelineOrderMonotoneInSheetRows"] += mono
            okeys = [l["key"] for l in old if l["key"] in {x["key"] for x in dl}]
            orows = [sheets.row(k) for k in okeys]
            if all(orows) and len(orows) >= 2:
                order["byteOrderMonotoneInSheetRows"] += all(x[1] <= y[1] for x, y in zip(orows, orows[1:]))
        # patch the subtitle export
        occ = collections.defaultdict(list)
        for l in tl["lines"]:
            occ[l["key"]].append(l)
        used = collections.Counter()
        moved = 0
        for i, l in enumerate(old):
            cand = occ.get(l["key"]) or []
            t = cand[used[l["key"]]] if used[l["key"]] < len(cand) else None
            used[l["key"]] += 1
            for k in ("playOrder", "playFrame", "playSeconds", "timeline", "playPath", "cutbSpeaker"):
                l.pop(k, None)
            if l.get("speakerBasis") == "cutb owner actor -> ENpcResident":
                l.pop("speaker", None); l.pop("speakerBasis", None)
            if not t:
                tot["exportLinesWithoutTimelineRecord"] += 1
                continue
            l.update({"playOrder": t["playOrder"], "playFrame": t["absFrame"], "playSeconds": t["seconds"],
                      "timeline": t["timeline"], "playPath": t["path"]})
            sp = t.get("speaker")
            if sp:
                l["cutbSpeaker"] = sp
                if sp.get("name"):
                    if l.get("speaker"):
                        spk["hadSpeaker_withCutbName"] += 1
                        if l["speaker"] == sp["name"]:
                            spk["agree"] += 1
                        else:
                            spk["disagree"] += 1
                            if len(disagree) < 40:
                                disagree.append({"cutsceneId": cid, "key": l["key"], "existing": l["speaker"], "basis": l.get("speakerBasis"), "cutb": sp["name"], "enpcId": sp.get("enpcId")})
                    else:
                        l["speaker"], l["speakerBasis"] = sp["name"], "cutb owner actor -> ENpcResident"
                        spk["gained"] += 1
                        if "VOICEMAN" in l["key"] or l.get("inPlayingQuestSheet") is None:
                            spk["gained_cut_scene_or_no_quest"] += 1
                elif sp.get("player"):
                    spk["ownerIsPlayer"] += 1
                else:
                    spk["ownerWithoutName"] += 1
            else:
                spk["noOwnerActor"] += 1
            if t["playOrder"] != i:
                moved += 1
        tot["exportLinesMoved"] += moved
        tot["cutscenesWithMovedLines"] += moved > 0
        if not args.no_patch and old:
            tot["exportFilesPatched"] += 1
            doc["orderBasis"] = ("playOrder: CTCB play graph (default branch) + TMDH timeline lengths + C048 local frame, 30 fps; "
                                 "lines only on a conditional branch come after the default path (playPath 'branch'). "
                                 "Array order is still the byte order of the strings.")
            doc["timelineFile"] = "data/story/cutscenes/%d.timeline.json" % cid
            dp.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    # frame-rate join on a sample of clips
    fr = pap_check(pap_samples, args.pap_check) if args.pap_check else None
    ev = {"generatedBy": "tools/story/cutb_parse.py", "files": dict(tot), "failures": fails,
          "recordsByConfidence": dict(conf), "recordsByTag": dict(per_tag.most_common()),
          "decodedShare": {k: round(v / max(1, tot["records"]), 4) for k, v in conf.items()},
          "lineOrder": dict(order), "speakers": dict(spk), "speakerDisagreementSamples": disagree,
          "c010": dict(c010), "textClose": dict(close), "joins": dict(joins), "frameRate": fr,
          "recordTable": {k: {"meaning": v[0], "confidence": v[1]} for k, v in RECORDS.items()}}
    if not args.ids:
        EVID.write_text(json.dumps(ev, ensure_ascii=False, indent=1), encoding="utf8")
    print(json.dumps({k: ev[k] for k in ("files", "recordsByConfidence", "decodedShare", "lineOrder", "speakers", "c010", "textClose", "joins", "frameRate")}, ensure_ascii=False, indent=1))
    if fails:
        print("failures", fails[:5])


def pap_check(samples, limit):
    """Join C010 clips that start at frame 0 against the Havok duration float in the cutscene's preloaded .pap."""
    res = collections.Counter()
    rows = []
    seen = set()
    try:
        db = sqlite3.connect("file:%s?mode=ro" % (PACK / "index/assets.sqlite").as_posix(), uri=True)
    except sqlite3.Error as e:
        return {"error": repr(e)}
    try:
        for cid, clip, end in samples:
            if len(rows) >= limit:
                break
            if clip in seen or not re.match(r"c[bf][a-z]{2}_", clip):
                continue
            doc = json.loads((EXPORT / ("%d.json" % cid)).read_text(encoding="utf8"))
            base = clip.split("_", 1)[1]
            cands = [p for p in doc["preload"]["pap"] if p.rsplit("/", 1)[-1][:-4] in (base, "event_" + base)]
            for gp in cands[:1]:
                try:
                    r = db.execute("select raw from assets where game_path=?", (gp,)).fetchone()
                except sqlite3.Error:
                    r = None
                if not r:
                    continue
                pb = (PACK / r[0]).read_bytes()
                if clip.encode() + b"\0" not in pb:
                    continue
                seen.add(clip)
                hit = {}
                for lab, div in (("30", 30.0), ("60", 60.0), ("24", 24.0)):
                    want = end / div
                    hit[lab] = any(abs(struct.unpack_from("<f", pb, i)[0] - want) < 1e-4 for i in range(0, len(pb) - 3))
                res["clips"] += 1
                for k, v in hit.items():
                    res["match_fps" + k] += v
                rows.append({"cutsceneId": cid, "clip": clip, "pap": gp, "frames": end, "durationFloatFound": hit})
    finally:
        db.close()
    return {"summary": dict(res), "rows": rows}


if __name__ == "__main__":
    main()
