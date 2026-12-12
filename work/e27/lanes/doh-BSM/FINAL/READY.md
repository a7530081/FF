# doh-BSM FINAL (HEAD f61df076)

Verdict: **ready-data-only** (35 inert files; register empty; engineering checks only)

Version chosen: **ours** (no work/codex/takeover2/doh-BSM). Changes vs the lane patch: none in content; regenerated against HEAD f61df076 (new files only). REVIEW.md verdict was `integrate` with one note (env vars when the tools run outside the repo / install missing): recorded below, no code change needed.
- 鍛造師 vs 鍛鐵匠: KEEP ours (local ClassJob row 9 = 鍛造師).
- Codex pack comparison (7 ok, 1 mismatch HQ, 2 gap, 4 open) was re-run by the checker (`codex` check = a fresh comparison), not taken from Codex's pass counts.

## Files the patch adds (FINAL/doh-BSM.patch, sha256 342fa68051dd509eddca4f147a16f9acd974d030d0382494ff689ca347bceaba; 35 new files)
- data/original-client/quests/e27-doh-BSM/{65721,65827..65838}.json (13 closed definitions), scenes/{same 13 ids}.json, register.json (register = []; eligibleIfIntegratorAccepts 65721, 65827), requirements.json, codex-compare.json
- tools/e27-doh-bsm/{doh_bsm_common,gen_inputs,build_doh_bsm,codex_compare,check_doh_bsm,test_doh_bsm}.py
register.json is inside the patch; no separate HOOKS.md. Lane-only: stage/.
Tool environment: E27_BSM_ROOT (repo root, if the tools are not inside it), E27_BSM_DATA (e27-doh-BSM folder), E27_BSM_INSTALL (default read-only install path; 4 tests skip when it is missing). gen_inputs.py runs the repo's own e25 builder via subprocess in a scratch dir (only process call).

## Hooks the integrator must add: none. Switch: none (every e27.enabled/registered/live is false; nothing loads the folder).

## Makes playable: 0 quests.
Chain 65721 如何加入鍛造師行會 (Lv1, guild join) and 65827..65838 (Lv1-50; 65828-65833, 65835-65837 hand real inventory items over, 65833+ HQ, 65832 and 65838 need melded materia, 65834 and 65838 are order-dp blocked) plus 67543 (蒼天, not authored). Two are the only quests needing served capabilities alone: 65721 (guild-join) and 65827 (talk only, reward 風化橫頭錘). They are candidates for the guild-join + intro pair in adapt-crafting-gathering HOOKS A-reg (BSM 65721 / 65827) after its A1/A2; but with no BSM class state (no B1), completing them only hands out rewards. Integrator decision, not done here. Everything else needs HOOKS B2 (inventory hand-over, NpcTrade carrier M2 live), B4 (crafting with HQ and materia), B5, plus live answers to the questions in STATUS.md (materia args `16, 2`, whether the first 65837 hand-over consumes items).

## Checks run (scratch only; main tree untouched)
- `git apply --check --whitespace=error-all` from the repo root: OK. Real apply into an empty scratch git repo: OK.
- check_doh_bsm.py (E27_BSM_ROOT=repo, E27_BSM_DATA=applied folder): issues 0, notes 0, sheetChecked True (names, NPC placements, Lua item decode, recipes, codex comparison, register rebuild).
- unittest discover in the applied copy: 17 tests OK (sheets available, none skipped).
- Own spot check vs the installed Item sheet (names verbatim, same as the definitions): 5056 青銅錠, 2341 青銅橫頭錘, 5091 青銅鉚釘, 1605 青銅騎兵劍, 1753 青銅刺柄雙刃斧, 2344 黑鐵橫頭錘, 5058 白鋼錠, 2551 黑鐵陸行鳥手斧, 1778 白鋼長刃斧, 2350 革柄白鋼鳥嘴錘, 1723 鈷鐵指虎, 1796 海盜巨斧, 1659 鈷鐵賽施爾長刀, 1663 鈷鐵翼劍.
- Not run: .NET, any game/server, run-suites.

## Conflicts with other lanes
No shared file path (35 unique, rechecked after sibling FINAL folders landed). No other lane ships definition files for these ids, but adapt-crafting-gathering's stage1.json also lists 65721, 65827, 65828, 65829, 65830; side-lanoscea lists 65721 as owned by doh-BSM; adapt-crafting-gathering HOOKS lists BSM 65721 / 65827 as a candidate pair. The recipe data here (e.g. BSM recipe 1/11/5) overlaps conceptually with adapt-crafting-gathering's `doh-stage1/stage1.json` (shared ClassJob 9 -> CraftType 1 mapping); both derive from the same sheets, no file collision.

## Integration order and dependencies (WAVE2-SUMMARY.md section 2 group 4 and 7; adapt-crafting-gathering FINAL)
- Group 4 order: sys-crafting, sys-gathering, then the doh-* lanes. WAVE2's hold "merge data only, register nothing until the producer-class model is decided" is lifted by the owner decision (crafting/gathering as in the original, server judges) and the adapt-crafting-gathering lane (HOOKS A1/A2 give ClassJobIds 8-18 and the 11 CategoryJobs; B1-B5 stay blocked, switch OF_DOH). Until A1/A2 exist, any combat class could take these quests, so keep `register` empty.
- Group 7 (open-materia) comes before any quest here that carries melded materia (BSM 65832/65838, ARM 65814/65820; the meld field decides the materia parameters).
- adapt-crafting-gathering `data/original-client/systems/doh-stage1/stage1.json` (new file, different path) re-derives the Lv1/5/10 hand-over requirements for the same quests: BSM 65721, 65827, 65828, 65829, 65830. Compared item id / count / filter with this lane's requirements: 65828 5056 x1 NQ_OR_HQ, 65829 2341 x3 NQ_AND_HQ (three slots of 1 here), 65830 5091 x12 NQ_OR_HQ are identical in item, count and filter; 65721 guild-join and 65827 talk (classJobParam 9) have no items in both. No mismatch.
