# Lane job-PLD (騎士, Lv30-50 job quests + GLA class prerequisites): STATUS

Result: 11 per-quest inventory files + register.json + checker, as one patch (job-PLD.patch). Everything is INERT: new files only under
data/original-client/quests/e27-job-PLD/, nothing in playable.json / shared lists edited, no code touched. Nothing was run in the client or server.

## What it does
- One file per quest (`e27-job-PLD/<id>.json`, schema e27-job-PLD-quest/1): verbatim TC name, level, previous quests, issuer/receiver NPCs with territory and position,
  steps (seq/type/actors/ToDo text), quest battles + entry scenes, instances, rewards (items, optional items, action, otherReward, unlocks), jobQuest rows
  (unlocked actions/traits/job), the blockers (capabilities not served by the front, definition gates, coverage status) and the embedded verbatim definition from
  definitions-e25d.json with sha256.
- `register.json`: `register` is EMPTY (all 11 quests need an unserved capability or have an open gate); `held` lists each quest with missing capabilities and gates.
- `check_job_pld.py` (run: `python -I -B -X utf8 data/original-client/quests/e27-job-PLD/check_job_pld.py` from repo root): files vs class-GLA-PLD.json and
  definitions-e25d.json, names verbatim, blockers == capability gap vs the intersection of front (event_flow.py SUPPORTED_CAPABILITIES) and rules
  (ClientQuests.cs FrontServedCapabilities) served sets, action locks vs evidence/jobs/quest-locked-actions.json, register/held partition. Result here: PASS (11 files, 0 registered, 11 held).
- Generator: `build_job_pld.py <repo_root>` (writes only under stage/ of this lane).
Switches: none. Files are inert until an integrator merges register.json entries.

## Inventory (MEASURED: class-GLA-PLD.json client-sheet rows + definitions-e25d.json + coverage-arr-e25d.json)
Chain: 65799 蠢動的黑暗 (Lv20) -> 65800 利劍與鐵拳的交鋒 (25) -> 65801 納爾札爾雙劍 (30, last GLA class quest) -> 66591 自由騎士的誓約 (30, previous 65801 and MSQ 66049 青葉的思考, unlocks 騎士 via 騎士之證 otherReward 10)
-> 66592 敬仰的背影 (35) -> 66593 失望、憤怒、責任 (40) -> 66594 勾心鬥角 (45) -> 66595 各懷異心 (45) -> 66596 高舉騎士的聖劍 (50) -> then 67568 尋找聖劍 (50, previous 66596 and MSQ 65964 希望的燈火) and 66656 復甦的上古武器（無鋒劍柯塔納） (50, relic, previous 66596 and 66241 傳說中的武器工匠, not in any plan file).
(65799/65800 are only prerequisites; Lv<30 GLA chain is in the other lanes/e26 plan class-GLA.md.)

| id | name | Lv | NPC (issuer -> receiver) | steps | QB / instances | rewards (action/trait) | missing capabilities (not served) | open gates |
|---|---|---|---|---|---|---|---|---|
| 65801 | 納爾札爾雙劍 | 30 | 密拉(131) -> 密拉; 維蒙德(130), 納爾札爾教團的祭司(145) | accept, talk, kill(2 groups of 3 + area items 毒藥交易帳單/拉爾戈的膽汁), 2x deliver, QB, report | QB 23 (territory 257, entry scene 11) | 榆木石刃棒, 公牛重盾 + choice of 5 | event-enemies, quest-battle | BNpcBase 1240/1241/1242 have no BNpcName |
| 66591 | 自由騎士的誓約 | 30 | 露露茨(131) -> 杰林斯(131); 篝火鐵籠(146) | accept, talk, kill, interact-eobj, deliver, report | none | 深奧之靈 (Action 29), 騎士之證 (job unlock) | eobj-interact, event-enemies | step 3 order-dp; BNpcBase 18/19 names inferred |
| 66592 | 敬仰的背影 | 35 | 杰林斯 -> 杰林斯; 篝火鐵籠(180) | accept, kill(5), report | none | 盾陣 (3542) + trait 忠義精通 | event-enemies | none listed (scene dispatch incomplete) |
| 66593 | 失望、憤怒、責任 | 40 | 杰林斯 -> 杰林斯; 篝火鐵籠(145) | accept, kill(5 怪魚), report | none | 日珥斬 (16457) | event-enemies | BNpcBase 383 name inferred |
| 66594 | 勾心鬥角 | 45 | 杰林斯 -> 杰林斯 | accept, kill 4 groups + 銀胄團的木箱, report | none | none (exp 200) | event-enemies | none listed (scene dispatch incomplete) |
| 66595 | 各懷異心 | 45 | 杰林斯 -> 杰林斯; 指定地點(146) | accept, wait-at-location, QB, report | QB 68 (territory 312, scene 3) | 保護 (27) | eobj-interact, quest-battle | none listed; ALREADY in playable.json at tier D (unreachable), lane file kept as inventory |
| 66596 | 高舉騎士的聖劍 | 50 | 杰林斯 -> 杰林斯; 索爾克扎吉爾(141) | accept, talk, enter-area, QB, report | QB 69 (territory 313, scene 3) | 神聖領域 (30), 英騎戰甲, 精騎裝備箱（品級90） | eobj-interact, quest-battle, scene-zone-move(listed by definition though served) | QB 69 entry only order-dp; step 1 order-dp |
| 67568 | 尋找聖劍 | 50 | 杰林斯 -> 帕帕夏恩(141); 歐文(147) | accept, 4x talk, kill at 指定地點, report | none | 994 gil, exp 400 | event-enemies | step 4 order-dp; content scene 33 unassigned |
| 66656 | 復甦的上古武器（無鋒劍柯塔納） | 50 | 蓋羅爾特(154) -> 蓋羅爾特; 羅薇娜(156) | 20 steps incl. 6 instance-entry | instances: 死化奇美拉討伐戰, 邪教駐地無限城古堡, 海德拉討伐戰, 真 伊弗利特/迦樓羅/泰坦殲滅戰 | 無鋒劍柯塔納, 神聖盾 | eobj-interact, instance-duty | step 1 order-dp; content scenes 11,12,13,16,19,21,25 unassigned |
| 65799, 65800 | 蠢動的黑暗 / 利劍與鐵拳的交鋒 | 20/25 | 密拉 | see files | QB for these see files | none | eobj-interact, hand-over(served), quest-battle / event-enemies, quest-battle | order-dp steps; 65800 K2 kill requirement OPEN |

## Blocker summary (exact)
- Front serves only: cutscene, guild-join, hand-over, scene-zone-move. Every one of the 11 quests needs at least one of event-enemies, eobj-interact, quest-battle, instance-duty. Hence zero registered.
- First hard blocker of the job unlock path: 65799 -> 65801 (quest battle 23, event enemies 1240-1242 with no BNpcName), then 66591 (EObj 篝火鐵籠 interaction, event enemies BNpcBase 18/19 inferred names).
- Quest battles 23, 68, 69: no behaviour/waves/win-lose source (battleBehaviourComplete false); entry for 69 only order-dp.
- Prerequisite MSQ 66049 青葉的思考 (Lv20) and 65964 希望的燈火 (Lv50) are in msq-arr.json; 66241 傳說中的武器工匠 is outside the plan files (OPEN: not inventoried here).
- Skill locks: evidence/jobs/quest-locked-actions.json ties 深奧之靈/盾陣/日珥斬/保護/神聖領域 to 66591/66592/66593/66595/66596 (checker confirms consistency). Interim quest-lock switch behaviour is untouched.
- Enemy displayed names: not bound by this lane; the 'no BNpcName' and 'inferred' gates are taken over verbatim (INFERRED, must be checked with tools/job_audit/check_enemy_names.py after the real bindings exist).

## Evidence labels
MEASURED: all quest fields (class-GLA-PLD.json, definitions-e25d.json, coverage-arr-e25d.json, data/story/jobquests/PLD.json read here; checker re-reads them).
INFERRED: kill-target names flagged in gates, entry placement of QB 23/68/69 (class file label client-lua-static for scenes only).
OPEN: all client behaviour (no live evidence for any of the 11 quests), exp amounts (formula not recovered; expFactor only), 66241, kill-credit timing.

## Ran / not ran
Ran: build_job_pld.py (reads repo, writes stage/), check_job_pld.py PASS, git apply --check of job-PLD.patch. Not run: .NET build/tests, any client or server, run-suites.sh.
Question for a live session: is the client's GLA 30 -> PLD unlock gated only by 騎士之證 / 66591 completion on 7.3 TC, and does QB 23 (territory 257) start from scene 11 after the second deliver step?

## FINAL pass
FINAL pass 2026-12-12: see FINAL/READY.md. The patch is unchanged (stage checker working copy normalised to LF). Checker PASS after a real apply in scratch.
