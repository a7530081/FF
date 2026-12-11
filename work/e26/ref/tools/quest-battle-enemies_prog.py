import sys,io,json
sys.path.insert(0,'D:/Download/remake/work/e26/ref/tools'); sys.path.insert(0,'D:/Download/remake/work/quest-data')
import importlib
m=importlib.import_module('quest-battle-enemies_ref')
import common as C
out=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
bb=C.rd('BNpcBase')
for b in (1591,1592,1593,2043):
    r=bb.get(b,{}); out.write('TC BNpcBase %d: %s\n'%(b,{k:r.get(k) for k in ('ModelChara','BNpcCustomize','NpcEquip','Battalion','Scale') if k in r} or list(r.keys())[:12]))
R='D:/Download/remake/'
for i,o in m.rows('modules/enemies/data/legacy_quest_programs.jsonl.gz'):
    qb=o['quest_battle_id']
    out.write('\n== QB%d quests=%s file=%s keys=%s\n'%(qb,o['quest_ids'],o['source']['file'].split('/')[-1],[k for k in o.keys()]))
    out.write(' setup=%s\n enter=%s\n'%(json.dumps(o.get('on_player_setup'))[:200],json.dumps({k:v for k,v in (o.get('on_enter') or {}).items() if k!='source_sha256'})[:400]))
    out.write(' commence: %s\n'%[(c.get('op'),c.get('symbol'),c.get('role')) for c in o.get('on_commence',[]) if c.get('op')=='spawn'])
    for k in o:
        if k.startswith('on_update') or k in('rules','update_rules','on_complete','on_duty_complete','success','fail'):
            out.write(' %s: %s\n'%(k,json.dumps(o[k],ensure_ascii=False)[:1500]))
    d=json.load(open(R+'data/original-client/quest-battles/%d.json'%qb,encoding='utf-8'))
    ap=d.get('adaptedProposal') or {}
    out.write(' PROJECT waves: %s\n start=%s entry=%s resultSeq=%s\n'%([(w['wave'],w['members'],w['trigger']) for w in ap.get('waves') or []],ap.get('start'),((d.get('entry') or {}).get('questSequence'),((d.get('entry') or {}).get('actor') or {}).get('id')),d.get('resultSequence')))
out.flush()
