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
    result=subprocess.run(['git','apply','--check','--no-index','--whitespace=error-all','-'],cwd=ROOT,input=diff.encode(),capture_output=True)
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
    raw=read(LANE/(HERE.name+'.patch'))
    data=extract(raw,'data/original-client/e27-sys-treasure-hunt/treasure-g1.json')
    pages=0
    for group,rows in data['sources'].items():
        for r in rows:
            name=r['page']
            check(re.fullmatch(r'[\w.]+\.exd',name),group)
            check(sha256((EXD/name).read_bytes()).hexdigest()==r['sha256'],name)
            pages+=1
    check({'Item','Level','TreasureSpot','Quest'}<=set(data['sources']),'pages')
    rank=data['rank']
    check((rank['row'],rank['mapItem'],rank['keyItem'],rank['instanceMap'])==(1,6688,2001087,0),'G1')
    schema,count,body=native('Item',{6688})[6688]
    check(count==1 and [read_col(schema,body,i) for i in (9,20,21)]==[rank['mapItemName'],1,True],'Item')
    check(data['unlock']['quest']==66747 and data['unlock']['generalActionReward']==[19,20],'unlock')
    check([(data['actions'][i]['generalAction'],data['actions'][i]['action']) for i in ['decipher','dig']]==[(19,1694),(20,1695)],'actions')
    spots=data['spots']
    check([s['sub'] for s in spots]==list(range(45)) and all(s['levelType']==40 and s['rank']==1 for s in spots),'spots')
    levels=native('Level',{s['level'] for s in spots})
    check(len(levels)==45,'unique points')
    for spot in spots:
        schema,count,body=levels[spot['level']]
        check(count==1 and all(abs(read_col(schema,body,i)-spot[k])<0.000051 for i,k in enumerate('xyz')),'coordinates')
    path='work/e27/lanes/'+HERE.name+'/HOOKS.md'
    old=read(ROOT/path)
    check(blob(path)==old,'hook drift')
    prog='src/Reimagined.OriginalFront/Program.cs'
    front='work/original-client-run/bridge_front.py'
    checks=[('H1',prog,'private RoomWarpHost? roomWarps;'),('H2',prog,'questHost = new QuestHost(runs, Op, Say, desired => fields.SetQuestSpawns(CharacterId, desired, originalClientEventEnemies: true));'),
            ('project',prog,'var project = a.ProjectRoot;'),('precedent',prog,'runs.GetQuestSnapshot(Op("duty-who"))'),
            ('H3',prog,'case RoomWarpHost.MessageType when roomWarps is not null:'),('H4',prog,'TrialMoveChecks.Run(a, dir, Check);'),
            ('F1',front,'rwp = None'),('F2',front,'def on_action(self, op, p):'),('F3',front,"self.L('RULES %s' % m.get('text')); return"),
            ('snapshot','src/Reimagined.Runs/ClientQuests.cs','record QuestSnapshot(')]
    anchors={}
    for key,file,needle in checks:
        pinned=blob(file)
        actual=read(ROOT/file)
        anchors[key]=dict(path=file,base=line(pinned,needle),working=line(actual,needle))
        if key=='precedent':
            for source in [pinned,actual]:
                check('using Reimagined.Runs;' in source and 'catch (RuleException)' in source.split(needle)[1].splitlines()[0],key)
        elif key!='snapshot':
            check(needle in old,key)
    lookup='runs.GetQuestSnapshot(Op("th-unlock")).Completed.Contains(q)'
    check(old.count('q => '+lookup)==1 and 'if (TreasureHuntHost.SwitchOn)' in old,'guard')
    check(raw.count('if (!questComplete(UnlockQuest)) return Result(m, false, "not-unlocked", null);')==2,'refusals')
    new=old.replace('q => '+lookup,'q => { try { return '+lookup+'; } catch (RuleException) { return false; } }')
    note=old.splitlines()[5]
    check('HEAD f353b0fe' in note,'base note')
    new=new.replace(note,'Line numbers below refer to the original 2026-12-12 working tree. Anchors rechecked against '+BASE[:8]+' and the concurrent working tree. Use the quoted text.').replace('as of this HEAD','in the original working tree')
    check('f353b0fe' not in new and new.count('catch (RuleException) { return false; }')==1,'review')
    patch=delta(path,old,new).replace('\n \n','\n\n')
    check_diff(patch)
    audit=dict(base=BASE,anchors=anchors,originalPatchSha256LF=digest(raw),sourcePages=pages,
               uniqueLevelLocations=len(levels),mapItem=6688,unlockQuest=66747,refusalSites=2,
               hookProposalOnly=True,applied=False,testsRun=False)
    return {'hooks-review.patch':patch,'audit.json':json.dumps(audit,indent=2)+'\n'}

if __name__=='__main__':
    if not __debug__:raise SystemExit('no -O')
    parser=argparse.ArgumentParser()
    parser.add_argument('--generate',action='store_true')
    save(collect(),parser.parse_args().generate)
