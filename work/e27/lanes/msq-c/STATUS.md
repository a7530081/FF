# E27 lane msq-c: main-story definitions for the served capabilities (stations 77-221 of work/e26/plan/msq-c.md)

ENGINEERING DATA AND CHECKS ONLY. Nothing here was played in the original client, and no row is a client result.

## 1. What the patch does

`msq-c-e27c-definitions.patch` (one patch, new files only; `git apply --check` from the repo root passes against HEAD 5e996d4, re-checked at handback) adds the following.

- `data/original-client/quests/e27-c/66426.json`, `66058.json`, `65614.json` hold the quest objects in the playable.json / definitions-e25d schema. They have one extra key, `e27c`, which carries the changes, evidence and live questions.
- `data/original-client/quests/e27-c/scenes/<id>.json` holds the scene maps (schema original-client-quest-scenes/1), with an `e27c.changes` record.
- `data/original-client/quests/e27-c/register.json` is the registration list. It is `enabled:false`, `registered:false` and `live:false`.
- `tools/quest-e27c/build_e27c.py` is the generator. It reads definitions-e25d.json, scenes/<id>.json and data/story/scenes/<id>.json, and writes only its output dir.
- `tools/quest-e27c/check_e27c.py` is the checker. It validates against the TC sheets and the decoded scripts.
- `tools/quest-e27c/test_e27c.py` holds the tests.

**Switches.** There is none, and the files are inert until registered. Nothing in the front or host reads `e27-c/`: playable.json, the shared definitions and the scene maps are unchanged. To merge, the integrator appends the 3 quest objects to playable.json, copies `e27-c/scenes/<id>.json` over `quests/scenes/<id>.json`, and sets `sceneMapFile` back to `scenes/<id>.json`. After that the quests follow the existing gates: OF_SCENES_NEW=1, plus `cutscene` (which needs the SceneRun path) for 66058 and 65614. No hand-over is involved.

**Integrator notes** (also in `register.json` `merge`):
- **Scene-map regeneration.** `work/lane-scenes/build_scenes.py` regenerates `quests/scenes/<id>.json`. Carry `e27c.changes` into its OVERRIDES, or the next run restores the order-dp heads.
- **Scene-flag table.** `scene-flags.json` has no rows for these quests. `test_scene_flag_table.py` needs a row for every cutscene scene of a playable quest (66058 scenes 4 and 5, 65614 scene 7), so rebuild the table with its builder after merging.
- **Quest EXP.** `quest-exp.json` is per level, so nothing needs adding.

**What differs from definitions-e25d.** Only the (sequence, actor) -> scene bindings listed below. They replace order-only (order-dp) bindings, so these quests have no remaining gate.

| st | id | TC name | Lv | step | before (definitions-e25d) | after | evidence |
|---|---|---|---|---|---|---|---|
| 96 | 66426 | 艾因哈特家遇難 | 36 | seq 1 弗朗塞爾 | scene 3, order-dp | 2 -> 3 (`any`) | MEASURED: data/story/scenes/66426.json scenes 2 and 3 have speaker key FRANCEL; INFERRED: the key joins to 弗朗塞爾 (16 decoded quests name it (9 by their QuestReward scene). Scene 2 is the password Menu loop (answer 3 exits to return; other answers reply and then CancelEventScene); scene 3 is the right-password reply. REFERENCE: Sapphire 3.3 onTalk Actor1 Seq1 -> Scene00002, Scene00002Return -> Scene00003. INFERRED: chain op any |
| 96 | 66426 | | | seq 255 奧爾什方 | scene 6 only | 5 -> 6 | MEASURED: QuestReward is in 6; HAURCHEFANT speaks 5 and 6. REFERENCE: onTalk Actor2 SeqFinish -> Scene00005, chain 5 -> 6 |
| 136 | 66058 | 王狼的最後通牒 | 46 | seq 1 巴薩羅繆 | scene 5 (a cutscene), order-dp | 3 -> 4 | MEASURED: data/story/scenes/66058.json scene 3 has speaker key BARTHOLOMEW; INFERRED: the key joins to 巴薩羅繆 (the QuestReward join of another decoded quest). REFERENCE: onTalk Actor2 Seq1 -> Scene00003, chain 3 -> 4 (cutscene 115 manfst40810) |
| 136 | 66058 | | | seq 255 敏菲利亞 | scene 6 only | 5 -> 6, label `reference` | REFERENCE (the only evidence for head 5, a cutscene without speaker): onTalk Actor3 SeqFinish -> Scene00005 (cutscene 116 manfst40820), chain 5 -> 6. MEASURED: QuestReward is in 6 |
| 136 | 66058 | | | seq 0 艾麗艾諾拉 | idle, scene 4 (which is actually the seq 1 cutscene), order-dp | dropped | MEASURED (data/story/scenes/66058.json scene 2; Level row 4077455, territory 130): her own scene is 2 (REFERENCE onTalk Actor1 Seq0 -> 2). It is a YesNo 「您要進入烏爾達哈飛艇坪的登艇大廳嗎？」 that returns its result for a lobby move whose target is not in the scene data. She is idle (completesStep false); OPEN |
| 189 | 65614 | 交織的陰謀 | 50 | seq 3 寂靜的魔道士 | scene 7 (a cutscene), order-dp | 6 -> 7 | MEASURED: data/story/scenes/65614.json scene 6 has speaker key DOORMANLOTUS; INFERRED: 寂靜的魔道士 is the only actor name common to the candidate lists of the 9 decoded quests that use the key. Scene 6 is a YesNo that cancels the event on No; scene 7 is the quest's only cutscene scene (615, 616, 617). INFERRED: chain. There is no Sapphire script |

**Label convention.** The speaker key in a scene (data/story/scenes/<id>.json, scene N, Talk speakerKey) is MEASURED. Joining that key to an ENpc name across the decoded quests is INFERRED: the rule is one name across all quests that name the key, or one common candidate. SapphireServer 3.3 is REFERENCE tier, not TC 7.3.

**Cancel path.** The plans play the chained scene after any status-0 return. A return with a non-zero status (cancelled or aborted) is finished without a rules op and without a next scene (event_flow.py:849-856, read at HEAD), so a cancelled YesNo or Menu advances nothing only if the client really sends a non-zero status. That is live question 1.

**Host loader.** check_e27c checks the keys that `ClientQuests.cs LoadCore` (lines 171-247) reads without a default. They are all present, and these objects are definitions-e25d objects plus one unread key, `e27c`. The host was not built or run.

Scene descriptors are rebuilt from the decoded Lua with a port of work/lane-scenes build_scenes.scene_doc. The builder asserts that the port reproduces the shared map's descriptor for every scene that map already describes, and it passed for all 3 quests.

**Chain (MEASURED, Quest sheet PreviousQuest and msq-arr routes).** All three predecessors are outside playable.json, so in normal play none of the three can be reached yet. 66426 needs 66425, which needs event-enemies. 66058 needs 66057, which needs a quest battle. 65614 needs 65613, which needs eobj and event-enemies. Trying them needs a test grant of the predecessor.

## 2. Exactly what was run

- **Python.** Run with `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`, in a private scratch copy, with E27C_ROOT pointing at the repo for read-only inputs.
- **Builder.** `build_e27c.py` built 3 quests (7 data files) in scratch.
- **Checker.** `check_e27c.py` reported 0 failures for 3 quests. It read the Quest, ENpcResident and Level sheets through work/quest-data/common.py and all of data/story/scenes for the speaker joins.
- **Tests.** `test_e27c.py` gave 38 passed, 0 failed. It ran on the patch applied with `git apply` into an empty scratch dir; that copy has CRLF line ends because of core.autocrlf, and the comparison normalises them. The tests cover:
  - the builder reproduces the files;
  - the checker passes, and it rejects 10 planted mistakes, each matched to its own message: quest name, NPC name, placement off its Level row, play scene id, step scenes[] id, wrong-speaker head, head differing from the Sapphire trigger, idle actor without a Level row, closed capability `emote`, and wrong previous;
  - the quests are inert, because they are not in playable.json;
  - on a merged temp copy, the front's `QuestPlans(scenes_new=True)` with `SceneDocs` and `_available` refuses each quest before its predecessor and below its level, and offers it after;
  - `scene_interaction` picks each rebound interaction;
  - `SceneRun` plays the planned scenes in order, and the report emits `complete` on return [1].
- **Patch check.** `git apply --check work/e27/lanes/msq-c/msq-c-e27c-definitions.patch` from the repo root passed. The same patch applied into an empty dir is identical to the scratch tree, apart from line ends.
- **Not run.** The .NET host was not built or loaded. `QuestCatalog.Load` on a merged playable was not exercised, so it is INFERRED that the host accepts the objects: they are the definitions-e25d objects plus an extra `e27c` key. No game, server or listener was started, and no suite runner was used.

## 3. Quests needing only served capabilities that stay OPEN (exact blocker)

| st | id | TC name | blocker |
|---|---|---|---|
| 88 | 66412 | 寂靜的葬送 | **Scene mapping is unknown.** No scene mapping for steps 2 and 4 (拂曉血盟成員的遺體 +4), and step 1 is mapped by order alone; 8 script scenes are unassigned. REFERENCE leads are left for a later lane (Sapphire onTalk): Actor1 seq1 -> 2; Actor10..13 seq2 -> 4/6/8/10; Actor17 seq2 -> 26, seq3 -> 27 (chain 27 -> 28), seq4 -> 47, seq5 -> 52 (chain 52 -> 53), seq255 -> 73; Actor0 seq255 -> 61. **Hand-over** needs OF_QUEST_ALLOW_HANDOVER=1 (M2) |
| 86 | 66053 | 陰雲籠罩 | **No definition.** The steps are untyped (`unknown` / `investigate`). REFERENCE leads: Sapphire has onEnterTerritory -> Scene00003, which would be an area or zone-entry trigger outside the served set until typed |
| 167 | 66979 | 追查難民暴動的原因 | **Report needs an emote.** The report todo (client-sheet) is 「對顫抖的男人做「安撫」的情感動作」, an emote that definitions-e25d types as a talk. Capability `emote` is closed. The script also contradicts the order-dp heads: seq 1 勞班 is scene 2 (RAUBAHN, by majority across decoded quests and local elimination), not 3; seq 2 斯威夫特 is 3, not 4 |
| 176 | 66993 | 先鋒組織 | **Cutscene unbound.** Cutscene scene 36 (Cutscene 538) has no binding evidence: no speaker, no Sapphire script, and the fades are balanced. The other order-dp heads are wrong by the script: each recruit has a full scene and a repeat scene. The full scenes are seq 2 = 3 / 4 / 6 / 8 / 10 (definitions: 3 / 7 / 8 / 9 / 11), seq 5 = 14 / 15 / 17 / 19 (17 / 18 / 19 / 20), seq 8 = 26 / 27 / 29 / 31 / 33 (30-34). The repeat scenes, unused, are 5, 7, 9, 11, 16, 18, 20, 28, 30, 32, 34. RHOSWEN and ISILDAURE resolve to 羅絲溫 and 伊西多爾 only by elimination |
| 179 | 66996 | 艾奧傑亞的守護者 | **Cutscenes unbound.** Cutscene scenes 30 (539), 39 (540) and 41 (543, 544) have no binding evidence, and there is no Sapphire script. The 8 hand-over heads (4/7/10/13/16/19/22/25 -> +1) agree with the speaker keys; AERGMHUS resolves to 艾爾格姆斯 by elimination. **Hand-over** needs OF_QUEST_ALLOW_HANDOVER=1 (M2) |
| 152 | 69415 | 拂曉的使命 | **Report chain unknown.** The report chain to 桑克瑞德 cannot be fixed from the script: is it Thancred talk 5 -> cutscene 6 (460) -> reward 7, or is 5/6 part of seq 2? There is no Sapphire script. Seq 2 弗弗魯帕 head 4 is confirmed by the speaker key |
| 180 | 65588 | 抄寫師的陰影 | **No scene mapping.** Step 2 has no scene mapping (definitions-e25d gate) |
| 220 | 65963 | 漫長的慶功會 | **Cutscene unbound.** Cutscene scene 2 (713, 714) has no binding evidence. The script contradicts the existing heads: seq 1 娜娜莫的侍女 is 3 (YesNo) -> 4 (definitions: 4); seq 1 idle 巴薩羅繆 is 6 (definitions: 7, which is PIPPIN's); seq 2 皮平 is 7 -> 8 (definitions: 8). LADYINWAITING resolves only by elimination |

## 4. All other not-installed quests of stations 77-221 (OPEN: closed capability or data gate; from definitions-e25d.json, MEASURED-static)

| st | id | TC name | closed capabilities | other blockers (definitions-e25d gates) |
|---|---|---|---|---|
| 81 | 66384 | 友情之果 | eobj-interact | steps [1] are mapped by order alone (order-dp): measure in the client first |
| 82 | 66386 | 人的命運，酒的命運 | event-enemies | - |
| 83 | 66391 | 永遠的海雄旅團 | eobj-interact, event-npc | steps [3] have no scene mapping; steps [2] are mapped by order alone (order-dp): measure in the client first |
| 84 | 66392 | 口哨隨風 | eobj-interact | steps [1] are mapped by order alone (order-dp): measure in the client first |
| 85 | 66393 | 憤怒土神泰坦 | eobj-interact, instance-duty | steps [1] are mapped by order alone (order-dp): measure in the client first |
| 86 | 66053 | 陰雲籠罩 | - | no definition (steps not typed); see section 3 |
| 88 | 66412 | 寂靜的葬送 | - | steps [2, 4] have no scene mapping; steps [1] are mapped by order alone (order-dp): measure in the client first (see section 3) |
| 90 | 66054 | 遠方來客 | event-enemies | - |
| 93 | 66422 | 冰雪大地 | event-enemies | steps [2, 3] are mapped by order alone (order-dp): measure in the client first; kill: event enemies + talk target (K2): kill requirement OPEN |
| 95 | 66425 | 回收遺失的貨物 | event-enemies | - |
| 98 | 66446 | 洗清嫌疑 | event-enemies | steps [2, 3] are mapped by order alone (order-dp): measure in the client first; kill: event enemies + talk target (K2): kill requirement OPEN |
| 99 | 66447 | 線索 | eobj-interact | steps [1, 2, 3, 4] are mapped by order alone (order-dp): measure in the client first |
| 100 | 66448 | 異端審問 | quest-battle | steps [3] have no scene mapping |
| 103 | 66463 | 炊事前線 | event-enemies | - |
| 106 | 66475 | 埋藏在雪中的真相 | eobj-interact, event-enemies | steps [2] are mapped by order alone (order-dp): measure in the client first |
| 107 | 66476 | 雪夜的回憶 | emote, eobj-interact | steps [1, 2, 4, 5] are mapped by order alone (order-dp): measure in the client first |
| 108 | 66477 | 對抗巨龍的歷史 | quest-battle | quest battle 61: entry only at order-dp (owner check); steps [1] are mapped by order alone (order-dp): measure in the client first |
| 109 | 66488 | 石衛塔霸主 | instance-duty | steps [1, 2] are mapped by order alone (order-dp): measure in the client first |
| 112 | 66492 | 翻越火牆 | eobj-interact | steps [1, 2, 3] are mapped by order alone (order-dp): measure in the client first |
| 118 | 66503 | 瘋狂的歌聲 | eobj-interact, quest-battle | quest battle 86: entry only at order-dp (owner check); steps [1, 2, 4] are mapped by order alone (order-dp): measure in the client first |
| 119 | 69406 | 最後的偏屬性水晶 | event-enemies | - |
| 121 | 66055 | 暴虐風神迦樓羅 | instance-duty | - |
| 125 | 66517 | 雪中的腳印 | eobj-interact | steps [1, 2, 3, 4, 5, 6] are mapped by order alone (order-dp): measure in the client first |
| 126 | 66518 | 尋找畢格斯 | event-enemies | steps [1] are mapped by order alone (order-dp): measure in the client first |
| 127 | 66519 | 重振旗鼓 | quest-battle | steps [1] have no scene mapping; steps [2] are mapped by order alone (order-dp): measure in the client first |
| 129 | 66522 | 變裝潛入作戰 | eobj-interact, event-enemies | steps [2] are mapped by order alone (order-dp): measure in the client first |
| 130 | 66537 | 帝國頻道阻塞干擾 | event-enemies | - |
| 131 | 66538 | 另一類軍禮 | event-enemies | - |
| 132 | 69407 | 另一類軍裝 | eobj-interact | kill target BNpcBase 55 has no BNpcName |
| 133 | 66540 | 奪取魔導裝甲 | emote, eobj-interact, quest-battle | quest battle 63: entry only at order-dp (owner check); steps [2] are mapped by order alone (order-dp): measure in the client first |
| 134 | 66541 | 魔導兵器所見之夢 | emote, quest-battle | quest battle 64: entry only at order-dp (owner check); steps [10] are mapped by order alone (order-dp): measure in the client first |
| 135 | 66057 | 逃離中央堡 | emote, eobj-interact, quest-battle | steps [4] have no scene mapping; steps [5] are mapped by order alone (order-dp): measure in the client first |
| 137 | 70057 | 賢者行軍行動 | eobj-interact, quest-battle | quest battle 5060: entry only at order-dp (owner check); steps [2, 3, 4] are mapped by order alone (order-dp): measure in the client first |
| 139 | 69408 | 士氣如火 | emote | steps [1] are mapped by order alone (order-dp): measure in the client first |
| 140 | 69409 | 南方堡死戰 | instance-duty | - |
| 141 | 70058 | 超越幻想，究極武器 | instance-duty, quest-battle | quest battle 5061: entry only at order-dp (owner check); steps [6] have no scene mapping; steps [2, 3, 4, 5, 7] are mapped by order alone (order-dp): measure in the client first |
| 143 | 69410 | 追星 | event-enemies | - |
| 148 | 66726 | 大逆不道 | eobj-interact, event-enemies, instance-duty | steps [5] have no scene mapping; steps [1, 6] are mapped by order alone (order-dp): measure in the client first; kill: event enemies + talk target (K2): kill requirement OPEN; kill: event enemies + talk target (K2): kill requirement OPEN |
| 150 | 66728 | 白與黑 | eobj-interact, event-enemies | - |
| 152 | 69415 | 拂曉的使命 | - | steps [2] are mapped by order alone (order-dp): measure in the client first (see section 3) |
| 153 | 66882 | 水晶失竊事件 | event-enemies | event enemy BNpcBase 2853: name inferred, spawn membership and trigger unverified; event enemy BNpcBase 2853: name inferred, spawn membership and trigger unverified |
| 154 | 66883 | 異邦的來訪者 | eobj-interact | steps [3] are mapped by order alone (order-dp): measure in the client first |
| 157 | 66888 | 前往烏爾達哈 | event-enemies | steps [3] are mapped by order alone (order-dp): measure in the client first |
| 160 | 66894 | 逝於海中的生命 | event-enemies | steps [3] have no scene mapping; steps [1] are mapped by order alone (order-dp): measure in the client first |
| 161 | 66895 | 超越之力與不滅之人 | event-enemies | - |
| 163 | 66897 | 決戰利姆薩・羅敏薩 | instance-duty | - |
| 167 | 66979 | 追查難民暴動的原因 | - | steps [1, 2, 3] are mapped by order alone (order-dp): measure in the client first (see section 3) |
| 168 | 69419 | 手握武器的人們 | event-enemies | steps [2] are mapped by order alone (order-dp): measure in the client first; kill: event enemies + talk target (K2): kill requirement OPEN |
| 173 | 69421 | 制裁之雷 | eobj-interact, instance-duty | - |
| 175 | 66992 | 絕不倒下 | quest-battle | steps [2] have no scene mapping; steps [1] are mapped by order alone (order-dp): measure in the client first |
| 176 | 66993 | 先鋒組織 | - | steps [2, 5, 8] are mapped by order alone (order-dp): measure in the client first (see section 3) |
| 178 | 66995 | 風霜驟臨 | event-enemies | steps [5] have no scene mapping; steps [4] are mapped by order alone (order-dp): measure in the client first |
| 179 | 66996 | 艾奧傑亞的守護者 | - | steps [2] are mapped by order alone (order-dp): measure in the client first (see section 3) |
| 180 | 65588 | 抄寫師的陰影 | - | steps [2] have no scene mapping (see section 3) |
| 181 | 65589 | 第四分隊的危機 | event-enemies | steps [2] have no scene mapping; steps [5] are mapped by order alone (order-dp): measure in the client first; kill: event enemies + talk target (K2): kill requirement OPEN; kill target BNpcBase 3566 has no BNpcName; kill target BNpcBase 3566 has no BNpcName; kill target BNpcBase 3566 has no BNpcName |
| 185 | 65605 | 追蹤內鬼 | eobj-interact | steps [4] are mapped by order alone (order-dp): measure in the client first |
| 186 | 65610 | 剿滅特別行動隊 | eobj-interact, event-enemies | steps [2] are mapped by order alone (order-dp): measure in the client first; kill target BNpcBase 724 has no BNpcName; kill target BNpcBase 726 has no BNpcName; kill target BNpcBase 725 has no BNpcName; kill target BNpcBase 724 has no BNpcName; kill target BNpcBase 725 has no BNpcName |
| 187 | 65611 | 別有洞天 | instance-duty | - |
| 188 | 65613 | 雪原追擊 | eobj-interact, event-enemies | steps [3] are mapped by order alone (order-dp): measure in the client first; kill target BNpcBase 726 has no BNpcName |
| 192 | 65618 | 賢人穆恩布瑞達 | eobj-interact | - |
| 193 | 65620 | 冷若霜雪的冰神濕婆 | instance-duty | - |
| 196 | 65624 | 大鬥將的末路 | quest-battle | steps [2] have no scene mapping |
| 198 | 65899 | 艾奧傑亞的支柱 | instance-duty | - |
| 199 | 65900 | 黑市交易 | eobj-interact, event-enemies | receiver has no placement; kill target BNpcBase 363 has no BNpcName; kill target BNpcBase 2844 has no BNpcName; kill: event enemies + talk target (K2): kill requirement OPEN |
| 200 | 65901 | 收繳來的武器 | eobj-interact | steps [1] are mapped by order alone (order-dp): measure in the client first |
| 201 | 65902 | 前往密約之塔 | instance-duty | steps [5] are mapped by order alone (order-dp): measure in the client first |
| 203 | 65904 | 帝國軍迎擊作戰 | event-enemies | steps [2] have no scene mapping; kill target BNpcBase 3566 has no BNpcName; kill target BNpcBase 3566 has no BNpcName |
| 204 | 65905 | 迎戰尊嚴王 | instance-duty | - |
| 205 | 65965 | 犧牲與誓言 | eobj-interact | steps [1] are mapped by order alone (order-dp): measure in the client first |
| 211 | 65954 | 交錯的思緒 | event-enemies | - |
| 212 | 70127 | 皇都伊修加爾德保衛戰 | quest-battle | quest battle 5063: no entry interaction aligned; steps [2] have no scene mapping; steps [1, 3] are mapped by order alone (order-dp): measure in the client first |
| 213 | 65956 | 塔塔露的憂鬱 | eobj-interact | - |
| 214 | 65957 | 進擊的塔塔露 | eobj-interact | steps [3] are mapped by order alone (order-dp): measure in the client first |
| 215 | 65958 | 大家都愛塔塔露 | event-enemies | - |
| 216 | 65959 | 臨時護衛 | event-enemies | kill target BNpcBase 130 has no BNpcName; kill target BNpcBase 130 has no BNpcName |
| 217 | 65960 | 乙太學者的再次調查 | eobj-interact | steps [1, 2] are mapped by order alone (order-dp): measure in the client first |
| 219 | 65962 | 廢棄月臺的偶遇 | eobj-interact | steps [4] are mapped by order alone (order-dp): measure in the client first |
| 220 | 65963 | 漫長的慶功會 | - | steps [1, 2] are mapped by order alone (order-dp): measure in the client first (see section 3) |

## 5. Questions only a live session can answer

1. **Cancelled scene.** 66426 scene 2 (wrong password) and 65614 scene 6 (answer No) both end in CancelEventScene. What does the client send back after that? The plans play the next scene after any return, so a wrong answer could still advance the step.
2. **Cutscene flags (M1).** The flags for the cutscene scenes 66058 scenes 4 and 5 and 65614 scene 7 (REFERENCE value 0xC01) are unconfirmed.
3. **Event item 2000697.** In 66426 this item is shown at SEQ_1 and SEQ_FINISH (UI8BH). What grants it (sets UI8BH) when seq 1 completes? The report scene 6 has no NpcTrade, so is the item removed by the reward?
4. **Rebound scenes in the client.** Does the client play the rebound heads as listed (66426: 2 then 3, 5 then 6; 66058: 3 then 4, 5 then 6; 65614: 6 then 7)? Does the quest advance on each?
5. **66058 艾麗艾諾拉.** Her Level row 4077455 exists, so what does her scene-2 YesNo result do (the lobby move)? Her binding was dropped.
6. **Repeat scenes.** For the OPEN multi-target quests (66993, 66996), what does the client or rules host do when an already-counted NPC is talked to again (the repeat scenes)?

## Addendum 2026-12-12 (integration-readiness pass; see FINAL/READY.md)

- HEAD: `git apply --check` of FINAL/msq-c-e27c-definitions.patch passes at HEAD 26eea7f6 (supersedes the 5e996d4 line above). Content unchanged; only git `index` header lines differ.
- Outside the repo the tools need `E27C_ROOT=<repo>` and `E27C_DIR=<applied e27-c folder>`.
- The .NET host load has now been run (FINAL/probe-dotnet, engineering only): `QuestCatalog.Load` on HEAD playable.json + the 3 objects loads all 3; prerequisite/level gates, the talk walk to seq 255 and completion at the receiver behave as designed; Reachable False. The "Not run. The .NET host was not built or loaded" line in section 2 is superseded.
- 65614 is held at integration (conflict with msq2x-24-25 open[] / c5-arr-post); 66426 and 66058 are the two to register. See FINAL/HOOKS.md.
