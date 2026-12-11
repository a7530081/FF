# Original client: player-facing function coverage (TC 7.3 client vs our server)

Generated 2026-12-07 20:43:22 by `work/lane-audit/build_coverage.py` from local TC sheets (`sheets/`, read-only), the log miner (`log_mine.json`) and a hand-kept status map. Offline audit: no game launch, no input, no network.

**Read first.** The log base is thin: every logged run (see `log_mine.json` runs) was agent-started, no-input or test-aid; the only `play-*` log (play-1796526565) predates the item and event lanes and its author is disputed (features audit: agent E4 run; play doc E14 sec 6: record of the owner); owner input is only *inferred* in e14-t2 and e14-t3. "Absent from the logs" therefore never means "fine". Statuses judge the **owner's default path** (`Play-Original.ps1`: `--client-replies on --howto-seen 1 --e3-load all`, no `OF_*` switches): code behind a default-off switch is `code-only-never-run`. Source is moving (E18 Sprint / world name, lane-gauges): hashes and mtimes of the audited files are in `link_diff.json`.

Status vocabulary: `works-with-frame-evidence`, `works-by-test-aid-only`, `run-live-log-only`, `code-only-never-run`, `not-handled`, `client-local-no-server-needed`, `out-of-scope-single-player`. `run-live-log-only` is an extra status added by this audit: the path ran in a live run (log lines) but no frame was reviewed. MainCommand/GeneralAction/text-command counts are *mapped* counts (each row points at a function row; a works-* status is only kept where the cited frame shows that window or command, and typed commands never inherit works-*). Tiers: FRAME, LOG, TESTAID, ENG, STATIC, REF (pinned Kawari, untrusted), INFERRED, OWNER (input inferred to be the owner's).

## Counts

| status | functions (headline) | MainCommand rows (mapped) | GeneralAction rows (mapped) |
|---|---|---|---|
| works-with-frame-evidence | 31 | 2 | 0 |
| works-by-test-aid-only | 8 | 2 | 3 |
| run-live-log-only | 2 | 0 | 0 |
| code-only-never-run | 22 | 9 | 8 |
| not-handled | 65 | 41 | 27 |
| client-local-no-server-needed | 5 | 23 | 3 |
| out-of-scope-single-player | 7 | 18 | 0 |
| total | 140 | 95 | 41 |

Emotes: 278 named rows, all `not-handled` (no CT 500 ever answered). Text commands: 510 rows grouped as {'config/ui': 62, 'party/markers': 16, 'windows': 44, 'inventory/gear': 14, 'other': 27, 'chat': 32, 'system': 6, 'travel/mount': 7, 'targeting': 20, 'duty': 4, 'actions': 8, 'weapon': 2, 'emote': 268}.

Per area:

| area | works-with-frame-evidence | works-by-test-aid-only | run-live-log-only | code-only-never-run | not-handled | client-local-no-server-needed | out-of-scope-single-player |
|---|---|---|---|---|---|---|---|
| login/character | 4 | 0 | 1 | 1 | 3 | 0 | 1 |
| HUD | 11 | 1 | 0 | 1 | 3 | 0 | 0 |
| movement | 1 | 2 | 0 | 5 | 3 | 2 | 0 |
| combat | 5 | 0 | 1 | 1 | 9 | 0 | 0 |
| character | 3 | 0 | 0 | 1 | 8 | 0 | 0 |
| inventory | 3 | 0 | 0 | 1 | 3 | 0 | 0 |
| economy | 0 | 0 | 0 | 1 | 5 | 0 | 1 |
| travel | 1 | 3 | 0 | 3 | 2 | 1 | 0 |
| quests | 2 | 2 | 0 | 5 | 5 | 1 | 0 |
| duties | 0 | 0 | 0 | 2 | 6 | 0 | 0 |
| social (single player) | 1 | 0 | 0 | 1 | 6 | 0 | 3 |
| collections | 0 | 0 | 0 | 0 | 7 | 0 | 0 |
| crafting/gathering | 0 | 0 | 0 | 0 | 3 | 0 | 0 |
| housing | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| PvP | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| seasonal | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| system | 0 | 0 | 0 | 0 | 0 | 1 | 1 |

## Functions by area

### login/character

| key | function (TC name) | trigger | client sends | server must push | status | tier | evidence | consequence today |
|---|---|---|---|---|---|---|---|---|
| login.lobby |Lobby login and character list () | title screen | lobby 5/6 ShandaLogin, 3 ServiceLogin, 4 GameLogin | LoginReply 12, DistWorldInfo 21, ServiceLoginReply 13, GameLoginReply 15 | **works-with-frame-evidence** | FRAME | evidence/original-client/c1-character-listed.jpg; evidence/original-client/e11-cm1-select-list-5-records.png | works |
| login.world_name |World name (character list, HUD server info bar, nameplates) (World) | shown automatically | - | lobby world id/name + PlayerSpawn home/current world u16 | **run-live-log-only** | LOG+STATIC | logs/lobby-b-1796647055-e18-s152a.log (world=4033, E18, lobby log only). before: play-1796526565 START args world_id 63 / LocalWorld; TC World row 63 = Gilgamesh (sheet World, read 2026-12-07). E18: lobby_b.py:608-610 default 4033 巴哈姆特; e18-a4/e18-cnj/e18-gla stdout "character entry ... world=4033" (LOG, frames not reviewed) | owner saw Gilgamesh on the HUD; E18 runs now send 4033 巴哈姆特 (lobby); HUD frame still to be checked |
| login.create |Character creation () | lobby "new character" | lobby 11 CharaMake (496 B) | CharaMakeReply 14 | **works-with-frame-evidence** | FRAME | evidence/original-client/e11-cm2-gla-uldah-aetheryte-lv1.png; evidence/original-client/e11-cm2s-select-elezen-gla-lv1-uldah.png | works; the new character appears in Ul'dah 130 at the aetheryte, not in the opening zone 182 |
| login.delete |Character delete () | lobby context menu | lobby 11 CharaMake (delete action) | CharaMakeReply | **code-only-never-run** | ENG | test_charamake.py (48 checks); no log line of a delete | unknown (never exercised) |
| login.rename |Rename / remake / world transfer / retainer list in lobby () | lobby menus | lobby 11 other actions | CharaMakeReply / Nack | **out-of-scope-single-player** | ENG | docs/original-client-features.md 1.1: answered Nack | Nack error dialog (transfers and paid services do not apply to a private build) |
| login.opening |Opening cutscene and opening zone (territory 182) with 66130 歡迎來到沙漠之都 / 66104-66106 冒險者入門 () | first login of a new character | event 0x130003 type 15 (data) | InitZone 182 + opening director/cutscene | **not-handled** | LOG+STATIC | docs/original-client-play.md E15 sec 5 table (182 not served); e16-gla rules log: CHARAMAKE selected ... territory 130 new | a new character skips the whole opening; 66130/66106 can never be done, so the MSQ chain cannot start without a test grant |
| login.logout |Return to title / exit game () | MainCommand 23, 24, /logout, /shutdown | LogOut 8 B (REF Kawari), never seen in any log | Logout reply (REF server Logout 550) | **not-handled** | REF+INFERRED | log_mine.json: no 8 B logout-shaped op after play; docs/original-client-features.md 3.11 | unknown: probably the 20 s logout countdown never completes or the client times out; save is written by the rules continuously |
| login.loadgate |Zone-in load (login burst, load gate) (-) | automatic | 632 InitRequest, 866 FinishLoading, 499, CT 201 | ContainerInfo/ItemInfo, PlayerStats, PlayerSetup, InitZone, PlayerSpawn, 398/503/682/698 | **works-with-frame-evidence** | FRAME+LOG | evidence/original-client/e12-b1-select-record-lv1-castbar-blizzard-after-loadgate-fix.png; LOADWAIT 1-6 s (docs/original-client-play.md E12-E13) | works |
| login.login_lists |Login-time list requests (party/friends/blacklist/linkshell/search info/FC/discovery) (-) | automatic at every login | 677 x2, 386, 580, 510, 646, 479 | 509, 471, 376, 646, 119, 614 | **works-with-frame-evidence** | FRAME+LOG | evidence/original-client/e12-s2-client-replies-on-castbar-fire-logmessage88.png; docs/original-client-play.md E12 sec 4 (--client-replies on is the Play-Original default) | works; one 「拓展開了未知的土地！」 line per login |
| login.howto |New-player guide notices (HowTo / ActiveHelp) and their seen state (新手指南) | automatic, MainCommand 30 | CT 306 ShownActiveHelp (REF name), 223 packets in 100 runs | PlayerSetup howto bits (0x5e6, INFERRED offset) | **not-handled** | LOG+FRAME | CT 306 unanswered (log_mine.json); --howto-seen 1 marks all seen: evidence/original-client/e13-i2b-relogin-persisted-chocobo-body-gil500-no-guide-icon.png | all guides are pre-marked seen, so a new player gets no tutorial pop-ups; individual seen state is never saved |

### HUD

| key | function (TC name) | trigger | client sends | server must push | status | tier | evidence | consequence today |
|---|---|---|---|---|---|---|---|---|
| hud.partylist |Party list (members, HP/MP, job icons, levels) (小隊隊員) | shown when allies are recruited | - | PartyList 136 + ACS 257/276 | **works-with-frame-evidence** | FRAME | evidence/original-client/e7f-partylist-names-mp-allies-fighting-fire-castbar-e7f-93.png; e16-p1 frames (live-batch-result-part1.md) | works |
| hud.target |Target bar, target HP, target of target, cast bar of enemies () | click/Tab | CT 3 SetTarget / CT 4 SetSoftTarget (REF names) | NpcSpawn 198, UpdateHpMpTp 589, ActorCast 166 | **works-with-frame-evidence** | FRAME | evidence/original-client/e4-blizzard-flytext-monster.png; evidence/original-client/e7f-target-thunder-dot-icon-21s-gauge-af2-fire-castbar-e7f-24.png | display works; the player's own target choice is ignored by the rules (CT 3 not handled) |
| hud.status |Status effect icons (player, allies, target) () | automatic | - | StatusEffectList 851, Effect 872 | **works-with-frame-evidence** | FRAME | evidence/original-client/e7a-player-status-icon-thunderhead-present-top-left-e7a-13.png; evidence/original-client/e9d-ally-status-regen-158-on-war-18s-lucid-1204-on-whm-20s-firestarter-player-frames94-97.png | works for kit statuses |
| hud.gauge_thm |Job gauge THM/BLM (元素量譜) (元素量譜) | automatic | - | ActorGauge 987 | **works-with-frame-evidence** | FRAME | evidence/original-client/e6-gauge-astral-fire-ally-hit-party-hp-e6a20.png; evidence/original-client/e7d-gauge-astral-fire-3-native-fire3-exp-e7d-18.png | works |
| hud.gauge_other |Job gauges of every other job (GLA/PLD oath, PGL/MNK chakra, MRD/WAR beast, ...) () | automatic | - | ActorGauge 987 per job family | **not-handled** | STATIC | gauge_packets.py only builds THM/BLM (thm_gauge_for_level); work/lane-gauges in progress (code only) | gauge empty or missing for every non-THM job (owner report) |
| hud.castbar |Player cast bar, GCD sweep, recast () | pressing an action | 473 | ActorCast 166 / native queue ACS 0x750, ACS 16 | **works-with-frame-evidence** | FRAME | evidence/original-client/e4-central-castbar-blizzard.png; evidence/original-client/e8a-fire-af3-castbar-mp5200-matches-rules-seq18-e8a-62.png | works (THM/BLM) |
| hud.exp |EXP bar, level-up effect () | kills | - | ACS 43/7/10, UpdateClassInfo 126, PlayerStats 337 | **works-with-frame-evidence** | FRAME | evidence/original-client/e5-levelup-lv3-exp-bar.png; evidence/original-client/e12-l1-autologin-slot0-local-tester-lv3-levelup.png | works |
| hud.flytext |Damage / heal flying text (-) | combat | - | Effect 872, AC 23 | **works-with-frame-evidence** | FRAME | evidence/original-client/e7a-thunder-native-floating-text-e7a-20.png | works |
| hud.enmity |Enmity list / aggro indicator () | combat | - | UpdateHate 801, UpdateHater 984 | **works-with-frame-evidence** | FRAME (doc) | docs/original-client-e3.md E3.4 (frame named there; not re-checked in this audit) | works (per E3 doc) |
| hud.chatlog |Chat log system lines (obtained items, EXP, refusals) () | automatic | - | SystemLogMessage 488, ACS 7 | **works-with-frame-evidence** | FRAME | evidence/original-client/e13-l3-kill-loot-chat-squirrel-meat-soft-hide.png; evidence/original-client/e13-i2-grant-testaid-chat-obtained-raisin-x5.png | works |
| hud.gil |Gil display () | automatic | - | ItemInfo/835 container 2000 | **works-with-frame-evidence** | FRAME | evidence/original-client/e14-b2-TESTAID-teleport-fee-gil-display-2000-to-1782-141.png | works |
| hud.minimap |Minimap / map / discovery (地圖) | automatic, MainCommand 16 | 479 NewDiscovery | LocationDiscovered 614 | **works-with-frame-evidence** | FRAME | evidence/original-client/e12-s2-client-replies-on-castbar-fire-logmessage88.png; evidence/original-client/e14-z2-TESTAID-zoneline-140-to-141-hammerbeak-lv7-blizzard-cast-discovered.png | works (map discovery only for the 14 territories in zone_c.TERRITORY_MAP) |
| hud.quest_tracker |Quest tracker on the HUD (-) | automatic | - | QuestActiveList 398, UpdateQuest 718, QuestTracker 820 | **works-by-test-aid-only** | FRAME+TESTAID | evidence/original-client/e13-n2-testaid-quest-accept-65881-tracker-talk-to-kokobigu.png; evidence/original-client/e13-q2-141-kill-credit-tracker-1of3-1of3-2of3.png | shows correctly once a quest is active; quests only become active through test aids today |
| hud.limitgauge |Limit gauge () | party combat | - | limit gauge packet (opcode unknown) | **not-handled** | INFERRED | no builder in any front module | never fills |
| hud.serverinfo |Server info bar (world, Eorzea time, latency) () | always | 316 ping | PingReply 499, world id | **code-only-never-run** | LOG | PingReply sent (e3 load "pong"); world id see login.world_name | shows Gilgamesh until E18 lands |
| hud.timers |Timers window (leve allowances, tribe dailies, weekly resets) (任務情報) | MainCommand 5 / /timers | - | timer/allowance data | **not-handled** | INFERRED | TC MainCommand 5 description; no builder | window shows nothing useful |

### movement

| key | function (TC name) | trigger | client sends | server must push | status | tier | evidence | consequence today |
|---|---|---|---|---|---|---|---|---|
| move.walk |Walk / run / turn (WASD, mouse) (-) | keys | 911 UpdatePosition, 316 | - | **works-with-frame-evidence** | FRAME | evidence/original-client/c1-in-world-moved.jpg; evidence/original-client/e14-b2-TESTAID-evpair-start-finish-then-walkto-client-moves-37-position-reports.png | works; manual-move priority over auto-move is code only (E11 sec 3, owner test pending) |
| move.jump |Jump (跳躍) | GeneralAction 2 / space | none seen | - | **client-local-no-server-needed** | INFERRED-untested | no client packet tied to a jump in 38,600 logged IPCs | expected to work client-side; not verified |
| move.sprint |Sprint (衝刺) | GeneralAction 4 -> Action 3 | 473 type 1 id 3 (LOG e14-t3, owner, 3 packets) | Effect 872 + StatusEffectList (Status 50) + recast | **code-only-never-run** | LOG+REF | owner press: lobby-b-1796574268-e14-t3.log (473 type 1 id 3); E18 code in bridge_front._sprint_action / Program.cs Sprint (not run) | nothing happens until E18 is live (the request went to the combat path and was dropped) |
| move.autorun |Auto-run () | key / command | none expected | - | **client-local-no-server-needed** | INFERRED-untested | - | expected client-side |
| move.mount_ground |Ground mount summon / ride / dismount (坐騎) | GeneralAction 9, mount guide, /mount, hotbar | 473 type 13 (mount id), CT 101 dismount | Mount 814, AC 930, ACS 915 | **works-by-test-aid-only** | FRAME+TESTAID | evidence/original-client/e14-t1-TESTAID-mount-814-company-chocobo-guide-dismount-notice.png; evidence/original-client/e14-t1-TESTAID-dismount-ac930-acs915-mount-gone.png; e16-f4 log | player-initiated summon is handled in code (travel lane) but never pressed by a human; mount list may be empty (unlock bits) |
| move.mount_unlock |Owned mounts list / mount unlocks (坐騎一覽) | MainCommand 61 | - | PlayerSetup mount bitmask | **not-handled** | INFERRED | no mount bits filled in zone_c.p_player_setup; rules TESTAID `travel unlock-mount` | mount guide probably shows nothing owned |
| move.mount_speed |Mount speed per zone (坐騎速度) | MainCommand 75 | - | quest completion that unlocks MountSpeed (INFERRED) | **not-handled** | INFERRED | owner report; 503 carries only quests the rules completed | mount moves at base speed |
| move.fly |Flying (aether currents, take-off) () | jump while mounted | CT 616 | PlayerSetup currents, InitZone 0x10, ACS 165 | **code-only-never-run** | LOG+TESTAID | OF_FLIGHT default off; e16-f1 log (TESTAID zone 141) | cannot fly on the default path |
| move.dive |Diving () | swim + dive key | 599 / 220 0x25f | 474 + 937 | **code-only-never-run** | LOG+TESTAID | OF_DIVE default off; e16-f7 log | cannot dive |
| move.swim |Swimming () | enter water | CT 608 / 609 | condition bit 50 | **code-only-never-run** | ENG | travel_flow.client_message; never in a log | probably fine client-side; server state not mirrored |
| move.pillion |Multi-seat mount (allies ride along) () | mount with party | - | AC 89, ACS 400, AC 2, 814 | **code-only-never-run** | LOG+TESTAID | OF_PILLION default off; e16-f6 log seat accepted=True; visual not confirmed | allies run beside the mount |
| move.fall |Fall damage (-) | falling | unknown (no packet seen) | HP change | **not-handled** | INFERRED | - | no fall damage (client may predict and then resync) |
| move.zoneline |Zone lines (walk into the exit) (-) | walking | 527 ZoneJump | PrepareZoning 474, InitZone 916 | **works-by-test-aid-only** | FRAME+TESTAID | evidence/original-client/e14-t3-TESTAID-walkto-moveto-client-sent-527-itself-nanamo-gate-130.png; evidence/original-client/e14-z2-TESTAID-zoneline-140-to-141-hammerbeak-lv7-blizzard-cast-discovered.png | works for the client's own 527 (sent during a test-aid walk); served territories only (data/original-client/npcs: 22 territories) |

### combat

| key | function (TC name) | trigger | client sends | server must push | status | tier | evidence | consequence today |
|---|---|---|---|---|---|---|---|---|
| combat.thm_actions |THM/BLM actions (player) () | hotbar | 473 type 1 | ActorCast 166, Effect 872, AoE, ACS 700/16 | **works-with-frame-evidence** | FRAME | evidence/original-client/e8d-montage-frames89-101-af3-mp1000-ui1-ui2-ui3-fire3-af3-fire2.png; evidence/original-client/e12-g1-final-build-roam-lv11-castbar-fire-197s-fight.png | works (auto-cast and manual) |
| combat.other_jobs |Actions of the other starting classes as the player (GLA, PGL, MRD, LNC, ARC, CNJ, ACN, ROG) () | hotbar | 473 type 1 | same as THM | **run-live-log-only** | LOG | logs/lobby-b-1796646798-e18-gla.log; e16-gla: CAST player=0 (spawned in town 130). E18 (running at audit time): e18-gla 140, 6 ACTIONREQ + rules "cast-completed gla.fast_blade action=9"; e18-cnj 148, 60 ACTIONREQ, 21 Effect; frames not reviewed | GLA/CNJ requests reach the rules and resolve (log); no reviewed frame yet; no job gauge (0 ActorGauge sent in e18-gla/cnj) |
| combat.role_actions |Role actions (THM: 昏亂, 醒夢, 即刻詠唱, 沉穩詠唱) () | hotbar / auto | 473 type 1 id 7560/7562 | Effect, status | **works-with-frame-evidence** | FRAME+LOG | evidence/original-client/e7-addle-native-hotbar-recast89-fire-castbar-no-gauge-notice-e7a12.png; evidence/original-client/e6-player-lucid-monster-hit-e6b74.png (70 x 7560, 39 x 7562 in logs) | works for caster role actions; tank/melee/ranged/healer role actions as player: code only |
| combat.autoattack |Player auto-attack (melee/ranged classes) (自動攻擊) | GeneralAction 1 / engaging | CT 2 ToggleAutoAttack (REF, never seen) | Effect (auto-attack) | **code-only-never-run** | ENG | src/Reimagined.Combat/AutoAttack.cs exists; companions FRAME evidence/original-client/e8b-war-ally-auto-attack-90-flytext-crop-e8b-140.png; player melee never run | unverified for the player |
| combat.weapon |Draw / sheathe weapon (切換行動狀態) | MainCommand 1, /draw, /sheathe, auto on combat | CT 1 ToggleWeapon (447 packets, 73 runs, owner e14-t2) | AC ToggleWeapon echo (REF) | **not-handled** | LOG | log_mine.json client_trigger ct=1 | client toggles locally; nothing tells the rules; likely harmless |
| combat.targeting |Player target selection steering the auto-cast () | click / Tab / /target | CT 3 (171), CT 4 (125) | - | **not-handled** | LOG | log_mine.json client_trigger ct=3/4; docs/original-client-play.md (rules pick targets) | the player can select an enemy but the rules may attack another |
| combat.cast_cancel |Cancel own cast (move / Esc) () | move or key | CT 105 (6 packets, owner e14-t2; no REF name) | ACS 700 / cast-cancelled | **not-handled** | LOG | log_mine.json client_trigger ct=105 | rules keep the cast until the position report cancels it (E10); explicit cancel ignored |
| combat.remove_status |Remove own buff (right-click) () | right-click status icon | CT 104 ManuallyRemoveEffect (REF), owner e14-t2 x1 | StatusEffectList | **not-handled** | LOG | log_mine.json client_trigger ct=104 sample 680000001e0f... | the buff stays |
| combat.limitbreak |Limit break (極限爆發) | GeneralAction 3 | 473 type 1 id 197-208 etc. (none seen) | limit gauge + Effect | **not-handled** | INFERRED | - | cannot be used (gauge never fills) |
| combat.death |Player death, raise, return to start point () | HP 0 | CT 200 AcceptRevive (REF, never seen) | AC 6, AC 81/200 raise | **works-with-frame-evidence** | FRAME | evidence/original-client/e5-spot-desert-lizard-lv10-player-hp0.png; evidence/original-client/e5-revived-start-point.png; evidence/original-client/e10g-TESTAID-player-down-native-fall-revive-order-c-frames205-210.png | works through the rules auto-revive; the native "return to home point" prompt answer is not handled |
| combat.refusals |Client refusal messages (range, LOS, MP) (-) | automatic | 473 | ACS 700 | **works-with-frame-evidence** | FRAME | evidence/original-client/e8b-client-refusal-mp-insufficient-fire3-af3-mp3600-e8b-153.png | works |
| combat.allies |NPC companions fighting (tank, healer, DPS) (-) | recruit | - | NpcSpawn, ActorMove, Effect, PartyList | **works-with-frame-evidence** | FRAME | evidence/original-client/e13-s152-party-war-whm-brd-lv44-loot-chat-maulbolg-tendril.png; evidence/original-client/e9d-TESTAID-war-hurt-4306-to-1507-whm-cure2-cure-castbar-2417-3002-partylist-frames56-60.png | works |
| combat.fate |F.A.T.E. () | enter a FATE area | CT 809/812/813/814 (REF, never seen) | FATE director packets | **not-handled** | INFERRED | - | no FATEs ever spawn |
| combat.levelsync |Level sync () | command / FATE / duty | unknown | ACS level sync | **not-handled** | INFERRED | - | no sync |
| combat.huntinglog |Hunting log progress (討伐筆記) | kills / MainCommand 8 | unknown | hunting log packet | **not-handled** | INFERRED | - | log stays empty, no completion EXP |
| ga.putdown |Put down a carried object (duty/quest gimmick) (放置) | GeneralAction 18 | unknown | gimmick state | **not-handled** | INFERRED | - | nothing |

### character

| key | function (TC name) | trigger | client sends | server must push | status | tier | evidence | consequence today |
|---|---|---|---|---|---|---|---|---|
| char.levels |Levels / EXP from kills () | kills | - | ACS 7/43, 126, 337 | **works-with-frame-evidence** | FRAME | evidence/original-client/e14-r1-roam-owner-save-copy-140-fire-cast-loot-chat-levelup.png | works |
| char.quest_exp |EXP from quest rewards () | quest turn-in | - | ACS 7/43 | **not-handled** | TESTAID | docs/original-client-play.md E13 sec 3 G8 (no EXP packet at turn-in; not re-checked after E13) | no EXP from quests |
| char.window |Character window (gear, item level, attributes) (角色) | MainCommand 2 / C | - | ItemInfo container 1000, PlayerStats 337, ACS 521 | **works-with-frame-evidence** | FRAME (OWNER) | evidence/original-client/e14-t2-OWNER-bugA-before-legs-dropped-on-armoury-legs-row7-refused-still-equipped.png | opens with equipment; attribute values from level tables only |
| char.equip |Equip / unequip by drag or double-click () | drag/double-click | 355 InventoryModify kind 0x16b/0x16c (owner e14-t2: 41 packets) | 836 ack, 835, 420 ModelEquip, 521 | **works-with-frame-evidence** | FRAME (OWNER)+TESTAID | evidence/original-client/e13-i3-testaid-server-equip-sequence-strip.png; owner moves in e14-t2 (Bug A fixed after: code) | works except the last two rows (fixed in code, not re-verified) |
| char.stats_on_equip |Attributes recomputed from gear stats () | equip | - | PlayerStats 337 with gear | **code-only-never-run** | INFERRED | level_packets.player_stats uses level tables; gear stat sum not traced | attributes ignore gear (INFERRED) |
| char.jobchange |Class change by equipping another main-hand / soul crystal () | equip weapon | 355 | UpdateClassInfo 126, PlayerSetup parts, hotbar/gauge swap | **not-handled** | INFERRED | no handler; rules decide jobs (AGENTS.md: permanent job change never by a run offer) | equipping a different class weapon does not change class (or refuses) |
| char.gearset |Gear sets () | gearset menu / /gearset | EquipGearset 72 B (REF), never seen | inventory txn | **not-handled** | REF | - | unknown (likely refused or partial moves) |
| char.glamour |Glamour / glamour plates / dye (武具投影 / 染色) | GeneralAction 15/22/25 | CT 438/439/2356 (REF), never seen | ItemInfo glamour/stain | **not-handled** | REF | - | nothing happens |
| char.repair |Repair / durability (修理) | GeneralAction 6, mender NPC | CT 450/1600 (REF) | ItemInfo durability | **not-handled** | REF+INFERRED | - | durability never decays (INFERRED), repair does nothing |
| char.materia |Materia meld / extract / desynthesis / aetherial reduction (鑲嵌魔晶石 / 精製魔晶石 / 分解 / 精選) | GeneralAction 5/12/13/14/21 | CT 413/437 (REF) | inventory txn | **not-handled** | REF | - | nothing happens |
| char.title |Titles () | character window | CT 302/303 (REF) | title list | **not-handled** | REF | - | empty title list |
| char.plate |Adventurer plate / portraits / search info (冒險者銘牌 / 肖像列表) | MainCommand 92/93 | RequestAdventurerPlate etc. (REF) | plate data | **not-handled** | REF | - | window empty or error |

### inventory

| key | function (TC name) | trigger | client sends | server must push | status | tier | evidence | consequence today |
|---|---|---|---|---|---|---|---|---|
| inv.display |Bags, armoury, crystals, currency, key items display (物品 / 兵裝庫 / 重要物品 / 貨幣一覽) | MainCommand 10/25/87/66 | 355 kind 0x167 ContainerRequest | ContainerInfo 103, ItemInfo 416, 835 | **works-with-frame-evidence** | FRAME (OWNER)+LOG | evidence/original-client/e14-t2-OWNER-bugA-before-legs-dropped-on-armoury-legs-row7-refused-still-equipped.png; evidence/original-client/e13-i2b-relogin-persisted-chocobo-body-gil500-no-guide-icon.png | works |
| inv.move |Move / swap / split / merge (-) | drag, shift-drag | 355 kinds 0x16b/0x16c/0x16d/0x16f | 836, 835 | **works-with-frame-evidence** | FRAME (OWNER) | evidence/original-client/e14-t2-OWNER-bugA-before-legs-dropped-on-armoury-legs-row7-refused (frame; docs/original-client-play.md E14 sec 6: drags to 3202/21, 3206/15 succeeded); e14-t2 owner: 33 Move, 1 Exchange; Bug A fix (capacities 35/50) code only | works; last two rows fixed in code, not re-verified |
| inv.discard |Discard () | context menu | 355 kind 0x16a | 596/464 or 836 | **code-only-never-run** | ENG | inventory_packets.py Discard reply; test_inventory_flow | unverified |
| inv.sort |Item sort () | command / button | unknown (series of 355?) | container refresh | **not-handled** | INFERRED | - | unknown |
| inv.use |Use item (potion, food, tickets, key items) () | double-click / hotbar | 473 type 2 (item id) (REF), never seen | Effect + status + 835 stack | **not-handled** | INFERRED | bridge_front.on_action sends every non-travel 473 to the rules as a combat request (actionId = item id) | probably refused or ignored; potion has no effect |
| inv.loot |Monster loot into the bag () | kills | - | ItemInfo/835 + 488 | **works-with-frame-evidence** | FRAME | evidence/original-client/e13-l3-kill-loot-chat-squirrel-meat-soft-hide.png | works |
| inv.saddlebag |Chocobo saddlebag (陸行鳥鞍囊) | MainCommand 77 | CT 444 (REF) | containers 4000/4001 | **not-handled** | REF | - | empty / unavailable |

### economy

| key | function (TC name) | trigger | client sends | server must push | status | tier | evidence | consequence today |
|---|---|---|---|---|---|---|---|---|
| eco.shop |NPC shop buy / sell () | talk to merchant | 766 Talk -> 710 replies | EventStart/EventPlay shop scene, inventory txn | **code-only-never-run** | ENG | event_flow.py shops (data/original-client/items/shops.json), rules shop-op; docs/original-client-play.md E13 sec 3: "商店...沒有做"; never live | unknown: menu may open (client-placed NPC) but no purchase is ever verified |
| eco.buyback |Buyback () | shop tab | unknown | buyback list | **not-handled** | INFERRED | - | empty |
| eco.special_shop |Special shops (scrip/token exchange, GC) () | talk | 766 | SpecialShop event | **not-handled** | INFERRED | - | nothing |
| eco.retainer |Retainers (storage, ventures, selling) () | retainer bell | 766 | RetainerInformation 693 etc. | **not-handled** | REF | lobby DistRetainerInfo only | no retainers |
| eco.market |Market board () | board | RequestMarketBoardItems 136 B (REF) | 362/381/493/923 | **out-of-scope-single-player** | REF | no other players; see docs/original-client-store.md adaptation if wanted | nothing / empty |
| eco.guildleve |Guildleves (理符, Lv10+) () | levemete NPC | 766 | leve events | **not-handled** | INFERRED | - | unavailable |
| eco.gc |Grand Company (Lv20 MSQ), seals, ranks () | MSQ | 766 | events + currency | **not-handled** | INFERRED | - | blocks the MSQ at Lv20 (66216-66218) |

### travel

| key | function (TC name) | trigger | client sends | server must push | status | tier | evidence | consequence today |
|---|---|---|---|---|---|---|---|---|
| travel.attune |Aetheryte attunement and menu () | click aetheryte | 766 Talk handler 0x5xxxx | EventStart, ACS 509, EventPlay scene 0 | **works-with-frame-evidence** | FRAME (OWNER) | evidence/original-client/e14-t3-OWNER-bugB-before-aethernet-shard-34-menu-opened-scene0.png; e14-t1 ACS 509 (LOG); stuck: evidence/original-client/e14-t3-OWNER-bugB-before-after-aethernet-choice-no-warp-standing-at-shard.png | menu opens and the shard is attuned, but in that owner session the character stopped moving afterwards (Bug B); the fix (792 release, aethernet travel) is not re-verified by a click |
| travel.aethernet |Aethernet (city shards) () | aetheryte menu choice | 710 [4, dest] | EventFinish, then zone/ActorSetPos | **works-by-test-aid-only** | FRAME+TESTAID | evidence/original-client/e14-b2-TESTAID-aethernet-34-to-9-arrival-aetheryte-plaza-130.png; owner click before the fix got stuck (e14-t3) | fixed in code after the owner got stuck; the click path is not re-verified |
| travel.teleport |Teleport (map / teleport window) (傳送) | GeneralAction 7, map | CT 202, then 473 type 1 id 5, CT 204 cancel | ACS 203, PrepareZoning, InitZone, gil 835 | **works-by-test-aid-only** | LOG+TESTAID | e15-a3 log (client 473 id 5 after ACS 203, arrival 141); evidence/original-client/e14-t4-TESTAID-teleport-server-commit-arrival-black-brush-aetheryte-141.png; e16-a4: teleport accepted=0 | cast frame still missing; owner never pressed it |
| travel.return |Return (返回) | GeneralAction 8 | 473 type 1 id 6 | cast + zone | **works-by-test-aid-only** | LOG+TESTAID | e15-a3 log; work/e16/live-batch-result-part1.md; e16-a4 "TRAVEL result return accepted=True" (live-batch-result-part1.md) | works only after a test-aid set-home |
| travel.sethome |Set home point () | aetheryte menu | 710 [1] | set-home | **code-only-never-run** | ENG+TESTAID | event_flow.py; e15-a3 `travel sethome` TESTAID | unverified by click |
| travel.favourites |Teleport favourites / fee display / tickets (傳送) | teleport window | CT 202 ticket flag | ACS 203 | **code-only-never-run** | ENG | travel_packets.decode_teleport_query | fee shown; favourites unknown |
| travel.ferry |Airships / ferries / chocobo porter (city to city, Lv14 MSQ 66064 海都與森都) () | talk to attendant | 766 | event + zone change | **not-handled** | INFERRED | no handler; Limsa 128/129 and Gridania 132/133 npcs files exist | MSQ 66064-66210 (Lv14) cannot move the player to Limsa/Gridania except by teleport |
| travel.weather |Weather () | automatic | - | WeatherChange 233 | **not-handled** | STATIC | zone_c --weather fixed (2); 233 defined, never sent | fixed weather everywhere |
| travel.time |Eorzea time / day-night () | automatic | - | server timestamps | **client-local-no-server-needed** | INFERRED-untested | - | expected client-side |
| travel.unserved_zones |Territories the rules host serves (-) | zone change | 527 | - | **code-only-never-run** | STATIC | data/original-client/npcs: 22 territories (128-156); TERRITORY_MAP 14 territories | travel to any other territory is refused (travel-refused lines in logs) |

### quests

| key | function (TC name) | trigger | client sends | server must push | status | tier | evidence | consequence today |
|---|---|---|---|---|---|---|---|---|
| quest.talk |Talk to an NPC (any) () | click NPC | 766 Talk | EventStart, EventPlay*, EventFinish, 792 | **code-only-never-run** | LOG+TESTAID | e16-q1 `travel evtalk` (real Talk route, TESTAID): EventPlay 3, 710 x2; safety net start+finish; owner click never logged except the aetheryte | unverified for a human click on a quest NPC |
| quest.accept |Accept a quest () | NPC talk | 766 -> 710 | 718, 820 | **works-by-test-aid-only** | FRAME+TESTAID | evidence/original-client/e13-n2-testaid-quest-accept-65881-tracker-talk-to-kokobigu.png | only via `questop accept` test aid |
| quest.progress |Quest progress (kill counters, talk steps) (-) | kills / talks | - | 718 | **works-with-frame-evidence** | FRAME | evidence/original-client/e13-q2-141-kill-credit-tracker-1of3-1of3-2of3.png (kills real; start by OF_TEST_TERRITORY) | works once accepted |
| quest.complete |Turn in and rewards () | NPC talk | 766 -> 710 | 419, 835, 488, 820 | **works-by-test-aid-only** | FRAME+TESTAID | evidence/original-client/e13-q3-testaid-turnin-65881-reward-chat-npc-duplicates-offset1.5.png | only via test aid |
| quest.reward_choice |Optional reward choice () | turn-in window | 710 (choice) | - | **not-handled** | INFERRED | - | unknown |
| quest.handover |Hand over items () | NPC trade window | 710/147 family (M2 unknown) | - | **code-only-never-run** | ENG | OF_QUEST_ALLOW_HANDOVER default off; quests gated off (65839, 66155, 66207, 65856) | those quests are not offered |
| quest.journal |Journal (日誌) | MainCommand 4 / J | - | 398, 503 | **code-only-never-run** | LOG | packets sent at login (MEASURED); window never captured | unverified |
| quest.cutscene |Cutscenes inside quests () | quest events | 710 | EventPlay flags (M1) | **code-only-never-run** | LOG+TESTAID | e16-m1 log (evscene 66130 4 0xC01 vs 0); frames not reviewed | unverified |
| quest.battle |Quest battles (e.g. 66086 大霸王樹下, 65856) () | NPC talk | 766 | instanced InitZone + director | **not-handled** | STATIC | scene_flow.py design only; rules have no quest-battle case (link_diff.json) | blocks MSQ at Lv4 (66086) and Lv9 (65856) |
| quest.guild_join |Class guild join dialogue (65719 如何加入咒術士行會) (-) | guild receptionist | 766 | guild-join dialogue | **not-handled** | STATIC | playable-blocked.json | cannot join the guild normally |
| quest.markers |Quest "!" markers and map markers (-) | automatic | - | 398/503 | **works-with-frame-evidence** | FRAME | evidence/original-client/e13-n1-no-server-npc-spawn-thm-guild-client-placed-npcs-quest-marker.png | client shows its own markers from the quest state |
| quest.npc_gating |Quest-gated NPCs appearing / disappearing (-) | quest progress | - | NpcSpawn/DeleteActor | **code-only-never-run** | ENG | bridge_front._events_rules (spawn only; despawn gap noted) | NPCs that should vanish stay |
| quest.abandon |Abandon quest () | journal | CT (unknown) | 718 clear | **not-handled** | INFERRED | - | unknown |
| quest.replay |New Game+ quest replay (昔日重現模式) | MainCommand 88 | CT 1980/1981 (REF) | - | **not-handled** | REF | - | nothing |
| quest.recommended |Recommended content list (推薦任務) | MainCommand 31 | - | quest state | **client-local-no-server-needed** | INFERRED-untested | - | derived from quest state (untested) |

### duties

| key | function (TC name) | trigger | client sends | server must push | status | tier | evidence | consequence today |
|---|---|---|---|---|---|---|---|---|
| duty.finder |Duty Finder (register, pop, commence) (任務搜尋器) | MainCommand 33 | QueueDuties 40 B (REF), CT unknown | CFNotify 388 + director | **not-handled** | REF | duty_flow.py marks register/commence UNKNOWN | window opens, registration does nothing |
| duty.support |Duty Support with NPC party (the intended single-player route) (劇情輔助器) | MainCommand 91 | CT 2653/2654 (REF) | DawnContent list + CFNotify | **code-only-never-run** | ENG+TESTAID | OF_DUTY default off; /say `duty start 4` TEST AID only; never run live | Sastasha (Lv15 MSQ 65781) cannot be entered |
| duty.trust |Trust (親信戰友) | MainCommand 82 | CT 2651 (REF) | - | **not-handled** | REF | - | nothing |
| duty.instance |Instance: director, doors, bosses, objectives, timer, coffers, leave () | inside duty | CT 801/808/819 (REF) | director 0x8003, EObj state, 388 | **not-handled** | STATIC | duty_flow.py: 8+ steps UNKNOWN; docs/original-client-play.md E16 sec 7 | no mechanics; only test aids advance |
| duty.sizes |Party size 4 / 8 / 24 with NPC fill (-) | duty entry | - | PartyList (8) / alliance list (24 unknown) | **code-only-never-run** | ENG | ClientDuties.cs: 4 and 8 composed, 24 refused | 24-player MSQ duties (e.g. Praetorium-class) impossible |
| duty.guildhest |Guildhests () | duty finder | QueueDuties | - | **not-handled** | INFERRED | - | unavailable |
| duty.novice |Hall of the Novice (初學者學堂) | MainCommand 70 | CT 2050 (REF) | - | **not-handled** | REF | - | nothing |
| duty.raidfinder |Raid finder / special dungeons (deep dungeon, variant) (大型任務搜尋器 / 特殊迷宮探索器) | MainCommand 72/94 | - | - | **not-handled** | INFERRED | - | nothing |

### social (single player)

| key | function (TC name) | trigger | client sends | server must push | status | tier | evidence | consequence today |
|---|---|---|---|---|---|---|---|---|
| social.say |/say and chat input () | chat box | 674 SendChatMessage (1056 B; one packet e14-t3) | chat echo (INFERRED) | **code-only-never-run** | LOG | bridge_front C_CHAT: only the command words recruit/disband/auto/engage/goto are acted on | commands work in code; whether the own line is echoed into the log is unverified |
| social.channels |Other chat channels (/tell /party /shout /yell /linkshell /cwlinkshell /fc /echo) (-) | chat | 674 | - | **out-of-scope-single-player** | INFERRED | single player (AGENTS.md 2026-12-04) | no listener; /echo is client-local |
| social.emote |Emotes (動作) incl. quest emote targets (情感動作) | MainCommand 17 / /bow etc. | CT 500 Emote (REF), never seen; 994 Emote? event (INFERRED) answered by the safety net | ActorControl emote echo (REF) | **not-handled** | REF+INFERRED | no CT 500 in 38,600 IPCs | probably no animation (needs a server echo, REF); quest emote steps impossible |
| social.recruit |Recruit / disband NPC companions (-) | /say recruit pld sch nin, play-control.txt | 674 | NpcSpawn + PartyList | **works-with-frame-evidence** | FRAME | e16-p1 frames (live-batch-result-part1.md: SPAWN ally=3, PARTY=4); evidence/original-client/e9d-TESTAID-brd-down-0-whm-raise-castbar-revived-311-partylist-frames82-90.png | works by chat command; no in-game window |
| social.party_menu |Party menu: leave, disband, kick, leader, sort (小隊隊員) | MainCommand 12 | PartyLeave/PartyDisband 8 B (REF) | - | **not-handled** | REF | - | menu actions do nothing |
| social.lists |Friends, blacklist, mute list, contact list, player search, linkshells, CWLS, FC, fellowships, PvP team () | MainCommand 13-15/27/28/74/78/80/85/86/96/97 | list requests | empty lists | **out-of-scope-single-player** | LOG | login requests answered empty (login.login_lists) | empty windows (correct for single player) |
| social.party_tools |Ready check, countdown, target/field markers, party finder (準備確認 / 戰鬥開始倒數 / 目標標記 / 場地標記 / 隊員招募) | MainCommand 18/57/58/59/73/79 | CT 313/317/318 (REF) | marker packets 969/586 | **not-handled** | REF | - | markers do nothing; with an NPC party markers could steer allies (design choice) |
| social.minion |Minions (寵物一覽) | MainCommand 62, GeneralAction 10 | CT 102/103 (REF) | minion spawn + PlayerSetup minion bits | **not-handled** | REF | - | no minions |
| social.chocobo |Companion chocobo (buddy) (搭檔) | MainCommand 42 | CT 1700 (REF) | buddy spawn | **not-handled** | REF | - | no chocobo companion |
| social.examine |Examine () | context menu | CT 300 (REF) | Examine 746 | **not-handled** | REF | - | nothing |
| social.trade_duel |Trade, duel, invite (-) | context menu | Trade 16 B / CT 2200 (REF) | - | **out-of-scope-single-player** | INFERRED | single player | nothing |

### collections

| key | function (TC name) | trigger | client sends | server must push | status | tier | evidence | consequence today |
|---|---|---|---|---|---|---|---|---|
| coll.mount_guide |Mount guide, minion guide, fashion accessories, facewear (坐騎一覽 / 寵物一覽 / 時尚配件 / 臉部配件) | MainCommand 61/62/89/95 | - | PlayerSetup unlock bitmasks | **not-handled** | INFERRED | zone_c.p_player_setup fills none of these | all empty |
| coll.achievements |Achievements (成就) | MainCommand 6 | CT 1002/1011 at login (no REF name; candidates) | achievement list | **not-handled** | LOG+INFERRED | CT 1002 x125, 1011 x256 unanswered | empty / never progresses |
| coll.logs |Sightseeing log, fishing log, fish guide, gathering log, crafting log, challenge log, FATE progress (探索筆記 / 釣魚筆記 / 採集筆記 / 製作筆記 / 挑戰筆記 / F.A.T.E.完成度) | MainCommand 7/9/29/41/60/64/84 | - | log state | **not-handled** | INFERRED | - | empty |
| coll.orchestrion |Orchestrion (管弦樂琴樂譜集) | MainCommand 69 | - | unlock bits | **not-handled** | INFERRED | - | empty |
| coll.goldsaucer |Gold Saucer, Triple Triad, chocobo racing, Mahjong (金碟遊樂園) | MainCommand 65 | CT 815/1850/2550 (REF) | - | **not-handled** | REF | - | nothing |
| coll.bluemage |Blue magic spellbook (青魔法書) | MainCommand 81 | - | learned spells | **not-handled** | INFERRED | - | empty |
| coll.playtime |Playtime () | command | RequestPlaytime 8 B (REF) | Playtime 273 | **not-handled** | REF | - | no answer |

### crafting/gathering

| key | function (TC name) | trigger | client sends | server must push | status | tier | evidence | consequence today |
|---|---|---|---|---|---|---|---|---|
| craft.craft |Crafting (DoH) () | crafting log | CT 700 (REF) | crafting packets | **not-handled** | REF | - | cannot craft |
| craft.gather |Gathering and fishing (DoL) () | gathering point | CT 701/706 (REF) | gathering packets | **not-handled** | REF | - | cannot gather |
| craft.treasure |Treasure maps: decipher and dig (解讀 / 挖掘) | GeneralAction 19/20 | 473 type 1 id 1694/1695 | map + coffer | **not-handled** | INFERRED | - | nothing |

### housing

| key | function (TC name) | trigger | client sends | server must push | status | tier | evidence | consequence today |
|---|---|---|---|---|---|---|---|---|
| housing.all |Housing (wards, apartments, furniture) (房屋) | MainCommand 44 | CT 1107-1150 (REF) | housing packets | **not-handled** | REF | low priority for the story route | nothing |

### PvP

| key | function (TC name) | trigger | client sends | server must push | status | tier | evidence | consequence today |
|---|---|---|---|---|---|---|---|---|
| pvp.all |PvP (profile, actions, matches) (PvP資料) | MainCommand 56 | CT 1950 (REF) | - | **out-of-scope-single-player** | INFERRED | no human opponents (AGENTS.md 2026-12-04) | nothing |

### seasonal

| key | function (TC name) | trigger | client sends | server must push | status | tier | evidence | consequence today |
|---|---|---|---|---|---|---|---|---|
| seasonal.all |Seasonal events (moogle treasure trove, festivals) () | NPCs | 766 | event NPCs/quests | **not-handled** | INFERRED | - | none |

### system

| key | function (TC name) | trigger | client sends | server must push | status | tier | evidence | consequence today |
|---|---|---|---|---|---|---|---|---|
| sys.config |System / character / HUD / keybind / macro / hotbar settings (系統設定 / 角色設定 / 介面設定 / 鍵位設定 / 巨集管理) | MainCommand 19-22/34/45-55/63/71/83 | op 247 (632 B, after first zone change, 7 runs) is a candidate config upload | - | **client-local-no-server-needed** | STATIC+INFERRED | docs/original-client-play.md E9 safety log (userdata copy unchanged); op 247 unanswered | settings saved client-side; any server-side character config is lost (INFERRED) |
| sys.web |Official site, information center, license, privacy policy (官方網站 / 資訊中心 / 許可證 / 隱私政策) | MainCommand 32/37/68/90 | - | - | **out-of-scope-single-player** | INFERRED | route rule: never connect to official servers; net guard blocks non-loopback | license/privacy are client text; web links must stay blocked |

## MainCommand (every named TC row; the menu)

| id | TC name | category | maps to | status | note |
|---|---|---|---|---|---|
| 1 | 切換行動狀態 | 角色 | combat.weapon | not-handled |  |
| 2 | 角色 | 角色 | char.window | works-with-frame-evidence |  |
| 3 | 技能選單 | 角色 | combat.thm_actions | client-local-no-server-needed | actions window is client-local; no frame of the window itself |
| 4 | 日誌 | 任務情報 | quest.journal | code-only-never-run |  |
| 5 | 任務情報 | 任務情報 | hud.timers | not-handled |  |
| 6 | 成就 | 角色 | coll.achievements | not-handled |  |
| 7 | 採集筆記 | 手冊管理 | coll.logs | not-handled |  |
| 8 | 討伐筆記 | 手冊管理 | combat.huntinglog | not-handled |  |
| 9 | 製作筆記 | 手冊管理 | coll.logs | not-handled |  |
| 10 | 物品 | 角色 | inv.display | code-only-never-run | bag container contents are sent (ItemInfo); no reviewed frame of the 物品 window itself (owner frame shows the armoury) |
| 11 | 任務道具 | 任務情報 | inv.display | code-only-never-run | key-item container 2004 is in the login batch; window never captured |
| 12 | 小隊隊員 | 小隊 | social.party_menu | not-handled |  |
| 13 | 好友名單 | 社交 | social.lists | out-of-scope-single-player |  |
| 14 | 黑名單 | 社交 | social.lists | out-of-scope-single-player |  |
| 15 | 玩家搜尋 | 社交 | social.lists | out-of-scope-single-player |  |
| 16 | 地圖 | 地圖&移動 | hud.minimap | client-local-no-server-needed | map window is client-local; frames show the minimap and the discovery line only |
| 17 | 情感動作 | 社交 | social.emote | not-handled |  |
| 18 | 目標標記 | 小隊 | social.party_tools | not-handled |  |
| 19 | 系統設定 | 系統 | sys.config | client-local-no-server-needed |  |
| 20 | 鍵位設定 | 系統 | sys.config | client-local-no-server-needed |  |
| 21 | 巨集管理 | 系統 | sys.config | client-local-no-server-needed |  |
| 22 | 介面設定 | 系統 | sys.config | client-local-no-server-needed |  |
| 23 | 返回標題畫面 | 系統 | login.logout | not-handled |  |
| 24 | 退出遊戲 | 系統 | login.logout | not-handled |  |
| 25 | 兵裝庫 | 角色 | inv.display | works-with-frame-evidence |  |
| 27 | 公會 | 社交 | social.lists | out-of-scope-single-player |  |
| 28 | 通訊貝 | 社交 | social.lists | out-of-scope-single-player |  |
| 29 | 釣魚筆記 | 手冊管理 | coll.logs | not-handled |  |
| 30 | 新手指南 | 系統 | login.howto | not-handled |  |
| 31 | 推薦任務 | 任務情報 | quest.recommended | client-local-no-server-needed |  |
| 32 | 隱私政策 | 系統 | sys.web | out-of-scope-single-player |  |
| 33 | 任務搜尋器 | 任務情報 | duty.finder | not-handled |  |
| 34 | 角色設定 | 系統 | sys.config | client-local-no-server-needed |  |
| 35 | 傳送 | 地圖&移動 | travel.teleport | works-by-test-aid-only |  |
| 36 | 返回 | 地圖&移動 | travel.return | works-by-test-aid-only |  |
| 37 | 許可證 | 系統 | sys.web | out-of-scope-single-player |  |
| 38 | 筆記 |  | sys.config | client-local-no-server-needed | menu group header |
| 39 | 社交 |  | social.lists | out-of-scope-single-player | menu group header |
| 40 | 系統 |  | sys.config | client-local-no-server-needed | menu group header |
| 41 | 魚類圖鑑 | 手冊管理 | coll.logs | not-handled |  |
| 42 | 搭檔 | 角色 | social.chocobo | not-handled |  |
| 43 | 任務輔助 |  | duty.support | code-only-never-run |  |
| 44 | 房屋 | 社交 | housing.all | not-handled |  |
| 45 | 顯示設定 |  | sys.config | client-local-no-server-needed |  |
| 46 | 聲音設定 |  | sys.config | client-local-no-server-needed |  |
| 47 | 圖像設定 |  | sys.config | client-local-no-server-needed |  |
| 48 | 滑鼠設定 |  | sys.config | client-local-no-server-needed |  |
| 50 | 其他設定 |  | sys.config | client-local-no-server-needed |  |
| 51 | 操作設定 |  | sys.config | client-local-no-server-needed |  |
| 52 | 介面設定 |  | sys.config | client-local-no-server-needed |  |
| 53 | 名牌設定 |  | sys.config | client-local-no-server-needed |  |
| 54 | 快速鍵設定 |  | sys.config | client-local-no-server-needed |  |
| 55 | 訊息視窗設定 |  | sys.config | client-local-no-server-needed |  |
| 56 | PvP資料 | 角色 | pvp.all | out-of-scope-single-player |  |
| 57 | 隊員招募 | 小隊 | social.party_tools | not-handled |  |
| 58 | 場地標記 | 小隊 | social.party_tools | not-handled |  |
| 59 | 準備確認 | 小隊 | social.party_tools | not-handled |  |
| 60 | 挑戰筆記 | 手冊管理 | coll.logs | not-handled |  |
| 61 | 坐騎一覽 | 角色 | coll.mount_guide | not-handled |  |
| 62 | 寵物一覽 | 角色 | social.minion | not-handled |  |
| 63 | 協助工具設定 |  | sys.config | client-local-no-server-needed |  |
| 64 | 探索筆記 | 手冊管理 | coll.logs | not-handled |  |
| 65 | 金碟遊樂園 | 角色 | coll.goldsaucer | not-handled |  |
| 66 | 貨幣一覽 | 角色 | inv.display | code-only-never-run | gil shows on the HUD (frame); the currency window itself was never captured |
| 67 | 風脈泉 | 地圖&移動 | move.fly | code-only-never-run |  |
| 68 | 資訊中心 | 系統 | sys.web | out-of-scope-single-player |  |
| 69 | 管弦樂琴樂譜集 | 手冊管理 | coll.orchestrion | not-handled |  |
| 70 | 初學者學堂 | 任務情報 | duty.novice | not-handled |  |
| 71 | 物品設定 |  | sys.config | client-local-no-server-needed |  |
| 72 | 大型任務搜尋器 | 任務情報 | duty.raidfinder | not-handled |  |
| 73 | 戰鬥開始倒數 | 小隊 | social.party_tools | not-handled |  |
| 74 | 戰友列表 | 社交 | social.lists | out-of-scope-single-player |  |
| 75 | 坐騎速度 | 地圖&移動 | move.mount_speed | not-handled |  |
| 76 | 任務回顧 | 任務情報 | quest.cutscene | code-only-never-run | Duty recorder / quest log replay: no handler (mapped to the cutscene row only for its event packets) |
| 77 | 陸行鳥鞍囊 | 角色 | inv.saddlebag | not-handled |  |
| 78 | 戰隊 | 社交 | social.lists | out-of-scope-single-player |  |
| 79 | 記錄準備確認 | 小隊 | social.party_tools | not-handled |  |
| 80 | 跨界通訊貝 | 社交 | social.lists | out-of-scope-single-player |  |
| 81 | 青魔法書 | 角色 | coll.bluemage | not-handled |  |
| 82 | 親信戰友 | 任務情報 | duty.trust | not-handled |  |
| 83 | 顏色主題設定 |  | sys.config | client-local-no-server-needed |  |
| 84 | F.A.T.E.完成度 | 地圖&移動 | coll.logs | not-handled |  |
| 85 | 同好會 | 社交 | social.lists | out-of-scope-single-player |  |
| 86 | 同好招募 | 社交 | social.lists | out-of-scope-single-player |  |
| 87 | 重要物品 | 任務情報 | inv.display | code-only-never-run | key items window never captured |
| 88 | 昔日重現模式 | 任務情報 | quest.replay | not-handled |  |
| 89 | 時尚配件 | 角色 | coll.mount_guide | not-handled |  |
| 90 | 官方網站 | 系統 | sys.web | out-of-scope-single-player |  |
| 91 | 劇情輔助器 | 任務情報 | duty.support | code-only-never-run |  |
| 92 | 肖像列表 | 角色 | char.plate | not-handled |  |
| 93 | 冒險者銘牌 | 角色 | char.plate | not-handled |  |
| 94 | 特殊迷宮探索器 | 任務情報 | duty.raidfinder | not-handled |  |
| 95 | 臉部配件 | 角色 | coll.mount_guide | not-handled |  |
| 96 | 禁音名單 | 社交 | social.lists | out-of-scope-single-player |  |
| 97 | 過濾詞 | 社交 | social.lists | out-of-scope-single-player |  |

## GeneralAction (every named TC row)

| id | TC name | Action | UnlockLink | maps to | status |
|---|---|---|---|---|---|
| 1 | 自動攻擊 | 0 | 0 | combat.autoattack | code-only-never-run |
| 2 | 跳躍 | 0 | 0 | move.jump | client-local-no-server-needed |
| 3 | 極限爆發 | 0 | 0 | combat.limitbreak | not-handled |
| 4 | 衝刺 | 3 | 0 | move.sprint | code-only-never-run |
| 5 | 分解 | 0 | 95 | char.materia | not-handled |
| 6 | 修理 | 0 | 0 | char.repair | not-handled |
| 7 | 傳送 | 5 | 4 | travel.teleport | works-by-test-aid-only |
| 8 | 返回 | 6 | 1 | travel.return | works-by-test-aid-only |
| 9 | 隨機坐騎 | 0 | 0 | move.mount_ground | not-handled |
| 10 | 隨機寵物 | 0 | 0 | social.minion | not-handled |
| 12 | 鑲嵌魔晶石 | 0 | 11 | char.materia | not-handled |
| 13 | 鑲嵌魔晶石II | 0 | 12 | char.materia | not-handled |
| 14 | 精製魔晶石 | 0 | 13 | char.materia | not-handled |
| 15 | 染色 | 0 | 14 | char.glamour | not-handled |
| 16 | 從左至右切換敵人 | 0 | 0 | combat.targeting | not-handled |
| 17 | 從右至左切換敵人 | 0 | 0 | combat.targeting | not-handled |
| 18 | 放置 | 0 | 0 | ga.putdown | not-handled |
| 19 | 解讀 | 1694 | 25 | craft.treasure | not-handled |
| 20 | 挖掘 | 1695 | 25 | craft.treasure | not-handled |
| 21 | 精選 | 0 | 256 | char.materia | not-handled |
| 22 | 武具投影 | 0 | 15 | char.glamour | not-handled |
| 23 | 跳下 | 0 | 0 | move.mount_ground | works-by-test-aid-only |
| 24 | 隨機飛行坐騎 | 0 | 0 | move.fly | code-only-never-run |
| 25 | 投影範本 | 0 | 15 | char.glamour | not-handled |
| 26 | 任務指令1 | 0 | 0 | duty.instance | not-handled |
| 27 | 任務指令2 | 0 | 0 | duty.instance | not-handled |
| 28 | 收回 | 0 | 0 | coll.mount_guide | not-handled |
| 29 | 特殊快速鍵技能排序 | 0 | 0 | sys.config | client-local-no-server-needed |
| 30 | 特殊快速鍵技能排序 | 0 | 0 | sys.config | client-local-no-server-needed |
| 31 | 輔助技能1 | 0 | 537 | duty.support | code-only-never-run |
| 32 | 輔助技能2 | 0 | 537 | duty.support | code-only-never-run |
| 33 | 輔助技能3 | 0 | 537 | duty.support | code-only-never-run |
| 34 | 輔助技能4 | 0 | 537 | duty.support | code-only-never-run |
| 35 | 輔助技能5 | 0 | 537 | duty.support | code-only-never-run |
| 36 | 目標・攻擊 | 0 | 0 | social.party_tools | not-handled |
| 37 | 目標・牽制 | 0 | 0 | social.party_tools | not-handled |
| 38 | 目標・禁止 | 0 | 0 | social.party_tools | not-handled |
| 39 | 目標・方塊 | 0 | 0 | social.party_tools | not-handled |
| 40 | 目標・圓圈 | 0 | 0 | social.party_tools | not-handled |
| 41 | 目標・十字 | 0 | 0 | social.party_tools | not-handled |
| 42 | 目標・三角 | 0 | 0 | social.party_tools | not-handled |

## Text commands (TextCommand sheet, grouped by mechanism)

- **emote** (268, status code-only-never-run/not-handled): /aback /adventoflight /airquotes /alert /allsaintscharm /amazed /angry /annoyed /atease /attend /attention /backflip /balldance /battlestance /beam /beckon /beesknees /biggrin /blowbubbles /blowkiss /blush /bombdance /bouquet /bow /box /boxstep /breakfast /breathcontrol /changepose /charmed /cheer /cheerjump /cheerjumpgreen /cheeron /cheeronbright /cheerwave /cheerwaveviolet /chuckle /clap /clutchhead /comfort /concentrate /confirm /congratulate /consider /content /converse /crimsonlotus /cry /dance /dazed /deny /deride /determined /disappointed /disturbed /dote /doubt /doze /draw /earwiggle /easternbow /easterndance /easterngreeting /easternstretch /eatapple /eatchicken /eatchocolate /eategg /eatpizza /eatpumpkincookie /eatriceball /elucidate /embrace /endure /eureka /examineself /facepalm /fakesmile /fistbump ...
- **config/ui** (62, status client-local-no-server-needed): /actionerror /alarm /ambientsounds /away /bahamutsize /battleeffect /bgm /busy /characterconfig /chatlog /clearlog /cleartellhistory /colorfiltering /crosshotbar /crosshotbardisplay /crosshotbartype /egiglamour /graphicpresets /groundclick /grouppose /hotbar /hud /hudlayout /hudreset /idlingcamera /jobhudmode /keybind /logcolor /lookingformeld /lookingforparty /macrocancel /macroerror /macroicon /macrolock /macros /mastervolume /nameplatedisp /performsounds /petmirage /petsize /pvpcrosshotbar /pvphotbar /quickchat /recast /recasterror /record /returnerstatusoff /roleplaying /soundeffects /soundeffectsother /soundeffectsparty /soundeffectsself /statusoff /systemconfig /systemsounds /systemsoundsspeaker /tiltcamera /uireset /uiscale /visualalerts /voice /wait
- **windows** (44, status client-local-no-server-needed/code-only-never-run/not-handled/out-of-scope-single-player/unmapped (see group)): /achievements /actionlist /adventurerplate /blacklist /bluespellbook /challengelog /character /collection /companion /contactlist /craftinglog /cwlinkshellcmd /emotelist /fellowship /fellowshipfinder /fishguide /fishinglog /freecompanycmd /friendlist /gatheringlog /goldsaucer /housing /huntinglog /journal /linkshellcmd /map /minion /minionguide /mountguide /mutelist /orchestrion /playguide /playtime /portrait /pvpprofile /pvpteam /pvpteamcmd /recommended /search /searchcomment /sightseeinglog /termfilter /timers /title
- **chat** (32, status code-only-never-run/not-handled/out-of-scope-single-player): /alliance /beginner /beginnerchannel /beginnerchannelinvitation /beginnerchannelleave /beginnerstatus /cwlinkshell /cwlinkshell1 /cwlinkshell2 /cwlinkshell3 /cwlinkshell4 /cwlinkshell5 /cwlinkshell6 /cwlinkshell7 /cwlinkshell8 /echo /freecompany /linkshell /linkshell1 /linkshell2 /linkshell3 /linkshell4 /linkshell5 /linkshell6 /linkshell7 /linkshell8 /party /reply /say /shout /tell /yell
- **other** (27, status client-local-no-server-needed/not-handled/out-of-scope-single-player/unmapped (see group)): //eventReset //setGearset /activehelp /automove /check /dice /duelswitch /emote /emotelog /facecamera /follow /gcsalute /generaldutykey /legacymark /linkline /magiaattack /magiaauto /magiadefense /magialeft /magiaright /meldrequest /random /rclickbattlenpc /rclickminion /rclickpc /trade /vieraears
- **targeting** (20, status not-handled): /assist /autofacetarget /autolockon /autotarget /autotargetpriority /battletarget /facetarget /focustarget /lockon /nexttarget /previoustarget /target /targetenemy /targetlastenemy /targetlasttarget /targetline /targetnpc /targetpc /targetring /targetself
- **party/markers** (16, status not-handled): /countdown /decline /invite /join /kick /leader /leave /marking /notready /partycmd /partyfinder /partysort /ready /readycheck /recordready /waymark
- **inventory/gear** (14, status code-only-never-run/not-handled/unmapped (see group)): /armourychest /currency /displayarms /displayhead /facewear /facewearlist /fashion /fashionguide /gearset /inventory /itemsearch /itemsort /keyitem /saddlebag
- **actions** (8, status code-only-never-run/not-handled/out-of-scope-single-player/run-live-log-only): /action /additionalaction /addpvpaction /blueaction /companionaction /generalaction /petaction /pvpaction
- **travel/mount** (7, status code-only-never-run/not-handled/unmapped (see group)): /aethercurrent /mount /mountbgm /mountspeed /return /ridepillion /teleport
- **system** (6, status not-handled/unmapped (see group)): /? /logout /newgame+ /officialsite /patchnote /shutdown
- **duty** (4, status not-handled/unmapped (see group)): /dutyfinder /instance /levelsync /raidfinder
- **weapon** (2, status not-handled/unmapped (see group)): /autosheathe /battlemode

`other` = not matched by a group rule (mostly emote aliases not linked through Emote Column10, or rare tools); review before implementing.

## Front <-> rules silent drops (link_diff.py)

- front sends with no rules `case`: ['quest-battle', 'travel-result', 'zone'] (`zone`/`travel-result` are rules->front shapes built in travel_flow.py, false positives; `quest-battle` is a design-only message in scene_flow.py with no rules case: a real drop if that path is enabled).
- rules types with no front `r_*` handler: ['command', 'confirm', 'duty-op', 'hello', 'pos', 'ready', 'request', 'select-failed', 'travel-op'] (mostly self-test JSON the host builds for itself; `select-failed` is consumed by `Link.select_error`).

