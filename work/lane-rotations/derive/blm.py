"""THM/BLM module: the aspect system read from TC 7.3 trait/action text (T1 unless marked).

Text facts used (trait / action id):
 296 極性精通 (Lv1): AF fire +40% / fire MP x2 / no natural MP regen / ice MP 0 / ice -10%;
     UI: ice MP 0 / ice hit restores 2500 MP / fire MP 0 / fire -10%.  Max 1 stack.
 458 (Lv20): 2 stacks; AF2 fire +60% ice -20%; UI2 ice hit +5000 MP, fire -20%.
 459 (Lv35): 3 stacks; AF3 fire +80% ice -30% ice cast halved; UI3 ice hit +10000 MP, fire -30%,
     fire cast halved; Fire II / Blizzard II give max stacks.
 141 火焰: grants AF (+1); in UI only removes UI. 142 暴雪: grants UI; in AF only removes AF.
 147/25793 (Lv<35): grant +1 AF/UI and *also* remove the opposite ("會同時解除").
 152/154: max AF / max UI, cancel the opposite.  149 星靈移位: AF<->UI at 1 stack.
 144 etc: Thunder needs 雲砧, gained when entering an aspect from none or swapping AF<->UI.
 32 火苗 (Lv42): Fire 40% -> next Fire III instant and free.
 158 魔泉: full MP, max AF, 雲砧; Lv58 +3 靈極心; Lv90 +悖論水晶.  463: recast 100 s at Lv84.
 295/3576/159/16506: 靈極心 (3 / 3 / 1); a heart cancels the AF x2 fire MP increase; Flare uses all
     hearts and costs 2/3 of MP.
 460 天語 (Lv56) +5% magic damage in AF/UI; 174/322/509/659 -> 10/15/22/27%.
 174 (Lv70): 通曉 every 30 s of 天語; 297 cap 2 (Lv80); 615 cap 3 (Lv98).  25796 詳述: +1 通曉.
 465 (Lv90): 悖論水晶 when AF or UI at max with max hearts and the aspect flips; 25797 悖論 540,
     in AF grants 火苗, in UI costs no MP.
 616 (Lv100): 星極魂 +1 per Fire IV, +3 Flare; 6 -> 耀星; Despair instant.
 16505 絕望 / 162 火光: cost all MP (sheet cost type 4); require AF.
INF: one heart per fire spell; UI MP restore applies after the hit's own stack change; Paradox cost
 1600 MP (sheet cost type 76 value 16, x100) and not doubled by AF; Lucid 55 -> 550 MP per tick.
"""
import re


class BLM:
    UI_RESTORE_AFTER_STACK = True   # INF switch (see header); blm_check.py runs both
    ASPECT = ("星極火", "靈極冰", "雲砧", "火苗", "悖論水晶", "通曉", "星極魂", "靈極心", "即刻詠唱", "三連詠唱")
    FIRE = {141, 147, 152, 3577, 162, 16505, 25794, 36989}
    ICE = {142, 25793, 154, 3576, 159, 25795}

    def __init__(s, sim):
        s.sim = sim; L = sim.L
        s.L = L
        s.max_stack = 3 if L >= 35 else (2 if L >= 20 else 1)
        s.af_fire = {1: 1.4, 2: 1.6, 3: 1.8}; s.af_ice = {1: 0.9, 2: 0.8, 3: 0.7}
        s.ui_fire = {1: 0.9, 2: 0.8, 3: 0.7}; s.ui_mp = {1: 2500, 2: 5000, 3: 10000}
        s.enoch = 0
        for lv, v in ((56, 5), (70, 10), (78, 15), (86, 22), (96, 27)):
            if L >= lv:
                s.enoch = v
        s.poly_cap = 3 if L >= 98 else (2 if L >= 80 else (1 if L >= 70 else 0))
        s.hearts_on = L >= 58
        s.paradox_on = L >= 90
        s.soul_on = L >= 100
        s.firestarter_on = L >= 42

    # ---------------------------------------------------------------- state
    def init(s, st):
        st.af = 0; st.ui = 0; st.uh = 0; st.poly = 0; st.paradox = 0; st.soul = 0
        st.enoch_since = None; st.th = 0; st.fs = 0; st.swift = 0; st.triple = 0

    def on_new_mob(s, st):
        pass

    def handles_status(s, nm):
        return any(nm.startswith(k) or k in nm for k in s.ASPECT) or nm.startswith("非黑魔紋") or "黑魔紋" in nm and "非" in nm

    def status_ok(s, st, nm):
        if nm.startswith("星極火或靈極冰") or nm in ("星極火或靈極冰狀態",):
            return st.af > 0 or st.ui > 0
        if nm.startswith("星極魂"):
            return st.soul >= 6
        if nm.startswith("星極火"):
            return st.af > 0
        if nm.startswith("靈極冰"):
            return st.ui > 0
        if nm.startswith("雲砧"):
            return st.th > 0
        if nm.startswith("火苗"):
            return st.fs > 0
        if nm.startswith("悖論"):
            return st.paradox > 0
        if nm.startswith("通曉"):
            return st.poly > 0
        if nm.startswith("非黑魔紋"):
            return not s.sim.has(st, "黑魔紋")
        if nm.startswith("即刻詠唱"):
            return st.swift > 0
        return True

    def gauge(s, st, k):
        return {"AF": st.af, "UI": st.ui, "UH": st.uh, "POLY": st.poly, "PARADOX": st.paradox, "AS": st.soul,
                "TH": st.th, "FS": st.fs, "SW": st.swift, "POLYGAP": s.poly_cap - st.poly, "poly_cap": s.poly_cap}.get(k)

    # ---------------------------------------------------------------- rules
    def usable(s, st, a):
        i = a.id
        if i in (3577, 162, 16505) and st.af == 0:
            return False
        if i in (3576, 159, 16506) and st.ui == 0:
            return False
        if i == 158 and st.af == 0:
            return False
        if i == 149 and st.af == 0 and st.ui == 0:
            return False
        if i in (7422, 16507) and st.poly == 0:
            return False
        if i == 25797 and not st.paradox:
            return False
        if i == 36989 and st.soul < 6:
            return False
        if i == 25796 and (st.af == 0 and st.ui == 0):
            return False
        if i in (144, 153, 36986, 7447, 7420, 36987) and st.th == 0:
            return False
        if i in (16505, 162) and st.mp < 800:
            return False
        if i == 3573 and s.sim.has(st, "黑魔紋"):
            return False
        if i in (142, 141) and s.paradox_on and st.paradox:
            return False  # replaced by Paradox while the crystal is lit (trait 465)
        return True

    def mp_cost(s, st, a):
        i = a.id
        if i in (16505,):
            return st.mp
        if i == 162:
            return int(st.mp * 2 / 3) if st.uh > 0 else st.mp
        if i == 25797:
            return 0 if st.ui > 0 else 1600
        if i == 152 and st.fs:
            return 0
        if i in s.FIRE:
            if st.ui > 0:
                return 0
            if st.af > 0:
                return a.mp if st.uh > 0 else a.mp * 2
            return a.mp
        if i in s.ICE:
            if st.af > 0 or st.ui > 0:
                return 0
            return a.mp
        return a.mp

    def potency(s, st, a, p):
        i = a.id
        if i in s.FIRE:
            if st.af:
                p *= s.af_fire[st.af]
            elif st.ui:
                p *= s.ui_fire[st.ui]
        elif i in s.ICE:
            if st.af:
                p *= s.af_ice[st.af]
        if s.enoch and (st.af or st.ui):
            p *= 1 + s.enoch / 100.0
        return p

    def dot_mult(s, st, a):
        return 1 + s.enoch / 100.0 if s.enoch and (st.af or st.ui) else 1.0

    def cast(s, st, a, c):
        i = a.id
        if c <= 0:
            return 0
        if i == 152 and st.fs:
            return 0
        if i == 16505 and s.soul_on:
            return 0
        if i == 7422 and s.L >= 80:
            return 0
        if st.swift or st.triple:
            return 0
        if st.af == 3 and i in s.ICE:
            c *= 0.5
        if st.ui == 3 and i in s.FIRE:
            c *= 0.5
        return c

    def recast(s, st, a, r):
        if a.id == 158 and s.L >= 84:
            return 100.0
        if a.id == 7561 and s.L >= 94:
            return 40.0
        return r

    def blocks_mp_regen(s, st):
        return st.af > 0

    # ---------------------------------------------------------------- transitions
    def _set(s, st, af, ui):
        before = (st.af > 0, st.ui > 0)
        flipped_to = None
        if (st.af > 0 and ui > 0):
            flipped_to = "UI"
        if (st.ui > 0 and af > 0):
            flipped_to = "AF"
        # paradox: max aspect + max hearts when the aspect flips (trait 465)
        if s.paradox_on and flipped_to:
            if (flipped_to == "UI" and st.af == s.max_stack) or (flipped_to == "AF" and st.ui == s.max_stack and st.uh >= 3):
                st.paradox = 1
        if (af > 0 or ui > 0) and (flipped_to or (not before[0] and not before[1])):
            st.th = 1
        if af == 0 and ui == 0:
            st.paradox = 0
        if af == 0 and st.af > 0:
            st.soul = 0
        if (af > 0 or ui > 0) and not (st.af or st.ui):
            st.enoch_since = st.t
        if af == 0 and ui == 0:
            st.enoch_since = None
        st.af, st.ui = af, ui

    def on_cast(s, st, a):
        i = a.id; m = s.max_stack
        st._ui_before = st.ui
        had_cast = a.cast > 0
        consumed_instant = False
        if had_cast and not (i == 152 and st.fs) and not (i == 16505 and s.soul_on) and not (i == 7422 and s.L >= 80):
            if st.swift:
                st.swift = 0; consumed_instant = True
            elif st.triple:
                st.triple -= 1; consumed_instant = True
        # hearts consumed by fire spells in AF
        if i in s.FIRE and st.af > 0 and st.uh > 0 and not (i == 152 and st.fs):
            if i == 162:
                st.uh = 0
            else:
                st.uh -= 1
        if i == 152 and st.fs:
            st.fs = 0
        # polyglot accrual (trait 174)
        s._poly(st)
        if i == 142:  # Blizzard
            if st.af:
                s._set(st, 0, 0)
            else:
                s._set(st, 0, min(m, st.ui + 1))
        elif i == 141:  # Fire
            if st.ui:
                s._set(st, 0, 0)
            else:
                s._set(st, min(m, st.af + 1), 0)
            if s.firestarter_on and s.sim.rng is not None:
                if s.sim.rng.random() < 0.4:
                    st.fs = 1
            elif s.firestarter_on:
                c = st.__dict__.get("fs_credit", 0) + 0.4
                if c >= 1:
                    st.fs = 1; c -= 1
                st.fs_credit = c
        elif i in (147, 25794):
            s._set(st, m if s.L >= 35 else min(m, st.af + 1), 0)
        elif i in (25793, 25795):
            s._set(st, 0, m if s.L >= 35 else min(m, st.ui + 1))
        elif i == 152 or i == 16505 or i == 162:
            s._set(st, m, 0)
            if i == 162 and s.soul_on:
                st.soul = min(6, st.soul + 3)
        elif i == 154:
            s._set(st, 0, m)
        elif i == 3577:
            if s.soul_on:
                st.soul = min(6, st.soul + 1)
        elif i == 36989:
            st.soul = 0
        elif i == 149:
            if st.af:
                s._set(st, 0, 1)
            elif st.ui:
                s._set(st, 1, 0)
        elif i == 158:
            st.mp = 10000
            s._set(st, m, 0); st.th = 1
            if s.hearts_on:
                st.uh = 3
            if s.paradox_on:
                st.paradox = 1
        elif i == 3576 or i == 159:
            if s.hearts_on:
                st.uh = 3
        elif i == 16506:
            s._set(st, 0, min(m, st.ui + 1))
            if s.hearts_on:
                st.uh = min(3, st.uh + 1)
            st.mp = min(10000, st.mp + s.ui_mp[st.ui])
        elif i in (144, 153, 36986, 7447, 7420, 36987):
            st.th = 0
        elif i == 25797:
            st.paradox = 0
            if st.af:
                st.fs = 1
        elif i in (7422, 16507):
            st.poly -= 1
        elif i == 25796:
            st.poly = min(s.poly_cap, st.poly + 1)
        elif i == 7561:
            st.swift = 1
        elif i == 7421:
            st.triple = 3
        # UI MP restore on ice hit (trait 296/458/459), after the stack change (INF)
        if i in s.ICE and st.ui > 0:
            k = st.ui if s.UI_RESTORE_AFTER_STACK else getattr(st, "_ui_before", 0)
            if k:
                st.mp = min(10000, st.mp + s.ui_mp[k])
        if i == 7562:
            s.sim.hastes  # noqa
            st.self["醒夢"] = [st.t + 21, 1]

    def _poly(s, st):
        if not s.poly_cap or st.enoch_since is None:
            return
        while st.t - st.enoch_since >= 30:
            st.enoch_since += 30
            st.poly = min(s.poly_cap, st.poly + 1)
