# READY: lane qb-2

Date 2026-12-12. Base HEAD cd242cec. Written only inside work/e27/lanes/qb-2/. No game, server or suite was run.

## Verdict
**ready-data-only**. The data is inert, new files only, and every battle is closed. After merging, no quest or battle becomes playable.

## Version chosen
Ours. `work/codex/takeover2/qb-2/` does not exist. I also grepped `work/codex/takeover2/` (including its wave2, wave3 and waves45 folders) and `work/codex/wave*` for `qb-N`, `e27_1` and `qb_e27`, with no hit. There is no Codex alternative. I did not search other Codex folders.

The files written by this patch are byte-identical (cmp, core.autocrlf=false) to those of the reviewed `../qb-2-quest-battles-part2.patch`. The patch was regenerated from a clean scratch apply with `--full-index`. I also reran the lane generator against the current HEAD inputs into scratch, and its data files are identical to the patch data. REVIEW.md had no must-fix items. Its nits are handled below as integrator notes.

## Patch
`FINAL/qb-2.patch` (`FINAL/register.json` is a convenience copy of the register inside the patch), sha256 c9fa1606d90195670e4e8476d1117e465e01ce1d82b0615a4bde3e75282961ff. `git apply --check` from the repo root at cd242cec: rc 0. 29 new files, 0 edits:
- `data/original-client/quest-battles/e27-2/qb-<id>.json x26`
- `data/original-client/quest-battles/e27-2/register.json`
- `tools/original-client/qb_e27_2/build_qb_e27_2.py`
- `tools/original-client/qb_e27_2/check_qb_e27_2.py`

Battles: core QB27-QB48, QB50, QB51 (24) + boundary copies QB26, QB52 (QB49 is excluded: plan line 2446 says it is not a playable row). 26 battles, all closed (the battle-level `open: true` field means CLOSED). 307 enemy rows: 0 bound, 279 candidate, 28 open. The 28 open rows are helper suspects in QB36 and QB38. 51 scripted-ally rows.

## Switch
The lane data has no switch of its own. Nothing reads `quest-battles/e27-2/`. At HEAD the readers are `Quests.Checks` (top-level numeric `*.json` only), `QuestBattleInstanceHost.FileWaves` (`<id>.json`) and `QuestBattleInstanceDef.Load` (`instance-bindings.json` only). I re-checked them at cd242cec, and none recurses into subfolders. Serving a battle needs `OF_QUEST_BATTLE=instance` (default off) plus `OF_DUTY=1`. The test token `OF_QB_WIRE names=candidate` spawns candidate names, and each spawn is logged `QB NAME UNBOUND`.

## Hooks the integrator must add
- To merge inert: none. Apply the patch.
- To make a battle servable, convert it into one `battles[]` entry of `data/original-client/quest-battles/instance-bindings.json`. That is the only table the host reads; the switch is `OF_QUEST_BATTLE=instance`. The loader requires `start.position`, so a battle whose start is OPEN (no PopRange row) cannot be converted until L-2 or a labelled INFERRED choice. The shape is the existing QB37 entry: questBattleId, questId, territoryTypeId, cfc, hostTerritoryId, levelSync, timeLimitMin, start{levelRow,position,yaw}, promptSeq, battleSeq, promptActors, promptTargets, and enemies[{param, levelRow, bnpcBaseId, position, yaw, wave, boss, bnpcNameId:null, candidate:{bnpcNameId,name}, status}].
  - Lane mapping: **Field mismatch.** Candidate rows carry the candidate id in `enemies[].bnpcNameId` with text `displayNameTC`. When converting, move both into `candidate:{bnpcNameId,name}` and set `bnpcNameId: null`. The host gate is `status == "bound" && bnpcNameId > 0`, so copying the rows as they are would not spawn anything. It would still break the null-until-bound convention of spec section 5 and the main file. Position/yaw `placement.position/yaw`. Start `enterInstance.start`. Exclude helper suspects from kill waves.
- After any conversion, run `tools/job_audit/check_enemy_names.py`. Check the displayed name in the client when presentation changes (AGENTS.md).
- After merging, run the checkers from the repo root (python = work/original-client-study/venv/Scripts/python.exe -I -B -X utf8). The commands are in the Checks section.
  - Integrator command(s) in the main tree: `tools/original-client/qb_e27_2/check_qb_e27_2.py --selftest`

## Battles and what each still needs
Every battle below needs the same four things before it becomes servable:
1. **L-1:** the prompt actor and the Yes return shape.
2. **L-5 nameplate, or an LGB BNPC-instance placement record:** this promotes `candidate` to `bound`. `open` rows also need a name source first.
3. **L-3:** the sequence after the win.
4. **Conversion into `instance-bindings.json`.**

The start column below shows where **L-2** is also needed. `[in playable.json]` means the quest is already listed there; this lane does not change that.

| QB | territory | quests (name verbatim from data/story) | enemies candidate/open | start | notes |
|---|---|---|---|---|---|
| QB27 | 264 | 65854 突破阻隔 | 24/0 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB28 | 265 | 65855 斬斷宿怨之日 | 19/0 | 1 PopRange row | - |
| QB29 | 272 | 66005 背叛的代價 | 1/0 | 1 PopRange row | already in main instance-bindings.json (main wins; head fields and enemy rows agree) |
| QB30 | 258 | 66094 鬥魂不再 [in playable.json] | 16/0 | 1 PopRange row | - |
| QB31 | 259 | 66098 點燃鬥魂 | 3/0 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB32 | 260 | 66102 烈火光明星，馳騁奔流星 | 8/0 | 1 PopRange row | - |
| QB33 | 261 | 66103 拳聖 | 3/0 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB34 | 251 | 66103 拳聖 | 17/0 | 1 PopRange row | - |
| QB35 | 252 | 66079 海詞石窟的潛伏者 [in playable.json] | 7/0 | 1 PopRange row | - |
| QB36 | 280 | 66080 雨燕塔殖民地的黑暗 | 16/10 | 2 PopRange rows: which one OPEN (L-2) | - |
| QB37 | 270 | 66086 大霸王樹下 | 7/0 | 1 PopRange row | already in main instance-bindings.json (main wins; head fields and enemy rows agree) |
| QB38 | 271 | 66087 至寶的暗影 | 16/18 | 1 PopRange row | - |
| QB39 | 273 | 65872 銅刃之中的正義 | 4/0 | 1 PopRange row | - |
| QB40 | 266 | 65886 狂猛之危 | 9/0 | 1 PopRange row | - |
| QB41 | 267 | 65887 圍困之危 | 3/0 | 1 PopRange row | - |
| QB42 | 268 | 65888 射向深淵的光 | 7/0 | 1 PopRange row | - |
| QB43 | 269 | 65889 膽小之人的勇氣 | 4/0 | 4 PopRange rows: which one OPEN (L-2) | - |
| QB44 | 274 | 66196 消失在銅鈴中的夢 | 3/0 | 1 PopRange row | - |
| QB45 | 275 | 65879 凶猛火神伊弗利特 | 22/0 | 1 PopRange row | - |
| QB46 | 277 | 66216 前行之路（雙蛇黨） | 9/0 | 4 PopRange rows: which one OPEN (L-2) | - |
| QB47 | 278 | 66218 前行之路（不滅隊） | 9/0 | 4 PopRange rows: which one OPEN (L-2) | - |
| QB48 | 279 | 66217 前行之路（黑渦團） | 9/0 | 4 PopRange rows: which one OPEN (L-2) | - |
| QB50 | 285 | 65992 策劃戰術的關鍵; 65993 策劃戰術的關鍵 | 9/0 | 1 PopRange row | - |
| QB51 | 286 | 65994 淒慘的臨檢戰術 | 17/0 | 3 PopRange rows: which one OPEN (L-2) | - |
| QB26 | 263 | 65853 移動山脈庫加塔 | 17/0 | 1 PopRange row | also in qb-1 (canonical) and qb-2 (boundary copy); copies identical |
| QB52 | 287 | 65995 固執的夾擊戰術 | 20/0 | 3 PopRange rows: which one OPEN (L-2) | also in qb-3 (canonical) and qb-2 (boundary copy); copies identical |

Playable after integration: **0** battles and 0 quests. Not one enemy row is bound, and the host refuses `quest-battle-enemies-unbound` without a test token.

## Checks I ran (scratch: the four FINAL patches applied to an empty git repo, core.autocrlf=false; sheets read-only through work/quest-data/common.py)
- `git apply --check work/e27/lanes/qb-2/FINAL/qb-2.patch` from the repo root: rc 0.
- Fresh apply of the FINAL patch versus apply of the original lane patch: 0 differences (cmp; the first apply ran under the global core.autocrlf=true and produced CRLF files, and the checkers passed on those too).
- I reran the generator against current-HEAD repo inputs (read-only) into scratch. Every data file and register.json is identical to the patch content, so the lane is not stale against commit 3f535ad8.
- check_qb_e27_2.py --root <fresh FINAL apply> --selftest (QB_E27_PROJECT=repo for sheets): RESULT OK, 8/8 selftests PASS (bound-without-evidence, invented-name, open-with-name, opened-while-unbound, wrong-base, wrong-sync, wrong-territory, clean copy).
- A side-by-side diff against main `instance-bindings.json` and the duplicate copies (see Conflicts).
- I read the host gate: `AllBound = status == bound && bnpcNameId > 0`, and candidates need `candidate.bnpcNameId > 0` with a name.
- Not run: the .NET suites, `check_enemy_names.py` (it writes a report into the main tree, and no row is bound), the game and any server.

## Conflicts with other lanes and main
- Duplicates: This lane contains boundary copies of QB26 (owned by qb-1) and QB52 (owned by qb-3). Both copies are identical to the owners' copies in head fields and enemy rows. Keep them in `e27-2/` as inert duplicates, or skip `qb-26.json`/`qb-52.json` when converting. Do not convert them twice. I kept the patch bytes unchanged because the copies agree, and the checker and register expect 26 files.
- Main tree: QB29 (66005 背叛的代價) and QB37 (66086 大霸王樹下) are already in main `instance-bindings.json`. Territory, CFC, sync, start row and all enemy rows agree (QB29 1 row; QB37 7 rows: 945 布蘭伽, 942 布蘭伽的隨從). The battle seq agrees (5 and 2).
  **One difference:** for QB29 this lane copies `projectEntry.questSequence 3` from `29.json`, but main has `promptSeq 4`. Main wins, and gap-data-2 also says seq 4 (see Other lanes). L-1 still decides.
- Other lanes: no other lane defines these battles. No other lane patch adds a file under `data/original-client/quest-battles/`.
  - A wider scan looked at keys containing `battle`, `QBnn` strings, and `questBattleId` in stage/FINAL quest files. It found only quest-side references, which are dependents and not battle definitions: gap-data-1 (QB37, QB47, QB51), gap-data-2 (QB29), gap-data-4 (QB29, QB42), gap-data-3 (QB42), gap-data-6 (QB50), gap-order-3 (QB41), job-BLM (QB42), job-MNK (QB31-34), msq-a (QB36, QB38, QB39, QB44, QB45), class-THM (QB40-43).
  - **QB29:** `gap-data-2` stage 66005.json sets `questBattleEntry` to seq 4, actor 1002647 (name 索扎伊・拉扎伊 by INFERRED transliteration), scene 19. It explicitly replaces seq 3 / 紋有藍色刺青的男人, the `projectEntry` this lane copied. So this lane's QB29 prompt entry is stale; gap-data-2 and main (promptSeq 4) agree.
  - I ignored count-valued keys in c5-dt-optional, c5-sb-jobs and c5-shb-optional, which are not QB ids.
- Schema and tool drift across qb-1..4: battle files use four different shapes (`open:true` means closed in qb-2), and the tools sit in three folders. Normalise them during the conversion step only; the lane files themselves are not consumed.
