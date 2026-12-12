# 第二波交付索引

MEASURED　原摘要 55 條，34 可整合、10 先修、1 擱置、10 僅審查。以下針對 10＋1 條，維持原線狀態。每份僅供審查，未寫入主程式。十份非擱置提案共新增 80 個不重複路徑，均通過 git apply --check --whitespace=error-all。商店另佔 1 個現有路徑，僅針對當時的工作樹試套，維持 HOLD。

|線|提案|目的檔|處理|
|---|---|---:|---|
|[open-aetheryte](../open-aetheryte/STATUS.md)|[修補](../open-aetheryte/replacement.patch)|2|純資料版，排除生成程式|
|[open-chocobo](../open-chocobo/STATUS.md)|[修補](../open-chocobo/replacement.patch)|4|純資料版，排除生成程式|
|[open-glamour](../open-glamour/STATUS.md)|[修補](../open-glamour/replacement.patch)|2|純資料版，排除生成程式|
|[open-hunting-log](../open-hunting-log/STATUS.md)|[修補](../open-hunting-log/open-hunting-log-0002.patch)|4|取代原線，同目的檔擇一|
|[doh-WVR](../doh-WVR/STATUS.md)|[修補](../doh-WVR/doh-WVR.patch)|20|取代原線，同目的檔擇一|
|[doh-ALC](../doh-ALC/STATUS.md)|[修補](../doh-ALC/doh-ALC.patch)|14|取代原線，同目的檔擇一|
|[doh-BTN](../doh-BTN/STATUS.md)|[修補](../doh-BTN/doh-BTN.patch)|18|取代原線，同目的檔擇一|
|[doh-FSH](../doh-FSH/STATUS.md)|[修補](../doh-FSH/doh-FSH.patch)|11|取代原線，同目的檔擇一|
|[sys-housing](../sys-housing/STATUS.md)|[修補](../sys-housing/proposal.patch)|4|取代原線，同目的檔擇一|
|[sys-teleport](../sys-teleport/STATUS.md)|[修補](../sys-teleport/proposal.patch)|1|補充配對資料，無啟用入口|
|[sys-shops](../sys-shops/STATUS.md)|[修補](../sys-shops/proposal.patch)|1|HOLD，僅補測試入口|

MEASURED　[雜湊與複查缺件](verified.json) 記錄全部 11 條缺件線。執行 `py -3 -B -X utf8 work/codex/takeover2/wave2/verify.py` 重算，未執行任何原線程式。另見 [25 份入口修補](../xrev-markers/STATUS.md)、[五版合編](../../expansion-handoff/e27-service-order/STATUS.md)、[三城清單](../cities/STATUS.md)。

MEASURED　bc6a1a4b 重驗，job-BRD 已補審查，僅資料。sys-teleport 已由 wire-teleport 取代，不併用。缺審查 11 → 9。見[漁師場景核對](../doh-fsh-proof/STATUS.md)。

OPEN　缺原文的水晶、陸行鳥需再審。無法以靜態試套證明啟用、角色進度、首領或通關。65589 已由第三波 gap-data-3、gap-cap-4、gap-order-2 處理部分資料，未重做。倘若主線更新，請重新檢查後再決定是否整合。
