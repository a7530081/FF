# 九宮幻卡離線驗收

兩個開關 OF_SAUCER=1、OF_SAUCER_CARDS=1 同時啟用才註冊 cards-op。回傳 cards-result。E27 原有 triad-talk 仍只記錄對話，無法當作完成對局的依據。本模組只處理無獎練習，不扣道具，不改金碟幣，不提供外部對戰。

## 已接入

- sync、inspect 讀取 449 張卡面，依角色當前背包、道具種類 86 和台服完整名稱一對一核對 446 種道具。9842、39367、41400 未完全吻合，排除。heldItemPreviews 僅供查閱，無法證明卡已登錄。
- save 允許確認後存一份最多五張的草稿。檢查張數、重複、收藏和星等，五星至多一張，四五星合計至多兩張。現有角色資料缺正式收藏證明，逐卡星等表也未進入服務，所以回報 collection-open 和 rarity-open，register、start 明確拒絕。
- practice 只接受 65970、65973 均已完成且已領獎、一般背包仍有五件初始卡道具的當前角色。只能調換這五張的順序。每手重新驗證角色、背包和所在位置。四公尺內為本機練習限制。伺服器抽先手，按立即翻牌最多、較小手牌位置、較小格號選擇 NPC 的動作，屬現有離線策略。
- play 使用目前手牌位置及九宮格位置，均由零起算。第九手將剩下一張也計入總分。儲存玩家選擇與先手，重登由固定規則重播。retire 可放棄未結束的練習。每次修改帶上最近回覆的 key 和 data.revision，出牌與放棄另帶對局 id。換角色或重新連線應先 sync。

| 練習位置 | handler | target | 規則 |
|---|---|---|---|
| 144 區 1011060 | 2293771 | 5581206 | 2 全明牌 |
| 401 區 1012060 | 2293801 | 5814139 | 8 秩序，雙方依序，對方未出牌隱藏 |

## 來源與重跑

- tools/gold_saucer/catalog.json 提供四邊值，saucer.py 的 BasicMatch 決定翻牌與計分。驗證卡面數字摘要，避免舊局因資料變動而改判。
- data/original-client/items/quest-rewards.json 的 65973 發 9772、9774、9777、9778、9781。與 items.json、卡面完整名稱及動作編號核對，對應 1、3、6、7、10。實際生成點來自 data/original-client/npcs/144.json 和 401.json。
- work/codex/systems/gold-saucer/cards-tickets 的 deck-editor/editor.patch、cards_tickets.py 及 deal-rules/deal.patch 提供編輯與對局規則。離線測試僅讀取補丁中的 NPC 資料段，沒有套用或執行補丁。139 列中三列為固定五張，其中 433 區受任務限制、涉及三明牌與加算，維持 OPEN。其餘 136 列缺候選抽選證據。兩個可用練習點皆未套用地區變化。
- 從專案根目錄執行下列指令，使用現成 SDK 和本機套件，輸出及合成角色只在本目錄的 .artifacts 內。

~~~powershell
& ./work/codex/integration/cards/Run-Checks.ps1
~~~

## 需實機或進一步來源

目前只驗收本機規則。首次可用實機時，一次記錄 65973 交付後使用第一張卡前後的道具數、卡冊狀態、牌組確認、與教學 NPC 開局時的地區規則，以及九手後重登狀態。需要同一場的遊戲畫面與本機事件次序即可。逐張星等和使用道具怎麼寫入正式收藏，須先有可核對的伺服器資料來源。
