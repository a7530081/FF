# Builds work/lane-gauge-audit/data/gauge-rules.json: per job, per gauge element, the ORIGINAL rule (TC 7.3 tooltips = T1,
# official job guide = T2, community = T3), what the rules engine models and what the ActorGauge 987 encoder sends.
# Read-only audit lane (2026-12-08). Every T1 value below was read from data/jobs/generated/<job>/{actions,traits}.json
# (dumped verbatim into data/job-text/*.txt and data/job-text/compact-lv60.txt by dump_job_text.py) or from
# work/lane-gauges/{stages,costtype_actions,gauge_wire}.json. "unknown" means not found locally; do not adapt, check T2.
# usage: python -I -B build_gauge_rules.py   (writes ../data/gauge-rules.json)
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'data', 'gauge-rules.json')


def G(action, name, amount, cond='', lv=None, tier='T1'):
    return dict(action=action, name=name, amount=amount, condition=cond, fromLevel=lv, tier=tier)


def E(id, name, unlock, cap, gains=(), costs=(), timer=None, resets=None, wire=None, engine=None, client=None, tier='T1', note=''):
    return dict(id=id, name=name, unlock=unlock, cap=cap, gains=list(gains), costs=list(costs), timer=timer,
                resets=resets or 'unknown (T1 silent; check T2 job guide / live retail)', wire=wire, engine=engine,
                clientCheck=client, tier=tier, note=note)


JOBS = {}

# ---------------------------------------------------------------- THM / BLM (ClassJob 7 / 25, one gauge class)
JOBS['THM/BLM'] = dict(classJobs=[7, 25], hud=dict(THM=True, BLM=True), gaugeClassPayload='p2 u16 EnochianTimer, p4 i8 ElementStance, '
                       'p5 UmbralHearts, p6 PolyglotStacks, p7 flags (b0 enochian, b1 paradox, b2-4 astral soul)', elements=[
    E('astralFire', '星極火', dict(level=1, trait=296, text='T296 極性精通 Lv1 最大1階; T458 Lv20 2階; T459 Lv35 3階 (client cap 0x8ad780 reads traits 458/459)'),
      dict(byLevel={1: 1, 20: 2, 35: 3}),
      gains=[G(141, '火焰', '+1 stack (cap); in Umbral Ice ONLY removes UI (no AF)', '「在處於靈極冰狀態時只會解除該狀態」', 2),
             G(147, '中火焰', '+1 (Lv18-34) / max (Lv35+); in UI removes UI and grants AF', '「會同時解除該狀態」', 18),
             G(152, '大火焰', 'max stacks; removes UI', '', 35), G(158, '魔泉', 'max stacks + 雲砧 (+3 hearts Lv58, +paradox Lv90)', 'requires AF', 30),
             G(162, '火光', 'max stacks', 'requires AF', 50), G(16505, '絕望', 'max stacks', 'requires AF', 72),
             G(149, '星靈移位', 'swap to 1 stack of the other element', 'requires AF or UI', 4)],
      costs=[G(142, '暴雪', 'removes AF only (no UI) when in AF', '', 1), G(154, '大暴雪', 'removes AF, grants max UI', '', 35),
             G(25793, '中暴雪', 'removes AF (and grants UI)', '', 12), G(149, '星靈移位', 'AF->UI1', '', 4)],
      timer='none in 7.x (client number-array indices 7/8 never written: MEASURED gauge_packets.py header); permanent',
      resets='T1: none listed (持續時間：永久). Death / zone change / job change: unknown locally (T2/T3 check)',
      wire='p4 i8 ElementStance = AF - UI (MEASURED-STATIC)',
      engine='Casting.cs SetElement 377-392 (+1 per non-max grant, max for grants>=3); fire/ice resolve 346-362; Transpose 425-429; Manafont 430-439',
      client='Fire IV/Despair/Flare need AF (secondary cost 49, client-checked); Blizzard IV/Freeze/Umbral Soul need UI (secondary 48)',
      note='Effects T296/458/459: AF fire potency +40/60/80 %, ice -10/20/30 %, fire MP x2, no natural MP regen; UI3/AF3 opposite-element cast time halved.'),
    E('umbralIce', '靈極冰', dict(level=1, trait=296), dict(byLevel={1: 1, 20: 2, 35: 3}),
      gains=[G(142, '暴雪', '+1 stack; in AF only removes AF', '', 1), G(25793, '中暴雪', '+1 (Lv12-34) / max (Lv35+)', '', 12),
             G(154, '大暴雪', 'max', '', 35), G(16506, '靈極魂', '+1 UI (+1 heart Lv58); out of combat: max UI (+max hearts) and +10000 MP', 'requires UI', 35),
             G(149, '星靈移位', 'AF->UI1', '', 4)],
      costs=[G(141, '火焰', 'removes UI only', '', 2), G(147, '中火焰', 'removes UI (+AF)', '', 18), G(152, '大火焰', 'removes UI (+max AF)', '', 35)],
      timer='none (permanent)', wire='p4 negative', engine='Casting.cs 357-362 (MP restore 2500/5000/10000 by UI after the grant), UseUtility 414-424 Umbral Soul',
      note='UI effect (T296/458/459): ice spell landing restores 2500/5000/10000 MP; fire/ice MP cost 0; fire potency -10/20/30 %.'),
    E('thunderhead', '雲砧 (status 3870)', dict(level=6, action=144), dict(fixed=1),
      gains=[G(None, 'element transition', 'gain when entering AF or UI from none, or switching AF<->UI', 'Action 144 tooltip', 6), G(158, '魔泉', 'gain', '', 30)],
      costs=[G(144, '雷電', 'consumed', 'primary cost 10:3870 (client-checked, MEASURED docs/original-client-play.md 376)', 6),
             G(7447, '中雷電', 'consumed', '', 26), G(153, '大雷電', 'consumed', '', 45)],
      timer='permanent (持續時間：永久)', wire='Status 3870 via StatusEffectList (not the gauge)', engine='SetElement 381/387 grants on entry from 0; Program.cs 2686 sends 3870'),
    E('firestarter', '火苗 (status 165)', dict(level=42, trait=32), dict(fixed=1),
      gains=[G(141, '火焰', '40 % chance', '', 42)], costs=[G(152, '大火焰', 'consumed: instant, no MP', '', 42)],
      timer='permanent', wire='Status 165', engine='Casting.cs 352-355 (roll), 155 (free); Program.cs 2687 sends 165'),
    E('umbralHearts', '靈極心', dict(level=58, trait=295), dict(fixed=3),
      gains=[G(159, '冰寒', '3', 'requires UI', 58), G(3576, '超暴雪', '3', 'requires UI', 58), G(16506, '靈極魂', '1', '', 58), G(158, '魔泉', '3', '', 58)],
      costs=[G(None, 'fire spell in AF', '1 (cancels the AF MP increase)', '', 58), G(162, '火光', 'all, MP cost -> 2/3', '', 58)],
      timer='none', wire='p5 UmbralHearts', engine='Casting.cs 160-161, 198-205, 363; JobResources.cs 22-23'),
    E('enochian', '天語', dict(level=56, trait=460, quest=67217), dict(fixed=1),
      gains=[G(None, 'AF or UI active', 'active while AF/UI', '', 56)], costs=[],
      timer='Polyglot cycle 30 s while active (trait 174 Lv70, quest 68128); client max 30000 ms (ActionParam 27)',
      wire='p2 u16 EnochianTimer (client counts down), p7 bit0', engine='JobResources.cs 20-21; CombatWorld.cs 466-477; Program.cs 2342-2343 polyglotTimerMs'),
    E('polyglot', '通曉', dict(level=70, trait=174, quest=68128), dict(byLevel={70: 1, 80: 2, 98: 3}),
      gains=[G(None, '天語 30 s', '+1', '', 70), G(25796, '詳述', '+1', 'requires AF or UI', 86)],
      costs=[G(7422, '穢濁', '1', 'primary cost 23 (client)', 70), G(16507, '異言', '1', '', 80)], wire='p6', engine='CombatWorld.cs 466-477; Casting.cs 117, 247'),
    E('paradox', '悖論 (gauge bit; status id unverified)', dict(level=90, trait=465), dict(fixed=1),
      gains=[G(None, 'AF3->UI or UI3+3 hearts->AF transition', '1', '', 90), G(158, '魔泉', '1', '', 90)],
      costs=[G(25797, '悖論', 'consumed; Fire/Blizzard replaced by Paradox while lit (ReplaceAction type 8)', '', 90)], wire='p7 bit1',
      engine='Casting.cs 365-372, 438'),
    E('astralSoul', '星極魂', dict(level=100, trait=616), dict(fixed=6),
      gains=[G(3577, '超火焰', '+1', '', 100), G(162, '火光', '+3', '', 100)], costs=[G(36989, '耀星', '6 (primary cost 98, client-checked)', '', 100)],
      resets='ends with AF (「星極火狀態結束時會解除該狀態」)', wire='p7 bits2-4', engine='Casting.cs 350-351, 390'),
])

# ---------------------------------------------------------------- GLA / PLD
JOBS['GLA/PLD'] = dict(classJobs=[1, 19], hud=dict(GLA=True, PLD=True), elements=[
    E('stance', '鋼鐵信念 (status 79)', dict(level=10, action=28), dict(fixed=1), gains=[G(28, '鋼鐵信念', 'toggle on/off', '', 10)],
      timer='permanent (perm flag in Status row)', wire='Status 79 lights HUD element 0xe7e870[0]', engine='Program.cs 2407 StanceStatus, 2691'),
    E('oath', '忠義', dict(level=35, trait=209, quest=66592, job='PLD only (trait cj19)'), dict(fixed=100),
      gains=[G(7, '自動攻擊', '+5 per auto-attack hit', 'T209', 35)],
      costs=[G(3542, '盾陣', '50 (primary 41, client-checked)', '', 35), G(27, '保護', '50', '', 45), G(7382, '干預', '50', '', 62), G(25746, '聖盾陣', '50', '', 82)],
      timer='none', wire='p2 OathGauge', engine='pld.kit.json resource: 5 per 3 s timer, NOT in-combat-only (Kit.cs 283-299); AutoAttack.cs never adds oath'),
    E('requiescat/confiteor', '安魂祈禱 / 悔罪 combo', dict(level=68, action=7383), dict(fixed=4), tier='T1', note='above 50; payload p4/p6 REF only'),
])

# ---------------------------------------------------------------- MRD / WAR
JOBS['MRD/WAR'] = dict(classJobs=[3, 21], hud=dict(MRD=True, WAR=True), elements=[
    E('stance', '守護 (status 91)', dict(level=10, action=48), dict(fixed=1), gains=[G(48, '守護', 'toggle', '', 10)], wire='Status 91', engine='Program.cs 2407/2691'),
    E('beastGauge', '獸魂', dict(level=35, trait=249, quest=66586, job='WAR only (trait cj21); MRD never shows the bar'), dict(fixed=100),
      gains=[G(37, '凶殘裂', '+10 on combo', '', 35), G(42, '暴風斬', '+20 on combo', '', 35), G(45, '暴風碎', '+10 on combo', '', 50),
             G(52, '戰嚎', '+50, 2 charges, requires combat', '', 50), G(16462, '秘銀暴風', '+20 on combo (T1 text Lv74+; check)', '', 74, 'T1-unread')],
      costs=[G(49, '原初之魂', '50 (primary 22, client-checked)', '', 35), G(51, '鋼鐵旋風', '50', '', 45), G(3549, '裂石飛環', '50', '', 54), G(3550, '地毀人亡', '50', '', 60)],
      wire='p2 BeastGauge', engine='war.kit.json resource Lv35; marauder-starter.json comboGaugeGain maim 10 / storm_path 20 / storm_eye 10; job-promotions inner_beast/steel_cyclone 50, infuriate +50'),
])

# ---------------------------------------------------------------- CNJ / WHM
JOBS['CNJ/WHM'] = dict(classJobs=[6, 24], hud=dict(CNJ=False, WHM=True), elements=[
    E('lily', '治療百合', dict(level=52, trait=196, quest=67256), dict(fixed=3),
      gains=[G(None, 'in combat every 20 s', '+1', 'T196', 52)], costs=[G(16531, '安慰之心', '1 (primary 57)', '', 52), G(16534, '狂喜之心', '1', '', 76)],
      timer='20 s in combat; client counts LilyTimer (p4, cap 20000) itself', wire='p6 Lily, p4 LilyTimer (rules send 0)', engine='whm.kit.json generationSeconds 20 in-combat (Kit.cs 283-299)'),
    E('bloodLily', '血百合', dict(level=74, trait=309), dict(fixed=3), gains=[G(16531, '安慰之心', '+1', '', 74), G(16534, '狂喜之心', '+1', '', 76)],
      costs=[G(16535, '苦難之心', '3 (primary 56)', '', 74)], wire='p7'),
    E('freecure', '療傷效果提高 (status 155)', dict(level=32, trait=25), dict(fixed=1), gains=[G(120, '療傷', '15 %', '', 32)],
      costs=[G(135, '中療傷', 'next Cure II free', 'proc 155', 32)], timer='15 s', wire='Status 155', engine='not in engine data (no proc)'),
])

# ---------------------------------------------------------------- PGL / MNK
JOBS['PGL/MNK'] = dict(classJobs=[2, 20], hud=dict(PGL=True, MNK=True), elements=[
    E('forms', '魔猿/盜龍/猛虎身形 (status 107/108/109)', dict(level=1, action=53), dict(fixed=1),
      gains=[G(53, '連擊', '盜龍身形 30 s', '', 1), G(74, '雙龍腳', '盜龍身形', '', 50), G(62, '破壞神衝', '盜龍身形', '', 26),
             G(54, '正拳', '猛虎身形', 'requires 盜龍 (secondary 32:108)', 4), G(61, '雙掌打', '猛虎身形', 'requires 盜龍', 18),
             G(16473, '四面腳', '猛虎', 'requires 盜龍', 45), G(56, '崩拳', '魔猿身形', 'requires 猛虎 (32:109)', 6), G(66, '破碎拳', '魔猿', 'requires 猛虎', 30),
             G(70, '地烈勁', '魔猿', 'requires 猛虎', 30), G(4262, '演武', '無相身形 2513', '', 52), G(69, '震腳', '3 stacks status 110, 20 s, 2 charges, in combat', '', 50)],
      timer='30 s each', wire='Statuses 107/108/109 (registered by the MNK gauge class); NOT gauge bytes',
      engine='pugilist-starter.json applyStatus monk_form WITHOUT sourceStatusId -> Program.cs EmitStatuses 2684-2685 never sends them'),
    E('chakra', '鬥氣', dict(level=15, action=36940), dict(fixed=5),
      gains=[G(36940, '鐵山鬥氣', '+1 (GCD-locked ability); out of combat 5 at once', '', 15), G(36941, '空鳴鬥氣', 'same', '', 40),
             G(36942, '陰陽鬥氣', 'same', '', 54), G(None, 'weaponskill crit', '+1 at 80 %', 'T160 (MNK)', 38)],
      costs=[G(25761, '鐵山靠', '5 (primary 28), requires combat', '', 15), G(25763, '空鳴拳', '5', '', 40), G(3547, '陰陽鬥氣斬', '5', '', 54)],
      wire='p2 Chakra', engine='not modelled (no ability, no resource)'),
    E('fury', '盜龍功力/猛虎功力/魔猿功力', dict(level=18, action=61), dict(raptor=1, coeurl=2, opo=1),
      gains=[G(61, '雙掌打', '盜龍功力 1', '', 18), G(66, '破碎拳', '猛虎功力 2', '', 30), G(74, '雙龍腳', '魔猿功力 1 (in 魔猿身形)', '', 50)],
      costs=[G(54, '正拳', '-1, +200 potency', '', 18), G(56, '崩拳', '-1, +150', '', 30), G(53, '連擊', '-1, +200', '', 50)],
      wire='T1 names them 功力; gauge byte p6 "BeastChakraStacks" (lane MEASURED reader, packing REF/unknown) - verify', engine='not modelled (assumedZeroGauges)'),
    E('beastChakra/nadi', '脈輪 / 陰陽', dict(level=60, trait=433, quest=67567), dict(fixed=3), tier='T1', note='above 50'),
])

# ---------------------------------------------------------------- LNC / DRG
JOBS['LNC/DRG'] = dict(classJobs=[4, 22], hud=dict(LNC=False, DRG=True), elements=[
    E('powerSurge', '龍槍 (status)', dict(level=18, action=87), dict(fixed=1), gains=[G(87, '開膛槍', '30 s +10 %', 'combo', 18)], timer='30 s',
      engine='lancer-starter.json comboApplyStatus power_surge WITHOUT sourceStatusId (not sent)'),
    E('lifeOfTheDragon', '蒼天龍血 (status 736? / gauge)', dict(level=60, action=3555, quest=67231), dict(fixed=1),
      gains=[G(3555, '武神槍', '20 s, +10 % damage', '', 60)], wire='p2 LotdTimer, p4 LotdState; Status 736 carries loop VFX dk10ht_drg0c', engine='not modelled'),
    E('firstmindsFocus', '天龍點睛 resource', dict(level=90, trait=508), dict(fixed=2), note='above 60'),
])

# ---------------------------------------------------------------- ARC / BRD
JOBS['ARC/BRD'] = dict(classJobs=[5, 23], hud=dict(ARC=False, BRD=True), elements=[
    E('hawksEye', '鷹眼 (status 3861 per engine)', dict(level=2, trait=17), dict(fixed=1),
      gains=[G(97, '強力射擊', '20 %', '', 2), G(106, '連珠箭', '20 %', '', 25)], costs=[G(98, '直線射擊', 'consumed (primary 102)', '', 2), G(36974, '廣域群射', 'consumed', '', 25)],
      timer='30 s', wire='status', engine='Casting.cs 256-259 HawksEye; in ActorStatuses (CombatWorld.cs 360) but Program.cs EmitStatuses does not read it -> not sent'),
    E('ragingStrikes', '猛者強擊 (status 125)', dict(level=4, action=101), dict(fixed=1), timer='20 s', engine='Casting.cs 444-448; not sent'),
    E('song', '歌 (statuses 2217 / 2218 / 2216)', dict(level=30, action=114, quest=66621), dict(fixed=1),
      gains=[G(114, '賢者的敘事謠', '45 s', 'requires combat', 30), G(116, '軍神的讚美歌', '45 s', '', 40), G(3559, '放浪神的小步舞曲', '45 s', '', 52)],
      timer='45 s; client SongTimer p2 u16 + SongFlags p9', wire='p2/p9 + statuses', engine='BardSong.cs; song in ActorStatuses only (not sent); gauge p2/p9 sent 0'),
    E('repertoire', '詩心', dict(level=30, action=114), dict(ballad='effect only (Bloodletter recast -7.5 s)', paeon=4, minuet=3),
      gains=[G(114, '賢者的敘事謠', '80 % per tick: Bloodletter/Rain of Death recast -7.5 s (no stack)', '', 30),
             G(116, '軍神的讚美歌', '80 %: +1 stack, max 4, -4 % speed per stack', '', 40), G(3559, '放浪神的小步舞曲', '80 %: +1, max 3', '', 52)],
      costs=[G(7404, '完美音調', '1-3 (primary 32 value 1)', 'requires Minuet', 52)], wire='p6 Repertoire',
      engine='brd.kit.json repertoire unlock 52 max 3, Minuet only; Paeon stacks not modelled; not reset on song switch (BardSong.cs 22-43)'),
    E('soulVoice', '魂之聲', dict(level=80, trait=287), dict(fixed=100), note='above 60'),
])

# ---------------------------------------------------------------- ROG / NIN
JOBS['ROG/NIN'] = dict(classJobs=[29, 30], hud=dict(ROG=False, NIN=True), elements=[
    E('mudra', '結印 (status 496)', dict(level=30, action=2259), dict(fixed=3),
      gains=[G(2259, '天之印', 'mudra 6 s, 2 charges (20 s)', '', 30), G(2261, '地之印', '', '', 35), G(2263, '人之印', '', '', 45)],
      costs=[G(2260, '忍術', 'consumes 496 (primary 10:496 = client requires status)', '', 30)], wire='Status 496 (+param = sequence, unknown)', engine='not modelled'),
    E('kazematoi', '風纏', dict(level=54, action=3563, quest=67221), dict(fixed=5),
      gains=[G(3563, '強甲破點突', '+2 on combo', '', 54)], costs=[G(2255, '旋風刃', '-1, +100 potency', '', 54)], wire='p4 Kazematoi', engine='not modelled'),
    E('ninki', '忍氣', dict(level=62, trait=165), dict(fixed=100), note='above 60'),
])

# ---------------------------------------------------------------- ACN / SMN
JOBS['ACN/SMN'] = dict(classJobs=[26, 27], hud=dict(ACN=True, SMN=True), elements=[
    E('aetherflow', '以太超流', dict(level=10, action=16508), dict(granted=2, cap=3, capSource='T1 Status 304 MaxStacks=3 (INFERRED equal to gauge cap); tooltips silent; reader mask &3'),
      gains=[G(16508, '吸取能量', '2', '', 10), G(16510, '能量抽取', '2', '', 52)], costs=[G(181, '潰爛爆發', '1 (primary 30)', '', 10), G(3578, '痛苦火光', '1', '', 40)],
      wire='p9 bits0-1', engine='acn/smn.kit.json max 3 (taken from SCH row: implementation_choice)'),
    E('attunement', '寶石之輝 / 乙太 (火2 土4 風4)', dict(level=6, action=25800), dict(fire=2, earth=4, wind=4),
      gains=[G(25800, '乙太蓄能', 'ruby/topaz/emerald ready (Lv6/15/22 traits 466/467)', 'requires combat + carbuncle', 6),
             G(25802, '紅寶石召喚', 'fire attunement 2, 30 s', 'primary 71:1', 6), G(25803, '黃寶石召喚', 'earth 4', '', 15), G(25804, '綠寶石召喚', 'wind 4', '', 22)],
      costs=[G(25883, '寶石耀', '-1 attunement', '', 6), G(25884, '寶石輝', '-1', '', 26)], wire='p4 AttunementTimer, p8 Attunement, p9 flags',
      engine='not modelled (no summons, no gemshine)'),
    E('carbuncle', '卡邦庫爾 pet', dict(level=2, action=25798), dict(fixed=1), engine='not modelled'),
])

# ---------------------------------------------------------------- SCH
JOBS['SCH'] = dict(classJobs=[28], hud=dict(SCH=True), elements=[
    E('aetherflow', '以太超流', dict(level=45, action=166), dict(fixed=3),
      gains=[G(166, '乙太超流', 'max (3) + 20 % MP, requires combat', '', 45), G(3587, '轉化', 'max', '', 60)],
      costs=[G(167, '吸取能量', '1', '', 45), G(189, '生命活性法', '1', '', 45), G(188, '野戰治療陣', '1', '', 50), G(3583, '不屈不撓之策', '1', '', 52)],
      wire='p2 Aetherflow', engine='sch.kit.json max 3 Lv45; only lustrate (189) costs it in data; 167/188/3583/3587 absent'),
    E('faerieGauge', '異想乙太', dict(level=70, action=7437), dict(fixed=100),
      gains=[G(167, '吸取能量', '+10 (text in Lv70+ bracket)', '', 70)], note='above 60', wire='p3'),
    E('fairy', '小仙女 (status 1222 lights element 2)', dict(level=4, action=17215), dict(fixed=1), engine='not modelled'),
])

doc = dict(schema='lane-gauge-audit/gauge-rules/1', generatedBy='work/lane-gauge-audit/tools/build_gauge_rules.py',
           sources=['T1 data/jobs/generated/<job>/{actions,traits,statuses}.json (TC 7.3 text)', 'work/lane-gauges/{stages,costtype_actions,gauge_wire}.json',
                    'engine refs: src/Reimagined.Combat (line numbers 2026-12-08; another agent edits src/)'],
           tiers=dict(T1='local TC tooltip/trait text', T2='official job guide', T3='community'),
           jobs=JOBS)
with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
    json.dump(doc, fh, ensure_ascii=False, indent=1)
print('wrote', OUT, sum(len(j['elements']) for j in JOBS.values()), 'elements')
