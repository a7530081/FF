from pathlib import Path
import json,re

root=Path(__file__).resolve().parents[4]
def read(name):
    return json.loads((root/name).read_bytes())

def ids(rows):
    return {r['id'] for r in rows}

def scan():
    base=root/'data/original-client'
    catalog={r['questId'] for r in read(base/'quests/playable.json')['quests']}
    trials={int(p.stem) for p in (base/'quests/trial').glob('*.json') if p.stem.isdigit()}
    arr=read('work/codex/takeover3/arr-status/arr-quest-status-v3.json')['quests']
    post=read('work/codex/arr-post/scope.json')['quests']
    msq=[q for q in arr if q['kind']=='main']
    assert ids(post)<=ids(msq) and len(ids(post))==80
    assert all(q['inPlayableJson']==(q['id'] in catalog) for q in arr)
    # QuestTrial.cs and quest_trial.py also read seven nonstandard ARR sources.
    # These are source candidates only. They require additional runtime gates.
    sources={65645:'quests/e27-gap-data-2/65645.json',65665:'quests/e27-gap-order-4/65665.json',
             65697:'quest-battles/instance-qb14.json',65917:'quests/e27-gap-cap-2/65917.json',
             65923:'quests/e27-gap-cap-3/65923.json',65981:'quest-battles/instance-qb11.json',
             65983:'quest-battles/instance-qb12.json'}
    front=(root/'work/original-client-run/quest_trial.py').read_text(encoding='utf-8-sig')
    host=(root/'src/Reimagined.OriginalFront/QuestTrial.cs').read_text(encoding='utf-8-sig')
    for q,path in sources.items():
        assert str(q) in front and str(q) in host and (base/path).is_file(),q
    rows={}
    def group(label,quests):
        keys=ids(quests)
        assert len(keys)==len(quests)
        rows[label]=dict(total=len(keys),catalog=len(keys&catalog),trialFilesOnly=len(keys&(trials-catalog)),
                         specialSources=sorted((keys-catalog-trials)&sources.keys()),
                         missing=sorted(keys-catalog-trials-sources.keys()))
    group('2.0',[q for q in msq if q['id'] not in ids(post)])
    group('2.1-2.55',post)
    for key,tag in zip(['3.x','4.x','5.x','6.x','7.0-7.3'],['hw','sb','shb','ew','dt']):
        entries=read(f'work/codex/{tag}-base/quest-status.json')
        group(key,[q for q in entries if q['group']=='main'])
    code=(root/'src/Reimagined.Runs/ClientDuties.cs').read_text(encoding='utf-8-sig')
    extra={int(x) for x in re.findall(r'files\.Add\("cfc-(\d+)\.json"\)',code)}
    duties={q['cfc'] for q in read(base/'duties/index.json')['duties']}
    assert all((base/f'duties/cfc-{i}.json').is_file() for i in duties|extra)
    return dict(scope='Static files only. Registration does not establish reachability or live play.',
                main=rows,dutyIndex=sorted(duties),dutyExtraFiles=sorted(extra-duties))

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    output=Path(__file__).with_name('coverage.json')
    result=scan()
    if args.check:
        if json.loads(output.read_bytes())!=result:
            raise SystemExit('stale coverage')
    else:
        output.write_bytes((json.dumps(result,indent=1)+'\n').encode())
    for key,r in result['main'].items():
        print(key,r['total'],r['catalog'],r['trialFilesOnly'],len(r['specialSources']),len(r['missing']))
    print(result['dutyIndex'],result['dutyExtraFiles'])
