# 蒼天修補套用順序

在獨立索引 c99a7d945a 已整鏈套過 27 層。全部為提案，正式任務清單與副本索引均未變動。單層基準與正反例見各列驗證紀錄。依表在獨立副本使用 git apply --check、git apply；完整重驗可執行 handoff.py <基準提交>。

|順序|修補|原驗證基準與紀錄|
|---:|---|---|
|1|[01-definitions.patch](01-definitions/01-definitions.patch)|[3bdec9bf47](01-definitions/verification.json)|
|2|[02-post-definitions.patch](02-post-definitions/02-post-definitions.patch)|[f68d433f23](02-post-definitions/verification.json)|
|3|[01-scene-order.patch](03-abilities/01-scene-order.patch)|[dced077889](03-abilities/verification.json)|
|4|[02-eobj.patch](03-abilities/02-eobj.patch)|[dced077889](03-abilities/verification.json)|
|5|[03-event-enemy.patch](03-abilities/03-event-enemy.patch)|[dced077889](03-abilities/verification.json)|
|6|[04-quest-battle.patch](03-abilities/04-quest-battle.patch)|[dced077889](03-abilities/verification.json)|
|7|[05-instance-duty.patch](03-abilities/05-instance-duty.patch)|[dced077889](03-abilities/verification.json)|
|8|[06-data.patch](03-abilities/06-data.patch)|[dced077889](03-abilities/verification.json)|
|9|[07-kill-binding.patch](03-abilities/07-kill-binding.patch)|[dced077889](03-abilities/verification.json)|
|10|[08-kill-k2.patch](03-abilities/08-kill-k2.patch)|[dced077889](03-abilities/verification.json)|
|11|[09-emote.patch](03-abilities/09-emote.patch)|[dced077889](03-abilities/verification.json)|
|12|[10-event-npc.patch](03-abilities/10-event-npc.patch)|[dced077889](03-abilities/verification.json)|
|13|[cfc-86.patch](03-duty-results/cfc-86.patch)|[dced077889](03-duty-results/verified.json)|
|14|[cfc-37.patch](03-duty-results/cfc-37.patch)|[dced077889](03-duty-results/verified.json)|
|15|[cfc-39.patch](03-duty-results/cfc-39.patch)|[dced077889](03-duty-results/verified.json)|
|16|[cfc-34.patch](03-duty-results/cfc-34.patch)|[dced077889](03-duty-results/verified.json)|
|17|[cfc-88.patch](03-duty-results/cfc-88.patch)|[dced077889](03-duty-results/verified.json)|
|18|[cfc-31.patch](03-duty-results/cfc-31.patch)|[dced077889](03-duty-results/verified.json)|
|19|[cfc-38.patch](03-duty-results/cfc-38.patch)|[dced077889](03-duty-results/verified.json)|
|20|[cfc-90.patch](03-duty-results/cfc-90.patch)|[dced077889](03-duty-results/verified.json)|
|21|[cfc-141.patch](03-duty-results/cfc-141.patch)|[dced077889](03-duty-results/verified.json)|
|22|[cfc-171.patch](03-duty-results/cfc-171.patch)|[dced077889](03-duty-results/verified.json)|
|23|[cfc-169.patch](03-duty-results/cfc-169.patch)|[dced077889](03-duty-results/verified.json)|
|24|[cfc-182.patch](03-duty-results/cfc-182.patch)|[dced077889](03-duty-results/verified.json)|
|25|[cfc-60.patch](03-duty-results/cfc-60.patch)|[dced077889](03-duty-results/verified.json)|
|26|[cfc-219.patch](03-duty-results/cfc-219.patch)|[dced077889](03-duty-results/verified.json)|
|27|[jobs-flight.patch](05-jobs-systems/jobs-flight.patch)|[6309eb32d9](05-jobs-systems/verified.json)|
