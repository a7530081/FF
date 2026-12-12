# 五版移動段核對

[45 件任務的 47 個候選段](routes.md)全部核到同段 5020000、BASE_ID_TERRITORY_TYPE 和來源 NPC。18 段有單一區域參數、唯一同區 Type 40、來源與目標不同、同任務無其他未解段。這些是重播候選，仍需實機證實。

其餘 29 段的問題有重疊。21 段同任務尚有其他未解段，16 段沒有唯一同區標記，13 段有多個區域或回呼，1 段來源與目標相同。遇多個候選不得直接套用 TERRITORYTYPE0。欄位依序以 other-steps、marker、multiple、same-area 表示。

[蒼天首四段](../../hw-base/arrival-routes/STATUS.md)的目的區各對到 5851918、5856605、5858677、5866506。67116 另有 5851876 位於 433，已排除。僅核對位置資料，未指定傳送位置。實機與到達流程全部 OPEN。

從根目錄執行 `py -3 -B -X utf8 work/codex/expansion-handoff/arrival-coverage/verify.py` 重驗。
