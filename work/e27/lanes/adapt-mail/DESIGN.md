# adapt-mail：莫古利信箱改為 NPC／系統來信（設計）

狀態：只有程式與離線測試，沒有在用戶端跑過。所有開關預設關閉。
證據標記：MEASURED＝本機資料表列或檔案行號；INFERRED＝推論；OPEN＝未知；IC＝implementation_choice（沒有來源，由本 lane 決定）。

## 決定（先講結論）

1. **不做玩家之間的郵件。** 不寫信、不回覆、沒有好友郵件。好友分類（Addon 1807）的投遞一律拒絕（`friend-mail-not-supported`）。改編。
   原版：好友之間可以寄信，附件可帶道具與 Gil（HowToPage 40–42，MEASURED）。
2. **信只來自系統與 NPC 這一側**，共五種來源（`Source`）：
   - `store` 水晶商城郵寄購買（既有商城的 Mailbox 清單轉成信件）。
   - `quest` 任務／獎勵投遞（給其他 lane 呼叫的 API）。改編：原版任務獎勵直接進背包；背包滿時是否無法交任務，本 lane 沒有找到來源（INFERRED）。
   - `duty` 副本相關投遞（API）。
   - `companion` 招募的 AI 隊友在通關後寄來的信。改編，見第 6 點。
   - `market` 市場售出所得。adapt-market lane 目前不存在，只先留 API，內容 OPEN。
3. **信件文字只用 TC 資料表的列，不寫新文字。**
   寄件人欄位用分類標題：獎勵類是 Addon 1808「特典與商城道具郵件」，系統類是 Addon 1809「遊戲管理員郵件」（MEASURED）。
   主旨只放 TC 名稱列，例如副本名（ContentFinderCondition，取自 duties 資料的 tcName）或道具名。
   內文沒有合適的 TC 列時留空，信件就是一封附件投遞，缺口記為 G3。程式不接受任何自由文字當內文，只接受 `MailTextRef(sheet,row,column,text)`。
4. **容量照原版文字。** 系統類最多 10 封（Addon 437），獎勵類最多 20 封（Addon 438）。都是 MEASURED。
   滿了以後，新信留在「未配送」（Pending），並送 LogMessage 3902「郵箱已滿，未能收到新郵件。」
   達到 80%（16/20、8/10）送 3903（Addon 1867 也寫明 80%）。
   Pending 不設上限（IC）。依據是 Addon 1811：未配送的道具可以「請求配發」。
5. **商城郵寄沿用原版的「請求配發」。** 商城買的東西留在既有的商城清單，按下 Addon 1810「配發特典及商城道具」（client 352，MEASURED-static）時才轉成信件並進信箱。
   sync 不轉移：商城「已持有」檢查（ClientStore.cs:269）只看背包和商城清單，提早轉成信件會讓同一件可以再買一次。
   已知限制：用聊天 `mail request`（不領取）把商城道具轉成信件後，這段期間可以重複購買；建議由整合者在 StoreRules.Buy 的已持有檢查加上信件附件（不在本 patch）。
   其他來源不必按鈕，投遞時有空位就直接進信箱（IC）。
6. **隊友來信（改編）的內容：** 副本寶箱的道具若因為背包滿而拿不到，改由招募隊友在通關後寄來。
   原版：Duty Support 的 NPC 隊伍不擲骰，寶箱道具都歸玩家（INFERRED，沒有來源；inventory_packets.py 的 E24 註記也只寫 INFERRED）。背包滿時道具會怎樣，本機沒有證據（OPEN）。
   信件用 Addon 1808 標題，主旨是副本名，內文留空（G3）。只有 `OF_ADAPT_MAIL_COMPANION=1` 才啟用。
   隊友不會額外送新道具或新貨幣，不另訂價格、不新增道具。
7. **附件規則。**
   - 每封最多 5 件道具，另外可附 Gil（INFERRED）。依據是 Sapphire 5.x 信件條目的附件區是 0x30＝48 B，相當於 5×(item u32＋qty u32)＋gil u64。超過 5 件就拆成多封，Gil 只放第一封（IC）。
   - 領取時逐件處理，每件都會試，前一件放不下不影響後一件能疊上去的道具（IC，與既有商城 Claim 相同）：
     - 拿到一件送一次 LogMessage 27「從郵件中獲得了〈道具〉〈×n〉。」，參數 [item, qty]。
     - 拿到 Gil 送 28「從郵件中獲得了〈n〉Gil。」，參數 [gil]。
     - 這兩列的文字 MEASURED。參數順序是 INFERRED：SeString 巨集與 750／751 相同，而 750／751 的參數順序在 inventory_packets.py 也只標 INFERRED。
   - 獨佔道具已經持有時，該件留在信裡，送 678（MEASURED 文字）。
   - 放不下（bag-full／stack-full）的道具留在信裡，只送一次 1473「背包已滿，無法獲得物品。」原版這時用哪一列是 OPEN，1473 是 IC。其他拒絕（例如 Gil 上限）留在信裡，送一次 370。
   - Gil 照樣領取（IC）。依據是 Addon 1856：「Gil 不佔用道具郵件的 20 個欄位」。
   - 「領取全部」（Addon 430）＝id 0，從最舊的信開始。
8. **已讀與刪除。**
   - 打開或領取都會標成已讀。
   - 還有道具的信不能刪，送 377；還有 Gil 的不能刪，送 378（MEASURED 文字）。刪除成功送 26。
   - id 0＝刪除所有「已讀且附件都已領完」的信（IC）。
9. **保存。**
   - 存在 Career.ClientMail，需要在 State.cs 加一行 hook，與 ClientStore 相同。
   - 每個操作都是有收據的 `store.Mutate`：同一個操作 id 重送不會重複領取，已有測試。
   - 每封投遞帶來源 key，重複的 key 會被拒絕。最多記 1024 個 key。
10. **用戶端畫面目前看不到信。** 信件清單、單封內容、狀態通知的伺服器封包在 TC 7.3 都是 OPEN。
    暫時的做法是改編，需要另外打開 `OF_ADAPT_MAIL_352=1`：按 1810 鈕（client 352）時，把 Pending 送進信箱，並領取所有放得下的附件。
    另外提供聊天指令 `mail …`。信件清單只寫在前端 log。沒開 `OF_ADAPT_MAIL_352` 時，352 照舊交給商城 claim。
    client 351（辨識只是 INFERRED）只旁觀：送一次 sync 給規則端，封包照常交給其他處理；sync 被拒絕時不印任何訊息。
11. **沒有新增價格、道具或名稱。** 郵件本身不涉及價格。測試用的道具 id 都取自 items.json（TC Item 表）。

## 開關（全部預設關閉）

| 開關 | 端 | 作用 |
|---|---|---|
| OF_ADAPT_MAIL | 規則＋前端 | 整個功能（mail-op 訊息、聊天 `mail`、client 351） |
| OF_ADAPT_MAIL_352 | 前端 | client 352 由本 lane 處理，執行請求配發並全部領取；關閉時 352 照舊給商城。與 OF_STORE_MAIL 同用時必須同時開 OF_ADAPT_MAIL_STORE，否則商城清單的道具按 1810 拿不到 |
| OF_ADAPT_MAIL_STORE | 規則 | 商城 Mailbox 清單在 1810 請求（request）時轉成信件；sync 不轉 |
| OF_ADAPT_MAIL_COMPANION | 規則 | 背包滿而拿不到的寶箱道具改成隊友來信 |
| OF_ADAPT_MAIL_STATUS_REF | 前端 | 產生 REF 版 MailboxStatus 16 B；TC opcode 未知（None），所以實際不會送 |

## 原版行為與改編對照

| 項目 | 原版（來源） | 本設計 | 標記 |
|---|---|---|---|
| 好友郵件 | 好友間寄信、附件（HowToPage 40–42；Addon 130–133、424、440–448） | 不做 | 改編 |
| 商城／特典郵件 | 請求配發未配送道具，短時間不能連按（Addon 1810、1811；用戶端 10 s 冷卻 MEASURED-static） | 同，Pending＋352 | 沿用 |
| 管理員郵件 | 最多 10 封（Addon 437），通知會閃紅（REF Sapphire isGmLetter） | 系統類 10 封 | 沿用（通知 OPEN） |
| 任務獎勵 | 直接入包（INFERRED） | 可改由郵件投遞（API；接線由任務 lane 決定） | 改編 |
| 隊友來信 | 無 | 背包滿而拿不到的寶箱道具改用郵寄 | 改編 |
| 市場所得 | 本 lane 沒有找到原版的領取方式來源（c5-sys-market 只確認 HowToPage 有僱員與 5% 稅文字；c5-sys-retainers／open-retainer 的 patch 沒有郵件相關內容） | 留 API，等 adapt-market（目前不存在） | 改編、OPEN |
| 保留期限 | 不明 | 不過期 | OPEN |
| 好友道具郵件上限 | 20 格（Addon 439、1856） | 不適用 | — |

## 郵件封包清單

TC 7.3 用戶端→伺服器：

| opcode | 大小 | 意義 | 證據 |
|---|---|---|---|
| 352 (0x160) | 8 B 全 0 | 按下 Addon 1810，Yes＝請求配發（相當於 REF RewardDeliveryRequest） | MEASURED-static：work/lane-store-re/findings.md:151-155；store_flow.py:54 |
| 351 (0x15f) | 未記 | 信件清單請求（InfoProxy vtable 0x205cd70 slot 3/11）；清單條目 0xe8＝232 B | INFERRED：findings.md:156-159 |
| 510／580／386 | 8 B | 登入時的 8 B 請求，其中之一可能是 RequestMailbox | INFERRED：docs/original-client-features.md:89 |
| 836 type 1 | — | 清空 container 2002（MailEdit） | MEASURED：docs/original-client-inventory-packets.md:161 |
| 寫信、讀信、刪信、領附件 | — | REF Kawari SendLetter 688／ViewLetter 16／DeleteLetter 16／TakeLetterAttachments 64 | OPEN（TC opcode）；REF：work/original-client-study/web/kawari_opcodes.yml:1159-1186、work/feature-audit/kawari_client_sizes.txt:84-90 |

TC 7.3 伺服器→用戶端：

| 名稱 | 大小 | 證據 |
|---|---|---|
| 狀態通知 MailboxStatus | REF 16 B：u32 sendback、u16 friend、u16 unread、u16 reward、u8 GM、u8 support、4 B 未知 | OPEN（TC opcode）；REF sapphire_develop_ServerZoneDef.h:289-298、kawari_opcodes.yml:666-669 |
| 清單 MailboxPreview | REF 1168 B＝8＋5×232（與 TC 條目 0xe8 相符，INFERRED） | OPEN；REF kawari_opcodes.yml:670-673、Sapphire 5.0 條目 0xA0（舊版，不符） |
| 單封 Letter | REF 616 B | OPEN；kawari_opcodes.yml:690-693 |
| LetterUpdate | REF 144 B | OPEN；kawari_opcodes.yml:694-697 |
| 847／641／376 | 用戶端處理函式已讀到一部分（847：kind 0x29e/0x2a4，item mod 500000；641 像搜尋；376 是 InfoProxy 3） | OPEN：findings.md:160-163 |
| SystemLogMessage 488／598／466／907／676 | 本設計的 LogMessage 列都走這一族 | MEASURED：inventory_packets.py LOG_FAMILY |

注意：Kawari 的 opcode 數字（995、933、907、966、304、477…）屬於國際版，TC 不能用。TC 的 907 是 SystemLogMessage（16 參數）。

事件：郵差莫古利（ENpcResident 1003567 等，名稱 MEASURED）帶 CustomTalk 720898（0xB0002）「CmnDefMogLetter_00002」，分布在 28 個城鎮／野外配置（data/original-client/npcs/*.json）。
哪一個場景會打開信箱視窗是 OPEN：本機只有 Kawari 樹狀清單裡的檔名，沒有內容。目前 event_flow 把 CustomTalk 視為「不安全場景」，所以和郵差對話沒有反應。

## 缺口

- G1：用戶端信件清單、單封內容、狀態通知的 TC opcode 與版面（OPEN）。補上後才可以拿掉「352＝全部領取」這個暫時改編。
- G2：郵差 CustomTalk 0xB0002 的場景編號與開信箱的方式（OPEN）。
- G3：NPC／隊友來信沒有對應的 TC 文字。查過 Addon、LogMessage、HowTo、HowToPage、TextCommand、MainCommand、ENpcResident、CustomTalk 裡含「郵件／信件／郵箱／信箱／莫古利郵」的列，只找到介面與系統訊息。任務對話表（quest/*.exd）還沒查。另外查過資料表檔名含 letter／mail／mog／post／deliver 的表，只有 DeliveryQuest（與信件無關）。所以信件只有標題、主旨和附件，沒有內文。
- G4：背包滿時原版用哪一列 LogMessage，以及部分領取還是全有全無（OPEN）。現行 1473＋逐件領取是 IC。
- G5：市場所得要等 adapt-market 決定來源與金額（OPEN）。
- G6：信件保留期限、好友信上限（OPEN，單人用不到）。
- G7：附件每封 5 件是從 REF 版面推來的（INFERRED）。
