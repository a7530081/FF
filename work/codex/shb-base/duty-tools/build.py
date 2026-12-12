"""Build disabled expansion duty candidates from the pinned TC builder and one bounded observation selection."""
import argparse,hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
TOOLS=Path(__file__).resolve().parent
ROOT=TOOLS.parents[3]
CODEX=ROOT/'work/codex'
VERSIONS=['shb','ew','dt']
def read(path):return json.loads(path.read_bytes())
def dump(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
def addition(path,obj):
    lines=json.dumps(obj,ensure_ascii=False,indent=1).splitlines()
    return f'diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n@@ -0,0 +1,{len(lines)} @@\n'+''.join('+'+l+'\n' for l in lines)
def source(rel):return subprocess.check_output(['git','-C',str(ROOT),'show','c7c326c:'+rel]).decode('utf8')
def unique_replace(s,old,new):
    assert s.count(old)==1
    return s.replace(old,new)
def build(slugs):
    sys.path.insert(0,str(ROOT/'tools/job_audit'))
    from local_excel import read_sheet
    exd=ROOT.parent/'FINAL FANTASY XIV TC/素材提取/named_tables/exd'
    scopes={s:read(CODEX/f'{s}-base/routes/duties.json') for s in slugs}
    ids=sorted({r['cfc'] for v in scopes.values() for r in v})
    with tempfile.TemporaryDirectory(dir=TOOLS) as td:
        tmp=Path(td)
        obs=unique_replace(source('work/codex/arr-base/15-duty-coverage/observations.py'),"{q['cfc'] for q in read('work/codex/arr-base/roadmap.json')['duties']}",repr(set(ids)))
        gen=unique_replace(source('work/lane-duty/tools/build_duties.py'),'DUTIES = [r["cfc"] for r in route["duties"]]',"DUTIES = "+repr(ids))
        gen=gen[:gen.index('    indexed = {d["cfc"]: d for d in index["duties"]}')]
        for file,body,args in [('observations.py',obs,['--root',ROOT,'--output',tmp/'rows.json']),('duties.py',gen,['--source',ROOT,'--arr-coverage','--observations',tmp/'rows.json','--output',tmp/'out'])]:
            script=tmp/file
            script.write_text(body,encoding='utf8')
            subprocess.run([sys.executable,'-B','-X','utf8',script,*args],check=True)
        for slug,scope in scopes.items():
            dest=CODEX/f'{slug}-base/duty-results'
            dest.mkdir(exist_ok=True)
            prefix='data/original-client/proposals/'+slug+'-duties'
            manifest=[]
            assert len({r['cfc'] for r in scope})==len(scope)
            for r in scope:
                c=r['cfc'];zone=r['territory'];qid=r['quest']
                doc=read(tmp/'out'/f'cfc-{c}.json')
                assert (doc['duty']['territoryType'],doc['duty']['instanceContentRow'])==(zone,r['instance'])
                q=read(ROOT/f'data/story/quests/quests/{qid}.json')
                events=[]
                for t in q['objectives']['todos']:
                    targets=[a['id'] for a in t['targets'] if a['role']=='content-result']
                    if not targets:continue
                    res,=targets
                    areas=sorted({l['territoryId'] for l in t['levelDetails'] if l})
                    resultAreas=areas
                    rawLevels=t['levelDetails']
                    if len(areas)>1 and res==5010000:
                        lv=read_sheet(exd,'Level',row_ids={l['levelId'] for l in rawLevels},source_columns={5,6,9})
                        native={id:{c['sourceColumn']:v[c['name']] for c in lv.columns} for id,v in lv.rows.items()}
                        assert all((native[l['levelId']][5],native[l['levelId']][6],native[l['levelId']][9])==(l['levelType'],l['object'],l['territoryId']) for l in rawLevels)
                        actors={a['id'] for a in t['targets'] if a['role']!='content-result'}
                        marker=[l for l in rawLevels if l['levelType']==51 and l['object']==0]
                        alternatives=[l for l in rawLevels if l not in marker]
                        if len(marker)==1 and all(l['levelType']==8 and l['object'] in actors for l in alternatives):
                            resultAreas=[marker[0]['territoryId']]
                    events.append(dict(seq=t['completesSeq'],result=res,territories=resultAreas,allLevelTerritories=areas,levels=rawLevels,text=t['text']))
                candidates=[e for e in events if e['result']==5010000 and zone in e['territories']]
                assert len(candidates)==1
                e,=candidates
                seqs=[e['seq']] if e['territories']==[zone] else []
                rule=dict(cfc=c,territory=zone,quest=qid,partySize=doc['duty']['totalPlayers'],clearSequence=seqs,objectives=events,registered=False,
                          disposition='confirmed stage on authoritative Cleared only' if seqs else 'OPEN: same native objective lists an additional territory; observe result territory and resolve before credit')
                patch=addition(f'{prefix}/duties/cfc-{c}.json',doc)+addition(f'{prefix}/result-contracts/{c}.json',rule)
                name=f'cfc-{c}.patch'
                (dest/name).write_text(patch,encoding='utf8',newline='\n')
                manifest.append(dict(cfc=c,quest=qid,zone=zone,clearSequence=seqs,nativeEvent=e,partySize=rule['partySize'],name=r['name'],patch=name,sha256=hashlib.sha256(patch.encode()).hexdigest(),candidateSha256=hashlib.sha256((tmp/'out'/f'cfc-{c}.json').read_bytes()).hexdigest(),unverified=doc['gaps']))
            dump(dest/'manifest.json',manifest)
            print(slug,len(manifest),[r['cfc'] for r in manifest if not r['clearSequence']],flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('versions',nargs='+',choices=VERSIONS)
    build(parser.parse_args().versions)
