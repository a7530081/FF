"""Stage inert territory files only, then validate the staged or installed data offline."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
TMP = ROOT / 'work/e27/suite/tmp'
IC = 'data/original-client/'
TARGETS = {
    'hw': ('e27-xter-hw/spawns', range(397,403)),
    'sb': ('spawns-sb', (612,613,614,620,621,622)),
    'shb': ('spawns-shb', range(813,819)),
    'ew': ('ew-territories/spawns-ew', range(956,962)),
    'dt': ('spawns-dt', range(1187,1193)),
}
EXPECTED = dict(hw=13, sb=19, shb=9, ew=9, dt=42)


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def additions(patch):
    # No executable from a patch is extracted or run.
    for part in patch.read_text('utf-8').split('\ndiff --git '):
        header = re.search(r'^\+\+\+ b/([^\n]+)$',part,re.M)
        if not header or not header[1].endswith('.json'):
            continue
        path = header[1]
        need('--- /dev/null\n' in part and re.fullmatch(r'data/[A-Za-z0-9_./-]+',path) and '..' not in path, path)
        raw = part[header.end()+1:].splitlines()
        hunk = re.fullmatch(r'@@ -0,0 \+1(?:,(\d+))? @@.*',raw[0])
        need(hunk,path)
        n = int(hunk[1] or '1')
        need(len(raw)>n and all(line.startswith('+') for line in raw[1:n+1]),path)
        text = '\n'.join(line[1:] for line in raw[1:n+1])+'\n'
        need(not re.search(r'(?i)[a-z]:[\\/](?:users|download)|/home/|nj4h96',text),path)
        yield path,text


def validate(files):
    seen = {}
    for exp,(folder, ids) in TARGETS.items():
        prefix = IC + folder + '/'
        actual = {Path(n).name for n in files if n.startswith(prefix)}
        required = {f'{i}.json' for i in ids}
        if exp == 'sb':
            required |= {f'{i}.ambient.json' for i in ids}
        if exp == 'ew':
            required.add('_summary.json')
            summary = json.loads(files[prefix+'_summary.json'])
            need(set(summary['territories']) == {str(t) for t in ids}, 'EW ownership')
        need(actual == required, ('spawn ownership',exp,actual^required))
        for i in ids:
            need(i not in seen, ('duplicate',i))
            seen[i] = exp
            d = json.loads(files[prefix+f'{i}.json'])
            need(d['territory']['territoryType']==i,('wrong territory',i))
            if exp in ('dt','sb'):
                need(not d['ambient'],('observations promoted',i))
            if exp=='ew':
                need(summary['territories'][str(i)] == d['counts'],('EW counts',i))
    need(seen[621]=='sb' and all(seen[i]=='shb' for i in (813,815,817)), 'duplicate owners')
    need(len(files) == 92 and not any(n.startswith(IC+'spawns/') for n in files),'file count or shared spawn path')


def prepare():
    files = {}
    for exp in TARGETS:
        p, = (ROOT/'work/e27/lanes'/('xter-'+exp)).glob('*.patch')
        count = len(files)
        for name,text in additions(p):
            if exp=='ew':
                if Path(name).stem in {'621','813','815','817'}:
                    continue
                if name.endswith('/_summary.json'):
                    doc = json.loads(text)
                    for i in ('621','813','815','817'):
                        del doc['territories'][i]
                    text = json.dumps(doc, ensure_ascii=False, indent=1)+'\n'
            if exp in ('dt','shb'):
                name = name.replace('/spawns/',f'/spawns-{exp}/')
            need(name not in files and name not in ('data/territories/served-index.json','data/territories/travel-index.json',
                 IC+'travel/territories.json', IC+'territories.json'),name)
            json.loads(text)
            files[name] = text
        need(len(files)-count == EXPECTED[exp],('count',exp))
    validate(files)
    return files


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check',action='store_true',help='check existing data in place')
    ap.add_argument('--selftest',action='store_true',help='include mutations in isolated copies')
    opt=ap.parse_args()
    tmp=Path(tempfile.mkdtemp(prefix='xter-',dir=TMP))
    data=ROOT if opt.check else tmp/'candidate'
    files=prepare()
    print('work:',tmp,flush=True)
    if opt.selftest:
        for extra in (IC+'ew-territories/spawns-ew/621.json',IC+'ew-territories/spawns-ew/815.json',IC+'spawns/1187.json'):
            try:
                validate({**files,extra:'{}'})
            except ValueError:
                continue
            raise ValueError('duplicate or direct runtime spawn survived: '+extra)
        print('3 path mutations rejected',flush=True)
    for name,text in files.items():
        p=data/name
        need(data.resolve() in p.resolve().parents,p)
        if not opt.check:
            p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('xb') as f:
                f.write(text.encode('utf8'))
        need(p.read_bytes().replace(b'\r\n',b'\n')==text.encode('utf8'),('readback',p))
    for folder,_ in TARGETS.values():
        actual={p.relative_to(data).as_posix() for p in (data/IC/folder).glob('*.json')}
        need(actual=={n for n in files if n.startswith(IC+folder+'/')},('unexpected files',folder))
    args={
        'hw':[ROOT,data/IC/'e27-xter-hw'],
        'sb':['--root',data],
        'shb':['--root',ROOT,'--data',data,'--travel',ROOT/IC/'travel'],
        'ew':['--root',data],
        'dt':['--repo',ROOT,'--tree',data],
    }

    def run(exp):
        work=tmp/exp
        work.mkdir()
        env=dict(os.environ,TEMP=str(work),TMP=str(work),TMPDIR=str(work),XTER_REPO=str(ROOT))
        env.pop('XTERHW_SERVED',None)
        cmd=[sys.executable,'-I','-B','-X','utf8',HERE/f'check_{exp}.py',*args[exp]]
        if opt.selftest and exp in ('sb','ew','dt'):
            cmd.append('--selftest')
        r=subprocess.run(cmd,cwd=work,capture_output=True,encoding='utf8',env=env)
        (tmp/f'{exp}.log').write_text(r.stdout+'\n'+r.stderr,encoding='utf8')
        print(exp,r.returncode,(r.stderr or r.stdout)[-145:],flush=True)
        return r.returncode
    with ThreadPoolExecutor(max_workers=3) as pool:
        results=list(pool.map(run,['dt','hw','shb','sb','ew']))
    need(not any(results),'checker failed; see logs')
    hashes={n:hashlib.sha256(t.encode('utf8')).hexdigest() for n,t in sorted(files.items())}
    (tmp/'verified.json').write_text(json.dumps(hashes,indent=1)+'\n',encoding='utf8')
    print('OK 92 files; no shared indexes or active spawn folders:',data)


if __name__=='__main__':
    main()
