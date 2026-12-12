# Lane job-SCH: 學者 (SCH) job quests Lv30-50 and prerequisites

Result: inventory + 12 disabled per-quest definition files + checker. No quest is registerable today (every SCH quest needs a capability the front does not serve). Nothing was run in the client or the server; no behaviour is claimed.

## Files (patch `job-SCH-0001-new-files.patch`, 16 new files, `git apply --check` from repo root: OK, rc 0)
- `data/original-client/quests/e27-job-SCH/<id>.json` x12 (65995, 65996, 65997, 66049, 66633-66638, 66663, 67207): wrapper `{enabled:false, registered:false, live:false, inventory, definition}`; `definition` = the `definitions-e25d.json` entry copied verbatim (e25c-quest-definitions/1 plan() shape).
- `.../e27-job-SCH/inventory.json`: one row per quest (id, native id, TC name, Lv, previous quests, issuer/receiver, step types and todo text, quest battles, instances, rewards incl. action, unlock params, capabilities, unserved capabilities, coverage status/blockers, scene readiness, blocker notes).
- `.../e27-job-SCH/register.json`: `register: []` (empty on purpose), `held` list with exact unserved capabilities, `externalPrerequisites`.
- `tools/e27/job_sch/build_job_sch.py`: regenerates the above from existing data (read-only; `--root` repo, `--out` dir).
- `tools/e27/job_sch/check_job_sch.py --root <repo>`: static checks (names/levels/prerequisite chain, definition equals source, reward actions, disabled flags, register rule, served-capability snapshot equals `ClientQuests.cs` FrontServedCapabilities).
Switches: nothing is loaded by any code (no loader reads `e27-job-SCH/`); files are inert until an integrator merges a `register.json` entry, which is empty.

## Quest inventory (MEASURED: class-ACN-SMN-SCH.json, definitions-e25d.json, coverage-arr-e25d.json, scenes/<id>.json, quest-battles/<n>.json)
Names verbatim from the TC sheet export. Job unlock = 66633 (join quest for 學者; requires ClassJob category 巴術士 = ClassJobRequired 26, previous 65997 AND 66049, join all).

| id | TC name | Lv | issuer -> receiver | steps (types) | quest battle / duty | rewards (sheet) | unserved caps | coverage blockers / scene |
|---|---|---|---|---|---|---|---|---|
| 66633 | 被遺忘的學問 | 30 | 繆里 1000895 @129 -> 阿爾卡・佐爾卡 1006757 @128 | accept, talk x3 (阿爾卡・佐爾卡 128 / 137 x2), quest-battle, report | QB 83, T327 (e0084) | 學者之證 x1, action 鼓舞激勵之策 185, EXP factor 400; unlock params UNLOCK_IMAGE_CLASS 62, HOW_TO_CLASS_CHANGE 10, HOW_TO_JOB 94, UNLOCK_IMAGE_JOBCHANGE 1207 | quest-battle | status listed-held:quest-battle, blockedBy []; scene map mappedForPlay true; already in playable.json (not frontServed) |
| 66634 | 找回失去的記憶 | 35 | 阿爾卡・佐爾卡 -> same | accept, interact-eobj x2 (尼姆遺跡 2002379-2002382 / 指定地點 2002383, T180), report | - | action 士氣高揚之策 186, EXP 400 | eobj-interact | blocked: scene-map order-dp only (steps 1,2) |
| 66635 | 現實化的怨恨 | 40 | same | accept, talk x2 (放浪神古神殿 T139), quest-battle, report | QB 84, T328 (e0085) | no item/action, EXP 400 | quest-battle | data-ready:quest-battle; scene map mappedForPlay true |
| 66636 | 還原古代設計 | 45 | same | accept, kill (event enemies, area actor 1949), interact-eobj, deliver-item x4 (雷多倫特・羅斯, 賽倫蒂碧提, 蓋娃, 貝利), report | - | EXP 200 (apparel obtained via hand-overs, see OPEN) | eobj-interact, event-enemies | blocked: scene-map order-dp only (steps 2,6); kill BNpcName null |
| 66637 | 軍事學治療法 | 45 | same | accept, talk (魯庫薩・琺魯薩 1006332 @139), kill (use 復原 on 醉酒/痛苦的傷兵), talk, report | - | action 生命活性法 189, EXP 200 | event-enemies | blocked: kill BNpcBase without BNpcName; kill event enemies + talk (K2, OPEN); scene map mappedForPlay true |
| 66638 | 新時代的學者 | 50 | 阿爾卡・佐爾卡 -> 斯里托・卡里托 1007849 @139 | accept, talk x2, quest-battle, report | QB 85, T329 (e0086) | 學士外衣, 學苑裝備箱（品級90）, action 野戰治療陣 188, EXP 400 | quest-battle | blocked: scene-map order-dp only (step 1) |
| 66663 | 復甦的上古武器（萬辭全書） | 50 | 蓋羅爾特 1003075 @154 -> same | accept, interact-eobj, deliver-item x7, instance-entry x6 (cfc 74, 14, 75, 59, 61, 60), talk x3, kill x3 (薩普沙礁棘魚人 1829 / 爪魚人 1828 / 齒魚人 1830), report | duties 死化奇美拉討伐戰 (74), 邪教駐地無限城古堡 (14), ... | 萬辭全書 x1, EXP 0; previous 66638 AND 66241 傳說中的武器工匠 | eobj-interact, instance-duty | blocked: scene-map order-dp only (step 1) |
| 67207 | 再會石綠湖 | 50 | 阿爾卡・佐爾卡 -> 斯里托・卡里托 1013135 @139 | accept, talk, kill (event enemy, BNpcName null), interact-eobj (封印楔石 2005518/2005519, T180), report | - | gil 1078, EXP 400; previous 66638 AND 65964 希望的燈火 | eobj-interact, event-enemies | blocked: scene-map order-dp only (step 3) |

Prerequisites of 66633:
| id | TC name | Lv | steps | QB / rewards | unserved caps | blockers |
|---|---|---|---|---|---|---|
| 65995 | 固執的夾擊戰術 | 20 | accept, talk x5, wait-at-location, quest-battle, report | QB 52 T287; 雕花硬革魔導書 + choice | eobj-interact, quest-battle | data-ready; prerequisite 65994 blocked |
| 65996 | 灑脫的佯攻戰術 | 25 | accept, talk x2, eobj, deliver, emote x3 (跳舞), kill (BNpcName null), report | 紫杉巫書 + choice | emote, eobj-interact, event-enemies | blocked: kill BNpcBase without BNpcName; order-dp only |
| 65997 | 巴術最高級命題的證明 | 30 | accept, deliver-item x6, talk x2, quest-battle, report | QB 53 T288; 雕花山羊革魔導書 + choice, action 中毀滅 172, systemReward other 217 (unnamed, OPEN) | quest-battle | blocked: scene-map order-dp only (steps 4,7) |
| 66049 | 青葉的思考 (MSQ) | 20 | accept, report | 1245 gil, EXP 400; previous 66219/66220/66221 (any) | none (cutscene served) | data-ready:cutscene; already in playable.json (order 88) |
Earlier chain 65987-65994 and 66639: see `work/e26/plan/class-ACN.md` (not re-inventoried).
External previous quests (names MEASURED from class file / coverage): 66241 傳說中的武器工匠 (not in coverage tables), 65964 希望的燈火 (listed-held:cutscene), 66219 森林的意志給我指引, 66220 直至大海吞噬一切, 66221 為了財富為了國家 (all three data-ready:cutscene).

Skill grants by quest (MEASURED, Quest reward column): 中毀滅 172 (65997), 鼓舞激勵之策 185 (66633), 士氣高揚之策 186 (66634), 生命活性法 189 (66637), 野戰治療陣 188 (66638). 66635/66636/66663/67207 grant no action. The repo has no SCH progression file (`data/original-client/progression/` has no SCH.json); the unlock gating of these actions is not wired for SCH (OPEN, not checked beyond file listing).

## Exact blockers (why register.json is empty)
`ClientQuests.FrontServedCapabilities` = guild-join, scene-zone-move, hand-over, cutscene. Every SCH job quest carries at least one of quest-battle (66633, 66635, 66638), eobj-interact (66634, 66636, 66663, 67207), event-enemies (66636, 66637, 67207), instance-duty (66663). The prerequisite 65997 needs quest-battle 53 and is blocked, so even a served 66633 is unreachable for a new character. Required pieces, in order of value: (1) quest-battle runtime (83/84/85/53, enemy layouts are `pack-reference`, names `nameCandidate` only, no enemy action timeline), (2) eobj-interact for T180 / T156 objects, (3) event-enemy kill rules (K2 OPEN) for 66636/66637/67207, (4) instance-duty step for the 66663 relic chain, (5) scene order-dp measurements listed above.

## Evidence labels
- MEASURED: all table fields (file/key above; checker re-derives them).
- INFERRED: none newly introduced. Existing project inference carried: step/todo mapping `SEQ_nn` rule, time-limit unit minutes (quest-battles/*.json).
- OPEN: 65997 systemReward other 217 name; whether the 66636 apparel hand-overs grant gear (sheet shows no item reward); enemy names/actions of QB 83/84/85/53; whether the original grants 66633 only via the 學者 category prompt (job-change UI params 94/1207 meaning); the unlock wiring of 185/186/188/189/172.

## Ran / could not run
Ran: `build_job_sch.py` (read-only sources); `check_job_sch.py` against a scratch overlay (copy of the five source JSONs + scenes + ClientQuests.cs + the staged files): OK; `git apply --check` from repo root: OK. Could not run: .NET build/tests (no C# changed), client or server (forbidden), any live check.
Questions only a live session can answer: whether 66633 offers at the 巴術士 guild for a character that did 65997 + 66049; the quest-battle 83 entry scene (3 vs 2/4/5/9 speaker-join set); whether the 學者 job change prompt appears after the 66633 report.

## FINAL pass
FINAL pass 2026-12-12: see FINAL/READY.md. build_job_sch.py and check_job_sch.py now read the served set from ClientQuests.cs AND event_flow.py instead of a hardcoded snapshot. The checker fails when the set changes until the builder is rerun. The "served-capability snapshot" description above is superseded. Data is unchanged.
