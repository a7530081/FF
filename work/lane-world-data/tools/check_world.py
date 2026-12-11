"""lane-world-data checker. Independent of local_excel/_sheets: a small raw EXH/EXD string reader (first string column of a sheet).
Checks: NPC names vs ENpcResident, BNpcName ids/names vs BNpcName, territory keys vs file names, schema keys, positions inside known collision bounds."""
import json, glob, os, struct, sys, collections
from pathlib import Path
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
OUT = Path("D:/Download/remake/work/lane-world-data/out")
def strings(sheet):
    h = (EXD / (sheet + ".exh")).read_bytes()
    assert h[:4] == b"EXHF"
    fixed = struct.unpack_from(">H", h, 6)[0]
    ncol, npage, nlang = struct.unpack_from(">HHH", h, 8)
    cols = [struct.unpack_from(">HH", h, 32 + 4 * i) for i in range(ncol)]
    scol = [off for kind, off in cols if kind == 0]
    first = min(scol)  # lowest-offset string column = schema field 0 (offsets are in physical order)
    pages = [struct.unpack_from(">I", h, 32 + 4 * ncol + 8 * i)[0] for i in range(npage)]
    out = {}
    for p in pages:
        f = EXD / ("%s_%d_tc.exd" % (sheet, p))
        if not f.exists():
            f = EXD / ("%s_%d.exd" % (sheet, p))
        d = f.read_bytes(); isz = struct.unpack_from(">I", d, 8)[0]
        for rid, off in struct.iter_unpack(">II", d[32:32 + isz]):
            ln, sub = struct.unpack_from(">IH", d, off)
            body = d[off + 6:off + 6 + ln]
            so = struct.unpack_from(">I", body, first)[0]
            raw = body[fixed + so:].split(b"\0", 1)[0]
            while b"\x02" in raw:
                a = raw.index(b"\x02"); b = raw.index(b"\x03", a); raw = raw[:a] + raw[b + 1:]
            out[rid] = raw.decode("utf-8", "replace")
    return out
REF140 = json.load(open("D:/Download/remake/data/original-client/npcs/140.json", encoding="utf8"))["npcs"][0]
npcn = strings("ENpcResident"); bn = strings("BNpcName")
fails = []; notes = []; n = collections.Counter()
def F(m): fails.append(m)
bounds = {}
terr = json.load(open(OUT / "territories.json", encoding="utf8"))["territories"]
for t in terr:
    b = (t["bounds"] or {}).get("collision")
    bounds[t["territory"]] = b
def bg_bounds(bg):
    f = Path("D:/Download/remake/state/conversion-cache/territories/%s/collision/manifest.json" % bg)
    return json.load(open(f, encoding="utf8")).get("bounds", {}).get("collision") if False else (json.load(open(f, encoding="utf8")).get("bounds") if f.exists() else None)
def inb(T, p, margin=60, bg=None):
    b = bounds.get(T) or (bg_bounds(bg) if bg else None)
    if not b or not p: return None
    return all(b["min"][i] - margin <= p[i] <= b["max"][i] + margin for i in range(3))
# npc files
for f in sorted(glob.glob(str(OUT / "npcs/*.json")) + glob.glob(str(OUT / "npcs-additions/*.json"))):
    d = json.load(open(f, encoding="utf8")); T = int(os.path.basename(f)[:-5]); kind = "add" if "additions" in f else "npc"
    if d["territory"] != T: F("%s territory key %s != file" % (f, d["territory"]))
    if kind == "npc" and not os.path.exists("D:/Download/remake/data/original-client/npcs/%d.json" % T) is False: F("%s would overwrite an existing dataset" % f)
    if kind == "npc" and d.get("schema") != "original-client-npcs/1": F("%s schema %s" % (f, d.get("schema")))
    ref = REF140
    for x in d["npcs"]:
        n[kind + "-npc"] += 1
        miss = {"enpcBaseId", "spawn", "position", "name", "handlers", "appearance", "instanceId"} - set(x)
        if miss: F("%s enpc %s lacks consumer/refs keys %s" % (f, x.get("enpcBaseId"), sorted(miss)))
        if x.get("spawn", {}).get("policy") not in ("standing", "decor", "quest-gated", "skip"): F("%s enpc %s bad policy" % (f, x["enpcBaseId"]))
        if x.get("spawn", {}).get("policy") == "quest-gated" and not x["spawn"].get("questIds"): F("%s enpc %s quest-gated without questIds" % (f, x["enpcBaseId"]))
        extra = set(x) - set(ref); 
        if extra: n["npc-extra-keys:" + ",".join(sorted(extra))] += 1
        nm = npcn.get(x["enpcBaseId"])
        if nm is None: F("%s enpc %s not in ENpcResident" % (f, x["enpcBaseId"])); continue
        if x.get("name") and x["name"] != nm: F("%s enpc %s name %r != sheet %r" % (f, x["enpcBaseId"], x["name"], nm))
        if not x.get("name"): notes.append("%s enpc %s no name (sheet %r)" % (os.path.basename(f), x["enpcBaseId"], nm))
        p = x.get("position")
        if p:
            r = inb(T, p, bg=d.get("bg"))
            if r is None: n["pos-nobounds"] += 1
            elif r: n["pos-in"] += 1
            else: n["pos-out"] += 1; notes.append("%s enpc %s position %s outside bounds" % (os.path.basename(f), x["enpcBaseId"], p))
# spawns
for f in sorted(glob.glob(str(OUT / "spawns/*.json"))):
    d = json.load(open(f, encoding="utf8")); T = int(os.path.basename(f)[:-5])
    if d["territory"]["territoryType"] != T: F("%s territory key" % f)
    n["spawn-file-overlaps-existing"] += os.path.exists("D:/Download/remake/data/original-client/spawns/%d.json" % T)
    for r in d["levelSheet"]:
        n["spawn-row"] += 1
        b = r.get("bnpcName")
        if b and b.get("id"):
            if bn.get(b["id"]) is None: F("%s bnpcName id %s absent" % (f, b["id"]))
            elif b.get("tcName") and b["tcName"] != bn[b["id"]]: F("%s bnpcName %s %r != %r" % (f, b["id"], b["tcName"], bn[b["id"]]))
# kills
k = json.load(open(OUT / "quest-kills.json", encoding="utf8"))["kills"]
for e in k:
    n["kill"] += 1
    i = e.get("bnpcNameId")
    if i:
        if bn.get(i) is None: F("kill q%s bnpcNameId %s absent" % (e["questId"], i))
        elif e.get("name") != bn[i]: F("kill q%s name %r != sheet %r" % (e["questId"], e.get("name"), bn[i]))
    else: n["kill-no-name"] += 1
# territories
for t in terr: n["territory-entry"] += 1
keys = [t["territory"] for t in terr]
if len(keys) != len(set(keys)): F("duplicate territory entries")
# models
m = json.load(open(OUT / "bnpc-models-additions.json", encoding="utf8")); n["model-bases"] = len(m["bases"])
# travel
tr = json.load(open(OUT / "travel-routes.json", encoding="utf8"))
for r in tr["routes"]:
    nm = npcn.get(r["holder"]["id"]) if r["holder"]["kind"] == "ENpc" else None
    n["route"] += 1
    if r["holder"]["kind"] == "ENpc" and nm is None: F("route holder enpc %s absent" % r["holder"]["id"])
    elif nm and r["holder"]["name"] and nm != r["holder"]["name"]: F("route holder name %r != %r" % (r["holder"]["name"], nm))
print(dict(n)); print("FAILS", len(fails)); [print(" ", x) for x in fails[:60]]
print("NOTES", len(notes)); [print(" ", x) for x in notes[:25]]
sys.exit(1 if fails else 0)
