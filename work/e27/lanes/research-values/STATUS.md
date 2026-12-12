# research-values lane STATUS (2026-12-12)

Scope: original-value audit for the items seen in work/e28/live3.md. Read-only research; the only file written besides this one is
proposed-corrections.json (12 items, same folder, valid JSON). No patch, no hooks, no code edited, nothing run beyond read-only sheet dumps
(tools/job_audit/local_excel.py read_sheet with the study venv, scratch scripts outside the repo) and web page reads.
Labels: MEASURED (sheet row / file:line), MEASURED-live (live3.md), INFERRED, OPEN, web = web-sourced, to verify.

## Summary table
| Item | Value found | Source | Confidence | Our current value (file) |
|---|---|---|---|---|
| Kill EXP by level gap | no original number in any local sheet; ParamGrow (15 cols) has none | MEASURED ParamGrow dump; web consolegameswiki EXP/Experience: none | OPEN | round(table[Lm] x 3 x clamp(1+0.1(Lm-Lp),0,1.3)) = 108 at Lm2/Lp3, src/Reimagined.Server/FieldMonsterHp.cs:75-85 (MobExpFactor 3.0, owner adaptation) |
| Why ~100 per kill looked high | by design: x3 factor (rule original-front-mob-exp-factor-v1) | MEASURED FieldMonsterHp.cs; live3 Item 5 (96-108) matches 108 and lower gap rows | high | same |
| Popup 238 vs ~100 | client shows EXP scaled by sheet ExpToNext (Lv4 970) against rules CareerToNext | INFERRED from live3 F2568 (35/400 -> 84/970) | medium | level_packets.py exp_gain_packets |
| Quest EXP | columns match stored arrays (ParamGrow col 6 / col 14: Lv1 50/2, Lv5 70/5, Lv10 95/9, Lv20 145/12, Lv50 300/39); formula shape INFERRED | MEASURED ParamGrow | high columns / medium formula | data/original-client/quests/quest-exp.json |
| 衰弱 (Status 43) penalty | STR/DEX/INT/MND -25% | MEASURED Status sheet row 43 text; web consolegameswiki Weakness (4.0+: 25%; before 4.0 a flat 15%/30% incl. max HP) | high | output x0.75, Program.cs:3099-3117 (approximation, not a stat debuff) |
| 瀕死 (Status 44) penalty | the same four stats -50% | MEASURED row 44; web Brink_of_Death | high | output x0.5 |
| Duration | 100 s (4.0+; 120 s before). 2.x value not found; the sheet has no duration column | web consolegameswiki Weakness, Brink_of_Death, Resurrect | medium | WeaknessSeconds=100, Program.cs:3099 |
| Brink trigger | die while Weakness still active, then revived -> 44; Limit Break raise refreshes timer without adding | web | medium | ApplyWeakness Program.cs:3119-3128 (shape matches) |
| Weakness timer inflation 99->285->393 s | Until is an absolute tick of the old territory world; remaining = Until - now after zone-in uses another world's tick (Program.cs:3164-3168, 3226-3237) | INFERRED, not confirmed | medium | fix proposal in json (rebase on territory change) |
| Revive/return | dialog and return-to-home-point (CT 200 arg 8) work; blank home name and empty teleport list = missing aetheryte/home state | MEASURED-live live3 addendum; LogMessage 560 'revived from unable-to-fight' | high | zone_c / DeathReturn Program.cs:3135+ |
| Quest object cast time | EventAction column 5 = cast seconds (meaning INFERRED; rows 14-17 = 2/2/5/10 SHORT/MIDDLE/LONG pattern). GATHER_SHORT(6)=2 s, SEARCH(1)=2 s, PROCESS_MIDDLE(16)=5 s | MEASURED EventAction rows + quests/*.json eventActions (counts 1/5/2) | medium | none by default; OF_QUEST_EOBJ_CAST in station_flow.py:57,96 |
| 66003 which define per object | candidates 5 s (PROCESS_MIDDLE) or 2 s (SEARCH); not decidable locally | OPEN | - | - |
| Interaction block in combat | strings: LogMessage 7726 (cannot operate in combat state), 1298 (entering combat interrupts the action), 6983 (cannot, in combat); original behaviour for quest objects not verified | MEASURED rows; behaviour INFERRED | low-medium | no check in station_flow.py |
| 69389 baron composition | one event enemy (BNpcName 328, base 355, Level row 4142933, 'client-sheet'). Camp mobs 屈伊伯龍家侍衛 (326, base 352, 4 points) and 傭人 (330, base 353, 5 points), Lv11, layer LVD_BNPC_03, all linkRaw zeros = not linked, vision 14 m | MEASURED spawns/141.json (tier legacy_layout_candidate, Sapphire 3.3 layout); web thonky 'Heir Today, Gone Tomorrow': attendants may attack on the way, baron paralyses, linking not stated | medium | station-trial.json (eventEnemies 1) + spawns/141.json |
| TC name rules | client-side strings: 1404 length wrong, 1405 no leading symbol, 1406 not all symbols, 1485/5605/10142 forbidden word, 4021 repeated character, 4022 extra spaces. Allowed character set (Latin/digits) not in any sheet; web found nothing for TC | MEASURED LogMessage; MEASURED-live live3 Item 9 (Chinese only) | high strings / OPEN charset | chara_lobby.py:89-101 (loose single-segment check; no change needed) |
| Logout to title | client returned to the character list because the launcher passes lobby/session straight in | INFERRED live3 Item 8b | low | run_e3.ps1 launch args |
| Creation layout vs resolution | userdata FFXIV.cfg: window 1600x900 (ScreenMode 0), FullScreen 3840x2160, UiHighScale 3, Language 7, Region 6. Installed client's own cfg not found under game/ (depth 2); cause of overlap OPEN, test 1920x1080 / default UI scale | MEASURED cfg values | low | work/original-client-run/userdata/FFXIV.cfg |

## Notes and gaps
- The three web searches for the TC name charset, logout behaviour and mob EXP returned nothing usable; recorded as OPEN, not guessed.
- Web sources used (identification only, no local data sent): ffxiv.consolegameswiki.com Weakness, Brink_of_Death, EXP, Experience; thonky.com heir-today-gone-tomorrow.
- Not run: no live client, no suites, no .NET build. All "current value" claims are file reads.
- Suggested follow-ups for the writer (not done here): (1) rebase status Until on territory change; (2) derive eobj cast from the quest's EVENT_ACTION define; (3) refuse eobj interaction in combat; (4) express 衰弱/瀕死 as -25%/-50% on the four main stats once the stat pipeline accepts it.
