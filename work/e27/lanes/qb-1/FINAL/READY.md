# READY: lane qb-1

Date 2026-12-12. Base HEAD cd242cec. Written only inside work/e27/lanes/qb-1/. No game, server or suite was run.

## Verdict
**ready-data-only**. The data is inert, new files only, and every battle is closed. After merging, no quest or battle becomes playable.

## Version chosen
Ours. `work/codex/takeover2/qb-1/` does not exist. I also grepped `work/codex/takeover2/` (including its wave2, wave3 and waves45 folders) and `work/codex/wave*` for `qb-N`, `e27_1` and `qb_e27`, with no hit. There is no Codex alternative. I did not search other Codex folders.

The files written by this patch are byte-identical (cmp, core.autocrlf=false) to those of the reviewed `../qb-1.patch`. The patch was regenerated from a clean scratch apply with `--full-index`. I also reran the lane generator against the current HEAD inputs into scratch, and its data files are identical to the patch data. REVIEW.md had no must-fix items. Its nits are handled below as integrator notes.

## Patch
`FINAL/qb-1.patch` (`FINAL/register.json` is a convenience copy of the register inside the patch), sha256 e000d59d4999bddc75b3e5cb138a5beec3ca3f25a1a4900dc6117de91aa708ba. `git apply --check` from the repo root at cd242cec: rc 0. 28 new files, 0 edits:
- `data/original-client/quest-battles/e27-1/qb-<id>.json x25`
- `data/original-client/quest-battles/e27-1/register.json`
- `tools/quest-battles/e27_1/build_e27_1.py`
- `tools/quest-battles/e27_1/check_e27_1.py`

Battles: QB2..QB26. 25 battles, all closed. 304 enemy rows: 0 bound, 281 candidate, 23 open. 42 BNpc allies (0 bound), 9 event-NPC rows.

## Switch
The lane data has no switch of its own. Nothing reads `quest-battles/e27-1/`. At HEAD the readers are `Quests.Checks` (top-level numeric `*.json` only), `QuestBattleInstanceHost.FileWaves` (`<id>.json`) and `QuestBattleInstanceDef.Load` (`instance-bindings.json` only). I re-checked them at cd242cec, and none recurses into subfolders. Serving a battle needs `OF_QUEST_BATTLE=instance` (default off) plus `OF_DUTY=1`. The test token `OF_QB_WIRE names=candidate` spawns candidate names, and each spawn is logged `QB NAME UNBOUND`.

## Hooks the integrator must add
- To merge inert: none. Apply the patch.
- To make a battle servable, convert it into one `battles[]` entry of `data/original-client/quest-battles/instance-bindings.json`. That is the only table the host reads; the switch is `OF_QUEST_BATTLE=instance`. The loader requires `start.position`, so a battle whose start is OPEN (no PopRange row) cannot be converted until L-2 or a labelled INFERRED choice. The shape is the existing QB37 entry: questBattleId, questId, territoryTypeId, cfc, hostTerritoryId, levelSync, timeLimitMin, start{levelRow,position,yaw}, promptSeq, battleSeq, promptActors, promptTargets, and enemies[{param, levelRow, bnpcBaseId, position, yaw, wave, boss, bnpcNameId:null, candidate:{bnpcNameId,name}, status}].
  - Lane mapping: candidate id `enemies[].nameCandidate.bnpcNameId`, text `nameCandidate.nameTC`; `bnpcNameId` is already null (matches the host). Position/yaw `enemies[].placement.position/yaw`. Start `start.chosen` (INFERRED lowest PopRange row). Waves `waves.adaptedProposal` (改編).
- After any conversion, run `tools/job_audit/check_enemy_names.py`. Check the displayed name in the client when presentation changes (AGENTS.md).
- After merging, run the checkers from the repo root (python = work/original-client-study/venv/Scripts/python.exe -I -B -X utf8). The commands are in the Checks section.
  - Integrator command(s) in the main tree: `tools/quest-battles/e27_1/check_e27_1.py --selftest`

## Battles and what each still needs
Every battle below needs the same four things before it becomes servable:
1. **L-1:** the prompt actor and the Yes return shape.
2. **L-5 nameplate, or an LGB BNPC-instance placement record:** this promotes `candidate` to `bound`. `open` rows also need a name source first.
3. **L-3:** the sequence after the win.
4. **Conversion into `instance-bindings.json`.**

The start column below shows where **L-2** is also needed. `[in playable.json]` means the quest is already listed there; this lane does not change that.

| QB | territory | quests (name verbatim from data/story) | enemies candidate/open | start | notes |
|---|---|---|---|---|---|
| QB2 | 231 | 65612 毫無迷惘的眼瞳 | 11/0 | 3 PopRange rows: which one OPEN (L-2) | - |
| QB3 | 236 | 65612 毫無迷惘的眼瞳 | 13/0 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB4 | 230 | 65607 霧中的歧路 | 3/0 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB5 | 229 | 65606 射向黑暗之箭 | 12/0 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB6 | 228 | 65604 西爾瓦爾的弓術訓練 | 20/0 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB7 | 237 | 65591 實力的證明 | 12/0 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB8 | 238 | 65592 命運的長槍 | 3/0 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB9 | 239 | 65975 勇氣的證明 | 6/0 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB10 | 240 | 65975 勇氣的證明 | 4/1 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB11 | 233 | 65981 追蹤可疑者 | 13/0 | 3 PopRange rows: which one OPEN (L-2) | - |
| QB12 | 226 | 65983 大樹之蔭下蠢動的黑暗 | 29/0 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB13 | 232 | 69398 浮出水面的犯人 | 8/0 | 4 PopRange rows: which one OPEN (L-2) | - |
| QB14 | 227 | 65697 蕾亞的遺物 | 4/0 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB15 | 225 | 65665 牢獄之影 | 1/0 | 2 PopRange rows: which one OPEN (L-2) | already in main instance-bindings.json (main wins; head fields and enemy rows agree) |
| QB16 | 234 | 65628 水之試煉 | 12/0 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB17 | 235 | 65977 領悟自然 | 5/0 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB18 | 248 | 65856 成功的兩面 | 1/0 | 2 PopRange rows: which one OPEN (L-2) | already in main instance-bindings.json (main wins; head fields and enemy rows agree) |
| QB19 | 253 | 65797 折斷長槍的劍光; 65824 折斷長槍的劍光 | 7/0 | 1 PopRange row | - |
| QB20 | 254 | 65798 箭雨中的勝機 | 21/0 | 1 PopRange row | - |
| QB21 | 255 | 65799 蠢動的黑暗 | 26/0 | no PopRange row: start OPEN (L-2) | - |
| QB22 | 256 | 65800 利劍與鐵拳的交鋒 | 1/2 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB23 | 257 | 65801 納爾札爾雙劍 | 20/20 | 1 PopRange row | - |
| QB24 | 249 | 65950 烈火中的勝利號 | 13/0 | 1 PopRange row | - |
| QB25 | 262 | 65849 豪傑的試練與責任 | 19/0 | 1 PopRange row | - |
| QB26 | 263 | 65853 移動山脈庫加塔 | 17/0 | 1 PopRange row | also in qb-1 (canonical) and qb-2 (boundary copy); copies identical |

Playable after integration: **0** battles and 0 quests. Not one enemy row is bound, and the host refuses `quest-battle-enemies-unbound` without a test token.

## Checks I ran (scratch: the four FINAL patches applied to an empty git repo, core.autocrlf=false; sheets read-only through work/quest-data/common.py)
- `git apply --check work/e27/lanes/qb-1/FINAL/qb-1.patch` from the repo root: rc 0.
- Fresh apply of the FINAL patch versus apply of the original lane patch: 0 differences (cmp; the first apply ran under the global core.autocrlf=true and produced CRLF files, and the checkers passed on those too).
- I reran the generator against current-HEAD repo inputs (read-only) into scratch. Every data file and register.json is identical to the patch content, so the lane is not stale against commit 3f535ad8.
- check_e27_1.py --selftest (fresh FINAL apply in scratch, sheets read from the repo via E27_PROJECT): printed counts 25 battles / 304 enemies / 42 allies / 0 bound and OK, rc 0. The 8-mutation list is from STATUS.md; the run itself prints only OK.
- check_e27_1.py (default, sheets): OK.
- negative: candidate nameTC of QB15 INIT_POP_01 changed in a scratch copy: rc 1, "candidate name not verbatim TC BNpcName 30".
- A side-by-side diff against main `instance-bindings.json` and the duplicate copies (see Conflicts).
- I read the host gate: `AllBound = status == bound && bnpcNameId > 0`, and candidates need `candidate.bnpcNameId > 0` with a name.
- Not run: the .NET suites, `check_enemy_names.py` (it writes a report into the main tree, and no row is bound), the game and any server.

## Conflicts with other lanes and main
- Duplicates: QB26 is also in qb-2 as a `split: boundary` copy. **qb-1 owns QB26.** I diffed both copies: same territory 263, CFC 329, sync 24, start Level 4074859 and the same 17 enemy rows (param, Level row, BNpcBase, candidate id).
- Main tree: QB15 (65665 牢獄之影) and QB18 (65856 成功的兩面) are already in main `instance-bindings.json`. Territory, CFC, sync, start row, prompt seq and battle seq (3/4 and 4/5) agree. So does the single enemy row (Level 3869528 / 3872242, base 549, candidate 30). The main file wins because it is the only file the host reads.
- Other lanes: no other lane defines these battles. No other lane patch adds a file under `data/original-client/quest-battles/`.
  - A wider scan looked at keys containing `battle`, `QBnn` strings, and `questBattleId` in stage/FINAL quest files. It found only quest-side references, which are dependents and not battle definitions: gap-data-1 (QB24), gap-data-2 (QB14), gap-data-3 (QB15), gap-data-4 (QB13), gap-data-6 (QB18), job-DRG (QB9, QB10), job-PLD (QB21-23), msq-a (QB12, QB14, QB24).
  - I ignored count-valued keys in c5-dt-optional, c5-sb-jobs and c5-shb-optional, which are not QB ids.
- Schema and tool drift across qb-1..4: battle files use four different shapes (`open:true` means closed in qb-2), and the tools sit in three folders. Normalise them during the conversion step only; the lane files themselves are not consumed.
