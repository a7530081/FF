# 33 場原生單人內容的組隊規則

本提案取代 arr-post/solo-party 的單場版本。兩版都新增 NativeSoloDutyParty.cs，只擇一套用。在獨立副本先套 arr-post/duty-867/cfc-867.patch、expansion-handoff/solo-instances/solo-instances.patch，再套本層 solo-party.patch。

對每場重新由本機台服 ContentFinderCondition 查資料列、區域、ContentMemberType、等級及同步，再反查 InstanceContent、TerritoryType 與一隊一人的 ContentMemberType。驗證通過的 33 筆資料包括 ARR 867 及後續版本的 32 場。完整場次 ID 見 verified.json。

NativeSoloDutyParty.Plan 預設關閉。明示啟用時核對要求的 CFC 與整份定義的 SHA-256；通過後依要求的有效職責建立第 0 隊第 0 格的一位玩家。原生依據是一隊一人，玩家的角色由呼叫端表明。各場的 LF 與 CRLF 指紋均已固定在類別中，沒有外部清單或註冊介面。定義內容變更後需重新審核並更新對應場次指紋。

執行 py -3 -B -X utf8 verify.py。獨立測具在私有索引中以主線 DutyCatalog 讀取 33 筆，編譯正式 DutyParty 與本層規則，實測 33 場 × 3 職責 × 2 換行均為一位玩家、零夥伴。測具拒絕 1,056 組場次與其他場定義的異配，以及修改副本 ID、人數、場地、等級和未知、關閉的請求，並重跑四人與八人編隊。這輪只驗隊伍規則；正式主機未連接此入口，進場、戰鬥、返場及進度均未實測。