"""E27 rotation-ARC lane: builds data/jobs/spec-rotations/overlays/{arc,brd}.json from the generated base specs.

Read-only on its inputs. Usage: python -I -B -X utf8 tools/job_audit/arc_spec_overlay.py <repo-root> <repo-root>/data/jobs/spec-rotations/overlays
Each edit is tagged in the entry "basis" (e27-arc:<edit>) and listed per bracket in "e27Edits" (ignored by the loader).
Sheet values cited are from data/original-client/progression/ARC.json and data/jobs/generated/{arc,brd}/actions.json (TC 7.3).
"""
import copy, json, os, sys

MAX_LEVEL = 51          # base bracket 50-51 is the last one that starts at or below Lv50
WINDBITE_DOT = "status.target:arc.windbite|風屬性持續傷害"
BARRAGE = "status.self:紛亂箭 present"

def has(entry, prefix):
    return any(w.startswith(prefix) for w in entry["when"])

def tag(entry, edit):
    b = entry.get("basis") or ""
    entry["basis"] = (b + "+" if b else "") + "e27-arc:" + edit

def edit_bracket(b, job, log):
    lv = b["fromLevel"]
    lists = {k: b[k] for k in ("st", "solo", "ogcd", "soloOgcd", "aoe") if b.get(k) is not None}
    for name, entries in lists.items():
        for e in entries:
            if e["do"] == "arc.windbite":
                if not has(e, "status.target:"):
                    e["when"].append(WINDBITE_DOT + " remaining<=3"); tag(e, "E1"); log.add("E1 windbite refresh guard (" + name + ")")
                if not has(e, "target.ttk"):
                    e["when"].append("target.ttk>=18"); tag(e, "E1t"); log.add("E1t windbite ttk>=18 (" + name + ")")
            if e["do"] == "arc.venomous_bite" and not has(e, "target.ttk"):
                e["when"].append("target.ttk>=15"); tag(e, "E12"); log.add("E12 venomous ttk>=15 (" + name + ")")
            if e["do"] == "arc.raging_strikes" and not has(e, "target.ttk"):
                e["when"].append("target.ttk>=20"); tag(e, "E14"); log.add("E14 raging ttk>=20 (" + name + ")")
            for i, w in enumerate(e["when"]):
                # 廣域群射 hits around the target (5 m); the engine's 連珠箭 hits 12 m around the archer (curated/arc.json adaptation).
                if w == "enemies.near.target(5)>=3" and e["do"] in ("arc.quick_nock", "arc.wide_volley"):
                    e["when"][i] = "enemies.near.self(12)>=2" if e["do"] == "arc.quick_nock" else "enemies.near.target(5)>=2"
                    tag(e, "E7"); log.add("E7 area breakpoint 2 (" + e["do"] + ")")
    if b.get("aoeMinTargets") == 3:
        b["aoeMinTargets"] = 2; log.add("E7 aoeMinTargets 3->2")
    # E3: solo list without the proc spender
    solo = b.get("solo")
    if solo and lv >= 2 and not any(e["do"] == "arc.straight_shot" and "proc:hawkseye" in e["when"] for e in solo):
        at = next((i for i, e in enumerate(solo) if e["do"] == "arc.heavy_shot"), len(solo))
        solo.insert(at, {"do": "arc.straight_shot", "when": ["proc:hawkseye"], "basis": "e27-arc:E3", "action": 98})
        log.add("E3 solo straight shot on 鷹眼")
    # E13: solo uses the party oGCD list
    if b.get("soloOgcd") is not None:
        b["soloOgcd"] = None; log.add("E13 soloOgcd -> party ogcd list")
    # E2: 紛亂箭 missing at its unlock bracket
    if lv >= 38 and not any(e["do"] == "arc.barrage" for e in b["ogcd"]):
        at = next((i + 1 for i, e in enumerate(b["ogcd"]) if e["do"] == "arc.raging_strikes"), 0)
        b["ogcd"].insert(at, {"do": "arc.barrage", "when": ["cooldown.ready:arc.barrage"], "basis": "e27-arc:E2", "action": 107})
        log.add("E2 add 紛亂箭")
    # E10: 紛亂箭 spender first
    if lv >= 38:
        for name in ("st", "solo"):
            entries = b.get(name)
            if not entries: continue
            idx = next((i for i, e in enumerate(entries) if e["do"] == "arc.straight_shot" and BARRAGE in e["when"]), None)
            if idx is None:
                entries.insert(0, {"do": "arc.straight_shot", "when": [BARRAGE], "basis": "e27-arc:E10", "action": 98})
            elif idx != 0:
                e = entries.pop(idx); tag(e, "E10"); entries.insert(0, e)
            log.add("E10 紛亂箭 straight shot first (" + name + ")")
        aoe = b["aoe"]
        idx = next((i for i, e in enumerate(aoe) if e["do"] == "arc.straight_shot" and BARRAGE in e["when"]), None)
        e = aoe.pop(idx) if idx is not None else {"do": "arc.straight_shot", "when": [BARRAGE], "basis": "e27-arc:E10", "action": 98}
        tag(e, "E10")
        aoe.insert(0, e)
        aoe.insert(0, {"do": "arc.wide_volley", "when": [BARRAGE, "enemies.near.target(5)>=3"], "basis": "e27-arc:E10", "action": 36974})
        log.add("E10 aoe: 紛亂箭 廣域群射 at >=3, else 直線射擊")
    if job == "BRD":
        # E4: 死亡箭雨 (117, Lv45, quest 66624) before 失血箭 at >=2 targets in 8 m
        if lv >= 45 and not any(e["do"] == "brd.rain_of_death" for e in b["ogcd"]):
            at = next((i for i, e in enumerate(b["ogcd"]) if e["do"] == "arc.bloodletter"), len(b["ogcd"]))
            b["ogcd"].insert(at, {"do": "brd.rain_of_death", "when": ["enemies.near.target(8)>=2"], "basis": "e27-arc:E4", "action": 117, "questLock": 66624})
            log.add("E4 add 死亡箭雨")
        # E5: one song at a time (recast 120 s, duration 45 s -> the other song's recast <= 75 s means it has ended)
        for e in b["ogcd"]:
            other = {"brd.armys_paeon": "brd.mages_ballad", "brd.mages_ballad": "brd.armys_paeon"}.get(e["do"])
            if other and lv >= 40 and not has(e, "cooldown.remaining:" + other):
                e["when"].append("cooldown.remaining:" + other + "<=75"); tag(e, "E5"); log.add("E5 song guard " + e["do"])

def main(root, out):
    os.makedirs(out, exist_ok=True)
    for abbr in ("arc", "brd"):
        base = json.load(open(os.path.join(root, "data/jobs/spec-rotations", abbr + ".json"), encoding="utf-8"))
        brackets = []
        for b in base["brackets"]:
            if b["fromLevel"] > MAX_LEVEL: break
            nb = copy.deepcopy(b); log = set()
            edit_bracket(nb, base["job"], log)
            nb["source"] = (nb.get("source") or "") + " + e27 rotation-ARC overlay"
            nb["e27Edits"] = sorted(log)
            brackets.append(nb)
        doc = {"schemaVersion": 1, "job": base["job"], "rule": base.get("rule"),
               "note": "E27 rotation-ARC overlay (built by tools/job_audit/arc_spec_overlay.py) over the generated spec Lv1-51; "
                       "replaces the base brackets it covers when ArcherSpecOverlay.Apply is hooked into JobData.Apply. Edits E1-E14: work/e27/lanes/rotation-ARC/STATUS.md.",
               "brackets": brackets}
        with open(os.path.join(out, abbr + ".json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(doc, f, ensure_ascii=False, indent=1); f.write("\n")
        print(abbr, len(brackets), "brackets")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
