from pathlib import Path
import json,subprocess,hashlib
R=Path.cwd();O=R/'work/codex/event-enemy';W=O/'wt'
def git(*a):return subprocess.check_output(['git','-c','safe.directory='+W.as_posix(),'-C',str(W),*a])
base=git('rev-parse','HEAD').decode().strip();patch=git('diff','--binary');assert patch; (O/'event-enemy-wiring.patch').write_bytes(patch)
assert not git('diff','--check')
ready=json.loads((R/'data/original-client/quests/data-ready-e25d.json').read_text(encoding='utf-8')) if (R/'data/original-client/quests/data-ready-e25d.json').exists() else None
if ready is None:
 for p in (R/'work/e25d').rglob('data-ready.json'):
  ready=json.loads(p.read_text(encoding='utf-8'));break
old=json.loads((R/'data/original-client/quests/playable.json').read_text(encoding='utf-8'));caps={'guild-join','scene-zone-move','hand-over'}
added=[q for q in ready['quests'] if set(q.get('waitsForFront',[]))<={'event-enemies'}] if ready else []
count={'baseline':len(old['quests']),'added_event_only':len(added),'predicted':len(old['quests'])+len(added),'quests':added,'basis':'data-ready-e25d waitsForFront; full generator rerun in task19'}
(O/'capability-count.json').write_text(json.dumps(count,ensure_ascii=False,indent=2),encoding='utf-8')
files=git('diff','--name-only').decode().splitlines();e=[]
for f in files:
 p=W/f; e.append({'path':f,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
(O/'evidence.json').write_text(json.dumps({'base':base,'patch_sha256':hashlib.sha256(patch).hexdigest(),'files':e,'before':json.loads((O/'before-result.json').read_text()),'after':json.loads((O/'final-result.json').read_text()),'front_build_exit':0},indent=2),encoding='utf-8')
report=f'''結論：已完成隔離副本中的 K1 事件敵人接線，未套用主工作資料夾。（MEASURED-static）
能力清單及兩處固定任務數均未改；未開能力時既有流程保持原路徑，新增檢查覆蓋此條件。
Quests.Checks：修補前 42/42，修補後 46/46；OriginalFront 建置成功，0 警告、0 錯誤。
修補起點 `{base}`；`event-enemy-wiring.patch` 含六檔與四項新增檢查。
未啟動遊戲、OriginalFront self-test、Server.Checks 或任何監聽服務。實機仍未測。

## 修改與依據

| 檔案 | 修改、依據與界線 |
| --- | --- |
| src/Reimagined.Runs/ClientQuests.cs | 讀 eventEnemy.placement，檢查 Level 列、Type=9、座標與 territory；無資料不猜位置。（MEASURED-static） |
| src/Reimagined.Runs/RunService.Quests.cs | 查當前 K1 未記功成員，建立 StoryQuestSpawn；放棄時移除 active entry。（MEASURED-static；native 放棄封包接線 OPEN） |
| src/Reimagined.OriginalFront/QuestHost.cs | 伺服器死亡回呼依 qq<quest>.<seq>.<Level>.<incarnation> 識別，檢查當前 seq 後呼叫既有 QuestEventEnemyKill；一般 QuestKill 保留。接受/推進/同步後重整。（MEASURED-static） |
| src/Reimagined.OriginalFront/Program.cs | 傳入怪物 ID；登入與換區 RememberStart 接重整；同現有 quest-update 輸出。（MEASURED-static） |
| src/Reimagined.Server/FieldWorld.QuestSpawns.cs | 保留舊路線預設行為；新分支清掉過期交戰成員，每次生成使用新 incarnation；等級/HP/Strike 採既有 quest-level 規則。（INFERRED，待實機確認強度） |
| tests/Reimagined.Quests.Checks/Program.cs | 65938 真實 placement、身分格式、關閉能力無 callback，以及接受/擊殺/重複/錯名/錯 seq/放棄/完成重整。引擎檢查不等於畫面驗收。 |

## 資料與能力

65938：Level 3927183，territory 134，BNpcName 962，BNpcBase 39；資料在 definitions-e25d.json 的該任務 seq=1。原始重複成員由載入器按 Level 去重；本次不把整份含未備妥定義當可玩清單載入。
要開放，`event_flow.py` 的 SUPPORTED_CAPABILITIES 與 `ClientQuests.cs` 的 FrontServedCapabilities **同批各加 `event-enemies`**，然後重跑既有產生器及兩處任務數檢查。文件單數 event-enemy 與磁碟不符，以磁碟複數為準。
目前 data-ready 的單獨能力條件推算新增 {len(added)} 筆，164 → {164+len(added)}；詳 capability-count.json。這是靜態候選數，實際重跑產生器由任務19再核對；與 cutscene 合併開放可能另有組合候選。

## 尚待實機／審查

- 65938 接任務後，怪是否出現在 Level 指定位置、名稱與模型是否正確；缺模型時現有 ambient fallback 未保證唯一。
- 打倒後 398/820 任務日誌是否推進；重登/離區/放棄/完成是否清怪與解除交戰；native 放棄封包目前無接線證據。
- 名牌任務標記欄位、生成觸發窗口、強度與所有視覺表現仍 OPEN；本修補沒有新增前端偽造擊殺 op。
- K2（事件敵人加對話目標）維持既有封鎖，不宣稱這條路已通。

重跑：`python -B work/codex/event-enemy/check.py <新標籤>`（需重建副本並套本 patch、使用本機既有 SDK）。原始建置記錄留本機 *.local.log，不上傳。查核結構化證據見 evidence.json。
'''
(O/'report.md').write_text(report,encoding='utf-8');(O/'STATUS.md').write_text('結論：完成。Quests 42/42 → 46/46，前端相依建置成功；patch 未套用主線。\n產物：report.md、event-enemy-wiring.patch、evidence.json、capability-count.json。\n下一步：任務19重疊測試；實機、能力開放及主線套用待Claude／擁有者。\n',encoding='utf-8')
p=R/'work/codex/REPORT.md';s=p.read_text(encoding='utf-8');s+='\n## 任務18：事件敵人接線\n\n離線 Quests.Checks 42/42 → 46/46；OriginalFront 建置通過。\n未改能力清單與固定任務數，主資料夾不變。\n產物：event-enemy/report.md、event-enemy-wiring.patch、evidence.json。\n待決：event-enemies 開放與 native 放棄路由、所有畫面驗收交由Claude／擁有者。\n';p.write_text(s,encoding='utf-8')
p=R/'work/codex/.gitignore';s=p.read_text(encoding='utf-8');s+='\n/takeover/wt/\n/takeover/out/\n/takeover/tmp/\n/pack11/tmp/\n';p.write_text(s,encoding='utf-8')
print(json.dumps({'base':base,'patch_bytes':len(patch),'event_only_added':len(added)}))
