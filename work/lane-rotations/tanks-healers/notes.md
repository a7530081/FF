# Rotation research notes: tanks and healers (Lv1-100)

Game version: TC client 2026.11.05 (7.3-era data). The local TC sheets (T1) decide which actions/levels exist; guides (T2/T3) only decide ordering and priorities. Machine data: rotations.json (built by build.py from data/jobs/rotations/*.json, work/job_rotations/jobdata, data/jobs/generated; ladders.py holds the role ladders).

## How to read rotations.json

- jobs.<KEY>: role, level_range, sources, open_questions, action_table (id -> name, level, quest_locked, gcd, cast/recast, MP, range, AoE shape, combo_from, potency_steps[{from,to,values}] parsed from TC ActionTransient text, hidden_followup flag, tooltip), upgrade_chains (trait ReplaceAction: base -> [{level, action_id}]), transforms (buttons that change while a status is up), policy[], per_level{1..100}, brackets_prose[].
- per_level[L] is the executable answer for level L: owned_action_ids (castable ids at L after upgrade chains), new_actions/new_traits at exactly L, st_priority (ordered; last entry is an unconditional or enemy-count-only GCD, synthetic_fallback marks a filler borrowed from an earlier bracket), st_priority_full_INF (burst, upkeep, resource, single-target merged, moving oGCDs dropped; heuristic, not source-ordered), aoe_priority + aoe_min_targets, opener, burst, resources{resource,upkeep,movement}, ladder{stance,pull,interrupt,stun,taunt,mit_light,party_mit,invuln,self_heal,single_*,aoe_*,regen,raise,cleanse,mp,burst_dps}, solo{structured thresholds, owned self_mitigation/invuln/self_heal/pull/burst ids, text}.
- Rules are {rule, action_id, name, condition (AND-joined), is_gcd, basis}. All action ids were resolved through the sheet upgrade chains at that level; a validation run over every job and level found no rule or ladder id that is not castable at its level and no level without a basic ST GCD (validate2.py).
- brackets_prose[] keeps the earlier lane's bracket text (when/note/arithmetic, role_rules enmity/mitigation/healing/mp/raise/cleanse prose rules, thresholds arithmetic) for reference; it is not level-resolved.
- Entries: GLA, MRD, CNJ are classes (Lv1-30); PLD, WAR, WHM are jobs entered at Lv30 (use the class entry below 30). DRK, GNB, SCH, SGE job entries start at Lv1 (TC sheet: these jobs are Lv1 starts in this client). AST starts at Lv30. ACN is excluded: in the TC sheet ACN is the Summoner class (carbuncle/gem kit with no Bio); Scholar is its own Lv1 job with its own Ruin/Bio ids (17869/17864).
- Condition vocabulary: conditionVocabulary in data/jobs/rotations/<job>.json. Additions (INF): self.hp.pct, enemies.attacking.me, under_attack, combat.imminent, ally.tank.hp.pct, party.members.hp.pct<=N count>=K, incoming.knockback, incoming.tankbuster, incoming.raidwide, incoming.lethal, gauge names as in each job. Several ladder conditions are free text (e.g. stacked, after Helios, heavy raid damage) and need an implementer decision.

## Tiers
T1 = installed TC sheets; T2 = official job guides (TC page has no rotation, mechanics only); T3 = community guides (The Balance, Icy Veins, Gamer Escape, 灰機 Wiki etc.).

## Sources per job (retrieved 2026-12-04 by the earlier research lane; fetchStatus as recorded)

### GLA (劍術士 / Gladiator), role tank, Lv1-30, 6 brackets
Rule basis counts: {'inferred': 26, 'sourced': 43}

| id | source | tier | patch | fetch | url |
|---|---|---|---|---|---|
| S1 | TC local Action/Trait/ActionTransient sheets | T1 local sheet | 2026.11.05.0000.0000 | read | local:D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd (Action, ActionTransient decoded per level with t |
| S2 | TC official job guide: Paladin | T2 official (TC) | level-100 kit | fetched (HTTP 200) | https://www.ffxiv.com.tw/web/intro/guide/battle/paladin/ |
| S3 | Global official job guide: Paladin | T2 official (global) | 7.5-era level-100 values (Last Update field blank) | fetched (HTTP 200) | https://na.finalfantasyxiv.com/jobguide/paladin/ |
| S4 | The Balance: Paladin basic guide | T3 community guide | 7.4 (updated 17 Dec 2025) | fetched (HTTP 200) | https://www.thebalanceffxiv.com/jobs/tanks/paladin/basic-guide/ |
| S5 | The Balance: Paladin leveling guide | T3 community guide | 7.4 (updated 17 Dec 2025) | fetched (HTTP 200) | https://thebalanceffxiv.com/jobs/tanks/paladin/leveling-guide |
| S6 | ffxivguild.com: Gladiator leveling guide (ShB updated) | T3 community guide | Shadowbringers 5.x (edited Oct 2020); page sidebar shows Dawntrail | fetched (HTTP 200) | https://ffxivguild.com/?p=8223 |
| S7 | Console Games Wiki: Paladin Guide | T3 community guide | page footer 21 Oct 2026, images named 7-5; no explicit patch | fetched (HTTP 200) | https://ffxiv.consolegameswiki.com/wiki/Paladin_Guide |
| S8 | Console Games Wiki: Tank Guide | T3 community guide | page footer 13 Oct 2026; no patch | fetched (HTTP 200) | https://ffxiv.consolegameswiki.com/wiki/Tank_Guide |
| S9 | The Balance: Paladin advanced guide | T3 community guide | 7.0 (reviewed 14 Jul 2024) | fetched (HTTP 200) | https://www.thebalanceffxiv.com/jobs/tanks/paladin/advanced-guide/ |
| S10 | The Balance: Paladin skills overview (defensives/utility) | T3 community guide | 7.4 (updated 17 Dec 2025) | fetched (HTTP 200) | https://www.thebalanceffxiv.com/jobs/tanks/paladin/skills-overview/ |
| S11 | The Balance: Paladin openers | T3 community guide | 7.4 (updated 17 Dec 2025) | fetched (HTTP 200), opener is an image o | https://www.thebalanceffxiv.com/jobs/tanks/paladin/openers/ |
| S12 | The Balance: Paladin overview index | T3 community guide | 7.4 | fetched (HTTP 200) | https://www.thebalanceffxiv.com/jobs/tanks/paladin/ |
| F1 | Icy Veins: Paladin leveling | T3 community guide | 7.55 | failed HTTP 403 | https://www.icy-veins.com/ffxiv/paladin-leveling |
| F2 | Icy Veins: Introduction to tanking | T3 community guide |  | failed HTTP 403 | https://www.icy-veins.com/ffxiv/introduction-to-tanking |
| F3 | 灰機 Wiki: 騎士 | T3 community (灰機 Wiki) |  | failed HTTP 403 (also WebSearch for the  | https://ff14.huijiwiki.com/wiki/%E9%AA%91%E5%A3%AB |
| F4 | Gamer Escape: PLD ability guide (Urthdigger) | T3 community guide |  | failed HTTP 403 | https://ffxiv.gamerescape.com/wiki/Guide:PLD_Ability_Guide_by_Urthdigger |
| F5 | The Balance: Paladin intermediate and mitigation pages (guessed URLs) | T3 community guide |  | failed HTTP 404 (pages do not exist) | https://www.thebalanceffxiv.com/jobs/tanks/paladin/intermediate-guide/ ; .../paladin/mitigation/ |

Patch / disagreement notes: Installed TC data is the 7.3-era client (2026.11.05) with Lv100 kit (絕對統治 Lv96, 榮耀之劍 Lv100). The Balance guides are 7.4 (Dec 2025) and the global job guide values are described as 7.5-era; the TC sheet decides which actions and levels exist. Differences seen: Cover range sheet 20 m vs The Balance 10 y (S10); Reprisal duration text differs between S7 (10 s) and S10 (15 s) and is unresolved in the sheet; trait text says Sheltron lasts 6 s from Lv74 and 聖光幕簾 heals from Lv88 while the per-level decode switches at Lv76 and Lv90: levels are taken from decode where it matters (not rule-critical). S6 (ffxivguild GLD guide) is Shadowbringers-era; the GLA kit in the sheet has the same level-1-30 actions so its ordering is still used, but its thresholds (3 min / 4+ preferred) disagree with the potency arithmetic (2 targets) and both are recorded. The Balance leveling guide (S5) says Lv15 Shield Lob/Provoke exist and that FoF should be late-weaved; these match the sheet. Class covers Lv1-30; actions of the job above Lv30 listed in the class file (預警, 厄運流轉, ...) are ignored.

Open questions:
- Opener sequence: S11 gives it as an image only; TC and global guides give none. Not recorded; the burst rules already encode FoF -> Imperator/Requiescat -> Confiteor chain -> Goring Blade -> Honor.
- Tank-buster mitigation order, Shirk hand-off timing, Divine Veil/Passage of Arms timing: no fetched source gives timing. Tagged inferred/recall; need encounter scripting data.
- When both Divine Might and Requiescat are active the sheet applies Divine Might and S5 (Lv90 entry) says only Divine Might is consumed; assumed identical at Lv68-89 (not separately sourced).
- Oath gauge cap (100) and exact Sheltron/Intervention cooldown semantics are not in the sheet text; treated as recall.
- MP units: sheet mp values 20 (Holy Spirit) and 40 (Clemency) are read as hundreds of MP (2000/4000 before the Lv64 halving trait, 1000/2000 after) because S3/S10 give 1000/2000. Not verified against another sheet column.
- Blade chain ids 25748-25750 and Blade of Honor 36922 were resolved from the Action sheet (Lv90/Lv90/Lv90/Lv100); they are absent from the prepared jobdata.
- huiji and Icy Veins pages were unreachable (HTTP 403), so no 灰機 Wiki cross-check was done.

### PLD (騎士 / Paladin), role tank, Lv30-100, 14 brackets
Rule basis counts: {'sourced': 384, 'inferred': 101, 'recall': 34}

| id | source | tier | patch | fetch | url |
|---|---|---|---|---|---|
| S1 | TC local Action/Trait/ActionTransient sheets | T1 local sheet | 2026.11.05.0000.0000 | read | local:D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd (Action, ActionTransient decoded per level with t |
| S2 | TC official job guide: Paladin | T2 official (TC) | level-100 kit | fetched (HTTP 200) | https://www.ffxiv.com.tw/web/intro/guide/battle/paladin/ |
| S3 | Global official job guide: Paladin | T2 official (global) | 7.5-era level-100 values (Last Update field blank) | fetched (HTTP 200) | https://na.finalfantasyxiv.com/jobguide/paladin/ |
| S4 | The Balance: Paladin basic guide | T3 community guide | 7.4 (updated 17 Dec 2025) | fetched (HTTP 200) | https://www.thebalanceffxiv.com/jobs/tanks/paladin/basic-guide/ |
| S5 | The Balance: Paladin leveling guide | T3 community guide | 7.4 (updated 17 Dec 2025) | fetched (HTTP 200) | https://thebalanceffxiv.com/jobs/tanks/paladin/leveling-guide |
| S6 | ffxivguild.com: Gladiator leveling guide (ShB updated) | T3 community guide | Shadowbringers 5.x (edited Oct 2020); page sidebar shows Dawntrail | fetched (HTTP 200) | https://ffxivguild.com/?p=8223 |
| S7 | Console Games Wiki: Paladin Guide | T3 community guide | page footer 21 Oct 2026, images named 7-5; no explicit patch | fetched (HTTP 200) | https://ffxiv.consolegameswiki.com/wiki/Paladin_Guide |
| S8 | Console Games Wiki: Tank Guide | T3 community guide | page footer 13 Oct 2026; no patch | fetched (HTTP 200) | https://ffxiv.consolegameswiki.com/wiki/Tank_Guide |
| S9 | The Balance: Paladin advanced guide | T3 community guide | 7.0 (reviewed 14 Jul 2024) | fetched (HTTP 200) | https://www.thebalanceffxiv.com/jobs/tanks/paladin/advanced-guide/ |
| S10 | The Balance: Paladin skills overview (defensives/utility) | T3 community guide | 7.4 (updated 17 Dec 2025) | fetched (HTTP 200) | https://www.thebalanceffxiv.com/jobs/tanks/paladin/skills-overview/ |
| S11 | The Balance: Paladin openers | T3 community guide | 7.4 (updated 17 Dec 2025) | fetched (HTTP 200), opener is an image o | https://www.thebalanceffxiv.com/jobs/tanks/paladin/openers/ |
| S12 | The Balance: Paladin overview index | T3 community guide | 7.4 | fetched (HTTP 200) | https://www.thebalanceffxiv.com/jobs/tanks/paladin/ |
| F1 | Icy Veins: Paladin leveling | T3 community guide | 7.55 | failed HTTP 403 | https://www.icy-veins.com/ffxiv/paladin-leveling |
| F2 | Icy Veins: Introduction to tanking | T3 community guide |  | failed HTTP 403 | https://www.icy-veins.com/ffxiv/introduction-to-tanking |
| F3 | 灰機 Wiki: 騎士 | T3 community (灰機 Wiki) |  | failed HTTP 403 (also WebSearch for the  | https://ff14.huijiwiki.com/wiki/%E9%AA%91%E5%A3%AB |
| F4 | Gamer Escape: PLD ability guide (Urthdigger) | T3 community guide |  | failed HTTP 403 | https://ffxiv.gamerescape.com/wiki/Guide:PLD_Ability_Guide_by_Urthdigger |
| F5 | The Balance: Paladin intermediate and mitigation pages (guessed URLs) | T3 community guide |  | failed HTTP 404 (pages do not exist) | https://www.thebalanceffxiv.com/jobs/tanks/paladin/intermediate-guide/ ; .../paladin/mitigation/ |

Patch / disagreement notes: Installed TC data is the 7.3-era client (2026.11.05) with Lv100 kit (絕對統治 Lv96, 榮耀之劍 Lv100). The Balance guides are 7.4 (Dec 2025) and the global job guide values are described as 7.5-era; the TC sheet decides which actions and levels exist. Differences seen: Cover range sheet 20 m vs The Balance 10 y (S10); Reprisal duration text differs between S7 (10 s) and S10 (15 s) and is unresolved in the sheet; trait text says Sheltron lasts 6 s from Lv74 and 聖光幕簾 heals from Lv88 while the per-level decode switches at Lv76 and Lv90: levels are taken from decode where it matters (not rule-critical). S6 (ffxivguild GLD guide) is Shadowbringers-era; the GLA kit in the sheet has the same level-1-30 actions so its ordering is still used, but its thresholds (3 min / 4+ preferred) disagree with the potency arithmetic (2 targets) and both are recorded. The Balance leveling guide (S5) says Lv15 Shield Lob/Provoke exist and that FoF should be late-weaved; these match the sheet.

Open questions:
- Opener sequence: S11 gives it as an image only; TC and global guides give none. Not recorded; the burst rules already encode FoF -> Imperator/Requiescat -> Confiteor chain -> Goring Blade -> Honor.
- Tank-buster mitigation order, Shirk hand-off timing, Divine Veil/Passage of Arms timing: no fetched source gives timing. Tagged inferred/recall; need encounter scripting data.
- When both Divine Might and Requiescat are active the sheet applies Divine Might and S5 (Lv90 entry) says only Divine Might is consumed; assumed identical at Lv68-89 (not separately sourced).
- Oath gauge cap (100) and exact Sheltron/Intervention cooldown semantics are not in the sheet text; treated as recall.
- MP units: sheet mp values 20 (Holy Spirit) and 40 (Clemency) are read as hundreds of MP (2000/4000 before the Lv64 halving trait, 1000/2000 after) because S3/S10 give 1000/2000. Not verified against another sheet column.
- Blade chain ids 25748-25750 and Blade of Honor 36922 were resolved from the Action sheet (Lv90/Lv90/Lv90/Lv100); they are absent from the prepared jobdata.
- huiji and Icy Veins pages were unreachable (HTTP 403), so no 灰機 Wiki cross-check was done.

### MRD (斧術士 / Marauder), role tank, Lv1-30, 6 brackets
Rule basis counts: {'sourced': 44, 'inferred': 26}

| id | source | tier | patch | fetch | url |
|---|---|---|---|---|---|
| S1 | TC local Action/Trait/ActionTransient sheets | T1 local sheet | 2026.11.05.0000.0000 | read | local:D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd (Action, ActionTransient decoded per level with t |
| S2 | The Balance: Warrior leveling guide | T3 community guide | 7.4 (last updated 27 Dec 2025; changelog newest 18 Jul 2024) | fetched (HTTP 200) | https://thebalanceffxiv.com/jobs/tanks/warrior/leveling-guide |
| S3 | ffxivguild.com: Marauder leveling guide (ShB updated) | T3 community guide | Shadowbringers (Sep-Oct 2020) | fetched (HTTP 200) | https://ffxivguild.com/?p=8222 |
| S4 | Console Games Wiki: Marauder | T3 community guide | unstated | fetched (HTTP 200) | https://ffxiv.consolegameswiki.com/wiki/Marauder |
| S5 | Console Games Wiki: Tank Guide | T3 community guide | unstated | fetched (HTTP 200) | https://ffxiv.consolegameswiki.com/wiki/Tank_Guide |
| S6 | The Balance: Warrior basic guide | T3 community guide | 7.4 (updated 27 Dec 2025) | fetched (HTTP 200) | https://thebalanceffxiv.com/jobs/tanks/warrior/basic-guide |
| S7 | The Balance: Warrior skills overview | T3 community guide | 7.4 (updated 27 Dec 2025) | fetched (HTTP 200) | https://www.thebalanceffxiv.com/jobs/tanks/warrior/skills-overview/ |
| S8 | Aeloria Codex: warrior leveling | T3 community guide | unstated | fetched (HTTP 200) | https://aeloria-codex.github.io/warrior-leveling.html |
| F1 | Icy Veins Warrior leveling | T3 community guide | 7.4 | failed HTTP 403 (both hosts) | https://icy-veins.com/ffxiv/warrior-leveling ; https://www.icy-veins.com/ffxiv/warrior-leveling |
| F2 | 灰機 Wiki 战士 | T3 community (灰機 Wiki) |  | failed HTTP 403 | https://ff14.huijiwiki.com/wiki/%E6%88%98%E5%A3%AB |

Patch / disagreement notes: Installed TC data is the 7.3-era client (2026.11.05). Sources: The Balance Warrior leveling guide (S2, 7.4, updated 27 Dec 2025) covers Lv1-30 in four lines only; ffxivguild (S3) is Shadowbringers (Oct 2020); the Console Games Wiki Marauder page (S4) is undated and prints Heavy Swing 150 in its table but 240 in the core-mechanics text (the sheet gives 150 at Lv1-83); the Tank Guide (S5) is undated. S4 prints Reprisal 15 s while the decoded sheet gives 10 s until Lv98. The Lv30 class quest unlocks Warrior; 戰慄 (40) is already in the MRD class list at Lv30 and the class covers Lv1-30. Tank stance, Provoke, Shirk and mitigation timing are not covered by The Balance WAR pages: those rules use S3/S4/S5 and the sheet.

Open questions:
- The Marauder has no stance before Lv10 in the sheet; whether a separate main-tank/off-tank stance release (S3 mentions "release") matters for the auto-cast planner is unresolved (action 48 re-press toggles it).
- Berserk stack consumption (3 stacks) is stated only in the tooltip; which weaponskills consume a stack was not sourced.
- Rampart/Reprisal thresholds (3+ and 4+ enemies on me) are implementer choices; no fetched source gives pack-size triggers.
- S4 and the sheet disagree on Reprisal duration (15 s vs 10 s).
- Aggro-related rules cite S3 (Shadowbringers) and S5 (undated).

### WAR (戰士 / Warrior), role tank, Lv30-100, 15 brackets
Rule basis counts: {'sourced': 581, 'inferred': 59, 'recall': 12}

| id | source | tier | patch | fetch | url |
|---|---|---|---|---|---|
| S1 | TC local Action/Trait/ActionTransient sheets | T1 local sheet | 2026.11.05.0000.0000 | read | local:D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd (Action, ActionTransient decoded per level with t |
| S2 | The Balance: Warrior leveling guide | T3 community guide | 7.4 (last updated 27 Dec 2025) | fetched (HTTP 200) | https://thebalanceffxiv.com/jobs/tanks/warrior/leveling-guide |
| S3 | The Balance: Warrior basic guide | T3 community guide | 7.4 (last updated 27 Dec 2025) | fetched (HTTP 200) | https://thebalanceffxiv.com/jobs/tanks/warrior/basic-guide |
| S4 | The Balance: Warrior intermediate guide | T3 community guide | 7.4 (last updated 27 Dec 2025) | fetched (HTTP 200) | https://www.thebalanceffxiv.com/jobs/tanks/warrior/intermediate-guide/ |
| S5 | The Balance: Warrior skills overview | T3 community guide | 7.4 (last updated 27 Dec 2025) | fetched (HTTP 200) | https://www.thebalanceffxiv.com/jobs/tanks/warrior/skills-overview/ |
| S6 | The Balance: Warrior advanced guide (navigation page) | T3 community guide | 7.4 (27 Dec 2025) | fetched (HTTP 200); contains no rotation | https://www.thebalanceffxiv.com/jobs/tanks/warrior/advanced-guide/ |
| S7 | Global official job guide: Warrior | T2 official (global) | 7.5-era level-100 values | fetched (HTTP 200) | https://na.finalfantasyxiv.com/jobguide/warrior/ |
| S8 | TC official job guide: Warrior | T2 official (TC) | TC current | fetched (HTTP 200) | https://www.ffxiv.com.tw/web/intro/guide/battle/warrior/ |
| S9 | Console Games Wiki: Warrior Guide (Shadowbringers, obsolete) | T3 community guide | Shadowbringers; page states WAR content removed in 6.0 | fetched (HTTP 200) | https://ffxiv.consolegameswiki.com/wiki/Warrior_Guide |
| S10 | Console Games Wiki: Tank Guide | T3 community guide | unstated | fetched (HTTP 200) | https://ffxiv.consolegameswiki.com/wiki/Tank_Guide |
| F1 | Icy Veins Warrior leveling | T3 community guide | 7.4 | failed HTTP 403 (both hosts) | https://icy-veins.com/ffxiv/warrior-leveling ; https://www.icy-veins.com/ffxiv/warrior-leveling |
| F2 | 灰機 Wiki 战士 | T3 community (灰機 Wiki) |  | failed HTTP 403 | https://ff14.huijiwiki.com/wiki/%E6%88%98%E5%A3%AB |
| F3 | Aeloria Codex warrior-leveling | T3 community guide | unstated | fetched (HTTP 200); no level breakdown,  | https://aeloria-codex.github.io/warrior-leveling.html |

Patch / disagreement notes: Installed TC data is the 7.3-era client (2026.11.05) with the Lv100 kit. S2-S5 are The Balance 7.4 (27 Dec 2025; the WAR pages changelog was last substantively edited 18 Jul 2024); S6 is a navigation page (the optimisation content is in an external Google Doc the guide says is unsupported, not fetched); S7 global is 7.5-era; S9 Console Games Wiki Warrior Guide is Shadowbringers and states it is obsolete (content removed from 6.0). Disagreements: Primal Rend and Primal Ruination (sheet 700 first target and others -50%; 780 for Ruination) vs global 800 and S5 -70% falloff for Rend; Reprisal duration 10 s in the sheet until Lv98; S9 (ShB) advises avoiding Infuriate inside IR at Lv80+ while S2 (7.4, patch 6.1+) says Inner Chaos does not consume IR stacks; S9 says Upheaval cost 20 gauge, the sheet row 7387 has no cost; S2 calls Primal Rend an oGCD slot but sheet row 25753 is a GCD; S4 prints Equilibrium 1,200 then 1,000; the Balance 7.4 basic guide puts Overpower+Mythril at 3 targets while the Lv40-49 S2 text puts Mythril ahead at 2. Names of statuses are TC names. The TC sheet decides which actions and levels exist. Surging Tempest source text is 10% for 30 s stackable to 60 s (S2/S3).

Open questions:
- Surging Tempest upkeep at Lv40-49 single target (only the AoE combo grants it before Storm's Eye at Lv50): arithmetic says break-even, no source.
- The step order of the WAR opener after Tomahawk/Infuriate comes from a search-result snippet of S2 and is marked recall; the fetched page text only says the opener changes at Lv70/80/90/100. The Balance opener graphics are not text.
- Beast Gauge gain at Lv35 is Maim +10, Storm's Path +20, Storm's Eye +10; Mythril Tempest +20 from Lv74 (traits 249/268); from sheet text. Gauge cap 100 assumed (S3 prints "never reach 110"). Not verified against client behaviour.
- Primal Rend falloff (sheet 50% vs S5 70%) and Primal Ruination potency (sheet 780 vs global 800) unreconciled.
- Nascent Flash/Bloodwhetting shared timer 25 s is from S5; the sheet row 16464 shows cdGroup 7 and recast 25 s, consistent, but Raw Intuition (3551) uses recast 25 s too.
- Holmgang cast conditions (target self, not on a distant/dead target) come from S4 macro advice; planner semantics unspecified.
- No fetched source states a tank-buster mitigation order beyond the S4 example; the sequence Rampart, Vengeance, Raw Intuition/Bloodwhetting is the implementer's (all multiplicative).
- Enmity rules rely on S10 (undated) and S9 (ShB); The Balance WAR pages do not cover stance behaviour.

### DRK (暗黑騎士 / Dark Knight), role tank, Lv1-100, 13 brackets
Rule basis counts: {'inferred': 36, 'sourced': 259, 'recall': 100}

| id | source | tier | patch | fetch | url |
|---|---|---|---|---|---|
| S1 | TC local Action/Trait sheets | T1 local sheet | 2026.11.05.0000.0000 | read | local:D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd (Action, ActionTransient, Trait) |
| S2 | The Balance: Dark Knight Leveling Guide | T3 community guide | 7.5 (updated 14 Aug 2026) | fetched, HTTP 200 | https://thebalanceffxiv.com/jobs/tanks/dark-knight/leveling-guide |
| S3 | The Balance: Dark Knight Basic Guide | T3 community guide | 7.5 (updated 14 Aug 2026) | fetched, HTTP 200 | https://thebalanceffxiv.com/jobs/tanks/dark-knight/basic-guide |
| S4 | The Balance: Dark Knight Advanced Guide | T3 community guide | 7.5 (updated 14 Aug 2026) | fetched, HTTP 200 | https://thebalanceffxiv.com/jobs/tanks/dark-knight/advanced-guide |
| S5 | Square Enix NA Job Guide: Dark Knight | T2 official (global) | 7.5 (Lv100) | fetched, HTTP 200 | https://na.finalfantasyxiv.com/jobguide/darkknight/ |
| S6 | TC official Dark Knight guide | T2 official (TC) | 7.x | fetched, HTTP 200 (slug 'dark_knight' ga | https://www.ffxiv.com.tw/web/intro/guide/battle/darkknight/ |
| S7 | The Balance: Gunbreaker Leveling Guide | T3 community guide | 7.4 | fetched, HTTP 200 | https://thebalanceffxiv.com/jobs/tanks/gunbreaker/leveling-guide |
| S8 | The Balance: Gunbreaker Basic Guide | T3 community guide | 7.4 | fetched, HTTP 200 | https://thebalanceffxiv.com/jobs/tanks/gunbreaker/basic-guide |
| S9 | Failed attempts | T3 community guide | n/a | HTTP 404 / 403 / 403 / 404 | https://www.thebalanceffxiv.com/jobs/tank/dark-knight/basic-guide/ (wrong slug), https://www.icy-veins.com/ffx |
| S11 | Console Games Wiki: Dark Knight | T3 community guide | current wiki | fetched, HTTP 200 (first 100000 chars re | https://ffxiv.consolegameswiki.com/wiki/Dark_Knight |
| S10 | Web search: Balance dark knight guide | T3 community guide | n/a | searched | (WebSearch generic query) |

Patch / disagreement notes: Local data is TC 7.3-era (2026.11.05 client); S2-S5 are 7.5 (Aug 2026) so some post-7.3 wording may differ. Sheet wins: TBN recast 15s, Living Shadow 20s, Dark Arts pays for Flood/Edge only, 暗血II (+10 per hit during 嗜血) at Lv66 (S2 says Lv62), Shadowbringer needs 暗黑 and has no HP/MP cost in the sheet. Name map: 暗黑波動/暗黑鋒=Flood/Edge of Darkness (Flood/Edge of Shadow from Lv74), 血濺=Bloodspiller, 寂滅=Quietus, 血亂=Delirium, 掠影示現=Living Shadow, 掠影的蔑視=Disesteem, 獻奉=Oblation, 暗影衛=Shadowed Vigil, 暗影使者=Shadowbringer. NOTE: TC 深惡痛絕 is Grit (stance), not Delirium.

Open questions:
- Lv1-29 is a sync-only bracket (start level 30 sourced from S11).
- GCD potencies of 重斬/吸收斬/噬魂斬/剛魂 below Lv84 are level-conditional binary in the sheet; AoE thresholds below Lv74 rely on S2.
- Salted Earth has no sourced threshold below Lv100 (S2 gives none); used on cooldown (S4).
- MP cap (10000) and 暗血 cap (100) are recall.
- Status row ids not cited; statuses by TC name (暗黑, 暗技, 血亂, 掠影的蔑視預備, 行屍走肉).
- `!tank.has_enmity` uses '!' for negation of the vocabulary form tank.has_enmity; declared in this file's conditionVocabulary extension.
- Oblation/Dark Missionary/Reprisal usage numbers beyond the sheet are recall.
- Shirk usage has no source detail.

### GNB (絕槍戰士 / Gunbreaker), role tank, Lv1-100, 18 brackets
Rule basis counts: {'inferred': 83, 'sourced': 324, 'recall': 133}

| id | source | tier | patch | fetch | url |
|---|---|---|---|---|---|
| S1 | TC local Action/Trait sheets | T1 local sheet | 2026.11.05.0000.0000 | read | local:D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd (Action, ActionTransient, Trait) |
| S2 | The Balance: Gunbreaker Leveling Guide | T3 community guide | 7.4 (last updated 11 Feb 2026) | fetched, HTTP 200 | https://thebalanceffxiv.com/jobs/tanks/gunbreaker/leveling-guide |
| S3 | The Balance: Gunbreaker Basic Guide | T3 community guide | 7.4 | fetched, HTTP 200 | https://thebalanceffxiv.com/jobs/tanks/gunbreaker/basic-guide |
| S4 | Square Enix NA Job Guide: Gunbreaker | T2 official (global) | 7.5 (Lv100) | fetched, HTTP 200 | https://na.finalfantasyxiv.com/jobguide/gunbreaker/ |
| S5 | TC official Gunbreaker guide | T2 official (TC) | 7.x | fetched, HTTP 200 | https://www.ffxiv.com.tw/web/intro/guide/battle/gunbreaker/ |
| S6 | Console Games Wiki: Gunbreaker Guide | T3 community guide | 6.0 retired page | fetched, HTTP 200 | https://ffxiv.consolegameswiki.com/wiki/Gunbreaker_Guide |
| S7 | Icy Veins: Gunbreaker leveling | T3 community guide | 7.4 | HTTP 403 | https://www.icy-veins.com/ffxiv/gunbreaker-leveling |
| S8 | 灰機 Wiki: 绝枪战士 | T3 community (灰機 Wiki) | n/a | HTTP 403 | https://ff14.huijiwiki.com/wiki/绝枪战士 |
| S9 | The Balance: wrong-slug attempt | T3 community guide | n/a | HTTP 404 | https://www.thebalanceffxiv.com/jobs/tank/gunbreaker/basic-guide/ |
| S11 | Console Games Wiki: Gunbreaker | T3 community guide | current wiki | fetched, HTTP 200 (first 100000 chars re | https://ffxiv.consolegameswiki.com/wiki/Gunbreaker |
| S10 | Web search: Balance gunbreaker guide | T3 community guide | n/a | searched | (WebSearch generic query) |

Patch / disagreement notes: Local data is TC 7.3-era (2026.11.05); S2/S3 are 7.4, S4 is 7.5-ish Lv100. The sheet wins: 烈牙 has no charges, cartridge cap is 2 (3 from Lv88) with no Bloodfest cap-6 mechanism, 倍攻 shows cartridge cost 1 where S3 says 2, 剛玉之心 wording differs. Name map: 利刃斬 Keen Edge, 殘暴彈 Brutal Shell, 迅連斬 Solid Barrel, 爆發擊 Burst Strike, 烈牙/猛獸爪/凶禽爪 Gnashing Fang/Savage Claw/Wicked Talon, 續劍 Continuation (撕喉 Jugular Rip, 裂膛 Abdomen Tear, 穿目 Eye Gouge), 音速破 Sonic Break, 血壤 Bloodfest, 倍攻 Double Down, 崛起之心/支配之心/終結之心 Reign of Beasts/Noble Blood/Lion Heart, 王家之盾 Royal Guard. Startable range: retail GNB is unlocked at Lv60 (S11 Console Games Wiki); the sheet gives Lv1 unlocks for sync use.

Open questions:
- GNB start level 60 comes from S11 (community wiki), S4 does not state it. Brackets Lv1-59 are marked startable=false.
- Cartridge cost of 倍攻 (sheet 1 vs S3 2) unresolved for the client.
- Cartridges granted by 血壤 before Lv88 are unresolved in the sheet (tooltip number is conditional).
- Sonic Break / Gnashing Fang AoE cutoffs come from S2 and depend on enemy HP; thresholds are enemy-count conditions only.
- GCD potencies of 利刃斬/殘暴彈/迅連斬/爆發擊 below their trait levels are level-conditional in the sheet and unresolved.
- Status row ids not cited; statuses by TC name (無情, 音速破預備, 撕喉預備, 心有靈獅, 王家之盾).
- Opener beyond the S3 prose timing note (images/macro) not captured; Lv1-59 sync openers not sourced.
- Provoke/Shirk usage timing is recall beyond S2/S3 effect statements.

### CNJ (幻術士 / Conjurer), role healer, Lv1-29, 4 brackets
Rule basis counts: {'sourced': 20, 'inferred': 3, 'recall': 7}

| id | source | tier | patch | fetch | url |
|---|---|---|---|---|---|
| S1 | TC local Action/Trait sheets (CNJ/WHM) | T1 local sheet | 2026.11.05 client (7.3-era data) | read | local:D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd (Action, Trait) via work/job_rotations/jobdata/CN |
| B_WHM_LV | The Balance: White Mage Leveling Guide | T3 community guide | Patch 7.3 (page header says updated 7 Aug 2025) | fetched HTTP 200 | https://thebalanceffxiv.com/jobs/healers/white-mage/leveling-guide |
| B_WHM_BASIC | The Balance: White Mage basic guide | T3 community guide | Patch 7.3 (updated 7 Aug 2025, opener note 15 Sep 2025) | fetched HTTP 200 | https://www.thebalanceffxiv.com/jobs/healers/white-mage/basic-guide/ |
| B_WHM_OPEN | The Balance: White Mage openers | T3 community guide | Patch 7.4 (page header) | fetched HTTP 200 | https://thebalanceffxiv.com/jobs/healers/white-mage/openers |
| G_WHM | Global official job guide: White Mage | T2 official (global) | 7.5-ish, Lv100 values | fetched HTTP 200 | https://na.finalfantasyxiv.com/jobguide/whitemage/ |
| T_WHM | TC official job guide: White Mage | T2 official (TC) | TC level 100 | fetched HTTP 200 | https://www.ffxiv.com.tw/web/intro/guide/battle/whitemage/ |
| C_WIKI | Gamer Escape / Console Games Wiki: White Mage | T3 community guide | unspecified (action list through Lv100) | fetched HTTP 200 (first 100000 of 128688 | https://ffxiv.consolegameswiki.com/wiki/White_Mage |
| A_AEL | aeloria-codex: white mage leveling | T3 community guide | not stated (Dawntrail-era) | fetched HTTP 200 | https://aeloria-codex.github.io/white-mage-leveling.html |
| X_HJ_WHM | 灰機 Wiki: 白魔法师 | T3 community (灰機 Wiki) | unknown | HTTP 403 | https://ff14.huijiwiki.com/wiki/白魔法师 |
| X_IV_WHM | Icy Veins: White Mage DPS rotation / healing priority / leveling | T3 community guide | 7.2-7.55 (search listing) | HTTP 403 on all three | https://icy-veins.com/ffxiv/white-mage-dps-rotation-for-healers ; https://icy-veins.com/ffxiv/white-mage-pve-h |

Patch / disagreement notes: Installed TC data is the 2026.11 client (7.3-era). Fetched guides: The Balance leveling and basic pages show Patch 7.3 (updated 7 Aug 2025; internal changelog entry 29 Jul 2024), The Balance openers shows 7.4; global job guide is 7.5-ish; consolegameswiki lists unlock levels. Disagreements: (1) Afflatus Misery potency: Balance basic 1240, global 1400, TC trait 651 raises 苦難之心 to 1360 at Lv94. (2) Balance leveling groups 30-50 into one section and its 71-80 text says Holy is not worth over Glare on 2 targets while 81-90 says Holy priority is 'unchanged from 72' and 91-100 says 3+; the planner uses 3 at Lv72+. (3) Balance leveling says Enhanced Swiftcast (Lv94) makes Swiftcast a 40s cooldown; the TC job export lists Swiftcast at 120s and does not contain the role trait, so the TC value is unresolved. (4) Global guide describes Transcendent Afflatus both as 'after three uses' and 'after consuming three Lilies'; Balance basic says each Solace/Rapture grants one Blood Lily and Misery needs three. (5) Balance leveling says Cure II is for 30+, trait 25 text names Cure II as the free spell at Lv32. (6) Lv1-29 is covered by one Balance paragraph only; breakdown into 1-3/4-9/10-17/18-29 is by TC unlock levels and recall. Healing HP thresholds are not given by any fetched source: rules carrying numeric HP triggers are tagged recall for the number while the priority order is cited to the Balance guides. Heal potencies in the TC export are blank for most heals; only the Lv85 trait 489 values (Cure 500, Medica 400, Cure II 800, Regen 250, Medica II 250 + 150 HoT, Solace 800, Rapture 400) are used. CNJ file covers Lv1-29; in the TC sheet CNJ and WHM share the Lv1-29 rows (classJob 6) and WHM adds nothing new at Lv30-34 except 中療傷 / 神速詠唱 and trait 25 (Lv32).

Open questions:
- Heal potencies for Lv<85 are unresolved (ActionTransient decode was not run); relative heal ordering therefore cites guides, not tooltip arithmetic.
- Dia / Aero II DoT potency per tick and Glare III potency before the Lv94 trait are not resolved from the sheet.
- Freecure status name (trait 25) and 閃颯預備 / 神愛撫預備 status ids are not confirmed in status_names.json.
- Enhanced Swiftcast (Lv94) and Lucid Dreaming MP per tick are role traits missing from the job export; values come from the Balance guide only.
- Icy Veins (3 pages) and 灰機 Wiki returned HTTP 403, so there is no second, independent per-level rotation source; Lv1-17 has only a recall/TC-derived basis.
- Balance Double Misery opener and 2-minute burst were images; not read.
- HP thresholds for each heal are recall; no source gave numeric triggers.

### WHM (白魔道士 / White Mage), role healer, Lv30-100, 10 brackets
Rule basis counts: {'sourced': 254, 'inferred': 26, 'recall': 55}

| id | source | tier | patch | fetch | url |
|---|---|---|---|---|---|
| S1 | TC local Action/Trait sheets (CNJ/WHM) | T1 local sheet | 2026.11.05 client (7.3-era data) | read | local:D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd (Action, Trait) via work/job_rotations/jobdata/CN |
| B_WHM_LV | The Balance: White Mage Leveling Guide | T3 community guide | Patch 7.3 (page header says updated 7 Aug 2025) | fetched HTTP 200 | https://thebalanceffxiv.com/jobs/healers/white-mage/leveling-guide |
| B_WHM_BASIC | The Balance: White Mage basic guide | T3 community guide | Patch 7.3 (updated 7 Aug 2025, opener note 15 Sep 2025) | fetched HTTP 200 | https://www.thebalanceffxiv.com/jobs/healers/white-mage/basic-guide/ |
| B_WHM_OPEN | The Balance: White Mage openers | T3 community guide | Patch 7.4 (page header) | fetched HTTP 200 | https://thebalanceffxiv.com/jobs/healers/white-mage/openers |
| G_WHM | Global official job guide: White Mage | T2 official (global) | 7.5-ish, Lv100 values | fetched HTTP 200 | https://na.finalfantasyxiv.com/jobguide/whitemage/ |
| T_WHM | TC official job guide: White Mage | T2 official (TC) | TC level 100 | fetched HTTP 200 | https://www.ffxiv.com.tw/web/intro/guide/battle/whitemage/ |
| C_WIKI | Gamer Escape / Console Games Wiki: White Mage | T3 community guide | unspecified (action list through Lv100) | fetched HTTP 200 (first 100000 of 128688 | https://ffxiv.consolegameswiki.com/wiki/White_Mage |
| A_AEL | aeloria-codex: white mage leveling | T3 community guide | not stated (Dawntrail-era) | fetched HTTP 200 | https://aeloria-codex.github.io/white-mage-leveling.html |
| X_HJ_WHM | 灰機 Wiki: 白魔法师 | T3 community (灰機 Wiki) | unknown | HTTP 403 | https://ff14.huijiwiki.com/wiki/白魔法师 |
| X_IV_WHM | Icy Veins: White Mage DPS rotation / healing priority / leveling | T3 community guide | 7.2-7.55 (search listing) | HTTP 403 on all three | https://icy-veins.com/ffxiv/white-mage-dps-rotation-for-healers ; https://icy-veins.com/ffxiv/white-mage-pve-h |

Patch / disagreement notes: Installed TC data is the 2026.11 client (7.3-era). Fetched guides: The Balance leveling and basic pages show Patch 7.3 (updated 7 Aug 2025; internal changelog entry 29 Jul 2024), The Balance openers shows 7.4; global job guide is 7.5-ish; consolegameswiki lists unlock levels. Disagreements: (1) Afflatus Misery potency: Balance basic 1240, global 1400, TC trait 651 raises 苦難之心 to 1360 at Lv94. (2) Balance leveling groups 30-50 into one section and its 71-80 text says Holy is not worth over Glare on 2 targets while 81-90 says Holy priority is 'unchanged from 72' and 91-100 says 3+; the planner uses 3 at Lv72+. (3) Balance leveling says Enhanced Swiftcast (Lv94) makes Swiftcast a 40s cooldown; the TC job export lists Swiftcast at 120s and does not contain the role trait, so the TC value is unresolved. (4) Global guide describes Transcendent Afflatus both as 'after three uses' and 'after consuming three Lilies'; Balance basic says each Solace/Rapture grants one Blood Lily and Misery needs three. (5) Balance leveling says Cure II is for 30+, trait 25 text names Cure II as the free spell at Lv32. (6) Lv1-29 is covered by one Balance paragraph only; breakdown into 1-3/4-9/10-17/18-29 is by TC unlock levels and recall. Healing HP thresholds are not given by any fetched source: rules carrying numeric HP triggers are tagged recall for the number while the priority order is cited to the Balance guides. Heal potencies in the TC export are blank for most heals; only the Lv85 trait 489 values (Cure 500, Medica 400, Cure II 800, Regen 250, Medica II 250 + 150 HoT, Solace 800, Rapture 400) are used.

Open questions:
- Heal potencies for Lv<85 are unresolved (ActionTransient decode was not run); relative heal ordering therefore cites guides, not tooltip arithmetic.
- Dia / Aero II DoT potency per tick and Glare III potency before the Lv94 trait are not resolved from the sheet.
- Freecure status name (trait 25) and 閃颯預備 / 神愛撫預備 status ids are not confirmed in status_names.json.
- Enhanced Swiftcast (Lv94) and Lucid Dreaming MP per tick are role traits missing from the job export; values come from the Balance guide only.
- Icy Veins (3 pages) and 灰機 Wiki returned HTTP 403, so there is no second, independent per-level rotation source; Lv1-17 has only a recall/TC-derived basis.
- Balance Double Misery opener and 2-minute burst were images; not read.
- HP thresholds for each heal are recall; no source gave numeric triggers.

### SCH (學者 / Scholar), role healer, Lv1-100, 13 brackets
Rule basis counts: {'sourced': 143, 'inferred': 15, 'recall': 22}

| id | source | tier | patch | fetch | url |
|---|---|---|---|---|---|
| S1 | TC local Action/Trait sheets (SCH) | T1 local sheet | 2026.11.05 client (7.3-era data) | read | local:D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd (Action, Trait, TraitTransient) via work/job_rota |
| G_SCH | Global official job guide: Scholar | T2 official (global) | 7.5-ish | fetched HTTP 200 | https://na.finalfantasyxiv.com/jobguide/scholar/ |
| T_SCH | TC official job guide: Scholar | T2 official (TC) | TC level 100 | fetched HTTP 200 | https://www.ffxiv.com.tw/web/intro/guide/battle/scholar/ |
| B_SCH_LV | The Balance: Scholar Leveling Guide | T3 community guide | Patch 7.4, updated 2025-12-27 | fetched HTTP 200 | https://thebalanceffxiv.com/jobs/healers/scholar/leveling-guide |
| B_SCH_BASIC | The Balance: Scholar basic guide | T3 community guide | Patch 7.4, updated 2025-12-27 | fetched HTTP 200 | https://www.thebalanceffxiv.com/jobs/healers/scholar/basic-guide/ |
| J_SCH100 | Game8 (JP): Scholar skill rotation Lv100 (patch 7.0) | T3 community guide | 7.0, updated 2025-11-21 | fetched HTTP 200 | https://game8.jp/ff14/614044 |
| J_SCH_OV | Game8 (JP): Scholar overview | T3 community guide | 7.55 marked, updated 2026-03-23 | fetched HTTP 200 | https://game8.jp/ff14/280242 |
| X_HJ_SCH | 灰機 Wiki: 学者 | T3 community (灰機 Wiki) | unknown | HTTP 403 | https://ff14.huijiwiki.com/wiki/学者 |
| X_IV_SMNLV | Icy Veins: Summoner leveling | T3 community guide | 7.55 | HTTP 403 | https://www.icy-veins.com/ffxiv/summoner-leveling |
| X_G8_WRONG | Game8 pages that turned out to be a different job (279795 Warrior Lv70 | T3 community guide | 7.0 | fetched HTTP 200, wrong job | https://game8.jp/ff14/279795 (and 614062, 415652, 416078, 614294) |

Patch / disagreement notes: Installed TC data is the 2026.11 client (7.3-era). The Balance Scholar guides are Patch 7.4 (2025-12-27); Global guide is 7.5-ish; Game8 is 7.0/7.55. Important: the brief says SCH shares ACN levels 1-30, but the TC sheet gives Scholar its own rows for Lv1-29 (classJob 28: 毀滅 17869, 毒化 17864, 醫術 190, 朝日召喚 17215, ...) that differ from ACN's (163, 16230 ...). Brackets SCH.s1 (1-17) and SCH.s2 (18-29) record that level-sync kit; SCH.c1..c11 cover 30-100. Disagreements: Balance says Lucid Dreaming is Lv24 and Biolysis DoT is 85 (global); TC row says Lucid Lv14 and trait 656 sets Biolysis 80. Balance's Lv91-100 section gives conflicting AoE breakpoints (summary 5+, list 2-4 targets). Game8 Lv100 table labels step 14 '転化' which is Dissipation (轉化 3587), and calls Recitation '秘策' correctly but the fetch summary labelled it Expedient; Expedient is 疾風怒濤之計 (25868). Game8 pages 415652 and 416078 are Sage pages and were not used. Healing HP thresholds are not given by any fetched source; every rule that needs a numeric HP trigger is tagged recall and the ordering is cited to the Balance leveling guide. Fairy gauge has no gauge name in the sheet export; the form gauge:妖精量譜 is a placeholder (TC calls it 異想量譜, resource 異想乙太).

Open questions:
- Healing trigger thresholds (HP%, tank/party averages) are not in any source; define engine tunables.
- Shield percentages of 鼓舞激勵之策/士氣高揚之策 below Lv85 are blank (conditional) in the sheet.
- Whether the SCH level 1-29 kit (own rows) or the ACN class rows applies to level-synced content in the remake needs a design decision.
- Fairy gauge and pet-present status have no status ids; engine flags are required. TC calls the gauge 異想量譜 (resource 異想乙太).
- Balance 91-100 AoE breakpoint conflict (5+ vs 2-4 targets) unresolved; the sheet-based arithmetic supports 2+.
- 極炎法 potency at Lv82-93 and 破陣法/裂陣法 potency before trait 214 are blank in the sheet.
- Esuna (復原) is role action 7568 Lv10; which debuffs are worth cleansing is encounter-specific.
- Seraphic Veil/Angel's Whisper/Seraphic Illumination (Seraph actions) are not rows in the export; Seraph commands cited via 16545/16546.
- 灰機 Wiki returned 403; Icy Veins was not attempted for Scholar (3 earlier Icy Veins URLs all 403); Game8 has no Scholar Lv70/80/90 pages reached.

### AST (占星術師 / Astrologian), role healer, Lv30-100, 9 brackets
Rule basis counts: {'sourced': 124, 'inferred': 88, 'recall': 19}

| id | source | tier | patch | fetch | url |
|---|---|---|---|---|---|
| S1 | TC local Action/Trait sheets (Action, Trait, ActionTransient, ClassJob | T1 local sheet | 2026.11.05.0000.0000 | read | local:D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd |
| S2 | The Balance, Astrologian Leveling Guide | T3 community guide | 7.3 (page says updated 7 Aug 2025) | fetched HTTP 200 | https://www.thebalanceffxiv.com/jobs/healers/astrologian/leveling-guide/ |
| S3 | The Balance, Astrologian Basic Guide | T3 community guide | 7.3 (updated 7 Aug 2025) | fetched HTTP 200 | https://www.thebalanceffxiv.com/jobs/healers/astrologian/basic-guide/ |
| S4 | FFXIV official global Job Guide: Astrologian | T2 official (global) | 7.5-era (page carries a 7.5 unleveled list) | fetched HTTP 200 | https://na.finalfantasyxiv.com/jobguide/astrologian/ |
| S5 | TC official job guide: 占星術師 | T2 official (TC) | TC live (level-100 values) | fetched HTTP 200 | https://www.ffxiv.com.tw/web/intro/guide/battle/astrologian/ |
| S6 | Aeloria Codex, astrologian leveling | T3 community guide | not stated (Dawntrail-era) | fetched HTTP 200 | https://aeloria-codex.github.io/astrologian-leveling.html |
| S7 | Gamer Escape (consolegameswiki), Astrologian Endgame Rotations | T3 community guide | pre-6.0 (page says rotations removed in 6.0) | fetched HTTP 200 | https://ffxiv.consolegameswiki.com/wiki/Astrologian_Endgame_Rotations |
| F1 | The Balance, Astrologian Advanced Guide | T3 community guide | 6.21 stub | HTTP 200 but empty ('not available yet') | https://www.thebalanceffxiv.com/jobs/healers/astrologian/advanced-guide/ |
| F2 | The Balance, Astrologian Healing Guide | T3 community guide | - | HTTP 404 | https://www.thebalanceffxiv.com/jobs/healers/astrologian/healing-guide/ |
| F3 | Icy Veins Astrologian leveling / healing rotation pages | T3 community guide | 7.3-7.55 | HTTP 403 on every attempt | https://www.icy-veins.com/ffxiv/astrologian-leveling ; https://icy-veins.com/ffxiv/astrologian-leveling ; http |
| F4 | 灰機 Wiki (ff14.huijiwiki.com) 占星术士 pages and api.php parse | T3 community (灰機 Wiki) | - | HTTP 403 on direct pages and on api.php | https://ff14.huijiwiki.com/wiki/%E5%8D%A0%E6%98%9F%E6%9C%AF%E5%A3%AB ; .../%E8%81%8C%E4%B8%9A%E6%8A%80%E8%83%B |

Patch / disagreement notes: Installed TC data is a 7.3-era client: single Draw pair 星極抽卡/靈極抽卡 at Lv30 with six cards, Minor Arcana at Lv70 (cards 王冠之領主/貴婦), 大宇宙 at 90, 神諭 at 92, 太陽星座 at 100, Lightspeed as a two-charge ability. The Balance guides (S2/S3) are patch 7.3 and match this. The global job guide (S4) is 7.5-era and lists extra actions (Fall Malefic family renamed, Double Cast, Epicycle, Retrograde) that do not exist in the TC sheet; they are ignored. S2 still carries Endwalker wording in places (Synastry described as Benefic-only). Card values (Balance +6%/+3%, Spear +6%/+3%, Arrow +10%, Bole -10%, Spire 400 barrier, Ewer 200 HoT, Lord 400, Lady 400) are read from the TC ActionTransient tooltips and are level-100 values; lower-level values are not distinguished in the sheet. Many GCD/heal potencies are blank in the Action tooltip because they depend on a trait (Lv85 raises 吉星 to 500, 福星 to 800, 陽星 to 400, 吉星相位/陽星相位 to 250; Lv94 raises 焚灼 tick to 70, 落陷凶星 to 270, 中重力 to 140, 大宇宙 to 270). Where a potency is blank it is marked unresolved and no numeric comparison is made. The sheet lists base actions from Lv1 to Lv26; the job starts at Lv30, so those actions are all available from the first level of the job and no class file covers them. There is no sub-30 bracket: a Lv30 start is the floor (level sync can still reduce the player below 30, but then the job's actions above the sync level are lost; that range is out of scope here).

Open questions:
- Card-to-target logic: the Balance buff is +6% on melee-type jobs and +3% on others (Spear mirrored for ranged); in the remake each AI/human member needs a role tag. Default per S2: strongest melee or tank for 太陽神之衡, strongest ranged or self for 戰爭神之槍.
- Whether holding cards for Divination (S3, level 100 only) should apply below 90 is unverified; below 90 the rules play the damage card on cooldown or inside a Divination window when one is imminent.
- Lucid Dreaming thresholds (~80% MP) are recall: S6 low trust, and a search snippet citing ~7500 MP was not fetched. Tune against actual remake MP pools.
- Heal HP thresholds other than Essential Dignity at ~30-50% on the tank (S2) are design placeholders tagged inferred; the old Stormblood ladder (S7) is pre-6.0 and not used.
- The 地星主宰 detonation second press (8324) and the exact timing of the 20s Giant Star bonus; the sheet text gives potencies but not the rule for early detonation.
- Sub-30 sync: AST has no class file and the sheet lists Lv1-26 base actions as part of the job; behaviour below Lv30 (level-synced content) is out of scope.
- Potency of 焚灼 ticks, 落陷凶星, 中重力 and 大宇宙 below Lv94 is blank in the tooltip; AoE thresholds for Lv82-93 rely on the Lv94 numbers and S6.
- Icy Veins (403) and 灰機 (403, including api.php) could not be read, so no leveling bracket was verified against a third source.

### SGE (賢者 / Sage), role healer, Lv1-100, 7 brackets
Rule basis counts: {'inferred': 56, 'sourced': 151, 'recall': 29}

| id | source | tier | patch | fetch | url |
|---|---|---|---|---|---|
| S1 | TC local Action/Trait/ClassJob sheets | T1 local sheet | 2026.11.05.0000.0000 | read | local:D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd (Action, Trait, TraitTransient, ClassJob) |
| S2 | TC official job guide: Sage | T2 official (TC) | TC level-100 kit | fetched | https://www.ffxiv.com.tw/web/intro/guide/battle/sage/ |
| S3 | Global official job guide: Sage | T2 official (global) | 7.5-ish level-100 tooltips | fetched | https://na.finalfantasyxiv.com/jobguide/sage/ |
| S4 | The Balance: Sage basic guide | T3 community guide | 7.3, updated 7 Aug 2025 | fetched | https://www.thebalanceffxiv.com/jobs/healers/sage/basic-guide/ |
| S5 | The Balance: Sage leveling guide | T3 community guide | 7.3, updated 7 Aug 2025 (changelog last entry 26 Jul 2024) | fetched | https://www.thebalanceffxiv.com/jobs/healers/sage/leveling-guide/ |
| S6 | Game8 (JP): Sage Lv80 rotation | T3 community guide | title 7.0, header 7.55 | fetched | https://game8.jp/ff14/416068 |
| S7 | Game8 (JP): Sage Lv70 rotation | T3 community guide | title 7.0 | fetched | https://game8.jp/ff14/415652 |
| S8 | Huiji Wiki Sage page | T3 community (灰機 Wiki) | - | blocked-403 | https://ff14.huijiwiki.com/ |
| S9 | Icy Veins Sage pages | T3 community guide | - | blocked-403 | https://www.icy-veins.com/ffxiv/sage-leveling |

Patch / disagreement notes: Installed TC data is the Dawntrail 7.3-era kit. S4/S5 are labeled 7.3 (Aug 2025), the nearest match; S3 is 7.5-ish. Disagreements: S5 puts Psyche at Lv90 while the TC sheet (row 37033) and S3 say Lv92; S5 says Dosis III/Toxikon II/Pneuma rise to 360 at Lv94 whereas the TC trait text (669) says 380; S5 says each Addersgall spender restores 700 MP while the TC sheet gives 7% max MP for 靈橡清汁/寄生清汁/白牛清汁 and none for 堅角清汁. S7 (title 7.0) quotes pre-7.x numbers (Phlegma 400, Toxikon 240) and S6's Eukrasian Dosis II 60 is taken at face value (not in S1). The sheet lists 均衡 (row 24290) with recast 2.5s whereas retail Eukrasia is a 1.0s GCD; S7 says the pair totals 2.5s. Game8 pages were read through a summarizing fetch tool that used JP names; matched to the TC sheet by role. Mana values in the sheet are MP/100 units.

Open questions:
- Heal/cast thresholds (party.lowest.hp.pct<=N) are tunable defaults, not sourced numbers: the remake needs encounter data to tune them.
- Eukrasian Dosis tick potency at Lv72+ (S6 says 60; not in S1).
- Whether Eukrasia is a 1.0s GCD in the TC client (sheet row 24290 shows recast 2.5).
- Psyche cast type (S4 says long cast; sheet row 37033 shows cast 0.0).
- Healer MP pool numbers (mp costs in sheet are /100 units).
- Whether the remake keeps the 8.0s Egeiro cast or allows Swiftcast only.
- Eukrasian status names (均衡, 均衡注藥/II/III, 均衡診斷, 均衡預後, 均衡失衡) were resolved against the local Status sheet; the exact status that marks a broken shield (Addersting source) is not in the sheet.
- If 均衡 stays active with no Eukrasian spell queued, the engine must either cast the matching Eukrasian spell or drop the status; the heal rules do not block on it (Diagnosis/Prognosis become the Eukrasian versions while 均衡 is up).

## INF (extrapolated or added in this pass; not found in a 7.3 source)

- 7.3 guidance: the global guides fetched were 7.4/7.5-era (The Balance Dec 2025) and levelling guides (Icy Veins / Balance) are Endwalker/Dawntrail 7.0-7.2 or older (Shadowbringers for GLA ffxivguild). All priorities were applied to the TC 7.3 kit; where a rule has basis inferred/recall it was derived from tooltips or general game knowledge.
- st_priority_full_INF: merge order burst, upkeep, resource, movement, single-target is a heuristic (INF); the researched single-target list order is authoritative inside itself.
- role_rules.ladder categories, their HP thresholds and the policy[] texts (trash vs tankbuster, heal priority, AoE heal at 3+ below 70%) are INF defaults assembled from role knowledge; action ids and levels are T1. Heal thresholds, MP thresholds, Lucid at 70% are tunables.
- per_level.solo (thresholds + owned ids) is INF (no guide covers at-level solo field fights): DPS-first healers, mitigation at HP<50%, invulnerability at HP<20%, burst only on targets with 10 s+ TTK.
- aoe_min_targets: sheet/potency arithmetic where the earlier lane recorded it; otherwise the minimum enemies.near.target count in the AoE rules (aoe_min_targets_source says which). Healer AoE damage thresholds (WHM Holy 3, etc.) are INF.
- Level resolution: rules written by the earlier lane for coarse brackets reference the bracket's final upgraded action; stage 2 maps each id to the highest chain member owned at that level (e.g. 王權劍 3539 -> 戰女神之怒 21 below Lv60) and drops rules whose action or referenced cooldown is not owned. Separate action lines that are not trait chains (Stone/Broil/Malefic/Dosis tiers) are covered by the earlier bracket split plus a synthetic_fallback filler (INF) for the levels between a tier's bracket start and its unlock.
- Transform buttons (WAR 狂魂/混沌旋風/盡毀/原初的怒震, AST cards, SCH Lv100 顯靈之章/降臨之章, WHM bell follow-up): rules use the base button id; transforms[] lists the variant id and status (INF) that the executor should cast instead. PLD/GNB/DRK/SGE rules already use the real follow-up ids.
- Potency: parsed from the sheet text per level range (potency_steps); one damage/heal action (AST 小宇宙 25875) has no parsed number. No new web cross-check of potencies was done in this pass; earlier lane notes (patch_notes) record the disagreements found then (e.g. PLD Cover range 20 m vs 10 y, Reprisal duration text).
- Data caveat: work/job_rotations/jobdata marks charge-based GCDs (GNB 烈牙/倍攻, SGE 發炎, 魂靈風息, AST 大宇宙, ACN 乙太蓄能) as oGCD because they use cooldown group != 58 with an additional group 58; rotations.json uses the generated sheet flag (gcd or additionalCooldownGroup==58). Hidden follow-up actions (combo continuations, Eukrasian variants, Reign/Fated chains) come from data/jobs/generated and are marked hidden_followup.
- Combo/proc window lengths are not in the local sheets (server behaviour); use 30 s for combos as in the live game (INF).
- Not re-verified this pass: no new web fetches were made in this lane; web sources are those recorded by the earlier lane with fetchStatus above. Do a 7.3 re-check when the T3 pages for the Dawntrail 7.3 patch are available.
