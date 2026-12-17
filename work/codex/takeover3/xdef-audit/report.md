# 6B 主線候選核對

**19 條線、737 份唯一定義、126 份來源標為完整、0 筆登記。** 未套用舊清單，也未啟用任何旗標。完整只表示來源記錄的阻擋資料已填齊。等級、行動、任務戰鬥、NPC 實際出現、過場順序與客戶端互動仍待測。

|資料片|任務總數|各段定義數|各段完整數|合計完整|
|---|---:|---|---|---:|
|蒼天|138|35、35、34、34|16、2、1、2|21|
|紅蓮|162|41、41、40、40|11、8、17、2|38|
|漆黑|157|40、39、39、39|4、5、5、12|26|
|曉月|155|39、39、39、38|2、2、3、7|14|
|黃金|125|42、42、41|11、8、8|27|

共 1,459 個 JSON，含 737 份定義、703 份外部場景和 19 份 register。蒼天第三段的 34 份場景內嵌在定義中。蒼天第二段以 missing 是否為空計算完整，另為 register 補上 registered、enabled、live 三個 false。

## 衝突處理

- 68498 兩份來源都指向前置 68089，以及區域 635 的事件物件 2009050、Level 7074867。核對 data/story/msq/quests/68498.json 第 73–79 行、data/original-client/npcs/635.json 與 e27-x-sb-4/register.json，依第 123 站保留 xdef-sb-4。移除新候選第三段的重複定義、場景、登記摘要與區域引用，統一四段界線。第四段原始 openItems 為 454。此任務仍缺 eobj-interact。
- 68498 改用版本庫內的主線紀錄，同時核對兩份候選的任務 ID、原始代號與前置。tools/story/build_msq.py 第 650–664 行共用同一個 target，全任務匯出另標記 inMsq。驗收不再依賴 .gitignore 排除的全任務副本。
- 67136 只取 xdef-hw-1，67886、67891 只取 xdef-hw-4。67886 仍不完整。原本 e27-x-hw-* 未更動，不可重複合入。
- 漆黑第一、二段共 79 筆修正 groups 為 msq:shadowbringers。紅蓮第二段的舊檢查器為空殼，改由本目錄共用檢查器全量核對。未導入或執行來源修補內的 Python 程式。

## 重跑與整合

以現有 Python 環境在儲存庫根目錄執行下列命令。

```powershell
python -I -B -X utf8 work/codex/takeover3/xdef-audit/prepare.py --selftest
```

工具在 work/e27/suite/tmp 建立全新 xdef-* 目錄。只需採用該目錄下的 data/original-client/quests/e28-xdef-*。同層 audit.json 提供來源與輸出 SHA-256、任務歸屬、能力和預設區域缺口，無須放入資料樹。工具不會複製到正式位置。整合後可唯讀執行下列命令檢查檔案集合與內容。

```powershell
python -I -B -X utf8 work/codex/takeover3/xdef-audit/prepare.py --check --selftest
```

## 證據與限制

- 本機 chain.json 的 installedBuild 為 2026.11.05.0000.0000。逐筆比對 data/story/msq/chain.json 的名稱、等級、位置、前置、發受者 ID，並對 data/story/scenes 逐筆驗證腳本、場景號及內嵌清單。未重跑每個原產生器，未驗所有場景與 NPC 的分派語意。
- tools/story/e27_defaults.py 核對雙端 7 個能力。52 筆涉及 quest-battle，仍須個別驗證入口和完成。舊資料內的地圖、NPC overlay 和 playGates 條目保留來源證據，不能據此判定可玩。以本輪 37 張預設可讀 NPC 圖計算，708 筆至少有一個區域預設不可讀，其中 37 筆有 NPC 檔案缺口。未核對所有生成點或怪物身分。
- 僅 67136、67178、67891、69546、69549、69550、70062 同時符合「來源標完整、無未宣告能力、所有引用區域均有預設 NPC 表」。這是離線篩選，實機狀態仍 OPEN。曉月第四段未獲啟用。
- 兩次隔離重建結果一致。16 項負測涵蓋 ID、等級、前置、順序、群組、能力、開關、登記、演員、缺項、場景及多餘檔案。未啟動伺服器或遊戲。
