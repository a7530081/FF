"""ARC/BRD, MCH, DNC and RPR job modules (TC 7.3 tooltip / trait text; T1 = text of Action/Trait rows).

Every number cites its Action/Trait id or is labelled INF (inference) / T3 (outside reference).
Engine facts relied on: sim.py apply() order (damage -> grants -> gauge -> on_cast), module hooks as in
jobmod.py.  Statuses a module "handles" are never auto-granted by the engine; the module writes them to
st.self itself (so status.self:NAME conditions and 'remaining' atoms keep working).

Common INF (all four modules)
  * rate buffs (crit / direct-hit rate +r) are converted to expected damage as 1 + r*(F-1) with
    F = sim.CRIT_GUARANTEED / sim.DH_GUARANTEED (the engine's own guaranteed-crit / DH factors).
  * actions flagged guaranteed crit AND direct hit get both factors (the engine applies only the crit factor
    for the combined flag: engine artefact, corrected here for MCH/DNC; Reassemble 整備 likewise).
  * party members other than the player are not simulated (the sim has one actor): party-sourced gauge gains
    (Esprit from party hits, Immortal Sacrifice from other members) are 0.

BRD (Action ids): songs 3559 放浪神的小步舞曲 (WM) / 114 賢者的敘事謠 (MB) / 116 軍神的讚美歌 (AP), 45 s (text),
  Repertoire 詩心 80 % per DoT tick while a song runs (text "發動機率80%... 持續發動"; per tick of either DoT, T3 rule
  that it is DoT ticks), WM 詩心 max 3 / AP max 4 (text 最大階數), 完美音調 7404 100/220/360 by stacks, MB:
  Bloodletter-family recast -7.5 s per proc (text), AP: haste 4 % per stack (text), trait 286 Army's Muse /
  Army's Pact, 靈魂吟唱 +5 per 詩心 (trait 287, Lv80), 絕峰箭 16496 spends all, potency linear 100..500 (Lv94:
  120..600) between 20 and 100 points (INF interpolation of the text range), 爆破箭預備 when >= 80 spent (trait 446),
  codas (trait 448, Lv90) -> 光明神的最終樂章 25785 (+2/4/6 %, consumes codas) -> 光明神的返場餘音 36977 600/700/1000,
  鷹眼 procs from each action's own text chance, 直線射擊/輝煌箭 consume 鷹眼 or 紛亂箭 (紛亂箭 first, T3 INF),
  紛亂箭 triples 直線射擊/輝煌箭 (text), 伶牙俐齒 3560 resets both DoTs to full (text).
MCH: 槍管熱度 (cost 61) / 電能 (cost 62) gained per text; 超荷 17209 -> 過熱 5 stacks 10 s, +20 potency to single target
  weaponskills (text), Heat Blast 1.5 s GCD (T3, 40 % haste), 高熱衝擊波 7410 / 烈焰彈 36978 reduce the two
  oGCD charge groups by 15 s (text); 槍管加熱 7414 -> 超荷預備 (modelled as +50 Heat so 超荷 is free, INF); 野火 2878
  counts weaponskill hits (<= 6) at 100/240 each and pays at expiry (text); 整備 2876; pets (Rook/Queen) damage by
  sim.schedule scaled by the battery spent: text ranges 35-70 volley, 160-320 / 340-680 / 390-780 finishers
  (linear in battery 50..100, INF); Queen auto hits Arm Punch 120-240 (T3, consolegameswiki), interval 2.5 s (INF).
DNC: 伶俐 (cost 54) and 幻扇 (cost 53); steps are 1.5 s GCDs (text rec 1.5), standard 2 steps / technical 4 steps
  (finish text), finish potency by successes (text), 對稱/非對稱投擲 procs 50 % (text), 百花爭艷 grants the flourish
  statuses (text), esprit +5/+10 per GCD while 伶俐 status is up (trait 255/454), Dance Partner assumed present (INF).
RPR: 靈魂/魂衣 gauges via text, 妖異之鐮/處刑人 stacks, 夜遊魂衣 (5 Lemure stacks T3, 30 s text), 虛無魂 +1 per reaping
  (trait 386), 團契 ends enshroud, 死亡烙印 +10 % target debuff (text), 神秘環 -> 死亡祭品 +1 for the player only (INF),
  大豐收 potency 680+40*stacks (INF line through the text range 720..1000 at 1..8 stacks).
"""
import re
import sim as _sim
from jobmod import JobModule

CG = _sim.CRIT_GUARANTEED
DG = _sim.DH_GUARANTEED


class NS:
    pass


def _rate(rate_frac, factor):
    return 1.0 + rate_frac * (factor - 1.0)


class _Base(JobModule):
    def __init__(s, sim):
        s.sim = sim; s.L = sim.L

    # ---- helpers -----------------------------------------------------------------
    def hs(s):
        """the engine's status-haste table (created by Sim.run; created here for the condition probes in derive.py)"""
        h = getattr(s.sim, "hastes", None)
        if h is None:
            h = s.sim.hastes = {}
        return h

    def proc(s, st, key, chance):
        """chance percent: seeded rng when the sim has one, else the engine's credit accrual."""
        if s.sim.rng is not None:
            return s.sim.rng.random() < chance / 100.0
        c = st.credit.get(key, 0) + chance / 100.0
        if c >= 1 - 1e-9:
            st.credit[key] = c - 1
            return True
        st.credit[key] = c
        return False

    def put(s, st, nm, dur, stk=1):
        st.self[nm] = [st.t + dur, stk]

    def drop(s, st, nm):
        st.self.pop(nm, None)

    def on(s, st, nm):
        return s.sim.has(st, nm)

    def act(s, i):
        return s.sim.kit.get(i)

    def reduce_cd(s, st, key, secs):
        lst = st.cd.get(key)
        if lst:
            st.cd[key] = [x - secs for x in lst]

    def cdkey(s, i):
        a = s.sim.kit.get(i)
        return s.sim.cd_key(a) if a else None


# ====================================================================================== ARC / BRD
class BRD(_Base):
    JOBS = ("ARC", "BRD")
    NAME = "ARC/BRD songs, Repertoire, Soul Voice, Coda (TC 7.3 text)"
    HANDLES = {"直線射擊", "輝煌箭", "影噬箭", "廣域群射", "完美音調", "絕峰箭", "爆破箭", "光明神的返場餘音",
               "光明神的最終樂章", "伶牙俐齒", "強力射擊", "爆裂射擊", "連珠箭", "百首龍牙箭", "毒咬箭", "烈毒咬箭",
               "風蝕箭", "狂風蝕箭", "共鳴箭", "紛亂箭", "賢者的敘事謠", "軍神的讚美歌", "放浪神的小步舞曲"}
    SONGS = {114: "賢者的敘事謠", 116: "軍神的讚美歌", 3559: "放浪神的小步舞曲"}
    CODA = {114: "賢者的尾聲", 116: "軍神的尾聲", 3559: "放浪神的尾聲"}
    DOT_IDS = (100, 7406, 113, 7407)
    OWN = {"鷹眼", "鷹眼或紛亂箭", "詩心", "賢者的敘事謠", "軍神的讚美歌", "放浪神的小步舞曲", "賢者的尾聲", "軍神的尾聲",
           "放浪神的尾聲", "爆破箭預備", "軍神的加護", "軍神的契約", "重置自身對目標施加的毒咬箭和風蝕箭的持續時間",
           "重置自身對目標施加的烈毒咬箭和狂風蝕箭的持續時間", "中毒"}
    CODA_DUR = 45.0     # INF: coda lifetime = song duration (text lists the coda under the 45 s song)
    EXPECT = []

    def __init__(s, sim):
        s.sim = sim; s.L = sim.L
        s.rep_chance = 80
        for i in (114, 116, 3559):
            a = sim.kit.get(i)
            if a:
                for g in a.grants:
                    if g["name"] == "詩心" and g["chance"]:
                        s.rep_chance = g["chance"]

    # ---- state -----------------------------------------------------------------
    def init(s, st):
        b = st.bd = NS()
        b.song = None; b.t0 = 0.0; b.end = 0.0; b.rep = 0; b.dots = {}; b.pact_lvl = 0
        b.rf_n = 0; b.last_sv = 0
        st.gauge["詩心"] = 0
        s.hs()["軍神的詩心加速"] = 0
        s.hs()["軍神的加護"] = 0
        s.hs()["軍神的讚美歌"] = 0

    def handles_status(s, nm):
        return nm in s.OWN

    def status_ok(s, st, nm):
        b = st.bd; self = s.sim
        if nm == "鷹眼或紛亂箭":
            return self.has(st, "鷹眼") or self.has(st, "紛亂箭")
        return self.has(st, nm)

    def text_ok(s, st, a, text):
        if "尾聲標識" in text:
            return s._codas(st) >= 1
        return False

    def handles_cost(s, a):
        return a.id in (7404, 16496)

    def gauge(s, st, k):
        if k == "REP":
            return st.bd.rep
        if k == "SV":
            return st.gauge.get("靈魂吟唱", 0)
        if k == "CODAS":
            s._sync(st); return s._codas(st)
        return None

    def _codas(s, st):
        return sum(1 for c in s.CODA.values() if s.sim.has(st, c))

    # ---- song / repertoire machinery ---------------------------------------------
    def _song_on(s, st, sid):
        b = st.bd
        return b.song == sid and st.t <= b.end + 1e-9

    def _upd(s, st):
        b = st.bd
        if b.song == 116 and st.t <= b.end:
            s.hs()["軍神的詩心加速"] = 4 * b.rep      # text: 4 % per stack
            st.self["軍神的詩心加速"] = [b.end, 1]
        else:
            st.self.pop("軍神的詩心加速", None)
        st.gauge["詩心"] = b.rep

    def _tick(s, st, tt):
        b = st.bd
        if not b.song:
            return
        if not s.proc(st, "詩心", s.rep_chance):
            return
        if b.song == 114:
            k = s.cdkey(110) or s.cdkey(117) or s.cdkey(36975)
            if k:
                s.reduce_cd(st, k, 7.5)                    # text: 失血箭 recast -7.5 s
        elif b.song == 3559:
            b.rep = min(3, b.rep + 1)
        else:
            b.rep = min(4, b.rep + 1)
        if s.L >= 80:                                      # trait 287
            st.gauge["靈魂吟唱"] = min(100, st.gauge.get("靈魂吟唱", 0) + 5)
        s._upd(st)

    def _end_song(s, st, natural):
        b = st.bd
        if b.song == 116 and natural and s.L >= 78 and b.rep > 0:      # trait 286 (pact)
            lvl = {1: 1, 2: 2, 3: 4, 4: 12}[b.rep]
            st.self["軍神的契約"] = [b.end + 30, lvl]
        b.song = None; b.rep = 0
        s._upd(st)

    def _sync(s, st):
        b = st.bd; t = st.t
        for nm, d in b.dots.items():
            while d[0] <= t + 1e-9 and d[0] <= d[1] + 1e-9:
                tt = d[0]; d[0] += 3.0
                if b.song and b.t0 - 1e-9 <= tt <= b.end + 1e-9:
                    s._tick(st, tt)
        if b.song and t > b.end + 1e-9:
            s._end_song(st, True)

    # ---- rules ------------------------------------------------------------------
    def usable(s, st, a):
        s._sync(st)
        i = a.id
        if i == 7404:
            return st.bd.rep >= 1 and s._song_on(st, 3559)
        if i == 25785:
            return s._codas(st) >= 1
        if i == 3560:      # text: no effect without our DoTs on the target; INF: only cast when both are up
            return len([1 for d in st.bd.dots.values() if d[1] > st.t]) >= 2
        if i in (98, 36974, 7409, 16494):
            return s.sim.has(st, "鷹眼") or s.sim.has(st, "紛亂箭")
        return True

    def potency(s, st, a, p):
        i = a.id; b = st.bd
        if i in (98, 7409) and s.sim.has(st, "紛亂箭"):
            p *= 3                                       # text: 3 hits under 紛亂箭
        elif i == 16496:
            sv = st.gauge.get("靈魂吟唱", 0); b.last_sv = sv
            lo, hi = (120, 600) if s.L >= 94 else (100, 500)
            p = lo + (hi - lo) * (min(100, max(20, sv)) - 20) / 80.0
        elif i == 7404:
            n = b.rep; b.last_pp = n
            p = {1: 100, 2: 220, 3: 360}.get(n, 0)
        elif i == 36977:
            p = {1: 600, 2: 700, 3: 1000}.get(b.rf_n, 600)
        return p * s._mult(st)

    def dot_mult(s, st, a):
        return s._mult(st)

    def _mult(s, st):
        m = 1.0; sim = s.sim; b = st.bd
        if s._song_on(st, 114):
            m *= 1.01                                    # text: +1 % damage
        if s._song_on(st, 3559):
            m *= _rate(0.02, CG)                         # text crit +2 %, conversion INF
        if s._song_on(st, 116):
            m *= _rate(0.03, DG)                         # text DH +3 %
        if sim.has(st, "戰鬥之聲"):
            m *= _rate(0.20, DG)                         # text DH +20 %
        if sim.has(st, "光明神的最終樂章"):
            m *= 1 + st.self["光明神的最終樂章"][1] / 100.0
        return m

    # ---- effects ----------------------------------------------------------------
    def on_cast(s, st, a):
        s._sync(st)
        b = st.bd; i = a.id; t = st.t; sim = s.sim
        if i in s.SONGS:
            old = b.song
            # Army's Muse (trait 286): leaving AP with stacks via MB/WM, or under an Army's Pact
            if s.L >= 78:
                if old == 116 and t <= b.end and b.rep > 0 and i in (114, 3559):
                    lvl = {1: 1, 2: 2, 3: 4, 4: 12}[b.rep]
                    s.hs()["軍神的加護"] = lvl; s.put(st, "軍神的加護", 10)
                elif sim.has(st, "軍神的契約"):
                    s.hs()["軍神的加護"] = st.self["軍神的契約"][1]; s.put(st, "軍神的加護", 10)
                    s.drop(st, "軍神的契約")
            if old:
                st.self.pop(s.SONGS[old], None)
            b.song = i; b.t0 = t; b.end = t + 45.0; b.rep = 0
            st.self[s.SONGS[i]] = [b.end, 1]
            s.hs()["軍神的讚美歌"] = 0
            if s.L >= 90:                                # trait 448
                st.self[s.CODA[i]] = [t + s.CODA_DUR, 1]
            s._upd(st)
        elif i == 3558 and s.L >= 68 and b.song and t <= b.end:   # trait 169 (chance INF = song chance)
            s._tick(st, t)
        elif i == 7404:
            b.rep = 0; st.gauge["詩心"] = 0; s._upd(st)
        elif i == 16496:
            if s.L >= 86 and b.last_sv >= 80:
                s.put(st, "爆破箭預備", 10)
        elif i == 25785:
            n = s._codas(st); b.rf_n = n
            for c in s.CODA.values():
                st.self.pop(c, None)
            st.self["光明神的最終樂章"] = [t + 20, 2 * n]
        elif i == 118:
            st.self["戰鬥之聲"] = [t + 20, 1]
        elif i == 3560:
            for nm, d in b.dots.items():
                if d[1] > t:
                    d[1] = t + 45.0
                    v = st.tgt[0].get(nm)
                    if v:
                        v[0] = t + 45.0
        if a.dot and i in s.DOT_IDS:
            b.dots[a.dot[0]] = [t + 3.0, t + a.dot[2]]
        # 鷹眼 consumption / procs (action text)
        if i in (98, 7409, 36974, 16494):
            if sim.has(st, "紛亂箭"):
                s.drop(st, "紛亂箭")
            else:
                s.drop(st, "鷹眼")
        for g in a.grants:
            if g["name"] == "鷹眼" and g["chance"]:
                if s.proc(st, "鷹眼", g["chance"]):
                    s.put(st, "鷹眼", g["dur"] or 30)
        if i == 3560:
            pass

    # ---- candidates ---------------------------------------------------------------
    @classmethod
    def candidates(cls, K, L):
        def has(i):
            return i in K
        G = []; O = []
        def g(i, cond, why):
            if has(i):
                G.append({"action_id": i, "cond": cond, "why": why})
        def o(i, cond, why):
            if has(i):
                O.append({"action_id": i, "cond": cond, "why": why})
        dots = [x for x in K.values() if x.dot and x.id in cls.DOT_IDS]
        pois = next((x for x in dots if x.id in (100, 7406)), None)
        wind = next((x for x in dots if x.id in (113, 7407)), None)
        # priority GCDs (text-ready states first)
        g(36977, [], ["T1 光明神的返場餘音預備: 600/700/1000 by coda count"])
        g(36976, [], ["T1 共鳴箭預備 (trait 600): 640 potency, 30 s"])
        g(25784, [], ["T1 爆破箭預備 (trait 446): 600 potency, 10 s"])
        g(16496, ["gauge:SV>=100"], ["T1 絕峰箭 potency grows with 靈魂吟唱; spend at the 100 cap"])
        g(16496, ["gauge:SV>=80"], ["T1 絕峰箭 >=80 also grants 爆破箭預備 (trait 446)"])
        for th in (3, 5):
            if has(3560):
                g(3560, ["status.target:%s remaining<=%d" % ((pois or wind).dot[0], th)] if (pois or wind) else [],
                  ["T1 伶牙俐齒 resets both DoTs; refresh at <=%d s" % th])
        for d in (pois, wind):
            if d:
                for th in (0, 3):
                    g(d.id, ["status.target:%s remaining<=%d" % (d.dot[0], th)], ["T1 DoT %d for %d s, refresh <=%d s" % (d.dot[1], d.dot[2], th)])
        straight = 7409 if has(7409) else 98
        g(straight, ["status.self:紛亂箭 present"], ["T1 紛亂箭: 3 hits on 直線射擊/輝煌箭"])
        g(straight, ["status.self:鷹眼 present"], ["T1 requires 鷹眼 (proc text)"])
        for i in (16495, 97):
            g(i, [], ["T1 filler (chance procs 鷹眼 per text)"])
        # AoE variants
        for i in (16494, 36974):
            g(i, ["enemies.near.target(5)>=2"], ["T1 AoE straight"])
        for i in (25783, 106):
            g(i, ["enemies.near.target(5)>=2"], ["T1 AoE filler"])
        # oGCD
        WMn, MBn, APn = "放浪神的小步舞曲", "賢者的敘事謠", "軍神的讚美歌"
        for th in (3, 1):
            # one song at a time (text: songs replace each other, INF order WM -> MB -> AP, 45 s each)
            o(3559, ["status.self:%s absent" % MBn, "status.self:%s absent" % APn], ["T1 放浪神的小步舞曲 when no song runs"])
            o(3559, ["status.self:%s present" % APn, "status.self:%s remaining<=%d" % (APn, th)], ["T1 WM after AP"])
            o(114, ["status.self:%s present" % WMn, "status.self:%s remaining<=%d" % (WMn, th)], ["T1 MB after WM"])
            o(116, ["status.self:%s present" % MBn, "status.self:%s remaining<=%d" % (MBn, th)], ["T1 AP after MB"])
        o(114, ["status.self:%s absent" % WMn, "status.self:%s absent" % APn], ["T1 MB when no song runs"])
        o(116, ["status.self:%s absent" % WMn, "status.self:%s absent" % MBn], ["T1 AP when no song runs"])
        o(101, [], ["T1 猛者強擊 +15 %"])
        o(118, [], ["T1 戰鬥之聲 DH +20 %"])
        o(25785, [], ["T1 光明神的最終樂章"])
        o(107, ["status.self:猛者強擊 present"], ["T1 紛亂箭 under 猛者強擊"])
        o(107, [], ["T1 紛亂箭"])
        o(7404, ["gauge:REP>=3"], ["T1 完美音調 360 at 3 stacks"])
        o(7404, [], ["T1 完美音調 any stacks"])
        for i in (36975, 110):
            o(i, ["charges:%d>=3" % i], ["T1 Bloodletter family: avoid cap"])
            o(i, [], ["T1 Bloodletter family"])
        o(117, ["enemies.near.target(5)>=2"], ["T1 死亡箭雨 AoE"])
        o(3558, [], ["T1 九天連箭 240/260"])
        o(3562, [], ["T1 側風誘導箭 320/400"])
        return G, O


# ====================================================================================== MCH
class MCH(_Base):
    JOBS = ("MCH",)
    NAME = "MCH heat/battery, overheat, wildfire, automaton (TC 7.3 text)"
    PET_DAMAGE = True
    HANDLES = {"超荷", "高熱衝擊波", "烈焰彈", "自動連弩", "超檔車型砲塔", "超負荷車型砲塔", "車型浮游砲塔", "超檔后型人偶",
               "后型自走人偶", "迴轉飛鋸", "掘地飛輪", "全金屬爆發", "火焰噴射器", "野火", "起爆", "整備", "槍管加熱",
               "雙將", "將死", "虹吸彈", "跳彈射擊"}
    OWN = {"過熱", "超荷預備", "雙將和將死的冷卻時間縮短15秒", "虹吸彈和跳彈射擊的冷卻時間縮短15秒", "野火"}
    GAUSS = (2874, 36979); RICO = (2890, 36980)
    OH_GCD = 1.5 / 2.5      # T3: Heat Blast GCD 1.5 s
    VOLLEY = 2.5            # INF pet auto interval

    def init(s, st):
        m = st.mc = NS()
        m.oh = 0; m.oh_end = 0.0; m.rea = 0.0; m.wf_end = 0.0; m.wf_hits = 0; m.pet = None
        m.pet_b = 0
        s.hs()["過熱"] = 40            # T3: 2.5 s -> 1.5 s

    def handles_status(s, nm):
        return nm in s.OWN

    def status_ok(s, st, nm):
        if nm == "過熱":
            return st.mc.oh > 0 and st.t < st.mc.oh_end
        return s.sim.has(st, nm)

    def text_ok(s, st, a, text):
        s._sync(st)
        if "車型浮游砲塔處於設置狀態" in text:
            return bool(st.mc.pet and st.mc.pet["kind"] == "rook")
        if "后型自走人偶處於設置狀態" in text:
            return bool(st.mc.pet and st.mc.pet["kind"] == "queen")
        return False

    def handles_cost(s, a):
        return a.id in (2864, 16501, 17209, 7410, 36978, 16497)

    def _sync(s, st):
        m = st.mc; t = st.t
        if m.oh and t >= m.oh_end:
            m.oh = 0
        if m.pet and t >= m.pet["end"]:
            m.pet = None

    def usable(s, st, a):
        s._sync(st)
        m = st.mc; i = a.id; oh = m.oh > 0
        if i in (7416, 16766, 7418):         # auto-only / early detonate unmodelled / channel
            return False
        if i == 17209:
            return not oh and (st.gauge.get("槍管熱度", 0) >= 50)
        if i in (7410, 36978, 16497):
            return oh
        if oh and a.gcd and (a.potency or a.dot or a.combo):
            return False                     # INF: nothing but Heat Blast family while overheated
        if i == 25788:
            return not s.sim.has(st, "掘地飛輪預備")
        if i in (2864, 16501):
            return m.pet is None
        return True

    def potency(s, st, a, p):
        m = st.mc; i = a.id
        if i in (2864, 16501):
            return 0
        if m.oh > 0 and a.gcd and not a.aoe and p > 0:
            p += 20                           # text: single target weaponskill potency +20
        if a.gcd and p > 0 and st.t < m.rea and i != 36982:
            p *= CG * DG                      # 整備: guaranteed crit + direct hit
        elif a.guaranteed_crit and a.guaranteed_dh:
            p *= DG                           # engine applies CG only
        return p

    def cast(s, st, a, c):
        return c

    def on_cast(s, st, a):
        s._sync(st)
        m = st.mc; i = a.id; t = st.t; sim = s.sim
        if a.gcd and (a.potency or a.dot or a.combo) and i not in (2864, 16501):
            if t < m.rea and i != 36982:
                m.rea = 0.0
            if m.wf_end and t < m.wf_end and m.wf_hits < 6:
                m.wf_hits += 1
                sim.schedule(st, m.wf_end, s.wf_pot, kind="player")
        if i == 17209:
            if st.gauge.get("槍管熱度", 0) >= 50:
                st.gauge["槍管熱度"] -= 50
            m.oh = 5; m.oh_end = t + 10
            st.self["過熱"] = [m.oh_end, 5]
            s.drop(st, "超荷預備")
        elif i in (7410, 36978, 16497):
            m.oh -= 1
            if m.oh <= 0:
                m.oh = 0; st.self.pop("過熱", None)
            if i in (7410, 36978):
                for gid in s.GAUSS + s.RICO:
                    k = s.cdkey(gid)
                    if k and gid in sim.kit:
                        s.reduce_cd(st, k, 15)
        elif i == 7414:
            st.gauge["槍管熱度"] = min(100, st.gauge.get("槍管熱度", 0) + 50)   # INF: free Hypercharge
            s.put(st, "超荷預備", 30)
        elif i == 2876:
            m.rea = t + 5
        elif i == 2878:
            m.wf_end = t + 10; m.wf_hits = 0
        elif i in (2864, 16501):
            b = st.gauge.get("電能", 0); st.gauge["電能"] = 0
            s._summon(st, i, b)
        elif i in (7415, 16502) and m.pet:
            s._detonate(st)
        for g in a.grants:
            pass

    @property
    def wf_pot(s):
        return 240 if s.L >= 78 else 100          # trait 293 / action 2878 text

    # ---- pets ---------------------------------------------------------------------
    def _summon(s, st, aid, b):
        m = st.mc; t = st.t; sim = s.sim
        queen = aid == 16501
        dur = 12.0 if queen else 9.0                # text: 運轉時間
        f = max(50, min(100, b)) / 50.0             # text ranges are for 50..100 battery (linear INF)
        ev = []
        if queen:
            n = int((dur - 1e-6) // s.VOLLEY)
            for k in range(1, n + 1):
                ev.append(s._pet_hit(st, t + k * s.VOLLEY, 120 * f))      # T3 Arm Punch 120-240
            ev.append(s._pet_hit(st, t + dur, 340 * f))                    # 打樁槍 340-680 (text)
            if s.L >= 86:
                ev.append(s._pet_hit(st, t + dur + 0.3, 390 * f))          # 王室對撞機 390-780 (text, trait 451)
        else:
            n = int((dur - 1e-6) // s.VOLLEY)
            for k in range(1, n + 1):
                ev.append(s._pet_hit(st, t + k * s.VOLLEY, 35 * f))        # 齊射 35-70 (text)
            ev.append(s._pet_hit(st, t + dur, 160 * f))                    # 超負荷 160-320 (text)
        m.pet = {"kind": "queen" if queen else "rook", "end": t + dur, "ev": ev, "f": f}

    def _pet_hit(s, st, tm, pot):
        s.sim.schedule(st, tm, pot, kind="pet")
        return st.sched[-1]

    def _detonate(s, st):
        m = st.mc; p = m.pet; t = st.t
        if not p:
            return
        fin = [e for e in p["ev"] if e[0] >= p["end"] - 1e-9]
        for e in p["ev"]:
            if e in st.sched and e not in fin:
                st.sched.remove(e)
        for e in fin:                                   # finishers happen now instead of at expiry
            if e in st.sched:
                e[0] = t + 0.1
        m.pet = None

    # ---- candidates ---------------------------------------------------------------
    @classmethod
    def candidates(cls, K, L):
        G = []; O = []
        def g(i, cond, why):
            if i in K:
                G.append({"action_id": i, "cond": cond, "why": why})
        def o(i, cond, why):
            if i in K:
                O.append({"action_id": i, "cond": cond, "why": why})
        # overheated block
        for i in (36978, 7410):
            g(i, ["status.self:過熱 present"], ["T1 過熱 5 stacks"])
        g(16497, ["status.self:過熱 present", "enemies.near.target(5)>=3"], ["T1 自動連弩 AoE"])
        g(36982, [], ["T1 全金屬爆發預備 900"])
        g(36981, [], ["T1 掘地飛輪預備 620"])
        for i in (16498, 16500, 25788):
            g(i, [], ["T1 ready-cooldown 620 potency weaponskills"])
        g(2872, [], ["T1 熱彈"])
        # combo (hot variants first)
        for a_, b_, c_ in ((7411, 7412, 7413), (2866, 2868, 2873)):
            if a_ in K:
                g(c_, ["combo.last:%d" % b_], ["T1 combo finisher"])
                g(b_, ["combo.last:%d" % a_], ["T1 combo 2nd"])
                g(a_, [], ["T1 combo starter"])
        for i in (25786, 2870):
            g(i, ["enemies.near.target(5)>=2"], ["T1 AoE heat builder"])
        o(2878, ["status.self:過熱 present"], ["T1 野火 inside overheat"])
        o(2878, [], ["T1 野火"])
        o(7414, [], ["T1 槍管加熱"])
        o(17209, ["gauge:槍管熱度>=50"], ["T1 超荷 at 50 heat"])
        o(2876, [], ["T1 整備"])
        for gid in (36979, 2874):
            o(gid, ["charges:%d>=3" % gid], ["T1 avoid charge cap"])
            o(gid, [], ["T1 charge"])
        for gid in (36980, 2890):
            o(gid, ["charges:%d>=3" % gid], ["T1 avoid charge cap"])
            o(gid, [], ["T1 charge"])
        o(16501, ["gauge:電能>=100"], ["T1 Queen at full battery"])
        o(2864, ["gauge:電能>=100"], ["T1 Rook at full battery"])
        o(16501, ["gauge:電能>=50"], ["T1 Queen needs >=50 battery"])
        o(2864, ["gauge:電能>=50"], ["T1 Rook needs >=50 battery"])
        return G, O


# ====================================================================================== DNC
class DNC(_Base):
    JOBS = ("DNC",)
    NAME = "DNC steps, esprit, feathers, flourish (TC 7.3 text)"
    HANDLES = {"逆瀑瀉", "墜噴泉", "升風車", "落血雨", "扇舞・序", "扇舞・破", "扇舞・急", "扇舞・終", "流星舞", "提拉納", "落幕舞",
               "結束動作", "拂曉舞", "劍舞", "標準舞步結束", "技巧舞步結束", "瀑瀉", "噴泉", "風車", "落刃雨", "標準舞步",
               "技巧舞步", "薔薇曲腳步", "百花爭艷", "進攻之探戈"}
    STEP = 15999; FSTD = 16003; FTECH = 16004
    OTHER_STEPS = {16000, 16001, 16002}
    OTHER_FIN = {16191, 16192, 16193, 16194, 16195, 16196}
    SYM = "對稱投擲"; ASYM = "非對稱投擲"; SYMF = "對稱投擲・百花爭艷"; ASYMF = "非對稱投擲・百花爭艷"
    OWN = {SYM, ASYM, SYMF, ASYMF, "對稱投擲或對稱投擲・百花爭艷", "非對稱投擲或非對稱投擲・百花爭艷", "扇舞・急預備",
           "扇舞・終預備", "扇舞・終", "流星舞預備", "提拉納預備", "落幕舞預備", "結束動作預備", "拂曉舞預備", "標準舞步結束",
           "技巧舞步結束", "伶俐", "標準舞步", "技巧舞步", "幻扇", "進攻之探戈", "閉式舞姿",
           "對稱投擲・百花爭艷、非對稱投擲・百花爭艷、扇舞・急預備、扇舞・終預備、結束動作預備",
           "帶有舞伴狀態的隊員也會附加同樣的效果", "對自身以及帶有自身舞伴狀態的隊員附加標準舞步結束和伶俐",
           "對自身及周圍30米的隊員附加技巧舞步結束和伶俐", "對自身及周圍30米內的隊員附加技巧舞步結束和伶俐"}
    FIN_RX = re.compile(r"成功(\d)次時：威力(\d+)")
    ESP5 = {15989, 15990, 15993, 15994}
    ESP10 = {15991, 15995, 15992, 15996}

    def init(s, st):
        d = st.dn = NS()
        d.dance = None; d.cb = False
        st.gauge["幻扇"] = 0; st.gauge["伶俐"] = 0

    def handles_status(s, nm):
        return nm in s.OWN

    def status_ok(s, st, nm):
        sm = s.sim
        if nm == "對稱投擲或對稱投擲・百花爭艷":
            return sm.has(st, s.SYM) or sm.has(st, s.SYMF)
        if nm == "非對稱投擲或非對稱投擲・百花爭艷":
            return sm.has(st, s.ASYM) or sm.has(st, s.ASYMF)
        return sm.has(st, nm)

    def text_ok(s, st, a, text):
        if text == "幻扇":
            return st.gauge.get("幻扇", 0) >= 1
        if text == "跳舞模式中":
            return st.dn.dance is not None
        return False

    def handles_cost(s, a):
        return a.id in (16007, 16008)

    def _sync(s, st):
        d = st.dn
        if d.dance and st.t > d.dance["end"]:
            d.dance = None

    def usable(s, st, a):
        s._sync(st)
        d = st.dn.dance; i = a.id; sm = s.sim
        if d:
            if i == s.STEP:
                return d["steps"] < d["need"]
            if i == s.FSTD:
                return d["kind"] == "std" and d["steps"] == d["need"]
            if i == s.FTECH:
                return d["kind"] == "tech" and d["steps"] == d["need"]
            return False
        if i in s.OTHER_STEPS or i in s.OTHER_FIN or i in (s.STEP, s.FSTD, s.FTECH):
            return False
        if i in (15991, 15995):
            return sm.has(st, s.SYM) or sm.has(st, s.SYMF)
        if i in (15992, 15996):
            return sm.has(st, s.ASYM) or sm.has(st, s.ASYMF)
        if i == 15997 and s.L >= 96 and sm.has(st, "結束動作預備"):
            return False                      # replaced by 結束動作 (trait 610)
        if i == 36984:
            return True
        if i in (16006, 18073, 16014, 25789, 16015):
            return False
        return True

    def _fin_table(s, a):
        return {int(k): int(v) for k, v in s.FIN_RX.findall(a.text)}

    def potency(s, st, a, p):
        i = a.id; d = st.dn; sm = s.sim
        if i in (s.FSTD, s.FTECH) and d.dance:
            tab = s._fin_table(a)
            p = tab.get(d.dance["steps"], 0)
        if i in (15990, 15994):
            d.cb = bool(a.combo and st.combo in a.combo and st.combo_until > st.t)
        if a.guaranteed_crit and a.guaranteed_dh and p > 0:
            p *= DG
        m = 1.0
        for nm in ("標準舞步結束", "技巧舞步結束"):
            if sm.has(st, nm):
                m *= 1 + st.self[nm][1] / 100.0
        if sm.has(st, "進攻之探戈"):
            m *= _rate(0.2, CG) * _rate(0.2, DG)
        return p * m

    def on_cast(s, st, a):
        s._sync(st)
        d = st.dn; i = a.id; t = st.t; sm = s.sim; L = s.L
        if i in (15997, 15998):
            d.dance = {"kind": "std" if i == 15997 else "tech", "steps": 0, "need": 2 if i == 15997 else 4, "end": t + 15}
        elif i == s.STEP and d.dance:
            d.dance["steps"] += 1
        elif i in (s.FSTD, s.FTECH):
            dd = d.dance; ok = dd and dd["steps"] == dd["need"]; d.dance = None
            if ok:
                std = i == s.FSTD
                pct = ({1: 2, 2: 5} if std else {1: 1, 2: 2, 3: 3, 4: 5})[dd["steps"]] if dd["steps"] else 0
                if std:
                    st.self["標準舞步結束"] = [t + 60, 5 if True else pct]       # text: 2 steps -> 5 %
                else:
                    st.self["技巧舞步結束"] = [t + 20, 5]                         # text: 4 steps -> 5 %
                if L >= 76:
                    s.put(st, "伶俐", 60 if std else 20)
                if std and L >= 92:
                    s.put(st, "落幕舞預備", 30)                                   # trait 609
                if not std and L >= 82:
                    s.put(st, "提拉納預備", 30)                                   # trait 453
                if not std and L >= 100:
                    s.put(st, "拂曉舞預備", 30)                                   # trait 612
        elif i == 36984:                                                          # 結束動作 text
            st.self["標準舞步結束"] = [t + 60, 5]
            s.put(st, "伶俐", 60); s.put(st, "落幕舞預備", 30)
        elif i == 16013:                                                          # 百花爭艷 text
            for nm in (s.SYMF, s.ASYMF):
                if L >= 72:
                    s.put(st, nm, 30)
            if L >= 72:
                s.put(st, "扇舞・急預備", 30)
            if L >= 86:
                s.put(st, "扇舞・終預備", 30)
            if L >= 96:
                s.put(st, "結束動作預備", 30)
        elif i == 16011:
            s.put(st, "進攻之探戈", 20)
            if L >= 90:
                s.put(st, "流星舞預備", 20)
        # consume spent statuses
        if i in (15991, 15995):
            s.drop(st, s.SYM) if sm.has(st, s.SYM) else s.drop(st, s.SYMF)
        if i in (15992, 15996):
            s.drop(st, s.ASYM) if sm.has(st, s.ASYM) else s.drop(st, s.ASYMF)
        for r in a.requires:
            if r.get("type") == "statusPresent" and r["status"].endswith("預備") and r["status"] in s.OWN:
                s.drop(st, r["status"])
        if i == 36984:
            s.drop(st, "結束動作預備")
        # procs from the action text
        txt = a.text
        if i in (15989, 15993) and re.search(r"發動機率(\d+)%）：對稱投擲", txt):
            if s.proc(st, s.SYM, int(re.search(r"發動機率(\d+)%）：對稱投擲", txt).group(1))):
                s.put(st, s.SYM, 30)
        if i in (15990, 15994) and re.search(r"連擊成功（發動機率(\d+)%）：非對稱投擲", txt) and d.cb:
            if s.proc(st, s.ASYM, int(re.search(r"連擊成功（發動機率(\d+)%）：非對稱投擲", txt).group(1))):
                s.put(st, s.ASYM, 30)
        for g in a.grants:
            if g["name"] == "幻扇" and g["chance"]:
                if s.proc(st, "幻扇", g["chance"]):
                    st.gauge["幻扇"] = min(4, st.gauge.get("幻扇", 0) + 1)
            elif g["name"] == "扇舞・急預備" and g["chance"] and i in (16007, 16008):
                if s.proc(st, "扇舞・急預備", g["chance"]):
                    s.put(st, "扇舞・急預備", 30)
        if i in (16007, 16008):
            st.gauge["幻扇"] = max(0, st.gauge.get("幻扇", 0) - 1)
        # esprit from our own hits while 伶俐 is up (traits 255 / 454)
        if L >= 76 and sm.has(st, "伶俐") and i in (s.ESP5 | s.ESP10):
            amt = 10 if (i in s.ESP10 and L >= 84) else 5
            st.gauge["伶俐"] = min(100, st.gauge.get("伶俐", 0) + amt)

    @classmethod
    def candidates(cls, K, L):
        G = []; O = []
        def g(i, cond, why):
            if i in K:
                G.append({"action_id": i, "cond": cond, "why": why})
        def o(i, cond, why):
            if i in K:
                O.append({"action_id": i, "cond": cond, "why": why})
        g(cls.FTECH, [], ["T1 finish after 4 steps"])
        g(cls.FSTD, [], ["T1 finish after 2 steps"])
        g(cls.STEP, [], ["T1 step 1.5 s GCD"])
        g(15998, [], ["T1 技巧舞步 (120 s)"])
        g(25792, [], ["T1 流星舞預備: 600"])
        g(25790, [], ["T1 提拉納預備: 600 + 50 esprit"])
        g(36985, ["gauge:伶俐>=50"], ["T1 拂曉舞 1000"])
        g(36984, [], ["T1 結束動作 850"])
        g(15997, [], ["T1 標準舞步 (30 s)"])
        g(16005, ["gauge:伶俐>=50"], ["T1 劍舞 500/520"])
        g(36983, [], ["T1 落幕舞預備: 520"])
        g(15992, [], ["T1 墜噴泉 340"])
        g(15991, [], ["T1 逆瀑瀉 280"])
        g(15996, ["enemies.near.target(5)>=2"], ["T1 落血雨 AoE"])
        g(15995, ["enemies.near.target(5)>=2"], ["T1 升風車 AoE"])
        g(15994, ["combo.last:15993", "enemies.near.target(5)>=2"], ["T1 落刃雨 combo AoE"])
        g(15993, ["enemies.near.target(5)>=2"], ["T1 風車 AoE"])
        g(15990, ["combo.last:15989"], ["T1 噴泉 combo 260"])
        g(15989, [], ["T1 瀑瀉"])
        o(16011, ["status.self:技巧舞步結束 present"], ["T1 進攻之探戈 after technical finish"])
        o(16011, [], ["T1 進攻之探戈"])
        o(16013, [], ["T1 百花爭艷"])
        o(25791, [], ["T1 扇舞・終預備: 300/420"])
        o(16009, [], ["T1 扇舞・急預備: 200/220"])
        o(16008, ["gauge:幻扇>=4", "enemies.near.target(5)>=2"], ["T1 扇舞・破 AoE"])
        o(16007, ["gauge:幻扇>=4"], ["T1 扇舞・序 at 4 feathers"])
        o(16007, [], ["T1 扇舞・序"])
        return G, O


# ====================================================================================== RPR
class RPR(_Base):
    JOBS = ("RPR",)
    NAME = "RPR soul/shroud, soul reaver, enshroud, death's design (TC 7.3 text)"
    PET_DAMAGE = True
    AVATAR = {24389, 24392, 24390, 24391, 24393, 24399, 24400, 36969}
    HANDLES = {"隱匿揮割", "束縛揮割", "絞決爪", "縊殺爪", "暴食", "夜遊魂切割", "夜遊魂收割", "祭牲", "絞決", "縊殺", "斷首",
               "虛無收割", "交錯收割", "陰冷收割", "團契", "大豐收", "完人", "絞決處刑", "縊殺處刑", "斷首處刑", "夜遊魂衣",
               "死亡之影", "死亡之渦", "收穫月", "神秘環"}
    SRC = {24382, 24383, 24384}; EXC = {36970, 36971, 36972}
    REAP = {24395, 24396, 24397}
    OWN = {"妖異之鐮", "處刑人", "死亡烙印", "死亡祭祀", "為自身及周圍隊員附加祭祀環", "完人預備", "最大階數的夜遊魂鐮刀",
           "補完狀態中發動，為自身附加完人預備", "夜遊魂", "夜遊魂鐮刀", "虛無魂", "在移動前的地點生成地獄之門，並為自身附加回退預備"}
    MAXLEM = 5     # T3: Lemure Shroud stacks per Enshroud (text: 最大階數)

    def init(s, st):
        r = st.rp = NS()
        r.sr = 0; r.sr_end = 0.0; r.ex = 0; r.ex_end = 0.0; r.dd = 0.0
        r.ens = 0.0
        for k in ("夜遊魂鐮刀", "cost66", "虛無魂", "死亡祭品", "魂衣"):
            st.gauge[k] = 0

    def handles_status(s, nm):
        return nm in s.OWN or nm.startswith("最大階數") or nm.startswith("補完狀態")

    def _ens(s, st):
        return st.rp.ens > st.t

    def status_ok(s, st, nm):
        r = st.rp
        if nm == "妖異之鐮":
            return r.sr > 0 and st.t < r.sr_end
        if nm == "處刑人":
            return r.ex > 0 and st.t < r.ex_end
        if nm == "死亡烙印":
            return st.t < r.dd
        if nm in ("夜遊魂", "夜遊魂鐮刀"):
            return s._ens(st)
        return s.sim.has(st, nm)

    def text_ok(s, st, a, text):
        if "夜遊魂鐮刀" in text:
            return s._ens(st)
        return False

    def handles_cost(s, a):
        return a.id == 24398

    def _mirror(s, st):
        r = st.rp; t = st.t
        if r.sr > 0 and t < r.sr_end:
            st.self["妖異之鐮"] = [r.sr_end, r.sr]
        else:
            r.sr = 0; st.self.pop("妖異之鐮", None)
        if r.ex > 0 and t < r.ex_end:
            st.self["處刑人"] = [r.ex_end, r.ex]
        else:
            r.ex = 0; st.self.pop("處刑人", None)
        if r.ens > t and st.gauge.get("cost66", 0) <= 0:
            r.ens = t                       # T3: Enshroud ends when the last Lemure Shroud stack is spent
        if r.ens > t:
            st.self["夜遊魂"] = [r.ens, 1]; st.self["夜遊魂鐮刀"] = [r.ens, 1]
        else:
            if r.ens:
                r.ens = 0.0
                for k in ("夜遊魂鐮刀", "cost66", "虛無魂"):
                    st.gauge[k] = 0
            st.self.pop("夜遊魂", None); st.self.pop("夜遊魂鐮刀", None)
        st.gauge["夜遊魂鐮刀"] = st.gauge.get("cost66", 0)
        if r.dd > t:
            st.self["死亡烙印"] = [r.dd, 1]
        else:
            st.self.pop("死亡烙印", None)

    def usable(s, st, a):
        s._mirror(st)
        r = st.rp; i = a.id; ens = s._ens(st); sm = s.sim; L = s.L
        enh_g = sm.has(st, "絞決效果提高") or sm.has(st, "縊殺效果提高")
        if i in s.REAP or i == 24398 or i in (24399, 24400, 36969):
            if not ens:
                return False
            if i in s.REAP or i == 24398:
                return st.gauge.get("cost66", 0) >= 1
            return True
        if ens and a.gcd and i not in (24386,):
            return False
        if ens and i in (24389, 24390, 24391, 24392, 24393, 24394):
            return False
        if i in s.SRC:
            return r.sr > 0 and st.t < r.sr_end
        if i in s.EXC:
            return r.ex > 0 and st.t < r.ex_end
        if i == 24389:
            return not (L >= 70 and enh_g)
        if i == 24390:
            return sm.has(st, "絞決效果提高")
        if i == 24391:
            return sm.has(st, "縊殺效果提高")
        if i == 24385:
            return not sm.has(st, "死亡祭祀") and st.gauge.get("死亡祭品", 0) >= 1
        if i == 24387:
            return not sm.has(st, "播魂種")
        if i in (24401, 24402, 24403):
            return False
        return True

    def potency(s, st, a, p):
        i = a.id; r = st.rp; sm = s.sim
        if i in (24382, 24383, 36970, 36971):
            enh_name = "絞決效果提高" if i in (24382, 36970) else "縊殺效果提高"
            base = a.potency
            posv = a.pos[0]["value"] if a.pos else None
            cps = [c["value"] for c in a.cond_potency if c.get("value")]
            enh = cps[0] if cps else None; enhpos = cps[1] if len(cps) > 1 else None
            has = sm.has(st, enh_name); party = sm.mode == "party"
            if has and party and enhpos:
                p = enhpos
            elif has and enh:
                p = enh
            elif party and posv:
                p = posv
            else:
                p = base
        elif i == 24385:
            p = 680 + 40 * st.gauge.get("死亡祭品", 0)       # INF line through the text range 720..1000
        if st.t < r.dd and p > 0:
            p *= 1.1                                          # text: 死亡烙印 +10 %
        return p

    def on_cast(s, st, a):
        r = st.rp; i = a.id; t = st.t; sm = s.sim; L = s.L
        if i in (24378, 24379):
            r.dd = min(r.dd + 30, t + 60) if t < r.dd else t + 30
        # leaving Soul Reaver / Executioner by other GCDs (trait 381 / 596 text)
        if a.gcd and i not in s.SRC and i not in s.EXC:
            r.sr = 0; r.ex = 0
        if i in s.SRC:
            r.sr -= 1
        if i in s.EXC:
            r.ex -= 1
        if i in (24389, 24392, 24390, 24391):
            if L >= 70 and not (r.ex > 0 and t < r.ex_end):
                r.sr = 1; r.sr_end = t + 30
        elif i == 24393:
            if L >= 96:
                r.ex = 2; r.ex_end = t + 30; r.sr = 0
            elif L >= 76:
                r.sr = 2; r.sr_end = t + 30
        elif i == 24394:
            r.ens = t + 30
            st.gauge["cost66"] = s.MAXLEM; st.gauge["虛無魂"] = 0
            st.self.pop("完人預備", None)
        elif i in s.REAP:
            if L >= 86:
                st.gauge["虛無魂"] = min(5, st.gauge.get("虛無魂", 0) + 1)
            if i == 24395:
                st.self.pop("虛無收割效果提高", None)
            elif i == 24396:
                st.self.pop("交錯收割效果提高", None)
        elif i == 24398:
            if sm.has(st, "補完"):
                st.self.pop("補完", None)
                if L >= 100:
                    s.put(st, "完人預備", 30)
            r.ens = 0.0
            st.gauge["cost66"] = 0; st.gauge["虛無魂"] = 0
        elif i == 24385:
            st.gauge["魂衣"] = min(100, st.gauge.get("魂衣", 0) + 50)   # INF: 夜遊魂衣預備 waives the 50 Shroud
        elif i == 24405 and L >= 88:
            st.gauge["死亡祭品"] = min(8, st.gauge.get("死亡祭品", 0) + 1)   # INF: player only
            s.put(st, "死亡祭祀", 6)
        s._mirror(st)

    @classmethod
    def candidates(cls, K, L):
        G = []; O = []
        def g(i, cond, why):
            if i in K:
                G.append({"action_id": i, "cond": cond, "why": why})
        def o(i, cond, why):
            if i in K:
                O.append({"action_id": i, "cond": cond, "why": why})
        g(36973, [], ["T1 完人預備 1300"])
        g(24398, ["gauge:cost66<=1"], ["T1 團契 1100 ends Enshroud: cast on the last Lemure stack (T3 rule)"])
        g(24396, ["status.self:交錯收割效果提高 present"], ["T1 enhanced cross reaping"])
        g(24395, ["status.self:虛無收割效果提高 present"], ["T1 enhanced void reaping"])
        g(24395, [], ["T1 void reaping"])
        g(24396, [], ["T1 cross reaping"])
        g(24397, ["enemies.near.target(5)>=2"], ["T1 grim reaping AoE"])
        g(24385, [], ["T1 大豐收"])
        g(24378, ["status.self:死亡烙印 remaining<=5"], ["T1 死亡之影 keeps 死亡烙印 (+10 %) up"])
        g(36970, ["status.self:絞決效果提高 present"], ["T1 絞決處刑 enhanced"])
        g(36971, ["status.self:縊殺效果提高 present"], ["T1 縊殺處刑 enhanced"])
        g(24383, ["status.self:縊殺效果提高 present"], ["T1 縊殺 enhanced"])
        g(24382, ["status.self:絞決效果提高 present"], ["T1 絞決 enhanced"])
        g(36971, [], ["T1 縊殺處刑"]); g(36970, [], ["T1 絞決處刑"])
        g(24383, [], ["T1 縊殺"]); g(24382, [], ["T1 絞決"])
        g(36972, ["enemies.near.target(5)>=2"], ["T1 斷首處刑 AoE"])
        g(24384, ["enemies.near.target(5)>=2"], ["T1 斷首 AoE"])
        g(24380, [], ["T1 靈魂切片 +50 soul"])
        g(24381, ["enemies.near.target(5)>=2"], ["T1 靈魂鐮刀 AoE"])
        g(24379, ["enemies.near.target(5)>=2"], ["T1 死亡之渦"])
        g(24377, ["combo.last:24376", "enemies.near.target(5)>=2"], ["T1 惡夢切割"])
        g(24376, ["enemies.near.target(5)>=2"], ["T1 旋轉切割"])
        g(24375, ["combo.last:24374"], ["T1 地獄切割 combo"])
        g(24374, ["combo.last:24373"], ["T1 增盈切割 combo"])
        g(24373, [], ["T1 切割"])
        o(24405, [], ["T1 神秘環 +3 %"])
        o(24394, [], ["T1 夜遊魂衣 at 50 shroud"])
        o(36969, [], ["T1 祭牲 600"])
        o(24399, [], ["T1 夜遊魂切割 at 2 虛無魂"])
        o(24400, ["enemies.near.target(5)>=2"], ["T1 夜遊魂收割"])
        o(24393, [], ["T1 暴食 520"])
        for i in (24390, 24391, 24389):
            o(i, [], ["T1 avatar attack 340-440, gives 妖異之鐮"])
        o(24392, ["enemies.near.target(5)>=2"], ["T1 束縛揮割 AoE"])
        return G, O
