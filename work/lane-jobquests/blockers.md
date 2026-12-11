# lane-jobquests blockers (generated; ranked mechanically)

Server capabilities the quests need that the server lacks today. Status of each capability comes from docs/original-client-play.md E13/E15/E16 and work/original-client-run/event_flow.py (read only): `live` = measured once (65881), `code` = exists behind a switch, never run live, `partial`, `missing`, `computed` = data fact (territory/spawn/binding).

| rank | capability | status | quests needing | quests blocked by it | sole blocker (quests unblocked if only this is fixed) | note |
|---|---|---|---|---|---|---|
| 1 | kill-no-bnpcname | computed | 85 | 85 | 10 | kill target is a BNpcBase / layout Level row (listener ConditionType 3) with no BNpcName binding in the sheets (TC name unknown) |
| 2 | guild-join | missing | 12 | 12 | 8 | no class-unlock logic: guild-join dialogue quests only typed (steps[0] guild-join-dialogue), server has no ClassJob unlock/ class-change |
| 3 | grant-action | missing | 63 | 63 | 2 | quest-gated actions: client refuses until the quest-completed flag is set client-side; the packet that sets it is UNKNOWN (progression clientGates, play.md E5 gap 8) |
| 4 | area-trigger | missing | 30 | 30 | 1 | enter-area / wait-at-location 'range' start has no route (event_flow ~945) |
| 5 | job-unlock | missing | 22 | 22 | 1 | no job change: soul crystal equip -> ClassJob switch packets UNMEASURED (progression jobStone.switchPackets), server never grants a job from a quest |
| 6 | scene-map-unconfirmed | computed | 125 | 125 | 0 | scene dispatch only order-dp / unmapped (lane-scenes), never counted as playable |
| 7 | quest-battle | partial | 67 | 67 | 0 | QuestBattleRun / enter-quest-battle ops exist (lane-scenes); prompt not routed through SceneRun (E16); quest-battle files for 103 battles; never live |
| 8 | kill-no-counter | computed | 66 | 66 | 0 | kill target has no Lua counter variable (todoIndex 255 / no UI8 nibble): kill credit cannot be counted |
| 9 | eobj-interact | partial | 65 | 65 | 0 | EObj spawn exists (spawn_batch include_eobjs); no interaction route for quest EObj (event_flow comment line ~945: other client-initiated starts have no route) |
| 10 | kill-qty-missing | computed | 64 | 64 | 0 | kill target has ToDoQty 0/null and no Lua counter max: required count unknown |
| 11 | territory-not-served | computed | 26 | 26 | 0 | territory has no data/original-client/npcs/<id>.json |
| 12 | instance-entry | partial | 14 | 14 | 0 | DutyHost (OF_DUTY=1) serves CFC 4 only; in-duty director/boss/door packets unknown (E16 task 6) |
| 13 | npc-not-placed | computed | 12 | 12 | 0 | ENpcBase not in the served npc placement files |
| 14 | emote | missing | 2 | 2 | 0 | emote-initiated EventStart has no route (event_flow ~945) |
| 15 | use-action | missing | 2 | 2 | 0 | use-action-at-location: no hook |
| 16 | kill-unspawned | computed | 1 | 1 | 0 | BNpcName has no spawn group in data/original-client/spawns |

Needed but not counted as blocking (exist as code, never run live): cutscene 30 (code), hand-over 46 (code), kill-credit 110 (code), scene-zone-move 62 (code).

Quests with an empty blocker set: 18 (65988 戰場上的謀略, 65989 戰場上的謀略, 65990 魔導書與魔紋, 65667 百步穿楊的弓術士, 65669 融入自然的幻術士, 65789 最強劍術士之路, 65821 最強劍術士之路, 65822 持劍在手, 65668 開拓進取的槍術士, 65846 壓制戰場的斧術士, 66068 疾風迅雷的格鬥士, 66069 疾風迅雷的格鬥士, 66089 一擊, 65638 悄然聲息的雙劍士, 65880 瀕臨深淵的咒術士, 65881 瀕臨深淵的咒術士, 65882 釋放破壞的衝動, 67214 塵封的禁書，黑色的秘術).

Blocker-set sizes: 0 blockers: 18 quests, 1 blockers: 22 quests, 2 blockers: 20 quests, 3 blockers: 39 quests, 4 blockers: 49 quests, 5 blockers: 30 quests, 6 blockers: 17 quests, 7 blockers: 3 quests, 8 blockers: 1 quests.

## Per capability: unblocked-by-cumulative order

Greedy order (fix the capability that frees the most additional quests): kill-no-bnpcname (10 quests free after) -> guild-join (18 quests free after) -> grant-action (20 quests free after) -> scene-map-unconfirmed (23 quests free after) -> quest-battle (39 quests free after) -> eobj-interact (57 quests free after) -> area-trigger (77 quests free after) -> job-unlock (90 quests free after) -> kill-no-counter (92 quests free after) -> kill-qty-missing (147 quests free after) -> territory-not-served (152 quests free after) -> instance-entry (164 quests free after) -> npc-not-placed (176 quests free after) -> emote (178 quests free after) -> use-action (180 quests free after) -> kill-unspawned (181 quests free after).

## Not computable from the sheets (still missing)

- Quest-granted action packet: the client-side completed-quest flag that un-gates quest-gated actions is UNKNOWN (progression clientGates); every action reward (63 quests) depends on it.
- Job unlock: soul crystal equip -> ClassJob switch is unmeasured; the 22 job unlock quests (10 ARR + 12 later) all need it, and the server never changes the class on a weapon equip.
- Class unlock: guild-join quests are typed from the script call pattern only (YesNo + IsQuestAcceptQualified); the class unlock and its level-1 start are server logic with no source beyond the quest rows.
- Quest EXP: only ExpFactor is a sheet value; the ParamGrow table lookup was not recovered, so EXP amounts are missing.