import json,re,collections,datetime
from pathlib import Path
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent
meta=json.loads((O/'metadata.json').read_text(encoding='utf-8')); manifest=json.loads((O/'manifest.local.json').read_text(encoding='utf-8')); groups={x['path']:x for x in meta['groups']}
# Required paths are checked from the one metadata traversal, plus file lookup, no contents read.
required='''config/dungeons config/job-trials.json config/story config/travel config/characters/appearance.json data/jobs data/territories data/story/scenes data/story/msq data/tests/zone state/conversion-cache/territories state/conversion-cache/towns state/conversion-cache/field-hunts'''.split()
required += ['data/original-client/'+x for x in 'quests npcs spawns duties items travel store progression mounts weather opcodes-tc-7.3.json charamake-tc.json level-health.json monster-hp-v2.json monster-hp-v3.json monster-skills.json trait-damage.json thm-progression.json gauge-wire.json field-output-parity.json'.split()]
refs=json.loads((O/'source-evidence.json').read_text(encoding='utf-8'))
runtime=[x for x in refs if x['source'].startswith(('src/Reimagined.OriginalFront/','src/Reimagined.Runs/','src/Reimagined.Server/','src/Reimagined.Combat/')) or (x['source'].startswith('work/original-client-run/') and '/test_' not in x['source'] and '/sheets/' not in x['source'])]
additional=sorted({t for ref in runtime for t in ref['paths'] if t.startswith(('data/','config/','state/')) and '{' not in t and '%' not in t and t not in required})
filemap={x['path']:x for x in manifest};rows=[]
for key in required+additional:
 g=groups.get(key);f=filemap.get(key);children=[x for x in manifest if x['path'].startswith(key+'/')] if not g and not f else []
 count=g['files'] if g else (1 if f else len(children));size=g['bytes'] if g else (f['bytes'] if f else sum(x['bytes'] for x in children))
 evidence=[{'source':x['source'],'line':x['line']} for x in runtime if any(t==key or t.startswith(key+'/') for t in x['paths'])][:12]
 rows.append({'path':key,'required':key in required,'exists':bool(g or f or children),'files':count,'bytes':size,'source_evidence':evidence,'note':'Lexical reference; not proof that branch runs. Missing paths are not created.'})
(O/'runtime-paths.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
# Compact human annex of all first/second-level directory metadata and top ten each.
lines=['# 大小與組成（MEASURED-static）','統計包含遞迴後代；父子列不能相加。大小為邏輯位元組，非實體占用；沒有進入連結點。','受保護目錄只列檔案數與大小；它們的子目錄名稱、副檔名、最大檔案和時間不輸出。','| 路徑 | 檔案數 | 位元組 | 副檔名分布 | 修改日期範圍（UTC） |','| --- | ---: | ---: | --- | --- |']
for g in meta['groups']:
 if g['protected']:dist=dates='保護目錄：不檢查'
 else:
  dist='、'.join(f'{k}:{v}' for k,v in sorted(g['extensions'].items()))
  dates='—' if not g['oldest'] else datetime.datetime.fromtimestamp(g['oldest'],datetime.timezone.utc).isoformat()[:10]+'～'+datetime.datetime.fromtimestamp(g['newest'],datetime.timezone.utc).isoformat()[:10]
 lines.append(f"| {g['path']} | {g['files']} | {g['bytes']} | {dist} | {dates} |")
lines += ['','## 各目錄最大的10個檔案','只列檔名與大小；保護子樹不參加父目錄的最大檔案排名。']
for g in meta['groups']:
 if g['protected']:continue
 lines+=['',f"### {g['path']}",'','| 檔名 | 位元組 |','| --- | ---: |']+[f"| {x['path']} | {x['bytes']} |" for x in g['largest']]
(O/'sizes.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
# Each test gets direct + transitive static data refs, not just a suite-wide summary.
tests=json.loads((O/'test-dependencies.json').read_text(encoding='utf-8'))
lines=['# 測試資料需求（MEASURED-static／OPEN）','此清單來自逐檔路徑常數與本地import／ProjectReference；是保守候選，不保證動態路徑及最小fixture完整。沒有執行測試。','所有套件即使有data/config仍可能缺work歷史fixture、套件或state碰撞資料；不能宣稱只上傳data/config就完整通過。','']
for t in tests:
 direct=sorted({p for x in t['direct'] for p in x['paths']});indirect=sorted({p for x in t['inherited_candidates'] for p in x['paths']})
 lines += [f"## {t['test']}",'','直接資料路徑：'+('、'.join('`'+p+'`' for p in direct) or '未發現直接常數；不等於不需資料')+'.','間接候選：'+('、'.join('`'+p+'`' for p in indirect) or '無已解析路徑')+'.','另有檔名常數（基底／讀寫角色待對照）：'+('、'.join('`'+x['file_literal']+'`' for x in t.get('filename_literals_to_resolve',[])) or '無')+'.','依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。','']
lines += ['## 已知不能僅靠data/config解除的限制','','- Quests原檢查另讀work/e25c/out/playable-before-e25c.json等歷史fixture。','- Runs原測試有state真實存檔複製及state/evidence寫入，不能把私人成果當一般測試fixture上傳。','- Server原測試會寫state/server-checks，部分依賴轉換碰撞／markers；state不能整包上傳解決。','- Python有工作目錄歷史備份、原版exe/Kawari跨檢、瀏覽器／商城子程序等條件；離線資料充足不代表所有測試環境充足。','- 沒遊戲環境的可執行性需後續逐套件隔離驗證；本任務不建置或啟動服務。']
(O/'tests.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(json.dumps({'runtime_paths':len(rows),'required':len(required),'missing_required':[x['path'] for x in rows if x['required'] and not x['exists']],'size_groups':len(groups),'tests':len(tests)}))
