# 資料片區域放置檔的來源核對

[既有測試](../../../original-client-run/test_expansion_placements.py) 條件式接受兩種來源。首選是 [整合清單](../../../e27/lanes/integration-manifest.json) 原摘要。若正好是首次提交的第 140 或 143 步，則在記憶體重建原檔，重算整份 SHA-256，仍須與原清單完全吻合。第 139、141、142 步只接受原摘要。五筆清單均固定步號、來源、檔名、排除範圍與原摘要。資料檔及原清單沒有改動。

## 差異從何而來

`2dfbadf0` 首次提交 SB、DT 時，Git 物件裡的修補檔已全是 LF。之後 `39af25bf` 才在 [屬性檔](../../../../.gitattributes) 加上 `*.patch -text`。`252dba2c` 加入原測試。從最早版本到本次核對，兩份修補的 Git 內容未再變動。

[SB 生成器](../../../e27/lanes/blk-npcs-sb/build_blk_npcs_sb.py) 第 312 行將一般區域 JSON 寫成一行，第 315、365、404、414–416 行用縮排格式輸出摘要、報告及旅行資料。[DT 生成器](../../../e27/lanes/blk-npcs-dt/stage3_travel.py) 第 80–88、133–143 行也用縮排格式輸出兩份旅行資料。這些多行檔經 Windows 文字輸出時可能含 CRLF。未執行生成器。核對根據以下六個內嵌檔案的原 Git 物件前綴和整份原摘要。

| 步號 | `data/original-client/` 下的內嵌檔 | 記憶體補回的 CR 數 | 原物件前綴 |
|---:|---|---:|---|
| 140 | `npcs-sb-report.json` | 990 | `084fc14` |
| 140 | `npcs-sb-summary.json` | 1,074 | `526dd84` |
| 140 | `travel/aetherytes-sb.json` | 3,402 | `9fb78d1` |
| 140 | `travel/zone-lines-sb.json` | 2,212 | `15477be` |
| 143 | `travel/aetherytes-dt.json` | 3,769 | `a78a2ab` |
| 143 | `travel/zone-lines-dt.json` | 706 | `4b7f5c4` |

只處理上述六段新增行之間的換行。Git 標頭、資料最後一行、末行無換行標記、其他內嵌檔案均維持原樣。第 140 步由 5,255,062 還原到 5,262,740 位元組，摘要從 `cc3e88884e6ba5…` 回到 `eef1c932c6adc0…`。第 143 步由 27,477,886 還原到 27,482,361 位元組，摘要從 `e1b718c437fbab…` 回到 `4de6cf19736945…`。完整摘要在測試的 `STEPS` 及 `CHECKOUTS`。核對後的同一份記憶體內容直接交給解析器。

## 重跑與界線

在 Codex 專案根目錄執行以下離線檢查。只需既有 Python 環境。

```powershell
& work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/original-client-run/test_expansion_placements.py --self-test
```

第 140、143 步各接受兩種已核實形式，各拒絕 16 種異動。反例涵蓋步號、來源、路徑、排除條件、擅加選取條件、摘要、跨步套用、物件前綴、標頭、內嵌路徑、JSON、局部 CRLF、刪除 CR、末行標記及增減換行。

190 份現用區域資料在五步排除規則下與指定來源一致，14 個重疊區域沿用既有取版。612 區仍有兩個只出現在未選用來源的物件 `6650032`、`6866276`，保留 OPEN。測試沒有載入角色、啟動服務或驗證實際進區、地形、物件互動。
