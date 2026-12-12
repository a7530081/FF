# xdef-ew-4 READY (2026-12-13)

## Verdict
ready-data-only. 79 NEW files, `0001-e28-xdef-ew-4.patch`, `git apply --check` OK at the working tree. Inert until an integrator wires it; no switch, no code hook (HOOKS.md). Never seen in the client.

## What it unblocks
- A definition for each of the 38 quests 70071-70289 (positions 118-155) with exact open datum per quest; 7 have none (70133, 70206, 70207, 70213, 70274, 70281, 70287); 4 of them (70206, 70207, 70281, 70287) need only the served `cutscene` capability and can be enabled now.
- Capability tokens with basis per quest, 37 territories to add to served-index.json, 8 duties and 3 quest battles referenced by id.

## Conflicts
- Same ids as x-ew-4 (drafts, 15): this lane supersedes them; folders differ. Requires blk-npcs-ew applied first. No overlap with xdef-ew-1/2/3 ids. 5 unresolved enemy names and 3 QuestBattle ids (5062/5065/5067) are open data, not bugs.
