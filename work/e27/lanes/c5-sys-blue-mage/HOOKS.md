# c5-sys-blue-mage hooks

**No hook is to be added now.** Apply `c5-sys-blue-mage-0001.patch` (7 new files, no existing line changed). After it, nothing constructs
`BlueMageBook` and nothing imports `e27_blue_mage_front`, so the patch is inert. It stays inert even with `OF_E27_BLUE_MAGE=1`, because no caller exists.
Add `OF_E27_BLUE_MAGE` to the suite runner's unset list along with the other OF_* switches.

The hooks below are the planned shape. Add them only after the prerequisites in STATUS.md ("Must exist first") are met. Each one depends on a
value that HEAD does not have yet (the BLU job in the rules catalogue, a learned-spell save field, the host's enemy-cast and kill events), so
this lane does not give them as exact anchored lines.

| # | File | Where | Line (shape) | Blocked by |
|---|---|---|---|---|
| P1 | src/Reimagined.OriginalFront/Program.cs | host start-up, next to the other E27 Attach calls | `e27Blu = E27.BlueMageBook.Attach(Path.Combine(dataRoot, "original-client", "e27-sys-blue-mage"), Console.WriteLine);` | BLU job not in the rules catalogue (docs/auto-rotation-design.md:302) |
| P2 | the host's enemy action resolution | after an enemy action is chosen for a spawn | `e27Blu?.Witness(spawnId, job, bnpcNameRow, actionRow);` | no approved pair (pairs.json empty); battle-presence rule OPEN |
| P3 | the host's enemy death | after the kill is attributed | `foreach (var a in e27Blu?.Defeated(spawnId, job, eligible, roll) ?? []) { /* save + notify */ }` | learn chance OPEN; save field missing (Runs source) |
| P4 | work/original-client-run/zone_c.py | before `ps = p_player_setup(c)` | `c = e27blu.merge_unlock_links(c, learned)  # E27 c5-sys-blue-mage` | `learned` has no source until P3's save field exists |

P4 reuses the existing 0x363 writer (zone_c.py:158-160), so 0x363 keeps one writer. It must not be combined with a second
PlayerSetup patcher for the same bytes (the store lane's `stf.patch_player_setup` ORs its own `unlockLinks`; the two are compatible because both only set bits).

## After hooking (when the prerequisites are met)
- `python -I -B -X utf8 work/original-client-run/e27_blue_mage_test.py` (20 checks)
- `python -I -B -X utf8 work/original-client-run/e27_blue_mage_build.py --check`
- `BlueMageBook.Replay(dataDir)` returns an empty list (the lane ran it through a scratch harness: PASS)
- `dotnet build` of Reimagined.OriginalFront (the lane ran it in scratch with HEAD + the patch: 0 warnings, 0 errors)
