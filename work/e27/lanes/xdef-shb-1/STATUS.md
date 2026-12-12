# xdef-shb-1 STATUS (2026-12-13)

Lane: full definitions for 漆黑 main story slice 1 of 4 (chain positions 1-40, 68815 預感 .. 68854 咆哮響徹天際). Engineering data only; nothing played, no game/server/listener started, no git write, main tree untouched outside this folder. Labels: MEASURED (file/sheet/command output), INFERRED (rule), OPEN (exact missing datum).

## Result (MEASURED, check.py/test_check.py on the patch applied in a scratch repo with the blk-npcs-shb overlay)
- 40 of 40 quests defined (`<id>.json` + `scenes/<id>.json`); check.py 0 problems; test_check.py 40 cases (real data + 39 mutations), 0 failures; without the NPC overlay check.py reports 635 problems (expected: npcTable claims need the blk-npcs-shb tables).
- definition.open == []: 68818 68824 68835 68847. Open items 144 = scene-pin-open 101, eobj-not-placed 30, kill-name-open 12, attune-target-open 1 (68816).
- Interaction confidence (728): join 228, structure 80, order-exact 54, order-dp 366 of which 8 pinned by the IsAcceptEvent count pairing; the other 358 order-dp are candidates only (never counted as pins). order-dp is the largest class: pins for these quests mostly rest on the monotone alignment, not on structure.
- Kill targets: 14 BNpcBase groups. 2 bound by the quest TODO text macro (68820 BNpcBase 10859 得到寬恕的懦弱 [BNpcName 8427]; 68847 BNpcBase 10258 鷹蜓 [8581]); 2 candidate-unique-text-name (68830 BNpcBase 10874 and 10875 -> 郊狼 [8566], plain todo text equals exactly one BNpcName text; not a binding); 10 unresolved. Reference-only candidates from the world-evidence pack are stored in `referenceCandidates`: 10255 (68850) -> 毒苔菇 (BNpcName 8578, mappy/HP observations, territory 816; the ToDo says 苔菇), 10258 -> 鷹蜓 (agrees with the text macro). Never a binding.
- Slice facts: sizes 40/39/39/39 (divmod of 157, remainder to the first slice, same rule as x-shb-1); entry 68721; next 68855; joins 68836 <- 68826+68835, 68846 <- 68843+68844+68845. 67150/67181/68498 are other expansions (checker-asserted).
- Duties / battles by id: 68836 InstanceContent 72, 68848 InstanceContent 65, 68841 QuestBattle 185 (no data/original-client/quest-battles/185.json: OPEN gate quest-battle-data).

## Method
1. Template: the xdef-hw-1 builder/checker/tests (vendored side-north pipeline: build_quest_steps + scene_mapper alignment; IsAcceptEvent pairing; Quest TODO text macros for BNpcName; Emote sheet binding; EObj table presence) copied and substituted by `derive.py` (every substitution asserted).
2. NPC tables: blk-npcs-shb.patch applied in a scratch repo; tables there win over the repo's.
3. Lane additions over the template (INFERRED rules): (a) a ToDo with generic target 5000000 is a kill only when its text has a kill verb; otherwise kind `reach-target`. All six such ToDos (68815 前往水晶都, 68820 尋找發出尖叫聲的人, 68840 x2, 68849 x2) carry a type-51 area Level row, so the trigger is that area (`areaRows`) and the step gets `eobj-interact` (closed), the same rule x-shb-1 took from the 10 enter-area steps of definitions-e25d (MEASURED there); without an area row it would be an open `todo-trigger-open` item (none occur). (b) A BNpcBase-listener ToDo whose text says 共鳴 (68816 和水晶都的乙太之光共鳴) is kind/capability `attune`, not a kill; the step keeps the BNpcBase 133 listener rows and the area row in `attunes[]`, and open item `attune-target-open` records that the attuned aetheryte/EObj is not named in the Quest sheet (x-shb-1 doubted it as a kill target). (c) `referenceCandidates` per kill group from world_evidence.sqlite (read-only). (d) tw_client_placement_references / tw_enemy_models carry bnpc_name_id null for the open kill bases (checked 10841, record_json: name_binding_status separate_identity_evidence_required), so they give placement and model only; this is written into every kill-name-open datum. (e) The writer tree added the switch-gated capability `quest-var-sync` (OF_QUEST_VARS) to ClientQuests.cs/event_flow.py during this session; this lane excludes it from the served set (no step uses it).
4. Web: not used; every datum is local.

## Per-quest table (pos | id | name | Lv | capabilities | open items | play gates)
| # | id | name | Lv | capabilities | open | play gates |
|---|---|---|---|---|---|---|
| 1 | 68815 | 預感 | 70 | cutscene,eobj-interact,scene-zone-move | scene-pin-open 5 | closed:eobj-interact; terr:813,819,842,877 |
| 2 | 68816 | 第一世界的城市 | 70 | attune,hand-over | attune-target-open 1, scene-pin-open 4 | closed:attune; terr:813,819,842 |
| 3 | 68817 | 奔走在諾弗蘭特的人們 | 70 | cutscene | scene-pin-open 2 | terr:813,819,844 |
| 4 | 68818 | 尋找阿爾菲諾 | 70 | cutscene,hand-over,scene-zone-move | none | terr:814,819,844 |
| 5 | 68819 | 不動之潮 | 70 | cutscene,eobj-interact,event-enemies,hand-over | scene-pin-open 6, eobj-not-placed 2, kill-name-open 2 | closed:eobj-interact,event-enemies; terr:814 |
| 6 | 68820 | 歡迎之門 | 70 | cutscene,eobj-interact,event-enemies | scene-pin-open 4, eobj-not-placed 1 | closed:eobj-interact,event-enemies; terr:814 |
| 7 | 68821 | 動盪不安的生活 | 70 | cutscene,eobj-interact | eobj-not-placed 1 | closed:eobj-interact; terr:814 |
| 8 | 68822 | 最後的享樂城市 | 70 | cutscene,eobj-interact,hand-over,scene-zone-move | scene-pin-open 7, eobj-not-placed 4 | closed:eobj-interact; terr:814,820 |
| 9 | 68823 | 遊末邦見聞 | 70 | - | scene-pin-open 1 | terr:820 |
| 10 | 68824 | 迫近的誘惑 | 70 | emote | none | closed:emote; terr:820 |
| 11 | 68825 | 滿心歡喜的人們 | 70 | hand-over | scene-pin-open 3 | terr:820 |
| 12 | 68826 | 照耀樹葉之光 | 70 | cutscene | scene-pin-open 1 | terr:814,820,844 |
| 13 | 68827 | 尋找阿莉塞 | 70 | cutscene,eobj-interact,hand-over,scene-zone-move | scene-pin-open 2 | closed:eobj-interact; terr:815,819,844 |
| 14 | 68828 | 鼴靈族的市場 | 70 | cutscene | scene-pin-open 2 | terr:815 |
| 15 | 68829 | 大概可以吃 | 70 | eobj-interact,hand-over | eobj-not-placed 3, scene-pin-open 1 | closed:eobj-interact; terr:815 |
| 16 | 68830 | 前往琥珀般的沙漠 | 70 | eobj-interact,event-enemies | kill-name-open 2, scene-pin-open 2, eobj-not-placed 1 | closed:eobj-interact,event-enemies; terr:815 |
| 17 | 68831 | 那個女孩的足跡 | 70 | cutscene,eobj-interact | scene-pin-open 5, eobj-not-placed 3 | closed:eobj-interact; terr:815 |
| 18 | 68832 | 討伐食罪靈 | 70 | eobj-interact,event-enemies | eobj-not-placed 2, kill-name-open 1, scene-pin-open 1 | closed:eobj-interact,event-enemies; terr:815 |
| 19 | 68833 | 外出採買 | 70 | cutscene,hand-over | scene-pin-open 5 | terr:815 |
| 20 | 68834 | 無用之物 | 70 | cutscene,eobj-interact,event-enemies | scene-pin-open 6, kill-name-open 1 | closed:eobj-interact,event-enemies; terr:815 |
| 21 | 68835 | 下雨之時天空並不知曉 | 70 | - | none | terr:815,819,844 |
| 22 | 68836 | 靈光衛 | 71 | cutscene,instance-duty,scene-zone-move | scene-pin-open 1 | closed:instance-duty; terr:813,837,844 |
| 23 | 68837 | 暗之戰士 | 71 | cutscene | scene-pin-open 2 | terr:813,819 |
| 24 | 68838 | 不請自來的客人 | 72 | cutscene,eobj-interact,hand-over,scene-zone-move | eobj-not-placed 1 | closed:eobj-interact; terr:819,844 |
| 25 | 68839 | 水晶都的氣魄 | 72 | cutscene | scene-pin-open 1 | terr:819 |
| 26 | 68840 | 通過束帶路！ | 72 | eobj-interact | scene-pin-open 2 | closed:eobj-interact; terr:813,819 |
| 27 | 68841 | 敏菲利亞營救作戰 | 72 | cutscene,eobj-interact,hand-over,quest-battle,scene-zone-move | scene-pin-open 7 | closed:eobj-interact,quest-battle; terr:813,816,861 |
| 28 | 68842 | 妖精鄉伊爾美格 | 72 | cutscene,eobj-interact,hand-over | eobj-not-placed 1, scene-pin-open 1 | closed:eobj-interact; terr:816 |
| 29 | 68843 | 蘇兒・烏因的請求 | 72 | eobj-interact | eobj-not-placed 2, scene-pin-open 6 | closed:eobj-interact; terr:816 |
| 30 | 68844 | 伊思・雅拉的呻吟 | 72 | eobj-interact,event-enemies,hand-over | eobj-not-placed 1, kill-name-open 1 | closed:eobj-interact,event-enemies; terr:816 |
| 31 | 68845 | 歐兒・希坤的工作 | 72 | eobj-interact,event-enemies | kill-name-open 1, scene-pin-open 5, eobj-not-placed 1 | closed:eobj-interact,event-enemies; terr:816 |
| 32 | 68846 | 撥開迷霧 | 72 | cutscene,eobj-interact | scene-pin-open 6 | closed:eobj-interact; terr:816 |
| 33 | 68847 | 篤學者發問 | 72 | cutscene,event-enemies,hand-over | none | closed:event-enemies; terr:816 |
| 34 | 68848 | 封印之匙 | 73 | cutscene,eobj-interact,instance-duty,scene-zone-move | scene-pin-open 1 | closed:eobj-interact,instance-duty; terr:816,821 |
| 35 | 68849 | 為了得到第3樣寶物 | 73 | eobj-interact | scene-pin-open 1 | closed:eobj-interact; terr:816 |
| 36 | 68850 | 需要等價交換 | 73 | event-enemies | kill-name-open 1 | closed:event-enemies; terr:816 |
| 37 | 68851 | 畢竟這裡是茸洞 | 73 | eobj-interact | eobj-not-placed 4, scene-pin-open 3 | closed:eobj-interact; terr:816 |
| 38 | 68852 | 逆法派 | 73 | cutscene,eobj-interact,hand-over | scene-pin-open 3, eobj-not-placed 3 | closed:eobj-interact; terr:816 |
| 39 | 68853 | 長老所言 | 73 | emote | scene-pin-open 5 | closed:emote; terr:816 |
| 40 | 68854 | 咆哮響徹天際 | 73 | event-enemies | kill-name-open 3 | closed:event-enemies; terr:816 |

## OPEN (exact missing data)
- scene pins: per item the candidate scene run is in `definition.open[].candidateScenes`; needs a client-behaviour measurement or Sapphire-class script data (OPEN).
- eobj-not-placed (30): the ToDo names an EObj through a type-51 area Level row (Object 0, so no instance id) and the table holds the EObj base at one other instance (status base-present-other-instance, base rows in table 1); which instance the area belongs to is not derivable from the Quest sheet. Not claimed as layer gating.
- kill-name-open (12; = 10 unresolved + 2 unique-text candidates): no BNpcName macro in the ToDo text; BNpcName for these BNpcBase ids needs a spawn capture or Gamer Escape/Garland lookup (not done: no name evidence is local).
- QuestBattle 185 data file; instance-duty data for IC 72/65 is referenced by id only (c5-shb-duties owns it).
- 68816 BNpcBase 133 as aetheryte attunement is INFERRED from the ToDo text; which aetheryte: attune-target-open.
- 68835 counts as `definition.open == []` only through the IsAcceptEvent count pairing (order-dp interactions pinned by it); x-shb-1 recorded its scene dispatch as undetermined (5 candidate scenes for 阿莉塞). Treat it as INFERRED, not confirmed.
- Scratch: the first overlay/stage attempt used a scratch root that another lane had already populated (612/621 NPC files, stage dir); the final run used fresh directories (shb/ov, shb/stage, shb/apply3) and nothing outside scratch was touched.

## Template provenance
builder/checker/tests derived (`derive.py`, env XDEF_TEMPLATE) from a snapshot of the xdef-hw-1 lane taken during this session (that lane was still changing: 667, 684, 735 lines). sha256 of the snapshot:
```
073ddff75f6fc7d4e9a1f1cde4824dfe1aaf2ed1cfd971b85857815d529376ed build_xdef_hw_1.py
2d5445342b5f3079c44ee3894d3b3b4da278a6875d80f358761cdb796ede9fea make_patch.py
2ed6d8cf434a19107c56623bf3625e697fa8c89753be291a8e253b9284dc931e src/check.py
3652581e5c8ab926866eb2c8c70d6b76cc14563db550d1a41b4c913ba01acaa6 src/test_check.py
```
