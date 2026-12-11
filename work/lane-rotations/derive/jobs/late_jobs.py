"""SAM / RDM / VPR / PCT job modules for sim.Sim (TC 7.3 text model, work/lane-rotations/derive).

Every number cites the TC 7.3 tooltip of the Action / Trait it comes from (ids below), the local
Action / ActionTransient / Status sheet, or is labelled INF (engine-modelling assumption) / T3
(outside knowledge, used only where the text is silent).  Text beats memory: several mechanics the
brief mentioned do not exist in the 7.3 TC text and are therefore NOT modelled:
  * VPR: no Noxious Gnash debuff and no "...毒預備" venom statuses -- 7.3 text uses 猛襲 (+10 %
    self damage, Action 34608) and the 銳牙【...】 potency-up statuses (Action 34610-34613).
  * RDM: no mana-imbalance rule appears in any RDM action or trait text (searched all brackets);
    gains are applied as written.
  * RDM 赤火光/赤神聖 carry sheet cost type 78 value 4 but no text spends mana; they spend 魔元集.

BLU feasibility (not built):
  * Data: skills.json has 130 BLU actions (82 with potency) but every row has level 1 and no
    parent/kit growth; the learnable set and unlock levels are derivable locally from AozAction /
    AozActionTransient (data/jobs/reference/blu-spells.json, 124 spells, actionUnlockLevel, built by
    tools/job_audit/build_blu_spells.py, column meanings INFERRED there).  So "which spells exist at
    level L" is derivable; "which 24 are on the bar" is a player choice, not data.
  * A module would need: (1) a loadout optimiser (choose 24 of the learned spells per level / role:
    tank stance 盾陣 vs DPS) -- combinatorial, a search over the slot set on top of derive.py's
    priority search; (2) BLU-specific states: Moon Flute / Bristle / Whistle / Tingle damage-up
    buffs, Waning Nocturne lockout, Surpanakha consecutive-use stacks, Phantom Flurry / Apokalypsis
    channels (need a channel hook in sim.py), Winged Reprobation / Bladed stacks, Mimicry role copy,
    Breath of Magic / Mortal Flame / Song of Torment DoTs (generic DoT already works); (3) mob
    "learned from" gating only matters for progression, not for a fixed-level rotation.
  * Verdict: the spell set is derivable from local data; a module is ~1 day of work plus a sim.py
    channel hook; not cheap enough for this pass.

Hooks wanted in sim.py (implemented inside the module instead):
  * pre_apply(st, a): this module snapshots the pre-cast state in potency(), which apply() calls
    first for target 0 (key = len(st.log), a.id).
  * gcd_recast(st, a, r): the module rewrites a.gcd_recast inside cast() (eff_times reads it right
    after calling module.cast()) for 繪靈幻景 -25 % and fast 彩虹點滴.
  * resource_ok(st, res, amount): resourceAtLeast reads st.gauge directly, so the module mirrors
    synthetic keys (黑魔元、白魔元各, 黑魔元與白魔元各, 魔元集, 劍壓, 祖靈力, 靈力值, 調色值).
  * haste keyed by status: sim.hastes is keyed by the granting action name, so two grantors of the
    same haste status stack; the module registers the status name and drops the carriers.
  * extra_actions(job, L): kit() drops 赤火光/赤神聖 from L82 (replacedBy 25855/25856 at 82) and
    skills.json lacks 顯貴衝擊 (37006); the module injects them into sim.kit.
"""
import re
import copy

from jobmod import JobModule
import sim as S

T_EPS = 1e-9


def _on(st, exp):
    return exp is not None and exp > st.t + T_EPS


class LateBase(JobModule):
    HASTE = {}          # status name -> list of carrier action names (haste % read from the carrier Act)
    DEBUG = True        # impossible-cast asserts (raise) -- see test_late_jobs.py

    def __init__(s, sim):
        s.sim = sim
        s.L = sim.L
        s.K = sim.kit
        s._snapkey = None
        s.pre = None
        s.inject()
        s.base_rec = {i: a.gcd_recast for i, a in s.K.items()}

    def inject(s):
        pass

    # ------------------------------------------------------------ shared helpers
    def init(s, st):
        if not hasattr(s.sim, "hastes"):
            s.sim.hastes = {}   # derive._readable calls init() before Sim.run() creates it
        for nm, car in s.HASTE.items():
            v = [s.K[i].haste for i in s.K if s.K[i].name in car and s.K[i].haste]
            if v:
                s.sim.hastes[nm] = max(v)
        st.swift_exp = None
        s.setup(st)

    def setup(s, st):
        pass

    def has(s, st, nm):
        return s.sim.has(st, nm)

    def pre_has(s, st, nm):
        v = s.pre["self"].get(nm) if s.pre else None
        return v is not None and v[0] > st.t + T_EPS

    def restore(s, st, nm):
        v = s.pre["self"].get(nm)
        if v is not None:
            st.self[nm] = list(v)
        else:
            st.self.pop(nm, None)

    def proc(s, st, key, chance):
        """chance in 0..1; sim.rng (seeded runs) or deterministic credit like the engine / blm.py"""
        if chance >= 1:
            return True
        if s.sim.rng is not None:
            return s.sim.rng.random() < chance
        c = st.credit.get(key, 0.0) + chance
        if c >= 1 - 1e-9:
            st.credit[key] = c - 1
            return True
        st.credit[key] = c
        return False

    def potency(s, st, a, p):
        key = (len(st.log), a.id)
        if s._snapkey != key:
            s._snapkey = key
            s.pre = {"self": {k: list(v) for k, v in st.self.items()}, "gauge": dict(st.gauge),
                     "hit": bool(a.combo and st.combo in a.combo and st.combo_until > st.t),
                     "combo": st.combo, "last_gcd": st.last_gcd}
            s.snap(st, a)
        return s.pot(st, a, p)

    def snap(s, st, a):
        pass

    def pot(s, st, a, p):
        return p

    def on_cast(s, st, a):
        for nm, car in s.HASTE.items():
            for c in car:
                st.self.pop(c, None)
        s.oncast(st, a)
        s.mirror(st)

    def oncast(s, st, a):
        pass

    def mirror(s, st):
        pass

    def swift_on(s, st):
        return _on(st, st.swift_exp)

    def check(s, ok, msg):
        if s.DEBUG and not ok:
            raise AssertionError(msg)


def _rx(text, pat, default=None, cast=int):
    m = re.search(pat, text or "")
    return cast(m.group(1)) if m else default


# =================================================================================================
class SAM(LateBase):
    """Samurai.
    T1 facts (Action / Trait ids):
     7867 居合術: 1 閃 -> 彼岸花 7489, 2 -> 天下五劍 7488, 3 -> 紛亂雪月花 7487; 天道 turns them into
          天道五劍 36965 / 天道雪月花 36966 ("自身附加N種閃" = exactly N Sen, text of 7867).
     Sen: 雪風 7480 -> 雪之閃, 月光 7481 / 滿月 7484 -> 月之閃, 花車 7482 / 櫻花 7485 -> 花之閃, all
          "連擊成功" (combo success); Kenki gains of the combo steps are also "連擊成功".
     劍氣 (sheet cost 39) gains/costs as parsed per bracket; cap 100 (engine rule, gains >= 5).
     劍壓 (sheet cost 63): +1 per Iaijutsu (7489/7488/7487 from L80 text), 奧義斬浪 25781 "+1階",
          max 3 (16487 text); 照破 16487 needs 3, spends all.
     葉隱 7495: each Sen -> 10 Kenki.  cost type 40 = Sen count (7489 1 / 7488 2 / 7487 3 / 7495 0).
     明鏡止水 7499: weaponskills count as combo success; 月光 -> 風月, 花車 -> 風花; ends after 3
          weaponskills other than Iaijutsu (and 奧義斬浪 from L90) or 20 s; Trait 443 2 charges L76;
          L100 bracket / Trait 593: 天道 30 s.
     Trait 277 L74: Iaijutsu cast 1.3 s; non-彼岸花 Iaijutsu grant 燕回返預備 30 s.  燕回返 16483
          re-casts the last Iaijutsu (not 彼岸花): 回返五劍 16485 / 回返雪月花 16486 / 天道回返五劍
          36967 / 天道回返雪月花 36968 (each "滿足發動條件後，燕回返變為...").
     意氣衝天 16482: +50 Kenki, 奧義斬浪預備 (L90), 殘心預備 (L96); 奧義斬浪 25781 -> 回返斬浪 25782
          ("該技能發動後變為回返斬浪"); 殘心 36964 needs 殘心預備 + 50 Kenki.
     風月 (+13 % from L78, 7478 text) / 風花 (-13 % recast, 7479 text) 40 s.  Trait 591 L94:
          紅蓮/閃影 recast 60 s (sheet 120).  燕飛 7486 "「燕飛效果提高」狀態中威力" value per bracket.
    INF: 3 Meikyo stacks per use ("發動3次...後取消"); 燕回返 re-casts do not use a Meikyo stack;
     天道 is consumed by a 天道 Iaijutsu; 默想 (channel, Kenki rate not in text) and 心眼/天眼通 (Kenki
     only after taking a hit, no incoming damage in the party model) are not used.
    """
    JOBS = ("SAM",)
    NAME = "SAM Sen/Kenki/Meditation/Meikyo/Tsubame (late_jobs.py)"
    IAI = {7489: 1, 7488: 2, 7487: 3, 36965: 2, 36966: 3}
    KAESHI = {16485: 7488, 16486: 7487, 36967: 36965, 36968: 36966}
    NOT_WS = set(IAI) | set(KAESHI) | {25781, 25782, 7497, 7867, 16483}
    SEN = {"雪之閃": "setsu", "月之閃": "getsu", "花之閃": "ka"}
    HANDLES = {"彼岸花", "天下五劍", "紛亂雪月花", "天道五劍", "天道雪月花", "回返五劍", "回返雪月花",
               "天道回返五劍", "天道回返雪月花", "照破", "奧義斬浪", "回返斬浪", "葉隱", "明鏡止水",
               "陣風", "士風", "月光", "花車", "雪風", "滿月", "櫻花"}
    SOURCES = ["Action 7867/7489/7488/7487/36965/36966 text (Sen count)", "Action 7480/7481/7482/7484/7485 (Sen, 連擊成功)",
               "Action 16487 (劍壓 3, spend all)", "Action 7499 + Trait 443/593 (明鏡止水)", "Trait 277 (Iaijutsu 1.3 s, 燕回返預備)",
               "Action 16482/25781/25782/36964", "Trait 591 (紅蓮/閃影 60 s)", "Action 7495 (葉隱 10 Kenki per Sen)"]
    HASTE = {"風花": ["士風", "櫻花"]}

    def setup(s, st):
        st.sen = set(); st.mk = 0; st.mk_exp = None; st.last_iai = None; st.namikiri = 0
        st.gauge["劍壓"] = 0; st.gauge["劍氣"] = 0
        a = s.K.get(7478)
        s.fug_dur = next((g["dur"] for g in a.grants if g["name"] == "風月"), 40) if a else 40
        a = s.K.get(7479)
        s.fuka_dur = next((g["dur"] for g in a.grants if g["name"] == "風花"), 40) if a else 40

    def mk_on(s, st):
        return st.mk > 0 and _on(st, st.mk_exp)

    def handles_status(s, nm):
        return "之閃" in nm or nm == "劍壓" or nm in ("明鏡止水", "Kenpu")

    def status_ok(s, st, nm):
        if "之閃" in nm:
            return len(st.sen) > 0
        if nm == "明鏡止水":
            return s.mk_on(st)
        if nm in ("劍壓", "Kenpu"):
            return st.gauge.get("劍壓", 0) > 0
        return s.has(st, nm)

    def text_ok(s, st, a, text):
        n = _rx(text, r"自身附加(\d)種閃")
        if n is not None:
            return len(st.sen) == n
        return False

    def handles_cost(s, a):
        return bool(a.gauge_cost) and a.gauge_cost[0] in ("cost40", "劍壓")

    def usable(s, st, a):
        i = a.id
        if i in (7867, 16483, 7497, 7498, 36962):
            return False   # placeholder buttons / channel & on-hit actions (INF, see class doc)
        if i in (7488, 7487) and s.L >= 100 and s.has(st, "天道"):
            return False   # replaced by 天道五劍 / 天道雪月花 (Trait 593)
        if i in s.KAESHI:
            return s.has(st, "燕回返預備") and st.last_iai == s.KAESHI[i]
        if i == 25782:
            return st.namikiri > 0
        if i == 7495:
            return len(st.sen) > 0
        return True

    def cast(s, st, a, c):
        if a.id in s.IAI and c > 0 and s.L >= 74:
            return 1.3   # Trait 277
        return c

    def recast(s, st, a, r):
        if a.id in (7496, 16481) and s.L >= 94:
            return 60.0  # Trait 591
        return r

    def snap(s, st, a):
        s.pre["mk"] = s.mk_on(st)
        s.pre["sen"] = set(st.sen)

    def pot(s, st, a, p):
        if a.gcd and a.combo and s.mk_on(st) and a.id not in s.NOT_WS:
            q = max(a.combo.values())
            if s.sim.mode == "party" and a.pos:
                q = max([q] + [x["value"] for x in a.pos if x["combo"]])
            p = max(p, q)
        if a.id == 7486 and s.has(st, "燕飛效果提高"):
            p = max(p, _rx(a.text, r"「燕飛效果提高」狀態中威力：(\d+)", p))
        return p

    def oncast(s, st, a):
        i = a.id; pre = s.pre
        mk = pre["mk"]
        if a.gcd and a.combo and i not in s.NOT_WS:
            succ = pre["hit"] or mk
            if not succ:
                st.gauge["劍氣"] = pre["gauge"].get("劍氣", 0)
                s.restore(st, "風月"); s.restore(st, "風花")
            else:
                for nm, k in s.SEN.items():
                    if nm in a.text:
                        st.sen.add(k)
                if mk and i == 7481:
                    st.self["風月"] = [st.t + s.fug_dur, 1]
                if mk and i == 7482:
                    st.self["風花"] = [st.t + s.fuka_dur, 1]
        if a.gcd and mk and i not in s.NOT_WS:
            st.mk -= 1
        if i in s.IAI:
            s.check(len(pre["sen"]) == s.IAI[i], "SAM %s with %d Sen" % (a.name, len(pre["sen"])))
            st.sen = set(); st.last_iai = i
            if "劍壓" in a.text and st.in_combat:
                st.gauge["劍壓"] = min(3, pre["gauge"].get("劍壓", 0) + 1)
            if i in (36965, 36966):
                st.self.pop("天道", None)
        elif i == 25781:
            st.namikiri = 1
            if "劍壓" in a.text:
                st.gauge["劍壓"] = min(3, pre["gauge"].get("劍壓", 0) + 1)
        elif i == 25782:
            st.namikiri = 0
        elif i in s.KAESHI:
            st.last_iai = None
        elif i == 7499:
            s.restore(st, "風月"); s.restore(st, "風花")
            st.mk = 3; st.mk_exp = st.t + (_rx(a.text, r"持續時間：(\d+)秒", 20))
        elif i == 7495:
            st.gauge["劍氣"] = min(100, pre["gauge"].get("劍氣", 0) + 10 * len(pre["sen"]))
            st.sen = set()
        elif i == 16487:
            s.check(pre["gauge"].get("劍壓", 0) >= 3, "SAM Shoha without 3 Meditation")
        if not s.mk_on(st):
            st.mk = 0

    def gauge(s, st, k):
        g = {"SEN": len(st.sen), "SETSU": int("setsu" in st.sen), "GETSU": int("getsu" in st.sen), "KA": int("ka" in st.sen),
             "KENKI": st.gauge.get("劍氣", 0), "Kenki": st.gauge.get("劍氣", 0), "MED": st.gauge.get("劍壓", 0),
             "Kenpu": st.gauge.get("劍壓", 0), "MEIKYO": st.mk if s.mk_on(st) else 0, "NAMIKIRI": st.namikiri,
             "TENDO": int(s.has(st, "天道"))}
        return g.get(k)

    @classmethod
    def candidates(cls, K, L):
        h = lambda i: i in K
        start = 36963 if h(36963) else 7477
        fuko = 25780 if h(25780) else 7483
        G = []
        def E(i, c, why):
            if h(i):
                G.append({"action_id": i, "cond": c, "why": why})
        E(25782, [], ["回返斬浪 (25782) after 奧義斬浪, same potency"])
        E(25781, ["status.self:風月 present"], ["奧義斬浪 needs 奧義斬浪預備 (16482 L90)"])
        E(25781, [], ["奧義斬浪 fallback"])
        for k in (36968, 16486):
            E(k, [], ["燕回返 re-cast of the last 雪月花 (Trait 277)"])
        for k in (36967, 16485):
            E(k, ["enemies.near.target(5)>=2"], ["燕回返 re-cast of 五劍 (AoE)"])
        E(36966, ["gauge:SEN>=3"], ["天道雪月花 at 3 Sen (Trait 593)"])
        E(7487, ["gauge:SEN>=3"], ["紛亂雪月花 at 3 Sen"])
        E(36965, ["gauge:SEN==2", "enemies.near.target(5)>=3"], ["天道五劍 AoE"])
        E(7488, ["gauge:SEN==2", "enemies.near.target(5)>=3"], ["天下五劍 AoE at 2 Sen"])
        E(7489, ["gauge:SEN==1", "status.target:持續傷害 remaining<=3", "target.ttk>=24"], ["彼岸花 DoT 60 s at 1 Sen"])
        E(7489, ["gauge:SEN==1", "status.target:持續傷害 remaining<=3"], ["彼岸花 refresh"])
        E(7481, ["gauge:MEIKYO>=1", "gauge:GETSU==0"], ["明鏡止水: 月光 = combo success (月之閃, 風月)"])
        E(7482, ["gauge:MEIKYO>=1", "gauge:KA==0"], ["明鏡止水: 花車 = combo success (花之閃, 風花)"])
        E(7480, ["gauge:MEIKYO>=1", "gauge:SETSU==0"], ["明鏡止水: 雪風 (雪之閃)"])
        E(7481, ["combo.last:7478"], ["月光 combo"])
        E(7482, ["combo.last:7479"], ["花車 combo"])
        E(7480, ["combo.last:%d" % start, "gauge:SETSU==0"], ["雪風 for 雪之閃"])
        E(7478, ["combo.last:%d" % start, "status.self:風月 remaining<=8"], ["陣風 keeps 風月"])
        E(7479, ["combo.last:%d" % start, "status.self:風花 remaining<=8"], ["士風 keeps 風花"])
        E(7478, ["combo.last:%d" % start, "gauge:GETSU==0"], ["陣風 -> 月光 for 月之閃"])
        E(7479, ["combo.last:%d" % start, "gauge:KA==0"], ["士風 -> 花車 for 花之閃"])
        E(7478, ["combo.last:%d" % start], ["陣風 combo"])
        E(7479, ["combo.last:%d" % start], ["士風 combo"])
        for k in (7484, 7485):
            E(k, ["combo.last:%d" % fuko, "enemies.near.target(5)>=3"], ["AoE combo finisher (Sen + buff)"])
        E(fuko, ["enemies.near.target(5)>=3"], ["AoE starter"])
        E(start, [], ["combo starter"])
        O = []
        def O_(i, c, why):
            if h(i):
                O.append({"action_id": i, "cond": c, "why": why})
        O_(7499, ["gauge:SEN==0", "gauge:MEIKYO==0"], ["明鏡止水: 3 combo-free weaponskills"])
        O_(7499, ["gauge:MEIKYO==0"], ["明鏡止水"])
        O_(16482, ["gauge:KENKI<=50"], ["意氣衝天 +50 Kenki"])
        O_(36964, [], ["殘心 940"])
        O_(16481, [], ["閃影 800 (25 Kenki)"])
        O_(7496, ["enemies.near.target(5)>=2"], ["紅蓮 AoE"])
        O_(16487, [], ["照破 at 3 劍壓"])
        O_(7490, ["gauge:KENKI>=75"], ["震天 Kenki dump near cap"])
        O_(7490, ["gauge:KENKI>=50"], ["震天"])
        O_(7490, [], ["震天"])
        O_(7491, ["enemies.near.target(5)>=3"], ["九天 AoE"])
        return G, O


# =================================================================================================
class RDM(LateBase):
    """Red Mage.
    T1: 黑魔元 / 白魔元 gains as parsed per bracket (e.g. 7505 +6 black, 7507 +6 white, 7503/7524/37004 +2/+2,
     7525 +11 black, 16530 / 25858 +4/+4, 37006 +3/+3 from the ActionTransient row); cap 100 (engine).
     Enchanted melee (7527 20 each, 7528 / 7529 / 37002 / 37003 15 each, 7530 20, 16528 5) need AND spend
     both manas ("黑魔元、白魔元各N點"; sheet cost type 43 value N).  魔法劍術 (7521 text): 3 stacks,
     the six enchanted melee skip the mana cost (16528 is not in the list).
     Trait 482 L68: each enchanted melee hit +1 魔元集 (max 3); at 3 stacks 赤雷電/赤大雷電/赤中雷電 ->
     赤火光 7525 and 赤勁風 family -> 赤神聖 7526 (Trait 483).  7525: 20 % 赤火焰預備, 100 % if white >
     black at cast; 7526 mirror.  16530 焦熱 after 赤火光/赤神聖, 25858 決斷 after 焦熱 (combo text).
     Trait 216 連續魔法: casting a spell with a cast time grants it (15 s); next cast spell instant;
     any non-ability other action removes it.  7505/25855 and 7507/25856: 50 % 赤火焰預備 / 赤巨岩預備.
     7518 促進 20 s: one 赤(大)雷電/赤(大)勁風/衝擊 (散碎 below L66) instant, 衝擊 +50, guaranteed proc;
     Trait 485 2 charges L88; Trait 621 L96 顯貴衝擊預備 30 s -> 顯貴衝擊 37006 (ActionTransient 37006:
     600, -55 %, +3/+3, replaces 激盪/衝擊; Action sheet: level 96, no cast column, MP 400 by the same
     columns that give 激盪 200 -- INF on the MP column).
     7520 鼓勵: +5 % own *magic* damage 20 s (party part not simulated); Trait 620 荊棘環繞預備.
     7521 魔元化: 魔法劍術 x3, 魔元化 x5 (L78) / x6 (L90) +5 % magic damage; Trait 622 L100 光芒四射預備
     after all 魔元化 stacks are used; "此技能會中斷連擊".  7561 即刻詠唱 10 s; 7562 醒夢 21 s.
    INF: 魔元化 stacks are used one per GCD; 魔法劍術 is used before mana; the finisher chain (焦熱/決斷)
     breaks on any other GCD; 魔劃圓斬 二段/三段 need the previous step as the last GCD; 鼓勵/魔元化
     do not raise physical damage (text says 魔法攻擊); Lucid 550 MP per tick as in blm.py.
    """
    JOBS = ("RDM",)
    NAME = "RDM dual mana/Dualcast/finishers (late_jobs.py)"
    MELEE_EN = {7527: 20, 7528: 15, 7529: 15, 7530: 20, 37002: 15, 37003: 15}
    MELEE_ALL = set(MELEE_EN) | {16528}
    VTH = {7505, 25855, 16524}
    VAE = {7507, 25856, 16525}
    ACCEL = {7505, 7507, 25855, 25856, 16526, 7509}
    JOLT = {7503, 7524, 37004, 16526, 7509}
    HANDLES = {"魔回刺", "魔交擊斬", "魔連攻", "魔劃圓斬・一段", "魔劃圓斬・二段", "魔劃圓斬・三段", "魔續斬",
               "赤火光", "赤神聖", "焦熱", "決斷", "顯貴衝擊", "光芒四射", "赤火焰", "赤巨岩", "赤雷電", "赤勁風",
               "赤大雷電", "赤大勁風", "魔元化", "促進", "鼓勵"}
    SOURCES = ["Action 7527/7528/7529/7530/37002/37003/16528 (both manas)", "Trait 216 (連續魔法)", "Trait 482/483 (魔元集)",
               "Action 7525/7526 (proc rule)", "Action 16530/25858 (finisher chain)", "Action 7518 + Trait 485/621",
               "ActionTransient 37006 (顯貴衝擊)", "Action 7520/7521 + Trait 620/622"]

    def inject(s):
        J = S.skills()["RDM"]; L = s.L
        byid = {a["id"]: a for a in J["actions"]}
        names = {a.name: a.id for a in s.K.values()}
        for i in (7525, 7526):
            a = byid.get(i)
            if a and i not in s.K and a["level"] <= L:
                b = S.bracket(a, L)
                if b:
                    s.K[i] = S.build_act(a, b, names, "RDM")
        if L >= 96 and 37006 not in s.K and 37004 in s.K:
            g = copy.copy(s.K[37004])
            g.id = 37006; g.name = "顯貴衝擊"; g.potency = 600; g.aoe = True; g.falloff = 55; g.cast = 0.0
            g.mp = 400; g.gauge_gain = [("黑魔元", 3), ("白魔元", 3)]; g.gauge_spend = []; g.grants = []; g.buffs = []
            g.requires = [{"type": "statusPresent", "status": "顯貴衝擊預備"}]; g.proc_status = "顯貴衝擊預備"
            g.combo = {}; g.combo_from_names = set(); g.cond_potency = []
            g.text = "對目標及其周圍的敵人發動無屬性範圍魔法攻擊 威力：600 攻擊複數敵人時，對目標之外的敵人威力降低55% 追加效果：獲得3點黑魔元與3點白魔元 發動條件：顯貴衝擊預備狀態中 (ActionTransient 37006)"
            s.K[37006] = g
        s.sim.byname = {a.name: a for a in s.K.values()}

    def setup(s, st):
        st.gauge["黑魔元"] = 0; st.gauge["白魔元"] = 0
        st.stk = 0; st.dual_exp = None; st.accel_exp = None; st.ms = 0; st.ms_exp = None
        st.mf = 0; st.mf_exp = None; st.fin = None; st.fin_exp = None; st._dec = None
        s.mirror(st)

    # ---- state helpers
    def mana(s, st):
        return st.gauge.get("黑魔元", 0), st.gauge.get("白魔元", 0)

    def ms_on(s, st):
        return st.ms > 0 and _on(st, st.ms_exp)

    def mf_on(s, st):
        return st.mf > 0 and _on(st, st.mf_exp)

    def en_ok(s, st, n):
        b, w = s.mana(st)
        return s.ms_on(st) or min(b, w) >= n

    def fin(s, st):
        return st.fin if _on(st, st.fin_exp) else None

    def mirror(s, st):
        b, w = s.mana(st)
        st.gauge["黑魔元、白魔元各"] = 100 if s.ms_on(st) else min(b, w)
        st.gauge["黑魔元與白魔元各"] = min(b, w)
        st.gauge["魔元集"] = st.stk
        if _on(st, st.accel_exp):
            st.self["促進"] = [st.accel_exp, 1]
        else:
            st.self.pop("促進", None)

    ENG = {"dualcast": "dual", "acceleration": "accel", "swiftcast": "swift", "verfire_ready": "赤火焰預備",
           "verstone_ready": "赤巨岩預備", "thorned_flourish_ready": "荊棘環繞預備", "prefulgence_ready": "光芒四射預備",
           "grand_impact_ready": "顯貴衝擊預備", "連續魔法": "dual", "魔法劍術": "ms"}

    def handles_status(s, nm):
        return nm in ("赤火焰預備", "赤巨岩預備", "魔元集", "光芒四射預備", "魔法劍術") or nm in s.ENG

    def status_ok(s, st, nm):
        k = s.ENG.get(nm, nm)
        if k == "dual":
            return _on(st, st.dual_exp)
        if k == "accel":
            return _on(st, st.accel_exp)
        if k == "swift":
            return s.swift_on(st)
        if k == "ms":
            return s.ms_on(st)
        if k == "魔元集":
            return st.stk > 0
        return s.has(st, k)

    def text_ok(s, st, a, text):
        f = s.fin(st)
        if "焦熱成功時" in text:
            return f == "resolution"
        if "赤火光或赤神聖成功時" in text:
            return f == "scorch"
        return False

    def handles_cost(s, a):
        return bool(a.gauge_cost)

    def usable(s, st, a):
        i = a.id; K = s.K
        b, w = s.mana(st); mn = min(b, w)
        if i == 7504 and 7527 in K and s.en_ok(st, 20):
            return False
        if i == 7512 and 7528 in K and s.en_ok(st, 15):
            return False
        if i == 7516 and 7529 in K and s.en_ok(st, 15):
            return False
        if i == 7513 and 7530 in K and s.en_ok(st, 20):
            return False
        if i == 16529 and 16528 in K and mn >= 5:
            return False
        if i in s.MELEE_EN and not s.en_ok(st, s.MELEE_EN[i]):
            return False
        if i == 16528 and mn < 5:
            return False
        if i == 37002 and st.combo != "魔劃圓斬・一段":
            return False
        if i == 37003 and st.combo != "魔劃圓斬・二段":
            return False
        if i == 7530 and st.combo in ("魔劃圓斬・一段", "魔劃圓斬・二段") and st.combo_until > st.t:
            return False
        if i in s.VTH and st.stk >= 3 and 7525 in K:
            return False
        if i in s.VAE and st.stk >= 3 and 7526 in K:
            return False
        if i in (7525, 7526) and st.stk < 3:
            return False
        f = s.fin(st)
        if i == 16530 and f != "scorch":
            return False
        if i == 25858 and f != "resolution":
            return False
        if i in s.JOLT and ((f == "scorch" and 16530 in K) or (f == "resolution" and 25858 in K and i in (37004, 16526))):
            return False
        if i in (37004, 16526) and 37006 in K and s.has(st, "顯貴衝擊預備"):
            return False
        return True

    def cast(s, st, a, c):
        if c <= 0:
            st._dec = (a.id, None)
            return 0
        if _on(st, st.dual_exp):
            d = "dual"
        elif _on(st, st.accel_exp) and a.id in s.ACCEL:
            d = "accel"
        elif s.swift_on(st):
            d = "swift"
        else:
            d = "hard"
        st._dec = (a.id, d)
        return c if d == "hard" else 0

    def snap(s, st, a):
        s.pre["mana"] = s.mana(st); s.pre["stk"] = st.stk; s.pre["ms"] = s.ms_on(st); s.pre["mf"] = s.mf_on(st)

    def pot(s, st, a, p):
        if "物理攻擊" in a.text:
            for nm in ("鼓勵", "魔元化"):
                if s.has(st, nm) and nm in s.sim.buffpct:
                    p /= 1 + s.sim.buffpct[nm] / 100.0   # text: magic damage only
        return p

    def oncast(s, st, a):
        i = a.id; pre = s.pre; t = st.t
        pb, pw = pre["mana"]
        for junk in ("追加", "令周圍隊員發動攻擊造成的傷害提高5%", "發動赤大雷電或赤大勁風時，必定為自身附加赤火焰預備或赤巨岩預備",
                     "發動赤雷電或赤勁風時，必定為自身附加赤火焰預備或赤巨岩預備", "赤火焰預備或赤巨岩預備", "魔法劍術"):
            st.self.pop(junk, None)
        accel_used = False
        if a.gcd:
            dec = st._dec[1] if st._dec and st._dec[0] == i else None
            st._dec = None
            if a.cast > 0:
                if dec == "dual":
                    st.dual_exp = None
                elif dec == "accel":
                    st.accel_exp = None; accel_used = True
                elif dec == "swift":
                    st.swift_exp = None
                else:
                    st.dual_exp = t + 15.0     # Trait 216
            else:
                st.dual_exp = None             # Trait 216: any other non-ability action removes it
            if i in (16526, 7509) and dec != "accel" and _on(st, st.accel_exp):
                st.accel_exp = None            # 促進 also covers 衝擊 (one use)
        # procs (owned statuses)
        ch = _rx(a.text, r"發動機率(\d+)%", 0) / 100.0
        if i in (7505, 25855):
            if s.proc(st, "rdm:fire", 1.0 if accel_used else ch):
                st.self["赤火焰預備"] = [t + 30, 1]
        elif i in (7507, 25856):
            if s.proc(st, "rdm:stone", 1.0 if accel_used else ch):
                st.self["赤巨岩預備"] = [t + 30, 1]
        elif i == 7525:
            if s.proc(st, "rdm:fire", 1.0 if pw > pb else ch):
                st.self["赤火焰預備"] = [t + 30, 1]
        elif i == 7526:
            if s.proc(st, "rdm:stone", 1.0 if pb > pw else ch):
                st.self["赤巨岩預備"] = [t + 30, 1]
        # costs (both manas)
        if i in s.MELEE_ALL:
            v = a.gauge_cost[1] if a.gauge_cost else s.MELEE_EN.get(i, 5)
            if i in s.MELEE_EN and pre["ms"]:
                st.ms -= 1
            else:
                s.check(pb >= v and pw >= v, "RDM %s with mana %s/%s < %s" % (a.name, pb, pw, v))
                st.gauge["黑魔元"] = max(0, st.gauge["黑魔元"] - v)
                st.gauge["白魔元"] = max(0, st.gauge["白魔元"] - v)
            if i in s.MELEE_EN and "魔元集" in a.text:
                st.stk = min(3, pre["stk"] + 1)
            else:
                st.stk = pre["stk"]
        elif i in (7525, 7526):
            s.check(pre["stk"] >= 3, "RDM finisher without 3 魔元集")
            st.stk = 0
        else:
            st.stk = pre["stk"]
        # finisher chain
        if i in (7525, 7526):
            st.fin, st.fin_exp = ("scorch", t + S.COMBO_WINDOW) if 16530 in s.K else (None, None)
        elif i == 16530:
            st.fin, st.fin_exp = ("resolution", t + S.COMBO_WINDOW) if 25858 in s.K else (None, None)
        elif a.gcd:
            st.fin, st.fin_exp = None, None
        # 魔元化 stacks (one per GCD, INF)
        if a.gcd and pre["mf"]:
            st.mf -= 1
            if st.mf <= 0:
                st.mf = 0; st.self.pop("魔元化", None)
                if s.L >= 100:
                    st.self["光芒四射預備"] = [t + 30, 1]   # Trait 622
        if i == 7521:
            st.ms = 3; st.ms_exp = t + 30
            n = _rx(a.text, r"為自身附加(\d)階魔元化", 0)
            st.mf, st.mf_exp = (n, t + 30) if n else (0, None)
            s.restore(st, "光芒四射預備")
            st.combo = None; st.combo_depth = 0
        elif i == 7518:
            st.accel_exp = t + 20
        elif i == 7561:
            st.swift_exp = t + 10
        elif i == 7562:
            st.self["醒夢"] = [t + 21, 1]
        if not s.ms_on(st):
            st.ms = 0

    def gauge(s, st, k):
        b, w = s.mana(st)
        inst = int(_on(st, st.dual_exp) or _on(st, st.accel_exp) or s.swift_on(st))
        g = {"BLACK": b, "WHITE": w, "MINMANA": min(b, w), "DIFF": b - w, "STACKS": st.stk, "DUAL": int(_on(st, st.dual_exp)),
             "INSTANT": inst, "ACCEL": int(_on(st, st.accel_exp)), "MS": st.ms if s.ms_on(st) else 0,
             "MF": st.mf if s.mf_on(st) else 0, "FIN": {"scorch": 1, "resolution": 2}.get(s.fin(st), 0)}
        return g.get(k)

    @classmethod
    def candidates(cls, K, L):
        h = lambda i: i in K or (i in (7525, 7526) and L >= {7525: 68, 7526: 70}[i]) or (i == 37006 and L >= 96)
        vth = 25855 if h(25855) else 7505
        vae = 25856 if h(25856) else 7507
        jolt = 37004 if h(37004) else (7524 if h(7524) else 7503)
        G = []
        def E(i, c, why):
            if h(i):
                G.append({"action_id": i, "cond": c, "why": why})
        E(25858, [], ["決斷 after 焦熱"]); E(16530, [], ["焦熱 after 赤火光/赤神聖"])
        E(7525, ["gauge:DIFF<=0"], ["赤火光 when black is not higher (+11 black, 100% 赤火焰預備 if white > black)"])
        E(7526, ["gauge:DIFF>=0"], ["赤神聖 when white is not lower"])
        E(7525, [], ["赤火光"]); E(7526, [], ["赤神聖"])
        E(37006, [], ["顯貴衝擊 600 instant"])
        E(7529, ["combo.last:7528"], ["魔連攻 combo"])
        E(7528, ["combo.last:7527"], ["魔交擊斬 combo"])
        E(7527, ["gauge:MS>=1", "gauge:INSTANT==0"], ["魔回刺 under 魔法劍術"])
        E(7527, ["gauge:MINMANA>=50", "gauge:STACKS==0", "gauge:INSTANT==0"], ["魔回刺 with 50/50 (20+15+15)"])
        E(7527, ["gauge:MINMANA>=60", "gauge:STACKS==0"], ["魔回刺 before overcap"])
        E(7530, ["gauge:MINMANA>=50", "enemies.near.target(5)>=3"], ["魔劃圓斬 AoE"])
        E(37002, ["enemies.near.target(5)>=3"], ["魔劃圓斬・二段"]); E(37003, ["enemies.near.target(5)>=3"], ["魔劃圓斬・三段"])
        E(vth, ["gauge:INSTANT>=1", "gauge:DIFF<=0"], ["instant 赤雷電 (lower black)"])
        E(vae, ["gauge:INSTANT>=1", "gauge:DIFF>=0"], ["instant 赤勁風 (lower white)"])
        E(vth, ["gauge:INSTANT>=1"], ["instant 赤雷電"]); E(vae, ["gauge:INSTANT>=1"], ["instant 赤勁風"])
        E(16526, ["gauge:INSTANT>=1", "enemies.near.target(5)>=3"], ["instant 衝擊 AoE"])
        E(16524, ["gauge:INSTANT>=1", "enemies.near.target(5)>=3", "gauge:DIFF<=0"], ["赤中雷電 AoE"])
        E(16525, ["gauge:INSTANT>=1", "enemies.near.target(5)>=3"], ["赤中勁風 AoE"])
        E(7510, ["gauge:INSTANT==0", "gauge:DIFF<=0"], ["赤火焰 proc (lower black)"])
        E(7511, ["gauge:INSTANT==0", "gauge:DIFF>=0"], ["赤巨岩 proc (lower white)"])
        E(7510, ["gauge:INSTANT==0"], ["赤火焰 proc"]); E(7511, ["gauge:INSTANT==0"], ["赤巨岩 proc"])
        E(16524, ["gauge:INSTANT==0", "enemies.near.target(5)>=3"], ["赤中雷電 AoE hardcast"])
        E(jolt, ["gauge:INSTANT==0"], ["震盪/激盪 short cast -> 連續魔法"])
        E(vth, ["gauge:DIFF<=0"], ["赤雷電 fallback"]); E(vae, [], ["赤勁風 fallback"])
        E(jolt, [], ["filler"])
        O = []
        def O_(i, c, why):
            if h(i):
                O.append({"action_id": i, "cond": c, "why": why})
        O_(7520, [], ["鼓勵 +5% magic"]); O_(37007, [], ["光芒四射 1200"]); O_(37005, [], ["荊棘環繞 900"])
        O_(7521, ["gauge:MINMANA<=50", "gauge:STACKS==0", "gauge:FIN==0"], ["魔元化 when the melee would not be paid"])
        O_(7521, [], ["魔元化"])
        O_(7517, [], ["飛刺 480"]); O_(7519, [], ["六分反擊 420"]); O_(16527, [], ["交劍 180"]); O_(7506, [], ["短兵相接 130"])
        O_(7518, ["gauge:INSTANT==0"], ["促進: instant 赤(大)雷電 + guaranteed proc"]); O_(7518, [], ["促進"])
        O_(7561, ["gauge:DUAL==0"], ["即刻詠唱"])
        O_(7562, ["mp<7000"], ["醒夢"])
        return G, O


# =================================================================================================
class VPR(LateBase):
    """Viper.
    T1 combo states (requirement texts): 貳之牙【猛襲/疾速】 34608/34609 after 壹之牙【咬創/穿裂】 34606/34607;
     參之牙【側擊/側裂】 34610/34611 after 34608; 參之牙【背擊/背裂】 34612/34613 after 34609; AoE 34614/34615
     -> 34616/34617 -> 34618/34619.  Potency-up statuses: 蛇銳牙【...】 ("狀態中威力" absolute, 34606 etc.),
     銳牙【...】 +100 (34610-34613), 大銳牙 +20 (34618/34619), each "無法與...共存".
     34608/34621/34624 猛襲 +10 % 40 s; 34609/34622/34625 疾速 -15 % recast 40 s.
     壹之蛇【強碎】 34620 / 壹之大蛇 34623: 2 charges 40 s, +1 飛蛇之魂 (L82, max 2 / 3 from L88, Trait
     528/530); 貳之蛇【猛襲/疾速】 34621/34622 each once after it ("發動壹之蛇【強碎】或貳之蛇【疾速】");
     each opens 雙牙連擊/雙牙亂擊 34636/34637 (L75, "可以發動2次"); AoE 34624/34625 -> 34638/34639.
     飛蛇之尾 34633 needs 飛蛇之魂 (sheet cost 87 = 1 stack) -> 飛蛇連尾擊/亂尾擊 34644/34645 (L92).
     蛇尾擊 34634 after a 參之牙, 蛇尾閃 34635 after a 參之大牙 (Trait 524/525).
     靈力值 (cost 88): +10 per 參之牙/參之大牙, +5 per 貳之蛇/貳之大蛇 (L90 brackets); 祖靈降臨 34626 needs
     50 or 祖靈降臨預備 (Trait 531, 蛇靈氣 34647 text L90); grants 4 (L90) / 5 (L96) 祖靈力 30 s;
     祖靈之牙【壹..肆】 34627-34630 cost 1 each, 680 when used right after its predecessor (text);
     祖靈大蛇牙 34631 (L96) needs >=1 祖靈力 and ends 祖靈降臨; 祖靈之蛇【壹..肆】 34640-34643 after the
     matching 祖靈之牙 (Trait 534).
    INF: combo window 30 s; twinblade / Reawaken GCDs do not break the dual-wield combo (T3); the
     雙牙/飛蛇 oGCDs and 蛇尾擊/祖靈之蛇 are lost at the next GCD; 祖靈之牙 strictly in order and
     祖靈大蛇牙 after the 4th; during 祖靈降臨 only 祖靈之牙/祖靈大蛇牙 GCDs are usable; 祖靈降臨預備 is
     used before 靈力值.
    """
    JOBS = ("VPR",)
    NAME = "VPR dual-wield/twinblade/Reawaken (late_jobs.py)"
    S1 = {34606, 34607}; S2 = {34608, 34609}; A1 = {34614, 34615}; A2 = {34616, 34617}
    S3 = {34610: 34608, 34611: 34608, 34612: 34609, 34613: 34609}; A3 = {34618, 34619}
    VW = {34620: (34621, 34622), 34623: (34624, 34625)}
    COIL = {34621: (34636, 34637), 34622: (34636, 34637), 34624: (34638, 34639), 34625: (34638, 34639)}
    GEN = [34627, 34628, 34629, 34630]
    LEG = [34640, 34641, 34642, 34643]
    HASTE = {"疾速": ["貳之牙【疾速】", "貳之大牙【疾速】", "貳之蛇【疾速】", "貳之大蛇【疾速】"]}
    HANDLES = {"貳之牙【猛襲】", "貳之牙【疾速】", "參之牙【側擊】", "參之牙【側裂】", "參之牙【背擊】", "參之牙【背裂】",
               "貳之大牙【猛襲】", "貳之大牙【疾速】", "參之大牙【亂擊】", "參之大牙【亂裂】", "貳之蛇【猛襲】", "貳之蛇【疾速】",
               "貳之大蛇【猛襲】", "貳之大蛇【疾速】", "雙牙連擊", "雙牙亂擊", "雙牙連閃", "雙牙亂閃", "飛蛇之尾", "飛蛇連尾擊",
               "飛蛇亂尾擊", "蛇尾擊", "蛇尾閃", "祖靈降臨", "祖靈之牙【壹】", "祖靈之牙【貳】", "祖靈之牙【參】", "祖靈之牙【肆】",
               "祖靈大蛇牙", "祖靈之蛇【壹】", "祖靈之蛇【貳】", "祖靈之蛇【參】", "祖靈之蛇【肆】", "壹之牙【咬創】", "壹之牙【穿裂】",
               "壹之大牙【咬創】", "壹之大牙【穿裂】"}
    SOURCES = ["Action 34606-34619 requirement texts", "Action 34620-34625/34636-34639 (twinblade)", "Action 34633/34644/34645",
               "Action 34626-34631/34640-34643 + Trait 531/533/534", "Trait 528/530 (飛蛇之魂 2/3)"]

    def setup(s, st):
        st.dw = None; st.dw_t = None; st.coils = set(); st.twin = set(); st.dr = None; st.legacy = None
        st.so = 0; st.coil = 0; st.ang = 0; st.rea_exp = None; st.gen = 0
        s.mirror(st)

    def rea_on(s, st):
        return st.ang > 0 and _on(st, st.rea_exp)

    def dw(s, st):
        return st.dw if (st.dw is not None and st.dw_t is not None and st.t - st.dw_t <= S.COMBO_WINDOW) else None

    def mirror(s, st):
        if not s.rea_on(st):
            st.ang = 0
        st.gauge["祖靈力"] = st.ang
        st.gauge["靈力值"] = max(st.so, 50) if s.has(st, "祖靈降臨預備") else st.so

    def handles_status(s, nm):
        return nm in ("飛蛇之魂", "祖靈力", "祖靈降臨")

    def status_ok(s, st, nm):
        if nm == "飛蛇之魂":
            return st.coil > 0
        return s.rea_on(st)

    def text_ok(s, st, a, text):
        i = a.id; d = s.dw(st)
        if i in s.S2:
            return d in s.S1
        if i in s.S3:
            return d == s.S3[i]
        if i in s.A2:
            return d in s.A1
        if i in s.A3:
            return d in s.A2
        if i in s.COIL:
            return i in st.coils
        if i in (34636, 34637, 34638, 34639, 34644, 34645):
            return i in st.twin
        if i == 34633:
            return st.coil > 0
        if i in (34634, 34635):
            return st.dr == i
        if i in s.GEN:
            return s.rea_on(st) and st.gen == s.GEN.index(i)
        if i in s.LEG:
            return st.legacy == i
        return False

    def handles_cost(s, a):
        return bool(a.gauge_cost)

    def usable(s, st, a):
        i = a.id
        if i in (35920, 35921, 35922):
            return False   # placeholder buttons
        if a.gcd and s.rea_on(st) and i not in s.GEN and i != 34631:
            return False
        d = s.dw(st)
        # replaced by the next step only when that step is in the kit (low levels: S1 repeats)
        if i in s.S1 and ((d in s.S1 and s.S2 & s.K.keys()) or (d in s.S2 and set(s.S3) & s.K.keys())):
            return False
        if i in s.A1 and ((d in s.A1 and s.A2 & s.K.keys()) or (d in s.A2 and s.A3 & s.K.keys())):
            return False
        if i == 34626:
            return not s.rea_on(st) and (st.so >= 50 or s.has(st, "祖靈降臨預備"))
        if i == 34631:
            return s.rea_on(st) and st.gen >= 4
        return True

    def snap(s, st, a):
        s.pre["ready"] = s.has(st, "祖靈降臨預備")
        s.pre["coils"] = set(st.coils)
        s.pre_dw = s.dw(st)

    def pot(s, st, a, p):
        i = a.id
        if i in s.S1 or i in s.A1:
            nm = (a.proc_status or "").strip()
            if nm and s.has(st, nm):
                p = max(p, _rx(a.text, r"狀態中威力：(\d+)", p))
        elif i in s.S3 or i in s.A3:
            if a.proc_status and s.has(st, a.proc_status):
                p += _rx(a.text, r"狀態下威力提升(\d+)", 0)
        elif i in s.GEN:
            k = s.GEN.index(i)
            pred = 34626 if k == 0 else s.GEN[k - 1]
            if st.last_gcd == pred:
                p = max(p, _rx(a.text, r"威力提高到(\d+)", p))
        return p

    def _excl(s, st, a, prefix):
        keep = {g["name"] for g in a.grants}
        for k in list(st.self):
            if k.startswith(prefix) and k not in keep:
                st.self.pop(k)

    def oncast(s, st, a):
        i = a.id; t = st.t; pre = s.pre
        if a.gcd:
            st.twin = set(); st.dr = None; st.legacy = None
        gain = sum(v for r, v in a.gauge_gain if r == "靈力值")
        st.so = min(100, st.so + gain)
        cap = _rx(a.text, r"最大階數：(\d)階", 1)
        if i in s.S1 or i in s.A1:
            st.dw, st.dw_t = i, t
            s._excl(st, a, "蛇銳牙")
        elif i in s.S2 or i in s.A2:
            s.check(s.pre_dw in (s.S1 if i in s.S2 else s.A1), "VPR %s out of order" % a.name)
            st.dw, st.dw_t = i, t
        elif i in s.S3 or i in s.A3:
            st.dw, st.dw_t = i, t
            s._excl(st, a, "大銳牙" if i in s.A3 else "銳牙【")
            if i in s.S3 and 34634 in s.K:
                st.dr = 34634
            if i in s.A3 and 34635 in s.K:
                st.dr = 34635
        elif i in s.VW:
            st.coils = set(c for c in s.VW[i] if c in s.K)
            if "飛蛇之魂" in a.text:
                st.coil = min(cap, st.coil + 1)
        elif i in s.COIL:
            s.check(i in pre["coils"], "VPR coil without Vicewinder")
            st.coils.discard(i)
            st.twin = set(c for c in s.COIL[i] if c in s.K)
        elif i in (34636, 34637, 34638, 34639, 34644, 34645):
            s.check(i in st.twin, "VPR %s not opened" % a.name)
            st.twin.discard(i)
        elif i == 34633:
            s.check(st.coil >= 1, "VPR 飛蛇之尾 without 飛蛇之魂")
            st.coil -= 1
            st.twin = set(c for c in (34644, 34645) if c in s.K)
        elif i == 34647:
            c2 = _rx(s.K[34620].text, r"最大階數：(\d)階", 1) if 34620 in s.K else 1
            st.coil = min(c2, st.coil + 1)
            if "祖靈降臨預備" in a.text:
                st.self["祖靈降臨預備"] = [t + _rx(a.text, r"持續時間：(\d+)秒", 30), 1]
        elif i == 34626:
            if not pre["ready"]:
                s.check(st.so >= 50, "VPR 祖靈降臨 without 50 靈力值")
                st.so -= 50
            st.ang = _rx(a.text, r"(\d)階祖靈力", 4); st.rea_exp = t + _rx(a.text, r"持續時間：(\d+)秒", 30); st.gen = 0
            st.self.pop("祖靈力", None)
        elif i in s.GEN:
            st.ang -= 1; st.gen += 1
            k = s.GEN.index(i)
            if s.LEG[k] in s.K:
                st.legacy = s.LEG[k]
            if st.ang <= 0:
                st.rea_exp = None
        elif i == 34631:
            st.ang = 0; st.rea_exp = None
        elif i in (34634, 34635):
            st.dr = None
        elif i in s.LEG:
            st.legacy = None

    def gauge(s, st, k):
        g = {"SO": st.so, "靈力值": st.so, "COIL": st.coil, "飛蛇之魂": st.coil, "ANG": st.ang if s.rea_on(st) else 0,
             "祖靈力": st.ang if s.rea_on(st) else 0, "GEN": st.gen, "COILS": len(st.coils)}
        return g.get(k)

    @classmethod
    def candidates(cls, K, L):
        h = lambda i: i in K
        G = []
        def E(i, c, why):
            if h(i):
                G.append({"action_id": i, "cond": c, "why": why})
        for i in (34627, 34628, 34629, 34630):
            E(i, [], ["祖靈之牙 in order (680 after its predecessor)"])
        E(34631, [], ["祖靈大蛇牙 1150 ends 祖靈降臨"])
        E(34621, [], ["貳之蛇【猛襲】 after 壹之蛇"]); E(34622, [], ["貳之蛇【疾速】 after 壹之蛇"])
        E(34624, ["enemies.near.target(5)>=3"], ["貳之大蛇 AoE"]); E(34625, ["enemies.near.target(5)>=3"], ["貳之大蛇 AoE"])
        E(34626, ["status.self:猛襲 remaining>=12", "status.self:疾速 remaining>=12"], ["祖靈降臨 with both buffs up"])
        E(34626, ["gauge:SO>=90"], ["祖靈降臨 before 靈力值 overcap"])
        E(34626, [], ["祖靈降臨"])
        E(34620, ["charges:34620>=2"], ["壹之蛇【強碎】 before charge overcap"])
        E(34620, [], ["壹之蛇【強碎】 500"])
        E(34623, ["enemies.near.target(5)>=3"], ["壹之大蛇【強碎】 AoE"])
        E(34633, ["gauge:COIL>=3"], ["飛蛇之尾 at cap"]); E(34633, ["gauge:COIL>=1"], ["飛蛇之尾 680"])
        for i, nm in ((34610, "銳牙【側擊】"), (34611, "銳牙【側裂】"), (34612, "銳牙【背擊】"), (34613, "銳牙【背裂】")):
            E(i, ["status.self:%s present" % nm], ["參之牙 with its +100 status"])
        for i in (34610, 34611, 34612, 34613):
            E(i, [], ["參之牙"])
        E(34618, ["status.self:大銳牙【亂擊】 present"], ["參之大牙 +20"]); E(34619, [], ["參之大牙"])
        E(34618, [], ["參之大牙"])
        E(34608, ["status.self:猛襲 remaining<=10"], ["貳之牙【猛襲】 keeps 猛襲"])
        E(34609, ["status.self:疾速 remaining<=10"], ["貳之牙【疾速】 keeps 疾速"])
        E(34608, [], ["貳之牙【猛襲】"]); E(34609, [], ["貳之牙【疾速】"])
        E(34616, ["status.self:猛襲 remaining<=10"], ["AoE 猛襲"]); E(34617, [], ["AoE 疾速"]); E(34616, [], ["AoE"])
        E(34607, ["status.self:蛇銳牙【穿裂】 present"], ["壹之牙【穿裂】 with its status"])
        E(34606, ["status.self:蛇銳牙【咬創】 present"], ["壹之牙【咬創】 with its status"])
        E(34615, ["status.self:蛇銳牙【穿裂】 present", "enemies.near.target(5)>=3"], ["AoE starter with status"])
        E(34614, ["enemies.near.target(5)>=3"], ["AoE starter"])
        E(34606, [], ["壹之牙【咬創】"]); E(34607, [], ["壹之牙【穿裂】"])
        O = []
        def O_(i, c, why):
            if h(i):
                O.append({"action_id": i, "cond": c, "why": why})
        for i in (34640, 34641, 34642, 34643, 34636, 34637, 34644, 34645, 34634, 34638, 34639, 34635):
            O_(i, [], ["opened by the previous GCD (text)"])
        O_(34647, [], ["蛇靈氣: 飛蛇之魂 + 祖靈降臨預備"])
        return G, O


# =================================================================================================
class PCT(LateBase):
    """Pictomancer.
    T1: 火焰之紅 34650 -> 乙太色調 -> 勁風之綠 34651 -> 乙太色調II -> 水花之藍 34652 (+25 調色值 L60 Trait
     537, +1 白色顏料 L80 Trait 538, max 5); with 減色混合 (34683: 50 調色值 or 減色混合預備, 3 stacks)
     the same hue cycle uses 暴雪之藍青 / 巨岩之純黃 / 雷電之品紅 34653-34655 (+白色顏料).  AoE 34656-34661.
     Trait 542 L90: 減色混合 also gives 色調反轉 (1 白色顏料 -> 黑色顏料): 神聖之白 34662 needs paint and no
     色調反轉; 隕星之黑 34663 needs 黑色顏料 + 色調反轉.
     Canvases: 動物彩繪 34689 paints 絨球/翅膀 (+獸爪/尖牙 from L96, Trait 545) in this order; 動物構想
     muses 34670-34673 (charges 2 / 3 from L96, 40 s) need the matching motif; marks 絨球+翅膀 -> 莫古利
     標識 (34671 text) -> 莫古利激流 34676; all four -> 馬蒂恩標識 -> 馬蒂恩懲罰 34677 (34673 text).
     武器: 重錘彩繪 34668 -> 重錘構想 34674 (60 s, 2 charges L86) -> 3 重錘連擊 30 s -> 重錘敲章 34678 /
     掠刷 34679 / 拋光 34680 in order (Trait 540, L86).  風景: 星空彩繪 34669 -> 星空構想 34675 (120 s):
     +5 % 20 s, 減色混合預備 30 s, 5 繪靈幻景 30 s (L82, Trait 546): palette spells / 天星棱光 -25 % cast
     and recast while in the space, one stack each; all used -> 彩虹點滴效果提高 30 s (L92, Trait 543):
     彩虹點滴 34688 instant; 天星棱光預備 20 s (L100, Trait 544) -> 天星棱光 34681.
     Motifs: "非戰鬥狀態下發動該技能不需要詠唱時間" -> painted before the pull.
    INF: all three canvases are pre-painted before t = 0 (out-of-combat instant paint); in the solo
     chain one empty canvas is repainted during each 4 s gap; fast 彩虹點滴 recast 2.5 s (text only says
     "冷卻時間縮短"); 減色混合 uses one stack per subtractive spell; 色調反轉 is only applied when a white
     paint exists; 繪靈幻景 counts as "in the space" while 星空構想 is active; marks reset after 莫古利標識
     below L96; Holy / Comet use 1 paint.
    """
    JOBS = ("PCT",)
    NAME = "PCT canvases/palette/paint/hammer/Starry (late_jobs.py)"
    CM = [34664, 34665, 34666, 34667]
    MU = [34670, 34671, 34672, 34673]
    NM = ["pom", "wing", "claw", "maw"]
    HUE0 = {34650, 34656, 34653, 34659}
    HUE1 = {34651, 34657, 34654, 34660}
    HUE2 = {34652, 34658, 34655, 34661}
    CMY = {34653, 34654, 34655, 34659, 34660, 34661}
    PSET = HUE0 | HUE1 | HUE2 | {34662, 34663, 34681}
    HAM = [34678, 34679, 34680]
    HANDLES = {"勁風之綠", "水花之藍", "中勁風之綠", "中水花之藍", "絨球構想", "翅膀構想", "獸爪構想", "尖牙構想", "星空構想",
               "神聖之白", "隕星之黑", "莫古利激流", "馬蒂恩懲罰", "重錘構想", "重錘敲章", "重錘掠刷", "重錘拋光", "減色混合",
               "彩虹點滴", "天星棱光", "火焰之紅", "中火焰之紅", "暴雪之藍青", "巨岩之純黃", "雷電之品紅", "中暴雪之藍青",
               "中巨岩之純黃", "中雷電之品紅"}
    SOURCES = ["Action 34650-34661 (hue cycle, 調色值, 白色顏料)", "Action 34683 + Trait 542", "Action 34689/34664-34667/34670-34673/34676/34677",
               "Action 34668/34674/34678-34680 + Trait 540", "Action 34675 + Trait 543/544/546", "Action 34688/34662/34663"]
    ENG = {"star_prism_ready": "天星棱光預備", "rainbow_bright": "bright", "subtractive_palette": "sub", "hammer_time": "hammer",
           "aetherhue_1": "hue1", "aetherhue_2": "hue2", "moogle_portrait": "莫古利標識", "madeen_portrait": "馬蒂恩標識",
           "starry_muse": "星空構想", "subtractive_ready": "減色混合預備", "tempera_coat": "坦培拉塗層"}

    def setup(s, st):
        L = s.L
        s.ncre = 4 if L >= 96 else 2
        st.cnext = 0; st.can_c = None; st.can_w = False; st.can_l = False; st.marks = set()
        st.hammer = 0; st.h_exp = None; st.hstep = 0; st.pal = 0; st.paint = 0; st.sub = 0
        st.hyper = 0; st.hyper_exp = None; st.bright_exp = None
        s.prepaint(st, all_=True)
        s.mirror(st)

    def prepaint(s, st, all_=False):
        """INF: motif painting is instant out of combat (text of 34689/34690/34691)."""
        if st.can_c is None and s.CM[st.cnext] in s.K:
            st.can_c = s.NM[st.cnext]; st.cnext = (st.cnext + 1) % s.ncre
            if not all_:
                return
        if not st.can_w and 34668 in s.K and not (st.hammer > 0 and _on(st, st.h_exp)):
            st.can_w = True
            if not all_:
                return
        if not st.can_l and 34669 in s.K and not s.has(st, "星空構想"):
            st.can_l = True

    def on_new_mob(s, st):
        s.prepaint(st)
        s.mirror(st)

    def ham_on(s, st):
        return st.hammer > 0 and _on(st, st.h_exp)

    def hyp_on(s, st):
        return st.hyper > 0 and _on(st, st.hyper_exp) and s.has(st, "星空構想")

    def mirror(s, st):
        st.gauge["調色值"] = max(st.pal, 50) if s.has(st, "減色混合預備") else st.pal
        if s.ham_on(st):
            st.self["重錘連擊"] = [st.h_exp, st.hammer]
        else:
            st.hammer = 0; st.self.pop("重錘連擊", None)
        if st.sub > 0:
            v = st.self.get("減色混合")
            st.self["減色混合"] = [v[0] if v and v[0] > st.t else st.t + S.DEFAULT_STATUS, st.sub]
        else:
            st.self.pop("減色混合", None)
        if _on(st, st.bright_exp):
            st.self["彩虹點滴效果提高"] = [st.bright_exp, 1]
        else:
            st.self.pop("彩虹點滴效果提高", None)

    def handles_status(s, nm):
        return nm in ("白色顏料", "黑色顏料", "繪靈幻景", "彩虹點滴效果提高", "重錘連擊") or nm in s.ENG

    def status_ok(s, st, nm):
        k = s.ENG.get(nm, nm)
        if k in ("白色顏料",):
            return st.paint > 0
        if k == "黑色顏料":
            return st.paint > 0 and s.has(st, "色調反轉")
        if k == "繪靈幻景":
            return s.hyp_on(st)
        if k in ("彩虹點滴效果提高", "bright"):
            return _on(st, st.bright_exp)
        if k in ("重錘連擊", "hammer"):
            return s.ham_on(st)
        if k == "sub":
            return st.sub > 0
        if k == "hue1":
            return s.has(st, "乙太色調")
        if k == "hue2":
            return s.has(st, "乙太色調II")
        return s.has(st, k)

    def text_ok(s, st, a, text):
        t = text.strip()
        if t == "":
            return True   # parser artefact: the real conditions (乙太色調…/非減色混合) are parsed separately
        if t == "動物畫布上沒有彩繪":
            return st.can_c is None and a.id in s.CM and s.CM.index(a.id) == st.cnext
        m = re.match(r"動物畫布上畫有(.+)彩繪$", t)
        if m:
            return st.can_c is not None and {"絨球": "pom", "翅膀": "wing", "獸爪": "claw", "尖牙": "maw"}.get(m.group(1)) == st.can_c
        if t == "動物畫布上有彩繪":
            return st.can_c is not None
        if t == "武器畫布上沒有彩繪":
            return not st.can_w
        if t.startswith("武器畫布上") and "有" in t:
            return st.can_w
        if t == "風景畫布上沒有彩繪":
            return not st.can_l
        if t.startswith("風景畫布上") and "有" in t:
            return st.can_l
        if t == "白色顏料":
            return st.paint > 0
        if t == "黑色顏料":
            return st.paint > 0 and s.has(st, "色調反轉")
        return False

    def handles_cost(s, a):
        return bool(a.gauge_cost)

    def usable(s, st, a):
        i = a.id
        if i in (34689, 34690, 34691, 35347, 35348, 35349):
            return False   # parent buttons; the concrete rows carry the effect
        h1 = s.has(st, "乙太色調"); h2 = s.has(st, "乙太色調II")
        # a hue step is replaced only when its successor row (id+1) is in the kit
        if i in s.HUE0 and (h1 or h2) and (i + 1) in s.K:
            return False
        if i in s.HUE1 and not (h1 and not h2) and not (h2 and (i + 1) not in s.K):
            return False
        if i in s.HUE2 and not h2:
            return False
        if i in s.CMY and st.sub <= 0:
            return False
        if i in s.HAM:
            if not s.ham_on(st):
                return False
            if s.L >= 86 and s.HAM.index(i) != st.hstep:
                return False
        if i == 34683:
            return st.sub <= 0 and (st.pal >= 50 or s.has(st, "減色混合預備"))
        if i == 34676 and not s.has(st, "莫古利標識"):
            return False
        if i == 34677 and not s.has(st, "馬蒂恩標識"):
            return False
        if i == 34668 and (st.can_w or s.ham_on(st)):
            return False
        return True

    def cast(s, st, a, c):
        i = a.id
        base = s.base_rec.get(i, a.gcd_recast)
        a.gcd_recast = base
        st._dec = (i, None)
        if i == 34688 and _on(st, st.bright_exp):
            a.gcd_recast = 2.5
            return 0
        if i in s.PSET and s.hyp_on(st):
            a.gcd_recast = base * 0.75
            c *= 0.75
        if c > 0 and s.swift_on(st):
            st._dec = (i, "swift")
            return 0
        return c

    def snap(s, st, a):
        s.pre["bright"] = _on(st, st.bright_exp); s.pre["hyp"] = s.hyp_on(st); s.pre["ready"] = s.has(st, "減色混合預備")
        s.pre["paint"] = st.paint

    def oncast(s, st, a):
        i = a.id; t = st.t; pre = s.pre
        if getattr(st, "_dec", None) and st._dec[0] == i and st._dec[1] == "swift":
            st.swift_exp = None
        st._dec = None
        if i in s.HUE1:
            st.self.pop("乙太色調", None)
        if i in s.HUE2:
            st.self.pop("乙太色調II", None)
        gain = sum(v for r, v in a.gauge_gain if r == "調色值")
        st.pal = min(100, st.pal + gain)
        if "白色顏料" in a.text and i not in (34662, 34663) and ("追加效果：白色顏料" in a.text):
            st.paint = min(_rx(a.text, r"最大階數：(\d)階", 5), st.paint + 1)
        if i in s.CMY:
            s.check(st.sub > 0, "PCT subtractive spell without 減色混合")
            st.sub -= 1
        if i in s.PSET and pre["hyp"]:
            st.hyper -= 1
            if st.hyper <= 0:
                st.hyper = 0; st.hyper_exp = None
                if s.L >= 92:
                    st.bright_exp = t + 30   # Trait 543
        if i in (34662, 34663):
            s.check(pre["paint"] >= 1, "PCT %s without paint" % a.name)
            st.paint -= 1
        if i == 34683:
            if not pre["ready"]:
                s.check(st.pal >= 50, "PCT 減色混合 without 50 調色值")
                st.pal -= 50
            st.sub = _rx(a.text, r"(\d)階減色混合", 3)
            if st.paint <= 0:
                st.self.pop("色調反轉", None)
        elif i in s.CM:
            st.can_c = s.NM[s.CM.index(i)]; st.cnext = (st.cnext + 1) % s.ncre
        elif i == 34668:
            st.can_w = True
        elif i == 34669:
            st.can_l = True
        elif i in s.MU:
            nm = s.NM[s.MU.index(i)]
            s.check(st.can_c == nm, "PCT muse %s with canvas %s" % (a.name, st.can_c))
            st.can_c = None; st.marks.add(nm)
            if nm == "wing" and "pom" in st.marks:
                st.self["莫古利標識"] = [1e9, 1]
                if s.L < 96:
                    st.marks = set()
            if nm == "maw" and {"pom", "wing", "claw", "maw"} <= st.marks:
                st.self["馬蒂恩標識"] = [1e9, 1]; st.marks = set()
        elif i == 34676:
            st.self.pop("莫古利標識", None)
        elif i == 34677:
            st.self.pop("馬蒂恩標識", None)
        elif i == 34674:
            s.check(st.can_w, "PCT 重錘構想 without motif")
            st.can_w = False; st.hammer = _rx(a.text, r"(\d)階重錘連擊", 3); st.h_exp = t + 30; st.hstep = 0
        elif i in s.HAM:
            st.hammer -= 1
            st.hstep = (st.hstep + 1) % 3 if s.L >= 86 else 0
        elif i == 34675:
            st.can_l = False
            if "繪靈幻景" in a.text:
                st.hyper = _rx(a.text, r"(\d)階繪靈幻景", 5); st.hyper_exp = t + 30
            for junk in ("繪靈幻景", "彩虹點滴效果提高"):
                st.self.pop(junk, None)
        elif i == 34688:
            if pre["bright"]:
                st.bright_exp = None
        elif i == 7561:
            st.swift_exp = t + 10
        for junk in ("絨球標識", "翅膀標識", "獸爪標識", "尖牙標識", "白色顏料"):
            st.self.pop(junk, None)

    def gauge(s, st, k):
        g = {"PAL": st.pal, "PALETTE": st.pal, "PAINT": st.paint, "WHITE_PAINT": st.paint if not s.has(st, "色調反轉") else max(0, st.paint - 1),
             "BLACK_PAINT": 1 if (st.paint > 0 and s.has(st, "色調反轉")) else 0, "HAMMER": st.hammer if s.ham_on(st) else 0,
             "HSTEP": st.hstep, "SUB": st.sub, "HYPER": st.hyper if s.hyp_on(st) else 0, "BRIGHT": int(_on(st, st.bright_exp)),
             "CREATURE": int(st.can_c is not None), "WEAPON": int(st.can_w), "LAND": int(st.can_l), "CNEXT": st.cnext}
        return g.get(k)

    @classmethod
    def candidates(cls, K, L):
        h = lambda i: i in K
        G = []
        def E(i, c, why):
            if h(i):
                G.append({"action_id": i, "cond": c, "why": why})
        E(34681, [], ["天星棱光 1100"])
        E(34688, ["gauge:BRIGHT>=1"], ["彩虹點滴 instant after 繪靈幻景"])
        E(34663, [], ["隕星之黑 940 (black paint)"])
        E(34680, [], ["重錘拋光"]); E(34679, [], ["重錘掠刷"])
        E(34678, ["status.self:星空構想 present"], ["重錘敲章 in the buff"])
        E(34678, ["status.self:重錘連擊 remaining<=8"], ["重錘敲章 before expiry"])
        E(34678, [], ["重錘敲章 560 instant crit+DH"])
        for i in (34655, 34654, 34653):
            E(i, [], ["subtractive hue spell"])
        for i in (34661, 34660, 34659):
            E(i, ["enemies.near.target(5)>=3"], ["subtractive AoE"])
        E(34662, ["gauge:PAINT>=5"], ["神聖之白 before paint overcap"])
        for i in cls.CM:
            E(i, ["status.self:星空構想 absent"], ["paint the next creature motif"])
        E(34668, ["status.self:星空構想 absent"], ["paint 重錘彩繪"])
        E(34669, [], ["paint 星空彩繪"])
        for i in (34658, 34657, 34656):
            E(i, ["enemies.near.target(5)>=3"], ["AoE hue"])
        for i in (34652, 34651, 34650):
            E(i, [], ["hue cycle filler"])
        for i in cls.CM:
            E(i, [], ["paint creature motif"])
        E(34668, [], ["paint 重錘彩繪"])
        E(34662, [], ["神聖之白"])
        O = []
        def O_(i, c, why):
            if h(i):
                O.append({"action_id": i, "cond": c, "why": why})
        O_(34675, [], ["星空構想 +5% / 繪靈幻景"])
        O_(34677, [], ["馬蒂恩懲罰 1100"]); O_(34676, [], ["莫古利激流 1000"])
        O_(34674, [], ["重錘構想: 3 重錘連擊"])
        for i in cls.MU:
            O_(i, ["charges:%d>=2" % i], ["muse before charge overcap"])
        for i in cls.MU:
            O_(i, [], ["muse 800"])
        O_(34683, ["status.self:星空構想 present"], ["減色混合 in the buff"])
        O_(34683, ["gauge:PAL>=100"], ["減色混合 at cap"]); O_(34683, [], ["減色混合"])
        O_(7561, ["gauge:CREATURE==0"], ["即刻詠唱 for a motif"])
        return G, O

