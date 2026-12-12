"""Verify inert E27 data without importing or executing any lane code."""
from pathlib import Path
import hashlib
import json
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
LANE = "open-aetheryte"
SOURCE = ROOT / "work/e27/lanes" / LANE
PIN = "4c0bb89e5e6f59bd474646f5820f4000b26421132f3faba413e1297d9c83d423"
PREFIX = "data/original-client/e27-" + LANE + "/"
FILES = ["attunement-table.json","register.json"]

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
    assert reg["status"].startswith("inert:") and reg["data"][0]["path"]==PREFIX+"attunement-table.json"
    assert len(reg["checks"])==1
    reg["checks"]=[]
    return docs

def validate(data):
    rows = data["attunement-table.json"]
    travel = read(ROOT/"data/original-client/travel/aetherytes.json")["aetherytes"]
    reference = {r["aetheryteId"]:r for r in travel}
    indexed = {r["aetheryteId"]:r for r in rows["rows"]}
    assert len(reference) == len(travel) == len(indexed) == len(rows["rows"]) == 68
    assert set(reference) == set(indexed)
    places = {}
    for path in (ROOT/"data/original-client/npcs").glob("*.json"):
        if not path.stem.isdecimal():
            continue
        for row in read(path)["aetherytes"]:
            item = {key:row[key] for key in ("handlerId","instanceId","layer","position")}
            places.setdefault(row["aetheryteId"], []).append(dict(territory=int(path.stem), **item))
    gaps = {}
    for key, row in indexed.items():
        ref = reference[key]
        for field in ("name","kind","territory","invisible","teleportListed","aethernetName"):
            assert row[field] == ref[field], (key,field)
        assert row["group"] == ref["aethernetGroup"]
        assert row["placement"] == places.get(key, []), key
        assert row["attuneByTalk"] is bool(row["placement"])
        assert all(p["handlerId"] == 0x50000 + key for p in row["placement"])
        assert row["arrival"] is bool(ref["arrival"]), key
        absent = [f for f in ("placement","arrival") if not row[f]]
        if absent:
            gaps[key] = absent
    assert len(gaps) == len(rows["gaps"]) == 23
    assert gaps == {g["aetheryteId"]:g["missing"] for g in rows["gaps"]}
    counts = dict(rows=68,withPlacement=sum(bool(r["placement"]) for r in indexed.values()),
                  teleportListed=sum(r["teleportListed"] for r in indexed.values()),
                  shards=sum(r["kind"]=="aethernet-shard" for r in indexed.values()),gaps=len(gaps))
    assert counts == rows["counts"] == dict(rows=68,withPlacement=45,teleportListed=27,shards=41,gaps=23)
    return counts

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
