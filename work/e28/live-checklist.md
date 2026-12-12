# E28 live checklist (what to look at in game; one line per INFERRED behaviour, with the switch that selects the alternative)

Launcher: Play-Trial.cmd (sets the trial defaults). Nothing below has been observed in the client yet.

## quest-var-sync (build-1, spec work/e28/specs/quest-var-sync.md; switch OF_QUEST_VARS=1 in Play-Trial.cmd)

- L1 66207 美味的慰勞品 (OF_QUEST_TRIAL=66207 OF_QUEST_TRADE_MULTI=1): after each guard's hand-over the marker over **that** guard disappears, the others stay. Alternative: `set OF_QUEST_VARS=0` (markers stay, as live3). INFERRED.
- L2 66207: talking again to a guard who already got his 黃昏捲餅 plays one short line (scene 3 / 6 / 9) and ends normally, no window. Alternative: `set OF_QUEST_VARS_RETALK=silent` (ends at once, as live3). INFERRED.
- L3 66003 芳香的陸上勇者 (OF_QUEST_TRIAL=66003 OF_QUEST_EOBJ=1): a collected 潮濕的黑土 stops glowing / no longer reacts to a click, and the journal item count rises 1/2/3. Alternative: `set OF_QUEST_VARS=0`. INFERRED.
- L4 item seeds on a hand-over outside trade-multi (65864 or 66164 at seq 255; 66297 seq 1 = 3): the trade window offers the item with the right count. Alternative: `set OF_QUEST_VARS_SEED=off`. INFERRED.
- L4b 66207 accept: the UpdateQuest after the accept carries UI8CH 3 (bytes `000030000000`); live3 showed all zero. If still zero, compare the QUESTVARS line with the packet log. No switch (logging only).
- L5 69393 (regression watch only): markers stay over the three sylphs until the third dance; after it, check whether 伊達 accepts a Talk. Not switched by this capability.
- L6 the `QUESTVARS slot .. quest .. seq .. vars <12 hex> named {...}` front line for every UpdateQuest matches what the journal shows.
- L7 rule 8, e.g. 66245 另類的招呼 / 66433 四大名門 / 66313 秘密企圖 / 66379: the step needs every NPC, the journal ticks each one, the sequence moves only after the last; a second talk to a done NPC does nothing. Alternative: `set OF_QUEST_VARS_COMPLETE=first` (the first NPC ends the step, the earlier rule). INFERRED.
- L8 66297 外來者的奮鬥 (deliver-item to three NPCs, needs OF_QUEST_ALLOW_HANDOVER=1 = Play-Trial): each of the three takes one hand-over, the step ends after the third. Alternative: `set OF_QUEST_VARS_COMPLETE=first`. INFERRED.
- L9 66284 橋上的證言 (new, needs 66283 done; test: `questgrant 66283`): offered by 希希巴魯 only with OF_QUEST_VARS=1; each merchant plays his own lines (scenes 2 / 4 / 6), a second talk plays 3 / 5 / 7, the ToDo shows 0/3 -> 3/3, the report is scene 8. Alternative: `set OF_QUEST_VARS=0` (quest not offered). INFERRED (speaker-pair scene mapping of the msq-b lane).
- L10 OF_QUEST_ALLOW_HANDOVER=1 in Play-Trial offers the 15 hand-over quests of playable.json (65839, 66004, 65916, 66094, 66155, 65808, 69396, 66297, 66310, 69403, 66414, 66497, 66516, 69414, 65906) through the legacy hand-over path (trade-multi off). live3 measured the 702 confirm [1, item, qty] only on 66003 with the trade-multi overlay on; check on one of these (e.g. 65839 預約的禮品) that the window opens, confirm advances and cancel ends cleanly. Alternative: REM the `set OF_QUEST_ALLOW_HANDOVER=1` line (the quests are not offered). INFERRED for this path.

## qb-entry-ct9003 (build-2, spec work/e28/specs/qb-entry-ct9003.md; switches OF_QB_PROMPT=1 OF_QUEST_BATTLE=instance OF_DUTY=1 OF_DUTY_WIRE=spawnid,acs-late in Play-Trial.cmd)

- Q1 66086 大霸王樹下 (Ul'dah Lv4; needs 66207 done, test: `questgrant 66207`, OF_QUEST_TEST_AID=1): 帕帕夏恩 offers it; at seq 1 talk to 穿袍子的少女 (Central Thanalan, Level 3970361) -> her lines (scene 2), then the Yes/No window 「要開始「…」的戰鬥嗎？」 after the system text. Front log `QB PROMPT CT 9003 slot 0 kind 10 qb 37` then `QB PROMPT reply acs925 ...`. If no window: `set OF_QB_PROMPT_WIRE=reply=ipc748` (then ipc206, ipc845, ac921). INFERRED carrier; scene 2 on the NPC (not EObj 2001853) is INFERRED too (gap-data-1 HOOKS 2).
- Q2 dialog flag 1 (INFERRED): the window looks normal; note whether CT 823 appears in the front log. Alternative: `set OF_QB_PROMPT_WIRE=dialog=0`.
- Q3 Yes = EventReturn [1] (INFERRED): press 是; the front log shows `battle-enter` for QB37 and the zone-in to territory 270 follows. Record the raw op 710/486 params and any CT 823. If 是 is not recognised: `set OF_QB_PROMPT_WIRE=yes=ct823`.
- Q4 QB37 enemies (data-level binding, nameplate check OPEN): the nameplates read 布蘭伽 (boss) and 布蘭伽的隨從 (six). If a nameplate differs, note it and `set OF_QB_BIND=strict` (the battle is then closed again until the binding is fixed). INFERRED.
- Q5 instance zone-in (E27 spec wp-quest-battle.md L-2): loading completes in territory 270, the player can move, the time limit runs; after the win the character returns to 141 and the journal shows seq 255 (report to 帕帕夏恩, scene 6). Alternative: `set OF_QB_PROMPT=0` (quest not offered). INFERRED.
- Q6 No: press 否 -> the window closes, the player can move, the quest stays at seq 1 and the prompt is offered again on the next talk.
- Q7 refusal (INFERRED refuse=dialog): with the battle not served (e.g. `set OF_QB_BIND=strict` after accepting), press 是 -> the window closes, one system line, the player can move. Alternatives: `OF_QB_PROMPT_WIRE=refuse=ff` or `refuse=finish`.
- Q8 unlock (MEASURED-live recipe L5; EventFinish first INFERRED): a zone change while the window is open (TEST AID travel) leaves the player free. Alternative: `OF_QB_PROMPT_WIRE=unlock=recipe`.
- Q9 OF_DUTY=1 + OF_DUTY_WIRE=spawnid,acs-late are now on in every trial session (live3 B ran OF_DUTY=1 with spawnid,finder-log; acs-late is the documented instance-mode order and was not run live): watch the first normal dungeon entry for a changed InitDirector timing. Alternative: `set OF_DUTY_WIRE=spawnid` before the launcher.
