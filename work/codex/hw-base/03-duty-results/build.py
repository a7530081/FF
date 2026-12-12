"""Build one inert native-data/result proposal per required Heavensward duty."""
import hashlib,json
from pathlib import Path

HERE=Path(__file__).resolve().parent
HW=HERE.parent
ROOT=HW.parents[2]
PREFIX='data/original-client/proposals/hw-duties'
def read(path):return json.loads(path.read_bytes())
def addition(path,value):
    lines=json.dumps(value,ensure_ascii=False,indent=1).splitlines()
    return f'diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n@@ -0,0 +1,{len(lines)} @@\n'+''.join('+'+line+'\n' for line in lines)
def build():
    inventory=read(HW/'duties/inventory.json')['assignments']
    results=[]
    assert len(inventory)==len({r['cfc'] for r in inventory})==14
    for r in inventory:
        cfc=r['cfc']
        zone=r['territory']
        qid=r['quest']
        candidate=read(HW/f'duty-candidates/cfc-{cfc}.json')
        raw=read(ROOT/f'data/story/quests/quests/{qid}.json')
        decl,=[v for v in raw['content']['instanceContent'] if v['cfcId']==cfc]
        assert decl['territoryId']==candidate['duty']['territoryType']==zone
        objectives=[]
        for t in raw['objectives']['todos']:
            ids=[p['id'] for p in t['targets'] if p['role']=='content-result']
            if not ids:continue
            result,=ids
            areas=sorted({p['territoryId'] for p in t['levelDetails'] if p})
            objectives.append(dict(seq=t['completesSeq'],result=result,territories=areas,text=t['text']))
        sequences=[o['seq'] for o in objectives if o['result']==5010000 and o['territories']==[zone]]
        assert len(sequences)==1 and sequences[0] not in (0,255,None)
        rule=dict(cfc=cfc,territory=zone,quest=qid,partySize=candidate['duty']['totalPlayers'],instruction=decl['instruction'],clearSequence=sequences,objectives=objectives,registered=False)
        text=addition(f'{PREFIX}/duties/cfc-{cfc}.json',candidate)+addition(f'{PREFIX}/result-contracts/{cfc}.json',rule)
        path=HERE/f'cfc-{cfc}.patch'
        path.write_text(text,encoding='utf8',newline='\n')
        results.append(dict(cfc=cfc,quest=qid,zone=zone,seq=sequences[0],name=r['name'],patch=path.name,sha256=hashlib.sha256(text.encode()).hexdigest()))
    (HERE/'manifest.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':build()
