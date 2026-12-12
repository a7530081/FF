"""67137: static source audit; optional isolated replay by the build coordinator."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/'expansion-handoff'
sys.path.insert(0,str(HAND/'duty-batch'))
import verify as batch
from verify import scope,driver,read
BASE='883b2545'


def collect():
    if not __debug__:
        raise RuntimeError('assertions required')
    src=HERE.parent/'67137-return'
    evidence=runpy.run_path(str(src/'evidence.py'))['collect']()
    assert json.loads(json.dumps(evidence))==read(src/'evidence.json')
    short=batch.module(HAND/'short-main')
    _,t,q,_,_,ops,tab,_,digest=next(short.sources([67137]))
    assert digest==evidence['callbackSha256']
    assert [(a['stage'],a['slot'],a['listenerOrIssuer'],a['levelRow'],a['territory']) for a in evidence['route'][2:6]]==[
        (2,12,5020000,8278995,145),(3,13,1013071,5855012,145),
        (4,16,1013031,5855113,145),(5,23,5020000,5961678,212)]
    assert [(x['seq'],x['type'])for x in q['steps'][2:6]]==[(2,'unresolved'),(3,'talk'),(4,'talk'),(5,'unresolved')]
    assert not q['enabled'] and t['TargetEnd']==1013038 and tab['TERRITORYTYPE1']==145 and tab['TERRITORYTYPE2']==212
    pcs={16:[270,297,305,319,330,501,574,599,607,621],19:[12,18]}
    names={16:['YUGIRI','DOUWARE','DOUWARE','YUGIRI','DOUWARE','MESSENGER01601','ALPHINAUD']+['MESSENGER01601']*3,
           19:['ALPHINAUD','ALPHINAUD']}
    lines={}
    for scene,positions in pcs.items():
        code=ops[f'OnScene{scene:05d}']
        assert [i for i,v in enumerate(code) if v[0]=='SELF' and v[3]=='Talk']==positions
        assert not any(v[0] in ('JMP','TEST','EQ') for v in code)
        keys=[]
        for i,(pc,actor) in enumerate(zip(positions,names[scene],strict=True)):
            offsets=[x[3] for x in code[pc+1:pc+5] if x[0]=='GETTABLE' and str(x[3]).startswith('TEXT_')]
            assert offsets==[f'TEXT_HEAVNA203_01601_{actor}_000_{(10 if scene==16 else 20)+i:03d}']
            keys.extend(offsets)
        lines[str(scene)]=keys
    assert ops['OnScene00016'][777][3]=='FadeOut' and ops['OnScene00016'][780][3]=='WaitForFade'
    previous=read(HERE.parent/'battle-returns/verified.json')
    assert [p['Next'] for p in previous['plans'] if p['Quest']==67137]==[3,255]
    stack=[WORK/p for p in previous['patches']]
    assert stack[-1]==HERE.parent/'battle-returns/returns.patch'
    assert sha256(stack[-1].read_bytes().replace(b'\r\n',b'\n')).hexdigest()==previous['sha256']
    content=(HERE/'RaubahnDialogue.cs.in').read_text(encoding='utf8')
    for token,scene in [('__THIRD__','16'),('__FOURTH__','19')]:
        assert content.count(token)==1
        content=content.replace(token,',\n        '.join(json.dumps(s) for s in lines[scene]))
    assert 'bool enabled=false' in content and 'rules.Talk(' in content and 'SnowfieldReturn.Apply(' in content
    return lines,digest,content,stack


def run(static=False):
    lines,digest,content,stack=collect()
    sys.path.insert(0,str(WORK/'hw-base/67153-service'))
    import walking
    patch=walking.write_patch(HERE/'dialogue.patch','RaubahnDialogue',content)
    stack.append(patch)
    if static:
        print('PASS: 67137 static evidence, 12 text keys, 4 stages,',len(stack),'patches; no build')
        return
    scope.BASE=scope.full.BASE=BASE
    def setup(tree):
        assert scope.extract(tree)==read(HAND/'duty-service/scope.json')
        book=read(tree/driver.BOOK/'complete.json')
        quest,=[q for q in book['quests'] if q['questId']==67137]
        assert not quest['enabled'] and [x['seq']for x in quest['steps']]==[0,1,2,3,4,5,255]
        (tree/'lines.json').write_text(json.dumps(lines),encoding='utf8')
    result=driver.replay(HERE,BASE,stack,setup,batch.module(HAND/'contact-settlement').extra())
    assert result['checks']>result['denied']>=150 and (result['talks'],result['returns'],result['stage'])==(2,2,255),result
    record=dict(base=BASE,registered=False,live=False,synthetic=True,callbackSha256=digest,
        quest=67137,route=[1,2,3,4,5,255],conditionalScenes=[15,16,19,26],talkKeys=lines,
        patches=[p.relative_to(WORK).as_posix()for p in stack],result=result,
        sha256=sha256(patch.read_bytes().replace(b'\r\n',b'\n')).hexdigest(),
        open=['scene dispatch','current host receipts and atomic consumption','live victory, return and payout'])
    (HERE/'verified.json').write_bytes((json.dumps(record,indent=1)+'\n').encode())
    print(result)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--static',action='store_true')
    run(parser.parse_args().static)
