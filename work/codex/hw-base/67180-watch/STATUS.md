# 67180 教皇的行蹤

**MEASURED｜靜態核對通過。** 基準 883b2545，既有 hw-base/battle-returns/verified.json 的 11 份依賴後接 watch.patch。提案只新增 CloudWatch67180.cs，Visit67180 預設關閉。未註冊，未改原版程式、任務清單或存檔格式。獨立副本通過 330 項檢查，含 295 次拒絕。發獎一次、過期拒付、交件後接 67181，無重試。見 verified.json。

## 本機證據

從 short-main 的 sources 交叉比對原生 Quest、Level、QuestBattle、Emote 與 quest_progress_execution.jsonl.gz 第 1645 行，封存回呼 SHA-256 為 `9a2dd1165c81dd2a7c86ce5966f334e8cc69db84562c766921cf0668b83d77ba`。以下 PC 從 0 起算。

| 階段 | MEASURED | 仍需主機確認 |
| --- | --- | --- |
| 0 → 1 | 67179 後，57 級，類別 142，區域 401。1013085／5858428。場景 0 PC 7 QuestOffer、1 PC 48 QuestAccepted。 | 角色符合資格，接取成功。 |
| 1 → 2 | 5010000 槽 2，ConditionType 4 指向 Level 5859631，Type 49、半徑約 2.3，EventId 67180。場景 4 PC 0 SystemTalk，文字鍵 SYSTEM_000_010。 | 第一次張望後的成功回呼與場景 4 分派。 |
| 2 → 255 | 5010000 槽 7，Level 5859634，Type 49、半徑 2，EventId 67180。場景 10 PC 0 YesNoQuestBattle，PC 3–4 依回傳分支。QB107、CFC401、戰鬥區 461，等級同步 59、時間欄 30。 | 第二次張望、確認入場、該實例勝利與結果已完成，拒絕取消、敗退。 |
| 255 → 領獎 | 區域 401、1013089／5858838、槽 12。場景 17 PC 22 QuestReward，PC 26–27 失敗跳過 PC 28 QuestCompleted。595 金幣、ExpFactor 400，無物品或系統獎勵。 | 當次勝利後已到達，返程回執未消耗，領獎確認成功。 |

兩個任務提示列 5859635、5859638 均為 Type 51。沒有範圍條件的槽 1、6 與上述提示列都不可取代槽 2、7。台服 Emote 表「張望」唯一列為 22。IsAcceptEvent 的 PC 8、38、80 分支均要求 AL 小於 1、第一位為 false。標記 5010000 僅在驗證後暫時映射給 QuestRules.Emote，不生成或註冊 NPC。第二次張望沿用 BattleTransition.Apply，與戰鬥勝利在同一次任務進度操作中核對。

## INFERRED 與 OPEN

0、1、4、10、17 是條件式場景鏈。張望後的實際場景分派、範圍判定及旗標變化仍需實機觀察。主機須持有角色、任務、當次嘗試的不可變證據，核對動作 ID、勝利與返程實例，放棄或重接須更換 Attempt。回執雜湊串接每一筆已接受的前綴；上一步結果已被壓縮時拒絕推進。長時間中斷的恢復與主機原子消耗仍 OPEN，不能靠合成證據上線。

## 重現

```powershell
py -3 -B -X utf8 work/codex/hw-base/67180-watch/verify.py --static
py -3 -B -X utf8 work/codex/hw-base/67180-watch/verify.py
```

第一行核來源及生成修補。第二行由主執行緒在獨立副本執行，使用該副本內的新合成角色。Probe 涵蓋缺前置、錯槽、提示列冒用、範圍外、錯動作、旗標缺失、異實例、舊勝利、缺返程、逾期前綴及重試。核對只發獎一次和 67181 在完成前被拒、完成後可接。僅 Windows WriteEnvelope 的 1175 錯誤可重新嘗試，最多三次。
