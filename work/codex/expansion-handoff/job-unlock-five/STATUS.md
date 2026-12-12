# 五職解鎖與首個限職任務

**套用方式二選一**　兩種方式都先套至 job-native-accept/snapshot.patch。已有三職版時，沿用 job-unlock-report/grant.patch 後只加本目錄 extend.patch。沒有三職版時，可直接用本目錄 grant.patch。請勿疊加兩個 grant.patch。兩份獨立副本都通過同一組 315 項斷言，RunService.Quests.cs 的 LF SHA-256 相同，見 verified.json 的 sourceHashes。

MEASURED　基準 f068cab4。從根目錄執行 `py -3 -B work/codex/expansion-handoff/job-unlock-five/verify.py`。沿用 [三職前置與兩個開關](../job-unlock-report/STATUS.md)，在 grant.patch 後試套 [extend.patch](extend.patch)。未改主程式。五職共 315 項斷言，均測關閉拒絕解鎖、啟用後回報、重開、換職、限職任務至回報及延後重送。

|新增職業|前導|解鎖|起始等級|下一任務|技能名稱與等級核對|
|---|---|---|---:|---|---:|
|占星術師 AST 33|67659|67548|30|67549|47|
|武士 SAM 34|無|68095|50|68096|39|

兩筆 ClassJob.UnlockQuest 與 StartingLevel 均和職業提案及後續任務對應。占星術師的職業 JSON 沒有裁減。武士的 comboPositionalPotency 在 7481、7482 的等級綁定無處理程式，測試副本另排除該兩處及 13 個 gameplay 鍵。逐項見 [verified.json](verified.json) 的 audit。未執行參考線程式。

INFERRED　沿用成功回報時授予，預設關閉。合成角色從 50 級 GLA 起步，必要時預置 65964。五職數字已含前三職。

OPEN　完整戰鬥目錄、實際職業授予與換職時機、自然前置、實機仍待驗。此副本僅供任務重播。
