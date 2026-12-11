# 解鎖排序

輸入：quests.json。這份報告只做計算，數字準不準取決於輸入檔。

共 521 個任務：自己不缺東西的有 164 個，從頭一路走得到的有 46 個，實機驗證過的有 2 個。

| 類別 | 總數 | 可玩 | 走得到 | 實機驗證 |
| --- | --- | --- | --- | --- |
| class | 183 | 46 | 35 | 2 |
| main | 298 | 118 | 11 | 0 |
| other | 40 | 0 | 0 | 0 |

## 建議的順序

每一步都選「補上之後，走得到的任務增加最多」的那一項。標了「要搭配」的項目單獨補上不會增加，要和排在它後面的項目一起才見效。

| 順位 | 補上什麼 | 多走得到幾個 | 累計走得到 | 備註 |
| --- | --- | --- | --- | --- |
| 1 | scene-order | 3 | 49 |  |
| 2 | data | 9 | 58 |  |
| 3 | instance-duty | 15 | 73 |  |
| 4 | eobj | 2 | 75 |  |
| 5 | event-enemy | 5 | 80 |  |
| 6 | quest-battle | 9 | 89 |  |
| 7 | cutscene | 37 | 126 |  |
| 8 | kill-binding | 33 | 159 |  |
| 9 | event-npc | 7 | 166 |  |
| 10 | kill-k2 | 6 | 172 |  |
| 11 | emote | 349 | 521 |  |

## 現在擋在最前面的任務

前置都走得到、自己還缺東西的任務。「後面還有」是排在它之後的任務數。

| 任務 | 類別 | 還缺 | 後面還有 |
| --- | --- | --- | --- |
| 65643 歡迎來到海洋之都 | main | scene-order | 346 |
| 66207 美味的慰勞品 | main | scene-order | 343 |
| 65981 追蹤可疑者 | main | cutscene、eobj、quest-battle、scene-order | 341 |
| 65991 創造現實的魔紋 | class | cutscene、eobj、event-enemy、kill-binding、scene-order | 23 |
| 65646 擊滅粉碎團 | class | eobj、event-enemy | 18 |
| 65582 雙眼與單弓 | class | cutscene、eobj、scene-order | 14 |
| 65583 無懼的尖槍 | class | event-enemy、kill-binding、scene-order | 14 |
| 65584 土之試煉 | class | cutscene、event-enemy | 14 |
| 65792 粉碎戰斧的劍風 | class | emote、event-enemy、kill-binding、scene-order | 14 |
| 65849 豪傑的試練與責任 | class | eobj、quest-battle、scene-order | 14 |
| 65883 迫近之危 | class | eobj、event-enemy、event-npc、scene-order | 14 |
| 66090 堅若磐石 | class | eobj、event-enemy、scene-order | 14 |
| 66664 來自北方的協助請求（黑渦團） | other | data、instance-duty | 1 |
| 66665 來自北方的協助請求（雙蛇黨） | other | data、instance-duty | 1 |
| 66666 來自北方的協助請求（不滅隊） | other | data、instance-duty | 1 |
| 65893 滴水之恩 | other | data、instance-duty | 0 |
| 65894 挑戰未知的工匠 | other | data、instance-duty | 0 |
| 65895 激情與夢想 | other | data、instance-duty | 0 |
| 65896 慈母手中物 | other | data、instance-duty | 0 |
| 66236 我的專屬陸行鳥（雙蛇黨） | other | data、scene-order | 0 |
| 66237 我的專屬陸行鳥（黑渦團） | other | data、scene-order | 0 |
| 66238 我的專屬陸行鳥（不滅隊） | other | data、scene-order | 0 |
| 66300 埋在聖堂中的疑惑 | other | data、instance-duty | 0 |
| 66406 古神殿的陰影 | other | data | 0 |
| 66457 獻給親愛的戰友 | other | data、eobj、instance-duty、scene-order | 0 |
| 66515 調查澤梅爾要塞 | other | data、instance-duty | 0 |
| 66550 黃金之谷 | other | data、instance-duty | 0 |
| 66672 南方堡死戰 | other | cutscene、data、instance-duty | 0 |
| 66677 神秘地圖 | other | data、instance-duty | 0 |
| 66718 埋沒聖堂的尋石之旅 | other | data、instance-duty | 0 |
| 另有 1 個沒列出 | | | |

## 每一項各擋了多少

| 項目 | 提到它的任務 | 只差它的任務 | 單獨補上多走得到 |
| --- | --- | --- | --- |
| scene-order | 208 | 17 | 3 |
| data | 56 | 11 | 1 |
| event-enemy | 127 | 34 | 0 |
| cutscene | 62 | 23 | 0 |
| instance-duty | 62 | 7 | 0 |
| eobj | 137 | 5 | 0 |
| quest-battle | 91 | 3 | 0 |
| kill-binding | 37 | 0 | 0 |
| kill-k2 | 28 | 0 | 0 |
| emote | 9 | 0 | 0 |
| event-npc | 2 | 0 | 0 |

## 要注意

有 19 筆前置任務不在輸入檔裡，計算時當成已完成。前幾筆：
- 任務 65893 的前置 65892
- 任務 65894 的前置 65892
- 任務 65895 的前置 65892
- 任務 65896 的前置 65892
- 任務 65896 的前置 66676
- 任務 66655 的前置 66241
- 任務 66656 的前置 66241
- 任務 66657 的前置 66241
- 任務 66658 的前置 66241
- 任務 66659 的前置 66241
