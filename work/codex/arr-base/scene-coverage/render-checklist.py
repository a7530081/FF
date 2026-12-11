"""Render the B6 review queue using the prepared local evidence."""
import json
from pathlib import Path
here=Path(__file__).resolve().parent
read=lambda name:json.loads((here/name).read_bytes())
qs={q['quest']:q for q in read('interactions.json')}
sched=read('schedule.json')
lines=['# B6 實機量測順序','','先依主線站號排序，同站選其他缺口少、個別量測數少的任務。同一站在三條路線出現時列出全部站號。沒有主線站號的職業及支線任務列在後面。站號為 roadmap.route_stations 的一基序號，括號內為 orderKey。','',
'表中第一筆是該任務的優先互動。每次記錄台服 build、任務、進入前後 seq、actor/實例與條件、伺服器指定的場景次序、各分支返回值。先有拒絕、重試與接受等實際觀察，才可定下該條分支。數量為完成步驟及歷史必測清單中，扣掉已由本機 VM 核對的純空視覺窗口後，仍要逐項觀察的筆數。若求正式分派號，所有必測列仍要量。','',
'| 路線及站號 | 任務 | 優先互動（序列／角色／候選場景） | 需逐項觀察 | 純空窗口 |','|---|---|---|---:|---:|']
for s in sched:
    q=qs[s['quest']]; locations='、'.join(f"{city} {idx}（{order}）" for city,idx,order,key in s['stations']) or '非主線'
    first=s['first']; cell='查 noScene、附帶觸發與其他門檻'
    if first is not None:
        r=q['rows'][first]; cell=f"{r['seq']}／{r['actor']}／{','.join(map(str,r['candidates']))}（表列 {first}）"
    lines.append(f"| {locations} | {q['quest']} {q['name']} | {cell} | {len(s['measure'])} | {len(s['sameEmptyWindow'])} |")
(here/'live-checklist.md').write_text('\n'.join(lines)+'\n',encoding='utf8',newline='\n')

