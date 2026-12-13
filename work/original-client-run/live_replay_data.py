"""E27 replay-real-host lane: the client payloads of the owner's live session of 2026-12-12 (log3 = play-1797094550-front.log, git-ignored,
NOT read here), COPIED byte for byte with their log lines from test_live_replay.py (which cannot be imported: it runs its checks and exits at
import). Plan work/e26/plan/replay-real-host.md section 6 item 0. When test_live_replay.py's owner moves its constants here, the copies below
are the single source; until then any edit to one must be made to the other (test_real_host_kit.py compares them).

Handler ids: 66130 = 0x10252 -> 52020100, 66105 = 0x10239 -> 39020100. Returns: handler u32, scene u16, status u8, count u8, params u32[]."""

LIVE_PLAYER = 0x10000003          # actor id of the second session (EventStart target of the 506 answer, log3:1890)
JOB = 2                           # acceptJob in the logged UpdateQuest (log3:2535: ...5202ff00 02...) = Pugilist

TALK_66130_ISSUER = '67923c00010000005202010000000000'                       # log3:2082 (op 766) Talk, object 0x3c9267 (NPC 1003987) in 182
TALK_66130_REPORT = '60923c00010000005202010000000000'                       # log3:3044          Talk, object 0x3c9260 (NPC 1003988) in 182
RET_66130_S0_DECLINE = '520201000000000300000000000000000000000000000000'    # log3:2104 (op 486) scene 0, params [0,0,0] (Esc at the accept prompt)
RET_66130_S0_ACCEPT = '520201000000000301000000000000000000000000000000'     # log3:2532 scene 0, params [1,0,0]
RET_66130_S1 = '520201000100000301000000000000000000000000000000'            # log3:2557 scene 1 [1,0,0]
RET_66130_S2 = '520201000200000301000000000000000000000000000000'            # log3:2569 scene 2 [1,0,0]
RET_66130_S4 = '52020100040000020000000000000000'                            # log3:3221 (op 710) scene 4 [0,0] (after the cutscene)
RET_66130_S5 = '520201000500000401000000000000000000000000000000'            # log3:3235 (op 486) scene 5 [1,0,0,0]
TALK_66105_ISSUER = '60923c00010000003902010000000000'                       # log3:3612 NPC 1003988 in 182
RET_66105_S0 = '390201000000000301000000000000000000000000000000'            # log3:3632 scene 0 [1,0,0] (accept)
RET_66105_S50 = '39020100320000020000000000000000'                           # log3:3740 (op 710) scene 50 [0,0]
TALK_66105_AETH = 'ed473b00010000003902010000000000'                         # log3:5570 aetheryte 9 (Ul'dah, 130) on the quest handler
RET_66105_S1 = '39020100010000020000000000000000'                            # log3:5582
RET_66105_S2 = '39020100020000020000000000000000'                            # log3:5680
TALK_66105_GUILD = 'f3042400010000003902010000000000'                        # log3:6463 NPC 1001286 in 130
RET_66105_S3 = '39020100030000020000000000000000'                            # log3:6479
TALK_66105_MERCH = '09913c00010000003902010000000000'                        # log3:10129 NPC 1003908 in 131
RET_66105_S4_OK = '390201000400000301000000000000000000000000000000'         # log3:10151 (op 486) scene 4 [1,0,0] = NpcTrade handed over
RET_66105_S5 = '39020100050000020000000000000000'                            # log3:10190 (op 710) scene 5 [0,0]
P506 = '0300130000000000'                                                    # log1:265 / log3:1889 (op 506) EnterTerritory? handler 0x130003
ZONEJUMP_527 = '73452400a13e34c30000604138fa56c1ffffffff00000000'            # log3:7771 (op 527): exit 2377075 = 0x244573, x y z, -1, 0
# NpcTrade answer without the item: the cancel was NOT done in the live session (enter.md:55), so these two are synthetic (INFERRED)
RET_66105_S4_EMPTY = '39020100040000000000000000000000'                         # op 710, count 0
RET_66105_S4_ZERO = '390201000400000300000000000000000000000000000000'          # op 486, params [0,0,0]

NAMES = ('TALK_66130_ISSUER', 'TALK_66130_REPORT', 'RET_66130_S0_DECLINE', 'RET_66130_S0_ACCEPT', 'RET_66130_S1', 'RET_66130_S2', 'RET_66130_S4',
         'RET_66130_S5', 'TALK_66105_ISSUER', 'RET_66105_S0', 'RET_66105_S50', 'TALK_66105_AETH', 'RET_66105_S1', 'RET_66105_S2', 'TALK_66105_GUILD',
         'RET_66105_S3', 'TALK_66105_MERCH', 'RET_66105_S4_OK', 'RET_66105_S5', 'P506', 'ZONEJUMP_527', 'RET_66105_S4_EMPTY', 'RET_66105_S4_ZERO')

# host-side facts of the same session (work/original-client-run/logs/play-1797094550-rules.log, git-ignored, NOT read here; quoted in the plan s1)
LIVE_SWITCHES = dict(OF_QUEST_INTRO='1', OF_OPENING='1', OF_SCENES_NEW='1', OF_QUEST_CUTSCENE_FLAGS='0')     # rules.log:1 (every other token '-')
LIVE_INTRO_QUESTS = '65621,65644,65659,65660,66104,66105,66106'                                            # rules.log:8
LIVE_OPENING_START = (182, 40.21, 4.00, -151.39, -1.659)                                                    # rules.log:22-23
LIVE_OPENING_EXIT = (130, 21.54, 7.00, -80.79)                                                              # rules.log:32-33 (same point as the pos)
LIVE_ZONEJUMP_2377064 = (131, 100.439, 4.0, -103.41, 0.7527)                                                # rules.log:46-47
LIVE_AETHERNET_HOME = (130, -144.305, -3.155, -163.06)                                                      # rules.log:58-59
LIVE_LEVEL_AFTER_66130 = (1, 2, 0, 33)                                                                      # rules.log:30 Lv1->2 exp 0->33
LIVE_WEAPON = 1680                                                                                          # rules.log:21 weapon item.1680
