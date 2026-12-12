"""Checker for data/original-client/quests/e28-xdef-sb-4 (Stormblood main story slice 4 of 4 (x-sb-4 slicing), 40 quests 68498 .. 68721).

Usage: python -I -B -X utf8 check.py [repo root]          (read-only; prints problems, exit 1 when any)
Importable: run(root, qdir=None) -> (problems, notes).

What it checks (engineering data only; nothing here was seen in the client):
  * the slice is exactly chain positions 123-162 of data/story/msq/chain.json (Stormblood, 162 quests), one definition and one scene map each;
  * names, levels, previous quests, issuer/receiver ids and names equal the projection data/story/quests/quests/<id>.json (installed TC sheets);
  * every sheet sequence has exactly one step, steps carry the sheet todos, journal text, NPC placements, EObj/area rows, kills, scenes;
  * kill targets: a bound name must be a BNpcName text taken from the quest's own text macro (nameStatus bound-text-macro), never invented;
  * every NPC claim `npcTable.status == ok` is re-verified against data/original-client/npcs/<territory>.json when that file exists;
  * scene dispatch: scene numbers exist in the decoded script data/story/scenes/<id>.json; pinned = structure | join | order-exact | reference,
    order-dp is never pinned and every unpinned interaction has a scene-pin-open item;
  * capabilities are known tokens, closedCapabilities == capabilities - served set, every token has a basis;
  * definition.open is consistent (count, known kinds) and complete == (no open items);
  * register.json agrees with the files; the folder is inert (nothing under src/ or work/original-client-run names it);
  * no absolute user path or private data in the files.
"""
import json
import os
import re
import sys

LANE = "xdef-sb-4"
REL = "data/original-client/quests/e28-xdef-sb-4"
FIRST, LAST, COUNT = 68498, 68721, 40
POS_FIRST, POS_LAST = 123, 162
PINNED = {"structure", "join", "order-exact", "reference"}
KNOWN_CAPS = {"cutscene", "scene-zone-move", "hand-over", "guild-join", "eobj-interact", "event-enemies", "event-npc", "quest-battle", "instance-duty",
              "emote", "equip-objective"}
OPEN_KINDS = {"scene-pin-open", "npc-not-placed", "eobj-not-placed", "quest-battle-data", "kill-name-open", "kill-target-open", "hand-over-item",
              "scene-none", "scene-unused", "hook-order-violation"}
NPC_STATUS = {"ok", "no-territory", "no-npc-table", "not-in-table", "placed-not-gated-for-quest", "no-area-row"}
EOBJ_STATUS = {"ok", "ok-area-by-base", "base-present-other-instance", "not-in-table", "no-npc-table"}
KILL_STATUS = {"bound-text-macro", "bound-reference-binding", "bound-reference-observation", "candidate-unique-text-name", "ambiguous", "unresolved"}


PATHRE = re.compile(r"[A-Za-z]:[\\/]|[\\/]Users[\\/]|[\\/]home[\\/]")


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def table_rows(root, terr, _c={}):
    k = (root, terr)
    if k not in _c:
        p = os.path.join(root, "data", "original-client", "npcs", "%d.json" % terr)
        ov = os.environ.get("E28_NPC_OVERLAY")   # optional: a tree holding data/original-client/npcs (e.g. the blk-npcs-hw patch applied in scratch)
        if ov and os.path.isfile(os.path.join(ov, "data", "original-client", "npcs", "%d.json" % terr)):
            p = os.path.join(ov, "data", "original-client", "npcs", "%d.json" % terr)
        if os.path.isfile(p):
            d = load(p)
            _c[k] = ({(n["enpcBaseId"], n.get("instanceId")): n for n in d.get("npcs", [])},
                     {(e["eobjBaseId"], e.get("instanceId")) for e in d.get("eobjs", [])})
        else:
            _c[k] = None
    return _c[k]


def served_ids(root, _c={}):
    if root not in _c:
        p = os.path.join(root, "data", "territories", "served-index.json")
        _c[root] = None
        if os.path.isfile(p):
            ts = load(p)["territories"]
            _c[root] = {e["territoryId"] for e in ts.values() if isinstance(e.get("served"), str)}
    return _c[root]


def run(root, qdir=None):
    root = os.path.abspath(root)
    qdir = qdir or os.path.join(root, *REL.split("/"))
    P, N = [], []

    def bad(q, msg):
        P.append("%s: %s" % (q, msg))

    chain = load(os.path.join(root, "data", "story", "msq", "chain.json"))
    hw = [q["id"] for q in chain["quests"] if q["expansion"] == "紅蓮解放者"]
    if len(hw) != 162:
        bad("chain", "expected 162 Stormblood quests, found %d" % len(hw))
    ids = hw[POS_FIRST - 1:POS_LAST]
    if not ids or ids[0] != FIRST or ids[-1] != LAST or len(ids) != COUNT:
        bad("chain", "slice 4 of the chain is not %d..%d x %d (got %s..%s x %d)" % (FIRST, LAST, COUNT, ids[:1], ids[-1:], len(ids)))
    reg_p = os.path.join(qdir, "register.json")
    if not os.path.isfile(reg_p):
        return ["register.json missing"], N
    reg = load(reg_p)
    if reg.get("lane") != LANE:
        bad("register", "lane %r" % reg.get("lane"))
    if [q["id"] for q in reg["quests"]] != ids:
        bad("register", "quest list differs from the chain slice")
    if reg["slice"]["ids"] != ids:
        bad("register", "slice.ids differs from the chain slice")
    served = set(reg.get("servedCapabilities", []))
    if not served:
        bad("register", "servedCapabilities empty")
    files = sorted(f for f in os.listdir(qdir) if re.fullmatch(r"\d+\.json", f))
    if [int(f[:-5]) for f in files] != ids:
        bad("folder", "definition files %s differ from the slice" % (files[:3],))
    sdir = os.path.join(qdir, "scenes")
    if not os.path.isdir(sdir) or sorted(os.listdir(sdir)) != sorted("%d.json" % i for i in ids):
        bad("folder", "scenes/ must hold exactly one map per quest")
    spawn_note = 0
    total_open = 0
    complete = 0
    for qid in ids:
        fp = os.path.join(qdir, "%d.json" % qid)
        if not os.path.isfile(fp):
            continue
        d = load(fp)
        proj = load(os.path.join(root, "data", "story", "quests", "quests", "%d.json" % qid))
        lua = load(os.path.join(root, "data", "story", "scenes", "%d.json" % qid))
        q = qid
        if d.get("schema") != "e28-xdef-sb-4-quest/1" or d.get("lane") != LANE or d.get("questId") != qid:
            bad(q, "schema/lane/questId")
        if d["name"] != proj["name"] or d["nativeId"] != proj["nativeId"] or d["level"] != proj["requirements"]["classJobLevel"]:
            bad(q, "name/nativeId/level differ from the projection")
        if d["requirements"]["previous"] != [p["id"] for p in proj["requirements"]["previousQuests"]]:
            bad(q, "previous quests differ from the projection")
        pos = ids.index(qid) + POS_FIRST
        if d["chain"]["position"] != pos or d["chain"]["of"] != 162:
            bad(q, "chain position %s != %d" % (d["chain"]["position"], pos))
        # previous inside the slice must be the preceding station
        if qid != FIRST and d["requirements"]["previous"] != [ids[ids.index(qid) - 1]]:
            bad(q, "previous is not the preceding station")
        for who, key in (("issuer", "issuer"), ("receiver", "target")):
            if d[who]["enpcBaseId"] != proj[key]["id"] or d[who]["name"] != proj[key]["name"]:
                bad(q, "%s differs from the projection" % who)
        # steps = sheet sequences
        seqs = sorted({t["completesSeq"] for t in proj["objectives"]["todos"]} | {0}, key=lambda v: (v == 255, v))
        if [s["seq"] for s in d["steps"]] != seqs:
            bad(q, "step sequences %s != sheet %s" % ([s["seq"] for s in d["steps"]], seqs))
        todo_by_idx = {t["index"]: t for t in proj["objectives"]["todos"]}
        got = sorted(t["index"] for s in d["steps"] for t in s["todos"])
        if got != sorted(todo_by_idx):
            bad(q, "todos %s != sheet %s" % (got, sorted(todo_by_idx)))
        for s in d["steps"]:
            for t in s["todos"]:
                if todo_by_idx.get(t["index"], {}).get("text") != t["text"] or todo_by_idx[t["index"]]["qty"] != t["qty"]:
                    bad(q, "todo %s text/qty differ" % t["index"])
            jrow = {j["key"]: j["text"] for j in proj["text"]["journal"]}
            if s.get("journalText") != jrow.get(s.get("journalKey")):
                bad(q, "seq %s journalText differs from the sheet row %s" % (s["seq"], s.get("journalKey")))
            if {j["key"]: j["text"] for j in d["journal"]["rows"]} != jrow:
                bad(q, "journal rows differ from the projection")
            for r in s["targetEnpc"]:
                st = r["npcTable"]["status"]
                if st not in NPC_STATUS:
                    bad(q, "seq %s %s npcTable status %r" % (s["seq"], r["name"], st))
                if st == "ok":
                    tb = table_rows(root, r["npcTable"]["territory"])
                    if tb is None:
                        N.append("%d seq %s %s: npc table %s not present in this tree (claim unverified)" % (q, s["seq"], r["name"], r["npcTable"]["territory"]))
                    else:
                        hit = [k for k in tb[0] if k[0] == r["enpcBaseId"] and (r.get("levelRow") is None or k[1] == r["levelRow"])]
                        if not hit:
                            bad(q, "seq %s %s claimed ok but absent from npcs/%s.json" % (s["seq"], r["name"], r["npcTable"]["territory"]))
                if r.get("role") == "area-target" and st == "ok":
                    tb = table_rows(root, r["npcTable"]["territory"])
                    if tb is not None:
                        have = {k[1] for k in tb[0] if k[0] == r["enpcBaseId"]}
                        miss = [i["instanceId"] for i in r["npcTable"].get("instances", []) if i["instanceId"] not in have]
                        if miss or not r["npcTable"].get("instances") or "INFERRED" not in r["npcTable"].get("match", ""):
                            bad(q, "area-target %s: matched instances %s not in the table or match not labelled INFERRED" % (r["name"], miss))
                if r.get("role") != "area-target" and r.get("levelRow") is not None and r["name"] != next(
                        (a["name"] for tt in proj["objectives"]["todos"] for a in tt["targets"] if a["id"] == r["enpcBaseId"]), r["name"]):
                    bad(q, "NPC name differs from the projection")
            for e_ in s["targetEobj"]:
                if len(e_["npcTable"]) != len(e_["levelRows"]):
                    bad(q, "seq %s EObj %s: npcTable rows %d != level rows %d" % (s["seq"], e_["eobjId"], len(e_["npcTable"]), len(e_["levelRows"])))
                for lr_, pr_ in zip(e_["levelRows"], e_["npcTable"]):
                    if pr_["status"] not in EOBJ_STATUS:
                        bad(q, "seq %s EObj %s status %r" % (s["seq"], e_["eobjId"], pr_["status"]))
                    elif pr_["status"] in ("ok", "ok-area-by-base"):
                        tb = table_rows(root, pr_["territory"])
                        if tb is not None and not any(b_ == e_["eobjId"] and (pr_["status"] == "ok-area-by-base" or i_ == lr_["levelRow"]) for b_, i_ in tb[1]):
                            bad(q, "seq %s EObj %s claimed %s but absent from npcs/%s.json" % (s["seq"], e_["eobjId"], pr_["status"], pr_["territory"]))
                        if pr_["status"] == "ok-area-by-base" and ("INFERRED" not in pr_.get("match", "") or lr_["levelType"] != 51):
                            bad(q, "seq %s EObj %s: ok-area-by-base needs a type-51 row and an INFERRED label" % (s["seq"], e_["eobjId"]))
                    elif not any(o["kind"] == "eobj-not-placed" and o.get("eobjBaseId") == e_["eobjId"] and o.get("levelRow") == lr_["levelRow"] for o in d["definition"]["open"]):
                        bad(q, "seq %s EObj %s (%s) has no eobj-not-placed item" % (s["seq"], e_["eobjId"], pr_["status"]))
            rcv = d["receiver"]["npcTable"]
            if rcv["status"] not in NPC_STATUS | EOBJ_STATUS:
                bad(q, "receiver npcTable status %r" % rcv["status"])
            elif rcv["status"] not in ("ok", "ok-area-by-base") and not any(o["kind"] == "npc-not-placed" and o.get("enpcBaseId") == d["receiver"]["enpcBaseId"] for o in d["definition"]["open"]):
                bad(q, "receiver %s (%s) has no npc-not-placed item" % (d["receiver"]["name"], rcv["status"]))
            for k in s["kills"]:
                if k["nameStatus"] not in KILL_STATUS:
                    bad(q, "kill nameStatus %r" % k["nameStatus"])
                if k["nameStatus"] == "bound-text-macro":
                    if len(k["names"]) != 1 or not k["names"][0]["name"] or k["names"][0]["bnpcNameId"] is None:
                        bad(q, "bound kill without exactly one BNpcName")
                    elif k["names"][0]["name"] not in "".join(x.get("text", "") for x in proj["text"]["todo"] + proj["text"]["journal"]) and not any(
                            m.get("name") == k["names"][0]["name"] for t in s["todos"] for m in t["textMacros"]):
                        bad(q, "bound kill name %r not found in the quest's own todo macros" % k["names"][0]["name"])
                elif not any(o["kind"] in ("kill-name-open",) and o.get("bnpcBaseId") == k["bnpcBaseId"] for o in d["definition"]["open"]):
                    bad(q, "unbound kill base %s has no kill-name-open item" % k["bnpcBaseId"])
            for it in s["interactions"]:
                if it["confidence"] not in PINNED | {"order-dp", "none"}:
                    bad(q, "confidence %r" % it["confidence"])
                if it["pinned"] != (it["confidence"] in PINNED):
                    bad(q, "pinned flag inconsistent for seq %s %s" % (s["seq"], it["actorName"]))
                nums = {x["scene"] for x in lua["scenes"]}
                for sc in it["scenes"]:
                    if sc not in nums:
                        bad(q, "scene %s not in the decoded script" % sc)
                if not it["pinned"] and not any(o["kind"] == "scene-pin-open" and o.get("sequence") == s["seq"] and o.get("actorId") == it["actorId"]
                                                for o in d["definition"]["open"]):
                    bad(q, "unpinned interaction seq %s %s has no scene-pin-open item" % (s["seq"], it["actorName"]))
        # scene map file
        smp = os.path.join(sdir, "%d.json" % qid)
        if not os.path.isfile(smp):
            bad(q, "scene map missing")
            continue
        sm = load(smp)
        if sm.get("schema") != "original-client-quest-scenes/1" or sm.get("questId") != qid:
            bad(q, "scene map schema/questId")
        n_pin_def = sum(len(s["interactions"]) for s in d["steps"])
        if n_pin_def != len(sm["interactions"]):
            bad(q, "interactions in definition %d != scene map %d" % (n_pin_def, len(sm["interactions"])))
        # capabilities
        caps = set(d["capabilities"])
        if not caps <= KNOWN_CAPS:
            bad(q, "unknown capability token %s" % sorted(caps - KNOWN_CAPS))
        if sorted(caps - served) != d["closedCapabilities"]:
            bad(q, "closedCapabilities != capabilities - served")
        if set(d.get("capabilityBasis", {})) != caps:
            bad(q, "capabilityBasis keys %s != capabilities %s" % (sorted(d.get("capabilityBasis", {})), sorted(caps)))
        if proj["content"]["instanceContent"] and "instance-duty" not in caps:
            bad(q, "instance content without instance-duty token")
        if proj["content"]["questBattles"] and "quest-battle" not in caps:
            bad(q, "quest battle without quest-battle token")
        if any(t["text"].startswith("將〔") and "交給" in t["text"] for t in proj["objectives"]["todos"]) and "hand-over" not in caps:
            bad(q, "deliver-item todo without hand-over token")
        ic = {i["cfcId"] for i in proj["content"]["instanceContent"]}
        if ic != {i["cfcId"] for i in d["instances"]["instanceContent"]}:
            bad(q, "instance cfc ids differ from the projection")
        qb = {b["questBattleId"] for b in proj["content"]["questBattles"]}
        if qb != {b["questBattleId"] for b in d["instances"]["questBattles"]}:
            bad(q, "quest battle ids differ from the projection")
        for b in d["instances"]["questBattles"]:
            if not isinstance(b.get("contentFinder"), list):
                bad(q, "quest battle %s without contentFinder list (empty only when the sheet has no ContentType 7 row)" % b["questBattleId"])
            if not b["territoryIds"]:
                bad(q, "quest battle %s without territory" % b["questBattleId"])
        # open list
        o = d["definition"]
        if o["openCount"] != len(o["open"]) or o["complete"] != (not o["open"]):
            bad(q, "definition.open count/complete inconsistent")
        for it in o["open"]:
            if it["kind"] not in OPEN_KINDS:
                bad(q, "unknown open kind %r" % it["kind"])
        kinds_o = [it["kind"] for it in o["open"]]
        if kinds_o.count("scene-none") != len(d["sceneDispatch"]["noScene"]):
            bad(q, "noScene rows %d != scene-none items %d" % (len(d["sceneDispatch"]["noScene"]), kinds_o.count("scene-none")))
        unused = [u for u in d["sceneDispatch"]["unusedScenes"] if u["role"] != "empty-handler"]
        if kinds_o.count("scene-unused") != len(unused):
            bad(q, "unused scenes %d != scene-unused items %d" % (len(unused), kinds_o.count("scene-unused")))
        if kinds_o.count("hook-order-violation") != len(d["sceneDispatch"]["crossCheck"]["violations"]):
            bad(q, "hook order violations != hook-order-violation items")
        total_open += len(o["open"])
        complete += 1 if not o["open"] else 0
        # zone gates: every territory outside the served index has a gate, and only those
        sidx = served_ids(root)
        if sidx is not None:
            ns = sorted(t for t in d["territories"]["all"] if t not in sidx)
            if ns != d["territories"]["notServed"] or ns != sorted(g["territoryId"] for g in o["gates"]) or o.get("gateCount") != len(o["gates"]):
                bad(q, "zone gates %s do not match territories not in served-index.json %s" % (sorted(g["territoryId"] for g in o["gates"]), ns))
        for t in d["territories"]["all"]:
            if t not in d["territories"]["withoutNpcTable"] and table_rows(root, t) is None:
                N.append("%d: npc table for territory %d not in this tree (overlay claim unverified)" % (q, t))
        if d["e28"].get("registered") is not False:
            bad(q, "definition must not claim registration")
        for extra in (fp, os.path.join(sdir, "%d.json" % qid)):
            if os.path.isfile(extra) and PATHRE.search(open(extra, encoding="utf-8").read()):
                bad(q, "absolute local path in %s" % os.path.basename(extra))
    if PATHRE.search(open(reg_p, encoding="utf-8").read()):
        bad("register", "absolute local path")
    # register consistency
    rt = reg["totals"]
    if rt["quests"] != len(ids) or rt["definitionComplete"] != complete or rt["openItems"] != total_open:
        bad("register", "totals %s != files (complete %d, open %d)" % (rt, complete, total_open))
    for e in reg["quests"]:
        fp = os.path.join(qdir, "%d.json" % e["id"])
        if os.path.isfile(fp):
            d = load(fp)
            if e["openCount"] != d["definition"]["openCount"] or e["capabilities"] != d["capabilities"]:
                bad("register", "row %d differs from its file" % e["id"])
    for k in ("registered", "enabled", "live"):
        if reg.get(k) is not False:
            bad("register", "%s must be false" % k)
    # inert: nothing may load the folder
    for sub in ("src", os.path.join("work", "original-client-run")):
        base = os.path.join(root, sub)
        for dp, dn, fn in os.walk(base):
            dn[:] = [x for x in dn if x not in ("bin", "obj", "game", "state", "__pycache__", "node_modules")]
            for f in fn:
                if f.endswith((".cs", ".py")):
                    try:
                        if "e28-xdef-sb-4" in open(os.path.join(dp, f), encoding="utf-8", errors="ignore").read():
                            bad("inert", "%s names the lane folder" % os.path.join(dp, f))
                    except OSError:
                        pass
    N.append("complete %d / %d, open items %d" % (complete, len(ids), total_open))
    return P, N


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    root = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    problems, notes = run(root, here if os.path.isfile(os.path.join(here, "register.json")) else None)
    for n in notes:
        print("note:", n)
    for p in problems:
        print("PROBLEM:", p)
    print("%d problems" % len(problems))
    sys.exit(1 if problems else 0)
