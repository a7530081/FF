# 四人普通副本尾王血量的外部檢驗

先把原來五場的公式固定，再拿另外五場比對。四場落在校準等級內，最接近的近三等級倍率仍有 **29.50%** 平均絕對誤差。靜語莊園高估 **55.07%**。不建議自動寫回伺服器。台服 7.3 的原始最大 HP 仍待確認。

## 各場結果

|尾王|最低／同步|參考 HP|等級²|全體野外倍率|近三等級倍率|同步 × g|等級² 倍率範圍|
|---|---|---|---:|---:|---:|---:|---|
|Tangata|20／23|7434／8010|11347|11760|7727|14401|9889–14646|
|Graffias|24／27|10948|16339|15904|16289|18960|14240–21091|
|Lady Amandine|28／31|13204|22239|19992|20476|24490|19383–28707|
|Adjudicator|35／37|OPEN|34749|34160|34987|33789|30285–44854|
|Chimera|38／40|48480|40961|42420|43446|40026|35700–52873|
|Batraal ※|44／46|OPEN|54917|56224|57584|54405|47863–70888|
|Miser's Mistress ※|47／49|63403／67513|62661|64792|66360|63919|54612–80885|

※ 代表外推。等級與同步上限都在原本的 15–41／18–43 之內才計為內插。Qarn 暫以 **約 3.5 萬**、Dzemael 暫以 **約 5.5 萬**作測試量級，取原等級平方公式。最右欄取五場各自的 HP／等級² 最小到最大值乘上目標等級²，顯示校準倍率差異。它沒有保證覆蓋率，20、24、28 級的參考值都低於下界。兩個 OPEN 不納入誤差。

## 如何比較

[原始五場](../../../../data/original-client/spawns/encounters/duty-hp-reference.json) 為區域 1036、1037、1038、1041、1042。沿用 [原估算程式](estimate_hp.py) 的同一批尾王本體，每場一筆。所有候選只讀取目標等級和同步上限，再用[本機同級數值表](../../../../data/original-client/monster-hp-v3.json)的原始 maxHp 和成長係數 g。首領、一般敵人與增援分開，沒有加入掉盾量、治療量或多次出現的同一個本體。

- 等級平方、全體野外倍率、同步 × g 分別取五場 HP 除以該場等級平方、同級野外 maxHp、同步上限 × g 的中位數，再乘目標的同一項。
- 近三等級倍率在五場中取最接近目標等級的三場，等距選較低等級。只對這三場求 HP／同級野外 maxHp 的中位數。17 級和 32 級之間沒有校準場，對 24、28 級的估值尤其脆弱。
- 每場以各來源的「絕對差 ÷ 來源 HP」計算誤差，完全相同的數字去重，有歧義的數字先在場內平均，最後跨場平均。每場一票。來源範圍取各場最低或最高誤差再平均。兩份參考值均保留，不合成新的實測值。

|算法|內插四場平均|內插來源範圍|內插最大單筆差|外推一場平均|
|---|---:|---:|---:|---:|
|等級²|45.08%|43.71%–46.45%|68.43%|4.18%|
|全體野外倍率|40.42%|39.00%–41.84%|58.19%|3.11%|
|近三等級倍率|29.50%|29.44%–29.55%|55.07%|3.19%|
|同步 × g|65.71%|63.97%–67.45%|93.72%|3.07%|

近三等級倍率對 20 級兩值分別高 3.94%、低 3.53%，24 級高 48.79%，28 級高 55.07%，38 級低 10.38%。47 級外推對兩值分別高 4.66%、低 1.71%。只驗到一場外推，不能推及其他等級、難度、職業或八人討伐。

校準與留出副本分離，來源仍有關聯。五個校準樣本中四個來自 Fandom，其中兩個共用同一篇。排除檢驗資料中的同站來源後只剩三場內插，都出自同一個玩家系列，近三等級倍率平均差增至 35.80%。[同篇與同站敏感度](source_sensitivity.py) 另測校準樣本集中度。上述比較用於探索，沒有在這五場上重新調參或開啟任何設定。

## 數字的出處與排除理由

- [Halatali 20／23](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/98319325b98/) 的 Tangata 取自 [Fandom](https://finalfantasy.fandom.com/wiki/Halatali) 和 [玩家第 42 章](https://forums.somethingawful.com/showthread.php?noseen=0&pagenumber=16&perpage=40&threadid=3778738)。後者由[章節索引](https://forums.somethingawful.com/showthread.php?threadid=3778738)定位為 3.5–3.56。[7.1 改版](https://na.finalfantasyxiv.com/lodestone/topics/detail/9b42b2425f3a680caea3281ccd65c99677cb00e2/)已調整此戰。
- [Graffias](https://forums.somethingawful.com/showthread.php?noseen=0&pagenumber=17&perpage=40&threadid=3778738) 和 [Lady Amandine](https://forums.somethingawful.com/showthread.php?noseen=0&pagenumber=21&perpage=40&threadid=3778738) 只比對 1039、1040 的歷史本體。後者只取舊基底 255，排除額外護盾和同名困難版。[6.0 敵方 HP 下修](https://na.finalfantasyxiv.com/lodestone/topics/detail/561347e08971b12ae79ebdf8a4fd78043c95cca8)及 [6.1 副本調整](https://na.finalfantasyxiv.com/lodestone/topics/detail/808eb196b065ebd1b6ec130fac1402d99f7f90a4/)都沒有列出兩場的新數值。
- [Qarn 35／37](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/b7a48152df9/) 的 Adjudicator 留 OPEN。[23,879 屬第一王 Teratotaur](https://finalfantasy.fandom.com/wiki/The_Sunken_Temple_of_Qarn)。[7.2](https://na.finalfantasyxiv.com/lodestone/topics/detail/3c4910f373e497acd3428c37f6358e341e4cc06d/)已調整此戰。
- [Cutter’s Cry 38／40](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/d601f85dc1e/) 的 [Chimera](https://finalfantasy.fandom.com/wiki/Final_Fantasy_XIV_enemies/Chimeras) 採同副本、同等級的條目，未標量測版本。[7.3](https://na.finalfantasyxiv.com/lodestone/topics/detail/d59ffe73a7f15c0991239761c7c0b715a17e785c/)已調整此戰。
- [Dzemael 44／46](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/4a36cbca533/) 的 Batraal 留 OPEN。[27,489 是舊版 65 級](https://forum.square-enix.com/ffxiv/threads/31475-Kai-Crystallis-Presents-Notorious-Monster-Guide?mode=hybrid)。
- [Aurum Vale 47／49](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/f507633618c/) 的 Miser’s Mistress，見 [Fandom](https://finalfantasy.fandom.com/wiki/Final_Fantasy_XIV_enemies/Seedkin) 與 [Gamer Escape](https://ffxiv.gamerescape.com/wiki/Miser%27s_Mistress)，量測時間都不明。Dzemael 和 Aurum Vale 的 [7.4 調整](https://na.finalfantasyxiv.com/lodestone/topics/detail/06944d892fd98cc00b2a28ff77edbafa4f7eef54/)晚於目標版本，不能據此代入新版資料。

## 離線重現

在專案根目錄執行下列命令。第一行輸出各場結果與來源差異，第二行檢驗五場隔離、來源去重、歷史本體、兩筆 OPEN 和本頁數值表。

```powershell
& work/original-client-study/venv/Scripts/python.exe -B -X utf8 work/codex/takeover3/duty-hp/external_finals.py --json
& work/original-client-study/venv/Scripts/python.exe -B -X utf8 -m unittest discover -s work/codex/takeover3/duty-hp -p test_external_finals.py
```
