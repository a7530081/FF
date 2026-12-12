"""Build default-off observation contracts from the local TC native Quest table for one expansion."""
import argparse
from collections import Counter
from pathlib import Path
import importlib.util
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

CODEX=Path(__file__).resolve().parents[2]
ROOT=CODEX.parents[1]
HW=CODEX/'hw-base'
G=['git','-c','safe.directory='+ROOT.as_posix()]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
def read(p):return json.loads(p.read_bytes())
def write(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
def check_patches(base,paths,dest):
    with TemporaryDirectory(dir=dest) as td:
        repo=Path(td)/'independent'
        subprocess.run(G+['clone','--quiet','--shared','--no-checkout',ROOT,repo],check=True)
        g=G+['-C',str(repo)]
        head=subprocess.check_output(g+['rev-parse',base]).decode().strip()
        subprocess.run(g+['read-tree',head],check=True)
        for p in paths:subprocess.run(g+['apply','--cached',p],check=True)
        return head
def collect(q,native,col,reader):
    n=q['id']; d=read(ROOT/f'data/story/quests/quests/{n}.json')
    params,listeners=reader.native(native,col)
    assert d['questParams']==params
    todos=[]
    for t in d['objectives']['todos']:
        k=t['index'];val=lambda f:native[col[f'TodoParams[{k}].'+f]]
        assert [v for i in range(8) if (v:=val(f'ToDoLocation[{i}]'))]==t['levels'] and val('ToDoCompleteSeq')==t['completesSeq'] and val('ToDoQty')==t['qty']
        todos.append(dict(index=k,seq=t['completesSeq'],qty=t['qty'],levels=t['levels'],target=t['targets'],placements=[reader.placement(p) for p in t.get('levelDetails',[]) if p]))
    scenes=ROOT/f'data/story/scenes/{n}.json';lua=read(scenes) if scenes.exists() else {}
    anchors={}
    for s in lua.get('scenes',[]):
        for k in {x['kind'] for x in s['steps']} & {'quest_offer','quest_accepted','quest_reward','quest_completed','trade','cutscene','yes_no_battle','move','menu'}:anchors.setdefault(k,[]).append(s['scene'])
    return dict(id=n,previous=q['previous'],join=q['previousJoin'],params=params,listeners=listeners,todos=todos,sceneAnchors=anchors,
                duties=[dict(cfc=b['cfcId'],territory=b['territoryId']) for b in d['content']['instanceContent']],
                questBattles=[dict(id=b['questBattleId'],territories=b['territoryIds']) for b in d['content']['questBattles']])
def possible(row):
    for r in row['records']:
        key=row['ability']
        e=dict(quest=row['quest'],session='synthetic-selfcheck')
        if key=='scene-order':e.update(natural=True,scene=r['candidates'][0],role=r['role'])
        elif key=='data':e.update(completed=r['previous'])
        elif key in ('eobj','event-npc') and r['placements']:
            p=r['placements'][0];e.update(seq=r['seq'],base=p['base'],placement=p['level'],territory=p['territory'])
        elif key in ('event-enemy','kill-binding') and r['enemyPlacements']:
            e.update(seq=r['seq'],base=r['bases'][0],placement=r['enemyPlacements'][0],territory=r['territories'][0],deathTrace='D')
        elif key=='kill-k2':e.update(seq=r['seq'],actor=r['talk'][0],base=r['enemy'][0],deathTrace='D',talkTrace='T')
        elif key in ('quest-battle','instance-duty') and r['territories'] and (key!='instance-duty' or r['sequences']):
            e.update(content=r['content'],territory=r['territories'][0],seq=r.get('sequences',[0])[0],outcome='victory')
        else:continue
        yield e
def main(tag,base):
    exp=CODEX/(tag+'-base');out=exp/'abilities';out.mkdir(exist_ok=True)
    route=read(exp/'routes/main.json')
    native=load('native_quest_reader',HW/'abilities/audit.py'); builder=load('ability_rules',HW/'03-abilities/build.py')
    ids={q['id'] for q in route}; rs,cols,header=native.header_fields(ids);assert set(rs)==ids
    rows={q['id']:builder.rules(collect(q,rs[q['id']],cols,native)) for q in route}
    code=(HW/'03-abilities/observation.py').read_text(encoding='utf-8-sig'); env={};exec(compile(code,'<rule>','exec'),env)
    suite=[];manifest=[]
    for i,k in enumerate(builder.LAYERS,1):
        target=f'tools/{tag}-quest-observations/'
        doc=[dict(quest=n,ability=k,enabled=False,records=items[k]) for n,items in rows.items()]
        text=builder.add(target+k+'.json',json.dumps(doc,ensure_ascii=False,separators=(',',':')))
        if i==1:text=builder.add(target+'observation.py',code)+text
        p=out/f'{i:02}-{k}.patch';p.write_text(text,encoding='utf8',newline='\n');suite.append(p)
        pos=0
        for r in doc:
            assert env['observe'](r,dict(quest=r['quest'],session='t')) is None
            for e in possible(r):
                active=dict(r,enabled=True)
                assert env['observe'](active,e) and env['observe'](active,dict(e,quest=-1)) is None
                pos+=1
        manifest.append(dict(ability=k,surveyed=len(ids),candidates=[r['quest'] for r in doc if r['records']],positiveReplays=pos,patch=p.name))
    head=check_patches(base,suite,out)
    write(out/'verification.json',dict(base=head,nativeQuestHeader=header,verifiedNativeScriptAndTodo=True,checks=manifest))
    (out/'README.md').write_text(f'# 十項能力逐站盤點\n\n{len(ids)} 個主線任務的腳本參數、ToDo 數量、序列與 Level 逐欄對繁中 Quest 原生表。十層依檔名順序重播；第一層附純規則，每列預設關閉。verification.json 逐能力列候選任務及實際可執行的正例數。零正例表示仍需權威證據。\n\n場景需自然觸發與回傳；任務物件與限定 NPC 需同區同實例；擊殺需原生敵人擺位；K2 需分別觀察擊殺與交談；動畫不能當玩家表情。任務戰鬥需結果與區域，副本另須專屬勝利序列。資料層核對直接前置的 all／any。規則只回覆觀察是否符合原生條件，未接上正式推進。\n',encoding='utf8')
    print(tag,len(ids),[(r['ability'],len(r['candidates']),r['positiveReplays']) for r in manifest])
if __name__=='__main__':main(*sys.argv[1:])
