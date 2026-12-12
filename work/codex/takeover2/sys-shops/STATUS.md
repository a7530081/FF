# 第二波商店回購　HOLD

MEASURED　原 0001 五個新增檔可試套。此處只補測試入口，依目前本機未提交的雙路徑 run-suites.sh 生成，兩處建置列表和執行點均加入 ShopGuard，先清除 OF_SHOP_BUYBACK_VALIDATE。verified.json 分列已提交與工作樹 runner 雜湊，兩者有差異。整合者應等 runner 定稿，再重產檢查。不可直接套用在舊版。

OPEN　未納入 0002，未變更 QuestHost。既有 ShopBuyback 對失效商店的反應、跨商店回購和客戶端索引仍待驗。只有在另案審查 0001 並通過後才考慮採用此測試入口。

在儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/takeover2/sys-shops/verify.py`。用 --emit 重產提案與 verified.json。雜湊以 LF 正規化。只做靜態檢查，未執行原線程式或實機。
