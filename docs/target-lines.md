# 台服目標線與聯繫線的來源

## 焦點目標情報

在野外或副本選取一隻敵人後按 Shift＋F，可持續查看牠的名字、生命條、正在蓄力的讀條，以及戰鬥已回報的暈眩或易傷。切換到另一個敵人、清空目前目標時，原先的焦點仍會更新。按 F10 或點擊焦點名稱可重新選取，並可用 Shift＋F 解除。右鍵點當前目標情報可設定焦點，右鍵點焦點欄可解除。離開區域、更換戰鬥場次、目標被擊倒或從場上移除時會清掉舊焦點。[台服畫面導覽](https://www.ffxiv.com.tw/web/intro/guide/game_manual/view/index.html) · [台服預設操作](https://www.ffxiv.com.tw/web/intro/guide/game_manual/operation/index.html)

台服原檔 `ui/uld/focustargetinfo.uld` 指定了生命條與詠唱條所用的五個材質區塊。原部件與 TargetInfo、PartyList_GaugeCast 上已匯出的區域逐一比對雜湊和座標。介面使用金色焦點文字與生命條，重選敵人透過既有目標指令交回伺服器。野外以各自的地圖實例識別居民，同種敵人可分別選取。四個獨立帳號的怪潮實拍同時觀察花甲蟲與松鼠的不同讀條。[原版畫面](https://www.ffxiv.com.tw/web/intro/guide/game_manual/images/content/view/01-17-01.jpg) · [材質來源](../evidence/client/controls/focus-target-source.json) · [實際實測](../evidence/client/controls/focus-target.json) · [兩隻敵人的讀條](../evidence/client/controls/focus-casting.png)

## 遊戲畫面可以確認的行為

| 畫面 | 來源與判讀 |
| --- | --- |
| 選取敵人時，敵人之間出現黃色聯繫線 | Square Enix 的範例以黃線連起會一同加入戰鬥的敵人。官方提到角色與敵人的等級有顯著差距、與多名隊員同行，以及陸行鳥參戰時可能出現。官方沒有提供等級差數值。[官方解說](https://na.finalfantasyxiv.com/uiguide/battle/battle-target/target_linkline.html) · [官方原圖](https://lds-img.finalfantasyxiv.com/uiguide/na/b7/0d5b10ed424bb6164f8034f42ea08fb32da38a.jpg) |
| 敵人剛轉向自己時，紅線從敵人射來 | ARR 時期 Requnix 的實玩紀錄在 Gameplay 章節描述了顏色、方向與觸發。台服教學與本機素材可驗證箭頭外形，原版顯示秒數及染色色碼仍待實機逐格量測。[第一手實玩紀錄](https://requnix.com/final-fantasy-xiv-a-realm-reborn-review/) |
| 選取、開啟自動攻擊、施放技能 | 台服教學先操作選取，接著示範發動動作。兩張選取圖裡可以看到頭頂游標及腳底目標環，紅色橢圓是教學圈選。戰鬥中的技能截圖顯示目標頭頂的自動攻擊記號。這幾張圖無法推定每次玩家攻擊、敵人施法或友方治療都會沿角色間播放某一顏色的線。[第四章](https://www.ffxiv.com.tw/web/intro/beginner/page04.html) · [選取原圖](https://www.ffxiv.com.tw/web/intro/beginner/images/page04/03_1.png) · [技能原圖](https://www.ffxiv.com.tw/web/intro/beginner/images/page04/06.png) |
| 坦克已取得敵意 | 台服第七章的截圖以敵對列表紅色方塊表示坦克拉住敵人，厚粉紅箭頭是編輯註解。日版官方入門手冊印刷頁 38–39 說明敵人的仇恨與攻擊對象，另有範例說明造成傷害及治療會提高仇恨。[第七章](https://www.ffxiv.com.tw/web/intro/beginner/page07.html) · [坦克畫面原圖](https://www.ffxiv.com.tw/web/intro/beginner/images/page07/04.png) · [日版官方手冊](https://www.finalfantasyxiv.com/beginner/read/read2111.pdf#page=21) |

## 本機依據

- `Addon_0_tc` 的 7574、7575、7576 分別是顯示目標環、目標線、聯繫線。7577 是受到敵對性質技能時自動選中目標。繁中 `TextCommand_0_tc` 的 304 與 305 分別提供 `/目標線`（`/targetline`）與 `/聯繫線`（`/linkline`）。國際英文版將後者稱為 `/aggroline`。[國際服官方指令](https://na.finalfantasyxiv.com/lodestone/playguide/db/text_command/?page=3)
- `HowTo_0_tc` 第 7 列「戰鬥」指向 `HowToPage_0_tc` 的 150–153 及 190–193。150 與 190 對應鍵鼠與手把開啟自動攻擊的操作，共用圖片 150931。已核對 `ui/icon/150000/tc/150931_hr1.tex` 的畫面。蠍子頭上是紅白的自動攻擊圖示。此 TEX 的 SHA256 為 `e864973554e87200c11fa1fd8f20d95d174b092e3b686218b3187e095f1dfb5a`。
- `LogMessage_0_tc` 第 536 列記錄仇恨提高，第 2099 與 2130 列提示敵人鎖定攻擊目標。這些文字沒有連線的顏色、持續時間或材質路徑。官方介面說明另列出敵對列表與目標資訊的用途。[台服介面手冊](https://www.ffxiv.com.tw/web/intro/guide/game_manual/view/index.html)
- 原始執行檔以字串具名引用 `common/graphics/texture/-target_line.tex` 與 `-target_line_glow.tex`。兩者都能在 `ffxiv/000000.win32.index2` 找到。兩張均為 256 × 256 BC3，RGB 全白，透明度刻出箭頭與外光，箭頭尖端朝圖面上方。這些檔案能重現輪廓，顏色須由繪製端賦予。獨立的敵人互連黃線與這兩張圖的材質綁定尚無直接證據。[實際欄位、檔案雜湊及像素範圍](../evidence/client/target-marks-source.json)

從專案根目錄執行 `python tools/engine_route/prepare_target_marks.py` 會重新檢查原始檔、讀取台服設定文字、產生兩張 PNG，並更新證據。相依項目為 Pillow 及專案既有的素材橋接工具。輸出在 `state/conversion-cache/ui/targetcursor`，原始安裝供唯讀提取。先前測試用的 Channeling 第 12 列，其 AVFX 沒有證據能對應通用 HUD 目標線，現行提取已排除。

