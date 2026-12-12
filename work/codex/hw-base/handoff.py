"""Check the HW stack against an independent Git index and render the three handoff tables."""
from collections import defaultdict,Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
HW=Path(__file__).resolve().parent
ROOT=HW.parents[2]
def read(p):return json.loads((HW/p).read_bytes())
def emit(name,data):(HW/name).write_text(data,encoding='utf-8')
def main():
    duties=read('03-duty-results/manifest.json')
    packs=[HW/'01-definitions/01-definitions.patch',HW/'02-post-definitions/02-post-definitions.patch',
          *sorted((HW/'03-abilities').glob('*.patch')),*[HW/'03-duty-results'/d['patch'] for d in duties],HW/'05-jobs-systems/jobs-flight.patch']
    assert len(packs)==len(set(packs))==27
    G=['git','-c','safe.directory='+ROOT.as_posix()]
    with TemporaryDirectory(dir=HW) as td:
        repo=Path(td)/'private'
        subprocess.run(G+['clone','--quiet','--shared','--no-checkout',ROOT,repo],check=True)
        git=G+['-C',str(repo)]
        base=subprocess.check_output(git+['rev-parse',sys.argv[1]]).decode().strip()
        subprocess.run(git+['read-tree',base],check=True)
        for p in packs: subprocess.run(git+['apply','--cached',p],check=True)
        paths=subprocess.check_output(git+['diff','--cached','--name-only',base]).decode().splitlines()
        assert 'data/original-client/quests/playable.json' not in paths and 'data/original-client/duties/index.json' not in paths
    def verification(p):
        group=p.parent.name
        return {'03-duty-results':'03-duty-results/verified.json','03-abilities':'03-abilities/verification.json','05-jobs-systems':'05-jobs-systems/verified.json'}.get(group,group+'/verification.json')
    order=['# 蒼天修補套用順序','',f'在獨立索引 {base[:10]} 已整鏈套過 27 層。全部為提案，正式任務清單與副本索引均未變動。單層基準與正反例見各列驗證紀錄。依表在獨立副本使用 git apply --check、git apply；完整重驗可執行 handoff.py <基準提交>。','','|順序|修補|原驗證基準與紀錄|','|---:|---|---|']
    for i,p in enumerate(packs,1):
        path=p.relative_to(HW).as_posix();v=verification(p)
        order.append(f"|{i}|[{p.name}]({path})|[{read(v)['base'][:10]}]({v})|")
    emit('apply-order.md','\n'.join(order)+'\n')
    main=read('routes/main.json'); abilities={q['id']:q for q in read('abilities/quests.json')}
    fully=set(read('abilities/summary.json')['fullyPlacedActorCandidates'])
    cfc=defaultdict(list)
    for row in duties:cfc[row['quest']].append({k:row[k] for k in ('cfc','seq','zone','name')})
    status=[]
    live=['# 蒼天實機驗收順序','','正式入口、受控派發及測試區由 Claude Code 整合，現況第一站 67116 未列入正式可接清單。以下是假設可到達指定階段時的觀察順序。受控播片僅確認畫面；自然互動需另記目標、序列與服務端結果。','','|站|任務與操作|通過與缺口|','|---:|---|---|']
    for pos,q in enumerate(main,1):
        n=q['id'];a=abilities[n];first=next((t for t in a['todos'] if t['seq'] not in (0,255)),None)
        reason='全部列出的 NPC 擺位能對應；待觀察自然選場、階段與回報。' if n in fully else '缺從接取到回報的可重現服務端分派，未加入正式可玩清單。'
        if cfc[n]:reason+=' 需同場確認尾王死亡、勝利與各指定序列。'
        if a['questBattles']:reason+=' 需確認任務戰鬥進場、敵群與返回。'
        step=first['seq'] if first else 0
        targets=sorted({v['id'] for v in first['target']}) if first else []
        status.append(dict(id=n,name=q['name'],group='main',station=pos,previous=a['previous'],join=a['join'],status='等實機' if n in fully else 'OPEN',
            reason=reason,firstSeq=step,target=targets,issuer=a['issuer'],report=a['report'],duties=cfc[n],
            questBattles=[x['id'] for x in a['questBattles']],definitions='01-definitions' if q['genre']==3 else '02-post-definitions',activated=False))
        live.append(f"|{pos}|{n} {q['name']}，向 {a['issuer'].get('base')} 接取，核對階段 {step} 的目標 {targets}。|{reason}|")
    for kind,path in [('job','routes/jobs.json'),('other','routes/side.json')]:
        for q in read(path):
            status.append(dict(id=q['id'],name=q['name'],group=kind,status='OPEN',previous=[p['id'] for p in q['previous']],
                reason='已盤點原生前置；逐階段定義與原版派發待證。',journal=q['journal'],activated=False))
    assert len(status)==len({q['id'] for q in status})==820 and len(main)==138
    emit('quest-status.json',json.dumps(status,ensure_ascii=False,indent=1)+'\n')
    emit('live-batch.md','\n'.join(live)+'\n')
    print(base,len(paths),Counter(q['status'] for q in status))
if __name__=='__main__':main()
