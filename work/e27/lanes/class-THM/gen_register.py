import sys, json
sys.path.insert(0, sys.argv[1])
import check_class_thm as c
from pathlib import Path
root = Path('D:/Download/remake')
defs = {x['questId']: x for x in c.jload(root/c.QDIR/'definitions-e25d.json')['quests']}
spawns = c.load_spawns(root)
served = c.served_capabilities(root)
out = {"schema": "e27-class-THM-register/1",
 "lane": "class-THM",
 "status": "INERT: nothing here is read by the front or the rules host; no definition file is shipped because no quest qualifies (see servable)",
 "labels": "MEASURED = project data file / installed TC sheet row read by check_class_thm.py; INFERRED; OPEN",
 "servedCapabilities": sorted(served),
 "servedSource": "work/original-client-run/event_flow.py SUPPORTED_CAPABILITIES (= ClientQuests.cs FrontServedCapabilities); closed capability switches: data/original-client/quests/station-trial.json capabilitySwitch",
 "servable": [],
 "register": [],
 "quests": []}
for qid in (65883, 65884, 65885, 65886, 65887, 65888, 65889):
    d = defs[qid]
    b, f = c.derive(d, spawns, served)
    out['quests'].append({"questId": qid, "name": d['name'], "level": d['level'], "status": "blocked", "definitionFile": None,
      "previous": {"ids": d['requirements']['previous'], "join": d['requirements']['previousJoin']},
      "capabilitiesNeeded": d['capabilities'],
      "blockers": [{"kind": k, "details": v} for k, v in sorted(b.items())],
      "kills": f['kills']})

NOTES = {
65883: {
 "summary": "5 blockers: EObj click (2001468 / 2001469), event enemy 盤旋兀鷲, event-only NPC 法法弗諾, order-dp scenes. No served path.",
 "exact": [
  "eobj-interact: seq 2 EObj 2001468 指定地點 Level row 4002288 (territory 140, [-87.372, 50.63, 315.605], radius 1.336, Level Type 45); seq 3 wait EObj 2001469 指定地點 Level row 4002293 ([-74.943, 53.256, 336.807], radius 0.992). MEASURED (definitions-e25d.json, Level sheet rows).",
  "event-enemies: seq 3 BNpcBase 12 at Level row 4002289 (territory 140, [-87.372, 50.579, 315.605], radius 6, Type 9, EventId 0). BNpcName 1216 盤旋兀鷲 is from the quest text + Garland pairing (kill-bindings-e25d.json, INFERRED); spawns/140.json has it only as separate.legacyQuest QST_CLSTHM_050.1216.12 (Sapphire 3.3 layer, level 5, one point = this Level row), no ambient group. The BNpcName sheet row 1216 reads 盤旋兀鷲 (MEASURED).",
  "event-npc: seq 4 deliver-item target 法法弗諾 1002027 exists only as Level row 2826866 (territory 140, [-255.229, 33.234, 407.295], source level-row in npc-placements-e25d.json): the front does not load it. MEASURED.",
  "hand-over: item 2000415 兀鷲胸肉, scene 8 trade then scene 9 on ret==1 (needs OF_QUEST_ALLOW_HANDOVER=1).",
  "order-dp: seq 2 scene order is unmeasured (scenes 2 and 5 both bound to EObj 2001468; scenes 6, 7 non-completing)."]},
65884: {
 "summary": "Variant for a character that did 65881 + 65883. Seq 2 (kill 水蜥) is servable alone; seq 4 and 5 need EObj clicks and two event enemies whose BNpcName is only a legacy twin.",
 "exact": [
  "kill seq 2: 水蜥 BNpcName 289 (sheet row 289 = 水蜥, MEASURED), BNpcBase 160, ToDo qty 1 / counterMax 8, journal text says 8; spawns/141.json ambient group 141.ambient.289.160 (12 points, level 10 only) - a servable kill by itself.",
  "kill-no-bnpcname seq 4: BNpcBase 166 at Level row 4074126 and BNpcBase 1238 at Level row 4184413 (territory 145, [-354.357, -35.885, 289.591] / [-351.208, -35.731, 293.091], radius 6, Type 9). The Level rows carry no BNpcName (MEASURED). Candidate: spawns/145.json separate.legacyQuest groups QST_CLSTHM100_001.1177.166 and .1177.1238 (same instance ids, distance 0) give BNpcName 1177 蜥蜴人破壞者 (sheet row 1177 reads 蜥蜴人破壞者, MEASURED; the legacy layer is Sapphire 3.3 = INFERRED; R10 clue also says 1177, UNVERIFIED). BNpcName rows 1214, 1215, 1220 carry the same text. The quest text names 蜥蜴人 targets. Needs 5 kills of 2 placements: counter UI8AH qty 5 with two placements = the event-enemy respawn rule is OPEN (Codex advance also refuses it).",
  "eobj-interact: seq 4 EObj 2001511 裝甲運兵車 Level row 4074125 and seq 5 EObj 2001498 裝甲運兵車 Level row 4074124 (both [-366.277, -34.983, 293.58], r1.0, territory 145); EObj 2001759 has no name, no Level row (unknown, evidence unknown).",
  "hand-over: seq 6 deliver-item to 可可巴尼 1001710: 2000417 蜥蜴人的鮮血 + 2000416 乙太藥運輸箱, scene 11 trade, scene 12 on ret==1.",
  "order-dp: seq 1, 3, 5."]},
65885: {
 "summary": "Variant for a character that did 65882 + 65883. Same as 65884 with different Level rows / item ids; the hand-over is the seq 255 report scene.",
 "exact": [
  "kill seq 2: same as 65884 (水蜥 289, spawns/141.json).",
  "kill-no-bnpcname seq 4: BNpcBase 166 Level row 4074136 and 1238 Level row 4184412 (territory 145, same positions as 65884). Legacy twin groups QST_CLSTHM101_001.1177.166 / .1177.1238 -> BNpcName 1177 蜥蜴人破壞者 (INFERRED, see 65884).",
  "eobj-interact: seq 4 EObj 2001512 裝甲運兵車 (Level row 4074135), seq 5 EObj 2001499 裝甲運兵車 (Level row 4074134 [-366.277, -34.983, 293.58]); EObj 2001760 unnamed, no Level row.",
  "hand-over at the report (seq 255, scene 11 trade then 12): 2000418 乙太藥運輸箱 + 2000419 蜥蜴人的鮮血 (note: different ids from 65884's 2000416 / 2000417).",
  "order-dp: seq 5."]},
65886: {
 "summary": "Emote step (cry at 3 merchants), EObj wait step, quest battle 40. Gives 崩潰 (Action 156) on completion.",
 "exact": [
  "emote: seq 2 ToDo '對憤怒的商人們哭泣' qty 5 / counterMax 3 on counter UI8AL; three distinct NPCs in 130: 生氣的商人 1002300 (Level row 4008057 [-176.924, 17.99, 62.388]), 憤怒的商人 1002301 (Level row 4008059), 情緒激動的商人 1002302 (Level row 4008060, [-176.689, 17.99, 64.368]). Local Emote sheet row 10 = 哭泣 (MEASURED this session). Each merchant has two Quest listener rows (questUInt8A 1 and 2, listenerParamsRaw index 1..6); that the UInt8A 2 row is the emote trigger is INFERRED. The Talk scenes 3-8 in scenes/65886.json are order-dp. Whether the client sends emote id 10 to the server and with what target field is OPEN (tools/quest-trials/emote.py is Codex's clue; switch OF_QUEST_EMOTE closed).",
  "eobj-interact / wait-at-location: seq 4 EObj 2001470 指定地點 Level row 4009272 (territory 145, [-24.865, -25.333, 321.962], radius 1.0). Codex's 'Action 11' for this step has no local source I could find (OPEN).",
  "quest-battle: QuestBattle 40 (definitions: prompt scene 13 in unusedScenes, 'no entry interaction aligned'); switch OF_QUEST_BATTLE closed; work/e26/specs/wp-quest-battle.md covers QB 37/18/15/29 only, not 40-43.",
  "reward: 崩潰 Action 156 requires 65886 (data/jobs/blackmage-v31.json requiredQuestId 65886)."]},
65887: {
 "summary": "Two EObj steps, a 3-corpse investigate, wait-at-location, hand-over, quest battle 41; steps without scene maps.",
 "exact": [
  "investigate seq 3: three NPC-kind targets 咒術士的屍體 1002322 / 1002323 / 1002324 (Level rows 4014040 / 4014041 / 4014143, territory 140, Type 8) ToDo 3, no scene mapping for seq 3 (gate 'steps [3] have no scene mapping').",
  "wait-at-location seq 5: EObj 2001472 指定地點 Level row 4003482 (140, [150.725, 18.805, -5.749], r0.961) starts QB 41 (QUESTBATTLE0 define); seq 7 EObj 2001474 奇怪的石陰 Level row 4014193 ([96.247, 16.975, 188.861]).",
  "quest-battle 41: entry only at order-dp. hand-over seq 4 to 可可布希 1002305. Cross-territory (130 -> 140)."]},
65888: {
 "summary": "Collect 3 papers from 3 scholars (talk), two hand-overs, quest battle 42 and an unmapped step 5 (EObj 2001757 with no name or Level row).",
 "exact": [
  "talk seq 2 qty 3: 可疑的妖異學者 1002307, 神經質的妖異學者 1002308, 怪異的妖異學者 1002309: no placement row in the data (NPC territory/position None).",
  "deliver-item seq 3 (to 可可布奇) and seq 4 (to 可可比格, starts QB 42). seq 5 'no scene mapping': 可可布奇 1002310 at 145 Level row 4009278 [184.92, 3.181, -338.641] plus EObj 2001757 (unknown).",
  "quest-battle 42 (switch closed)."]},
65889: {
 "summary": "Three-NPC hand-over of an info book, find the wounded adventurer, event enemy 茉門的傳教魔, quest battle 43; unmapped step 4.",
 "exact": [
  "deliver-item seq 1 qty 3: 蓋布哈德 1004070, 福爾克琳德 1004096, 巴斯伏・蓋瑟 1004094 (no placement in the data); needs the multi-NPC hand-over (OF_QUEST_TRADE_MULTI, Codex/other lane) in addition to OF_QUEST_ALLOW_HANDOVER.",
  "kill seq 3: BNpcName 1213 茉門的傳教魔 (sheet MEASURED), BNpcBase 1239, Level row 4184423 (territory 140, [-384.648, 23.492, -549.558], level 28): only separate.legacyQuest QST_CLSTHM_300.1213.1239 in spawns/140.json, no ambient group (the definitions list spawnTerritories [140] from that layer).",
  "seq 4 'no scene mapping' (talk 身受重傷的斧術士 1002315 Level row 4002785), seq 5 starts QB 43, EObj 2001758 unknown. Gives 魔法護盾 (Action 157, Lv30; blackmage-v31.json requiredQuestId 65889)."]},
}
for q in out['quests']:
    q['summary'] = NOTES[q['questId']]['summary']
    q['exact'] = NOTES[q['questId']]['exact']
out['codexVerification'] = {
 "starterTHM": "work/codex/arr-base/round2-fixes/jobs/starter.patch plan THM 65881 CHECKS OUT against playable.json / class-THM-BLM.json / spawns: issuer 雅雅凱 1002279, mentor 可可比格 1001709, receiver 可可布奇 1001708, scenes 0/3/4, hunts 262 星點栗鼠 (140,141), 632 大黃蜂 (141), 318 猛烈鼩鼱 (141), join 65880, follow 65882, guild 65719. All three BNpcName rows read the same text in the sheet.",
 "advanceTHM": [
  "65883 / 65884 / 65885 / 65886 prior quests, join mode, sibling links, hand-over item ids (65884: 2000416 2000417), Level rows and 崩潰 (156) agree with the data.",
  "CORRECTION 1: 65885 goal list ends in a plain 'report' with Items [] but the native report scene 11 is a trade (definitions-e25d.json 65885 seq 255 tradeItems: 2000418 乙太藥運輸箱, 2000419 蜥蜴人的鮮血). Items should list [2000418, 2000419] (different ids from 65884).",
  "CORRECTION 2: 65883 goals omit the seq 3 wait EObj 2001469 (Level row 4002293) that the listener (index 3, spawnSeq 3) turns on before the event enemy; the Level 4002289 death is the only target given.",
  "NOTE 3: 65886 'wait-at-location' Action 11 has no source in the files I read (listenerParamsRaw has no field with 11); 'cry' action number is not given (Action 0). Emote sheet row 10 = 哭泣 is the only local candidate (emote id vs row id is OPEN).",
  "NOTE 4: the BNpcName that Codex leaves open for 65884/65885 seq 4 has a local candidate: 1177 蜥蜴人破壞者 through the spawns legacy twin (INFERRED)."]}

json.dump(out, open(sys.argv[2], 'w', encoding='utf8'), ensure_ascii=False, indent=1)
