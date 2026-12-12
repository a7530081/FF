# 第二波城內傳送

MEASURED　補充 0001 的獨立資料修補，依本機 aetherytes.json 列舉同網不同節點的有向配對。302 組跨區。群組 4 無第二節點。62–69、89 缺抵達資料，hasDestinationArrival 為 false 的配對不可直接當成可用路線。這份資料不註冊、不改 TravelHost 或 RunService，不套 ref-default-off-teleport。

INFERRED　來源區核對應取 sourceTerritory，使用目的區會錯拒跨區組合。

OPEN　無原 REVIEW，摘要截斷。開場、副本與換區後的 ctx.Territory 仍待實機測量，OF_AETHERNET_VALIDATE_SOURCE 保持未設。

在儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/takeover2/sys-teleport/verify.py`。用 --emit 重產提案與 verified.json。雜湊以 LF 正規化。只做靜態檢查，未執行原線程式或實機。
