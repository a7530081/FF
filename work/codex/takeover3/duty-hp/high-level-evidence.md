# 50 至 100 級副本血量的跨版本核對

2026-12-17，研究範圍截至 7.3。**目前沒有足夠的同版獨立樣本，不能把 2.0 低等四人尾王的公式外推到這些戰鬥。** 下列數字均供離線比較，沒有台服實測，也不會被執行時讀取。

[50 至 80 級折衷估值](expansion-scenarios.md)另列兩種換算法，舊資料與推算結果分欄。

## 50 級八人討伐戰

點場次可查官方配對條件，點 HP 可查社群表。四筆均取 Hard 區段的 50 級首領本體，排除普通四人與 Extreme。官方列標準編制為兩坦、兩補、四輸出。最低平均裝等是配對門檻，不代表測得血量時隊伍的實際裝等。

|場次|最低平均裝等|Fandom 本體 HP，版本未定|[5.58 玩家日誌](https://jp.finalfantasyxiv.com/lodestone/character/22677373/blog/4836526/)|處理|
|---|---:|---:|---|---|
|[真伊弗利特](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/2640986aff3/)|49|[321,831](https://finalfantasy.fandom.com/wiki/The_Bowl_of_Embers)|約 320,000|高約 0.6%，僅支持舊版量級，排除火獄之楔。|
|[真迦樓羅](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/b74b4328a17/)|52|[250,020](https://finalfantasy.fandom.com/wiki/The_Howling_Eye)|只列時間|分身、羽毛與石柱另計。44 級普通本體 47,300 是另一場。|
|[真泰坦](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/349d6ca4465/)|57|[386,308](https://finalfantasy.fandom.com/wiki/The_Navel)|只列時間|2024 國際服另有 349,333 的本體候選，詳下。34 級普通本體 26,070 是另一場。|
|[真希瓦](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/c38bedcfa46/)|80|[342,860](https://finalfantasy.fandom.com/wiki/The_Akh_Afah_Amphitheatre)|約 310,000|高約 10.6%，保留兩值，排除增援。|

差距按「表列值除以日誌約數，再減一」計算。日誌作者用解除限制的單人傷害與剩餘血量反推，原文以 5.58 為主，另有曉月補記。真伊與真希瓦兩列未標為曉月重測。只有時間的兩場不反推 HP。四張表同屬一個網站，兩筆日誌也來自同一篇，不能視為六個獨立來源。

### 真泰坦的同名本體與版本差距

[場次資料第 60–65 行](../../../../data/original-client/encounters/e28-arr-d4/60.json#L60-L65)將 2024-07-09 國際服的 349,333 列為推定值，最大 HP 的確認欄仍空白。[本體核對表第 51 行](../../../e26/plan/duty-bosses.md#L51)記錄 CFC 60、區域 293 的 1801／247 入場 HP 為 349,333，心核 1802／1508 先倒，本體其後才死亡。五個 1801／434 輔助物件各 2,589 HP，不能加進本體，也不能拿來當本體基準。兩份摘要源自同一場，僅計一次。

Fandom 的 386,308 比此場本體入場值多 **36,975，約 10.6%**（以 349,333 為分母）。離線若需要比較，優先用可定位場次的 349,333，另以 386,308 做差異測試，不取平均。未重讀底層日誌，無法確認入場是否滿血與跨版差異原因，台服 7.3 最大值及通關觸發仍為 OPEN。

## 3.0 至 7.3 四人主線樣本

官方連結供核對配對等級。表中的兩個裝等依序為最低平均裝等與進場同步上限。上限來源為官方資料庫現列值，除有版本公告外，不回推成首發當日的上限。

|版本及場次|等級|均裝／同步|可核對數值及限制|
|---|---:|---:|---|
|3.0 [The Aetherochemical Research Facility](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/923e0a1d1d0/)|60|142／180|[6.3 公告](https://na.finalfantasyxiv.com/lodestone/topics/detail/764840557caa22a8f77550b480aa3c79b2e733d2/)列出雙首領與 Ascian Prime 戰鬥調整，沒有提供新 HP。兩戰分開，舊版不併入。|
|4.0 [Ala Mhigo](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/c71bb06e67b/)|70|280／310|未取得可辨識 6.0 後版本的尾王本體 HP。|
|5.0 [Amaurot](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/c5de427bfef/)|80|410／440|[同一篇社群資料](https://finalfantasy.fandom.com/wiki/Amaurot_%28duty%29)依序列 The First Beast 4,321,600、Terminus Bellwether 1,480,000、Therion 6,423,200。二王中途退場出增援，三筆均無法確認壓縮前後，僅保留版本未定候選。|
|6.0 [The Dead Ends](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/ba59c193b71/)|90|540／570|沒有可獨立核對的 Ra-la 本體 HP。|
|7.0 [Alexandria](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/1e2a6c0010b/)|100|670／700|沒有可獨立核對的 Eliminator 本體 HP。|
|7.3 [The Meso Terminal](https://na.finalfantasyxiv.com/lodestone/topics/detail/c04405c6cbe8519a0b6c8aa5e4d88a5d447419c9/)|100|720／當版未列|[7.4 才新增同步 760](https://na.finalfantasyxiv.com/lodestone/topics/detail/06944d892fd98cc00b2a28ff77edbafa4f7eef54/)，7.3 的估算不套用此上限。下方數值屬二王分職對手，尾王仍缺值。|

### 相同等級也要區分對手與友軍

- [The Meso Terminal 第二戰](https://ffxiv.consolegameswiki.com/wiki/The_Meso_Terminal)有四位對手。[三份玩家回報的中位數](meso-scenarios.md)為補師對手 197 萬、坦克對手 250 萬、輸出對手各 330 萬。不能合成一條血量。
- 八人場次 [The Interphos](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/ba0e236d90e/)為 100 級，均裝 670、同步 700。[社群資料](https://finalfantasy.fandom.com/wiki/The_Interphos)分列敵方 Queen Eternal 67,204,270 和友方 Wuk Lamat 18,830,000。[普通難度有劇情轉場與友軍介入](https://ffxiv.consolegameswiki.com/wiki/The_Interphos)，表列數值未標觀測版本。友軍生命不列入敵方總量，玩家傷害總和也無法直接代表首領最大 HP。

## 估算邊界

[6.0 官方說明](https://na.finalfantasyxiv.com/lodestone/topics/detail/561347e08971b12ae79ebdf8a4fd78043c95cca8)確認敵人 HP、裝備和技能威力均受數值壓縮影響。[製作人說明第 3 則](https://forum.square-enix.com/ffxiv/threads/443994)舉例約剩五分之一，條件為 80 級、裝等 530。不能將同步 440 的 Amaurot 或其他等級全部除以五。[6.0 更新說明](https://na.finalfantasyxiv.com/lodestone/topics/detail/66a742165e9415790247c1a1f7d909abf5becb5c)也指出，解除限制時的額外增益依副本等級而異。

1. 校準先分改版、場次、難度、人數、等級、裝等範圍、敵我身分、本體／增援／可破壞目標及階段。只有同條件且能與本地生成點對上的本體資料才進入候選。觸發下一階段的百分比、護盾和多條血量分開記。
2. 缺樣本時，離線壓力測試可用「同步隊伍對該本體的有效每秒傷害 × 可攻擊秒數」估計玩家需要輸出的傷害量。扣除無敵、轉場和打增援的時間。存在回血、友軍傷害、強制結束或血條重置時，不能把結果當成最大 HP。
3. 驗證時同一場次及同一來源分組保留，避免用同一批數字同時訓練和驗收。版本不清、只有一次轉述或缺直接證據者維持 OPEN，不寫回遊戲設定。
