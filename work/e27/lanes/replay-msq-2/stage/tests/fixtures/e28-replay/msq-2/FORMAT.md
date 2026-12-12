# e28-replay-quest/1: per-quest replay fixture (data only)

One JSON file per quest (`<questId>.json`) plus `index.json`. Lane replay-msq-2 covers the middle third of the 2.0 main story:
quests with `patch == "2.0"` in `data/original-client/catalogue/msq.json` order, first third = n//3, middle = the next (n-n//3)//2 (orders 73-145, 73 quests).
No `tool-walker` lane folder existed when this was written, so the format follows what `replay-real-host` consumes (quest ids, NPC ids, scene numbers, seq values as in its `live_replay_data.py` payloads) and is documented here; a walker should read only the keys below.
Nothing here was played unless `liveEvidence` says so.

Top level: `questId, name, level, order, patch` (names verbatim from the TC sheet via the definition), `definitionSource` (definitions-e25d.json or `overlay:<dir>/<id>.json`), `playableListed`, `prerequisites{previous[],join,categoryName,startClassJobId,level}`,
`issuer`, `receiver` (`npcId,name,territoryId,position,placement`), `steps[]`, `path[]`, `rewards`, `questBattles[]`, `duties[]`, `capabilities[]`, `gates[]`/`open[]` (what the data cannot settle), optional `liveEvidence`, `overlayEvidence`.

`steps[]`: `seq` (0 = accept, 255 = report; quest sequence value), `type` (definition step type), `journalText`, `todos[{index,text,qty}]`, `actions[]`, `seqAfter` (quest seq after the step completes; null after 255 = quest complete), `dutyClearCfcId`.

`actions[]` (`n` = index in the step): `op` is one of
- `talk-issuer`: accept; `npcId`, `scenes` (offer, then accepted).
- `talk`: `npcId`; `scenes` = scene numbers of the quest script played, `repeatHeadScenes` = later scene numbers of the same actor.
- `handover`: talk that hands over `items[{eventItemId,name,define}]` (NpcTrade).
- `interact-eobj`: `eobjId` (+ `placement` when the Level row is known).
- `emote`: `emoteId`, `target{npcId|eobjId,name,...}`.
- `kill`: `bnpcNameId`, `name` (BNpcName verbatim), `bnpcBaseId`, `nameEvidence`, `listedCount`, `todoQty`, `eventEnemyPlacement`.
- `quest-battle`: `questBattleId`. `duty`: `cfcId,name,territoryId`. `enter-area`: `territoryId,position,radius`. `enter-territory`: `territoryId`. `range-listener`: special listener actor 5010000/5020000 (no visible NPC). `use-action`.
- Every action has `completesStep` (the definition's flag) and, for scene-bearing ops, `sceneBinding` (definition confidence) and `sceneLabel`: `MEASURED-script` only when the scene was found by script structure (`structure`), otherwise `INFERRED` (order-exact, order-dp, join, speaker-pair, e27-inferred). Kill, emote, duty, enter-* and quest-battle ops carry `label` when the pairing is inferred.

`path[]`: the conservative walk, `{seq,n,op}` references into `steps`: every completing action plus every kill/emote/enter-area/enter-territory/quest-battle/duty action; ambient talks are left out. A step with several completing actions is walked all-of (its ToDo list names each target).
A walker asserts, after each step's path actions: the quest sequence equals `seqAfter` (null = quest completed, reward `rewards`).
