# 坐騎與寵物

MEASURED-static：RunService.Travel.cs:229 的 UnlockMount 驗證可用列並儲存擁有集合。Mount 寫入單一 Mounted ID，ClientTravel.cs:201 的 MountBlock 檢查解鎖、已上騎、水中、戰鬥、室內及當前地區；Dismount、ForceDismount 清除乘客與自行騎乘的隊員。坐騎解鎖持久化，會話清理由 ClientTravelState.ClearSession 負責。角色進入游泳狀態的舊路徑僅清除乘客字典，未清隊員坐騎、未回報獲釋乘客。新補丁在既有 Water(swim) 路徑同步清理兩個集合並回傳實際釋放的乘客。飛行進水由其他路徑處理。

MEASURED-static：Mount 451 列，Singular 取原文，例如「專屬陸行鳥」、「古卜」。Order 是解鎖位排序，ExtraSeats、IsAirborne 及 ModelChara 分別為額外座位、飛行屬性與模型關聯。Companion 568 列，直接採 EXH 第一個實體文字欄 Column0，例「微炸彈」、「自走人偶001號」。原生列存在不足以授予擁有權。收藏寵物與騎乘中的 AI 隊友有各自的集合。

MEASURED-static：work/original-client-run/store_flow.py:50–51、266–273 的既有純函式以 CT 102 加 Companion row 輸入，已擁有才回 AC 270 加 row，CT 103 回 AC 270 加零。測試核對 payload 類型及數值。解鎖旗標由規則資料至 PlayerSetup、ACS 271 的既有對照可見 tools/store/build_catalogue.py:63；坐騎專用 ACS 903 使用 Order。INFERRED：原版顯示與渲染時刻需同場驗收。OPEN：乘客下騎動畫、召喚寵物後跨區或重登的可見狀態，尚未用原版實測。沒有新增封包。
