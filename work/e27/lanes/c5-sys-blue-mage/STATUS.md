# c5-sys-blue-mage STATUS (青魔道士 / 青魔法)

**Deliverables**
- `c5-sys-blue-mage-0001.patch`: 7 new files, no existing file touched. `git apply --check` from the repo root at HEAD 63e94e35: OK.
- `HOOKS.md`: no hook to add now; the four planned hooks are blocked by the prerequisites below.
- `register.json`: a copy of the one in the patch.

**Patch files**
- `src/Reimagined.OriginalFront/E27/BlueMageBook.cs`: the host rules, plus `Replay()` for offline replay.
- `work/original-client-run/e27_blue_mage_build.py`: rebuilds `spells.json` from the TC sheets; `--check` verifies it.
- `work/original-client-run/e27_blue_mage_front.py`: UnlockLink helper that feeds the existing 0x363 writer.
- `work/original-client-run/e27_blue_mage_test.py`: 20 offline checks.
- `data/original-client/e27-sys-blue-mage/spells.json`: 124 spells, MEASURED.
- `data/original-client/e27-sys-blue-mage/pairs.json`: empty.
- `data/original-client/e27-sys-blue-mage/register.json`

**Switch:** `OF_E27_BLUE_MAGE=1`, default off. `BlueMageBook.Attach` returns null when the switch is off, and `merge_unlock_links` returns an unchanged copy. The patch is inert even with the switch on, because nothing calls it until the HOOKS.md hooks are added.

## One version chosen
Codex's proposal is `work/codex/systems/solo-round2/bluemage/{README.md, rules.patch, check.py}`, listed in `task25-coverage.md` row 3. No other lane covers Blue Mage. I checked open-*, sys-*, wire-*, job-*, duty*, gap-unlock-1/2 and the other c5-* lanes: none mentions AozAction, BLU or 青魔.

The kept version is **BlueMageBook.cs**, the only rule set. It keeps Codex's rule shape:
- learning needs a witness and then the kill
- the caller supplies the roll
- no reroll for the same spawn
- at most 24 active spells
- no admission by a name match

Codex's `rules.patch` is not applied. Reasons:
- It creates `bluemage.py` at the repo root, outside the allowed folders.
- The rules belong in .NET.
- Its `witness` has no job check.
- Its `equip` accepts any id in `known` and does not check the catalogue.
- Its check imports `work/codex` modules and the R10 schema at run time.

## Decisions
| Item | Decision | Reason |
|---|---|---|
| Codex rules.patch as written | 要改 | Rewritten as `E27/BlueMageBook.cs`. Adds the job-36 check on witness, refuses spells outside the catalogue (equip, restore, pairs), and resolves each (spawn, spell) once. Codex's file is not copied. |
| Spell catalogue (124 rows) | 接 | Rebuilt from the installed TC sheets; `--check` confirms it matches them. Names are verbatim. Every spell is Action.ClassJob 36. |
| Learning rule: witness, then defeat, then chance | 接 (rule) / 先留 (chance) | The rule comes from HowToPage 2502. Local data gives no learning chance, so the caller supplies the roll. |
| 24 active spells | 接 | HowToPage 2504. |
| Enemy-to-spell pairs | 先留 (empty) | No local sheet links an enemy Action to a spell, and 114 of the 124 spells share their name with other Action rows. Spell 26 (4星噸, 11384) has four: 3130, 3131, 35121, 35122. The (3047, 3130) pair in the replay is SYNTHETIC. Content stays closed. |
| Learned spells shown to the client through UnlockLink bits | 接 (bits) / OPEN (display) | Action.UnlockLink is 102..461, unique, all below 736. These go through the existing 0x363 writer at zone_c.py:158-160, so this lane adds no second writer. Whether the spellbook (AOZNotebook) shows a spell from the bit alone is not measured. |
| In-session "learned" notice (ACS 41 {link, 1}) | 先留 | ACS 41 appears only in docs/original-client-play.md:1555 and 1867 (live e16-f7, link 340), not in a packet doc, and has never been sent for a BLU link. No Blue Mage learn LogMessage is known. |
| Active-spell set packet (client to server, and the reply) | 先留 | Not in any packet doc. ClientStructs ActionManager `_blueMageActions[24]` @0x124 and `SetBlueMageActions` are REFERENCE only (world-evidence-pack ClientStructs source), not TC-measured. |
| Saving learned and active spells | 先留 | Needs a new save field in existing Runs source, which a patch lane may not edit. `Restore()` is ready for it. |
| Quest- and item-granted spells | 先留 | 16 spells have RequiredForQuest/PreviousQuest. LocationKey meaning (1/2/3/4: 33/13/1/77 rows) and Location targets are not resolved. |
| BLU job unlock and job quests | 先留 | BLU is not in the rules job catalogue (docs/auto-rotation-design.md:302). Its job quests are not built (docs/job-quests.md:56). |
| Masked Carnivale (AOZContent and related sheets) | 先留 | A separate system, outside this lane. |
| Auto-rotation over the active set | 先留 | docs/auto-rotation-design.md:678-685 has only an outline. The spell-set choice has no source (docs/job-rotations.md:187). |

## Evidence
**MEASURED (installed TC sheets, read by e27_blue_mage_build.py)**
- ClassJob 36: 青魔道士, BLU, IsLimitedJob true.
- AozAction: 125 rows (row 0 empty), so 124 spells. Numbers 1..124 are unique.
- Row 2: Action 11384, 4星噸, Rank 4, UnlockLink 103. Its AozActionTransient Number is 26, and its source line is 「奧爾特羅斯的絕招。」.
- BNpcName 3047 is 奧爾特羅斯.
- Actions 3130, 3131, 35121 and 35122 are also named 4星噸, and none is ClassJob 36.
- 10 spells share no name with another Action row (e.g. 20 破防, 89 玄結界).
- HowToPage 2502 (「一定機率」), 2503, 2504 (「有效技能的上限為青魔法24種」) and 2505 (the sync bonus, with no number).
- EXH column types and offsets are asserted on every read, and EXH SHA-256 hashes are stored in spells.json.

**MEASURED (repo)**
- PlayerSetup 0x363 is 92 B (docs/original-client-travel-packets.md:140), and zone_c.py:155-160 writes it LSB first.
- store_flow.py:299-315 only ORs bits.

**INFERRED**
- The column NAMES come from the R10 schema (clue data). Their types and offsets match, and the values fit the names.
- Learned spell maps to its UnlockLink bit: the client's UnlockLink gate (zone_c.py:155-157, GetActionStatus 0x8a0f20) is MEASURED for Teleport and Return only.

**OPEN**
- Enemy-to-spell pairs.
- The learning chance and the sync bonus.
- Kill attribution and battle presence: what counts as "in the battle".
- Spellbook display.
- The ACS 41 notice for BLU links.
- The active-set packet.
- LocationKey and Location.
- Quest-granted spells.

## What I ran
All runs were in scratch outside the repo, in `%TEMP%/claude/.../scratchpad/blu`, against a git-archive of HEAD (tools/store, src, work/original-client-run/*.py) with no state/ or game/.
- Project venv `-I -B -X utf8`, `e27_blue_mage_build.py`: wrote 124 spells. `--check`: "matches the sheets".
- `e27_blue_mage_test.py`: 20 ok, 0 failed. This includes the PlayerSetup replay through the real `zone_c.p_player_setup`: only the 0x363 bits of links 103 and 461 change, and the bytes are unchanged with the switch off.
- A scratch harness compiled BlueMageBook.cs (TreatWarningsAsErrors) and ran `BlueMageBook.Replay`: PASS. `Attach` with the switch unset returned null.
- `dotnet build` of Reimagined.OriginalFront (HEAD + the new file, private artifacts path): 0 warnings, 0 errors.
- From a clean archive, `git apply` of the patch followed by the test: 20/20 and `--check` OK. `git apply --check` from the repo root: OK.

Not run: the suite runner, any host, server or client.

## Shortest live measurements
1. **Spellbook display.** Log in a BLU character (content id of a test character) with `--unlock-links 1,4,103`. Open 角色 > 青魔法書.
   - Settles: whether spell 26 shows as learned from bit 103 alone.
   - Also try ACS 41 {103,1} in session to see whether a learn notice prints.
2. **Active set.** Tick one spell in the spellbook and record the client-to-server packet (opcode and payload) and the client's response when nothing is sent back.
   - Settles: the active-set packet.
3. **Pairs.** For each spell, a recorded source that names the exact enemy Action row the original monster casts.
   - The 4星噸 rows (3130, 3131, 35121, 35122) are a ready test case.
   - Local data cannot settle this.

## Must exist first
1. The BLU job (ClassJob 36) in the rules catalogue, and its job-quest unlock.
2. A learned-spell and active-set save field in Runs, with an empty default for old characters.
3. Host events for an enemy using an action on a spawn and for the spawn's death with attribution.
4. At least one measured pair.

## Owner decisions (conservative defaults taken)
- **Who picks the 24 active spells under the automatic-combat rule.** Default: no automatic equip; the player picks in the client spellbook once the packet is known.
- **Whether AI companions may be BLU.** Default: no. BLU is a limited job, IsLimitedJob is true, and recruited companions use normal jobs.
- **The learning chance.** Default: none chosen. The roll is caller-supplied and unset, so nothing is learned until the owner approves a value or a measured one is found.
- **Whether Masked Carnivale and BLU job quests are in scope** (the priority is 2.0 MSQ). Default: not in this lane.
