# gap-unlock-2 READY

**Verdict: ready-data-only** (inert; `register: []`, `enabled:false` in register.json, unlock-facts.json and every `e27gu2` block).
**Version chosen:** ours, after comparing work/codex/takeover2/gap-unlock-2 (proposal.patch, verified.json, verify.py) against local data:
- Codex's 6 JSON files: register.json and unlock-facts.json are byte-identical to ours; the 4 definitions differ only by an added top-level `"enabled": false`. Keep ours: no loader reads a per-quest `enabled` key (ClientQuests.cs has none), ours already carries `e27gu2.enabled:false`, and the extra key would break our checker's byte-identical regeneration.
- Codex drops build_gap_unlock_2.py / check_gap_unlock_2.py because they read the TC install path. Keep ours: they are the only re-derivation of the values from the sheets (the path is the project's read-only source, same as tools/story/build_msq.py); the dependency is now stated in STATUS.md (REVIEW fix 2).
- Codex's links 66406->10, 66515->13, 66925->22, 66947->20 re-checked: equal to Quest.InstanceContentUnlock in the sheets (our checker reads them); its verify.py reads commit 71cdfea5, not HEAD, so its pass is a claim about that commit.
**REVIEW fixes applied:** (1) STATUS.md HEAD line updated to e8c0de7e; (2) STATUS.md states the TC install path and the untracked `state/test-work/story-schemas` dependency. Neither touches the patch.
**Patch:** `FINAL/gap-unlock-2.patch` (regenerated against HEAD e8c0de7e from a scratch tree; identical to the lane patch except full-length index lines) sha256 6685087bf93c596b0d7ead5748b6e67a22460fc105919bf74136c179a89f34f0; `FINAL/register.json` = the register inside the patch. No HOOKS.md.

## Files the patch adds (8, all under data/original-client/quests/e27-gap-unlock-2/)
66406.json 66515.json 66925.json 66947.json unlock-facts.json register.json build_gap_unlock_2.py check_gap_unlock_2.py

## Hooks / switch
- Switch: none; nothing reads the folder (re-checked at e8c0de7e).
- Hooks needed only to make them useful: register `systemSpec` S1 (any-of unlock list per duty from Quest.InstanceContentUnlock: 66406->CFC 10, 66515->CFC 13, 66947->CFC 20, 66925->CFC 22, plus 66751->CFC 19 owned by gap-data-2), S2 (duty files cfc-10/13/20/22 missing), S3 (Content Finder unlock storage OPEN), S5 (never offer retired 66211 66672 66718 66572), S6 (70058 prerequisite).

## Quests it would make playable (now: 0)
| quest | state | still needs |
|---|---|---|
| 66406 古神殿的陰影, 66515 調查澤梅爾要塞 | CANDIDATE, accept/talk/report only, no listed prerequisite problem | owner decision to register (WAVE3 5.1: waiting-capability duty-unlock-effect); live: reward scene 2 (ScreenImage 91/88 or 83, LogMessage 3702) and whether CFC 10 / 13 then appears in the Content Finder |
| 66925 腐朽魔都, 66947 再次陷入困境的盟友 | CANDIDATE closed by prerequisite 70058 | 70058 playable or test grant; live: which of scenes 3 / 4 the report plays |
| 65632 65967 67061 66665 66667 66669 65894 65896 | HELD, spec only (no definition) | instance-duty, GC state, relic chain |
Potential after owner decision: 2 now-servable (66406 66515), 4 with the 70058 grant; none unlocks a duty until S1 exists.

## Checks run (2026-12-12)
- `git apply --check` from the repo root on FINAL/gap-unlock-2.patch: OK; applied in a fresh scratch git repo outside the project (8 files).
- `check_gap_unlock_2.py --repo-root D:/Download/remake` from the scratch copy: **0 errors, 0 warnings, 20 quests, 4 candidates** (includes selection re-derivation and byte-identical regeneration at HEAD, so the data is current).
- Codex alternative applied in a separate scratch repo and diffed file by file (result above). Codex verify.py not executed (it reads an old commit; static reading only).
- Not run: run-suites, game, servers, check_enemy_names.py (no monsters).

## Conflicts with other lanes
- 66925: side-shroud also defines it (data/original-client/quests/e27-side-shroud/66925.json, marked blocked there). Different folders, no apply conflict; merge at most one definition (side-shroud REVIEW says the same). Prefer this lane's: it carries the unlock facts and checker.
- 66236 66238 67096 (open-chocobo, gap-order-1/3/6), 66751 (gap-data-2), 66572 (gap-data-1) are recorded as covered and are not defined here.
- No other register lists 66406 66515 66947 (bare-id scan of all register.json / READY.md).
