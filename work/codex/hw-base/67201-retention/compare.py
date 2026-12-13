from pathlib import Path
import hashlib,json
here=Path(__file__).resolve().parent
work=here.parents[1]
def read(p):return json.loads(p.read_bytes())
old=read(here.parent/'67201-receipts/verified.json')
a=read(here/'control.json')
v=read(here/'verified.json')
b=v['result']
assert old['plans']==v['plans'] and old['placements']==v['placements']
assert not v['live'] and not v['registered'] and v['synthetic']
assert a['travel']==b['travel']==9 and a['alternate']==b['alternate']==6
assert a['paid']==0 and b['paid']==9 and a['denied']==b['denied']==1674
assert v['patches'][:-3]==old['patches'][:-2]
def hashes(files):
    return {f:hashlib.sha256((work/f).read_text(encoding="utf8").encode()).hexdigest()for f in files}
out=dict(base=v['base'],oldRun=a,newRun=b,oldSha256LF=hashes(old['patches'][-2:]),newSha256LF=hashes(v['patches'][-3:]),
         live=False,actualDestination='OPEN')
(here/'comparison.json').write_bytes((json.dumps(out,indent=2)+'\n').encode())
print(a,b)
