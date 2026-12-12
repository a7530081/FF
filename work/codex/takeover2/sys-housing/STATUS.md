# 第二波房屋

MEASURED　依原 REVIEW 排除根目錄 patch.diff 的整份舊稿，只重建 tools/systems_pack/housing 下四個新增檔，驗證兩份 Python 語法、JSON 與 OF_HOUSING 嚴格等於 1 的判斷。以 proposal.patch 取代原 housing.patch。未加入整合排程。

OPEN　擺設實物、出入口與區域實測。6601、6686 只當測試值。

在儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/takeover2/sys-housing/verify.py`。用 --emit 重產提案與 verified.json。雜湊以 LF 正規化。只做靜態檢查，未執行原線程式或實機。
