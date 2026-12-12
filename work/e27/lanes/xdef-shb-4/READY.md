# xdef-shb-4 READY

**Verdict: READY as inert data (definitions complete for the data that exists; 90 itemised open datums).** Never seen in the client.

- Apply: `git apply --check` / `git apply work/e27/lanes/xdef-shb-4/0001-e28-xdef-shb-4.patch` (81 new files under data/original-client/quests/e28-xdef-shb-4/), after the NPC-table patches listed in HOOKS.md. Checker: `check.py` (0 problems), `test_check.py` (31 mutations, 0 failures).
- Switch: none (inert; nothing reads the folder). To use, convert to the definitions-e25d schema (integrator work).
- Unblocks: the x-shb-4 inventory (which had 3 resolved quests) becomes 39 definitions; 12 have no missing datum, and with the NPC tables 69546, 69549, 69550 need no closed capability or unserved territory (they still need territory 128/129/135/198/351 served and a test grant).
- Conflicts: needs blk-npcs-ew + blk-npcs-shb(-no-overlap) + blk-npcs-hw applied first for presence claims (checker re-derives them; pass `--npcs`). Folder name e28-xdef-shb-4 is unique; supersedes only the per-quest rows of x-shb-4 (e27-x-shb-4, 3 drafts). The writer's C# `quest-var-sync` capability is ignored by the builder/checker cap equality (see STATUS.md); if it is later added to event_flow tokens, re-run.
