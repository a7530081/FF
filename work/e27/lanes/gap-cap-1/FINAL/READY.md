# gap-cap-1 READY

**Verdict: ready-data-only** (inert held records; nothing opens until the closed tokens are served and measured live).
**Version chosen:** ours (no Codex takeover2 version exists for this lane). No must-fix items in REVIEW.md ("integrate, no required fixes"); none applied. The patch is new files only, so it is byte-identical to the lane patch and still applies to HEAD 39ef0c3f (git apply --check rc 0, 2026-12-12).
**Patch:** `FINAL/gap-cap-1.patch` sha256 5bdd68e7e672ba8c2e552f9b682ecb0751f5fa47d960cd68a66a9a21a8423668. `FINAL/register.json` = copy of the one inside the patch (`register: []`).

## Files the patch adds (15, all under data/original-client/quests/e27-gap-cap-1/)
12 quest files: 65618 65770 65879 65915 65954 66055 66255 66336 66368 66537 66895 69406 (each a definitions-e25d record, unchanged steps, plus an `e27gc1` evidence block), `register.json`, `build_gap_cap_1.py`, `check_gap_cap_1.py`.

## Hooks the integrator must add
None. Nothing reads the folder (grep of src/tests/tools: no recursive enumeration of data/original-client/quests). Drop the extra `e27gc1` key from a quest file if the loader later rejects unknown keys.
## Switch name
None for the data. When a quest is later registered: hand-over quests (65915 66255 66336 66368 66537 69406) also need OF_QUEST_ALLOW_HANDOVER=1.

## Quests it would make playable (now: 0)
All 12 stay closed. Needed capability (closed token) and the live measurement still missing:
| quest | closed tokens | still needed |
|---|---|---|
| 65618 賢人穆恩布瑞達 | eobj-interact | EObj 2004661 click, scene 3 |
| 65770 師與徒 | eobj-interact quest-battle | QB 100 prompt, wait point seq 5 |
| 65879 凶猛火神伊弗利特 | eobj-interact instance-duty quest-battle | 10 order-dp interactions, CFC 56 / QB 45 entry |
| 65915 潛入牧場的黑影 | eobj-interact (hand-over via switch) | scene 5/94 trade question; NOTE trial/65915.json already exists at HEAD (OF_QUEST_TRIAL, Tier A) so it is testable today through the trial route |
| 65954 交錯的思緒 | eobj-interact event-enemies | spawn trigger, kill count, BNpcBase-name link |
| 66055 暴虐風神迦樓羅 | instance-duty | CFC 58 entry/clear |
| 66255 陌生人 | eobj-interact event-enemies | kills, 3 order-dp scenes |
| 66336 白百合的秘密 | eobj-interact(?) hand-over | what the eobj token means here (OPEN) |
| 66368 布雷福洛克斯的乳酪 | instance-duty hand-over | CFC 8 entry/clear |
| 66537 帝國頻道阻塞干擾 | eobj-interact event-enemies | 10 order-dp scenes, kills |
| 66895 超越之力與不滅之人 | eobj-interact event-enemies | 10 order-dp scenes, 15 enemy rows |
| 69406 最後的偏屬性水晶 | eobj-interact event-enemies | kill count, name link |
Potential once capabilities exist and measured: 12 (data-complete: 65770, 66055, 66368). Playable after integration now: 0.

## Checks run (2026-12-12, patch applied in a scratch repo outside the project)
- `git apply --check` from repo root: rc 0.
- `check_gap_cap_1.py --repo-root D:/Download/remake`: 0 errors, 12 quests (sheets re-read, negative-tested by the lane with 8 mutations).
- Independent spot check (own script, Quest / ENpcResident / BNpcName sheets): 12 quest names, 40 NPC ids, 15 BNpcName ids: 0 mismatches.
- Not run: run-suites, game, servers, check_enemy_names.py.

## Conflicts with other lanes defining the same ids
- Exact duplicate definitions in gap-cap-4's ORIGINAL patch for 65879 65915 65954 66055 66895: resolved in gap-cap-4 FINAL (it ships none of them; this lane owns them).
- No other e27-*/<id>.json for the 12 ids in any lane patch or takeover2 patch; no id in any scanned register.json `register` list.
- 65915 also exists as trial/65915.json at HEAD (different mechanism, OF_QUEST_TRIAL). 65798/65993-type held mentions in class-GLA/gap-order-1 do not touch these ids.
- 65879/66255 (msq-a/b), 65618/65954 (msq2x-24-25), 65770 (qb-4), 66055/66368 (duty-1) are only mentioned there, no definition; a later definition from those lanes would duplicate.
