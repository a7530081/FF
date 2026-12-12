# E26-enter 實機步驟（由擁有者操作）

狀態：第 0–2、5、6 步已在 E26-live2（2026-12-12 第二場，docs/original-client-play.md「E26-live2」） 跑過；第 3、4 步不需要，沒有跑。
結果（MEASURED-live）：arg 0 時 182 全區沒有 Talk；`travel openmode arg`＋`travel rezone` 後客戶端自己送出 Talk，66130 接下並交完。因此 E26-live2-fix 起 `OF_OPENING_ENTER` 未設＝`arg`（arg＝區域編號）；要舊的 arg 0 才設 `off`。第 6 步：五次換區都在 3 秒內換區成功，救援從未觸發（救援本身仍 OPEN）。
下面是當時的步驟（保留作記錄）。
標記：INFERRED＝推論或參考資料；OPEN＝未知，要靠這次實機回答。
規格：work/e26/specs/opening-talk-diagnosis.md 第 3 節。工程說明：docs/original-client-play.md 的「E26-enter」。

## 0. 啟動（擁有者）

在同一個 PowerShell 視窗：

```
$env:OF_ZONELINE_RESCUE='1'
.\Play-Trial.cmd
```

Play-Trial.cmd 已經設好 OF_OPENING、OF_SCENES_NEW、OF_QUEST_CUTSCENE_FLAGS=0、OF_QUEST_INTRO、OF_QUEST_SCENE_FLAGS=1。（E27 起先設 `$env:OF_TRIAL_SCENE_FLAGS` 可改掉最後一項，見 work/e26/live/small-aids.md；未設＝原樣。）
`OF_OPENING_ENTER` 不要設（當時未設＝關；E26-live2-fix 起未設＝arg，要重現基準請設 `off`）。用一個新的烏爾達哈角色。

**控制指令由協調者寫進 work\original-client-run\logs\play-control.txt，擁有者不用打字。** 這些是測試輔助（TEST AID），不是正式玩法。
本場不要用 evtalk、evopen、evscene。第 4 步之前不要接 66130「歡迎來到沙漠之都」。

每次事件結束後：在空地按一次空白鍵，看角色有沒有跳。

## 1. 基準（不用任何指令）

1. 畫面出來後按空白鍵（應該會跳）。
2. 依序點：梅梅納魯（1001301）、冒險者指導教官（1017073）、尤尤塔吉（1004577）、帕帕斯（1006023），最後點維蒙德（1003987）。
3. 每點一個 NPC，告訴協調者有沒有出現對話。

## 2. 協調者：`travel openmode arg`，再 `travel rezone`

- 畫面會重新讀取一次（同一張地圖、同一個位置）。
- 讀完後點維蒙德。有對話就停在這裡，回報。

## 3. 協調者：`travel openmode scene40`，再 `travel rezone`

- 讀完後可能出現一段開場畫面（INFERRED）；有的話照常點過去。
- 走出出生點附近一小段距離，再點維蒙德。
- 如果畫面卡住超過 30 秒，告訴協調者（他會送 `travel evfinish`）。

## 4. 協調者：`travel openmode scene0`，再 `travel rezone`

- 預期有 4 段過場動畫，接著教學與操作模式視窗（INFERRED）。
- 結束後點維蒙德和莫莫蒂（1003988）。
- 卡住超過 30 秒就告訴協調者。
- 如果 2～4 都沒有對話：本輪的兩個推測都不成立，回報即可。

## 5. 有對話之後

- 照常接 66130「歡迎來到沙漠之都」，再交給莫莫蒂。
- 交任務時的過場動畫結束後按空白鍵，回報會跳還是會自動翻對話。

## 6. 換區救援（OF_ZONELINE_RESCUE=1）

- 協調者先送 `travel openmode off`：在 182 救援時會重新讀取地圖、再觸發一次開場事件；模式若還是 scene0，每次救援都會重播 4 段過場。
- 在烏爾達哈現世回廊（182）走進一個城門出口。若客戶端在 182 沒有送出換區要求（沒反應），改在烏爾達哈現世回廊（130）找一個通往本專案尚未提供之區域的出口測試。
- 若畫面變黑：約 3 秒後前端會自動把角色在同一張地圖重新讀取，位置退回到出口前約 12 碼、面向反轉。
- 回報：畫面有沒有回來、回來後能不能走動。

## 已知限制

- 指令 rezone 後，若規則端的任務資料還沒回來，開場場景這次不會播（記錄會寫 not applied）；協調者等畫面出來後再送一次 `travel rezone`（讀取中送出會被拒絕）。
- 重新讀取不會改變規則端的區域；城內沒有怪物，影響應該很小（OPEN）。
- 同一個出口連續救援 3 次後就停止，避免一直循環。
