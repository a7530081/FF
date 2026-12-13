"""Reconcile published evidence and patch order. Does not apply or rebuild anything."""
from pathlib import Path
from hashlib import sha256
import subprocess, json, re
if not __debug__:raise RuntimeError("assertions required")
here=Path(__file__).resolve().parent
work=here.parents[1]
base="2e8c418e"
def git(*args):
    return subprocess.check_output(['git',*args],cwd=work.parents[1])
def source(ref):
    return git('rev-parse',ref+':src/Reimagined.Runs',ref+':data/original-client/quests/playable.json').decode().splitlines()
def content(path):
    return git('show',base+':work/codex/'+path).decode('utf8')
def digest(raw):
    return sha256(raw).hexdigest()
groups={}
for line in """67201 hw-base/67201-retention
67699 hw-base/67699-chain
67894 hw-base/67894-chain
68483 sb-base/port-feasibility
68069 sb-base/port-feasibility
68508 sb-base/68508-chain
68721 sb-base/68721-chain
68829 shb-base/memo-trade
68841 shb-base/68841-chain
68852 shb-base/memo-trade
68872 shb-base/68872-statues
69151 shb-base/69151-active
69167 shb-base/69167-counter
69185 shb-base/69185-view-orders
69916 ew-base/69916-active
69971 ew-base/69971-flags
69987 ew-base/69987-receipts
69996 ew-base/69996-receiver
70463 dt-base/fixed-meals
70468 dt-base/70468-delta
70482 dt-base/fixed-meals
70493 dt-base/70493-zero
70908 dt-base/fixed-meals""".splitlines():
    n,path=line.split()
    assert int(n) not in groups
    groups[int(n)]=path
sourceIds=source(base)
pending=content('hw-base/67201-receipts/pending.md')
rows=[line.split('|')[1:5] for line in pending.splitlines() if re.match(r'^\|[^|]+\|\d+\|\d{5} ',line)]
assert [int(x[2][:5]) for x in rows]==list(groups) and len(rows)==23
manifest={}
index={}
for row in git('ls-tree','-r',base,'--','work/codex/').splitlines():
    if b'\twork/codex/' not in row:continue
    meta,name=row.split(b'\twork/codex/',1)
    if name.endswith((b'.patch',b'/verify.py',b'/STATUS.md',b'/Probe.cs')):
        index[name.decode()]=meta.split()[2].decode()
for path in dict.fromkeys(groups.values()):
    ids=[k for k,v in groups.items()if v==path]
    raw=content(path+'/verified.json')
    r=json.loads(raw)
    assert r['registered'] is False and r['live'] is False
    assert all(str(x) in raw for x in ids)
    files=[path+'/'+name for name in ('STATUS.md','verify.py')]
    patches=r.get('patches',[])
    if patches:
        assert r['synthetic'] and r['result']['checks']>0 and source(r['base'])==sourceIds
        files.append(path+'/Probe.cs')
        assert len(patches)==len(set(patches))
    else:
        assert ids==[68872] and len(r['rows'])==12 and all(x['reset']=='OPEN' for x in r['rows'])
    if 70493 in ids:
        assert r['result']['blocked']==3240 and r['result']['orders']==120
    ordered=[(f,index[f]) for f in files+patches]
    manifest[path]=dict(ids=ids,verifiedSHA256=digest(raw.encode()),base=r.get('base'),patchCount=len(patches),
        orderedBlobDigest=digest(json.dumps(ordered).encode()),result=r.get('result'),kind='replay' if patches else 'static')
assert len(manifest)==19
checks=sum((x['result'] or {}).get('checks',0) for x in manifest.values())
evidence=[dict(version=v,station=int(i),quest=int(t[:5]),name=t[6:],open=g,status='OPEN',package=groups[int(t[:5])])for v,i,t,g in rows]
data=dict(base=base,registered=False,live=False,sourceIds=sourceIds,checks=checks,remaining=evidence,packages=manifest)
out=(json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode()
target=here/'verified.json'
if target.exists():
    assert json.loads(target.read_text(encoding="utf8"))==data
else:
    target.write_bytes(out)
table=['# 五版非副本主線待補證清單','',
    'MEASURED　以 '+base+' 的已提交內容核對。23 件共用 19 包。18 包含合成重播結果，68872 僅靜態核對。依包去重合計 '+format(checks,',')+' 項既有檢查，包含回歸任務。全部未註冊、未實機。','',
    '以下每一列均為 OPEN。每包應在獨立副本執行，順序見各自 verified.json 的 patches。不同包可能重複修改相同檔案，不能將清單串接套用。','',
    '|版本|站|任務與交接|仍缺同場證據|包內修補數|','|---|---:|---|---|---:|']
for r in evidence:
    package=r['package']
    gap=r['open']
    if r['quest']==68872:gap+='。另缺固定獎勵品質'
    table.append(f"|{r['version']}|{r['station']}|[{r['quest']} {r['name']}](../../{package}/STATUS.md)|{gap}|{manifest[package]['patchCount']}|")
table+=['','從儲存庫根執行 `py -3 -B -X utf8 work/codex/expansion-handoff/pending-23/verify.py`。核對固定提交的主程式來源樹與可玩目錄識別碼、清單檔案、修補順序和結果摘要。這個檢查沒有重跑各包，也沒有做合併建置。','']
doc=here/'STATUS.md'
assert len([x for x in table if '](../../' in x])==23
doc.write_bytes('\n'.join(table).encode())
print(len(rows),len(manifest),checks)
