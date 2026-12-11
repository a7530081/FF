結論：NPC 182 與共用 w1t1 快取存在；本批沒有把 182 硬接成 130。182 的完整規則服務與轉場仍 OPEN。

MEASURED-static：data/original-client/npcs/182.json，territory=182、bg=w1t1、mode=opening，含開場NPC；data/territories/served-index.json 的 w1t1 canonical=130，siblings 包含182，但 TerritoryCatalog.Load 只註冊canonical territoryId（Territories.cs:135–145）。runtime-cache.md 已列 w1t1 collision/markers/music，並非缺整張城市地圖。

缺的是182作為獨立服務區域的綁定／專屬層選用與182→130的合法轉場，不是可以隨意新增的碰撞檔。現有SceneRun的scene-zone-move請求也只寫記錄未發送（event_flow._scene_apply）。沒有可核對資料能保證複製130的出口、pop與可見層就是182的規則；本輪未開state內容去假裝驗證。

依任務19 C.5「缺資料的話這一小項改成報告，不要硬接」，此子項交付缺口報告，02沒有新增182 alias。必須由Claude先核對opening/uldah defines、182 listener與轉場，建立有條件註冊及對應檢查。未完成以前，OF_TEST_TERRITORY=182仍會記錄not served並回退，不能當66130完整實機流程入口。出生仍在主城130，沒有「已從182離開」的證據。
