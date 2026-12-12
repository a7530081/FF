# 補丁套用順序

整鏈基準 8d85276767251be570c2ca581363aa53d2e5e234，獨立 Git 索引已逐一套用。先套任務定義，再套十項能力、逐場副本、版本系統。所有內容維持提案，原版入口與實機由 Claude Code 處理。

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
12. [cfc-59.patch](duties/cfc-59.patch)
13. [cfc-238.patch](duties/cfc-238.patch)
14. [cfc-239.patch](duties/cfc-239.patch)
15. [cfc-240.patch](duties/cfc-240.patch)
16. [cfc-241.patch](duties/cfc-241.patch)
17. [cfc-242.patch](duties/cfc-242.patch)
18. [cfc-243.patch](duties/cfc-243.patch)
19. [cfc-247.patch](duties/cfc-247.patch)
20. [cfc-263.patch](duties/cfc-263.patch)
21. [cfc-279.patch](duties/cfc-279.patch)
22. [cfc-537.patch](duties/cfc-537.patch)
23. [cfc-585.patch](duties/cfc-585.patch)
24. [cfc-611.patch](duties/cfc-611.patch)
25. [jobs-systems.patch](jobs-systems/jobs-systems.patch)

正式載入器及 ARR 回歸結果見 definitions/verification.json。能力、版本系統的正反例見各子目錄 verification.json，副本結果見其專項重播記錄。
