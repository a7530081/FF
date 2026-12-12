# 必要副本的身分、時限與 Gil 欄位

**95 場必要副本／討伐戰都能對回本機原生資料。** 新生 23 場；蒼天、紅蓮、漆黑、曉月、黃金各 14、13、15、18、14 場。跨版本有重複引用，合併後為 95 個不同的 CFC。逐場用原生 ContentFinderCondition 的區域、連結類型與內容編號定位 InstanceContent，再用後者的 ContentFinderCondition 反查。R10 的 contentfindercondition_tc.jsonl.gz 和 instancecontent.jsonl.gz 按原始欄位逐格比對，13 欄（9＋4）完全一致。verified.json 同時記錄每筆的檔案行號與 EXD 列位移。

| CFC | 台服名稱 | 來源區域以外的副本區域／實例內容 | 時限（分） | InstanceClearGil | NewPlayerBonusGil | R10 路線步數／實機通關數 |
|---:|---|---|---:|---:|---:|---|
| 4 | 天然要害沙斯塔夏溶洞 | 1036／4 | 90 | 400 | 2500 | 39／0 |
| 16 | 最終決戰天幕魔導城 | 1044／86 | 120 | 3000 | 0 | 58／0 |
| 58 | 迦樓羅討伐戰 | 1047／20003 | 60 | 0 | 2700 | 1／0 |
| 61 | 真 迦樓羅殲滅戰 | 294／20006 | 60 | 0 | 0 | 無條目 |
| 830 | 究極武器破壞作戰 | 1048／20082 | 60 | 3000 | 0 | 3／0 |

95 場共有 60 場的通關 Gil 欄大於零、43 場的新玩家獎勵 Gil 欄大於零，兩欄分別保留。時限為 60、90 或 120 分。預設關閉的 duty_terms 只提供對應到這組身分的三個原生數值。實際起算時間、新玩家資格、解除限制與重複通關是否改變給獎，仍需宿主取得實機證據。提案沒有錢包操作。

R10 的 modules/duties/data/arr_route_scope.json 與 required_cfc_evidence.jsonl.gz 只涵蓋這批中的 13 場，13 場的 live_clears 均為零；其餘 82 場在該清單沒有驗收列。58、61、830 的首次出生點仍待同場記錄，例如比對 58 和 61 的共用版面時需記錄作用中的實例。[首次進場的三個實機觀察](../../../arr-base/round2-duties/entrance-audit/README.md)

重跑 `py -3 -B -X utf8 work/codex/expansion-handoff/r10-roundcheck/duty-terms/verify.py`。驗證器唯讀比較兩份原生表與 R10，在獨立暫存副本套用 terms.patch，驗證 95 組正確身分、665 組停用或錯誤型別／身分輸入。
