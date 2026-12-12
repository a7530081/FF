# 時尚品鑑的每週主題與部位線索

直接讀取本機 EXH 與每筆 EXD。FashionCheckWeeklyTheme 的 495 列與 FashionCheckThemeCategory 的 260 列各只有一個字串欄，檔頭型別 0、位移 0。第 1 列分別是「老練大廚」與「寒冰」。兩表可供顯示題名或線索，欄位無法連到當週部位、裝備、染色與分數。這項結論只涵蓋此兩表。每週穿搭自動評分仍 OPEN，已有的 80 分門檻不填補部位分數。

執行 `py -3 -B -X utf8 check.py`，應得到 evidence.json 的兩份欄位與列數摘要。