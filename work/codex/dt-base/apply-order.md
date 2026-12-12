# 補丁套用順序

整鏈基準 2020f60cc6eab21d52b6d81418ba3bdcc6d5af53，獨立 Git 索引已逐一套用。先套任務定義，再套十項能力、逐場副本、版本系統。所有內容維持提案，原版入口與實機由 Claude Code 處理。

1. [definitions.patch](definitions/definitions.patch)
2. [01-scene-order.patch](abilities/01-scene-order.patch)
3. [02-eobj.patch](abilities/02-eobj.patch)
4. [03-event-enemy.patch](abilities/03-event-enemy.patch)
5. [04-quest-battle.patch](abilities/04-quest-battle.patch)
6. [05-instance-duty.patch](abilities/05-instance-duty.patch)
7. [06-data.patch](abilities/06-data.patch)
8. [07-kill-binding.patch](abilities/07-kill-binding.patch)
9. [08-kill-k2.patch](abilities/08-kill-k2.patch)
10. [09-emote.patch](abilities/09-emote.patch)
11. [10-event-npc.patch](abilities/10-event-npc.patch)
12. [cfc-826.patch](duty-results/cfc-826.patch)
13. [cfc-824.patch](duty-results/cfc-824.patch)
14. [cfc-832.patch](duty-results/cfc-832.patch)
15. [cfc-829.patch](duty-results/cfc-829.patch)
16. [cfc-831.patch](duty-results/cfc-831.patch)
17. [cfc-825.patch](duty-results/cfc-825.patch)
18. [cfc-995.patch](duty-results/cfc-995.patch)
19. [cfc-827.patch](duty-results/cfc-827.patch)
20. [cfc-984.patch](duty-results/cfc-984.patch)
21. [cfc-1008.patch](duty-results/cfc-1008.patch)
22. [cfc-1027.patch](duty-results/cfc-1027.patch)
23. [cfc-1030.patch](duty-results/cfc-1030.patch)
24. [cfc-1028.patch](duty-results/cfc-1028.patch)
25. [cfc-1061.patch](duty-results/cfc-1061.patch)
26. [jobs-systems.patch](jobs-systems/jobs-systems.patch)

正式載入器及 ARR 回歸結果見 definitions/verification.json。能力、版本系統的正反例見各子目錄 verification.json，副本結果見其專項重播記錄。
