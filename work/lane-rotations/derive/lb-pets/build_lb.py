import sys,re,json
sys.path.insert(0,'D:/Download/remake/work/lane-rotations/derive/lb-pets')
from _h import *
a=sheet('Action',True).rows; t=sheet('ActionTransient').rows
idx=json.load(open('D:/Download/remake/data/jobs/generated/index.json',encoding='utf-8'))
JOBS={j['id']:j for j in idx['jobs']}
def tip(i,job=0):
    if i not in t: return None
    s=S.text(t[i]['Column0RawHex'],job,100).replace('\n',' | ').strip(' |')
    return s or None
def parse(tx):
    p={}
    if not tx: return p
    m=re.search(r'威力：(\d+)',tx); 
    if m:p['potency']=int(m.group(1))
    m=re.search(r'減輕(\d+)%',tx)
    if m:p['damageReductionPct']=int(m.group(1))
    m=re.search(r'持續時間：(\d+)秒',tx)
    if m:p['durationSec']=int(m.group(1))
    m=re.search(r'最大HP的(\d+)%',tx)
    if m:p['healPctMaxHp']=int(m.group(1))
    if '全部HP' in tx:p['healPctMaxHp']=100
    if '復活' in tx:p['revive']=True
    return p
ROLE={197:'tank',198:'tank',199:'tank-LB3-PLD/GLA',4240:'tank-LB3-WAR/MRD',4241:'tank-LB3-DRK',17105:'tank-LB3-GNB',
200:'melee',201:'melee',202:'melee-LB3-MNK/PGL',4242:'melee-LB3-DRG/LNC',4243:'melee-LB3-NIN/ROG',7861:'melee-LB3-SAM',24858:'melee-LB3-RPR',34866:'melee-LB3-VPR',
4238:'phys-ranged',4239:'phys-ranged',4244:'phys-ranged-LB3-BRD/ARC',4245:'phys-ranged-LB3-MCH',17106:'phys-ranged-LB3-DNC',
203:'caster',204:'caster',205:'caster-LB3-BLM/THM',4246:'caster-LB3-SMN/ACN',7862:'caster-LB3-RDM',34867:'caster-LB3-PCT',
206:'healer',207:'healer',208:'healer-LB3-WHM/CNJ',4247:'healer-LB3-SCH',4248:'healer-LB3-AST',24859:'healer-LB3-SGE'}
ENG={197:'Shield Wall',198:'Stronghold',199:'Last Bastion',4240:'Land Waker',4241:'Dark Force',17105:'Gunmetal Soul',200:'Braver',201:'Bladedance',202:'Final Heaven',4242:'Dragonsong Dive',4243:'Chimatsuri',7861:'Doom of the Living',24858:'The End',34866:'World-swallower',4238:'Big Shot',4239:'Desperado',4244:'Sagittarius Arrow',4245:'Satellite Beam',17106:'Crimson Lotus',203:'Skyshard',204:'Starstorm',205:'Meteor',4246:'Teraflare',7862:'Vermilion Scourge',34867:'Chromatic Fantasy',206:'Healing Wind',207:'Breath of the Earth',208:'Pulse of Life',4247:'Angel Feathers',4248:'Astral Stasis',24859:'Techne Makre'}
# T3 wiki overlay (consolegameswiki Limit_Break + per-action pages). animation lock = seconds of lock after the cast completes.
WEB={197:dict(mitigationPct=20,durationSec=10,animLock=1.93),198:dict(mitigationPct=40,durationSec=12,animLock=3.86),199:dict(mitigationPct=80,durationSec=8,animLock=3.86),
4240:dict(mitigationPct=80,durationSec=8),4241:dict(mitigationPct=80,durationSec=8),17105:dict(mitigationPct=80,durationSec=8),
200:dict(animLock=3.86,castSec=2,rel='Braver'),201:dict(animLock=3.86,castSec=3,rel='x2.2 Braver'),202:dict(animLock=3.7,castSec=4.5,rel='x3.5 Braver'),
4242:dict(animLock=3.7,castSec=4.5,rel='350% of Braver',rangeM=8),4243:dict(animLock=3.7,castSec=4.5,rel='350% of Braver',rangeM=8),7861:dict(animLock=3.7,castSec=4.5,rel='3.5x Braver',rangeM=8),24858:dict(animLock=3.7,castSec=4.5,rel='3.5x Braver',rangeM=8),34866:dict(animLock=3.7,castSec=4.5,rel='3.5x Braver',rangeM=8),
4238:dict(animLock=3.1,castSec=2,rel='Big Shot'),4239:dict(animLock=3.1,castSec=3,rel='x2.167 Big Shot'),4244:dict(animLock=3.7,castSec=4.5,rel='x3.5 Big Shot'),4245:dict(animLock=3.7,castSec=4.5,rel='3.5x Big Shot',rangeM=25,note='wiki: line, range 25y, width/radius 30y'),
203:dict(animLock=3.1,castSec=2,radiusM=5),204:dict(animLock=5.1,castSec=3,radiusM=10,rel='x2.167 Skyshard'),205:dict(animLock=8.1,castSec=4.5,radiusM=15,rel='x3.5 Skyshard'),
4246:dict(animLock=8.1,castSec=4.5,radiusM=15,rel='3.5x Skyshard (text: 210% of Braver)'),7862:dict(animLock=8.1,castSec=4.5,radiusM=15,rel='3.5x Skyshard (text: 210% of Braver)'),34867:dict(animLock=8.1,castSec=4.5,radiusM=15,rel='3.5x Skyshard (text: 210% of Braver)'),
206:dict(animLock=2.1,castSec=2,healPct=25),207:dict(animLock=5.1,castSec=2,healPct=60),208:dict(animLock=8.1,castSec=2,healPct=100,revive=True),4247:dict(castSec=2,healPct=100,revive=True,note='wiki page: restores 100% HP incl. dead, 100% MP on revive, no Weakness'),4248:dict(castSec=2,healPct=100,revive=True),24859:dict(castSec=2,healPct=100,revive=True)}
CONFLICTS={198:'sheet duration 15s vs wiki 12s (T1 wins: client is 7.3 TC)',199:'sheet duration 12s vs wiki 8s (T1 wins)',203:'sheet effect radius 8m vs wiki 5y',204:'sheet 10m = wiki 10y (ok)',4245:'sheet range 30 / CastType 4 line vs wiki range 25y',
200:'sheet potency 2400 (absolute) vs wiki relative values only',201:'sheet 5250 = 2.19x of 2400 (matches wiki x2.2)',202:'sheet 9000 = 3.75x of 2400 vs wiki x3.5 (T1 wins)',205:'sheet 6150 = 3.73x of 1650? no: 6150/1650=3.73 vs wiki x3.5 (T1 wins)',204:'sheet 3600 = 2.18x of 1650 (wiki x2.167 ok)'}
rows=[]
for i in sorted(ROLE):
    r=a[i]; jobs=[j['abbr'] for j in JOBS.values() if i in j['limitBreakActionIds']]
    tx=tip(i,JOBS[next(j['id'] for j in JOBS.values() if i in j['limitBreakActionIds'])]['id'])
    rows.append(dict(actionId=i,nameTC=r['Name'],nameEN_T3=ENG.get(i),group=ROLE[i],tier=1 if i in(197,200,203,206,4238) else 2 if i in (198,201,204,207,4239) else 3,
        jobs=jobs,
        sheet_T1=dict(category=r['ActionCategory'],primaryCostType=r['PrimaryCostType'],castSec=r['Cast100ms']/10,recast100ms=r['Recast100ms'],rangeM=r['Range'],effectRangeM=r['EffectRange'],castType=r['CastType'],xAxisModifier=r['XAxisModifier'],
            targetSelf=r['CanTargetSelf'],targetHostile=r['CanTargetHostile'],targetArea=r['TargetArea'],omen=r['Omen'],animationStartRow=r['AnimationStart'],animationEndRow=r['AnimationEnd'],hitTimelineRow=r['ActionTimelineHit'],vfxRow=r['VFX'],icon=r['Icon'],
            classJobLevel=r['ClassJobLevel'],classJobCategory=r['ClassJobCategory']),
        tooltipTC_T1=tx,parsed_T1=parse(tx),tooltipMissing=tx is None,
        web_T3=WEB.get(i),conflicts=CONFLICTS.get(i)))
for x in rows:
    s=x['sheet_T1']
    s['shape']={1:'single-target',2:'circle (ground/self)',4:'line'}.get(s['castType'],'castType%d'%s['castType'])
# fix the wrong conflict string
for x in rows:
    if x['actionId']==205: x['conflicts']='sheet potency 6150 vs wiki x3.5 of Skyshard (sheet 1650 -> x3.73); T1 wins'
    if x['actionId']==202: x['conflicts']='sheet 9000 vs 2400 Braver = x3.75; wiki x3.5; T1 wins'
extra=[dict(actionId=i,nameTC=a[i]['Name'],note=n) for i,n in ((4313,'unnamed LB-cost row, same AnimationEnd 3930 as 4242; no job lists it'),(7801,'unnamed LB-cost row, AnimationEnd 5139 as 7861; no job lists it'),(14843,'冥界恐叫打: ActionCategory 3, PrimaryCostType 11, cast 5.0s, range 100m, recast 15s; no job lists it (monster/duty row?); BLU limitBreakActionIds are 0,0,0'),(25529,'星天開門 duty copy (ClassJob -1, cost value 3)'))]
pvp=[dict(actionId=i,nameTC=a[i]['Name'],classJob=a[i]['ClassJob']) for i,r in a.items() if r['IsPvP'] and r['ActionCategory']==15 and r['PrimaryCostType']==14]
out=dict(
 meta=dict(generatedBy='work/lane-rotations/derive/lb-pets/build_lb.py',date='2026-12-08',tiers='T1=local TC sheet (Action/ActionTransient/ClassJob), T3=web (cited), INF=inference, REPO=repo static',
  webSources=['https://ffxiv.consolegameswiki.com/wiki/Limit_Break','https://ffxiv.consolegameswiki.com/wiki/Land_Waker','https://ffxiv.consolegameswiki.com/wiki/Dragonsong_Dive','https://ffxiv.consolegameswiki.com/wiki/Teraflare','https://ffxiv.consolegameswiki.com/wiki/Trust'],
  sheetNote='ActionTransient text is EMPTY for 4238,4239,4240,4241,4242,4243,4244,4245,4246,4247,4248,7861,7862,17105,17106,24858,24859,34866,34867 (all job LB3s and ranged-physical LB1/LB2/LB3 plus 4238/4239). Their numbers below come from T3 or INF (role LB).',
  classJobColumns='ClassJob columns 28-30 = LB1-3 action ids; verified equal to data/jobs/generated/index.json limitBreakActionIds for all 31 combat jobs. BLU (36) = 0,0,0. All Action rows: ActionCategory 9, PrimaryCostType 11 (limit gauge), PrimaryCostValue 0, Recast 0, ClassJob 0, ClassJobCategory 1.'),
 limitBreaks=rows,jobLimitBreakIds={j['abbr']:j['limitBreakActionIds'] for j in JOBS.values()},nonPlayerOrUnlistedRows=extra,pvpLimitRows_T1=pvp)
json.dump(out,open('D:/Download/remake/work/lane-rotations/derive/lb-pets/_lb_rows.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(len(rows),len(pvp))
for x in rows[:6]+rows[-4:]: print(x['actionId'],x['nameTC'],x['tooltipTC_T1'],x['parsed_T1'])
