"""Cross-check expansion job-chain entry facts and selected expansion-specific system joins."""
from pathlib import Path
from collections import Counter
import argparse
from routes import ROOT,CODEX,DIRS,scan,read,dump
def build(version):
    out=CODEX/DIRS[version]/'routes'
    s=read(out/'summary.json')
    classes=dict(scan('ClassJob',[0,1,45]))
    nativeQ=dict(scan('Quest',[0,2,8,9,11,12]))
    jobs=[]
    for cid in {2:(34,35,36),3:(37,38),4:(39,40),5:(41,42)}[version]:
        name,ab,start=classes[cid]
        chain=read(ROOT/f'data/story/jobquests/{ab}.json')['chain']
        rows=[]
        for q in chain:
            id=q['id'];src=nativeQ[id]
            assert src[0]==q['name']
            raw=read(ROOT/f'data/story/quests/quests/{id}.json')
            assert [p['id'] for p in raw['requirements']['previousQuests']]==[p for p in src[3:] if p]
            rows.append(dict(id=id,name=q['name'],questExpansion=src[1],level=q['level'],previous=[p for p in src[3:] if p],issuer=raw['issuer'],kind=q['kind']))
        jobs.append(dict(classJob=cid,abbr=ab,name=name,jobStartingLevel=start,unlock=rows[0],chain=rows))
    dump(out/'new-jobs.json',jobs)
    cfcs=dict(scan('ContentFinderCondition',[1,45,43]))
    ts=dict(scan('TerritoryType',[29]))
    types=dict(scan('ContentType',[0]))
    systems={}
    for type in {2:(26,27),3:(29,),4:(30,),5:(37,38)}[version]:
        systems[types[type][0]]=[dict(cfc=i,territory=r[0],name=r[2]) for i,r in cfcs.items() if r[1]==type and ts.get(r[0])==[version]]
    if version==2:
        systems['刺魚漁場筆記']=[dict(row=i,territory=t[0],level=t[1],gatheringPointBase=t[2]) for i,t in scan('SpearfishingNotebook',[2,0,9]) if ts.get(t[0])==[2]]
    elif version==3:
        systems['DawnContent 同版迷宮']=[dict(row=i,cfc=r[0],territory=cfcs[r[0]][0],name=cfcs[r[0]][2]) for i,r in scan('DawnContent',[0]) if r[0] in cfcs and ts.get(cfcs[r[0]][0])==[3]]
    elif version==4:
        systems['開拓無人島']=[dict(quest=i,name=v[0]) for i,v in nativeQ.items() if v[1]==4 and '無人島' in v[0]]
    dump(out/'systems.json',systems)
    lines=[f"# {s['expansion']}靜態路線圖","",f"原生 Quest 與 ScenarioTree 共 {s['msq']} 個主線任務、{s['internalEdges']} 條版本內前置邊。{s['first']['id']}「{s['first']['name']}」起，{s['last']['id']}「{s['last']['name']}」止。版本外前置為 {s['externalPrerequisites']}。每站前置（含 all／any）與分支在 routes/main.json。","",
        f"主線場次指令對出 {s['duties']} 筆引用、{s['uniqueCfc']} 個 CFC；逐任務對照原生場次、區域與搜尋器名稱見 routes/duties.json。版本標籤與站數為 "+'、'.join(f'{k}（{v}）' for k,v in s['versions'].items())+"。同一標籤可涵蓋多個小改版。","",
        "新增職業入口依原生職業列、專案逐職鏈與 Quest 前置核對。起始職等與能接任務的職等分列。","",
        "|職業|起始職等|接職任務／任務等級|","|---|---:|---|"]
    lines += [f"|{j['name']}|{j['jobStartingLevel']}|{j['unlock']['id']} {j['unlock']['name']}／{j['unlock']['level']}|" for j in jobs]
    lines+=['','同版新增系統的候選資料見 routes/systems.json。各系統下列資料列可重建入場、任務或採集資料的查詢起點，實際行為待驗。']
    lines+=['','、'.join(f'{k} {len(v)} 列' for k,v in systems.items())+'。','','定義提案在 definitions/definitions.patch，逐階段保存 NPC、互動物、原生目標和未解條件；每個任務預設關閉。原版場景、獎勵與動態解鎖須由主端驗收。確認資料的用法為從儲存庫根目錄執行 py -3 -B -X utf8 work/codex/sb-base/tools/routes.py '+str(version)+'，再用同目錄 details.py、definitions.py 傳同一版本數字；verify.py '+str(version)+' --base 原始提交在獨立副本跑正式載入器及 ARR 回歸。']
    (out.parent/'roadmap.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    print(version,[(k,len(v)) for k,v in systems.items()],[(j['abbr'],len(j['chain'])) for j in jobs])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('version',type=int,choices=DIRS)
    build(p.parse_args().version)
