# doh-FSH READY (2026-12-12, HEAD 147766fd)

**Verdict: ready** (same convention as doh-MIN: data-only patch that carries 2 registrable definitions + scene maps, 11 held; inert until the integrator hand-merges two entries into playable.json; not claimed playable before a live check).

## Version chosen
Codex takeover2 base used: yes, merged. Per fix:
- `fsh_data.py` table paths: MERGED. Codex made `E27_EXD`/`E27_SCHEMA` mandatory; FINAL keeps the env override but falls back to the documented read-only install-folder defaults (blank = default) through a new `sheet_dirs()`.
- test skip: MERGED. Codex skipped sheet tests unless both env dirs exist (so unconfigured runs skipped silently); FINAL skips only when the resolved dirs (env or default) do not exist, and imports `fsh_data` for that.
- `if __name__ == "__main__"` guard around `gen_register.py` (importing it no longer reads sheets or overwrites `register.json`): TAKEN from Codex (AST-equal body).
- REVIEW fix 1 (old loose lane scripts shown as git D): already resolved, `git status --short work/e27/lanes/doh-FSH` shows no deleted tracked file now; the canonical copies are inside the patch.
- REVIEW fix 3 (scene maps hand-built): checked, not regenerated. In scratch, `work/lane-scenes/scene_mapper.map_quest` on records from `work/quest-data build_record` gives for 66643: offer slot seq 0 NPC 1000859 head scene 0 (structure), reward slot seq 255 NPC 1000857 head scene 2 (structure); for 66670: one slot, head scene 0 (order-dp). The hand-built maps have the same heads and scene numbers (66643: 0 offer, 2 reward; 66670: 0). The label stays INFERRED (mapper output is not client truth). Shape check against the live precedent `data/original-client/quests/scenes/65719.json` (guild join, in the repo): same schema, `stepType guild-join-dialogue`, `confidence join`, headScene 0, one `talk` scene, same `returns` shape (`select{if 0 <= GetClassLevel(CLASS_JOB_x) then result 7 else false}`), same readiness (mappedForPlay true, no order-dp-only step); the only difference is basis `join:single-scene` (no speaker-name join: the Lua speaker NNMULIKA has no name row) instead of `join:speaker-name`. That is why the count stays 2; the mapper's own `order-dp` for 66670 is the offer-slot reading of the same scene 0, not a different scene.

## Files the patch adds (11) - `FINAL/doh-FSH.patch`
`data/original-client/quests/e27-doh-FSH/`: `66670.json`, `66643.json`, `scenes/66670.json`, `scenes/66643.json`, `register.json`, `fsh-data.json`, `fsh_data.py`, `gen_definitions.py`, `gen_register.py`, `check_doh_fsh.py`, `test_check_doh_fsh.py`.

## Hooks / switch
- Hooks the integrator must add: merge the `quest` objects of `66670.json` and `66643.json` into `data/original-client/quests/playable.json` and copy `scenes/66670.json`, `scenes/66643.json` to `data/original-client/quests/scenes/` (steps in `register.json` integration.merge). New group name `class:FSH` (whether any reader switches on `group` is OPEN: `QuestCatalog.LoadCore` was never run on it). No code hook is required for these two.
- Switch: none (no new OF_* switch). `OF_QUEST_ALLOW_HANDOVER` is not needed for 66670/66643 (no hand-over).
- TRIPWIRE: `check_doh_fsh.py` greps event_flow.py and ClientQuests.cs and fails on purpose if a fishing system, a served capability or FSH in ClassJobIds appears; regenerate with `gen_register.py` then.

## Quests / items it would make playable, and what each still needs
Playable after integration: **2 candidates, unmeasured** = 66670 如何加入漁師行會 (guild-join; Quest.ClassJobUnlock is 0 so it unlocks no class) and 66643 代理漁頭希希蒲 (accept at 恩・恩姆莉加 1000859, report at 希希蒲 1000857; reward 風化釣竿 2571 x1 + 沙蠶 2585 x99). Needs a live session: does Talk to 1000859 play 66670 scene 0 and does YesNo answer 1 complete it; is 66643 offered, does scene 2 pay the rewards; how the client switches to 漁師 (66643 QuestParam CLASSJOB 18 has no handler, ClassJobIds has no FSH).
Blocked (11): 66644-66654 (fish 羅敏薩鯷魚 4870 x5, 海港鯡 4874 x3, 公主鱒 4930 x1, 海神刀 4882 x5, 暖水鱒 4955 x5, 黑鯰魚 4963 x1, 滿月沙丁魚 4898 x10, 沙鯰魚 5033 x1, 求雨魚 4905 x5, 破雲飛魚 5040 x5, 馬茲拉雅槍魚 4917 x1): real-item-trade, fish-acquisition (no fishing wire; `c5-sys-fishing` lists spots/`questFish` only), no-scene-map, class-category, step-chain / cross-territory for some.

## Checks run (scratch outside the repo; patch really applied in a fresh git repo; sources via `--root <repo>`)
- `check_doh_fsh.py --root <repo>` with sheets: servable [66670, 66643], errors 0; `--no-sheets` same.
- `unittest` 8 tests OK (none skipped) after `git apply` with `E27_ROOT=<repo>`; with `E27_ROOT=<repo>` and a bad `E27_EXD` the result is `OK (skipped=1)`: only the sheet test is skipped, and unittest reports the skip (a skip is not a pass of the sheet checks).
- `git apply --check` from repo root OK; all 11 doh-* FINAL patches applied in sequence in an empty scratch repo: no path collision.
- Spot checks: 13 of 13 quest names verbatim vs data/story; 81 itemNames + 2 definition items equal `items.json` (0 bad); 10 random (seed 27) of the 81 `itemNames` read directly from the Item sheet: 10 of 10 verbatim (硬革便鞋, 棉絨工作手套, 亞拉戈銅幣, ...); plus 羅敏薩鯷魚 4870, 馬茲拉雅槍魚 4917, 風化釣竿 2571 verbatim in an earlier hand-picked read; 66644/66645/66646 trade counts 5/3/1 equal the counts in adapt-crafting-gathering stage1.json.
- Not run: .NET, client, server.

## Conflicts with other lanes
- Path collision: none.
- id overlap: `adapt-crafting-gathering` stage1.json lists 66670/66643 (its A-reg registers exactly these two "from each lane's register.json": take them from here, once) and 66644/5/6 hand-over data (same counts). `c5-sys-fishing` carries the fish list `questFish` for 66644..66654 (data only; it does not define quests). `side-lanoscea` lists 66670/66644/66654 in its register as references only (no definition file); `c5-sb-optional/FINAL/register.json` lists 66643 as `externalPrevious` (a prerequisite of one of its quests, so integrate FSH before relying on that quest). No other register.json defines these quests.
- Hook overlap: none new; FSH is not in ClassJobIds (adapt-crafting-gathering A1 adds 18).
