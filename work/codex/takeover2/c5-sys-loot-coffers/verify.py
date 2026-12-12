"""Independent static audit. Never executes input lane code or applies changes."""
from pathlib import Path
from hashlib import sha256
from difflib import unified_diff
import argparse
import json
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
LANE = ROOT/'work/e27/lanes'/HERE.name
BASE = 'd1e77a40147c99d3c08e0142769363cd788e078f'
EXD = Path(os.environ.get('EXD_ROOT',ROOT.parent/'FINAL FANTASY XIV TC/素材提取/named_tables/exd'))
sys.path.insert(0,str(ROOT/'tools/store'))
from exdio import Exh, parse_exd, read_col


def check(ok, label):
    if not ok:
        raise ValueError(label)


def read(path):
    return path.read_bytes().decode('utf8').replace('\r\n','\n')


def digest(text):
    return sha256(text.encode()).hexdigest()


def native(sheet,ids):
    schema=Exh(sheet,EXD)
    pages={max(start for start,_ in schema.pages if start<=item) for item in ids}
    data={}
    for page in sorted(pages):
        for key,_,_,count,body in parse_exd((EXD/schema.page_name(page)).read_bytes()):
            if key in ids:
                check(key not in data,sheet)
                data[key]=(schema,count,body)
    check(set(data)==set(ids),sheet)
    return data


def extract(source,relative):
    marker='\n+++ b/'+relative+'\n'
    check(source.count(marker)==1,relative)
    lines=source.split(marker)[1].split('\ndiff --git ',1)[0].rstrip('\n').split('\n')
    check(lines.pop(0)==f'@@ -0,0 +1,{len(lines)} @@' and all(s.startswith('+') for s in lines),relative)
    return json.loads('\n'.join(s[1:] for s in lines))


def blob(name):
    return subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT).decode('utf8').replace('\r\n','\n')


def line(text,needle):
    hits=[i for i,s in enumerate(text.split('\n'),1) if needle in s]
    check(len(hits)==1,(needle,hits))
    return hits[0]


def delta(rel,old,new):
    return 'diff --git a/'+rel+' b/'+rel+'\n'+''.join(unified_diff(
        old.splitlines(True),new.splitlines(True),fromfile='a/'+rel,tofile='b/'+rel,n=2))


def check_diff(diff):
    # In-memory only. Suppress Git diagnostics to avoid echoing an original private path.
    result=subprocess.run(['git','apply','--check','--ignore-space-change','-'],cwd=ROOT,input=diff.encode(),capture_output=True)
    check(result.returncode==0,'read-only patch preflight')


def save(outputs,generate):
    outputs['SHA256SUMS']=''.join(f'{digest(outputs[name])}  {name}\n' for name in sorted(outputs))
    for name,data in outputs.items():
        check(not re.search(r'(?i)[a-z]:[\\/]|[/\\]Users[/\\]|file:///|/home/',data),'unsafe output '+name)
        path=HERE/name
        check(path.resolve()==path and (not path.exists() or path.stat().st_nlink==1),name)
        if generate:
            path.write_bytes(data.encode())
        check(read(path)==data,name)
    print(outputs['SHA256SUMS'])


def collect():
    import xml.etree.ElementTree as ET
    raw=read(LANE/(HERE.name+'.patch'))
    data=extract(raw,'data/original-client/e27-sys-loot-coffers/pool-evidence.json')
    pools=[c for duty in data['duties'] for c in duty['coffers']]
    entries=[i for pool in pools for i in pool['pool']]
    items=native('Item',{v['item'] for v in entries})
    check((len(pools),len(entries),len(items))==(7,48,31),'pools')
    for v in entries:
        schema,count,body=items[v['item']]
        check(count==1 and [read_col(schema,body,i) for i in (9,20,21)]==[v['name'],v['stack'],v['unique']],v['item'])
    check(pools[0]['pool'][0]['item']==31423,'first item')
    repro=LANE/'repro-coffer-consume'
    observed=[]
    for name in ['out-unchanged-host.txt','out-with-W1-W3-switch-off.txt','out-with-W1-W3-switch-on.txt']:
        log=(repro/name).read_bytes().decode('ascii',errors='replace')
        result=re.findall(r'31423 owned count after: (\d+)',log)
        check(len(result)==1 and 'bag-full' in log and 'unique-already-owned' in log,name)
        observed.append(int(result[0]))
    check(observed==[0,0,1],'prior evidence')
    hooks=read(LANE/'HOOKS.md')
    anchors={}
    for number,section in enumerate(re.split(r'(?m)^## [HF]\d:',hooks)[1:]):
        rel=section.split(chr(96))[1]
        check(rel in ('src/Reimagined.Runs/ClientDuties.cs','src/Reimagined.OriginalFront/DutyHost.cs',
                      'src/Reimagined.OriginalFront/InventoryHost.cs','work/original-client-run/bridge_front.py'),rel)
        anchor=section.split('Anchor:\n'+chr(96)*3+'\n')[1].split('\n')[0]
        name=['H1','H2','H3','F1'][number]
        anchors[name]=dict(path=rel,base=line(blob(rel),anchor),working=line(read(ROOT/rel),anchor))
        if number:check('OF_E27_LOOT_COFFERS' in section,name)
    check(len(anchors)==4,'hook count')
    # A normal diff would leak old private paths. Publish only new lines and hashes.
    changes=[]
    edits=''
    for path in [LANE/'STATUS.md',repro/'Program.cs',repro/'repro.csproj']:
        rel=path.relative_to(ROOT).as_posix()
        old=read(path)
        check(old==blob(rel),'source drift '+rel)
        src=old.splitlines(True)
        if path.name=='STATUS.md':
            replacement={102:re.sub(r'[A-Za-z]:[\\/].*?loot-repro','<scratchpad>/loot-repro',src[101].rstrip('\n'))}
            check('<scratchpad>/loot-repro' in replacement[102],rel)
        elif path.name=='Program.cs':
            n=line(old,'var project = ')
            replacement={n:'var project = Path.GetFullPath(args.Length == 1 ? args[0] : Environment.GetEnvironmentVariable("E27_COFFER_ROOT") ?? throw new ArgumentException("Supply the repository root as a single argument or set E27_COFFER_ROOT."));'}
        else:
            replacement={}
            for i,s in enumerate(src,1):
                if 'Include="' in s:
                    replacement[i]=re.sub(r'Include="[A-Za-z]:[\\/][^"]*?[/\\]src[/\\]',
                        'Include="$(E27CofferRoot)/src/',s.rstrip('\n'))
            check(set(replacement)=={3,4},'project lines')
            replacement[3]=('  <PropertyGroup>\n'
                '    <E27CofferRoot Condition="\'$(E27_COFFER_ROOT)\' != \'\'">$(E27_COFFER_ROOT)</E27CofferRoot>\n'
                '    <E27CofferRoot Condition="\'$(E27CofferRoot)\' == \'\'">$(MSBuildThisFileDirectory)../../../../..</E27CofferRoot>\n'
                '  </PropertyGroup>\n'+replacement[3])
        for number,value in replacement.items():
            check(re.search(r'[A-Za-z]:[\\/]',src[number-1]),'unexpected line '+rel)
            src[number-1]=value+'\n'
        new=''.join(src)
        check(not re.search(r'(?i)[a-z]:[\\/]|[/\\]Users[/\\]',new),'remaining absolute path')
        if path.suffix=='.csproj':
            check((repro/'../../../../..').resolve()==ROOT,'project depth')
            refs=[e.attrib['Include'] for e in ET.fromstring(new).iter() if 'Include' in e.attrib]
            check(len(refs)==3,'reference count')
            for ref in refs:
                check(ref.startswith('$(E27CofferRoot)/src/') and (ROOT/ref.split('/',1)[1]).is_file(),ref)
        edits+=delta(rel,old,new)
        changes.append(dict(file=rel,originalSha256LF=digest(old),resultSha256LF=digest(new),
                            replaceLinesOneBased=replacement))
    check_diff(edits)
    recipe=dict(enabled=False,registered=False,live=False,base=BASE,changes=changes,
                policy='LF UTF-8. Verify original hash, replace whole original lines simultaneously, verify result hash.')
    content=json.dumps(recipe,indent=2,ensure_ascii=False)+'\n'
    rel='work/e27/proposals/c5-sys-loot-coffers/portable-repro.json'
    patch=f'diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{len(content.splitlines())} @@\n'
    patch+=''.join('+'+s+'\n' for s in content.splitlines())
    check_diff(patch)
    audit=dict(base=BASE,originalPatchSha256LF=digest(raw),anchors=anchors,review='documentation and evidence only',
               pools=len(pools),entries=len(entries),distinctItems=len(items),prior31423Counts=observed,
               correctedDiffCheckedInMemory=True,applied=False,testsRun=False)
    return {'portable-repro.patch':patch,'audit.json':json.dumps(audit,indent=2)+'\n'}

if __name__=='__main__':
    if not __debug__:raise SystemExit('no -O')
    parser=argparse.ArgumentParser()
    parser.add_argument('--generate',action='store_true')
    save(collect(),parser.parse_args().generate)
