# 漆黑副本支援隊伍

既有 11 場 DawnContent 清單有場次對應。補充層交叉核對 CFC 與 ContentMemberType 的人數、等級與職能槽，並用 DawnContent 的同場欄位對 ENpcResident 可辨識 NPC 名字。這些欄位的成員語意屬推定；解鎖與個別 NPC 允許職能由權威宿主確認。水灘村原生人數 4，需要 1 坦、1 補、2 輸出，候選含水晶公、阿爾菲諾、阿莉塞與萊楠。測試的選定職能只展示判定路徑，仍需實機核對各 NPC 的可用職能。

11 場都完成組隊、重複人選、錯誤職能、跨區與鎖定反例。測試不啟動 AI。從根目錄執行 py -3 -B -X utf8 work/codex/sb-base/system-round2/verify.py shb --base 最新主線，重建預設關閉的 system.patch；結果見 verified.json。
