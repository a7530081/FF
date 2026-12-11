import sys,json,re,collections
sys.path.insert(0,'tools/job_audit')
from pathlib import Path
import local_excel as L
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
bn=L.read_sheet(R,'BNpcName',None,source_columns={0}).rows
en=json.load(open('work/world-evidence-pack/v2/research_missing_rules/drops/FFXIVGachaSpreadsheet/source/website/static/sheets/bNpcNames.json',encoding='utf-8'))
enidx=collections.defaultdict(list)
for k,v in en.items():
    n=(v.get('En') or '').strip().lower()
    if n: enidx[n].append(int(k))
cont=L.read_sheet(R,'AOZContent',None).rows
br=L.read_sheet(R,'AOZContentBriefingBNpc',None).rows
cfc=L.read_sheet(R,'ContentFinderCondition',None).rows
score=L.read_sheet(R,'AOZScore',None)
def dec(h):
    b=bytes.fromhex(h); b=re.sub(rb'\x02[^\x03]*\x03',b'',b); return b.decode('utf-8','replace')
cfcid={}
for i,r in cfc.items():
    if str(r['Column43']).startswith('aoz'): cfcid[int(r['Column43'][3:])]=i
# EN data from ConsoleGamesWiki Masked_Carnivale (T3)
E={1:("All's Well That Starts Well",["Arena Slime","Arena Dullahan"]),2:("Much Ado About Pudding",["Arena Pudding","Arena Marshmallow","Arena Bavarois","Arena Gelato","Arena Flan","Arena Licorice"]),3:("Waiting for Golem",["Zipacna"]),4:("Gentlemen Prefer Swords",["Arena Bat","Arena Wolf","Kreios"]),5:("The Threepenny Turtles",["Brotherly Gil Turtle"]),6:("Eye Society",["Catoblepas","Mandragora","Arena Eye"]),7:("A Chorus Slime",["Ice Sprite","Lava Slime","Gladiatorial Node"]),8:("Bomb-edy of Errors",["Arena Snoll","Arena Bomb","Progenitrix","Cherry Bomb"]),9:("To Kill a Mockingslime",["Guimauve"]),10:("A Little Knight Music",["Crom Dubh"]),11:("Some Like It Excruciatingly Hot",["Arena Gas Bomb"]),12:("The Plant-om of the Opera",["Arena Roselet","Hydnora"]),13:("Beauty and a Beast",["Arena Haagenti","Arena Vodoriga","Carmilla"]),14:("Blobs in the Woods",["Arena Jam"]),15:("The Me Nobody Nodes",["Bestial Node"]),16:("Sunset Bull-evard",["Arena Cyclops","Tikbalang"]),17:("The Sword of Music",["Right Claw","Left Claw","Kreios"]),18:("Midsummer Night's Explosion",["Arena Manticore","Firesand Keg"]),19:("On a Clear Day You Can Smell Forever",["Reflective Rebekkah"]),20:("Miss Typhon",["Typhon","Ultros"]),21:("Chimera on a Hot Tin Roof",["Arena Imp","Apademak"]),22:("Here Comes the Boom",["Arena Grenade","The Forefather"]),23:("Behemoths and Broomsticks",["Kronprinz Behemoth"]),24:("Amazing Technicolor Pit Fiends",["Arena Viking","Arena Magus","Arena Scribe","Epilogi"]),25:("Dirty Rotten Azulmagia",["Azulmagia"]),26:("Papa Mia",["Arena Mirrorknight","Papa Humbaba"]),27:("Lock up Your Snorters",["Typhon"]),28:("Dangerous When Dead",["Durinn"]),29:("Red, Fraught, and Blue",["Shikigami of the Pyre","Shikigami of the Undertow"]),30:("The Catch of the Siegfried",["Siegfried"]),31:("Anything Gogo's",["Gogo, Master of Mimicry"]),32:("A Golden Opportunity",["Goldor"])}
briefing_ids={r['Column0'] for i,r in br.items() if i and r['Column0']}
stages=[]
for s in range(1,33):
    c=cont[s]; cid=cfcid[s]; r=cfc[cid]
    mons=[]
    for m in E[s][1]:
        ids=enidx.get(m.lower(),[])
        mons.append({'en':m,'bnpcNameIds':[{'id':i,'tcName':bn.get(i,{}).get('Column0'),'inCarnivaleBriefing':i in briefing_ids} for i in ids[:6]]})
    stages.append({'stage':s,'contentFinderConditionId':cid,'tcName':r['Column0'],'enName':E[s][0],'territoryType':796,'instanceContentId':35000+s,
      'levelSync':r['Column66'],'unlockQuestId':r['Column46'] or None,
      'rewardFirstClear':{'gil':c['Column0'],'alliedSeals':c['Column1'],'poeticsTomestones':c['Column2']},
      'standardTimeSec':c['Column4'],'idealTimeSec':c['Column5'],'aozContentRawC3_C18':{k:c[k] for k in ['Column3']+['Column%d'%i for i in range(6,19)]},
      'enemiesEN_T3':mons,'tiers':{'tcName/rewards/times/levelSync/unlock':'T1','enemies':'T3 (EN names resolved to BNpcName ids by Global EN name equality)','AOZContent c6..c8':'unresolved index columns; do not read as enemy rows'}})
brief=[]
for i,r in br.items():
    if i==0: continue
    brief.append({'row':i,'bnpcNameId':r['Column0'],'tcName':bn.get(r['Column0'],{}).get('Column0'),'iconA':r['Column1'],'iconB':r['Column2'],'sizeOrRankC3':r['Column3'],'aspectModifiersC4_C13':[r['Column%d'%k] for k in range(4,14)],'flagsC14_C24':[r['Column%d'%k] for k in range(14,25)]})
bonus=[]
for i,r in score.rows.items():
    if i==0: continue
    bonus.append({'id':i,'tcName':dec(r['Column0RawHex']),'conditionTC':dec(r['Column1RawHex']),'points':r['Column2'],'listedBeforeStage':bool(r['Column3'])})
# Blue Mage Log
rep=L.read_sheet(R,'AOZReport',None).rows
duties=json.load(open('data/original-client/catalogue/duties.json',encoding='utf-8'))['duties']
dmap={d['id']:d for d in duties}
log=[]
for i,r in rep.items():
    if i==0 or r['Column2']<0 and r['Column1']==0 and r['Column0']==0: continue
    d=dmap.get(r['Column0'],{})
    log.append({'row':i,'cfcId':r['Column0'],'tcName':d.get('name'),'typeCodeC1':r['Column1'],'logIndexC2':r['Column2'],'isLogEntry':r['Column2']>=0,'dutyClass':d.get('dutyClass'),'contentTypeTC':d.get('contentTypeNameTC'),'expansion':d.get('expansionName'),'classJobLevelRequired':d.get('classJobLevelRequired'),'levelSync':d.get('levelSync')})
wk=L.read_sheet(R,'AOZWeeklyReward',None).rows; rr=L.read_sheet(R,'AOZReportReward',None).rows
out={'schema':'blu-carnivale/1','generated':'2026-12-08','entry':{'territoryType':796,'territoryTC':'天青鬥場','npcLuaTC':'CtsEtcAozEntrance (T1 game_script/custom/005/ctsetcaozentrance_00558)','celestiumAttendantNote':'ConsoleGamesWiki: Celestium Attendant, Ul\'dah Steps of Thal (T3)','menu':['挑戰假面狂歡 (OpenAozContentBriefing)','詢問有關假面狂歡','取消'],'jobRule':'script checks GetClassJob == BLU (JOB_CHECK_BLUE) before OpenAozContentBriefing (T1)','soloRule':'T1 system text: 假面狂歡是青魔道士單人進行的任務; max 3 acts (階段); first clear gives Gil, 同盟徽章, 亞拉戈神典石'},
 'unlock':{'carnivaleGateQuest':{'id':68734,'tcName':'第二代藍色假面','evidence':'unlockParam UNLOCK_IMAGE_CONTENTS 695 (T1); guide page says needs this quest and BLU Lv50 (T2)'},'stages26to30':{'id':69272,'tcName':'真正的齊格弗里德','evidence':'CFC col46 (T1)'},'stage31':{'id':69529,'tcName':'模仿師格格','evidence':'CFC col46 (T1)'},'stage32':{'id':70313,'tcName':'黃金鬥士的誕生','evidence':'CFC col46 (T1)'},'stages1to25':'no CFC unlock quest; gated by the entrance menu (T1 + T3)'},
 'stages':stages,'briefingBNpcRows':brief,'scoreBonuses':bonus,
 'weeklyTargets':{'rewardRowsAOZWeeklyReward':{i:{'gil':r['Column0'],'alliedSeals':r['Column1'],'poetics':r['Column2']} for i,r in wk.items() if i},'noteINF':'rows 1-3 = Carnivale novice/moderate/advanced; rows 4-9 = Blue Mage Log weekly(silver)/prime(gold) per expansion tier (matches T3 3000/200/150 and 10000/400/300)','rotation':'20-week rotation, reset Tuesday 08:00 GMT (T3 + T1 Lua text: weekly update time)'},
 'blueMageLog':{'unlock':{'questId':69272,'tcName':'真正的齊格弗里德','unlockParam':'UNLOCK_AOZ_REPORT 845 (T1)','alsoNeeds':'learn Frog Legs (T3; Frog Legs AozActionTransient c3 = 69272, T1)'},'rules':'BLU-only parties (undersized/unrestricted party off) T3; Lua: 請勿解除人數限制 (T1)','rewardRowsAOZReportReward':{i:{'firstClear':{'gil':r['Column0'],'alliedSeals':r['Column1'],'poetics':r['Column2']},'repeat':{'gil':r['Column3'],'alliedSeals':r['Column4'],'poetics':r['Column5']}} for i,r in rr.items() if i},'entries':log,'entryCount':sum(1 for e in log if e['isLogEntry'])}}
json.dump(out,open('work/lane-blu/carnivale.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(len(stages),len(brief),len(bonus),out['blueMageLog']['entryCount'])
unres=[(s['stage'],m['en']) for s in stages for m in s['enemiesEN_T3'] if not m['bnpcNameIds']]
print(unres)
import collections as C
print(C.Counter(e['typeCodeC1'] for e in log if e['isLogEntry']), C.Counter(e['dutyClass'] for e in log if e['isLogEntry']))
