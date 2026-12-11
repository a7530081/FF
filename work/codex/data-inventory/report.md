結論：建議上傳 556.15 MiB（583161036 位元組、8285 檔）；有擋路發現：疑似敏感欄位／個人路徑、超大檔、來源未明及快取依賴；要你決定 288 組（221037 檔、85.14 GiB）。所有資料目前仍未暫存／上傳，修補檔未套用。

# 任務14：data、config、state上傳前盤點

此報告只提供檔名與種類，不提供密碼、權杖、帳號、電子郵件或IP的實際內容。MEASURED-static為本機統計／文字種類；分類、上傳建議為INFERRED；未驗證標OPEN。

## 三份清單（互斥、可相加）

- 建議上傳：8285檔，556.15 MiB。
- 建議留在本機：180062檔，60.13 GiB。
- 要我決定：221037檔，85.14 GiB。

表中同一路徑若出現在不同清單，指該目錄內不同檔案集合，不是重複計數；直屬檔案另列。上傳精確白名單見recommendations.json，需決定的逐檔原因見decision-files.md。

### 建議上傳

| 路徑／集合 | 檔案數 | 大小 | 類別與理由 |
| --- | ---: | ---: | --- |
| config/characters/[直屬檔案] | 2 | 228.30 KiB | A/B 混合候選；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| config/job-trials.json | 1 | 11.89 KiB | A/B 混合候選；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| config/jobs/[直屬檔案] | 2 | 51.47 KiB | A/B 混合候選；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| config/story/[直屬檔案] | 4 | 545.15 KiB | A/B 混合候選；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| config/towns/[直屬檔案] | 2 | 630.58 KiB | A/B 混合候選；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| config/travel/[直屬檔案] | 6 | 149.57 KiB | A/B 混合候選；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/jobs/curated | 39 | 311.34 KiB | A/B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/jobs/generated | 97 | 10.59 MiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/jobs/rotations | 31 | 4.50 MiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/jobs/spec-rotations | 19 | 1.39 MiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/jobs/strategies | 19 | 41.79 KiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/original-client/[直屬檔案] | 4 | 643.29 KiB | B（檔頭工具線索）；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/original-client/catalogue | 4 | 4.89 MiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/original-client/duties | 9 | 507.70 KiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/original-client/items | 1 | 61.89 KiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/original-client/npcs | 37 | 7.47 MiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/original-client/progression | 10 | 692.70 KiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/original-client/quest-battles | 102 | 1.56 MiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/original-client/quests | 561 | 48.60 MiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/original-client/spawns | 49 | 14.30 MiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/original-client/store | 5 | 2.61 MiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/original-client/travel | 8 | 1.45 MiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/original-client/weather | 1 | 149.58 KiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/story/msq | 1043 | 34.21 MiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/story/scenes | 6160 | 365.88 MiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/territories/[直屬檔案] | 4 | 192.01 KiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/territories/npcs | 52 | 53.68 MiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |
| data/territories/transports | 13 | 923.55 KiB | B；現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中 |

### 建議留在本機

| 路徑／集合 | 檔案數 | 大小 | 類別與理由 |
| --- | ---: | ---: | --- |
| data/reference/[直屬檔案] | 1 | 84.99 KiB | B/E；非本輪確認的現行或測試必要資料；衍生／參考輸出 |
| data/story/[直屬檔案] | 1 | 5.15 MiB | B；非本輪確認的現行或測試必要資料；衍生／參考輸出 |
| data/story/cutscenes | 1476 | 227.12 MiB | B；非本輪確認的現行或測試必要資料；衍生／參考輸出 |
| data/story/jobquests | 43 | 10.46 MiB | B；非本輪確認的現行或測試必要資料；衍生／參考輸出 |
| data/story/opening | 4 | 87.95 KiB | B；非本輪確認的現行或測試必要資料；衍生／參考輸出 |
| data/story/quests | 5264 | 110.62 MiB | B；非本輪確認的現行或測試必要資料；衍生／參考輸出 |
| data/ui/uld | 12 | 1.76 MiB | OPEN(A/B/E)；非本輪確認的現行或測試必要資料；衍生／參考輸出 |
| state/conversion-cache/field-hunts | 3361 | 6.85 GiB | B/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/conversion-cache/territories | 10438 | 1.71 GiB | B/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/conversion-cache/towns | 154136 | 50.17 GiB | B/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/intermission-final/server | 9 | 625.24 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/local-runtime/[直屬檔案] | 2 | 169.00 B | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/local-runtime/server | 9 | 969.92 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client | 4 | 168.08 KiB | D（未開內容）；受保護存檔；只統計數量與大小，未開檔、未複製 |
| state/original-client-runs/[直屬檔案] | 3 | 318.54 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e10b | 3 | 207.54 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e10c | 3 | 211.88 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e10d | 3 | 216.52 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e10e | 3 | 198.26 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e10f | 3 | 259.62 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e10g | 3 | 202.21 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e11-c1 | 3 | 214.75 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e11-c2 | 3 | 217.09 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e11-c3 | 3 | 212.75 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e11-c4 | 3 | 212.35 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e11-c5 | 3 | 214.79 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e11-cm1 | 5 | 171.61 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e11-cm2 | 5 | 176.17 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e11-cm3 | 5 | 150.76 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e11-mv1 | 3 | 203.96 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e11-p1 | 3 | 496.39 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-a1 | 4 | 186.84 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-a2 | 4 | 201.35 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-a3 | 4 | 122.29 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-a4 | 4 | 122.28 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-a5 | 4 | 122.29 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-a6 | 4 | 122.29 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-a7 | 4 | 197.98 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-b1 | 4 | 198.64 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-b2 | 4 | 164.62 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-b3 | 4 | 186.43 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-f1 | 4 | 231.98 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-f2 | 4 | 235.95 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-g1 | 4 | 254.07 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-l1 | 4 | 191.27 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-r1 | 4 | 165.59 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-r2 | 4 | 211.66 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-r3 | 4 | 210.28 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-r4 | 4 | 245.49 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-s1 | 4 | 183.71 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e12-s2 | 4 | 185.07 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e13-i1 | 5 | 242.78 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e13-i2 | 5 | 246.99 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e13-l1 | 3 | 325.42 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e13-q1 | 5 | 459.68 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e13-r1 | 3 | 454.06 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e13-r2 | 3 | 450.71 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e13-s152 | 3 | 310.80 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e14-b1 | 3 | 122.36 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e14-b2 | 3 | 145.09 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e14-n1 | 3 | 156.73 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e14-n2 | 3 | 156.74 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e14-r1 | 3 | 567.81 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e14-s152 | 3 | 650.00 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e14-t1 | 3 | 237.56 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e14-t2 | 3 | 222.95 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e14-t3 | 3 | 121.61 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e14-t4 | 3 | 167.24 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e14-z1 | 3 | 611.24 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e14-z2 | 3 | 125.27 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e15-a1 | 3 | 140.18 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e15-a2 | 3 | 140.18 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e15-a3 | 3 | 156.59 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e15-a4 | 3 | 124.21 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e15-p1 | 3 | 162.49 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e16-a4-1796671716 | 3 | 150.67 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e16-a4-1796671814 | 3 | 127.57 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e16-cnj-1796672166 | 5 | 181.37 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e16-f1-1796673599 | 3 | 151.96 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e16-f4-1796673735 | 3 | 228.09 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e16-f6-1796673901 | 3 | 227.00 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e16-f7-1796674068 | 3 | 164.34 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e16-gla-1796672447 | 5 | 181.25 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e16-m1-1796673336 | 3 | 133.06 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e16-p1-1796672000 | 3 | 323.97 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e16-q1-1796673462 | 3 | 133.06 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e16-s152a-1796672703 | 3 | 546.60 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e16-s152b-1796673019 | 3 | 546.15 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e18-a4-1796675151 | 3 | 156.58 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e18-cnj-1796675338 | 5 | 404.82 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e18-gla-1796675594 | 5 | 735.76 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e18-s152a-1796675850 | 4 | 993.34 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e18-s152b-1796676167 | 3 | 654.91 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e18-s152c-1796677010 | 3 | 669.82 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e18-v1-1796676646 | 3 | 152.48 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e18-v2-1796676897 | 3 | 152.49 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e18-w1-1796676484 | 4 | 191.40 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e18-w2-1796676570 | 4 | 169.15 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19-gla-1796682727 | 6 | 900.86 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19-own-1796683045 | 4 | 212.85 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19-thm-1796682529 | 4 | 184.69 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19b-own-1796683318 | 4 | 212.78 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19c-f6-1796696178 | 4 | 231.61 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19c-own-1796695980 | 4 | 203.73 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19c-xacn-1796694056 | 6 | 314.29 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19c-xarc-1796694284 | 6 | 322.27 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19c-xcnj-1796693570 | 6 | 326.37 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19c-xduty-1796695329 | 4 | 181.19 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19c-xgla-1796692794 | 6 | 326.50 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19c-xmnt-1796695862 | 4 | 152.03 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19c-xmrd-1796693828 | 6 | 322.98 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19c-xpgl-1796693053 | 6 | 323.08 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19c-xpre-1796695011 | 4 | 706.07 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19c-xq1-1796695587 | 4 | 130.94 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19c-xs152-1796694512 | 4 | 769.10 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19c-xthm-1796693311 | 6 | 329.01 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19c-xwea-1796695755 | 4 | 151.05 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19d-own-1796698387 | 4 | 203.95 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19d-thm-1796698190 | 4 | 178.12 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19d-xdir-1796697588 | 4 | 181.18 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19d-xdir3-1796697786 | 4 | 173.75 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19d-xdirq-1796697913 | 4 | 155.88 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e19d-xq1-1796698021 | 4 | 130.94 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e20-ebb-1796718980 | 4 | 128.68 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e20-edr-1796717499 | 4 | 155.89 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e20-efp-1796717802 | 4 | 153.85 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e20-eq1-1796717058 | 4 | 130.94 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e20-eq2-1796720323 | 4 | 130.94 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e20-erg-1796717332 | 4 | 198.87 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e20-erz-1796717635 | 4 | 329.92 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e20-est-1796717205 | 4 | 183.87 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e20-q1-1796720062 | 4 | 130.94 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e20-xarc-1796719836 | 6 | 391.98 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e20-xcnj-1796719353 | 6 | 325.70 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e20-xmrd-1796719609 | 6 | 381.24 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e20-xthm-1796719096 | 6 | 327.15 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e20b-edh-1796718129 | 4 | 145.34 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e20b-edr-1796717981 | 4 | 152.58 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e20c-edh-1796718281 | 4 | 145.35 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-eat-1796725362 | 4 | 118.58 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-ecc-1796725631 | 4 | 125.18 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-ecc-1796726981 | 4 | 126.60 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-ecc-1796727990 | 4 | 125.18 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-ecc-1796728807 | 4 | 125.18 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-ecc-1796729174 | 4 | 125.18 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-ecc-1796730302 | 4 | 125.18 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-edr-1796724040 | 4 | 164.69 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-edr-1796725777 | 4 | 168.23 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-ekit-1796734624 | 6 | 320.07 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-emact-1796730450 | 4 | 143.38 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-eop-1796725356 | 2 | 63.03 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-eq3-1796723888 | 4 | 112.44 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-eq4-1796725504 | 4 | 120.72 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-eq4-1796727863 | 4 | 122.17 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-est-1796726815 | 4 | 115.99 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-est-1796727128 | 4 | 189.33 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-est2-1796727787 | 4 | 137.58 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-estore2-1796728731 | 4 | 122.32 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-estore2-1796730669 | 4 | 122.26 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-estore2-1796730925 | 4 | 122.26 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-store-page-1796729088 | 4 | 122.26 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-store-web-1796731002 | 4 | 117.28 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-xcnj-1796724177 | 6 | 325.73 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-xcnj-1796726170 | 6 | 323.94 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-xthm-1796725913 | 6 | 326.13 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-xthm-1796727254 | 6 | 331.09 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e21-xthm-1796728137 | 6 | 326.36 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-eraise-1796745059 | 4 | 278.71 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-pacn1-1796743315 | 6 | 300.80 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-pacn2-1796743482 | 6 | 314.39 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-parc1-1796742902 | 6 | 299.91 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-parc2-1796743068 | 6 | 314.40 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-pcnj1-1796739854 | 6 | 303.38 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-pcnj1-1796741248 | 6 | 293.04 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-pcnj2-1796740021 | 6 | 314.90 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-pcnj2-1796741414 | 6 | 314.62 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-pgla1-1796740267 | 6 | 292.64 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-pgla1-1796741661 | 6 | 298.54 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-pgla2-1796740434 | 6 | 315.69 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-pgla2-1796741828 | 6 | 316.25 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-plcnj10-1796745908 | 6 | 325.07 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-plcnj20-1796746044 | 6 | 307.14 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-plcnj30-1796746181 | 6 | 294.02 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-plcnj40-1796746317 | 6 | 315.80 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-plcnj50-1796746454 | 6 | 325.44 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-plgla10-1796746590 | 6 | 332.20 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-plgla20-1796746727 | 6 | 291.16 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-plgla30-1796746863 | 6 | 294.36 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-plgla40-1796746999 | 6 | 323.64 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-plgla50-1796747136 | 6 | 328.48 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-plnc1-1796743729 | 6 | 282.13 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-plnc2-1796743896 | 6 | 308.43 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-plthm10-1796745226 | 6 | 328.75 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-plthm20-1796745362 | 6 | 304.20 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-plthm30-1796745499 | 6 | 293.32 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-plthm40-1796745635 | 6 | 304.69 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-plthm50-1796745771 | 6 | 304.81 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-pmrd1-1796742075 | 6 | 308.68 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-pmrd2-1796742242 | 6 | 310.79 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-ppgl1-1796742488 | 6 | 299.82 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-ppgl2-1796742655 | 6 | 308.34 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-prog1-1796744143 | 5 | 141.92 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-prog2-1796744309 | 5 | 141.95 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-pthm1-1796739440 | 6 | 306.08 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-pthm1-1796740834 | 6 | 307.83 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-pthm2-1796739608 | 6 | 315.84 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e22-pthm2-1796741001 | 6 | 316.11 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e23-eraise2-1796754526 | 4 | 330.19 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e23-pkcnj20-1796752306 | 6 | 324.88 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e23-pkcnj30-1796752623 | 6 | 324.23 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e23-pkcnj40-1796752939 | 6 | 381.87 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e23-pkgla20-1796753256 | 6 | 338.55 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e23-pkgla30-1796753573 | 6 | 325.07 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e23-pkgla40-1796753890 | 6 | 385.94 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e23-pklnc20-1796754209 | 6 | 313.86 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e23-pkthm20-1796751356 | 6 | 323.66 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e23-pkthm30-1796751673 | 6 | 324.83 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e23-pkthm40-1796751989 | 6 | 333.64 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-dsas-1796764771 | 1 | 80.97 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-dsas-1796766410 | 4 | 377.59 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-dsas-1796767883 | 4 | 362.50 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-dsas-1796769756 | 4 | 362.51 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-dsas6-1796773381 | 4 | 355.63 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-dsas6-1796774713 | 4 | 356.27 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-dsas6-1796775483 | 4 | 358.64 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-dsasexit-1796774097 | 4 | 237.53 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-dsasexit-1796775212 | 4 | 238.47 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-dsasnointro-1796773879 | 4 | 272.54 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-oathpld40-1796770586 | 6 | 355.68 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-orboff50-1796770252 | 6 | 306.96 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-orbon50-1796770419 | 6 | 306.94 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-orbs35-1796774266 | 6 | 352.31 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkcnj10-1796762819 | 6 | 403.53 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkcnj20-1796760283 | 6 | 344.09 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkcnj30-1796760600 | 6 | 324.24 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkcnj40-1796760917 | 6 | 400.65 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkcnj50-1796763135 | 6 | 404.21 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkgla10-1796763452 | 6 | 436.25 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkgla20-1796761233 | 6 | 310.70 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkgla30-1796761550 | 6 | 324.71 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkgla40-1796761868 | 6 | 401.43 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkgla40-1796767566 | 6 | 395.50 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkgla50-1796763768 | 6 | 329.00 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkrog20-1796764448 | 5 | 146.03 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkrog30-1796764765 | 2 | 1.45 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkthm10-1796762185 | 6 | 422.81 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkthm10-1796765776 | 6 | 414.70 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkthm20-1796759333 | 6 | 330.82 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkthm20-1796764826 | 6 | 332.13 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkthm30-1796759649 | 6 | 325.20 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkthm30-1796765142 | 6 | 324.84 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkthm30-1796767249 | 6 | 324.86 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkthm40-1796759966 | 6 | 322.43 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkthm40-1796765459 | 6 | 375.10 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkthm50-1796762502 | 6 | 405.25 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkthm50-1796766093 | 6 | 408.45 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-pkthm50-1796773062 | 6 | 404.89 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e24-q1-1796764312 | 4 | 130.94 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e25-dret1-1796789400 | 4 | 273.06 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e25-dret2-1796789537 | 4 | 273.05 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e25-dret3-1796789673 | 4 | 273.06 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e25-dsas25-1796787002 | 4 | 353.40 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e25-dsasall-1796787479 | 4 | 238.04 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e25-dsasdir-1796789809 | 4 | 340.61 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e25-dsasdir2-1796791608 | 4 | 353.45 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e25-dsasdir3-1796793317 | 4 | 353.42 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e25-dsasdir4-1796794658 | 4 | 353.41 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e25-dsasname-1796787626 | 4 | 238.04 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e25-mob153-1796786805 | 6 | 298.74 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e5a | 3 | 228.54 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e5b | 3 | 121.14 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e5b2 | 3 | 174.68 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e5c | 3 | 179.76 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e5d | 3 | 319.28 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e5e | 3 | 529.31 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e6a | 3 | 385.71 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e6b | 3 | 324.71 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e6c | 3 | 355.91 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e6d | 3 | 365.64 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e6e | 3 | 383.18 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e7a | 3 | 458.20 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e7b | 3 | 397.56 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e7c | 3 | 413.22 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e7d | 3 | 177.20 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e7e | 3 | 177.57 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e7f | 3 | 180.99 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e8a | 3 | 181.62 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e8b | 3 | 186.93 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e8c | 3 | 187.43 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e8d | 3 | 174.67 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e9b | 3 | 177.08 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e9c | 3 | 188.76 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/e9d | 3 | 186.46 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/owner-test-1796683807 | 4 | 165.17 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/original-client-runs/owner-test-1796713760 | 4 | 180.38 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/run-checks/addcea8bb5b147bda70fd97849a6ea86 | 4 | 22.12 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/00da38f2ae824119ad267d576b046625 | 5 | 409.28 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/0141cef52e59482e80be02d14006a8dd | 7 | 272.65 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/02692d6647644e96802b7d3489788478 | 7 | 275.61 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/03ab956cd7ea482bb1898503146762d2 | 24 | 10.81 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/0491579d37734b06a3e2252343ca4b8a | 11 | 180.53 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/06686564578a4437b6601aab0726f182 | 5 | 1.14 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/07d661f4d3144c89a9ce2f7677c414f2 | 4 | 557.68 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/097d0820ef6240b98ffb5f8e37396947 | 4 | 1.01 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/09aa2611a09d45ecba20602dbf23924c | 23 | 3.25 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/0a06b80f30ad400ebb2587b820e1e15b | 24 | 10.80 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/0a51656c6b9947728099af972fe8dce1 | 11 | 292.54 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/0a85631f2cf94d799a3e90c8220f7fbd | 4 | 1.69 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/0a97499807644ea4ab67f84bd1651f5d | 24 | 10.80 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/0b0a3fe6cfd94a4fb9010a6b3ec3b8cd | 5 | 523.27 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/0bb716dd43dd4e079dd5d8c03b606ac1 | 17 | 1.03 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/0cc87cad1abb47a48cb00f190853a5bf | 11 | 247.88 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/0cff9e551f004742a1eba5ddbca288ec | 15 | 1.15 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/0d2959f4380047259dccf44c68b2aef8 | 8 | 1.80 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/0d31ff0bd8874ee8b95bdee7308ea24d | 5 | 2.04 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/0f875bdd3c594e1697d3818e782aa58f | 16 | 3.09 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/0fa1182675a34151b1f3322f7f8eeefb | 42 | 14.94 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/10c26ce08040440aa50a407396e5e24e | 11 | 295.20 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/126fd5342b8d4769b82b9b3c473468cd | 11 | 292.58 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/1367e54f77014de091771555eb5d2505 | 7 | 275.18 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/14e9ec1aaa584da9b849048edf4f1a61 | 16 | 3.14 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/1535e47058524c718dea9d85c4b02614 | 4 | 14.57 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/155b00bdda6049ed95b0746467b57779 | 16 | 3.64 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/15f3c8af9df943bca480c559a27c511f | 7 | 274.99 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/17260bcaa4fa46ef8af26951606d6fbd | 3 | 38.70 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/18412fe9c88344bba1a68da57ae01d52 | 11 | 263.03 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/1c19c3c13fef496b9b27b366203f9aa8 | 7 | 266.27 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/1c2fc4598f6d4e5691fe64c20652fc7b | 24 | 10.80 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/1d1bf29edff74ffaa952cc099c219d79 | 11 | 1.01 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/1da7279e32bf480d8cd0e96aa5dc40d4 | 6 | 198.05 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/1ddbb0d2b4a24b1ba76563f61f8c423b | 5 | 767.23 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/1ddf3137e09c453682c9d458e17d310b | 5 | 2.06 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/1e35fa3476544d41a00777ff08af34da | 16 | 2.45 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/1f75e577a0b44850982aace821ff3020 | 11 | 281.70 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/249d009032e244b1b9b31a8b16f8996b | 32 | 4.56 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/2539c40391f940988cc46020b5988f3a | 24 | 10.80 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/254b7a3c7d29422dbd55fc3fafd33bb3 | 7 | 142.01 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/2716d2926a1c4b97a69c063e1ec68bec | 22 | 3.13 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/27178c95b81743daa45e98765300f551 | 32 | 11.70 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/295bc9d4770e4dc1887b503a3a889ab0 | 23 | 3.24 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/29be1ecc768641d9bf2b20db46ea9050 | 11 | 260.20 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/2a3d047b1f8344d1b9bed05a481a1348 | 45 | 15.22 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/2a5610ced2bc49d7b1c80af5d3942de0 | 11 | 1.41 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/2be15d116e0e48d9bf630716a2fd3b77 | 5 | 583.29 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/2cf3ced3ce6b49ea84d8990172524914 | 3 | 250.13 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/2d343a99b5d54eba93e388f3234f5243 | 6 | 221.21 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/2dba901f475d4772b25058dd782b90f5 | 16 | 3.62 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/3045c2ee7db24603a5692a049ff03e93 | 5 | 1.35 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/31bb68230f42437bb9429366aa6fdb4b | 25 | 11.91 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/31d8bd7a56074b4a961877442f71a6a5 | 16 | 2.98 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/31eb51af4556450d99cb672f902e7c95 | 32 | 11.71 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/3211bdae890c41e692636c0864e52884 | 42 | 12.96 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/333b43d591f14b6ba6d672875ded87d9 | 27 | 10.74 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/347e899e9eba456ea816c3a7f487ac6a | 24 | 10.81 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/3527ae55415942ff87486240b0cdbe1f | 8 | 795.74 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/35e68f8b73a846a282b16902c8ca760e | 5 | 1.32 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/3610f5c4334846ba930a3ef7e6926062 | 7 | 250.06 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/36150e95bb524ba983e8037e2be6c0cf | 11 | 295.18 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/37d5ff178cd84c549a5a3e591509d86c | 7 | 270.95 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/37f09cae364e49928ff9c8d5a0074484 | 15 | 500.04 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/3833431cc0ef49f1aef9710e45d3838a | 11 | 315.89 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/3d55b12abe744b27b2ce230183474640 | 11 | 295.18 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/3d813d8f240944ee9fb1d5ca2bdcb163 | 32 | 11.64 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/3dc0db2646af475996812665232ca8dc | 24 | 10.80 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/40ca591685a242019064f8daf13ea4db | 5 | 655.71 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/420103a409bb491691cfcad2ea35a6b1 | 11 | 295.19 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/447d273dfd1549289cdb6b72ac6a4238 | 11 | 291.52 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/44d89621d45e4694bfc62cd8e24601c6 | 16 | 2.98 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/44ebf295e8cb4c85a5ca999eeff64eb0 | 32 | 11.73 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/458ad42bd542460894a1e3710497d0d5 | 11 | 295.16 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/46c889f7767d411f926698aa80b3d56c | 14 | 2.01 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/46c9babbec8d4efc828df5e923009bb9 | 7 | 272.86 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/473d93cd1e794800a88af769e9ae96e4 | 23 | 3.16 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/47a311d81d6d4c6f8d45b82b98306672 | 11 | 295.21 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/482a67767c2644c4a0437eb469f198da | 24 | 10.80 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/48b6cdc3f6a34950ac10d6024d184278 | 16 | 2.43 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/4a604e5e29d0465bb84df94e87cb0a9c | 3 | 214.94 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/4acbe7d3f67249e3878d20ff4467a628 | 11 | 1.05 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/4bc7a40a1e1f427185044f6b38fff099 | 4 | 625.09 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/4cf03addbe424e5fa97ca5e998455ab7 | 11 | 295.18 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/4d4b924e64964ac68ac7c684240effe8 | 24 | 10.80 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/4d67bbc66ff24a10af7d41faddbfa17a | 5 | 658.66 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/4f11034f06e541829aff70c2249a434d | 3 | 306.98 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/5041af2055d14fcba9d4d00fc9424af9 | 16 | 3.17 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/505ab8d37888413fa85f5c60aa74cb0a | 4 | 267.58 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/50882627de5a4b809e11635d87f4cb1b | 11 | 292.57 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/514d1c069f1b45e99ad86982201a9476 | 11 | 975.74 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/526fd14fc1ca411aa27cd6aa1ee36eac | 45 | 15.21 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/52b5fde7363b4433a0a8f3570aeb1b16 | 8 | 680.14 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/5370c6650de64ea4bb8b0e020f1b0087 | 23 | 3.23 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/53e51a5a538b416591327c63334c4abd | 6 | 269.58 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/55627f07393442a9a99c22f92b6bcd7f | 5 | 1.85 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/575bbeec3967455c90737ee52da4c898 | 23 | 3.20 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/57618132bc9b4780b063d97f436adc18 | 5 | 767.23 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/57af1802e541414d8897f93c7effdd34 | 24 | 10.83 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/57c451b4ff324754a2483a05f4e06697 | 5 | 1.79 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/581ffb616e044da5872c54612d47db2d | 32 | 11.74 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/59c297c5727149d09a86eac6a29a8bfb | 5 | 91.95 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/5ae22fd3e2824a7090a68ef09a73cfe9 | 24 | 10.80 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/5ca5ce4b210a460eab137cd97a9ded7b | 4 | 486.11 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/5cb5338edd7b4da686c225c130166480 | 4 | 471.26 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/5d82a109bc7f4574a0f2369234b76bc5 | 32 | 11.74 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/6057a8f341574832b4ff024b14a3b441 | 16 | 3.02 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/61bdd45051244706b84f276cc2599e79 | 11 | 295.19 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/63b2d86be73b40eda8beea7d47fd5a39 | 24 | 10.66 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/64d3003ccc4446c7a9ec6c8ab3eee474 | 4 | 486.40 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/65aeec68ae9240648d0a9c73a2deeb13 | 5 | 654.35 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/65c69663aacc4401ae5fdb9e69dd0f24 | 11 | 295.19 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/664b5cb0ac5e4c6b9648dd9e6cc67ecf | 36 | 12.37 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/66d6f26d7bc742aab667adb7caf3de62 | 5 | 599.92 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/6a39aa3ed98346ec96a08da6f6d5295f | 11 | 264.70 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/6ac0e43540a4444fbc65ad034445b0ad | 24 | 10.81 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/6ba89155feca42408f2adefab3dc214c | 24 | 10.80 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/6c7c286df54a4305b6efbc82c4d12317 | 5 | 2.08 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/6cc99ed12c884008adfd016a4db98bde | 5 | 599.60 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/6d6cf1f2e9b242bbab047a63bb8e23da | 5 | 766.80 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/6ddd73b7034d400895b863bb58f43dbd | 10 | 180.79 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/6e134aae22604e328ae5d6c21eb9d6fa | 5 | 658.60 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/6e3c6a38a5c34a36bd2e48c5081d2871 | 4 | 455.10 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/6ebe42dab90c4cb9bcffa0ecf025554e | 32 | 11.71 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/6f584fc48b814a83a341b1066d6043a9 | 22 | 2.73 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/6fcf6a18542c4108aa01565001b358d4 | 5 | 2.06 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/701fe7fa34e44b28911fdb85a816091f | 3 | 260.79 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/707c0967be8f4ce3bc98e57c5c323230 | 3 | 306.96 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/7128d49d94a249eea46b91d02de992a4 | 16 | 2.98 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/719dff57ce94455c8928a61dd2011cf3 | 11 | 295.17 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/7204ad7555974019bc72ffd74b460f41 | 3 | 38.70 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/721aef0985e1413ba7b44e6b49ef9284 | 1 | 1.47 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/744845681ada4e409d9305e98db4d96d | 16 | 9.72 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/75477d3364114053936befec104423b8 | 45 | 15.23 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/76ca1fdb97b4443db21a7d77604c83e0 | 4 | 71.99 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/76e99024b92f482086374de6d2a4f0bf | 16 | 3.62 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/77b4bde59f1f4a69b7efc6386b46c7c8 | 8 | 931.78 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/783ad1feb580497eb99c427bd6442270 | 7 | 250.06 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/785d51d7c7a644f8a61ff3fd9f8e2364 | 16 | 3.12 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/786c9afcf35e4868ae158dd1a6e51f32 | 16 | 9.97 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/78926e51c3a94a55956c8e9674b6036a | 4 | 729.79 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/78975f9ae73d4143ab946bdd021978fb | 24 | 10.81 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/78f275e1705645f7ab8d247cdf880605 | 4 | 8.98 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/790666d295de4d44b394e6aa9c0d35e9 | 36 | 12.08 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/796e865a8c5748f6a1e347480bc01d88 | 4 | 311.01 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/7a120e1f61ab47108b8c323427f1e8f6 | 5 | 1.81 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/7a6ef500c1eb4419b3cd8717dc1aac70 | 36 | 12.49 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/7c0e3a9e0ddc42efad2aca0fd355389f | 32 | 11.76 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/801dffe4922449908f18a8b91d577ce4 | 45 | 15.21 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/8091ab8359c24da2947d9bcd41746ed6 | 14 | 1.90 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/80e44b32fd8446148535ffaa4756873a | 14 | 2.10 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/8166d51ed9f140cd950b103bb2ec3aa5 | 15 | 474.73 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/829e20e9ca3d4da6a86466988e01d8bd | 15 | 581.64 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/8458b23914524977aa0e0827d23bb84c | 25 | 4.59 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/86bb5a2bd9c741e59fda46db99540eb8 | 32 | 11.62 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/86d612a567b64e758731d544fad7f09e | 7 | 274.26 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/88983e6b5fe842318d2eb0f8eaa2f5d3 | 4 | 2.64 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/88f6e8b80649481080ee1ae4aa1272b7 | 5 | 1.02 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/892e53bc9bf4460eb8b010dc5dcc7b28 | 16 | 3.00 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/8a85592fc1be463b9f0715a2820cd6cc | 5 | 654.25 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/8b6b0c892fc54918ab56d3093e39314f | 35 | 12.27 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/8c611c0ac68f4d6f8e97cc85612fe345 | 3 | 408.91 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/8d7bc510457c4e79917a03f31c7e92f2 | 10 | 283.01 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/8dff892530e94627b9ab5e83a56df56c | 36 | 12.37 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/8f9a98a9910949feacd7e819d04b366c | 3 | 38.70 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/902bdb88807c455396c394c4041046db | 5 | 401.84 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/910bac9153b94cefa5787cdbefa01297 | 5 | 654.25 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/911045b5c9124579a8d0d3f24d14084d | 10 | 177.38 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/9234ae6bb5c44bbeb7faec5d0a8d1833 | 11 | 838.13 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/938a960e1e09463fa40b0af7321266ed | 23 | 3.22 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/94fef0e9f64944c3a82456c22e98521b | 5 | 665.26 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/95758f0162274f67beb40684f267425b | 4 | 105.56 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/98813ba747b94bea96d57469bdcf3c96 | 8 | 676.68 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/98c0d789654a4257bc92e44d7b615b5a | 42 | 12.96 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/990f7759675c4cb78849842d002f9c3b | 32 | 11.70 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/992d839da44e4039bf353ba49d448337 | 7 | 272.59 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/99998119d5d24a298fefdc01a6101386 | 8 | 969.27 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/9d56bb4082df4f3d8b7e26bece4efd55 | 23 | 3.24 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/9e028b562cb7448b8099f56c6fe73e70 | 5 | 1.54 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/9ee341cc78834321b9c9bdd688375880 | 32 | 3.85 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/9f8333c0fedd40e79ca400a67954ee30 | 7 | 272.10 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/a2bef619412541bbbadf8459dc8ac5ee | 3 | 306.96 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/a3883c2c35f7419490ad8fb738dd9e96 | 5 | 91.96 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/a41cc3ca0fe3446d83c7a7dcd601dcf2 | 32 | 11.71 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/a7917610574b40949ff0dfe5f70b3f72 | 36 | 12.09 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/a8eafa1562874325ab9240ddaef9e66a | 8 | 679.84 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/a9007fe6f56448088562f50ac15821b0 | 15 | 684.90 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/a90750a57aec454991443698145a12a4 | 8 | 1002.02 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/a9f309a463c54bcfb92488a64f6f4de2 | 1 | 1.47 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/aa6ea126d2f946cdbdf64a2ee48b7237 | 8 | 679.79 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/aa75cfbab54c4f9f8013b9fd8b0fc0fa | 11 | 319.86 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/aa8d794292af43348fb899405555e79a | 5 | 1.53 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/ab5842caa2bb43b3bbfe28b52705ad57 | 16 | 10.04 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/abad27297b0f44c2874cf883719e02dd | 15 | 552.00 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/abeacc57551e485d9045b2449c24ca3c | 16 | 9.27 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/acd82845a189477dbe12d0a85c19fc6a | 14 | 1.53 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/ad2d740b10fe4e82ae5e9732fb7db265 | 5 | 2.08 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/add8f5fcf2024e48839b815b5ecb6349 | 7 | 275.04 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/ae33429c2c8d4d498eead03afa070a50 | 32 | 11.71 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/afb1cb5b7a58478fb1f8b120a7dc1038 | 4 | 471.07 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/afe1d3ed98b240fc96e98cae45b402ff | 5 | 1.54 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/b0d2ad51c4694a1e92f4ce1144b340c0 | 14 | 3.34 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/b2c572b65d214436a485b8c2ed2ed699 | 8 | 931.76 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/b41c5faae74e447384d5d24992524489 | 5 | 636.41 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/b4b795f270c44a74a0ce19c59d094499 | 14 | 1.56 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/b4e04430a7a94be188c9a38e27706e25 | 32 | 3.76 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/b4fe02a0a38a41f8bab86342b1d5d536 | 16 | 2.97 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/b56d7b42de4c49f2b681d222b8a38bab | 24 | 10.81 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/b65d2ed514cc461ba36f402df886d37f | 16 | 3.12 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/b678d6ec041c4f8eaee2e8d8a10ca7c8 | 32 | 11.71 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/b71cf1c31b9e4e22afac3142c5ee8d26 | 16 | 2.98 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/b8cf05e95069447792cfd018cad30f8f | 16 | 8.09 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/b8e98627044c4ba5a500465e9048ed9c | 11 | 6.32 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/bc62081dc7d845f4a4394971a7523945 | 5 | 1.00 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/bccb38a8f5614233a4c837e7b5a7b2cf | 16 | 3.12 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/be93c1118b6c408b8ee84529e68d7e3c | 5 | 658.75 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/bfe1cf14e7cc46c49e27f16512d4fc16 | 24 | 10.80 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/c0f3bf45ed564c5f8fc2e974ab42dd61 | 11 | 295.18 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/c13018cf71bc4e92a2e505361503451b | 17 | 1.03 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/c1785f552f7444769b8b5275088f1d84 | 11 | 291.47 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/c1df2f76c44c4bc187e6b8392f527b38 | 11 | 261.33 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/c1eb836123d4457c8436f87560eeaf45 | 25 | 10.82 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/c2072b13fdaf4b5aa7f76ea009d99bfe | 25 | 4.59 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/c232b1a65c5e47eca4db19b99e21ad2c | 24 | 10.65 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/c2803efe323f46c89e82855259ccc438 | 8 | 795.74 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/c3d27824c0ed408d8216742cee840db7 | 16 | 3.51 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/c563003510364a87a4d7ed5b0f20fe3d | 45 | 13.31 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/c68b6fc5f5774d93b8541f4d76733c7a | 3 | 38.70 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/c945d8ca1719493a8839c51f1e352854 | 13 | 1.04 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/c9c28a904c904439b7e3d4823056b908 | 32 | 11.74 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/cb3af04dcca04fa2be51e53c10272cbe | 24 | 10.80 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/cbab7dc8862e4e7f80374bdad0ab76ba | 1 | 0.00 B | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/cc2fef61d6c04d03893f136c2ae3b9c9 | 24 | 10.81 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/cd231417bd6540d0a202b3adf27bca5a | 15 | 521.67 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/ce7ebadbe71e47dd867ef3e244f452ac | 24 | 10.80 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/d12554f8393c4c35a875402780a8f3da | 16 | 2.76 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/d22bcca4c3b847af81314e4a88290881 | 11 | 366.99 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/d56a1c91ea284086bc8cb9f86e6aa50d | 45 | 15.26 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/d5faba9177704d5ea452e87aaed82957 | 5 | 655.17 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/d7a69083a02b4f979fd8c2605e92a185 | 13 | 678.45 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/d9c76e47dbcd49cd928a925fc51928b5 | 45 | 15.21 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/d9ef7f0cd1ee4820b0b90101e5b62feb | 5 | 665.30 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/dac3a534bc5349f1bd8be3802a4cf391 | 32 | 3.62 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/dc5fdb35a2674dff8f9aad28e2970b47 | 16 | 2.99 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/dd3dea94be004be6a33dedf2de9a6b38 | 32 | 11.74 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/ddf59e53422e4eed93948b52cf519fdf | 16 | 8.04 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/dff690385a4b42dab08ebf80e6069a8b | 11 | 324.61 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/e23ba324d3d44788911545b9364c67c1 | 4 | 10.99 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/e2a2a4c9467145e795d52f3103ebbb40 | 1 | 1012.00 B | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/e307ac8f967841bb98b97c3036710ff0 | 11 | 1.22 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/e3d4d701aa264591b86bcd8ab27ab577 | 5 | 655.67 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/e3d88a8baa8f49a282ce5f2206a301c6 | 15 | 1.27 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/e4d7464594d04b1f8f9893c27e655f0d | 11 | 295.21 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/e71e4529a2254b4296d7866bf6390c55 | 15 | 1.27 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/e7fa5fd1821444788f63ae0bd6a4460b | 5 | 655.71 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/e863b1adf8c847489a17559516332204 | 4 | 72.00 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/e8bf3b77869f40d39050a08cb412cffd | 45 | 15.29 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/e935809282b34b4f99ab7d5216a232bc | 4 | 439.19 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/ea5f1373016f4803b5b8b4b4eddb7cc2 | 7 | 273.18 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/eb82e0ca85bf46d4b1252008f59fa119 | 16 | 10.03 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/f085df1065dc407380bcf0d3526773e6 | 11 | 327.50 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/f11dc1de89c947e4a8e300045290ee53 | 24 | 10.80 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/f184e2222e5d4da8b52598df1239842a | 8 | 1002.02 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/f1c66adfa4ec4a7289f4d8150f442111 | 25 | 9.56 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/f2042a8d814c403a8a1df03670f8a6e5 | 7 | 272.73 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/f20b629b7d90414e83f2f07cf0476027 | 10 | 211.30 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/f272c40148724e989f898d9f0cc3084d | 11 | 295.18 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/f43d0e6103204c479a42df2f61fd0357 | 16 | 3.80 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/f4a5d3e420c84e36b3b073fc5a87ebc7 | 11 | 292.53 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/f50ecca499374be98050d1415addeead | 13 | 1.32 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/f5d06643c0d642139b1db7125f9f8df4 | 3 | 408.96 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/f69f761df28b4b9a86534352c9543b8e | 5 | 1.02 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/f7faf450e01d4831841e6ca9439c9ac7 | 45 | 15.37 MiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/fa3105cf12f8491daff6a195089eae02 | 7 | 263.90 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/faf41e523e584550a5d81a4901768668 | 5 | 767.54 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/fb68a67497c3462ea0bc8747145cee70 | 11 | 282.91 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/fbc53c8fc62043dd84c2ccaee87d9d54 | 11 | 335.98 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/fc119097d57548a784ba14c6b40422e5 | 5 | 657.00 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/fc2c63e1a70f44d8ad6f9915eebe0e7e | 7 | 276.19 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-checks/fc5036d8e79a404e9bb58049293753a6 | 3 | 38.70 KiB | D/C/E；執行進度／測試產出／轉換素材與快取，不提交state |
| state/server-v31 | 4 | 1.09 MiB | D（未開內容）；受保護存檔；只統計數量與大小，未開檔、未複製 |

### 要我決定

| 路徑／集合 | 檔案數 | 大小 | 類別與理由 |
| --- | ---: | ---: | --- |
| config/dungeons/[直屬檔案] | 3 | 30.68 KiB | A/B 混合候選；現行可能讀取，但未唯一定位可再生或手寫來源 |
| config/project.json | 1 | 317.00 B | A/B 混合候選；現行可能讀取，但未唯一定位可再生或手寫來源 |
| config/towns/[直屬檔案] | 3 | 7.78 KiB | A/B 混合候選；現行可能讀取，但未唯一定位可再生或手寫來源 |
| data/jobs/[直屬檔案] | 20 | 3.74 MiB | OPEN(A/B/E)；現行可能讀取，但未唯一定位可再生或手寫來源 |
| data/jobs/reference | 28 | 3.39 MiB | B/E；現行可能讀取，但未唯一定位可再生或手寫來源 |
| data/original-client/[直屬檔案] | 11 | 1.76 MiB | OPEN(A/B/E)；現行可能讀取，但未唯一定位可再生或手寫來源 |
| data/original-client/catalogue | 1 | 11.98 KiB | B；文字命中：windows-user-path |
| data/original-client/corrections | 1 | 1.30 KiB | OPEN(A/B/E)；現行可能讀取，但未唯一定位可再生或手寫來源 |
| data/original-client/items | 8 | 14.79 MiB | B；現行可能讀取，但未唯一定位可再生或手寫來源 |
| data/original-client/mounts | 1 | 767.11 KiB | OPEN(A/B/E)；現行可能讀取，但未唯一定位可再生或手寫來源 |
| data/original-client/opening | 1 | 8.21 KiB | OPEN(A/B/E)；現行可能讀取，但未唯一定位可再生或手寫來源 |
| data/story/cutscenes | 2269 | 70.22 MiB | B；文字命中：credential-field |
| data/story/scenes | 103 | 76.85 MiB | B；單檔超過50 MB（十進位）；預設仍留本機；文字命中：ipv4-shape |
| state/AssetBridge.dll.pre-emptysampler | 1 | 102.50 KiB | OPEN(A/B/E)；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/asset-audit/[直屬檔案] | 3 | 1.13 GiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；單檔超過50 MB（十進位）；預設仍留本機 |
| state/assets.sqlite | 1 | 807.86 MiB | OPEN(A/B/E)；單檔超過50 MB（十進位）；預設仍留本機 |
| state/assets.sqlite-shm | 1 | 32.00 KiB | OPEN(A/B/E)；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/assets.sqlite-wal | 1 | 0.00 B | OPEN(A/B/E)；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/cache/03 | 2 | 22.05 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/04 | 2 | 55.13 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/05 | 2 | 22.02 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/07 | 2 | 11.37 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/0b | 2 | 70.12 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/0c | 2 | 6.05 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/14 | 2 | 260.50 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/19 | 2 | 807.00 B | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/1b | 2 | 20.61 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/1e | 4 | 42.31 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/1f | 2 | 22.05 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/29 | 4 | 17.39 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/2e | 4 | 52.28 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/30 | 2 | 22.02 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/32 | 2 | 22.05 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/34 | 2 | 71.56 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/3c | 2 | 6.02 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/3e | 2 | 2.02 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/42 | 2 | 1.57 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/46 | 2 | 171.37 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/47 | 2 | 24.95 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/4e | 2 | 1.02 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/51 | 2 | 47.79 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/54 | 2 | 28.50 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/5a | 2 | 22.74 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/60 | 2 | 1.58 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/62 | 2 | 39.07 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/63 | 2 | 33.66 MiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/69 | 2 | 22.05 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/6f | 2 | 2.02 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/70 | 4 | 110.40 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/72 | 2 | 1.21 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/73 | 4 | 71.52 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/79 | 2 | 22.05 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/7a | 2 | 6.02 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/7c | 2 | 22.05 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/7e | 2 | 36.10 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/80 | 2 | 1.88 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/82 | 2 | 6.02 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/87 | 2 | 43.36 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/88 | 2 | 1.99 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/8d | 2 | 1.88 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/8f | 2 | 6.02 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/91 | 2 | 11.39 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/97 | 2 | 5.30 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/9f | 2 | 22.05 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/a0 | 4 | 26.89 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/a1 | 2 | 1.41 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/a3 | 2 | 55.23 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/a5 | 2 | 43.39 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/a6 | 2 | 33.23 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/a7 | 2 | 13.42 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/a8 | 2 | 3.08 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/a9 | 2 | 33.88 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/aa | 2 | 22.05 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/ac | 2 | 35.09 MiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/ad | 4 | 358.41 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/b3 | 2 | 2.66 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/b7 | 2 | 1.94 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/bb | 2 | 31.83 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/bd | 4 | 71.79 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/be | 2 | 22.05 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/c1 | 2 | 6.05 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/c4 | 2 | 6.02 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/c7 | 2 | 22.05 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/c8 | 2 | 22.07 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/c9 | 2 | 1.18 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/d8 | 2 | 6.02 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/d9 | 2 | 22.05 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/da | 2 | 22.04 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/de | 2 | 1.86 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/e2 | 2 | 17.32 MiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/e7 | 2 | 11.37 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/e9 | 2 | 22.05 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/eb | 4 | 43.08 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/ed | 2 | 11.37 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/f1 | 4 | 22.78 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/f2 | 2 | 33.41 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/f5 | 2 | 22.02 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/f6 | 2 | 22.05 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/cache/f9 | 2 | 1.37 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/client-audio.json | 1 | 20.00 B | OPEN(A/B/E)；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/client-session.json | 1 | 76.00 B | OPEN(A/B/E)；文字命中：credential-field |
| state/conversion-cache/audio | 322 | 375.35 MiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/conversion-cache/audio-alex01 | 2 | 1.38 MiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/conversion-cache/bg-test | 8 | 3.19 MiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/conversion-cache/c0101 | 310 | 82.05 MiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/conversion-cache/copperbell | 2401 | 1.81 GiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/conversion-cache/creation | 6096 | 5.50 GiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape；文字命中：windows-user-path |
| state/conversion-cache/enemies | 2141 | 238.64 MiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape；文字命中：windows-user-path |
| state/conversion-cache/field-hunts | 4 | 319.80 MiB | B/C/E；單檔超過50 MB（十進位）；預設仍留本機；文字命中：windows-user-path |
| state/conversion-cache/field-sources | 12 | 999.04 KiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/conversion-cache/job-trials | 4457 | 14.59 GiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/conversion-cache/m0001 | 10 | 1.54 MiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/conversion-cache/mounts | 1147 | 198.25 MiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/conversion-cache/quest-gear | 1841 | 525.73 MiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/conversion-cache/runlogs | 230 | 4.04 MiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/conversion-cache/sastasha | 6446 | 5.37 GiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/conversion-cache/shared | 143788 | 18.18 GiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；單檔超過50 MB（十進位）；預設仍留本機 |
| state/conversion-cache/story | 235 | 170.69 MiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/conversion-cache/story-battles | 6408 | 14.32 GiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；單檔超過50 MB（十進位）；預設仍留本機；文字命中：windows-user-path |
| state/conversion-cache/territories | 11 | 800.10 MiB | B/C/E；單檔超過50 MB（十進位）；預設仍留本機 |
| state/conversion-cache/territory-monsters | 11792 | 3.64 GiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape；文字命中：windows-user-path |
| state/conversion-cache/totorak | 1103 | 878.65 MiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/conversion-cache/totorak-gimmicks | 29 | 3.75 MiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/conversion-cache/town-npcs | 20956 | 13.50 GiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/conversion-cache/towns | 47 | 83.53 MiB | B/C/E；單檔超過50 MB（十進位）；預設仍留本機；文字命中：ipv4-shape；文字命中：windows-user-path |
| state/conversion-cache/ui | 360 | 10.61 MiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/conversion-cache/vfx | 5795 | 764.93 MiB | B/C/E；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/encounter-ai-pack/[直屬檔案] | 2 | 45.16 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/encounter-ai-pack/ffxiv_encounter_ai_pack | 98 | 450.70 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；單檔超過50 MB（十進位）；預設仍留本機 |
| state/intermission-final/server | 2 | 2.07 KiB | D/C/E；文字命中：ipv4-shape |
| state/job-quest-check/engine-profile | 6 | 545.00 B | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/job-quest-check/server | 11 | 773.00 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/local-runtime/[直屬檔案] | 1 | 86.72 KiB | D/C/E；文字命中：ipv4-shape |
| state/local-runtime/server | 2 | 2.07 KiB | D/C/E；文字命中：ipv4-shape |
| state/reference-pack/[直屬檔案] | 2 | 75.93 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/reference-pack/ffxiv_codex_reference | 207 | 627.43 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；單檔超過50 MB（十進位）；預設仍留本機 |
| state/server-checks/2cf3ced3ce6b49ea84d8990172524914 | 1 | 4.34 KiB | D/C/E；文字命中：windows-user-path |
| state/server-checks/2d343a99b5d54eba93e388f3234f5243 | 1 | 6.97 KiB | D/C/E；文字命中：windows-user-path |
| state/server-checks/4a604e5e29d0465bb84df94e87cb0a9c | 1 | 7.07 KiB | D/C/E；文字命中：windows-user-path |
| state/server-checks/4f11034f06e541829aff70c2249a434d | 1 | 5.83 KiB | D/C/E；文字命中：windows-user-path |
| state/server-checks/53e51a5a538b416591327c63334c4abd | 1 | 6.05 KiB | D/C/E；文字命中：windows-user-path |
| state/server-checks/701fe7fa34e44b28911fdb85a816091f | 1 | 5.53 KiB | D/C/E；文字命中：windows-user-path |
| state/server-checks/707c0967be8f4ce3bc98e57c5c323230 | 1 | 5.98 KiB | D/C/E；文字命中：windows-user-path |
| state/server-checks/8c611c0ac68f4d6f8e97cc85612fe345 | 1 | 8.36 KiB | D/C/E；文字命中：windows-user-path |
| state/server-checks/966b6fa34b4c43f091f04b96b78cc9d8 | 1 | 2.21 KiB | D/C/E；文字命中：windows-user-path |
| state/server-checks/a2bef619412541bbbadf8459dc8ac5ee | 1 | 4.09 KiB | D/C/E；文字命中：windows-user-path |
| state/server-checks/f5d06643c0d642139b1db7125f9f8df4 | 1 | 8.36 KiB | D/C/E；文字命中：windows-user-path |
| state/side-bridge-build/Resources | 18 | 5.19 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/side-bridge-build/[直屬檔案] | 46 | 19.53 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/side-bridge-build/de | 1 | 15.00 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/side-bridge-build/fr | 1 | 15.00 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/side-bridge-build/ja | 1 | 16.00 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/side-bridge-build/ko | 1 | 15.00 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/side-bridge-build/runtimes | 20 | 40.18 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/side-bridge-build/zh-Hans | 1 | 15.00 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/side-bridge-build/zh-Hant | 1 | 15.00 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/technical-review/[直屬檔案] | 2 | 71.60 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/.dotnet | 42 | 40.46 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/[直屬檔案] | 334 | 68.85 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape,windows-user-path；文字命中：windows-user-path |
| state/test-work/actions-probe | 96 | 2.92 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/aetherial-authority | 16 | 1.13 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/aetherial-step-mb3ksvbo | 1 | 934.00 B | C/E 或 OPEN；文字命中：windows-user-path |
| state/test-work/appearance-options-server | 11 | 831.91 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/appearance-peer-server | 11 | 843.25 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/arc-job-quests | 7 | 280.29 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/arc-runs | 7 | 312.25 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/arc-server | 11 | 828.50 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/astral-finisher | 109 | 3.91 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape；文字命中：windows-user-path |
| state/test-work/bank-probe | 6 | 1.05 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/bard-job-checks | 8 | 462.90 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/bard-server | 11 | 895.07 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/bard-song | 23 | 1.72 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/bard35-job-checks | 8 | 464.16 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/bard35-server | 11 | 900.72 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/bard35-server-checks | 5 | 242.93 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/bind-hud-authority | 15 | 2.46 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/blm-heart-check | 11 | 775.51 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/build-preview | 20 | 1.31 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/city-gate-authority | 11 | 783.18 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/class-playback-user | 7 | 925.23 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/test-work/companion-roles-field | 11 | 867.87 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/companion-roles-human-names | 11 | 871.55 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/companion-roles-names | 11 | 870.31 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/controls-authority | 11 | 781.34 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/creation-audio-bridge | 12 | 1.55 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/creation-races-server | 11 | 841.62 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/creation-server | 11 | 826.45 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/dotnet-cli | 9 | 2.00 B | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/draft-reroll-server | 11 | 861.79 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/draft-thunder-server | 11 | 861.79 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/duty-audio-authority | 11 | 800.27 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/duty-banner | 57 | 21.84 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/test-work/duty-banner-image | 2 | 3.64 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/enemy-name-tool | 25 | 3.46 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/enmity-authority | 11 | 790.74 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/field-contact-server | 11 | 781.34 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/field-links-server | 11 | 794.26 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/flight-server | 11 | 814.42 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/gate-godot-home | 22 | 13.58 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/godot-integration | 5 | 22.87 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/gungnir-server | 11 | 800.27 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/horde-authority | 11 | 774.23 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/hotbar-mp | 23 | 1.61 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/job-icon-variants | 9 | 66.24 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/test-work/jump-server | 11 | 821.17 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/map-audio-bridge | 24 | 2.44 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/mobile-auto | 13 | 3.32 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/mount-call-release | 11 | 851.71 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/native-quest-names | 3 | 2.37 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/native-resolver-server | 11 | 900.72 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/npc-cmp-check | 1 | 174.38 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/npc-p2 | 24 | 864.87 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/test-work/overpower-checks | 11 | 830.46 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/overpower-runs | 8 | 480.54 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/overpower-server | 11 | 866.08 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/packed-fields | 19 | 8.01 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/paean-checks | 11 | 879.42 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/paean-server | 11 | 900.12 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/party-mechanics-build | 11 | 934.62 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/party-regression-server | 11 | 870.31 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/polyglot-layers | 11 | 23.19 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/pull-final-server | 11 | 871.55 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/quarry-comparison-inputs | 3 | 2.99 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/quarry-pull | 15 | 934.14 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/quest-66622-sources | 4 | 206.75 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-0 | 9 | 4.35 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-1 | 9 | 4.35 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-10 | 9 | 4.35 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-11 | 7 | 2.67 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-12 | 9 | 4.35 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-13 | 7 | 2.67 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-14 | 9 | 4.35 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-15 | 7 | 2.67 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-16 | 9 | 4.35 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-17 | 7 | 2.67 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-18 | 9 | 4.35 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-19 | 7 | 2.67 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-2 | 9 | 4.35 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-20 | 9 | 4.35 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-21 | 7 | 2.67 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-22 | 7 | 2.67 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-23 | 7 | 2.67 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-24 | 9 | 4.35 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-25 | 7 | 2.67 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-26 | 7 | 2.67 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-27 | 7 | 2.67 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-28 | 9 | 4.35 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-29 | 7 | 2.67 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-3 | 7 | 2.67 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-30 | 7 | 2.67 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-31 | 7 | 2.67 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-4 | 9 | 4.35 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-5 | 7 | 2.67 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-6 | 9 | 4.35 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-7 | 7 | 2.67 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-8 | 9 | 4.35 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/race-gpu-9 | 7 | 2.67 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/role-catalog | 2 | 2.55 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/sastasha-angles | 34 | 15.63 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/seated-jump-authority | 11 | 823.46 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/settlement-server | 11 | 825.85 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/solo-heal-build | 11 | 772.97 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/spell-chain-a9rcrw1g | 6 | 157.39 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：credential-field,ipv4-shape；文字命中：ipv4-shape |
| state/test-work/spell-chain-b4xvdf_b | 6 | 166.77 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：credential-field,ipv4-shape；文字命中：ipv4-shape |
| state/test-work/spell-chain-e0m_l2iy | 6 | 156.27 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：credential-field,ipv4-shape；文字命中：ipv4-shape |
| state/test-work/spell-chain-ndrttwoz | 6 | 158.19 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：credential-field,ipv4-shape；文字命中：ipv4-shape |
| state/test-work/spell-chain-z_q_67_a | 6 | 157.08 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：credential-field,ipv4-shape；文字命中：ipv4-shape |
| state/test-work/story-client-authority | 11 | 676.39 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/story-client-saves | 4 | 582.40 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/story-material-bridge | 90 | 64.29 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/story-schemas | 33 | 1.71 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/tank-pull-field | 11 | 866.66 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/target-authority | 11 | 783.18 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/target-line-sources | 31 | 29.82 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：windows-user-path |
| state/test-work/target-live | 11 | 783.18 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/thunder-hud-user | 16 | 8.02 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/thunder-rotation-server | 11 | 846.27 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/totorak-pod-authority | 11 | 825.85 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/totorak-pod-server | 11 | 825.85 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/town-3b914e3eeb304d6e963105cd40e30269 | 4 | 19.64 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/town-84adb098663e44d38029f790bc5b4cf4 | 4 | 19.65 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/town-851b91fd6bd34c8ead82400836805911 | 3 | 4.03 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/town-daylight | 16 | 5.58 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/verified-blm-catalog | 2 | 2.55 MiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state |
| state/test-work/weapon-career-check | 8 | 444.16 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/weapon-career-check-2 | 8 | 444.17 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/weapon-host | 11 | 846.27 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |
| state/test-work/weapon-run-regression | 8 | 474.48 KiB | C/E 或 OPEN；state來源工具未唯一定位；預設留本機，本patch不提議放行state；文字命中：ipv4-shape |

## 大小、內容種類與來源

| 根目錄 | 檔案數 | 邏輯大小 |
| --- | ---: | ---: |
| config | 24 | 1.62 MiB（1695460 B） |
| data | 17512 | 1.06 GiB（1133898758 B） |
| state | 391848 | 144.75 GiB（155429369807 B） |

第一、第二層目錄的數量／大小／副檔名／最大10檔／日期範圍見sizes.md（metadata.json可機器核對）。父子目錄不可相加。分類逐目錄見classification.md、classification.json；來源位置及Git追蹤情況見producer-registry.json。工具家族只涵蓋已知部分，不能視為逐檔來源證明；來源未明者需擁有者決定。
C類不能只憑名字判定：conversion-cache含現行碰撞與markers，並非刪掉即在啟動時完整重建。A/B混合設定與kit可能保留人工規則，不能當純匯出物。
所有重新產生時間均OPEN：本輪未生成或計時，亦無可信逐項耗時；不從檔案mtime猜作者或工時。部分工具不在Git或依賴額外schema／轉換工具／素材包，因此只上傳JSON仍不等於重建管線完整。

## 敏感種類與大型／非文字資料

完整掃描的文字檔 170684 個；讀取 8.07 GiB。保護目錄內容讀取0；超過50MiB文字不讀，列為需決定；未知副檔名沒有宣稱乾淨。

| 命中種類 | 檔案數 |
| --- | ---: |
| private-key | 0 |
| service-token-shape | 0 |
| jwt-shape | 0 |
| session-field | 0 |
| account-field | 0 |
| email-shape | 0 |
| sensitive-filename | 0 |
| credential-field | 2275 |
| ipv4-shape | 270 |
| windows-user-path | 356 |

含Windows使用者路徑的檔案數：356；只報檔名，不寫出實際使用者名稱。
單檔超過50 MB（十進位）：27；其中超過100 MB：9。large-files.json列逐檔名稱與大小。
非文字／未知副檔名 238682 檔：分類統計見nontext-summary.json，完整檔名種類清單nontext.json保留本機（不含檔案內容）。已知二進位依副檔名判斷，未逐檔開啟驗格式；解碼失敗另列，不能都當已確認二進位。
讀取失敗 0；略過的大文字 10；掃描前大小／mtime變動 0。任何未覆蓋範圍均不能宣稱無機密。
命中只代表形狀／欄位，遊戲資料中的account、IP、session可能是模擬或回送位址；沒有把疑似命中說成真實帳號，也沒有將未命中說成已證明無機密。此輪IP模式主要涵蓋IPv4；IPv6、非標準欄位名、非UTF編碼、二進位及編碼後的憑證不屬完整安全稽核。

### 第一次排除的商城測試

work/original-client-run/test_store_host.py:126、test_store_overlay.py:110的權杖是固定本機測試字串（測試替身），不是由外部帳號取得的憑證。store_web.py:77另以secrets.token_urlsafe產生本機工作階段存取權杖，:79將工作階段資訊寫本機；這類執行資料應留在本機。只記種類，不貼字串。來源呼叫名稱與行號見store-call-kinds.json。原兩支測試仍維持排除，本輪不改它們。

## 執行時必要路徑

指定33項路徑的存在／檔數／大小及額外來源常數見runtime-paths.json；唯一缺少的指定項為data/tests/zone。這是唯讀觀察，未建立缺項。
主線入口的config/dungeons、job-trials、story、travel，及state/conversion-cache/field-hunts的讀取證據在src/Reimagined.OriginalFront/Program.cs:114–119。Territories.cs:116、174另依賴territories與towns快取。因此「儲存庫加本機遊戲即可完整啟動」目前未證明；不能把state必要快取誤當私人成果一起提交。

## 測試可攜性

逐一列出35支Python測試與13個.NET檢查／JobSim專案（實際數量以test-dependencies.json為準）的直接與間接路徑候選，見tests.md。import／ProjectReference、行號保留JSON；動態路徑、條件式寫入及work歷史fixture仍OPEN。
上傳資料是測試的部分前提，不是保證通過；Quests的work歷史fixture、Runs真實存檔複製、Server碰撞資料／state輸出仍須隔離。沒有遊戲的環境可跑哪些套件需另做驗證，本輪未跑測試或啟動服務。

## 修補檔與提交界線

gitignore.patch只提出精確檔案白名單，不放行整個state，也不放行疑似命中／大檔／來源未明集合。父目錄僅允許Git遍歷，隨即重新忽略全部，再逐檔放行。舊二進位／憑證排除繼續保留。
本輪只提交本任務的work/codex資料與REPORT更新；manifest.local.json、nontext.json等大量本機中繼明細不提交。原data/config/state及.gitignore均未修改或暫存。
下一步需你審閱三份清單、確認白名單及需決定集合；收到明確同意後才由後續任務套用patch與提交指定資料夾。此次完成後停止。
