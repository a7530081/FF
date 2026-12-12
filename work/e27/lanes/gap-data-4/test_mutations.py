import json,shutil,sys,importlib.util
from pathlib import Path
SRC=Path(sys.argv[1]); WORK=Path(sys.argv[2]); REPO='D:/Download/remake'
spec=importlib.util.spec_from_file_location('chk',SRC/'check_gap_data_4.py'); chk=importlib.util.module_from_spec(spec); spec.loader.exec_module(chk)
sh=chk.Sheets(REPO)
def run(name,qid,fn):
    d=WORK/name
    if d.exists(): shutil.rmtree(d)
    shutil.copytree(SRC,d)
    p=d/(f'{qid}.json' if qid else 'register.json'); o=json.load(open(p,encoding='utf-8')); fn(o); json.dump(o,open(p,'w',encoding='utf-8'),ensure_ascii=False)
    errs,_=chk.check(d,REPO,sh)
    print(('PASS' if errs else 'FAIL'),name,len(errs),errs[:1])
def it(o,seq,aid):
    s=[s for s in o['steps'] if s['seq']==seq][0]; return [i for i in s['interactions'] if i['actorId']==aid][0]
def m1(o): i=it(o,5,1010618); i['headScene']=24; i['playPlan'][0]['scene']=24
def m2(o): it(o,5,1002310)['actorName']='可可比格'
def m3(o): it(o,4,1006203)['startsQuestBattle']['questBattleId']=14
def m4(o): it(o,4,1010218)['e27Basis']['branch']='SEQ_4/ACTOR6'
def m5(o): o['gates']=[]
def m6(o): o['name']='X'
def m7(o): [s for s in o['steps'] if s['seq']==1][0]['interactions'][0]['headScene']=99
def m8(o): it(o,3,1002998)['e27Basis']['expect'][0]['qb']=58
def m9(o): it(o,5,1008277)['e27Basis']['expect'][0]['speaker']='KUPTAKAPA'
def m10(o): o['selection']['slice_ids'][0]=65611
def m11(o): o['open'][0]['candidates']['724'].append(650)
def m12(o): o['capabilities']=['cutscene']; o['gates']=[]
def m13(o): it(o,3,1002646)['playPlan'].append({'scene':19,'playAfter':11,'when':None})
run('headscene',65751,m1); run('name',65888,m2); run('qbid',69398,m3); run('branch',65680,m4)
run('gates',65751,m5); run('qname',66005,m6); run('unlogged',66260,m7); run('expectqb',66260,m8)
run('speaker',66726,m9); run('selection',None,m10); run('candidate',None,m11); run('opened',66005,m12); run('conflict',66005,m13)
