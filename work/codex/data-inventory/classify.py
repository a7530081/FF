import json,re,os,collections
from pathlib import Path
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent
meta=json.loads((O/'metadata.json').read_text(encoding='utf-8'));files=json.loads((O/'manifest.local.json').read_text(encoding='utf-8'));tracked=set((O/'source-files.local.txt').read_text(encoding='utf-8-sig').splitlines())
# Explicit producer families: evidence paths/line pairs are static, not an assertion that every file is unmodified output.
registry={
 'config/characters': [('tools/job_audit/build_creation_identities.py',64),('tools/job_audit/build_creation_outfits.py',96)],
 'config/jobs': [('tools/job_audit/build_creation_guide.py',122),('tools/story/build_battle_weather.py',70)],
 'config/story': [('tools/story/build_campaign.py',271),('tools/story/build_battles.py',193),('tools/story/build_battle_weather.py',70)],
 'config/towns': [('tools/territory/export_daynight.py',124),('tools/engine_route/town_daylight.py',63)],
 'config/travel': [('tools/engine_route/prepare_field_hunts.py',136),('tools/engine_route/prepare_mounts.py',110),('tools/job_audit/build_flight_regions.py',51),('tools/job_audit/build_mount_seat_scales.py',46)],
 'config/job-trials.json':[('tools/job_audit/build_job_trials.py',1)],
 'data/jobs/generated':[('tools/job_audit/build_skill_defs.py',85)],
 'data/jobs/spec-rotations':[('tools/job_audit/spec_rotations.py',28),('tools/job_audit/spec_rotations.py',235)],
 'data/jobs/curated':[('work/engine_jobs/make_curated.py',191),('tools/job_audit/apply_quest_gates.py',50)],
 'data/jobs/strategies':[('work/engine_jobs/make_strategies.py',1)],
 'data/jobs/rotations':[('work/lane-rotations/physical-dps/build_rotations.py',1)],
 'data/territories':[('tools/server/build_served_index.py',137),('tools/server/build_travel_index.py',1),('tools/territory/transport/build_transports.py',1),('tools/territory/npcs/build_npcs.py',1)],
 'data/story/msq':[('tools/story/build_msq.py',52),('tools/story/build_msq.py',662)],
 'data/story/scenes':[('tools/story/build_quest_scenes.py',32),('tools/story/build_quest_scenes.py',833)],
 'data/story/cutscenes':[('tools/story/build_cutscenes.py',1)],
 'data/story':[('tools/story/build_class_job_quests.py',1)],
 'data/original-client/quests':[('work/e25d/tools/build_playable_e25d.py',1)],
 'data/original-client/npcs':[('work/e24/quest-tools/build_playable_general.py',1)],
 'data/original-client/spawns':[('tools/original-client/build_spawns.py',1)],
 'data/original-client/travel':[('tools/original-client/travel/build_travel_data.py',24)],
 'data/original-client/duties':[('work/e24/tools/sheetq/gen_duty_eobjs.py',34)],
 'data/original-client/progression':[('work/lane-jobs/gen_progression.py',19)],
 'data/original-client/quest-battles':[('work/lane-scenes/build_quest_battles.py',14)],
 'data/original-client/items':[('work/e19/gen_item_actions.py',1)],
 'data/original-client/weather':[('work/e19/re-world/build_weather.py',1)],
 'data/original-client/catalogue':[('work/lane-catalogue/build_catalogue.py',18)],
 'data/original-client/store':[('tools/store/build_catalogue.py',1)],
 'state/conversion-cache/territories':[('tools/territory/build_scene.py',1)],
 'state/conversion-cache/towns':[('tools/engine_route/prepare_town_district.py',333)],
 'state/conversion-cache/field-hunts':[('tools/engine_route/prepare_field_hunts.py',136)],
}
headers=json.loads((O/'header-evidence.json').read_text(encoding='utf-8'))
for h in headers:
 if h['source_tool_mentions']:registry[h['file']]=[(p,1) for p in h['source_tool_mentions']]
# Verify paths and mark line1 as locator only, not a proved write location.
for key,items in registry.items():registry[key]=[{'tool':p,'line':line,'exists':(R/p).is_file(),'tracked':p in tracked,'role':'header/locator only; producer may preserve authored rules' if line==1 else 'static producer-family evidence; exact write coverage requires review'} for p,line in items]
rows=[]
for g in meta['groups']:
 p=g['path'];sources=[]
 for k in sorted(registry,key=len,reverse=True):
  if p==k or p.startswith(k+'/'):sources=registry[k];break
 if p.startswith(('state/original-client','state/server-v31','state/local-runtime','state/run-checks','state/server-checks','state/intermission-final')):
  cls='D/C/E';basis='執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定'
 elif p.startswith(('state/conversion-cache','state/cache')):
  cls='B/C/E';basis='轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建'
 elif p.startswith('state/'):
  cls='C/E 或 OPEN';basis='工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建'
 elif p.startswith('config'):
  cls='A/B 混合候選';basis='規則設定JSON；部分具產生／更新工具，初始手寫範圍及完整再生未證明'
 elif p.startswith('data/jobs/curated'):
  cls='A/B';basis='人工規約與工具輸出混合；make_curated保留既有kit欄位，不得當全可再生'
 elif p.startswith(('data/reference','data/jobs/reference')):
  cls='B/E';basis='參考／衍生稽核資料，不等於現行執行入口必要資料'
 elif sources:
  cls='B';basis='找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改'
 else:
  cls='OPEN(A/B/E)';basis='尚未唯一定位產生器／手寫來源；不以mtime推定作者'
 rows.append({'path':p,'category':cls,'basis':basis,'producers':sources,'regeneration_time':'OPEN：未執行或量測；無可靠歷史耗時；含解析／轉換者不可憑大小猜時間','oldest_mtime':g['oldest'],'newest_mtime':g['newest']})
(O/'classification.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
(O/'producer-registry.json').write_text(json.dumps(registry,ensure_ascii=False,indent=2),encoding='utf-8')
lines=['# 內容分類與產生工具','MEASURED-static：副檔名、檔頭工具路徑、程式位置與mtime。分類含INFERRED候選；無工具不證明手寫。父子目錄列僅供查核，不能相加。','所有重新產生耗時均OPEN：本輪禁止重新生成，亦未找到可信逐項計時。具產生器不代表可從Git及遊戲單獨重建，可能還依賴素材包、工具環境、schema或人工規約。','| 目錄 | 類別 | 依據 | 產生器／更新器（是否在Git） |','| --- | --- | --- | --- |']
for x in rows:
 tools='、'.join(f"{t['tool']}:{t['line']}（{'已追蹤' if t['tracked'] else '未追蹤' if t['exists'] else '本機不存在'}）" for t in x['producers']) or 'OPEN：未唯一定位'
 lines.append(f"| {x['path']} | {x['category']} | {x['basis']} | {tools} |")
(O/'classification.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(json.dumps({'classified_directories':len(rows),'producer_families':len(registry),'missing_tool_paths':[p['tool'] for group in registry.values() for p in group if not p['exists']]}))
