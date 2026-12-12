# 第四、五波複查交接

MEASURED　3f535ad8 的兩份摘要與 16 份 REVIEW 逐一對照。用 py -3 -B work/codex/takeover2/waves45/verify.py 重核摘要、審查、交付的 LF SHA-256 及 12 份差異檔各自的 git apply --check，共 282 個檔次。未套用、未測各線一起合併。--emit 只重建驗證記錄。

|波|複查線|交付性質|
|---|---|---|
|4|[duty2x-a](../duty2x-a/STATUS.md)|副本候選資料|
|4|[wire-gathering](../wire-gathering/STATUS.md)|註解與匿名說明|
|4|[wire-teleport](../wire-teleport/STATUS.md)|接線條件|
|4|[x-hw-2](../x-hw-2/STATUS.md)|可攜資料|
|4|[x-hw-4](../x-hw-4/STATUS.md)|說明訂正|
|4|[x-shb-1](../x-shb-1/STATUS.md)|說明訂正|
|4|[x-shb-4](../x-shb-4/STATUS.md)|說明訂正|
|4|[side-north](../side-north/STATUS.md)|純資料|
|4|[fate-1](../fate-1/STATUS.md)|純資料|
|4|[leve](../leve/STATUS.md)|純資料|
|5|[c5-sys-chocobo-companion](../c5-sys-chocobo-companion/STATUS.md)|掛接文件|
|5|[c5-sys-market](../c5-sys-market/STATUS.md)|舊市場擱置|
|5|[c5-sys-loot-coffers](../c5-sys-loot-coffers/STATUS.md)|匿名替換清單，非實際改檔|
|5|[c5-sys-weather-time](../c5-sys-weather-time/STATUS.md)|掛接文件|
|5|[c5-hw-optional](../c5-hw-optional/STATUS.md)|天候欄位|
|5|[c5-sys-treasure-hunt](../c5-sys-treasure-hunt/STATUS.md)|支線去重|

OPEN　均未接線。先核對各 STATUS 的前置條件。四波的 wire-shops 與五波的 adapt-market、adapt-mail 依摘要取代舊案，不平行開啟。7.1 至 7.3 採 d1e77a40 的更正，不能從主線列號上界推論缺檔。

待擁有者決定見[第四波第 7 節](../../../e27/lanes/WAVE4-SUMMARY.md)與[第五波第 4 節](../../../e27/lanes/WAVE5-SUMMARY.md)。尤其是抵達判定、風脈前置 66060 或 70058、等級同步與寶箱分池。未替擁有者決定，保留原預設。
