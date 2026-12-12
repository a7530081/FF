"""Verify inert E27 data without importing or executing any lane code."""
from pathlib import Path
import hashlib
import json
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
LANE = "open-chocobo"
SOURCE = ROOT / "work/e27/lanes" / LANE
PIN = "7812c40c80e3ae447f139f3f7b89ee3dfff284a4bf18af311395ad0824d7157e"
PREFIX = "data/original-client/e27-" + LANE + "/"
FILES = ["buddy-sheets.json","porters.json","register.json","unlock-quests.json"]

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def unique(pairs):
    obj = dict(pairs)
    assert len(obj) == len(pairs), "duplicate key"
    return obj

def documents():
    path, = SOURCE.glob("*.patch")
    text = path.read_text(encoding="utf-8")
    assert sha(text) == PIN, "source changed; review required"
    docs = {}
    for block in text.split("diff --git ")[1:]:
        lines = block.splitlines()
        path = lines[0].split(" b/")[-1]
        if not path.endswith(".json"):
            continue
        name = path.removeprefix(PREFIX)
        assert name in FILES and name not in docs and path == PREFIX + name
        assert lines[:2] == [f"a/{path} b/{path}", "new file mode 100644"]
        i = lines.index("--- /dev/null")
        body = lines[i+3:]
        if body[-1] == r"\ No newline at end of file":
            body.pop()
        assert lines[i+1:i+3] == ["+++ b/" + path, f"@@ -0,0 +1,{len(body)} @@"]
        assert all(line.startswith("+") for line in body)
        data = json.loads("\n".join(line[1:] for line in body), object_pairs_hook=unique)
        unpacked, = SOURCE.rglob(name)
        assert data == read(unpacked)
        docs[name] = data
    assert set(docs) == set(FILES)
    reg = docs["register.json"]
    assert reg["lane"] == LANE
    assert len(reg["tools"])==3
    reg["tools"]=[]
    return docs

def quests(rows, ids):
    assert len(rows)==len(ids) and {q["questId"] for q in rows}==ids
    for q in rows:
        key=q["questId"]
        local=read(ROOT/f"data/story/quests/quests/{key}.json")
        assert (q["nativeId"],q["name"],q["level"])==(local["nativeId"],local["name"],local["requirements"]["classJobLevel"])
        for role in ("issuer","target"):
            assert q[role]["enpc"]==local[role]["id"] and q[role]["name"]==local[role]["name"],(key,role)
        assert q["questLock"]==local["requirements"]["questLock"],key
        if "grandCompany" in q:
            assert q["grandCompany"]==(local["requirements"]["grandCompany"] or {}).get("id"),key

def validate(data):
    assert all(d["enabled"] is False for d in data.values())
    reg=data["register.json"]
    assert {d["path"] for d in reg["dataFiles"]}=={PREFIX+n for n in FILES if n!="register.json"}
    ids={66236,66237,66238,66698,67096}
    quests(data["unlock-quests.json"]["quests"],ids)
    assert len(reg["blockedQuests"])==5 and {q["questId"] for q in reg["blockedQuests"] if q["needs"]}==ids
    sheets=data["buddy-sheets.json"]["sheets"]
    counts={"Buddy":2,"BuddyAction":8,"BuddyRank":21,"BuddySkill":11,"BuddyItem":21,"BuddyEquip":112}
    assert {k:v["rows"] for k,v in sheets.items()}==counts=={k:len(v["data"]) for k,v in sheets.items()}
    p=data["porters.json"]
    stands={r["stand"]:r for r in p["sheetStands"]}
    assert len(stands)==len(p["sheetStands"])==91
    assert all(r["routes"] and all(t["fare"]>=0 and t["minutes"]>=0 and t["to"]>0 for t in r["routes"]) for r in stands.values())
    assert len(p["standsWithNpc"])==p["count"]==9
    assert {r["stand"] for r in p["standsWithNpc"]}=={s for s,r in stands.items() if r["npcPlacedInRepo"]}
    missing=[]
    unplaced=[]
    for r in p["standsWithNpc"]:
        assert r["standName"]==stands[r["stand"]]["name"]
        actors=read(ROOT/("data/original-client/npcs/%d.json"%r["territory"]))["npcs"]
        assert re.fullmatch(r"[a-z0-9]+\.json",r["source"])
        transport=read(ROOT/"data/territories/transports"/r["source"])
        row,=[t for t in transport["chocoboTaxi"] if t["stand"]==r["stand"]]
        assert row["source"]["baseId"]==r["enpcBase"] and row["source"]["displayName"]==r["enpcName"]
        assert row["targets"]==r["targets"]
        if not row["source"]["instances"]:
            unplaced.append(r["stand"])
        if not any(a["enpcBaseId"]==r["enpcBase"] and a["name"]==r["enpcName"] and
                   any(h["kind"]=="ChocoboTaxiStand" and h["handlerId"]==r["stand"] for h in a["handlers"])
                   for a in actors):
            missing.append(r["stand"])
    assert missing==[1179661],missing
    assert unplaced==[1179669,1179650],unplaced
    p["placementAudit"]=dict(transportEntries=9,transportInstances=7,npcHandlers=8,
                             missingNpcHandler=missing,missingTransportInstances=unplaced,
                             note="standsWithNpc records transport ENpc references only. OPEN: spawn and use.")
    return dict(blocked=5, stands=91, placementAudit=p["placementAudit"], buddy=counts)

def collect():
    data = documents()
    metrics = validate(data)
    sections = []
    for name in FILES:
        path = PREFIX + name
        body = json.dumps(data[name], ensure_ascii=False, indent=1, allow_nan=False)
        assert not re.search(r'(?i)[a-z]:[\\/]|\\\\\\\\|"(?:/|~\/|\.\./)|\b(?:subprocess|Popen|os\.system)\b', body)
        lines = body.split("\n")
        sections.extend([f"diff --git a/{path} b/{path}", "new file mode 100644",
                         "--- /dev/null", "+++ b/" + path, f"@@ -0,0 +1,{len(lines)} @@"])
        sections.extend("+" + line for line in lines)
    patch = "\n".join(sections) + "\n"
    record = dict(lane=LANE, sourceSha256LF=PIN, replacementSha256LF=sha(patch),
                  files=[PREFIX + n for n in FILES], measured=metrics,
                  live=False, enabled=False, staticOnly=True,
                  reviewPresent=(SOURCE/"REVIEW.md").is_file())
    return {"replacement.patch":patch, "SHA256SUMS":sha(patch)+"  replacement.patch\n",
            "verified.json":json.dumps(record, ensure_ascii=False, indent=1)+"\n"}

if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--write"]):
        raise RuntimeError("run without optimization, optionally with --write")
    for name, text in collect().items():
        if sys.argv[1:]:
            (HERE/name).write_text(text, encoding="utf-8", newline="\n")
        assert (HERE/name).read_text(encoding="utf-8") == text, name
        print(LANE, name, sha(text))
