"""Verify the named Quest population against the local TC sheet and produce a reviewable correction."""
import difflib
import json
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
CODEX=HERE.parent
ROOT=CODEX.parents[1]
sys.path.insert(0,str(CODEX/'sb-base/tools'))
from routes import scan

def load(path):return json.loads(path.read_bytes())
def dump(obj):return json.dumps(obj,ensure_ascii=False,indent=1)+'\n'
def norm(text):return text.replace('\r\n','\n')

def main():
    patch=[]
    def amend(path,before,after):
        name=path.relative_to(ROOT).as_posix()
        patch.extend(difflib.unified_diff(norm(before).splitlines(keepends=True),norm(after).splitlines(keepends=True),fromfile='a/'+name,tofile='b/'+name))
    sheet={qid:(name,version) for qid,(name,version) in scan('Quest',[0,2])}
    summary={}
    for tag,version in [('sb',2),('shb',3),('ew',4),('dt',5)]:
        path=CODEX/(tag+'-base')/'quest-status.json'
        rows=load(path);ids=[r['id'] for r in rows]
        assert len(ids)==len(set(ids))
        named={i for i,(name,v) in sheet.items() if name and v==version}
        nativeEmpty=sorted(q for q in ids if not sheet[q][0])
        assert set(ids)==named|set(nativeEmpty)
        assert named=={r['id'] for r in rows if r['name']}
        assert all(sheet[q][1]==version for q in ids)
        assert len(named)==load(path.parent/'routes/summary.json')['sourceNamedQuests']
        summary[tag]={'indexed':len(ids),'nativeNamed':len(named),'excludedNativeEmpty':nativeEmpty}
        if nativeEmpty:amend(path,path.read_text(encoding='utf8'),dump([r for r in rows if r['id'] in named]))
    gen=CODEX/'sb-base/tools/expansion_handoff.py'
    old=gen.read_text(encoding='utf8')
    new=old.replace("if q.get('expansion')!=version['expansion']", "if not q.get('name') or q.get('expansion')!=version['expansion']").replace("    write(root/'quest-status.json',rows)","    assert len(rows)==version['sourceNamedQuests']\n    write(root/'quest-status.json',rows)")
    assert old!=new
    amend(gen,old,new)
    (HERE/'named-status.patch').write_bytes(''.join(patch).encode('utf8'))
    (HERE/'named-status.json').write_text(dump(summary),encoding='utf8')
if __name__=='__main__':main()
