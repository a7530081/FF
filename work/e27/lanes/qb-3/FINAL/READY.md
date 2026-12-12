# READY: lane qb-3

Date 2026-12-12. Base HEAD cd242cec. Written only inside work/e27/lanes/qb-3/. No game, server or suite was run.

## Verdict
**ready-data-only**. The data is inert, new files only, and every battle is closed. After merging, no quest or battle becomes playable.

## Version chosen
Ours. `work/codex/takeover2/qb-3/` does not exist. I also grepped `work/codex/takeover2/` (including its wave2, wave3 and waves45 folders) and `work/codex/wave*` for `qb-N`, `e27_1` and `qb_e27`, with no hit. There is no Codex alternative. I did not search other Codex folders.

The files written by this patch are byte-identical (cmp, core.autocrlf=false) to those of the reviewed `../qb-3-quest-battles.patch`. The patch was regenerated from a clean scratch apply with `--full-index`. I also reran the lane generator against the current HEAD inputs into scratch, and its data files are identical to the patch data. REVIEW.md had no must-fix items. Its nits are handled below as integrator notes.

## Patch
`FINAL/qb-3.patch` (`FINAL/register.json` is a convenience copy of the register inside the patch), sha256 59c5471fc3d1d5d164bda8c3212822787cf977fc743e22a87f13401a4d6761b3. `git apply --check` from the repo root at cd242cec: rc 0. 26 new files, 0 edits:
- `data/original-client/quest-battles/e27-3/qb-<id>.json x24`
- `data/original-client/quest-battles/e27-3/register.json`
- `tools/quest-battles-e27/check_qb_e27_3.py`

Battles: QB52-QB75. 24 battles, all closed. 346 enemy rows: 0 bound, 322 candidate, 24 open. The open rows are 16 QB53 params that are not TC Level rows and 8 QB72 rows with REF BNpcName 0. 88 ally/other rows.

## Switch
The lane data has no switch of its own. Nothing reads `quest-battles/e27-3/`. At HEAD the readers are `Quests.Checks` (top-level numeric `*.json` only), `QuestBattleInstanceHost.FileWaves` (`<id>.json`) and `QuestBattleInstanceDef.Load` (`instance-bindings.json` only). I re-checked them at cd242cec, and none recurses into subfolders. Serving a battle needs `OF_QUEST_BATTLE=instance` (default off) plus `OF_DUTY=1`. The test token `OF_QB_WIRE names=candidate` spawns candidate names, and each spawn is logged `QB NAME UNBOUND`.

## Hooks the integrator must add
- To merge inert: none. Apply the patch.
- To make a battle servable, convert it into one `battles[]` entry of `data/original-client/quest-battles/instance-bindings.json`. That is the only table the host reads; the switch is `OF_QUEST_BATTLE=instance`. The loader requires `start.position`, so a battle whose start is OPEN (no PopRange row) cannot be converted until L-2 or a labelled INFERRED choice. The shape is the existing QB37 entry: questBattleId, questId, territoryTypeId, cfc, hostTerritoryId, levelSync, timeLimitMin, start{levelRow,position,yaw}, promptSeq, battleSeq, promptActors, promptTargets, and enemies[{param, levelRow, bnpcBaseId, position, yaw, wave, boss, bnpcNameId:null, candidate:{bnpcNameId,name}, status}].
  - Lane mapping: **Field mismatch** (same as qb-2). Candidate id in `enemies[].bnpcNameId`, text `displayNameTC`. Move both to `candidate:{bnpcNameId,name}` and set `bnpcNameId: null`. Position/yaw are on the row (`position`, `yaw`). The start is not chosen (`territories[0].startCandidates`). Choose one INFERRED row or wait for L-2. The lane generator `build_qb_e27_3.py` and `make_patch.py` stay in the lane folder and are not in the patch.
- After any conversion, run `tools/job_audit/check_enemy_names.py`. Check the displayed name in the client when presentation changes (AGENTS.md).
- After merging, run the checkers from the repo root (python = work/original-client-study/venv/Scripts/python.exe -I -B -X utf8). The commands are in the Checks section.
  - Integrator command(s) in the main tree: `tools/quest-battles-e27/check_qb_e27_3.py` then `--selftest`

## Battles and what each still needs
Every battle below needs the same four things before it becomes servable:
1. **L-1:** the prompt actor and the Yes return shape.
2. **L-5 nameplate, or an LGB BNPC-instance placement record:** this promotes `candidate` to `bound`. `open` rows also need a name source first.
3. **L-3:** the sequence after the win.
4. **Conversion into `instance-bindings.json`.**

The start column below shows where **L-2** is also needed. `[in playable.json]` means the quest is already listed there; this lane does not change that.

| QB | territory | quests (name verbatim from data/story) | enemies candidate/open | start | notes |
|---|---|---|---|---|---|
| QB52 | 287 | 65995 固執的夾擊戰術 | 20/0 | 3 PopRange rows: which one OPEN (L-2) | also in qb-3 (canonical) and qb-2 (boundary copy); copies identical |
| QB53 | 288 | 65997 巴術最高級命題的證明 | 0/16 | no PopRange row: start OPEN (L-2) | - |
| QB54 | 289 | 65627 風之試煉; 65683 風之試煉 | 5/0 | 1 PopRange row | - |
| QB55 | 290 | 65592 命運的長槍 | 8/0 | 1 PopRange row | - |
| QB56 | 291 | 65976 心為森所惑 | 11/0 | no PopRange row: start OPEN (L-2) | - |
| QB57 | 303 | 66260 克拉克希奧的決心 | 11/0 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB58 | 306 | 66318 小阿拉米格的大麻煩 | 16/0 | 1 PopRange row | - |
| QB59 | 307 | 66347 憤怒的風車看守人 [in playable.json] | 4/0 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB60 | 301 | 66448 異端審問 | 10/0 | 6 PopRange rows: which one OPEN (L-2) | - |
| QB61 | 302 | 66477 對抗巨龍的歷史 | 10/0 | 1 PopRange row | - |
| QB62 | 304 | 66519 重振旗鼓 | 17/0 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB63 | 308 | 66540 奪取魔導裝甲 | 9/0 | 1 PopRange row | - |
| QB64 | 309 | 66541 魔導兵器所見之夢 | 4/0 | 1 PopRange row | - |
| QB65 | 305 | 66057 逃離中央堡 | 21/0 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB66 | 310 | 66585 責任與使命 | 22/0 | 1 PopRange row | - |
| QB67 | 311 | 66590 頂級戰士 | 52/0 | 1 PopRange row | - |
| QB68 | 312 | 66595 各懷異心 [in playable.json] | 5/0 | no PopRange row: start OPEN (L-2) | - |
| QB69 | 313 | 66596 高舉騎士的聖劍 | 16/0 | 5 PopRange rows: which one OPEN (L-2) | - |
| QB70 | 314 | 66597 亡國的雷鳴 | 10/0 | no PopRange row: start OPEN (L-2) | - |
| QB71 | 315 | 66602 廢王的回歸 | 6/0 | 1 PopRange row | - |
| QB72 | 316 | 66608 蒼天之龍騎士 [in playable.json] | 0/8 | no PopRange row: start OPEN (L-2) | - |
| QB73 | 317 | 66612 勸誘的迷霧，陰沉的門扉 | 38/0 | no PopRange row: start OPEN (L-2) | - |
| QB74 | 318 | 66614 黑魔的引導，法師的真實 | 7/0 | 1 PopRange row | - |
| QB75 | 319 | 66615 偉人的後繼者 | 20/0 | no PopRange row: start OPEN (L-2) | - |

Playable after integration: **0** battles and 0 quests. Not one enemy row is bound, and the host refuses `quest-battle-enemies-unbound` without a test token.

## Checks I ran (scratch: the four FINAL patches applied to an empty git repo, core.autocrlf=false; sheets read-only through work/quest-data/common.py)
- `git apply --check work/e27/lanes/qb-3/FINAL/qb-3.patch` from the repo root: rc 0.
- Fresh apply of the FINAL patch versus apply of the original lane patch: 0 differences (cmp; the first apply ran under the global core.autocrlf=true and produced CRLF files, and the checkers passed on those too).
- I reran the generator against current-HEAD repo inputs (read-only) into scratch. Every data file and register.json is identical to the patch content, so the lane is not stale against commit 3f535ad8.
- check_qb_e27_3.py --dir <fresh FINAL apply> --project repo (sheets): 0 issues, rc 0.
- --offline: 0 issues, rc 0.
- --selftest: ok, every mutation caught.
- negative: displayNameTC of QB60 INIT_POP_1_EXC_01 changed in a scratch copy (closes the review nit that selftest never touches the sheet gate): rc 1, "displayNameTC '神殿騎士團重騎兵X' != BNpcName 2076".
- A side-by-side diff against main `instance-bindings.json` and the duplicate copies (see Conflicts).
- I read the host gate: `AllBound = status == bound && bnpcNameId > 0`, and candidates need `candidate.bnpcNameId > 0` with a name.
- Not run: the .NET suites, `check_enemy_names.py` (it writes a report into the main tree, and no row is bound), the game and any server.

## Conflicts with other lanes and main
- Duplicates: QB52 is also in qb-2 as a boundary copy. **qb-3 owns QB52.** The copies agree: territory 287, CFC 347, sync 24, the same 20 enemy rows, and qb-2's start 4323244 is the first of this lane's 3 candidates.
- Main tree: None of QB52-QB75 is in main `instance-bindings.json`.
- Other lanes: no other lane defines these battles. No other lane patch adds a file under `data/original-client/quest-battles/`.
  - A wider scan looked at keys containing `battle`, `QBnn` strings, and `questBattleId` in stage/FINAL quest files. It found only quest-side references, which are dependents and not battle definitions: gap-data-2 and gap-data-4 (QB57), gap-data-6 (QB62), job-DRG (QB72), job-MNK (QB70, QB71), job-PLD (QB68, QB69), job-SCH (QB52, QB53), job-BLM (QB73, QB74).
  - I ignored count-valued keys in c5-dt-optional, c5-sb-jobs and c5-shb-optional, which are not QB ids.
- Schema and tool drift across qb-1..4: battle files use four different shapes (`open:true` means closed in qb-2), and the tools sit in three folders. Normalise them during the conversion step only; the lane files themselves are not consumed.
