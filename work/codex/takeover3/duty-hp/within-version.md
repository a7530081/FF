# 同一副本的血量能否跨資料表換算

**1040 靜語莊園的兩組不重複數值相容，1039 托托・拉克千獄不相容。** 靜語莊園舊尾王換算後約 12,638–12,640 HP。這只供舊型態離線比較，現行尾王 14504 的血量仍為 OPEN。托托・拉克不輸出推算值。兩份社群表都未證實反映台服版本。

## 先把已知值藏起來重算

資料以舊版四人普通副本為範圍。先依怪物名稱編號和本體編號核對，重複生成點只取一次。不同名稱若共用同一對數值，也只投一票。每輪移除要檢查的整對數值及與它共用舊值或對照值的樣本，再取剩餘比值的中位數，乘回舊值並四捨五入。誤差為預測減去社群對照值。

|區域與對象|名稱／本體|舊值|對照|對照 ÷ 舊值|留一預測|差額|
|---|---|---:|---:|---:|---:|---:|
|1039 姆恩・圖伊紅花苗|154／1359|2,011|1,340|0.666335|1,628|+288|
|1039 守衛鞭，戰鬥增援|441／271|703|467|0.664296|570|+103|
|1039 豹尾花，中途首領|442／270|6,545|6,248|0.954622|4,354|−1,894|
|1040 攻擊獵犬、莊園的傭人|431／1363、434／1366|2,528|2,420|0.957278|2,420|0|
|1040 莊園的總管|427／274|8,116|7,768|0.957122|7,769|+1|

- 1039 的[舊版實錄](https://forums.somethingawful.com/showthread.php?noseen=0&pagenumber=17&perpage=40&threadid=3778738)和 [Seedkin 對照表](https://finalfantasy.fandom.com/wiki/Final_Fantasy_XIV_enemies/Seedkin)都分開列出通道守衛鞭與首領戰增援。通道的 441／1355 也是 2,011 → 1,340，與紅花苗數值相同，又與增援同名，僅核對身分。兩種小怪都約為原值的三分之二，中途首領卻接近原值的 95%。不能靠小怪比例調整舊尾王 444／259 的 10,948 HP。
- 1040 的[舊版實錄](https://forums.somethingawful.com/showthread.php?noseen=0&pagenumber=21&perpage=40&threadid=3778738)直接記錄傭人與總管的血量。[攻擊獵犬舊表](https://ffxiv.gamerescape.com/wiki/Attack_Hound)也列 2,528。雙編號對照分別取自 [Beastkin](https://finalfantasy.fandom.com/wiki/Final_Fantasy_XIV_enemies/Beastkin) 和 [Ashkin](https://finalfantasy.fandom.com/wiki/Final_Fantasy_XIV_enemies/Ashkin)。總管的 7,768 僅在本檢查使用。不同頁面可能沿用相同底表，並非獨立場次。

對舊整數血量 x 和對照整數血量 y，若正數四捨五入，能得到 y 的倍率範圍為 `[(y − 0.5) / x, (y + 0.5) / x)`。1040 兩組範圍有交集，1039 三組沒有交集。這只檢查數學相容性，沒有假設遊戲必然採用相同取整方式。

## 1040 舊型態的條件估計

以下每個舊值分別乘以 2,420／2,528 和 7,768／8,116，取四捨五入後的最小值與最大值。範圍只顯示改用另一組倍率的影響。兩個結果相同也不代表血量已實測或誤差為零。

|舊型態|名稱／本體|舊值|推算 HP|
|---|---|---:|---:|
|莊園的女僕|633／276|1,264|1,210|
|莊園的守衛，門外|428／275|8,952|8,568–8,570|
|莊園的守衛，尾房增援|428／258|1,119|1,071|
|隨從女工，首王|423／272|17,904|17,136–17,139|
|莊園的小丑|426／273|7,385|7,068–7,070|
|阿芒迪娜女士，舊本體|422／255|13,204|12,638–12,640|

舊值皆來自同一篇[普通莊園實錄](https://forums.somethingawful.com/showthread.php?noseen=0&pagenumber=21&perpage=40&threadid=3778738)。門外守衛半血撤退，表內仍採最大血量。尾王另有護盾，沒有加到本體。兩個守衛的對應由 [1040.json](../../../../data/original-client/spawns/encounters/1040.json) 的舊位置與圖層推定，3633689 屬於 `LVD_BNPC_01`，3632945 屬於 `LVD_BNPC_BossBattle`。

[官方 6.1 調整說明](https://na.finalfantasyxiv.com/lodestone/topics/detail/808eb196b065ebd1b6ec130fac1402d99f7f90a4/)列出兩個副本的改動，未公布相應的生命值。[副本定義](../../../../data/original-client/duties/cfc-6.json)把現行尾王 14504 與舊點 255 分開。現行守衛 14505、14698 和隨從女僕 14506 同樣不套表。若要解除保留，需要標明版本、難度和本體的獨立觀測。

## 重跑

在專案根目錄執行下列離線檢查。程式唯讀核對[參考表](../../../../data/original-client/spawns/encounters/duty-hp-reference.json)、任務隊伍設定、怪物身分及層別，沒有註冊、開關或伺服器寫入。

```powershell
& work/original-client-study/venv/Scripts/python.exe -B -X utf8 -m unittest discover -s work/codex/takeover3/duty-hp -p 'test_within_version.py' -v
```
