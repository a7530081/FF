import sys,re,json
sys.path.insert(0,'D:/Download/remake/work/lane-rotations/derive/lb-pets')
from _h import *
a=sheet('Action',True).rows; t=sheet('ActionTransient').rows
st=sheet('Status').rows
def act(i,job=0):
    r=a.get(i)
    if not r: return dict(actionId=i,missing=True)
    tx=S.text(t[i]['Column0RawHex'],job,100).replace('\n',' | ').strip(' |') if i in t else None
    return dict(actionId=i,nameTC=r['Name'] or None,tooltipTC=tx or None,category=r['ActionCategory'],classJob=r['ClassJob'],classJobLevel=r['ClassJobLevel'],castSec=r['Cast100ms']/10,recastSec=r['Recast100ms']/10,rangeM=r['Range'],effectRangeM=r['EffectRange'],castType=r['CastType'],
        playerAction=r['IsPlayerAction'],pvp=r['IsPvP'])
def acts(ids,job=0): return [act(i,job) for i in ids]
petsheet=sheet('Pet').rows
def petrow(i):
    r=petsheet[i]
    return dict(petRow=i,nameTC=r['Column0'] or None,actionSlotsCol1to8_T1=[r['Column%d'%c] for c in range(1,9)],commandPetActionIdsCol9to14_T1=[r['Column%d'%c] for c in range(9,15)],col15=r['Column15'],flags16to18=[r['Column16'],r['Column17'],r['Column18']])
# raw tables
pa=sheet('PetAction').rows
petaction=[dict(rowId=i,nameTC=r['Column0'] or None,descriptionTC=r['Column1'] or None,icon=r['Column2'],actionId=r['Column3'] or None,petGroup=r['Column4'],flags=[r['Column5'],r['Column6'],r['Column7']]) for i,r in sorted(pa.items())]
pm=sheet('PetMirage').rows
petmirage=[]
for i,r in sorted(pm.items()):
    vals=[r['Column%d'%c] for c in range(1,61)]
    ids=[v for v in vals if isinstance(v,int) and v in a and a[v]['Name'] and v>100]
    petmirage.append(dict(rowId=i,nameTC=r['Column0'] or None,actionIdsReferenced=sorted(set(ids)),col62=r['Column62'],note='columns 1..60 repeat (actionId, timeline, timeline, ?) groups; Column62 INF = ModelChara/pet model row'))
PETS={i:petrow(i) for i in sorted(petsheet) if petsheet[i]['Column0'] or any(petsheet[i]['Column%d'%c] for c in range(1,9))}
M=[]
def mech(**k): M.append(k)
UK='UNKNOWN'
CLIENT_COMMON=dict(known=['Pet entity is a BattleNpc with SubKind 2 (MEASURED in docs/original-client-e3.md: NpcSpawn subkind +0x82, pet/owner skip only for subkind 2; owner id at +0x54). Chocobo uses a different subkind (unverified, ClientStructs 404 here).','PartyList entry has a pet entity id field at 0x3c (e3 doc: E6 wrote actor id twice, now INVALID) '],
  unknown=['pet hotbar/pet command bar S2C/C2S packets and the PetAction usage message (opcodes not recorded anywhere in docs/ or work/)','how the client attaches pet actions to the pet bar (PetAction sheet columns 3..8 and Pet columns 9..14 give the ids; wire unknown)','pet HP/gauge synchronisation (UpdateHpMpTp vs a pet-specific packet)','pet model/animation: Pet.Column? / PetMirage.Column62 are INF model rows; presentation unverified'])
mech(id='smn-carbuncle',job='SMN/ACN',name='卡邦庫爾 (Carbuncle)',kind='permanent summoned pet, auto',
  entities=[PETS[23],PETS[24],PETS[25],PETS[26],PETS[34],PETS[40],PETS[44]],
  playerActions=acts([25798,25799,25800],27),
  petActions=acts([25841,25842,25843,25844,25845],27),
  command='25798 卡邦庫爾召喚 (cast 1.5 s, recast 2.5 s, Lv2) summons; 25799 守護之光 is a player action that orders the pet; otherwise automatic: pet follows owner (PetAction 2 跟隨) and attacks owner target in the gem summons only. Pet row 23 commands PetAction ids 1,2,3 (回收,跟隨,移動), 5,6,7 (截擊,等待指示,自主戰鬥) (T1 col9..14).',
  duration='permanent until 回收/death/zone; temporarily withdrawn while a demi-primal/egi is out (tooltip 25802: 之前召喚出的卡邦庫爾會被暫時回收，並在顯現時間結束後再次出現).',
  gaugeInteraction='Aetherflow (乙太超流) separate; gem-summon unlock statuses 紅寶石/黃寶石/綠寶石的奧秘 granted by 乙太蓄能 25800 and 龍神附體 etc.; Carbuncle must be "同行狀態" for 25799/25800/gem summons.',
  clientNeeds=CLIENT_COMMON,
  aiRule='Lv2+: if Carbuncle absent out of combat or after death (also after zone change) -> 25798. In combat, never recast unless dead/withdrawn (cast 1.5 s). 25799 守護之光 (shield 20% max HP, 30 s, 2 stacks, recast 60 s): use as pre-pull/when tank damage incoming on the SMN itself; party mitigation role only the owner. Cast 25798 before pull.',
  unknowns=['Carbuncle auto-attack/behaviour actions (25842 has no name/text; Ruby/Topaz/Emerald glow 25843-25845 are the pet halves of the gem summons)','Carbuncle HP/stats','exact PetAction column meaning (INF only)'])
mech(id='smn-gem-summons',job='SMN',name='寶石召喚 (Ruby/Topaz/Emerald summon) and Egis (伊弗利特/泰坦/迦樓羅-艾基)',kind='instant pet animation tied to player action',
  entities=[PETS[27],PETS[28],PETS[29],PETS[30],PETS[31],PETS[32],PETS[24],PETS[25],PETS[26]],
  playerActions=acts([25802,25803,25804,25805,25806,25807,25838,25839,25840,25823,25824,25825,25832,25833,25834,25835,25883,25884,25800,25822,36990],27),
  petActions=acts([25846,25847,25848,25849,25850,25851,25852,25853,25854,25843,25844,25845],27),
  command='Each summon action itself plays the pet attack (player action text carries the potency, e.g. 25802 紅寶石召喚 400, 25805 火神召喚 地獄火焰 600 fan, 25806 土神召喚 大地之怒 600 circle, 25838 火神召喚II 800). Attunement is a status (火屬性乙太2階/土屬性乙太4階/風屬性乙太4階 30 s); gem actions 寶石耀/寶石輝 then become 紅寶石之儀... etc. Pet-side action ids are Pet rows 27-32 col3/col4 (25846.. 25854) with no local tooltip (tooltip belongs to the player action).',
  duration='attunement 30 s (T1 text). Egi is a transient visual entity during the animation (INF).',
  gaugeInteraction='Aetherflow stacks (乙太超流, max 3) feed 潰爛爆發 181 / 壞死爆發 36990; 乙太蓄能 25800 grants three 奧秘 flags; each summon consumes its 奧秘; 深紅旋風預備/螺旋氣流預備 etc. after Lv86/90 summons.',
  clientNeeds=CLIENT_COMMON,
  aiRule='Automatic by owned level: after 乙太蓄能/龍神附體 flags: summon Ruby->Topaz->Emerald (or Ifrit/Titan/Garuda when owned: Lv30/35/45; II versions Lv90) in the order the existing rotation lists (docs/auto-rotation-design.md SMN rows) and spend attunement stacks with 寶石耀/輝; follow-ups (深紅旋風 25835 Lv86, 螺旋氣流 Lv90) when the 預備 status exists.',
  unknowns=['2s Egi presentation entity spawn packets','attunement duration/stack statuses ids not enumerated here (Status rows)','Garuda/Titan/Ifrit II unlock levels in the project data (see data/jobs/generated/smn)'])
mech(id='smn-demi-primals',job='SMN',name='亞靈神巴哈姆特 / 亞靈神鳳凰 / 烈日巴哈姆特 (Bahamut, Phoenix, Solar Bahamut)',kind='timed summoned pet (15 s), partly auto + owner command',
  entities=[PETS[10],PETS[14],PETS[46],PETS[12],PETS[20]],
  playerActions=acts([7427,7429,25831,16516,36992,36998,25822,3581,16514,16515,25830,16517,36990],27),
  petActions=acts([7428,7449,16519,16518,36993,36999,16517],27),
  command='Pet auto-attacks owner target every GCD-ish: Bahamut 真龍波 7428 (150, auto) ; Phoenix 赤焰 16519 (150) + 不死鳥之翼 16517 on appearance (HoT 100 pot / 21 s, Lv80); Solar Bahamut 光芒 36993 (160). Owner commands the special: 龍神迸發 7429 -> 死亡輪迴 7449 (1300 AoE, -50% other targets); 鳳凰迸發 16516 -> 天啟 16518 (1300 fire AoE); 烈日龍神迸發 36998 -> 眾生離絕 36999 (1500). Phoenix also grants 靈泉之炎/煉獄之炎/蘇生之炎 to the owner.',
  duration='顯現時間 15 s (T1 text for 7427, 25831, 36992); cooldown 60 s each (recast 600 in sheet, shared single slot with 龍神附體 3581).',
  gaugeInteraction='Aetherflow independent; entering demi phase grants all three 奧秘 flags; owner abilities change (大毀滅->星極脈衝 etc). Solar form adds 日光普照預備 30 s.',
  clientNeeds=CLIENT_COMMON,
  aiRule='龍神附體/召喚 (60 s CD) used on cooldown when in combat on a target worth >= 15 s of fight; command special (7429/16516/36998, 20 s CD) immediately after summon (AoE value higher with multiple targets); Pet 12/20 rows (PvP, potency 8000/12000) are NOT for PvE.',
  unknowns=['alternation order Bahamut -> Phoenix -> Solar Bahamut (wiki order, not read locally)','pet actions as separate damage events vs owner events (potency is applied as the pet'+"'"+'s attack, scaling uses owner stats: INF)'])
mech(id='sch-fairy',job='SCH',name='朝日小仙女 / 夕月小仙女 (Eos/Selene), 熾天使 (Seraph)',kind='permanent pet (fairy) + timed pet (Seraph 22 s), owner commands',
  entities=[PETS[6],PETS[7],PETS[15],PETS[21]],
  playerActions=acts([17215,16537,16538,7437,7869,16543,3587,16545,16546,37014,37015,37016,166,167,189,188,3583,7434],28),
  petActions=acts([802,803,805,7438,16544,16550,16551,16547,16548],28),
  command='Fairy auto-casts 仙光的擁抱 802 (heal 150) in 截擊 stance on low-HP members; player commands: 仙光的低語 16537 (803 -> 80 HoT/21 s), 異想的幻光 16538 (805: +10% healing, -5% magic dmg 20 s), 乙太契約 7437 (7438 融光 HoT 300; consumes 10 異想乙太 per 3 s, cancels on re-use), 異想的祥光 16543 (16544 heal 320). Seraph (熾天召喚 16545, 22 s, removes fairy, fairy returns after): 天使的低語 16550, 熾天的幻光 16551, 慰藉 16546 command -> 16547 (heal 250 + shield 100%), auto 熾天的幕簾 16548 (heal 150 + shield). 轉化 3587 withdraws the fairy 30 s (no 朝日召喚 cast then). 熾天附體 37014 (Lv100) fairy-gauge-less personal ability.',
  duration='fairy permanent; Seraph 22 s (T1 16545); Dissipation 30 s withdraw; 乙太契約 until cancelled/gauge empty.',
  gaugeInteraction='乙太超流 stacks (3) spent by 生命活性法 189/野戰治療陣 188/不屈不撓之策 3583/深謀遠慮之策 7434 each give 10 異想乙太 (max 100) while fairy/Seraph out; 7437 spends 10 per 3 s tick; 吸取能量 167 also gives 10.',
  clientNeeds=dict(known=CLIENT_COMMON['known']+['SCH gauge wire (JobHud SCH0): FairyGauge u8 @ payload 3, SeraphTimer u16 @4, DismissedFairy @6 (gauge_wire.py; no rules source yet: fairyGauge not in sch.kit.json)'],unknown=CLIENT_COMMON['unknown']),
  aiRule='Out of combat/after death: 朝日召喚 17215 (cast 1.5 s). In combat when fairy present: 7437 乙太契約 on the tank/lowest-HP when 異想乙太 >= 10 and no other HoT; 16537 on cooldown before predicted raid damage; 16538 on cooldown at pull and every 120 s; 16543 when >=3 members < 80%; 熾天召喚 16545 on cooldown (120 s) before a raidwide and use 16546 慰藉 right after the raidwide; 3587 轉化 only in the planned damage/regen window. Never 3587 when Seraph is summoned or 7437 active.',
  unknowns=['Eos autonomous heal threshold (tooltip: 在截擊狀態下，會對HP減少的隊員使用仙光的擁抱; HP threshold unknown)','Selene (夕月, Pet 7) selected by quest/glamour: same actions','statuses 異想乙太 / 異想的融光 ids not enumerated','Pet rows 21 熾天使 (29240/29241 heal 6000/4000 + shield) are PvP/duty variants, not PvE'])
mech(id='mch-rook-queen',job='MCH',name='車型浮游砲塔 (Rook Autoturret) / 后型自走人偶 (Automaton Queen) ; 象型浮游砲塔 (Bishop, legacy)',kind='timed summoned pet, auto-fires; owner may detonate early',
  entities=[PETS[8],PETS[9],PETS[18],PETS[35]],
  playerActions=acts([2864,7415,16501,16502,2872,16500,25788,36981,36982,7414,2876],31),
  petActions=acts([7416,7417,16503,25787,29413],31),
  command='2864 車型浮游砲塔 (Lv40, recast 6 s, needs 50+ battery, 運轉 9 s): auto 齊射 35-70 potency scaled by battery spent; 7415 超檔車型砲塔 command -> 7416 超負荷 160-320 (turret vanishes); auto at timeout. 16501 后型自走人偶 (Lv80, 12 s, needs 50+ battery): Queen auto attacks scaled by battery; 16502 超檔后型人偶 command -> 16503 打樁槍 340-680 (Lv80) / 25787 王室對撞機 390-780 (Lv86); auto at timeout. Rook/Queen share recast with their command; 7417 超負荷象型砲塔 (600 circle) is legacy Bishop.',
  duration='Rook 9 s, Queen 12 s (T1).',
  gaugeInteraction='Battery gauge 電能 0-100 (gained 10/20 by 熱彈/空氣錨/迴轉飛鋸/掘地飛輪/狙擊彈 combos); minimum 50 to summon; ALL battery consumed; power = f(battery spent) so the Queen is not interchangeable with the Rook beyond Lv80 (Lv80: Queen replaces Rook).',
  clientNeeds=dict(known=CLIENT_COMMON['known']+['MCH gauge wire may exist in work/lane-gauges (see gauge_wire.py/gauge-wire.md; battery/heat) - check there; not read in this task'],unknown=CLIENT_COMMON['unknown']+['Queen auto-attack action names/potencies (Arm Punch/Roller Dash style) not found in Action by name search (ClassJob -1/0): UNKNOWN']),
  aiRule='Lv40-79: summon Rook (2864) when battery >=50 and not summoned; spend battery at 100 or just before overcapping (aligned with Wildfire/burst windows); let it timeout (it auto-detonates) rather than 7415 (detonation = free). Lv80+: Queen 16501 at >=50 battery, prefer 80-100 battery for max power; let it time out for auto 打樁槍 at end (the sheet text says auto-execution at expiry).',
  unknowns=['Queen/Rook auto-attack cadence and per-hit potency vs battery curve (T1 gives ranges only: 35-70 per 齊射; 160-320, 340-680, 390-780 for the finishers)','Pet 35 象型浮游砲塔 29413 乙太砲 7500 AoE: duty/PvE-variant, unknown owner'])
mech(id='drk-living-shadow',job='DRK',name='英雄的掠影 (Living Shadow)',kind='timed summoned pet (20 s), fixed script, no owner command',
  entities=[PETS[17],PETS[13]],
  playerActions=acts([16472,25757,36932,3624,16469,16470],32),petActions=[],
  command='掠影示現 16472 (Lv80, recast 120 s, blood gauge cost 50 is INF/T3 knowledge, not in the tooltip; 20 s). Shadow performs a scripted sequence of attacks: tooltip gives potency 420 (its melee hits), 570 for its 暗影使者, 620 for its 掠影的蔑視; owner gets 掠影的蔑視預備 30 s (36932 掠影的蔑視 potency 1000).',
  duration='20 s (T1)',
  gaugeInteraction='Costs the owner 50 blood (暗黑血量 0-100) - INF, not in the tooltip text and leaves the owner able to act; Living Shadow attacks have fixed (non-buffed?) potencies "威力固定" for 暗影使者/掠影的蔑視 only.',
  clientNeeds=CLIENT_COMMON,
  aiRule='On cooldown (120 s) when blood >= 50 and a boss has >20 s left; hold if blood would overcap soon otherwise; stay within Living Shadow burst alignment (use together with Delirium/Salted Earth when available).',
  unknowns=['sequence/cadence of the individual shadow attack actions (names not found in Action sheet under ClassJob -1/0 by name search 暗影使者/掠影; potencies only from the player text)','Pet 17 is the pet row (ModelChara/hotbar none)'])
mech(id='nin-bunshin-doton',job='NIN',name='分身術 (Bunshin) shadow attacks, 殘影鐮鼬 (Phantom Kamaitachi), 土遁之術 (Doton) ground zone, 月影雷獸 (Raiju proc)',kind='pseudo-pet: shadow clone attached to player; Doton = ground DoT zone',
  entities=[PETS[19],PETS[22]],
  playerActions=acts([16493,25774,2270,2267,25777,25778,36958,2260,3566],30),petActions=[],
  command='分身術 16493 (Lv80, recast 90 s, costs 50 忍氣): grants 5 stacks (30 s): after each weaponskill the shadow clone attacks for a fixed potency: melee 160, ranged 160, AoE 80; each shadow hit gives +5 忍氣. Follow-up 殘影鐮鼬 25774 (Lv82, 700 wind AoE 5 m, +10 忍氣) in the 45 s window. Doton 2270: ground zone 80 potency per tick (18 s), enemies inside +40% Vulnerability ("加重"). No owner command for the shadow.',
  duration='Bunshin 30 s / 5 stacks; Phantom Kamaitachi ready 45 s; Doton 18 s',
  gaugeInteraction='忍氣 gauge (0-100): +5 per shadow hit, +10 Kamaitachi; 分身術 costs 50.',
  clientNeeds=CLIENT_COMMON,
  aiRule='Use 分身術 on cooldown when 忍氣 >= 50 (or at pull); weave 殘影鐮鼬 in the 45 s window; Doton only if standing enemy group stays >= 10 s inside the zone (boss positional rules unknown).',
  unknowns=['the Bunshin clone entity is Pet 19/22 (no action ids in Pet row): clone attack action names not found by name search','Doton zone hit cadence in the 7.3 client (T1 only gives potency 80 + duration 18 s)'])
mech(id='ast-earthly-star',job='AST',name='地星 (Earthly Star) / 巨星 (Giant Dominance)',kind='ground entity (pet row 11) detonated by owner',
  entities=[PETS[11]],playerActions=acts([7439,8324,25874,16558],33),petActions=acts([7440,7441],33),
  command='7439 地星 (Lv62, recast 60 s) places it at a ground point and grants 地星主宰 (10 s); at the end it becomes 巨星主宰 (10 s). 8324 星體爆轟 (second press) detonates: 星體爆裂 7440 (205 pot + 540 heal in range) or after growing 星體爆炸 7441 (310 pot + 720 heal) and also auto detonates when 巨星主宰 expires.',
  duration='10 s + 10 s',gaugeInteraction='none (cards separate)',clientNeeds=CLIENT_COMMON,
  aiRule='Place at the group spot (tank/most members within 20 m radius); let it grow (do not press) so it gives the 720 heal at 20 s; press early only in an emergency.',
  unknowns=['placement radius 20 m is from Action EffectRange for 7440/7441 (T1)','entity as Pet row 11 has no model name'])
mech(id='whm-bell',job='WHM',name='禮儀之鈴 (Liturgy of the Bell)',kind='ground entity (pet row 33) + status stacks',
  entities=[PETS[33]],playerActions=acts([25862,28509],24),petActions=acts([25863,25864],24),
  command='25862 禮儀之鈴 (Lv90, recast 180 s) places the bell and gives owner 5 stacks 禮儀之鈴 (20 s). While active, each time the owner is damaged (max once/s) one stack heals nearby (20 m) party for 400 potency. 28509 is the second press (recast 1 s) that detonates early.',
  duration='20 s',gaugeInteraction='none',clientNeeds=CLIENT_COMMON,
  aiRule='Place at tank/party center ahead of tank buster / sustained raid damage; second press only when 5 stacks used or fight ends.',
  unknowns=['whether the bell is stationary in-world (ground entity yes, from Pet 33)','28509 is category? (PvE copy)'])
mech(id='dnc-closed-position',job='DNC',name='閉式舞姿 (Closed Position) / 舞伴 (Dance Partner)',kind='player link, no entity',
  entities=[],playerActions=acts([16006,16003,16191,16192,16015,16011,36984,25792],38),petActions=[],
  command='16006 閉式舞姿 (Lv60) on a chosen ally: owner gets 閉式舞姿, target gets 舞伴; 標準舞步結束 16003/16191/16192, 治療之華爾滋 16015, 進攻之探戈 16011, 結束動作 36984 are mirrored to the partner. Re-press cancels.',
  duration='permanent until recast/death/leave',gaugeInteraction='none',clientNeeds=dict(known=[],unknown=['status ids on the partner (舞伴) and the closed-position status; client display only via status list']),
  aiRule='Pick the partner: highest-damage DPS in the party (melee/ranged) by role order; re-cast after partner death/zone change; Dance partner role in duty: choose the member who is not another DNC (or the DPS best with buffs).',
  unknowns=['best-partner selection formula (original uses personal judgement)'])
mech(id='pct-motifs',job='PCT',name='動物構想/武器構想/風景構想 (Living Muse / Steel Muse / Scenery Muse) and the Portraits (莫古利激流, 馬蒂恩懲罰)',kind='canvas-based pseudo-summons (no persistent entity)',
  entities=[],playerActions=acts([34689,35347,34664,34665,34666,34667,34670,34671,34672,34673,34676,34677,34690,35348,34668,34674,34678,34679,34680,34691,35349,34669,34675,34681,34688],42),petActions=[],
  command='Motifs are cast out of combat (3.0 s cast, 4.0 s recast per T1 Action row) painting a canvas; Muse actions (instant, 2-3 stacks) materialize it: 動物構想 -> 絨球/翅膀/獸爪/尖牙構想 (800 AoE potency each, 3 stacks, 40 s recast per charge); after 絨球+翅膀 -> 莫古利標識 -> 莫古利激流 34676 (1000 line); after all four -> 馬蒂恩標識 -> 馬蒂恩懲罰 34677 (1100 line). 武器構想 -> 重錘構想 -> 重錘敲章/掠刷/拋光 3-hit AoE combo. 風景構想 -> 星空構想: party damage +5% 20 s, 5 繪靈幻景 (shorten cast/recast 25%), enables 天星棱光 34681 (1100 AoE + 400 heal) and 彩虹點滴 34688 reduction.',
  duration='星空構想 20 s; weapon 30 s; creatures instant materialization',gaugeInteraction='canvas state (animal/weapon/landscape), 調色值 (palette gauge), 白色/黑色顏料 (paint), 馬蒂恩/莫古利標識 (portrait tokens), 繪靈幻景 stacks.',
  clientNeeds=dict(known=[],unknown=['PCT job HUD wire not analysed here (canvas flags)','creature entity visuals are effects, not entities (INF; no Pet row)']),
  aiRule='Out of combat: pre-paint all three canvases (weapon, landscape; animal in rotation order). Open with 風景構想->星空構想 at burst, weapon (重錘) in burst, animal muse on cooldown (use charges; keep Mog/Madeen portrait when token reached).',
  unknowns=['canvas ordering rules (original: weapon canvas, creature canvas, landscape canvas) are partly in generated PCT kit'])
mech(id='blu-summon-like',job='BLU',name='BLU spells scan',kind='none found',entities=[],playerActions=[],petActions=[],
  command='Scanned the 130 BLU action rows (data/jobs/generated/blu) with keywords 召喚|分身|寵|卡邦|使魔|傀儡|人偶|同伴|影: only false positives (破防, 驚奇光, 永恆射線, 逆流).',duration='n/a',gaugeInteraction='n/a',clientNeeds=dict(known=[],unknown=[]),aiRule='No pet logic needed for BLU. BLU cannot use limit breaks (ClassJob 36 limit break ids 0,0,0).',unknowns=['BLU spells that spawn adds (e.g. Doom? no)'])
# chocobo
bs=sheet('BuddySkill').rows; ba=sheet('BuddyAction').rows; br=sheet('BuddyRank').rows; bi=sheet('BuddyItem').rows; it=sheet('Item').rows; tr=sheet('Trait').rows; tt=sheet('TraitTransient').rows
tree=[]
for i,r in sorted(bs.items()):
    if i==0: continue
    c0,c1,c2,lvl,isact=r['Column0'],r['Column1'],r['Column2'],r['Column3'],r['Column4']
    if isact:
        tree.append(dict(level=lvl,kind='action',defender=act(c0),attacker=act(c1),healer=act(c2)))
    else:
        f=lambda tid:dict(traitId=tid,nameTC=tr[tid]['Column0'],textTC=tt[tid]['Column0'] if tid in tt else None)
        tree.append(dict(level=lvl,kind='trait',defender=f(c0),attacker=f(c1),healer=f(c2)))
choco=dict(
 id='chocobo-companion',name='陸行鳥搭檔 (Chocobo companion, Buddy)',
 sheets_T1=dict(Buddy='row1: SE_Bt_Etc_ChocoboBuddy01-04 (sound/pose keys, INF)',
   BuddyAction=[dict(rowId=i,nameTC=r['Column0'] or None,descTC=r['Column1'] or None,icon=r['Column2'],textCommandId=r['Column3'],group=r['Column4'],order=r['Column5']) for i,r in ba.items() if i>=2],
   BuddyRank_expToNext=[r['Column0'] for i,r in sorted(br.items())],
   BuddyItemFood=[dict(rowId=i,itemId=r['Column0'],itemNameTC=(it[r['Column0']]['Column0'] if r['Column0'] in it else None),flags=[r['Column1'],r['Column2'],r['Column3'],r['Column4']]) for i,r in sorted(bi.items()) if r['Column0']],
   BuddyEquipRows=len(sheet('BuddyEquip').rows),BuddySkillTree=tree),
 stancesBuddyAction=[ 'row2 離開 (withdraw)','row3 跟隨 (follow)','row4 自由戰術 (Free: uses all skills)','row5 防護戰術 (Defender: skills of 防護 tree)','row6 進攻戰術 (Attacker)','row7 治療戰術 (Healer)'],
 columnMapping_INF='BuddySkill columns 0,1,2 = Defender,Attacker,Healer (verified by tooltips: col0 has enmity/slow/guard/cone, col1 has damage/DoT/stun/cone, col2 has heal/regen/buff/cone-heal); Column3 = tree level 1-10 (= SP cost); Column4 True = active Action, False = passive Trait (ids are Trait rows 71-88, TraitTransient text "搭檔的...提高").',
 rankSkillPoints_T3='ranks 1-10 give +1..+10 SP, 11-16 +10, 17 +11, 18 +12, 19 +13, 20 +14; total 55 SP at rank 10, 115 at 16, 165 at 20; skill cost = its level in SP; skills unlock in order inside each tree (wiki). BuddyRank sheet EXP-to-next: 100(0?),4000,38000,82000.. last 3,620,000 then 0 (T1 matches wiki 4000/38000/294000/1458000/2705000/3620000).',
 summon_T3='Gysahl Greens (36 gil): 30 min per item, each additional item +30 min, max 1 h; timer pauses in town/instance/mounted; death or withdraw needs another item; unlock needs Company Chocobo and level 30 + My Feisty Little Chocobo; companion level matches the player but its rank is 1-20; EXP only from monsters in the open world; ranks 11-20 need Thavnairian Onions.',
 behaviour_T3='Free: attacks first engaged enemy, uses all skills; Defender: auto attack + defender skills; Healer: no auto-attack, Choco Regen on damage, Choco Cure below 75% HP (others wait until 50%), Choco Surge on cooldown; Attacker: weaponskills only. Companions cannot be used in instanced duties (wiki; patch 8.1 will rework).',
 aiRule_INF='Field only. Summon when entering the open field (not in duties). Stance by owner role: healer owner -> Attacker or Free; tank -> Free; DPS -> Healer only if no companion healer, else Free. Treat as 3rd-party pet: auto-engages the owner target; withdraw at duty entry.',
 clientNeeds=dict(known=['BuddyAction text-command ids 214001-214006 (T1 col3) are the /buddy commands: leave, follow, free, defender, attacker, healer','Buddy array in the client: 9 BuddyMember entries (duty helpers / trust / chocobo share it; docs/original-client-route.md line 113); ActorControlSelf 257 mode 2 / 276 (duty helper slot) measured in docs/original-client-e3.md'],
  unknown=['chocobo spawn packet and subkind, pet hotbar commands for stances (no opcode recorded)','how BuddyAction stance selection is sent (C2S opcode)']),
 unknowns=['which skill points the owner spent (project would choose a tree build)','chocobo HP/stat curves per rank','food buff effects and BuddyItem flag meanings (col1 INF food kind 0..7, col2 INF is-standard food, col3 INF favourite flag, col4 INF onion?)','Level of companion in 7.3 vs patch 8.1 rework'])
M.append(choco)
trust=dict(id='trust-duty-support',name='Trust / Duty Support (DawnContent, DawnMember, DawnGrowMember, DawnQuestMember)',
 sheets_T1=dict(DawnMember=dict(rows=len(sheet('DawnMember').rows),columns='Column0 = ClassJob id (INF by distribution: 28 SCH x6, 1 GLA x12, 6 CNJ x12 ...), Column1 = INF level-bucket/variant (0..34)'),
  DawnGrowMember=dict(rows=len(sheet('DawnGrowMember').rows),columns='Column0..7 = 8 quest ids (72621.. series), Column8 = member id (1,2,3,5,6,7,11,12,10,60,41): docs/original-client-e3.md says the client reads class/level for the duty-helper DataId from this sheet (REFERENCE)'),
  DawnQuestMember=dict(rows=len(sheet('DawnQuestMember').rows),columns='Column0 = ENpcResident? id like 1030660, Column1/2 quest ids, Column3.. ordering (INF)'),
  DawnContent=dict(rows=len(sheet('DawnContent').rows),note='67 duties with NPC party availability, 31 duties (28 8-man + 3 24-man) have none (docs/progress.md line 1139); client support uses OpenDutySupportWindow/RegisterDutySupport (ClientTrigger 2653/2654 community) and the DawnContent availability packet (opcode unknown)')),
 behaviour_T3='Standard combo + stronger burst combo, avoid AoE spam; tanks only AoE to pick up initial aggro and do not pull extra; healers and RDM raise in combat, others Phoenix Down after combat; Alisaie uses LB as soon as available, Estinien often; Thancred burst needs other members; level scaling with caps.',
 rule='Project rule (AGENTS.md 2026-12-08): recruited NPC party members follow the same legal skill/rotation rules as the player; absent from the open world; recruited only for content (party-size from the original; deficit filled by AI).',
 clientNeeds=dict(known=['ACS 276 helper slot + ACS 257 Buddy entity measured; party list shows class/level from DataId row (DawnGrowMember INF)'],unknown=['trust AI behaviour in the original is not in local data','LB use by trust NPCs']),
 unknowns=['trust AI (target selection, mechanics dodging) not recorded locally','how Dawn rows map to player-like ClassJob/level for the recruited member'])
M.append(trust)
out=dict(meta=dict(generatedBy='work/lane-rotations/derive/lb-pets/build_pets.py',date='2026-12-08',tiers='T1 local TC sheets (Pet, PetAction, PetMirage, Action, ActionTransient, Buddy*, Dawn*), T3 web (cited in strings), INF inference, REPO repo static',
  webSources=['https://ffxiv.consolegameswiki.com/wiki/Chocobo_Companion','https://ffxiv.consolegameswiki.com/wiki/Trust'],
  columnNotes_INF=dict(Pet='Column0 name; Columns1-8 Action ids (pet-side actions; slot meaning INF: 1/2 auto attacks, 3/4 command specials, 5 extra); Columns9-14 PetAction ids (commands: 1 回收,2 跟隨,3 移動,4 待命,5 截擊,6 等待指示,7 自主戰鬥,8 協助戰鬥); flags16-18 INF',PetAction='Column0 name, Column1 description (verbatim), Column2 icon, Column3 Action id, Column4 pet group (1 Garuda,2 Titan,3 Ifrit,4 Titan-Egi?,5 Garuda?,6 Eos,7 Selene,8 stance,9/10 other: INF), rows 9-39 are pre-6.0 egi/fairy actions (legacy)',PetMirage='Column0 name; columns repeat (actionId, timelines, ...); Column62 model row (INF)')),
 sheetsDump=dict(Pet=PETS,PetAction=petaction,PetMirage=petmirage),mechanics=M)
json.dump(out,open('pets.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(len(M),len(PETS),len(petaction))
