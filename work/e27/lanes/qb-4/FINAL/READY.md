# READY: lane qb-4

Date 2026-12-12. Base HEAD cd242cec. Written only inside work/e27/lanes/qb-4/. No game, server or suite was run.

## Verdict
**ready-data-only**. The data is inert, new files only, and every battle is closed. After merging, no quest or battle becomes playable.

## Version chosen
Ours. `work/codex/takeover2/qb-4/` does not exist. I also grepped `work/codex/takeover2/` (including its wave2, wave3 and waves45 folders) and `work/codex/wave*` for `qb-N`, `e27_1` and `qb_e27`, with no hit. There is no Codex alternative. I did not search other Codex folders.

The files written by this patch are byte-identical (cmp, core.autocrlf=false) to those of the reviewed `../qb-4.patch`. The patch was regenerated from a clean scratch apply with `--full-index`. I also reran the lane generator against the current HEAD inputs into scratch, and its data files are identical to the patch data. REVIEW.md had no must-fix items. Its nits are handled below as integrator notes.

## Patch
`FINAL/qb-4.patch` (`FINAL/register.json` is a convenience copy of the register inside the patch), sha256 3441b4fcd3592475a0c34b5764b62a9d8beb69db4a5c402b6120df0c9aaaa165. `git apply --check` from the repo root at cd242cec: rc 0. 27 new files, 0 edits:
- `data/original-client/quest-battles/e27-4/qb-<id>.json x24`
- `data/original-client/quest-battles/e27-4/register.json`
- `tools/quest-battles/e27_4/build.py`
- `tools/quest-battles/e27_4/check.py`

Battles: QB76-QB86, QB89-QB101. 24 battles, all closed. 417 enemy rows: 0 bound, 144 candidate, 273 open. 272 of the open rows are QB90-QB101 with no name source at all. 62 allies, 78 other actors.

## Switch
The lane data has no switch of its own. Nothing reads `quest-battles/e27-4/`. At HEAD the readers are `Quests.Checks` (top-level numeric `*.json` only), `QuestBattleInstanceHost.FileWaves` (`<id>.json`) and `QuestBattleInstanceDef.Load` (`instance-bindings.json` only). I re-checked them at cd242cec, and none recurses into subfolders. Serving a battle needs `OF_QUEST_BATTLE=instance` (default off) plus `OF_DUTY=1`. The test token `OF_QB_WIRE names=candidate` spawns candidate names, and each spawn is logged `QB NAME UNBOUND`.

## Hooks the integrator must add
- To merge inert: none. Apply the patch.
- To make a battle servable, convert it into one `battles[]` entry of `data/original-client/quest-battles/instance-bindings.json`. That is the only table the host reads; the switch is `OF_QUEST_BATTLE=instance`. The loader requires `start.position`, so a battle whose start is OPEN (no PopRange row) cannot be converted until L-2 or a labelled INFERRED choice. The shape is the existing QB37 entry: questBattleId, questId, territoryTypeId, cfc, hostTerritoryId, levelSync, timeLimitMin, start{levelRow,position,yaw}, promptSeq, battleSeq, promptActors, promptTargets, and enemies[{param, levelRow, bnpcBaseId, position, yaw, wave, boss, bnpcNameId:null, candidate:{bnpcNameId,name}, status}].
  - Lane mapping: Candidate id `enemies[].name.candidateBnpcNameId`, text `name.candidateTextTC`. `bnpcNameId` is null, matching the host. Position/yaw `placement.levelSheet.position/yaw`.
  **Do not follow `register.json` `mergeNote`.** It says to append `bindingsForInstanceBindingsJson` to `instance-bindings.json`. At HEAD cd242cec that file is `battles[]`. `QuestBattleInstanceDef.Load` (QuestBattleInstanceHost.cs:20-40) calls `GetProperty` on `start.position`, `promptActors` and `enemies`, and on every enemy `position` and `yaw`, so a missing property throws. The 557 flat rows have none of these, and the candidate goes in `candidate:{bnpcNameId,name}`. Convert per battle instead. I left the note unchanged, because `build.py` writes it and the checker compares the register.
- After any conversion, run `tools/job_audit/check_enemy_names.py`. Check the displayed name in the client when presentation changes (AGENTS.md).
- After merging, run the checkers from the repo root (python = work/original-client-study/venv/Scripts/python.exe -I -B -X utf8). The commands are in the Checks section.
  - Integrator command(s) in the main tree: `tools/quest-battles/e27_4/check.py`

## Battles and what each still needs
Every battle below needs the same four things before it becomes servable:
1. **L-1:** the prompt actor and the Yes return shape.
2. **L-5 nameplate, or an LGB BNPC-instance placement record:** this promotes `candidate` to `bound`. `open` rows also need a name source first.
3. **L-3:** the sequence after the win.
4. **Conversion into `instance-bindings.json`.**

The start column below shows where **L-2** is also needed. `[in playable.json]` means the quest is already listed there; this lane does not change that.

| QB | territory | quests (name verbatim from data/story) | enemies candidate/open | start | notes |
|---|---|---|---|---|---|
| QB76 | 320 | 66620 鎮撫的儀式 [in playable.json] | 32/1 | no PopRange row: start OPEN (L-2) | - |
| QB77 | 321 | 66624 罪孽深重的愚者 | 5/0 | no PopRange row: start OPEN (L-2) | - |
| QB78 | 322 | 66626 生命的讚歌 | 14/0 | no PopRange row: start OPEN (L-2) | - |
| QB79 | 323 | 66627 業火的召喚 | 7/0 | no PopRange row: start OPEN (L-2) | - |
| QB80 | 324 | 66628 大地的召喚 | 15/0 | 1 PopRange row | - |
| QB81 | 325 | 66631 烈風的召喚 | 6/0 | no PopRange row: start OPEN (L-2) | - |
| QB82 | 326 | 66632 邪道與正道 | 3/0 | no PopRange row: start OPEN (L-2) | - |
| QB83 | 327 | 66633 被遺忘的學問 [in playable.json] | 9/0 | 1 PopRange row | - |
| QB84 | 328 | 66635 現實化的怨恨 | 13/0 | no PopRange row: start OPEN (L-2) | - |
| QB85 | 329 | 66638 新時代的學者 | 16/0 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB86 | 330 | 66503 瘋狂的歌聲 | 22/0 | 1 PopRange row | - |
| QB89 | 379 | 66992 絕不倒下 | 2/0 | 1 PopRange row | - |
| QB90 | 404 | 65662 中飽私腹 | 0/21 | 3 PopRange rows: which one OPEN (L-2) | - |
| QB91 | 405 | 65680 沉默的悲鳴 | 0/29 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB92 | 406 | 65681 以命換金 | 0/26 | 1 PopRange row | - |
| QB93 | 407 | 65682 消逝之星 | 0/11 | 3 PopRange rows: which one OPEN (L-2) | - |
| QB94 | 408 | 65684 不動搖的決意 | 0/14 | 1 PopRange row | - |
| QB95 | 409 | 65691 觸手可及的勝利 [in playable.json] | 0/28 | 4 PopRange rows: which one OPEN (L-2) | - |
| QB96 | 411 | 65749 刃與心 | 0/17 | 1 PopRange row | - |
| QB97 | 412 | 65751 朧與鴉 | 0/27 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB98 | 413 | 65753 靜與動 | 0/21 | 3 PopRange rows: which one OPEN (L-2) | - |
| QB99 | 414 | 65769 心與行 | 0/11 | 1 PopRange row | - |
| QB100 | 415 | 65770 師與徒 | 0/23 | 1 PopRange row | - |
| QB101 | 410 | 65624 大鬥將的末路 | 0/44 | no PopRange row: start OPEN (L-2) | - |

Playable after integration: **0** battles and 0 quests. Not one enemy row is bound, and the host refuses `quest-battle-enemies-unbound` without a test token.

## Checks I ran (scratch: the four FINAL patches applied to an empty git repo, core.autocrlf=false; sheets read-only through work/quest-data/common.py)
- `git apply --check work/e27/lanes/qb-4/FINAL/qb-4.patch` from the repo root: rc 0.
- Fresh apply of the FINAL patch versus apply of the original lane patch: 0 differences (cmp; the first apply ran under the global core.autocrlf=true and produced CRLF files, and the checkers passed on those too).
- I reran the generator against current-HEAD repo inputs (read-only) into scratch. Every data file and register.json is identical to the patch content, so the lane is not stale against commit 3f535ad8.
- check.py --project repo --dir <fresh FINAL apply> (sheets): ok, 0 issues, rc 0.
- check.py --no-sheets: ok, rc 0.
- negative: candidateTextTC of QB80 INIT_POP_1_BOSS_TITAN_EGI_01 changed in a scratch copy: rc 1, "BNpcName 1403 TC '泰坦-艾基' != file '泰坦-艾基X'".
- A side-by-side diff against main `instance-bindings.json` and the duplicate copies (see Conflicts).
- I read the host gate: `AllBound = status == bound && bnpcNameId > 0`, and candidates need `candidate.bnpcNameId > 0` with a name.
- Not run: the .NET suites, `check_enemy_names.py` (it writes a report into the main tree, and no row is bound), the game and any server.

## Conflicts with other lanes and main
- Duplicates: No overlap. QB76 and QB77 are only in this lane, because qb-3 ends at QB75.
- Main tree: None of QB76-QB101 is in main `instance-bindings.json`.
- Other lanes: no other lane defines these battles. No other lane patch adds a file under `data/original-client/quest-battles/`.
  - A wider scan looked at keys containing `battle`, `QBnn` strings, and `questBattleId` in stage/FINAL quest files. It found only quest-side references, which are dependents and not battle definitions: gap-data-4 (QB91, QB97), gap-data-6 (QB94, QB101), gap-order-3 (QB89), gap-order-4 (QB99), job-SCH (QB83-85), msq2x-21-23 (QB89), msq2x-24-25 (QB101).
  - I ignored count-valued keys in c5-dt-optional, c5-sb-jobs and c5-shb-optional, which are not QB ids.
- Schema and tool drift across qb-1..4: battle files use four different shapes (`open:true` means closed in qb-2), and the tools sit in three folders. Normalise them during the conversion step only; the lane files themselves are not consumed.
