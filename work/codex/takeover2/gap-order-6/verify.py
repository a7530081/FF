NUM = 6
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
    todo = {v['questId']:[dict(stage=r['seq'],actor=r['actorId'],label=r['label'],measure=r['measure'])
             for r in v['verdicts'] if r.get('measure')] for v in register['quests'] if v['status']=='order-open'}
    skipped = [v['questId'] for v in register['quests'] if v['status']=='covered-elsewhere']
    check(sorted(rows)==[65605,65901,66003,66384,66446,66522,67096,69401], 'scope')
    sys.path.insert(0,str(ROOT/'tools/job_audit'))
    from local_excel import read_sheet
    exd = Path(os.environ.get('EXD_ROOT',ROOT.parent/'FINAL FANTASY XIV TC/素材提取/named_tables/exd'))
    named = [e for v in rows.values() for _,x in bindings(v) for e in x.get('e27Basis',{}).get('evidence',[]) if e['kind']=='name']
    sheets = {s:read_sheet(exd,s,row_ids={e['id'] for e in named if e['sheet']==s}).rows for s in ('ENpcResident','EObjName')}
    for number,row in sorted(rows.items()):
        base = source[number]
        decoded = json.loads(text(ROOT/f'data/story/scenes/{number}.json'))
        scenes = {s['scene']:s for s in decoded['scenes']}
        local = json.loads(text(BOOK/f'scenes/{number}.json'))
        check(base['nativeId']==row['nativeId']==local['nativeId']==decoded['nativeId'],number)
        check(row['e27']['gatesAtSource']==base['gates'],number)
        journal = {x['seq']:x.get('journalText','') for x in base['steps']}
        ids = set()
        proposed = []
        for stage,x in bindings(row):
            if 'e27Basis' not in x:
                continue
            basis = x['e27Basis']
            head,actor = x['headScene'],x['actorId']
            check(head==basis['use'] and head in scenes,(number,head))
            check(any(r['sequence']==stage and r['actor']['id']==actor and r['headScene']==head
                      for r in local['interactions']), (number,stage,actor,head))
            ids.add(head)
            for e in basis['evidence']:
                kind = e['kind']
                stats[kind]+=1
                if 'scene' in e:
                    ids.add(e['scene'])
                    steps = scenes[e['scene']]['steps']
                if kind=='bare':
                    valid = all(bare(scenes[i]['steps']) for i in e['scenes'])
                elif kind=='same-body':
                    valid = all(body(scenes[i]['steps']) == body(scenes[e['scenes'][0]]['steps']) for i in e['scenes'])
                elif kind=='name':
                    valid = sheets[e['sheet']][e['id']]['Column0']==e['name'] and bool(e['name'])
                elif kind=='define':
                    valid = decoded['defines'][e['name']]['value']==e['value']
                elif kind=='scene-method':
                    valid = any(step['method']==e['method'] for step in steps)
                elif kind=='scene-speakers':
                    valid = set(e['keys']) == {s['speakerKey'] for s in steps if s.get('speakerKey')}
                elif kind in ('scene-text','text-key'):
                    field = 'text' if kind=='scene-text' else 'textKey'
                    valid = any(e['has'] in (s.get(field) or '') for s in steps)
                elif kind=='journal':
                    valid = e['has'] in journal[e['seq']]
                elif kind=='hook':
                    valid = any(all(token in s.get('condition','') for token in e['has']) for s in decoded['hooks'][e['hook']]['steps'])
                else:
                    raise ValueError(kind)
                check(valid,(number,stage,kind,e))
                ids.update(e.get('scenes',[]))
            if basis['label']=='EQUIV':
                check(any(head in e.get('scenes',[]) and e['kind'] in ('bare','same-body')
                          for e in basis['evidence']), (number,'head outside equivalence group'))
            check(basis['evidence'], 'unverified evidence')
            proposed.append(dict(stage=stage,actor=actor,prior=find(base,stage,actor),
                                 candidate=head,sourceLabel=basis['label'],facts=basis['evidence'],dispatch='OPEN'))
        report[number] = dict(name=base['name'],sourceGates=base['gates'],sourceCapabilities=base['capabilities'],
                              candidates=proposed,sceneEvidence={i:facts(scenes[i]) for i in sorted(ids)})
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
