"""ROG/NIN module: mudras + ninjutsu, 忍氣, 風纏, 分身術, 隱遁/忍隱, 月影雷獸, 活殺自在, 天地人.

Every number below cites the TC 7.3 tooltip / sheet column it comes from (T1 = skills.json text or
sheet column of data/jobs/generated/NIN/actions.json), or is labelled INF (inference; INF (task brief) = value
given in the task brief, not present in the local data).

Model summary
 * Ninjutsu rows (風魔手裏劍 2265, 火遁 2266, 雷遁 2267, 冰遁 2268, 風遁 2269, 土遁 2270, 水遁 2271,
   劫火滅卻 16491, 冰晶亂流 16492) are the policy entries.  Casting one performs the whole mudra
   sequence named in its own tooltip ("按下列任意一種順序結印後發動忍術 「X」→「Y」..."): each mudra is
   a 0.5 s GCD-locked press (INF: task brief; the sheet only gives the 20 s charge recast), modelled as a
   pseudo cast of 0.5 s x mudras before the ninjutsu hits, then the ninjutsu GCD 1.5 s (T1 sheet
   recast of 2260 忍術 and of every ninjutsu row, CooldownGroup 58).  No other action can be used
   inside the sequence (T1 2260: "在結印狀態下發動其他技能會導致忍術失敗"), which the pseudo cast
   enforces.  The engine does not call replace(); 2260 忍術, 2272 通靈之術 (failed jutsu) and the
   mudra rows 2259/2261/2263 are never cast on their own.  st.log gets the mudra presses as
   zero-potency lines so a run log shows e.g. 天之印, 地之印, 雷遁之術.
 * Mudra charges: 2 charges, 20 s recharge (T1 2259/2261/2263 sheet MaxCharges 2, Recast 20,
   shared CooldownGroup 4; text "累積次數：2").  Only the first mudra of a sequence uses a charge
   (INF: 水遁/風遁/土遁 need 3 mudras while the cap is 2, so follow-up mudras cannot cost one).
   Charges are tracked by this module (engine charge key disabled on the mudra rows).
 * 活殺自在 2264 (Lv50): 15 s; one ninjutsu without charges, ninjutsu potency +30% (T1 2264 text).
   Lv76 trait 250: 火遁/冰遁 become 劫火滅卻/冰晶亂流 while it is active (so the plain rows are not
   usable then).  Consumed by the next ninjutsu (T1 "發動1次忍術").
 * 天地人 7403 (Lv70): 6 s, mudras become ninjutsu, up to 3 different ninjutsu, nothing else usable
   (T1 7403).  Step k uses the k-mudra result of the button sequence (INF from the 2259..2271
   sequence tables): step 1 = 風魔手裏劍, step 2 = a two-mudra jutsu extending step 1, step 3 = a
   three-mudra jutsu.  Each step: no mudra time, ninjutsu GCD 1.5 s (T1 sheet recast).  The module
   keeps every button history consistent with the steps so far.  Requires no 活殺自在 (T1).
   Lv100: 天理人道預備 30 s (T1 trait 588) -> 天理人道 (engine handles that status).
 * 隱遁 2245 needs "自身處於非戰鬥狀態" (T1) -> never usable in the simulated fight.  INF: the player
   is hidden before the pull (party run) and re-hides in the 4 s gap between solo mobs when 隱遁's
   20 s recast (T1 sheet) allows; Lv30+ that hide resets the mudra charges (T1 2245 30+ text
   "發動後若處於非戰鬥狀態則重置2次忍術的冷卻時間").  Any action other than 攻其不備/百雷銃 cancels
   隱遁 (T1 "發動衝刺以外的技能...會取消該狀態").  INF opener: while hidden and 攻其不備/百雷銃 is
   ready, only that action is usable for the first 0.5 s, so the pull starts with it.
 * 忍隱 (status 3848): 20 s from 風遁/水遁 (T1 2269/2271), lets one hide-only action be used without
   隱遁 (T1 effect text): 攻其不備 2258, 百雷銃 36958, 命水 16489 (T1 requirement).  Consumed by it.
 * 攻其不備 2258 / 百雷銃 36958: target takes +10% from the player for 15 s (T1 text; status 3254 /
   3906 "受到附加此狀態的玩家攻擊時所受傷害增加").  The engine's buff parser rejects the "目標" wording,
   so the module applies x1.10: 攻其不備 to the main target only (single-target action), 百雷銃 to
   every target hit (AoE, INF: all targets are inside its 5 m).
 * 奪取 2248: 受傷加重 +5% 20 s on the target (T1 text, main target);  介毒之術 36957 (Lv66, trait 585):
   +5% 20 s (T1 text; cone AoE -> INF all targets), +40 忍氣 (T1), Lv96 秘技預備 30 s (T1, engine).
   The +5% counts only the player's own damage (party members are not simulated).
 * 忍氣: gains from the action texts (T1 gaugeGain); "連擊成功：獲得N點忍氣" only when the combo hit
   (T1 wording; the engine credits it unconditionally, corrected here); cap 100 (INF, engine rule);
   spenders cost 50 (T1 sheet cost type 27 value 50 + text "發動條件：忍氣50點": 7401, 7402, 16493,
   36959, 36960).  Start of fight 0 (INF).
 * 分身術 16493 (Lv80): 5 stacks 30 s; each 戰技 (sheet ActionCategory 戰技) uses one stack and the
   shadow hits: melee 160, ranged 160 (飛刀), AoE 80 (血雨飛花/八卦無刃殺) (T1 16493 text); every
   shadow hit +5 忍氣 (T1; the parser credited that +5 to the 分身術 cast itself - removed).  Shadow
   hits are scheduled pet damage (sim.schedule) at the weaponskill time + 0.01 s (INF timing) with
   the player's 攻其不備/奪取 multipliers (INF: the shadow's hit counts as the player's).
   殘影鐮鼬 25774 (Lv82): needs 殘影鐮鼬預備 (45 s from 分身術, T1); INF: it is the shadow's own attack
   (T1 "自身的分身...發動") and does not use a 分身術 stack.
 * 風纏 (Lv54): 強甲破點突 3563 combo success +2 stacks, max 5 (T1 3563 text); 旋風刃 2255 +100
   potency while stacks > 0 (T1 2255 54+ text).  INF: 旋風刃 uses one stack per hit (consumption not
   in the text); no duration (none in the text).
 * 月影雷獸預備 (Lv90): 雷遁之術 +1 stack, max 3, 30 s (T1 2267 90+ / trait 441); 月影雷獸爪/牙 use
   one stack; any melee 戰技 removes all stacks (T1 "發動近身攻擊戰技會導致該效果消失"; INF: melee
   戰技 = every 戰技 except 飛刀 2247 (range 20, T1 sheet) and the Raiju/鐮鼬 rows).
 * 命水 16489 (Lv72): needs combat + 忍隱 (T1), +50 忍氣 (T1); Lv88 命水 30 s -> next 六道輪迴 500
   (Lv94 550, Lv96 是生滅法 850) (T1); the engine reads the conditional potency, the module consumes
   命水 on 六道輪迴/是生滅法 (T1 "下一次發動").
 * 秘技預備 (Lv96): 六道輪迴/大蝦蟆 become 是生滅法/蝦蟆仙 (T1 replacement text) -> the plain rows
   are unusable while it is up.
 * 土遁之術 2270: zone 18 s, potency 80 (T1).  INF: 80 per 3 s tick, 6 ticks (first at cast, by the
   engine), every target in range; a new 土遁 replaces the old zone.
 * 夢幻三段 3566 (Lv56): "連續3次物理攻擊 威力：180" (T1).  T3/INF: 180 per hit (x3 = 540) - it replaces
   斷絕 (200) through the mastery trait 515, so the total must exceed 200; T3 consolegameswiki
   "Dream Within a Dream": threefold attack, 180 per hit (7.1).
 * Trait 584 (Lv45): "自動攻擊間隔、戰技與魔法的詠唱及冷卻時間縮短15%" (T1).  The engine's trait regex
   misses this wording; the module scales the GCD of 戰技 rows by 0.85.  Mudras and ninjutsu are 能力
   (sheet ActionCategory) and keep 0.5 s / 1.5 s.
"""
import re
from jobmod import JobModule

TEN, CHI, JIN = 2259, 2261, 2263          # T1 Action rows 天之印 (Lv30) / 地之印 (Lv35) / 人之印 (Lv45)
MUDRA_NAME = {TEN: "天之印", CHI: "地之印", JIN: "人之印"}
MUDRA_GCD = 0.5                           # INF (task brief): mudra GCD lock (not in the sheet columns)
NINJUTSU_GCD = 1.5                        # T1: sheet recast of 2260 and every ninjutsu row (group 58)
MUDRA_RECHARGE = 20.0                     # T1: sheet recast of 2259/2261/2263
MUDRA_CHARGES = 2                         # T1: sheet MaxCharges + text "累積次數：2"
FUMA, KATON, RAITON, HYOTON, HUTON, DOTON, SUITON = 2265, 2266, 2267, 2268, 2269, 2270, 2271
GOKA, HYOSHO = 16491, 16492
# T1: the button orders printed in each ninjutsu's own tooltip
SEQ = {
    KATON: [(CHI, TEN), (JIN, TEN)],
    RAITON: [(TEN, CHI), (JIN, CHI)],
    HYOTON: [(TEN, JIN), (CHI, JIN)],
    HUTON: [(JIN, CHI, TEN), (CHI, JIN, TEN)],
    DOTON: [(TEN, JIN, CHI), (JIN, TEN, CHI)],
    SUITON: [(TEN, CHI, JIN), (CHI, TEN, JIN)],
    GOKA: [(CHI, TEN), (JIN, TEN)],
    HYOSHO: [(TEN, JIN), (CHI, JIN)],
}
JUTSU = {FUMA, KATON, RAITON, HYOTON, HUTON, DOTON, SUITON, GOKA, HYOSHO}
TRICK, KUNAI, MUG, DOKUMORI, HIDE = 2258, 36958, 2248, 36957, 2245
TCJ, KASSATSU, BUNSHIN, KAMA, MEISUI = 7403, 2264, 16493, 25774, 16489
FORKED, FLEETING = 25777, 25778
BHAVA, HELLFROG, ZESHO, DEATHFROG = 7402, 7401, 36960, 36959
NINKI_SPEND = {BHAVA, HELLFROG, BUNSHIN, ZESHO, DEATHFROG}   # T1 sheet cost type 27 value 50
NINKI = "忍氣"
NINKI_CAP = 100                           # INF (engine rule for percentage gauges)
WS = {2240, 2242, 2247, 2255, 2254, 16488, 3563, 25774, 25777, 25778}   # T1 sheet ActionCategory 戰技
SHADOW_SKIP = {KAMA}                      # INF: 殘影鐮鼬 is the shadow's own attack
RANGED_WS = {2247}                        # T1 飛刀 range 20 ("遠距離物理攻擊")
AOE_WS = {2254, 16488}                    # T1 "對自身周圍的敵人發動範圍物理攻擊"
MELEE_WS = WS - RANGED_WS - {KAMA, FORKED, FLEETING}   # INF (see header)
OWNED_STATUS = {"隱遁", "忍隱", "結印", "攻其不備", "百雷銃", "活殺自在", "天地人", "風纏", "分身術",
                "月影雷獸預備", "束縛", "自身處於戰鬥狀態及忍隱", "範圍內所有目標附加40%加重"}
COMBO_NINKI = re.compile(r"連擊成功：獲得(\d+)點忍氣")


class NinModule(JobModule):
    JOBS = ("ROG", "NIN")
    NAME = "nin (mudra/ninjutsu, 忍氣, 風纏, 分身術, 隱遁/忍隱)"
    PET_DAMAGE = True
    HANDLES = {"攻其不備", "百雷銃", "風魔手裏劍", "火遁之術", "雷遁之術", "冰遁之術", "風遁之術", "土遁之術",
               "水遁之術", "劫火滅卻之術", "冰晶亂流之術", "命水", "殘影鐮鼬", "月影雷獸爪", "月影雷獸牙",
               "分身術", "旋風刃", "強甲破點突", "夢幻三段", "天地人", "活殺自在", "六道輪迴",
               "通靈之術・大蝦蟆", "是生滅法", "通靈之術・蝦蟆仙", "介毒之術", "奪取", "隱遁"}
    SOURCES = ["Action 2259/2261/2263 mudra sheet (MaxCharges 2, Recast 20, groups 4+58) and text",
               "Action 2260 忍術 text + recast 1.5", "Action 2265..2271, 16491, 16492 ninjutsu texts",
               "Action 2264 活殺自在, 7403 天地人, 16489 命水, 16493 分身術, 25774, 25777, 25778 texts",
               "Action 2245 隱遁, 2258 攻其不備, 36958 百雷銃, 2248 奪取, 36957 介毒之術 texts",
               "Action 3563 強甲破點突 / 2255 旋風刃 風纏 text", "Trait 584, 515, 250, 441, 587, 588",
               "Status 3848 忍隱, 3254/3906 (player-specific vulnerability), 2690, 2723, 3850, 3851"]
    SOLO_REHIDE = True    # INF switch (header)
    PREPULL_HIDE = True   # INF switch (header)
    DWAD_PER_HIT = True   # INF switch: 夢幻三段 180 read as per hit (x3); False = 180 total

    def __init__(s, sim):
        s.sim = sim
        s.L = sim.L
        K = sim.kit
        from sim import skills
        cat = {a["id"]: a["category"] for a in skills()[sim.job]["actions"]}
        s.haste = 15 if (sim.job == "NIN" and s.L >= 45) else 0   # T1 trait 584 (Lv45)
        for a in K.values():
            if a.gcd and cat.get(a.id) == "戰技" and s.haste:
                a.gcd_recast = a.gcd_recast * (1 - s.haste / 100.0)
            if a.id in MUDRA_NAME:
                a.own_cd = None          # charges tracked by the module (see header)
        s.mudras = [m for m in (TEN, CHI, JIN) if m in K]
        s.trick = K.get(KUNAI) or K.get(TRICK)
        s.kassatsu_upgrade = s.L >= 76   # T1 trait 250
        s.kaze_on = 3563 in K            # T1 3563 (Lv54)
        s.raiju_on = s.L >= 90           # T1 2267 90+ text / trait 441
        s.higi_on = s.L >= 96            # T1 trait 587
        b = K.get(BUNSHIN)
        s.shadow = {"melee": 160, "ranged": 160, "aoe": 80}       # T1 16493 text
        if b is not None:
            for c in b.cond_potency:
                if c.get("condition") == "近身":
                    s.shadow["melee"] = c["value"]
                elif c.get("condition") == "遠程":
                    s.shadow["ranged"] = c["value"]
                elif c.get("condition") == "範圍":
                    s.shadow["aoe"] = c["value"]
        s.jutsu_seq = {}
        for j in JUTSU:
            if j == FUMA:
                s.jutsu_seq[j] = (s.mudras[0],) if s.mudras else None
            else:
                s.jutsu_seq[j] = next((q for q in SEQ[j] if all(m in s.mudras for m in q)), None)

    # ------------------------------------------------------------ state
    def init(s, st):
        st.mud = []               # recharge completion times of used mudra charges
        st.kaze = 0
        st.raiju = 0; st.raiju_until = 0.0
        st.bun = 0; st.bun_until = 0.0
        st.kama_until = 0.0
        st.tcj_until = 0.0; st.tcj_left = 0; st.tcj_seqs = set()
        st.vuln_until = 0.0; st.vuln_aoe = False
        st.trick_main_only = True
        st.hide = False; st.hide_since = 0.0
        st.doton = []
        st._pi = 0; st._pre_ninki = 0; st._combo_hit = False; st._jstart = 0.0; st._jn = 0
        st._tcj_cast = False
        st.gauge[NINKI] = 0       # INF: empty at the pull
        if s.PREPULL_HIDE and s.trick is not None:
            s._hide(st)

    def _hide(s, st):
        st.hide = True; st.hide_since = st.t
        st.self["隱遁"] = [1e9, 1]

    def on_new_mob(s, st):
        for e in list(getattr(st, "doton", [])):
            if e in st.sched:
                st.sched.remove(e)
        st.doton = []
        if not s.SOLO_REHIDE or HIDE not in s.sim.kit:
            return
        h = s.sim.kit[HIDE]
        if not s.sim.ready(st, h):
            return
        if s.trick is None and s.L < 30:
            return
        s._hide(st)
        s.sim.put_cd(st, h, 0)
        st.log.append((round(st.t, 2), HIDE, h.name + " (INF: re-hide between mobs)", 0.0))
        if s.L >= 30:
            st.mud = []           # T1 2245 30+: resets the mudra charges out of combat

    # ------------------------------------------------------------ helpers
    def charges(s, st):
        return MUDRA_CHARGES - sum(1 for x in getattr(st, "mud", []) if x > st.t + 1e-9)

    def _use_charge(s, st, t):
        lst = [x for x in st.mud if x > t + 1e-9]
        start = max(lst) if lst else t
        lst.append(max(start, t) + MUDRA_RECHARGE)
        st.mud = lst

    def _cd_left(s, st, a):
        if a is None:
            return 999.0
        key = s.sim.cd_key(a)
        if key is None:
            return 0.0
        lst = [x for x in st.cd.get(key, []) if x > st.t + 1e-9]
        if len(lst) < max(a.charges, 1):
            return 0.0
        return min(lst) - st.t

    def _kassatsu(s, st):
        return s.sim.has(st, "活殺自在")

    def _tcj(s, st):
        return getattr(st, "tcj_left", 0) > 0 and st.tcj_until > st.t + 1e-9

    def _resolve(s, seq):
        if len(seq) == 1:
            return FUMA
        for j in (KATON, RAITON, HYOTON, HUTON, DOTON, SUITON):
            if tuple(seq) in SEQ[j]:
                return j
        return None

    def _tcj_next(s, st, i):
        out = set()
        for q in st.tcj_seqs:
            for m in s.mudras:
                if m not in q and s._resolve(q + (m,)) == i:
                    out.add(q + (m,))
        return out

    def _raiju(s, st):
        return st.raiju if (st.raiju > 0 and st.raiju_until > st.t + 1e-9) else 0

    def _bun(s, st):
        return st.bun if (st.bun > 0 and st.bun_until > st.t + 1e-9) else 0

    def _mult(s, st, a, idx):
        """module damage multipliers on target idx (攻其不備/百雷銃 +10%, 奪取/介毒 +5%)."""
        m = 1.0
        if s.sim.has(st, "百雷銃") or (s.sim.has(st, "攻其不備") and idx == 0):
            m *= 1.10                     # T1 2258 / 36958 text
        if st.vuln_until > st.t + 1e-9 and (idx == 0 or st.vuln_aoe):
            m *= 1.05                     # T1 2248 / 36957 text
        return m

    def _hide_gate(s, st):
        return (getattr(st, "hide", False) and s.trick is not None and st.t - st.hide_since < 0.5
                and s.sim.ready(st, s.trick))

    # ------------------------------------------------------------ engine hooks
    def handles_status(s, nm):
        return nm in OWNED_STATUS or "殘影鐮鼬預備" in nm

    def status_ok(s, st, nm):
        if nm == "隱遁":
            return getattr(st, "hide", False) or s.sim.has(st, "忍隱")
        if nm == "自身處於戰鬥狀態及忍隱":
            return st.in_combat and s.sim.has(st, "忍隱")
        if nm == "結印":
            return True               # the ninjutsu row performs its mudras (usable() gates it)
        if nm == "月影雷獸預備":
            return s._raiju(st) > 0
        if "殘影鐮鼬預備" in nm:
            return getattr(st, "kama_until", 0) > st.t + 1e-9
        if nm == "風纏":
            return getattr(st, "kaze", 0) > 0
        if nm == "分身術":
            return s._bun(st) > 0
        if nm == "天地人":
            return s._tcj(st)
        if nm in ("束縛", "範圍內所有目標附加40%加重"):
            return False
        return s.sim.has(st, nm)

    def text_ok(s, st, a, text):
        if "非戰鬥狀態" in text:
            return not st.in_combat            # T1 2245
        if "活殺自在" in text:
            return s._kassatsu(st)             # T1 16491/16492
        if "結印" in text or "印的狀態" in text:
            return True                        # sequence gating in usable()
        return False

    def handles_cost(s, a):
        return a.id in NINKI_SPEND

    def gauge(s, st, k):
        if k == "MUDRA":
            return s.charges(st)
        if k == "KAZE":
            return getattr(st, "kaze", 0)
        if k == "RAIJU":
            return s._raiju(st)
        if k == "BUNSHIN":
            return s._bun(st)
        if k == "KAMA":
            return 1 if getattr(st, "kama_until", 0) > st.t else 0
        if k == "TCJ":
            return st.tcj_left if s._tcj(st) else 0
        if k == "KASSATSU":
            return 1 if s._kassatsu(st) else 0
        if k == "SHADOW":
            return 1 if s.sim.has(st, "忍隱") else 0
        if k == "TRICK":
            return 1 if (s.sim.has(st, "攻其不備") or s.sim.has(st, "百雷銃")) else 0
        if k == "VULN":
            return 1 if getattr(st, "vuln_until", 0) > st.t else 0
        if k == "DOTON":
            return 1 if any(e in st.__dict__.get("sched", []) for e in getattr(st, "doton", [])) else 0
        if k == "TRICKCD":
            return s._cd_left(st, s.trick)
        if k == "MUGCD":
            return s._cd_left(st, s.sim.kit.get(DOKUMORI) or s.sim.kit.get(MUG))
        if k == "MEISUICD":
            return s._cd_left(st, s.sim.kit.get(MEISUI))
        if k == "TCJCD":
            return s._cd_left(st, s.sim.kit.get(TCJ))
        if k == "KASSATSUCD":
            return s._cd_left(st, s.sim.kit.get(KASSATSU))
        if k == "BUNSHINCD":
            return s._cd_left(st, s.sim.kit.get(BUNSHIN))
        return None

    def usable(s, st, a):
        i = a.id
        if s._tcj(st):
            # T1 7403: only ninjutsu during 天地人; step k = k-mudra result of the button history
            return i in JUTSU and i not in (GOKA, HYOSHO) and bool(s._tcj_next(st, i))
        if s._hide_gate(st) and a is not s.trick:
            return False                       # INF opener (header)
        if i in MUDRA_NAME or i in (2260, 2272):
            return False                       # folded into the ninjutsu rows (header)
        if i in JUTSU:
            if s.jutsu_seq.get(i) is None:
                return False
            k = s._kassatsu(st)
            if i in (GOKA, HYOSHO) and not k:
                return False                   # T1 16491/16492 "在活殺自在效果時間內"
            if k and s.kassatsu_upgrade and i in (KATON, HYOTON):
                return False                   # T1 trait 250: they become 劫火滅卻/冰晶亂流
            return k or s.charges(st) >= 1
        if i == TCJ and s._kassatsu(st):
            return False                       # T1 7403 "非活殺自在狀態中"
        if i in (BHAVA, HELLFROG) and s.higi_on and s.sim.has(st, "秘技預備"):
            return False                       # T1 36959/36960: replaced while 秘技預備
        if i in (FORKED, FLEETING) and s._raiju(st) == 0:
            return False
        if i == KAMA and not st.kama_until > st.t + 1e-9:
            return False
        if i in (TRICK, KUNAI) and not (st.hide or s.sim.has(st, "忍隱")):
            return False
        if i == MEISUI and not (st.in_combat and s.sim.has(st, "忍隱")):
            return False
        if i in NINKI_SPEND and st.gauge.get(NINKI, 0) < 50:
            return False                       # T1 "發動條件：忍氣50點"
        return True

    def cast(s, st, a, c):
        i = a.id
        if i in JUTSU:
            n = 0 if s._tcj(st) else len(s.jutsu_seq[i])
            st._jstart = st.t; st._jn = n; st._tcj_cast = s._tcj(st)
            a.gcd_recast = MUDRA_GCD * n + NINKI_JUTSU_GCD()
            return MUDRA_GCD * n
        return c

    def potency(s, st, a, p):
        idx = st._pi; st._pi += 1
        i = a.id
        if idx == 0:
            st._pre_ninki = st.gauge.get(NINKI, 0)
            st._combo_hit = bool(a.combo and st.combo in a.combo and st.combo_until > st.t)
        if i == 2255 and s.kaze_on and st.kaze > 0 and p:
            p += 100                           # T1 2255 54+ "風纏狀態下威力提升100"
        if i == 3566 and s.DWAD_PER_HIT:
            p *= 3                             # T3 (consolegameswiki) + INF: 3 hits of 180 (header)
        if i in JUTSU and s._kassatsu(st) and not s._tcj(st):
            p *= 1.30                          # T1 2264 "在效果中發動的忍術威力提高30%"
        return p * s._mult(st, a, idx)

    def on_cast(s, st, a):
        i = a.id
        st._pi = 0
        sim = s.sim
        # 忍氣 (T1 gains/costs, combo-success clause, shadow gain moved to the hits)
        g = sum(v for r, v in a.gauge_gain if r == NINKI)
        if i == BUNSHIN:
            g = 0
        elif COMBO_NINKI.search(a.text) and not st._combo_hit:
            g = 0
        nk = min(NINKI_CAP, st._pre_ninki + g)
        if i in NINKI_SPEND:
            nk = max(0, nk - 50)
        st.gauge[NINKI] = nk
        # 隱遁 cancelled by any action (T1 2245); 攻其不備/百雷銃 use 隱遁 first, else 忍隱
        if i in (TRICK, KUNAI):
            if st.hide:
                st.hide = False
            else:
                st.self.pop("忍隱", None)
            nm = "百雷銃" if i == KUNAI else "攻其不備"
            st.self[nm] = [st.t + 15, 1]       # T1 "持續時間：15秒"
        if st.hide and i not in (TRICK, KUNAI):
            st.hide = False
        if not st.hide:
            st.self.pop("隱遁", None)
        # ninjutsu
        if i in JUTSU:
            if st._tcj_cast:
                st.tcj_seqs = s._tcj_next(st, i)
                st.tcj_left -= 1
                if st.tcj_left <= 0 or not st.tcj_seqs:
                    st.tcj_left = 0; st.tcj_until = 0.0; st.self.pop("天地人", None)
            else:
                seq = s.jutsu_seq[i]
                for k, m in enumerate(seq):
                    st.log.append((round(st._jstart + MUDRA_GCD * k, 2), m, MUDRA_NAME[m], 0.0))
                if s._kassatsu(st):
                    st.self.pop("活殺自在", None)   # T1 "發動1次忍術"
                else:
                    s._use_charge(st, st._jstart)
            if i in (HUTON, SUITON):
                st.self["忍隱"] = [st.t + 20, 1]   # T1 2269/2271 "持續時間：20秒"
            if i == RAITON and s.raiju_on:
                st.raiju = min(3, s._raiju(st) + 1); st.raiju_until = st.t + 30   # T1 2267 90+
            if i == DOTON:
                for e in list(st.doton):
                    if e in st.sched:
                        st.sched.remove(e)
                pot = 80 * (1.30 if (s._kassatsu(st) and not st._tcj_cast) else 1.0)   # T1 2270
                m = s._mult(st, a, 0)
                st.doton = []
                for k in range(1, 6):          # INF: 3 s ticks, 18 s -> 6 ticks incl. the cast hit
                    sim.schedule(st, st.t + 3.0 * k, pot, kind="doton", aoe=True, mult=m)
                    st.doton.append(st.sched[-1])
            st.self.pop("束縛", None)
        st.self.pop("範圍內所有目標附加40%加重", None)
        # 月影雷獸
        if i in (FORKED, FLEETING):
            st.raiju = max(0, s._raiju(st) - 1)
        elif i in MELEE_WS:
            st.raiju = 0                       # T1 "發動近身攻擊戰技會導致該效果消失"
        if s._raiju(st):
            st.self["月影雷獸預備"] = [st.raiju_until, st.raiju]
        else:
            st.self.pop("月影雷獸預備", None)
        # 風纏
        if s.kaze_on:
            if i == 3563 and st._combo_hit:
                st.kaze = min(5, st.kaze + 2)  # T1 3563 "連擊成功：2階風纏 | 最大階數：5階"
            elif i == 2255 and st.kaze > 0:
                st.kaze -= 1                   # INF (header)
            st.self.pop("風纏", None)
            if st.kaze:
                st.self["風纏"] = [1e9, st.kaze]
        # 分身術
        if i == BUNSHIN:
            st.bun = 5; st.bun_until = st.t + 30   # T1 16493 "5階 ... 持續時間：30秒"
            if s.L >= 82:
                st.kama_until = st.t + 45          # T1 16493 82+ "殘影鐮鼬預備 持續時間：45秒"
        elif i in WS and i not in SHADOW_SKIP and s._bun(st):
            st.bun -= 1
            kind = "aoe" if i in AOE_WS else ("ranged" if i in RANGED_WS else "melee")
            mm = s._mult(st, a, 0) * sim.buff_mult(st, a)
            sim.schedule(st, st.t + 0.01, s.shadow[kind], kind="pet", aoe=(kind == "aoe"), mult=mm)
            st.gauge[NINKI] = min(NINKI_CAP, st.gauge[NINKI] + 5)   # T1 "分身的攻擊命中時自身獲得5點忍氣"
        if i == KAMA:
            st.kama_until = 0.0
        if s._bun(st):
            st.self["分身術"] = [st.bun_until, st.bun]
        else:
            st.self.pop("分身術", None)
        for k in list(st.self):
            if "殘影鐮鼬預備" in k:
                st.self.pop(k)
        if st.kama_until > st.t:
            st.self["殘影鐮鼬預備"] = [st.kama_until, 1]
        # buffs / states
        if i == KASSATSU:
            st.self["活殺自在"] = [st.t + 15, 1]   # T1 2264 "持續時間：15秒"
        elif i == TCJ:
            st.tcj_until = st.t + 6; st.tcj_left = 3   # T1 7403 "持續時間：6秒 ... 最多可發動3種忍術"
            st.tcj_seqs = {()}
            st.self["天地人"] = [st.tcj_until, 3]
        elif i == MEISUI:
            st.self.pop("忍隱", None)          # T1 "消耗自身附加的忍隱"
        elif i in (BHAVA, ZESHO):
            st.self.pop("命水", None)          # T1 命水 "下一次發動的..."
        elif i in (MUG, DOKUMORI):
            st.vuln_until = st.t + 20; st.vuln_aoe = (i == DOKUMORI)   # T1 "持續時間：20秒"


def NINKI_JUTSU_GCD():
    return NINJUTSU_GCD


def _E(K, i, cond, why, out):
    if i in K:
        out.append({"action_id": i, "cond": list(cond), "why": list(why)})


def _candidates(K, L):
    g, o = [], []
    aoe3 = "enemies.near.target(5)>=3"
    # GCD
    _E(K, FLEETING, [], ["月影雷獸牙 700: uses a 月影雷獸預備 stack that any melee 戰技 would remove (T1 2267/25778)"], g)
    for c in (["gauge:TCJ>=1"],):
        _E(K, FUMA, c, ["天地人 step 1 (T1 7403)"], g)
        _E(K, DOTON, c + [aoe3], ["天地人 step 3 AoE"], g)
        _E(K, HUTON, c + ["enemies.near.target(5)>=2"], ["天地人 step 3 AoE"], g)
        _E(K, RAITON, c, ["天地人 step 2"], g)
        _E(K, KATON, c + [aoe3], ["天地人 step 2 AoE"], g)
        _E(K, SUITON, c, ["天地人 step 3 (忍隱 for 攻其不備/命水)"], g)
    _E(K, GOKA, ["gauge:KASSATSU>=1", aoe3], ["劫火滅卻 600 AoE under 活殺自在 (T1 trait 250)"], g)
    _E(K, HYOSHO, ["gauge:KASSATSU>=1"], ["冰晶亂流 1300 under 活殺自在 (+30%)"], g)
    _E(K, RAITON, ["gauge:KASSATSU>=1"], ["雷遁 under 活殺自在 (+30%, no charge)"], g)
    _E(K, KAMA, [], ["殘影鐮鼬 700 AoE +10 忍氣 (T1 25774)"], g)
    for th in (20, 15, 10, 5):
        _E(K, SUITON, ["gauge:SHADOW==0", "gauge:TRICKCD<=%d" % th], ["水遁 gives 忍隱 20 s for 攻其不備/百雷銃 (T1 2271); prepare %d s ahead" % th], g)
        _E(K, HUTON, ["gauge:SHADOW==0", "gauge:TRICKCD<=%d" % th, "enemies.near.target(5)>=2"], ["風遁 AoE 240 + 忍隱"], g)
    _E(K, SUITON, ["gauge:SHADOW==0", "gauge:MEISUICD<=3", "gauge:TRICKCD>=20"], ["水遁 for 命水 (忍隱 -> 50 忍氣)"], g)
    _E(K, DOTON, ["gauge:DOTON==0", aoe3, "gauge:MUDRA>=1"], ["土遁 zone 80/3 s 18 s (INF ticks)"], g)
    _E(K, KATON, ["gauge:MUDRA>=1", "enemies.near.target(5)>=2"], ["火遁 350 AoE"], g)
    for c in (["gauge:MUDRA>=2"], ["gauge:MUDRA>=1", "gauge:TRICK>=1"], ["gauge:MUDRA>=1", "gauge:TRICKCD>=25"], ["gauge:MUDRA>=1"]):
        _E(K, RAITON, c, ["雷遁 650/740 single target (T1 2267)"], g)
        if RAITON not in K:
            _E(K, FUMA, c, ["風魔手裏劍 450 (T1 2265)"], g)
    _E(K, FORKED, [], ["月影雷獸爪 (same as 牙, gap closer)"], g)
    _E(K, 2255, ["combo.last:2242", "gauge:KAZE>=1"], ["旋風刃 +100 with 風纏 (T1 2255)"], g)
    _E(K, 3563, ["combo.last:2242", "gauge:KAZE<=3"], ["強甲破點突 +2 風纏 (T1 3563)"], g)
    _E(K, 2255, ["combo.last:2242"], ["旋風刃 finisher"], g)
    # oGCD
    _E(K, 36961, [], ["天理人道 1100 (T1 36961)"], o)
    _E(K, KUNAI, [], ["百雷銃 700 + 10% 15 s; needs 隱遁/忍隱 (T1)"], o)
    _E(K, TRICK, [], ["攻其不備 300/400 + 10% 15 s; needs 隱遁/忍隱 (T1)"], o)
    _E(K, DOKUMORI, [], ["介毒之術 400 + 5% 20 s + 40 忍氣 (T1)"], o)
    _E(K, MUG, [], ["奪取 150 + 5% 20 s (T1)"], o)
    _E(K, KASSATSU, ["gauge:TRICK>=1"], ["活殺自在 inside the 10% window"], o)
    _E(K, KASSATSU, [], ["活殺自在 on cooldown"], o)
    _E(K, TCJ, ["gauge:TRICK>=1", "gauge:MUDRA<=1"], ["天地人 inside the 10% window"], o)
    _E(K, TCJ, [], ["天地人 on cooldown"], o)
    _E(K, BUNSHIN, [], ["分身術: 5 shadow hits (T1 16493)"], o)
    _E(K, MEISUI, ["gauge:TRICKCD>=20", "gauge:忍氣<=50"], ["命水 +50 忍氣 when 忍隱 is not needed for 攻其不備"], o)
    for i in (ZESHO, DEATHFROG, BHAVA, HELLFROG):
        _E(K, i, ["gauge:忍氣>=90"], ["spend 忍氣 before cap 100"], o)
        _E(K, i, ["gauge:TRICK>=1"], ["spend 忍氣 inside the 10% window"], o)
        _E(K, i, [], ["spend 忍氣"], o)
    _E(K, 3566, [], ["夢幻三段 3x180 (T1/INF)"], o)
    _E(K, 2246, [], ["斷絕 200"], o)
    return g, o


NinModule.candidates = classmethod(lambda cls, K, L: _candidates(K, L))
