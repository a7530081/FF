# REVIEW c5-sys-treasure-hunt (read-only review, 2026-12-12)

Verdict: **integrate-after-fix** (two small fixes, below).

## Checked
- `git apply --check` from the repo root: OK. 6 `new file` entries, no existing file edited. New files sit in the E27 lane locations
  (`src/Reimagined.OriginalFront/E27/`, `work/original-client-run/e27_treasure_hunt_*`, `data/original-client/e27-sys-treasure-hunt/`).
- Inert / default-off: `TreasureHuntHost.SwitchOn` and the front's `on()` both require `OF_TREASURE_HUNT == "1"`; nothing is registered
  until the HOOKS.md lines are added. Front hook is observe-only, wrapped in try/except, never consumes the 473. Host also refuses
  everything without quest 66747, and 66747 is absent from data/original-client/quests/playable.json (grep count 0, reconfirmed).
- No absolute user paths or private data in the patch. No socket/subprocess/HTTP/Process code; the front only uses the existing
  `bridge.link.send` and `bridge.c.ipc('SystemLogMessage', ..., opcode=...)` (same call as bridge_front.py:2794).
- All HOOKS.md anchors exist in the current main tree (Program.cs 113, 183, 809, 4361; bridge_front.py 92, 1848, 2375).
- Independent spot-check against the TC named_tables (own script, schema column -> exdio read), all match the lane data:
  Item 6688 陳舊的地圖G1 (StackSize 1, IsUnique); EventItem 2001087 寶物地圖G1; Quest 66747 浪漫的寶藏獵人 / SubCts802_01211 /
  GeneralActionReward 19, 20; GeneralAction 19 解讀 (Action 1694, UnlockLink 25); GeneralAction 20 挖掘 (Action 1695, UnlockLink 25);
  Action 1694 Cast100ms 20; Action 1695 Recast100ms 100, CooldownGroup 67; TreasureHuntRank 1 = 6688 / 2001087 / party 1 / InstanceMap 0;
  TreasureHuntRank 5 MaxPartySize 8; TreasureSpot 1 = 45 subrows, sub 0 -> Level 4512071, sub 44 -> Level 4520586;
  Level 4512071 (364.934, 6.746, 60.057) territory 148 Type 40; Level 4520393 territory 148; Level 4512095 territory 152;
  Level 4520586 territory 155; LogMessage 3750/3751/3759/3760/3767/3788 byte prefixes equal `textHex`; HowToPage 1421/1431 text present.
- Nothing taken unverified from work/codex: Codex's Python MapHunt is replaced, every value re-read from the sheets with page sha256.
- No second rule set: no other lane covers treasure maps (c5-sys-hunts / open-hunting-log are mob hunts, no TreasureSpot/TreasureHunt use).
- No multi-human features (G1 solo; party size question left to the owner).
- Checks assert: replay compares every host reply with DeepEquals and the bag count; check_data compares page hashes, names, 45 Level
  points, radius text and LogMessage bytes. STATUS.md separates MEASURED / INFERRED / OPEN and says nothing was run in the client.
- Not run by this review: the lane's tests, any build, suite, game or server.

## Fixes before integration
1. HOOKS.md H2: the unlock lambda calls `runs.GetQuestSnapshot(...)` without catching `RuleException`; `TreasureHuntHost.Handle` only
   catches InvalidOperation/Format/Overflow/NullReference, so a rules refusal would escape Handle. Wrap it like Program.cs:2289:
   `q => { try { return runs.GetQuestSnapshot(Op("th-unlock")).Completed.Contains(q); } catch (RuleException) { return false; } }`.
2. HOOKS.md says line numbers are from HEAD f353b0fe; current HEAD is 71cdfea5. Anchors still match, but update the note.

## Notes (no action required)
- Each dig/decipher goes through `store.Mutate` with a fresh Op id (same pattern as the existing duty-who lookup); fine for a rare action.
- 3D 30 m distance, uniform draw and type 1/5 acceptance are labelled INFERRED / owner decisions, as they should be.
