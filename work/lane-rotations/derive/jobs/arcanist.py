"""ACN/SMN and SCH job modules (TC 7.3 text model).  Every number cites its source:
  A<id> = Action tooltip in skills.json (TC ActionTransient), T<id> = Trait text, S<id> = Status row,
  AS<id> = TC Action sheet row read with tools/job_audit/local_excel (Column8 cast x0.1 s, Column9
  recast x0.1 s, Column20 level, Column24 cost type) + ActionTransient tooltip of the same id,
  PA<id> = pet-side Action tooltip in lb-pets/pets.json (Pet sheet columns 1-8 link the pet to it),
  INF = inference (not in local text), T3 = outside reference (guide notes).

ACN/SMN facts used
  Carbuncle: A25798 summon (no combat requirement) -> INF summoned before the pull, persists between
    mobs.  "卡邦庫爾處於同行狀態" gates A25799/A25800/A3581/A7427/A25831/A36992 and every gem summon.
    A25802..: "...顯現時，之前召喚出的卡邦庫爾會被暫時回收，並在顯現時間結束後再次出現".
    Demi 顯現時間 15 s (A7427/A25831/A36992) -> no Carbuncle (no primal summon, no Aethercharge) while a
    demi is out.  Egi 顯現時間 is not stated: INF the egi stays while its attunement lasts (Carbuncle
    withdrawn => one attunement at a time; the next primal needs the current stacks spent/expired).
  Aethercharge A25800 (Lv6-57): 15 s, Ruin/Ruin II/Ruin III +50 potency, Outburst +20; grants the
    arcana (Lv6 ruby; Lv15 +topaz T466; Lv22 +emerald T467).  T474 (Lv58): -> 龍神附體 A3581 (15 s,
    arcana, Ruin III -> 星極脈衝 A25820, Outburst -> 星極火光 A25821).  T178 (Lv70): -> 龍神召喚 A7427
    (Bahamut 15 s).  T502 (Lv80): after a Bahamut 龍神召喚 becomes 鳳凰召喚 A25831.  T619 (Lv100):
    烈日巴哈姆特 A36992 alternates with Bahamut and Phoenix (order S,B,S,P INF - guide/Balance T3).
  Gem summons: A25802/3/4 (400), A25805/6/7 (500 Lv30-49, 600 Lv50+; Garuda 100 Lv45-49),
    A25838/9/40 (750 Lv90, 800 Lv94); attunement 火 2 stacks, 土 4, 風 4, 30 s (same tooltips).
    Sheet cost types 71 (value 1/2/3 = ruby/topaz/emerald arcanum, INF pairing) and 72/73/74
    (attunement element of the Rites/Catastrophes, INF pairing); one stack per gem cast (INF).
    Pet damage: delivered by the egi/carbuncle (A text "令...發動") -> sim.schedule(kind="pet").
  寶石耀 A25883 / 寶石輝 A25884 carry no potency; the rows they become are not in skills.json but are in
    the TC sheets (AS25808-25819, AS25814-25816, AS25827-25829, see GEM_* below).  T476 (Lv72): 寶石耀 ->
    Rites A25823-25825; T478 (Lv82): 寶石輝 -> Catastrophes A25832-25834 (in the kit).
  Aetherflow 乙太超流 (S304 maxStacks 3): A16508/A16510 +2; A181/A36990/A3578 cost type 30 value 1.
  Demi pets: Bahamut 真龍波 PA7428 150, Phoenix 赤焰 PA16519 150, Solar 光芒 PA36993 160 - one hit per
    player Astral Impulse/Flare (resp. Fountain/Brand, Umbral Impulse/Flare) during the demi (T3: casters
    guide rules_smn.py "Wyrmwave via Astral Impulse"); Enkindle A7429/A16516/A36998 (1300/1300/1500,
    -50% others) -> pet hit.  不死鳥之翼 PA16517 HoT 100 / 21 s on appearance (party heal, INF 7 ticks).
    Astral Flow buttons (A25822): Deathflare A3582, Rekindle A25830, Sunflare A36996 via the demi
    statuses; Crimson Cyclone/Strike, Mountain Buster, Slipstream via their 預備 grants (engine).
    "發動其他召喚技能會導致該效果消失" (A25805 Lv86, A25824 Lv86, A25835): any summon clears them.
  Trait 66/69: "自身與召喚獸...技能" x1.1/x1.3 -> pet hits use the trait multiplier (sim.schedule).
  INF: party buff 灼熱之光 (A25801) applies to pet hits (snapshot at command time).

SCH facts used
  Fairy A17215 (no combat requirement) -> INF summoned before the pull.  Embrace 仙光的擁抱 PA802 180
    (T493 Lv85; INF 150 below 85), PetAction recast 3.0 s (pets.json, Action sheet) on "HP減少的隊員"
    -> counted only up to the outstanding heal debt of the duty model (sim.heal_debt).  Seraph A16545
    22 s, its 熾天的幕簾 PA16548 heal 180 + shield 100% every 3 s (T493 180 at 85, INF 150 below).
  Aetherflow: A166 max stacks (3, S304) + 20% max MP; A3587 Dissipation max stacks, fairy withdrawn
    30 s, own healing +20% (INF applied as add_heal 20% of the heal), no Embrace meanwhile.
    Spenders cost type 30 value 1: A167 (100 dmg), A189, A188, A3583, A7434.  costmap maps type 30 to
    異想乙太 (engine artefact) -> this module charges Aetherflow itself (handles_cost).
  異想乙太: +10 per Aetherflow spender (A167/189/188/3583/7434 Lv70 text, engine gaugeGain) only while the
    fairy or Seraph is present (A7437 text "異想乙太獲得條件").  A7437 Fey Union: 300 per tick, -10 gauge per
    tick (INF 3 s tick), fairy does nothing else.
  Chain Stratagem A7436: target crit rate +10% 20 s (S1406) -> INF damage x(1+0.10*0.40/1.02)=x1.039
    on own hits/DoT snapshots (crit damage x1.40 INF, base crit 5% INF, as sim.CRIT_GUARANTEED notes).
  Recitation A16542: next 185/186/37013/3583/7434 free of MP and Aetherflow, guaranteed crit (INF +35%).
  HoT/shield heal values the parser misses (patched on the Act, party = sim.DUTY party_targets INF):
    A16537 80 x 7 ticks (21 s), A188 Lv78 100 x 5 (15 s), A16546 250 + 100% shield, A37014 100 x 6
    (20 s), A185/A37015 shield 125%/180% of the heal (T493 180% at 85), A7437 0 (module-driven).
  Ruin II A17870: movement-only (task rule; the sim has no movement) -> never cast.
"""
import re
from jobmod import JobModule

PET_DELAY = 0.5   # INF: pet hit lands 0.5 s after the command
CHAIN_MULT = 1 + 0.10 * 0.40 / 1.02   # INF, see header


def _st(st, k, d):
    v = getattr(st, k, None)
    if v is None:
        setattr(st, k, d)
        return d
    return v


class _Common(JobModule):
    """Aetherflow stacks, Lucid Dreaming, Swiftcast."""
    AF_CAP = 3          # S304 乙太超流 maxStacks 3; A166 "最大階數：3階"
    LUCID = 7562
    SWIFT = 7561

    def _af(self, st):
        return _st(st, "aeflow", 0)

    def _lucid_swift(self, st, a):
        if a.id == self.LUCID:
            st.self["醒夢"] = [st.t + 21, 1]      # A7562 持續時間：21秒 (MP 55 -> engine 550 INF)
        elif a.id == self.SWIFT:
            st.swift = 1
            st.self["即刻詠唱"] = [st.t + 10, 1]  # A7561 持續時間：10秒

    def _swift_cast(self, st, a, c):
        if c > 0 and getattr(st, "swift", 0) and self.sim.has(st, "即刻詠唱"):
            st._swift_used = True
            return 0
        return c

    def _swift_consume(self, st):
        if getattr(st, "_swift_used", False):
            st.swift = 0; st._swift_used = False
            st.self.pop("即刻詠唱", None)


# ================================================================================================
# ACN / SMN
# ================================================================================================
# gem spells cast through 寶石耀/寶石輝 below Lv72/82 (TC Action sheet + ActionTransient, see header)
GEM_ST = [  # (from level, {element: potency}, source)
    (6, {"R": 340, "T": 240, "E": 160}, "AS25808 紅寶石毀滅 340 / AS25809 黃寶石毀滅 240 / AS25810 綠寶石毀滅 160 (Column20 lv 6/15/22)"),
    (30, {"R": 380, "T": 270, "E": 170}, "AS25811/25812/25813 中毀滅 gems 380/270/170 (Column20 lv 30, T217)"),
    (54, {"R": 410, "T": 300, "E": 180}, "AS25817/25818/25819 大毀滅 gems 410/300/180 (Column20 lv 54, T473)"),
]
GEM_AOE = [
    (26, {"R": 160, "T": 110, "E": 70}, "AS25814/25815/25816 迸裂 gems 160/110/70 (Column20 lv 26)"),
    (74, {"R": 190, "T": 130, "E": 90}, "AS25827/25828/25829 災禍 gems 190/130/90 (Column20 lv 74, T477)"),
]
GEM_TIME = {"R": (2.8, 3.0), "T": (0.0, 2.5), "E": (0.0, 1.5)}   # AS2580x Column8/Column9 (cast/recast)
ATT_STACKS = {"R": 2, "T": 4, "E": 4}                          # A25802/25803/25804 "2階/4階"
ATT_DUR = 30.0                                                  # same tooltips 持續時間：30秒
ELEM_NAME = {"R": "火屬性乙太", "T": "土屬性乙太", "E": "風屬性乙太"}
ARC_NAME = {"R": "紅寶石的奧秘", "T": "黃寶石的奧秘", "E": "綠寶石的奧秘"}
SUMMON_ELEM = {25802: "R", 25805: "R", 25838: "R", 25803: "T", 25806: "T", 25839: "T",
               25804: "E", 25807: "E", 25840: "E"}
RITE_ELEM = {25823: "R", 25824: "T", 25825: "E", 25832: "R", 25833: "T", 25834: "E"}
DEMI_ACT = {3581: "D", 7427: "B", 25831: "P", 36992: "S"}       # D = Lv58-69 trance without a pet
DEMI_STATUS = {"D": "龍神附體", "B": "龍神附體", "P": "鳳凰附體", "S": "烈日龍神附體"}   # A3581/A7427/A25831/A36992 grants
DEMI_DUR = 15.0                                                  # 顯現時間：15秒 / A3581 持續時間：15秒 (S3228/S3229 [15])
DEMI_TEXT = {"亞靈神巴哈姆特顯現中": "B", "亞靈神鳳凰顯現中": "P", "烈日巴哈姆特顯現中": "S"}
ENKINDLE = {7429: "B", 16516: "P", 36998: "S"}
# demi auto hits (pets.json PetAction tooltips) and the player GCDs that trigger them (T3)
DEMI_AUTO = {"B": (150, {25820, 25821}, "PA7428 真龍波"), "P": (150, {16514, 16515}, "PA16519 赤焰"),
             "S": (160, {36994, 36995}, "PA36993 光芒")}
READY_CLEARED = ("深紅旋風預備", "深紅強襲預備", "山崩預備", "螺旋氣流預備")   # "發動其他召喚技能會導致該效果消失"
RUIN_PLUS = {163: 50, 172: 50, 3579: 50, 16511: 20}            # A25800 乙太蓄能效果
EN_ALIAS = {"further_ruin": "超毀滅預備", "crimson_cyclone_ready": "深紅旋風預備", "crimson_strike_ready": "深紅強襲預備",
            "slipstream_ready": "螺旋氣流預備", "mountain_buster_ready": "山崩預備", "searing_flash_ready": "灼熱之閃預備",
            "solar_heal_ready": "日光普照預備", "searing_light": "灼熱之光", "swiftcast": "即刻詠唱"}


class Summoner(_Common):
    JOBS = ("ACN", "SMN")
    NAME = "arcanist/summoner (carbuncle, arcana, attunement, demi phases, Aetherflow)"
    PET_DAMAGE = True
    HANDLES = {
        # gem/primal summons: arcanum (cost 71), Carbuncle text requirement, pet-delivered damage
        "紅寶石召喚", "黃寶石召喚", "綠寶石召喚", "火神召喚", "土神召喚", "風神召喚", "火神召喚II", "土神召喚II", "風神召喚II",
        # attunement spenders (cost 72/73/74, text requirement 火/土/風屬性乙太)
        "紅寶石之儀", "黃寶石之儀", "綠寶石之儀", "紅寶石災變", "黃寶石災變", "綠寶石災變",
        # demi commands (text requirement 顯現中, pet-delivered)
        "龍神迸發", "鳳凰迸發", "烈日龍神迸發", "死亡輪迴",
        # Aetherflow spenders (cost 30)
        "潰爛爆發", "壞死爆發", "痛苦火光",
        # Astral Flow buttons whose text mentions summons (預備 cleared by other summons, module)
        "深紅旋風", "深紅強襲", "螺旋氣流", "山崩",
    }
    SOURCES = ["see module docstring"]

    def __init__(s, sim):
        s.sim = sim; s.L = L = sim.L
        K = sim.kit
        if 25884 in K:
            K[25884].aoe = True   # A25884 "範圍攻擊魔法"
        s.arc_avail = [e for e, lv in (("R", 6), ("T", 15), ("E", 22)) if L >= lv]   # A25800 brackets, T466/T467
        s.carby_lv = 2            # A25798 level 2

    # ------------------------------------------------------------------ state
    def init(s, st):
        st.aeflow = 0; st.arc = set(); st.att = None; st.att_n = 0; st.att_until = 0.0
        st.demi = None; st.demi_until = 0.0; st.demi_i = 0; st.charge_until = 0.0
        st.swift = 0; st._swift_used = False

    def on_new_mob(s, st):
        if getattr(st, "sched", None):
            del st.sched[:]   # pending pet hits target the dead mob (engine would rewind time)

    def _upd(s, st):
        if getattr(st, "arc", None) is None:
            s.init(st)
        t = st.t
        if st.att and (t >= st.att_until - 1e-9 or st.att_n <= 0):
            st.self.pop(ELEM_NAME[st.att], None)
            st.att = None; st.att_n = 0
        if st.demi and t >= st.demi_until - 1e-9:
            st.demi = None

    def _demi_next(s, st):
        """kind of the next demi summon button (T502 / T619)."""
        L = s.L
        if L < 58:
            return None
        if L < 70:
            return "D"
        if L < 80:
            return "B"
        seq = ("S", "B", "S", "P") if L >= 100 else ("B", "P")   # INF start (S at Lv100: Balance T3)
        return seq[getattr(st, "demi_i", 0) % len(seq)]

    def _carby(s, st):
        return s.L >= s.carby_lv and not (st.demi in ("B", "P", "S")) and not st.att

    # ------------------------------------------------------------------ status/text
    def handles_status(s, nm):
        return (nm in ("乙太超流", "乙太蓄能", "龍神附體", "鳳凰附體", "烈日龍神附體") or "的奧秘" in nm or nm in ELEM_NAME.values()
                or "變為" in nm or nm in EN_ALIAS or nm in ("ruby_arcanum", "topaz_arcanum", "emerald_arcanum", "dreadwyrm", "bahamut", "phoenix", "solar_bahamut"))

    def status_ok(s, st, nm):
        s._upd(st)
        if nm == "乙太超流":
            return st.aeflow > 0
        if nm == "乙太蓄能":
            return st.charge_until > st.t
        if nm == "龍神附體":
            return st.demi in ("D", "B")
        if nm == "鳳凰附體":
            return st.demi == "P"
        if nm == "烈日龍神附體":
            return st.demi == "S"
        for e, n in ARC_NAME.items():
            if nm == n:
                return e in st.arc
        for e, n in ELEM_NAME.items():
            if nm == n:
                return st.att == e
        m = {"ruby_arcanum": "R", "topaz_arcanum": "T", "emerald_arcanum": "E"}.get(nm)
        if m:
            return m in st.arc
        if nm == "dreadwyrm":          # guide alias = status 龍神附體 (A3581, and A7427 grants it too)
            return st.demi in ("D", "B")
        if nm in ("bahamut", "phoenix", "solar_bahamut"):
            return st.demi == {"bahamut": "B", "phoenix": "P", "solar_bahamut": "S"}[nm]
        if nm in EN_ALIAS:
            return s.sim.has(st, EN_ALIAS[nm])
        return False   # compound / "變為" pseudo statuses are never requirements

    def text_ok(s, st, a, text):
        s._upd(st)
        if text == "卡邦庫爾處於同行狀態":
            return s._carby(st)
        if text in DEMI_TEXT:
            return st.demi == DEMI_TEXT[text]
        for e, n in ELEM_NAME.items():
            if text == n:
                return st.att == e and st.att_n > 0
        return False

    def handles_cost(s, a):
        return a.gauge_cost is not None    # cost 30 Aetherflow, 71 arcanum, 72-74 attunement: module

    def gauge(s, st, k):
        if getattr(st, "arc", None) is None:
            return None
        s._upd(st)
        if k in ("AETHERFLOW", "乙太超流"):
            return st.aeflow
        if k == "ATTUNE":
            return st.att_n if st.att else 0
        if k in ("RUBY", "TOPAZ", "EMERALD"):
            return st.att_n if st.att == k[0] else 0
        if k == "ARC":
            return len(st.arc)
        if k == "DEMI":
            return 1 if st.demi else 0
        if k == "CARBY":
            return 1 if s._carby(st) else 0
        if k == "SW":
            return 1 if getattr(st, "swift", 0) and s.sim.has(st, "即刻詠唱") else 0
        return None

    # ------------------------------------------------------------------ rules
    def usable(s, st, a):
        s._upd(st)
        i = a.id; L = s.L
        if i in (7449, 25822, 25798):     # pet-side row / Astral Flow base button / Carbuncle (INF pre-summoned)
            return False
        if i == 163 and L >= 30 or i == 172 and L >= 54 or i == 16511 and L >= 74:   # T217 / T473 / T477
            return False
        if i == 25800 and L >= 58 or i == 3581 and L >= 70:                          # T474 / T178
            return False
        if i in DEMI_ACT:
            if st.demi:
                return False
            return DEMI_ACT[i] == s._demi_next(st)
        if i == 25883:
            return L < 72 and bool(st.att) and st.att_n > 0                          # T476
        if i == 25884:
            return L < 82 and bool(st.att) and st.att_n > 0                          # T478
        if i in SUMMON_ELEM:
            return SUMMON_ELEM[i] in st.arc and s._carby(st)
        if i in ENKINDLE:
            return st.demi == ENKINDLE[i]
        if a.gauge_cost and a.gauge_cost[0].startswith("cost30") or i in (181, 36990, 3578):
            return st.aeflow >= 1
        return True

    def _gem_pot(s, st, aoe):
        tab = GEM_AOE if aoe else GEM_ST
        row = None
        for lv, d, src in tab:
            if s.L >= lv:
                row = d
        return (row or {}).get(st.att, 0)

    def potency(s, st, a, p):
        i = a.id
        if i in SUMMON_ELEM or i in ENKINDLE:
            return 0.0            # delivered by the pet (scheduled in on_cast)
        if i == 25883:
            return s._gem_pot(st, False)
        if i == 25884:
            return s._gem_pot(st, True)
        if i in RUIN_PLUS and st.charge_until > st.t:
            return p + RUIN_PLUS[i]
        return p

    def cast(s, st, a, c):
        if a.id in (25883, 25884) and st.att:
            c, r = GEM_TIME[st.att]
            a.gcd_recast = r      # hook wanted: Module.gcd_recast(st, a, r); the engine reads a.gcd_recast after cast()
        return s._swift_cast(st, a, c)

    def _pet(s, st, a, pot, aoe=None, falloff=None):
        if not pot or getattr(st, "sched", None) is None:
            return
        s.sim.schedule(st, st.t + PET_DELAY, pot, "pet", aoe=a.aoe if aoe is None else aoe,
                       falloff=(a.falloff or 0) if falloff is None else falloff, mult=s.sim.buff_mult(st, a))

    def _clear_ready(s, st, a):
        keep = {g["name"] for g in a.grants}
        for nm in READY_CLEARED:
            if nm not in keep:
                st.self.pop(nm, None)

    def on_cast(s, st, a):
        s._upd(st)
        i = a.id; t = st.t
        s._swift_consume(st)
        s._lucid_swift(st, a)
        if i in (16508, 16510):                       # A16508/A16510 2階乙太超流
            st.aeflow = min(s.AF_CAP, st.aeflow + 2)
        elif i in (181, 36990, 3578):                 # cost type 30 value 1
            st.aeflow = max(0, st.aeflow - 1)
        elif i == 25800:                               # A25800
            st.charge_until = t + 15
            st.self["乙太蓄能"] = [t + 15, 1]
            st.arc = set(s.arc_avail)
        elif i in DEMI_ACT:
            k = DEMI_ACT[i]
            st.demi = k; st.demi_until = t + DEMI_DUR
            st.self[DEMI_STATUS[k]] = [t + DEMI_DUR, 1]
            st.arc = {"R", "T", "E"}                  # "為自身附加紅寶石的奧秘、黃寶石的奧秘、綠寶石的奧秘狀態"
            if s.L >= 80:
                st.demi_i = getattr(st, "demi_i", 0) + 1
            if k != "D":
                s._clear_ready(st, a)
            if k == "P":                               # PA16517 不死鳥之翼 HoT 100 / 21 s, party (INF 7 ticks)
                from sim import DUTY
                s.sim.add_heal(st, 100 * 7 * DUTY["party_targets"])
        elif i in SUMMON_ELEM:
            e = SUMMON_ELEM[i]
            st.arc.discard(e)                          # cost type 71 value 1/2/3 (arcanum consumed, INF pairing)
            st.att = e; st.att_n = ATT_STACKS[e]; st.att_until = t + ATT_DUR
            st.self[ELEM_NAME[e]] = [t + ATT_DUR, st.att_n]
            s._clear_ready(st, a)
            s._pet(st, a, a.potency)
        elif i in (25883, 25884) or i in RITE_ELEM:
            st.att_n -= 1                              # INF: one attunement stack per gem cast
            if st.att_n <= 0:
                st.self.pop(ELEM_NAME.get(st.att, ""), None)
                st.att = None; st.att_n = 0
        elif i in ENKINDLE:
            s._pet(st, a, a.potency)
        if st.demi in DEMI_AUTO and i in DEMI_AUTO[st.demi][1]:
            s._pet(st, a, DEMI_AUTO[st.demi][0], aoe=False, falloff=0)

    # ------------------------------------------------------------------ candidates
    @classmethod
    def candidates(cls, K, L):
        has = lambda i: i in K
        g = []; o = []

        def G(i, c, why):
            if has(i):
                g.append({"action_id": i, "cond": c, "why": why})

        def O(i, c, why):
            if has(i):
                o.append({"action_id": i, "cond": c, "why": why})
        # demi / trance / Aethercharge (GCD, 60 s, cd group 10)
        for i, nm in ((36992, "烈日龍神召喚 (T619 alternation)"), (7427, "龍神召喚 Bahamut 15 s"), (25831, "鳳凰召喚 (T502 after Bahamut)"),
                      (3581, "龍神附體 15 s: 星極脈衝/死星火光")):
            G(i, ["gauge:ATTUNE==0"], [nm + "; needs Carbuncle (gems not attuned)"])
        G(25800, ["gauge:ATTUNE==0", "gauge:ARC==0"], ["乙太蓄能: +50 Ruin family 15 s and the arcana"])
        G(25800, ["gauge:ATTUNE==0"], ["乙太蓄能 on cooldown"])
        # demi-phase GCDs
        G(36994, ["gauge:DEMI>=1"], ["靈極脈衝 620 instant (Solar Bahamut 光芒 160 per cast, T3)"])
        G(16514, ["gauge:DEMI>=1"], ["靈泉之炎 540/580 instant (赤焰 150 per cast, T3)"])
        G(25820, ["gauge:DEMI>=1"], ["星極脈衝 440/500 instant (真龍波 150 per cast from Lv70, T3)"])
        # Ruin family inside the 15 s 乙太蓄能 window first (+50, A25800), gems after it
        for i in (3579, 172, 163):
            G(i, ["status.self:乙太蓄能 present"], ["Ruin family +50 under 乙太蓄能"])
        # Astral Flow GCDs
        G(25885, ["status.self:深紅強襲預備 present"], ["深紅強襲 430/520"])
        G(25835, ["status.self:深紅旋風預備 present"], ["深紅旋風 430/520"])
        G(25837, ["status.self:螺旋氣流預備 present"], ["螺旋氣流 430/520 + area 30/15 s"])
        # attunement spenders
        for i, why in ((25823, "紅寶石之儀 (cast 2.8)"), (25824, "黃寶石之儀 instant, grants 山崩預備 Lv86"), (25825, "綠寶石之儀 recast 1.5")):
            G(i, ["gauge:ATTUNE>=1"], [why])
        G(25883, ["gauge:ATTUNE>=1"], ["寶石耀 -> gem ruin by attunement (AS25808-25819)"])
        # primal summons: Titan / Garuda / Ifrit orders (search reorders)
        for i, why in ((25838, "火神召喚II 800"), (25839, "土神召喚II 800"), (25840, "風神召喚II 800"),
                       (25806, "土神召喚"), (25807, "風神召喚"), (25805, "火神召喚"),
                       (25803, "黃寶石召喚 400"), (25804, "綠寶石召喚 400"), (25802, "紅寶石召喚 400")):
            G(i, ["gauge:ATTUNE==0"], [why + "; arcanum + Carbuncle; attunement 30 s"])
        G(7426, ["status.self:超毀滅預備 present"], ["超毀滅 instant (Energy Drain Lv62+)"])
        for i in (3579, 172, 163):
            G(i, ["mp>=300"], ["Ruin filler"])
        # AoE
        A = ["enemies.near.target(5)>=3"]
        G(36995, ["gauge:DEMI>=1"] + A, ["靈極火光 280 AoE"])
        G(16515, ["gauge:DEMI>=1"] + A, ["煉獄之炎 240 AoE"])
        G(25821, ["gauge:DEMI>=1"] + A, ["星極火光 180 AoE"])
        for i in (25832, 25833, 25834):
            G(i, ["gauge:ATTUNE>=1"] + A, ["Catastrophe AoE"])
        G(25884, ["gauge:ATTUNE>=1"] + A, ["寶石輝 -> gem outburst/disaster AoE (AS25814-25816, AS25827-25829)"])
        G(25826, A, ["三重災禍 120 AoE"])
        G(16511, A, ["迸裂 100 AoE"])
        # oGCD
        O(36998, [], ["烈日龍神迸發 1500 (pet)"]); O(16516, [], ["鳳凰迸發 1300 (pet)"]); O(7429, [], ["龍神迸發 1300 (pet)"])
        O(36996, [], ["烈日火光 800"]); O(3582, [], ["死星火光 500"])
        O(25801, ["gauge:DEMI>=1"], ["灼熱之光 +5% 20 s in the demi window"])
        O(25801, [], ["灼熱之光 on cooldown"])
        O(36991, [], ["灼熱之閃 600"])
        O(25836, [], ["山崩 150/160"])
        O(16510, ["gauge:AETHERFLOW==0", "enemies.near.target(5)>=3"], ["能量抽取 AoE +2 乙太超流"])
        O(16508, ["gauge:AETHERFLOW==0"], ["吸取能量 200 +2 乙太超流"])
        O(3578, ["gauge:AETHERFLOW>=1", "enemies.near.target(5)>=3"], ["痛苦火光 150 AoE"])
        O(36990, ["gauge:AETHERFLOW>=1"], ["壞死爆發 460"])
        O(181, ["gauge:AETHERFLOW>=1"], ["潰爛爆發 340"])
        O(7562, ["mp<7000"], ["醒夢 MP"])
        O(7561, ["gauge:RUBY>=1"], ["即刻詠唱 for a 2.8 s ruby cast"])
        return g, o


# ================================================================================================
# SCH
# ================================================================================================
SCH_AF_SPEND = (167, 189, 188, 3583, 7434)        # cost type 30 value 1 (skills.json)
SCH_RECIT = (185, 186, 37013, 3583, 7434)          # A16542 list (Lv96 text: 意氣軒昂之策)
FAIRY_TEXT = {"小仙女處於同行狀態": ("eos",), "小仙女或熾天使處於同行狀態": ("eos", "seraph"), "熾天使處於同行狀態": ("seraph",)}


class Scholar(_Common):
    JOBS = ("SCH",)
    NAME = "scholar (Aetherflow, fairy/Seraph heals, Dissipation, Chain Stratagem, Recitation)"
    PET_DAMAGE = True
    HANDLES = {"吸取能量"}
    SOURCES = ["see module docstring"]

    def __init__(s, sim):
        s.sim = sim; s.L = L = sim.L
        from sim import DUTY
        PT = DUTY["party_targets"]
        K = sim.kit

        def put(i, heal, shield=0.0):
            if i in K:
                K[i].heal_eff = heal; K[i].shield_eff = shield
        put(16537, 80 * 7 * PT)                                   # A16537 80 / 21 s HoT (7 ticks INF)
        if 188 in K:
            put(188, 100 * 5 * PT if L >= 78 else 0)              # A188 Lv78 100 / 15 s (5 ticks INF); T313
        put(16546, (250 + 250) * PT, 250 * PT)                     # A16546 250 + shield 100% of heal
        put(37014, 100 * 6 * PT)                                   # A37014 100 / 20 s (6 ticks INF)
        adlo = 1.80 if L >= 85 else 1.25                           # A185 bracket text / T493
        put(185, 300 * (1 + adlo), 300 * adlo)
        put(37015, 360 * 2.8, 360 * 1.8)                           # A37015 shield 180%
        put(7437, 0)                                               # Fey Union driven by the module
        s.embrace = 180 if L >= 85 else 150                        # PA802 / T493 (Lv85); INF 150 below
        s.veil = 180 if L >= 85 else 150                           # PA16548 / T493 熾天的幕簾 180 at 85; INF below

    # ------------------------------------------------------------------ state
    def init(s, st):
        st.aeflow = 0; st.fairy = "eos"; st.fairy_back = 0.0; st.seraph_until = 0.0; st.diss_until = 0.0
        st.chain_until = 0.0; st.recit_until = 0.0; st.pact = False; st.fairy_t = 0.0
        st.seraphism_until = 0.0; st.swift = 0; st._swift_used = False; st._fe_last = 0

    def on_new_mob(s, st):
        pass

    def _present(s, st):
        if st.seraph_until > st.t:
            return "seraph"
        if st.diss_until > st.t:
            return None
        return "eos"

    def _upd(s, st):
        if getattr(st, "fairy", None) is None:
            s.init(st)
        if getattr(st, "heal", None) is None or not s.sim.duty:
            st.fairy_t = st.t
            return
        need = s.sim.heal_need
        while st.fairy_t + 3.0 <= st.t + 1e-9:                     # PA802 / PA16548 recast 3.0 s
            st.fairy_t += 3.0
            tk = st.fairy_t
            debt = need * tk - st.heal
            pres = "seraph" if st.seraph_until > tk else (None if st.diss_until > tk else "eos")
            if st.pact and pres == "eos":
                fe = st.gauge.get("異想乙太", 0)
                if fe >= 10:
                    st.gauge["異想乙太"] = fe - 10            # A7437 發動後持續消耗異想乙太10點 (per tick INF)
                    if debt > 0:
                        s.sim.add_heal(st, min(300, debt))   # PA7438 300
                    continue
                st.pact = False
            if debt <= 0 or pres is None:
                continue
            if pres == "eos":
                s.sim.add_heal(st, min(s.embrace, debt))
            else:
                h = min(s.veil, debt)
                s.sim.add_heal(st, h); s.sim.add_shield(st, h)   # shield 100% of the heal
        st._fe_last = st.gauge.get("異想乙太", 0)

    # ------------------------------------------------------------------ status/text
    def handles_status(s, nm):
        return nm in ("乙太超流", "最大階數的乙太超流", "熾天附體", "秘策") or "變為" in nm

    def status_ok(s, st, nm):
        s._upd(st)
        if nm == "乙太超流":
            return st.aeflow > 0
        if nm == "熾天附體":
            return st.seraphism_until > st.t
        if nm == "秘策":
            return st.recit_until > st.t
        return False

    def text_ok(s, st, a, text):
        s._upd(st)
        if text == "":
            return True    # parser artefact in A7437 (empty clause)
        if text in FAIRY_TEXT:
            return s._present(st) in FAIRY_TEXT[text]
        return False

    def handles_cost(s, a):
        return a.gauge_cost is not None    # cost type 30 = Aetherflow (costmap names it 異想乙太: artefact)

    def gauge(s, st, k):
        if getattr(st, "fairy", None) is None:
            return None
        if k in ("AETHERFLOW", "乙太超流"):
            return st.aeflow
        if k == "FAIRY":
            return 1 if s._present(st) else 0
        if k == "SW":
            return 1 if getattr(st, "swift", 0) and s.sim.has(st, "即刻詠唱") else 0
        return None

    # ------------------------------------------------------------------ rules
    def usable(s, st, a):
        s._upd(st)
        i = a.id; L = s.L
        if i in (17870, 17215, 7869):     # Ruin II movement-only (no movement in sim); fairy pre-summoned; pet row
            return False
        if i == 17869 and L >= 54 or i == 3584 and L >= 64 or i == 7435 and L >= 72 or i == 16541 and L >= 82:   # T214/T184/T312/T491
            return False
        if i in SCH_AF_SPEND and st.aeflow < 1 and not (i in SCH_RECIT and st.recit_until > st.t):
            return False
        if i == 3587 and (s._present(st) != "eos" or st.seraphism_until > st.t):
            return False
        if i == 37014 and st.diss_until > st.t:
            return False
        if i == 7437 and st.pact:
            return False
        return True

    def mp_cost(s, st, a):
        if a.id in SCH_RECIT and st.recit_until > st.t:
            return 0
        return a.mp

    def potency(s, st, a, p):
        return p * CHAIN_MULT if st.chain_until > st.t else p

    def dot_mult(s, st, a):
        return CHAIN_MULT if st.chain_until > st.t else 1.0

    def cast(s, st, a, c):
        return s._swift_cast(st, a, c)

    def on_cast(s, st, a):
        s._upd(st)
        i = a.id; t = st.t
        s._swift_consume(st)
        s._lucid_swift(st, a)
        recit = i in SCH_RECIT and st.recit_until > t
        if recit:
            st.recit_until = 0.0
            st.self.pop("秘策", None)
            if a.heal_eff:
                s.sim.add_heal(st, a.heal_eff * 0.35)   # guaranteed crit (INF x1.35)
        if i in SCH_AF_SPEND:
            if not recit:
                st.aeflow = max(0, st.aeflow - 1)
            if s._present(st) is None:                  # 異想乙太 gain needs fairy/Seraph (A7437 text)
                st.gauge["異想乙太"] = getattr(st, "_fe_last", 0)
        if i == 166:
            st.aeflow = s.AF_CAP
            st.mp = min(10000, st.mp + 2000)            # A166 恢復自身最大MP的20%
        elif i == 3587:
            st.aeflow = s.AF_CAP
            st.diss_until = t + 30                      # A3587 持續時間：30秒
            st.pact = False
            st.self["轉化"] = [t + 30, 1]
        elif i == 7436:
            st.chain_until = t + 20                     # S1406 [20]
            st.self["連環計"] = [t + 20, 1]
        elif i == 16542:
            st.recit_until = t + 15                     # A16542 持續時間：15秒
            st.self["秘策"] = [t + 15, 1]
        elif i == 16545:
            st.seraph_until = t + 22                    # A16545 召喚時間：22秒
            st.pact = False
        elif i == 37014:
            st.seraphism_until = t + 20                 # S3884 [20]
            st.self["熾天附體"] = [t + 20, 1]
        elif i == 7437:
            st.pact = True
        if a.heal_eff and st.diss_until > t and i != 3587:
            s.sim.add_heal(st, a.heal_eff * 0.20)       # A3587 治療量提高20%
        st._fe_last = st.gauge.get("異想乙太", 0)

    # ------------------------------------------------------------------ candidates
    @classmethod
    def candidates(cls, K, L):
        has = lambda i: i in K
        g = []; o = []

        def O(i, c, why):
            if has(i):
                o.append({"action_id": i, "cond": c, "why": why})
        O(7436, [], ["連環計 crit +10% 20 s (INF x1.039)"])
        O(37012, ["status.self:埋伏之毒預備 present"], ["埋伏之毒 DoT 140/15 s AoE"])
        O(166, ["gauge:AETHERFLOW==0"], ["乙太超流 3 stacks + 20% MP"])
        O(167, ["gauge:AETHERFLOW>=1", "cooldown.ready:166"], ["吸取能量: dump stacks before 乙太超流 comes back"])
        O(167, ["gauge:AETHERFLOW>=2"], ["吸取能量 keep 1 stack for healing"])
        O(167, ["gauge:AETHERFLOW>=1"], ["吸取能量 100"])
        O(3587, ["gauge:AETHERFLOW==0"], ["轉化: 3 stacks (fairy away 30 s)"])
        O(7562, ["mp<7000"], ["醒夢 MP"])
        O(7562, ["mp<8500"], ["醒夢 MP"])
        return g, o
