"""Melee / tank job modules: WAR (MRD), MNK (PGL), DRG (LNC), DRK, GNB.  Every rule below is read from the
TC 7.3 action / trait / status text (T1) unless a comment says INF (inference, no text) or T3 (outside source).

Common machinery (MT base class)
  * Module-owned gauges and statuses live in st.* attributes; the engine's st.gauge mirror is forced
    permissive (or set from the module) after every cast and the module re-checks the real value in usable().
  * potency() is the only hook the engine calls before it changes any state inside apply(); the module snapshots
    st.self / st.tgt there (st._pre) so on_cast() can repair what the generic engine got wrong:
      - "連擊成功：X" grants / buffs / DoTs / gauge gains are applied by the engine even when the combo was not
        continued (engine flaw); _police() restores the pre-cast state when the combo missed.
      - statuses that extend instead of refresh (戰場風暴 "延長30秒 最多60秒") are rebuilt from the snapshot.
  * sheet-less button replacement (replace() is not called by the engine) is emulated through potency/on_cast:
    WAR 裂石飛環/地毀人亡 -> 狂魂/混沌旋風, 蠻荒崩裂 -> 盡毀 resolve like the replaced action (Action rows 16465,
    16463, 36925); the replaced action ids stay usable as separate rows too.
  * data bug workaround (global, see _patch_kit): DRG 幻象衝 (7399) is dropped from the kit at Lv74+ because its
    replacedBy list wrongly contains 高跳; the module re-injects the row (hook wanted: fix build_skills).

Sources by job are cited next to each rule: "A<id>" Action text, "T<id>" Trait text, "S<id>" Status sheet text.
"""
import re
import sys

import sim as S
from jobmod import JobModule

CRIT = S.CRIT_GUARANTEED          # engine constant: guaranteed crit (and crit+DH) factor, INF
CRIT_RATE = 0.20                  # INF: crit probability of an ordinary weaponskill (only used for MNK chakra gain)
LITANY_MULT = 1.039               # INF: Battle Litany +10% crit rate -> ~ +10% x 0.40 crit bonus / (1 + 5% x 0.40)
BRO_PARTY_HITS = 1.2              # INF: other party members' damaging GCD hits per second feeding 義結金蘭：鬥氣 (3 x 0.4/s)
MP_RESTORE = 600                  # INF/T3: MP restored by one "恢復自身MP" hit (text gives no number)
DARKSIDE_BLOCKS_MP_REGEN = True   # S751 text "以戰鬥中不會自動恢復MP為代價"; action/trait text silent (INF which one is live)
LIVING_SHADOW_BLOOD = 0           # sheet cost of A16472 is empty (T1); text silent on any 暗血 cost
LIVING_SHADOW_HITS = 6            # INF/T3: number of scripted attacks in the 20 s
LIVING_SHADOW_FIRST = 2.2         # INF: first attack delay and spacing (s)
SALTED_EARTH_TICKS = 5            # A3639: 15 s of 3 s ticks (tick period 3 s = engine TICK, T3)

_PATCHED = False


def _patch_kit():
    """Re-inject DRG 幻象衝 (id 7399, Lv68-100, 380 potency, A7399) at Lv74+, where skills.json wrongly lists
    高跳 in its replacedBy.  Rebinds sim.kit and every module-level 'kit' that still points to the original."""
    global _PATCHED
    if _PATCHED:
        return
    _PATCHED = True
    orig = S.kit

    def kit(job, L, include_quest=True):
        out, tr = orig(job, L, include_quest)
        if job == "DRG" and L >= 74 and 7399 not in out:
            for a in S.skills()["DRG"]["actions"]:
                if a["id"] == 7399:
                    b = S.bracket(a, L)
                    if b:
                        out[7399] = S.build_act(a, b, {}, "DRG")
        return out, tr
    S.kit = kit
    for m in list(sys.modules.values()):
        try:
            if getattr(m, "kit", None) is orig:
                m.kit = kit
        except Exception:
            pass


_patch_kit()


def E(K, lst, i, cond, why):
    """append a candidate entry when action i is owned"""
    if i in K:
        lst.append({"action_id": i, "cond": list(cond), "why": [why]})


# =====================================================================================================
class MT(JobModule):
    OWNED = frozenset()
    PREFIX = ()
    HANDLES = set()

    def __init__(s, sim):
        JobModule.__init__(s, sim)
        s.L = sim.L
        s.K = sim.kit
        s.cond = {}                      # action id -> names granted only on "連擊成功："
        for a in sim.kit.values():
            ns = set()
            for ln in a.text.split("\n"):
                m = re.match(r"\s*連擊成功：(.+?)\s*$", ln)
                if m:
                    ns.add(m.group(1))
            s.cond[a.id] = ns

    # ---- helpers
    def have(s, i):
        return i in s.K

    def stk(s, st, nm):
        v = st.self.get(nm)
        return v[1] if v and v[0] > st.t + 1e-9 else 0

    def put(s, st, nm, dur, stacks=1):
        st.self[nm] = [st.t + dur, stacks]

    def party(s):
        return s.sim.mode == "party"

    def handles_status(s, nm):
        return nm in s.OWNED or (bool(s.PREFIX) and nm.startswith(s.PREFIX))

    def status_ok(s, st, nm):
        return s.sim.has(st, nm)

    def _snap(s, st, a):
        hit = bool(a.combo and st.combo in a.combo and st.combo_until > st.t)
        st._pre = {"id": a.id, "hit": hit, "self": {k: list(v) for k, v in st.self.items()},
                   "tgt": [{k: list(v) for k, v in d.items()} for d in st.tgt], "variant": None,
                   "combo": (st.combo, st.combo_until, getattr(st, "combo_depth", 0))}
        return st._pre

    def _police(s, st, a):
        """restore effects the engine applied although the combo was not continued"""
        pre = st._pre
        if not a.combo or pre["hit"]:
            return
        names = s.cond.get(a.id, ())
        for nm in names:
            old = pre["self"].get(nm)
            if old is None:
                st.self.pop(nm, None)
            else:
                st.self[nm] = list(old)
        if a.dot and "持續傷害" in names:
            nm = a.dot[0]
            for i, d in enumerate(st.tgt):
                old = pre["tgt"][i].get(nm)
                if old is None:
                    d.pop(nm, None)
                else:
                    d[nm] = list(old)

    def _extend(s, st, nm, add, cap):
        """statuses that extend by `add` s up to `cap` s total when already present (戰場風暴, 暗黑)"""
        old = st._pre["self"].get(nm)
        rem = max(0.0, old[0] - st.t) if old else 0.0
        st.self[nm] = [st.t + min(rem + add, cap), 1]

    def _extend_present(s, st, nm, add, cap):
        """+add s only if the status is currently present (IR / Berserk extend 戰場風暴 only when it exists)"""
        v = st.self.get(nm)
        if v and v[0] > st.t + 1e-9:
            v[0] = st.t + min(v[0] - st.t + add, cap)

    def _cd_shift(s, st, aid, secs):
        a = s.K.get(aid)
        if a is None:
            return
        key = s.sim.cd_key(a)
        if key is None or key not in st.cd:
            return
        st.cd[key] = [max(st.t, x - secs) for x in st.cd[key]]

    # ---- hooks
    def potency(s, st, a, p):
        pre = s._snap(st, a)
        return s.pot(st, a, p, pre)

    def pot(s, st, a, p, pre):
        return p

    def on_cast(s, st, a):
        s._police(st, a)
        s.after(st, a, st._pre)

    def after(s, st, a, pre):
        pass

    def is_ws(s, a):
        """damaging GCD (weaponskill / spell GCD)"""
        return bool(a.gcd and a.is_damage)


# =====================================================================================================
class WAR(MT):
    """MRD/WAR.  Sources: A38 狂暴 (3 stacks 15 s, weaponskills crit+DH, Lv40+ 戰場風暴 +10 s, cap 60); A7389 原初的解放
    (Lv70+: 3 stacks 15 s, 裂石飛環/地毀人亡 free + crit+DH, 戰場風暴 +10 s, Lv90 蠻荒崩裂預備 30 s, Lv96 原初的搏動
    -> 3 stacks 原初的怒震預備 / A36924); T249/T268 獸魂 gains on combo success (A37 +10, A42 +20, A45 +10,
    A16462 +20); A52 戰嚎 +50 獸魂, 2 charges, 60 s, Lv72+ 原初的混沌 30 s (T267); T157 (Lv66) FC/Decimate hit: 戰嚎
    CD -5 s (also A16463/A16465); A45/A16462 戰場風暴 +30 s up to 60 s; A25753 蠻荒崩裂 -> 盡毀預備 (Lv100, A36925).
    INF: IR/Berserk stack consumed by each use (the text says 3階); 搏動 counts FC/Decimate/IC/CC cast while IR is
    active; 原初的怒震預備 lasts 30 s; IC/CC under IR still cost 50 gauge and keep the IR stack."""
    JOBS = ("MRD", "WAR")
    NAME = "WAR beast gauge / Inner Release"
    OWNED = frozenset({"狂暴", "原初的解放", "原初的搏動", "蠻荒崩裂預備", "戰場風暴的持續時間延長10秒",
                       "發動原初的解放後為自身附加的蠻荒崩裂預備"})
    PREFIX = ("持續時間內，裂石飛環",)
    HANDLES = {"蠻荒崩裂", "原初的怒震"}
    SPEND = (49, 3549, 51, 3550, 16463, 16465)
    FCDEC = (49, 3549, 51, 3550)

    def init(s, st):
        st.beast = 0; st.ir = 0; st.ir_until = 0.0; st.pulse = 0; st.rend_until = 0.0
        st.gauge["獸魂"] = 100

    def _ir(s, st):
        return st.ir > 0 and st.t < st.ir_until - 1e-9

    def _rend(s, st):
        return st.rend_until > st.t + 1e-9

    def _nascent(s, st):
        return s.sim.has(st, "原初的混沌")

    def _variant(s, st, a):
        i = a.id
        if i == 3549 and 16465 in s.K and s._nascent(st) and st.beast >= 50:
            return 16465
        if i == 3550 and 16463 in s.K and s._nascent(st) and st.beast >= 50:
            return 16463
        if i == 25753 and 36925 in s.K and not s._rend(st) and s.sim.has(st, "盡毀預備"):
            return 36925
        return None

    def handles_cost(s, a):
        return a.id in s.SPEND

    def status_ok(s, st, nm):
        if nm in ("狂暴", "原初的解放") or nm.startswith("持續時間內，裂石飛環"):
            return s._ir(st)
        if nm == "原初的搏動":
            return st.pulse > 0
        if nm == "蠻荒崩裂預備":
            return s._rend(st)
        if nm.startswith("發動原初的解放後"):
            return s._rend(st) or s.sim.has(st, "盡毀預備")
        if nm == "戰場風暴的持續時間延長10秒":
            return False
        return s.sim.has(st, nm)

    def gauge(s, st, k):
        if k == "獸魂":
            return st.beast
        if k == "IRS":
            return st.ir if s._ir(st) else 0
        return None

    def usable(s, st, a):
        i = a.id
        if i in s.FCDEC:
            if s._variant(st, a):
                return True
            if s._ir(st) and i in (3549, 3550) and 7389 in s.K:     # only A7389 makes them free (A38 does not)
                return True
            return st.beast >= 50
        if i in (16463, 16465):
            return st.beast >= 50
        return True

    def pot(s, st, a, p, pre):
        v = s._variant(st, a)
        pre["variant"] = v
        if v:
            return s.K[v].potency * (1.0 if a.guaranteed_crit else CRIT)   # host 蠻荒崩裂 is already crit-multiplied
        if a.guaranteed_crit:
            return p
        if a.id in (3549, 3550) and s._ir(st) and 7389 in s.K:
            return p * CRIT
        if s.L < 70 and a.gcd and a.is_damage and s._ir(st):      # Berserk: every weaponskill (A38)
            return p * CRIT
        return p

    def after(s, st, a, pre):
        i = a.id; t = st.t; hit = pre["hit"]
        v = pre["variant"]
        eff = v or i
        ir_before = s._ir(st)
        R = st.beast
        # gauge gains (combo finishers only on combo success; A52 unconditional)
        for res, amt in a.gauge_gain:
            if res == "獸魂" and (not a.combo or hit):
                R = min(100, R + amt)
        if eff in s.SPEND:
            free = (not v) and eff in (3549, 3550) and ir_before and 7389 in s.K
            if free:
                st.ir -= 1
            else:
                R = max(0, R - 50)
            if eff in (16463, 16465):
                st.self.pop("原初的混沌", None)                  # A16463/A16465 取消原初的混沌
            if s.L >= 66 and 52 in s.K:
                s._cd_shift(st, 52, 5.0)                         # T157 / A16463 / A16465
            if s.L >= 96 and ir_before:                          # T568 原初的搏動
                st.pulse += 1
                if st.pulse >= 3:
                    st.pulse = 0
                    s.put(st, "原初的怒震預備", 30.0)            # INF duration
        elif s.L < 70 and ir_before and a.gcd and a.is_damage:   # Berserk stack per weaponskill
            st.ir -= 1
        if i == 7389:
            st.ir = 3; st.ir_until = t + 15.0; st.pulse = 0
            if s.L >= 90:
                st.rend_until = t + 30.0
            s._extend_present(st, "戰場風暴", 10.0, 60.0)
        elif i == 38:
            st.ir = 3; st.ir_until = t + 15.0
            if s.L >= 40:
                s._extend_present(st, "戰場風暴", 10.0, 60.0)
        elif i in (45, 16462) and hit:
            s._extend(st, "戰場風暴", 30.0, 60.0)
        elif i == 25753:
            if v == 36925:
                st.self.pop("盡毀預備", None)                    # the ready status was spent, engine re-granted it
            else:
                st.rend_until = 0.0
        st.beast = R
        st.gauge["獸魂"] = 100

    @classmethod
    def candidates(cls, K, L):
        G = []; O = []
        one = ["enemies.near.target(5)<=2"]; many = ["enemies.near.target(5)>=3"]
        E(K, G, 25753, [], "A25753/A36925: 蠻荒崩裂(預備) / 盡毀 ready after IR")
        E(K, G, 3549, ["status.self:原初的混沌 present", "gauge:獸魂>=50"] + one, "A16465: 原初的混沌 + 50 獸魂 -> 狂魂")
        E(K, G, 3550, ["status.self:原初的混沌 present", "gauge:獸魂>=50"] + many, "A16463: 原初的混沌 + 50 獸魂 -> 混沌旋風")
        if 7389 in K:
            E(K, G, 3549, ["status.self:原初的解放 present"] + one, "A7389: IR stacks make 裂石飛環 free")
            E(K, G, 3550, ["status.self:原初的解放 present"] + many, "A7389: IR stacks make 地毀人亡 free")
        E(K, G, 3549, ["gauge:獸魂>=81", "combo.last:37"] + one, "gauge cap 100: 暴風斬 adds 20")
        E(K, G, 3549, ["gauge:獸魂>=91"] + one, "gauge cap 100")
        E(K, G, 3550, ["gauge:獸魂>=50"] + many, "A3550 spend 50 獸魂 (AoE)")
        E(K, G, 49, ["gauge:獸魂>=50"] + one, "A49 原初之魂 (Lv35-53)")
        E(K, G, 51, ["gauge:獸魂>=50"] + many, "A51 鋼鐵旋風 (Lv45-59)")
        E(K, G, 3549, ["gauge:獸魂>=50", "combo.last:37"] + one, "spend 50 獸魂 inside the combo")
        E(K, G, 16462, ["combo.last:41"] + many, "A16462 秘銀暴風 combo after 超壓斧")
        E(K, G, 41, many, "A41 超壓斧 AoE combo start")
        E(K, G, 45, ["combo.last:37", "status.self:戰場風暴 remaining<=15"], "A45 戰場風暴 +30 s (cap 60)")
        E(K, G, 42, ["combo.last:37"], "A42 combo finisher +20 獸魂")
        E(K, G, 37, ["combo.last:31"], "A37 combo +10 獸魂")
        E(K, G, 31, [], "A31 combo start")
        E(K, O, 36924, ["status.self:原初的怒震預備 present"], "T568/A36924")
        E(K, O, 7389, [], "A7389 60 s")
        E(K, O, 38, [], "A38 狂暴 60 s")
        E(K, O, 52, ["charges:52>=2", "gauge:獸魂<=50"], "A52 2 charges, +50 獸魂 (avoid overcap)")
        E(K, O, 52, ["gauge:獸魂<=50", "status.self:原初的混沌 absent"], "A52 +50 獸魂, 原初的混沌")
        E(K, O, 7387, one, "A7387 動亂 420")
        E(K, O, 25752, many, "A25752 群山隆起 AoE")
        E(K, O, 7386, ["status.self:原初的解放 present"], "A7386 猛攻 in the IR window")
        E(K, O, 7386, [], "A7386 猛攻 150, 3 charges")
        return G, O


# =====================================================================================================
class MNK(MT):
    """PGL/MNK.  Sources: A53/A36945 連擊 / 猿舞連擊 (魔猿身形 -> guaranteed crit, 魔猿功力 +200), A74 雙龍腳 (grants
    魔猿功力 in 魔猿身形), A54/A36946 (needs 盜龍身形; 盜龍功力 +200), A61 雙掌打, A56/A36947 (needs 猛虎身形;
    猛虎功力 +150, side +60), A66 破碎拳 (2 stacks 猛虎功力), A62/A25767 AoE, A70, A16473; each form skill grants the next
    form 30 s (魔猿->盜龍->猛虎->魔猿).  A69 震腳 (3 stacks 20 s, 2 charges 40 s, ignore forms, needs no 脈輪 (Lv60:
    each form skill grants 脈輪 = T433)), A25764 必殺技 (1 kind -> 蒼氣砲/真空波, 2 kinds -> 翻天腳, 3 kinds ->
    爆裂腳/鳳凰舞, both nadi -> 鬥魂旋風腳/夢幻鬥舞), 蒼氣砲 -> 太陰鬥氣, 爆裂腳 -> 太陽鬥氣, 翻天腳 -> 太陰 else 太陽
    (A25765), every Blitz grants 無相身形 30 s; T160/T245 鬥氣 on weaponskill crit (80% / Lv74 100%); A36942 etc
    +5 only out of combat; A3547/A16474 cost 5 鬥氣; A7396 義結金蘭 (+5% dmg, 鬥氣 gain, cap 10; Lv88 self 100% else
    20%); A16476 六合星導腳 +80 per 鬥氣, clears 鬥氣; A7395/A25766 -> 乾坤鬥氣彈預備 / 絕空拳預備 handled by the engine.
    INF: 脈輪 label = the form granted by the skill; nadi never expire; 鬥氣 per Meditation press in combat = 1;
    start with 5 鬥氣 (pre-pull Meditation, text: non-combat press gives 5); crit rate CRIT_RATE; BRO_PARTY_HITS."""
    JOBS = ("PGL", "MNK")
    NAME = "MNK forms / chakra / Beast Chakra"
    FORMS = ("魔猿身形", "盜龍身形", "猛虎身形")
    OWNED = frozenset({"魔猿身形", "盜龍身形", "猛虎身形", "無相身形", "震腳", "太陰鬥氣", "太陽鬥氣", "太陰鬥氣和太陽鬥氣",
                       "太陰鬥氣及太陽鬥氣", "鬥氣", "義結金蘭：鬥氣", "攻擊必定暴擊", "猛虎功力", "魔猿功力", "盜龍功力"})
    PREFIX = ("自身發動魔猿身形、盜龍身形、猛虎身形",)
    HANDLES = {"夢幻鬥舞", "爆裂腳", "真空波", "翻天腳", "蒼氣砲", "鬥魂旋風腳", "鳳凰舞"}
    ELIXIR = (3545, 36948); FLINT = (25765,); PHOENIX = (25882, 25768); TORNADO = (3543, 25769)
    BLITZ = ELIXIR + FLINT + PHOENIX + TORNADO
    METER = (36940, 36941, 36942, 36943)
    SPEND5 = (25761, 25763, 3547, 16474)

    def __init__(s, sim):
        MT.__init__(s, sim)
        s.fskill = {}                 # action id -> 脈輪 class 1/2/3 (index of the form it grants)
        for a in sim.kit.values():
            if a.gcd and a.is_damage:
                for g in a.grants:
                    if g["name"] in s.FORMS:
                        s.fskill[a.id] = s.FORMS.index(g["name"])
        s.crit_forced = {a.id for a in sim.kit.values() if "「魔猿身形」中追加效果：攻擊必定暴擊" in a.text}
        s.opo_power = {}
        for a in sim.kit.values():
            m = re.search(r"「魔猿身形」中威力：(\d+)", a.text)
            if m:
                s.opo_power[a.id] = int(m.group(1))
        s.flank = {}
        for a in sim.kit.values():
            for c in a.cond_potency:
                if "側面" in (c.get("condition") or "") and c.get("value"):
                    s.flank[a.id] = c["value"]
        s.perstack = {}
        for a in sim.kit.values():
            for c in a.cond_potency:
                if c.get("perStack"):
                    s.perstack[a.id] = c["perStack"]

    def init(s, st):
        st.form = None; st.form_exp = 0.0; st.formless = 0.0; st.pb = 0; st.pb_exp = 0.0
        st.chakra = []; st.nadi = set(); st.C = 5 if s.L >= 15 else 0   # INF: pre-pull Meditation (A36940 text)
        st.bro_until = 0.0; st.bro_credit = 0.0; st.crit_credit = 0.0; st.last_sync = 0.0
        s._mirror(st)

    def _mirror(s, st):
        n = len(st.chakra); types = len(set(st.chakra))
        st.gauge["鬥氣"] = st.C
        st.gauge["脈輪"] = n
        st.gauge["同一身形的脈輪"] = n if types == 1 else 0
        st.gauge["不同身形的脈輪"] = n if types == 3 else 0

    def _bro(s, st):
        return st.bro_until > st.t + 1e-9

    def _cap(s, st):
        return 10 if s._bro(st) else 5

    def _sync(s, st):
        t = st.t; last = st.last_sync
        if t <= last:
            return
        st.last_sync = t
        if s.L >= 70 and st.bro_until > last:
            dt = min(t, st.bro_until) - last
            if dt > 0:
                st.bro_credit += dt * BRO_PARTY_HITS * 0.2
                while st.bro_credit >= 1.0:
                    st.bro_credit -= 1.0
                    st.C = min(10, st.C + 1)
        s._mirror(st)

    def _pb(s, st):
        return st.pb > 0 and st.t < st.pb_exp - 1e-9

    def _fl(s, st):
        return st.t < st.formless - 1e-9

    def _in(s, st, k):
        """in form k (0 魔猿, 1 盜龍, 2 猛虎): real form, 無相身形 or 震腳 (effects trigger, A25764 text)"""
        return s._fl(st) or s._pb(st) or (st.form == s.FORMS[k] and st.t < st.form_exp - 1e-9)

    def _real_form(s, st):
        if st.form is None or st.t >= st.form_exp - 1e-9:
            return 0
        return 1 + s.FORMS.index(st.form)

    def handles_cost(s, a):
        return a.id in s.BLITZ or a.id in s.SPEND5

    def status_ok(s, st, nm):
        s._sync(st)
        if nm in s.FORMS:
            return s._in(st, s.FORMS.index(nm))
        if nm == "無相身形":
            return s._fl(st)
        if nm == "震腳" or nm.startswith("自身發動魔猿身形"):
            return s._pb(st)
        if nm == "太陰鬥氣":
            return "lunar" in st.nadi
        if nm == "太陽鬥氣":
            return "solar" in st.nadi
        if nm in ("太陰鬥氣和太陽鬥氣", "太陰鬥氣及太陽鬥氣"):
            return len(st.nadi) == 2
        if nm == "鬥氣":
            return st.C > 0
        if nm == "義結金蘭：鬥氣":
            return s._bro(st)
        if nm in ("魔猿功力", "猛虎功力", "盜龍功力"):
            return s.stk(st, nm) > 0
        return False

    def text_ok(s, st, a, text):
        if "沒有附加任何脈輪" in text:
            return not st.chakra
        return False

    def _need(s, st):
        """kind of Blitz the next 震腳 should build: 1 = same form (蒼氣砲/真空波, 太陰), 3 = three forms (太陽)"""
        if "lunar" not in st.nadi:
            return 1
        if "solar" not in st.nadi:
            return 3
        return 1

    def _pbclass(s, st):
        if not s._pb(st) or len(st.chakra) >= 3:
            return 0
        if s._need(st) == 1:
            return 1 if not st.chakra else st.chakra[0] + 1
        for k in (1, 2, 3):
            if (k - 1) not in st.chakra:
                return k
        return 0                                          # PBCLASS k = use a skill of form k (1 魔猿 2 盜龍 3 猛虎)

    def gauge(s, st, k):
        s._sync(st)
        if k == "鬥氣":
            return st.C
        if k == "CHAKRA":
            return len(st.chakra)
        if k == "TYPES":
            return len(set(st.chakra))
        if k == "FORM":
            return s._real_form(st)
        if k == "FORMLESS":
            return 1 if (s._fl(st) or s._pb(st)) else 0
        if k == "PB":
            return st.pb if s._pb(st) else 0
        if k == "PBCLASS":
            return s._pbclass(st)
        if k == "NADI":
            return len(st.nadi)
        if k == "LUNAR":
            return 1 if "lunar" in st.nadi else 0
        if k == "SOLAR":
            return 1 if "solar" in st.nadi else 0
        return None

    def usable(s, st, a):
        s._sync(st)
        i = a.id
        n = len(st.chakra); types = len(set(st.chakra))
        if i in s.BLITZ:
            if n < 3:
                return False
            both = len(st.nadi) == 2
            if i in s.TORNADO:
                return both
            if both:
                return False
            if i in s.ELIXIR:
                return types == 1
            if i in s.FLINT:
                return types == 2
            return types == 3
        if i in s.SPEND5:
            return st.C >= 5
        if i in s.METER:
            return st.C < 5
        if i == 69:
            return not st.chakra and not s._pb(st)
        return True

    def pot(s, st, a, p, pre):
        i = a.id
        if i in s.crit_forced and s._in(st, 0) and not a.guaranteed_crit:
            p *= CRIT
        if i in s.opo_power and s._in(st, 0):
            p = max(p, s.opo_power[i])
        if i in s.flank and s.party() and s.stk(st, "猛虎功力") > 0:
            p = max(p, s.flank[i])
        if i in s.perstack:
            p += s.perstack[i] * st.C
        return p

    def after(s, st, a, pre):
        s._sync(st)
        i = a.id; t = st.t; L = s.L
        forced = False
        pb_was = s._pb(st)
        if i in s.fskill:
            # effects that depend on the form before this skill
            if i in s.crit_forced and s._in(st, 0):
                forced = True
            if i == 74 and s._in(st, 0) and "魔猿功力" in a.text:
                s.put(st, "魔猿功力", 30.0)
            if i == 61:
                s.put(st, "盜龍功力", 30.0)
            if i == 66:
                m = re.search(r"(\d)階猛虎功力", a.text)
                s.put(st, "猛虎功力", 30.0, int(m.group(1)) if m else 1)
            for nm, ids in (("魔猿功力", (53, 36945)), ("盜龍功力", (54, 36946)), ("猛虎功力", (56, 36947))):
                if i in ids and s.stk(st, nm) > 0:
                    st.self[nm][1] -= 1
                    if st.self[nm][1] <= 0:
                        st.self.pop(nm, None)
            cls = s.fskill[i]
            if s._pb(st):
                st.pb -= 1
                if L >= 60:
                    st.chakra.append((cls - 1) % 3)       # label = form the skill was used in (A25764 text)
            st.form = s.FORMS[cls]; st.form_exp = t + 30.0
            if st.formless > t and not s._pb(st) and not (st.pb == 0 and pb_was):
                st.formless = 0.0                             # T2 (guide S4/S6): 無相身形 is spent by the next form skill
        if i == 74 and False:
            pass
        # 鬥氣 from weaponskill crit (T160/T245) and 義結金蘭：鬥氣 (A7396)
        if a.gcd and a.is_damage and i != 16476:
            if L >= 38:
                pc = 1.0 if (forced or a.guaranteed_crit) else CRIT_RATE
                st.crit_credit += pc * (1.0 if L >= 74 else 0.8)
                while st.crit_credit >= 1.0:
                    st.crit_credit -= 1.0
                    st.C = min(s._cap(st), st.C + 1)
            if s._bro(st):
                st.bro_credit += 1.0 if L >= 88 else 0.2
                while st.bro_credit >= 1.0:
                    st.bro_credit -= 1.0
                    st.C = min(10, st.C + 1)
        if i in s.BLITZ:
            n = len(set(st.chakra))
            if i in s.TORNADO:
                st.nadi = set()
            elif i in s.ELIXIR:
                st.nadi.add("lunar")
            elif i in s.PHOENIX:
                st.nadi.add("solar")
            else:
                st.nadi.add("solar" if "lunar" in st.nadi else "lunar")
            st.chakra = []
            st.formless = t + 30.0
        elif i in (4262, 36950, 25769, 3543):
            st.formless = t + 30.0
        if i == 69:
            st.pb = 3; st.pb_exp = t + 20.0
        elif i == 7396:
            st.bro_until = t + 20.0; st.bro_credit = 0.0
        elif i in s.SPEND5:
            st.C = max(0, st.C - 5)
        elif i in s.METER:
            st.C = min(s._cap(st), st.C + 1)
        elif i == 16476:
            st.C = 0
        s._mirror(st)

    @classmethod
    def candidates(cls, K, L):
        G = []; O = []
        one = ["enemies.near.target(5)<=2"]; many = ["enemies.near.target(5)>=3"]
        E(K, G, 36950, [], "A36950 乾坤鬥氣彈預備")
        E(K, G, 36949, [], "A36949 絕空拳預備")
        for i in (25769, 3543, 36948, 3545, 25768, 25882, 25765):
            E(K, G, i, ["gauge:CHAKRA>=3"], "A25764 必殺技 with 3 脈輪")
        # 震腳 window: build the Blitz the nadi plan needs (class 1 = skills that grant 盜龍身形 ...)
        E(K, G, 74, ["gauge:PBCLASS==1", "status.self:魔猿功力 absent"], "A69/T433 震腳: 雙龍腳 gives 魔猿功力 in 魔猿身形/無相")
        E(K, G, 36945 if 36945 in K else 53, ["gauge:PBCLASS==1"], "A69 震腳: 猿舞連擊/連擊")
        E(K, G, 61, ["gauge:PBCLASS==2", "status.self:盜龍功力 absent"], "A69 震腳: 雙掌打")
        E(K, G, 36946 if 36946 in K else 54, ["gauge:PBCLASS==2"], "A69 震腳: 龍顎正拳/正拳")
        E(K, G, 66, ["gauge:PBCLASS==3", "status.self:猛虎功力 absent"], "A69 震腳: 破碎拳")
        E(K, G, 36947 if 36947 in K else 56, ["gauge:PBCLASS==3"], "A69 震腳: 虎襲崩拳/崩拳")
        # AoE forms
        E(K, G, 25767 if 25767 in K else 62, ["gauge:FORM<=1"] + many, "A25767/A62 AoE 魔猿")
        E(K, G, 16473, ["gauge:FORM==2"] + many, "A16473 四面腳 AoE 盜龍")
        E(K, G, 70, ["gauge:FORM==3"] + many, "A70 地烈勁 AoE 猛虎")
        # natural cycle 魔猿 -> 盜龍 -> 猛虎
        E(K, G, 74, ["gauge:FORM<=1", "gauge:PB<=0", "status.self:魔猿功力 absent"], "A74 grants 魔猿功力")
        E(K, G, 36945 if 36945 in K else 53, ["gauge:FORM<=1", "gauge:PB<=0"], "A53 連擊 (crit in 魔猿身形)")
        E(K, G, 61, ["gauge:FORM==2", "gauge:PB<=0", "status.self:盜龍功力 absent"], "A61 grants 盜龍功力")
        E(K, G, 36946 if 36946 in K else 54, ["gauge:FORM==2", "gauge:PB<=0"], "A54 正拳 needs 盜龍身形")
        E(K, G, 66, ["gauge:FORM==3", "gauge:PB<=0", "status.self:猛虎功力 absent"], "A66 grants 2 猛虎功力")
        E(K, G, 36947 if 36947 in K else 56, ["gauge:FORM==3", "gauge:PB<=0"], "A56 崩拳 needs 猛虎身形")
        E(K, G, 74 if 74 in K else 53, [], "unconditional fallback")
        E(K, O, 3547, ["gauge:鬥氣>=5"] + one, "A3547 Forbidden Chakra: spend 5 鬥氣")
        E(K, O, 16474, ["gauge:鬥氣>=5"] + many, "A16474 萬象鬥氣圈 AoE")
        E(K, O, 25761, ["gauge:鬥氣>=5"], "A25761 spend 5 鬥氣 (Lv15-53)")
        E(K, O, 25763, ["gauge:鬥氣>=5"] + many, "A25763 spend 5 鬥氣 AoE (Lv40-73)")
        E(K, O, 7395, [], "A7395 紅蓮極意 +15%")
        E(K, O, 7396, [], "A7396 義結金蘭")
        E(K, O, 25766, [], "A25766 疾風極意")
        E(K, O, 69, ["status.self:紅蓮極意 present"], "A69 震腳 inside 紅蓮極意")
        E(K, O, 69, ["charges:69>=2"], "A69 震腳 2 charges")
        E(K, O, 69, [], "A69 震腳")
        return G, O


# =====================================================================================================
class DRG(MT):
    """LNC/DRG.  Sources: combo chains A75 -> A36955 (龍槍 +10%) -> A25772 (DoT 45/24 s) -> A3556 -> A36952, and
    A75/A16479 -> A36954 -> A25771 -> A3554 -> A36952 (T247/T437/T582 renames); A36952 needs 龍尾大迴旋/龍牙龍爪
    combo success and grants 龍眼 (T247, Lv76) which is lost when another melee weaponskill is used; 龍眼 makes A75 ->
    A16479 and A86 -> A25770, both add 1 天龍眼 (T508, Lv90, max 2); A25773 costs 2 天龍眼; A3555 -> 紅蓮龍血 (+15%, 20 s)
    + 死者之岸預備 (T163) ; A16480 needs 紅蓮龍血 (Lv100: 渡星衝預備 which ends with 紅蓮龍血, T583); A92/A16478 -> 幻象衝預備
    15 s -> A7399; A96 -> 「龍炎昇預備」 30 s (T581, Lv92) -> A36953; A83 龍劍 next weaponskill crit 5 s (2 charges Lv88);
    A3557 戰鬥連禱 party crit +10% (LITANY_MULT, INF); A85 猛槍 +10% (engine).  INF: 天龍眼 does not expire."""
    JOBS = ("LNC", "DRG")
    NAME = "DRG chain / 龍眼 / 天龍眼"
    OWNED = frozenset({"龍眼", "天龍眼", "龍炎昇預備", "「龍炎昇預備」"})
    PREFIX = ("發動跳躍",)
    HANDLES = {"天龍點睛", "雲蒸龍變", "龍炎昇", "幻象衝"}
    MELEE_KEEP = (16479, 25770, 90)

    def init(s, st):
        st.focus = 0; st.dbk = 0.0; st.ls = 0.0; st.litany = 0.0
        st.gauge["天龍眼"] = 0

    def status_ok(s, st, nm):
        if nm == "天龍眼":
            return st.focus > 0
        if nm.startswith("發動跳躍"):
            return s.sim.has(st, "幻象衝預備")
        if nm in ("龍炎昇預備", "「龍炎昇預備」"):
            return s.sim.has(st, "龍炎昇預備")
        return s.sim.has(st, nm)

    def text_ok(s, st, a, text):
        if "龍尾大迴旋或龍牙龍爪" in text:
            return st.dbk > st.t + 1e-9
        return False

    def gauge(s, st, k):
        if k == "天龍眼":
            return st.focus
        if k == "DB":
            return 1 if st.dbk > st.t + 1e-9 else 0
        if k == "LS":
            return 1 if st.ls > st.t + 1e-9 else 0
        return None

    def usable(s, st, a):
        i = a.id
        if i == 36956 and not s.sim.has(st, "紅蓮龍血"):
            return False                                  # T583 渡星衝預備 ends with 紅蓮龍血
        return True

    def pot(s, st, a, p, pre):
        if st.litany > st.t + 1e-9:
            p *= LITANY_MULT
        if st.ls > st.t + 1e-9 and a.gcd and a.is_damage and not a.guaranteed_crit:
            p *= CRIT
        return p

    def dot_mult(s, st, a):
        return LITANY_MULT if st.litany > st.t + 1e-9 else 1.0

    def after(s, st, a, pre):
        i = a.id; t = st.t; hit = pre["hit"]
        if a.gcd and a.is_damage:
            if st.ls > t:
                st.ls = 0.0
            if i not in s.MELEE_KEEP:
                st.self.pop("龍眼", None)                 # T247 / T435: another melee weaponskill removes 龍眼
            st.dbk = t + 30.0 if (i in (3554, 3556) and hit) else 0.0
            if i == 36952 and any(g["name"] == "龍眼" for g in a.grants):
                s.put(st, "龍眼", 30.0)
            if i == 16477 and hit and any(g["name"] == "龍眼" for g in a.grants):
                s.put(st, "龍眼", 30.0)
            if i in (16479, 25770) and any(g["name"] == "天龍眼" for g in a.grants):
                st.focus = min(2, st.focus + 1)           # T508
        if i == 25773:
            st.focus = max(0, st.focus - 2)
        elif i == 83:
            st.ls = t + 5.0
        elif i == 3557:
            st.litany = t + 20.0
        elif i == 96 and any("龍炎昇預備" in g["name"] for g in a.grants):
            s.put(st, "龍炎昇預備", 30.0)
        elif i == 7399:
            st.self.pop("幻象衝預備", None)
        st.gauge["天龍眼"] = st.focus

    @classmethod
    def candidates(cls, K, L):
        G = []; O = []
        one = ["enemies.near.target(5)<=2"]; many = ["enemies.near.target(5)>=3"]
        E(K, G, 36952, [], "A36952 雲蒸龍變 after 龍尾大迴旋/龍牙龍爪")
        E(K, G, 3554, ["combo.last:25771" if 25771 in K else "combo.last:84"], "A3554 combo after 蒼天刺/直刺")
        E(K, G, 3556, ["combo.last:25772" if 25772 in K else "combo.last:88"], "A3556 combo after 櫻花繚亂/櫻花怒放")
        E(K, G, 25771 if 25771 in K else 84, ["combo.last:36954" if 36954 in K else "combo.last:78"], "A25771 combo after 前衝刺/貫通刺")
        E(K, G, 25772 if 25772 in K else 88, ["combo.last:36955" if 36955 in K else "combo.last:87"], "A25772 combo after 螺旋擊/開膛槍")
        E(K, G, 16477, ["combo.last:7397"] + many, "A16477 AoE combo finisher")
        E(K, G, 7397, ["combo.last:86"] + many, "A7397 AoE combo")
        E(K, G, 25770, [], "A25770 龍眼蒼天 (AoE) ")
        E(K, G, 86, many, "A86 AoE combo start")
        E(K, G, 16479, ["status.self:龍眼 present"] + one, "T247 龍眼 -> 龍眼雷電 (+天龍眼)")
        for st1 in ([75, 16479] if 16479 in K else [75]):
            E(K, G, 36955 if 36955 in K else 87, ["combo.last:%d" % st1, "status.self:龍槍 remaining<=10"] + one, "A36955 龍槍 +10% upkeep")
            E(K, G, 36954 if 36954 in K else 78, ["combo.last:%d" % st1] + one, "A36954 combo branch")
        E(K, G, 75, one, "A75 精準刺 combo start")
        E(K, O, 7399, [], "A7399 幻象衝 after 跳躍/高跳")
        E(K, O, 85, [], "A85 猛槍 +10%")
        E(K, O, 3557, [], "A3557 戰鬥連禱 (party crit)")
        E(K, O, 16478 if 16478 in K else 92, [], "A16478 高跳 -> 幻象衝預備")
        E(K, O, 3555, [], "A3555 武神槍 -> 紅蓮龍血 +15%")
        E(K, O, 16480, ["status.self:紅蓮龍血 present"], "A16480 墜星衝")
        E(K, O, 36956, ["status.self:紅蓮龍血 present"], "A36956 渡星衝")
        E(K, O, 7400, [], "A7400 死者之岸")
        E(K, O, 96, [], "A96 龍炎衝")
        E(K, O, 36953, [], "A36953 龍炎昇")
        E(K, O, 25773, ["gauge:天龍眼>=2"], "A25773 天龍點睛")
        E(K, O, 83, ["gauge:DB>=1"], "A83 龍劍 before 雲蒸龍變")
        E(K, O, 83, ["combo.last:36954"], "A83 龍劍 before 蒼天刺 (460)")
        E(K, O, 83, ["combo.last:78"], "A83 龍劍 before 直刺 (Lv<64)")
        E(K, O, 83, ["charges:83>=2"], "A83 龍劍 2 charges")
        return G, O


# =====================================================================================================
class DRK(MT):
    """DRK.  Sources: A16466/A16467 -> A16469/A16470 暗黑 (+10% damage, +30 s per cast, cap 60 s, MP 3000);
    S751 暗黑 text: no MP regen in combat (DARKSIDE_BLOCKS_MP_REGEN, INF which text is live); T158/T159 暗血 gains:
    A3632/A16468 +20 on combo success, 嗜血/血亂 effect +10 per weaponskill/spell hit (Lv66+); A7392/A7391 cost 50;
    A3625 嗜血 (Lv35-67) / A7390 血亂 (Lv68+) 3 stacks 15 s: 嗜血 effect = MP + 10 暗血 on every weaponskill/spell hit, one
    stack each (INF: per hit); 血亂 effect (S1972, Lv68-95) free 血濺/寂滅 + MP, one stack each; T572 (Lv96) 血濺 ->
    血紅亂 -> 報應 -> 戮山 and 寂滅 -> 刺穿, each uses one 血亂 stack (cost 'requires status') and restores MP;
    A3639 腐穢大地 50 x 5 ticks of 3 s, A25755 needs it; A16472 掠影示現 20 s pet 340/420, 暗影使者 570, 蔑視 620;
    A7393 至黑之夜 -> 暗技 (free 暗影波動/暗影鋒, INF: the shield always breaks).
    INF: MP_RESTORE 600 per hit that restores MP (not additive); LIVING_SHADOW_* script; 血亂 cast itself gives
    no blood (the '+10' parsed on A7390 belongs to the 嗜血 effect)."""
    JOBS = ("DRK",)
    NAME = "DRK blood / Darkside / Delirium / Living Shadow"
    OWNED = frozenset({"暗黑", "血亂", "血亂和嗜血", "嗜血", "腐穢大地", "暗技"})
    PREFIX = ("血亂和",)
    HANDLES = {"報應", "戮山", "血紅亂", "腐穢黑暗", "掠影示現"}
    PET_DAMAGE = True
    EDGE = (16466, 16467, 16469, 16470)
    CHAIN = (36928, 36929, 36930)
    SPEND = (7391, 7392)

    def init(s, st):
        st.B = 0; st.dark = 0.0; st.dl = 0; st.dl_until = 0.0; st.bw = 0; st.bw_until = 0.0
        st.da = False; st.salt = 0.0; st.chain = 0
        st.gauge["暗血"] = 100

    def _dl(s, st):
        return st.dl > 0 and st.t < st.dl_until - 1e-9

    def _bw(s, st):
        return st.bw > 0 and st.t < st.bw_until - 1e-9

    def _dark(s, st):
        return st.dark > st.t + 1e-9

    def handles_cost(s, a):
        return a.id in s.SPEND

    def status_ok(s, st, nm):
        if nm == "暗黑":
            return s._dark(st)
        if nm == "血亂" or nm.startswith("血亂和"):
            return s._dl(st)
        if nm == "嗜血":
            return s._bw(st)
        if nm == "腐穢大地":
            return st.salt > st.t + 1e-9
        if nm == "暗技":
            return st.da
        return s.sim.has(st, nm)

    def gauge(s, st, k):
        if k == "暗血":
            return st.B
        if k == "DL":
            return st.dl if s._dl(st) else 0
        if k == "CHAIN":
            return st.chain
        return None

    def blocks_mp_regen(s, st):
        return DARKSIDE_BLOCKS_MP_REGEN and s._dark(st)

    def mp_cost(s, st, a):
        if st.da and a.id in s.EDGE:
            return 0
        return a.mp

    def usable(s, st, a):
        i = a.id
        if i in s.SPEND:
            if s.L >= 96 and s._dl(st):
                return False                          # T572: the button is 血紅亂 / 刺穿
            if s._dl(st):
                return True                           # S1972 free
            return st.B >= 50
        if i == 36928:
            return s._dl(st) and st.chain == 0
        if i == 36929:
            return s._dl(st) and st.chain == 1
        if i == 36930:
            return s._dl(st) and st.chain == 2
        if i == 36931:
            return s._dl(st)
        return True

    def pot(s, st, a, p, pre):
        if a.id == 3639:
            return 0.0
        if a.is_damage and s._dark(st):
            p *= 1.10                                  # A16466 暗黑效果 +10%
        return p

    def _mp(s, st, n=MP_RESTORE):
        st.mp = min(10000, st.mp + n)

    def after(s, st, a, pre):
        i = a.id; t = st.t; hit = pre["hit"]
        B = st.B
        mp = False
        ws = a.gcd and a.is_damage
        # gauge gains of combo finishers (A3632 / A16468)
        if i not in (3625, 7390):
            for res, amt in a.gauge_gain:
                if res == "暗血" and (not a.combo or hit):
                    B = min(100, B + amt)
        if i in (3623, 16468) and hit:
            mp = True                                  # A3623 / A16468 連擊成功：恢復MP
        if i in s.SPEND:
            if s._dl(st) and s.L < 96:
                st.dl -= 1; mp = True                  # S1972
            else:
                B = max(0, B - 50)
        if i in s.CHAIN or i == 36931:
            st.dl -= 1; mp = True                      # cost 'requires status 血亂' + A36928.. 恢復自身MP
            st.chain = {36928: 1, 36929: 2, 36930: 0}.get(i, st.chain)
        elif ws:
            st.chain = 0
        if ws and s._bw(st):
            st.bw -= 1; mp = True
            if any("獲得10點暗血" in x.text for x in (s.K.get(3625), s.K.get(7390)) if x):
                B = min(100, B + 10)                   # T159 / A3625 / A7390
        if i in (3641, 3643):
            mp = True
        if mp:
            s._mp(st)
        # statuses and cooldown effects
        if i in s.EDGE:
            s._extend(st, "暗黑", 30.0, 60.0)
            st.dark = st.self.pop("暗黑")[0]
            st.self["暗黑"] = [st.dark, 1]
            if st.da:
                st.da = False
        elif i in (3625, 7390):
            st.bw = 3; st.bw_until = t + 15.0
            if i == 7390:
                st.dl = 3; st.dl_until = t + 15.0; st.chain = 0
        elif i == 7393:
            st.da = True                               # INF: shield breaks -> 暗技
        elif i == 3639:
            st.salt = t + 15.0
            m = s.sim.buff_mult(st, a) * (1.10 if s._dark(st) else 1.0)
            for k in range(1, SALTED_EARTH_TICKS + 1):
                s.sim.schedule(st, t + 3.0 * k, a.potency, kind="ground", aoe=True, mult=m)
        elif i == 16472:
            B = max(0, B - LIVING_SHADOW_BLOOD)
            s._shadow(st, t)
        st.B = B
        st.gauge["暗血"] = 100

    def _shadow(s, st, t):
        """A16472 scripted attacks (INF/T3 count and spacing; potencies from the tooltip)"""
        a = s.K[16472]
        m = re.search(r"英雄的掠影的攻擊威力：(\d+)", a.text)
        base = int(m.group(1)) if m else 340
        pots = [(base, False)] * LIVING_SHADOW_HITS
        if s.L >= 90:
            m2 = re.search(r"暗影使者的威力：(\d+)", a.text)
            pots[3] = (int(m2.group(1)) if m2 else 570, True)
        if s.L >= 100:
            m3 = re.search(r"掠影的蔑視的威力：(\d+)", a.text)
            pots[5] = (int(m3.group(1)) if m3 else 620, True)
        pots[0] = (base, True); pots[2] = (base, True)          # AoE members (text: falloff 25%)
        for k, (p, aoe) in enumerate(pots):
            s.sim.schedule(st, t + LIVING_SHADOW_FIRST * (k + 1), p, kind="pet", aoe=aoe, falloff=25.0 if aoe else 0.0)

    @classmethod
    def candidates(cls, K, L):
        G = []; O = []
        one = ["enemies.near.target(5)<=2"]; many = ["enemies.near.target(5)>=3"]
        E(K, G, 36932, [], "A36932 掠影的蔑視預備")
        E(K, G, 36930, ["combo.last:36929"], "T572 戮山")
        E(K, G, 36929, ["combo.last:36928"], "T572 報應")
        E(K, G, 36928, ["gauge:CHAIN<=0"] + one, "T572 血紅亂 (血亂)")
        E(K, G, 36931, many, "T572 刺穿 (血亂, AoE)")
        E(K, G, 7392, ["gauge:暗血>=50"] + one, "A7392 血濺 (free in 血亂 before Lv96)")
        E(K, G, 7391, ["gauge:暗血>=50"] + many, "A7391 寂滅")
        E(K, G, 7392, ["status.self:血亂 present"] + one, "S1972 血亂 free 血濺")
        E(K, G, 16468, ["combo.last:3621"] + many, "A16468 剛魂 combo")
        E(K, G, 3621, many, "A3621 釋放 AoE start")
        E(K, G, 3632, ["combo.last:3623"], "A3632 噬魂斬 +20 暗血")
        E(K, G, 3623, ["combo.last:3617"], "A3623 吸收斬 (MP)")
        E(K, G, 3617, [], "A3617 重斬")
        E(K, O, 7390, ["gauge:暗血<=70"], "A7390 血亂")
        E(K, O, 3625, [], "A3625 嗜血 (Lv35-67)")
        E(K, O, 16472, [], "A16472 掠影示現")
        E(K, O, 25757, ["status.self:暗黑 present"], "A25757 暗影使者")
        E(K, O, 3639, [], "A3639 腐穢大地")
        E(K, O, 25755, ["status.self:腐穢大地 present"], "A25755 腐穢黑暗")
        E(K, O, 3643, [], "A3643 精雕怒斬 540")
        for i in (16470, 16467):
            E(K, O, i, ["mp>=3000", "status.self:暗黑 remaining<=10"] + one, "A16470 keep 暗黑 up")
            E(K, O, i, ["mp>=3000"] + one, "A16470 spend MP")
        for i in (16469, 16466):
            E(K, O, i, ["mp>=3000"] + many, "A16469 AoE")
        E(K, O, 3641, many, "A3641 吸血深淵 AoE")
        return G, O


# =====================================================================================================
class GNB(MT):
    """GNB.  Sources: T257/T427 晶壤 (max 2, Lv88 3) from A16145/A16149 combo success (+1); A16164 血壤 +2 (Lv76) / +3 (Lv88);
    cost type 55 value 1 (sheet) for A16162 爆發擊, A16146 烈牙, A16163 命運之環, A25760 倍攻 (sheet value 1 used); A16138 無情 +20% (engine buff) -> 音速破預備 (T666); A16146 -> 猛獸爪 -> 凶禽爪 combo
    (requirement '滿足連擊條件' = engine combo chain) each granting 撕喉/裂膛/穿目預備 10 s for the 續劍 variants
    (A16156/A16157/A16158; 超高速 after 爆發擊 T426; 命運之印 after 命運之環 T575); 'ready statuses vanish when another
    weaponskill is used' (A16146 text); Lv100 血壤 -> 心有靈獅 30 s -> 崛起之心 -> 支配之心 -> 終結之心 combo."""
    JOBS = ("GNB",)
    NAME = "GNB cartridges / Gnashing Fang / Continuation"
    OWNED = frozenset({"晶壤"})
    HANDLES = {"倍攻", "命運之環", "烈牙", "爆發擊", "猛獸爪", "凶禽爪", "超高速"}
    SPEND = (16162, 16146, 16163, 25760)
    RDY = ("撕喉預備", "裂膛預備", "穿目預備", "超高速預備", "命運之印預備")

    def init(s, st):
        st.C = 0

    def _cap(s):
        return 3 if s.L >= 88 else 2

    def handles_cost(s, a):
        return a.id in s.SPEND

    def status_ok(s, st, nm):
        if nm == "晶壤":
            return st.C >= 1
        return s.sim.has(st, nm)

    def gauge(s, st, k):
        if k == "晶壤":
            return st.C
        return None

    def text_ok(s, st, a, text):
        if "滿足連擊條件" in text:
            need = "烈牙" if a.id == 16147 else "猛獸爪"
            return st.combo == need and st.combo_until > st.t
        return False

    def usable(s, st, a):
        i = a.id
        if i in s.SPEND:
            return st.C >= 1
        if i == 36938:
            return st.combo == "崛起之心" and st.combo_until > st.t
        if i == 36939:
            return st.combo == "支配之心" and st.combo_until > st.t
        return True

    def after(s, st, a, pre):
        i = a.id; hit = pre["hit"]
        if i in (16145, 16149) and hit:
            st.C = min(s._cap(), st.C + 1)               # T257 / A16149 連擊成功：晶壤
        if i in s.SPEND:
            st.C = max(0, st.C - 1)
        if i == 16164:
            m = re.search(r"附加(\d)階晶壤", a.text)
            st.C = min(s._cap(), st.C + (int(m.group(1)) if m else 3))
        if a.gcd and a.is_damage:
            keep = {g["name"] for g in a.grants}
            for nm in s.RDY:
                if nm not in keep:
                    st.self.pop(nm, None)                # A16146 etc.: 發動戰技會導致該效果消失
        st.self.pop("晶壤", None)
        # A16146 / A36937 chains 'preserve' the basic combo (sheet preservesCombo) but the engine overwrites st.combo with the
        # chain step name: stash the basic combo at the chain start and restore it at the chain end.
        if i in (16146, 36937):
            c = pre["combo"]
            st.stash = c if c[0] not in ("烈牙", "猛獸爪", "崛起之心", "支配之心") else (None, 0.0, 0)
        elif i in (36939, 16150):
            c = getattr(st, "stash", (None, 0.0, 0))
            st.combo, st.combo_until, st.combo_depth = c
            st.stash = (None, 0.0, 0)

    @classmethod
    def candidates(cls, K, L):
        G = []; O = []
        one = ["enemies.near.target(5)<=2"]; many = ["enemies.near.target(5)>=3"]
        for i in (16156, 16157, 16158, 25759, 36936):
            E(K, O, i, [], "續劍 variant while its ready status lasts (A16146 text)")
        E(K, G, 36939, ["combo.last:36938"], "A36939 終結之心")
        E(K, G, 36938, ["combo.last:36937"], "A36938 支配之心")
        E(K, G, 36937, ["status.self:心有靈獅 present"], "A36937 崛起之心")
        E(K, G, 25760, ["status.self:無情 present", "gauge:晶壤>=1"], "A25760 倍攻 inside 無情")
        E(K, G, 16153, ["status.self:音速破預備 present"], "A16153 音速破 (DoT 60 x 30 s)")
        E(K, G, 16150, ["combo.last:16147"], "A16150 凶禽爪")
        E(K, G, 16147, ["combo.last:16146"], "A16147 猛獸爪")
        E(K, G, 16146, ["status.self:無情 present", "gauge:晶壤>=1"], "A16146 烈牙 inside 無情")
        E(K, G, 16163, many + ["gauge:晶壤>=1"], "A16163 命運之環 AoE")
        E(K, G, 16162, ["gauge:晶壤>=1", "status.self:無情 present"] + one, "A16162 爆發擊 inside 無情")
        E(K, G, 16146, ["gauge:晶壤>=1"] + one, "A16146 烈牙")
        E(K, G, 16145, ["combo.last:16139", "gauge:晶壤>=2"] + one, "A16145 迅連斬 +1 晶壤 (cap 2/3)")
        E(K, G, 16162, ["gauge:晶壤>=2", "combo.last:16139"] + one, "A16162 avoid overcap")
        E(K, G, 16149, ["combo.last:16141"] + many, "A16149 惡魔殺 +1 晶壤")
        E(K, G, 16141, many, "A16141 惡魔切")
        E(K, G, 16145, ["combo.last:16139"], "A16145 迅連斬")
        E(K, G, 16139, ["combo.last:16137"], "A16139 殘暴彈")
        E(K, G, 16137, [], "A16137 利刃斬")
        E(K, O, 16138, [], "A16138 無情 +20%")
        E(K, O, 16164, ["gauge:晶壤<=0"], "A16164 血壤")
        E(K, O, 16165, [], "A16165 爆破領域 800" if 16165 in K else "A16144 危險帶 250")
        E(K, O, 16144, [], "A16144 危險帶")
        E(K, O, 16159, [], "A16159 弓形衝波 DoT 60 x 15 s")
        return G, O
