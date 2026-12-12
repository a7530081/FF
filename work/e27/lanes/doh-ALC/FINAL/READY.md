# doh-ALC FINAL (HEAD f61df076)

Verdict: **ready-data-only** (14 inert files; all 13 quests stay closed; engineering checks only)

Version chosen: **Codex's alc_lib.py fix merged into ours** (work/codex/takeover2/doh-ALC). Per-fix decisions:
1. Hard-coded install paths in alc_lib.py (our REVIEW fix 1): TAKE Codex. It removes the absolute `D:/Download/FINAL...` defaults and requires env E27_EXD and E27_SCHEMA with a clear ValueError when missing. Verified: ASSETS/SCHEMA are only used inside `table()`, so the local assignment is safe; running with the env unset fails with that message; with the env set the checker and tests pass.
2. Codex's claim "only alc_lib.py differs from the lane patch, other 13 files unchanged": VERIFIED (diff of the two applied trees after LF normalisation shows only alc_lib.py). My regenerated patch is byte-identical to Codex's (sha256 d43143455072948662b3b93e0cada5f1a4901d9f34c4fb4910d5558e7ba6b9fc).
3. Codex's hold "registration pending the owner's production crafting model": SUPERSEDED, not needed. The owner decided crafting/gathering as in the original, and the register is empty anyway; the files are inert.
4. Our REVIEW fix 2 (rerun the checker, expect 100/0): DONE, 100 checks, 0 failures (Codex had not rerun it).

## Files the patch adds (FINAL/doh-ALC.patch, sha256 d43143455072948662b3b93e0cada5f1a4901d9f34c4fb4910d5558e7ba6b9fc; 14 new files)
- data/original-client/quests/e27-doh-ALC/{65726,66111,66113,66114,66116,66119,66184,66185}.json (closed definitions), register.json (register = []), alc-requirements.json
- tools/e27/doh_alc/{alc_lib,build_doh_alc,check_doh_alc,test_check_doh_alc}.py
register.json is inside the patch; no separate HOOKS.md.
Run command (one line, env required with Codex's version; bare run raises ValueError): `E27_EXD="D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd" E27_SCHEMA="D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema" work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/e27/doh_alc/check_doh_alc.py --codex` (after integration; STATUS.md's bare rerun instruction is outdated).
Tool environment: E27_EXD (= D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd) and E27_SCHEMA (= .../FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema) must be set to run the checker with sheets; tests also take E27_ROOT / E27_DATA.

## Hooks the integrator must add: none. Switch: none (closed tag `doh-class-alc` is outside FrontServedCapabilities, so even a loaded copy is never offered).

## Makes playable: 0 quests.
The 13 ALC quests (65726 如何加入鍊金術師行會 Lv1 .. 66186 一瞬間的奇蹟 Lv50; 5 have no definition) need: an ALC class in the rules (QuestCatalog.ClassJobIds, QuestRules.CategoryJobs; adapt-crafting-gathering HOOKS A1/A2 cover the ids and category), class unlock by guild join / equipping the tool (HOOKS B1, live gear-change packet capture), real-inventory hand-over with HQ and quantity (HOOKS B2 + NpcTrade answer carrier M2, live), crafting and gathering (HOOKS B4/B5, formulas). Only 65726 and 66111 need no item, but both depend on class state (65726 ClassJobUnlock 0 and an IsQuestAcceptQualified branch; 66111 class change by equip), so registering them earlier would only hand out rewards. That registration choice belongs to the integrator after adapt-crafting-gathering A1/A2; not done here.

## Checks run (scratch only; main tree untouched)
- `git apply --check --whitespace=error-all` from the repo root: OK. Real apply into an empty scratch git repo: OK.
- check_doh_alc.py --root repo --data <applied copy> --codex (env set): checks 100, failures 0, registered []. Without sheets: 91, 0.
- unittest discover in the applied copy (E27_ROOT=repo, E27_DATA=applied folder): 9 tests OK.
- Spot check vs installed sheets, own read (alc_lib.table): Item 5487 蒸餾水, 4564 解毒藥, 5515 蜂蠟, 5522 泡鹼, 4575 失明毒藥, 4599 剛力之妙藥, 4607 智力之秘藥, 2467 風化蒸餾器, 4597 智力之藥, 4595 巧力之藥, 1987 綠葉紫檀幻杖, 2149 雕花硬革魔導書; ENpcResident 1002299 塞文利安, 1002281 迪特里希, 1004418 艾絲米奈特, 1003926 阿爾達拉, 1003927 瓦・布莉亞; Quest 65726/66111/66113/66119/66186 names. All equal to the definitions (note the sheet spells 秘 in 智力之秘藥).
- Review items otherwise as in REVIEW.md: new files only, register empty, no network/process code, 9 tests with negative cases (tampered name, quantity, closed tag removed, forced registration).
- Not run: .NET, any game/server, run-suites.

## Conflicts with other lanes
No shared file path with any other lane patch or FINAL patch (all 14 paths unique, rechecked after sibling FINAL folders landed). Quest ids: no other lane ships definition files for them, but adapt-crafting-gathering's stage1.json also lists 65726, 66111, 66113, 66114, 66116 (guild-join, talk, three hand-overs). adapt-crafting-gathering HOOKS lists ALC 65726 / 66111 as a candidate guild-join + intro pair using these definitions (consistent; needs its A1/A2, and class unlock B1 for real effect). It defines `ClassJob` ids only in hook text, no id collision with `ALC_CLASSJOB 14` here.

## Integration order and dependencies (WAVE2-SUMMARY.md section 2 group 4 and 7; adapt-crafting-gathering FINAL)
- Group 4 order: sys-crafting, sys-gathering, then the doh-* lanes. WAVE2's hold "merge data only, register nothing until the producer-class model is decided" is lifted by the owner decision (crafting/gathering as in the original, server judges) and the adapt-crafting-gathering lane (HOOKS A1/A2 give ClassJobIds 8-18 and the 11 CategoryJobs; B1-B5 stay blocked, switch OF_DOH). Until A1/A2 exist, any combat class could take these quests, so keep `register` empty.
- Group 7 (open-materia) comes before any quest here that carries melded materia (BSM 65832/65838, ARM 65814/65820; the meld field decides the materia parameters).
- adapt-crafting-gathering `data/original-client/systems/doh-stage1/stage1.json` (new file, different path) re-derives the Lv1/5/10 hand-over requirements for the same quests: ALC 65726, 66111, 66113, 66114, 66116. Compared item id / count / filter with this lane's requirements: 66113 5487 x1 NQ_OR_HQ, 66114 4564 x3 NQ_OR_HQ, 66116 5515 x12 NQ_OR_HQ are identical; 65726 guild-join and 66111 talk (classJobParam 14) have no items in both. No mismatch.
