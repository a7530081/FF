# 曉月物件路線相容修補

靜態核對與兩組獨立副本合併重播通過。預設關閉，未註冊，實機 OPEN。

## 套用順序

依 `contracts.json` 的 patches 清單套用九份共同依賴各一次，再套用 `ew-base/object-routes/lunarobject.patch` 和 `ew-base/lunar-compat/lunarpair.patch`。後者完整取代 `ew-base/two-objects/lunarobject.patch`，兩者不可同套。若舊版已套用，請從乾淨副本重建。所有來源都保留原樣。

| 來源 | 任務 | 契約差異 |
| --- | --- | --- |
| object-routes | 69895、69944、69955、69993、70277 | LunarObjectVisit。前置為陣列，獎勵選項含品質。觀測含使用、交易及持有量，步驟含選單陣列。 |
| two-objects → lunar-compat | 70129、70211 | LunarPairVisit。單一前置，選項與數量分列。步驟含隊伍、缺證及選項數，另有演員、物件事件回執。 |

兩份資料模型無法共用同名型別。保留第一份原名，第二份更名為 LunarPairJourney.cs，包含 LunarPair、LunarPairPath、LunarPairStep、LunarPairObservation、AttachLunarPair 及 lunarPairHost。另將 ResolvedCast、ObjectEvent、兩個 Attach 方法及兩個私有來源欄位與 dt-base/six-returns 隔離。完整 14 項替換及三份契約見 `contracts.json`。此處沒有補齊宿主證明。70211 如使用另案 70211-bindings，優先使用該路線，同一任務僅選一條入口及領獎路徑。

## 重現

在儲存庫根目錄使用下列命令。第一行重建本目錄兩份輸出，第二行只比對。產生器會檢查來源模板、路線 ID、共同依賴、名稱隔離、字串與反向還原，雜湊採 UTF-8、LF。

```powershell
py -3 -B -X utf8 work/codex/ew-base/lunar-compat/verify.py --generate
py -3 -B -X utf8 work/codex/ew-base/lunar-compat/verify.py
```

獨立副本可用 `verify.py` 的 `rename(text)` 轉換 two-objects 的 Probe.cs。兩份原始 Probe 都讀 lunarobject.json，應分開測試目錄並各放對應的 plans，避免覆蓋。不可將兩份 Probe 原樣放進同一個頂層程式。

## 合併重播入口

`py -3 -B -X utf8 work/codex/ew-base/lunar-compat/replay.py --base 63e94e35` 會另加 dt-base/six-returns/dawntrail.patch，對兩份曉月 Probe 各用全新的離線副本及各自的前置任務測試資料。LunarObjectProbe 原樣保留，LunarPairProbe 同步換名並隔離測試檔案名稱與操作編號。兩者都讀原 verified.json 的 plans，先核對來源，結果見 replay.json。僅 WriteEnvelope 發生 Windows 1175 時重置計數並以新合成檔重試，每案最多再試兩次。兩組分別重試 4 次與 1 次，原始檔案替換問題仍待處理。

重播符合原基準，依序為 27052 檢查、16473 拒絕、109 領獎，以及 5908 檢查、4580 拒絕、28 領獎。這些是合驗比對目標，不計為新增任務。
