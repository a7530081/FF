"""Verify inert E27 data without importing or executing any lane code."""
from pathlib import Path
import hashlib
import json
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
LANE = "open-glamour"
SOURCE = ROOT / "work/e27/lanes" / LANE
PIN = "444c6a6b78a3368ab470e673846750dbb8e43b40ba6b8fc2b9dbc7a7ab17ec7a"
PREFIX = "data/original-client/e27-" + LANE + "/"
FILES = ["glamour-dossier.json","register.json"]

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
        assert lines[i+1:i+3] == ["+++ b/" + path, f"@@ -0,0 +1,{len(body)} @@"]
        assert all(line.startswith("+") for line in body)
        data = json.loads("\n".join(line[1:] for line in body), object_pairs_hook=unique)
        unpacked, = SOURCE.rglob(name)
        assert data == read(unpacked)
        docs[name] = data
    assert set(docs) == set(FILES)
    reg = docs["register.json"]
    assert reg["lane"] == LANE
    assert reg["status"].startswith("INERT.")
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
    d=data["glamour-dossier.json"]
    r=data["register.json"]
    assert r["dossier"]==PREFIX+"glamour-dossier.json"
    ids={66957,66958,68553,68554}
    quests(d["quests"],ids)
    assert len(r["quests"])==4 and all(q["offer"] is False and q["closedBy"] for q in r["quests"])
    assert {q["questId"]:q["name"] for q in r["quests"]}=={q["questId"]:q["name"] for q in d["quests"]}
    assert d["unlockChain"]["followUp"]=={"66957":66958,"68553":68554}
    grant=r["unlockLinkGrant"]
    assert grant["defaultOn"] is False and grant["link"]==15 and grant["triggerQuests"]==[66957,68553]
    assert [d["sheets"]["GeneralAction"][i]["Column4"] for i in ("22","25")]==[15,15]
    assert [(s["shop"],s["questGate"],len(s["items"])) for s in d["vendors"]["shops"]]==[(262459,66958,19),(262901,68554,19)]
    box=d["prismBox"]
    assert (box["eobj"],box["customTalk"],box["placementsInNpcIndex"])==(2009439,721347,[])
    assert r["prismBoxEobj"]["placed"] is False
    src=read(ROOT/"data/story/scenes/custom/cmndefprismbox_00451.json")
    assert box["defines"]["REWARD_PROJECTION"]["value"]==src["defines"]["REWARD_PROJECTION"]["value"]==15
    assert any(step["method"]=="OpenPrismBox" for s in src["scenes"] for step in s["steps"])
    return dict(closed=4, shops=2, prismBox=2009439, placed=False)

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
