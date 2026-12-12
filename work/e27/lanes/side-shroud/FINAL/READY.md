# READY: side-shroud (2026-12-12, checked at HEAD 4dbd7f33)

## Verdict
**ready-data-only.** Inert data, 134 new files, nothing reads the folder. It makes nothing playable by itself: an integrator still has to build playable-shaped definitions from `register.json` and the live gates G1 to G4 are open.

## Codex version
**None.** `work/codex/takeover2/side-shroud/` does not exist. Ours is used unchanged. `FINAL/side-shroud.patch` is byte-identical to `side-shroud.patch` (sha256 bf0f5d0682bdde135e8fd7c1947006d0e21237d85381aaea84a4b835918fcc50). It already applies at the current HEAD, so no regeneration was needed.

## Fixes applied
None required (REVIEW verdict integrate, STATUS honest). The only REVIEW note is the three ids shared with other lanes; handled below.

## Files the patch adds (134, all under data/original-client/quests/e27-side-shroud/)
127 `<questId>.json`, `register.json`, `inventory.json`, `overlaps.json`, and `tools/` (build_side_shroud.py, check_side_shroud.py, _sheets.py, scan_overlaps.py).

## Hooks the integrator must add
None to apply the patch. To make a quest playable: copy a `register.json` entry into a playable-shaped list after gates G1 (scene-order mapping), G2 (kill placement), G3 (event item and NpcTrade seeding), G4 (quest-gated ENpc spawns). Details are in `register.json` and STATUS.md.

## Switch
None (no code, no `OF_*`).

## What it would make playable and what each still needs
- 24 self-served quests (`registerNow:false`), of which 15 have every previous quest also served or playable (chainReady) plus 65575 which is already playable. Candidate playable count after integration: **15**.
- Each still needs the live measurement G1 (play 65585 and 65537 to confirm scene order) and, for hand-over quests, G3 (accept 65560 and see whether event item 2000079 exists and the NpcTrade window opens).
- 102 are blocked with codes (EObj 50, location 15, unlock 12, event-item-drop 10, relic 9, leve 4, questlock 4, instance 3, placement 3, emote 1, GC 1, eventitem 1); 95 kill rows have no placement binding (G2).

## Checks run (scratch apply of the FINAL patch, checker run against it, read-only reads of the repo and TC sheets)
- `git apply --check` from the repo root: OK. Real apply in an empty scratch repo: OK.
- `check_side_shroud.py --dir <applied scratch folder> --regen --selftest`: 2719 static checks, 0 failed; regeneration byte-identical to the current sheets and spawn data; 9 of 9 mutations caught; ALL PASS.
- Independent spot check, 10 random quests (two seeds): quest names and reward item names equal the TC Quest and Item sheets (0 mismatches); all 45 kill-candidate BNpcName names equal the TC BNpcName sheet (0 mismatches). Not invented: ids come from the quest index.
- Not run: the .NET rules, the front, any client session. Nothing here shows client behaviour.

## Conflicts with other lanes (checked against every `register.json` and `*/FINAL/*.patch`)
- Real duplicate definition files: 66236 (gap-order-1), 67096 (gap-order-6), 66925 (gap-unlock-2). Here all three are blocked, so no double registration. Keep the gap-* lane definitions (gap-unlock-2 READY says the same) and skip these three here.
- 66676 is registered here (self-served) and is the prerequisite listed by gap-unlock-1/2 register. No file collision.
- Mentions only (not definitions): c5-sys-leves uses the leve-unlock ids (65563, 65568, 65570, 65574, 65585, 65708, 65730) as leve `dataId`s; key leves by Leve id, not by `dataId`. open-retainer and duty2x-c mention 65560 and 66548 as NPC handler or prerequisite entries.
- No path collision with any other lane patch.
