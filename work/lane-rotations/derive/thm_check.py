"""Special check: THM Lv1-15 casts and seconds per at-level field monster, from the sheet numbers.

Uses the derived THM policy (derive-out/THM.json) in the solo simulator, fresh state (full MP, no
aspect) for the first mob, and the 5-mob chain average.  Damage per potency from derive.dmg_per_potency
(naked + tribe +2, weapon only).  Variants: starter weapon (風化咒杖 WD 8, T1 Item 2055) and best THM
weapon with EquipLevel <= L (T1 Item sheet), mob HP = Mappy mode (T3) and x1.5 (sensitivity).
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from derive import *
from sim import Sim, Policy
from blm import BLM

d = json.load(open(os.path.join(HERE, "derive-out", "THM.json"), encoding="utf-8"))
rows = []
for L in range(1, 16):
    b = next(x for x in d["brackets"] if x["level_min"] <= L <= x["level_max"])
    pl = b["solo_st_priority"] or b["st_priority"]
    G = [{"action_id": e["action_id"], "cond": [] if e["condition"] == "true" else e["condition"].split(" && ")} for e in pl]
    ol = b["solo_ogcd_priority"] or b["ogcd_priority"]
    O = [{"action_id": e["action_id"], "cond": [] if e["condition"] == "true" else e["condition"].split(" && ")} for e in ol]
    stw, bw = weapon_wd("THM", L)
    for wlab, wd in (("starter", stw), ("typical", typical_wd("THM", L)), ("best", bw)):
        for hpmul in (1.0, 1.5):
            dpp, det = dmg_per_potency("THM", L, wd)
            hp = mob_hp(L) * hpmul
            s = Sim("THM", L, mode="solo", n=1, mob_hp=hp / dpp, mobs=5, module=BLM)
            st = s.run(Policy(G, O))
            first = st.kills[0]
            casts1 = sum(1 for x in st.log if x[0] <= first + 1e-6 and x[1] in (141, 142, 144, 156, 147, 25793))
            per = (st.kills[-1] - 4 * s.gap) / 5
            ncast = sum(1 for x in st.log if x[1] in (141, 142, 144, 156, 147, 25793))
            rows.append({"level": L, "weapon": wlab, "WD": wd, "mobHP": round(hp, 1), "hpScale": hpmul,
                         "damagePerPotency": round(dpp, 4), "blizzardDamage": round(180 * dpp * s.tr["mult"], 1),
                         "mobHP_potency": round(hp / dpp, 1),
                         "firstMob": {"casts": casts1, "seconds": round(first, 1), "sequence": [x[2] for x in st.log if x[0] <= first + 1e-6]},
                         "chainAverage": {"castsPerMob": round(ncast / 5, 2), "secondsPerMob": round(per, 2)}})
json.dump(rows, open(os.path.join(HERE, "thm-casts-to-kill.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for r in rows:
    if r["hpScale"] == 1.0:
        print(r["level"], r["weapon"], r["WD"], r["mobHP"], r["blizzardDamage"], r["firstMob"]["casts"], r["firstMob"]["seconds"], r["chainAverage"], r["firstMob"]["sequence"])
