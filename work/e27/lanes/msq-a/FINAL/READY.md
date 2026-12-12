# msq-a: READY

- **Verdict:** ready
- **Codex version:** none. There is no `work/codex/takeover2/msq-a/`, and no Codex alternative exists for 65949.
- **Patch:** `e27a-msq-register.patch` (sha256 prefix eac98af18123cdbb).
  - It is byte-identical to the lane patch.
  - `build_e27a.py <repo> <scratch>` was re-run at HEAD 39ef0c3f. Its output equals the patch data (`diff -r`, no differences).
  - `git apply --check` passes from the repo root at HEAD 1ae7ebde (re-checked; 26eea7f6 earlier). Commits 39ef0c3f..26eea7f6 touch only work/codex/sb-base. src/, data/original-client/quests, event_flow.py, scene_flow.py and tools/story have no working-tree changes.
- **register.json:** a copy of the applied file. It has 1 quest in `quests[]` and 27 in `notRegistered[]`.

## Files the patch adds (4 new, none modified)

- data/original-client/quests/e27-a/65949.json
- data/original-client/quests/e27-a/register.json
- tools/original-client/quests/check_e27a_register.py
- tools/original-client/quests/test_check_e27a_register.py

## Hooks the integrator must add

1. Append `e27-a/65949.json` to playable.json `quests` and set `order`.
   - The file carries `order: -1`, so place it after 65951 on the limsa route.
   - Keep `needsTestGrant [65951]` and `prerequisitesInList false`.
2. Use the existing `quests/scenes/65949.json` unchanged. The checker enforces that it agrees.
3. Update `playable-blocked-e25d.json` and `scenes/index.json` if they still list 65949 as order-dp.
4. Re-run the checker and tests after the merge (commands below).

No code change is needed. The equip-check capability for 65985, 66081, 66088 and 66110 is a separate future capability and is not part of this patch.

## Switch name

None. The folder is inert until it is merged into playable.json.

## Playable after integration: 1

- **65949 警惕海盜的目光** (Lv10, Limsa).
- It is not naturally reachable. Its predecessor 65951 is trial-only (event-enemies), so the quest needs `questgrant 65951`.
- Still needs live measurement:
  1. Whether seq 2 plays scene 2 for 卡・南戈 and seq 3 plays scene 3 for 可疑的海盜, and whether the screen comes back after scene 3's closing FadeOut.
  2. Which counter byte drives the seq-3 counter. The hooks read UI8AL and the ToDo reads UI8AH.
  3. The window for the 4 choice rewards. No front path for a choice window exists.
  4. Whether quest-layer actors 1002463, 1002464 and 1002465 appear.
- The speaker-key joins (CNANGHO = 卡・南戈, CORSAIR = 可疑的海盜) are INFERRED. Confidence stays `order-dp`.
- The other 27 quests stay OPEN with a blocker each, either a closed capability or equip-check.

## Checks I ran (2026-12-12; scratch = session scratchpad/final; Python = venv -I -B -X utf8)

- `git apply` of the FINAL patch into an empty scratch git repo (autocrlf false): OK, LF only, 0 CR bytes.
- `check_e27a_register.py <repo> <applied e27-a>`: 1 registered, 27 OPEN, 0 problems, exit 0.
- `test_check_e27a_register.py <applied e27-a> <repo>`: 22 checks, 0 failed.
- Independent name check of every id/name pair in 65949.json against the TC sheets with my own script (tools/story/_msq_schema.py; Quest Name, ENpcResident Singular, Item Column9): 11 entries, 0 mismatches.
  - Quest 65949.
  - ENpc 1002237 吉姆托塔, 1002238 阿特比爾姆, 1002240 卡・南戈, 1002463 可疑的海盜, 1002464/1002465 海盜手下.
  - Items 1753 青銅刺柄雙刃斧, 2146 梣木巫書, 5824 亞拉戈銅幣, 9186 黃銅小刀.
- I did not re-run the lane's .NET smoke probe. It ran on the same src/Reimagined.Runs, which has not changed.
- Not run: the game, any server, work/e14/run-suites.sh.

## Conflicts with other lanes

- No other lane's register.json or patch defines 65949. I searched work/e27/lanes/**/register.json and *.patch, plus work/codex/takeover2.
- WAVE3-SUMMARY lists 65949 among the 9 main-story registrations, which agrees.
- 65985, 66081, 66088 and 66110 (equip-check) are counted in WAVE3 as waiting-capability. No lane registers them.
