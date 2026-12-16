from pathlib import Path
import json,re

root=Path(__file__).resolve().parents[4]
def read(name):
    return json.loads((root/name).read_bytes())

def ids(rows):
    return {r['id'] for r in rows}

def duty_inventory(index, files, code, front):
    # Static audit of the current positional call. Fail for review on a changed call shape.
    def require(ok, why):
        if not ok:
            raise ValueError(why)

    indexed=set()
    for row in index:
        i=row['cfc']
        require(type(i) is int and i not in indexed and row['file']==f'cfc-{i}.json', ('duty index',i))
        indexed.add(i)
    for name, i in files.items():
        require(type(i) is int and name==f'cfc-{i}.json', ('duty payload',name,i))
    signature,=re.findall(r'public static DutyCatalog Load\((string dir,[^)]+)\)',code)
    params=[p.strip().split()[-1] for p in signature.split(',')]
    call,=re.findall(r'DutyCatalog\.Load\((.*?)\),\s*runs,\s*Op,',front,re.S)
    args=[a.strip() for a in call.split(',')]
    require(args[0]=='dutyData' and len(args)<=len(params) and
            all(':' not in a and a not in ('false','null') for a in args), 'review duty call')
    require(all(p.endswith(('=false','=null')) for p in params[len(args):]), 'review omitted defaults')
    switches=[p.split('=')[0] for p in params]
    active=set(switches[:len(args)])
    pairs=re.findall(r'if\s*\((\w+)(?:!=null)?\s*&&\s*!files\.Contains\("cfc-(\d+)\.json"\)\)\s*files\.Add\("cfc-\2\.json"\)',code)
    extra={int(i):flag for flag,i in pairs}
    require(len(extra)==len(pairs)==len(re.findall(r'files\s*\.\s*Add\s*\(',code)) and
            set(extra.values())<=set(switches), 'review duty additions')
    present=set(files.values())
    require((indexed|extra.keys())<=present, ('missing duty files',sorted((indexed|extra.keys())-present)))
    conditional={i for i,flag in extra.items() if flag in active}-indexed
    return dict(dutyIndex=sorted(indexed), dutyExtraFiles=sorted(extra.keys()-indexed),
                dutyFrontConditional=sorted(conditional),
                dutyOmittedByFront=sorted(extra.keys()-indexed-conditional),
                dutyOutsideLoader=sorted(present-indexed-extra.keys()))


def test_duty_inventory():
    index=[dict(cfc=1,file='cfc-1.json')]
    files={f'cfc-{i}.json':i for i in range(1,5)}
    code="""public static DutyCatalog Load(string dir) => Load(dir,false);
    public static DutyCatalog Load(string dir, bool a, bool b=false)
    if (a && !files.Contains("cfc-2.json")) files.Add("cfc-2.json");
    if (b && !files.Contains("cfc-3.json")) files.Add("cfc-3.json");"""
    call='DutyCatalog.Load(dutyData,a), runs, Op, Say'
    actual=duty_inventory(index,files,code,call)
    assert actual==dict(dutyIndex=[1],dutyExtraFiles=[2,3],dutyFrontConditional=[2],
                        dutyOmittedByFront=[3],dutyOutsideLoader=[4])
    for rows,docs,source in [(index*2,files,code),([dict(cfc=1,file='cfc-2.json')],files,code),
                             (index,{**files,'cfc-2.json':1},code),(index,{},code),
                             (index,files,code.replace('files.Add("cfc-2.json")','files.Add("cfc-4.json")'))]:
        try:
            duty_inventory(rows,docs,source,call)
        except ValueError:
            continue
        raise AssertionError('invalid duty data accepted')


def scan():
    base=root/'data/original-client'
    catalog={r['questId'] for r in read(base/'quests/playable.json')['quests']}
    trials={int(p.stem) for p in (base/'quests/trial').glob('*.json') if p.stem.isdigit()}
    for q in trials:
        assert read(base/f'quests/trial/{q}.json')['questId']==q,q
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
        payload=read(base/path)
        assert payload.get('questTrial',payload)['questId']==q,q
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
    duty=duty_inventory(read(base/'duties/index.json')['duties'],
        {p.name:read(p)['duty']['cfc'] for p in (base/'duties').glob('cfc-*.json')},code,
        (root/'src/Reimagined.OriginalFront/Program.cs').read_text(encoding='utf-8-sig'))
    return dict(scope='Static files only. Registration does not establish reachability or live play.',
                main=rows,**duty)

if __name__=='__main__':
    if not __debug__: raise SystemExit("coverage requires assertions")
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    output=Path(__file__).with_name('coverage.json')
    result=scan()
    if args.check:
        test_duty_inventory()
        if json.loads(output.read_bytes())!=result:
            raise SystemExit('stale coverage')
    else:
        output.write_bytes((json.dumps(result,indent=1)+'\n').encode())
    for key,r in result['main'].items():
        print(key,r['total'],r['catalog'],r['trialFilesOnly'],len(r['specialSources']),len(r['missing']))
    for k,v in result.items():
        if k.startswith('duty'): print(k,v)
