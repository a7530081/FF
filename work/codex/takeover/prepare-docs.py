from pathlib import Path
import json,hashlib
R=Path.cwd();O=R/'work/codex/takeover';qdir=R/'data/original-client/quests/scenes'
allrows=[]
for qid in [66130,65575,65938,65643]:
 d=json.loads((qdir/f'{qid}.json').read_text(encoding='utf-8'));rows=[]
 for it in d['interactions']:
  rows.append({'seq':it['sequence'],'actor':it['actor'],'confidence':it['confidence'],'trigger':it['trigger'],'plan':it['playPlan'],'scenes':[{'scene':s['scene'],'role':s['role'],'isCutscene':s['isCutscene'],'cutscenes':s['cutscenes'],'talkLines':s['talkLines']} for s in it['scenes']]})
 allrows.append({'questId':qid,'name':d['name'],'interactions':rows,'unusedScenes':d.get('unusedScenes'),'readiness':d.get('readiness')})
(O/'scene-evidence.json').write_text(json.dumps(allrows,ensure_ascii=False,indent=2),encoding='utf-8')
d=next(x for x in allrows if x['questId']==65643)
lines=['結論：65643 的靜態場景與候選順序已整理；中段 order-dp 配對仍需擁有者逐一試播，不能因切換 cutscene 就宣稱解鎖。','', '讀到的類型、NPC/物件與場景號為 MEASURED-static；playPlan 的排序來源為結構／推論，下面試播策略標 INFERRED。','', '| 序列 | Actor/類型 | 候選場景 | 資料信心 |','| --- | --- | --- | --- |']
for i in d['interactions']:
 txt=', '.join(str(s['scene'])+(' 過場' if s['isCutscene'] else ' 對話/空handler' if not s['talkLines'] else ' 對話') for s in i['scenes']);lines.append(f"| {i['seq']} | {i['actor']['id']} / {i['trigger']} | {txt} | {i['confidence']} |")
lines+=['','建議試播（INFERRED）：先 0→1→2，確認接受時的 EventReturn 與任務 seq=1；這段有 offer 結構依據。中段先獨立測 scene 5 的 NPC 對話，再於同一狀態獨立測 scene 10（空handler）與 11（Cutscene 202），逐次關閉事件，記錄回傳狀態與畫面；不要把獨立測試直接當遊戲中的自動連播順序。最後才試 12（reward）及另一 NPC 的 13，對照 seq=255／完成回覆。','', '理由：scene 5、10、11、13 只有 order-dp；scene 10 的空handler 與 scene 11 的事件物件不能直接按數字拼成 NPC 對話鏈。場景由伺服器選，客戶端不會主動請求正確順序。實機前仍需Claude提供受控試播入口；本批未新增繞過規則的公開指令。','', '來源：data/original-client/quests/scenes/65643.json interactions[*]、unusedScenes、readiness；src 對話選取由 event_flow._scene_begin / scene_flow.SceneRun 執行。完整擷取見 scene-evidence.json。']
(O/'scene-order-65643.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
idx=json.loads((R/'data/territories/served-index.json').read_text(encoding='utf-8'))['territories']['w1t1'];npc=json.loads((R/'data/original-client/npcs/182.json').read_text(encoding='utf-8'));rt=json.loads((R/'work/codex/data-upload/runtime-cache.json').read_text(encoding='utf-8'))
(O/'territory-182.md').write_text('''結論：NPC 182 與共用 w1t1 快取存在；本批沒有把 182 硬接成 130。182 的完整規則服務與轉場仍 OPEN。

MEASURED-static：data/original-client/npcs/182.json，territory=182、bg=w1t1、mode=opening，含開場NPC；data/territories/served-index.json 的 w1t1 canonical=130，siblings 包含182，但 TerritoryCatalog.Load 只註冊canonical territoryId（Territories.cs:135–145）。runtime-cache.md 已列 w1t1 collision/markers/music，並非缺整張城市地圖。

缺的是182作為獨立服務區域的綁定／專屬層選用與182→130的合法轉場，不是可以隨意新增的碰撞檔。現有SceneRun的scene-zone-move請求也只寫記錄未發送（event_flow._scene_apply）。沒有可核對資料能保證複製130的出口、pop與可見層就是182的規則；本輪未開state內容去假裝驗證。

依任務19 C.5「缺資料的話這一小項改成報告，不要硬接」，此子項交付缺口報告，02沒有新增182 alias。必須由Claude先核對opening/uldah defines、182 listener與轉場，建立有條件註冊及對應檢查。未完成以前，OF_TEST_TERRITORY=182仍會記錄not served並回退，不能當66130完整實機流程入口。出生仍在主城130，沒有「已從182離開」的證據。
''',encoding='utf-8')
print('scene evidence and182 gap written')
