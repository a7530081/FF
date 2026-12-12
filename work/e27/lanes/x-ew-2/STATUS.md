# E27 lane x-ew-2: Endwalker (曉月) main story 6.0-6.55, slice 2 of 4 (positions 40-78, quests 69932 .. 69970)

ENGINEERING DATA AND CHECKS ONLY. Nothing here was played in the original client or run against a server; no row is a client result. Built against HEAD 35da1f26 (HEAD moves while other lanes land; only the `head` field of register.json/inventory.json depends on it). The patch was `git apply --check`ed again at handback.

## 1. Result

| item | count |
|---|---|
| quests in the slice | 39 (positions 40-78 of 155; previous slice ends with 69931 神之門 at position 39, next slice starts after 69970 東風歐洛斯的冷笑 = position 79) |
| resolved = registered in `register.json` `quests[]` | **0** |
| definition drafts written (served capabilities only: no closed capability, no quest battle, no duty) | 4: 69937 兔兔族的世界, 69939 近距離接觸異文化, 69954 這個世界的末日, 69967 見證奇觀之人 (all talk + cutscene; all still OPEN, see blockers) |
| open | 39 (every quest has the territory blocker, section 4) |
| closed capability, the other 35 | eobj-interact 35 (9 of them are pure arrival/area targets, no EObj, no kill, no quest battle), event-enemies 9, instance-duty 2 (69934, 69945), emote 2 (69940, 69961), quest-battle 1 (69968 QB 5046) |
| scene dispatch (data/story/msq/scene-map.json) | 28 complete=false (no basis), 9 complete/inferred-order, 2 complete/speaker-join (69957, 69962); none played |

Why zero: every quest of this slice happens in 嘆息海 (959), 厄爾庇斯 (961), 薩維奈島 (957), 拉札漢 (963) and a number of event/instance territories; none of them has an NPC data file under `data/original-client/npcs/` (the folder holds only 37 files, ids 128-418 and 1053, none of the 16 territories below). The 4 drafts have only served capabilities, but their territories are unserved and their scene dispatch is not measured (2 of the 4 have no scene map at all, 2 only inferred-order). They stay `registered:false, enabled:false`.

## 2. Method (MEASURED unless marked)

- Order: Quest sheet (named_tables exd, layout `tools/story/tc-layout.json`, header sha256 checked) rows with `Expansion = 4` and `JournalGenre` 11 (曉月之終途, 108 quests) or 12 (嶄新的冒險, 47 quests) that have a ScenarioTree row, sorted by (ScenarioTree.Column6 = order key, row id): 155 quests. Same method as work/e26/plan/msq-c.md and lane x-sb-2. Asserted by builder and checker: no quest comes before one of its own PreviousQuest rows; the set equals the projection's `inMsq` set for expansion 4 (`data/story/quests/quests/*.json`). The only prerequisite outside the 155 is 69602 (first quest 69893 揚帆遠航, Shadowbringers end).
- Split: `divmod(155, 4)` = sizes 39, 39, 39, 38 (the same rule as lanes x-hw-3 / x-sb-2). Slice 2 = positions 40-78. A sibling lane that uses another rule would disagree on the boundary quests 69931 / 69932 and 69970 / next; both are in the register (`previousSliceLast`, `slice.ids`).
- Names, levels, previous chains, issuer/receiver/step-target ENpc names are asserted against the Quest and ENpcResident sheets (builder asserts, checker re-derives). Names are TC verbatim; nothing is invented.
- Clue only: `work/codex/ew-base/routes/main.json` (155 ids in the same order: `orderCheck.equalsCodexMainJson` true) and `work/codex/ew-base/quest-status.json` (Codex status OPEN for all 39, kept as `clueCodex`, never used as a value). Codex proposal folders that cite quests of this slice (clue only, none applied or registered here): 69931-intro (69932), 69932-transfer (69932), 69945-intro and 69945-service (69944-69946), multi-talk (69937), companions (69946), sky-compat (69945, 69946), encounter-routes (69942), find-actors (69958), lunar-compat and object-routes (69944, 69955). The xrev-曉月 review (work/e27/lanes/xrev-曉月-a/REVIEW-FOR-CODEX.md) C6 names 69945/69946 as covered by more than one proposal; any later registration of these two needs one owner per (quest, seq). Its C1 (no duty has a BNpcName boss binding or spawn data) applies to 69934 and 69945 here.
- Overlap with other lanes: no register.json/STATUS under work/e27/lanes defines any quest of 69932-69970 (grep on ids). Sibling x-ew-1 holds only build_xew1.py at the time of the check.
- Capability derivation follows the repo rule (`work/e25d/tools/build_playable_e25d.py`, EOBJ_TYPES): interact-eobj, wait-at-location, investigate and enter-area (a Level type 51 PopRange target) are all `eobj-interact`; BNpcBase enemy listeners = `event-enemies`; `trade` scene steps = `hand-over`; ToDo text naming an emote = `emote`; cutscenes = `cutscene`. Served set (`ClientQuests.cs` FrontServedCapabilities, asserted by the builder): guild-join, scene-zone-move, hand-over (still needs OF_QUEST_ALLOW_HANDOVER=1 and the M2 answer carrier), cutscene (needs the OF_SCENES_NEW=1 SceneRun path). `talk` needs none.
- INFERRED: the capability tags and that arrival steps only need an arrival rule; scene dispatch labels come from scene-map.json (inferred-order/speaker-join are guesses, not played).

## 3. Switches and what the patch does

One patch, `x-ew-2-e27-definitions.patch`, new files only under `data/original-client/quests/e27-x-ew-2/`: `register.json` (inert: `registered/enabled/live` false, `quests: []`), `inventory.json` (all 39 quests), 4 draft files `<id>.json` (schema `e27-x-ew-2-definition-draft/1`, deliberately not the definitions-e25d schema: no scene map is built because scene dispatch is not determined), `inventory.md`, `territories.md`, `build_xew2.py` (regenerates everything read-only: `python -I -B -X utf8 build_xew2.py <repo root> <out dir>`), `check_xew2.py`.

Switches: none. Nothing in the front or host reads `e27-x-ew-2/`, so the patch is inert until an integrator registers something. No HOOKS needed. The same two scripts sit next to this file in the lane folder.

Checker: `python -I -B -X utf8 data/original-client/quests/e27-x-ew-2/check_xew2.py --selftest` (after apply; `XEW2_ROOT`/`XEW2_DIR` override the paths). It re-derives the slice from the sheets, checks names/levels/previous/NPC names, inertness, that no draft has a closed capability, that the unserved-territory claim equals the missing npcs file, that nothing is in playable.json, and it catches 8 planted mistakes. Result: `check_xew2: 0 failures, 8 selftests caught` (run in-tree and after applying the patch into an empty scratch repo).

Area-only quests (9; `register.onlyAreaBlocked`): 69935, 69946, 69951, 69952, 69957, 69958, 69959, 69962, 69966 are blocked on `eobj-interact` only because a step is an arrival at a PopRange/Level type 51 location. If the integrator decides a served arrival rule covers `enter-area`, these become capability-clean, still behind the territory blocker.

## 4. Territories not served (list once for the slice; TerritoryType rows)

All 16 have no `data/original-client/npcs/<id>.json` and no row in `data/territories/served-index.json` (authorityServed None in register.json). `bg` = TerritoryType.Column0, `bgPath` = Column1, name = PlaceName of Column5. Rows 970 (萬相森國, CFC 789), 992 (月球深處, CFC 802, 佐狄亞克殲滅戰) are duty territories; 1014 (ec032) and 1028 (u5fa_event) are battle/event copies of 961 and 992.

| TerritoryType | bg | bgPath | PlaceName | quests of this slice |
|---|---|---|---|---|
| 813 | n4f1 | ex3/01_nvt_n4/fld/n4f1/level/n4f1 | 雷克蘭德 | 69955 |
| 819 | n4t1 | ex3/01_nvt_n4/twn/n4t1/level/n4t1 | 水晶都 | 69955,69956 |
| 844 | n4e1 | ex3/01_nvt_n4/evt/n4e1/level/n4e1 | 觀星室 | 69956 |
| 957 | m5f1 | ex4/02_mid_m5/fld/m5f1/level/m5f1 | 薩維奈島 | 69945,69948,69949,69950,69951,69952,69953 |
| 958 | m5f2 | ex4/02_mid_m5/fld/m5f2/level/m5f2 | 加雷馬 | 69944 |
| 959 | u5f1 | ex4/04_uvs_u5/fld/u5f1/level/u5f1 | 嘆息海 | 69932,69933,69934,69935,69936,69937,69938,69939,69940,69941,69942,69943,69944 |
| 961 | n5f1 | ex4/01_nvt_n5/fld/n5f1/level/n5f1 | 厄爾庇斯 | 69956,69957,69958,69959,69960,69961,69962,69963,69964,69965,69966,69967,69968,69969,69970 |
| 962 | k5t1 | ex4/03_kld_k5/twn/k5t1/level/k5t1 | 舊薩雷安 | 69944,69945 |
| 963 | m5t1 | ex4/02_mid_m5/twn/m5t1/level/m5t1 | 拉札漢 | 69945,69946,69947,69948,69953,69954,69955 |
| 970 | m5d3 | ex4/02_mid_m5/dun/m5d3/level/m5d3 | 萬相森國 | 69945 |
| 987 | k5e1 | ex4/03_kld_k5/evt/k5e1/level/k5e1 | 正廳 | 69944,69945 |
| 992 | u5fa | ex4/04_uvs_u5/fld/u5fa/level/u5fa | 月球深處 | 69934 |
| 1014 | ec032 | ex4/01_nvt_n5/fld/n5f1/level/n5f1 | 厄爾庇斯 | 69968 |
| 1024 | m5e3 | ex4/02_mid_m5/evt/m5e3/level/m5e3 | 神門之間 | 69932,69944 |
| 1028 | u5fa_event | ex4/04_uvs_u5/fld/u5fa/level/u5fa | 月球深處 | 69934 |
| 1031 | n5e1 | ex4/01_nvt_n5/evt/n5e1/level/n5e1 | 前關門 | 69956 |

## 5. Duties, quest battles, items (MEASURED from the quest projection / sheets)

- 69934 拯救星球的英雄: instance content 20080 = CFC 802 佐狄亞克殲滅戰 (territory 992 月球深處, Lv83, 討伐殲滅戰); `bossBNpcBase` 0 = boss BNpcName binding OPEN.
- 69945 燃燒的天空: instance content 83 = CFC 789 末日樹海萬相森國 (territory 970, Lv85, 迷宮挑戰); `bossBNpcBase` 0 = binding OPEN.
- 69968 上一任阿謝姆的教導: QUESTBATTLE0 = 5046, no QuestBattle sheet row with that id, no territory (OPEN; xrev C9 lists it among the 8 EW quest battles without a placement candidate).
- No solo instance is declared in this slice.
- Kill targets: 42 step targets are `(BNpcBase)` rows with no BNpcName binding (AGENTS.md enemy rule) in 9 quests (event-enemies). `tools/job_audit/check_enemy_names.py` was NOT run (no definitions exist).
- Placement exactness: 178 ENpc step-target placements have no exact (base id + instance id) row in the npcs folder; this only matters once a territory is served.
- Quest items and rewards per quest are in `inventory.json` (`itemsUsed`, `rewards`); each draft carries rewards verbatim from the Quest projection.

## 6. Evidence labels

- MEASURED: quest ids, names, levels, previous chains, order keys, issuer/receiver and step-target ENpc names, territory rows, duty/QB links: sheets and the sheet-derived projection, asserted again by `check_xew2.py`. Territory-served claim: absence of `data/original-client/npcs/<id>.json`.
- INFERRED: capability tags, scene dispatch (scene-map.json basis), that the 4 drafts would be registrable once territory and dispatch are measured.
- OPEN: all client behaviour. Whether the client enters 嘆息海 (959) / 厄爾庇斯 (961) through the local server, EXP/level ramp 83 -> 87 (not measured), the M2 hand-over answer carrier, the cutscene flags (M1), boss/enemy BNpcName bindings, QB 5046.

## 7. Shortest live measurement for what is unresolved

1. Territory service (the first wall): produce `data/original-client/npcs/959.json` (then 961, 957, 963) with the existing npcs tool from the existing layout data, add them to the served index, and place a level-83 test character in 嘆息海 with 69931 granted. Pass: the client shows the zone and the ENpcs of 69932 (issuer 古・拉哈・提亞) without the front refusing.
2. Then 69937 兔兔族的世界 (talk x3 plus cutscene 2648; scene-map complete=false) and 69967 見證奇觀之人 (inferred-order, territory 961): grant the predecessor, talk through the steps, record which scenes the client requests and whether the report completes.
3. The 9 area-only quests need one arrival measurement (walk into a PopRange target, e.g. 69935 step 1) before any of them can be called served.

## 8. Per-quest inventory (generated, same as `inventory.md`)

Columns: position in the 155-quest order; quest id; TC name; level; PreviousQuest ids; issuer -> receiver and step targets (`(BNpcBase)` = kill target with no BNpcName binding yet, `(EObj)` = interactable object); territories (`*` = no NPC data); steps `seq:kinds` (`area` = arrival at a PopRange target, 255 = report); capabilities with the closed ones in parentheses; duties/quest battles; scene-map completeness/basis; blocker kinds.

| pos | id | TC name | Lv | previous | NPCs: issuer -> receiver; step targets | territories (* = no NPC data) | steps | capabilities (closed) | duties / QB | scene map | blocker kinds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 40 | 69932 | 月亮的囚徒 | 83 | 69931 | 古・拉哈・提亞 -> 月面監視者; 亞拉戈傳送裝置(EObj) / 像是古代人的幻影 / (BNpcBase) / (BNpcBase) / (BNpcBase) / 像是古代人的幻影 / 指定地點(EObj) | 959*,1024* | 1:interact-eobj 2:area 3:kill+talk 4:talk 5:interact-eobj 255:area | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 41 | 69933 | 嘆息海 | 83 | 69932 | 月面監視者 -> 傾訴心聲的幻影; 悽愴低語的幻影 / 身形模糊的幻影 / 寂寞低語的幻影 / 憂傷低語的幻影 / 散發光輝的大狗 / 散發光輝的大狗 / 脆弱低語的幻影 / (BNpcBase) / (BNpcBase) / (BNpcBase) / 脆弱低語的幻影 / 散發光輝的大狗 / 散發光輝的大狗 / 傾訴心聲的幻影 | 959* | 1:talk 2:talk 3:talk 4:talk 5:area+talk 6:kill+talk 7:talk 8:area+talk 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 42 | 69934 | 拯救星球的英雄 | 83 | 69933 | 散發光輝的大狗 -> 月面監視者; 散發光輝的大狗 / 月面監視者 | 959*,992*,1028* | 1:talk 2:area 3:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 20080 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 43 | 69935 | 過去的記錄 | 84 | 69934 | 月面監視者 -> 雅・修朵拉; 雅・修朵拉 | 959* | 1:area 2:area 3:area 4:area 5:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 44 | 69936 | 月球的船員 | 84 | 69935 | 月面監視者 -> 桑克瑞德; 月面監視者 / 月面監視者 / 螢光小菇(EObj) / 月面監視者 / 雅・修朵拉 / 桑克瑞德 / 阿爾戈斯 / 阿爾戈斯 | 959* | 1:talk 2:talk 3:interact-eobj 4:talk 5:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 45 | 69937 | 兔兔族的世界 | 84 | 69936 | 桑克瑞德 -> 生命威; 開心的兔兔族 / 迷糊的兔兔族 / 充滿活力的兔兔族 / 生命威 | 959* | 1:talk 2:talk 3:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 46 | 69938 | 不分喜惡 | 84 | 69937 | 生命威 -> 烹飪威; 生命威 / 保存食物的貨箱(EObj) / 烹飪威 / 烹飪威 | 959* | 1:talk 2:interact-eobj 3:talk 4:area 255:talk | eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 47 | 69939 | 近距離接觸異文化 | 84 | 69938 | 生命威 -> 成長威; 生命威 / 心神不寧的兔兔族 / 心跳不已的兔兔族 / 心神不寧的兔兔族 / 生命威 / 心跳不已的兔兔族 / 坐立不安的兔兔族 / 成長威 / 成長威 | 959* | 1:talk 2:talk 3:talk 4:talk 5:talk 6:talk 255:talk | cutscene (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 48 | 69940 | 一同散步 | 84 | 69939 | 成長威 -> 雅・修朵拉; 成長威 / 成長威 / 成長威 / 成長威 / 成長威 / 成長威 / 成長威 / 成長威 / 成長威 / 雅・修朵拉 | 959* | 1:talk 2:talk 3:talk 4:talk 5:area+talk 6:area+talk 7:area+talk 8:area+talk 9:area+talk 255:talk | emote,eobj-interact (emote,eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 49 | 69941 | 薄情之人 | 84 | 69940 | 桑克瑞德 -> 尤里安傑; 指定地點(EObj) / 指定地點(EObj) / 尤里安傑 / 指定地點(EObj) / 尤里安傑 | 959* | 1:interact-eobj 2:interact-eobj 3:area+interact-eobj+standby+talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 50 | 69942 | 想法上的偏差 | 84 | 69941 | 尤里安傑 -> 雅・修朵拉; 尤里安傑 / 指定地點(EObj) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 指定地點(EObj) / 尤里安傑 / 雅・修朵拉 / 指定地點(EObj) / 雅・修朵拉 | 959* | 1:talk 2:interact-eobj+kill 3:interact-eobj 4:talk 5:talk 6:interact-eobj 255:talk | eobj-interact,event-enemies (eobj-interact,event-enemies) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 51 | 69943 | 尤里安傑的決心 | 84 | 69942 | 成長威 -> 尤里安傑; 成長威 / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 雅・修朵拉 / 尤里安傑 | 959* | 1:talk 2:area+kill 3:talk 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 52 | 69944 | 亞伊太利斯的明天 | 84 | 69943 | 雅・修朵拉 -> 歐吉卡・岑吉卡; 桑克瑞德 / 露琪亞 / 可露兒 / 指定地點(EObj) / 歐吉卡・岑吉卡 | 958*,959*,962*,987*,1024* | 1:talk 2:talk 3:talk 4:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 53 | 69945 | 燃燒的天空 | 85 | 69944 | 塔塔露 -> 阿希旺; 阿希旺 / 親衛隊的星戰士 / 阿希旺 | 957*,962*,963*,970*,987* | 1:area 2:area 3:talk 4:area 5:area+talk 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 83 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 54 | 69946 | 偽神獸的真相 | 85 | 69945 | 阿希旺 -> 彌利爾; 古・拉哈・提亞 / 努哈狄恩 / 古・拉哈・提亞 / 古・拉哈・提亞 / 古・拉哈・提亞 / 古・拉哈・提亞 / 彌利爾 / 古・拉哈・提亞 | 963* | 1:talk 2:talk 3:area+standby+talk 4:area+talk 5:area+standby+talk 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 55 | 69947 | 災禍的漩渦中 | 85 | 69946 | 彌利爾 -> 吉納巴哈; 古・拉哈・提亞 / 古・拉哈・提亞 / 吉納巴哈 / 古・拉哈・提亞 / 伽瑪羅 / 輕巧的木箱(EObj) / 輕巧的木箱(EObj) / 普通的木箱(EObj) / 普通的木箱(EObj) / 沉重的木箱(EObj) / 沉重的木箱(EObj) / 伽瑪羅 / 吉納巴哈 | 963* | 1:area+talk 2:area+standby+talk 3:talk 4:talk 5:interact-eobj 6:area+interact-eobj+standby 7:interact-eobj 8:area+interact-eobj+standby 9:interact-eobj 10:area+interact-eobj+standby 11:talk 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 56 | 69948 | 被絕望蠶食的大地 | 85 | 69947 | 古・拉哈・提亞 -> 阿爾菲諾; 阿爾菲諾 / 指定地點(EObj) / (BNpcBase) / 指定地點(EObj) / (BNpcBase) / (BNpcBase) / 阿莉塞 / 阿爾菲諾 | 957*,963* | 1:area 2:talk 3:interact-eobj+kill 4:interact-eobj+kill 5:talk 6:area 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 57 | 69949 | 生乃一條無盡危路 | 85 | 69948 | 阿爾菲諾 -> 摩提夏; 摩提夏 / 摩提夏 / (BNpcBase) / (BNpcBase) / 凱剌謝弗 / (BNpcBase) / 摩提夏 | 957* | 1:talk 2:talk 3:area+kill 4:talk 5:area 6:area+kill 7:area 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 58 | 69950 | 唯有死在盡頭停駐 | 85 | 69949 | 摩提夏 -> 阿爾菲諾; 耶如維特 / 阿莉塞 / (BNpcBase) / 波洛伽護法村的女性 / 摩提夏 / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 阿爾菲諾 | 957* | 1:talk 2:talk 3:area+kill 4:talk 5:talk 6:area+kill 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 59 | 69951 | 你的守護者 | 85 | 69950 | 阿莉塞 -> 阿爾菲諾; 麥梵 / 阿爾菲諾 / 阿爾菲諾 | 957* | 1:area 2:talk 3:area 4:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 60 | 69952 | 微小的日常 | 85 | 69951 | 艾斯蒂尼安 -> 尼答娜; 弗里多拉 / 尼答娜 / 尼答娜 | 957* | 1:talk 2:talk 3:area 255:talk | eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 61 | 69953 | 在它的羽翼下 | 85 | 69952 | 摩提夏 -> 阿爾菲諾; 艾斯蒂尼安 / 桑克瑞德 / 指定地點(EObj) / 阿爾菲諾 | 957*,963* | 1:talk 2:talk 3:area 4:area 5:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 62 | 69954 | 這個世界的末日 | 85 | 69953 | 親衛隊的星戰士 -> 桑克瑞德; 親衛隊的星戰士 / 親衛隊的星戰士 / 親衛隊的星戰士 / 親衛隊的星戰士 / 彌利爾 / 雅・修朵拉 / 桑克瑞德 | 963* | 1:talk 2:talk 3:talk 4:talk 5:talk 6:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 63 | 69955 | 暗之戰士再次到訪 | 86 | 69954 | 古・拉哈・提亞 -> 琳; 萊楠 / 指定地點(EObj) / 琳 | 813*,819*,963* | 1:talk 2:interact-eobj 255:talk | eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 64 | 69956 | 跟隨厄爾庇斯花的指引 | 86 | 69955 | 琳 -> 希斯拉德; 衛兵團的守衛 / 結實的大門(EObj) / 希斯拉德 | 819*,844*,961*,1031* | 1:talk 2:area 3:area 4:interact-eobj+standby 5:area 255:standby+talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 65 | 69957 | 捕獲彩蝶 | 86 | 69956 | 希斯拉德 -> 希斯拉德; 希斯拉德 / (BNpcBase) / (BNpcBase) / (BNpcBase) / 希斯拉德 | 961* | 1:talk 2:area 255:talk | eobj-interact,hand-over (eobj-interact) | - | complete/speaker-join | territory-not-served,unserved-capability |
| 66 | 69958 | 醒悟天測園 | 86 | 69957 | 希斯拉德 -> 有活力的鈍口螈; 天測園的觀察者 | 961* | 1:talk 2:area 255:area | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 67 | 69959 | 沉思，保證，珍惜，歡迎 | 86 | 69958 | 赫密士 -> 赫密士; 赫密士 / 愛梅特賽爾克 / 梅蒂恩 / 梅蒂恩 / 門農 / 梅蒂恩 / 梅蒂恩 / 歐安忒 / 梅蒂恩 / 赫密士 / 梅蒂恩 | 961* | 1:talk 2:talk 3:talk 4:talk 5:talk 6:area+standby+talk 7:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 68 | 69960 | 被定義的生命 | 86 | 69959 | 赫密士 -> 赫密士; 赫密士 / 赫密士 / 指定地點(EObj) / 指定地點(EObj) / 赫密士 / 赫密士 | 961* | 1:talk 2:talk 3:interact-eobj 4:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 69 | 69961 | 最大的貢獻 | 86 | 69960 | 愛梅特賽爾克 -> 愛梅特賽爾克; 赫密士 / 赫密士 / 希斯拉德 / 愛梅特賽爾克 / 愛梅特賽爾克 / 愛梅特賽爾克 | 961* | 1:talk 2:talk 3:talk 4:talk 5:talk 6:area 255:talk | cutscene,emote,eobj-interact (emote,eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 70 | 69962 | 炎狼呂卡翁 | 86 | 69961 | 赫密士 -> 梅蒂恩; 梅蒂恩 / 梅蒂恩 / 梅蒂恩 | 961* | 1:area 2:talk 3:area+standby+talk 255:talk | eobj-interact (eobj-interact) | - | complete/speaker-join | territory-not-served,unserved-capability |
| 71 | 69963 | 想要傳達的感情 | 86 | 69962 | 赫密士 -> 梅蒂恩; 梅蒂恩 / 盛開著鮮艷醒目花卉的樹(EObj) / 高聳的白色樹皮大樹(EObj) / 梅蒂恩 / 傲然綻放的美麗花叢(EObj) / 梅蒂恩 / 似曾相識的植物(EObj) / 梅蒂恩 / 小道的岔路口(EObj) / 梅蒂恩 / 散發著惡臭的草叢(EObj) / 梅蒂恩 / 景色優美的草地(EObj) / 梅蒂恩 / 發光的物體(EObj) / 梅蒂恩 / 梅蒂恩 | 961* | 1:talk 2:interact-eobj+talk 3:interact-eobj+talk 4:interact-eobj+talk 5:interact-eobj+talk 6:interact-eobj+talk 7:interact-eobj+talk 8:interact-eobj+talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 72 | 69964 | 結論和責任 | 86 | 69963 | 赫密士 -> 愛梅特賽爾克; 多羅斯 / 赫密士 / (BNpcBase) / (BNpcBase) / (BNpcBase) / 指定地點(EObj) / 愛梅特賽爾克 | 961* | 1:talk 2:talk 3:area+kill 4:interact-eobj 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 73 | 69965 | 旅行者的相遇 | 87 | 69964 | 希斯拉德 -> 維涅斯; 希斯拉德 / 希斯拉德 / 維涅斯 / 移動到偏南西風航(EObj) / 移動到偏南西風航(EObj) / 維涅斯 / 移動到偏南西風航(EObj) | 961* | 1:talk 2:talk 3:interact-eobj+talk 4:area+interact-eobj+standby 255:interact-eobj+talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 74 | 69966 | 尚未到來的過去 | 87 | 69965 | 維涅斯 -> 維涅斯; 維涅斯 / 維涅斯 / 維涅斯 / 伊斯墨涅 / 維涅斯 / 維涅斯 | 961* | 1:talk 2:talk 3:talk 4:talk 5:talk 6:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 75 | 69967 | 見證奇觀之人 | 87 | 69966 | 維涅斯 -> 維涅斯; 維涅斯 / 藏晶院的職員 / 藏晶院的職員 / 平易近人的職員 / 藏晶院的職員 / 休息中的觀察者 / 藏晶院的職員 / 平易近人的職員 / 維涅斯 | 961* | 1:talk 2:talk 3:talk 4:talk 5:talk 255:talk | cutscene (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 76 | 69968 | 上一任阿謝姆的教導 | 87 | 69967 | 維涅斯 -> 維涅斯; 維涅斯 / 維涅斯 | 961*,1014* | 1:area 2:talk 3:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5046 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 77 | 69969 | 我會送花給你 | 87 | 69968 | 維涅斯 -> 維涅斯; 阿爾戈斯 / 維涅斯 / 移動到偏南北風航(EObj) / 維涅斯 / 移動到偏南北風航(EObj) / 維涅斯 / 移動到偏南北風航(EObj) | 961* | 1:talk 2:talk 3:interact-eobj 4:interact-eobj+talk 255:interact-eobj+talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 78 | 69970 | 東風歐洛斯的冷笑 | 87 | 69969 | 希斯拉德 -> 希斯拉德; 移動到東風航(EObj) / 希斯拉德 / 移動到東風航(EObj) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 移動到東風航(EObj) / 希斯拉德 / 移動到東風航(EObj) | 961* | 1:interact-eobj 2:interact-eobj+talk 3:area+interact-eobj+kill+standby 255:interact-eobj+talk | eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
