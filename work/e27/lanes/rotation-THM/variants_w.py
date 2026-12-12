import json, sys, copy, os
S = sys.argv[1]
TH_ALL = "status.target:blm.high_thunder|blm.high_thunder_ii|blm.thunder_iii|blm.thunder_iv|thm.thunder|thm.thunder_ii remaining<=3"
def e(do, when, action, ql=0):
    d = {"do": do, "when": when, "basis": "e27-rotation-thm", "action": action}
    if ql: d["questLock"] = ql
    return d
F_AF = e("thm.fire", ["gauge:astralFire>=1", "afford:thm.fire"], 141)
TH = e("thm.thunder", ["proc:thunderhead", TH_ALL, "target.ttk>=12"], 144)
B_UI = e("thm.blizzard", ["gauge:umbralIce>=1", "mp<9600"], 142)
F3_UI = e("blm.fire_shift", ["gauge:umbralIce>=1", "mp>=9600"], 152)
F3_N = e("blm.fire_shift", ["gauge:astralFire==0", "gauge:umbralIce==0", "mp>=9600"], 152)
B_ANY = e("thm.blizzard", [], 142)
F3_FS = e("blm.fire_shift", ["gauge:astralFire>=1", "proc:firestarter"], 152)
TP_AF = e("thm.transpose", ["gauge:astralFire>=1", "not afford:thm.fire", "not proc:firestarter", "cooldown.ready:thm.transpose"], 149)
TP_UI = e("thm.transpose", ["gauge:umbralIce>=1", "mp>=9600", "cooldown.ready:thm.transpose"], 149)
LUCID = e("caster.lucid_dreaming", ["gauge:umbralIce>=1", "mp<6000", "in_combat"], 7562)
B2_UI = e("thm.blizzard_ii", ["gauge:umbralIce>=1", "gauge:umbralIce<3"], 25793)
AOE = [e("thm.fire_ii", ["gauge:umbralIce>=1", "mp>=9000", "enemies.near.target(5)>=3"], 147),
       e("thm.thunder_ii", ["proc:thunderhead", TH_ALL, "target.ttk>=9", "enemies.near.target(5)>=3"], 7447),
       e("thm.fire_ii", ["gauge:astralFire>=1", "afford:thm.fire_ii", "enemies.near.target(5)>=3"], 147),
       e("thm.blizzard_ii", ["enemies.near.target(5)>=3"], 25793)]
def bracket(lo, hi, aoe_min, st, ogcd, note):
    return {"fromLevel": lo, "toLevel": hi, "source": "work/e27/lanes/rotation-THM (hand-authored overlay)", "fidelity": note,
            "fidelityGaps": [], "aoeMinTargets": aoe_min, "st": st, "solo": None, "ogcd": ogcd, "soloOgcd": None, "aoe": AOE + st}
def variant(name, st, ogcd):
    brs = []
    for lo, hi, n in ((35, 41, 2), (42, 44, 3), (45, 49, 3), (50, 51, 3)):
        brs.append(bracket(lo, hi, n, copy.deepcopy(st), copy.deepcopy(ogcd), name))
    out = {"schemaVersion": 1, "job": "THM", "rule": "e27-thm-class-overlay-v1", "note": name, "brackets": brs}
    json.dump(out, open(os.path.join(S, "variants", name + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
variant("v1", [F3_FS, F_AF, TH, B_UI, F3_UI, F3_N, B_ANY], [TP_AF, LUCID])
variant("v2", [F3_FS, F_AF, TH, B2_UI, B_UI, F3_UI, F3_N, B_ANY], [TP_AF, LUCID])
variant("v3", [F3_FS, F_AF, TH, B_UI, F3_N, B_ANY], [TP_AF, TP_UI, LUCID])
variant("v4", [F3_FS, F_AF, TH, B_UI, F3_UI, F3_N, B_ANY], [TP_AF])
variant("v5", [F3_FS, TH, F_AF, B_UI, F3_UI, F3_N, B_ANY], [TP_AF, LUCID])
for f in os.listdir(os.path.join(S, "variants")):
    if f.startswith("v"): os.remove(os.path.join(S, "variants", f))
variant("w1", [F_AF, TH, B_UI], [TP_AF, LUCID])
variant("w2", [F_AF, TH, B_UI], [TP_AF, TP_UI, LUCID])
variant("w3", [F_AF, TH, B_UI], [TP_AF])
variant("w4", [TH, F_AF, B_UI], [TP_AF, LUCID])
variant("w5", [F_AF, TH, B2_UI, B_UI], [TP_AF, LUCID])
variant("w6", [F3_FS, F_AF, TH, B_UI, F3_UI, F3_N], [TP_AF, LUCID])
