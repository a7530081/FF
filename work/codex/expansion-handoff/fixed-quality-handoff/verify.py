"""Reconcile published evidence and patch order. Does not apply or rebuild anything."""
from pathlib import Path
from hashlib import sha256
import subprocess, json, re
if not __debug__:raise RuntimeError("assertions required")
here=Path(__file__).resolve().parent
work=here.parents[1]
base="c033aafd"
def git(*args):
    return subprocess.check_output(['git',*args],cwd=work.parents[1])
def source(ref):
    return git('rev-parse',ref+':src/Reimagined.Runs',ref+':data/original-client/quests/playable.json').decode().splitlines()
def content(path):
    return git('show',base+':work/codex/'+path).decode('utf8')
def digest(raw):
    return sha256(raw).hexdigest()
sourceIds=source(base)
core='expansion-handoff/fixed-quality-15'
review=json.loads(content(core+'/verified.json'))
quality=core+'/quality.patch'
assert review['result']['matched']==38 and review['registered'] is False and review['live'] is False
ids={row['Quest']:row for row in review['cases']}
assert len(ids)==15
targets={67695:48,68017:64,68035:48,69176:144,69183:36,69904:6,69915:2,69938:30,69952:12,70414:2,70429:16,70448:60,70452:32,70465:72,70484:2}
assert set(ids)==set(targets)
files={}
for line in git('ls-tree','-r',base,'--','work/codex/').splitlines():
    if b'\twork/codex/' not in line: continue
    header,path=line.split(b'\twork/codex/',1)
    files[path.decode()]=header.split()[2].decode()
table=['|任務與交接|固定欄|本件合成結算|全包含回歸|基準|','|---|---|---:|---:|---|']
rows=[]
for link in review['links']:
    n=link['id']
    folder=link['reference'].split('/')[0]+'/'+str(n)+'-quality'
    raw=content(folder+'/verified.json')
    package=json.loads(raw)
    assert package['registered'] is False and package['live'] is False and package['synthetic']
    assert source(package['base'])==sourceIds
    order=package['patches']
    assert len(set(order))==len(order) and order.count(quality)==1
    assert order.index(quality)<len(order)-1
    assert str(n) in raw
    result=package['result']
    assert result['paid']>=targets[n] and result['denied']>0
    if 'mealCount' in result:assert result['mealCount']*2==targets[n]
    if n==67695:assert result['qualities']==[12]*4
    if n==68035:assert result['orders']==48
    if n==69176:assert result['high']==72
    status=folder+'/STATUS.md'
    assert 'OPEN' in content(status)
    summary='、'.join(f"{v['Item']} × {v['Count']}" for v in ids[n]['Fixed'])
    table.append(f"|[{n} {link['name']}](../../{status})|{summary}|{targets[n]}|{result['paid']}|{package['base']}|")
    fingerprint=digest(json.dumps([(p,files[p])for p in order+[folder+'/verify.py',folder+'/Probe.cs']]).encode())
    rows.append(dict(id=n,package=folder,quality='OPEN',routeCases=targets[n],packageResult=result,
        verifiedSHA256=digest(raw.encode()),orderedBlobDigest=fingerprint,patchCount=len(order)))
assert len(rows)==15 and len(set(x['id'] for x in rows))==15
stats=dict(cases=sum(targets.values()),payments=sum(r['packageResult']['paid'] for r in rows),checks=sum(r['packageResult']['checks']for r in rows))
out=dict(base=base,live=False,registered=False,stats=stats,commonBlob=files[quality],rows=rows)
report=['# 固定獎勵品質交接','',f"MEASURED　基準 {base}。15 件、16 個固定欄，共 {stats['cases']:,} 次目標任務合成結算。含包內其他任務回歸共 {stats['payments']:,} 次結算、{stats['checks']:,} 項檢查。未計入共用核對器本身的單元檢查。",'',
'逐包以獨立副本驗證，預設關閉。請按該包 verified.json 的 patches 順序重播，每包都含一次[固定欄核對器](../fixed-quality-15/STATUS.md)。各包有重疊的前置或同名修補，尚未測試合併建置。','',*table,'',
'本件數量按各 Probe.cs 的目標任務迴圈計算。全包欄取各包 paid，包含回歸，不能視為不同的任務數。此索引驗證已提交檔案、程式與目錄基準、套用順序及各次執行的結果，沒有重新執行各包。','',
'OPEN　實際品質仍需同次交件的普通與 HQ 前後件數、任務、角色、操作編號及完成狀態。67695 分開記兩欄，68017 包含所選與其餘三個選項。缺件、混合或來源不清時不推定品質。','']
for filename,body in [('STATUS.md','\n'.join(report)),('verified.json',json.dumps(out,indent=2)+'\n')]:
    f=here/filename
    if f.exists():assert f.read_text(encoding='utf8')==body
    else:f.write_bytes(body.encode())
print(stats)
