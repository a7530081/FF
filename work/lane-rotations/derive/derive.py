"""Part 2: derive rotations by simulation and compare with the guide specs.

python -B derive.py [JOB ...] [--max-level N] [--min-level N]
Writes derive-out/<JOB>.json (per bracket results); assemble.py merges into derived-rotations.json.
"""
import json, os, re, sys, math, copy, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sim import Sim, Policy, kit, skills, cond as eval_cond
from blm import BLM
from jobmod import module_for
import sim as _simmod

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUTD = os.path.join(HERE, "derive-out")
os.makedirs(OUTD, exist_ok=True)

# ---------------------------------------------------------------- monster HP in potency units
# Mappy-mode HP of ordinary at-level field monsters (answers.md section 2, T3 observation cluster).
MOB_HP = {1: 44, 2: 51, 3: 59, 4: 68, 5: 91, 6: 108, 10: 192, 20: 413, 30: 780, 40: 1601, 50: 2589}
LVMOD = {}
for line in open(os.path.join(ROOT, "work", "lane-research", "levelmods-akhmorning.csv"), encoding="utf-8"):
    if line[:1].isdigit():
        p = line.strip().split(",")
        LVMOD[int(p[0])] = {"MAIN": int(p[2].rstrip("?")), "DIV": int(p[4].rstrip("?"))}


def mob_hp(L):
    if L in MOB_HP:
        return MOB_HP[L]
    ks = sorted(MOB_HP)
    if L > ks[-1]:
        return None
    lo = max(k for k in ks if k < L); hi = min(k for k in ks if k > L)
    f = (L - lo) / (hi - lo)
    return MOB_HP[lo] * (MOB_HP[hi] / MOB_HP[lo]) ** f   # geometric interpolation (INF)


WEAPONS = None


def weapons():
    """Per job: (equipLevel, WD, mainstat) of weapons usable by the job, from the TC Item sheet.
    Item columns found by content (T1): 12/13 damage phys/mag, 14 delay ms, 31 equip level,
    38 ClassJob of the weapon, 41-46 BaseParam ids, 19-24 values; ClassJob col12 = starting weapon."""
    global WEAPONS
    if WEAPONS is not None:
        return WEAPONS
    cache = os.path.join(HERE, "weapons-cache.json")
    if os.path.exists(cache):
        WEAPONS = json.load(open(cache, encoding="utf-8"))
        return WEAPONS
    sys.path.insert(0, os.path.join(ROOT, "tools", "job_audit"))
    from local_excel import read_sheet
    from pathlib import Path
    R = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
    it = read_sheet(R, "Item", None); cj = read_sheet(R, "ClassJob", None)
    W = {}
    for jid, r in cj.rows.items():
        W[str(jid)] = {"starter": None, "list": []}
        sw = r.get("Column12")
        if sw and sw in it.rows:
            x = it.rows[sw]
            W[str(jid)]["starter"] = {"item": sw, "name": x["Column0"], "wdPhys": x["Column12"], "wdMag": x["Column13"], "level": x["Column31"]}
    for k, x in it.rows.items():
        if x.get("Column14", 0) <= 0 or x.get("Column31", 0) <= 0:
            continue
        cjid = x.get("Column38")
        stats = {}
        for i in range(6):
            pid = x.get("Column%d" % (41 + i)); val = x.get("Column%d" % (19 + i))
            if pid:
                stats[str(pid)] = val
        for jid, r in cj.rows.items():
            if jid == cjid or (r.get("Column32") == cjid if False else False):
                pass
        W.setdefault("byClass", {}).setdefault(str(cjid), []).append([x["Column31"], x["Column12"], x["Column13"], stats.get("1", 0), stats.get("2", 0), stats.get("4", 0), stats.get("5", 0), k, x["Column0"]])
    json.dump(W, open(cache, "w", encoding="utf-8"), ensure_ascii=False)
    WEAPONS = W
    return W


ROLE_MAIN = {"tank": (16, "STR"), "melee": (16, "STR"), "healer": (20, "MND"), "caster": (19, "INT")}
DEX_JOBS = {"ARC", "BRD", "MCH", "DNC", "ROG", "NIN", "VPR"}
CASTERS = {"THM", "BLM", "ACN", "SMN", "RDM", "PCT", "BLU"}
HEALERS = {"CNJ", "WHM", "SCH", "AST", "SGE"}
PARENT_IDS = {"PLD": 1, "MNK": 2, "WAR": 3, "DRG": 4, "BRD": 5, "WHM": 6, "BLM": 7, "SMN": 26, "SCH": 26, "NIN": 29}
JOBMOD = {}


def jobmods():
    if JOBMOD:
        return JOBMOD
    sys.path.insert(0, os.path.join(ROOT, "tools", "job_audit"))
    from local_excel import read_sheet
    from pathlib import Path
    cj = read_sheet(Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd"), "ClassJob", None)
    for jid, r in cj.rows.items():
        JOBMOD[r["Column1"]] = {"id": jid, "STR": r["Column16"], "VIT": r["Column17"], "DEX": r["Column18"], "INT": r["Column19"], "MND": r["Column20"]}
    return JOBMOD


def dmg_per_potency(job, L, wd):
    """Damage per potency point (before job trait multiplier) for a naked character of the job at L
    holding a weapon of damage wd. Formula: answers.md section 2 (T3 Allagan Studies);
    MAIN from levelmods-akhmorning.csv (T3), job modifiers from ClassJob (T1), tribe +2 (INF)."""
    if L > 50 or L not in LVMOD:
        return None
    jm = jobmods()[job]
    stat = "INT" if job in CASTERS else ("MND" if job in HEALERS else ("DEX" if job in DEX_JOBS else "STR"))
    main = LVMOD[L]["MAIN"]
    ap = math.floor(main * jm[stat] / 100) + 2
    fatk = math.floor(75 * (ap - main) / main) + 100
    fwd = math.floor(main * jm[stat] / 1000) + wd
    return fatk / 100.0 * fwd / 100.0, {"main": main, "ap": ap, "fATK": fatk, "fWD": fwd, "stat": stat}


def weapon_wd(job, L):
    W = weapons(); jm = jobmods()[job]; jid = jm["id"]
    parent = skills()[job]["parent"]
    ids = {str(jid)}
    if parent:
        ids.add(str(jobmods()[parent]["id"]))
    for k, v in skills().items():
        if v["parent"] == job:
            ids.add(str(jobmods()[k]["id"]))
    magic = job in CASTERS or job in HEALERS
    st = W.get(str(jid), {}).get("starter") or (W.get(str(jobmods()[parent]["id"]), {}).get("starter") if parent else None)
    starter = (st["wdMag"] if magic else st["wdPhys"]) if st else None
    best = 0; WEAPON_NAME[(job, L)] = None
    for cid in ids:
        for e in W.get("byClass", {}).get(cid, []):
            if e[0] <= L and (e[2] if magic else e[1]) > best:
                best = e[2] if magic else e[1]; WEAPON_NAME[(job, L)] = {"item": e[7], "name": e[8] if len(e) > 8 else None, "equipLevel": e[0]}
    win = sorted((e[2] if magic else e[1]) for cid in ids for e in W.get("byClass", {}).get(cid, []) if L - 5 < e[0] <= L)
    TYPICAL[(job, L)] = win[len(win) // 2] if win else None
    return starter, best or None


WEAPON_NAME = {}
TYPICAL = {}


def typical_wd(job, L):
    """median WD of the job's weapons with EquipLevel in (L-5, L] (T1 Item sheet); None if no item"""
    weapon_wd(job, L)
    t = TYPICAL.get((job, L))
    k = L
    while t is None and k > 1:
        k -= 1; weapon_wd(job, k); t = TYPICAL.get((job, k))
    return t


# ---------------------------------------------------------------- candidate generation
def ids_by_name(K):
    return {a.name: a.id for a in K.values()}


def generic_candidates(job, L, K, aoe=False):
    """Text-derived candidate entries. Each entry carries 'why' = the text basis."""
    names = ids_by_name(K)
    gcd, ogcd = [], []
    dmg_gcds = [a for a in K.values() if a.gcd and (a.potency or a.dot or a.combo)]
    for a in dmg_gcds:
        base = []
        why = []
        for r in a.requires:
            if r.get("type") == "statusPresent":
                base.append("status.self:%s present" % r["status"]); why.append("text: 發動條件 %s" % r["status"])
            elif r.get("type") == "resourceAtLeast" and not r["resource"].endswith("不足"):
                base.append("gauge:%s>=%d" % (r["resource"], r["amount"])); why.append("text: needs %s %d" % (r["resource"], r["amount"]))
        if a.aoe and not aoe:
            continue
        if aoe and a.aoe:
            base = base + ["enemies.near.target(5)>=2"]
        preds = [names[n] for n in a.combo if n in names]
        if a.dot:
            nm = a.dot[0]
            for p in preds or [None]:
                for th in (0, 3, 6):
                    c = base + (["combo.last:%d" % p] if p else []) + ["status.target:%s remaining<=%d" % (nm, th)]
                    gcd.append({"action_id": a.id, "cond": c, "why": why + ["DoT %d every 3 s for %ds; refresh at <=%d s" % (a.dot[1], a.dot[2], th)], "kind": "dot"})
        for p in preds:
            gcd.append({"action_id": a.id, "cond": base + ["combo.last:%d" % p], "why": why + ["combo potency %d after %s" % (a.combo[K[p].name], K[p].name)], "kind": "combo"})
            for b in a.buffs:
                for th in (0, 3, 6, 10):
                    gcd.append({"action_id": a.id, "cond": base + ["combo.last:%d" % p, "status.self:%s remaining<=%d" % (b["name"], th)],
                                "why": why + ["keeps %s (+%d%% damage, %ss) up; refresh at <=%ds" % (b["name"], b["pct"], b["dur"], th)], "kind": "buff"})
        if not preds and a.buffs:
            for b in a.buffs:
                for th in (0, 3, 6):
                    gcd.append({"action_id": a.id, "cond": base + ["status.self:%s remaining<=%d" % (b["name"], th)], "why": why + ["keeps %s up" % b["name"]], "kind": "buff"})
        if base and not preds:
            gcd.append({"action_id": a.id, "cond": base, "why": why, "kind": "gated"})
        if not base and not preds:
            gcd.append({"action_id": a.id, "cond": [], "why": ["potency %s" % a.potency], "kind": "filler"})
    for g in gcd:
        a = K[g["action_id"]]
        g["_score"] = (max([a.potency] + list(a.combo.values())) + (a.dot[1] * a.dot[2] / 3 if a.dot else 0))
    gcd.sort(key=lambda e: -e["_score"])
    for a in K.values():
        if a.gcd:
            continue
        if a.potency or a.buffs or (a.grants and any(g["name"].endswith("預備") for g in a.grants)) or a.haste or any(r.get("type") == "resourceAtLeast" for r in a.requires) or a.gauge_gain:
            if a.aoe and a.potency and not aoe and not a.buffs:
                pass
            base = []
            for r in a.requires:
                if r.get("type") == "resourceAtLeast" and not r["resource"].endswith("不足"):
                    base.append("gauge:%s>=%d" % (r["resource"], r["amount"]))
                if r.get("type") == "statusPresent":
                    base.append("status.self:%s present" % r["status"])
            if a.heal and not a.potency:
                continue
            ogcd.append({"action_id": a.id, "cond": base, "why": ["oGCD potency %s buffs %s" % (a.potency, [(b["name"], b["pct"]) for b in a.buffs])], "kind": "ogcd",
                         "_score": (1000 if a.buffs else 0) + (a.potency or 0)})
    ogcd.sort(key=lambda e: -e["_score"])
    return gcd, ogcd


def blm_candidates(L, K, aoe=False):
    """Candidates read from BLM/THM text (see blm.py header for the line each one relies on)."""
    has = lambda i: i in K
    fire1 = 141; f4 = 3577 if has(3577) else None
    main_fire = f4 or fire1
    thunder = next((i for i in (36986, 153, 144) if has(i)), None)
    thunder2 = next((i for i in (36987, 7420, 7447) if has(i)), None)
    T = "status.target:DOT-group:雷屬性持續傷害 remaining<=3"
    g = []
    def E(i, c, why):
        if i and has(i):
            g.append({"action_id": i, "cond": c, "why": why})
    if aoe:
        E(36989, ["gauge:AS>=6"], ["耀星 500 AoE (-65%) needs 6 星極魂"])
        E(thunder2, ["gauge:TH>=1", T, "target.ttk>=9"], ["AoE thunder DoT; 雲砧 required"])
        E(7422, ["gauge:POLY>=1"], ["穢濁 600 AoE (-25%), needs 通曉"])
        E(25797, ["gauge:PARADOX>=1"], ["悖論 540 single"])
        E(162, ["gauge:AF>=1", "mp>=800"], ["火光 240 AoE (-30%), all MP, AF needed"])
        for f2 in (25794, 147):
            E(f2, ["gauge:AF>=1", "afford:%d" % f2], ["F2 in AF"])
            E(f2, ["gauge:UI>=1", "mp>=9000"], ["F2 from UI with MP refilled: grants AF"])
        E(159, ["gauge:UI>=1", "gauge:UH<3"], ["冰寒 120 AoE, UI only, 3 hearts"])
        for b2 in (25795, 25793):
            E(b2, ["gauge:UI>=1", "mp<9000"], ["B2 in UI restores MP"])
            E(b2, ["gauge:AF>=1"], ["B2 from AF: max UI / swap"])
            E(b2, [], ["B2 fallback"])
    E(36989, ["gauge:AS>=6"], ["耀星 needs 6 星極魂 (trait 616)"])
    E(16507, ["gauge:POLY>=%d" % max(1, (3 if L >= 98 else 2 if L >= 80 else 1))], ["異言 890 at polyglot cap (avoid overcap)"])
    E(7422 if not has(16507) else None, ["gauge:POLY>=1"], ["穢濁 600 single target before Lv80"])
    E(thunder, ["gauge:TH>=1", T, "target.ttk>=6"], ["thunder DoT; 雲砧 needed; break-even vs a filler ~2 ticks"])
    E(thunder, ["gauge:TH>=1", T], ["thunder DoT no ttk gate"])
    E(25797, ["gauge:PARADOX>=1", "gauge:UI>=1"], ["悖論 free in UI"])
    E(25797, ["gauge:PARADOX>=1", "gauge:AF>=1", "gauge:FS<1"], ["悖論 in AF grants 火苗"])
    E(152, ["gauge:FS>=1", "gauge:AF>=1"], ["火苗: instant free F3"])
    E(16505, ["gauge:AF>=1", "not afford:%d" % main_fire, "mp>=800"], ["絕望 350 spends remaining MP"])
    E(f4, ["gauge:AF>=1", "afford:%d" % (f4 or 0)], ["超火焰 300 in AF"])
    E(fire1, ["gauge:AF>=1", "afford:%d" % fire1], ["火焰 in AF (x1.4/1.6/1.8)"])
    E(fire1, ["gauge:AF>=1", "afford:%d" % fire1, "gauge:FS<1"], ["火焰 in AF fishing 火苗"])
    E(3576, ["gauge:UI>=1", "gauge:UH<3"], ["超暴雪 300, 3 hearts"])
    E(152, ["gauge:UI>=1", "mp>=9600"], ["F3 from UI3: MP refilled, max AF, fire cast halved"])
    E(152, ["gauge:UI==0", "gauge:AF==0", "mp>=4000"], ["F3 from neutral"])
    E(154, ["gauge:AF>=1", "not afford:%d" % main_fire], ["B3 when the fire phase is out of MP: max UI"])
    E(154, ["gauge:UI==0", "gauge:AF==0"], ["B3 from neutral"])
    E(16506, ["gauge:UI>=1", "mp<10000", "gauge:UH<3"], ["靈極魂 (instant) refill"])
    E(fire1, ["gauge:UI>=1", "mp>=9600"], ["Fire from UI only removes UI (text) - re-enter AF"])
    E(fire1, ["gauge:UI==0", "gauge:AF==0", "mp>=1600"], ["Fire from neutral: AF1"])
    E(142, ["gauge:AF>=1", "not afford:%d" % main_fire], ["Blizzard in AF only removes AF"])
    E(142, ["gauge:UI>=1", "mp<10000"], ["Blizzard in UI restores MP"])
    E(156, [], ["崩潰 100 instant (20%: x2) - mobile filler only"])
    E(fire1, ["afford:%d" % fire1], ["Fire fallback"])
    E(142, [], ["Blizzard fallback"])
    if aoe:
        for e in g:
            if K[e["action_id"]].aoe:
                e["cond"] = e["cond"] + ["enemies.near.target(5)>=2"]
    o = []
    def O(i, c, why):
        if has(i):
            o.append({"action_id": i, "cond": c, "why": why})
    O(158, ["gauge:AF>=1", "mp<800"], ["魔泉 full MP in AF"])
    O(25796, ["gauge:POLY<%d" % max(1, (3 if L >= 98 else 2 if L >= 80 else 1))], ["詳述 +1 通曉"])
    O(3573, ["target.ttk>=15"], ["黑魔紋 15% haste 20 s"])
    O(7421, ["gauge:AF>=1"], ["三連詠唱 3 instants"])
    O(7561, ["gauge:AF>=1"], ["即刻詠唱 next spell instant"])
    O(149, ["gauge:AF>=1", "not afford:%d" % main_fire], ["星靈移位 AF->UI1 when the main fire spell is unaffordable"])
    O(149, ["gauge:AF>=1", "not afford:%d" % main_fire, "mp<800"], ["星靈移位 AF->UI1 when out of MP"])
    for th in (9600, 8000, 6000):
        O(149, ["gauge:UI>=1", "mp>=%d" % th], ["星靈移位 UI->AF1 at MP >= %d" % th])
    for th in (9600, 8000, 6000):
        E(fire1, ["gauge:UI>=1", "mp>=%d" % th], ["Fire from UI (removes UI) at MP >= %d" % th])
        E(152, ["gauge:UI>=1", "mp>=%d" % th], ["F3 from UI at MP >= %d" % th])
    O(7562, ["mp<7000"], ["醒夢 MP over time"])
    return g, o


# ---------------------------------------------------------------- search
ROBUST = False
OUT_SUFFIX = ""


def evaluate(job, L, gcd, ogcd, mode, n=1, mobs=5):
    if ROBUST and job in ("THM", "BLM") and not getattr(evaluate, "_inner", False):
        evaluate._inner = True
        try:
            BLM.UI_RESTORE_AFTER_STACK = True
            r1 = evaluate(job, L, gcd, ogcd, mode, n, mobs)
            BLM.UI_RESTORE_AFTER_STACK = False
            r2 = evaluate(job, L, gcd, ogcd, mode, n, mobs)
        finally:
            BLM.UI_RESTORE_AFTER_STACK = True
            evaluate._inner = False
        if r1 is None or r2 is None:
            return None
        if mode == "solo":
            r = dict(r1 if r1["time"] >= r2["time"] else r2)
        else:
            r = dict(r1 if r1["pps"] <= r2["pps"] else r2)
        r["robust"] = {"after": r1.get("pps", r1.get("time")), "before": r2.get("pps", r2.get("time"))}
        return r
    mod = module_for(job)
    if mode == "aoemix":
        rs = [evaluate(job, L, gcd, ogcd, "party", k) for k in (2, 3, 4, 5)]
        return {"pps": sum(r["pps"] for r in rs) / 4, "log": rs[1]["log"]}
    if mode == "solo":
        hp = mob_potency_hp(job, L)
        if hp is None:
            return None
        s = Sim(job, L, mode="solo", n=1, mob_hp=hp, mobs=mobs, module=mod)
        st = s.run(Policy(gcd, ogcd))
        if len(st.kills) < mobs:
            return {"time": 1e9, "kills": st.kills, "casts": st.gcds}
        return {"time": st.kills[-1], "kills": st.kills, "casts": st.gcds, "log": st.log}
    s = Sim(job, L, mode="party", n=n, horizon=180.0 if n == 1 else 60.0, module=mod)
    st = s.run(Policy(gcd, ogcd))
    return {"pps": st.dmg / s.horizon, "log": st.log, "mp_end": st.mp, "idle": getattr(st, "idle", 0),
            "pet_pps": st.pet_dmg / s.horizon, "heal_ps": st.heal / s.horizon, "shield_ps": st.shield / s.horizon,
            "mitigation": list(st.mitig)}


def score(res, mode):
    if res is None:
        return -1e9
    return -res["time"] if mode == "solo" else res["pps"]


def aoe_variants(GA):
    out = []
    for e in GA:
        if any(c.startswith("enemies.near.target") for c in e["cond"]):
            base = [c for c in e["cond"] if not c.startswith("enemies.near.target")]
            for k in (2, 3, 4, 5):
                f = dict(e); f["cond"] = base + ["enemies.near.target(5)>=%d" % k]; out.append(f)
    return out


def _key(e):
    return (e["action_id"], tuple(e.get("cond", [])))


def search(job, L, gcd, ogcd, mode, n=1, budget=120, pool=None, opool=None):
    """First-improvement local search: move / drop entries, insert unused pool entries."""
    best = (gcd, ogcd); bs = score(evaluate(job, L, gcd, ogcd, mode, n), mode)
    pool = pool or []; opool = opool or []
    evals = 1
    improved = True
    while improved and evals < budget:
        improved = False
        G, O = best
        used = {_key(e) for e in G}; oused = {_key(e) for e in O}
        moves = []
        for i in range(len(G)):
            moves.append(("drop", i))
            for j in range(len(G)):
                if j != i and abs(j - i) <= 4:
                    moves.append(("mv", i, j))
        for k, e in enumerate(pool):
            if _key(e) not in used:
                for j in range(0, len(G) + 1, 2):
                    moves.append(("ins", k, j))
        for i in range(len(O)):
            moves.append(("odrop", i))
            if i > 0:
                moves.append(("omv", i, i - 1))
        for k, e in enumerate(opool):
            if _key(e) not in oused:
                moves.append(("oins", k, 0)); moves.append(("oins", k, len(O)))
        for mv in moves:
            if evals >= budget:
                break
            G2, O2 = list(G), list(O)
            if mv[0] == "ins":
                G2.insert(mv[2], pool[mv[1]])
            elif mv[0] == "oins":
                O2.insert(mv[2], opool[mv[1]])
            if evals >= budget:
                break
            G2, O2 = list(G), list(O)
            if mv[0] == "drop":
                G2.pop(mv[1])
            elif mv[0] == "mv":
                e = G2.pop(mv[1]); G2.insert(mv[2], e)
            elif mv[0] == "odrop":
                O2.pop(mv[1])
            elif mv[0] == "omv":
                e = O2.pop(mv[1]); O2.insert(mv[2], e)
            sc = score(evaluate(job, L, G2, O2, mode, n), mode); evals += 1
            if sc > bs + 1e-6:
                best, bs, improved = (G2, O2), sc, True
                break
    return best, bs, evals


def prune(job, L, G, O, modes):
    """drop duplicates, entries after an unconditional GCD entry, and entries whose removal does not
    lower any of the given objectives"""
    K, _ = kit(job, L)
    orig = [score(evaluate(job, L, G, O, m, n), m) for m, n in modes]
    seen = set(); G2 = []
    for e in G:
        k = _key(e)
        if k in seen:
            continue
        seen.add(k); G2.append(e)
        a = K.get(e["action_id"])
        always = a is not None and not a.mp and not a.requires and not a.own_cd and not a.req_status_cost and job not in ("THM", "BLM")
        if not e["cond"] and always:
            break
    seen = set(); O2 = []
    for e in O:
        if _key(e) not in seen:
            seen.add(_key(e)); O2.append(e)
    base = [score(evaluate(job, L, G2, O2, m, n), m) for m, n in modes]
    for lst in ("G", "O"):
        i = len(G2 if lst == "G" else O2) - 1
        while i >= 0:
            cur = G2 if lst == "G" else O2
            trial = cur[:i] + cur[i + 1:]
            if lst == "G" and not trial:
                i -= 1; continue
            sc = [score(evaluate(job, L, trial if lst == "G" else G2, trial if lst == "O" else O2, m, n), m) for m, n in modes]
            if all(a >= b - 1e-6 for a, b in zip(sc, base)):
                if lst == "G":
                    G2 = trial
                else:
                    O2 = trial
            i -= 1
    final = [score(evaluate(job, L, G2, O2, m, n), m) for m, n in modes]
    if any(f < o - 1e-6 for f, o in zip(final, orig)):
        return G, O
    return G2, O2


def seeded(job, L, G, O, seeds=10):
    import random, statistics
    mod = module_for(job)
    vals = []
    for k in range(seeds):
        s = Sim(job, L, mode="party", n=1, horizon=180.0, module=mod); s.rng = random.Random(k)
        vals.append(s.run(Policy(G, O)).dmg / 180.0)
    return round(statistics.mean(vals), 2), round(statistics.pstdev(vals), 2)


def mob_potency_hp(job, L):
    hp = mob_hp(L)
    if hp is None:
        return None
    st, best = weapon_wd(job, L)
    dpp, _ = dmg_per_potency(job, L, typical_wd(job, L) or st or 8)
    return hp / dpp


# ---------------------------------------------------------------- guide translation
EN = {"thunderhead": "gauge:TH>=1", "firestarter": "gauge:FS>=1"}


def tr_caster_atom(a, K):
    a = a.strip()
    neg = a.startswith("!")
    a = a.lstrip("!")
    if a == "true":
        return None if not neg else "FALSE"
    m = re.match(r"buff:(\w+)$", a)
    if m:
        if m.group(1) in EN:
            r = EN[m.group(1)]
        elif m.group(1) == "swiftcast":
            r = "gauge:SW>=1"
        else:
            r = "status.self:%s present" % {"ley_lines": "黑魔紋", "triplecast": "三連詠唱"}.get(m.group(1), m.group(1))
        return ("not " if neg else "") + r
    m = re.match(r"dot_remaining:thunder(<=|<)([0-9.]+)", a)
    if m:
        return ("not " if neg else "") + "status.target:DOT-group:雷屬性持續傷害 remaining%s%s" % (m.group(1), m.group(2))
    m = re.match(r"ttk(>=|<=|<|>)([0-9.]+)", a)
    if m:
        return ("not " if neg else "") + "target.ttk%s%s" % (m.group(1), m.group(2))
    m = re.match(r"targets(>=|<=|<|>)([0-9.]+)", a)
    if m:
        return ("not " if neg else "") + "enemies.near.target(5)%s%s" % (m.group(1), m.group(2))
    m = re.match(r"cd_ready:(\d+)", a)
    if m:
        return ("not " if neg else "") + "cooldown.ready:%s" % m.group(1)
    if a == "afford:main_fire":
        return ("not " if neg else "") + "afford:%d" % (3577 if 3577 in K else 141)
    m = re.match(r"gauge:(\w+)(<poly_cap)$", a)
    if m:
        return ("not " if neg else "") + "gauge:POLYGAP>=1"
    if re.match(r"(gauge:\w+|mp)(>=|<=|==|<|>)[0-9.]+$|afford:\d+$|last_gcd:\d+$", a):
        return ("not " if neg else "") + a
    if a in ("in_combat",):
        return ("not " if neg else "") + a
    if a in ("can_weave", "will_hardcast"):
        return None
    if a in ("moving", "in_ley_circle", "can_cast_in_circle") or "." in a or a in ("needs_gap_close",) or a.startswith("hp_pct") or a.startswith("quest_done"):
        return "FALSE" if not neg else None
    raise ValueError(a)


def dnf(expr):
    """split 'a & (b | c) & d' into list of AND lists (one level of parentheses)."""
    expr = expr.strip()
    parts = []
    depth = 0; cur = ""
    for ch in expr:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "&" and depth == 0:
            parts.append(cur); cur = ""
        else:
            cur += ch
    parts.append(cur)
    alts = [[]]
    for p in parts:
        p = p.strip()
        if p.startswith("(") and p.endswith(")"):
            opts = [x.strip() for x in p[1:-1].split("|")]
        elif "|" in p and depth == 0:
            opts = [x.strip() for x in p.split("|")]
        else:
            opts = [p]
        alts = [a + [o] for a in alts for o in opts]
    return alts


GUIDE_JOB = {"LNC": "DRG", "PGL": "MNK", "ROG": "NIN", "ARC": "BRD"}


def norm_atom(c):
    c = c.strip()
    neg = False
    if c.startswith("not "):
        neg, c = True, c[4:].strip()
    if c in ("always", "true", "combo.window", "gcd.ready", "weave.window", "target.exists", "in_combat", "target.in_melee_range", "can_weave", "combat.in_melee_range", "target.boss"):
        return None if not neg else "FALSE"
    m = re.match(r"^(cooldown\.ready):(\d+)$", c)
    if c.startswith("moving") or c.startswith("self.") or c.startswith("party.") or c.startswith("incoming.") or c.startswith("enemy.") or c.startswith("positional.") or c.startswith("time.since") or c.startswith("not_in_combat") or "tank." in c or c.startswith("combat."):
        return "FALSE" if not neg else None
    c = re.sub(r"\s+", " ", c)
    return ("not " if neg else "") + c


def conv_generic(lst, bad):
    out = []
    for e in lst or []:
        cond = (e.get("condition") or "").replace(" AND ", " && ")
        alts = [[x] for x in cond.split(" OR ")] if " OR " in cond and "&&" not in cond else [[cond]]
        for alt in alts:
            raw = [c for c in alt[0].split("&&") if c.strip()]
            cs = [norm_atom(c) for c in raw]
            if "FALSE" in cs:
                bad.append("dropped(situational atom): " + " && ".join(r.strip() for r, c in zip(raw, cs) if c == "FALSE"))
                continue
            out.append({"action_id": e.get("action_id"), "cond": [c for c in cs if c]})
    return out


def guide_policy(job, L, K, which="st"):
    """Return (gcd, ogcd, untranslatable[]) for the guide spec at level L, or None."""
    src = None
    for f, kind in (("casters", "casters"), ("physical-dps", "pdps"), ("tanks-healers", "th")):
        p = os.path.join(ROOT, "work", "lane-rotations", f, "rotations.json")
        if not os.path.exists(p):
            continue
        d = json.load(open(p, encoding="utf-8"))
        jj = job if job in d.get("jobs", {}) else GUIDE_JOB.get(job)
        if jj in d.get("jobs", {}):
            src = (kind, d["jobs"][jj]); break
    if not src:
        return None
    kind, J = src
    bad = []
    if kind == "casters":
        br = next((b for b in J["brackets"] if b["level_min"] <= L <= b["level_max"]), None)
        if not br:
            return None
        rs = J["rule_sets"][br["rule_set"]]
        def conv(lst):
            out = []
            for e in lst:
                for alt in dnf(e["condition"]):
                    try:
                        cs = [tr_caster_atom(x, K) for x in alt]
                    except ValueError as ex:
                        bad.append(str(ex)); cs = ["FALSE"]
                    if "FALSE" in cs:
                        continue
                    out.append({"action_id": e["action_id"], "cond": [c for c in cs if c]})
            return out
        return conv(rs["aoe_priority" if which == "aoe" else "st_priority"]), conv(rs.get("ogcd_priority", [])), bad, br
    if kind == "pdps":
        br = next((b for b in J["brackets"] if b["level_min"] <= L <= b["level_max"]), None)
        if not br:
            return None
        def conv(lst):
            return conv_generic(lst, bad)
        G = conv(br.get("aoe_priority") if which == "aoe" else br.get("st_priority"))
        O = conv((br.get("burst") or []) + ((br.get("resources") or {}).get("rules") or []))
        return G, O, bad, br
    if kind == "th":
        pl = J.get("per_level") or {}
        key = None
        if isinstance(pl, dict):
            ks = sorted(int(k) for k in pl if str(k).isdigit())
            key = max([k for k in ks if k <= L], default=None)
            br = pl.get(str(key)) if key is not None else None
        else:
            br = next((b for b in pl if b.get("level_min", b.get("level", 0)) <= L <= b.get("level_max", b.get("level", 0))), None)
        if not br:
            return None
        def conv(lst):
            return conv_generic(lst, bad)
        full = br.get("st_priority_full_INF") or []
        if which != "aoe" and any(e.get("is_gcd") for e in full):
            G = conv([e for e in full if e.get("is_gcd")])   # full list carries the DoT/gauge/proc GCD rules the short list omits
        else:
            G = conv(br.get("aoe_priority") if which == "aoe" else br.get("st_priority"))
        O = conv([e for e in (br.get("st_priority_full_INF") or []) if not e.get("is_gcd")] + [e for e in (br.get("burst") or []) if e not in (br.get("st_priority_full_INF") or [])])
        return G, O, bad, br
    return None


_RD = {}


def _readable(job, L, e):
    from sim import State
    key = (job, L)
    if key not in _RD:
        s = Sim(job, L, mode="party", n=1, horizon=1, module=module_for(job))
        st = State(1); st.kills = []; st.hp = 0
        if s.mod:
            s.mod.init(st)
        s.setup(); s.hastes = {}
        _RD[key] = (s, st)
    s, st = _RD[key]
    try:
        for c in e["cond"]:
            eval_cond(s, st, c)
        return True
    except Exception:
        return False


def safe_eval(job, L, G, O, mode, n=1):
    """Evaluate a policy; atoms the engine cannot read are reported, entries with them disabled."""
    from sim import _cond
    unk = set()
    s = Sim(job, L, mode="party", n=1, horizon=1, module=module_for(job))
    from sim import State
    st = State(1); st.kills = []; st.hp = 0
    if s.mod:
        s.mod.init(st)
    s.setup(); s.hastes = {}
    def ok(e):
        good = True
        for c in e["cond"]:
            try:
                eval_cond(s, st, c)
            except Exception:
                unk.add(c); good = False
        return good
    G2 = [e for e in G if e["action_id"] and ok(e)]
    O2 = [e for e in O if e["action_id"] and ok(e)]
    return evaluate(job, L, G2, O2, mode, n), sorted(unk), len(G) - len(G2) + len(O) - len(O2)


# ---------------------------------------------------------------- per job
def kit_levels(job, lo, hi):
    """levels where the owned kit or any bracket text changes"""
    prev = None; out = []
    for L in range(lo, hi + 1):
        K, tr = kit(job, L)
        sig = tuple(sorted((a.id, a.text) for a in K.values())) + (tr["mult"], tr["haste"], tuple(tr["traits"]))
        if sig != prev:
            out.append(L); prev = sig
    return out


def clean(lst, K):
    out = []
    for e in lst:
        a = K.get(e["action_id"])
        out.append({"action_id": e["action_id"], "name_tc": a.name if a else None,
                    "condition": " && ".join(c.replace("DOT-group:", "") for c in e["cond"]) or "true",
                    "why": e.get("why")})
    return out


def run_job(job, lo, hi, budget=80):
    J = skills()[job]
    start = max(lo, 1)
    lv = kit_levels(job, start, hi)
    res = {"job": job, "role": J["role"], "brackets": []}
    for i, L in enumerate(lv):
        Lmax = (lv[i + 1] - 1) if i + 1 < len(lv) else hi
        K, tr = kit(job, L)
        t0 = time.time()
        if job in ("THM", "BLM"):
            G, O = blm_candidates(L, K); GA, OA = blm_candidates(L, K, aoe=True)
            fidelity = "simulated (aspect module)"
        else:
            G, O = generic_candidates(job, L, K); GA, OA = generic_candidates(job, L, K, aoe=True)
            fidelity = "generic"
            M = module_for(job)
            if M is not None:
                mg, mo = M.candidates(K, L)
                G = mg + G; O = mo + O
                GA = mg + GA; OA = mo + OA
                fidelity = "module"
        # guide spec translated into engine atoms (entries with unreadable atoms disabled)
        guide_start = None
        try:
            gp0 = guide_policy(job, L, K)
            if gp0:
                okG = [e for e in gp0[0] if e["action_id"] in K and _readable(job, L, e)]
                okO = [e for e in gp0[1] if e["action_id"] in K and _readable(job, L, e)]
                for e in okG + okO:
                    e.setdefault("why", ["guide entry (local improvement start)"])
                guide_start = (okG, okO)
        except Exception:
            guide_start = None
        pool = G + (guide_start[0] if guide_start else [])
        opool = O + (guide_start[1] if guide_start else [])
        starts = [(G, O)] + ([guide_start] if guide_start and guide_start[0] else [])
        cands = [search(job, L, g0, o0, "party", 1, budget, pool, opool) for g0, o0 in starts]
        (Gp, Op), pps, ev1 = max(cands, key=lambda c: c[1])
        modes = [("party", 1)] + ([("solo", 1)] if mob_potency_hp(job, L) is not None else [])
        Gp, Op = prune(job, L, Gp, Op, [("party", 1)])
        party = evaluate(job, L, Gp, Op, "party", 1)
        solo_best = None; solo = None; solo_from_party = None
        if mob_potency_hp(job, L) is not None:
            solo_from_party = evaluate(job, L, Gp, Op, "solo")
            (Gs, Os), sc, ev2 = search(job, L, Gp, Op, "solo", 1, budget // 2, pool, opool)
            Gs, Os = prune(job, L, Gs, Os, [("solo", 1)])
            solo = evaluate(job, L, Gs, Os, "solo")
            solo_best = (Gs, Os)
        # AoE
        aoe = {}
        AV = aoe_variants(GA)
        gpa = None
        try:
            gpa = guide_policy(job, L, K, "aoe")
        except Exception:
            gpa = None
        GAstart = [e for e in AV if "enemies.near.target(5)>=3" in e["cond"]] + Gp
        apool = AV + GA + pool + ([e for e in gpa[0] if e["action_id"] in K and _readable(job, L, e)] if gpa else [])
        (Ga, Oa), _, ev3 = search(job, L, GAstart, OA or Op, "aoemix", 1, budget // 2, apool, (OA or []) + opool) if AV else ((Gp, Op), 0, 0)
        if AV:
            Ga, Oa = prune(job, L, Ga, Oa, [("aoemix", 1)])
        for n in (1, 2, 3, 4, 5):
            st_n = evaluate(job, L, Gp, Op, "party", n)["pps"]
            ao_n = evaluate(job, L, Ga, Oa, "party", n)["pps"]
            aoe[n] = {"st_pps": round(st_n, 1), "aoe_pps": round(ao_n, 1)}
        amin = next((n for n in (2, 3, 4, 5) if aoe[n]["aoe_pps"] > aoe[n]["st_pps"] * 1.005), None) if AV else None
        # guide comparison
        gres = None
        try:
            gp = guide_policy(job, L, K)
            if gp:
                gG, gO, bad, gbr = gp
                gparty, unk, dropped = safe_eval(job, L, gG, gO, "party")
                gsolo = safe_eval(job, L, gG, gO, "solo")[0] if mob_potency_hp(job, L) else None
                from collections import Counter
                cg = Counter(x[2] for x in gparty["log"]) if gparty else Counter()
                cd = Counter(x[2] for x in party["log"])
                delta = {k: cd.get(k, 0) - cg.get(k, 0) for k in set(cg) | set(cd) if cd.get(k, 0) != cg.get(k, 0)}
                gres = {"party_pps": round(gparty["pps"], 2) if gparty else None, "cast_count_delta_derived_minus_guide_180s": delta,
                        "guide_opening": [x[2] for x in gparty["log"][:12]] if gparty else None,
                        "guide_entries_for_changed_actions": [{"name": K[e["action_id"]].name, "cond": e["cond"]} for e in gG + gO if e.get("action_id") in K and K[e["action_id"]].name in delta],
                        "solo_time_5_mobs": round(gsolo["time"], 1) if gsolo and gsolo.get("time", 1e9) < 1e8 else None,
                        "untranslatable_atoms": sorted(set(bad) | set(unk)), "entries_disabled": dropped,
                        "engine_idle_seconds_180s": gparty.get("idle") if gparty else None,
                        "runnable": dropped == 0 and not bad and gparty is not None and gparty.get("idle", 0) <= 9}
        except Exception as ex:
            gres = {"error": repr(ex)[:200]}
        hp = mob_hp(L)
        stw, bestw = weapon_wd(job, L) if L <= 50 else (None, None)
        conv = {}
        if L <= 50:
            for lab, wd in (("starterWeapon", stw), ("typicalWeaponAtLevel(used for solo)", typical_wd(job, L)), ("bestWeaponAtLevel", bestw)):
                if wd:
                    dpp, det = dmg_per_potency(job, L, wd)
                    conv[lab] = {"WD": wd, "item": WEAPON_NAME.get((job, L)) if lab == "bestWeaponAtLevel" else "ClassJob starting weapon", "damagePerPotency": round(dpp, 4), "traitMultiplier": tr["mult"], "mobHP": round(hp, 1) if hp else None,
                                 "mobHP_potency": round(hp / dpp, 1) if hp else None, "detail": det}
        b = {"level_min": L, "level_max": Lmax, "fidelity": fidelity,
             "owned_action_ids": sorted(K), "trait_multiplier": tr["mult"], "trait_haste": tr["haste"],
             "st_priority": clean(Gp, K), "ogcd_priority": clean(Op, K),
             "solo_st_priority": clean(solo_best[0], K) if solo_best and solo_best[0] != Gp else None,
             "solo_ogcd_priority": clean(solo_best[1], K) if solo_best and solo_best[1] != Op else None,
             "aoe_priority": clean(Ga, K), "aoe_min_targets": amin, "aoe_table": aoe,
             "party_pps_1t_180s": round(party["pps"], 2),
             "party_window": dict(_simmod.PARTY_WINDOW),
             "party_pps_1t_no_window": round(_nowindow(job, L, Gp, Op), 2),
             "pet_pps": round(party.get("pet_pps", 0), 2), "heal_potency_ps": round(party.get("heal_ps", 0), 2),
             "shield_potency_ps": round(party.get("shield_ps", 0), 2),
             "party_pps_seeded_procs_mean_sd": seeded(job, L, Gp, Op) if any(g["chance"] for a in K.values() for g in a.grants) or job in ("BLM",) and L >= 42 else None,
             "party_opening": [x[2] for x in party["log"][:12]],
             "solo": ({"time_5_mobs": round(solo["time"], 1), "casts_5_mobs": solo["casts"],
                       "per_mob_seconds": round((solo["time"] - 4 * 4.0) / 5, 2), "first_mob_seconds": round(solo["kills"][0], 2),
                       "first_mob_casts": sum(1 for x in solo["log"] if x[0] <= solo["kills"][0] + 1e-6 and skills_gcd(job, x[1])),
                       "party_list_on_solo_time_5_mobs": round(solo_from_party["time"], 1) if solo_from_party and solo_from_party["time"] < 1e8 else None}
                      if solo and solo["time"] < 1e8 else None),
             "hp_conversion": conv, "guide": gres, "seconds": round(time.time() - t0, 1)}
        res["brackets"].append(b)
        print(job, L, Lmax, "pps", b["party_pps_1t_180s"], "guide", (gres or {}).get("party_pps"), "solo", (b["solo"] or {}).get("first_mob_seconds"), "aoe>=", amin, "%.1fs" % b["seconds"], flush=True)
        json.dump(res, open(os.path.join(OUTD, job + ("-robust" if ROBUST else "") + OUT_SUFFIX + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return res


def _nowindow(job, L, G, O):
    m = _simmod.PARTY_WINDOW["mult"]
    _simmod.PARTY_WINDOW["mult"] = 1.0
    try:
        r = evaluate(job, L, G, O, "party")
    finally:
        _simmod.PARTY_WINDOW["mult"] = m
    return r["pps"] if r else 0.0


_GCD = {}


def skills_gcd(job, aid):
    if job not in _GCD:
        _GCD[job] = {a["id"]: a["gcd"] for a in skills()[job]["actions"]}
    return _GCD[job].get(aid, False)


if __name__ == "__main__":
    _simmod.PARTY_WINDOW["mult"] = 1.15   # default INF party window, see notes.md

    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    hi = 50; lo = 1; budget = 80
    for a in sys.argv[1:]:
        if a.startswith("--max-level="):
            hi = int(a.split("=")[1])
        if a.startswith("--min-level="):
            lo = int(a.split("=")[1])
        if a.startswith("--budget="):
            budget = int(a.split("=")[1])
        if a == "--robust":
            ROBUST = True
        if a.startswith("--party-window="):
            _simmod.PARTY_WINDOW["mult"] = float(a.split("=")[1])
        if a.startswith("--ui-order="):   # BLM: after|before (Umbral Ice MP restore vs stack)
            BLM.UI_RESTORE_AFTER_STACK = a.split("=")[1] == "after"
            OUT_SUFFIX = "-ui" + a.split("=")[1]
    for job in args:
        J = skills()[job]
        jlo = lo
        if J["parent"]:
            jlo = max(lo, 30)
        run_job(job, jlo, hi if job not in ("THM", "GLA", "PGL", "MRD", "LNC", "ARC", "CNJ", "ACN", "ROG") else min(hi, 29), budget)
