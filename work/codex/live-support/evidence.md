# 給 Claude Code 的 E26-live1 直接證據

**參考實作直接顯示「選取」和「交談」分開，以及事件結束時的狀態清理。未找到被拒換區後解除黑畫面的直接證據。** 以下只列能定位的行為。三項台服成因仍 OPEN，未更動相關程式。

參考路徑以 R10 的 `modules/` 為根，K 指 `tw_protocol/source/kawari/`，S 指 `quest_dispatch/source/sapphire/src/world/`。版本與實機不同。主線行號依 6f32a13。

## 182 點擊

- **MEASURED-static**　K 的 `core/src/ipc/zone/client/client_trigger.rs` 第 34–40 行有 SetTarget，`core/src/ipc/zone/client/mod.rs` 第 146–150 行另外列出 StartTalkEvent。只看到選取時，不能認定已發出交談。
- **實機紀錄**　[第一場](../../../docs/original-client-play.md) 第 4459、4466 行。182 只收到選取，補播 30 無效。66130 使用了 travel evtalk。主城可自然交談。仍缺同一次自然點擊前後的可交談狀態與事件記錄，不能據此判定 182 的根因。

## 事件模式未結束

- **MEASURED-static**　K 的 `servers/world/src/zone_connection/event.rs` 第 123–148 行在進入時記下狀態。第 50–74 行結束時取出當前事件、恢復正常模式、移除對應條件並通知結束。第 151–163 行對沒有處理器的情況也交回控制。
- S 的 `Manager/EventMgr.cpp` 第 500–505、520–524、565–586 行分別顯示未續播就結束、巢狀事件需避免提前結束外層，以及移除事件後清理對話狀態。
- **本機對照**　[bridge_front.py](../../original-client-run/bridge_front.py) 第 905–907 行僅在送出 EventFinish 且沒有事件仍開啟時釋放條件。第一場第 4467 行記載換區後仍停在自動對話。缺同次事件及其內外層的起訖與釋放結果，暫無法分離測試輔助影響。

## 被拒換區

[第一場](../../../docs/original-client-play.md) 第 4463、4468 行把 130→131 成功換區和拒絕後仍黑畫面分開。[Program.cs](../../../src/Reimagined.OriginalFront/Program.cs) 第 1965 行仍有拒絕分支。所查參考只有正常換區與淡入行為，無法證明拒絕後如何恢復。保留 OPEN，沒有提出修補。
