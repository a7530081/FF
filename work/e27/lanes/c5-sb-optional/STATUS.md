# E27 lane c5-sb-optional: Stormblood (紅蓮) named non-main quests

ENGINEERING DATA AND CHECKS ONLY. Nothing was played in the original client; no game, server or listener was started; no .NET was built; read-only git. Labels: MEASURED (file:line, sheet row, command output), INFERRED, OPEN. HEAD while building: b0bd7137 (the lane folder already has older tracked copies in HEAD: `edit*.py` helper scripts that I restored byte-for-byte after deleting them; they are scratch, not part of the patch, an integrator may drop them).

## 1. Result

| item | count |
|---|---|
| quests in scope (Codex optional list `group=other`, re-read from the Quest sheet: Expansion 2, named, genre not 6/7) | **430** |
| registered in `register.json` `quests[]` (usable now) | **0** |
| not registered, each with exact blockers | **430** (410 without a file + 20 inert drafts) |
| inert draft definition files (`registered:false`, `enabled:false`, never loadable as a catalog) + scene maps | **20** |
| proposals (not registered, no definition) | **2**: 68422 思鄉心切, 68722 貧民窟的希望 |
| blocked by an unserved territory | 428 of 430 (59 unserved TerritoryType rows; 613/622/612/620/628/614/635/621 carry almost all) |
| blocked by an unserved capability token | 261 (eobj-interact 136, event-enemies 113, instance-duty 27, emote 14, quest-battle 5) |
| blocked by a system the repo does not have (`kind: system`) | 140 (beast-tribe-ledger 98, crafter-gatherer-model 44, quest-reward-otherReward 25, link-type-6-reward 22, instance-content-unlock 6, custom-delivery 6, unlock-instruction 3, quest-reward-emote 3) |
| step list not complete (generator `stepListComplete` false or no step 255) | 366 |
| above `quest-exp.json` (Lv 61..70) | 310 |
| Lv 61..70 EXP rows proposed (`quest-exp-61-70.json`, data only) | 10 |

Why nothing is registered: the Stormblood optional quests live in unserved fields (no `data/original-client/npcs/<T>.json`), and almost all need a closed capability or a missing system. The two quests in served territories (68422 in 146, 68722 in 131/141/156) have a multi-target step mapped only by scene order (see section 5).

## 2. Decision per item

| item | decision | reason |
|---|---|---|
| 430 quests as inventory + blockers (`register.json`, `inventory.json`) | 接 (data) | MEASURED by the checker against data/story and the TC sheets |
| 20 draft definitions (68240 68243 68246 68291 68296 68361 68384 68400 68425 68458 68472 68473 68474 68475 68476 68541 68633 68675 68713 68714) | 接 as inert drafts | each: served capabilities only, no kill/untyped step, placed ENpc issuer and receiver, step 255, generator `stepListComplete`, mappedForPlay; all still blocked by territory (and 68296 68458 68541 68633 68675 68713 68714 also by a system) |
| the other 410 quests | 先留 | exact blockers in `register.json` `notRegistered[].blockers` (capability, territory, system, scene-map, incomplete-steps, kill-binding, duty-data) |
| 68422, 68722 proposals | 先留 | order-dp only; speaker keys have no data join (section 5) |
| quest-exp-61-70.json | 接 (data only, not loaded) | MEASURED column choice (section 6) |
| Codex `work/codex/sb-base/optional-quests` (535 default-off definitions) | 要改, not applied | see section 4 |
| role quests | not applicable | MEASURED: none of the 430 has a role ClassJobCategory (only 戰鬥精英 魔法導師 / 戰鬥精英和魔法導師（除設限特職） / 所有職業 / 能工巧匠 大地使者 / 漁師) |

Tag counts (data-derived, see `inventory.json` `tags`): side-quest 224, beast-tribe 98 (BeastTribe 9 甲人族, 10 阿難陀族, 11 鯰魚精族 from the Quest sheet column), repeatable 80, hand-over-step 59, crafter-gatherer-category 44, raid-alliance-chain 34 (genres 歐米茄時空狹縫 15, 重返伊瓦利斯 12, 四聖獸奇譚 5, 天之御柱 2), system-unlock 28, instance-unlock 6, custom-delivery-unlock 3 (68541 68675 68713 = SatisfactionNpc sheet column 1) + custom-delivery-quest 3, emote-unlock 3. Feature unlocks named verbatim by the sheet: duty unlocks (極 火龍狩獵戰, 歐米茄時空狹縫 德爾塔幻境1-4, 水晶塔 古代人迷宮, 海底宮殿紫水宮), emotes 哼歌 / 心意 / 紳士舞步, 開放刺魚, 風脈泉 (25 quests), UNLOCK_BANZOKU (68509 68572 68633, meaning from the name only).

## 3. Patch, switches

`c5-sb-optional.patch` (sha256 fb5355bd63104c13...): 45 NEW files under `data/original-client/quests/e27-sb-optional/`, modifies nothing: `register.json`, `inventory.json`, `quest-exp-61-70.json`, 20 `<id>.json`, 20 `scenes/<id>.json`, `check.py`, `test_check.py`.
Switches: none. Inert until registered. MEASURED by the checker: no `.cs` under src/ or `.py` in work/original-client-run names `e27-sb-optional`; no loader globs subfolders of data/original-client/quests (same finding as x-sb-1). To register a quest later: territory served + system handler present + confirmed scene map, move it from `notRegistered` to `quests[]`, rerun `check.py --sheets`.
Lane extras (not in the patch): `build_c5_sb_optional.py <repo root> <out dir>` rebuilds every data file read-only (reuses work/quest-data/build_quest_steps and work/lane-scenes; verified byte-identical to the patch files, `diff -r` empty).

## 4. One version (Codex and sibling lanes)

- **Quest definitions for non-main Stormblood quests: this lane** is the only one. Main story (genre 6/7, 162) = x-sb-1..4. Job quests = c5-sb-jobs (its 150 ids = Codex 45 already-excluded job-genre rows + the 105 `group=job` rows I left out; my 430 share no id with it, MEASURED by id search of its STATUS and patch). Reconciliation of the 742 named Expansion-2 Quest rows (MEASURED): 162 main + 45 job-genre (Codex `excluded`) + 105 job (Codex new) + 430 other = 742.
- **Codex `optional-quests` -> 要改, not applied.** It is a clue list: its 535 definitions are default-off with 1,504 intermediate steps `unresolved`, 3 non-NPC report ends and 3,008 intermediate-talk non-advances (its own STATUS). I re-read every id/name/level/previous from the sheets. I found more than it states: 366 incomplete step lists, 2 quests with an unplaced issuer (68629 68727 issuer 1034221 has no name or territory; 68188 receiver without territory), 3 non-NPC receivers (68622 68736 EObj receivers, 68188 unplaced), which are all blockers here, and none of them is a draft.
- **Reward/system rules are owned elsewhere; this lane carries only the blocker, no second rule set**: 風脈泉 aether currents (24 of the 25 otherReward quests) = c5-sb-currents; beast tribe ledger = c5-sys-beast-tribes (OF_TRIBE, default-off, no tribe quest is in playable.json per its STATUS); duty unlocks = c5-sb-duties / duty2x-*; hunts 68472-68475 = c5-sys-hunts; emotes 68688 68700 68704 = c5-sys-emotes; achievements = c5-sys-achievements. Custom deliveries (SatisfactionNpc), crafter/gatherer classes (WAVE2-SUMMARY), quest reward other/emote/unlock instructions and linkType 6 rewards have no owner and no handler.
- **System presence is MEASURED by grep** (`register.json` `systemsChecked`: pattern and hit files; all 8 patterns have 0 hits in src/**/*.cs and work/original-client-run/*.py). The checker re-runs the grep: when a handler lands, the checker fails and the blocker must be re-evaluated.
- Overlap check of `quests[]` against playable.json, definitions-e25c/e25d and other lanes' register.json is vacuous today (`quests[]` is empty); the checker keeps it for later.
- Other expansions' optional lanes (c5-ew-optional, c5-shb-optional) cite 68693/68704/68725 only as cross references (text mention); the ids stay here because the Quest sheet says Expansion 2.

## 5. The two served-territory quests (proposals, OPEN)

- 68422 思鄉心切 (Lv70, 南薩納蘭 146, previous 68421 which needs 68089): seq 3 is a five-NPC talk (不安的男子, 擔憂的女子, 興奮的男孩, 慌張的老太太, 血氣旺盛的劍術士) mapped to scenes 12..16 by order alone. MEASURED: the speaker keys sit in pairs 7/8 ANXIOUSMAN, 9/10 RESTLESSWOMAN, 11/12 EXCITINGBOY, 13/14 NERVOUSWOMAN, 15/16 PASSIONATESOLDIER, which contradicts the order result. GUNDOBALD -> 古恩德巴爾德 is MEASURED (R3 reward-scene join); the five key -> NPC joins have no data join (romanisation INFERRED only).
- 68722 貧民窟的希望 (Lv70, 131/141/156): multi-target seq 1/2 are order-dp; all 9 speaker keys are "no data join" (MEASURED in data/story/scenes/68722.json), so no key can be tied to an NPC name.
- Shortest live measurement: test-grant the predecessors (68089/68421 for 68422, 68717 for 68722), play it once, record which scene plays for each NPC at seq 3 (68422) and seq 1-2 (68722). Both also need `quest-exp` rows above Lv60 (section 6) and a scene-map file `quests/scenes/<id>.json`.

## 6. Quest EXP above Lv60

310 of 430 quests are Lv61..70 and `quest-exp.json` has levels 1..60, so `QuestExpTable.Original` clamps (src/Reimagined.Runs/ClientQuests.cs:271). `quest-exp-61-70.json` carries ParamGrow rows 61..70. MEASURED: the column choice (work/e21/msq-exp/msq_exp.py reads byte offsets 0, 24, 38 = raw Column0, Column3, Column7; the checker asserts those three equal quest-exp.json for all levels 1..60 and the extension rows equal ParamGrow). INFERRED: the formula shape (community datamining). I found no other lane extending the table (grep of lane STATUS files). Not merged anywhere.

## 7. What was run (repo root, venv python `-I -B -X utf8`)

1. `build_c5_sb_optional.py D:/Download/remake <scratch>`: `set 430`, ~18 s; rebuilt twice, `diff -r` empty.
2. `git apply --check work/e27/lanes/c5-sb-optional/c5-sb-optional.patch` from the repo root: **OK** (HEAD b0bd7137, dirty writer tree).
3. Patch applied with `git -c core.autocrlf=false apply` into an empty scratch folder: `diff -r` against the builder output is empty (with the default autocrlf=true the applied files are CRLF; JSON is read the same).
4. On the applied copy: `check.py --root D:/Download/remake --lane <applied> --sheets` -> `PASS (sheets)`; `test_check.py --sheets` -> 27/27 (24 negative mutations); without `--sheets` 23/23.
5. Not run: run-suites.sh, tools/job_audit/check_enemy_names.py (no enemy name written; all kill display names stay `OPEN`), .NET, the game or any server.

## 8. Owner decisions (conservative default taken)

1. Merge `quest-exp-61-70.json` into `quest-exp.json` (levels 1..70)? Default: not merged; Lv61+ quests keep clamping to Lv60.
2. Should Stormblood optional quests wait until their field territories are served? Default: yes, everything stays closed.
3. Which system lands first for the biggest groups: beast tribes (98 quests, rules ready in c5-sys-beast-tribes), crafter/gatherer model (44), custom deliveries (6), reward other/emote/unlock (about 30)? Default: none; no definition is enabled.
4. Duty-unlock quests (instance-unlock 6, raid-alliance chain 34) wait for the duty lanes; default closed.

## 9. Top open items

1. 59 unserved territories; no Stormblood field has an `npcs/<T>.json`, so even the 20 drafts stay blocked (shortest measurement: serve one field such as 613 紅玉海 and play a draft such as 68243 翡翠與紅).
2. Scene dispatch of multi-target steps (68422, 68722) and the 366 incomplete step lists.
3. Kill targets: 149 quests have kill steps; BNpcName per placement is OPEN (ids are BNpcBase/Level rows), `displayName` stays `OPEN` everywhere.
