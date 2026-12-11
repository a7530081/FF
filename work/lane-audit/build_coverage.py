# Builds coverage.json, coverage.md and unhandled-from-logs.md in work/lane-audit from:
#   sheets/*.json (dump_sheets.py: local TC sheets, read-only), log_mine.json (mine_logs.py), link_diff.json (link_diff.py),
#   and the hand-kept status map below (every status carries an evidence tier and a pointer).
# Statuses (exact vocabulary): see S below. Tiers: FRAME (PrintWindow frame named), LOG (front/rules log line), TESTAID (driven by a
# labelled server-side test aid), ENG (engineering test only), STATIC (exe/sheet read), REF (pinned emulator source, untrusted),
# INFERRED (reasoning, not observed), OWNER (input inferred to be the owner's, e14-t2/e14-t3).
import json, os, re, collections, time
H = os.path.dirname(os.path.abspath(__file__))
def J(n): return json.load(open(os.path.join(H, n), encoding='utf-8'))
SH = {n: J('sheets/%s.json' % n)['rows'] for n in ('MainCommand', 'MainCommandCategory', 'GeneralAction', 'Emote', 'EmoteCategory', 'TextCommand')}
MINE = J('log_mine.json'); LINK = J('link_diff.json')

F, T, C, N, L, O = ('works-with-frame-evidence', 'works-by-test-aid-only', 'code-only-never-run', 'not-handled',
                    'client-local-no-server-needed', 'out-of-scope-single-player')
R = 'run-live-log-only'   # extra status: ran in a live run (log lines prove the path executed) but no frame was reviewed by this audit
EV = 'evidence/original-client/'
PD = 'docs/original-client-play.md'

# (key, area, function, TC name, trigger, client sends, server must push, status, tier, evidence, consequence today)
ROWS = [
# ---------------------------------------------------------------- login / character
('login.lobby', 'login/character', 'Lobby login and character list', '（標題畫面）', 'title screen', 'lobby 5/6 ShandaLogin, 3 ServiceLogin, 4 GameLogin',
 'LoginReply 12, DistWorldInfo 21, ServiceLoginReply 13, GameLoginReply 15', F, 'FRAME', EV + 'c1-character-listed.jpg; ' + EV + 'e11-cm1-select-list-5-records.png', 'works'),
('login.world_name', 'login/character', 'World name (character list, HUD server info bar, nameplates)', 'World', 'shown automatically',
 '-', 'lobby world id/name + PlayerSpawn home/current world u16', R, 'LOG+STATIC',
 'logs/lobby-b-1796647055-e18-s152a.log (world=4033, E18, lobby log only). before: play-1796526565 START args world_id 63 / LocalWorld; TC World row 63 = Gilgamesh (sheet World, read 2026-12-07). E18: lobby_b.py:608-610 default 4033 巴哈姆特; e18-a4/e18-cnj/e18-gla stdout "character entry ... world=4033" (LOG, frames not reviewed)',
 'owner saw Gilgamesh on the HUD; E18 runs now send 4033 巴哈姆特 (lobby); HUD frame still to be checked'),
('login.create', 'login/character', 'Character creation', '角色製作', 'lobby "new character"', 'lobby 11 CharaMake (496 B)', 'CharaMakeReply 14', F, 'FRAME',
 EV + 'e11-cm2-gla-uldah-aetheryte-lv1.png; ' + EV + 'e11-cm2s-select-elezen-gla-lv1-uldah.png', 'works; the new character appears in Ul\'dah 130 at the aetheryte, not in the opening zone 182'),
('login.delete', 'login/character', 'Character delete', '刪除角色', 'lobby context menu', 'lobby 11 CharaMake (delete action)', 'CharaMakeReply', C, 'ENG',
 'test_charamake.py (48 checks); no log line of a delete', 'unknown (never exercised)'),
('login.rename', 'login/character', 'Rename / remake / world transfer / retainer list in lobby', '（大廳選單）', 'lobby menus', 'lobby 11 other actions',
 'CharaMakeReply / Nack', O, 'ENG', 'docs/original-client-features.md 1.1: answered Nack', 'Nack error dialog (transfers and paid services do not apply to a private build)'),
('login.opening', 'login/character', 'Opening cutscene and opening zone (territory 182) with 66130 歡迎來到沙漠之都 / 66104-66106 冒險者入門', '歡迎來到沙漠之都',
 'first login of a new character', 'event 0x130003 type 15 (data)', 'InitZone 182 + opening director/cutscene', N, 'LOG+STATIC',
 PD + ' E15 sec 5 table (182 not served); e16-gla rules log: CHARAMAKE selected ... territory 130 new',
 'a new character skips the whole opening; 66130/66106 can never be done, so the MSQ chain cannot start without a test grant'),
('login.logout', 'login/character', 'Return to title / exit game', '返回標題畫面 / 退出遊戲 / /logout', 'MainCommand 23, 24, /logout, /shutdown',
 'LogOut 8 B (REF Kawari), never seen in any log', 'Logout reply (REF server Logout 550)', N, 'REF+INFERRED',
 'log_mine.json: no 8 B logout-shaped op after play; docs/original-client-features.md 3.11', 'unknown: probably the 20 s logout countdown never completes or the client times out; save is written by the rules continuously'),
('login.loadgate', 'login/character', 'Zone-in load (login burst, load gate)', '-', 'automatic', '632 InitRequest, 866 FinishLoading, 499, CT 201',
 'ContainerInfo/ItemInfo, PlayerStats, PlayerSetup, InitZone, PlayerSpawn, 398/503/682/698', F, 'FRAME+LOG',
 EV + 'e12-b1-select-record-lv1-castbar-blizzard-after-loadgate-fix.png; LOADWAIT 1-6 s (' + PD + ' E12-E13)', 'works'),
('login.login_lists', 'login/character', 'Login-time list requests (party/friends/blacklist/linkshell/search info/FC/discovery)', '-', 'automatic at every login',
 '677 x2, 386, 580, 510, 646, 479', '509, 471, 376, 646, 119, 614', F, 'FRAME+LOG',
 EV + 'e12-s2-client-replies-on-castbar-fire-logmessage88.png; ' + PD + ' E12 sec 4 (--client-replies on is the Play-Original default)', 'works; one 「拓展開了未知的土地！」 line per login'),
('login.howto', 'login/character', 'New-player guide notices (HowTo / ActiveHelp) and their seen state', '新手指南', 'automatic, MainCommand 30',
 'CT 306 ShownActiveHelp (REF name), 223 packets in 100 runs', 'PlayerSetup howto bits (0x5e6, INFERRED offset)', N, 'LOG+FRAME',
 'CT 306 unanswered (log_mine.json); --howto-seen 1 marks all seen: ' + EV + 'e13-i2b-relogin-persisted-chocobo-body-gil500-no-guide-icon.png',
 'all guides are pre-marked seen, so a new player gets no tutorial pop-ups; individual seen state is never saved'),
# ---------------------------------------------------------------- HUD
('hud.partylist', 'HUD', 'Party list (members, HP/MP, job icons, levels)', '小隊隊員', 'shown when allies are recruited', '-',
 'PartyList 136 + ACS 257/276', F, 'FRAME', EV + 'e7f-partylist-names-mp-allies-fighting-fire-castbar-e7f-93.png; e16-p1 frames (live-batch-result-part1.md)', 'works'),
('hud.target', 'HUD', 'Target bar, target HP, target of target, cast bar of enemies', '目標', 'click/Tab', 'CT 3 SetTarget / CT 4 SetSoftTarget (REF names)',
 'NpcSpawn 198, UpdateHpMpTp 589, ActorCast 166', F, 'FRAME', EV + 'e4-blizzard-flytext-monster.png; ' + EV + 'e7f-target-thunder-dot-icon-21s-gauge-af2-fire-castbar-e7f-24.png',
 'display works; the player\'s own target choice is ignored by the rules (CT 3 not handled)'),
('hud.status', 'HUD', 'Status effect icons (player, allies, target)', '狀態', 'automatic', '-', 'StatusEffectList 851, Effect 872', F, 'FRAME',
 EV + 'e7a-player-status-icon-thunderhead-present-top-left-e7a-13.png; ' + EV + 'e9d-ally-status-regen-158-on-war-18s-lucid-1204-on-whm-20s-firestarter-player-frames94-97.png', 'works for kit statuses'),
('hud.gauge_thm', 'HUD', 'Job gauge THM/BLM (元素量譜)', '元素量譜', 'automatic', '-', 'ActorGauge 987', F, 'FRAME',
 EV + 'e6-gauge-astral-fire-ally-hit-party-hp-e6a20.png; ' + EV + 'e7d-gauge-astral-fire-3-native-fire3-exp-e7d-18.png', 'works'),
('hud.gauge_other', 'HUD', 'Job gauges of every other job (GLA/PLD oath, PGL/MNK chakra, MRD/WAR beast, ...)', '（各職業量譜）', 'automatic', '-',
 'ActorGauge 987 per job family', N, 'STATIC', 'gauge_packets.py only builds THM/BLM (thm_gauge_for_level); work/lane-gauges in progress (code only)',
 'gauge empty or missing for every non-THM job (owner report)'),
('hud.castbar', 'HUD', 'Player cast bar, GCD sweep, recast', '詠唱條', 'pressing an action', '473', 'ActorCast 166 / native queue ACS 0x750, ACS 16', F, 'FRAME',
 EV + 'e4-central-castbar-blizzard.png; ' + EV + 'e8a-fire-af3-castbar-mp5200-matches-rules-seq18-e8a-62.png', 'works (THM/BLM)'),
('hud.exp', 'HUD', 'EXP bar, level-up effect', '經驗值', 'kills', '-', 'ACS 43/7/10, UpdateClassInfo 126, PlayerStats 337', F, 'FRAME',
 EV + 'e5-levelup-lv3-exp-bar.png; ' + EV + 'e12-l1-autologin-slot0-local-tester-lv3-levelup.png', 'works'),
('hud.flytext', 'HUD', 'Damage / heal flying text', '-', 'combat', '-', 'Effect 872, AC 23', F, 'FRAME', EV + 'e7a-thunder-native-floating-text-e7a-20.png', 'works'),
('hud.enmity', 'HUD', 'Enmity list / aggro indicator', '仇恨列表', 'combat', '-', 'UpdateHate 801, UpdateHater 984', F, 'FRAME (doc)',
 'docs/original-client-e3.md E3.4 (frame named there; not re-checked in this audit)', 'works (per E3 doc)'),
('hud.chatlog', 'HUD', 'Chat log system lines (obtained items, EXP, refusals)', '訊息視窗', 'automatic', '-', 'SystemLogMessage 488, ACS 7', F, 'FRAME',
 EV + 'e13-l3-kill-loot-chat-squirrel-meat-soft-hide.png; ' + EV + 'e13-i2-grant-testaid-chat-obtained-raisin-x5.png', 'works'),
('hud.gil', 'HUD', 'Gil display', 'Gil', 'automatic', '-', 'ItemInfo/835 container 2000', F, 'FRAME', EV + 'e14-b2-TESTAID-teleport-fee-gil-display-2000-to-1782-141.png', 'works'),
('hud.minimap', 'HUD', 'Minimap / map / discovery', '地圖', 'automatic, MainCommand 16', '479 NewDiscovery', 'LocationDiscovered 614', F, 'FRAME',
 EV + 'e12-s2-client-replies-on-castbar-fire-logmessage88.png; ' + EV + 'e14-z2-TESTAID-zoneline-140-to-141-hammerbeak-lv7-blizzard-cast-discovered.png', 'works (map discovery only for the 14 territories in zone_c.TERRITORY_MAP)'),
('hud.quest_tracker', 'HUD', 'Quest tracker on the HUD', '-', 'automatic', '-', 'QuestActiveList 398, UpdateQuest 718, QuestTracker 820', T, 'FRAME+TESTAID',
 EV + 'e13-n2-testaid-quest-accept-65881-tracker-talk-to-kokobigu.png; ' + EV + 'e13-q2-141-kill-credit-tracker-1of3-1of3-2of3.png', 'shows correctly once a quest is active; quests only become active through test aids today'),
('hud.limitgauge', 'HUD', 'Limit gauge', '極限量譜', 'party combat', '-', 'limit gauge packet (opcode unknown)', N, 'INFERRED', 'no builder in any front module', 'never fills'),
('hud.serverinfo', 'HUD', 'Server info bar (world, Eorzea time, latency)', '伺服器資訊列', 'always', '316 ping', 'PingReply 499, world id', C, 'LOG',
 'PingReply sent (e3 load "pong"); world id see login.world_name', 'shows Gilgamesh until E18 lands'),
# ---------------------------------------------------------------- movement
('move.walk', 'movement', 'Walk / run / turn (WASD, mouse)', '-', 'keys', '911 UpdatePosition, 316', '-', F, 'FRAME',
 'evidence/original-client/c1-in-world-moved.jpg; ' + EV + 'e14-b2-TESTAID-evpair-start-finish-then-walkto-client-moves-37-position-reports.png', 'works; manual-move priority over auto-move is code only (E11 sec 3, owner test pending)'),
('move.jump', 'movement', 'Jump', '跳躍', 'GeneralAction 2 / space', 'none seen', '-', L, 'INFERRED-untested', 'no client packet tied to a jump in 38,600 logged IPCs', 'expected to work client-side; not verified'),
('move.sprint', 'movement', 'Sprint', '衝刺', 'GeneralAction 4 -> Action 3', '473 type 1 id 3 (LOG e14-t3, owner, 3 packets)', 'Effect 872 + StatusEffectList (Status 50) + recast',
 C, 'LOG+REF', 'owner press: lobby-b-1796574268-e14-t3.log (473 type 1 id 3); E18 code in bridge_front._sprint_action / Program.cs Sprint (not run)',
 'nothing happens until E18 is live (the request went to the combat path and was dropped)'),
('move.autorun', 'movement', 'Auto-run', '/automove', 'key / command', 'none expected', '-', L, 'INFERRED-untested', '-', 'expected client-side'),
('move.mount_ground', 'movement', 'Ground mount summon / ride / dismount', '坐騎', 'GeneralAction 9, mount guide, /mount, hotbar', '473 type 13 (mount id), CT 101 dismount',
 'Mount 814, AC 930, ACS 915', T, 'FRAME+TESTAID', EV + 'e14-t1-TESTAID-mount-814-company-chocobo-guide-dismount-notice.png; ' + EV + 'e14-t1-TESTAID-dismount-ac930-acs915-mount-gone.png; e16-f4 log',
 'player-initiated summon is handled in code (travel lane) but never pressed by a human; mount list may be empty (unlock bits)'),
('move.mount_unlock', 'movement', 'Owned mounts list / mount unlocks', '坐騎一覽', 'MainCommand 61', '-', 'PlayerSetup mount bitmask', N, 'INFERRED',
 'no mount bits filled in zone_c.p_player_setup; rules TESTAID `travel unlock-mount`', 'mount guide probably shows nothing owned'),
('move.mount_speed', 'movement', 'Mount speed per zone', '坐騎速度', 'MainCommand 75', '-', 'quest completion that unlocks MountSpeed (INFERRED)', N, 'INFERRED',
 'owner report; 503 carries only quests the rules completed', 'mount moves at base speed'),
('move.fly', 'movement', 'Flying (aether currents, take-off)', '風脈泉 / 飛行', 'jump while mounted', 'CT 616', 'PlayerSetup currents, InitZone 0x10, ACS 165', C, 'LOG+TESTAID',
 'OF_FLIGHT default off; e16-f1 log (TESTAID zone 141)', 'cannot fly on the default path'),
('move.dive', 'movement', 'Diving', '潛水', 'swim + dive key', '599 / 220 0x25f', '474 + 937', C, 'LOG+TESTAID', 'OF_DIVE default off; e16-f7 log', 'cannot dive'),
('move.swim', 'movement', 'Swimming', '游泳', 'enter water', 'CT 608 / 609', 'condition bit 50', C, 'ENG', 'travel_flow.client_message; never in a log', 'probably fine client-side; server state not mirrored'),
('move.pillion', 'movement', 'Multi-seat mount (allies ride along)', '雙人坐騎', 'mount with party', '-', 'AC 89, ACS 400, AC 2, 814', C, 'LOG+TESTAID',
 'OF_PILLION default off; e16-f6 log seat accepted=True; visual not confirmed', 'allies run beside the mount'),
('move.fall', 'movement', 'Fall damage', '-', 'falling', 'unknown (no packet seen)', 'HP change', N, 'INFERRED', '-', 'no fall damage (client may predict and then resync)'),
('move.zoneline', 'movement', 'Zone lines (walk into the exit)', '-', 'walking', '527 ZoneJump', 'PrepareZoning 474, InitZone 916', T, 'FRAME+TESTAID',
 EV + 'e14-t3-TESTAID-walkto-moveto-client-sent-527-itself-nanamo-gate-130.png; ' + EV + 'e14-z2-TESTAID-zoneline-140-to-141-hammerbeak-lv7-blizzard-cast-discovered.png',
 'works for the client\'s own 527 (sent during a test-aid walk); served territories only (data/original-client/npcs: 22 territories)'),
# ---------------------------------------------------------------- combat
('combat.thm_actions', 'combat', 'THM/BLM actions (player)', '火炎/暴雪/...', 'hotbar', '473 type 1', 'ActorCast 166, Effect 872, AoE, ACS 700/16', F, 'FRAME',
 EV + 'e8d-montage-frames89-101-af3-mp1000-ui1-ui2-ui3-fire3-af3-fire2.png; ' + EV + 'e12-g1-final-build-roam-lv11-castbar-fire-197s-fight.png', 'works (auto-cast and manual)'),
('combat.other_jobs', 'combat', 'Actions of the other starting classes as the player (GLA, PGL, MRD, LNC, ARC, CNJ, ACN, ROG)', '（各職業技能）', 'hotbar',
 '473 type 1', 'same as THM', R, 'LOG',
 'logs/lobby-b-1796646798-e18-gla.log; e16-gla: CAST player=0 (spawned in town 130). E18 (running at audit time): e18-gla 140, 6 ACTIONREQ + rules "cast-completed gla.fast_blade action=9"; e18-cnj 148, 60 ACTIONREQ, 21 Effect; frames not reviewed',
 'GLA/CNJ requests reach the rules and resolve (log); no reviewed frame yet; no job gauge (0 ActorGauge sent in e18-gla/cnj)'),
('combat.role_actions', 'combat', 'Role actions (THM: 昏亂, 醒夢, 即刻詠唱, 沉穩詠唱)', '職能技能', 'hotbar / auto', '473 type 1 id 7560/7562', 'Effect, status', F, 'FRAME+LOG',
 EV + 'e7-addle-native-hotbar-recast89-fire-castbar-no-gauge-notice-e7a12.png; ' + EV + 'e6-player-lucid-monster-hit-e6b74.png (70 x 7560, 39 x 7562 in logs)', 'works for caster role actions; tank/melee/ranged/healer role actions as player: code only'),
('combat.autoattack', 'combat', 'Player auto-attack (melee/ranged classes)', '自動攻擊', 'GeneralAction 1 / engaging', 'CT 2 ToggleAutoAttack (REF, never seen)', 'Effect (auto-attack)', C, 'ENG',
 'src/Reimagined.Combat/AutoAttack.cs exists; companions FRAME ' + EV + 'e8b-war-ally-auto-attack-90-flytext-crop-e8b-140.png; player melee never run', 'unverified for the player'),
('combat.weapon', 'combat', 'Draw / sheathe weapon', '切換行動狀態', 'MainCommand 1, /draw, /sheathe, auto on combat', 'CT 1 ToggleWeapon (447 packets, 73 runs, owner e14-t2)',
 'AC ToggleWeapon echo (REF)', N, 'LOG', 'log_mine.json client_trigger ct=1', 'client toggles locally; nothing tells the rules; likely harmless'),
('combat.targeting', 'combat', 'Player target selection steering the auto-cast', '選擇目標', 'click / Tab / /target', 'CT 3 (171), CT 4 (125)', '-', N, 'LOG',
 'log_mine.json client_trigger ct=3/4; ' + PD + ' (rules pick targets)', 'the player can select an enemy but the rules may attack another'),
('combat.cast_cancel', 'combat', 'Cancel own cast (move / Esc)', '中斷詠唱', 'move or key', 'CT 105 (6 packets, owner e14-t2; no REF name)', 'ACS 700 / cast-cancelled', N, 'LOG',
 'log_mine.json client_trigger ct=105', 'rules keep the cast until the position report cancels it (E10); explicit cancel ignored'),
('combat.remove_status', 'combat', 'Remove own buff (right-click)', '解除狀態', 'right-click status icon', 'CT 104 ManuallyRemoveEffect (REF), owner e14-t2 x1', 'StatusEffectList', N, 'LOG',
 'log_mine.json client_trigger ct=104 sample 680000001e0f...', 'the buff stays'),
('combat.limitbreak', 'combat', 'Limit break', '極限爆發', 'GeneralAction 3', '473 type 1 id 197-208 etc. (none seen)', 'limit gauge + Effect', N, 'INFERRED', '-', 'cannot be used (gauge never fills)'),
('combat.death', 'combat', 'Player death, raise, return to start point', '戰鬥不能', 'HP 0', 'CT 200 AcceptRevive (REF, never seen)', 'AC 6, AC 81/200 raise', F, 'FRAME',
 EV + 'e5-spot-desert-lizard-lv10-player-hp0.png; ' + EV + 'e5-revived-start-point.png; ' + EV + 'e10g-TESTAID-player-down-native-fall-revive-order-c-frames205-210.png',
 'works through the rules auto-revive; the native "return to home point" prompt answer is not handled'),
('combat.refusals', 'combat', 'Client refusal messages (range, LOS, MP)', '-', 'automatic', '473', 'ACS 700', F, 'FRAME', EV + 'e8b-client-refusal-mp-insufficient-fire3-af3-mp3600-e8b-153.png', 'works'),
('combat.allies', 'combat', 'NPC companions fighting (tank, healer, DPS)', '-', 'recruit', '-', 'NpcSpawn, ActorMove, Effect, PartyList', F, 'FRAME',
 EV + 'e13-s152-party-war-whm-brd-lv44-loot-chat-maulbolg-tendril.png; ' + EV + 'e9d-TESTAID-war-hurt-4306-to-1507-whm-cure2-cure-castbar-2417-3002-partylist-frames56-60.png', 'works'),
('combat.fate', 'combat', 'F.A.T.E.', 'F.A.T.E.', 'enter a FATE area', 'CT 809/812/813/814 (REF, never seen)', 'FATE director packets', N, 'INFERRED', '-', 'no FATEs ever spawn'),
('combat.levelsync', 'combat', 'Level sync', '/levelsync', 'command / FATE / duty', 'unknown', 'ACS level sync', N, 'INFERRED', '-', 'no sync'),
('combat.huntinglog', 'combat', 'Hunting log progress', '討伐筆記', 'kills / MainCommand 8', 'unknown', 'hunting log packet', N, 'INFERRED', '-', 'log stays empty, no completion EXP'),
# ---------------------------------------------------------------- character
('char.levels', 'character', 'Levels / EXP from kills', '等級', 'kills', '-', 'ACS 7/43, 126, 337', F, 'FRAME', EV + 'e14-r1-roam-owner-save-copy-140-fire-cast-loot-chat-levelup.png', 'works'),
('char.quest_exp', 'character', 'EXP from quest rewards', '任務經驗值', 'quest turn-in', '-', 'ACS 7/43', N, 'TESTAID', PD + ' E13 sec 3 G8 (no EXP packet at turn-in; not re-checked after E13)', 'no EXP from quests'),
('char.window', 'character', 'Character window (gear, item level, attributes)', '角色', 'MainCommand 2 / C', '-', 'ItemInfo container 1000, PlayerStats 337, ACS 521', F, 'FRAME (OWNER)',
 EV + 'e14-t2-OWNER-bugA-before-legs-dropped-on-armoury-legs-row7-refused-still-equipped.png', 'opens with equipment; attribute values from level tables only'),
('char.equip', 'character', 'Equip / unequip by drag or double-click', '裝備', 'drag/double-click', '355 InventoryModify kind 0x16b/0x16c (owner e14-t2: 41 packets)',
 '836 ack, 835, 420 ModelEquip, 521', F, 'FRAME (OWNER)+TESTAID', EV + 'e13-i3-testaid-server-equip-sequence-strip.png; owner moves in e14-t2 (Bug A fixed after: code)', 'works except the last two rows (fixed in code, not re-verified)'),
('char.stats_on_equip', 'character', 'Attributes recomputed from gear stats', '屬性', 'equip', '-', 'PlayerStats 337 with gear', C, 'INFERRED', 'level_packets.player_stats uses level tables; gear stat sum not traced', 'attributes ignore gear (INFERRED)'),
('char.jobchange', 'character', 'Class change by equipping another main-hand / soul crystal', '職業變更', 'equip weapon', '355', 'UpdateClassInfo 126, PlayerSetup parts, hotbar/gauge swap',
 N, 'INFERRED', 'no handler; rules decide jobs (AGENTS.md: permanent job change never by a run offer)', 'equipping a different class weapon does not change class (or refuses)'),
('char.gearset', 'character', 'Gear sets', '套裝', 'gearset menu / /gearset', 'EquipGearset 72 B (REF), never seen', 'inventory txn', N, 'REF', '-', 'unknown (likely refused or partial moves)'),
('char.glamour', 'character', 'Glamour / glamour plates / dye', '武具投影 / 染色', 'GeneralAction 15/22/25', 'CT 438/439/2356 (REF), never seen', 'ItemInfo glamour/stain', N, 'REF', '-', 'nothing happens'),
('char.repair', 'character', 'Repair / durability', '修理', 'GeneralAction 6, mender NPC', 'CT 450/1600 (REF)', 'ItemInfo durability', N, 'REF+INFERRED', '-', 'durability never decays (INFERRED), repair does nothing'),
('char.materia', 'character', 'Materia meld / extract / desynthesis / aetherial reduction', '鑲嵌魔晶石 / 精製魔晶石 / 分解 / 精選', 'GeneralAction 5/12/13/14/21', 'CT 413/437 (REF)', 'inventory txn', N, 'REF', '-', 'nothing happens'),
('char.title', 'character', 'Titles', '稱號', 'character window', 'CT 302/303 (REF)', 'title list', N, 'REF', '-', 'empty title list'),
('char.plate', 'character', 'Adventurer plate / portraits / search info', '冒險者銘牌 / 肖像列表', 'MainCommand 92/93', 'RequestAdventurerPlate etc. (REF)', 'plate data', N, 'REF', '-', 'window empty or error'),
# ---------------------------------------------------------------- inventory
('inv.display', 'inventory', 'Bags, armoury, crystals, currency, key items display', '物品 / 兵裝庫 / 重要物品 / 貨幣一覽', 'MainCommand 10/25/87/66', '355 kind 0x167 ContainerRequest',
 'ContainerInfo 103, ItemInfo 416, 835', F, 'FRAME (OWNER)+LOG', EV + 'e14-t2-OWNER-bugA-before-legs-dropped-on-armoury-legs-row7-refused-still-equipped.png; ' + EV + 'e13-i2b-relogin-persisted-chocobo-body-gil500-no-guide-icon.png', 'works'),
('inv.move', 'inventory', 'Move / swap / split / merge', '-', 'drag, shift-drag', '355 kinds 0x16b/0x16c/0x16d/0x16f', '836, 835', F, 'FRAME (OWNER)',
 'evidence/original-client/e14-t2-OWNER-bugA-before-legs-dropped-on-armoury-legs-row7-refused (frame; docs/original-client-play.md E14 sec 6: drags to 3202/21, 3206/15 succeeded); e14-t2 owner: 33 Move, 1 Exchange; Bug A fix (capacities 35/50) code only', 'works; last two rows fixed in code, not re-verified'),
('inv.discard', 'inventory', 'Discard', '捨棄', 'context menu', '355 kind 0x16a', '596/464 or 836', C, 'ENG', 'inventory_packets.py Discard reply; test_inventory_flow', 'unverified'),
('inv.sort', 'inventory', 'Item sort', '/itemsort', 'command / button', 'unknown (series of 355?)', 'container refresh', N, 'INFERRED', '-', 'unknown'),
('inv.use', 'inventory', 'Use item (potion, food, tickets, key items)', '使用', 'double-click / hotbar', '473 type 2 (item id) (REF), never seen',
 'Effect + status + 835 stack', N, 'INFERRED', 'bridge_front.on_action sends every non-travel 473 to the rules as a combat request (actionId = item id)', 'probably refused or ignored; potion has no effect'),
('inv.loot', 'inventory', 'Monster loot into the bag', '戰利品', 'kills', '-', 'ItemInfo/835 + 488', F, 'FRAME', EV + 'e13-l3-kill-loot-chat-squirrel-meat-soft-hide.png', 'works'),
('inv.saddlebag', 'inventory', 'Chocobo saddlebag', '陸行鳥鞍囊', 'MainCommand 77', 'CT 444 (REF)', 'containers 4000/4001', N, 'REF', '-', 'empty / unavailable'),
# ---------------------------------------------------------------- economy
('eco.shop', 'economy', 'NPC shop buy / sell', '商店', 'talk to merchant', '766 Talk -> 710 replies', 'EventStart/EventPlay shop scene, inventory txn', C, 'ENG',
 'event_flow.py shops (data/original-client/items/shops.json), rules shop-op; ' + PD + ' E13 sec 3: "商店...沒有做"; never live', 'unknown: menu may open (client-placed NPC) but no purchase is ever verified'),
('eco.buyback', 'economy', 'Buyback', '買回', 'shop tab', 'unknown', 'buyback list', N, 'INFERRED', '-', 'empty'),
('eco.special_shop', 'economy', 'Special shops (scrip/token exchange, GC)', '特殊商店', 'talk', '766', 'SpecialShop event', N, 'INFERRED', '-', 'nothing'),
('eco.retainer', 'economy', 'Retainers (storage, ventures, selling)', '雇員', 'retainer bell', '766', 'RetainerInformation 693 etc.', N, 'REF', 'lobby DistRetainerInfo only', 'no retainers'),
('eco.market', 'economy', 'Market board', '市場布告板', 'board', 'RequestMarketBoardItems 136 B (REF)', '362/381/493/923', O, 'REF',
 'no other players; see docs/original-client-store.md adaptation if wanted', 'nothing / empty'),
('eco.guildleve', 'economy', 'Guildleves (理符, Lv10+)', '理符任務', 'levemete NPC', '766', 'leve events', N, 'INFERRED', '-', 'unavailable'),
('eco.gc', 'economy', 'Grand Company (Lv20 MSQ), seals, ranks', '大國防聯軍', 'MSQ', '766', 'events + currency', N, 'INFERRED', '-', 'blocks the MSQ at Lv20 (66216-66218)'),
# ---------------------------------------------------------------- travel
('travel.attune', 'travel', 'Aetheryte attunement and menu', '以太之光', 'click aetheryte', '766 Talk handler 0x5xxxx', 'EventStart, ACS 509, EventPlay scene 0', F, 'FRAME (OWNER)',
 EV + 'e14-t3-OWNER-bugB-before-aethernet-shard-34-menu-opened-scene0.png; e14-t1 ACS 509 (LOG); stuck: ' + EV + 'e14-t3-OWNER-bugB-before-after-aethernet-choice-no-warp-standing-at-shard.png',
 'menu opens and the shard is attuned, but in that owner session the character stopped moving afterwards (Bug B); the fix (792 release, aethernet travel) is not re-verified by a click'),
('travel.aethernet', 'travel', 'Aethernet (city shards)', '都市傳送網', 'aetheryte menu choice', '710 [4, dest]', 'EventFinish, then zone/ActorSetPos', T, 'FRAME+TESTAID',
 EV + 'e14-b2-TESTAID-aethernet-34-to-9-arrival-aetheryte-plaza-130.png; owner click before the fix got stuck (e14-t3)', 'fixed in code after the owner got stuck; the click path is not re-verified'),
('travel.teleport', 'travel', 'Teleport (map / teleport window)', '傳送', 'GeneralAction 7, map', 'CT 202, then 473 type 1 id 5, CT 204 cancel', 'ACS 203, PrepareZoning, InitZone, gil 835', T, 'LOG+TESTAID',
 'e15-a3 log (client 473 id 5 after ACS 203, arrival 141); ' + EV + 'e14-t4-TESTAID-teleport-server-commit-arrival-black-brush-aetheryte-141.png; e16-a4: teleport accepted=0', 'cast frame still missing; owner never pressed it'),
('travel.return', 'travel', 'Return', '返回', 'GeneralAction 8', '473 type 1 id 6', 'cast + zone', T, 'LOG+TESTAID', 'e15-a3 log; work/e16/live-batch-result-part1.md; e16-a4 "TRAVEL result return accepted=True" (live-batch-result-part1.md)', 'works only after a test-aid set-home'),
('travel.sethome', 'travel', 'Set home point', '設為返回點', 'aetheryte menu', '710 [1]', 'set-home', C, 'ENG+TESTAID', 'event_flow.py; e15-a3 `travel sethome` TESTAID', 'unverified by click'),
('travel.favourites', 'travel', 'Teleport favourites / fee display / tickets', '傳送', 'teleport window', 'CT 202 ticket flag', 'ACS 203', C, 'ENG', 'travel_packets.decode_teleport_query', 'fee shown; favourites unknown'),
('travel.ferry', 'travel', 'Airships / ferries / chocobo porter (city to city, Lv14 MSQ 66064 海都與森都)', '飛空艇 / 陸行鳥車', 'talk to attendant', '766', 'event + zone change', N, 'INFERRED',
 'no handler; Limsa 128/129 and Gridania 132/133 npcs files exist', 'MSQ 66064-66210 (Lv14) cannot move the player to Limsa/Gridania except by teleport'),
('travel.weather', 'travel', 'Weather', '天氣', 'automatic', '-', 'WeatherChange 233', N, 'STATIC', 'zone_c --weather fixed (2); 233 defined, never sent', 'fixed weather everywhere'),
('travel.time', 'travel', 'Eorzea time / day-night', '艾歐澤亞時間', 'automatic', '-', 'server timestamps', L, 'INFERRED-untested', '-', 'expected client-side'),
('travel.unserved_zones', 'travel', 'Territories the rules host serves', '-', 'zone change', '527', '-', C, 'STATIC',
 'data/original-client/npcs: 22 territories (128-156); TERRITORY_MAP 14 territories', 'travel to any other territory is refused (travel-refused lines in logs)'),
# ---------------------------------------------------------------- quests
('quest.talk', 'quests', 'Talk to an NPC (any)', '對話', 'click NPC', '766 Talk', 'EventStart, EventPlay*, EventFinish, 792', C, 'LOG+TESTAID',
 'e16-q1 `travel evtalk` (real Talk route, TESTAID): EventPlay 3, 710 x2; safety net start+finish; owner click never logged except the aetheryte', 'unverified for a human click on a quest NPC'),
('quest.accept', 'quests', 'Accept a quest', '接受任務', 'NPC talk', '766 -> 710', '718, 820', T, 'FRAME+TESTAID', EV + 'e13-n2-testaid-quest-accept-65881-tracker-talk-to-kokobigu.png', 'only via `questop accept` test aid'),
('quest.progress', 'quests', 'Quest progress (kill counters, talk steps)', '-', 'kills / talks', '-', '718', F, 'FRAME', EV + 'e13-q2-141-kill-credit-tracker-1of3-1of3-2of3.png (kills real; start by OF_TEST_TERRITORY)', 'works once accepted'),
('quest.complete', 'quests', 'Turn in and rewards', '報告', 'NPC talk', '766 -> 710', '419, 835, 488, 820', T, 'FRAME+TESTAID', EV + 'e13-q3-testaid-turnin-65881-reward-chat-npc-duplicates-offset1.5.png', 'only via test aid'),
('quest.reward_choice', 'quests', 'Optional reward choice', '選擇報酬', 'turn-in window', '710 (choice)', '-', N, 'INFERRED', '-', 'unknown'),
('quest.handover', 'quests', 'Hand over items', '交付道具', 'NPC trade window', '710/147 family (M2 unknown)', '-', C, 'ENG', 'OF_QUEST_ALLOW_HANDOVER default off; quests gated off (65839, 66155, 66207, 65856)', 'those quests are not offered'),
('quest.journal', 'quests', 'Journal', '日誌', 'MainCommand 4 / J', '-', '398, 503', C, 'LOG', 'packets sent at login (MEASURED); window never captured', 'unverified'),
('quest.cutscene', 'quests', 'Cutscenes inside quests', '過場動畫', 'quest events', '710', 'EventPlay flags (M1)', C, 'LOG+TESTAID', 'e16-m1 log (evscene 66130 4 0xC01 vs 0); frames not reviewed', 'unverified'),
('quest.battle', 'quests', 'Quest battles (e.g. 66086 大霸王樹下, 65856)', '任務戰鬥', 'NPC talk', '766', 'instanced InitZone + director', N, 'STATIC', 'scene_flow.py design only; rules have no quest-battle case (link_diff.json)', 'blocks MSQ at Lv4 (66086) and Lv9 (65856)'),
('quest.guild_join', 'quests', 'Class guild join dialogue (65719 如何加入咒術士行會)', '-', 'guild receptionist', '766', 'guild-join dialogue', N, 'STATIC', 'playable-blocked.json', 'cannot join the guild normally'),
('quest.markers', 'quests', 'Quest "!" markers and map markers', '-', 'automatic', '-', '398/503', F, 'FRAME', EV + 'e13-n1-no-server-npc-spawn-thm-guild-client-placed-npcs-quest-marker.png', 'client shows its own markers from the quest state'),
('quest.npc_gating', 'quests', 'Quest-gated NPCs appearing / disappearing', '-', 'quest progress', '-', 'NpcSpawn/DeleteActor', C, 'ENG', 'bridge_front._events_rules (spawn only; despawn gap noted)', 'NPCs that should vanish stay'),
('quest.abandon', 'quests', 'Abandon quest', '放棄任務', 'journal', 'CT (unknown)', '718 clear', N, 'INFERRED', '-', 'unknown'),
('quest.replay', 'quests', 'New Game+ quest replay', '昔日重現模式', 'MainCommand 88', 'CT 1980/1981 (REF)', '-', N, 'REF', '-', 'nothing'),
('quest.recommended', 'quests', 'Recommended content list', '推薦任務', 'MainCommand 31', '-', 'quest state', L, 'INFERRED-untested', '-', 'derived from quest state (untested)'),
# ---------------------------------------------------------------- duties
('duty.finder', 'duties', 'Duty Finder (register, pop, commence)', '任務搜尋器', 'MainCommand 33', 'QueueDuties 40 B (REF), CT unknown', 'CFNotify 388 + director', N, 'REF',
 'duty_flow.py marks register/commence UNKNOWN', 'window opens, registration does nothing'),
('duty.support', 'duties', 'Duty Support with NPC party (the intended single-player route)', '劇情輔助器', 'MainCommand 91', 'CT 2653/2654 (REF)', 'DawnContent list + CFNotify', C, 'ENG+TESTAID',
 'OF_DUTY default off; /say `duty start 4` TEST AID only; never run live', 'Sastasha (Lv15 MSQ 65781) cannot be entered'),
('duty.trust', 'duties', 'Trust', '親信戰友', 'MainCommand 82', 'CT 2651 (REF)', '-', N, 'REF', '-', 'nothing'),
('duty.instance', 'duties', 'Instance: director, doors, bosses, objectives, timer, coffers, leave', '副本', 'inside duty', 'CT 801/808/819 (REF)', 'director 0x8003, EObj state, 388', N, 'STATIC',
 'duty_flow.py: 8+ steps UNKNOWN; ' + PD + ' E16 sec 7', 'no mechanics; only test aids advance'),
('duty.sizes', 'duties', 'Party size 4 / 8 / 24 with NPC fill', '-', 'duty entry', '-', 'PartyList (8) / alliance list (24 unknown)', C, 'ENG', 'ClientDuties.cs: 4 and 8 composed, 24 refused', '24-player MSQ duties (e.g. Praetorium-class) impossible'),
('duty.guildhest', 'duties', 'Guildhests', '行會令', 'duty finder', 'QueueDuties', '-', N, 'INFERRED', '-', 'unavailable'),
('duty.novice', 'duties', 'Hall of the Novice', '初學者學堂', 'MainCommand 70', 'CT 2050 (REF)', '-', N, 'REF', '-', 'nothing'),
('duty.raidfinder', 'duties', 'Raid finder / special dungeons (deep dungeon, variant)', '大型任務搜尋器 / 特殊迷宮探索器', 'MainCommand 72/94', '-', '-', N, 'INFERRED', '-', 'nothing'),
# ---------------------------------------------------------------- social (single player)
('social.say', 'social (single player)', '/say and chat input', '/say', 'chat box', '674 SendChatMessage (1056 B; one packet e14-t3)', 'chat echo (INFERRED)', C, 'LOG',
 'bridge_front C_CHAT: only the command words recruit/disband/auto/engage/goto are acted on', 'commands work in code; whether the own line is echoed into the log is unverified'),
('social.channels', 'social (single player)', 'Other chat channels (/tell /party /shout /yell /linkshell /cwlinkshell /fc /echo)', '-', 'chat', '674', '-', O, 'INFERRED',
 'single player (AGENTS.md 2026-12-04)', 'no listener; /echo is client-local'),
('social.emote', 'social (single player)', 'Emotes (動作) incl. quest emote targets', '情感動作', 'MainCommand 17 / /bow etc.', 'CT 500 Emote (REF), never seen; 994 Emote? event (INFERRED) answered by the safety net',
 'ActorControl emote echo (REF)', N, 'REF+INFERRED', 'no CT 500 in 38,600 IPCs', 'probably no animation (needs a server echo, REF); quest emote steps impossible'),
('social.recruit', 'social (single player)', 'Recruit / disband NPC companions', '-', '/say recruit pld sch nin, play-control.txt', '674', 'NpcSpawn + PartyList', F, 'FRAME',
 'e16-p1 frames (live-batch-result-part1.md: SPAWN ally=3, PARTY=4); ' + EV + 'e9d-TESTAID-brd-down-0-whm-raise-castbar-revived-311-partylist-frames82-90.png', 'works by chat command; no in-game window'),
('social.party_menu', 'social (single player)', 'Party menu: leave, disband, kick, leader, sort', '小隊隊員', 'MainCommand 12', 'PartyLeave/PartyDisband 8 B (REF)', '-', N, 'REF', '-', 'menu actions do nothing'),
('social.lists', 'social (single player)', 'Friends, blacklist, mute list, contact list, player search, linkshells, CWLS, FC, fellowships, PvP team', '好友名單 etc.', 'MainCommand 13-15/27/28/74/78/80/85/86/96/97',
 'list requests', 'empty lists', O, 'LOG', 'login requests answered empty (login.login_lists)', 'empty windows (correct for single player)'),
('social.party_tools', 'social (single player)', 'Ready check, countdown, target/field markers, party finder', '準備確認 / 戰鬥開始倒數 / 目標標記 / 場地標記 / 隊員招募', 'MainCommand 18/57/58/59/73/79',
 'CT 313/317/318 (REF)', 'marker packets 969/586', N, 'REF', '-', 'markers do nothing; with an NPC party markers could steer allies (design choice)'),
('social.minion', 'social (single player)', 'Minions', '寵物一覽', 'MainCommand 62, GeneralAction 10', 'CT 102/103 (REF)', 'minion spawn + PlayerSetup minion bits', N, 'REF', '-', 'no minions'),
('social.chocobo', 'social (single player)', 'Companion chocobo (buddy)', '搭檔', 'MainCommand 42', 'CT 1700 (REF)', 'buddy spawn', N, 'REF', '-', 'no chocobo companion'),
('social.examine', 'social (single player)', 'Examine', '查看', 'context menu', 'CT 300 (REF)', 'Examine 746', N, 'REF', '-', 'nothing'),
('social.trade_duel', 'social (single player)', 'Trade, duel, invite', '-', 'context menu', 'Trade 16 B / CT 2200 (REF)', '-', O, 'INFERRED', 'single player', 'nothing'),
# ---------------------------------------------------------------- collections
('coll.mount_guide', 'collections', 'Mount guide, minion guide, fashion accessories, facewear', '坐騎一覽 / 寵物一覽 / 時尚配件 / 臉部配件', 'MainCommand 61/62/89/95', '-', 'PlayerSetup unlock bitmasks', N, 'INFERRED', 'zone_c.p_player_setup fills none of these', 'all empty'),
('coll.achievements', 'collections', 'Achievements', '成就', 'MainCommand 6', 'CT 1002/1011 at login (no REF name; candidates)', 'achievement list', N, 'LOG+INFERRED', 'CT 1002 x125, 1011 x256 unanswered', 'empty / never progresses'),
('coll.logs', 'collections', 'Sightseeing log, fishing log, fish guide, gathering log, crafting log, challenge log, FATE progress', '探索筆記 / 釣魚筆記 / 採集筆記 / 製作筆記 / 挑戰筆記 / F.A.T.E.完成度', 'MainCommand 7/9/29/41/60/64/84', '-', 'log state', N, 'INFERRED', '-', 'empty'),
('coll.orchestrion', 'collections', 'Orchestrion', '管弦樂琴樂譜集', 'MainCommand 69', '-', 'unlock bits', N, 'INFERRED', '-', 'empty'),
('coll.goldsaucer', 'collections', 'Gold Saucer, Triple Triad, chocobo racing, Mahjong', '金碟遊樂園', 'MainCommand 65', 'CT 815/1850/2550 (REF)', '-', N, 'REF', '-', 'nothing'),
('coll.bluemage', 'collections', 'Blue magic spellbook', '青魔法書', 'MainCommand 81', '-', 'learned spells', N, 'INFERRED', '-', 'empty'),
('coll.playtime', 'collections', 'Playtime', '/playtime', 'command', 'RequestPlaytime 8 B (REF)', 'Playtime 273', N, 'REF', '-', 'no answer'),
# ---------------------------------------------------------------- crafting / gathering / housing / pvp / seasonal / system
('craft.craft', 'crafting/gathering', 'Crafting (DoH)', '製作', 'crafting log', 'CT 700 (REF)', 'crafting packets', N, 'REF', '-', 'cannot craft'),
('craft.gather', 'crafting/gathering', 'Gathering and fishing (DoL)', '採集 / 釣魚', 'gathering point', 'CT 701/706 (REF)', 'gathering packets', N, 'REF', '-', 'cannot gather'),
('craft.treasure', 'crafting/gathering', 'Treasure maps: decipher and dig', '解讀 / 挖掘', 'GeneralAction 19/20', '473 type 1 id 1694/1695', 'map + coffer', N, 'INFERRED', '-', 'nothing'),
('housing.all', 'housing', 'Housing (wards, apartments, furniture)', '房屋', 'MainCommand 44', 'CT 1107-1150 (REF)', 'housing packets', N, 'REF', 'low priority for the story route', 'nothing'),
('pvp.all', 'PvP', 'PvP (profile, actions, matches)', 'PvP資料', 'MainCommand 56', 'CT 1950 (REF)', '-', O, 'INFERRED', 'no human opponents (AGENTS.md 2026-12-04)', 'nothing'),
('seasonal.all', 'seasonal', 'Seasonal events (moogle treasure trove, festivals)', '季節活動', 'NPCs', '766', 'event NPCs/quests', N, 'INFERRED', '-', 'none'),
('sys.config', 'system', 'System / character / HUD / keybind / macro / hotbar settings', '系統設定 / 角色設定 / 介面設定 / 鍵位設定 / 巨集管理', 'MainCommand 19-22/34/45-55/63/71/83',
 'op 247 (632 B, after first zone change, 7 runs) is a candidate config upload', '-', L, 'STATIC+INFERRED', PD + ' E9 safety log (userdata copy unchanged); op 247 unanswered', 'settings saved client-side; any server-side character config is lost (INFERRED)'),
('sys.web', 'system', 'Official site, information center, license, privacy policy', '官方網站 / 資訊中心 / 許可證 / 隱私政策', 'MainCommand 32/37/68/90', '-', '-', O, 'INFERRED',
 'route rule: never connect to official servers; net guard blocks non-loopback', 'license/privacy are client text; web links must stay blocked'),
]

# ---------------------------------------------------------------- MainCommand and GeneralAction mapping (1:1 with the TC rows)
MC_MAP = {1: 'combat.weapon', 2: 'char.window', 3: 'combat.thm_actions', 4: 'quest.journal', 5: 'hud.timers', 6: 'coll.achievements', 7: 'coll.logs', 8: 'combat.huntinglog',
          9: 'coll.logs', 10: 'inv.display', 11: 'inv.display', 12: 'social.party_menu', 13: 'social.lists', 14: 'social.lists', 15: 'social.lists', 16: 'hud.minimap',
          17: 'social.emote', 18: 'social.party_tools', 19: 'sys.config', 20: 'sys.config', 21: 'sys.config', 22: 'sys.config', 23: 'login.logout', 24: 'login.logout',
          25: 'inv.display', 27: 'social.lists', 28: 'social.lists', 29: 'coll.logs', 30: 'login.howto', 31: 'quest.recommended', 32: 'sys.web', 33: 'duty.finder',
          34: 'sys.config', 35: 'travel.teleport', 36: 'travel.return', 37: 'sys.web', 38: 'sys.config', 39: 'social.lists', 40: 'sys.config', 41: 'coll.logs', 42: 'social.chocobo',
          43: 'duty.support', 44: 'housing.all', 45: 'sys.config', 46: 'sys.config', 47: 'sys.config', 48: 'sys.config', 49: 'sys.config', 50: 'sys.config', 51: 'sys.config',
          52: 'sys.config', 53: 'sys.config', 54: 'sys.config', 55: 'sys.config', 56: 'pvp.all', 57: 'social.party_tools', 58: 'social.party_tools', 59: 'social.party_tools',
          60: 'coll.logs', 61: 'coll.mount_guide', 62: 'social.minion', 63: 'sys.config', 64: 'coll.logs', 65: 'coll.goldsaucer', 66: 'inv.display', 67: 'move.fly',
          68: 'sys.web', 69: 'coll.orchestrion', 70: 'duty.novice', 71: 'sys.config', 72: 'duty.raidfinder', 73: 'social.party_tools', 74: 'social.lists', 75: 'move.mount_speed',
          76: 'quest.cutscene', 77: 'inv.saddlebag', 78: 'social.lists', 79: 'social.party_tools', 80: 'social.lists', 81: 'coll.bluemage', 82: 'duty.trust', 83: 'sys.config',
          84: 'coll.logs', 85: 'social.lists', 86: 'social.lists', 87: 'inv.display', 88: 'quest.replay', 89: 'coll.mount_guide', 90: 'sys.web', 91: 'duty.support',
          92: 'char.plate', 93: 'char.plate', 94: 'duty.raidfinder', 95: 'coll.mount_guide', 96: 'social.lists', 97: 'social.lists'}
MC_NOTE = {3: 'window is client-local; the actions it lists are covered by combat.* rows', 38: 'menu group header', 39: 'menu group header', 40: 'menu group header',
           76: 'Duty recorder / quest log replay: no handler (mapped to the cutscene row only for its event packets)'}
GA_MAP = {1: 'combat.autoattack', 2: 'move.jump', 3: 'combat.limitbreak', 4: 'move.sprint', 5: 'char.materia', 6: 'char.repair', 7: 'travel.teleport', 8: 'travel.return',
          9: 'move.mount_ground', 10: 'social.minion', 12: 'char.materia', 13: 'char.materia', 14: 'char.materia', 15: 'char.glamour', 16: 'combat.targeting', 17: 'combat.targeting',
          18: 'ga.putdown', 19: 'craft.treasure', 20: 'craft.treasure', 21: 'char.materia', 22: 'char.glamour', 23: 'move.mount_ground', 24: 'move.fly', 25: 'char.glamour',
          26: 'duty.instance', 27: 'duty.instance', 28: 'coll.mount_guide', 29: 'sys.config', 30: 'sys.config', 31: 'duty.support', 32: 'duty.support', 33: 'duty.support',
          34: 'duty.support', 35: 'duty.support', 36: 'social.party_tools', 37: 'social.party_tools', 38: 'social.party_tools', 39: 'social.party_tools', 40: 'social.party_tools',
          41: 'social.party_tools', 42: 'social.party_tools'}
ROWS.append(('hud.timers', 'HUD', 'Timers window (leve allowances, tribe dailies, weekly resets)', '任務情報', 'MainCommand 5 / /timers', '-', 'timer/allowance data', N, 'INFERRED', 'TC MainCommand 5 description; no builder', 'window shows nothing useful'))
ROWS.append(('ga.putdown', 'combat', 'Put down a carried object (duty/quest gimmick)', '放置', 'GeneralAction 18', 'unknown', 'gimmick state', N, 'INFERRED', '-', 'nothing'))

KEYS = {r[0]: r for r in ROWS}
assert len(KEYS) == len(ROWS), 'duplicate keys'
for d in (MC_MAP, GA_MAP):
    for k, v in d.items():
        assert v in KEYS, (k, v)
named_mc = {int(k) for k, r in SH['MainCommand'].items() if r.get('Name')}
named_ga = {int(k) for k, r in SH['GeneralAction'].items() if r.get('Name')}
missing = (named_mc - set(MC_MAP), named_ga - set(GA_MAP))
assert not missing[0] and not missing[1], missing

def rowdict(r):
    k, area, fn, tc, trig, sends, push, st, tier, ev, cons = r
    return dict(key=k, area=area, function=fn, tc_name=tc, trigger=trig, client_sends=sends, server_must_push=push, status=st, tier=tier, evidence=ev, consequence_today=cons)

functions = [rowdict(r) for r in ROWS]
# A menu row inherits a works-* status only when the cited frame shows that window or command; otherwise the override below caps it.
MC_OVERRIDE = {3: (L, 'INFERRED-untested', 'actions window is client-local; no frame of the window itself'),
               10: (C, 'LOG', 'bag container contents are sent (ItemInfo); no reviewed frame of the 物品 window itself (owner frame shows the armoury)'),
               11: (C, 'STATIC', 'key-item container 2004 is in the login batch; window never captured'),
               16: (L, 'INFERRED-untested', 'map window is client-local; frames show the minimap and the discovery line only'),
               66: (C, 'STATIC', 'gil shows on the HUD (frame); the currency window itself was never captured'),
               87: (C, 'STATIC', 'key items window never captured')}
GA_OVERRIDE = {9: (N, 'INFERRED', 'random mount picks from owned mounts; mount unlock bits are never sent (move.mount_unlock)'),
               23: (T, 'FRAME+TESTAID', 'dismount: ' + EV + 'e14-t1-TESTAID-dismount-ac930-acs915-mount-gone.png')}
mc_rows = []
for k in sorted(named_mc):
    r = SH['MainCommand'][str(k)]
    fn = KEYS[MC_MAP[k]]
    st, tier, note = MC_OVERRIDE.get(k, (fn[7], fn[8], MC_NOTE.get(k, '')))
    mc_rows.append(dict(id=k, name=r['Name'], category=SH['MainCommandCategory'].get(str(r.get('MainCommandCategory', 0)), {}).get('Name', ''),
                        maps_to=MC_MAP[k], status=st, tier=tier, note=note))
ga_rows = []
for k in sorted(named_ga):
    r = SH['GeneralAction'][str(k)]
    fn = KEYS[GA_MAP[k]]
    st, tier, note = GA_OVERRIDE.get(k, (fn[7], fn[8], ''))
    ga_rows.append(dict(id=k, name=r['Name'], action=r.get('Action', 0), unlock_link=r.get('UnlockLink', 0), maps_to=GA_MAP[k], status=st, tier=tier, note=note))

# ---------------------------------------------------------------- tc_name provenance: a name counts as TC only when every ' / ' part is a row name in a local sheet
SHEET_NAMES = set()
for n in ('MainCommand', 'GeneralAction', 'MainCommandCategory'):
    SHEET_NAMES |= {v.get('Name') for v in SH[n].values() if v.get('Name')}
SHEET_NAMES |= {v.get('Column0') for v in SH['Emote'].values() if v.get('Column0')}
SHEET_NAMES |= {v.get('Command') for v in SH['TextCommand'].values() if v.get('Command')}
for extra in ('ActionCategory', 'ClassJob', 'Mount'):
    SHEET_NAMES |= {v.get('Name') for v in J('sheets/%s.json' % extra)['rows'].values() if v.get('Name')}
SHEET_NAMES |= {'World', '元素量譜'}    # World = sheet name; 元素量譜 = TC LogMessage text quoted in the play doc (E7)
for f in functions:
    parts = [p.strip() for p in re.split(r'\s*/\s*(?=[^\s/])', f['tc_name']) if p.strip() and p.strip() not in ('-',)]
    if parts and all(p in SHEET_NAMES for p in parts):
        f['tc_name_source'] = 'TC sheet (MainCommand/GeneralAction/Emote/TextCommand/ActionCategory/ClassJob/Mount, verbatim)'
    elif not parts:
        f['tc_name_source'] = 'no TC name'
    else:
        f['label_unverified'] = f['tc_name']; f['tc_name'] = ''
        f['tc_name_source'] = 'unverified: audit label kept in label_unverified, not read from a sheet'

# ---------------------------------------------------------------- text commands: explicit command -> function map; a typed command never inherits works-*
TC_CMD = {'/character': 'char.window', '/journal': 'quest.journal', '/map': 'hud.minimap', '/achievements': 'coll.achievements', '/huntinglog': 'combat.huntinglog',
          '/craftinglog': 'coll.logs', '/gatheringlog': 'coll.logs', '/fishinglog': 'coll.logs', '/fishguide': 'coll.logs', '/sightseeinglog': 'coll.logs', '/challengelog': 'coll.logs',
          '/orchestrion': 'coll.orchestrion', '/mountguide': 'coll.mount_guide', '/minionguide': 'social.minion', '/title': 'char.title', '/recommended': 'quest.recommended',
          '/playguide': 'login.howto', '/beginner': 'login.howto', '/activehelp': 'login.howto', '/goldsaucer': 'coll.goldsaucer', '/bluespellbook': 'coll.bluemage',
          '/portrait': 'char.plate', '/adventurerplate': 'char.plate', '/pvpprofile': 'pvp.all', '/playtime': 'coll.playtime', '/emotelist': 'social.emote',
          '/actionlist': 'combat.thm_actions', '/companion': 'social.chocobo', '/minion': 'social.minion', '/housing': 'housing.all', '/examineself': 'social.examine',
          '/collection': 'coll.mount_guide', '/inventory': 'inv.display', '/armourychest': 'inv.display', '/keyitem': 'inv.display', '/currency': 'inv.display',
          '/saddlebag': 'inv.saddlebag', '/itemsort': 'inv.sort', '/gearset': 'char.gearset', '//setGearset': 'char.gearset', '/handover': 'quest.handover',
          '/action': 'combat.thm_actions', '/generalaction': 'combat.thm_actions', '/pvpaction': 'pvp.all', '/addpvpaction': 'pvp.all', '/blueaction': 'coll.bluemage',
          '/additionalaction': 'coll.bluemage', '/petaction': 'combat.other_jobs', '/companionaction': 'social.chocobo', '/teleport': 'travel.teleport', '/return': 'travel.return',
          '/mount': 'move.mount_ground', '/ridepillion': 'move.pillion', '/mountspeed': 'move.mount_speed', '/aethercurrent': 'move.fly', '/draw': 'combat.weapon',
          '/sheathe': 'combat.weapon', '/battlemode': 'combat.weapon', '/levelsync': 'combat.levelsync', '/dutyfinder': 'duty.finder', '/raidfinder': 'duty.raidfinder',
          '/logout': 'login.logout', '/shutdown': 'login.logout', '/say': 'social.say', '/automove': 'move.autorun', '/emote': 'social.emote', '/trade': 'social.trade_duel',
          '/check': 'social.examine', '/meldrequest': 'char.materia', '/dice': 'social.channels', '/random': 'social.channels', '/timers': 'hud.timers'}
TYPED_CAP = {F: C, T: C}       # nobody ever typed these commands in a logged run (only one 674 chat packet exists), so works-* is not inherited

# ---------------------------------------------------------------- emotes and text commands, grouped by mechanism
emotes = SH['Emote']; ecat = {k: v.get('Name') for k, v in SH['EmoteCategory'].items()}
named_em = {int(k): v for k, v in emotes.items() if v.get('Column0')}
em_tc = {v.get('Column2') for v in named_em.values() if v.get('Column2')}   # Column2 = TextCommand row (/bow 406 = Emote 5 Column2 406, checked 2026-12-07)
tcs = SH['TextCommand']
GROUPS = [
    ('chat', r'^/(say|s|tell|t|party|p|shout|sh|yell|y|linkshell\d?|cwlinkshell\d?|fc|freecompany|alliance|a|echo|e|reply|r|beginner\w*|novice\w*)$', 'social.channels'),
    ('targeting', r'^/(target\w*|assist|focustarget|lockon|nexttarget|previoustarget|battletarget|autotarget\w*|facetarget|autofacetarget|autolockon|targetring|targetline)$', 'combat.targeting'),
    ('actions', r'^/(action|ac|generalaction|gaction|pvpaction|blueaction|petaction|companionaction|additionalaction|addpvpaction)$', 'combat.thm_actions'),
    ('travel/mount', r'^/(teleport|tport|return|mount|mountbgm|ridepillion|mountspeed|aethercurrent)$', 'travel.teleport'),
    ('weapon', r'^/(draw|sheathe|battlemode|autosheathe|battlestance)$', 'combat.weapon'),
    ('inventory/gear', r'^/(inventory|armourychest|itemsort|gearset|handover|keyitem|saddlebag|currency|itemsearch|setgearset|facewear\w*|fashion\w*|visor|displayhead|displayarms|spectacles)$', 'inv.display'),
    ('party/markers', r'^/(invite|leave|kick|leader|join|decline|partycmd|partysort|readycheck|countdown|marking|waymark|enemysign|partyfinder|recordready|ready|notready)$', 'social.party_tools'),
    ('duty', r'^/(dutyfinder|raidfinder|instance|content|levelsync|eureka)$', 'duty.finder'),
    ('windows', r'^/(character|journal|map|achievements|huntinglog|craftinglog|gatheringlog|fishinglog|fishguide|sightseeinglog|orchestrion|mountguide|minionguide|challengelog|title|timers|recommended|playguide|beginner|collection|goldsaucer|bluespellbook|portrait|adventurerplate|pvpprofile|playtime|emotelist|actionlist|companion|minion|housing|friendlist|blacklist|mutelist|contactlist|search|searchcomment|freecompanycmd|linkshellcmd|cwlinkshellcmd|fellowship|fellowshipfinder|pvpteam|pvpteamcmd|termfilter|examineself)$', 'char.window'),
    ('config/ui', r'^/(hud\w*|uireset|uiscale|keybind|systemconfig|characterconfig|bgm|mastervolume|soundeffects\w*|systemsounds\w*|ambientsounds|voice|performsounds|nameplatedisp|logcolor|chatlog|clearlog|cleartellhistory|hotbar|crosshotbar\w*|pvphotbar|pvpcrosshotbar|macro\w*|recast\w*|actionerror|jobhudmode|graphicpresets|colorfiltering|visualalerts|idlingcamera|tiltcamera|groundclick|battleeffect|quickchat|alarm|statusoff|returnerstatusoff|away|busy|lookingforparty|lookingformeld|roleplaying|alert|wait|egiglamour|petsize|petmirage|bahamutsize|throw|photograph|record|grouppose|gpose)$', 'sys.config'),
    ('system', r'^/(logout|shutdown|officialsite|patchnote|newgame\+|\?|//\w+)$', 'login.logout'),
]
tc_rows = []; gcount = collections.Counter()
for k, r in tcs.items():
    cmd = (r.get('Command') or '').strip()
    if not cmd: continue
    grp, key = 'other', None
    if int(k) in em_tc or k in {str(x) for x in em_tc}:
        grp, key = 'emote', 'social.emote'
    else:
        for g, pat, kk in GROUPS:
            if re.match(pat, cmd): grp, key = g, kk; break
    if grp == 'other':
        key = None
    if cmd in TC_CMD:
        key = TC_CMD[cmd]
    elif grp in ('windows', 'inventory/gear', 'actions', 'travel/mount', 'system', 'duty', 'weapon'):
        key = None          # group default is not trusted for these: listed as unmapped
    gcount[grp] += 1
    st = KEYS[key][7] if key else 'unmapped (see group)'
    tc_rows.append(dict(id=int(k), command=cmd, alias=r.get('Alias', ''), group=grp, maps_to=key,
                        status=TYPED_CAP.get(st, st) if key else st,
                        note='typed-command path never exercised; capped from %s' % st if st in TYPED_CAP else ''))

# ---------------------------------------------------------------- counts and outputs
cnt = collections.Counter(f['status'] for f in functions)
by_area = collections.defaultdict(collections.Counter)
for f in functions: by_area[f['area']][f['status']] += 1
mc_cnt = collections.Counter(r['status'] for r in mc_rows); ga_cnt = collections.Counter(r['status'] for r in ga_rows)
out = dict(generated=time.strftime('%Y-%m-%d %H:%M:%S'), method='work/lane-audit/build_coverage.py (see header); source stamps in link_diff.json',
           status_vocabulary=[F, T, R, C, N, L, O],
           counts=dict(functions=dict(cnt), main_command_rows=dict(mc_cnt), general_action_rows=dict(ga_cnt), text_command_groups=dict(gcount),
                       emotes_named=len(named_em)),
           functions=functions, main_command=mc_rows, general_action=ga_rows,
           emotes=dict(status=KEYS['social.emote'][7], count=len(named_em), by_category={ecat.get(str(c), str(c)) or str(c): n for c, n in collections.Counter(v.get('Column15') for v in named_em.values()).items()},
                       note='Emote sheet read without schema (19 vs 25 columns); Column0 = name, Column2 = TextCommand row (checked: /bow 406), Column15 = EmoteCategory (INFERRED)'),
           text_commands=tc_rows, link_diff={k: LINK[k] for k in ('front_to_rules_not_in_rules_switch', 'rules_emit_without_front_handler', 'sources')})
json.dump(out, open(os.path.join(H, 'coverage.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

def esc(s): return str(s).replace('|', '/').replace('\n', ' ')
md = ['# Original client: player-facing function coverage (TC 7.3 client vs our server)', '',
      'Generated %s by `work/lane-audit/build_coverage.py` from local TC sheets (`sheets/`, read-only), the log miner (`log_mine.json`) and a hand-kept status map. Offline audit: no game launch, no input, no network.' % out['generated'], '',
      '**Read first.** The log base is thin: every logged run (see `log_mine.json` runs) was agent-started, no-input or test-aid; the only `play-*` log (play-1796526565) predates the item and event lanes and its author is disputed (features audit: agent E4 run; play doc E14 sec 6: record of the owner); owner input is only *inferred* in e14-t2 and e14-t3. "Absent from the logs" therefore never means "fine". Statuses judge the **owner\'s default path** (`Play-Original.ps1`: `--client-replies on --howto-seen 1 --e3-load all`, no `OF_*` switches): code behind a default-off switch is `code-only-never-run`. Source is moving (E18 Sprint / world name, lane-gauges): hashes and mtimes of the audited files are in `link_diff.json`.', '',
      'Status vocabulary: `%s`. `run-live-log-only` is an extra status added by this audit: the path ran in a live run (log lines) but no frame was reviewed. MainCommand/GeneralAction/text-command counts are *mapped* counts (each row points at a function row; a works-* status is only kept where the cited frame shows that window or command, and typed commands never inherit works-*). Tiers: FRAME, LOG, TESTAID, ENG, STATIC, REF (pinned Kawari, untrusted), INFERRED, OWNER (input inferred to be the owner\'s).' % '`, `'.join(out['status_vocabulary']), '',
      '## Counts', '', '| status | functions (headline) | MainCommand rows (mapped) | GeneralAction rows (mapped) |', '|---|---|---|---|']
for s in out['status_vocabulary']:
    md.append('| %s | %d | %d | %d |' % (s, cnt.get(s, 0), mc_cnt.get(s, 0), ga_cnt.get(s, 0)))
md.append('| total | %d | %d | %d |' % (len(functions), len(mc_rows), len(ga_rows)))
md += ['', 'Emotes: %d named rows, all `%s` (no CT 500 ever answered). Text commands: %d rows grouped as %s.' % (len(named_em), KEYS['social.emote'][7], len(tc_rows), dict(gcount)), '']
md += ['Per area:', '', '| area | ' + ' | '.join(out['status_vocabulary']) + ' |', '|---|' + '---|' * len(out['status_vocabulary'])]
for a in dict.fromkeys(f['area'] for f in functions):
    md.append('| %s | ' % a + ' | '.join(str(by_area[a].get(s, 0)) for s in out['status_vocabulary']) + ' |')
md += ['', '## Functions by area', '']
for a in dict.fromkeys(f['area'] for f in functions):
    md += ['### ' + a, '', '| key | function (TC name) | trigger | client sends | server must push | status | tier | evidence | consequence today |', '|---|---|---|---|---|---|---|---|---|']
    for f in functions:
        if f['area'] == a:
            md.append('| %s |' % f['key'] + ' | '.join(esc(x) for x in ('%s (%s)' % (f['function'], f['tc_name']), f['trigger'], f['client_sends'], f['server_must_push'], '**%s**' % f['status'], f['tier'], f['evidence'], f['consequence_today'])) + ' |')
    md.append('')
md += ['## MainCommand (every named TC row; the menu)', '', '| id | TC name | category | maps to | status | note |', '|---|---|---|---|---|---|']
for r in mc_rows: md.append('| %d | %s | %s | %s | %s | %s |' % (r['id'], esc(r['name']), esc(r['category']), r['maps_to'], r['status'], esc(r['note'])))
md += ['', '## GeneralAction (every named TC row)', '', '| id | TC name | Action | UnlockLink | maps to | status |', '|---|---|---|---|---|---|']
for r in ga_rows: md.append('| %d | %s | %s | %s | %s | %s |' % (r['id'], esc(r['name']), r['action'], r['unlock_link'], r['maps_to'], r['status']))
md += ['', '## Text commands (TextCommand sheet, grouped by mechanism)', '']
for g in sorted(gcount, key=lambda x: -gcount[x]):
    cmds = [r['command'] for r in tc_rows if r['group'] == g]
    st = {r['status'] for r in tc_rows if r['group'] == g}
    md.append('- **%s** (%d, status %s): %s' % (g, len(cmds), '/'.join(sorted(st)), ' '.join(sorted(cmds)[:80]) + (' ...' if len(cmds) > 80 else '')))
md += ['', '`other` = not matched by a group rule (mostly emote aliases not linked through Emote Column10, or rare tools); review before implementing.', '',
       '## Front <-> rules silent drops (link_diff.py)', '',
       '- front sends with no rules `case`: %s (`zone`/`travel-result` are rules->front shapes built in travel_flow.py, false positives; `quest-battle` is a design-only message in scene_flow.py with no rules case: a real drop if that path is enabled).' % LINK['front_to_rules_not_in_rules_switch'],
       '- rules types with no front `r_*` handler: %s (mostly self-test JSON the host builds for itself; `select-failed` is consumed by `Link.select_error`).' % LINK['rules_emit_without_front_handler'], '']
open(os.path.join(H, 'coverage.md'), 'w', encoding='utf-8').write('\n'.join(md) + '\n')
print('functions', len(functions), dict(cnt)); print('MainCommand', len(mc_rows), dict(mc_cnt)); print('GeneralAction', len(ga_rows), dict(ga_cnt)); print('textcmd', dict(gcount), 'emotes', len(named_em))

# ---- guard: every works-* / run-live row must carry at least one evidence pointer that resolves to an existing file
import glob as _g
_R = 'D:/Download/remake/'
for _f in functions:
    if _f['status'] in ('works-with-frame-evidence', 'works-by-test-aid-only', 'run-live-log-only'):
        _ps = [x.rstrip('.,;)') for x in re.findall(r'(?:evidence|work|docs|logs)/[\w\-./]+', _f['evidence'])]
        _ok = any(os.path.exists(c) or _g.glob(c + '*') for x in _ps for c in (_R + x, _R + 'work/original-client-run/' + x))
        assert _ok, ('no resolvable evidence pointer', _f['key'], _f['evidence'][:120])
print('evidence pointer guard ok')
