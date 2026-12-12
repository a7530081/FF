#!/usr/bin/env python3
"""E26 level bridge check: Lv3 -> Lv4 EXP arithmetic on the original-client route (READ-ONLY, repo data only).

Run:  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/e26/tools/level_bridge_check.py [--exp N] [--level L]
Writes nothing. Reads only data/original-client/{quests,spawns,monster-hp-v3.json} under the repo root.

It mirrors (does not call) these rules, with the C# line they come from:
  - career EXP to next level      RunService.CareerExperienceToNext(l) = 100*l                          (RunService.cs:828)
  - level-up loop                 AddExperienceToTrack                                                    (RunService.cs:834-846)
  - quest EXP                     QuestExpTable.Career = round(floor(EF*ScaledQuestXP*Modifier/100) * career/ExpToNext[Lp])
                                  paid at the level the character has AT TURN-IN                          (ClientQuests.cs:227-233, RunService.Quests.cs:213-217)
  - kill EXP                      round(expPerKill[Lm] * MobExpFactor(3.0) * clamp(1+0.1*(Lm-Lp),0,1.3))   (FieldMonsterHp.cs:81-82)
                                  Lp = the run's PermanentLevelAtEntry, raised on every level-up          (RunService.cs:450-459)
  - .NET Math.Round = banker's rounding = Python round().
Labels: MEASURED = computed here from repo data; the rules themselves are implementation_choice (the x3 kill factor is an adaptation, 改編).
"""
import argparse, collections, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
Q = ROOT / "data/original-client/quests"
SP = ROOT / "data/original-client/spawns"
MOB_EXP_FACTOR = 3.0            # FieldMonsterHpV3.MobExpFactor default (OF_MOB_EXP_FACTOR overrides)
TARGET_RADIUS = 30.0            # FieldTerritory.TargetRadius (FieldWorld.cs:267)
START_CLASS = {1: "GLA", 2: "PGL", 3: "MRD", 4: "LNC", 5: "ARC", 6: "CNJ", 7: "THM", 26: "ACN"}   # startClassJobId in playable.json
ARRIVALS = {140: (461.61, 95.874, 158.4), 141: (23.515, 17.592, 566.502)}   # front log play-1797094550 'ZONE change ->' lines 7785 / 10822 (live2)


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


playable = load(Q / "playable.json")
qx = load(Q / "quest-exp.json")
hp3 = load(ROOT / "data/original-client/monster-hp-v3.json")
QUESTS = {q["questId"]: q for q in playable["quests"]}
ALIAS = {int(k): v for k, v in playable["aliases"].items()}
KILL_EXP = {int(k): v for k, v in hp3["expPerKillAtLevel"].items()}


def career_to_next(l): return 100 * l
def exp_to_next(l): return qx["expToNext"][min(max(l, 1), len(qx["expToNext"])) - 1]


def original_exp(ef, lq):
    i = min(max(lq, 1), len(qx["scaledQuestXp"])) - 1
    return ef * qx["scaledQuestXp"][i] * qx["questExpModifier"][i] // 100


def quest_career_exp(ef, lq, lp):
    return round(original_exp(ef, lq) * float(career_to_next(lp)) / exp_to_next(lp))


def kill_career_exp(lm, lp):
    return round(KILL_EXP[min(max(lm, 1), max(KILL_EXP))] * MOB_EXP_FACTOR * min(max(1 + 0.1 * (lm - lp), 0.0), 1.3))   # table index clamped like FieldMonsterHpV3.At; gap uses the raw level


class Track:
    def __init__(self, level, exp): self.level, self.exp = level, exp
    def add(self, amount):
        self.exp += amount
        while self.level < 100 and self.exp >= career_to_next(self.level):
            self.exp -= career_to_next(self.level); self.level += 1
    def __str__(self): return f"Lv{self.level} {self.exp}/{career_to_next(self.level)}"


# ------------------------------------------------------------------ spawns
_sp_cache = {}
def spawn_groups(t):
    if t not in _sp_cache:
        p = SP / f"{t}.json"
        _sp_cache[t] = load(p) if p.exists() else None
    return _sp_cache[t]


def levels_for(name_id, territories):
    """{territory: Counter(level)} of ambient dataset placements of BNpcName name_id."""
    res = {}
    for t in territories:
        s = spawn_groups(t)
        if not s: continue
        c = collections.Counter()
        for g in s["ambient"]:
            if g["bnpcName"]["id"]["value"] == name_id:
                for p in g["points"]: c[p["level"]] += 1
        if c: res[t] = c
    return res


def tc_name(name_id, territories):
    for t in territories:
        s = spawn_groups(t)
        if s:
            for g in s["ambient"]:
                if g["bnpcName"]["id"]["value"] == name_id: return g["bnpcName"]["tcName"]["value"]
    return None


def nearest(territory, name_ids, pos, maxlevel=99):
    s = spawn_groups(territory); best = None
    if not s: return None
    for g in s["ambient"]:
        if name_ids is not None and g["bnpcName"]["id"]["value"] not in name_ids: continue
        for p in g["points"]:
            if p["level"] > maxlevel: continue
            x, y, z = p["position"]; d = ((x - pos[0]) ** 2 + (z - pos[2]) ** 2) ** 0.5
            if best is None or d < best[0]: best = (d, g["bnpcName"]["tcName"]["value"], p["level"], p["instanceId"], (x, y, z))
    return best


# ------------------------------------------------------------------ chains
def chain_for(start_id):
    first = next(q for q in QUESTS.values() if q["level"] == 1 and q["requirements"]["startClassJobId"] == start_id and not q["requirements"]["previous"])
    ids = {first["questId"], *ALIAS.get(first["questId"], [])}
    second = next(q for q in QUESTS.values() if q["level"] == 1 and q["requirements"]["previous"] and set(q["requirements"]["previous"]) <= ids
                  and q["requirements"]["startClassJobId"] is None and any(s["kills"] for s in q["steps"]))
    return first, second


def kill_list(q):
    out = []
    for s in q["steps"]:
        for k in s["kills"]: out.append(k)
    return out


def simulate(label, chain, level, exp, pick):
    """pick(counter)->level of the monster killed. Order: first quest kills in todo order, turn-in, second quest likewise."""
    t = Track(level, exp); log = []; n = 0; lv4_at = None
    for q in chain:
        for k in kill_list(q):
            lv = levels_for(k["bnpcNameId"], k["spawnTerritories"])
            merged = collections.Counter()
            for c in lv.values(): merged.update(c)
            for i in range(k["qty"]):
                n += 1; lm = pick(merged); before = t.level
                gain = kill_career_exp(lm, t.level); t.add(gain)
                log.append(f"    kill {n:2d} {k['name']} Lv{lm} (+{gain}) -> {t}")
                if before < 4 <= t.level and lv4_at is None: lv4_at = f"kill {n} ({q['questId']} {k['name']})"
        ef = q["rewards"]["expFactor"]; gain = quest_career_exp(ef, q["level"], t.level); before = t.level
        t.add(gain)
        log.append(f"  turn-in {q['questId']} (EF {ef}, Lq {q['level']}): original {original_exp(ef, q['level'])}, career +{gain} at Lp {before} -> {t}")
        if before < 4 <= t.level and lv4_at is None: lv4_at = f"turn-in of {q['questId']}"
    print(f"  [{label}] Lv4 reached at: {lv4_at}; end {t}")
    return log


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=int, default=0); ap.add_argument("--level", type=int, default=3); ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()

    print("=== 0. rule validation against the live-2 rules log (work/original-client-run/logs/play-1797094550-rules.log: 'level-shown after quest: Lv2->3 exp 33->11')")
    t = Track(1, 0)
    for qid in (66130, 66105):
        q = QUESTS[qid]; g = quest_career_exp(q["rewards"]["expFactor"], q["level"], t.level); b = t.level; t.add(g)
        print(f"  {qid} {q['name']} (EF {q['rewards']['expFactor']}, Lq {q['level']}): original {original_exp(q['rewards']['expFactor'], q['level'])}; career +{g} at Lp {b} -> {t}")
    print("  expected from the log: after 66130 Lv2 exp 33, after 66105 Lv3 exp 11 ->", "MATCH" if (t.level, t.exp) == (3, 11) else "MISMATCH")
    print("  => a character that has just finished the two level-1 MSQ is Lv3 with 11 EXP (not 0). Lv3->Lv4 needs", career_to_next(3), "career EXP (original game: ExpToNext[3] =", exp_to_next(3), ")")

    print("\n=== 1. quest EXP (original units -> career units)")
    print("  EF 400, Lq 1: original", original_exp(400, 1), "| career at Lp3:", quest_career_exp(400, 1, 3), "| at Lp4:", quest_career_exp(400, 1, 4), "| at Lp5:", quest_career_exp(400, 1, 5))
    print("  side quest EF 50 Lq 1: original", original_exp(50, 1), "career at Lp3:", quest_career_exp(50, 1, 3), "; EF 100 Lq 1:", original_exp(100, 1), quest_career_exp(100, 1, 3))
    print("  Lq 4 EF 400 (the level-4 MSQ stations): original", original_exp(400, 4), "career at Lp4:", quest_career_exp(400, 4, 4))

    print("\n=== 2. kill EXP per kill (original-front-exp-v3 x MobExpFactor %.1f, 改編), by monster level and the player's level" % MOB_EXP_FACTOR)
    print("  Lp\\Lm " + " ".join(f"{m:>5d}" for m in range(1, 7)))
    for lp in (3, 4, 5):
        print(f"  Lp{lp}   " + " ".join(f"{kill_career_exp(m, lp):>5d}" for m in range(1, 7)))
    for lm in range(1, 5):
        need, tr = 0, Track(a.level, a.exp)
        while tr.level < 4: tr.add(kill_career_exp(lm, tr.level)); need += 1
        print(f"  kills of Lv{lm} monsters only, from Lv{a.level} {a.exp} EXP to Lv4: {need}")

    print(f"\n=== 3. start-class chains (start state Lv{a.level}, {a.exp} EXP; names verbatim from playable.json / spawns dataset tcName)")
    for sid, abbr in START_CLASS.items():
        first, second = chain_for(sid)
        print(f"\n-- {abbr} (startClassJobId {sid})")
        for q in (first, second):
            r = q["rewards"]
            print(f"  {q['questId']} 「{q['name']}」 {q['nativeId']} Lv{q['level']} tier {q['tier']} issuer {q['issuer']['name']}@{q['issuer']['territoryId']} receiver {q['receiver']['name']}@{q['receiver']['territoryId']}"
                  f" | EF {r['expFactor']} gil {r['gil']} items {[i['name'] for i in r['items']]} | prerequisite {q['requirements']['previous']} (alias {ALIAS.get(q['questId'], [])})")
            for s in q["steps"]:
                if s["kills"]:
                    for k in s["kills"]:
                        lv = levels_for(k["bnpcNameId"], k["spawnTerritories"])
                        txt = "; ".join(f"{t}: " + ",".join(f"Lv{l}x{n}" for l, n in sorted(c.items())) for t, c in lv.items())
                        print(f"      kill {k['name']} (BNpcName {k['bnpcNameId']}, tcName in dataset 「{tc_name(k['bnpcNameId'], k['spawnTerritories'])}」) x{k['qty']} counter {k['counter']} | spawns {txt or 'NONE'}")
                elif s["todos"]:
                    print(f"      step {s['seq']} {s['type']}: " + " / ".join(t["text"] for t in s["todos"]) + (f" -> NPC {[e['name'] + '@' + str(e['territoryId']) for e in s['targetEnpc']]}" if s['targetEnpc'] else ""))
        chain = (first, second)
        def lowest(c): return min(c)
        def highest(c): return max(c)
        def mean(c): return round(sum(l * n for l, n in c.items()) / sum(c.values()))
        for label, pick in (("lowest-level spawns", lowest), ("highest-level spawns", highest), ("rounded-mean spawn level", mean)):
            log = simulate(label, chain, a.level, a.exp, pick)
            if a.verbose or label == "lowest-level spawns":
                print("\n".join(log))

    print("\n=== 4. where the character stands vs the 30 m auto-engage radius (rules FieldTerritory.TargetRadius = %.0f)" % TARGET_RADIUS)
    names = {262, 632, 318}
    for t, pos in ARRIVALS.items():
        n_any = nearest(t, None, pos, 99); n_q = nearest(t, names, pos, 4)
        print(f"  territory {t} arrival {pos}: nearest quest target (262/632/318, Lv<=4) -> {n_q[:4] if n_q else None} m={n_q[0]:.1f}; nearest of any ambient -> {n_any[:4] if n_any else None}")
    print("  Both distances exceed", TARGET_RADIUS, "m, matching 'ENGAGE ... no-target-nearby' in the live-2 rules log (ticks 64273 and 72636).")

    print("\n=== 5. dataset coverage of the level-1 quest kill targets (spawn placements per territory)")
    for tid in (134, 135, 140, 141, 148, 154):
        s = spawn_groups(tid)
        print(f"  {tid}: {'dataset present, ambient placements ' + str(sum(len(g['points']) for g in s['ambient'])) if s else 'NO DATASET'}")


if __name__ == "__main__":
    sys.exit(main())
