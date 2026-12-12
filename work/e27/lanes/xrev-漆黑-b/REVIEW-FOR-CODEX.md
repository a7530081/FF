# Review for Codex: 漆黑 Shadowbringers 5.x, job and role quests, systems, other (lane xrev-漆黑-b)

This is a read-only review. HEAD at review time: 389ce32. Nothing was built or run, and nothing in the repo was written apart from this file. No client, server or listener was started.

**What "apply OK" means here.** It is a textual `git apply --check` result against HEAD. It says nothing about compiling or about behaviour. "Inert" is INFERRED from loader greps: no `AllDirectories`, `rglob` or `os.walk` over `data/original-client` in `src/` or `work/original-client-run/*.py`, and `ClientDuties` reads `duties/index.json`. It was not MEASURED by running anything.

**Lane split.**
- **xrev-漆黑-a (MSQ):** I assume it covers `shb-base/definitions`, `abilities/01-10`, the per-quest `6xxxx-*` folders and the `src/Reimagined.Runs/*Journey.cs` patches.
- **This lane (b) reviewed in depth:**
  - `shb-base/jobs-systems`, `shb-base/system-round2`, `shb-base/optional-quests` and `shb-base/routes/{job-quests,new-jobs,systems}.json`.
  - The 漆黑 rows of `expansion-handoff/job-quests`.
  - `shb-base/duty-results`: boss binding and the enemy-name rule only.
- **Shared with lane a:** the whole-tree apply check below covers all 61 `shb-base` patches, so any overlap with lane a is harmless.

Evidence labels:
- **MEASURED:** a sheet row or column read from the local TC exd (`named_tables/exd`) through `tools/job_audit/local_excel.py`, a `git` output, or file:line.
- **INFERRED:** a conclusion drawn from that evidence.
- **OPEN:** a question only a live session or more data can answer.

## 1. Patch mechanics (MEASURED unless stated)

| Delivery | Patches | `git apply --check` on 389ce32 | Files | Default-off | Abs paths | Net/proc code |
|---|---|---|---|---|---|---|
| shb-base/jobs-systems | jobs-systems.patch | OK | NEW tools/shb-jobs-systems/{rules.py,jobs.json,systems.json} (+253) | every row `"enabled": false`, no caller (INFERRED inert) | 0 | 0 |
| shb-base/system-round2 | system.patch | OK | NEW tools/expansion-proposals/shb-native-system/{rule.py,native.json} (+331) | `party(... enabled=False ...)`, no caller | 0 | 0 |
| shb-base/duty-results | 15 x cfc-N.patch | 15/15 OK, also all together | NEW data/original-client/proposals/shb-duties/{duties/cfc-N.json,result-contracts/N.json} | not in duties/index.json; contracts `registered:false` | **15/15 patches embed `D:\Download\nj4h96\scenes\lgb\ex3\...`** | 0 |
| expansion-handoff/job-quests | job-quests.patch | OK | NEW data/original-client/quests/proposals/new-job-definitions.json (+35579) | `registered:false`, every quest `enabled:false` | 0 | 0 |
| shb-base, all other (lane a scope) | 44 | 43 OK. **`68848-service/amount.patch` FAILS: `src/Reimagined.Runs/QualityDuty.cs: No such file or directory`** | 37 add NEW `src/Reimagined.Runs/*.cs` (compiled into Runs: not inert, compile unmeasured); abilities add `tools/shb-quest-observations/*` | - | 0 | 0 |
| shb-base/optional-quests | **no patch** | - | inventory.json and verify.py only | - | - | verify.py not run here |

Bases are stale. The commit counts behind HEAD come from `git rev-list --count`:

| Base | Used by | Commits behind HEAD |
|---|---|---|
| 8d85276 | jobs-systems, duty-results, apply-order | 452 |
| c27aeb1 | system-round2 | 443 |
| 1ec58f8 | job-quests | 376 |
| 0f3b1d4 | optional-quests | 342 |

## 2. Spot-checked names and values (all MEASURED against local TC sheets)

All of these checks matched:

- **Quest:** all 35 names in `routes/job-quests.json`. This includes the GNB chain 68797-68802, 68761, the DNC chain 68785-68790, 68762, the lv80 job quests 68746-68760, 69569 and BLU 70309-70314.
- **Quest prerequisite columns:** source columns 9, 11 and 12 of 68761 are 68802, 68784 and 69190. For 68762 they are 68790, 68814 and 69190. This matches `jobs.json`.
- **ClassJob:** 37 is 絕槍戰士 and 38 is 舞者. Source column 42 holds the unlock quest (68797 and 68785) and column 41 the soul crystal (25216 and 25217).
  - `startingLevel` 60 is MEASURED at source column 45. That column was checked against GLA=1, MCH=30, SAM=50 and BLU=1.
  - Column 14 is a different field.
- **Item:**
  - 25216 is 絕槍戰士之證 and 25217 is 舞者之證.
  - 27357 is 硬鋼槍刃 and 27358 is 硬鋼圓月輪.
  - 27266 is 外來者裝備箱（品級255） and 27267 is 舞者裝備箱（品級255）.
- **ContentFinderCondition:** all 19 CFC names in `systems.json`, `native.json` and duty-results match: 649, 651, 652, 656, 657, 659, 666, 676, 687, 692, 714, 735, 737, 738, 746, 760, 761, 777 and 778. ClassJobLevelRequired (source column 17) is 71, 73, 75, 77, 79 and 80, which matches `minLevel`.
- **TerritoryType:** 920, 936, 937 and 975 are the n4b4, n4b5, n4b5_2 and n4b6 btl maps. 837 and 916 match.
- **DawnContent:**
  - Rows 1, 2, 3, 6, 9 and 11 have source column 0 equal to the listed CFC.
  - Row 1 has source column 8 = 68836.
- **ENpcResident:**
  - All 58 Trust NPC ids and names in `native.json` match.
  - The issuers and receivers 1029028 耿直的神勇隊隊員, 1029033/1029122 拉德萬, 1028721 興奮的海都居民, 1028724/1028738 娜休梅拉 and 1031099 拉娜・米果 match.
- **Level:** 7883450, 7952973, 7953148, 7956098, 7934299 and 7935427 match on territory, X/Y/Z, radius and object. These are the issuer positions and duty result positions that Codex cites.
- **BNpcName:** all 296 distinct ids across the 15 duty patches match `tcName` exactly, for example 8361 緹坦妮雅, 8352 黑迪斯, 8141 美眼 因克・佐恩, 8143 格里奧勒 and 9472 光之真龍.

Name quality is good. The problems are in coverage, grouping and evidence, below.

## 3. Correction list

| # | Item | What is wrong | Evidence | Suggested fix |
|---|---|---|---|---|
| C1 | Role quests (職能任務) missing as a group | The 5.0 role quest chains are filed under "other" in `optional-quests/inventory.json`, and no definition patch covers them. Every 5.0 lv80 job quest requires a role finale, so all 17 lv80 job quests, including the GNB and DNC chain ends 68761 and 68762, can never become acceptable from the delivered data. | MEASURED, Quest source columns 3 (category) and 9-12 (prerequisites). **Role-line heads:** 68779 has category 156 防護職業（設限特職除外）. 68803 has 157 治療職業（設限特職除外）. 68809 has 158 物理進攻職業（設限特職除外）. 69159 has 159 魔法進攻職業（設限特職除外）. Each head requires 68837 暗之戰士 (lv71). **Role finales required by lv80 job quests:** 68784 你曾說過的話 is required by PLD, WAR, DRK and GNB. 68808 光榮的被驅逐者 is required by WHM, SCH and AST. 68814 不朽的搭檔 is required by MNK, DRG, BRD, NIN, MCH, SAM and DNC. 69164 終於又能見到你了 is required by BLM, SMN and RDM. **Lines:** 68779-68784 (LucKba1xx), 68803-68808 (ba2xx), 68809-68814 (ba3xx), 69159-69164 (ba4xx). Capstones 69165 影之英雄譚 (LucKbz001) and 69521 超越時光的情感 (LucKbz002). | Add a `role` group keyed on ClassJobCategory 156-159. Generate disabled definitions for the 24 role quests and 2 capstones, using the same generator as job-quests. Add a cross-check that every `previous` id in jobs.json and new-job-definitions.json resolves to a definition, so missing quests are reported and not left silent. |
| C2 | Duplicate 次優召喚士 | 68753 (LucKbc008) and 69569 (XxbKbc008) have the same name, category 28, lv80 and prerequisites (68165, 69164, 69190). `routes/job-quests.json` lists only 69569. 68753 sits in inventory.json under group "other". | MEASURED: Quest rows 68753 and 69569, source columns 0, 3, 4 and 9-12. | Move 68753 to the job group with a `supersededBy?` note. Which row the 7.3 client actually serves is **OPEN** (live: offer the SMN lv80 quest and read the quest id). Never register both. |
| C3 | Quest source column 10 = 255 on role-line heads | 68779, 68803, 68809 and 69159 carry 255 in source column 10. Job quests carry 0. Its meaning is unknown, and the delivery does not say whether the projection keeps it. | MEASURED: Quest source column 10. | Record the column in the projection and keep its meaning OPEN. Do not drop it silently. |
| C4 | Duty bosses unbound (AGENTS.md BNpcName rule) | All 15 ShB duty files have `bosses: []`, `monsterGroups: 0`, `monsterPoints: 0`, `rooms: 0` and `popRanges: 0`. Placement is `observation_cluster` only. The README says victory "由測試首領建立". The clear contracts therefore depend on a synthetic boss, and no duty has a placeable enemy. | MEASURED from the patch JSON. The boss names exist in the observation sets: 657 has 8361 緹坦妮雅, 687 has 8352 黑迪斯 and 738 has 9472 光之真龍. | Keep every duty closed. For each duty, bind `bosses[]` to a BNpcName id whose placement evidence (LGB or layout instance, ContentFinderCondition / InstanceContent row) is recorded **separately** from BNpcBase, ModelChara and the variant. Mark observation-only bindings as INFERRED. Run `tools/job_audit/check_enemy_names.py` after generation. |
| C5 | Observation contamination | The observation sets include 541 木人 (striking dummy) in 649, 652, 676, 692 and 746. They also include BNpcName 108, whose name is empty, with 1-29 clusters per duty (737: 28, 777: 29). These are capture artefacts, not duty enemies. | MEASURED: the `observedOnlyNames` counts. | Exclude 541 and the null-name rows in the builder, or tag them `artefact`. Never let them reach a spawn list. |
| C6 | Absolute private path | All 15 duty patches embed `D:\Download\nj4h96\scenes\lgb\ex3\...` in data JSON. | MEASURED by grep. The same issue was raised in codex-round2-review.md. | Use a pack-relative path, for example `nj4h96:scenes/lgb/ex3/...`. |
| C7 | Trust member semantics | `native.json` names come from DawnContent source columns 12-19. These are ENpcResident ids, which are event or dialog NPCs and cannot be combat allies. Role eligibility is supplied by a test fixture. The local sheets `DawnMember` (104 rows, source column 0 is a ClassJob id, e.g. 28, 35, 37, 29, 33, 25, 38, 19, 24), `DawnQuestMember` (ENpc 1030660 maps to 72621 and 72681), `DawnGrowMember` and `DawnMemberUIParam` exist but were not used. | MEASURED: DawnContent row 1 source columns 12-15 = 1029846-1029849. The sheet files are listed in named_tables/exd. The meaning of the DawnMember and DawnQuestMember columns is INFERRED. | Cite the sheet and column for each NPC id. Derive role eligibility from DawnMember / DawnQuestMember instead of the fixture. Keep the mapping to a battle-NPC base OPEN until a live session confirms it. DawnContentParticipable needs a subrow reader. |
| C8 | Systems coverage | `routes/systems.json` and `jobs-systems/systems.json` list only two systems (Bozja/Delubrum CFCs, and the 11 Trust duties). The 545-quest inventory shows many 5.x content families with no system record. | MEASURED: the script prefixes of the Quest rows in `new`, with verbatim sample names. **Allied societies:** BanPix 34 (夢境與現實的夾縫), BanQiq 40 (史官到來), BanDwa 34 (沃茨之錘，啟動！). **Other families:** LucKsa 44 (失傳的聖遺物, 博茲雅), LucKra 18 (起始的「樂園」), LucKta 25 (古姆拉村的事件), LucKyb 8 (狂熱兵團的初級狩獵任務), LucKht 8 (改良天鋼工具), SubCts 9 (凱・希爾的老主顧), LucKla 15 (新銳經營者伊奧拉), LucKyr 4 (水晶都理符開放), LucKyw 6 (神兵武器來襲), LucKz* about 230 side quests. | Add an inventory of these families to systems.json, one system key per prefix, with its CFC, territory or sheet rows. Keep the family-to-system classification INFERRED until each one is tied to native rows. |
| C9 | Label 「天佑女王」 | This is not a TC sheet string. The closest is the name of quest 69487, 聖劍天佑女王. | MEASURED: searched the 545 Quest names. | Use a native string, such as CFC 735 南方博茲雅戰線, as the label, or mark the label `project-label`. |
| C10 | Stormblood leftover in rules.py | `tools/shb-jobs-systems/rules.py` has a `dive` branch hard-coded to quest 68020 遨遊大海！ (StmBda308) and howTo 238. No ShB rule uses kind `dive`. | MEASURED: patch lines 5-8. Quest 68020 Column1461 = StmBda308_02484. | Remove the branch, or move it to the SB tool. |
| C11 | Tests not in the patches | jobs-systems has `verification.json` only, and its positive and negative cases have no artefact. system-round2's README points at `work/codex/sb-base/system-round2/verify.py shb` outside the delivery. Neither patch adds a checker, so after apply the files have no caller and no test. | MEASURED: `git apply --numstat`. | Add a small `check_*.py` inside each patch that reads only the new JSON. It should assert `enabled:false` and that every id resolves in the TC sheets. |
| C12 | apply-order gaps | `shb-base/apply-order.md` omits `system-round2/system.patch` and `optional-quests`, and gives base 8d85276. The proposals use three target conventions: `tools/shb-*`, `tools/expansion-proposals/*`, and `data/original-client/proposals/shb-duties` alongside `data/original-client/quests/proposals`. | MEASURED. | Pick one proposals root and list every patch in one apply-order. |
| C13 | `68848-service/amount.patch` | Fails to apply: it edits `src/Reimagined.Runs/QualityDuty.cs`, which does not exist at HEAD. This is lane a's scope; it is reported here because of the whole-tree check. | MEASURED: `git apply --check`. | Rebase it onto HEAD, or make it a new file. |
| C14 | Host job-category gap (cross-expansion) | The job-quests README itself reports "150 筆各找到一個應拒絕卻通過的職業". This includes the GNB and DNC chain quests in categories 149 and 150, and the unlock quests in category 34 戰鬥精英 魔法導師. | MEASURED: README and the scope.json categories. | Keep job-quests unregistered until the host enforces ClassJobCategory. Add one negative test per ShB job quest. |

## 4. Apply-order recommendation for this lane's scope

1. `expansion-handoff/job-quests/job-quests.patch`: data only, inert. Apply only together with the C1 role-quest definitions, or the GNB and DNC chains end in an unreachable lv80 step.
2. `shb-base/jobs-systems/jobs-systems.patch`, after C10 and C11 are fixed.
3. `shb-base/system-round2/system.patch`, after C7 and C11 are fixed. It is independent of 1-2.
4. `shb-base/duty-results/cfc-*.patch` (15). They can go in any order: they are additive and do not overlap. Apply them only after C6 and C5, and leave them unregistered until C4 is done for each duty. The table order in duty-results/README.md is fine.
5. Hold `optional-quests` (there is no patch) until a generated, disabled book exists with the C1 role group and the C2 decision.

## 5. Open items for a live session (client behaviour cannot be claimed from this review)

- Which 次優召喚士 row (68753 or 69569) the 7.3 client offers.
- The meaning of Quest source column 10 = 255 on the role-line heads.
- Which ClassJob each Trust member fights as at each duty, compared with DawnMember.
- The final boss instance of each of the 15 duties: whether the BNpcName id from its placement matches the observed cluster.

What was run: read-only `git apply --check` / `--numstat` / `rev-list`, grep, and Python sheet reads (`local_excel.read_sheet`) on Quest, ClassJob, ClassJobCategory, Item, ContentFinderCondition, TerritoryType, DawnContent, DawnMember, DawnQuestMember, DawnGrowMember, ENpcResident, Level and BNpcName.

What was not run: any Codex verify.py, generate.py or build.py, any dotnet build, `check_enemy_names.py`, or the client.
