# msq-c: READY

- **Verdict:** ready.
  - Register 66426 and 66058 now.
  - 65614 is held because of a cross-lane conflict (see Conflicts and HOOKS.md step 5). Its files ship in the patch but stay inert.
- **Codex version:** none. There is no `work/codex/takeover2/msq-c/`.
- **Patch:** `msq-c-e27c-definitions.patch` (sha256 prefix e721163fc41e9ab7).
  - It was regenerated against the current tree. Its content equals the lane patch. The only differences are the `index 0000000..` header lines git adds.
  - `git apply --check` passes from the repo root at HEAD 1ae7ebde (re-checked; 26eea7f6 earlier). The lane's STATUS.md cites HEAD 5e996d4; that is superseded by this check.
- **register.json:** a copy of the applied file (`enabled/registered/live` all false, 3 quests). HOOKS.md: the integrator steps.
- **probe-dotnet/:** my host-load probe source (engineering only).

## REVIEW items

1. STATUS HEAD line: superseded here (HEAD 26eea7f6).
2. `E27C_DIR` is needed outside the repo: documented in HOOKS.md step 7.
3. The speaker-key joins are INFERRED (65614 DOORMANLOTUS = 寂靜的魔道士; 66058 scene 5 head label `reference`): kept. They need a live check before enabling.
4. Scene-flag rebuild and the build_scenes OVERRIDES: HOOKS.md steps 3 and 4.
5. The optional docstring path (check_e27c.py mentions the install folder in a docstring) is harmless and left as is.

## Files the patch adds (10 new, none modified)

- data/original-client/quests/e27-c/{65614,66058,66426}.json
- data/original-client/quests/e27-c/scenes/{65614,66058,66426}.json
- data/original-client/quests/e27-c/register.json
- tools/quest-e27c/{build_e27c.py, check_e27c.py, test_e27c.py}

## Hooks the integrator must add

See HOOKS.md:
- append the 2 quests;
- replace their scene maps and set sceneMapFile;
- add the build_scenes OVERRIDES;
- rebuild scene-flags.json;
- update the derived lists;
- hold 65614;
- re-run the checks.

## Switch name

`OF_SCENES_NEW=1`. The patch adds no switch.

## Playable after integration: 2 (66426, 66058); 3 if 65614 is released

None of them is naturally reachable. Each needs a test grant of its predecessor.

| Quest | Grant needed | Still needs live measurement |
|---|---|---|
| **66426 艾因哈特家遇難** (Lv36) | `questgrant 66425` (event-enemies) | (1) Scene 2 is the password Menu loop. After a wrong answer (CancelEventScene), what status does the client return? The plan chains to scene 3 on status 0 (`when any`), so a wrong answer could advance the step if the client sends 0. (2) What grants event item 2000697 (UI8BH)? (3) Does the client play 2→3 and 5→6? |
| **66058 王狼的最後通牒** (Lv46) | `questgrant 66057` (quest-battle) | (1) Cutscene flags for scenes 4 and 5 (M1). (2) Do 3→4 and 5→6 play? Head 5 is REFERENCE-only evidence (Sapphire 3.3, not TC). (3) 艾麗艾諾拉's binding was dropped, so her scene-2 YesNo lobby move is not served (OPEN). |
| **65614 交織的陰謀** (Lv50, held) | `questgrant 65613` | The scene-6 YesNo "No" return status, as above; cutscene scene 7 (615/616/617) flags. |

## Checks I ran (2026-12-12; scratch = session scratchpad/final)

- `git apply` of the FINAL patch into an empty scratch git repo: OK, 0 CR bytes, content equal to the lane patch.
- `check_e27c.py` (E27C_ROOT=repo, E27C_DIR=applied): 0 failures, 3 quests.
- `test_e27c.py`: 38 passed, 0 failed.
- **.NET host load (new; REVIEW said it was not run).**
  - Setup: src/Reimagined.Runs copied to scratch, plus a probe (`probe-dotnet/`), built with work/engine_route/dotnet and a private artifacts path. Result: 0 warnings, 0 errors.
  - Input: HEAD playable.json plus the 3 objects. `QuestCatalog.Load` loads all 3.
  - For each quest:
    - accept is refused with `prerequisite` before the predecessor and with `level` one level below;
    - accept is ok at its level;
    - walking every talk target in sequence reaches seq 255;
    - completion at the receiver is ok.
  - `Reachable` is False for all 3.
  - This is engineering output only, not client behaviour.
- Independent name check against the TC sheets: 25 entries, 0 mismatches.
  - 3 quest names.
  - 13 ENpc, for example 1006383 弗朗塞爾, 1006384 奧爾什方, 1001821 巴薩羅繆, 1000460 寂靜的魔道士, 1010009/1010010 伊爾伯德, 1010011 艾莉娜・羅阿耶, 1006573 敏菲利亞.
  - 9 items, for example 5825 亞拉戈銀幣, 7295 宵光兜甲, 30362 黃昏灣傳送網使用券.
- Not run: the game, servers, suites.

## Conflicts with other lanes

1. **65614** is in msq-c `quests[]`.
   - It is also in the msq2x-24-25 register `open[]`, as kind scene-dispatch, with a test asserting that the generator record fails.
   - c5-arr-post `codexDecisions` records 先留 (lane msq2x-24-25 OPEN).
   - Both of those checkers error if 65614 enters playable.json. It is held until a live measurement (HOOKS.md step 5).
2. **69415 and 66993** are listed OPEN in msq-c STATUS section 3, but msq2x-21-23 registers them.
   - c5-arr-post gives stations 142-179 to msq2x-21-23, so msq-c's OPEN rows for them are superseded.
   - msq-c has no register entry or file for them, so nothing collides at merge.
   - Both lanes agree that cutscene 538 (66993) and scenes 5/6 (69415) are not played.
3. **side-thanalan** lists 66058 as `defined-e25d-not-listed`. That becomes stale after the merge (informational).
