from pathlib import Path
import json,csv,re,collections,hashlib,subprocess
O=Path('work/codex/paths').resolve();R=O.parents[2];p=O/'refresh-paths.py';s=p.read_text(encoding='utf-8');s=s.replace("'local_untracked_source':{'work/quest-data/common.py':source_hashes['work/quest-data/common.py']}","'local_untracked_source':{'work/quest-data/common.py':{'raw_sha256':hashlib.sha256((R/'work/quest-data/common.py').read_bytes()).hexdigest(),'normalized_lf_utf8_sha256':source_hashes['work/quest-data/common.py']}}")
p.write_text(s,encoding='utf-8')
rows=list(csv.DictReader((O/'source-paths.csv').open(encoding='utf-8-sig')));files=json.loads((O/'proposed-files.json').read_text(encoding='utf-8'));patchset=set(files)
def redact(v):return re.sub(r'(?i)([A-Z]:[/\\]Users[/\\])[^/\\\s\"\']+',lambda m:m.group(1)+'使用者資料夾',v.replace('<使用者>','使用者資料夾'))
for row in rows:
 row['path']=redact(row['path']);f=row['file'];path=row['path']
 if 'nj4h96' in path:row['target']='素材包 nj4h96'
 elif f in patchset and ('D:/Download/FINAL' in path or 'D:\\Download\\FINAL' in path):row['target']='遊戲安裝／素材提取（原掃描空白處截斷；實值見補丁／報告）'
 elif f in patchset and ('D:/Download/remake' in path or 'D:\\Download\\remake' in path or '/d/Download/remake' in path):row['target']='專案根及專案內依賴'
 row['proposal']='local-quest-data.patch（本機 SHA 基準）' if f=='work/quest-data/common.py' else 'relocatable-paths.patch' if f in patchset else '未修改'
 if 'C:/x' in path or 'C:\\x' in path:row['relocation']='測試合成值，不能當實際依賴'
 elif f in patchset:row['relocation']='本輪提案處理；未實際套用／執行'
 elif f.endswith('net_guard.py') or f.endswith('store_overlay.py'):row['relocation']='OS 系統／瀏覽器位置，非專案根；需另核機器環境'
 elif f.startswith('src/Reimagined.Client/'):row['relocation']='舊自製用戶端，主線原版路線不執行；重啟舊工具才需處理'
 else:row['relocation']='保留歷史工具／測試硬路徑；搬家後執行該路徑會仍指向舊位置'
with (O/'source-paths.csv').open('w',encoding='utf-8-sig',newline='') as fp:
 w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
active=[r for r in rows if r['file'].startswith('work/original-client-run/') or r['file'] in {'Play-Original.ps1','work/original-front-build.sh','work/e14/run-suites.sh'}]
counts={'historical_full_scan_hits':181038,'filtered_code_hits':len(rows),'filtered_files':len({r['file'] for r in rows}),'active_front_including_tests_hits':len(active),'active_front_including_tests_files':len({r['file'] for r in active}),'filtered_rows_in_patch_files':sum(r['file'] in patchset for r in rows),'filtered_rows_unmodified':sum(r['file'] not in patchset for r in rows),'source_cs_hits':sum(r['file'].startswith('src/') and r['file'].endswith('.cs') for r in rows)}
(O/'inventory-summary.json').write_text(json.dumps(counts,ensure_ascii=False,indent=2),encoding='utf-8')
print(counts)
