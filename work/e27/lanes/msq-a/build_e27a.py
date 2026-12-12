"""e27 lane msq-a: build the per-quest registration files of data/original-client/quests/e27-a/ (written to an OUTPUT tree, never the repo).

Usage: python -I -B -X utf8 build_e27a.py <repo root> <output root>
Reads (read-only): definitions-e25d.json, msq-arr.json, data/story/scenes/<id>.json. Writes <output root>/data/original-client/quests/e27-a/.
The only registered quest is 65949 (see STATUS.md for why every other not-installed msq-a quest stays OPEN)."""
import copy, json, os, sys

ROOT, OUT = sys.argv[1], sys.argv[2]
Q = os.path.join(ROOT, 'data', 'original-client', 'quests')
DST = os.path.join(OUT, 'data', 'original-client', 'quests', 'e27-a')


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


defs = {q['questId']: q for q in load(os.path.join(Q, 'definitions-e25d.json'))['quests']}
q = copy.deepcopy(defs[65949])

BASIS = {
    2: ['e27:listener-row 1 (client-sheet listenerRow, scene map)', 'e27:speaker-key CNANGHO only in scene 2 (client-lua-static)',
        'e27:only seq-2 target 卡・南戈 (client-sheet ToDo 和卡・南戈對話)'],
    3: ['e27:listener-row 2 (client-sheet listenerRow, scene map)', 'e27:speaker-key CORSAIR only in scene 3; CORSAIRFOLLOWA/B in 4/5 (client-lua-static)',
        'e27:hook IsAnnounce SEQ_3 true only for ACTOR3 = 1002463 可疑的海盜 (client-lua-static)'],
}
for st in q['steps']:
    if st['seq'] == 3:
        # E14 default path: a step with empty scenes[] is blocked (event_flow QuestPlans scenesBlocked); fill it from the completing interaction
        st['scenes'] = [{'scene': 3, 'offer': False, 'accepted': False, 'reward': False, 'completed': False}]
        st['scenesFrom'] = 'e27-a: completing interaction 1002463 head scene 3 (INFERRED from the decoded script, see e27.sceneEvidence)'
    for it in st['interactions']:
        if st['seq'] in BASIS and it['completesStep']:
            it['e27Basis'] = BASIS[st['seq']]
q['order'] = -1
q['needsTestGrant'] = [65951]
q['prerequisitesInList'] = False
q['e27'] = {
    'lane': 'msq-a',
    'status': 'REGISTRATION CANDIDATE (engineering data). Nothing was played in the original client; the integrator merges into playable.json.',
    'source': 'definitions-e25d.json quest object; changed: steps[seq 3].scenes filled (was []), e27Basis on the completing interactions of seq 2 and 3, '
              'and the playable.json list keys order/needsTestGrant/prerequisitesInList',
    'gatesAtSource': q['gates'],
    'sceneEvidence': {
        'label': 'INFERRED',
        'seq2': 'scene 2 (speaker key CNANGHO, 2 lines) for 1002240 卡・南戈',
        'seq3': 'scene 3 (speaker key CORSAIR, 3 lines, scene-local CreateCharacter 1002534/1002535 and CreateObject 2000768, FadeIn..FadeOut) for 1002463 可疑的海盜; '
                'scenes 4/5 = 1002464/1002465 海盜手下 (IsAnnounce false, non-completing)',
        'eobjs': '2000766/2000767 焚火 (scenes 6/11, empty handlers): IsTargetingPossible returns false at SEQ_3 for EOBJECT0/EOBJECT1 (client-lua-static), '
                 'so no eobj-interact capability is needed; the rules Interact() refuses them on a talk step (ClientQuests.cs Interact: not-an-interact-step)',
    },
    'open': [
        'counter: IsAcceptEvent/IsAnnounce read UI8AL >= 1 for ACTOR3 at SEQ_3 while GetTodoArgs shows ToDo index 2 with UI8AH (step 3 todo counter UI8AH); '
        'which byte the client expects after the pirate talk is unmeasured',
        'scene 3 returns [1]; meaning unmeasured',
        'choice reward window (4 optionalItems): no front choice path found (msq-a.md section 6 item 11)',
        'whether the quest-gated layer QST_SUBSEA116_000 actors (1002463/1002464/1002465) appear in the client for this quest',
        'prerequisite 65951 is TRIAL-only (event-enemies); 65949 runs only after questgrant 65951',
    ],
}
os.makedirs(DST, exist_ok=True)
with open(os.path.join(DST, '65949.json'), 'w', encoding='utf-8', newline='\n') as f:
    json.dump(q, f, ensure_ascii=False, indent=1)
    f.write('\n')

reg = {
    'schema': 'e27-a-register/1',
    'lane': 'msq-a',
    'status': 'engineering data; nothing was played in the original client. INERT: no loader reads this folder (both loaders read playable.json; '
              'StoryQuests enumerates data/story/msq/quests only). The integrator merges quests[] into playable.json.',
    'source': 'work/e26/plan/msq-a.md (stations 17-46); checker tools/original-client/quests/check_e27a_register.py',
    'quests': [
        {'questId': 65949, 'name': '警惕海盜的目光', 'file': '65949.json', 'station': 'L17', 'route': 'limsa',
         'previous': [65951], 'previousJoin': 'all', 'next': 65950, 'needsTestGrant': [65951],
         'capabilities': [], 'switches': [], 'sceneMapFile': 'scenes/65949.json (existing, unchanged)'},
    ],
    'notRegistered': [],
}
OPEN = [
    (65923, '取回遺留的貨物', 'capability', 'event-enemies; ToDo counts cargo EObj clicks; hidden hand-over (GetNpcTradeItemInfo)'),
    (65697, '蕾亞的遺物', 'capability', 'quest-battle QB14; step 3 no scene; order-dp steps 1,2,4'),
    (65983, '大樹之蔭下蠢動的黑暗', 'capability', 'eobj-interact + quest-battle QB12'),
    (65985, '大御靈祭典', 'equip-check', 'IsItemsEquipped(RITEM0 2651) picks the 艾斯塔娜 scene; then cutscenes 62/63/68 and room 205'),
    (66043, '海都與沙都', 'capability', 'eobj-interact (airship chain)'),
    (65950, '烈火中的勝利號', 'capability', 'eobj-interact + quest-battle QB24; step 3 no scene'),
    (66080, '雨燕塔殖民地的黑暗', 'capability', 'quest-battle QB36; fade-out without fade-in at seq 2'),
    (66081, '後桅塔晚餐會', 'equip-check', 'GetNumOfItems(RITEM0 3760, equipped filter) picks the 贊特海爾 scene; then cutscenes 137/63/223 and room 198'),
    (66082, '森都與沙都', 'capability', 'eobj-interact (airship chain)'),
    (65872, '銅刃之中的正義', 'capability', 'quest-battle QB39'),
    (66087, '至寶的暗影', 'capability', 'eobj-interact + quest-battle QB38'),
    (66088, '王宮的晚餐會', 'equip-check', 'IsItemsEquipped(RITEM0 4196) picks the 巴薩羅繆 scene; then cutscenes 144/63/224'),
    (66064, '海都與森都', 'capability', 'eobj-interact (airship chain)'),
    (65781, '挑戰沙斯塔夏之人', 'capability', 'instance-duty cfc 4'),
    (66213, '在塔姆塔拉的深處', 'capability', 'instance-duty cfc 2'),
    (66196, '消失在銅鈴中的夢', 'capability', 'instance-duty cfc 3 + quest-battle QB44; step 4 no scene'),
    (66154, '背後的同謀', 'capability', 'event-enemies (K2)'),
    (66156, '救濟之光', 'capability', 'eobj-interact'),
    (66157, '同謀之影', 'capability', 'event-enemies (K2)'),
    (66158, '空虛的財富', 'capability', 'eobj-interact'),
    (66110, '消失之人的下落', 'equip-check', 'GetNumOfItems(RITEM0 2995 / RITEM1 3306, equipped filter): disguise must be worn'),
    (65879, '凶猛火神伊弗利特', 'capability', 'eobj-interact + instance-duty cfc 56 + quest-battle QB45'),
    (66047, '英雄之卵', 'capability', 'eobj-interact; step 2 no scene'),
    (66216, '前行之路（雙蛇黨）', 'capability', 'quest-battle'),
    (66217, '前行之路（黑渦團）', 'capability', 'quest-battle'),
    (66218, '前行之路（不滅隊）', 'capability', 'quest-battle; step 2 no scene'),
    (66246, '誘人的特產', 'capability', 'event-enemies (K1)'),
]
reg['notRegistered'] = [{'questId': i, 'name': n, 'blockerKind': k, 'blocker': b} for i, n, k, b in OPEN]
with open(os.path.join(DST, 'register.json'), 'w', encoding='utf-8', newline='\n') as f:
    json.dump(reg, f, ensure_ascii=False, indent=1)
    f.write('\n')
print('wrote', DST)
