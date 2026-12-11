"""Cross-check the nj4h96 pack's per-quest JSON (journal, objectives, dialogue, params) against our own EXD-derived quest records.

Read-only on the pack (`quests/<name>.json` files and one short index query, connection closed at once; python must be run with -B).
The project does not depend on the pack: this tool only compares and writes evidence/story/pack-quests-crosscheck.json.

Sides compared per quest:
  ours   data/story/quests/quests/<id>.json  (build_msq.py --all-quests: Quest sheet columns via the pinned EXDSchema, text sheet rows)
  pack   quests/<native lower>.json          (params from Quest columns 51-150, dialogue [key, text], journal, objectives)
  third  tools/job_audit/local_excel.read_sheet on the installed EXD, source-column order, used only to arbitrate disagreements
Sample: 50 quests spread evenly over the sorted id list (every genre family is hit); the whole set is compared too and reported as a bonus.
"""
from __future__ import annotations

import collections
import json
import re
import sqlite3
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

PACK = Path("D:/Download/nj4h96")
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
QUESTS = PROJECT / "data/story/quests/quests"
OUT = PROJECT / "evidence/story/pack-quests-crosscheck.json"
EMPTY = {"無", "空", ""}
MACRO = re.compile(r"〔…〕|<\d+>")


def norm(t):
    """Macro placeholders differ in rendering only: ours writes 〔…〕 (raw bytes kept in rawHex), the pack writes <macro id>."""
    return MACRO.sub("", t)


def jload(p):
    with open(p, encoding="utf8") as f:
        return json.load(f)


def main():
    ours = {}
    for p in QUESTS.glob("*.json"):
        d = jload(p)
        ours[d["id"]] = d
    ids = sorted(ours)
    # one short read-only query: the pack's quest names (count reconciliation)
    pack_names = []
    for attempt in range(3):
        try:
            db = sqlite3.connect("file:%s?mode=ro" % (PACK / "index/assets.sqlite").as_posix(), uri=True)
            try:
                pack_names = [r[0] for r in db.execute("select name from quests")]
            finally:
                db.close()
            break
        except sqlite3.Error as e:  # an index rebuild may be running; retry later
            print("index query failed:", e, file=sys.stderr)
    pack_set = {n.lower() for n in pack_names}
    our_natives = {ours[i]["nativeId"].lower(): i for i in ids}
    recon = {"packQuests": len(pack_names), "ourQuestRowsWithId": len(ids), "packNotInOurs": sorted(pack_set - set(our_natives))[:30],
             "packNotInOursCount": len(pack_set - set(our_natives)), "oursNotInPack": sorted(set(our_natives) - pack_set)[:30],
             "oursNotInPackCount": len(set(our_natives) - pack_set)}
    sample = [ids[round(i * (len(ids) - 1) / 49)] for i in range(50)]
    quest_sheet = read_sheet(EXD, "Quest", row_ids=set(sample))

    def third_params(qid):
        row = {c["sourceColumn"]: quest_sheet.rows[qid][c["name"]] for c in quest_sheet.columns}
        return {row[i]: row[i + 50] for i in range(50, 100) if row[i]}

    def compare(qid, third=False):
        q = ours[qid]
        f = PACK / "quests" / (q["nativeId"].lower() + ".json")
        if not f.exists():
            return {"id": qid, "missingInPack": True}
        try:
            p = jload(f)
        except Exception as e:  # noqa: BLE001
            return {"id": qid, "packReadError": str(e)}
        res = {"id": qid, "native": q["nativeId"], "genre": q["journal"]["genre"]}
        # ---- params
        op = collections.OrderedDict()
        dup_o = 0
        for x in q["questParams"]:
            if x["instruction"] in op:
                dup_o += 1
            op[x["instruction"]] = x["value"]
        pp = p.get("params") or {}
        only_ours = {k: v for k, v in op.items() if k not in pp}
        only_pack = {k: v for k, v in pp.items() if k not in op}
        differ = {k: [op[k], pp[k]] for k in op if k in pp and op[k] != pp[k]}
        res["params"] = {"ours": len(op), "pack": len(pp), "onlyOurs": only_ours, "onlyPack": only_pack, "differ": differ, "duplicateInstructionsOurs": dup_o}
        if third and (only_ours or only_pack or differ):
            t = third_params(qid)
            arb = {}
            for k in set(only_ours) | set(only_pack) | set(differ):
                arb[k] = {"installedSheet": t.get(k), "ours": op.get(k), "pack": pp.get(k),
                          "right": "ours" if t.get(k) == op.get(k) else ("pack" if t.get(k) == pp.get(k) else "neither")}
            res["params"]["arbitration"] = arb
        # ---- dialogue / text keys
        prefix = "TEXT_" + q["nativeId"].upper() + "_"
        pk = {}
        for key, text in p.get("dialogue") or []:
            k = key[len(prefix):] if key.upper().startswith(prefix) else key
            pk[k] = text
        ok = {}
        for kind in ("dialogue", "system", "other", "todo", "journal"):  # plain SEQ_nn / TODO_nn rows are the pack's `journal` / `objectives` lists
            for r in (q["text"].get(kind) or []):
                if re.fullmatch(r"(SEQ|TODO)_\d\d", r["key"]):
                    continue
                ok[r["key"]] = r["text"]
        pk_nonempty = {k: v for k, v in pk.items() if v not in EMPTY}
        res["text"] = {"ours": len(ok), "pack": len(pk), "packNonEmpty": len(pk_nonempty),
                       "onlyOurs": sorted(set(ok) - set(pk))[:8], "onlyOursCount": len(set(ok) - set(pk)),
                       "onlyPackNonEmpty": sorted(set(pk_nonempty) - set(ok))[:8], "onlyPackNonEmptyCount": len(set(pk_nonempty) - set(ok)),
                       "onlyPackEmptyRows": len(set(pk) - set(pk_nonempty) - set(ok)),
                       "textDiffer": sum(1 for k in set(ok) & set(pk) if norm(ok[k]) != norm(pk[k])),
                       "textDifferOnlyInMacroRendering": sum(1 for k in set(ok) & set(pk) if ok[k] != pk[k] and norm(ok[k]) == norm(pk[k])),
                       "textDifferExamples": [[k, ok[k][:40], pk[k][:40]] for k in sorted(set(ok) & set(pk)) if norm(ok[k]) != norm(pk[k])][:3]}
        # journal / objectives text
        oj = [r["text"] for r in (q["text"].get("journal") or [])]
        pj = [x for x in (p.get("journal") or []) if x not in EMPTY]  # the pack pads these lists to 24 slots with 空/無
        res["journal"] = {"ours": len(oj), "pack": len(pj), "textsEqual": sorted(norm(x) for x in oj) == sorted(norm(x) for x in pj), "orderedEqual": [norm(x) for x in oj] == [norm(x) for x in pj],
                          "firstDifference": next(([a[:40], b[:40]] for a, b in zip(oj, pj) if a != b), None)}
        ot = [t.get("text", "") for t in q["objectives"]["todos"] if t.get("text")]
        res["objectives"] = {"ours": len(ot), "pack": len([x for x in (p.get("objectives") or []) if x not in EMPTY]), "textsEqual": sorted(norm(x) for x in ot) == sorted(norm(x) for x in (p.get("objectives") or []) if x not in EMPTY)}
        if third:
            diff_keys = sorted((set(ok) ^ set(pk_nonempty)) | {k for k in set(ok) & set(pk) if norm(ok[k]) != norm(pk[k])})
            if diff_keys:
                serial = int(q["nativeId"].rsplit("_", 1)[1])
                try:
                    sh = read_sheet(EXD, "quest/%03d/%s" % (serial // 100, q["nativeId"]))
                    inst = {}
                    for rid, row in sh.rows.items():
                        key = row.get("Column0", "")
                        inst[key[len(prefix):] if key.upper().startswith(prefix) else key] = row.get("Column1", "")
                    res["textArbitration"] = {k: {"installedSheetHasKey": k in inst, "installedText": (inst.get(k) or "")[:40], "ours": ok.get(k, "")[:40], "pack": pk.get(k, "")[:40],
                                                  "right": "ours" if (k in inst) == (k in ok) and norm(inst.get(k, "")) == norm(ok.get(k, "")) else ("pack" if norm(inst.get(k, "")) == norm(pk.get(k, "")) and (k in inst) == (k in pk_nonempty) else "neither")}
                                              for k in diff_keys[:12]}
                except Exception as e:  # noqa: BLE001
                    res["textArbitration"] = {"error": "%s: %s" % (type(e).__name__, e)}
        res["title"] = {"equal": p.get("title") == q["name"], "pack": p.get("title"), "ours": q["name"]}
        res["id"] = {"packId": p.get("id"), "equal": p.get("id") == qid}
        return res

    sample_res = [compare(i, third=True) for i in sample]
    full = [compare(i) for i in ids]

    def summarize(rs):
        c = collections.Counter()
        for r in rs:
            if r.get("missingInPack"):
                c["missingInPack"] += 1
                continue
            if "packReadError" in r:
                c["packReadError"] += 1
                continue
            c["compared"] += 1
            pr = r["params"]
            c["paramsIdentical"] += not (pr["onlyOurs"] or pr["onlyPack"] or pr["differ"])
            c["paramsOnlyOursKeys"] += bool(pr["onlyOurs"])
            c["paramsOnlyPackKeys"] += bool(pr["onlyPack"])
            c["paramsValueDiffers"] += bool(pr["differ"])
            c["paramsOnlyOursZeroValueOnly"] += bool(pr["onlyOurs"]) and all(v == 0 for v in pr["onlyOurs"].values())
            c["paramsOnlyPackZeroValueOnly"] += bool(pr["onlyPack"]) and all(v == 0 for v in pr["onlyPack"].values())
            tx = r["text"]
            c["textKeysIdentical"] += not (tx["onlyOursCount"] or tx["onlyPackNonEmptyCount"])
            c["textOnlyOurs"] += bool(tx["onlyOursCount"])
            c["textOnlyPackNonEmpty"] += bool(tx["onlyPackNonEmptyCount"])
            c["textValueDiffersBeyondMacros"] += bool(tx["textDiffer"])
            c["textValueDiffersOnlyMacroRendering"] += bool(tx["textDifferOnlyInMacroRendering"]) and not tx["textDiffer"]
            c["journalEqual"] += r["journal"]["textsEqual"]
            c["objectivesEqual"] += r["objectives"]["textsEqual"]
            c["titleEqual"] += r["title"]["equal"]
            c["idEqual"] += r["id"]["equal"]
        return dict(c)

    arb = collections.Counter()
    for r in sample_res:
        for k, v in (r.get("params", {}).get("arbitration") or {}).items():
            arb[v["right"]] += 1
    ev = {"generatedBy": "tools/story/crosscheck_pack_quests.py", "reconciliation": recon, "sampleIds": sample,
          "sampleGenres": dict(collections.Counter(ours[i]["journal"]["genre"] for i in sample)),
          "sample": summarize(sample_res), "sampleArbitrationOfParamDisagreements": dict(arb),
          "sampleDetailsWithDifferences": [r for r in sample_res if not r.get("missingInPack") and (
              r["params"]["onlyOurs"] or r["params"]["onlyPack"] or r["params"]["differ"] or r["text"]["onlyOursCount"] or r["text"]["onlyPackNonEmptyCount"] or r["text"]["textDiffer"])],
          "wholeSet": summarize(full)}
    ev["wholeSetDifferenceExamples"] = [r for r in full if not r.get("missingInPack") and (r["params"]["differ"] or r["text"]["onlyPackNonEmptyCount"])][:10]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(ev, ensure_ascii=False, indent=1), "utf8")
    print(json.dumps({k: ev[k] for k in ("reconciliation", "sample", "sampleArbitrationOfParamDisagreements", "wholeSet")}, ensure_ascii=False, indent=1)[:3500])


if __name__ == "__main__":
    main()
