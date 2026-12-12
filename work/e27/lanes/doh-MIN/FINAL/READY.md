# doh-MIN FINAL / READY (2026-12-12, HEAD 5e744f74)

**Verdict: ready** (data-only patch, but it carries 2 registrable quests; 12 are held with unserved capability names).
**Codex version:** none (no work/codex/takeover2/doh-MIN).
**Patch:** `FINAL/doh-MIN.patch` (sha256 prefix ae30dda9d4bd58e7), regenerated against HEAD.
**Fix applied (review minor note):** `check_doh_min.py` no longer hard-codes the install: `TABLES` honours env `E27_TC_TABLES` (exd folder) or `E27_TC` (install root); the owner's install stays as fallback. With a bad path the checker reports "sheet checks SKIPPED" instead of failing.

## Files the patch adds (17, all under data/original-client/quests/e27-doh-MIN/)
`register.json`, `<id>.json` x14 (65728 66133 66135 66136 66138 66139 66140 66141 66142 66179 66180 66181 66182 67616), `check_doh_min.py`, `test_check_doh_min.py` (10 tests). `FINAL/register.json` = shipped register; merge notes in `HOOKS.md`.

## Hooks the integrator must add: see HOOKS.md. Switch: none (nothing reads the folder; hand-over also needs the existing OF_QUEST_ALLOW_HANDOVER=1 for the blocked ones, which stay blocked anyway).

## Would make playable
- 2 after registration: 65728 如何加入採掘師行會 (guild-join), 66133 採掘師阿達爾博塔女士 (talk/report). Needs: scene maps (no `scenes/<id>.json` shipped, `sceneMapFile: null`), MIN class model in `ClassJobIds`/`CategoryJobs` (add 採掘師 -> MIN = 16, adapt-crafting-gathering HOOKS A1/A2), and live measurement: what grants ClassJob 16 (65728 ClassJobUnlock = 0, ClassJob.UnlockQuest = 0), join answer carrier, 66133 reward scene incl. 風化十字鎬.
- 12 held: 66135-66182 + 67616 need gather-node + inventory-item hand-over/count todo (bag-item NpcTrade, node packet, tool, Lv1 vs GatheringLevel 5 all OPEN).

## Checks run (scratch overlay outside the repo with copies of ClientQuests.cs, event_flow.py, the 14 story records/scenes, items.json, town_schemas)
- `git apply --check` repo root OK; real apply in empty scratch git dir OK.
- `check_doh_min.py` default, with E27_TC, with a bad E27_TC_TABLES: `servable quests: [65728, 66133]`, errors 0 (bad path -> sheets skipped note, still 0 errors).
- `unittest` 10 tests OK (E27_ROOT=scratch overlay).
- Spot-check: 14 quest names == data/story; 64 item pairs == Item sheet (0 mismatch); NPCs 琳內特 1002282, 阿達爾博塔 1002298, 迪普・卡尼恩 1003909 and 2 more == ENpcResident (0 bad).
- No client, server, .NET run.

## Conflicts with other lanes (same ids)
- adapt-crafting-gathering HOOKS A-reg registers 65728 and 66133 from THIS lane's register.json (intended consumer, not a clash); its stage1.json also holds 65728, 66133, 66135, 66136, 66138 as data (separate folder). Register each id once.
- c5-hw-jobs lists 67616 新的開始 (MIN) in its coverage tables (listing only).
