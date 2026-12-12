# Review: E27 lane x-hw-1 (Heavensward MSQ slice 1, 67116-67150)

Read-only review, 2026-12-12. No game, server, suite or git write.

## Checks

| check | result |
|---|---|
| `git apply --check -v` at HEAD 95e2d89a | passes; 6 files, all `new file`, all under data/original-client/quests/e27-x-hw-1/ |
| new files only in lane folder | yes (67136.json, scenes/67136.json, inventory.json, register.json, check.py, test_check.py) |
| inert / default-off | yes; Grep for `e27-x-hw-1` / `quests/e27` over src/**/*.cs, work/original-client-run/**/*.py, tools/**/*.py finds nothing; merge into playable.json + quests/scenes is a manual integrator step |
| absolute user paths / private data | none of the user profile; check.py hard-codes `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd` (read-only TC export), same convention as tools/check_duty_data.py and tools/job_audit/*.py |
| network / process code | none (no socket/subprocess/http in the patch; smoke-dotnet only reads/writes JSON and calls QuestRules) |
| check.py (patch applied into scratch, repo root D:/Download/remake) | `35 quests, 1 registered, 34 open, 0 problems`, exit 0 |
| test_check.py | 20 cases (real data + 19 mutations), 0 failures; mutations cover names, level, previous, actor names, order, blockers, served flags, capabilities, Level-row positions, scene alignment, grant, key set |
| check.py --merged before merge | 2 expected problems (entry and scene map not yet merged), as STATUS states |
| independent name spot-check (own script, tools/story/_msq_schema.py on the TC sheets) | 13 Quest names (67116, 67121, 67124, 67126, 67129, 67131, 67133, 67136, 67140, 67142, 67145, 67149, 67150) and 26 ENpcResident Singular names (e.g. 1013018 緋桐, 1013020 胴割, 1012378 艾德蒙・德・福爾唐伯爵, 1011905 特里斯特尚貝爾, 1011928 講故事) all verbatim; levels match STATUS table |
| nothing invented | the one registration (67136) is talk-only with every target tied to an NPC table instance at its Quest Level row; scene dispatch labelled INFERRED with method; the other 34 are left OPEN with blocker kinds; no QB/BNpc content authored |
| STATUS.md honesty | consistent with measured output; separates MEASURED/INFERRED/OPEN; states no client play; HEAD named in STATUS (c8be4ac6, 73e5d7ef) is older than the current 95e2d89a, but the patch still applies |

## Nits (non-blocking)

- check.py's EXD path is machine-specific (accepted project convention); a `--exd` override would make it portable.
- STATUS section 7 records the apply check at c8be4ac6 only; section 0 table also names 73e5d7ef. Now also confirmed at 95e2d89a.
- 67136 scene 3 (DOUWARE) mapping and the step-1 dispatch remain INFERRED until the live check in STATUS section 8.1.

## Verdict

**integrate** (follow register.json `merge`: append 67136 to playable.json with an `order`, copy scenes/67136.json, then run `check.py --merged`).
