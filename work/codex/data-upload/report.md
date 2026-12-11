結論：三次資料提交已推送main，8465檔、689404571位元組精確符合A+B+C；新掃描命中0，C全部通過條件並已提交，沒有state、二進位或封存檔。

# 任務15：config與主線資料上傳

| 部分 | 提交 | 授權資料檔案數 | 原樣blob位元組 | 控制檔 |
| --- | --- | ---: | ---: | --- |
| config | 3009797 | 24 | 1695460 | .gitignore |
| data-nonstory | eb2fa9d | 1135 | 187610943 | 無 |
| data-story | 9a7c772 | 7306 | 500098168 | 無 |

config提交另含.gitignore（1檔）；不計入8465個資料檔的合計。報告以後續獨立work/codex提交交付。

## 範圍與驗證（MEASURED-static）

- A：8285檔、583161036 B；B：77檔、25665183 B；C：103檔、80578352 B。preflight.json三組精確吻合、互斥，禁止路徑0。
- B的reference 28檔包含huiji與official-guide子目錄；初步只列直屬4檔的口徑已修正，未擴大到任務外資料。
- 暫存集合精確等於A+B+C；對索引blob執行任務14同一組模式，沒有新增命中，沒有非允許命中，沒有state或二進位／封存檔；任何檔案均低於100 MB。詳staged-validation.json、staged-blobs.json。
- 三批提交直接使用已掃描的不可變blob，不在提交時重新抓取可能改變的來源內容；各提交的集合與分批名單精確相等。
- .gitignore改為169行資料夾／副檔名規則區塊，未使用幾千個逐檔例外；在現有全部config/data上驗證只放行8465檔，未選集合仍忽略。也檢查新同類JSON自動放行，禁止目錄、二進位、封存檔、憑證與state繼續忽略，見ignore-validation.json。
- data/story/cutscenes、quests、jobquests、opening、直屬檔案，data/ui、data/reference及catalogue/README.md都未提交。

## C命中判讀

102個檔案共2306個字串欄位情境，命中全部位於Lua解碼器輸出的函式原型編號。不是主機、網址或位址欄位；逐筆判定見c-assessment.json，未貼實際命中字串。
程式依據：tools/story/luab_decode.py的_func原型path與closure render（68、243、489-490行），build_quest_scenes.py:451–458將方法名稱複製到method/raw。
C103檔全部已重新掃描，包括任務14略過的大檔；沒有額外命中。GitHub對data/story/scenes/69387.json顯示58.42 MB大小提醒，推送成功；未安裝LFS。
最大檔案：data/story/scenes/69387.json，61252961 B。

## 主線轉換快取（唯讀量測）

已知及補齊樣式實存 205 檔、1218178228 B；超50 MB 6檔、超100 MB 1檔。
現行served-index與fields設定選到的條件式子集 126 檔、848789845 B。這是靜態讀取可能集合，不是每次啟動都實際讀取的追蹤結果。
補查music/music.json；spawns屬原生生成表缺少時的回退。完整路徑、大小與程式行號見runtime-cache.md/json。沒有打開state檔案內容，也沒有任何state進入Git。
data/tests/zone不存在；test_e3.py:14、test_event_packets.py:17、test_inventory_packets.py:16以分段常數組出該路徑，是否必備或選用跨檢取決於分支。本輪不執行測試。

## 交付範圍

未改遊戲、服務程式或存檔，未安裝工具，未強制推送。先前未提交工作保留。資料推送已完成，接著交付本任務報告；任務15完成後才開始任務16。
