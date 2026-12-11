import gzip,json,collections,sys,csv
sys.path.insert(0,'tools/job_audit')
from pathlib import Path
import local_excel
OUT=Path('work/lane-batch2-prep/out'); (OUT/'proposed').mkdir(parents=True,exist_ok=True)
P='work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/stats_monster_hp_context_groups_community.jsonl.gz'
F=set(range(128,157))|{180}
rows=[json.loads(l) for l in gzip.open(P,'rt',encoding='utf8')]
cnt=collections.defaultdict(collections.Counter)
for r in rows:
    if r['fate_id']=='0' and int(r['territory_id']) in F and 1<=int(r['level'])<=50:
        cnt[int(r['level'])][int(r['observed_hp_max'])]+=1
base={};src={};nobs={};prev=None
for L in range(1,51):
    c=cnt[L]; cand=[(n,v) for v,n in c.items() if prev is None or 0.9*prev<=v<=1.4*prev]
    if cand: n,v=max(cand); base[L]=v; src[L]='mode'; nobs[L]=n
    else: base[L]=round(prev*1.04); src[L]='interpolated'; nobs[L]=0
    prev=base[L]
g={L:base[L]/base[1] for L in base}
lh=json.load(open('data/original-client/level-health.json',encoding='utf8')); mod=lh['classJobHpModifier']
def php(job,L): return max(1000,round(10*(12+6.625*(L-1))*mod[job]/100))
live1={'THM':10.6,'CNJ':12.7,'GLA':12.2,'PGL':12.0,'ACN':10.1,'MRD':8.9,'ARC':9.6}
HP1=1350
# kit growth (starter-loadout, offline measured THM/CNJ/GLA cumulative damage at 15 s): max of the three roles' ratio to Lv1
def kitroles(L):
    thm=(1080 if L<20 else 1188 if L<35 else 1034 if L<40 else 1222)/1080
    cnj=(840 if L<20 else 924 if L<40 else 1092)/840
    return thm,cnj,1.0
def kit(L): return round(max(kitroles(L)),2)
c=HP1/base[1]
def hp(L,rank=1): return int(round(c*base[L]*kit(L)*rank/10.0))*10
def shape(cl,L):
    thm,cnj,gla=kitroles(L)
    return {'THM':thm,'CNJ':cnj,'GLA':gla,'PGL':gla,'MRD':gla,'ACN':thm,'ARC':gla}[cl]
def kill(cl,Lp,Lm):  # seconds, rank 1; damage per player level Lp scaled by g(Lp)
    dps=(1111/live1[cl])*shape(cl,Lp)*g[min(Lp,50)]
    return hp(Lm)/dps
LV=[1,5,10,15,20,30,40,50]
# strike rules
def D(L): return 12+6.625*(L-1)
def strike_old(L): return 0.6*D(L)
def strike_new(L): return min(0.6*D(L),0.04*max(1000,10*D(L)))
def loss(cl,L,n,strike):
    k=kill(cl,L,L); return 0.86*strike(L)*k*n*(n+1)/2/4.8/php(cl,L)
# EXP: preserve pre-v2 (v1 HP) hourly EXP of the same level, overhead O between kills
O=7.0
v1=collections.defaultdict(list)
for r in csv.DictReader(open('work/e19/pacing/measure/kill-times-before-after.tsv',encoding='utf8'),delimiter='\t'):
    L=int(r['level'])
    if L<=50 and r['v1KillS'] not in('','∞'): v1[L].append(float(r['v1KillS']))
v1k={L:sum(v)/len(v) for L,v in v1.items()}
def avgk(L): return sum(kill(cl,L,L) for cl in live1)/7
expP={L:min(20*L,round(40*(avgk(L)+O)/(v1k[L]+O))) for L in range(1,51)}
def gap(Lm,Lp): return max(0.0,min(1.3,1+0.1*(Lm-Lp)))
# write JSON proposal
prop=dict(schema='original-client-monster-hp-v3',rule='original-front-monster-hp-v3',tier='implementation_choice (shape: observation_cluster)',
 status='PROPOSAL, not loaded by any code; produced offline by work/lane-batch2-prep/tools/hp_v3_final.py',
 formula='maxHp(Lm,rank)=round10(c*base(Lm)*kit(Lm)*rank); damage by an actor against an enemy that carries a Level = potency damage * g(min(actor.PermanentLevel,50)); g(L)=base(L)/base(1)',
 c=round(c,4),
 maxHpByLevel=[dict(level=L,maxHp=hp(L),baseObserved=base[L],baseSource=src[L],g=round(g[L],4),kitFactor=kit(L)) for L in range(1,51)],
 rankMultipliers={'ordinary':1,'observed-x2':2,'observed-x5':5,'observed-x9':9},
 expPerKillAtLevel={str(L):expP[L] for L in range(1,51)},expGap='clamp(1+0.1*(monsterLevel-playerLevel),0,1.3)')
json.dump(prop,open(OUT/'proposed/monster-hp-v3.json','w',encoding='utf8'),ensure_ascii=False,indent=1)
# markdown
def t(head,rows): return '\n'.join(['| '+' | '.join(head)+' |','|'+'---|'*len(head)]+['| '+' | '.join(str(x) for x in r)+' |' for r in rows])
md=[]
A=md.append
A(f'''# Monster HP rule v3 (proposal) - original-front-monster-hp-v3

Offline proposal, 2026-12-08. Nothing here was run in the game or the server; no `src/`, `data/` or `tests/` file was edited. Generator: `work/lane-batch2-prep/tools/hp_v3_final.py`; machine copy `work/lane-batch2-prep/out/proposed/monster-hp-v3.json` (same `maxHpByLevel` shape as `data/original-client/monster-hp-v2.json`, plus `baseObserved`, `g`, `kitFactor`). Evidence tiers: `observation_cluster` (community Mappy, not TC-validated), `MEASURED` (our own live/offline numbers), `INFERRED`, `implementation_choice`.

## 1. Why v2 cannot do what the owner wants

* `FieldMonsterHpTable` v2 is a table by monster level, but it is the **15 s x at-level starter-loadout DPS** of THM/CNJ/GLA, and that DPS is nearly level-independent: damage in `CombatWorld.DamageEnemy` is potency x `WeaponMultiplier` (1 + 0.01 x (weapon power - 8)), with no level term (`AutoAttack.cs:52`, `Casting.cs:280`, `CombatWorld.cs:49`). So v2 HP is flat 1111 / 1154 / 1223 and a Lv35 player needs about 14 s for a Lv1 monster (Lv1 and Lv19 monsters both have 1111 HP).
* Real monsters have a clean HP curve by level (below), so HP is a property of the monster. To make both "Lv35 kills Lv1 instantly" and "Lv1 needs 10-20 s for Lv1" true, the *attacker's damage must grow with its level* in the original way. v3 therefore changes both sides, but only for enemies that carry a level (ordinary field placements); quest battles, dungeons and job trials keep their v1 HP and unscaled damage.

## 2. Evidence for monster HP by level (tiered)

Source: `work/world-evidence-pack/.../tables/stats_monster_hp_context_groups_community.jsonl.gz` (4,281 context groups, Mappy live observations, `runtime_ready: false`, no sample counts or patch stamps; the same source the project already used for Lv1 44 / Lv5 91 / Lv10 192). Used only for ARR open fields and cities (territory 128-156, 180), FATE id 0, level 1-50.

* Ordinary monsters sit on one value per level (Lv2 51, Lv3 59, Lv4 68, Lv5 91 ...), so the curve is deterministic by level. Extraction rule: per level the most frequent value among those between 0.9x and 1.4x of the previous level's base. (First draft used 1.02x and wrongly dropped Lv20 413 and Lv40 1601; real dips are kept.) Levels with no cluster would be interpolated; all 50 levels have an observed mode.
* Rank clusters: other values at the same level are exact multiples of the base: x2, x5 (344 observations, e.g. Lv35 6100 = 5 x 1220 in 43 groups), x9-x10 (about 45) and a few huge outliers (bosses / notorious monsters, >90x). These are the `rankMultipliers` (observation tier). BNpcBase join: no column is a clean predictor. `BNpcBase.Column12 == 4` holds for 30 of 37 x5 bases and for 0 of 292 ordinary (x1) bases (7 x5 bases have 0); x2 and x9 have no predictor. So rank is carried per BNpcName/level as `observed HP / base(level)` rounded to 1/2/5/9 where the placement has an observed value (`spawns/*.json` `hp` rows already hold it; code location below), and `Column12==4 -> x5` is only an INFERRED fallback. Gap recorded: no sheet column named Rank was identified; no per-monster HP exists in any TC sheet (docs/gap-ledger.md N05).
* Not used: deep-dungeon HP (mode-limited), FATE HP, level > 50.

## 3. The rule

```
base(L)      = observed ordinary max HP of level L (table 4, observation_cluster; 44 at Lv1 ... 2589 at Lv50)
g(L)         = base(L) / base(1)                      (1.00 at Lv1, 27.7 at Lv35, 58.8 at Lv50; Lv>50 uses 50)
kit(L)       = interim kit-growth factor (1.0 for Lv1-19, 1.10 for 20-39, 1.30 from 40; MEASURED, starter loadout, see 6)
c            = 1350 / 44 = 30.68                      (implementation_choice, section 5: all seven starters kill >= 10.8 s at Lv1)
maxHp(Lm,r)  = round10( c * base(Lm) * kit(Lm) * rank )         rank in {{1,2,5,9}}
damage dealt = potency damage * g(min(actor.PermanentLevel,50))   only against an enemy whose definition has Level > 0
```

At level the two g factors cancel, so the at-level kill time equals `1350 / (class DPS at Lv1)` independent of level (times kit/shape residual): 10-20 s for every class. A Lv35 attacker on a Lv1 monster: time x 1/27.7 (about 0.5 s). A Lv1 attacker on a Lv10 monster (g 4.4): x4.4 (about 55 s) and on a Lv35 monster about 6 min (effectively "do not"), as in the original. No clamps are needed; if the owner wants a floor, clamp the multiplier g(Lp) at the monster side to >= 0.05.

Damage numbers shown to the client for ordinary field monsters grow with level (about 80 at Lv1, thousands at Lv50). The client shows monster HP as a bar, so this is only visible in damage popups; healing and player HP are unchanged (incoming monster damage is dealt with in section 7).

## 4. Table, levels 1-50

{t(['Lv','observed base','source','g','HP ordinary','x2','x5','kit'],[[L,base[L],src[L]+(' n='+str(nobs[L]) if src[L]=='mode' else ''),round(g[L],2),hp(L),hp(L,2),hp(L,5),kit(L)] for L in range(1,51)])}

## 5. Expected kill times (seconds, ordinary rank, at-level, solo, per starting class)

Calibration: the seven live Lv1 medians (docs/original-client-play.md E19 table) give DPS1 = 1111 / median: THM {1111/10.6:.0f}, CNJ {1111/12.7:.0f}, GLA {1111/12.2:.0f}, PGL {1111/12.0:.0f}, ACN {1111/10.1:.0f}, MRD {1111/8.9:.0f}, ARC {1111/9.6:.0f} HP/s. HP 1350 is the smallest round value that puts the fastest class (MRD) at 10.8 s (>= 10 s) and keeps the slowest (CNJ) at 15.4 s (< 20 s). Growth by level uses the offline measured starter-loadout damage curves of THM (ACN proxy), CNJ and GLA (PGL, MRD, ARC proxies); PGL/MRD/ACN/ARC growth is NOT measured and LNC/ROG are absent (the pacing tool `PacingChecks.Roles` has only THM, CNJ, GLA). This is an estimate, labelled as such.

{t(['class']+['Lv%d'%L for L in LV],[[cl]+['%.1f'%kill(cl,L,L) for L in LV] for cl in live1])}

Open discrepancies (not hidden): (a) offline THM kill at Lv1 is 17.0 s but live median 10.6 s; the live number is first player Effect to DEATH (cast start and approach excluded), the offline number starts at targeting 16 m away, so about 6 s is lead time, which explains CNJ (19.0 vs 12.7) but GLA (12.5 vs 12.2) shows the lead is class dependent; the slope is therefore taken from live medians. (b) The sustained-DPS estimator I tried from `data/jobs/*-starter.json` potencies was not usable (THM kit is not in the starter files; ACN oGCD handling produced 439 HP/s), so I did not derive per-class growth from job data; full-kit growth is the real unknown: the E19 note says a full-kit Lv50 THM kills a 1111 HP dummy in about 7 s (about 2.2x the starter loadout). With `kit` as above a full-kit Lv50 THM would kill at roughly {kill('THM',50,50)/2.2:.1f} s; whether that is acceptable is an owner decision, and the fix is to measure the full kit (test 3 below) and replace `kit(L)`.

Cross-level (THM, 1350-based, rank 1), seconds, rows = attacker level, columns = monster level:

{t(['attacker']+['mob Lv%d'%m for m in (1,5,10,20,35,50)],[['Lv%d'%a]+['%.1f'%kill('THM',a,m) for m in (1,5,10,20,35,50)] for a in (1,5,10,20,35,50)])}

## 6. kit(L) basis

`work/e19/pacing/measure/pacing-table.tsv` columns THM@15s / CNJ@15s / GLA@15s: THM 1080 (Lv1-19), 1188 (20-34), 1034 (35-39), 1222 (40+); CNJ 840 / 924 / 1092; GLA 1350 flat. `kit(L)` = max over the roles of the ratio to Lv1 = 1.0 / 1.10 / 1.30 (the Lv35-39 dip of THM is the BLM transition artefact, ignored by taking the max). It exists so that at-level kill time stays flat; replace with the 7-role measured table when the harness is extended.

## 7. Incoming damage and multi-monster pulls (THM risk)

Facts (code): only `FieldWorld.OriginalSpawns.cs` uses the 0.6 x `Damage(L)` strike (`OriginalFrontStrike`); `FieldWorld.QuestSpawns.cs:42` and `FieldWorld.cs:207` use the full-strength `Strike(level)` (1.0 x). Strike interval 4.8 s (1.8 s telegraph + 3.0 s recovery). Player HP is 1000 for Lv1-14 (floor) and grows 6.625 x 10 per level, so the strike share climbs from 0.7 % (Lv1) to about 4.3 % (Lv10) and 6 % (Lv15, THM 1050 HP) and the pinch is Lv10-20.

Model (analytic, calibrated: with the v2 data THM Lv10, 3 monsters, measured loss 81.3 % vs model 94 % x 0.86 factor), loss of max HP when n monsters are pulled and killed one after another at at-level time k: `0.86 x strike x k x n(n+1)/2 / 4.8 / playerHP`.

Proposal (implementation_choice, rule `original-front-monster-damage-v2`): **strike = min(0.6 x Damage(L), 0.04 x max(1000, 10 x Damage(L)))** applied to all three placement paths (a hit never exceeds 4 % of the at-level reference HP). This equals today's 0.6 below Lv7 and 0.4 x Damage from Lv7 up.

Loss of max HP, pull of 2 / 3 monsters, today (0.6 x) -> proposal:

{t(['class (n2/n3)']+['Lv%d'%L for L in LV],[[cl]+['%.0f%%/%.0f%% -> %.0f%%/%.0f%%'%(100*loss(cl,L,2,strike_old),100*loss(cl,L,3,strike_old),100*loss(cl,L,2,strike_new),100*loss(cl,L,3,strike_new)) for L in LV] for cl in ('THM','CNJ','GLA','PGL','MRD','ACN','ARC')])}

Reading: with v3 HP and today's strike a 3-pull costs a THM about 80-90 % at Lv10-15 (death risk, consistent with the measured Lv15 down); the proposal brings a 3-pull to about 55-66 % (PGL 78 % at Lv40+, the weakest), a 2-pull to about 20-33 %, a solo fight to about 10 %. PGL, GLA and ARC at Lv40+ stay the tightest; 0.03 instead of 0.04 gives about 45-58 %. Companions/AI are not modelled. Healers (CNJ) have no escape either; if the owner wants pulls of 3 to be safe for casters, lower 0.04 to 0.03.

## 8. EXP per kill

Facts: kill EXP is `FieldMonsterRules.CareerExperience = 40` (career) and `RunExperience = 32` (run), flat for every level and independent of the player's level (`FieldWorld.cs:1500-1501`, `Program.cs:2155` rule string "career-xp: ... 40 per kill"). Level up needs `100 x level` (`RunService.CareerExperienceToNext`). Quest EXP is `ExpFactor/1000 x CareerExperienceToNext(level)` (`RunService.Quests.cs:120`) and is not changed by this proposal; it adds on top of grinding and shortens time per level.

Source status: there is no TC or evidence-pack table of ordinary-monster EXP (research-sources.md says field-monster EXP is `implementation_choice`; docs/gap-ledger Q08). `ParamGrow` Column0 is ExpToNext (Lv1 300, Lv2 450, Lv50 421000; first two match the commonly quoted ARR values, the rest only the sheet) but the project's progression uses `100 x level`, so it is not usable as an anchor without changing every level threshold. Other ParamGrow columns were not identified and are not used. **So "original expectation" cannot be derived**; the proposal restores what the owner experienced before v2, which is the only measured reference.

Proposal (implementation_choice, rule `original-front-exp-v3`): keep the pre-v2 hourly EXP at every level. `expPerKill(Lm) = round(40 x (killV3(Lm) + 7 s) / (killV1(Lm) + 7 s))` where killV1 is the measured pre-v2 kill time (`kill-times-before-after.tsv`, mean of THM/CNJ/GLA) and 7 s is an assumed walk/target overhead between kills (assumption, not measured). Capped at 20 x level EXP per kill (never fewer than 5 kills per level; the uncapped pace-preserving value at Lv1 is 99, i.e. one kill per level, which is not sensible). Result: Lv1 {expP[1]}, Lv5 {expP[5]}, Lv10 {expP[10]}, Lv20 {expP[20]}, Lv30 {expP[30]}, Lv40 {expP[40]}, Lv50 {expP[50]}. The pre-v2 pace was about 4.4 EXP/s at Lv1 and about 1.4 EXP/s at Lv50; the 8x drop the owner saw is a Lv1-5 effect (kill time 1.5-2 s to 12 s); at Lv35+ v1 and v2 kill times were already equal. Per-level time in minutes = `100 x L / expPerKill x (kill + 7) / 60`; Lv10 about {100*10/expP[10]*(avgk(10)+7)/60:.1f} min, Lv30 about {100*30/expP[30]*(avgk(30)+7)/60:.1f} min, Lv50 about {100*50/expP[50]*(avgk(50)+7)/60:.1f} min of pure grinding, before quest EXP. High levels stay slow because the pre-v2 pace was slow there; a single `expScale` in the rule file is the knob if the owner wants faster (EXP per kill scales linearly).

Level gap (implementation_choice): `expGap = clamp(1 + 0.1 x (monsterLevel - playerLevel), 0, 1.3)` applied to career EXP, keyed on the **monster's** level against the receiving member's job level; a Lv1 mob gives nothing to a Lv11 character and 1.3x for a monster 3 or more levels above. (Needed so the level curve above cannot be farmed with an over-levelled character.) Run EXP (in-run, 32) is left unchanged.

## 9. Exact code locations to change (for the owner's code lane)

1. `src/Reimagined.Combat/Contracts.cs:34` `EnemyDefinition`: add trailing parameter `int Level = 0` (0 = no level scaling, keeps every dungeon, quest battle and job trial unchanged).
2. `src/Reimagined.Combat/CombatWorld.cs:397` `DamageEnemy`: after `damage = Math.Max(0, damage)`, `if (enemy.Definition.Level > 0) damage = (int)Math.Round(damage * LevelPower.G(actor.PermanentLevel))`. New small static `LevelPower` (table from `monster-hp-v3.json`, loaded the way `FieldMonsterHpTable` is). Ability damage from DoTs (`Enemies.cs:18`, `Kit.cs:275`) goes through `DamageEnemy`, so it is covered. Check `TimeToKill.cs` (uses the same samples) needs no change.
3. `src/Reimagined.Server/FieldMonsterHp.cs`: new `FieldMonsterHpTable` v3 (`Rule`, `RelativePath = data/original-client/monster-hp-v3.json`, rows 1-50, clamp beyond 50) with `Health(level, rank)` and `G(level)`; keep v2 reading for fallback.
4. `src/Reimagined.Server/FieldWorld.cs:44-49` `FieldHealth/HealthRule`; `FieldWorld.OriginalSpawns.cs:62-70` (here `observedHp[level]` is available: `rank = Round(observed / base(level))` snapped to 1/2/5/9, and fall back to 1) and `Level: level` into the `EnemyDefinition`/`known with {{ ... }}` template; same `Level:` in `FieldWorld.QuestSpawns.cs:42` and `FieldWorld.cs:207` (the conversion-cache baseline path; reviewed field-hunt definitions that keep their own HP stay unscaled).
5. `FieldWorld.QuestBattle.cs:207-211`: unchanged (v1 HP, Level 0) - state it in the rule file `scope`.
6. Incoming damage: `FieldWorld.cs:56-67` add `FieldMonsterRules.StrikeV2(level)` = the min() above, use it in all three paths (`OriginalFrontStrike`, `Strike` call sites at `QuestSpawns.cs:42`, `FieldWorld.cs:207`).
7. EXP: `FieldWorld.cs:1493-1501` `Reward`: replace the constant 40 by `FieldMonsterRules.CareerExperienceFor(m.Spawn.Level, memberJobLevel)` using table `expPerKillAtLevel` and `expGap`; the member job level comes from `runs.GetCharacter(owner,id)` (CharacterView) or `RunService.PermanentLevel`. Update the rule string at `src/Reimagined.OriginalFront/Program.cs:2155` and `docs/original-client-play.md` E19.
8. Data: add `data/original-client/monster-hp-v3.json` from `work/lane-batch2-prep/out/proposed/monster-hp-v3.json`.

## 10. Tests to add (offline engineering checks; real play remains the acceptance)

1. `tests/Reimagined.Server.Checks/PacingChecks.cs`: extend `Roles` from THM/CNJ/GLA to all seven starters plus LNC and ROG; `Measure` writes a per-class, per-level damage table, and a **check that at-level kill time of every class is in [10.5, 20] s at levels 1,5,10,15,20,30,40,50** (the v2 check only covers THM/CNJ/GLA at Lv5/10) with both starter loadout and full kit (granted class-quest abilities) so `kit(L)` can be replaced by measured values.
2. Level-gap checks in the same file: Lv35 THM vs a Lv1 placement dies in < 2 s; Lv1 THM vs a Lv1 placement 10-20 s; Lv10 vs Lv10 10-20 s; Lv1 vs Lv10 > 40 s; a quest battle enemy (Level 0) is unaffected by attacker level (same HP and kill time at Lv1 and Lv35).
3. `FieldMonsterHpTable` unit check: 50 rows, rank multiplication, `Health(60)` clamps to Lv50, `G(1) == 1`.
4. Pull-survival check (extends the `survival-pulls` study): n = 1/2/3 at Lv5/10/15/20/50 for THM, CNJ, GLA with strike v2; assert solo loss <= 15 %, pull of 2 survives, pull of 3 survives (> 0 HP, record min HP %) for every class at every level and the minimum is logged; log the matrix to `work/e19/pacing/`.
5. EXP check: after N at-level kills a character levels in the number of kills implied by the table; a monster 11 levels below gives 0; `Program.cs:2155` string matches the rule.
6. Real-play acceptance (owner click list, E19 item 5): at-level kill 10-20 s for each of the seven starters at Lv1, and again at Lv10 and Lv20 after `setlevel`; a Lv35 character killing Lv1 monsters; damage popups checked for readability at Lv50.

## 11. Unknowns recorded

Per-class growth of PGL/MRD/ACN/ARC/LNC/ROG and full-kit growth (section 5); the THM live-vs-offline gap; per-monster rank without a sheet column (section 2); pre-v2 pace is the only EXP anchor; overhead of 7 s between kills is an assumption; community HP is Mappy-observed, not TC-verified.
''')
Path(OUT/'hp-v3.md').write_text('\n'.join(md),encoding='utf-8')
print('ok',hp(1),hp(20),hp(50),expP[1],expP[10],expP[50],c)
print({cl:round(kill(cl,1,1),1) for cl in live1}, [round(kill('THM',a,1),2) for a in (10,35,50)])
