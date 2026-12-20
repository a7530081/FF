# 2.0 三城試驗設定

預設關閉。三城有 12 組基礎設定，含 37 個相異試驗任務。離線檢查已確認前端可載入這些任務、場景與所需功能。主機地形、實際戰鬥、轉場和獎勵仍需另外驗證。

## 隔離版沙斯塔夏預檢

2026-12-20。第七場使用隔離主機套件 `v2-ae72d205088dc093`，前端 `aadf0d26`。共用原專案資料，只接受指定隔離目錄連回同一專案的 data。程式、設定與版本索引分開校驗，另外檢查 flight_packets.py 的實際載入路徑及 CFC 4 的資料映射。詳見[實測與修正](../../takeover3/sastasha-live7.md)。新版 [verify_release.py](../verify_release.py) 的 `--session` 會檢查 15 份相依程式、啟動腳本實際選擇的版本、套件和 90 組設定日誌。

三組額外觀察選項由 `content_profiles.py` 處理，獨立於下表的 12 組基礎設定。只用符合角色路線的一組 `uldah-sastasha-check`、`gridania-sastasha-check` 或 `limsa-sastasha-check`。沿用原本的 `*-sastasha` 等級與前置，另選用 `OF_SASTASHA_PRESENCE=1`、`OF_E27_LOOT_COFFERS=1`、`OF_DUTY_ENTER_ARG=1`、`OF_DUTY_SASTASHA_GATE=1`、`OF_DUTY_EOBJ_HANDLER=coral` 和 `OF_DUTY_WIRE=spawnid,acs-late,finder`。不自動確認，不授予進度。一般啟動器仍清除外部 OF 設定。

在專案根目錄執行以下離線檢查。預檢會要求版本、選定的城市名稱及只檢查不啟動的結果同時符合，不能用一般入口成功代替。

```powershell
& work/original-client-study/venv/Scripts/python.exe -I -S -B -X utf8 work/codex/integration/arr-profile/check_isolated.py live-65781004
foreach ($city in 'uldah','gridania','limsa') {
    & work/codex/integration/arr-profile/check_local_duty.ps1 -Session live-65781004 -City $city
}
```

- 本輪專案和隔離副本共 80 組設定逐一相符，三城預檢皆成功。另以原入口執行一般預檢亦通過。各城主機離線載入 199、202、203 份任務定義，各含 6 份副本定義。
- 設定測試 22 項、依賴測試 63 項、登入同步 5 項通過。三城設定使用現有主機離線驗證。原套件 1,531 項為既有自測紀錄，不重計入本輪。
- 8e663f3d 已實測入口與撤退。[第六場](../../takeover3/sastasha-live6.md)確認互動，[第七場](../../takeover3/sastasha-live7.md)用搜尋器出發並正常通關、領取物品與退出。辭退後重排與確認窗自動收起仍有問題，見[下次合併觀察](../../takeover3/live-batch-next.md)。

## 選單

只選一個名稱。每欄包含左側階段，括號內為額外載入的試驗任務數，原有 playable.json 不變。

| 起始城市 | 出使 | 沙斯塔夏 | 塔姆・塔拉 | 銅鈴銅山 |
|---|---|---|---|---|
| 烏爾達哈 | `uldah-envoy` (9) | `uldah-sastasha` (10) | `uldah-tamtara` (11) | `uldah-copperbell` (12) |
| 格里達尼亞 | `gridania-forest` (12) | `gridania-sastasha` (13) | `gridania-tamtara` (14) | `gridania-copperbell` (15) |
| 利姆薩 | `limsa-envoy` (13) | `limsa-sastasha` (14) | `limsa-tamtara` (15) | `limsa-copperbell` (16) |

三個副本依序加入 65781、66213、66196，最後一個需要 QB44。模擬接任務至 66046 後，下一個 66154 在選單外。保留原有後續離線試驗，沒有將後續候選或 3.0 以後的任務加入此選單。

## 共用介面

來源為 `work/original-client-run/arr_profile.py`。呼叫端在兩個進程啟動前各自完成以下檢查，共用同一份從原始設定產生的覆蓋值。

```python
import arr_profile

name = base_env.get(arr_profile.SELECTOR, "")
patch = arr_profile.resolve(base_env)
for child_env in (host_env, front_env):
    child_env.update(patch)
    arr_profile.validate(child_env, expected_profile=name,
                         exists=lambda path: (project / "data" / "original-client" / path).is_file())
```

- `base_env` 是兩端共用的原始選項，包含 `OF_ARR_PROFILE`。完成各端設定後再核對，任一端出現 `ValueError` 就不要啟動。使用本次專屬的環境副本，避免殘留到下一場。
- 沒有選擇或空字串會得到空覆蓋。明選時不可混入舊版 `OF_ARR_LIVE_ULDAH=1`、手動 `OF_QUEST_TRIAL`、不同的任務戰鬥與副本條件或測試輔助。只呼叫一次 `resolve`，後續用 `validate` 比對。
- `exists` 對已選副本檢查任務、場景、副本、生成點檔案是否存在，以及是否有重複生成來源。主機仍須檢查生成資料集、地形 1036／1037／1038 和銅鈴後的 QB44。若主機拒絕任何 ID，前端不可單獨視為已開放。
- 主機入口為 `src/Reimagined.OriginalFront/Program.cs` 的 `QuestTrial.FromEnvironment`、`QuestTrial.Resolve` 和 `QuestCatalog.LoadTrial`。前端入口為 `work/original-client-run/bridge_front.py` 的 `_events_build`。兩端讀相同的任務 ID 與開關。這份工具不會自行執行啟動器。

## 離線核對

在專案根目錄執行以下檢查。列出設定只會輸出選單或覆蓋字典，不會在系統設定環境變數。

```powershell
$python = '.\work\original-client-study\venv\Scripts\python.exe'
& $python -B -X utf8 work/original-client-run/arr_profile.py --list
& $python -B -X utf8 work/original-client-run/arr_profile.py --profile limsa-copperbell
& $python -B -X utf8 work/original-client-run/test_arr_profile.py -v
& $python -B -X utf8 work/codex/takeover3/arr-cities/offer_check.py
```

2026-12-17 複驗結果

- 七項單元測試皆通過。12 組逐一比對新增的任務與場景，覆蓋初始關閉、候選排除、跨城市錯配、手動覆蓋、缺少必要開關、缺檔與雙重生成來源。
- 測試依 `EventFlow` 初始化順序核對 65645 的交感與 65856 的多次交付。只檢查任務資料載入會漏掉這兩項能力。
- 原有 276 條可接任務檢查在抽取設定前後均通過。數字包含既有的後續測試組合。角色為模擬 50 級與前置已完成，不能推論任務能依正常等級一路通關。

## 集中實機確認

每城選一名對應職業，利姆薩優先秘術師，確認入門及交感、烏爾達哈多次交付與格里達尼亞任務戰鬥。三城匯流後共用一場路線，依序看三個副本進場、正常擊敗尾王、退出後任務更新及 QB44 回城戰鬥。若某步卡住，記錄所選名稱、任務 ID、階段及兩端是否成功載入。相同開關與前置狀態下不重複測三次副本。
