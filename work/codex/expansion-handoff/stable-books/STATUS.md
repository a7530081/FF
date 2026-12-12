# 六版補冊與個別試跑提案的重播修正

**MEASURED-static** 67748 的試跑提案與原蒼天補冊使用同一個 ID。舊的掃描方式收進試跑提案後會排除原始定義，蒼天從 621 筆降至 620 筆，兩站重播也找不到後續任務。新入口只在臨時副本排除這個特定來源。整本 5,239 筆重建後的 SHA-256 與原交付相同，交談、交易及整本驗證報告除基準版本外亦完全一致。

## 單一入口

在儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/expansion-handoff/stable-books/replay.py`。依序重跑整本、兩站與交易。各自有獨立的輸出和 Python 程序，沒有覆寫舊報告。只跑其中一套可加參數 complete、talk 或 trade，完整結果寫入 [verified.json](verified.json)。

|重播|結果|
|---|---|
|整本載入|5,239 個唯一具名任務，既有 187 筆保留，3,828 筆補冊的 Reachable 仍全為 false。合成普通交談與互動各 9,017 項拒絕。|
|兩站|36 個 NPC 回報，2 個場景物件。67747 的後續 67748 可重新找到。|
|交易|451 項通過，9 次合成授權，未發獎。|

## 根因與整合

- `expansion-handoff/job-quests/generate.py` 的 existing_catalogs 收集所有追蹤中的獨立任務資料。0c2cde7 新增的 `hw-base/relic-first-step/relic.patch` 也符合格式。其單項資料寫明 registered=false、enabled=false、clientEvidenceComplete=false。
- [stable.patch](stable.patch) 只改 `hw-base/optional-quests/project.py` 的 existing，精確移除上述路徑對 67748 的宣告。保留其他路徑的同號任務與其他 ID。另驗合成的同號來源仍保留。現有提案與正式資料不改。
- 重播固定 e324d3a，確認三套原基準到此版本使用的主線程式與資料無變化。先將修補套在新副本，再對照原 621 筆清冊和 3 套原始輸出。若日後另有試跑資料侵入清冊，入口會拒絕繼續，需先核對來源。
- **OPEN** 舊命令仍沿用未修改的掃描器，請用上面的相容入口。此項只修復離線重建，不影響原版或主線，也沒有把補冊註冊成可玩任務。
