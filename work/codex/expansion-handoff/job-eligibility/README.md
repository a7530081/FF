# 新職任務的原生職業資格

離線重播使用 153 筆任務，每筆測 42 個原生職業 ID。以滿足等級和前置的合成角色測試，636 組符合原生職業分類，5,790 組不符合。原先 AcceptBlock 讓後者全部通過；新入口明示啟用時全部拒絕。另有 6,426 組低一級測試，以及 167 組缺一個前置的測試，都維持原拒絕原因。

新增 NativeQuestEligibility.AcceptBlockForNativeJob 擴充方法。呼叫端在既有參數外提供實際選中的 ClassJob ID 及啟用旗標。原 AcceptBlock 的參數與實作保留；預設行為透過原方法取得。啟用後仍先遵守原有拒絕，再核對這批任務的原生條件。

- 直接對照台服 Quest 的 ClassJobCategory0/1、ClassJobLevel[0]/[1]、ClassJobRequired；ClassJobCategory 的 42 個布林與 ClassJob 1–42 的識別和縮寫。
- 153 筆的次要分類與次要等級均為 0。138 筆填了 ClassJobRequired，且對應分類的唯一命中就是該職業。其餘 15 筆未填 Required，按分類表藍本處理。3 筆分類許可全部 42 職業，12 筆分類許可 31 個職業。
- 所有判斷以當前選定的數值 ID 和縮寫為準。ClassJobParent 只讀作對照，未把衍生職業的資格自動轉給母職，也不代替轉職或職業解鎖。範圍外、次要條件非零或 Required 出現不同形態時，缺少此次證據，維持 OPEN。
- 此處只修正選職、等級與既有前置條件的接取判斷；沒有註冊任務或呼叫正式主機。

執行 py -3 -B -X utf8 generate.py 再執行 py -3 -B -X utf8 verify.py。使用相鄰 job-quests 的資料修補與本層 eligibility.patch，在獨立副本載入正式 QuestCatalog、編譯 main 的 Reimagined.Runs，並從本機原生表重新產生各組預期值。verified.json 記錄本次主線與結果。