"""Checker for work/lane-duty-data-2/duties/*.json. Run: python -I -B work/lane-duty-data-2/tools/check.py
Checks: tiers in vocabulary + ref non-empty, every src field exists in its object, names equal the TC sheets (re-read independently), cross-check of duty names against the pack's tw_duty_catalog (pack copy of the TC CSV), no empty boss ids with a name."""
import json, sys, gzip
from pathlib import Path
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path("D:/Download/remake")
sys.path.insert(0, str(ROOT / "tools" / "story"))
import _msq_schema as S
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SD = ROOT / "state/test-work/story-schemas"
bnn = S.read(EXD, "BNpcName", SD / "BNpcName.yml", want={"Singular"})
action = S.read(EXD, "Action", SD / "Action.yml", want={"Name"})
TIERS = {"sheet", "evidence-pack", "inferred", "missing"}
D = ROOT / "work/lane-duty-data-2/duties"
packcat = {}
with gzip.open(ROOT / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/tw_duty_catalog.jsonl.gz", "rt", encoding="utf8") as f:
    for l in f:
        r = json.loads(l); packcat[r["duty_id"]] = r["name_tw"]
fails, n = [], 0


def fail(m):
    fails.append(m)


def walk(o, path, f):
    if isinstance(o, dict):
        if "src" in o:
            for k, fl in o["src"].items():
                tier, _, ref = k.partition("|")
                if tier not in TIERS or not ref.strip():
                    fail(f"{f} {path}: bad src key {k[:60]}")
                for fld in fl:
                    if fld not in o:
                        fail(f"{f} {path}: src field {fld} not in object")
        for k, v in o.items():
            if k != "src":
                walk(v, path + "/" + k, f)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            walk(v, f"{path}[{i}]", f)


def srcfields(o):
    s = set()
    for fl in o.get("src", {}).values():
        s.update(fl)
    return s


for p in sorted(D.glob("cfc-*.json")):
    d = json.load(open(p, encoding="utf8"))
    walk(d, "", p.name)
    cfc = d["duty"]["cfc"]
    n += 1
    if d["duty"]["tcName"] != packcat.get(cfc):
        fail(f"{p.name}: duty name differs from pack tw_duty_catalog")
    for k in ("tcName", "levelSync", "itemLevelSync", "totalPlayers", "rolesPerPartySheet", "timeLimitMin"):
        if k not in srcfields(d["duty"]):
            fail(f"{p.name}: duty.{k} untagged")
    for b in d["bosses"]:
        if b["bnpcNameId"]:
            if b["tcName"] != ((bnn.get(b["bnpcNameId"]) or {}).get("Singular") or None):
                fail(f"{p.name}: boss {b['bnpcNameId']} name differs from sheet")
        else:
            if b["tcName"]:
                fail(f"{p.name}: boss has name but no id")
        for k in ("bnpcNameId", "hp", "mechanics", "adds", "placement", "timeline"):
            if k not in srcfields(b) and not (k == "placement" and "placement" in b and srcfields(b["placement"])):
                fail(f"{p.name}: boss {b.get('order')} field {k} untagged")
        for a in b["adds"]:
            if a["bnpcNameId"] and a["tcName"] != ((bnn.get(a["bnpcNameId"]) or {}).get("Singular") or None):
                fail(f"{p.name}: add {a['symbol']} name differs")
        for m in b["mechanics"]:
            ac = m["action"]
            if ac["tcRow"] and ac["tcName"] != ((action.get(ac["actionId"]) or {}).get("Name") or None):
                fail(f"{p.name}: action {ac['actionId']} name differs")
    # empty/null values must be tagged missing (never evidence-pack); refs must not be placeholders
    for b in d["bosses"]:
        for k in ("mechanics", "components", "stateBuilderCalls", "adds", "hp", "timeline"):
            tiers = [key.partition("|")[0] for key, fl in b["src"].items() if k in fl]
            empty = b[k] in (None, [], {})
            if empty and tiers != ["missing"]:
                fail(f"{p.name}: boss {b['order']} empty {k} tagged {tiers}")
            if not empty and "missing" in tiers:
                fail(f"{p.name}: boss {b['order']} non-empty {k} tagged missing")
    for o_ in (d["bossRewards"], d["timeline"], d["liveLog"], d["entryExit"], d["aggroDistances"]):
        for key in o_.get("src", {}):
            if key.partition("|")[2].strip() in ("x", "?", "todo"):
                fail(f"{p.name}: placeholder ref {key}")
    # HP: a value present implies evidence-pack tag
    for b in d["bosses"]:
        if b["hp"] is not None and not any(k.startswith("evidence-pack") for k in b["src"] if "hp" in b["src"][k]):
            fail(f"{p.name}: hp without evidence-pack tag")
        if b["hp"] is None and not any(k.startswith("missing") for k in b["src"] if "hp" in b["src"][k]):
            fail(f"{p.name}: missing hp not tagged missing")
print("files", n, "failures", len(fails))
for f in fails[:40]:
    print(" ", f)
sys.exit(1 if fails else 0)
