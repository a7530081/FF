"""rotation-THM lane: writes the THM overlay variants w1-w6 compared in STATUS.md into <dir>/variants/.
Usage: python -I -B -X utf8 variants_w.py <dir>; then Reimagined.ThmRotation.Checks <tree> variants 35,42,50 <dir>/variants/w1.json ...
Shipped choice: w6 (make_overlays.py)."""
import copy, json, os, sys

out = os.path.join(sys.argv[1], "variants")
os.makedirs(out, exist_ok=True)
TH_ALL = "status.target:blm.high_thunder|blm.high_thunder_ii|blm.thunder_iii|blm.thunder_iv|thm.thunder|thm.thunder_ii remaining<=3"


def e(do, when, action):
    return {"do": do, "when": when, "basis": "e27-rotation-thm", "action": action}


F_AF = e("thm.fire", ["gauge:astralFire>=1", "afford:thm.fire"], 141)
TH = e("thm.thunder", ["proc:thunderhead", TH_ALL, "target.ttk>=12"], 144)
B_UI = e("thm.blizzard", ["gauge:umbralIce>=1", "mp<9600"], 142)
F3_UI = e("blm.fire_shift", ["gauge:umbralIce>=1", "mp>=9600"], 152)
F3_N = e("blm.fire_shift", ["gauge:astralFire==0", "gauge:umbralIce==0", "mp>=9600"], 152)
F3_FS = e("blm.fire_shift", ["gauge:astralFire>=1", "proc:firestarter"], 152)
TP_AF = e("thm.transpose", ["gauge:astralFire>=1", "not afford:thm.fire", "not proc:firestarter", "cooldown.ready:thm.transpose"], 149)
TP_UI = e("thm.transpose", ["gauge:umbralIce>=1", "mp>=9600", "cooldown.ready:thm.transpose"], 149)
LUCID = e("caster.lucid_dreaming", ["gauge:umbralIce>=1", "mp<6000", "in_combat"], 7562)
B2_UI = e("thm.blizzard_ii", ["gauge:umbralIce>=1", "gauge:umbralIce<3"], 25793)
AOE = [e("thm.fire_ii", ["gauge:umbralIce>=1", "mp>=9000", "enemies.near.target(5)>=3"], 147),
       e("thm.thunder_ii", ["proc:thunderhead", TH_ALL, "target.ttk>=9", "enemies.near.target(5)>=3"], 7447),
       e("thm.fire_ii", ["gauge:astralFire>=1", "afford:thm.fire_ii", "enemies.near.target(5)>=3"], 147),
       e("thm.blizzard_ii", ["enemies.near.target(5)>=3"], 25793)]


def variant(name, st, ogcd):
    brs = [{"fromLevel": lo, "toLevel": hi, "source": "variant " + name, "fidelity": name, "fidelityGaps": [], "aoeMinTargets": n,
            "st": copy.deepcopy(st), "solo": None, "ogcd": copy.deepcopy(ogcd), "soloOgcd": None, "aoe": copy.deepcopy(AOE + st)}
           for lo, hi, n in ((35, 41, 2), (42, 44, 3), (45, 49, 3), (50, 51, 3))]
    with open(os.path.join(out, name + ".json"), "w", encoding="utf-8") as f:
        json.dump({"schemaVersion": 1, "job": "THM", "rule": "variant", "note": name, "brackets": brs}, f, ensure_ascii=False, indent=1)


variant("w1", [F_AF, TH, B_UI], [TP_AF, LUCID])
variant("w2", [F_AF, TH, B_UI], [TP_AF, TP_UI, LUCID])
variant("w3", [F_AF, TH, B_UI], [TP_AF])
variant("w4", [TH, F_AF, B_UI], [TP_AF, LUCID])
variant("w5", [F_AF, TH, B2_UI, B_UI], [TP_AF, LUCID])
variant("w6", [F3_FS, F_AF, TH, B_UI, F3_UI, F3_N], [TP_AF, LUCID])
