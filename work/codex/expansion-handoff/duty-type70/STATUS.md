# 副本共用圖層的類型 70

**MEASURED-static** 本機 Lumina 列舉把十進位 70（0x46）命名為 ClickableRange。「可點擊範圍」是格式名稱，不能據此判定遊戲中確實能點擊。5 份原始 planmap.lgb 共有 23 個直接引用，指向 10 份各含一個類型 70 實例的 SGB。沒有一筆能當成類型 9 的 BattleNPC 直接擺位。沒有增加敵群、修改主線或啟用服務。

|CFC|直接引用數|原始 SGB 名稱|類型 70 的實例編號|SGB 檔案位移，十進位位元組|
|---|---:|---|---|---:|
|88 真 俾斯麥殲滅戰|6|sgpl_a2fa_core|23|460|
|243 須佐之男殲滅戰|1|sgvf_e3fa_b1143|6|1304|
|652 終末幻想亞馬烏羅提|1|sgvf_n4d6_b1647|10|1236|
|746 魔術工坊瑪托雅工作室|9|sgvf_w_lvd_b0186|8|768|
|790 海德林殲滅戰|6|sgbg_k5fa_a0_cry01 至 06|依序 18、18、18、19、18、19|各 3908|

## 本機依據與衝突

- 專案目錄下的 `work/engine_route/Lumina-master/src/Lumina/Data/Parsing/Layer/LayerEnums.cs` 第 13、16、75–79 行分別列出 SharedGroup 6、BattleNPC 9、TargetMarker 68、ChairMarker 69、ClickableRange 70、PrefetchRange 71。同一檔案第 199 行的 SharedGroup 屬於另一個 TargetType 列舉，值為 9。首次驗證混入該列而中止，已將解析範圍限定為 LayerEntryType。這是本機格式對照，未取得官方類型說明。
- 同目錄 LayerCommon.cs 第 1451–1455 行讀取類型、實例編號、名稱與變換，第 1466 行將 BattleNPC 交給 BNPCInstanceObject。第 1385–1398 行雖有 ClickableRangeInstanceObject 宣告，第 1457–1490 行分派沒有該類型。因此只記錄類型及原始資料前 16 位元組，未把後續欄位解成形狀、敵人編號或其他行為。
- 早期 `tools/scene_bridge/lgb_probe.py` 第 14–15 行把 0x46 標成 PrefetchRange，鄰近的 TargetMarker、ChairMarker 編碼也不同。本機素材 `nj4h96/batch_scene.py` 第 7–10 行把 68、69、71 分別標為 TargetMarker、ChairMarker、PrefetchRange，未命名 70。這與 Lumina 的鄰近編碼一致。每份子資源另有 5 個 TargetMarker。即使來源層名稱含 bnpc 或 boss，亦不構成實際生成證據。

## 重現與後續

執行 `py -3 -B -X utf8 work/codex/expansion-handoff/duty-type70/verify.py`。基準 0011e28。按[前層索引](../duty-shared-groups/STATUS.md)與[副本來源](../../reference/r10-duty-settings/STATUS.md)限定範圍，不執行素材或 R10 內的程式。由 LGP1、SCN1 的群組、圖層、實例索引重定位，逐一對回父層實例、共享資源字串、子層類型、編號與座標變換。檔頭、引用、位移與 SHA-256 的核對結果見 [verified.json](verified.json)。主工作線重跑確認 ClickableRange 10 筆、上層引用 23 筆、直接敵人 0 筆。

**OPEN** 實際點擊、圖層生效條件、所屬目標與動態召喚。尋找直接敵人仍需同區可核對的生成點、名稱及模型對應。這些範圍不能用來補齊首領位置，也不能據此宣告副本沒有敵人。
