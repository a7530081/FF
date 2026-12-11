# Physical DPS rotations: sources, extrapolations and caveats

Lane: physical-dps (MNK/PGL, DRG/LNC, NIN/ROG, SAM, RPR, VPR, BRD/ARC, MCH, DNC). Client data: TC 2026.11.05 (7.3 era). Output: `rotations.json` (built by `build_rotations.py` from existing T1 data in `data/jobs/generated/<job>/` and the prior research files `data/jobs/rotations/<job>.json`; `make_notes.py` produced this file).

## Method and what is new vs inherited

- INHERITED: all rule content (priorities, thresholds, sources, patch notes) comes from the 2026-12-05 research pass (`data/jobs/rotations/*.json`, `docs/job-rotations.md`). No new web fetches were made in this run; every URL below was fetched in that pass (fetchStatus recorded per source). Nothing here was played or run in the client.
- NEW in this lane: (1) coarse brackets re-split at every level where the kit changes (action unlock, potency/trait step, trait replacement), e.g. MNK 39 brackets, instead of 14; (2) each bracket carries the owned actions from the T1 sheet (Action id, TC name, unlock level, quest lock + quest id/name, category, GCD flag, cast, recast, charges, range, AoE shape and radius, potency at that level decoded from the ActionTransient text); (3) rules filtered by ownership at the bracket level (unowned or not-yet-unlocked actions removed, trait-replaced ids remapped, e.g. 62->25767 at Lv82, 53->36945 at Lv92, 2866->7411 for MCH; every removal/remap listed in `validation_issues` per job); (4) flattened to `{action_id, condition}` where `condition` is the engine vocabulary (conditions ANDed with `&&`), plus `status_ids` resolved from the Status sheet; entries with the same `rule_id` are alternatives (first usable wins); NIN ninjutsu entries carry `mudra_sequence`; (5) explicit solo vs party role-action thresholds (INF), `solo_notes`, `party_burst_note`.
- Quest locks: actions with `quest_locked:true` need the listed job quest (`quest.id`); runtime must skip unowned actions and fall through. Priorities assume this fall-through.
- Jobs with no base class start at their ClassJob starting level: MCH 30, SAM 50, DNC 60, RPR 70, VPR 80 (T1 `generated/index.json`). Levels below are not emitted (the source files carry level-sync-only brackets).
- Not covered: limit breaks (excluded from owned lists); pets/summons AI (MCH Automaton Queen, NIN Bunshin shadows) beyond the cast decision; real-play verification; ranged DPS auto-attack/ammo behaviour.

## Bracket counts

| Job | start | brackets (all) | brackets Lv<=50 | validation_issues | notes |
|---|---|---|---|---|---|
| MNK | 1 | 39 | 19 | 19 |  |
| DRG | 1 | 39 | 16 | 32 |  |
| NIN | 1 | 41 | 19 | 17 |  |
| BRD | 1 | 42 | 19 | 42 |  |
| SAM | 50 | 23 | 1 | 55 |  |
| RPR | 70 | 16 | 0 | 46 | no Lv<=50 bracket (starts above 50) |
| VPR | 80 | 11 | 0 | 2 | no Lv<=50 bracket (starts above 50) |
| MCH | 30 | 31 | 6 | 45 |  |
| DNC | 60 | 19 | 0 | 12 | no Lv<=50 bracket (starts above 50) |

## Rule basis counts (all brackets, entries)

- MNK: {'inferred': 85, 'sourced': 481}
- DRG: {'inferred': 24, 'sourced': 420, 'recall': 1}
- NIN: {'inferred': 223, 'sourced': 309, 'recall': 46}
- BRD: {'sourced': 882, 'inferred': 13}
- SAM: {'sourced': 510, 'inferred': 130}
- RPR: {'sourced': 431, 'recall': 11, 'inferred': 33}
- VPR: {'sourced': 433, 'inferred': 52}
- MCH: {'sourced': 576}
- DNC: {'sourced': 435, 'inferred': 6}

`recall` = general knowledge, unverified; `inferred` = derived from TC tooltip arithmetic; `sourced` = backed by a fetched guide. All `recall` entries and all role-action thresholds are INF for acceptance purposes.

## Global extrapolations (INF)

- Role-action triggers (Second Wind, Bloodbath, Leg Sweep, Feint, Arm's Length, True North, Head/Leg/Foot Graze, Peloton) carried `recall` placeholders in the source files; the solo/party conditions in `role_rules` are chosen in this lane (INF). No source gives thresholds.
- Solo-field variant (`solo_notes`): written in this lane. Rule: the monster faces the player when fighting alone, so rear/flank positionals are unreachable; the action choice is kept (gauge/combo state decides) and the potency bonus is lost; True North is only spent on boss-class targets with long ttk. Buff/party-window alignment is replaced by "on cooldown if target.ttk>=N". INF; no guide covers solo field play.
- Weave limit: max 2 oGCDs per GCD and animation lock 0.6 s are project/common conventions (docs/auto-rotation-design.md); not read from the sheet. INF.
- Every `target.ttk>=...` threshold and `aoe_min_targets` where the source gave only a derived number is arithmetic from the T1 potencies, not a guide figure (see `aoe_threshold_arithmetic`).
- Fine brackets inherit the rule set of the coarse source bracket that contains them. Where a coarse bracket cites an action that unlocks later than the fine bracket start, the entry is dropped (listed in `validation_issues`); the remaining list is not a re-researched optimum for that exact level.
- `aoe_min_targets` null: no AoE rule survives at that level (usually before the first AoE GCD, or the source carries none). No bracket was flagged as owning an AoE GCD without an AoE rule at the time of writing (check the `flags` field).

## Patch / version caveats

Guides retrieved are mostly 7.4/7.5-era (The Balance, global official guide) while the installed TC data is 7.3 era; the TC sheet decides which actions and levels exist and what potencies are. Where they differ it is recorded per job below.

## MNK (武僧 / Monk)

Class: PGL. Start level 1. Job quest id: 66597. Source files: data/jobs/rotations/mnk.json, data/jobs/rotations/pgl.json.

### Sources

| id | tier | name | URL | patch | fetchStatus |
|---|---|---|---|---|---|
| S1 | T1 local sheet | TC local Action/Trait/ActionTransient sheets | local sheets (TC named_tables) | 2026.11.05.0000.0000 | read |
| S2 | T2 official (TC) | TC official job guide: Monk | https://www.ffxiv.com.tw/web/intro/guide/battle/monk/ | level-100 kit | fetched (HTTP 200) |
| S3 | T2 official (global) | Global official job guide: Monk | https://na.finalfantasyxiv.com/jobguide/monk/ | 7.5-era level-100 values (Last Update field blank) | fetched (HTTP 200) |
| S4 | T3 community guide | The Balance: Monk basic guide | https://www.thebalanceffxiv.com/jobs/melee/monk/basic-guide/ | 7.4 (updated 26 Dec 2025) | fetched (HTTP 200) |
| S5 | T3 community guide | The Balance: Monk leveling guide | https://thebalanceffxiv.com/jobs/melee/monk/leveling-guide | 7.4 (updated 26 Dec 2025) | fetched (HTTP 200) |
| S6 | T3 community guide | The Balance: Monk advanced guide | https://www.thebalanceffxiv.com/jobs/melee/monk/advanced-guide/ | 7.4 (updated 26 Dec 2025) | fetched (HTTP 200) |
| S7 | T3 community guide | The Balance: Monk openers | https://www.thebalanceffxiv.com/jobs/melee/monk/openers/ | 7.4 (updated 26 Dec 2025) | fetched (HTTP 200), openers are images only |
| S8 | T3 community guide | ffxivguild.com: Pugilist leveling guide (ShB updated) | https://ffxivguild.com/tag/monk-mnk-job | Shadowbringers 5.x (edited Oct 2020) | fetched (HTTP 200) |
| S9 | T3 community guide | Console Games Wiki: Pugilist | https://ffxiv.consolegameswiki.com/wiki/Pugilist | old revision tagged Patch 1.0 features | fetched (HTTP 200) |
| S10 | T3 community guide | Console Games Wiki: Monk Guide/A Realm Reborn | https://ffxiv.consolegameswiki.com/wiki/Monk_Guide/A_Realm_Reborn | obsolete (content removed in 3.0) | fetched (HTTP 200) |
| F1 | T3 community wiki (huiji) | 灰機 Wiki: 武僧 | https://ff14.huijiwiki.com/wiki/%E6%AD%A6%E5%83%A7 |  | failed HTTP 403 |
| F2 | T3 community guide | Icy Veins / Gamer Escape Monk pages | https://icy-veins.com/ffxiv/monk-leveling ; https://ffxiv.gamerescape.com/wiki/Guide:MNK_Ability_Guide_by_Urthdigger |  | not fetched: the same hosts returned HTTP 403 for the paladin pages in this session; no new attempt was made |
| S1 (PGL) | T1 local sheet | TC local Action/Trait/ActionTransient sheets | local sheets (TC named_tables) | 2026.11.05.0000.0000 | read |
| S2 (PGL) | T2 official (TC) | TC official job guide: Monk | https://www.ffxiv.com.tw/web/intro/guide/battle/monk/ | level-100 kit | fetched (HTTP 200) |
| S3 (PGL) | T2 official (global) | Global official job guide: Monk | https://na.finalfantasyxiv.com/jobguide/monk/ | 7.5-era level-100 values (Last Update field blank) | fetched (HTTP 200) |
| S4 (PGL) | T3 community guide | The Balance: Monk basic guide | https://www.thebalanceffxiv.com/jobs/melee/monk/basic-guide/ | 7.4 (updated 26 Dec 2025) | fetched (HTTP 200) |
| S5 (PGL) | T3 community guide | The Balance: Monk leveling guide | https://thebalanceffxiv.com/jobs/melee/monk/leveling-guide | 7.4 (updated 26 Dec 2025) | fetched (HTTP 200) |
| S6 (PGL) | T3 community guide | The Balance: Monk advanced guide | https://www.thebalanceffxiv.com/jobs/melee/monk/advanced-guide/ | 7.4 (updated 26 Dec 2025) | fetched (HTTP 200) |
| S7 (PGL) | T3 community guide | The Balance: Monk openers | https://www.thebalanceffxiv.com/jobs/melee/monk/openers/ | 7.4 (updated 26 Dec 2025) | fetched (HTTP 200), openers are images only |
| S8 (PGL) | T3 community guide | ffxivguild.com: Pugilist leveling guide (ShB updated) | https://ffxivguild.com/tag/monk-mnk-job | Shadowbringers 5.x (edited Oct 2020) | fetched (HTTP 200) |
| S9 (PGL) | T3 community guide | Console Games Wiki: Pugilist | https://ffxiv.consolegameswiki.com/wiki/Pugilist | old revision tagged Patch 1.0 features | fetched (HTTP 200) |
| S10 (PGL) | T3 community guide | Console Games Wiki: Monk Guide/A Realm Reborn | https://ffxiv.consolegameswiki.com/wiki/Monk_Guide/A_Realm_Reborn | obsolete (content removed in 3.0) | fetched (HTTP 200) |
| F1 (PGL) | T3 community wiki (huiji) | 灰機 Wiki: 武僧 | https://ff14.huijiwiki.com/wiki/%E6%AD%A6%E5%83%A7 |  | failed HTTP 403 |
| F2 (PGL) | T3 community guide | Icy Veins / Gamer Escape Monk pages | https://icy-veins.com/ffxiv/monk-leveling ; https://ffxiv.gamerescape.com/wiki/Guide:MNK_Ability_Guide_by_Urthdigger |  | not fetched: the same hosts returned HTTP 403 for the paladin pages in this session; no new attempt was made |

### Patch notes and disagreements (inherited)

Installed TC data is the 7.3-era client (2026.11.05) with the Lv100 kit. The Balance guides are 7.4 (Dec 2025) and the global guide is described as 7.5-era; the TC sheet decides which actions and levels exist. Differences: S4 quotes AoE potencies Shadow of the Destroyer 110 / Four-point Fury 120 / Rockbreaker 130 while the TC sheet says 120 / 140 / 150; S5 says Forbidden Chakra/Enlightenment break-even at 2 targets but the sheet (Forbidden Chakra 400 from Lv84) gives 3; S3 lists Fire's Reply with a 2 s cast whereas the sheet shows cast 0.0; Phantom Rush is 1400 in the base sheet and 1500 after the Lv94 potency trait (S4 says 1500). PGL levels 1-30 are the same as MNK Lv1-30 in the sheet. The 7.x TC kit has no Fists of Earth, no Greased Lightning stacks (flat speed traits 5/10/15/20% at Lv1/20/40/76 only), Twin Snakes gives Raptor fury not a damage buff, and Demolish has no DoT in the tooltip text: S8/S9/S10 (ShB or older) describe the older kit and are not used for rules.

### Open questions (inherited)

- Opener action order: S7 gives openers as images only (SL/DL x DK-first 5 s/7 s, Demo-first 7 s); TC and global guides give none. Not recorded.
- Mantra use cases: no fetched source covers it (S5 says not covered); only the sheet effect is recorded, rule tagged recall.
- Role-action trigger thresholds (Second Wind, Bloodbath, Feint, Leg Sweep, Riddle of Earth, Earth's Reply) are placeholders tagged recall.
- Six-sided Star (六合星導腳, Lv80, 710 + 80 per chakra, 5 s recast, consumes chakra and gives no chakra from crit) is not used in any fetched rotation; left out of the loop. Potency per second looks comparable to the normal GCD flow at 2.0 s (about 1110 per 5 s with 5 chakra vs a Forbidden Chakra weave worth 400), unresolved.
- Opo-opo/Raptor AoE thresholds at Lv92+: S4 says 3+ and 4+; sheet-only arithmetic says 4 for both (b12). Chakra from forced-crit AoE hits is not quantified.
- Pre-Lv60 Perfect Balance (alternate Dragon Kick/Bootshine, S5) looks like a potency loss by arithmetic (287 vs ~352 per GCD); reason not stated by S5 (crit/chakra?).
- Masterful Blitz outcome ids (蒼氣砲 3545, 爆裂腳 25882, 翻天腳 25765, 鬥魂旋風腳 3543, 鳳凰舞 25768, 夢幻鬥舞 25769, 真空波 36948) were resolved from the Action sheet; rules cite the 必殺技 button 25764.
- Status ids were not used; status names are TC names read from tooltip text and may differ from the Status sheet strings.
- huiji and Icy Veins/Gamer Escape could not be fetched (huiji HTTP 403; the others were not retried after 403 on the paladin pages), so no 灰機 cross-check exists.

### Ownership corrections applied (19)

- condition cites action not yet unlocked; rule dropped (x11)
- remapped 62->25767 (x5)
- remapped 25763->16474 (x2)
- action 演武 not owned at Lv50; step skipped (x1)

## DRG (龍騎士 / Dragoon)

Class: LNC. Start level 1. Job quest id: 66603. Source files: data/jobs/rotations/drg.json, data/jobs/rotations/lnc.json.

### Sources

| id | tier | name | URL | patch | fetchStatus |
|---|---|---|---|---|---|
| S1 | T1 local sheet | TC local Action/Trait sheets (DRG) | local sheets (TC named_tables) | 2026.11.05 client (7.3-era data) | read |
| G_DRG | T2 official (global) | Global official job guide: Dragoon | https://na.finalfantasyxiv.com/jobguide/dragoon/ | 7.5-ish (page says Patch 7.5 changes; no date) | fetched HTTP 200 |
| T_DRG | T2 official (TC) | TC official job guide: Dragoon | https://www.ffxiv.com.tw/web/intro/guide/battle/dragoon/ | TC level 100 | fetched HTTP 200 |
| B_DRG_LV | T3 community guide | The Balance: Dragoon Leveling Guide | https://thebalanceffxiv.com/jobs/melee/dragoon/leveling-guide | header Patch 7.5, updated 2026-06-27 (changelog tail says 7.4 bump) | fetched HTTP 200 |
| B_DRG_BASIC | T3 community guide | The Balance: Dragoon basic guide | https://www.thebalanceffxiv.com/jobs/melee/dragoon/basic-guide/ | Patch 7.5, updated 2026-06-27 | fetched HTTP 200 |
| B_DRG_OPEN | T3 community guide | The Balance: Dragoon openers | https://www.thebalanceffxiv.com/jobs/melee/dragoon/openers/ | Patch 7.5, updated 2026-06-27 | fetched HTTP 200 (opener sequence is an image; only the text notes were readable) |
| J_DRG80 | T3 community guide | Game8 (JP): Dragoon skill rotation Lv80 (patch 7.0) | https://game8.jp/ff14/280097 | 7.0 | fetched HTTP 200 |
| J_DRG90 | T3 community guide | Game8 (JP): Dragoon skill rotation Lv90 (patch 7.5) | https://game8.jp/ff14/410190 | 7.5 | fetched HTTP 200 |
| L_DRG_OLD | T3 community guide | Console Games Wiki: Dragoon Endgame Rotations | https://ffxiv.consolegameswiki.com/wiki/Dragoon_Endgame_Rotations | Heavensward (obsolete) | fetched HTTP 200 |
| X_IV_DRG | T3 community guide | Icy Veins: Dragoon job guide | https://www.icy-veins.com/ffxiv/dragoon-guide | 7.0 | HTTP 403 |
| X_IV_DRGLV | T3 community guide | Icy Veins: Dragoon leveling | https://www.icy-veins.com/ffxiv/dragoon-leveling | 7.55 | HTTP 403 |
| X_HJ_DRG | T3 community wiki (huiji) | 灰機 Wiki: 龙骑士 | https://ff14.huijiwiki.com/wiki/龙骑士 | unknown | HTTP 403 |
| X_G8_WRONG | T3 community guide | Game8 pages that turned out to be a different job (279795 Warrior Lv70, 614062 Warrior Lv100, 415652 Sage Lv90, 416078 Sage, 614294 Sage Lv100) | https://game8.jp/ff14/279795 (and 614062, 415652, 416078, 614294) | 7.0 | fetched HTTP 200, wrong job |
| S1 (LNC) | T1 local sheet | TC local Action/Trait sheets (LNC) | local sheets (TC named_tables) | 2026.11.05 client (7.3-era data) | read |
| B_DRG_LV (LNC) | T3 community guide | The Balance: Dragoon Leveling Guide | https://thebalanceffxiv.com/jobs/melee/dragoon/leveling-guide | header Patch 7.5, updated 2026-06-27 (changelog tail says 7.4 bump) | fetched HTTP 200 |
| B_DRG_BASIC (LNC) | T3 community guide | The Balance: Dragoon basic guide | https://www.thebalanceffxiv.com/jobs/melee/dragoon/basic-guide/ | Patch 7.5, updated 2026-06-27 | fetched HTTP 200 |
| L_LNC (LNC) | T3 community guide | ffxivguild.com: Lancer leveling guide (Shb updated) | https://ffxivguild.com/?p=8297 | Shadowbringers (2020) | fetched HTTP 200 |
| X_IV_DRGLV (LNC) | T3 community guide | Icy Veins: Dragoon leveling | https://www.icy-veins.com/ffxiv/dragoon-leveling | 7.55 | HTTP 403 |
| X_HJ_DRG (LNC) | T3 community wiki (huiji) | 灰機 Wiki: 龙骑士 | https://ff14.huijiwiki.com/wiki/龙骑士 | unknown | HTTP 403 |

### Patch notes and disagreements (inherited)

Installed TC data is the 2026.11 client (7.3-era). Global job guide and The Balance reflect 7.5 (Balance changelog says 'bumped to 7.4/7.5' without content changes); Game8 Lv80 is a 7.0 page and Game8 Lv90 is marked 7.5. Differences observed: (1) Balance heading levels differ from the TC sheet: 音速刺 is Lv62 in TC (Balance lists it in 58-63), 山境酷刑 is Lv72 in TC (Balance lists it at 64), 死天槍 is Lv40 in TC (Balance puts it in 26-49), 幻象衝 is Lv68, 高跳 Lv74. The sheet decides. (2) Potencies below Lv76 for 精準刺/貫通刺/開膛槍/跳躍 are blank in the sheet (conditional tooltip text), so no pre-76 single-target arithmetic compares them; rules rely on the Balance ordering. (3) Global 7.5 values for loop averages are used only in the Lv96-100 AoE threshold, labelled as such. (4) Game8 (7.0) says Blood of the Dragon permits 3 Nastronds; TC row 3555 grants one 死者之岸預備 status. (5) Status 龍槍 is the TC name of Power Surge (+10% damage 30s, sheet rows 7397, 36955). (6) B_DRG_BASIC and B_DRG_OPEN describe the Lv100 kit; where a lower bracket's oGCD or burst rule cites only them, the tag 'sourced' means the same action's use-on-cooldown / alignment statement was read there and the action's behaviour does not change with level in the sheet (carried down, not a statement about that exact bracket). Brackets 64-100 chain rules are directly covered by B_DRG_LV. (7) The sheet export does not contain the transformed buttons 龍眼雷電 and 龍眼蒼天; rules cite the base buttons 75 and 86.

### Open questions (inherited)

- Raiden Thrust (龍眼雷電) and Draconian Fury (龍眼蒼天) action rows are not in jobdata (transformed buttons); ids needed for engine binding.
- Opener step list at Lv100 is an image on The Balance and could not be read; only ordering principles are recorded. A text opener (e.g. from the Balance image or another guide) is still needed for an exact opener script.
- Potencies of 精準刺/貫通刺/開膛槍/跳躍 below Lv76 and of 前衝刺/螺旋擊 combo values are blank in the sheet; only conditional text. Query TraitTransient/ActionTransient or the original Excel columns if exact pre-76 arithmetic is wanted.
- Whether 死者之岸預備 can stack to 3 in the TC 7.3 data (Game8 7.0 says three Nastronds per window) was not resolved from the sheet.
- Lv30-39 Jump use: unclear whether Jump is worth weaving when it would cause the character to leave melee range; verify the animation in the client.
- Power Surge (龍槍) duration for Disembowel at Lv18-25 comes from the Balance/Global (30s); TC tooltip text at that level is blank.
- DoT tick interval (3s) is general game knowledge, not read from the sheet.
- 灰機 Wiki and Icy Veins were unreachable (HTTP 403); no Chinese community cross-check for the DRG ordering.

### Ownership corrections applied (32)

- condition cites action not yet unlocked; rule dropped (x18)
- remapped 88->25772 (x2)
- remapped 84->25771 (x2)
- action 貫穿尖 not owned at Lv4; entry dropped (x1)
- action 貫穿尖 not owned at Lv6; entry dropped (x1)
- action 貫穿尖 not owned at Lv8; entry dropped (x1)
- action 貫穿尖 not owned at Lv10; entry dropped (x1)
- action 貫穿尖 not owned at Lv12; entry dropped (x1)
- action 龍尾大迴旋 not owned at Lv56; entry dropped (x1)
- action 音速刺 not owned at Lv60; entry dropped (x1)
- action 幻象衝 not owned at Lv64; entry dropped (x1)
- action 山境酷刑 not owned at Lv70; entry dropped (x1)
- action 龍炎昇 not owned at Lv90; entry dropped (x1)

## NIN (忍者 / Ninja)

Class: ROG. Start level 1. Job quest id: 65748. Source files: data/jobs/rotations/nin.json, data/jobs/rotations/rog.json.

### Sources

| id | tier | name | URL | patch | fetchStatus |
|---|---|---|---|---|---|
| S1 | T1 local sheet | TC local Action/Trait sheets | local sheets (TC named_tables) | 2026.11.05.0000.0000 | read |
| S2 | T3 community guide | The Balance: Ninja Basic Guide | https://www.thebalanceffxiv.com/jobs/melee/ninja/basic-guide/ | 7.05 (last updated 11 Aug 2024) | fetched, HTTP 200 |
| S3 | T3 community guide | The Balance: Ninja Leveling Guide | https://thebalanceffxiv.com/jobs/melee/ninja/leveling-guide | 7.4 (changelog 16 Dec 2025) | fetched, HTTP 200 |
| S4 | T2 official (global) | Square Enix NA Job Guide: Ninja | https://na.finalfantasyxiv.com/jobguide/ninja/ | 7.5-ish (Lv100) | fetched, HTTP 200 |
| S5 | T2 official (TC) | TC official Ninja guide | https://www.ffxiv.com.tw/web/intro/guide/battle/ninja/ | 7.x | fetched, HTTP 200 |
| S6 | T3 community guide | Icy Veins: Ninja leveling | https://icy-veins.com/ffxiv/ninja-leveling | 7.1 | HTTP 403 |
| S7 | T3 community wiki (huiji) | 灰機 Wiki: 忍者 | https://ff14.huijiwiki.com/wiki/忍者 | n/a | HTTP 403 |
| S8 | T3 community guide | Web searches: ninja leveling guide | (WebSearch generic queries) | n/a | searched |
| S1 (ROG) | T1 local sheet | TC local Action/Trait sheets | local sheets (TC named_tables) | 2026.11.05.0000.0000 | read |
| S2 (ROG) | T3 community guide | FFXIV Guild: Rogue (ROG) Leveling Guide & Rotation | https://ffxivguild.com/ffxiv-rog-rogue-leveling-guide/ | Shadowbringers-era (labelled ShB Updated) | fetched, HTTP 200 |
| S3 (ROG) | T3 community guide | Web search: rogue leveling guide 1-30 | (WebSearch, generic query) | n/a | searched |
| S4 (ROG) | T3 community guide | The Balance: Ninja leveling guide | https://thebalanceffxiv.com/jobs/melee/ninja/leveling-guide | 7.4 | fetched, HTTP 200 |

### Patch notes and disagreements (inherited)

Local data is TC 7.3-era (2026.11.05 client); S2 is 7.05, S3 is 7.4, S4 is 7.5-ish Lv100. Name map: 絕風=Gust Slash, 旋風刃=Aeolian Edge, 強甲破點突=Armor Crush, 風纏=Kazematoi, 攻其不備 (to Lv91)=Trick Attack, 百雷銃=Kunai's Bane, 奪取/介毒之術=Mug/Dokumori, 斷絕/夢幻三段=Assassinate/Dream Within a Dream, 忍隱=Shadow Walker, 秘技預備=Higi. TC Huton is an AoE damage ninjutsu (pre-7.0 guides: haste buff). S2 predates some Lv100 values; where S2/S3 give 4+ AoE thresholds and sheet arithmetic gives 3+ the sourced figure is kept and the gap noted.

### Open questions (inherited)

- Lv30-49 has no fetched priority source (S3 states none); every rule there is inferred or recall.
- Base potencies of 雙刃旋/絕風/旋風刃 below Lv74 and of Raiton/Suiton/Fuma Shuriken are level-conditional in the sheet and unresolved.
- Mudra GCD cost not verified; the 忍術 row shows 1.5s recast (row 2260).
- Ninki gauge max (100) and Raiju stack gain per Raiton not verified in the sheet.
- Status row ids not cited (status_names.json offset unchecked); statuses referenced by TC name.
- Openers are images in S3; only the Lv100 prose summary from S2 was available.
- Exact TCJ button-to-ninjutsu order is inferred from tooltips and S3 text.

### Ownership corrections applied (17)

- condition cites action not yet unlocked; rule dropped (x7)
- action 殘影 not owned at Lv1; entry dropped (x1)
- action 隱遁 not owned at Lv8; entry dropped (x1)
- action 掃腿 not owned at Lv8; entry dropped (x1)
- action 牽制 not owned at Lv18; entry dropped (x1)
- action 牽制 not owned at Lv20; entry dropped (x1)
- action 親疏自行 not owned at Lv30; entry dropped (x1)
- action 血雨飛花 not owned at Lv35; entry dropped (x1)
- action 八卦無刃殺 not owned at Lv50; entry dropped (x1)
- remapped 2246->3566 (x1)
- action 六道輪迴 not owned at Lv66; entry dropped (x1)

## BRD (吟遊詩人 / Bard)

Class: ARC. Start level 1. Job quest id: 66621. Source files: data/jobs/rotations/brd.json, data/jobs/rotations/arc.json.

### Sources

| id | tier | name | URL | patch | fetchStatus |
|---|---|---|---|---|---|
| S1 | T1 local sheet | TC local Action/Trait/ActionTransient sheets | local sheets (TC named_tables) | 2026.11.05.0000.0000 | read |
| S2 | T3 community guide | The Balance: Bard leveling guide | https://www.thebalanceffxiv.com/jobs/ranged/bard/leveling-guide/ | 7.4 (last updated 27 Dec 2025) | fetched (HTTP 200) |
| S3 | T3 community guide | The Balance: Bard basic guide | https://thebalanceffxiv.com/jobs/ranged/bard/basic-guide | 7.4 (last updated 27 Dec 2025) | fetched (HTTP 200) |
| S4 | T3 community guide | The Balance: Bard skills overview | https://www.thebalanceffxiv.com/jobs/ranged/bard/skills-overview/ | 7.4 (last updated 27 Dec 2025) | fetched (HTTP 200) |
| S5 | T3 community guide | The Balance: Bard advanced guide | https://www.thebalanceffxiv.com/jobs/ranged/bard/advanced-guide/ | 6.2 (last updated 13 Sep 2022) | fetched (HTTP 200) |
| S6 | T2 official (global) | Global official job guide: Bard | https://na.finalfantasyxiv.com/jobguide/bard/ | 7.5-era level-100 values | fetched (HTTP 200) |
| S7 | T2 official (TC) | TC official job guide: Bard | https://www.ffxiv.com.tw/web/intro/guide/battle/bard/ | TC current | fetched (HTTP 200) |
| S8 | T3 community guide | Console Games Wiki: Bard Guide | https://ffxiv.consolegameswiki.com/wiki/Bard_Guide | unstated (last edited 7 Dec 2022) | fetched (HTTP 200) |
| F1 | T3 community guide | Icy Veins Bard leveling | https://icy-veins.com/ffxiv/bard-leveling ; https://www.icy-veins.com/ffxiv/bard-leveling | 7.55 | failed HTTP 403 (both hosts) |
| F2 | T3 community wiki (huiji) | 灰機 Wiki 吟游诗人 | https://ff14.huijiwiki.com/wiki/%E5%90%9F%E6%B8%B8%E8%AF%97%E4%BA%BA |  | failed HTTP 403 |
| S1 (ARC) | T1 local sheet | TC local Action/Trait/ActionTransient sheets | local sheets (TC named_tables) | 2026.11.05.0000.0000 | read |
| S2 (ARC) | T3 community guide | The Balance: Bard leveling guide (covers Archer 1-29) | https://www.thebalanceffxiv.com/jobs/ranged/bard/leveling-guide/ | 7.4 (last updated 27 Dec 2025) | fetched (HTTP 200) |
| S3 (ARC) | T3 community guide | ffxivguild.com: Archer leveling guide (ShB updated) | https://ffxivguild.com/?p=8241 | Shadowbringers (posted 27 Aug 2020, updated 9 Oct 2020) | fetched (HTTP 200) |
| S4 (ARC) | T3 community guide | Console Games Wiki: Bard Guide | https://ffxiv.consolegameswiki.com/wiki/Bard_Guide | unstated (last edited 7 Dec 2022) | fetched (HTTP 200) |
| F1 (ARC) | T3 community guide | Icy Veins Bard leveling | https://icy-veins.com/ffxiv/bard-leveling ; https://www.icy-veins.com/ffxiv/bard-leveling | 7.55 | failed HTTP 403 (both hosts) |
| F2 (ARC) | T3 community wiki (huiji) | 灰機 Wiki 吟游诗人 page | https://ff14.huijiwiki.com/wiki/%E5%90%9F%E6%B8%B8%E8%AF%97%E4%BA%BA |  | failed HTTP 403 |

### Patch notes and disagreements (inherited)

Installed TC data is the 7.3-era client (2026.11.05) with the Lv100 kit. S2-S4 are The Balance 7.4 (27 Dec 2025); the global guide S6 is 7.5-era; S5 is The Balance advanced guide at patch 6.2 (Sep 2022) and is used only for ordering ideas that 7.4 pages repeat. Differences: Apex Arrow sheet 100-500 (Lv80-93) and 120-600 (Lv94+) vs global 700 maximum; Blast Arrow sheet 600 vs global 700; Radiant Encore sheet 600/700/1000 vs global 700/800/1100; Resonant Arrow 640 in both; the 6.2 guide puts Battle Voice before Radiant Finale while 7.4 puts Radiant Finale first (both are in the same window so order is not rule-critical); the Balance 7.4 basic guide says Ladonsbite on 3+ targets while the potency arithmetic favours 2. The TC sheet decides which actions and levels exist. Class-level (1-29) Archer rotation is in arc.json; Lv30-34 differs from the class only by 風蝕箭 and Mage's Ballad. The WebFetch summaries mislabel some names (the TC guide summary swapped Blast Arrow/Refulgent Arrow), so every name in this file is read from the Action sheet by id.

### Open questions (inherited)

- Song recast and duration are 120 s / 45 s in the sheet; the practical cycle (about 43 s + 43 s + 34 s) comes from S3 and assumes a GCD near 2.48 s; at other GCD speeds the cycle drifts (S5 desync section).
- Repertoire proc rate (80% per 3 s) is from S3/S6 and the 80% tooltip; not verified in the TC sheet beyond that.
- Apex Arrow potency scales with gauge; only endpoints (100/500 at Lv80-93, 120/600 from Lv94 for 20/100 gauge) are in the sheet. Intermediate values and the global-guide maximum 700 are unreconciled.
- Radiant Finale cooldown 110 s vs 120 s buffs: S2 treats it as 120 s; no fetched source says what to do if no coda is held at Lv90+.
- No Lv30-51 opener is given by any fetched source beyond S2's bracket text; op.40 is assembled from that text.
- Status ids (鷹眼, 中毒, 風蝕箭, 烈毒咬箭, 狂風蝕箭, 詩心) were not verified in the Status sheet.
- Hawk's Eye proc interaction when Barrage and Iron Jaws land at the same time is taken from S5 (6.2) and not re-checked at 7.4.

### Ownership corrections applied (42)

- condition cites action not yet unlocked; rule dropped (x12)
- action 伶牙俐齒 not owned at Lv52; entry dropped (x3)
- action 伶牙俐齒 not owned at Lv54; entry dropped (x3)
- action 九天連箭 not owned at Lv52; step skipped (x2)
- action 直線射擊 not owned at Lv1; entry dropped (x1)
- action 內丹 not owned at Lv6; entry dropped (x1)
- action 速行 not owned at Lv18; entry dropped (x1)
- action 傷頭 not owned at Lv18; entry dropped (x1)
- action 傷頭 not owned at Lv20; entry dropped (x1)
- action 風蝕箭 not owned at Lv25; entry dropped (x1)
- action 紛亂箭 not owned at Lv30; step skipped (x1)
- action 親疏自行 not owned at Lv30; entry dropped (x1)
- action 光陰神的禮讚凱歌 not owned at Lv30; entry dropped (x1)
- action 紛亂箭 not owned at Lv32; step skipped (x1)
- action 光陰神的禮讚凱歌 not owned at Lv32; entry dropped (x1)
- action 紛亂箭 not owned at Lv35; step skipped (x1)
- action 死亡箭雨 not owned at Lv40; entry dropped (x1)
- action 戰鬥之聲 not owned at Lv40; step skipped (x1)
- action 戰鬥之聲 not owned at Lv45; step skipped (x1)
- action 伶牙俐齒 not owned at Lv52; step skipped (x1)
- action 行吟 not owned at Lv52; entry dropped (x1)
- action 伶牙俐齒 not owned at Lv54; step skipped (x1)
- action 行吟 not owned at Lv54; entry dropped (x1)
- action 行吟 not owned at Lv56; entry dropped (x1)
- action 行吟 not owned at Lv60; entry dropped (x1)
- ... 1 more distinct entries in rotations.json validation_issues

## SAM (武士 / Samurai)

Class: none. Start level 50. Job quest id: 68095. Source files: data/jobs/rotations/sam.json.

### Sources

| id | tier | name | URL | patch | fetchStatus |
|---|---|---|---|---|---|
| S1 | T1 local sheet | TC local Action/Trait sheets | local sheets (TC named_tables) | 2026.11.05.0000.0000 | read |
| S2 | T2 official (TC) | TC official job guide: Samurai | https://www.ffxiv.com.tw/web/intro/guide/battle/samurai/ | TC level-100 kit | fetched |
| S3 | T2 official (global) | Global official job guide: Samurai | https://na.finalfantasyxiv.com/jobguide/samurai/ | 7.5-ish level-100 tooltips | fetched |
| S4 | T3 community guide | The Balance: Samurai basic guide | https://www.thebalanceffxiv.com/jobs/melee/samurai/basic-guide/ | 7.4 (page header) | fetched |
| S5 | T3 community guide | The Balance: Samurai leveling guide | https://www.thebalanceffxiv.com/jobs/melee/samurai/leveling-guide/ | patch field blank; changelog 7.05 (18 Aug 2024); header 6 Aug 2025 | fetched |
| S6 | T3 community guide | Game8 (JP): Samurai Lv70 rotation | https://game8.jp/ff14/279788 | 7.05 (title) | fetched |
| S7 | T3 community guide | Game8 (JP): Samurai Lv90 rotation | https://game8.jp/ff14/410617 | 7.05 (title) | fetched |
| S8 | T3 community guide | Console Games Wiki (Gamer Escape): Samurai Guide | https://ffxiv.consolegameswiki.com/wiki/Samurai_Guide | 6.1 era, page marked retired/outdated | fetched |
| S9 | T3 community guide | FFXIV Guild: Samurai leveling guide p2 (50-60) | https://ffxivguild.com/ffxiv-sam-samurai-leveling-guide/2 | Stormblood 2017-2018 | fetched |
| S10 | T3 community guide | Icy Veins: Samurai leveling | https://www.icy-veins.com/ffxiv/samurai-leveling | 7.55 | failed: HTTP 403 |
| S11 | T3 community guide | Icy Veins: Samurai rotation/openers | https://www.icy-veins.com/ffxiv/samurai-pve-dps-rotation-openers-abilities | 7.01 | failed: HTTP 403 |
| S12 | T3 community wiki (huiji) | Huiji Wiki: Samurai page | https://ff14.huijiwiki.com/wiki/武士 | - | failed: HTTP 403 |

### Patch notes and disagreements (inherited)

Installed TC data is the Dawntrail 7.3-era kit. S4 (7.4), S6/S7 (titled 7.05, S7 page updated 2025-11), S3 (7.5-ish) and S5 (7.05 changelog) agree on the 7.05 Tsubame-gaeshi/Meikyo rework that the TC sheet already contains (燕回返預備 from any non-Higanbana Iaijutsu at Lv74; 天道 at Lv100). S3 may carry 7.5 potency changes (e.g. Midare/Kaeshi +40) not present in the 7.3 TC values. S8/S9 are Stormblood/Endwalker-era (Kaiten, Hagakure fillers) and contradict the current kit: ignored. Game8 pages were read through a summarizing fetch tool, so skill names were re-matched to the TC sheet by role.

### Open questions (inherited)

- Exact Kenki gain per weapon skill (conditional tooltip text not decoded in S1).
- Fugetsu/Fuka below Lv30: sheet text says Jinpu/Shifu apply them; confirm in the playable client.
- Whether the remake enforces positionals (Gekko rear, Kasha flank) via True North.
- Higanbana potency/DoT numbers below Lv94 (only 50-per-tick at Lv94 is in S1).
- Huiji wiki and Icy Veins were unreachable (403).

### Ownership corrections applied (55)

- condition cites action not yet unlocked; rule dropped (x16)
- remapped 7477->36963 (x4)
- remapped 7498->36962 (x3)
- action 殘心 not owned at Lv90; entry dropped (x3)
- action 殘心 not owned at Lv92; entry dropped (x3)
- action 殘心 not owned at Lv94; entry dropped (x3)
- action 必殺劍・震天 not owned at Lv50; entry dropped (x1)
- action 必殺劍・曉天 not owned at Lv50; entry dropped (x1)
- action 必殺劍・曉天 not owned at Lv52; entry dropped (x1)
- action 必殺劍・九天 not owned at Lv60; entry dropped (x1)
- action 意氣衝天 not owned at Lv60; step skipped (x1)
- action 必殺劍・紅蓮 not owned at Lv60; step skipped (x1)
- action 葉隱 not owned at Lv60; entry dropped (x1)
- action 意氣衝天 not owned at Lv62; step skipped (x1)
- action 必殺劍・紅蓮 not owned at Lv62; step skipped (x1)
- action 葉隱 not owned at Lv62; entry dropped (x1)
- action 意氣衝天 not owned at Lv66; step skipped (x1)
- action 必殺劍・紅蓮 not owned at Lv66; step skipped (x1)
- action 葉隱 not owned at Lv66; entry dropped (x1)
- action 必殺劍・紅蓮 not owned at Lv68; step skipped (x1)
- action 必殺劍・閃影 not owned at Lv68; entry dropped (x1)
- action 必殺劍・紅蓮 not owned at Lv68; entry dropped (x1)
- action 必殺劍・閃影 not owned at Lv70; entry dropped (x1)
- action 風光 not owned at Lv80; entry dropped (x1)
- action 天眼通 not owned at Lv80; entry dropped (x1)
- ... 4 more distinct entries in rotations.json validation_issues

## RPR (奪魂者 / Reaper)

Class: none. Start level 70. Job quest id: 69609. Source files: data/jobs/rotations/rpr.json.

### Sources

| id | tier | name | URL | patch | fetchStatus |
|---|---|---|---|---|---|
| S1 | T1 local sheet | TC local Action/Trait sheets | local sheets (TC named_tables) | 2026.11.05.0000.0000 | read |
| S2 | T2 official (TC) | TC official job guide: Reaper | https://www.ffxiv.com.tw/web/intro/guide/battle/reaper/ | TC level-100 kit | fetched |
| S3 | T2 official (global) | Global official job guide: Reaper | https://na.finalfantasyxiv.com/jobguide/reaper/ | 7.5-ish level-100 tooltips | fetched |
| S4 | T3 community guide | The Balance: Reaper basic guide | https://www.thebalanceffxiv.com/jobs/melee/reaper/basic-guide/ | 7.5 | fetched |
| S5 | T3 community guide | The Balance: Reaper leveling guide | https://www.thebalanceffxiv.com/jobs/melee/reaper/leveling-guide/ | 7.55, updated 5 Aug 2026 (changelog newest entry says 7.4) | fetched |
| S6 | T3 community guide | Game8 (JP): Reaper top page | https://game8.jp/ff14/386501 | banner 7.55 | fetched |
| S7 | T3 community guide | Game8 (JP): Reaper Lv100 rotation | https://game8.jp/ff14/614406 | 7.5 | fetched |
| S8 | T3 community guide | Gameranbu (JP): Reaper rotation and leveling | https://gameranbu.jp/ff14/55d761b411613e2b2c63 | updated 2021-12-30 (5.55/6.0 era) | fetched |
| S9 | T3 community wiki (huiji) | Huiji Wiki Reaper page | https://ff14.huijiwiki.com/ | - | blocked-403 |
| S10 | T3 community guide | Icy Veins Reaper pages | https://www.icy-veins.com/ffxiv/reaper-leveling | - | blocked-403 |

### Patch notes and disagreements (inherited)

Installed TC data is the Dawntrail 7.3-era kit. S5 is labeled 7.55 (updated Aug 2026) while its own changelog says 7.4; S4 and S7 are 7.5; S3 shows a 7.5 section. 7.5 raised Gluttony/Void Reaping/Cross Reaping potencies (not in the 7.3 TC values). S7 says Plentiful Harvest now makes Lemure ready instead of adding 50 Shroud (7.x); the TC trait text says it grants 夜遊魂衣預備 (free Enshroud), consistent. S8 is from 2021 and predates Executioner, Sacrificium and Perfectio: used only for unlock facts. Game8 pages were read through a summarizing fetch tool that garbled skill names; matched to the TC sheet by role.

### Open questions (inherited)

- Which of Gibbet/Gallows is flank vs rear in the TC build (recall: Gibbet flank, Gallows rear).
- Exact Shroud/Soul gains per hit (conditional text not decoded in S1).
- Whether 夜遊魂鐮刀 stack count (Lemure) is 5 in the TC client; condition 'gauge:Lemure' is a placeholder.
- Lemure/Void Orbs gauge semantics for 夜遊魂切割/收割 (2 void orbs per S5).
- Immortal Sacrifice stack number for light parties (S5 says 4).

### Ownership corrections applied (46)

- condition cites action not yet unlocked; rule dropped (x8)
- action 收穫月 not owned at Lv80; entry dropped (x2)
- action 團契 not owned at Lv88; entry dropped (x2)
- action 祭牲 not owned at Lv88; entry dropped (x2)
- action 祭牲 not owned at Lv90; entry dropped (x2)
- action 夜遊魂收割 not owned at Lv80; entry dropped (x1)
- action 夜遊魂切割 not owned at Lv80; entry dropped (x1)
- action 播魂種 not owned at Lv80; entry dropped (x1)
- action 夜遊魂收割 not owned at Lv82; entry dropped (x1)
- action 夜遊魂切割 not owned at Lv82; entry dropped (x1)
- action 夜遊魂收割 not owned at Lv84; entry dropped (x1)
- action 夜遊魂切割 not owned at Lv84; entry dropped (x1)
- action 縊殺處刑 not owned at Lv88; entry dropped (x1)
- action 絞決處刑 not owned at Lv88; entry dropped (x1)
- action 斷首處刑 not owned at Lv88; entry dropped (x1)
- action 絞決處刑 not owned at Lv88; step skipped (x1)
- action 縊殺處刑 not owned at Lv88; step skipped (x1)
- action 祭牲 not owned at Lv88; step skipped (x1)
- action 團契 not owned at Lv88; step skipped (x1)
- action 縊殺處刑 not owned at Lv90; entry dropped (x1)
- action 絞決處刑 not owned at Lv90; entry dropped (x1)
- action 斷首處刑 not owned at Lv90; entry dropped (x1)
- action 絞決處刑 not owned at Lv90; step skipped (x1)
- action 縊殺處刑 not owned at Lv90; step skipped (x1)
- action 祭牲 not owned at Lv90; step skipped (x1)
- ... 10 more distinct entries in rotations.json validation_issues

## VPR (毒蛇劍士 / Viper)

Class: none. Start level 80. Job quest id: 70384. Source files: data/jobs/rotations/vpr.json.

### Sources

| id | tier | name | URL | patch | fetchStatus |
|---|---|---|---|---|---|
| S1 | T1 local sheet | TC local Action/Trait/Status sheets | local sheets (TC named_tables) | 2026.11.05.0000.0000 | read |
| S2 | T2 official (TC) | TC official guide: Viper (毒蛇劍士) | https://www.ffxiv.com.tw/web/intro/guide/battle/viper/ | Lv100 values, page dated 2026/09-11 | fetched HTTP 200 |
| S3 | T3 community guide | The Balance: Viper Basic Guide | https://www.thebalanceffxiv.com/jobs/melee/viper/basic-guide/ | 7.55 label (changelog to 7.4) | fetched HTTP 200 |
| S4 | T3 community guide | The Balance: Viper Leveling Guide | https://www.thebalanceffxiv.com/jobs/melee/viper/leveling-guide/ | 7.55 label (changelog to 7.4) | fetched HTTP 200 |
| S5 | T2 official (global) | FFXIV Lodestone/NA official job guide: Viper | https://na.finalfantasyxiv.com/jobguide/viper/ | 7.5-ish, Lv100 values | fetched HTTP 200 (first 100000 of 110062 chars read) |
| S6 | T3 community guide | Console Games Wiki: Viper | https://ffxiv.consolegameswiki.com/wiki/Viper | Dawntrail 7.x | fetched HTTP 200 (first 100000 of 143940 chars read) |
| S7 | T3 community guide | aeloria-codex: viper-leveling | https://aeloria-codex.github.io/viper-leveling.html | unstated | fetched HTTP 200, no level brackets |
| S8 | T3 community wiki (huiji) | Huiji Wiki: Viper (毒蛇剑士) | https://ff14.huijiwiki.com/wiki/%E6%AF%92%E8%9B%87%E5%89%91%E5%A3%AB | n/a | HTTP 403 |
| S9 | T3 community guide | Icy Veins: Viper leveling | https://www.icy-veins.com/ffxiv/viper-leveling | 7.55 | HTTP 403 |
| S10 | T3 community guide | Icy Veins: Viper and Pictomancer leveling | https://www.icy-veins.com/ffxiv/viper-and-pictomancer-leveling-guide | n/a | HTTP 403 |

### Patch notes and disagreements (inherited)

S1 is the 7.3-era TC client. S3/S4/S5 are labelled 7.4-7.55 (global) and describe Lv100 values; potencies in them can differ from S1. Differences seen: TC sheet gives Vicewinder 500, coils 570/620, Uncoiled Fury 680, Reawaken 750, Ouroboros not stated in the sheet; S5 gives Generation 480/680 and Ouroboros 1150 (global 7.5-ish). S3 says Rattling Coil max 2 -> 3 at Lv88 (matches TC trait 飛蛇之魂效果提高 q88; the TC trait text at Lv84 (蛇行 charges) is separate). S4 'Levels 70-73' wording is its own bracket label and is not an unlock threshold (Viper starts at 80 in retail). Many sheet tooltip potency values are truncated (blank after 威力：); only values quoted from traits 674/675 or complete tooltips are used for arithmetic.

### Open questions (inherited)

- Exact first-cycle finisher choice and which venom status (銳牙【側擊/側裂/背擊/背裂】, Status rows 3645-3648) is granted by which finisher is not exposed by the sheet tooltips; the rules use 'press the glowing finisher' and the status names.
- English names for the 側/背, 擊/裂 finishers are by naming convention (Flanksting/Flanksbane/Hindsting/Hindsbane); check against global data before surfacing.
- S3/S4 openers are images; no opening GCD list is recorded (opener null in all brackets). A level-100 opener must be taken from a transcription of those images or from Icy Veins/Etro (403 here).
- Sheet comboFrom for 參之大牙 (34618/34619) lists only 貳之大牙【猛襲】 (34616); whether the 疾速 route also continues is unverified.
- Potency per level before the Lv74/84 trait values (fang steps, finishers, maws, twin oGCDs, Death Rattle, Last Lash) is not in the sheet; low-level thresholds rely on Lv74+ values.
- Reawaken potency: sheet tooltip says 750 AoE (65% falloff); Generation/Ouroboros potencies come from S5 only.
- Serpent's Ire at Lv86-89 has no sourced usage guidance; rule is inferred.
- Snake Scales (蛇鱗術) and its Backlash line exist as PvP rows (39185-39188) but PvE rows were not found in the sheet; not modelled.
- Huiji Wiki (403) and Icy Veins (403) were unreadable; Huiji detail/data pages for per-level potency remain to be consulted (the user supplied wiki detail pages may exist offline).

### Ownership corrections applied (2)

- action 飛蛇連尾擊 not owned at Lv90; entry dropped (x1)
- action 飛蛇亂尾擊 not owned at Lv90; entry dropped (x1)

## MCH (機工士 / Machinist)

Class: none. Start level 30. Job quest id: 67232. Source files: data/jobs/rotations/mch.json.

### Sources

| id | tier | name | URL | patch | fetchStatus |
|---|---|---|---|---|---|
| S1 | T1 local sheet | TC local Action/Trait sheets (Action, Trait, ActionTransient, ClassJob) | local sheets (TC named_tables) | 2026.11.05.0000.0000 | read |
| S2 | T3 community guide | The Balance, Machinist Leveling Guide | https://www.thebalanceffxiv.com/jobs/ranged/machinist/leveling-guide/ | 7.2 (page says updated 12 Apr 2025; changelog text ends at 6.2) | fetched HTTP 200 |
| S3 | T3 community guide | The Balance, Machinist Basic Guide | https://www.thebalanceffxiv.com/jobs/ranged/machinist/basic-guide/ | 7.3 (page says updated 5 Aug 2025) | fetched HTTP 200 |
| S4 | T2 official (global) | FFXIV official global Job Guide: Machinist | https://na.finalfantasyxiv.com/jobguide/machinist/ | 7.5-era level-100 tooltips | fetched HTTP 200 |
| S5 | T2 official (TC) | TC official job guide: 機工士 | https://www.ffxiv.com.tw/web/intro/guide/battle/machinist/ | TC live (level-100 values) | fetched HTTP 200 |
| S6 | T3 community guide | Aeloria Codex, machinist leveling | https://aeloria-codex.github.io/machinist-leveling.html | not stated (Dawntrail-era) | fetched HTTP 200 |
| S7 | T3 community guide | Gamer Escape (consolegameswiki), Machinist Guide | https://ffxiv.consolegameswiki.com/wiki/Machinist_Guide | no patch named; last edited Feb 2023 (Endwalker-era) | fetched HTTP 200 |
| F1 | T3 community guide | Icy Veins Machinist leveling guide | https://www.icy-veins.com/ffxiv/machinist-leveling ; https://icy-veins.com/ffxiv/machinist-leveling | 7.0 | HTTP 403 on both hosts |
| F2 | T3 community wiki (huiji) | 灰機 Wiki 机工士 page | https://ff14.huijiwiki.com/wiki/%E6%9C%BA%E5%B7%A5%E5%A3%AB | - | HTTP 403 |

### Patch notes and disagreements (inherited)

Installed TC data is 7.3-era: Hypercharge (Lv30) gives 5 stacks of 過熱 for 10s; 槍管加熱 (Barrel Stabilizer, Lv66) gives 超荷預備 (a free Hypercharge, not 50 Heat as in the older S2 text) and at Lv100 also 全金屬爆發預備; Queen (Lv80) replaces Rook; Chain Saw (Lv90) / Excavator (96) / Full Metal Field (100). S2 (7.2) text still uses older values: Hot Shot at 300 potency (sheet row 2872 says 240), Hypercharge as +20 potency for 7.5s about three GCDs (sheet row 17209: +20 on single-target MCH weaponskills for 10s over 5 stacks; the 7.5s figure equals five 1.5s Heat Blast casts, so the two agree), Barrel Stabilizer granting 50 Heat. S2 also still calls Wildfire 150 potency per hit at Lv70 (sheet is blank below the Lv78 trait value of 240). S3 (7.3) is level 100 only and uses 2.50 GCD assumptions. The Heat Blast 1.5s recast cited by S2 is a status effect of 過熱 and is not visible in the Action row (row 7410 recast 2.5); no conflict. Heated combo potencies below Lv84 are blank in the sheet and are left unresolved; combo potency arithmetic below Lv54 uses rows 2866/2868/2873 (140 / 210 / 270 in combo). Unlike the exemplar, there is no class file: the sheet lists base actions from Lv1 to Lv26 and the job starts at Lv30 so all of them are present from the first level.

### Open questions (inherited)

- Heated combo potencies (熱分裂彈/熱獨頭彈/熱狙擊彈) below Lv84, Auto Crossbow/Scattergun/Blazing Shot potencies below Lv94 and Wildfire per-hit values below Lv78 are blank in the sheet tooltip, so those AoE thresholds are the sourced counts (S2/S3) rather than derived.
- Hot Shot potency: sheet 240 vs S2 300 (patch drift). Ordering is unaffected.
- 槍管加熱 (Barrel Stabilizer) grants a free Hypercharge in the TC 7.3 data, while S2 describes 50 Heat; the planner should use the TC behaviour.
- Opener sequence: no fetched source gives the full opener (S3 links an Openers page that was not fetched; S5 states TC guide has none). Opener rules are the sourced fragments only.
- Queen schedule (S3) assumes 2.50 GCD and level 100 loops; applying it at Lv90-99 is an approximation, and S2 notes at Lv80 less Battery is generated (no Chain Saw).
- Heat generation per action beyond combo (+5 per Split/Slug/Clean per S4) is not tabulated for Drill/Air Anchor/Chain Saw in the sheet; recall only.
- Icy Veins (403) and 灰機 (403) unreadable, so no third source cross-checks the leveling bracket content.

### Ownership corrections applied (45)

- remapped 7410->36978 (x8)
- condition cites action not yet unlocked; rule dropped (x7)
- remapped 2866->7411 (x4)
- remapped 2870->25786 (x4)
- remapped 2868->7412 (x3)
- action 烈焰彈 not owned at Lv66; entry dropped (x2)
- action 霰彈槍 not owned at Lv80; entry dropped (x2)
- action 熱分裂彈 not owned at Lv50; entry dropped (x1)
- action 自動連弩 not owned at Lv50; entry dropped (x1)
- action 熱分裂彈 not owned at Lv52; entry dropped (x1)
- action 熱狙擊彈 not owned at Lv58; entry dropped (x1)
- action 熱獨頭彈 not owned at Lv58; entry dropped (x1)
- action 熱狙擊彈 not owned at Lv60; entry dropped (x1)
- action 熱狙擊彈 not owned at Lv62; entry dropped (x1)
- remapped 2873->7413 (x1)
- action 毒化衝擊 not owned at Lv66; entry dropped (x1)
- action 火焰噴射器 not owned at Lv66; entry dropped (x1)
- action 毒化衝擊 not owned at Lv68; entry dropped (x1)
- action 火焰噴射器 not owned at Lv68; entry dropped (x1)
- action 毒化衝擊 not owned at Lv70; entry dropped (x1)
- action 雙將 not owned at Lv90; entry dropped (x1)
- action 將死 not owned at Lv90; entry dropped (x1)

## DNC (舞者 / Dancer)

Class: none. Start level 60. Job quest id: 68785. Source files: data/jobs/rotations/dnc.json.

### Sources

| id | tier | name | URL | patch | fetchStatus |
|---|---|---|---|---|---|
| S1 | T1 local sheet | TC local Action/Trait sheets (Action, Trait, ActionTransient, ClassJob) | local sheets (TC named_tables) | 2026.11.05.0000.0000 | read |
| S2 | T3 community guide | The Balance, Dancer Leveling Guide | https://thebalanceffxiv.com/jobs/ranged/dancer/leveling-guide | 7.40 (page says updated 1 Jan 2026) | fetched HTTP 200 |
| S3 | T3 community guide | The Balance, Dancer Basic Guide | https://www.thebalanceffxiv.com/jobs/ranged/dancer/basic-guide/ | 7.40 (page says updated 16 Dec 2025) | fetched HTTP 200 |
| S4 | T2 official (global) | FFXIV official global Job Guide: Dancer | https://na.finalfantasyxiv.com/jobguide/dancer/ | 7.5-era level-100 tooltips | fetched HTTP 200 |
| S5 | T2 official (TC) | TC official job guide: 舞者 | https://www.ffxiv.com.tw/web/intro/guide/battle/dancer/ | TC live (level-100 values) | fetched HTTP 200 |
| S6 | T3 community guide | Aeloria Codex, dancer leveling | https://aeloria-codex.github.io/dancer-leveling.html | not stated (Dawntrail-era) | fetched HTTP 200 |
| S7 | T3 community guide | Gamer Escape (consolegameswiki), Dancer Guide | https://ffxiv.consolegameswiki.com/wiki/Dancer_Guide | no patch named | fetched HTTP 200 (first 100000 of 123124 characters read) |
| F1 | T3 community guide | Icy Veins Dancer leveling guide | https://www.icy-veins.com/ffxiv/dancer-leveling ; https://icy-veins.com/ffxiv/dancer-leveling | 6.55 | HTTP 403 on both hosts |
| F2 | T3 community wiki (huiji) | 灰機 Wiki 舞者 page | https://ff14.huijiwiki.com/wiki/%E8%88%9E%E8%80%85 | - | HTTP 403 |

### Patch notes and disagreements (inherited)

Installed TC data is a 7.3-era client: Standard Finish potency 360/540/(850 at 2 steps) with 落幕舞 (Last Dance, Lv92) granted by Standard Finish; Technical Finish 350/540/720/900/(1300 at 4 steps) with 提拉納 (Tillana) and 拂曉舞 (Dance of the Dawn, Lv100); 結束動作 (Finishing Move, Lv96) from 百花爭艷. S2/S3 are patch 7.40 (Dec 2025/Jan 2026), newer than the client (7.3-era), but the DNC kit levels in S2 equal the sheet's unlock levels, so the differences that matter are small. Most single-target and combo potencies are blank in the tooltip (base potency depends on a trait): 瀑瀉, 噴泉 combo, 逆瀑瀉, 墜噴泉, 扇舞・序, 扇舞・急, 扇舞・終, 劍舞, 提拉納 ... only the Lv94 trait gives 瀑瀉 220, 噴泉 120, 逆瀑瀉 280, 墜噴泉 340, 扇舞・序 180, 扇舞・急 220, 劍舞 520, 扇舞・終 420. Comparisons for lower levels are therefore sourced counts, not arithmetic. S3 also says Standard Step alternates with Finishing Move on 'every 30s' and 'every minute' in different places; the sheet gives Standard Step (15997) and Finishing Move (36984) a shared 30s cooldown group (cdg 7) and Flourish a 60s one. The sheet names the 'Flourishing' procs 對稱投擲・百花爭艷 / 非對稱投擲・百花爭艷 / 扇舞・急預備 / 扇舞・終預備 / 結束動作預備 (Lv72/86/96) and the Devilment proc 流星舞預備 (Lv90). The Balance basic guide (S3) rules are for Lv100 only; lower brackets use S2's per-level lines.

### Open questions (inherited)

- Dance step execution: the four step actions (15999-16002, 1.5s each, GCD group 58) are chosen by the game from the dance gauge; the planner must read the required step. Standard Step needs 2 correct steps (850 / 5%) and Technical Step needs 4 (1300 / 5%).
- Single-target and combo potencies for 瀑瀉, 噴泉 (combo), 逆瀑瀉, 墜噴泉, 扇舞・序, 扇舞・急, 劍舞 below Lv94 are blank in the tooltip; AoE thresholds below Lv94 are the sourced 2+ rule and not derived.
- Partner choice: S2 gives melee > caster > physical ranged, S3 a finer ranking (Lv100 only). For the remake, AI partners can be chosen from the party composition; the S3 ranking is an input for later tuning.
- S3 states Standard Step alternation both as every 30s and every minute; the sheet makes Standard Step and Finishing Move share a 30s cooldown, Flourish 60s. The planner should follow the sheet cooldowns.
- Whether Standard Step should be held when a Technical Step is coming (6s rule) before Lv70 is not applicable; the 6s rule is S3 Lv100 text used from Lv70.
- Retail start level is 60 (S2, ClassJob Column42); the sheet carries actions from Lv1, kept as sync-only brackets DNC.s1/DNC.s2. Level-synced behaviour below 60 in the remake (if ever used) should use those brackets.
- Icy Veins (403) and 灰機 (403) unreadable; only The Balance (two pages) gives per-level content.

### Ownership corrections applied (12)

- condition cites action not yet unlocked; rule dropped (x4)
- action 扇舞・急 not owned at Lv60; entry dropped (x2)
- action 扇舞・急 not owned at Lv62; entry dropped (x2)
- action 流星舞 not owned at Lv86; entry dropped (x2)
- action 流星舞 not owned at Lv88; entry dropped (x2)
