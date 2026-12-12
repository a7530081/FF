# 新生具名任務補冊

本機 Quest 原生 Expansion=0 的 1,782 筆具名任務中，原 521 範圍涵蓋 511 筆，另 10 筆原 521 任務的原生 Expansion=1。68728–68735 已由青魔道士提案提供。同集合其餘 1,263 筆已通過原生前置、發放者、回報者、監聽、ToDo、獎勵與 JournalGenre 的逐列核對。保持未註冊，所有中間階段 unresolved。實機、小版本與活動開放條件待證。

## 判讀與驗證

直接按原生 JournalGenre 編號與台服名稱列在 inventory.json、verified.json，不根據任務名猜職業或活動。未指名的原生分類亦保留編號。小版本及歷年活動是否能進入、現行活動的開放日期與條件，均未由 Expansion 欄證明。附冊的 Ex0 ID 與 Ex1–5 的所有原生具名集合逐一比對，互不相交；本輪已存在的其他版本補冊也驗過輸出 ID。沒有重寫、重排原 521 筆。

正式 QuestCatalog.Load 驗過新增單冊 1,263 筆；另與既有 1,411 筆合冊一次讀入 2,674 筆，ID 均唯一。所有新增任務在正式 Reachable 皆為 false。兩冊各測 2,645 個中間階段，5,290 次普通交談均被拒絕，階段與完成清單不變。另有 10 個非 NPC 回報端，連同中間階段合計 2,655 個 unresolved。1,237 個任務採原生固定物品類型 1，20 個類型 3、6 個類型 5 的條件式固定物品僅留原始證據。兩個任務有空槽保留額外欄位，未據此發獎。

從專案根目錄執行 `py -3 -B -X utf8 work/codex/arr-post/optional-quests/verify.py`，使用既有 SDK 在本層臨時目錄重播。若需要未註冊定義檔，可加 `--export work/codex/arr-post/optional-quests/optional.json`，指定檔案須尚未存在。inventory.json 提供逐筆分類及排除清單，verified.json 保存輸出雜湊與實際驗證基準 870d82a。沒有啟動遊戲、監聽或讀取存檔。
