"""Extract the BossMod rows of the duties of this lane from the (untrusted, read-only) world evidence pack. Run: python -I -B work/lane-duty/tools/extract_bossmod.py
Output: build/bossmod_modules.json, build/bossmod_rows.json"""
import gzip, json, sys
from pathlib import Path
T = Path("D:/Download/remake/work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables")
OUT = Path("D:/Download/remake/work/lane-duty/build")
WANT = {"4", "2", "3", "56", "66"}
NS = ("D01Sastasha", "D02TamTara", "D03Copperbell", "T01IfritN", "T14ThornmarchH")
mods = []
with gzip.open(T / "bossmod_all_modules.jsonl.gz", "rt", encoding="utf8") as f:
    for l in f:
        r = json.loads(l)
        m = r.get("metadata_expressions") or {}
        if m.get("GroupType") == "BossModuleInfo.GroupType.CFC" and m.get("GroupID") in WANT and r["source_key"] == "bossmod_original":
            mods.append(r)
(OUT / "bossmod_modules.json").write_text(json.dumps(mods, ensure_ascii=False), encoding="utf8")
out = {}
for fn in ("bossmod_all_actor_action_links", "bossmod_all_mechanic_evidence", "bossmod_all_state_evidence", "bossmod_all_enum_ids", "bossmod_all_unresolved"):
    rows = []
    with gzip.open(T / (fn + ".jsonl.gz"), "rt", encoding="utf8") as f:
        for l in f:
            if not any(n in l for n in NS):
                continue
            r = json.loads(l)
            if r.get("source_key") == "bossmod_original" and any(n in (r.get("namespace") or r.get("source_path") or "") for n in NS):
                rows.append(r)
    out[fn] = rows
(OUT / "bossmod_rows.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf8")
print(len(mods), {k: len(v) for k, v in out.items()})
