# 拉哈布雷亞討伐戰的一人隊伍提案

獨立規則 NativeSoloDutyParty.Plan 預設關閉。明示啟用時，只為已核對的 CFC 867 建立第 0 隊第 0 格的一位玩家，沿用玩家的 tank、healer 或 damage 角色，夥伴數為零。

原生 CFC 867 對到 InstanceContent 5061、場地 1052、ContentMemberType 1，後者為每隊一人、共一隊。呼叫者提供該場已審核定義的原始位元組，規則核對整份定義的 SHA-256；容許檔案原有的 LF 或 Windows CRLF。資料若變更，需要重新核對並更新指紋。本提案不需要信任呼叫者自報的參戰人數。現有四人與八人組隊仍經原入口處理。

duty-packets.md 點名 ClientDuties.cs，因此修補僅新增 NativeSoloDutyParty.cs。尚無正式主機呼叫、註冊、進場、結算或任務進度變更。

執行 py -3 -B -X utf8 verify.py。驗證器將此修補與相鄰 duty-867 的資料修補套入獨立副本，載入原生表，編譯當下主線的正式 DutyCatalog／DutyParty、提案與 Checks.cs。正例涵蓋三個玩家角色及兩種換行；反例涵蓋未啟用、未知／四人／八人場次、把 5061 或 1052 錯當 CFC、未知角色、空資料、修改 ID／人數／場地／等級／名稱。另驗證既有四人八人隊各有一位玩家。