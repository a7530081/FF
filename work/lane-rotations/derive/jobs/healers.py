"""Healer modules: CNJ/WHM (lilies), AST (cards, Earthly Star, Horoscope, Macrocosmos), SGE (Eukrasia,
Addersgall/Addersting, Kardia, Soteria).  Every number is read from the TC 7.3 tooltip/trait text (T1) and
cites its Action/Trait id; anything else is labelled INF (engine assumption) or T3.

Engine facts used (sim.py): duty model = Sim.heal_need (potency/s of incoming damage that has to be healed),
duty_gcd/duty_ogcd pick heals by Act.heal_eff; apply() credits Act.heal_eff/shield_eff at cast.  The module
therefore (a) patches Act.heal_eff/shield_eff where the generic parser mis-sizes a heal (cited per action),
(b) adds the gauge/state logic the generic model cannot drive, (c) credits passive heals (shields that absorb
incoming damage, delayed star/Horoscope/Macrocosmos heals, Soteria-boosted Kardia) with st.heal/add_heal.

WHM / CNJ (Action/Trait text)
  T196 神秘百合 (Lv52): +1 治療百合 every 20 s after entering combat, max 3.  Start 0 (INF), clock keeps running at cap (INF).
  16531 安慰之心 / 16534 狂喜之心: cost 治療百合 1 (sheet cost type 57 = 'cost57'); T309 (Lv74): each use +1 血百合, max 3.
  16535 苦難之心 (Lv74): requirement 血百合完全開放 = 3, sheet cost type 56 value 3 ('cost56').
  136 神速詠唱: haste 20% 15 s; Lv92 T623 +3 階閃颯預備 30 s; 37009 閃颯 consumes one stack.
  16536 節制 Lv100 T626 -> 神愛撫預備 30 s; 37011 神愛撫 consumes it.
  7430 無中生有: next MP-costing action costs 0 (12 s, 1 per use).  T32 療傷 15%: next 中療傷 free 15 s.
  3571 法令: +5% max MP.  7562 醒夢: +55 MP per tick for 21 s.
AST
  37017 星極抽卡 / 37018 靈極抽卡 (55 s, shared): astral = 太陽神之衡/放浪神之箭/建築神之塔 (+王冠之領主 Lv70),
  umbral = 戰爭神之槍/世界樹之幹/河流神之瓶 (+王冠之貴婦); +20% max MP per draw.  Cards are played via their own rows
  (cost type 33 values 1..8 are card ids, not counts); 出卡I/II/III/小奧秘卡 are placeholders.
  7439 地星 / 8324 星體爆轟: 地星主宰 10 s then 巨星主宰 10 s; detonation 205 + 540 heal (early) or 310 + 720 (giant,
  auto at 20 s); the placement itself has no damage/heal.  16557/16558 天宮圖: 200 (400 after 陽星 family) heal at expiry/re-use;
  25874/25875 大宇宙: 15 s, heal 200 + 50% of accumulated damage.  3606 光速: -2.5 s cast 15 s.
SGE
  T370 蛇膽 (Lv45): +1 per 20 s, max 3; 24309 根素 +1.  Spenders cost 1 (cost type 68) and restore 7% max MP.
  T373 蛇刺 (Lv66): +1 (max 3) when 均衡診斷 or the self 均衡預後 shield is absorbed away; 箭毒 costs 1 (cost type 69).
  24290 均衡 -> status 均衡 -> 均衡* rows (cost type 70 values 4/8 are identifiers); the E-spell clears it.
  24285 心關: permanent; applied before the pull (INF).  24294 拯救: x1.7 Kardia heal for 4 hits.
INF (shared): damage taken = Sim.heal_need per second on a shield target; shields count as heal when applied;
  heal-received buffs credit pct * heal_need * duration; mitigation windows (st.mitig) credit pct * heal_need * time.
"""
import re
import sim as _sim
from jobmod import JobModule

SWAP = re.compile(r"^(\S+?)變為(\S+?)$")
CDSET = re.compile(r"(\S+?)的冷卻時間縮短到([0-9.]+)秒")


def _nt():
    return _sim.DUTY["party_targets"]


class _Healer(JobModule):
    PET_DAMAGE = True
    HANDLED_STATUS = set()
    NEVER = set()                # placeholder / channelled rows never chosen (engine duty hooks would pick them)
    AMP = {}                     # action id -> (status, pct healing-spell amp, seconds)   (T1 text)
    GAUGE = {}                   # alias -> st.gauge key

    def __init__(s, sim):
        JobModule.__init__(s, sim)
        s.L = sim.L
        s.blocked = set()        # rows superseded by a trait 'A變為B' at this level (the kit keeps them)
        s.recast_over = {}       # '(X)的冷卻時間縮短到N秒' traits
        for t in _sim.skills()[sim.job]["traits"]:
            if t["level"] > s.L:
                continue
            for line in str(t["text"]).split("\n"):
                line = line.strip()
                m = SWAP.match(line)
                if m and m.group(1) in sim.byname and m.group(2) in sim.byname:
                    s.blocked.add(sim.byname[m.group(1)].id)
                m = CDSET.search(line)
                if m and m.group(1) in sim.byname:
                    s.recast_over[sim.byname[m.group(1)].id] = float(m.group(2))
        s._patch()

    # ---------------------------------------------------------------- helpers
    def A(s, i):
        return s.sim.kit.get(i)

    def heal_eff(s, i, v, shield=None):
        a = s.A(i)
        if a is not None:
            a.heal_eff = v
            if shield is not None:
                a.shield_eff = shield

    def need(s):
        return s.sim.heal_need if getattr(s.sim, "duty", False) else 0.0

    def on(s, st, nm):
        v = st.hx.get(nm)
        return v is not None and v[0] > st.t + 1e-9

    def put(s, st, nm, dur, stacks=1):
        st.hx[nm] = [st.t + dur, stacks]

    def live(s, st):
        return getattr(st, "sched", None) is not None     # bare State (derive._readable) has no sched/heal

    def credit(s, st, x):
        if s.live(st):
            st.heal += x

    def shield(s, st, x):
        if s.live(st):
            st.shield += x
            st.heal += x

    def _patch(s):
        pass

    # ---------------------------------------------------------------- engine hooks
    def init(s, st):
        st.hx = {}
        st.hx_t = 0.0
        st.hx_next = {"lily": 20.0, "gall": 20.0}
        s._init(st)

    def _init(s, st):
        pass

    def handles_status(s, nm):
        return nm in s.HANDLED_STATUS

    def status_ok(s, st, nm):
        s._sync(st)
        return s._status(st, nm)

    def _status(s, st, nm):
        return s.sim.has(st, nm)

    def handles_cost(s, a):
        return a.gauge_cost is not None and a.gauge_cost[0] in ("cost33", "cost70")

    def text_ok(s, st, a, text):
        s._sync(st)
        return s._text(st, a, text)

    def _text(s, st, a, text):
        return False

    def gauge(s, st, k):
        s._sync(st)
        k = s.GAUGE.get(k, k)
        if k in st.gauge:
            return st.gauge[k]
        return s._gauge(st, k)

    def _gauge(s, st, k):
        return None

    def usable(s, st, a):
        s._sync(st)
        if a.id in s.blocked or a.id in s.NEVER:
            return False
        return s._usable(st, a)

    def _usable(s, st, a):
        return True

    def recast(s, st, a, r):
        return s.recast_over.get(a.id, r)

    def cast(s, st, a, c):
        return c

    def on_cast(s, st, a):
        s._sync(st)
        i = a.id
        if i == 7562:                       # 醒夢 (Action 7562: +55 MP per tick, 21 s) read by sim.extra_mp
            st.self["醒夢"] = [st.t + 21, 1]
        if i in s.AMP:
            nm, pct, dur = s.AMP[i]
            s.put(st, nm, dur)
        if a.gcd and a.heal_eff and not a.is_damage:
            for k, (nm, pct, dur) in s.AMP.items():
                if s.on(st, nm):
                    s.credit(st, a.heal_eff * pct / 100.0)       # text: 自身發動治療魔法的治療量提高N%
        s._cast(st, a)
        s._dyn(st)

    def _cast(s, st, a):
        pass

    def _dyn(s, st):
        pass

    # ---------------------------------------------------------------- lazy clock
    def _sync(s, st):
        t = st.t
        if t <= st.hx_t + 1e-9:
            return
        t0 = st.hx_t
        st.hx_t = t
        s._tick(st, t0, t)
        if s.live(st):
            need = s.need()
            if need > 0 and st.mitig:
                s._mitig(st, t0, t, need)
        s._dyn(st)

    def _tick(s, st, t0, t):
        pass

    def _mitig(s, st, t0, t, need):
        """INF: a mitigation window of p% removes p% of the incoming stream (Sim.heal_need), credited as heal."""
        cuts = sorted({t0, t} | {x for w in st.mitig for x in (w[0], w[1]) if t0 < x < t})
        for u, v in zip(cuts, cuts[1:]):
            keep = 1.0
            for w in st.mitig:
                if w[0] <= u + 1e-9 and w[1] >= v - 1e-9:
                    keep *= 1 - w[2] / 100.0
            st.heal += need * (1 - keep) * (v - u)

    def potency(s, st, a, p):
        return p


# ======================================================================================== WHM / CNJ
class WhiteMage(_Healer):
    JOBS = ("CNJ", "WHM")
    NAME = "WHM healer module (lilies, Misery, Glare IV state, Thin Air)"
    HANDLES = {"苦難之心"}          # damage row whose text requirement (血百合完全開放) / cost (cost56) this module drives
    HANDLED_STATUS = {"閃颯預備", "神愛撫預備"}
    NEVER = {28509}                  # 禮儀之鈴 re-press row (Action 28509): no early trigger modelled
    AMP = {16536: ("節制", 20, 20)}  # Action 16536: 自身發動治療魔法的治療量提高20% 20 s
    GAUGE = {"治療百合": "cost57", "LILY": "cost57", "血百合": "cost56", "BLOOD": "cost56"}
    SOURCES = ["Trait 196", "Trait 309", "Action 16531/16534/16535", "Action 136", "Trait 623", "Action 7430", "Action 3571", "Action 25862",
               "Action 3569", "Action 37011", "Action 7432"]

    def _patch(s):
        nt = _nt()
        a = s.A(3569)                                    # 庇護所: 恢復力100 over 24 s (3 s ticks = engine HoT rule) x party
        if a is not None:
            s.heal_eff(3569, a.heal * (24 // 3) * nt)
        a = s.A(25862)                                   # 禮儀之鈴: 400 per stack, 5 stacks (INF: all consumed by incoming hits)
        if a is not None:
            s.heal_eff(25862, a.heal * 5 * nt)
        # 神愛撫 (Lv100): shield 400 per target (text) then 神愛環 HoT 200 for 15 s (text)
        if s.A(37011) is not None:
            sh = 400 * nt
            s.heal_eff(37011, sh + 200 * (15 // 3) * nt, sh)
        if s.A(7432) is not None:                        # 神祝禱: shield worth 500 potency
            s.heal_eff(7432, 500, 500)

    def _init(s, st):
        st.gauge["cost57"] = 0
        st.gauge["cost56"] = 0

    def _tick(s, st, t0, t):
        if s.L >= 52:
            while st.hx_next["lily"] <= t + 1e-9:                    # T196: every 20 s after combat start
                st.gauge["cost57"] = min(3, st.gauge.get("cost57", 0) + 1)
                st.hx_next["lily"] += 20.0

    def _status(s, st, nm):
        if nm == "閃颯預備":
            v = st.hx.get(nm)
            return v is not None and v[0] > st.t and v[1] > 0
        if nm == "神愛撫預備":
            return s.on(st, nm)
        return s.sim.has(st, nm)

    def _text(s, st, a, text):
        if "血百合完全開放" in text:
            return st.gauge.get("cost56", 0) >= 3
        if "治療百合" in text:
            return st.gauge.get("cost57", 0) >= 1
        return False

    def _usable(s, st, a):
        return True

    def mp_cost(s, st, a):
        s._sync(st)
        if a.id == 135 and s.sim.has(st, "令下次發動的中療傷不消耗MP"):      # T25 / Action 120 text
            return 0
        if a.mp > 0 and s.on(st, "無中生有"):                                   # Action 7430
            return 0
        return a.mp

    def _cast(s, st, a):
        i = a.id
        if i == 135 and s.sim.has(st, "令下次發動的中療傷不消耗MP"):
            st.self.pop("令下次發動的中療傷不消耗MP", None)
        elif a.mp > 0 and i != 7430 and s.on(st, "無中生有"):
            st.hx.pop("無中生有", None)
        if i == 7430:
            s.put(st, "無中生有", 12)
        elif i in (16531, 16534) and s.L >= 74:
            st.gauge["cost56"] = min(3, st.gauge.get("cost56", 0) + 1)       # T309
        elif i == 136:
            s.sim.hastes["神速詠唱"] = 20                                      # Action 136 text: 20% 15 s
            st.self["神速詠唱"] = [st.t + 15, 1]
            if s.L >= 92:
                s.put(st, "閃颯預備", 30, 3)                                   # T623
        elif i == 37009:
            v = st.hx.get("閃颯預備")
            if v:
                v[1] -= 1
                if v[1] <= 0:
                    st.hx.pop("閃颯預備", None)
        elif i == 16536 and s.L >= 100:
            s.put(st, "神愛撫預備", 30)                                         # T626
        elif i == 37011:
            st.hx.pop("神愛撫預備", None)
        elif i == 3571:
            st.mp = min(10000, st.mp + 500)                                    # Action 3571: 最大MP的5%

    @classmethod
    def candidates(cls, K, L):
        g, o = [], []
        G = lambda i, c, w: g.append({"action_id": i, "cond": c, "why": w}) if i in K else None
        O = lambda i, c, w: o.append({"action_id": i, "cond": c, "why": w}) if i in K else None
        G(16535, ["gauge:血百合>=3"], ["Action 16535: 威力1240/1360, 發動條件 血百合完全開放 (3 階, 消耗3)"])
        G(37009, ["status.self:閃颯預備 present"], ["Action 37009: 閃颯 640 AoE, 需閃颯預備 (神速詠唱 Lv92 給3階)"])
        for r in (16534, 16531):
            G(r, ["gauge:治療百合>=3"], ["lilies cap at 3 (Trait 196): spend before the 20 s clock wastes one"])
            G(r, ["gauge:治療百合>=1", "gauge:血百合<3"], ["each use gives +1 血百合 (Trait 309); 3 open 苦難之心"])
        O(136, [], ["Action 136: 魔法詠唱及複唱縮短20% 15 s (+3 階閃颯預備 at Lv92)"])
        O(3571, [], ["Action 3571: 威力400 + 恢復 + 最大MP5%"])
        for th in (7000, 5000):
            O(7562, ["mp<=%d" % th], ["Action 7562: +55 MP per tick for 21 s"])
        O(7430, ["mp<=6000"], ["Action 7430: next spell costs no MP (12 s)"])
        return g, o


# ======================================================================================== AST
CARD_ASTRAL = (37023, 37024, 37025, 7444)       # 太陽神之衡 放浪神之箭 建築神之塔 王冠之領主  (Action 37017 text)
CARD_UMBRAL = (37026, 37027, 37028, 7445)       # 戰爭神之槍 世界樹之幹 河流神之瓶 王冠之貴婦  (Action 37018 text)
CARDS = set(CARD_ASTRAL) | set(CARD_UMBRAL)
CARD_SELF_PCT = 3        # INF: card played on the AST itself; 3% = 'other classes' branch of the Balance/Spear text
HELIOS = (3600, 3601, 37030)


class Astrologian(_Healer):
    JOBS = ("AST",)
    NAME = "AST healer module (cards, Earthly Star, Horoscope, Macrocosmos, Lightspeed)"
    HANDLES = {"王冠之領主"}
    NEVER = {37019, 37020, 37021, 37022,        # 出卡I/II/III/小奧秘卡 placeholders (the card rows are used instead)
             3613}                              # 命運之輪: channelled, any action cancels it (Action 3613 text) -> not rotation-compatible
    AMP = {16559: ("中間學派", 20, 20)}         # Action 16559: 治療魔法的治療量提高20% 20 s
    GAUGE = {}
    SOURCES = ["Action 37017/37018", "Action 37023-37028/7444/7445", "Action 7439/8324", "Action 16557/16558", "Action 25874/25875",
               "Action 3606", "Action 16559", "Action 16556", "Action 3612", "Trait 68-level 光速 60 s"]

    def _patch(s):
        nt = _nt()
        s.heal_eff(7439, 0)                                    # placement has neither damage nor heal (Action 7439 text)
        a = s.A(16556)                                         # 天星交錯: heal 200 + shield 200% of the heal
        if a is not None:
            s.heal_eff(16556, a.heal + 2.0 * a.heal, 2.0 * a.heal)
        if s.A(37025) is not None:                             # 建築神之塔: shield worth 恢復力400
            s.heal_eff(37025, 400, 400)
        a = s.A(3613)                                          # (never used; value kept for reference) 100 x 5 ticks x party
        if a is not None:
            s.heal_eff(3613, 100 * 5 * nt)
        for i in (16558, 8324, 25875):
            s.heal_eff(i, 0)

    def _init(s, st):
        st.cards = set()
        st.draw = 0                    # 0: 星極抽卡 next, 1: 靈極抽卡 next (Action 37017/37018 swap)
        st.es = None                   # Earthly Star placement time

    def _gauge(s, st, k):
        if k == "CARDS":
            return len(st.cards)
        if k == "ES":
            if st.es is None:
                return 0
            return 1 if st.t < st.es + 10 else 2
        return None

    def _usable(s, st, a):
        i = a.id
        if i == 37017:
            return st.draw == 0
        if i == 37018:
            return st.draw == 1
        if i in CARDS:
            return i in st.cards
        if i == 7439:
            return st.es is None
        if i == 8324:
            return st.es is not None
        if i == 16557:
            return not s.on(st, "天宮圖")
        if i == 16558:
            return s.on(st, "天宮圖")
        if i == 25875:
            return s.on(st, "大宇宙")
        return True

    def cast(s, st, a, c):
        if c > 0 and s.on(st, "光速"):
            return max(0.0, c - 2.5)                              # Action 3606: 魔法的詠唱時間縮短2.5秒
        return c

    def potency(s, st, a, p):
        if a.id == 7439:
            return 0.0
        if a.id == 8324:                                          # Action 8324: 205 in 地星主宰, 310 in 巨星主宰
            return 205.0 if st.es is not None and st.t < st.es + 10 else 310.0
        return p

    def _tick(s, st, t0, t):
        nt = _nt()
        if st.es is not None and t >= st.es + 20 - 1e-9 and s.live(st):         # 巨星主宰 ends: auto detonation (text)
            at = max(st.es + 20.0, st.t)
            s.sim.schedule(st, at, 310, kind="pet", aoe=True)
            st.heal += 720 * nt
            st.es = None
        v = st.hx.get("天宮圖")
        if v and v[0] <= t + 1e-9:                                              # 天宮圖/陽星天宮圖 expiry heal 200/400
            if s.live(st):
                st.heal += v[2] * nt
            st.hx.pop("天宮圖", None)
        v = st.hx.get("大宇宙")
        if v and v[0] <= t + 1e-9:
            if s.live(st):
                st.heal += 200 * nt + 0.5 * s.need() * (v[0] - v[3])             # 恢復力200 + 50% accumulated (INF: damage = heal_need/s)
            st.hx.pop("大宇宙", None)

    def _dyn(s, st):
        nt = _nt()
        a = s.A(8324)
        if a is not None:
            a.heal_eff = 0 if st.es is None else (540 * nt if st.t < st.es + 10 else 720 * nt)     # Action 8324
        a = s.A(16558)
        if a is not None:
            v = st.hx.get("天宮圖")
            a.heal_eff = v[2] * nt if v and v[0] > st.t else 0
        a = s.A(25875)
        if a is not None:
            v = st.hx.get("大宇宙")
            a.heal_eff = (200 * nt + 0.5 * s.need() * (st.t - v[3])) if v and v[0] > st.t else 0

    def _cast(s, st, a):
        i = a.id
        nt = _nt()
        if i in (37017, 37018):
            cards = CARD_ASTRAL if i == 37017 else CARD_UMBRAL
            st.cards = {c for c in cards if c in s.sim.kit}
            st.draw = 1 - st.draw
            st.mp = min(10000, st.mp + 2000)                                  # Action 37017/37018: 最大MP的20%
        elif i in CARDS:
            st.cards.discard(i)
            if i in (37023, 37026):                                            # Balance / Spear: +3%/6% damage 15 s (INF self)
                nm = a.name
                s.sim.buffpct[nm] = CARD_SELF_PCT
                st.self[nm] = [st.t + 15, 1]
            elif i == 37024:                                                   # Arrow: heal received +10% 15 s (INF credit)
                s.credit(st, 0.10 * s.need() * 15)
        elif i == 7439:
            st.es = st.t
        elif i == 8324:
            st.es = None
        elif i == 3606:
            s.put(st, "光速", 15)
        elif i == 3612:
            s.put(st, "星位合圖", 20)
        elif i == 16557:
            st.hx["天宮圖"] = [st.t + 10, 1, 200, st.t]
        elif i == 16558:
            st.hx.pop("天宮圖", None)
        elif i == 25874:
            st.hx["大宇宙"] = [st.t + 15, 1, 0, st.t]
        elif i == 25875:
            st.hx.pop("大宇宙", None)
        if i in HELIOS:
            v = st.hx.get("天宮圖")
            if v and v[0] > st.t:                                              # 天宮圖 -> 陽星天宮圖: 400, 30 s
                st.hx["天宮圖"] = [st.t + 30, 1, 400, v[3]]
        if s.on(st, "中間學派"):                                                 # Action 16559 shields (125% / 250% of the heal)
            if i == 3595:
                s.shield(st, 2.5 * a.heal)
            elif i in (3601, 37030):
                s.shield(st, 1.25 * a.heal * nt)
        if s.on(st, "星位合圖") and i in (3594, 3610, 3595) and a.heal_eff:     # Action 3612: partner gets 40% of single-target heals
            s.credit(st, 0.4 * a.heal_eff)

    @classmethod
    def candidates(cls, K, L):
        g, o = [], []
        G = lambda i, c, w: g.append({"action_id": i, "cond": c, "why": w}) if i in K else None
        O = lambda i, c, w: o.append({"action_id": i, "cond": c, "why": w}) if i in K else None
        G(25874, [], ["Action 25874: 威力270 + 大宇宙 (180 s own cooldown)"])
        O(37017, [], ["Action 37017: draw astral cards, +20% MP, shared 55 s"])
        O(37018, [], ["Action 37018: draw umbral cards, +20% MP, shared 55 s"])
        for c in (37023, 37026, 7444, 7445, 37028, 37025, 37027, 37024):
            O(c, [], ["Action %d: play the drawn card" % c])
        O(16552, [], ["Action 16552: +6% damage 20 s (+神諭預備 at Lv92)"])
        O(37029, ["status.self:神諭預備 present"], ["Action 37029: 神諭 860 AoE"])
        O(7439, [], ["Action 7439: place 地星"])
        O(8324, ["gauge:ES>=2"], ["Action 8324: detonate as 巨星 (310 + 720 heal)"])
        O(16557, [], ["Action 16557: 天宮圖"])
        O(3606, [], ["Action 3606: 光速 (-2.5 s cast) - only changes weave room"])
        for th in (7000, 5000):
            O(7562, ["mp<=%d" % th], ["Action 7562: +55 MP per tick for 21 s"])
        return g, o


# ======================================================================================== SGE
E_FORMS = {24291, 24292, 37034, 24293, 24308, 24314, 37032}
E_DOSIS = {24293, 24308, 24314}
KARDIA_VAL = re.compile(r"令帶有關心狀態的目標恢復HP\s*恢復力：(\d+)")


class Sage(_Healer):
    JOBS = ("SGE",)
    NAME = "SGE healer module (Eukrasia, Addersgall/Addersting, Kardia, Soteria)"
    HANDLES = {"均衡注藥", "均衡注藥II", "均衡注藥III", "均衡失衡", "箭毒", "箭毒II"}
    HANDLED_STATUS = {"均衡", "蛇刺"}
    NEVER = {24285}                                      # 心關: permanent, applied before the pull (INF); its own heal_eff would be credited per press
    GAUGE = {"Addersgall": "cost68", "蛇膽": "cost68", "AG": "cost68", "Addersting": "cost69", "蛇刺": "cost69", "AS": "cost69"}
    AMP = {37035: ("智慧之愛", 20, 20)}                  # Action 37035: 治療魔法的治療量提高20% 20 s
    SOURCES = ["Trait 370", "Trait 373", "Action 24290-24293/24308/24314/37032/37034", "Action 24285/24294", "Action 24296-24303",
               "Action 24305/24311", "Action 24310", "Action 24300", "Action 24301", "Action 37035", "Action 24318"]

    def _patch(s):
        nt = _nt()
        s.kardia = {}                                   # Kardia heal per action, from '令帶有關心狀態的目標恢復HP / 恢復力：N'
        for a in s.sim.kit.values():
            m = KARDIA_VAL.search(a.text)
            if m and a.gcd:
                s.kardia[a.id] = int(m.group(1))
        s.heal_eff(24285, 0)
        for i in (24291,):                                                # 均衡診斷: heal 300 + shield pct% of the heal (+ Kardia 0 when off)
            a = s.A(i)
            if a is not None:
                sh = a.heal * s._pct(a)
                s.heal_eff(i, a.heal + sh, sh)
        for i in (24292, 37034):                                          # 均衡預後: (heal + shield pct% of heal) x party
            a = s.A(i)
            if a is not None:
                sh = a.heal * s._pct(a) * nt
                s.heal_eff(i, a.heal * nt + sh, sh)
        a = s.A(24318)                                                    # 魂靈風息: party heal 600 + Kardia 170
        if a is not None:
            s.heal_eff(24318, a.heal * nt + s.kardia.get(24318, 0))
        for i, hp in ((24288, 100), (24302, 130)):                        # 自生/自生II: 恢復力N, 15 s regen (5 ticks) x party
            if s.A(i) is not None:
                s.heal_eff(i, hp * 5 * nt)
        a = s.A(24298)                                                    # 堅角清汁 (Lv78+): HoT 100 for 15 s to the party
        if a is not None:
            s.heal_eff(24298, (100 * 5 * nt) if s.L >= 78 else 0)
        a = s.A(24310)                                                    # 整體論: heal 300 + shield 100% of the heal, party; -10% 20 s
        if a is not None:
            s.heal_eff(24310, 2 * 300 * nt, 300 * nt)
            a.mitig = (10, 20)
        a = s.A(24303)
        if a is not None:
            a.mitig = (10, 15)                                            # 白牛清汁: 目標所受傷害減輕10% 15 s
        s.heal_eff(37035, 0)                                              # 幸福 heals are credited per spell (_cast)
        s.heal_eff(24301, 0)

    @staticmethod
    def _pct(a):
        m = re.search(r"相當於治療量(\d+)%", a.text)
        return int(m.group(1)) / 100.0 if m else 0.0

    def _init(s, st):
        st.gauge["cost68"] = 0
        st.gauge["cost69"] = 0
        st.eu = False
        st.sh = None               # [kind, expiry, break_time or None]: the self 均衡 shield
        nd = s.need()
        a = s.A(24305)             # 輸血: 300 shield, re-applied per 血印 (5) when absorbed; 150 x remaining at the end (Action 24305)
        if a is not None:
            n = 5 if nd <= 0 else min(5, int(15 * nd / 300.0))
            if nd <= 0:
                n = 0
            tot = 300 * (1 + n) + 150 * (5 - n)
            s.heal_eff(24305, tot, 300 * (1 + n))
        a = s.A(24311)             # 泛輸血: 200 shield per member + 100 x remaining
        if a is not None:
            n = 0 if nd <= 0 else min(5, int(15 * nd / 200.0))
            nt = _nt()
            tot = nt * (200 * (1 + n) + 100 * (5 - n))
            s.heal_eff(24311, tot, nt * 200 * (1 + n))

    def _tick(s, st, t0, t):
        if s.L >= 45:
            while st.hx_next["gall"] <= t + 1e-9:                           # T370: +1 蛇膽 per 20 s, max 3
                st.gauge["cost68"] = min(3, st.gauge.get("cost68", 0) + 1)
                st.hx_next["gall"] += 20.0
        sh = st.sh
        if sh:
            if sh[2] is not None and sh[2] <= t + 1e-9 and s.L >= 66:      # T373: shield absorbed away -> +1 蛇刺
                st.gauge["cost69"] = min(3, st.gauge.get("cost69", 0) + 1)
                st.sh = None
            elif sh[1] <= t + 1e-9:
                st.sh = None

    def _dyn(s, st):
        a = s.A(24301)
        if a is not None:
            sh = st.sh
            nt = _nt()
            a.heal_eff = 0 if not sh else (450 if sh[0] == "diag" else 350 * nt)      # Action 24301 text

    def _gauge(s, st, k):
        if k == "SHIELD":                                   # a self 均衡診斷/均衡預後 shield is up (not yet absorbed away)
            return 1 if st.sh is not None and st.sh[1] > st.t else 0
        return None

    def _status(s, st, nm):
        if nm == "均衡":
            return st.eu
        if nm == "蛇刺":
            return st.gauge.get("cost69", 0) >= 1
        return s.sim.has(st, nm)

    def _text(s, st, a, text):
        if "蛇膽" in text:
            return st.gauge.get("cost68", 0) >= 1
        return False

    def _usable(s, st, a):
        i = a.id
        if i == 24290:
            return not st.eu
        if i == 24301:
            return st.sh is not None
        return True

    def _cast(s, st, a):
        i = a.id
        nt = _nt()
        if i == 24290:
            st.eu = True
        if i in E_FORMS:
            st.eu = False
            if i in E_DOSIS:
                for d in st.tgt:
                    d.pop("均衡失衡", None)                                   # 無法與均衡失衡效果共存 (Action 24314)
            elif i == 37032:
                for d in st.tgt:
                    d.pop("無屬性持續傷害", None)                              # 無法與均衡注藥III效果共存 (Action 37032)
            if i in (24291, 24292, 37034):
                nd = s.need()
                sh = a.shield_eff / (nt if i != 24291 else 1)                 # per target
                brk = None
                if nd > 0 and sh > 0:
                    t_b = sh / nd                                              # INF: the shielded target takes heal_need/s
                    if t_b < 30:
                        brk = st.t + t_b
                st.sh = ["diag" if i == 24291 else "prog", st.t + 30, brk]
        if i in s.kardia and s.on(st, "拯救"):                                   # Action 24294: Kardia heal x1.7 for 4 hits
            s.credit(st, 0.7 * s.kardia[i])
            v = st.hx["拯救"]
            v[1] -= 1
            if v[1] <= 0:
                st.hx.pop("拯救", None)
        if a.gcd and a.heal_eff and not a.is_damage and s.on(st, "活化"):         # Action 24300: next heal x1.5
            s.credit(st, 0.5 * a.heal_eff)
            st.hx.pop("活化", None)
        if a.gcd and s.on(st, "智慧之愛") and (a.cast > 0 or a.is_damage or a.heal_eff):   # Action 37035: 幸福 heal 150 per spell hit
            s.credit(st, 150 * nt)
        if i == 24294:
            s.put(st, "拯救", 15, 4)
        elif i == 24300:
            s.put(st, "活化", 30)
        elif i == 24309:
            st.gauge["cost68"] = min(3, st.gauge.get("cost68", 0) + 1)         # Action 24309: +1 蛇膽
        elif i == 24301:
            st.sh = None
        if a.gauge_cost and a.gauge_cost[0] == "cost68":
            st.mp = min(10000, st.mp + 700)                                    # 7% of max MP (Action 24296/24298/24299/24303)

    @classmethod
    def candidates(cls, K, L):
        g, o = [], []
        G = lambda i, c, w: g.append({"action_id": i, "cond": c, "why": w}) if i in K else None
        O = lambda i, c, w: o.append({"action_id": i, "cond": c, "why": w}) if i in K else None
        phl = next((i for i in (24313, 24307, 24289) if i in K), None)
        edot = next((i for i in (24314, 24308, 24293) if i in K), None)
        dn = K[edot].dot[0] if edot else None
        G(phl, ["charges:%d>=2" % (phl or 0)], ["Action %s: 2 charges, 40 s each; avoid capping" % phl])
        G(phl, ["charges:%d>=1" % (phl or 0)], ["Action %s: spend a charge" % phl])
        if edot:
            for th in (0, 3, 6):
                G(edot, ["status.self:均衡 present", "status.target:%s remaining<=%d" % (dn, th)], ["Action %d: 均衡 turns 注藥 into a 30 s DoT" % edot])
                G(24290, ["status.self:均衡 absent", "status.target:%s remaining<=%d" % (dn, th)], ["Action 24290: 均衡 for the DoT refresh"])
        prog = 37034 if 37034 in K else 24292
        if L >= 66:
            G(prog, ["status.self:均衡 present", "gauge:蛇刺<3", "gauge:SHIELD<1"], ["均衡預後: its shield absorbed away gives 蛇刺 (Trait 373)"])
            G(24290, ["status.self:均衡 absent", "gauge:蛇刺<3", "gauge:SHIELD<1"], ["Action 24290 for 均衡預後 (蛇刺)"])
        for t in (24316, 24304):
            G(t, ["gauge:蛇刺>=3"], ["蛇刺 caps at 3 (Trait 373)"])
            G(t, ["gauge:蛇刺>=1"], ["Action %d: 箭毒 costs 1 蛇刺, no MP" % t])
        G(24318, ["cooldown.ready:24318"], ["Action 24318: 魂靈風息 330/380 + 600 party heal"])
        O(24309, ["gauge:蛇膽<=1"], ["Action 24309: +1 蛇膽"])
        O(37033, [], ["Action 37033: 心神風息 600"])
        O(24294, [], ["Action 24294: 拯救 x1.7 Kardia heals"])
        for th in (7000, 5000):
            O(7562, ["mp<=%d" % th], ["Action 7562: +55 MP per tick for 21 s"])
        return g, o
