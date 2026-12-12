# READY: open-materia (2026-12-12, HEAD cd242cec)

**Verdict: ready-data-only** (12 inert new files; register is intentionally empty; two quest candidates are `enabled:false`).

**Codex version: none.** No `work/codex/takeover2/open-materia`. Ours kept unchanged. No REVIEW.md existed; review done here (below), no must-fix found.

## Files in FINAL
`open-materia-final.patch` (byte-identical to open-materia-0001.patch; `git apply --check` OK at HEAD cd242cec), `register.json` (the one the patch adds), `READY.md`.

## Files the patch adds (12, new only)
`data/original-client/e27-open-materia/`: `build_open_materia.py`, `check_open_materia.py`, `register.json`, `materia-table.json`, `meld-rate-tables.json`, `item-materia-slots.json`, `general-actions.json`, `addon-texts.json`, `unlock-quests.json`, `npc-services.json`, `candidates/66174.json`, `candidates/66999.json`.

## Review done here
- New files only, LF, clean under `--whitespace=error-all`, inert (register `[]`, `held` lists reasons; candidates `enabled/registered/live:false`); no network/process code.
- Names verbatim: all 234 materia grade cells (33 materia rows) compared with the Item sheet: 233 equal, 1 empty (item 6938, materia row 27 grade 2: an empty Item row, already labelled OPEN in STATUS; not invented). Quest NPC placements and Addon strings are the lane's own re-derivations (checker re-derives them).
- Checker 43 checks; re-run on scratch apply of FINAL patch: `OK 43 checks`. It asserts real structure (cross-checks MateriaGrade == JoinRate rows, JoinRate == GatherCraft, inert register).
- INFERRED labels remain in STATUS (Item col 87 meaning, GeneralAction col 4 = UnlockLink by analogy); keep them out of any consumer.

## Hooks / switch
None; no switch. Integrator adds nothing; do not add 66174/66999 to playable.json (no scene map entry, reward scene calls LearningAction(GeneralAction 14), ScreenImage, HowTo that nothing serves).

## Playable after integration: 0
Would become playable only with: GeneralAction grant (12 鑲嵌魔晶石, 13 鑲嵌魔晶石II, 14 精製魔晶石 -> UnlockLink 11/12/13 INFERRED) and whether ACS 41 must be sent (OPEN, live); candidates 66174 情感培育之力, 66999 情感凝聚之力 (plain talk, capabilities []); 66175/66176 need a crafter class (ClassJobCategory 33, none modelled) and a "meld performed" event; meld/extract/catalyst windows (request/result packets unmeasured; CustomTalk 721253/721070/720980/720981 untraced; spiritbond accrual, 鑲嵌費 OPEN). 65808 is already in playable.json (hand-over needs OF_QUEST_ALLOW_HANDOVER=1).

## Checks run
`git apply --check`; scratch apply; `check_open_materia.py` OK 43; 234 grade-name comparison. Not run: .NET, game, server, live client.

## Conflicts with other lanes
No path or quest-id collision (grep of all register.json files for 66174/66175/66176/66999/65808: none besides this lane). `wire-repair-materia` handles the same NPC handler ids 721253/721070/721071/720980/720981/721172 for identification only and states it agrees with this lane; its `e27-meld` is always refused, so no behavioural clash. `open-glamour` register also uses a GeneralAction column (unrelated rows).
