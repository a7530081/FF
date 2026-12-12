# 六版跨區任務標點

**MEASURED-static** 六版 5,239 個具名任務中，有 809 個能查到共 1,645 個原生標點集合。按集合與來源地圖分開查詢，2,554 組中有 2,344 條可唯一追蹤的地圖路線，其中 2,085 條首尾區域不同，涵蓋 767 個任務。這些跨區查詢中，339 條的首個 NPC 或事件物件同時符合任務常數、監聽槽及事件資料；562 條入口事件直接列有符合目的地的 Warp。兩欄獨立計算。[逐版數量、查詢參數、優先 13 筆的端點與例外](review.md)

**OPEN** 優先清單只有 66543 有專屬標點列。蒼天 11 個兩站任務有 5 個兩端區域不同，仍未查得專屬跨區步驟；另 6 個和 69428 的兩端各在同區。標點是否顯示、NPC 到場景的分派及權威移動仍待實機。未註冊提案、啟動遊戲或讀取存檔。

## 66543 黑衣森林的傳說

- 接取端為砂之家 212 的尤里安傑 1007478。Set 791 的原始欄 0–3 是 (66543,195,0,0)，Marker 195 指向西薩納蘭 140「進入砂之家」2001711，Level 4148333，地圖 20→80。該標點只到砂之家，尤里安傑在同區的 Map 107。
- 另一端 Set 969 是 (66543,216,255,0)。Marker 216 的子列 0 為地圖 2、Level 3861082、目標地圖 68。子列 1 為 68、204、0。Level 屬格里達尼亞新街 132，NPC 1000423「神勇隊隊員」與 ACTOR2、監聽槽 1（階段 255）、ENpcBase.ENpcData[3] 指回任務同時吻合。回報者是神勇隊司令室 204 的盧因 1003061，Level 3883960；其 ToDoQty 原值保留 0。
- 兩個已註冊的 IsAcceptEvent／IsAnnounce 回呼在 PC 5–18 都限定階段 255。ACTOR1 都回傳真；ACTOR2 接受事件但不提示。OnScene00003 的 PC 8–14 讀取 YesNo 後直接回傳結果，原生 quest/010/GaiUsc607_01007 第 53–55 列為「要前往神勇隊司令室嗎？」、「是」、「否」，帶 DEFAULT_NO。場景函式沒有直接移動玩家。
- 任務 TERRITORYTYPE0 與 POPRANGE0 指向 204、3884000；Warp 131074 也指向兩者。R10 travel_layout_resolutions 第 554 行能對回 f1e4/level/planevent.lgb 位移 368，實例 3884000。NPC 的事件欄沒有 131074。兩邊共用點位，不足以宣稱 NPC 直接呼叫該 Warp。R10 同檔第 38427–38428 行另核對 Marker 216，quest_progress_execution 第 1008 行核對任務名稱和原始腳本 SHA-256。
- **OPEN** Claude Code 需在同一角色第 255 階段，確認與 1000423 互動時是否實際出現場景 3，選否是否留在 132，選是後是否載入 204、是否使用 3884000，再分辨由 1003061 開啟的回報場景。這一層不接受隊員充當回報者，也不授予獎勵。

## 核對方式與界線

1. [collect.py](collect.py) 讀取台服原生表及已提供的腳本，沒有執行遊戲或 Lua。以 R10 legacy/r6/catalog/schema 的欄位線索核對本機 EXH 型別、偏移，另讀 modules/world_server/data/travel_layout_resolutions.jsonl.gz 和 modules/quest_execution/data/quest_progress_execution.jsonl.gz。前者核對 1,260 個非零標點值及 81 個 Warp；後者核對 809 個相關任務與優先清單新增的 12 個任務原名，全部官方推進驗證欄為 false。
2. 57 份原生 LGB 均從本機 TerritoryType 路徑定位，只查目標 PopRange 及其所在圖層。81 個關聯 Warp 的 SHA-256、物件型別 40、實例、檔案偏移、座標和參照清單與 R10 逐一符合。這些是靜態物件欄位，未驗軟體執行時的圖層啟用條件或玩家落點。
3. 全表 1,727 個 Set 行包含 82 個無任務者。494 個群組共 1,279 子列。TargetMap 非零的 740 筆全能查到 Level，其中 280 個 NPC、452 個事件物件、8 個範圍；20 筆 Level.Map 不等於 SourceMap。539 個 TargetMap 為 0 的末列中，486 個值能對到區域、34 個能對到 Level、19 個為零。這個欄位不宜一律解成區域或 Level。
4. **INFERRED** 僅沿 SourceMap → TargetMap 唯一對應追蹤，遇到同源多列、範圍、來源 Map 不一致或末列無區域對照即停止；末列至少需 Map 對應區域或 TerritoryType 對應 Map 其中一邊成立。群組及編號僅作索引，不推斷 Unknown2–6 的適用階段、選擇條件、方向或交通方式。標點不等同玩家能走通，缺少 Set 也不能推論任務沒有跨區。

## 使用與驗證

在本資料夾執行 `py -3 -B -X utf8 verify.py`。首次生成以 `--generate` 只建立尚不存在的檔案。重跑會比對 [catalog.json](catalog.json)、[links.patch](links.patch) 及 [review.md](review.md)，在獨立暫存副本套用規則並重播。兩次執行皆通過 2,554 組查詢，另驗 10,216 次開關關閉或輸入錯誤。查詢拒絕包含同源歧義 24 組、來源地圖不符 132 組、範圍 30 組、末列為 Level 的 7 組及末列地圖未核對的 17 組。

[提案原始碼](rule.py) 和修補檔相同。修補只新增 tools/quest-link-observation/links.py。由查核者讀入此處資料，明確傳入 Set 列號和當前地圖與區域。Set 的欄 0、1 分別為任務編號、群組編號；其餘原值保留。catalog 的 groups 記錄每個子列、R10 行及來源實例，bindings 以「Set 列號/子列」為鍵。未提供的關聯保留未知。

```python
import json
from pathlib import Path
from rule import lookup, guard_66543

catalog = json.loads(Path("catalog.json").read_bytes())
assert lookup(catalog, 66543, 969, 2, 132) is None
edge = lookup(catalog, 66543, 969, 2, 132, enabled=True)
assert edge["sourceLevel"] == 3861082 and edge["terminalValue"] == 204
assert edge["matchingWarpRows"] == ()
assert edge["questBinding"]["coincident"] == {"3884000": [131074]}
assert guard_66543(66543, 255, 1000423, enabled=True) == {"accept": True, "announce": False}
```

`lookup` 與 `guard_66543` 預設關閉。前者僅回傳靜態線索，phase、teleport 固定為 OPEN。後者只投影兩個回呼，不觸發場景，不改變任務或角色。
