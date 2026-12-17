# 7.3 永久幽界中央終端的第二戰

四人普通隊暫取 **補師對手 197 萬、坦克對手 250 萬、兩名輸出的對手各 330 萬 HP**。四名合計約 1,107 萬，分四條血量。僅供離線估算，台服實測仍為 OPEN。[本機資料](../../../../data/original-client/duties/e27-dt/cfc-1028.json)確認 CFC 1028、區域 1292、等級 100、四人和最低平均裝等 720。檔案中的尾王不參與此計算。

## 同一角色每則回報只算一票

單位為萬 HP，括號為假設四捨五入的下界至上界，含下界、不含上界。首列假設取到萬，後兩列假設取到十萬。原文未交代精度，區間只示範捨入影響。兩名輸出共用同一則數字。

|回報日期與來源|補師對手|坦克對手|每名輸出的對手|
|---|---:|---:|---:|
|[2025-08-09 英文留言](https://www.reddit.com/r/ffxiv/comments/1ml9cb2)，原單位百萬|197（196.5–197.5）|258（257.5–258.5）|341（340.5–341.5）|
|[2025-09-03 英文回憶](https://www.reddit.com/r/ffxivdiscussion/comments/1n7pxrx)，原單位百萬|200（195–205）|250（245–255）|330（325–335）|
|[2026-10-08 日文更正](https://umadori-ff14.com/archives/63534199.html)，原單位萬|190（185–195）|240（235–245）|320（315–325）|

日文第 426 則自行更正第 424 則多寫的一位數，文章轉載於 2026-11-29。後期回報的遊戲版本未明，僅作折衷比較。只看兩筆 2025 年回報的中間值為 198.5、254、335.5 萬。各來源均無可追溯的原始滿血紀錄，無法確認是否扣除額外目標。[四人分工](https://ffxiv.consolegameswiki.com/wiki/The_Meso_Terminal)對照官方敵人名稱為補師 [Bloody 緋](https://jp.finalfantasyxiv.com/lodestone/playguide/db/npc/enemy/2bcd056f06b/)、坦克 [Pale 黃](https://jp.finalfantasyxiv.com/lodestone/playguide/db/npc/enemy/979f1cb88ae/)、輸出 [Ravenous 蒼](https://jp.finalfantasyxiv.com/lodestone/playguide/db/npc/enemy/c3bc8294cab/) 及 [Pestilent 翠](https://jp.finalfantasyxiv.com/lodestone/playguide/db/npc/enemy/c6c8e97d8ef/)。模型排除 Hellmaker 等額外目標，不外推至非標準隊伍。

## 刻度檢查與版本

[離線計算](meso_scenarios.py)取三筆中位數，另由 [hp_grid.py](hp_grid.py) 取得 100 級候選基準 188,300。每一格 1,883 HP，最近格分別為 1,969,618、2,500,624、3,300,899。九個原始約數都沒有精確落在格上，首列每個回報仍容許五種倍率，因此保留原中位數。執行 `python -B meso_scenarios.py` 可列各筆整數上下界與倍率範圍。

[7.2](https://na.finalfantasyxiv.com/lodestone/topics/detail/3c4910f373e497acd3428c37f6358e341e4cc06d/) 將 Tender Valley、The Strayborough Deadwalk、Yuweyawata Field Station 的裝等同步設為 730。[7.3](https://na.finalfantasyxiv.com/lodestone/topics/detail/c04405c6cbe8519a0b6c8aa5e4d88a5d447419c9/) 中央終端僅列入場均裝 720，[7.4](https://na.finalfantasyxiv.com/lodestone/topics/detail/06944d892fd98cc00b2a28ff77edbafa4f7eef54/) 才為它和 The Underkeep 新增同步 760。估算 7.3 時不套用後來的上限。
