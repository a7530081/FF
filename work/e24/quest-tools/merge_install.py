"""E24 merge of the general builder output (out/playable.json) with the installed data/original-client/quests/playable.json.
Rule (IC-QGEN-1, implementation_choice): every installed entry is kept verbatim (it may carry later post-processing: batch-2 kill counts, E21
guild joins, 66069 scene fix); new entries come from the general builder; the list is re-ordered so prerequisites come first and
needsTestGrant / prerequisitesInList / order are recomputed over the merged list. Writes out/playable-merged.json and prints the diff.
Usage: python -I -B merge_install.py [--install]   (--install copies the merged file over data/original-client/quests/playable.json
after saving the old one as out/playable.installed-before-e24.json)."""
import json, sys, shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LIVE = ROOT / "data/original-client/quests/playable.json"
BACKUP = HERE / "out/playable.installed-before-e24.json"   # the pre-E24 installed list: always merge against it (re-runs stay idempotent)
old = json.load(open(BACKUP if BACKUP.exists() else LIVE, encoding="utf8"))
new = json.load(open(HERE / "out/playable.json", encoding="utf8"))
oldq = {q["questId"]: q for q in old["quests"]}
newq = {q["questId"]: q for q in new["quests"]}
merged = {}
for qid, q in newq.items():
    merged[qid] = dict(oldq[qid]) if qid in oldq else dict(q)
for qid, q in oldq.items():
    merged.setdefault(qid, dict(q))
aliases = {}
for src in (old.get("aliases", {}), new.get("aliases", {})):
    for k, v in src.items():
        aliases.setdefault(int(k), set()).update(v)
ids = set(merged)
SERVED = {"guild-join", "scene-zone-move", "hand-over"}   # = event_flow.SUPPORTED_CAPABILITIES


def key(q):
    return (q["level"], 0, q["routeOrder"], q["questId"]) if q.get("routeOrder") is not None else (q["level"], 1, 0, q["questId"])


ordered, seen = [], set()


def visit(q):
    if q["questId"] in seen:
        return
    seen.add(q["questId"])
    for p in q["requirements"]["previous"]:
        for cand in [p] + sorted(aliases.get(p, [])):
            if cand in ids and cand not in seen:
                visit(merged[cand])
    ordered.append(q)


for q in sorted(merged.values(), key=key):
    visit(q)
done = set()
for i, q in enumerate(ordered):
    need = [p for p in q["requirements"]["previous"] if not (({p} | aliases.get(p, set())) & done)]
    prev = q["requirements"]["previous"]
    join_any = q["requirements"]["previousJoin"] == "any"
    q["order"] = i
    q["needsTestGrant"] = [] if (not prev or (join_any and len(need) < len(prev))) else need
    q["prerequisitesInList"] = not q["needsTestGrant"]
    if set(q.get("capabilities") or []) <= SERVED:   # only a quest the front offers can satisfy a later prerequisite (advisor E24)
        done.add(q["questId"])
doc = dict(old)
doc["selection"] = dict(new["selection"], mergedWith="installed playable.json entries kept verbatim (E24 merge_install.py)")
doc["status"] = new["status"]
doc["aliases"] = {str(k): sorted(v) for k, v in aliases.items() if k in ids or any(x in ids for x in v)}
doc["variantsNotListed"] = [v for v in new.get("variantsNotListed", []) if v["questId"] not in ids]
doc["quests"] = ordered
json.dump(doc, open(HERE / "out/playable-merged.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
added = sorted(set(ids) - set(oldq))
changed_grants = [(q["questId"], oldq[q["questId"]].get("needsTestGrant"), q["needsTestGrant"]) for q in ordered
                  if q["questId"] in oldq and oldq[q["questId"]].get("needsTestGrant") != q["needsTestGrant"]]
print("installed", len(oldq), "builder", len(newq), "merged", len(ordered), "added", len(added))
print("old entries lost:", sorted(set(oldq) - ids))
print("needsTestGrant changes on old entries:", changed_grants)
print("added ids:", added)
if "--install" in sys.argv:
    if not BACKUP.exists():
        shutil.copyfile(LIVE, BACKUP)
    shutil.copyfile(HERE / "out/playable-merged.json", LIVE)
    print("installed ->", LIVE)
