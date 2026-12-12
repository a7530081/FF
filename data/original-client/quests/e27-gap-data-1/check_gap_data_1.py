"""E27 lane gap-data-1: validate every corrected definition in this folder against the installed TC sheets.

Read-only. Run from anywhere:
  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e27-gap-data-1/check_gap_data_1.py
Options: --dir <folder with the json files> (default: this file's folder)
         --root <repo root> / --exd <installed TC named_tables/exd> (defaults: D:/Download/remake and the TC install)
         --quest-schema <Quest.yml> (default: the story Quest schema used by work/lane-jobquests/build_jobquests.py)
         --observations   also re-read the AkuTrack observation rows cited as corroboration (slow, ~1 min)

Checks per resolved item (kind):
  kill-name      BNpcName text, Quest listener row (listener id, sequence, ConditionType/Value), Level row object/territory/position,
                 optional quest-text SeString BNpcName references; the record's kill entry carries the binding.
  scene-mapping  Quest listener row, ToDo location Level row (object = actor), ENpcResident name, decoded Lua scene exists,
                 YesNoQuestBattle define value, speaker display name; the record's step has the interaction.
  placement      Level row object / territory / position, ENpcResident name; the record's role carries it.
  issuer-absent  Quest IssuerStart / IssuerLocation, ENpcResident name, quest text ToDo, superseding row.
Exit code 0 = all checks pass.
"""
from __future__ import annotations
import argparse, gzip, json, struct, sys
from pathlib import Path

def _opt(flag, default):
    """--root / --exd are read before argparse because the sheet readers are imported from the repo at load time."""
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv[:-1] else default


ROOT = Path(_opt("--root", "D:/Download/remake"))
EXD = Path(_opt("--exd", "D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd"))
QSCHEMA = ROOT / "state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml"
AKU = ROOT / "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz"
sys.path.insert(0, str(ROOT / "tools/job_audit"))
sys.path.insert(0, str(ROOT / "tools/story"))
sys.path.insert(0, str(ROOT / "tools/store"))
sys.dont_write_bytecode = True
from local_excel import read_sheet  # noqa: E402
import _msq_schema as S  # noqa: E402
import exdio  # noqa: E402

FAIL: list[str] = []


def check(cond, msg):
    if not cond:
        FAIL.append(msg)
    return cond


def quest_text(native_id):
    """Rows of the per-quest text sheet quest/<folder>/<NativeId> as {key: raw bytes}."""
    folder = "%03d" % (int(native_id.split("_")[1]) // 100)
    root = EXD / "quest" / folder
    exh, _p, _b, rows = exdio.load_page(native_id, 0, 8, root)
    out = {}
    for _rid, _off, _size, _sub, body in rows:
        vals = []
        for t, o in exh.cols:
            if t == 0:
                so = struct.unpack_from(">I", body, o)[0]
                vals.append(body[exh.dsz + so: body.index(b"\0", exh.dsz + so)])
        if len(vals) >= 2:
            out[vals[0].decode("utf-8", "replace")] = vals[1]
    return out


def sestring_bnpcname_ids(raw: bytes):
    """BNpcName row ids referenced by SeString sheet macros (0x02 0x28 ... 'BNpcName' <int>) in order."""
    ids, i, tag = [], 0, b"\tBNpcName"
    while True:
        j = raw.find(tag, i)
        if j < 0:
            return ids
        k = j + len(tag)
        m = raw[k]
        if 0xF0 <= m <= 0xFE:          # SeString packed integer: marker bits say which bytes follow
            flag = (m + 1) & 0x0F
            v, k = 0, k + 1
            for shift in (24, 16, 8, 0):
                if flag & (1 << (shift // 8)):
                    v |= raw[k] << shift
                    k += 1
            ids.append(v)
        else:
            ids.append(m - 1)
        i = k


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(Path(__file__).resolve().parent))
    ap.add_argument("--quest-schema", default=str(QSCHEMA))
    ap.add_argument("--observations", action="store_true")
    ap.add_argument("--root", default=str(ROOT), help="repo root holding tools/ and data/story (read-only)")
    ap.add_argument("--exd", default=str(EXD), help="named_tables/exd folder of the installed TC client (read-only)")
    a = ap.parse_args()
    d = Path(a.dir)
    reg = json.loads((d / "register.json").read_text("utf-8"))
    files = sorted(p for p in d.glob("*.json") if p.name != "register.json")
    recs = {int(p.stem): json.loads(p.read_text("utf-8")) for p in files}
    listed = {h["questId"] for h in reg["held"]} | {h["questId"] for h in reg.get("register", [])}
    check(listed == set(recs), "register lists %s but files are %s" % (sorted(listed), sorted(recs)))

    items = [(q, it) for q, r in recs.items() for it in r["e27"]["resolved"]]
    lv_ids, npc_ids, name_ids, quest_ids = set(), set(), set(), set(recs)
    for q, it in items:
        for k in ("levelRow", "todoLevelRow"):
            if it.get(k):
                lv_ids.add(it[k])
        for k in ("actorId", "enpcBaseId"):
            if it.get(k):
                npc_ids.add(it[k])
        if it.get("bnpcNameId"):
            name_ids.add(it["bnpcNameId"])
        if it.get("supersededBy"):
            quest_ids.add(it["supersededBy"])
    LV = read_sheet(EXD, "Level", None, row_ids=lv_ids).rows
    NPC = read_sheet(EXD, "ENpcResident", None, row_ids=npc_ids).rows
    BN = read_sheet(EXD, "BNpcName", None, row_ids=name_ids).rows
    QS = S.read(EXD, "Quest", Path(a.quest_schema), rows=quest_ids)
    obs_want = {}
    n = 0
    for q, it in items:
        r, qr = recs[q], QS[q]
        tag = "%d/%s" % (q, it["id"])
        n += 1
        check(qr.get("Name") == r["name"], "%s: Quest name %r != record %r" % (tag, qr.get("Name"), r["name"]))
        li = it.get("listenerIndex")
        if li is not None:
            g = lambda f: qr.get("QuestListenerParams[%d].%s" % (li, f))
            want = it.get("bnpcBaseId") or it.get("actorId")
            check(g("Listener") == want, "%s: listener %d is %s, want %s" % (tag, li, g("Listener"), want))
            check(g("ActorSpawnSeq") == it["seq"], "%s: listener %d sequence %s, want %s" % (tag, li, g("ActorSpawnSeq"), it["seq"]))
        if it.get("levelRow"):
            row = LV.get(it["levelRow"])
            if check(row is not None, "%s: Level row %s missing" % (tag, it["levelRow"])):
                obj = it.get("bnpcBaseId") or it.get("enpcBaseId") or it.get("actorId")
                check(row["Column5"] == obj, "%s: Level %s object %s != %s" % (tag, it["levelRow"], row["Column5"], obj))
                if it.get("territoryId"):
                    check(row["Column8"] == it["territoryId"], "%s: Level %s territory %s" % (tag, it["levelRow"], row["Column8"]))
                if it.get("position"):
                    check(all(abs(row["Column%d" % i] - it["position"][i]) < 0.01 for i in range(3)), "%s: Level %s position" % (tag, it["levelRow"]))
        kind = it["kind"]
        if kind == "kill-name":
            nm = BN.get(it["bnpcNameId"], {}).get("Column0")
            check(nm == it["name"], "%s: BNpcName %s is %r, want %r" % (tag, it["bnpcNameId"], nm, it["name"]))
            if it.get("levelRow"):
                check(qr.get("QuestListenerParams[%d].ConditionType" % li) == 3 and qr.get("QuestListenerParams[%d].ConditionValue" % li) == it["levelRow"],
                      "%s: listener %d is not the event-enemy row %s" % (tag, li, it["levelRow"]))
            if it.get("textRef"):
                tr = it["textRef"]
                raw = quest_text(r["nativeId"]).get(tr["key"], b"")
                ids = sestring_bnpcname_ids(raw)
                check(ids == tr["bnpcNameIds"], "%s: %s BNpcName refs %s != %s" % (tag, tr["key"], ids, tr["bnpcNameIds"]))
            st = next(s for s in r["steps"] if s["seq"] == it["seq"])
            ks = [k for k in st["kills"] if k["bnpcBaseId"] == it["bnpcBaseId"] and (not it.get("levelRow") or (k.get("eventEnemy") or {}).get("levelRow") == it["levelRow"])]
            check(len(ks) == 1 and ks[0]["bnpcNameId"] == it["bnpcNameId"] and ks[0]["name"] == it["name"],
                  "%s: record kill entry for base %s / Level %s not bound once" % (tag, it["bnpcBaseId"], it.get("levelRow")))
            for o in it.get("observations", []):
                obs_want[o["id"]] = (tag, it["bnpcBaseId"], it["bnpcNameId"], o["position"])
        elif kind == "scene-mapping":
            nm = NPC.get(it["actorId"], {}).get("Column0")
            check(nm == it["actorName"], "%s: ENpcResident %s name %r != %r" % (tag, it["actorId"], nm, it["actorName"]))
            ti = it["todoIndex"]
            check(qr.get("TodoParams[%d].ToDoCompleteSeq" % ti) == it["seq"], "%s: ToDo %d sequence" % (tag, ti))
            locs = [qr.get("TodoParams[%d].ToDoLocation[%d]" % (ti, j)) for j in range(8)]
            check(it["todoLevelRow"] in locs, "%s: ToDo %d locations %s lack %s" % (tag, ti, locs, it["todoLevelRow"]))
            row = LV.get(it["todoLevelRow"])
            check(row is not None and row["Column5"] == it["actorId"], "%s: ToDo Level row %s object is not %s" % (tag, it["todoLevelRow"], it["actorId"]))
            lua = json.loads((ROOT / ("data/story/scenes/%d.json" % q)).read_text("utf-8"))
            sc = {s["scene"]: s for s in lua["scenes"]}
            for n_ in it["scenes"]:
                check(n_ in sc, "%s: Lua scene %d missing" % (tag, n_))
            if it.get("questBattleId"):
                qb = lua["defines"].get("QUESTBATTLE0", {}).get("value")
                check(qb == it["questBattleId"], "%s: QUESTBATTLE0 = %s" % (tag, qb))
                check(any(stp.get("method") == "YesNoQuestBattle" for n_ in it["scenes"] for stp in sc.get(n_, {}).get("steps", [])),
                      "%s: no YesNoQuestBattle in scenes %s" % (tag, it["scenes"]))
            if it.get("emptyScene"):
                check(all(stp.get("method") == "return" for n_ in it["scenes"] for stp in sc.get(n_, {}).get("steps", [])), "%s: scene %s is not an empty handler" % (tag, it["scenes"]))
            if it.get("speakerDisplay"):
                hit = any(it["speakerDisplay"] in (stp.get("text") or "") or stp.get("speaker") == it["speakerDisplay"]
                          for stp in sc.get(it["headScene"], {}).get("steps", []) if stp.get("kind") == "talk")
                check(hit, "%s: scene %d has no talk line with %r" % (tag, it["headScene"], it["speakerDisplay"]))
            for anc in it.get("anchors", []):
                ss = sc.get(anc["scene"], {}).get("steps", [])
                check(any(stp.get("kind") == "talk" and (anc["text"] in (stp.get("text") or "")) for stp in ss), "%s: anchor scene %d lacks %r" % (tag, anc["scene"], anc["text"]))
                check(qr.get("QuestListenerParams[%d].Listener" % anc["listenerIndex"]) == anc["listener"], "%s: anchor listener %d" % (tag, anc["listenerIndex"]))
            st = next(s for s in r["steps"] if s["seq"] == it["seq"])
            hit = [m for m in st["interactions"] if m["actorId"] == it["actorId"] and m["headScene"] == it["headScene"]]
            check(len(hit) == 1 and hit[0]["completesStep"], "%s: record step %d lacks the completing interaction" % (tag, it["seq"]))
        elif kind == "placement":
            nm = NPC.get(it["enpcBaseId"], {}).get("Column0")
            check(nm == it["name"], "%s: ENpcResident %s name %r" % (tag, it["enpcBaseId"], nm))
            role = r[it["role"]]
            check(role["enpcBaseId"] == it["enpcBaseId"] and role["levelRow"] == it["levelRow"] and role["territoryId"] == it["territoryId"],
                  "%s: record %s not placed at %s" % (tag, it["role"], it["levelRow"]))
        elif kind == "issuer-absent":
            check(qr.get("IssuerStart") == it["enpcBaseId"], "%s: IssuerStart %s" % (tag, qr.get("IssuerStart")))
            check(not qr.get("IssuerLocation"), "%s: IssuerLocation %s is set" % (tag, qr.get("IssuerLocation")))
            check(NPC.get(it["enpcBaseId"], {}).get("Column0", None) == "", "%s: ENpcResident %s has a name" % (tag, it["enpcBaseId"]))
            txt = quest_text(r["nativeId"]).get(it["todoKey"], b"").decode("utf-8", "replace")
            check(it["todoText"] in txt, "%s: %s lacks %r" % (tag, it["todoKey"], it["todoText"]))
            sup = QS.get(it["supersededBy"], {})
            check(sup.get("Name") == r["name"] and sup.get("IssuerLocation") and sup.get("PreviousQuest[0]") == qr.get("PreviousQuest[0]"),
                  "%s: %s is not a same-name row with a placed issuer and the same previous quest" % (tag, it["supersededBy"]))
        else:
            check(False, "%s: unknown kind %s" % (tag, kind))
    if a.observations and obs_want:
        seen = set()
        with gzip.open(AKU, "rt", encoding="utf-8") as fh:
            for line in fh:
                if '"id":' not in line[:20]:
                    continue
                o = json.loads(line)
                if o["id"] in obs_want and o.get("objecttype") == "BattleNpc":
                    tag, base, nid, pos = obs_want[o["id"]]
                    ok = int(o["base_id"]) == base and o["nid"] == nid and abs(o["x"] - pos[0]) < 0.05 and abs(o["y"] - pos[1]) < 0.05 and abs(o["z"] - pos[2]) < 0.05
                    if ok:
                        seen.add(o["id"])
        for oid, (tag, base, nid, pos) in obs_want.items():
            check(oid in seen, "%s: AkuTrack observation %s (base %s, name %s at %s) not found" % (tag, oid, base, nid, pos))
    print("checked %d items in %d records%s" % (n, len(recs), " + %d observations" % len(obs_want) if a.observations else ""))
    for f in FAIL:
        print("FAIL", f)
    print("OK" if not FAIL else "FAILED (%d)" % len(FAIL))
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())
