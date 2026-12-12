from collections import Counter
from itertools import combinations
from pathlib import Path
import hashlib,json,runpy,subprocess,sys,tempfile
HERE=Path(__file__).resolve().parent
PACK=HERE.parents[1]
ROOT=HERE.parents[5]
sys.path.insert(0,str(ROOT/'work/codex/sb-base/tools'))
from routes import scan,EXD
def require_refusal(action):
    try:action()
    except ValueError:return
    raise AssertionError('expected refusal')
def addition(path,text):
    rows=text.splitlines()
    return f'diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n@@ -0,0 +1,{len(rows)} @@\n'+''.join('+'+r+'\n' for r in rows)
def main():
    npcs={i:dict(fixed=[a for a in v[:5] if a],variable=[a for a in v[5:10] if a],rules=[a for a in v[10:12] if a],regional=v[12]) for i,v in scan('TripleTriad',range(13)) if any(v[:10])}
    sides={i:r for i,r in scan('TripleTriadCardResident',[1,2,3,4]) if i and all(1<=n<=10 for n in r)}
    assert all(card in sides for npc in npcs.values() for card in npc['fixed']+npc['variable'])
    rules={i:dict(name=n,description=t) for i,(n,t) in scan('TripleTriadRule',[0,1]) if i in (2,3,7,8,9,14,15)}
    guide={i:v[0] for i,v in scan('custom/002/CmnGscTripleTriadGuide_00238',[1]) if i in (33,35,38,42,43,56,57,58,68,70,71,81,84,85,86)}
    for i,k in ((57,'所有卡片'),(58,'三張'),(68,'幻卡列表'),(70,'位置順序'),(71,'隨機'),(81,'臨時交換'),(84,'借到'),(86,'選擇5張')):assert k in guide[i]
    packed=dict(npcs=npcs,rules=rules,guide=guide)
    txt=json.dumps(packed,ensure_ascii=False,indent=1)
    patch=HERE/'deal.patch'
    patch.write_text(addition('triple_triad_deal.py',(HERE/'rule.py').read_text('utf-8-sig'))+addition('triple_triad_deal_native.json',txt),encoding='utf8',newline='\n')
    base=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','origin/main']).decode().strip()
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        tree=Path(td)/'copy'
        subprocess.run(['git','clone','--quiet','--local','--shared','--no-checkout',ROOT,tree],check=True)
        subprocess.run(['git','read-tree',base],cwd=tree,check=True)
        for p in (PACK/'rules.patch',HERE.parent/'cards-tickets.patch',patch):
            subprocess.run(['git','apply','--cached','--check',p],cwd=tree,check=True)
            subprocess.run(['git','apply','--cached',p],cwd=tree,check=True)
        for f in ('saucer.py','cards_tickets.py','triple_triad_deal.py','triple_triad_deal_native.json'):
            (tree/f).write_bytes(subprocess.check_output(['git','show',':'+f],cwd=tree))
        sys.path.insert(0,str(tree))
        from triple_triad_deal import DealMatch,npc_deck_allowed
        native=json.loads((tree/'triple_triad_deal_native.json').read_bytes())
        deals=0
        for n in native['npcs'].values():
            for chosen in combinations(n['variable'],5-len(n['fixed'])):
                hand=n['fixed']+list(chosen)
                assert npc_deck_allowed(n['fixed'],n['variable'],hand)
                assert not npc_deck_allowed(n['fixed'],n['variable'],[-1]+hand[1:])
                deals+=1
        pools=[list(range(1,12)),list(range(13,24))]
        decks=[p[:5] for p in pools]
        picks=((0,2,4,6,8),(1,3,5,7,9))
        orders=((3,0,4,2,1),(4,2,1,3,0))
        reveal=((0,2,4),(1,3,4))
        scenarios=[([],{}),([2],{}),([3],dict(reveal_slots=reveal)),([7],dict(owned=pools,selections=picks)),([8],{}),([9],dict(orders=orders)),([14],dict(swap_slots=(1,4))),([15],dict(offers=pools,selections=picks)),([3,9],dict(reveal_slots=reveal,orders=orders)),([2,8],{}),([7,3],dict(owned=pools,selections=picks,reveal_slots=reveal))]
        for starter in (0,1):
            for rule,opts in scenarios:
                approved=None if set(rule)&{7,15} else decks
                m=DealMatch(sides,approved,starter,rule,enabled=True,**opts)
                expected=[list(h) for h in decks] if approved else [[pool[i] for i in pick] for pool,pick in zip(pools,picks)]
                if 14 in rule:expected[0][1],expected[1][4]=expected[1][4],expected[0][1]
                for actor in (0,1):
                    assert [c for _,c in m.hands_for(actor)[actor]]==expected[actor]
                    visible=m.hands_for(1-actor)[actor]
                    assert {s for s,c in visible if c is not None}==(set(range(5)) if 2 in rule else set(reveal[actor]) if 3 in rule else set())
                for turn in range(9):
                    actor=m.turn
                    slots=m.legal_slots(actor)
                    assert m.legal_slots(1-actor)==()
                    if set(rule)&{8,9}:
                        assert slots==((orders[actor] if 9 in rule else range(5))[turn//2],)
                        bad=next(i for i in range(5) if i!=slots[0])
                        require_refusal(lambda:m.play(actor,bad,turn))
                    s=slots[0]
                    before=m.hands_for(1-actor)[actor]
                    if turn:require_refusal(lambda:m.play(actor,s,turn-1))
                    m.play(actor,s,turn)
                    assert m.hands_for(1-actor)[actor]==tuple(x for x in before if x[0]!=s)
                assert m.turn is None and sum(m.result()[0])==10 and len([x for x in m.board if x])==9
        assert decks==[p[:5] for p in pools]
        require_refusal(lambda:DealMatch(sides,decks,0,[2]))
        for rs,opts in [([3],dict(reveal_slots=((0,0,1),(0,1,2)))),([9],dict(orders=((0,0,1,2,3),orders[1]))),([8,9],dict(orders=orders)),([2,3],dict(reveal_slots=reveal)),([14],dict(swap_slots=(0,7))),([3,14],dict(swap_slots=(0,1),reveal_slots=reveal))]:
            require_refusal(lambda:DealMatch(sides,decks,0,rs,enabled=True,**opts))
        for rs,opts in [([15],dict(offers=pools,selections=((0,0,1,2,3),picks[1]))),([7],dict(offers=pools,selections=picks)),([7],dict(owned=pools,selections=((1,2,3,4,22),picks[1])))]:
            require_refusal(lambda:DealMatch(sides,None,0,rs,enabled=True,**opts))
    out=dict(base=base,sourceHeaders={n:hashlib.sha256((EXD/(n+'.exh')).read_bytes()).hexdigest() for n in ('TripleTriad','TripleTriadRule','TripleTriadCardResident','custom/002/CmnGscTripleTriadGuide_00238')},ruleIds=sorted(rules),npcRows=len(npcs),fixedVariableCombinations=deals,fullGames=2*len(scenarios),drawInputs="host-supplied deterministic fixtures",distributionMeasured=False,disabled=True)
    (HERE/'verified.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
    print(out)
if __name__=='__main__':main()
