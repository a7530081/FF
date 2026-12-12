# c5-sys-achievements STATUS
Codex proposal: work/codex/systems/task25-coverage.md row 4 -> solo-round1/achievement (README, achievement.py 22 lines, checks.py, sample.json 3 rows, patch). No other e27 lane covers achievements (grepped work/e27/lanes). Chosen version: ONE rule set = this lane's; Codex's AchievementBook is superseded, not kept in parallel.

## Decisions
1. Codex AchievementBook (credit/claim/equip) as a whole: **要改**. Kept: default-off switch, idempotent events, one-time completion, title equip only if earned. Changed because (a) it takes `required` from the caller ("threshold not resolved", its own README) while the sheet resolves it (below); (b) per-achievement counters would count a shared counter (kills) once per row; (c) `claim()` grants Item+Points as one step, but Title/Points follow completion and the Item delivery path is OPEN; (d) caller-supplied `observed` trust flag has no host source.
2. Threshold/event link from TC Achievement (3824 rows): **接** for 708 rows (armed), data-driven: quest-complete 361 (Type 6, Key = quest; 361/361 exist in data/story/quests), classjob-level 262 (Type 3, Key=ClassJob, Data0=level; ClassJob name found in all 262 descriptions), all-achievements 66 (Type 2; 58 of them have an unarmed prerequisite so they stay unreachable, 8 are fully reachable), quest-any 10 (Type 9), counter 11 = enemies defeated 8 (Type 1; kill thresholds 100..), duty-clear 1 (Type 14 Key 20029 = 尊嚴王的末日, cfc 84 in data/original-client/duties; the other 79 Type-14 rows join no served duty). Other types (7 hunting log, 8 map discovery, 26 multi-class level sets, crafting/gathering counters, PvP, beast tribes, collections, ...) **先留**: no event source in our server.
3. Rewards: points + Title unlock automatic on completion (235 armed rows carry a Title; names verbatim from Title sheet Masculine/Feminine). Item reward (25 armed rows): recorded as `pending_items` only, **先留** delivery (the existing script data/story/scenes/custom/cmndefachievementreward_00107.json is a talk/special-shop NPC; whether it or a mail delivers Item rewards is OPEN).
4. Client packets (list, progress, completion toast, title select): **先留**. No docs/original-client-*-packets.md section; opcodes-tc-7.3.json has no achievement name (grep; only "Playtime" 273 matched). No host C# file was written: it would duplicate the Python rules (two rule sets) and has no packet to drive.

## Switches
`AchievementBook(table, enabled=False)`: disabled apply() is a no-op, equip_title raises. Nothing imports the module; register.json touches no shared list.

## Evidence
- MEASURED: column map Column0 Name, 1 Description, 2 Item, 3 Key, 4-11 Data[0-7], 12 Title, 13 Icon, 14 Order, 15 Category, 16 Target, 18 Points, 23 Type, 25 HideCondition (sheet row 1 "勝利的榮光1" 討伐100個敵人。 Key 11 Data0 100 pts 5; row 129 quest 66656 title 2 pts 10; R10 catalog schema Achievement.json original_offset order, which read_sheet's offset-ordered Column index follows; checker spot-checks rows 1,129,19,313,1132 and every Title join against the sheets).
- MEASURED: row descriptions for every armed type match the rule (class names in all 262 type-3 rows; quest base name in 339 of 361 type-6 rows). The 22 others: icon-glyph-prefixed quest names, wording variants (慶祝重生 vs 慶祝新生), and 獲得…魔笛/重建階段 descriptions (ids 1003,1063,1394,1694,1785,2131,2161,2324,2398,2798,2820,3032,3082,3127,3192,3282,3373,3374,3412,3571,3637,3790): link by Key kept, INFERRED.
- INFERRED: Type number -> meaning (no local sheet names it; derived from descriptions); quest-any = any one (row 313 text 任何一個); all-achievements = all listed; counter 11 = own kills; level = highest level ever seen.
- OPEN: AchievementTarget/HideCondition semantics (stored, unused); points-to-rank; achievement-point total display; whether the original completes type-6 achievements retroactively for quests finished before the feature (we only count events after enabling; a backfill from the quest save is an owner decision).

## Ran
- build_achievements.py (REPO_ROOT=stage): 3824 rows, 708 armed. e27_achievements_check.py (MAIN_ROOT=main tree): FAILS none (replay: switch off, quest 66656 -> 129 + title 2, replay/new-id duplicates, 100 kills -> row 1 exactly at 100, class level below/at, quest-any 313, type-2 cascade, closed prerequisite stays closed, title equip rules, JSON round trip + dedup after reload, item pending/deliver). git apply --check: see below. Not run: .NET, game, any server, live client. No client behaviour claimed. The replay feeds internal events, not packets (none documented).

## Shortest live measurement for the open packet
Owner opens the original client's achievement window (and finishes quest 66656 or kills 100 enemies once) while the loopback server logs every unanswered client request/opcode: the request sent when the window opens, and the server reply the client expects, name the achievement list/progress packets. Second probe: after a login, record whether the 8-byte requests listed in docs/original-client-features.md:89 stop repeating when answered.

## Owner decisions (conservative defaults)
Feature stays off. Dedup window 4096 event ids (older replays would recount; kills use unique keys so risk is low). No backfill of past quests/levels. Item rewards stay pending. Only own kills count.

git apply --check c5-sys-achievements.patch (repo root, HEAD f353b0fe): OK (5 new files + builder output: build_achievements.py, achievements.json 1.3 MB, register.json, e27_achievements_rules.py, e27_achievements_check.py). stage/ = the same files unpacked.
