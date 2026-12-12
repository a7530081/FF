# doh-LTW FINAL / READY (2026-12-12, HEAD 5e744f74)

**Verdict: ready-data-only** (inert; `register.quests` is empty on purpose, every quest is gated).
**Codex version:** none (no work/codex/takeover2/doh-LTW).
**Patch:** `FINAL/doh-LTW.patch` (sha256 prefix 3fc82fb2fe2daa5c), regenerated against HEAD; identical to the reviewed patch except real `index` hashes. No must-fix item existed, so nothing changed. Env knobs for the tools: E27_LTW_ROOT, E27_LTW_REG_DIR, E27_FFXIV_ROOT (no hard-coded path).

## Files the patch adds (14)
- `data/original-client/quests/e27-doh-LTW/register.json` (inert) + definitions 65724 65641 65745 65642 65671 65587 65597 65599 65600
- `tools/e27-doh-ltw/_common.py`, `build_register.py`, `check_doh_ltw.py`, `test_check_doh_ltw.py` (9 tests)
`FINAL/register.json` = copy of the shipped register.

## Hooks the integrator must add: none. Switch: none (hand-over quests additionally depend on the existing `OF_QUEST_ALLOW_HANDOVER=1`).

## Would make playable
- From this patch: 0 (`quests` empty). Gates on every quest: `scene-map-missing`, `class-12-not-modelled`, `hand-over-flag-default-off`; hand-over quests add `item-not-obtainable-in-front`.
- Candidates once gates are cleared: 65724 (guild join), 65641 (talk, needs 65724) = 2 talk-only; 65745/65642/65671 need bag-item hand-over + crafting; 65587/65597/65599/65600 need inspect-then-hand-over. Blocked outright: 65672, 65673, 65601, 65602.
- Live measurement still needed: NpcTrade with a bought/crafted bag item and HQ/count enforcement, 查看 trade return, how the client unlocks class 12, which NPC takes which item in 65601.

## Checks run (venv python -I -B -X utf8, repo as data root, lane files from scratch)
- `git apply --check` from repo root OK; real apply into empty scratch git dir OK.
- `check_doh_ltw.py` with sheets (E27_LTW_ROOT=repo, E27_LTW_REG_DIR=scratch lane folder, E27_FFXIV_ROOT=TC install): issues 0 (defined 9, blocked 4, registered 0, beyond50 9; names/RecipeLookup/rebuild/Codex samples).
- `unittest` 9 tests OK.
- My spot-check closes the review's open point: 蘭德爾 1000352, 艾馬 1000542, 卡米蘭 1000170 and 5 NPCs in total == ENpcResident; 55 Item ids == Item sheet name, the 7 remaining pairs (給蓋娃的信, 皇都商人, 樣品靴, 裝錢的皮包, 裝有上繳金的皮袋, 威羅迪納灰熊的粗皮, ...) are EventItem rows and equal the EventItem sheet; 鞣革 5275 present; 0 mismatch.
- No client, server, .NET run.

## Conflicts with other lanes (same ids)
- adapt-crafting-gathering stage1.json: 65724, 65641, 65745, 65642, 65671 as stage-1 data (separate folder, no file collision).
- side-shroud `inventory.json` lists 65641 and 65724 (listing only).
- doh-GSM `recipes-gsm.json` repeats LTW rows 302 and 322 (same sheet rows).
