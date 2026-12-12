NUM = 4
"""Independent static audit. Input lanes are untrusted JSON text, never imported or executed."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
ROOT = WORK.parents[1]
LANES = ROOT / 'work/e27/lanes'
BOOK = ROOT / 'data/original-client/quests'
NAME = HERE.name
PATCH = NAME + '-audit.patch'
DEST = f'data/original-client/proposals/takeover2/{NAME}/'
SOURCES = {}


def check(value, why):
    if not value:
        raise ValueError(str(why))


def text(path):
    data = path.read_bytes().replace(b'\r\n', b'\n')
    SOURCES[path.relative_to(ROOT).as_posix()] = sha256(data).hexdigest()
    return data.decode('utf-8-sig')


def parse_lane(lane):
    filename = LANES/lane/(lane+'.patch')
    out = {}
    for segment in text(filename).split('\ndiff --git '):
        target = segment.split('\n+++ b/',1)[1].split('\n',1)[0]
        if not target.endswith('.json'):
            continue
        check(target not in out and target.startswith('data/original-client/quests/'), target)
        added = segment.split('\n@@ ',1)[1].split('\n',1)[1].rstrip('\n').split('\n')
        check(all(s.startswith('+') for s in added), target)
        out[target] = json.loads('\n'.join(s[1:] for s in added))
    return out


def one(items):
    item, = items
    return item


def bindings(definition):
    return [(step['seq'], x) for step in definition['steps'] for x in step.get('interactions',[])]


def find(rows, seq, actor):
    return [dict(head=x['headScene'], chain=[p['scene'] for p in x['playPlan']])
            for stage,x in bindings(rows) if stage == seq and actor == x['actorId']]


def body(steps):
    return [{k:v for k,v in step.items() if k!='i'} for step in steps]


def bare(steps):
    return body(steps) == [dict(kind='return',method='return',args=[])]


def facts(scene):
    return dict(lines=scene['lines'], methods=[s['method'] for s in scene['steps']],
                textKeys=[s['textKey'] for s in scene['steps'] if s.get('textKey')],
                normalizedSha256=sha256(json.dumps(body(scene['steps']),sort_keys=True).encode()).hexdigest())


def collect():
    check(NAME == 'gap-order-'+str(NUM), NAME)
    files = parse_lane(NAME)
    register = one(v for k,v in files.items() if k.endswith('/register.json'))
    rows = {v['questId']:v for v in files.values() if 'steps' in v}
    source = {d['questId']:d for d in json.loads(text(BOOK/'definitions-e25d.json'))['quests']}
    worklist = json.loads(text(WORK/'arr-base/quest-status.json'))
    pool = sorted(q['id'] for q in worklist if q['status']=='OPEN' and 'order-dp' in q['reason'])
    check(len(pool)==173, 'worklist drift')
    subset = pool[NUM-1::6]
    report = {}
    stats = Counter()
    todo = {v['questId']:v['why_and_shortest_measurement'] for v in register['open']}
    skipped = [v['questId'] for v in register['covered']]
    siblings = {k:parse_lane('gap-data-'+str(k)) for k in [2,3,4]}
    check(sorted(rows)==[65603,65665,65697,65824,65872,65888,66216,66246,66518,66603], 'scope')
    for number, row in sorted(rows.items()):
        base = source[number]
        decoded = json.loads(text(ROOT/f'data/story/scenes/{number}.json'))
        scenes = {s['scene']:s for s in decoded['scenes']}
        local = json.loads(text(BOOK/f'scenes/{number}.json'))
        mapping = one(v for key,v in files.items() if key.endswith(f'/scenes/{number}.json'))
        check(base['nativeId']==row['nativeId']==mapping['nativeId']==local['nativeId']==decoded['nativeId'], number)
        meta = row['e27gap4']
        check(meta['gatesBefore']==base['gates'], number)
        probes = meta['checks']
        for i in probes.get('empty',[]):
            check(bare(scenes[i]['steps']), (number,'empty',i))
        for group in probes.get('identical',[]):
            check(all(body(scenes[j]['steps'])==body(scenes[group[0]]['steps']) for j in group), (number,'equivalence'))
        for i,key in probes.get('keys',{}).items():
            check(any(key in step.get('textKey','') for step in scenes[int(i)]['steps']), (number,i,key))
        for token, expected in probes.get('only',{}).items():
            matches = sorted(i for i,v in scenes.items() if any(('_'+token+'_') in (step.get('textKey','')+'_') for step in v['steps']))
            check(matches==expected,(number,token,matches,expected))
        if probes.get('battleOnly'):
            actual = sorted(i for i,x in scenes.items() if any(s.get('method')=='YesNoQuestBattle' for s in x['steps']))
            check(actual==probes['battle'], (number,'battle',actual))
        proposed = []
        for ch in meta['changes']:
            seq, actor = ch['seq'], ch['actorId']
            chain = ch['after'].get('scenes',ch.get('scenes'))
            check(chain and all(i in scenes for i in chain),(number,seq,actor))
            after = find(row,seq,actor)
            in_map = [r['headScene'] for r in mapping['interactions'] if r['sequence']==seq and r['actor']['id']==actor]
            check(any(x['chain']==chain for x in after) and chain[0] in in_map,(number,seq,actor,chain,after,in_map))
            proposed.append(dict(stage=seq,actor=actor,change=ch['action'],prior=find(base,seq,actor),
                                 candidate=chain,dispatch='OPEN'))
            stats[ch['action']]+=1
        sibling_rows = []
        for tag, docs in siblings.items():
            for path, alt in docs.items():
                alt = alt.get('definition',alt)
                if not path.endswith(f'/{number}.json') or 'steps' not in alt:
                    continue
                def unpack(definition):
                    return Counter((n,x['actorId'],x['headScene'],tuple(p['scene'] for p in x['playPlan'])) for n,x in bindings(definition))
                a,b = unpack(row),unpack(alt)
                sibling_rows.append(dict(lane='gap-data-'+str(tag),file=path,
                                         commonCount=sum((a&b).values()),onlyOrder=list((a-b).elements()),
                                         onlyData=list((b-a).elements()),decision='OPEN'))
        if number in [65665,65697,65888]:
            check(sibling_rows,(number,'cross-lane definition'))
        battle = None
        if number in (65665,65697,65888):
            head, content = {65665:(19,15),65697:(5,14),65888:(15,42)}[number]
            prompt = one(s for s in scenes[head]['steps'] if s.get('method')=='YesNoQuestBattle')
            token = prompt['args'][0]['define']
            check(decoded['defines'][token]['value']==content,(number,token))
            battle = dict(scene=head,questBattle=content,sourceLines=scenes[head]['lines'])
            link = one(sibling_rows)
            expected = {65665:([(3,1000740,19,(19,))],[(3,1000740,18,(18,19))]),
                        65697:([],[]),65888:([(5,2001757,21,(21,))],[(5,2001757,20,(20,))])}
            check((link['onlyOrder'],link['onlyData'])==expected[number],number)
        ids = {i for c in proposed for i in c['candidate']} | set(probes.get('empty',[]))
        ids.update(i for pair in probes.get('identical',[]) for i in pair)
        report[number] = dict(name=base['name'],sourceGates=base['gates'],sourceCapabilities=base['capabilities'],
            proposal='EQUIVALENCE_ONLY' if number in [65603,66216] else 'INFERRED',
            candidates=proposed,verifiedBattlePrompt=battle,localChecks=probes,overlap=sibling_rows,
            sceneEvidence={i:facts(scenes[i]) for i in sorted(ids)})
    check(sorted([*rows,*todo,*skipped])==subset and len(todo)==9 and all(todo.values()), 'slice')
    return dict(lane=NAME,enabled=False,registered=False,live=False,quests=[],review='OPEN',
                policy='Evidence only. Do not remove gates or infer dispatch from candidate order.',
                pending=todo,skippedOriginalAssignments=skipped,stats=dict(stats),candidates=report)


def run(generate):
    value=collect()
    data=json.dumps(value,ensure_ascii=False,indent=2)
    lines=data.split('\n')
    name=DEST+'order-evidence.json'
    patch='\n'.join([f'diff --git a/{name} b/{name}','new file mode 100644','--- /dev/null','+++ b/'+name,
                     f'@@ -0,0 +1,{len(lines)} @@', *('+'+s for s in lines)])+'\n'
    check(not re.search(r'[a-zA-Z]:[\\/]|file://|/(?:Users|home)/',patch), 'private path')
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
    env.update(GIT_CEILING_DIRECTORIES=str(HERE.parent),GIT_CONFIG_GLOBAL=os.devnull,GIT_CONFIG_NOSYSTEM='1')
    subprocess.run(['git','apply','--no-index','--check','-'],cwd=HERE,input=patch.encode(),env=env,check=True)
    digest=sha256(patch.encode()).hexdigest()
    detail=dict(sourceSha256LF=SOURCES,patchSha256LF=digest,candidateQuests=len(value['candidates']),
                candidateRows=sum(len(v['candidates']) for v in value['candidates'].values()),open=len(value['pending']),
                stats=value['stats'],overlaps={k:[(s['lane'],s['commonCount'],len(s['onlyOrder']),len(s['onlyData'])) for s in x.get('overlap',[])] for k,x in value['candidates'].items() if x.get('overlap')})
    for key,content in {PATCH:patch,'SHA256SUMS':digest+'  '+PATCH+'\n','audit.json':json.dumps(detail,indent=2)+'\n'}.items():
        path=HERE/key
        check(path.resolve()==path and (not path.exists() or path.stat().st_nlink==1),key)
        if generate:
            path.write_bytes(content.encode())
        check(path.read_text(encoding='utf8')==content,key)
    print(NAME,{k:v for k,v in detail.items() if k!='sourceSha256LF'})


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--generate',action='store_true')
    run(parser.parse_args().generate)
