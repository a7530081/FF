"""Part 2 engine: deterministic rotation simulator driven by skills.json (TC 7.3 text model).

Generic mechanics read from the text model: GCD/oGCD, cast, recast, cooldown groups, charges, combo
predecessor + combo potency (30 s window, INF), positionals (party mode only), AoE + falloff,
DoTs (3 s ticks), self damage buffs / target vulnerability (percent from text), haste traits, procs
(deterministic expectation: chance credit accrues, proc granted when credit >= 1), 'ready' statuses
(requirement statusPresent; consumed on use when the name ends in 預備 or is the action's
ActionProcStatus), gauges (gaugeGain / resourceAtLeast / gaugeSpend), MP.
Job modules: THM/BLM aspect system (all numbers from trait/action text, see BLM class).

Time model: GCD recast 2.5 s (or the action's recast) scaled by haste; casts finish before damage;
instant action animation lock 0.6 s (INF); oGCD weave needs 0.6 s before the next GCD; an oGCD that
has waited > 1 GCD may clip.  Monster in solo faces the player: no positional bonus.
"""
import json, os, re, math

HERE = os.path.dirname(os.path.abspath(__file__))
SK = None
LOCK = 0.6
COMBO_WINDOW = 30.0     # INF (classic 30 s combo timer; not in TC text)
DEFAULT_STATUS = 30.0   # INF default when text gives no duration
TICK = 3.0
MP_TICK = 200           # T3: 2% of 10000 per 3 s in combat (answers.md); AF blocks it (text)
CRIT_GUARANTEED = 1.35  # INF: guaranteed crit ~x1.40 vs ~5% base crit expectation
DH_GUARANTEED = 1.25


def skills():
    global SK
    if SK is None:
        SK = json.load(open(os.path.join(HERE, "skills.json"), encoding="utf-8"))["jobs"]
    return SK


# Party 2-minute window (INF): other party members' raid buffs land every 120 s from 7 s for 20 s.
# mult 1.0 = off.  derive.py sets it per run (party_window option); see notes.md.
PARTY_WINDOW = {"start": 7.0, "period": 120.0, "dur": 20.0, "mult": 1.0}

NONGAUGE = {0, 1, 2, 3, 4, 10, 11, 76, 81, 85, 86, 87, 89, 90, 94, 95, 96, 98, 99, 100, 101, 102, 104}
_COSTMAP = {}


def costmap(job):
    """sheet PrimaryCostType -> gauge name (data/jobs/generated/resources.json, T1 cost column + text name);
    unnamed types map to the job's only text gauge without a cost type (INF) else 'cost<type>'."""
    if job in _COSTMAP:
        return _COSTMAP[job]
    R = json.load(open(os.path.join(HERE, "..", "..", "..", "data", "jobs", "generated", "resources.json"), encoding="utf-8"))["jobs"].get(job, {})
    m = {}
    for r in R.get("resources", []):
        for ct in r.get("costTypes", []):
            mm = re.match(r"primaryCost:(\d+)$", ct)
            if mm:
                m[int(mm.group(1))] = r["resource"]
    gains = set()
    for a in skills()[job]["actions"]:
        for b in a["brackets"]:
            for g in b["gaugeGain"]:
                gains.add(g["resource"])
    free = sorted(gains - set(m.values()) - {"MP"})
    for u in R.get("unnamedCostTypes", []):
        mm = re.match(r"primaryCost:(\d+)$", u["costType"])
        if mm and int(mm.group(1)) not in NONGAUGE:
            m[int(mm.group(1))] = free[0] if len(free) == 1 else "cost" + mm.group(1)
    _COSTMAP[job] = m
    return m


def bracket(a, L):
    for b in a["brackets"]:
        if b["from"] <= L <= b["to"]:
            return b
    return None


class Act:
    pass


PROC_RX = re.compile(r"追加效果（發動機率(\d+)%）：([^\s/／]+?)(?:\s|持續|$|\n)")


def build_act(a, b, kitnames, job=None):
    x = Act()
    t = a["cost"]["type"]; v = a["cost"]["value"]
    x.gauge_cost = None
    if job and t not in NONGAUGE and t is not None and v and v > 0:
        x.gauge_cost = (costmap(job).get(t, "cost%d" % t), v)
    x.id = a["id"]; x.name = a["name"]; x.gcd = a["gcd"]; x.cast = a["cast"] or 0.0
    x.recast = a["recast"] or (2.5 if a["gcd"] else 0)
    x.cd_group = a["cdGroup"]; x.cd_group2 = a.get("cdGroup2"); x.charges = max(a["maxCharges"] or 0, b.get("charges") or 0)
    x.preserves = bool(a.get("preservesCombo"))
    if a["gcd"] and a["cdGroup"] != 58:
        x.gcd_recast = 2.5; x.own_cd = a["recast"]
    else:
        x.gcd_recast = a["recast"] or 2.5; x.own_cd = None
    x.mp = a["cost"]["mp"] or 0
    x.req_status_cost = a["cost"].get("requiresStatus")
    x.proc_status = a["procStatus"]
    x.radius = a["radius"] or 0
    x.text = b["text"]
    x.potency = b["potency"] or 0
    x.combo = {}
    pred = a.get("comboFrom")
    for c in b["comboPotency"]:
        for nm in (c.get("after") or ([pred["name"]] if pred else [])):
            x.combo[nm] = max(x.combo.get(nm, 0), c["value"])
    if pred and not x.combo and b["comboPotency"]:
        x.combo[pred["name"]] = b["comboPotency"][0]["value"]
    x.combo_from_names = set(x.combo) | ({pred["name"]} if pred else set())
    x.pos = b["positional"]
    x.falloff = b["falloffPercent"]
    x.aoe = b["aoe"]
    x.dot = None
    if b["dot"] and b["dot"]["potency"]:
        g = [g["name"] for g in b["grants"] if g["name"] and "持續傷害" in g["name"]]
        nm = a["name"] if "exclusiveDot" in [o.get("kind") for o in b["other"]] or not g else g[0]
        if "exclusiveDot" in [o.get("kind") for o in b["other"]]:
            nm = "DOT-group:" + (g[0] if g else a["name"])
        x.dot = (nm, b["dot"]["potency"], b["dot"]["seconds"] or 18)
        x.dot_aliases = {a["name"], nm.replace("DOT-group:", "")} | set(g) | {sg["name"] for sg in a.get("statusesGranted", [])}
    x.heal = b["heal"]
    x.cond_potency = b["conditionalPotency"]
    x.guaranteed_crit = any(o.get("kind") == "guaranteedCritical" for o in b["other"])
    x.guaranteed_dh = any(o.get("kind") == "guaranteedCriticalDirectHit" for o in b["other"])
    if x.guaranteed_dh:
        x.guaranteed_crit = True
    x.requires = []
    for r in b["requires"]:
        if isinstance(r, list):
            x.requires += r
    x.gauge_gain = [(g["resource"], g["amount"]) for g in b["gaugeGain"] if isinstance(g.get("amount"), (int, float))]
    x.gauge_spend = [(g["resource"], g["amount"]) for g in b["gaugeSpend"] if not g.get("drain")]
    # statuses granted to self, with durations
    durs = {}
    for d in b["durations"]:
        if d.get("subject"):
            durs[d["subject"]] = 1e9 if d.get("permanent") else d.get("seconds")
    unatt = [d for d in b["durations"] if not d.get("subject")]
    x.grants = []
    procs = {m.group(2): int(m.group(1)) for m in PROC_RX.finditer(b["text"])}
    x.expected_mult = 1.0
    for nm, ch in procs.items():
        if "傷害變為2倍" in nm or nm.startswith("傷害變為"):
            x.expected_mult = 1 + ch / 100.0
    for g in b["grants"]:
        nm = g["name"]
        if not nm or "持續傷害" in nm or g.get("target") == "目標":
            continue
        dur = durs.get(nm)
        if dur is None and unatt:
            dur = 1e9 if unatt[0].get("permanent") else unatt[0].get("seconds")
        if dur is None:
            dur = DEFAULT_STATUS
        x.grants.append({"name": nm, "dur": dur, "chance": procs.get(nm)})
    # damage buffs (self) and vulnerability debuffs from percentEffects
    x.buffs = []
    for p in b["percentEffects"]:
        t = p.get("text") or ""
        if "造成的傷害提高" in t and "目標" not in t.split("造成的傷害提高")[0][-3:]:
            nm = t.split("效果：")[0] if "效果：" in t else a["name"]
            dur = durs.get(nm) or (unatt[0].get("seconds") if unatt and unatt[0].get("seconds") else DEFAULT_STATUS)
            party = "隊員" in t
            x.buffs.append({"name": nm, "pct": p["percent"], "dur": dur, "party": party})
    x.haste = None
    for e in b["extra"]:
        if e["kind"] == "hasteRecastCast":
            x.haste = e["percent"]
    m = re.search(r"(?:自動攻擊間隔、)?(?:魔法|戰技與魔法|戰技)的詠唱及冷卻時間縮短([0-9]+)%", b["text"])
    if m:
        x.haste = int(m.group(1))
    x.is_damage = bool(x.potency or x.dot or x.combo)
    x.instant_out = False
    # duty values (healer/tank): heal potency, HoT total, shield potency, mitigation; party-wide
    # effects count DUTY["party_targets"] targets (INF)
    party_wide = bool(re.search(r"(自身|目標)?(及|與)?(周圍|範圍內)的?(全體)?隊員|全體隊員|自身與周圍", x.text))
    nt = DUTY["party_targets"] if party_wide else 1
    hp_ = (x.heal if isinstance(x.heal, (int, float)) else 0) or 0
    hot = b.get("hot") or {}
    hot_total = (hot.get("potency") or 0) * ((hot.get("seconds") or 0) // 3) if isinstance(hot, dict) else 0
    sh = 0
    for z in b.get("shields") or []:
        if isinstance(z, dict) and z.get("percentOfHeal") and hp_:
            sh += hp_ * z["percentOfHeal"] / 100.0
        elif isinstance(z, dict) and isinstance(z.get("potency"), (int, float)):
            sh += z["potency"]
    x.heal_eff = (hp_ + hot_total + sh) * nt
    x.shield_eff = sh * nt
    x.mitig = _MITIG.get((job, x.id)) if job else None
    return x


# tank/healer duty model (INF parameters, see notes.md "Duties")
DUTY = {"on": True, "party_targets": 4, "heal_fraction": 0.15, "overheal_ok": 0.8}
_MITIG = {}


def _load_mitig():
    p = os.path.join(HERE, "role-duties.json")
    if not os.path.exists(p):
        return
    d = json.load(open(p, encoding="utf-8"))["jobs"]
    for job, lst in d.items():
        for e in lst:
            m = [x for x in e.get("mitigation") or [] if isinstance(x.get("percent"), (int, float))]
            dur = next((x["seconds"] for x in e.get("durations") or [] if x.get("seconds")), None)
            if m and dur and not e.get("gcd"):
                _MITIG[(job, e["id"])] = (max(x["percent"] for x in m), dur)


def kit(job, L, include_quest=True):
    J = skills()[job]
    acts = {}
    names = {}
    for a in J["actions"]:
        if a["limitBreakTier"] or a["level"] <= 0 or a["level"] > L:
            continue
        if not (a["playerAction"] or a["conditionalOnly"] or a["ownedByJob"] or a["roleAction"]):
            continue
        rep = [r for r in a["replacedBy"] if r["level"] and a["level"] < r["level"] <= L and r["id"] != a["id"]]
        if rep:
            continue
        b = bracket(a, L)
        if not b:
            continue
        names[a["name"]] = a["id"]
        acts[a["id"]] = (a, b)
    out = {}
    for i, (a, b) in acts.items():
        out[i] = build_act(a, b, names, job)
    # traits at L
    tr = {"mult": 1.0, "haste": 0, "traits": []}
    for t in J["traits"]:
        if t["level"] <= L:
            tr["traits"].append(t["id"])
            for e in t["extra"]:
                if e["kind"] == "traitDamageMultiplier":
                    tr["mult"] = max(tr["mult"], e["multiplier"])
                if e["kind"] == "hasteRecastCast":
                    tr["haste"] = max(tr["haste"], e["percent"])
            m = re.search(r"(?:戰技與魔法|戰技|魔法)的(?:詠唱時間和)?複唱時間縮短([0-9]+)%", t["text"])
            if m:
                tr["haste"] = max(tr["haste"], int(m.group(1)))
    return out, tr


# ------------------------------------------------------------------------------------------------
class State:
    def __init__(s, n_targets):
        s.t = 0.0; s.gcd_ready = 0.0; s.lock = 0.0
        s.cd = {}          # group -> list of times charges become available (or single ready time)
        s.combo = None; s.combo_until = 0.0
        s.self = {}        # name -> [expire, stacks]
        s.tgt = [dict() for _ in range(n_targets)]  # name -> [expire, potency_per_tick, next_tick, snapshot_mult]
        s.gauge = {}
        s.mp = 10000
        s.credit = {}
        s.dmg = 0.0
        s.log = []
        s.in_combat = True
        s.next_mp_tick = TICK
        s.gcds = 0; s.waited = {}
        s.last_gcd = None


class Sim:
    def __init__(s, job, L, mode="party", n=1, horizon=300.0, mob_hp=None, mobs=5, gap=4.0, module=None, ttk_hint=None):
        s.job = job; s.L = L; s.mode = mode; s.n = n; s.horizon = horizon
        s.kit, s.tr = kit(job, L)
        s.byname = {a.name: a for a in s.kit.values()}
        s.mob_hp = mob_hp; s.mobs = mobs; s.gap = gap
        s.mod = module(s) if module else None
        s.ttk_hint = ttk_hint
        s.role = skills()[job]["role"]
        s.rng = None
        if not _MITIG:
            _load_mitig()
        s.duty = DUTY["on"] and mode == "party" and mob_hp is None and n == 1 and s.role in ("healer", "tank")
        s.heal_need = 0.0
        if s.duty and s.role == "healer":
            # reference = strongest single-target GCD heal without HoT/shield (party-wide heals excluded)
            gh = [a.heal for a in s.kit.values() if a.gcd and isinstance(a.heal, (int, float)) and a.heal and a.heal_eff == a.heal and not a.is_damage and not a.gauge_cost]
            s.heal_need = DUTY["heal_fraction"] * (max(gh) / 2.5 if gh else 0.0)
        s.party_window = dict(PARTY_WINDOW) if mode == "party" else None

    # --- helpers
    def cd_key(s, a):
        """Own cooldown key or None.  Sheet rule (T1 columns): CooldownGroup 58 = the GCD itself;
        a GCD with its own group and AdditionalCooldownGroup 58 has a 2.5 s GCD plus its own recast."""
        if a.gcd:
            return ("cd", a.cd_group) if a.own_cd else None
        if a.cd_group in (None, 0, 58):
            return ("cd", "A%d" % a.id)
        return ("cd", a.cd_group)

    def ready(s, st, a):
        key = s.cd_key(a)
        if key is None:
            return True
        return s.charges_avail(st, a) >= 1

    def charges_avail(s, st, a):
        key = s.cd_key(a)
        if key is None:
            return 1
        lst = st.cd.get(key, [])
        n = max(a.charges, 1)
        return n - sum(1 for x in lst if x > st.t + 1e-9)

    def put_cd(s, st, a, haste):
        key = s.cd_key(a)
        if key is None:
            return
        rec = a.own_cd if a.gcd else a.recast
        if s.mod:
            rec = s.mod.recast(st, a, rec)
        lst = [x for x in st.cd.get(key, []) if x > st.t + 1e-9]
        start = max(lst) if lst else st.t
        lst.append(max(start, st.t) + rec)
        st.cd[key] = lst

    def has(s, st, name):
        v = st.self.get(name)
        return v is not None and v[0] > st.t + 1e-9

    def remaining(s, st, name):
        v = st.self.get(name)
        return max(0.0, v[0] - st.t) if v else 0.0

    def tgt_remaining(s, st, name, i=0):
        v = st.tgt[i].get(name)
        if v is None:
            for prim in s.alias.get(name, ()):
                v = st.tgt[i].get(prim)
                if v is not None:
                    break
        return max(0.0, v[0] - st.t) if v else 0.0

    def usable(s, st, a):
        if not s.ready(st, a):
            return False
        for r in a.requires:
            ty = r.get("type")
            if ty == "statusPresent":
                nm = r["status"]
                if s.mod and s.mod.handles_status(nm):
                    if not s.mod.status_ok(st, nm):
                        return False
                elif not s.has(st, nm) and not any(k.startswith(nm) for k, v in st.self.items() if v[0] > st.t):
                    return False
            elif ty == "statusAbsent":
                if s.has(st, r["status"]):
                    return False
            elif ty == "resourceAtLeast":
                if st.gauge.get(r["resource"], 0) < r["amount"] and not r["resource"].endswith("不足"):
                    return False
            elif ty == "inCombat":
                if not st.in_combat:
                    return False
            elif ty == "text":
                # requirement not machine-read (e.g. pet/demi present): never assume it holds unless a
                # job module reads it (jobmod.JobModule.text_ok); the v1 aspect module passes them.
                if s.mod is None:
                    return False
                f = getattr(s.mod, "text_ok", None)
                if f is not None and not f(st, a, r.get("text") or ""):
                    return False
        if a.req_status_cost and not (s.mod and s.mod.handles_status(a.req_status_cost)):
            if not s.has(st, a.req_status_cost):
                return False
        if s.mod and not s.mod.usable(st, a):
            return False
        if a.gauge_cost and s.generic_cost(a):
            res, v = a.gauge_cost
            if res == "黑魔元":
                if st.gauge.get("黑魔元", 0) < v or st.gauge.get("白魔元", 0) < v:
                    return False
            elif st.gauge.get(res, 0) < v:
                return False
        cost = s.mod.mp_cost(st, a) if s.mod else a.mp
        if cost and st.mp < cost:
            return False
        return True

    def generic_cost(s, a):
        """Engine charges the sheet gauge cost unless a job module says it does (v1 aspect module: never)."""
        if s.mod is None:
            return True
        f = getattr(s.mod, "handles_cost", None)
        return f is not None and not f(a)

    # --- party 2-minute window (INF model, see notes.md "Party buffs")
    def party_mult(s, t):
        if s.mode != "party" or not s.party_window or s.mob_hp is not None:
            return 1.0
        pw = s.party_window
        if t < pw["start"]:
            return 1.0
        k = (t - pw["start"]) % pw["period"]
        return pw["mult"] if k < pw["dur"] else 1.0

    def schedule(s, st, t, potency, kind="pet", aoe=False, falloff=0.0, mult=None):
        """Delayed hit (pet action, pet auto-attack, delayed damage). Damage = potency x trait mult x
        party window at hit time (x mult if given, e.g. a snapshot of the player's buffs)."""
        st.sched.append([t, potency, kind, aoe, falloff, mult])

    # --- duties
    def heal_debt(s, st):
        return s.heal_need * st.t - st.heal

    def duty_gcd(s, st):
        """Healer GCD heal when the accrued need covers the best usable GCD heal (free/gauge heals first)."""
        if not s.duty or s.role != "healer" or s.heal_need <= 0:
            return None
        debt = s.heal_debt(st)
        c = [a for a in s.kit.values() if a.gcd and a.heal_eff and not a.is_damage and s.usable(st, a)]
        if not c:
            return None
        free = [a for a in c if not a.mp]
        a = max(free or c, key=lambda a: a.heal_eff)
        return a if a.heal_eff * DUTY["overheal_ok"] <= debt else None

    def duty_ogcd(s, st, filler):
        if not s.duty:
            return None
        if s.role == "healer" and s.heal_need > 0 and not filler:
            debt = s.heal_debt(st)
            c = [a for a in s.kit.values() if not a.gcd and a.heal_eff and a.heal_eff * DUTY["overheal_ok"] <= debt and s.usable(st, a)]
            if c:
                return max(c, key=lambda a: a.heal_eff)
        if s.role == "tank" and filler:
            for a in sorted(s.kit.values(), key=lambda a: -(a.mitig or (0, 0))[0]):
                if a.mitig and not a.gcd and s.usable(st, a) and not any(t0 <= st.t < t1 for t0, t1, _ in st.mitig):
                    return a
        return None

    def add_heal(s, st, potency):
        st.heal += potency

    def add_shield(s, st, potency):
        st.shield += potency

    def add_mitigation(s, st, pct, secs):
        st.mitig.append((st.t, st.t + secs, pct))

    def buff_mult(s, st, a):
        m = 1.0
        for nm, (exp, stk) in st.self.items():
            if exp > st.t and nm in s.buffpct:
                m *= 1 + s.buffpct[nm] / 100.0
        return m

    def potency_of(s, st, a, i):
        p = a.potency
        if a.combo and st.combo in a.combo and st.combo_until > st.t:
            p = a.combo[st.combo]
        if s.mode == "party" and a.pos:
            best = [x for x in a.pos if (x["combo"] == bool(a.combo and st.combo in a.combo and st.combo_until > st.t))]
            if best:
                p = max(p, max(x["value"] for x in best))
        for c in a.cond_potency:
            cnd = c.get("condition") or ""
            nm = re.sub(r"(狀態中|中|時)$", "", cnd)
            if c.get("value") and nm and s.has(st, nm):
                p = max(p, c["value"])
        if s.mod:
            p = s.mod.potency(st, a, p)
        if a.guaranteed_crit:
            p *= CRIT_GUARANTEED
        if a.guaranteed_dh and not a.guaranteed_crit:
            p *= DH_GUARANTEED
        p *= a.expected_mult
        if i > 0:
            if not a.aoe:
                return 0.0
            if a.falloff:
                p *= (1 - a.falloff / 100.0)
        return p

    def setup(s):
        s.alias = {}
        for a in s.kit.values():
            if a.dot:
                for al in list(a.dot_aliases) + ["DoT", "dot", "DOT"]:
                    s.alias.setdefault(al, set()).add(a.dot[0])
        s.buffpct = {}
        for a in s.kit.values():
            for b in a.buffs:
                if s.mode == "solo" and b["party"]:
                    pass
                s.buffpct[b["name"]] = b["pct"]

    def eff_times(s, st, a):
        haste = s.tr["haste"]
        for nm, (exp, stk) in st.self.items():
            if exp > st.t and nm in s.hastes:
                haste += s.hastes[nm]
        cast = a.cast
        if s.mod:
            cast = s.mod.cast(st, a, cast)
        cast *= (1 - haste / 100.0)
        rec = 0
        if a.gcd:
            rec = a.gcd_recast * (1 - haste / 100.0)
        return cast, rec

    # --- time advance
    def advance(s, st, t):
        while True:
            nxt = t
            ev = None
            for i, td in enumerate(st.tgt):
                for nm, v in td.items():
                    if v[2] <= nxt and v[2] <= v[0] + 1e-9:
                        nxt = v[2]; ev = ("tick", i, nm)
            if st.next_mp_tick <= nxt:
                nxt = st.next_mp_tick; ev = ("mp",)
            for j, e in enumerate(st.sched):
                if e[0] <= nxt:
                    nxt = e[0]; ev = ("sched", j)
            if ev is None:
                break
            st.t = nxt
            if ev[0] == "sched":
                t0, pot, kind, aoe, fall, m = st.sched.pop(ev[1])
                base = s.tr["mult"] * s.party_mult(st.t) * (m if m is not None else 1.0)
                nt = (s.n if s.mob_hp is None else 1) if aoe else 1
                for i in range(nt):
                    s.deal(st, i, pot * base * (1 - fall / 100.0 if i > 0 else 1), kind)
                    st.pet_dmg += pot * base * (1 - fall / 100.0 if i > 0 else 1) if kind == "pet" else 0
            elif ev[0] == "tick":
                i, nm = ev[1], ev[2]
                v = st.tgt[i][nm]
                s.deal(st, i, v[1] * v[3], "dot")
                v[2] += TICK
            else:
                if not (s.mod and s.mod.blocks_mp_regen(st)):
                    st.mp = min(10000, st.mp + MP_TICK + s.extra_mp(st))
                st.next_mp_tick += TICK
            if s.mob_hp is not None and s.killed(st):
                return
        st.t = max(st.t, t)

    def extra_mp(s, st):
        return 550 if s.has(st, "醒夢") else 0

    def deal(s, st, i, amt, kind):
        if amt <= 0:
            return
        if s.mob_hp is not None:
            if i != 0:
                return
            st.hp -= amt
        st.dmg += amt

    def killed(s, st):
        if st.hp <= 1e-6:
            st.kills.append(st.t)
            st.tgt = [dict() for _ in st.tgt]
            st.hp = s.mob_hp
            # next mob after a gap (MP ticks continue, statuses tick down)
            st.t += s.gap
            st.gcd_ready = max(st.gcd_ready, st.t); st.lock = max(st.lock, st.t)
            st.next_mp_tick = max(st.next_mp_tick, st.t)
            if s.mod:
                s.mod.on_new_mob(st)
            return True
        return False

    # --- apply an action at time st.t
    def apply(s, st, a, policy_note=None):
        n = s.n if s.mob_hp is None else 1
        mult = s.tr["mult"] * s.buff_mult(st, a) * s.party_mult(st.t)
        tot = 0.0
        for i in range(n):
            p = s.potency_of(st, a, i)
            tot += p
            s.deal(st, i, p * mult, "hit")
        if a.dot:
            nm, p, dur = a.dot
            for i in range(n if (a.aoe) else 1):
                st.tgt[i][nm] = [st.t + dur, p, st.t + TICK, mult * (s.mod.dot_mult(st, a) if s.mod else 1.0)]
        # combo bookkeeping
        if a.gcd:
            is_combo_step = any(a.id in [b.id for b in s.kit.values() if a.name in b.combo_from_names] for _ in [0])
            continues = any(a.name in b.combo_from_names for b in s.kit.values())
            hit = bool(a.combo and st.combo in a.combo and st.combo_until > st.t)
            if continues:
                st.combo_depth = (getattr(st, "combo_depth", 0) + 1) if hit else 1
                st.combo = a.name; st.combo_until = st.t + COMBO_WINDOW
            elif hit or not a.preserves:
                st.combo = None; st.combo_depth = 0
        # consume ready statuses
        for r in a.requires:
            if r.get("type") == "statusPresent":
                nm = r["status"]
                if nm.endswith("預備") or nm == a.proc_status:
                    st.self.pop(nm, None)
        if a.proc_status and a.proc_status in st.self and not (s.mod and s.mod.handles_status(a.proc_status)):
            st.self.pop(a.proc_status, None)
        if a.req_status_cost and not (s.mod and s.mod.handles_status(a.req_status_cost)):
            st.self.pop(a.req_status_cost, None)
        # grants
        for g in a.grants:
            if s.mod and s.mod.handles_status(g["name"]):
                continue
            if g["chance"] and s.rng is not None:
                if s.rng.random() < g["chance"] / 100.0:
                    st.self[g["name"]] = [st.t + g["dur"], 1]
            elif g["chance"]:
                c = st.credit.get(g["name"], 0) + g["chance"] / 100.0
                if c >= 1:
                    st.self[g["name"]] = [st.t + g["dur"], 1]; c -= 1
                st.credit[g["name"]] = c
            else:
                if g["name"].endswith("身形"):
                    for k in list(st.self):
                        if k.endswith("身形"):
                            st.self.pop(k)
                st.self[g["name"]] = [st.t + g["dur"], 1]
        for b in a.buffs:
            if s.mode == "solo" or True:
                st.self[b["name"]] = [st.t + (b["dur"] or DEFAULT_STATUS), 1]
        if a.haste:
            nm = a.name
            s.hastes[nm] = a.haste
            st.self[nm] = [st.t + (s.status_dur(a) or 20), 1]
        # gauges
        for res, amt in a.gauge_gain:
            st.gauge[res] = min(s.gauge_cap(res), st.gauge.get(res, 0) + amt)
        spent = False
        if a.gauge_cost and s.generic_cost(a):
            res, v = a.gauge_cost
            for r2 in (("黑魔元", "白魔元") if res == "黑魔元" else (res,)):
                st.gauge[r2] = max(0, st.gauge.get(r2, 0) - v)
            spent = True
        for res, amt in a.gauge_spend:
            if a.gauge_cost and s.generic_cost(a) and res == a.gauge_cost[0]:
                continue
            st.gauge[res] = 0 if amt == "all" else max(0, st.gauge.get(res, 0) - (amt or 0)); spent = True
        if not spent:
            for r in a.requires:
                if r.get("type") == "resourceAtLeast" and not r["resource"].endswith("不足"):
                    st.gauge[r["resource"]] = max(0, st.gauge.get(r["resource"], 0) - r["amount"])
        cost = s.mod.mp_cost(st, a) if s.mod else a.mp
        st.mp -= cost or 0
        if a.heal_eff:
            st.heal += a.heal_eff; st.shield += a.shield_eff
        if a.mitig:
            s.add_mitigation(st, a.mitig[0], a.mitig[1])
        if s.mod:
            s.mod.on_cast(st, a)
        s.put_cd(st, a, 0)
        st.log.append((round(st.t, 2), a.id, a.name, round(tot, 1)))

    def status_dur(s, a):
        m = re.search(r"持續時間：([0-9]+)秒", a.text)
        return int(m.group(1)) if m else None

    def gauge_cap(s, res):
        if res == "鬥氣":
            return 5
        if not hasattr(s, "_caps"):
            s._caps = {}
        if res not in s._caps:
            amts = [amt for a in s.kit.values() for r, amt in a.gauge_gain if r == res]
            s._caps[res] = 100 if any(x >= 5 for x in amts) else 3   # INF: unit-count gauges (cartridges etc.) cap 3
        return s._caps[res]

    # --- main loop
    def run(s, policy):
        s.setup(); s.hastes = {}
        for a in s.kit.values():
            if a.haste:
                s.hastes[a.name] = a.haste
        st = State(s.n if s.mob_hp is None else 1)
        st.kills = []; st.hp = s.mob_hp or 0
        st.sched = []; st.heal = 0.0; st.shield = 0.0; st.mitig = []; st.pet_dmg = 0.0
        if s.mod:
            s.mod.init(st)
        end = s.horizon
        guard = 0
        while guard < 5000:
            guard += 1
            t = max(st.gcd_ready, st.lock)
            if s.mob_hp is not None and len(st.kills) >= s.mobs:
                break
            if s.mob_hp is None and t >= end:
                break
            if s.mob_hp is not None and t > 2000:
                break
            nk = len(st.kills)
            s.advance(st, t)
            if s.mob_hp is not None and len(st.kills) != nk:
                continue
            a = policy.pick_gcd(s, st)
            if a is None:
                # nothing castable: try oGCDs, then wait
                o = policy.pick_ogcd(s, st, force=True)
                if o is not None:
                    s.apply(st, o); st.lock = st.t + LOCK
                    continue
                st.gcd_ready = st.t + 0.5
                st.idle = getattr(st, "idle", 0) + 0.5
                continue
            cast, rec = s.eff_times(st, a)
            start = st.t
            st.gcd_ready = start + max(rec, cast + (0.1 if cast > 0 else 0))
            finish = start + cast
            nk = len(st.kills)
            s.advance(st, finish)
            if s.mob_hp is not None and len(st.kills) != nk:
                continue
            st.t = finish
            s.apply(st, a); st.gcds += 1; st.last_gcd = a.id
            if s.mob_hp is not None and s.killed(st):
                continue
            st.lock = finish + (LOCK if cast == 0 else 0.1)
            # weave window
            weaves = 0
            while weaves < 2:
                now = st.lock
                if now + LOCK > st.gcd_ready + 1e-9:
                    o = policy.pick_ogcd(s, st, clip_only=True, now=now)
                    if o is None:
                        break
                else:
                    o = policy.pick_ogcd(s, st, now=now)
                    if o is None:
                        break
                nk = len(st.kills)
                s.advance(st, now)
                if s.mob_hp is not None and len(st.kills) != nk:
                    break
                st.t = now
                s.apply(st, o); weaves += 1
                st.lock = now + LOCK
                st.gcd_ready = max(st.gcd_ready, st.lock)
                if s.mob_hp is not None and s.killed(st):
                    break
        if s.mob_hp is None:
            s.advance(st, end)
        return st


# ------------------------------------------------------------------------------------------------
# Policy: ordered entries with atom conditions (engine vocabulary of src/Reimagined.Runs/Strategy.cs
# as used by work/lane-rotations/physical-dps; BLM atoms gauge:AF/UI/UH/POLY/PARADOX/AS, afford:id)
ATOM = re.compile(r"^(not\s+)?(.+)$")


class Policy:
    def __init__(s, gcd, ogcd):
        s.gcd = gcd; s.ogcd = ogcd

    def pick_gcd(s, sim, st):
        d = sim.duty_gcd(st)
        if d is not None:
            return d
        for e in s.gcd:
            a = sim.kit.get(e["action_id"])
            if a is None or not a.gcd:
                continue
            if not sim.usable(st, a):
                continue
            if all(cond(sim, st, c) for c in e.get("cond", [])):
                return a
        return None

    def pick_ogcd(s, sim, st, force=False, clip_only=False, now=None):
        t0 = st.t
        if now is not None:
            st.t = now
        try:
            d = sim.duty_ogcd(st, False)
            if d is not None and not clip_only:
                return d
            for e in s.ogcd:
                a = sim.kit.get(e["action_id"])
                if a is None or a.gcd:
                    continue
                if not sim.usable(st, a):
                    continue
                if not all(cond(sim, st, c) for c in e.get("cond", [])):
                    continue
                if clip_only:
                    w = st.waited.get(a.id)
                    if w is None:
                        st.waited[a.id] = st.t
                        continue
                    if st.t - w < 2.4 or not e.get("clip_ok", True):
                        continue
                st.waited.pop(a.id, None)
                return a
            if not clip_only:
                return sim.duty_ogcd(st, True)
            return None
        finally:
            st.t = t0


def cond(sim, st, c):
    c = c.strip()
    neg = False
    if c.startswith("not "):
        neg = True; c = c[4:].strip()
    if c.startswith("!"):
        neg = True; c = c[1:].strip()
    r = _cond(sim, st, c)
    return (not r) if neg else r


OPS = {">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, "<": lambda a, b: a < b, "==": lambda a, b: a == b, "!=": lambda a, b: a != b}


def _num(x):
    return float(x.rstrip("s"))


def _cond(sim, st, c):
    if c == "true":
        return True
    m = re.match(r"^combo\.last:(\d+)$", c)
    if m:
        a = sim.kit.get(int(m.group(1)))
        return a is not None and st.combo == a.name and st.combo_until > st.t
    m = re.match(r"^combo\.step\.hit(\d)$", c)
    if m:
        return st.combo is not None and st.combo_until > st.t and getattr(st, "combo_depth", 0) == int(m.group(1)) - 1
    m = re.match(r"^status\.self:(\S+?)(?:\s+(present|absent))?$", c)
    if m:
        h = sim.mod.status_ok(st, m.group(1)) if sim.mod and sim.mod.handles_status(m.group(1)) else sim.has(st, m.group(1))
        return h if m.group(2) != "absent" else not h
    m = re.match(r"^status\.self:(\S+)\s+remaining\s*(<=|<|>=|>)\s*([0-9.]+)s?$", c)
    if m:
        return OPS[m.group(2)](sim.remaining(st, m.group(1)), float(m.group(3)))
    m = re.match(r"^status\.target:(\S+?)(?:\s+(present|absent))?$", c)
    if m:
        h = max([sim.tgt_remaining(st, m.group(1))] + [sim.tgt_remaining(st, p) for p in sim.alias.get(m.group(1), ())]) > 0
        return h if m.group(2) != "absent" else not h
    m = re.match(r"^status\.target:(\S+)\s+remaining\s*(<=|<|>=|>)\s*([0-9.]+)s?$", c)
    if m:
        return OPS[m.group(2)](sim.tgt_remaining(st, m.group(1)), float(m.group(3)))
    m = re.match(r"^gauge:([^\s<>=!]+)\s*(>=|<=|==|!=|>|<)\s*(-?[0-9.]+)$", c)
    if m:
        v = sim.mod.gauge(st, m.group(1)) if sim.mod and sim.mod.gauge(st, m.group(1)) is not None else st.gauge.get(m.group(1), 0)
        return OPS[m.group(2)](v, float(m.group(3)))
    m = re.match(r"^cooldown\.ready:(\d+)$", c)
    if m:
        a = sim.kit.get(int(m.group(1)))
        return a is not None and sim.ready(st, a)
    m = re.match(r"^charges:(\d+)\s*(>=|<=|==|>|<)\s*([0-9]+)$", c)
    if m:
        a = sim.kit.get(int(m.group(1)))
        return a is not None and OPS[m.group(2)](sim.charges_avail(st, a), float(m.group(3)))
    m = re.match(r"^target\.ttk\s*(>=|<=|>|<)\s*([0-9.]+)s?$", c)
    if m:
        return OPS[m.group(1)](ttk_est(sim, st), float(m.group(2)))
    m = re.match(r"^enemies\.near\.target\((\d+)\)\s*(>=|<=|==|>|<)\s*(\d+)$", c)
    if m:
        n = sim.n if sim.mob_hp is None else 1
        return OPS[m.group(2)](n, float(m.group(3)))
    m = re.match(r"^mp\s*(>=|<=|>|<)\s*([0-9.]+)$", c)
    if m:
        return OPS[m.group(1)](st.mp, float(m.group(2)))
    m = re.match(r"^afford:(\d+)$", c)
    if m:
        a = sim.kit.get(int(m.group(1)))
        return a is not None and st.mp >= (sim.mod.mp_cost(st, a) if sim.mod else a.mp)
    m = re.match(r"^last_gcd:(\d+)$", c)
    if m:
        return st.last_gcd == int(m.group(1))
    if c == "in_combat":
        return st.in_combat
    m = re.match(r"^level\s*(>=|<=|>|<|==)\s*(\d+)$", c)
    if m:
        return OPS[m.group(1)](sim.L, float(m.group(2)))
    if c in ("target.boss",):
        return sim.mob_hp is None
    raise ValueError("unsupported atom " + c)


def ttk_est(sim, st):
    if sim.mob_hp is None:
        return 999.0
    # simple estimate: remaining hp / recent potency rate (fallback 40 potency/s)
    el = max(1.0, st.t - (st.kills[-1] if st.kills else 0))
    done = sim.mob_hp - st.hp
    rate = done / el if done > 0 else sim.mob_hp / 12.0
    return st.hp / max(rate, 1e-6)
