# E16 one-shot live batch for the next display session (see work\e16\README-live-batch.md). Zero input: every run is driven by the
# control file (labelled TESTAID lines through work\e13\drive.py) or by the rules host alone. NOT RUN by E16 (no display that night);
# validated only with -WhatIf.
#   powershell -NoProfile -ExecutionPolicy Bypass -File work\e16\live-batch.ps1 -WhatIf        # plan + checks, starts nothing
#   powershell -NoProfile -ExecutionPolicy Bypass -File work\e16\live-batch.ps1                # the batch (owner present, TV on)
#   ... -Only a4,p1                                                                            # a subset, in batch order
# Guarantees: refuses without a physical display (work\original-client-run\display_check.ps1, read-only) before every run; aborts the
# whole batch at once when a launch shows the DirectX dialog (work\e16\dx_watch.py terminates that game, never clicks it); per-run
# state folders state\original-client-runs\e16-<id>-<stamp> (copied, sources never written; the owner's state\original-client is
# never used); E14_NET_GUARD=1 + run_e1 connection watch (non-loopback -> game killed); watchdog per game process; port 17431 never
# used; after every run: no listener on 54994-54996, no game process, else the batch stops. Frames -> evidence\original-client\e16-*.png.
# Result table: work\e16\live-batch-result.md (one page).
# E18: -Prefix names runs/frames/state (<prefix>-<id>; e16 frames are never overwritten by an e18 rerun), -Result the result page.
param([switch]$WhatIf, [switch]$AssumeDisplay, [string[]]$Only = @(), [switch]$NoKeepDisplayOn, [string]$Prefix = 'e16', [string]$Result = '')
$ErrorActionPreference = 'Stop'
$root = 'D:\Download\remake'; $run = "$root\work\original-client-run"; $e16 = "$root\work\e16"
$py = "$root\work\original-client-study\venv\Scripts\python.exe"
$ev = "$root\evidence\original-client"
if (-not $Result) { $Result = "$e16\live-batch-result.md" }
if ($AssumeDisplay -and -not $WhatIf) { 'AssumeDisplay is only allowed with -WhatIf'; exit 2 }
. "$run\display_check.ps1"

# ------------------------------------------------------------------ the runs (batch order)
$common = '--bridge-player-cast queue --client-replies on --e3-load all --e3-move --e3-allies --e3-party partylist'
$runs = @(
  # ---- E20 batch 2 (owner click test 2026-12-08). Zero input: TESTAID control lines only; the client's own clicks (accept, Revive dialog,
  # shop sell) are replaced by labelled test aids (evtalk / test death-return). Frames -> evidence\original-client\e20-<id>-NNN.png
  @{ Id='eq1'; Purpose='E20 item 1: 雅雅凱 SwitchTalk 0x1F000B nested DefaultTalk text, PlayerSetup first class (quest marker over 雅雅凱), 65881 offer scene'
     Src='state\original-client-runs\e15-a4'; Chara=''; BridgeArgs='--territory 130'; Seconds=130; ShotEvery=1; Shots=125
     Env=@{ OF_SCENES_NEW='1'; OF_QUEST_ALLOW_HANDOVER='1'; OF_TEST_TOWN_POS='-196.0,18.46,62.5' }; Accept=$false
     Drive=@('8:auto off', '20:travel evtalk 1002279 2031627', '50:travel evfinish', '60:travel evtalk 1002279 65881', '110:travel evfinish')
     Grep=@('TRAVEL TESTAID travel evtalk', 'EVENTS', 'EventStart', 'EventPlay', 'quest-op', 'first class', 'PlayerSetup') }
  @{ Id='eq2'; Purpose='E20 item 1: 65881 offer scene alone beside 雅雅凱 (no SwitchTalk box in front of it)'
     Src='state\original-client-runs\e15-a4'; Chara=''; BridgeArgs='--territory 130'; Seconds=100; ShotEvery=1; Shots=95
     Env=@{ OF_SCENES_NEW='1'; OF_QUEST_ALLOW_HANDOVER='1'; OF_TEST_TOWN_POS='-196.0,18.46,62.5' }; Accept=$false
     Drive=@('8:auto off', '20:travel evtalk 1002279 65881', '85:travel evfinish')
     Grep=@('TRAVEL TESTAID travel evtalk', 'EVENTS', 'op=710', 'op=486', 'quest-op') }
  @{ Id='eq3'; Purpose='E21 quest flow end-to-end without clicks: 65881 accept, talk, kills (test questkill), report; clicks replaced by injected EventReturn (travel evreturn)'
     Src='state\original-client-runs\e15-a4'; Chara=''; BridgeArgs='--territory 130'; Seconds=135; ShotEvery=1; Shots=130
     Env=@{ OF_SCENES_NEW='1'; OF_QUEST_ALLOW_HANDOVER='1'; OF_TEST_TOWN_POS='-196.0,18.46,62.5' }; Accept=$false
     Drive=@('8:auto off', '15:travel evtalk 1002279 65881', '25:travel evreturn 0 1', '33:travel evreturn 1',
             '45:travel setpos -238.5 18.7 83.5', '52:travel evtalk 1001709 65881', '62:travel evreturn 3',
             '70:test questkill 262 3', '72:test questkill 632 3', '74:test questkill 318 3',
             '84:travel setpos -248.0 18.0 79.5', '92:travel evtalk 1001708 65881', '102:travel evreturn 4 1', '125:travel evfinish')
     Grep=@('TRAVEL TESTAID', 'EVENTS', 'op=710', 'quest-op', 'quest-result', 'quest-update', 'QuestActiveList', 'QuestTracker', 'WARP') }
  @{ Id='eop'; Purpose='E21 C: opening territory 182 (w1t1_opening) served at the inferred entry, opening 0x130003 scene 0/1 probe (EventStart type 15)'
     Src='state\original-client-runs\e15-a4'; Chara=''; BridgeArgs='--territory 182'; Seconds=110; ShotEvery=1; Shots=105
     Env=@{ OF_TEST_TOWN_POS='40.211,4.0,-151.389' }; Accept=$false
     Drive=@('8:auto off', '15:travel evopen 0x130003 0', '45:travel evfinish', '52:travel evopen 0x130003 1 0x2000', '85:travel evfinish')
     Grep=@('TRAVEL TESTAID', 'EVENTS', 'op=710', 'EventStart', 'EventPlay', 'EventFinish', 'REPLY 479', 'InitZone') }
  @{ Id='estore'; Purpose='E21 store lane zero-input: crystals 36656 granted (TEST AID), store balance/buy (chat test aid), item use -> unlock ACS 271/945/919/41/903 + log rows on screen, minion CT 102 -> AC 270, facewear CT 455 -> AC 944, store open away from a bed (M2, option-B patch M1), then a zone change (minion re-send)'
     Src='state\original-client-runs\e15-a4'; Chara=''; BridgeArgs='--territory 130'; Seconds=150; ShotEvery=1; Shots=145
     Env=@{ OF_TEST_TOWN_POS='-140.5,-3.15,-160.0'; OF_STORE='1'; OF_STORE_FITTING_PATCH='1'; OF_QUEST_TEST_AID='1' }; Accept=$false
     Drive=@('8:auto off', '12:grant 36656 5000', '18:store balance', '22:store buy 6165', '26:store buy 44261', '30:store buy 23333', '34:store buy 12041',
             '38:store buy 6002', '44:itemuse 6165', '50:itemuse 44261', '56:itemuse 23333', '62:itemuse 12041', '68:itemuse 6002', '74:itemuse 6165',
             '80:storect 102 4', '88:storect 455 0 25', '96:store open', '112:travel attune 35', '116:travel aethernet 9 35')
     Grep=@('STORE', 'ITEM TESTAID', 'item-result', 'inv-loot', 'LogMessage', 'ACS', 'launch-patch', 'AC 270', 'FinishZoning') }
  @{ Id='estore2'; Purpose='E21 store persistence after relog: the estore end state logs in again; PlayerSetup unlock bits (minion 0x60b, glasses 0x2fd, links 0x363, orchestrion 0x9dd, mounts 0x2cc) patched from the saved store state'
     Src='EST_SRC'; Chara=''; BridgeArgs='--territory 130'; Seconds=60; ShotEvery=2; Shots=28
     Env=@{ OF_TEST_TOWN_POS='-140.5,-3.15,-160.0'; OF_STORE='1' }; Accept=$false
     Drive=@('8:auto off', '14:store balance', '20:storect 102 4')
     Grep=@('STORE', 'PlayerSetup', 'AC 270') }
  @{ Id='store-page'; Purpose='E21 store DELTA 8 P0/P2: OF_STORE_PAGE=1 injects the 商城 sheet pages (cave 0x1fcdec0, hook 0x1f561bf); the chat route (test aid storepage) sends EventStart/EventPlay of InclusionShop handler 0x3A000C 3801100 with the player as target: does the client open it or drop it (unregistered handler, MS 0xb726b0)?'
     Src='EST_SRC'; Chara=''; BridgeArgs='--territory 130'; Seconds=70; ShotEvery=1; Shots=65
     Env=@{ OF_TEST_TOWN_POS='-140.5,-3.15,-160.0'; OF_STORE='1'; OF_STORE_PAGE='1' }; Accept=$false
     Drive=@('8:auto off', '12:store balance', '18:storepage', '40:storepage')
     Grep=@('STORE', 'EventStart', 'EventPlay', 'op=710', 'op=711', 'launch-patch', 'store-page', 'EVENT') }
  @{ Id='store-web'; Purpose='E21 store DELTA 9 W0/W3: OF_STORE_WEB=1 starts the loopback store page (127.0.0.1:17480, per-launch token) and redirects WebURL rows; webstate/webbuy = TEST AID real HTTP requests through the same gates (no browser): buy 12066, owned 6165, owned mount 6002, three 1000 mounts then 5282'
     Src='EST_SRC'; Chara=''; BridgeArgs='--territory 130'; Seconds=80; ShotEvery=1; Shots=75
     Env=@{ OF_TEST_TOWN_POS='-140.5,-3.15,-160.0'; OF_STORE='1'; OF_STORE_WEB='1' }; Accept=$false
     Drive=@('8:auto off', '12:store balance', '16:webstate', '20:webbuy 12066', '26:webbuy 6165', '30:webbuy 6002', '34:webbuy 6006', '38:webbuy 6007', '42:webbuy 7553', '46:webbuy 8207', '52:webstate')
     Grep=@('STORE', 'launch-patch', 'LogMessage', 'inv-') }
  @{ Id='store-overlay'; Purpose='E21 store DELTA 10 V2/V5: OF_STORE_OVERLAY=1, storeweb = TEST AID chat `store web` toggle: overlay (system Edge app mode in a Job, owned by the game window) open, buy through HTTP, close, open again and left open when the game ends (no msedge / profile left)'
     Src='EST_SRC'; Chara=''; BridgeArgs='--territory 130'; Seconds=70; ShotEvery=1; Shots=65
     Env=@{ OF_TEST_TOWN_POS='-140.5,-3.15,-160.0'; OF_STORE='1'; OF_STORE_WEB='1'; OF_STORE_OVERLAY='1' }; Accept=$false
     Drive=@('8:auto off', '12:store balance', '18:storeweb', '28:webbuy 12066', '36:storeweb', '44:storeweb')
     Grep=@('STORE', 'launch-patch', 'overlay') }
  @{ Id='eat'; Purpose='E21 A1-A6 attune probes (EventAction 19 cast via ACS 522 / AC 921, cancel AC 15, ACS 509, notice 484/271, shard scene 3) + B1 aethernet VFX 112 to 131'
     Src='state\original-client-runs\e15-a4'; Chara=''; BridgeArgs='--territory 130'; Seconds=125; ShotEvery=1; Shots=120
     Env=@{ OF_TEST_TOWN_POS='-140.5,-3.15,-160.0'; OF_AETHERNET_FX='1' }; Accept=$false
     Drive=@('8:auto off', '12:acs 3 1 19', '22:ac player 3 1 19', '32:acs 3 1 19', '34:ac player 15 0x219 4 19 0', '42:acs 509 9',
             '48:rawop 484 player 0900050000010000 01000000 00000000', '56:rawop 484 player 0900050000000000 00000000 00000000',
             '64:rawop 271 player 0900050000010000 01000000 00000000', '72:travel evscene 0x50009 3 0x1', '82:travel evfinish',
             '86:travel attune 35', '90:travel aethernet 9 35')
     Grep=@('FREEFORM', 'TRAVEL', 'ZONE', 'EVENTS', 'op=710', 'LogMessage', 'aethernet FX') }
  @{ Id='eq4'; Purpose='E21 65881 report scene 4 in a fresh session (eq3 end state, quest at seq 255): does the reward dialogue play when no earlier scene is stuck? then the injected reward return completes it'
     Src='state\original-client-runs\e21-eq3-1796723888'; Chara=''; BridgeArgs='--territory 130'; Seconds=110; ShotEvery=1; Shots=105
     Env=@{ OF_SCENES_NEW='1'; OF_QUEST_ALLOW_HANDOVER='1'; OF_TEST_TOWN_POS='-248.0,18.0,79.5' }; Accept=$false
     Drive=@('8:auto off', '12:travel setpos -248.0 18.0 79.5', '20:travel evtalk 1001708 65881', '60:travel evreturn 4 1', '95:travel evfinish')
     Grep=@('TRAVEL TESTAID', 'EVENTS', 'op=710', 'quest-op', 'quest-result', 'UpdateQuest', 'QuestCompleteList', 'inv-loot', 'reward') }
  @{ Id='ecc'; Purpose='E21 E: guild join 65718 (questop test aid) unlocks CNJ, grant CNJ weapon 1995, equip it -> class change THM->CNJ (126 + re-zone), then back with 2055'
     Src='state\original-client-runs\e21-eq3-1796723888'; Chara=''; BridgeArgs='--territory 130'; Seconds=130; ShotEvery=1; Shots=125
     Env=@{ OF_QUEST_TEST_AID='1'; OF_TEST_TOWN_POS='-196.0,18.46,62.5' }; Accept=$false
     Drive=@('8:auto off', '15:questop complete 65718 1000323 0', '22:grant 1995 1', '30:invtest equip 1995', '75:invtest equip 2055')
     Grep=@('QUESTTEST', 'quest-result', 'INVTEST', 'class-change', 'class change', 'UpdateClassInfo', 'ZONE', 'GAUGE', 'inv-result') }
  @{ Id='est'; Purpose='E20 item 3: Sprint 50 / food 48 / gauge kept across a zone change (FinishZoning status resend), status-off gate'
     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141'; Seconds=110; ShotEvery=2; Shots=55; Env=@{}; Accept=$false
     Drive=@('8:auto off', '15:status 50 90', '18:status 48 1800', '30:travel to 140', '75:travel to 141')
     Grep=@('STATUS', 'ZONE change', 'FinishZoning', 'TRAVEL') }
  @{ Id='erg'; Purpose='E20 item 7: natural regen out of combat (+10 % HP/MP per 3 s), then a fight (+1 %), combat end: Conditions 792 InCombat clear, hate list empty, leash'
     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141 --start-near-monster'; Seconds=150; ShotEvery=2; Shots=75; Env=@{}; Accept=$false
     Drive=@('8:auto off', '15:test hurt-player', '45:auto on', '120:auto off')
     Grep=@('test-aid', 'COMBAT', 'CONDITIONS 792', 'HP player', 'hp ') }
  @{ Id='edr'; Purpose='E20 item 8: player KO (AC 14, SetMode 2), Revive dialog frame after 3 s, return (TESTAID = CT 200 arg 8) to the home point with 衰弱 43'
     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141'; Seconds=120; ShotEvery=1; Shots=115; Env=@{}; Accept=$false
     Drive=@('8:auto off', '15:test down-player', '40:test death-return', '90:test down-player', '110:test death-return')
     Grep=@('DEATH', 'death-return', 'weakness', 'REVIVE', 'ZONE change', 'TRAVEL') }
  @{ Id='edh'; Purpose='E20 item 8: home point set (TESTAID attune + sethome 9 Ul''dah), ACS 507, KO, return (TESTAID = CT 200 arg 8) -> zone to the home aetheryte'
     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141'; Seconds=110; ShotEvery=1; Shots=100; Env=@{}; Accept=$false
     Drive=@('8:auto off', '12:travel attune 9', '15:travel sethome 9', '20:travel state', '30:test down-player', '50:test death-return')
     Grep=@('DEATH', 'death-return', 'home point', 'ACS 507', 'ZONE change', 'TRAVEL result') }
  @{ Id='ebb'; Purpose='E20 item 4: shop window opened with a buy-back line (TESTAID bbfake: 221-param EventPlay, 255-capacity family) at 扎吉爾斯維爾德 0x40047'
     Src='state\original-client-runs\e15-a4'; Chara=''; BridgeArgs='--territory 130'; Seconds=100; ShotEvery=1; Shots=95
     Env=@{ OF_TEST_TOWN_POS='-161.2,12.6,3.2' }; Accept=$false
     Drive=@('8:auto off', '15:shop bbfake 4551 3 2', '20:travel evtalk 1001975 262215', '80:travel evfinish')
     Grep=@('SHOP TESTAID', 'TRAVEL TESTAID travel evtalk', 'EventPlay', 'op=710', 'op=486', 'shop') }
  @{ Id='erz'; Purpose='E20 item 8: raise by the healer companion (CNJ/WHM recruited) while the party fights; 衰弱 43 after the raise'
     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141 --start-near-monster'; Seconds=150; ShotEvery=1; Shots=140; Env=@{}; Accept=$false
     Drive=@('8:auto off', '12:recruit pld whm nin', '30:auto on', '55:test down-player', '140:auto off')
     Grep=@('DEATH', 'RAISE', 'weakness', 'raised', 'COMPANION') }
  @{ Id='efp'; Purpose='E20 item 5: flight regression probe in 140 (the owner tested in 140; E20 owner launcher opens every ARR field): InitZone 0x10, ACS 165, CT 616'
     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141'; Seconds=120; ShotEvery=2; Shots=60; Probe=$true
     Env=@{ OF_FLIGHT='1'; OF_FLIGHT_TEST_ZONES='134,135,137,138,139,140,141,145,146,147,148,152,153,154,155,156,180' }; Accept=$false
     Drive=@('8:auto off', '15:flight state', '25:travel unlock-mount 1', '30:travel mount 1', '50:travel to 140', '80:flight state', '95:travel mount 1', '110:flight state')
     Grep=@('E17 login InitZone flag 0x10', 'FLIGHT', 'TRAVEL result mount', 'ZONE change') }
  # ---- E19 batch 3: OF_DUTY director chain (work/original-client-run/duty_director.py), measurements 1-8 of work/lane-instance-wire/findings.md
  @{ Id='xdir'; Purpose='E19 OF_DUTY director chain: Sastasha (cfc 4) ACS100 -> CT801 -> 834 -> commence timer; wipe fade; clear banner+WinBGM 18; chest 240/940/926; ACS101 on leave'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141'; Seconds=180; ShotEvery=1; Shots=170; Env=@{ OF_DUTY='1'; OF_DUTY_WIPE_RESTART_S='6'; OF_DUTY_TREASURE_FADE_S='8' }; Accept=$false
     Drive=@('8:auto off', '15:duty start 4', '40:director state', '50:duty wipe', '75:duty clear', '100:duty coffer 1', '125:director treasure player 2 1', '132:director treasure open', '140:director treasure fade', '150:duty leave')
     Grep=@('DIRECTOR begin', 'DIRECTOR send', 'DIRECTOR client CT', 'DIRECTOR commence before', 'DIRECTOR TESTAID', 'DUTY result', 'ZONE change', 'BRIDGE ready') }
  @{ Id='xdir3'; Purpose='E19 clear variant B: 0x40000003 {1} instead of 0x40000002'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141'; Seconds=110; ShotEvery=1; Shots=100; Env=@{ OF_DUTY='1'; OF_DUTY_CLEAR_VARIANT='3' }; Accept=$false
     Drive=@('8:auto off', '15:duty start 4', '45:duty clear', '90:duty leave')
     Grep=@('DIRECTOR begin', 'DIRECTOR send', 'DIRECTOR client CT', 'DUTY result', 'ZONE change') }
  @{ Id='xdirq'; Purpose='E19 measurement 6: ACS100 type 0x8006 (no timer expected) vs 0x8003 test director in 141'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141'; Seconds=90; ShotEvery=1; Shots=85; Env=@{ OF_DUTY='1' }; Accept=$false
     Drive=@('8:auto off', '15:director init 0x80060001 1 0', '25:director commence 60', '38:director terminate', '48:director init 0x80030004 4 0', '58:director commence 60', '72:director terminate')
     Grep=@('DIRECTOR send', 'DIRECTOR client CT', 'DIRECTOR TESTAID') }
  # ---- E19 batch 2 (owner click-test fixes + Batch 1 rest). Pacing: new Lv1 characters in 140 (TEST AID OF_TEST_TERRITORY) vs 星點栗鼠 Lv1-2,
  # monster HP rule original-front-monster-hp-v2; then setlevel stages for the job x stage gauge table (GAUGE lines carry the 987 hex).
  @{ Id='xgla'; Purpose='E19 GLA Lv1 pacing + melee switch stall, then setlevel 15/35 gauge stages'; Src=''; Chara='gla-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=240; ShotEvery=3; Shots=80; Env=@{ OF_TEST_TERRITORY='140' }; Accept=$true
     Drive=@('150:setlevel 15', '190:setlevel 35'); Grep=@('EFFECT player', 'melee-intent-dropped', 'GAUGE', 'TEST LEVEL', 'STATUS player', 'TIMELINE kill', 'despawn') }
  @{ Id='xpgl'; Purpose='E19 PGL Lv1 pacing (A1 melee), then setlevel 15/35'; Src=''; Chara='pgl-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=240; ShotEvery=3; Shots=80; Env=@{ OF_TEST_TERRITORY='140' }; Accept=$true
     Drive=@('150:setlevel 15', '190:setlevel 35'); Grep=@('EFFECT player', 'melee-intent-dropped', 'GAUGE', 'TEST LEVEL') }
  @{ Id='xthm'; Purpose='E19 THM Lv1 pacing, then setlevel 15/35 (gauge AF/UI stages)'; Src=''; Chara='thm-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=240; ShotEvery=3; Shots=80; Env=@{ OF_TEST_TERRITORY='140' }; Accept=$true
     Drive=@('150:setlevel 15', '190:setlevel 35'); Grep=@('EFFECT player', 'GAUGE', 'TEST LEVEL') }
  @{ Id='ekit'; Purpose='E21 owner 2026-12-08 draft cancelled: THM Lv1 original kit (no draft offers/picks), casts per kill at 140, setlevel 12 teaches Blizzard II at once (RULES kit mode / original kit lines)'; Src=''; Chara='thm-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=200; ShotEvery=4; Shots=50; Env=@{ OF_TEST_TERRITORY='140' }; Accept=$true
     Drive=@('140:setlevel 12'); Grep=@('RULES kit mode', 'original kit', 'draft offer', 'EFFECT player', 'TEST LEVEL', 'level ') }
  @{ Id='xcnj'; Purpose='E19 CNJ Lv1 pacing, then setlevel 15/35 (lily stage)'; Src=''; Chara='cnj-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=240; ShotEvery=3; Shots=80; Env=@{ OF_TEST_TERRITORY='140' }; Accept=$true
     Drive=@('150:setlevel 15', '190:setlevel 35'); Grep=@('EFFECT player', 'GAUGE', 'TEST LEVEL') }
  @{ Id='xmrd'; Purpose='E19 MRD Lv1 pacing, then setlevel 35 (beast gauge stage)'; Src=''; Chara='mrd-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=210; ShotEvery=3; Shots=70; Env=@{ OF_TEST_TERRITORY='140' }; Accept=$true
     Drive=@('150:setlevel 35'); Grep=@('EFFECT player', 'GAUGE', 'TEST LEVEL') }
  @{ Id='xacn'; Purpose='E19 ACN Lv1 pacing, then setlevel 15/35 (aetherflow stage)'; Src=''; Chara='acn-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=210; ShotEvery=3; Shots=70; Env=@{ OF_TEST_TERRITORY='140' }; Accept=$true
     Drive=@('130:setlevel 15', '160:setlevel 35'); Grep=@('EFFECT player', 'GAUGE', 'TEST LEVEL') }
  @{ Id='xarc'; Purpose='E19 ARC Lv1 pacing, then setlevel 35 (repertoire stage)'; Src=''; Chara='arc-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=210; ShotEvery=3; Shots=70; Env=@{ OF_TEST_TERRITORY='140' }; Accept=$true
     Drive=@('150:setlevel 35'); Grep=@('EFFECT player', 'GAUGE', 'TEST LEVEL') }
  @{ Id='xs152'; Purpose='E19 S152 party (OF_PREPULL=0, 480 s): stalls, cancels, companion recover, player death cause'; Src='state\original-client-runs\e14-s152'; Chara=''
     BridgeArgs='--territory 152 --start-near-instance 3729746 --test-career-level 44 --roam'; Seconds=480; ShotEvery=4; Shots=120
     Env=@{ OF_FIELD_NONCE='e8seed2'; OF_PREPULL='0' }; Accept=$true; Drive=@('20:recruit'); Grep=@('companion-recover', 'replayed an ended run', 'COMPANION companion', 'SPAWN ally', 'DEATH', 'actor-downed') }
  @{ Id='xpre'; Purpose='E19 S152 with OF_PREPULL=1 (opt-in feature check)'; Src='state\original-client-runs\e14-s152'; Chara=''
     BridgeArgs='--territory 152 --start-near-instance 3729746 --test-career-level 44 --roam'; Seconds=300; ShotEvery=4; Shots=80
     Env=@{ OF_FIELD_NONCE='e8seed2'; OF_PREPULL='1' }; Accept=$true; Drive=@('20:recruit'); Grep=@('prepull-start', 'chain-none', 'companion-recover') }
  @{ Id='xduty'; Purpose='E19 OF_DUTY: Sastasha (cfc 4) start -> party fill -> clear -> coffer -> leave (TEST AID duty lines)'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141'; Seconds=240; ShotEvery=2; Shots=120; Env=@{ OF_DUTY='1' }; Accept=$false
     Drive=@('8:auto off', '15:duty start 4', '90:duty clear', '120:duty coffer 1', '160:duty leave')
     Grep=@('DUTY', 'InitDirector', 'DirectorVars', 'op=801', 'CT801', 'duty-result', 'TRAVEL arrive') }
  @{ Id='xq1'; Purpose='E19 quests: 雅雅凱 (1002279) beside the player; evtalk 65719 (guild join, instance target) then 65880 offer'; Src='state\original-client-runs\e15-a4'; Chara=''
     BridgeArgs='--territory 130'; Seconds=150; ShotEvery=1; Shots=140; Env=@{ OF_SCENES_NEW='1'; OF_QUEST_TEST_AID='1'; OF_QUEST_ALLOW_HANDOVER='1'; OF_TEST_TOWN_POS='-196.0,18.46,61.0' }; Accept=$false
     Drive=@('8:auto off', '15:travel evtalk 1002279 65719', '60:travel evfinish', '70:travel evtalk 1002279 65880', '120:travel evfinish')
     Grep=@('TRAVEL TESTAID travel evtalk', 'EventPlay', 'op=710', 'quest-op', 'SceneRun', 'no plan', 'guild-join') }
  @{ Id='xwea'; Purpose='E19 weather (InitZone + 233 test aid) and flight default-on (unlock-flight test aid)'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141'; Seconds=90; ShotEvery=2; Shots=45; Env=@{}; Accept=$false
     Drive=@('8:auto off', '20:weather 7 3', '35:weather now', '45:travel unlock-flight 141', '50:flight state')
     Grep=@('WEATHER', 'E17 flight state at login', 'FLIGHT state', 'FLIGHT ACS 165') }
  @{ Id='emact'; Purpose='E21 mount actions zero-input: starter chocobo 1, store mount 4 古卜 (action 2437 噴嚏, then a recast refusal), multi-seat 233 (8 seats), quest mount 6 魔導裝甲 (2434/2435); mountact = TEST AID decoded 473 type 1 (request INFERRED), reply Effect anim = action id'
     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141'; Seconds=130; ShotEvery=1; Shots=125; Env=@{}; Accept=$false
     Drive=@('8:auto off', '10:travel unlock-mount 1', '13:travel mount 1', '22:travel dismount', '28:travel unlock-mount 4', '31:travel mount 4', '40:mountact 2437', '42:mountact 2437', '50:travel dismount',
             '56:travel unlock-mount 233', '59:travel mount 233', '70:travel dismount', '76:travel unlock-mount 6', '79:travel mount 6', '88:mountact 2434', '96:mountact 2435', '104:mountact 2437', '112:travel dismount')
     Grep=@('MOUNTACT', 'TRAVEL result mount', 'TRAVEL result dismount', 'MOUNTS', 'BGM') }
  @{ Id='xmnt'; Purpose='E19 mount unlock (ACS 903) + mount speed link adaptation (questgrant 66260) + walk legs for speed.py'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141'; Seconds=100; ShotEvery=1; Shots=95; Env=@{ OF_QUEST_TEST_AID='1' }; Accept=$false
     Drive=@('8:auto off', '10:questgrant 66260', '14:travel unlock-mount 1', '18:travel mount 1', '26:travel walkto -97.25 10.32 282.56', '40:travel walkto -113.49 17.63 329.06', '54:travel dismount')
     Grep=@('MOUNTS', 'MOUNTSPEED', 'CLASSINFO', 'TRAVEL result mount accepted=True', 'TRAVEL result dismount') }
  # E19 smoke: the default path (existing career, auto-fight in the field), no test aid; checks the E19 rules/front changes did not break login or combat
  @{ Id='thm'; Purpose='E19 smoke: existing career login + auto-fight in 141 (no test aid)'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141 --start-near-monster'; Seconds=180; ShotEvery=3; Shots=60; Env=@{}; Accept=$true
     Drive=@(); Grep=@('CAST player', 'EFFECT player', 'CT3 ', 'CT104', 'CT105', 'CT306', 'CT500', 'ITEM ', 'GAUGE') }
  # E19: the exact switch set of work\e19\Play-OwnerTest.cmd (login + auto-fight must hold with them on) + the /say-equivalent test aids
  @{ Id='own'; Purpose='E19 owner-test switch set (handover, scenes-new, flight 141, owner aids): login + auto-fight in 141, grant potion + use via ACS 0x750 2'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141 --start-near-monster'; Seconds=180; ShotEvery=3; Shots=60
     Env=@{ OF_QUEST_ALLOW_HANDOVER='1'; OF_SCENES_NEW='1'; OF_FLIGHT='1'; OF_FLIGHT_TEST_ZONES='141'; OF_OWNER_TEST='1' }; Accept=$true
     Drive=@('10:grant 4551 3', '60:acs 0x750 2 4551 0x10000001', '140:auto off', '142:travel unlock-mount 1', '144:travel mount 1')
     Grep=@('CAST player', 'EFFECT player', 'ITEM ', 'CT3 ', 'inv-loot', 'TRAVEL result mount accepted=True', 'LOGOUT') }
  @{ Id='a4'; Purpose='teleport (Aetheryte 53) + Return cast-bar frames (redo of e15-a4)'; Src='state\original-client-runs\e15-a4'; Chara=''
     BridgeArgs='--territory 130'; Seconds=170; ShotEvery=0.5; Shots=320; Env=@{}; Accept=$false
     Drive=@('20:travel teleport 53', '90:travel sethome 9', '92:acs 507 9', '95:acs 0x750 1 6 0x10000001')
     Grep=@('TRAVEL client 473 teleport', 'TRAVEL result teleport-commit accepted=True', 'TRAVEL client 473 return', 'TRAVEL result return accepted=True', 'TRAVEL arrival failed') }
  @{ Id='p1'; Purpose='recruit PLD/SCH/NIN: party list icons, levels, HP, companion looks (redo of e15-p1)'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141 --start-near-monster'; Seconds=150; ShotEvery=2; Shots=75; Env=@{}; Accept=$false
     Drive=@('15:recruit pld sch nin')
     Grep=@('recruit pld sch nin', 'SPAWN ally', 'PARTY') }
  # E18: a new character enters its class start CITY (e16-cnj: 132, fight count 0); TEST AID OF_TEST_TERRITORY puts it in the field of its own
  # start region instead (CNJ: Gridania -> 148 黑衣森林中央林區; GLA: Ul'dah -> 140 西薩納蘭), next to a monster of its level (MoveNearMonster)
  @{ Id='cnj'; Purpose='new CNJ character in 148 (TEST AID OF_TEST_TERRITORY), auto-fight (ranged stand-off must equal E14)'; Src=''; Chara='cnj-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=240; ShotEvery=3; Shots=80; Env=@{ OF_TEST_TERRITORY='148' }; Accept=$true
     Drive=@(); Grep=@('RANGE player job', 'CAST player', 'EFFECT player', 'TEST AID OF_TEST_TERRITORY') }
  @{ Id='gla'; Purpose='new GLA character in 140 (TEST AID OF_TEST_TERRITORY), auto-fight (melee stand-off 2.0 m / reach 2.6 m)'; Src=''; Chara='gla-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=240; ShotEvery=3; Shots=80; Env=@{ OF_TEST_TERRITORY='140' }; Accept=$true
     Drive=@(); Grep=@('RANGE player job', 'CAST player', 'EFFECT player', 'melee', 'TEST AID OF_TEST_TERRITORY') }
  @{ Id='s152a'; Purpose='E10-S152 party scenario, OF_PREPULL=0 (control)'; Src='state\original-client-runs\e14-s152'; Chara=''
     BridgeArgs='--territory 152 --start-near-instance 3729746 --test-career-level 44 --roam'; Seconds=300; ShotEvery=3; Shots=100
     Env=@{ OF_FIELD_NONCE='e8seed2'; OF_PREPULL='0' }; Accept=$true; Drive=@('20:recruit'); Grep=@('chain-none', 'prepull-start', 'roam-start', 'COMPANION unavailable', 'COMPANION companion', 'SPAWN ally') }
  @{ Id='s152c'; Purpose='E18: s152a (OF_PREPULL=0) with a 480 s window: the 116.6 s fight of e18-s152a ran into the end of its 300 s window'; Src='state\original-client-runs\e14-s152'; Chara=''
     BridgeArgs='--territory 152 --start-near-instance 3729746 --test-career-level 44 --roam'; Seconds=480; ShotEvery=4; Shots=120
     Env=@{ OF_FIELD_NONCE='e8seed2'; OF_PREPULL='0' }; Accept=$true; Drive=@('20:recruit'); Grep=@('chain-none', 'prepull-start', 'roam-start', 'COMPANION unavailable', 'COMPANION companion', 'SPAWN ally') }
  @{ Id='s152b'; Purpose='E10-S152 party scenario, OF_PREPULL=1 (pre-pull on)'; Src='state\original-client-runs\e14-s152'; Chara=''
     BridgeArgs='--territory 152 --start-near-instance 3729746 --test-career-level 44 --roam'; Seconds=300; ShotEvery=3; Shots=100
     Env=@{ OF_FIELD_NONCE='e8seed2'; OF_PREPULL='1' }; Accept=$true; Drive=@('20:recruit'); Grep=@('chain-none', 'prepull-start', 'roam-start', 'COMPANION unavailable', 'COMPANION companion', 'SPAWN ally') }
  @{ Id='m1'; Purpose='M1 cutscene flags: travel evscene 66130 4 0xC01 vs flags 0 (TESTAID, target = the player)'; Src='state\original-client-runs\e15-a4'; Chara=''
     BridgeArgs='--territory 130'; Seconds=110; ShotEvery=0.5; Shots=200; Env=@{}; Accept=$false
     Drive=@('15:travel evscene 66130 4 0xC01', '45:travel evfinish', '55:travel evscene 66130 4 0', '85:travel evfinish')
     Grep=@('TRAVEL TESTAID travel evscene', 'EventPlay', 'op=710', 'CONDITIONS') }
  @{ Id='q1'; Purpose='OF_SCENES_NEW=1 (SceneRun hook; hand-over off): 65881 accept at 雅雅凱 (1002279) through the real Talk route (TESTAID evtalk) + scene 2 alone'; Src='state\original-client-runs\e15-a4'; Chara=''
     BridgeArgs='--territory 130'; Seconds=120; ShotEvery=1; Shots=110; Env=@{ OF_SCENES_NEW='1'; OF_QUEST_TEST_AID='1' }; Accept=$false
     Drive=@('15:travel evtalk 1002279 65881', '50:travel evfinish', '60:travel evscene 65881 2 0', '90:travel evfinish')
     Grep=@('TRAVEL TESTAID travel evtalk', 'EventPlay', 'op=710', 'quest-op', 'SCENES mode', 'SceneRun on', 'SceneRun over interaction') }
  # ---- E17 (code only, never run by E17): flight / dive / pillion measurements 1-7 of work/lane-flight/proposal.md. Zero input: TESTAID lines
  # and the read-only probe work\e17\flight_probe.py (run_e3 -FlightProbe -> logs\<run>-<stamp>-flight-probe.txt). See docs/original-client-play.md E17.
  @{ Id='f1'; Purpose='M1-M3 + dive link: OF_FLIGHT=1 with TEST AID zone 141 (login InitZone 0x12 -> PS+0x5e9 1), ACS 165 {0}/{1}, ACS 164 set 19; OF_DIVE=1 PlayerSetup link 340'
     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141'; Seconds=120; ShotEvery=2; Shots=60; Probe=$true
     Env=@{ OF_FLIGHT='1'; OF_FLIGHT_TEST_ZONES='141'; OF_DIVE='1' }; Accept=$false
     Drive=@('8:auto off', '25:flight canfly 0', '40:flight canfly 1', '55:flight canfly 0', '70:flight current 2818308 19', '85:flight state')
     Grep=@('E17 login InitZone flag 0x10 SET', 'FLIGHT TESTAID', 'FLIGHT state', 'E17 flight state at login') }
  @{ Id='f4'; Purpose='M4-M5: player Mount 814 (mode 4, +0x1cd2) and the E14 companion own-mount path (+0x22e8 of recruited BattleNpcs)'
     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141'; Seconds=150; ShotEvery=2; Shots=75; Probe=$true; Env=@{}; Accept=$false
     Drive=@('8:auto off', '15:recruit pld sch nin', '35:travel unlock-mount 1', '40:travel mount 1', '60:travel seat', '100:travel dismount')
     Grep=@('TRAVEL result mount accepted=True', 'TRAVEL result seat', 'TRAVEL result dismount') }
  @{ Id='f6'; Purpose='M6: OF_PILLION=1 board_steps on 雷格里亞TYPE-G (mount 151, ExtraSeats 3): passenger +0x2354==10, +0x2355==seat0+1, +0x88==owner, seat table'
     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141'; Seconds=150; ShotEvery=1; Shots=140; Probe=$true
     Env=@{ OF_PILLION='1' }; Accept=$false
     Drive=@('8:auto off', '15:recruit pld sch nin', '35:travel unlock-mount 151', '40:travel mount 151', '100:travel dismount')
     Grep=@('OF_PILLION auto-seat', 'TRAVEL result seat', 'TRAVEL result seat accepted=True', 'TRAVEL result dismount') }
  @{ Id='f7'; Purpose='M7: ACS 41 {340,1} (TESTAID dive unlock) -> UIState unlock link 340 (no OF_DIVE, so the login has it clear)'
     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141'; Seconds=90; ShotEvery=3; Shots=30; Probe=$true
     Env=@{ OF_FLIGHT='1' }; Accept=$false
     Drive=@('8:auto off', '30:dive unlock')
     Grep=@('FLIGHT TESTAID dive unlock') }
  # ---- E18: world name 巴哈姆特 (TC World 4033) and speed measurements (zero input; TEST AID walkto = the client's own MoveTo, ACS 0x751)
  @{ Id='w1'; Purpose='character select (no login): world column of 5 lobby records saved with the old world 63 must read 巴哈姆特'
     Src='state\original-client-runs\e12-l1'; Lobby='state\original-client-runs\e12-l1'; Select=$true; Chara=''; BridgeArgs='--territory 130'
     Seconds=70; ShotEvery=2; Shots=34; Env=@{}; Accept=$false; Drive=@(); Grep=@('DistWorldInfo', 'chara entry slot') }
  @{ Id='w2'; Purpose='login of slot 0 of the same 5-record lobby file (worldId 63 saved): HUD top-right world must read 巴哈姆特'
     Src='state\original-client-runs\e12-l1'; Lobby='state\original-client-runs\e12-l1'; Chara=''; BridgeArgs='--territory 130'
     Seconds=60; ShotEvery=2; Shots=30; Env=@{}; Accept=$false; Drive=@('8:auto off'); Grep=@('CHARA SELECT', 'chara entry slot') }
  @{ Id='v2'; Purpose='mount 1 speed in 141 with TEST AID OF_TEST_503_EXTRA=66260 (MountSpeed quest of 141 marked complete in the 503 packet only) vs v1'
     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141'; Seconds=80; ShotEvery=2; Shots=40; Env=@{ OF_TEST_503_EXTRA='66260' }; Accept=$false
     Drive=@('8:auto off', '12:travel unlock-mount 1', '14:travel mount 1', '22:travel walkto -97.25 10.32 282.56', '34:travel walkto -113.49 17.63 329.06', '46:travel dismount')
     Grep=@('TEST AID OF_TEST_503_EXTRA', 'TRAVEL result mount accepted=True') }
  @{ Id='v1'; Purpose='speeds in 141 (49.3 m MoveTo legs): on foot, 衝刺 (client 473 via ACS 0x750 1 3), refused 2nd 衝刺 (recast), mount 1; HUD world (lobby default)'
     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141'; Seconds=130; ShotEvery=1; Shots=125; Env=@{}; Accept=$false
     Drive=@('8:auto off', '12:travel walkto -97.25 10.32 282.56', '26:travel walkto -113.49 17.63 329.06', '40:acs 0x750 1 3 0x10000001',
             '42:travel walkto -97.25 10.32 282.56', '50:acs 0x750 1 3 0x10000001', '53:travel walkto -113.49 17.63 329.06',
             '66:travel unlock-mount 1', '68:travel mount 1', '76:travel walkto -97.25 10.32 282.56', '88:travel walkto -113.49 17.63 329.06', '100:travel dismount')
     Grep=@('SPRINT client 473', 'SPRINT seq', 'TIMELINE sprint', 'TRAVEL result mount accepted=True', 'STATUS player') }
  # ---- E22 spec-rotation pacing matrix (9 classes x Lv1/10 at 140, Lv20/30/40/50 at 153); OF_TEST_GEAR=level (TEST AID): stats use the
  # level-typical recommended set after each setlevel (batch 1 of 2026-12-08 ran before this flag: starter gear)
  @{ Id='pthm1'; Purpose='E22 spec-rotation pacing THM Lv1 then Lv10 (setlevel + goto level) at 140, zero input'; Src=''; Chara='thm-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=150; ShotEvery=5; Shots=28; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='140' }; Accept=$true
     Drive=@('75:setlevel 10', '77:goto level'); Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'killed', 'STATS') }
  @{ Id='pthm2'; Purpose='E22 spec-rotation pacing THM Lv20/30/40/50 at 153 (OF_PREGRANT setlevel 20, then setlevel + goto level), zero input'; Src=''; Chara='thm-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=230; ShotEvery=5; Shots=44; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 20' }; Accept=$true
     Drive=@('80:setlevel 30', '82:goto level', '130:setlevel 40', '132:goto level', '180:setlevel 50', '182:goto level'); Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'killed', 'STATS', 'OF_PREGRANT') }
  @{ Id='pcnj1'; Purpose='E22 spec-rotation pacing CNJ Lv1 then Lv10 (setlevel + goto level) at 140, zero input'; Src=''; Chara='cnj-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=150; ShotEvery=5; Shots=28; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='140' }; Accept=$true
     Drive=@('75:setlevel 10', '77:goto level'); Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'killed', 'STATS') }
  @{ Id='pcnj2'; Purpose='E22 spec-rotation pacing CNJ Lv20/30/40/50 at 153 (OF_PREGRANT setlevel 20, then setlevel + goto level), zero input'; Src=''; Chara='cnj-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=230; ShotEvery=5; Shots=44; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 20' }; Accept=$true
     Drive=@('80:setlevel 30', '82:goto level', '130:setlevel 40', '132:goto level', '180:setlevel 50', '182:goto level'); Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'killed', 'STATS', 'OF_PREGRANT') }
  @{ Id='pgla1'; Purpose='E22 spec-rotation pacing GLA Lv1 then Lv10 (setlevel + goto level) at 140, zero input'; Src=''; Chara='gla-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=150; ShotEvery=5; Shots=28; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='140' }; Accept=$true
     Drive=@('75:setlevel 10', '77:goto level'); Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'killed', 'STATS') }
  @{ Id='pgla2'; Purpose='E22 spec-rotation pacing GLA Lv20/30/40/50 at 153 (OF_PREGRANT setlevel 20, then setlevel + goto level), zero input'; Src=''; Chara='gla-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=230; ShotEvery=5; Shots=44; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 20' }; Accept=$true
     Drive=@('80:setlevel 30', '82:goto level', '130:setlevel 40', '132:goto level', '180:setlevel 50', '182:goto level'); Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'killed', 'STATS', 'OF_PREGRANT') }
  @{ Id='pmrd1'; Purpose='E22 spec-rotation pacing MRD Lv1 then Lv10 (setlevel + goto level) at 140, zero input'; Src=''; Chara='mrd-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=150; ShotEvery=5; Shots=28; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='140' }; Accept=$true
     Drive=@('75:setlevel 10', '77:goto level'); Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'killed', 'STATS') }
  @{ Id='pmrd2'; Purpose='E22 spec-rotation pacing MRD Lv20/30/40/50 at 153 (OF_PREGRANT setlevel 20, then setlevel + goto level), zero input'; Src=''; Chara='mrd-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=230; ShotEvery=5; Shots=44; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 20' }; Accept=$true
     Drive=@('80:setlevel 30', '82:goto level', '130:setlevel 40', '132:goto level', '180:setlevel 50', '182:goto level'); Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'killed', 'STATS', 'OF_PREGRANT') }
  @{ Id='ppgl1'; Purpose='E22 spec-rotation pacing PGL Lv1 then Lv10 (setlevel + goto level) at 140, zero input'; Src=''; Chara='pgl-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=150; ShotEvery=5; Shots=28; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='140' }; Accept=$true
     Drive=@('75:setlevel 10', '77:goto level'); Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'killed', 'STATS') }
  @{ Id='ppgl2'; Purpose='E22 spec-rotation pacing PGL Lv20/30/40/50 at 153 (OF_PREGRANT setlevel 20, then setlevel + goto level), zero input'; Src=''; Chara='pgl-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=230; ShotEvery=5; Shots=44; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 20' }; Accept=$true
     Drive=@('80:setlevel 30', '82:goto level', '130:setlevel 40', '132:goto level', '180:setlevel 50', '182:goto level'); Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'killed', 'STATS', 'OF_PREGRANT') }
  @{ Id='parc1'; Purpose='E22 spec-rotation pacing ARC Lv1 then Lv10 (setlevel + goto level) at 140, zero input'; Src=''; Chara='arc-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=150; ShotEvery=5; Shots=28; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='140' }; Accept=$true
     Drive=@('75:setlevel 10', '77:goto level'); Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'killed', 'STATS') }
  @{ Id='parc2'; Purpose='E22 spec-rotation pacing ARC Lv20/30/40/50 at 153 (OF_PREGRANT setlevel 20, then setlevel + goto level), zero input'; Src=''; Chara='arc-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=230; ShotEvery=5; Shots=44; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 20' }; Accept=$true
     Drive=@('80:setlevel 30', '82:goto level', '130:setlevel 40', '132:goto level', '180:setlevel 50', '182:goto level'); Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'killed', 'STATS', 'OF_PREGRANT') }
  @{ Id='pacn1'; Purpose='E22 spec-rotation pacing ACN Lv1 then Lv10 (setlevel + goto level) at 140, zero input'; Src=''; Chara='acn-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=150; ShotEvery=5; Shots=28; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='140' }; Accept=$true
     Drive=@('75:setlevel 10', '77:goto level'); Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'killed', 'STATS') }
  @{ Id='pacn2'; Purpose='E22 spec-rotation pacing ACN Lv20/30/40/50 at 153 (OF_PREGRANT setlevel 20, then setlevel + goto level), zero input'; Src=''; Chara='acn-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=230; ShotEvery=5; Shots=44; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 20' }; Accept=$true
     Drive=@('80:setlevel 30', '82:goto level', '130:setlevel 40', '132:goto level', '180:setlevel 50', '182:goto level'); Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'killed', 'STATS', 'OF_PREGRANT') }
  @{ Id='plnc1'; Purpose='E22 spec-rotation pacing LNC Lv1 then Lv10 (setlevel + goto level) at 140, zero input'; Src=''; Chara='lnc-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=150; ShotEvery=5; Shots=28; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='140' }; Accept=$true
     Drive=@('75:setlevel 10', '77:goto level'); Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'killed', 'STATS') }
  @{ Id='plnc2'; Purpose='E22 spec-rotation pacing LNC Lv20/30/40/50 at 153 (OF_PREGRANT setlevel 20, then setlevel + goto level), zero input'; Src=''; Chara='lnc-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=230; ShotEvery=5; Shots=44; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 20' }; Accept=$true
     Drive=@('80:setlevel 30', '82:goto level', '130:setlevel 40', '132:goto level', '180:setlevel 50', '182:goto level'); Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'killed', 'STATS', 'OF_PREGRANT') }
  @{ Id='prog1'; Purpose='E22 spec-rotation pacing ROG Lv1 then Lv10 (setlevel + goto level) at 140, zero input'; Src=''; Chara='rog-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=150; ShotEvery=5; Shots=28; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='140' }; Accept=$true
     Drive=@('75:setlevel 10', '77:goto level'); Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'killed', 'STATS') }
  @{ Id='prog2'; Purpose='E22 spec-rotation pacing ROG Lv20/30/40/50 at 153 (OF_PREGRANT setlevel 20, then setlevel + goto level), zero input'; Src=''; Chara='rog-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=230; ShotEvery=5; Shots=44; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 20' }; Accept=$true
     Drive=@('80:setlevel 30', '82:goto level', '130:setlevel 40', '132:goto level', '180:setlevel 50', '182:goto level'); Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'killed', 'STATS', 'OF_PREGRANT') }
  @{ Id='eraise'; Purpose='E22 OF_RAISE_PROMPT: raise by the healer companion offers status 148 (dialog kind 2, needs a click to accept); expiry after 60 s removes it'
     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141 --start-near-monster'; Seconds=150; ShotEvery=5; Shots=28; Env=@{ OF_RAISE_PROMPT='1' }; Accept=$false
     Drive=@('8:auto off', '12:recruit pld whm nin', '30:auto on', '55:test down-player', '140:auto off')
     Grep=@('DEATH', 'RAISE offer', 'RAISE declined', 'RAISE accepted', 'STATUS player', 'raised') }
  # ---- E22 batch 3: one level per run (OF_PREGRANT setlevel before field entry; the mid-run setlevel + goto level of p*2 respawned every
  # monster under new actor ids and the client stopped sending requests for the stale target: e22-pthm1 batch 2, 47 no-request intents)
  @{ Id='plthm10'; Purpose='E22 spec-rotation pacing THM Lv10 at 140, level-typical gear (OF_PREGRANT setlevel 10, OF_TEST_GEAR=level), zero input'; Src=''; Chara='thm-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=120; ShotEvery=10; Shots=12; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='140'; OF_PREGRANT='setlevel 10' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR') }
  @{ Id='plthm20'; Purpose='E22 spec-rotation pacing THM Lv20 at 153, level-typical gear (OF_PREGRANT setlevel 20, OF_TEST_GEAR=level), zero input'; Src=''; Chara='thm-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=120; ShotEvery=10; Shots=12; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 20' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR') }
  @{ Id='plthm30'; Purpose='E22 spec-rotation pacing THM Lv30 at 153, level-typical gear (OF_PREGRANT setlevel 30, OF_TEST_GEAR=level), zero input'; Src=''; Chara='thm-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=120; ShotEvery=10; Shots=12; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 30' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR') }
  @{ Id='plthm40'; Purpose='E22 spec-rotation pacing THM Lv40 at 153, level-typical gear (OF_PREGRANT setlevel 40, OF_TEST_GEAR=level), zero input'; Src=''; Chara='thm-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=120; ShotEvery=10; Shots=12; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 40' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR') }
  @{ Id='plthm50'; Purpose='E22 spec-rotation pacing THM Lv50 at 153, level-typical gear (OF_PREGRANT setlevel 50, OF_TEST_GEAR=level), zero input'; Src=''; Chara='thm-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=120; ShotEvery=10; Shots=12; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 50' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR') }
  @{ Id='plcnj10'; Purpose='E22 spec-rotation pacing CNJ Lv10 at 140, level-typical gear (OF_PREGRANT setlevel 10, OF_TEST_GEAR=level), zero input'; Src=''; Chara='cnj-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=120; ShotEvery=10; Shots=12; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='140'; OF_PREGRANT='setlevel 10' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR') }
  @{ Id='plcnj20'; Purpose='E22 spec-rotation pacing CNJ Lv20 at 153, level-typical gear (OF_PREGRANT setlevel 20, OF_TEST_GEAR=level), zero input'; Src=''; Chara='cnj-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=120; ShotEvery=10; Shots=12; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 20' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR') }
  @{ Id='plcnj30'; Purpose='E22 spec-rotation pacing CNJ Lv30 at 153, level-typical gear (OF_PREGRANT setlevel 30, OF_TEST_GEAR=level), zero input'; Src=''; Chara='cnj-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=120; ShotEvery=10; Shots=12; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 30' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR') }
  @{ Id='plcnj40'; Purpose='E22 spec-rotation pacing CNJ Lv40 at 153, level-typical gear (OF_PREGRANT setlevel 40, OF_TEST_GEAR=level), zero input'; Src=''; Chara='cnj-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=120; ShotEvery=10; Shots=12; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 40' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR') }
  @{ Id='plcnj50'; Purpose='E22 spec-rotation pacing CNJ Lv50 at 153, level-typical gear (OF_PREGRANT setlevel 50, OF_TEST_GEAR=level), zero input'; Src=''; Chara='cnj-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=120; ShotEvery=10; Shots=12; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 50' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR') }
  @{ Id='plgla10'; Purpose='E22 spec-rotation pacing GLA Lv10 at 140, level-typical gear (OF_PREGRANT setlevel 10, OF_TEST_GEAR=level), zero input'; Src=''; Chara='gla-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=120; ShotEvery=10; Shots=12; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='140'; OF_PREGRANT='setlevel 10' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR') }
  @{ Id='plgla20'; Purpose='E22 spec-rotation pacing GLA Lv20 at 153, level-typical gear (OF_PREGRANT setlevel 20, OF_TEST_GEAR=level), zero input'; Src=''; Chara='gla-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=120; ShotEvery=10; Shots=12; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 20' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR') }
  @{ Id='plgla30'; Purpose='E22 spec-rotation pacing GLA Lv30 at 153, level-typical gear (OF_PREGRANT setlevel 30, OF_TEST_GEAR=level), zero input'; Src=''; Chara='gla-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=120; ShotEvery=10; Shots=12; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 30' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR') }
  @{ Id='plgla40'; Purpose='E22 spec-rotation pacing GLA Lv40 at 153, level-typical gear (OF_PREGRANT setlevel 40, OF_TEST_GEAR=level), zero input'; Src=''; Chara='gla-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=120; ShotEvery=10; Shots=12; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 40' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR') }
  @{ Id='plgla50'; Purpose='E22 spec-rotation pacing GLA Lv50 at 153, level-typical gear (OF_PREGRANT setlevel 50, OF_TEST_GEAR=level), zero input'; Src=''; Chara='gla-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=120; ShotEvery=10; Shots=12; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 50' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR') }
  # ---- E23 pacing: one level per run, 300 s for >=5 kills per cell (coordinator E23 item 2); LNC Lv20 combo after the combo.step fix; rules-side raise prompt
  @{ Id='pkthm20'; Purpose='E23 pacing THM Lv20 at 153, level-typical gear, 300 s (>=5 kills), zero input'; Src=''; Chara='thm-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=300; ShotEvery=20; Shots=15; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 20' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR', 'QUEST LOCK') }
  @{ Id='pkthm30'; Purpose='E23 pacing THM Lv30 at 153, level-typical gear, 300 s (>=5 kills), zero input'; Src=''; Chara='thm-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=300; ShotEvery=20; Shots=15; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 30' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR', 'QUEST LOCK') }
  @{ Id='pkthm40'; Purpose='E23 pacing THM Lv40 at 153, level-typical gear, 300 s (>=5 kills), zero input'; Src=''; Chara='thm-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=300; ShotEvery=20; Shots=15; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 40' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR', 'QUEST LOCK') }
  @{ Id='pkcnj20'; Purpose='E23 pacing CNJ Lv20 at 153, level-typical gear, 300 s (>=5 kills), zero input'; Src=''; Chara='cnj-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=300; ShotEvery=20; Shots=15; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 20' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR', 'QUEST LOCK') }
  @{ Id='pkcnj30'; Purpose='E23 pacing CNJ Lv30 at 153, level-typical gear, 300 s (>=5 kills), zero input'; Src=''; Chara='cnj-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=300; ShotEvery=20; Shots=15; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 30' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR', 'QUEST LOCK') }
  @{ Id='pkcnj40'; Purpose='E23 pacing CNJ Lv40 at 153, level-typical gear, 300 s (>=5 kills), zero input'; Src=''; Chara='cnj-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=300; ShotEvery=20; Shots=15; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 40' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR', 'QUEST LOCK') }
  @{ Id='pkgla20'; Purpose='E23 pacing GLA Lv20 at 153, level-typical gear, 300 s (>=5 kills), zero input'; Src=''; Chara='gla-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=300; ShotEvery=20; Shots=15; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 20' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR', 'QUEST LOCK') }
  @{ Id='pkgla30'; Purpose='E23 pacing GLA Lv30 at 153, level-typical gear, 300 s (>=5 kills), zero input'; Src=''; Chara='gla-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=300; ShotEvery=20; Shots=15; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 30' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR', 'QUEST LOCK') }
  @{ Id='pkgla40'; Purpose='E23 pacing GLA Lv40 at 153, level-typical gear, 300 s (>=5 kills), zero input'; Src=''; Chara='gla-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=300; ShotEvery=20; Shots=15; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 40' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR', 'QUEST LOCK') }
  @{ Id='pklnc20'; Purpose='E23 pacing LNC Lv20 at 153, level-typical gear, 300 s (>=5 kills), zero input'; Src=''; Chara='lnc-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=300; ShotEvery=20; Shots=15; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 20' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR', 'QUEST LOCK') }
  # E24 (coordinator damage items): Lv10 / Lv50 cells of the THM/CNJ/GLA re-measure (pk*20/30/40 above are reused with -Prefix e24)
  @{ Id='pkthm10'; Purpose='E24 pacing THM Lv10 at 140, IC-GEAR-2 level gear + ClassJob JobMod/fDET 140, 300 s (>=5 kills), zero input'; Src=''; Chara='thm-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=300; ShotEvery=20; Shots=15; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='140'; OF_PREGRANT='setlevel 10' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR', 'QUEST LOCK', 'TIMELINE damage') }
  @{ Id='pkthm50'; Purpose='E24 pacing THM Lv50 at 153, IC-GEAR-2 level gear + ClassJob JobMod/fDET 140, 300 s (>=5 kills), zero input'; Src=''; Chara='thm-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=300; ShotEvery=20; Shots=15; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 50' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR', 'QUEST LOCK', 'TIMELINE damage') }
  @{ Id='pkcnj10'; Purpose='E24 pacing CNJ Lv10 at 140, IC-GEAR-2 level gear + ClassJob JobMod/fDET 140, 300 s (>=5 kills), zero input'; Src=''; Chara='cnj-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=300; ShotEvery=20; Shots=15; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='140'; OF_PREGRANT='setlevel 10' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR', 'QUEST LOCK', 'TIMELINE damage') }
  @{ Id='pkcnj50'; Purpose='E24 pacing CNJ Lv50 at 153, IC-GEAR-2 level gear + ClassJob JobMod/fDET 140, 300 s (>=5 kills), zero input'; Src=''; Chara='cnj-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=300; ShotEvery=20; Shots=15; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 50' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR', 'QUEST LOCK', 'TIMELINE damage') }
  @{ Id='pkgla10'; Purpose='E24 pacing GLA Lv10 at 140, IC-GEAR-2 level gear + ClassJob JobMod/fDET 140, 300 s (>=5 kills), zero input'; Src=''; Chara='gla-first'
     BridgeArgs='--territory 140 --start-near-monster'; Seconds=300; ShotEvery=20; Shots=15; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='140'; OF_PREGRANT='setlevel 10' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR', 'QUEST LOCK', 'TIMELINE damage') }
  @{ Id='pkgla50'; Purpose='E24 pacing GLA Lv50 at 153, IC-GEAR-2 level gear + ClassJob JobMod/fDET 140, 300 s (>=5 kills), zero input'; Src=''; Chara='gla-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=300; ShotEvery=20; Shots=15; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 50' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR', 'QUEST LOCK', 'TIMELINE damage') }
  @{ Id='pkrog20'; Purpose='E24 item 4 ROG live pacing Lv20 at 153 (TEST AID: injected ROG lobby record, not the guild + weapon route), level gear, 300 s, zero input'; Src=''; Chara='rog-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=300; ShotEvery=20; Shots=15; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 20' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR', 'QUEST LOCK', 'TIMELINE damage') }
  @{ Id='pkrog30'; Purpose='E24 item 4 ROG live pacing Lv30 at 153 (TEST AID: injected ROG lobby record), level gear, 300 s, zero input'; Src=''; Chara='rog-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=300; ShotEvery=20; Shots=15; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 30' }; Accept=$true
     Grep=@('RULES rotation mode', 'EFFECT player', 'TEST LEVEL', 'start near', 'ENGAGE', 'STATS', 'OF_PREGRANT', 'OF_TEST_GEAR', 'QUEST LOCK', 'TIMELINE damage') }
  @{ Id='dsas';Purpose='E24 duty combat world: Sastasha (cfc 4) simulated by the rules (instance map 1036, 100 BNpcName-bound placements, party of 4 recruited); TEST AID OF_DUTY_AUTOWALK=bosses moves the party to each boss; clear -> coffer -> leave; zero input'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141 --test-career-level 18'; Seconds=480; ShotEvery=6; Shots=78; Env=@{ OF_DUTY='1'; OF_DUTY_AUTOWALK='bosses'; OF_DUTY_WIPE_RESTART_S='6' }; Accept=$false
     Drive=@('8:auto on', '15:duty start 4', '200:duty world', '330:duty world', '420:duty coffer 1', '440:duty world', '450:duty leave')
     Grep=@('DUTY WORLD', 'DUTY TESTAID', 'DUTY result', 'DIRECTOR send', 'DIRECTOR client CT', 'ZONE change', 'SPAWN', 'refuse', 'TRAVEL arrive', 'actor-downed') }
  # E24 batch 6: duty EObj/director foundation (exit + shortcut EObjs, director intro, BoundByDuty, level sync, exit prompt test aid, leave/abandon)
  @{ Id='dsas6';Purpose='E24 duty foundation: Sastasha at career Lv30 (sync 18), intro scene on, exit/shortcut EObjs, BoundByDuty 792, TEST AID autowalk bosses; clear -> coffer -> rules leave at 450 s; zero input'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141 --test-career-level 30'; Seconds=480; ShotEvery=6; Shots=78; Env=@{ OF_DUTY='1'; OF_DUTY_AUTOWALK='bosses'; OF_DUTY_WIPE_RESTART_S='6' }; Accept=$false
     Drive=@('8:auto on', '15:duty start 4', '200:duty world', '330:duty world', '420:duty coffer 1', '440:duty world', '450:duty leave')
     Grep=@('DUTY WORLD', 'DUTY TESTAID', 'DUTY result', 'DUTY EOBJ', 'DUTY SYNC', 'DIRECTOR', 'CLASSINFO', 'CONDITIONS 792', 'ZONE change', 'refuse', 'actor-downed', 'CT 819', 'UNHANDLED client') }
  @{ Id='dsasnointro';Purpose='E24 control: as dsas6 with OF_DUTY_INTRO=0 (commence on FinishZoning, the E20 path); leave before clear at 150 s (abandon); zero input'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141 --test-career-level 30'; Seconds=200; ShotEvery=6; Shots=32; Env=@{ OF_DUTY='1'; OF_DUTY_INTRO='0' }; Accept=$false
     Drive=@('8:auto on', '15:duty start 4', '150:duty leave')
     Grep=@('DUTY WORLD', 'DUTY TESTAID', 'DUTY result', 'DUTY EOBJ', 'DUTY SYNC', 'DIRECTOR', 'CLASSINFO', 'CONDITIONS 792', 'ZONE change', 'refuse', 'actor-downed', 'CT 819', 'UNHANDLED client') }
  @{ Id='dsasexit';Purpose='E24 exit prompt frames: Sastasha, TEST AID OF_DUTY_EXIT_PROMPT_S=30 plays the exit EObj Talk (yes/no shown; nobody answers); batch 6 with OF_DUTY_EOBJS=all froze on the loading screen; zero input'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141 --test-career-level 30'; Seconds=150; ShotEvery=3; Shots=48; Env=@{ OF_DUTY='1'; OF_DUTY_EXIT_PROMPT_S='30' }; Accept=$false
     Drive=@('15:duty start 4', '140:duty leave')
     Grep=@('DUTY WORLD', 'DUTY TESTAID', 'DUTY result', 'DUTY EOBJ', 'DUTY SYNC', 'DIRECTOR', 'CLASSINFO', 'CONDITIONS 792', 'ZONE change', 'refuse', 'actor-downed', 'CT 819', 'UNHANDLED client') }
  # ---- E25-A batch 1: monster skills (field + Sastasha bosses), exit circle (Kawari object pool/fields, hidden until clear, AC 106), EObj freeze, duty name
  @{ Id='mob153';Purpose='E25 field monster skills: THM Lv35 in 153 near monsters, auto on; MOBSKILL cast/resolve/status logs, ActorCast with TC action ids and omens (frames every 2 s); zero input'; Src=''; Chara='thm-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=180; ShotEvery=2; Shots=88; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 35' }; Accept=$false
     Grep=@('MOBSKILL', 'MOBCAST', 'ENGAGE', 'actor-downed', 'refuse', 'incapacitated', 'silenced') }
  @{ Id='dsas25';Purpose='E25 Sastasha with monster skills (351/556/9/1000/555/835), Madison #1 retreat at 50 %, clear -> exit shown (AC 106) -> TEST AID setpos onto 退出點 -> proximity Talk -> yes/no frame -> TEST AID gimmickreturn 0 -> leave to the pre-duty position; zero input'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141 --test-career-level 30'; Seconds=460; ShotEvery=3; Shots=150; Env=@{ OF_DUTY='1'; OF_DUTY_AUTOWALK='bosses'; OF_DUTY_WIPE_RESTART_S='6' }; Accept=$false
     Drive=@('8:auto on', '15:duty start 4', '150:duty world', '250:duty world', '330:travel setpos -314.28 5.63 348.74', '345:director gimmickreturn 0', '420:duty leave')
     Grep=@('MOBSKILL', 'MOBCAST', 'DUTY WORLD', 'DUTY TESTAID', 'DUTY result', 'DUTY EOBJ', 'DIRECTOR', 'CONDITIONS 792', 'ZONE change', 'TRAVEL arrive', 'actor-downed', 'CT 819', 'UNHANDLED client') }
  @{ Id='dsasall';Purpose='E25 EObj freeze test: OF_DUTY_EOBJS=all with the separate object index pool 39..8 and PopType 1 filter (E24 froze on the loading screen with actor indices); zero input'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141 --test-career-level 30'; Seconds=130; ShotEvery=3; Shots=42; Env=@{ OF_DUTY='1'; OF_DUTY_EOBJS='all' }; Accept=$false
     Drive=@('15:duty start 4', '115:duty leave')
     Grep=@('DUTY EOBJ', 'DIRECTOR', 'ZONE change', 'FinishZoning', 'TRAVEL arrive') }
  @{ Id='dsasname';Purpose='E25 duty-name experiment: InitZone extra flag 0x20 (OF_DUTY_INITZONE_EXTRA) -> does 「「」任務開始。」 show the name; zero input'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141 --test-career-level 30'; Seconds=130; ShotEvery=2; Shots=62; Env=@{ OF_DUTY='1'; OF_DUTY_INITZONE_EXTRA='0x20' }; Accept=$false
     Drive=@('15:duty start 4', '115:duty leave')
     Grep=@('DUTY InitZone', 'DIRECTOR', 'ZONE change', 'LogMessage', 'TRAVEL arrive') }
  @{ Id='dret1';Purpose='E25 duty return freeze A/B 1: no TerminateDirector + BoundByDuty cleared before the return zone change (defaults); duty start -> duty leave at 60 s; frames must show 中薩納蘭 in world and the log client IPC after the return; zero input'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141 --test-career-level 30'; Seconds=120; ShotEvery=3; Shots=38; Env=@{ OF_DUTY='1'; OF_DUTY_TERMINATE='none'; OF_DUTY_RETURN_COND='clear' }; Accept=$false
     Drive=@('15:duty start 4', '60:duty leave')
     Grep=@('DIRECTOR', 'ZONE change', 'FinishZoning', 'TRAVEL arriv', 'LOADWAIT') }
  @{ Id='dret2';Purpose='E25 duty return freeze A/B 2: ACS 101 TerminateDirector (E20-E24 behaviour) + BoundByDuty cleared; zero input'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141 --test-career-level 30'; Seconds=120; ShotEvery=3; Shots=38; Env=@{ OF_DUTY='1'; OF_DUTY_TERMINATE='acs'; OF_DUTY_RETURN_COND='clear' }; Accept=$false
     Drive=@('15:duty start 4', '60:duty leave')
     Grep=@('DIRECTOR', 'ZONE change', 'FinishZoning', 'TRAVEL arriv', 'LOADWAIT') }
  @{ Id='dret3';Purpose='E25 duty return freeze A/B 3: no TerminateDirector, BoundByDuty kept (E24 conditions); zero input'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141 --test-career-level 30'; Seconds=120; ShotEvery=3; Shots=38; Env=@{ OF_DUTY='1'; OF_DUTY_TERMINATE='none'; OF_DUTY_RETURN_COND='keep' }; Accept=$false
     Drive=@('15:duty start 4', '60:duty leave')
     Grep=@('DIRECTOR', 'ZONE change', 'FinishZoning', 'TRAVEL arriv', 'LOADWAIT') }
  @{ Id='dsasdir';Purpose='E25 Sastasha director sequence (duty_sastasha.py, REF Kawari s1d1_re.lua): walls/memos hidden, wrong coral first (log 2035 + 中毒 + jelly), right coral (2034, var 1), switch -> 銳牙夸爾 with seal logs, keys, doors, Madison x2 (retreat; hounds at 50 %), Denn -> clear -> exit Talk + yes -> return; monster skills with Kawari HP x0.35; TEST AID director auto (goto + injected Talk/yes) every 8 s; zero input'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141 --test-career-level 30'; Seconds=1500; ShotEvery=4; Shots=370; Env=@{ OF_DUTY='1'; OF_DUTY_DIRECTOR_AUTO='1'; OF_DUTY_DIRECTOR_AUTO_WRONG='1'; OF_DUTY_WIPE_RESTART_S='6' }; Accept=$false
     Drive=@('8:auto on', '15:duty start 4')
     Grep=@('DIRECTOR', 'MOBSKILL', 'MOBCAST', 'DUTY WORLD', 'DUTY result', 'DUTY EOBJ', 'ZONE change', 'TRAVEL arriv', 'actor-downed', 'UNHANDLED client') }
  @{ Id='dsasdir2';Purpose='E25 Sastasha director sequence rerun with the silent TEST AID (no client prompt is opened: dsasdir showed an injected yes leaves the GimmickYesNo dialog open and blocks every later event); wrong coral first, then the whole sequence, clear, exit (silent leave) and return; monster skills with Kawari HP x0.35; zero input'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141 --test-career-level 30'; Seconds=1500; ShotEvery=4; Shots=370; Env=@{ OF_DUTY='1'; OF_DUTY_DIRECTOR_AUTO='1'; OF_DUTY_DIRECTOR_AUTO_WRONG='1'; OF_DUTY_WIPE_RESTART_S='6' }; Accept=$false
     Drive=@('8:auto on', '15:duty start 4')
     Grep=@('DIRECTOR', 'MOBSKILL', 'MOBCAST', 'DUTY WORLD', 'DUTY result', 'DUTY EOBJ', 'ZONE change', 'TRAVEL arriv', 'actor-downed', 'UNHANDLED client') }
  @{ Id='dsasdir3';Purpose='E25 Sastasha director with companions level-synced (Lv18 sets) and TerminateDirector 3 s after the return (duty HUD should clear in 141); fight durations and monster skills at HP x0.35; silent TEST AID; zero input'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141 --test-career-level 30'; Seconds=1200; ShotEvery=4; Shots=300; Env=@{ OF_DUTY='1'; OF_DUTY_DIRECTOR_AUTO='1'; OF_DUTY_DIRECTOR_AUTO_WRONG='1'; OF_DUTY_WIPE_RESTART_S='6' }; Accept=$false
     Drive=@('8:auto on', '15:duty start 4')
     Grep=@('DIRECTOR', 'MOBSKILL', 'MOBCAST', 'COMPANION gear', 'DUTY result', 'ZONE change', 'actor-downed', 'UNHANDLED client') }
  @{ Id='dsasdir4';Purpose='E25 Sastasha director at Kawari placement HP x1 (new default) with level-synced companions: boss fight durations, boss skills (351/556/722/834/9/1000), dodge at cast end, wipes; TerminateDirector after the return; silent TEST AID; zero input'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141 --test-career-level 30'; Seconds=1200; ShotEvery=3; Shots=400; Env=@{ OF_DUTY='1'; OF_DUTY_DIRECTOR_AUTO='1'; OF_DUTY_WIPE_RESTART_S='6' }; Accept=$false
     Drive=@('8:auto on', '15:duty start 4')
     Grep=@('DIRECTOR log', 'MOBSKILL', 'MOBCAST', 'COMPANION gear', 'DUTY result', 'ZONE change', 'actor-downed', 'wipe', 'UNHANDLED client') }
  @{ Id='orbs35';Purpose='E24 per-stack orbs: THM Lv35 (Fire III / Blizzard III), element statuses now default on, frames every 2 s, zero input'; Src=''; Chara='thm-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=150; ShotEvery=2; Shots=72; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 35' }; Accept=$false
     Grep=@('RULES rotation mode', 'EFFECT player', 'GAUGE', 'STATUS player', 'BLM', 'TEST LEVEL', 'ENGAGE', 'refuse', 'CONDITIONS 792') }
  # E24 gauge stage (coordinator item d): orbs experiment and Oath frames, frequent frames
  @{ Id='orboff50'; Purpose='E24 gauge 1a THM Lv50 orbs experiment, element gauge only (OF_BLM_ELEMENT_STATUS unset), frames every 3 s, zero input'; Src=''; Chara='thm-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=150; ShotEvery=3; Shots=48; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 50' }; Accept=$false
     Grep=@('RULES rotation mode', 'EFFECT player', 'GAUGE', 'STATUS player', 'BLM', 'TEST LEVEL', 'ENGAGE') }
  @{ Id='orbon50'; Purpose='E24 gauge 1b THM Lv50 orbs experiment, OF_BLM_ELEMENT_STATUS=1 (AF/UI as Status 173-178), frames every 3 s, zero input'; Src=''; Chara='thm-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=150; ShotEvery=3; Shots=48; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 50'; OF_BLM_ELEMENT_STATUS='1' }; Accept=$false
     Grep=@('RULES rotation mode', 'EFFECT player', 'GAUGE', 'STATUS player', 'BLM', 'TEST LEVEL', 'ENGAGE') }
  @{ Id='oathpld40'; Purpose='E24 gauge 2 PLD Oath 0..100 frames: GLA Lv40 + TEST AID guildjoin 66591 (PLD promotion) attempt, frames every 3 s, zero input'; Src=''; Chara='gla-first'
     BridgeArgs='--territory 153 --start-near-monster'; Seconds=180; ShotEvery=3; Shots=58; Env=@{ OF_TEST_GEAR='level'; OF_TEST_TERRITORY='153'; OF_PREGRANT='setlevel 40;guildjoin 66591' }; Accept=$false
     Grep=@('OF_PREGRANT', 'EFFECT player', 'GAUGE', 'oath', 'TEST LEVEL', 'ENGAGE', 'AUTO') }
  @{ Id='eraise2';Purpose='E23 rules-side raise prompt (default on): the healer companion raise is offered (status 148) and the rules keep the player down; expiry after 60 s declines'; Src='state\original-client-runs\e15-p1'; Chara=''
     BridgeArgs='--territory 141 --start-near-monster'; Seconds=170; ShotEvery=10; Shots=17; Env=@{ }; Accept=$false
     Drive=@('8:auto off', '12:recruit pld whm nin', '30:auto on', '55:test down-player', '160:auto off')
     Grep=@('DEATH', 'RAISE offer', 'RAISE declined', 'RAISE accepted', 'raise-offered', 'raise-declined', 'RAISE answer', 'STATUS player', 'raised') }
)
if ($Only.Count -gt 0) { $want = ($Only -join ",") -split "," | ForEach-Object { $_.Trim() }; $runs = @($runs | Where-Object { $want -contains $_.Id }) }
# E21: est2 logs in from the est end state (a path known only after est ran): E21_EST_SRC=state\original-client-runs\e21-est-<stamp>
foreach ($r in $runs) { if ($r.Src -eq 'EST_SRC') { $r.Src = $env:E21_EST_SRC } }

# ------------------------------------------------------------------ static checks (both modes)
$problems = @()
foreach ($f in "$run\run_e3.ps1", "$run\display_check.ps1", "$root\work\e13\drive.py", "$root\work\e15\inject.py", "$run\accept_run.py", "$e16\dx_watch.py", "$root\work\e13\display_on.py", $py,
              "$root\work\e17\flight_probe.py", "$run\flight_front.py", "$root\data\original-client\travel\flight-e17.json") {
  if (-not (Test-Path $f)) { $problems += "missing $f" } }
foreach ($r in $runs) {
  if ($r.Src -and -not (Test-Path "$root\$($r.Src)\careers.json")) { $problems += "$($r.Id): source state $($r.Src)\careers.json missing" }
  foreach ($d in $r.Drive) { if ($d -notmatch '^\d+(\.\d+)?:\S') { $problems += "$($r.Id): bad drive line '$d'" } }
  $all = "$($r.BridgeArgs) $common $($r.Drive -join ' ') $(($r.Env.Values) -join ' ')"
  if ($all -match '17431') { $problems += "$($r.Id): port 17431 must never be used" }
}
$disp = Test-PhysicalDisplay
$plan = @("E16 live batch plan $(Get-Date -Format s)  WhatIf=$WhatIf", "display: ok=$($disp.Ok) $($disp.Detail)", "runs: $(($runs | ForEach-Object Id) -join ', ')")
foreach ($r in $runs) {
  $plan += "--- $($r.Id): $($r.Purpose)"
  $plan += "    state  : state\original-client-runs\$Prefix-$($r.Id)-<stamp>  from $(if ($r.Src) { $r.Src + '\careers.json (copy)' } else { 'work\e15\inject.py ' + $r.Chara + ' (TESTAID lobby record)' })"
  $plan += "    env    : E14_NET_GUARD=1 E5_NO_NET_VERIFY=1 $(($r.Env.GetEnumerator() | ForEach-Object { "$($_.Key)=$($_.Value)" }) -join ' ')  (restored after the run)"
  $plan += "    run_e3 : -Name $Prefix-$($r.Id) $(if ($r.Select) { '-SelectOnly' } else { '-AutoLogin' }) -Bridge -CastQueue -Seconds $($r.Seconds) -ShotEvery $($r.ShotEvery) -Shots $($r.Shots) -BridgeArgs '$($r.BridgeArgs)'$(if ($r.Probe) { ' -FlightProbe' } else { '' })"
  $plan += "    drive  : $(if ($r.Drive.Count) { $r.Drive -join ' | ' } else { '(none: auto-fight only)' })"
  $plan += "    watch  : dx_watch.py max $($r.Seconds + 120) s; frames -> evidence\original-client\$Prefix-$($r.Id)-NNN.png; accept_run=$($r.Accept)"
}
if ($problems.Count) { $plan += 'PROBLEMS:'; $plan += $problems }
$plan | Set-Content -Encoding utf8 "$e16\live-batch-plan.txt"
$plan
if ($problems.Count) { 'static checks failed: nothing started'; exit 3 }
if ($WhatIf) {
  if (-not $disp.Ok -and -not $AssumeDisplay) { "WhatIf: the real batch would REFUSE now: $($disp.Message)" } else { 'WhatIf: the real batch would start the runs above' }
  'WhatIf: nothing was started, copied or changed (only work\e16\live-batch-plan.txt written)'; exit 0
}

# ------------------------------------------------------------------ the batch
if (-not $disp.Ok) { "REFUSED: $($disp.Message)"; "($($disp.Detail))"; exit 2 }
function Get-Leftovers { @{ Listen = @(Get-NetTCPConnection -State Listen -LocalPort 54994,54995,54996,17480 -ErrorAction SilentlyContinue).Count
                            Game = @(Get-Process ffxiv_dx11 -ErrorAction SilentlyContinue).Count } }
$l0 = Get-Leftovers
if ($l0.Listen -or $l0.Game) { "REFUSED: something is already running (listeners $($l0.Listen), game processes $($l0.Game)); nothing was started"; exit 4 }
New-Item -ItemType Directory -Force "$e16\live", $ev | Out-Null
$connLog = "$run\logs\conn-watch.log"; $connStart = if (Test-Path $connLog) { (Get-Content $connLog).Count } else { 0 }
$rows = @(); $abort = $null
$saved = @{}; foreach ($k in 'E14_NET_GUARD', 'E5_NO_NET_VERIFY', 'OF_FIELD_NONCE', 'OF_PREPULL', 'OF_SCENES_NEW', 'OF_QUEST_TEST_AID', 'OF_FLIGHT', 'OF_FLIGHT_TEST_ZONES', 'OF_DIVE', 'OF_PILLION', 'OF_TEST_TERRITORY', 'OF_TEST_503_EXTRA', 'OF_DUTY', 'OF_QUEST_ALLOW_HANDOVER', 'OF_TEST_TOWN_POS', 'OF_OWNER_TEST', 'OF_INV_TEST_KIT', 'OF_TP_MOVE_CANCEL_M', 'OF_WEATHER', 'OF_MOUNT_LIST', 'OF_TRAIT_QUESTS', 'OF_MOUNT_SPEED_LINK', 'OF_MOUNT_SPEED', 'OF_CLASSINFO_REFRESH', 'OF_SWITCHTALK_SCENE', 'OF_QUEST_UNSUPPORTED_LOG', 'OF_DUTY_WIPE_RESTART_S', 'OF_DUTY_TREASURE_FADE_S', 'OF_DUTY_CLEAR_VARIANT', 'OF_DUTY_TREASURE_KIND', 'OF_DUTY_TREASURE_ITEMS', 'OF_DUTY_TREASURE_AT', 'OF_DUTY_DIRECTOR_CFC') { $saved[$k] = [Environment]::GetEnvironmentVariable($k) }
# E21: every OF_* switch is saved and cleared per run (the fixed lists above missed newer switches: OF_STORE*, OF_AETHERNET_FX ... leaked into later runs)
$savedOf = @{}; foreach ($e in Get-ChildItem Env: | Where-Object { $_.Name -like 'OF_*' }) { $savedOf[$e.Name] = $e.Value }
try {
  foreach ($r in $runs) {
    $d = Test-PhysicalDisplay
    if (-not $d.Ok) { $abort = "display lost before $($r.Id): $($d.Message)"; break }
    $stamp = [int][double]::Parse((Get-Date -UFormat %s)); $name = "$Prefix-$($r.Id)"
    $stateRel = "state\original-client-runs\$name-$stamp"; $state = "$root\$stateRel"
    if (Test-Path $state) { $abort = "$state exists (never overwritten)"; break }
    New-Item -ItemType Directory $state | Out-Null
    $chara = ''
    if ($r.Lobby) { Copy-Item "$root\$($r.Lobby)\lobby-characters.json" "$state\lobby-characters.json"; $chara = "--chara-state `"$state\lobby-characters.json`"" }
    if ($r.Src) { Copy-Item "$root\$($r.Src)\careers.json" "$state\careers.json" }
    else { & $py -B "$root\work\e15\inject.py" $state $r.Chara | Out-File "$e16\live\$name-inject.txt" -Encoding utf8; $chara = "--chara-state `"$state\lobby-characters.json`"" }
    $env:E14_NET_GUARD = '1'; $env:E5_NO_NET_VERIFY = '1'
    foreach ($k in 'OF_FIELD_NONCE', 'OF_PREPULL', 'OF_SCENES_NEW', 'OF_QUEST_TEST_AID', 'OF_FLIGHT', 'OF_FLIGHT_TEST_ZONES', 'OF_DIVE', 'OF_PILLION', 'OF_TEST_TERRITORY', 'OF_TEST_503_EXTRA', 'OF_DUTY', 'OF_QUEST_ALLOW_HANDOVER', 'OF_TEST_TOWN_POS', 'OF_OWNER_TEST', 'OF_INV_TEST_KIT', 'OF_TP_MOVE_CANCEL_M', 'OF_WEATHER', 'OF_MOUNT_LIST', 'OF_TRAIT_QUESTS', 'OF_MOUNT_SPEED_LINK', 'OF_MOUNT_SPEED', 'OF_CLASSINFO_REFRESH', 'OF_SWITCHTALK_SCENE', 'OF_QUEST_UNSUPPORTED_LOG', 'OF_DUTY_WIPE_RESTART_S', 'OF_DUTY_TREASURE_FADE_S', 'OF_DUTY_CLEAR_VARIANT', 'OF_DUTY_TREASURE_KIND', 'OF_DUTY_TREASURE_ITEMS', 'OF_DUTY_TREASURE_AT', 'OF_DUTY_DIRECTOR_CFC') { [Environment]::SetEnvironmentVariable($k, $null) }
    foreach ($e in @(Get-ChildItem Env: | Where-Object { $_.Name -like 'OF_*' })) { [Environment]::SetEnvironmentVariable($e.Name, $null) }   # E21
    foreach ($kv in $r.Env.GetEnumerator()) { [Environment]::SetEnvironmentVariable($kv.Key, $kv.Value) }
    $flag = "$e16\live\$name-$stamp.flag"; $started = @()
    $started += Start-Process -PassThru -WindowStyle Hidden -FilePath $py -ArgumentList "-I -B `"$e16\dx_watch.py`" `"$run\game`" `"$flag`" $($r.Seconds + 120)"
    if (-not $NoKeepDisplayOn) { $started += Start-Process -PassThru -WindowStyle Hidden -FilePath $py -ArgumentList "-B `"$root\work\e13\display_on.py`" $($r.Seconds + 150)" }
    $ctl = "logs\$name-control.txt"; New-Item -ItemType File -Force "$run\$ctl" | Out-Null
    if ($r.Drive.Count) { $q = ($r.Drive | ForEach-Object { '"' + $_ + '"' }) -join ' '
      $started += Start-Process -PassThru -WindowStyle Hidden -FilePath $py -ArgumentList "-B `"$root\work\e13\drive.py`" $name `"$run\$ctl`" $q" -RedirectStandardOutput "$run\logs\$name-drive.log" -RedirectStandardError "$run\logs\$name-drive-err.log" }
    $sa = "$common --e3-control $ctl $chara"
    $t0 = Get-Date
    Push-Location $run
    try { & "$run\run_e3.ps1" -Name $name -AutoLogin:(-not $r.Select) -SelectOnly:([bool]$r.Select) -Bridge -CastQueue -Seconds $r.Seconds -ShotEvery $r.ShotEvery -Shots $r.Shots -BridgeState $stateRel -BridgeArgs $r.BridgeArgs -ServerArgs $sa -FlightProbe:([bool]$r.Probe) 2>&1 |
            Out-File "$e16\live\$name-$stamp.out" -Encoding utf8 }
    finally { Pop-Location }
    New-Item -ItemType File -Force "$flag.stop" | Out-Null; Start-Sleep -Seconds 1
    foreach ($p in $started) { if ($p -and -not $p.HasExited) { Stop-Process -Id $p.Id -Force } }
    $dx = if (Test-Path $flag) { (Get-Content $flag) -join ' / ' } else { '' }
    $stdout = Get-ChildItem "$run\logs\$name-*-stdout.log" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1
    $runStamp = if ($stdout) { $stdout.Name -replace "^$name-(\d+)-stdout\.log$", '$1' } else { '' }
    $frames = @(); if ($runStamp) { $frames = @(Get-ChildItem "$run\logs\$name-$runStamp-*.png" -ErrorAction SilentlyContinue | Sort-Object Name) }
    $i = 0; foreach ($f in $frames) { $i++; Copy-Item $f.FullName ("$ev\$name-{0:D3}.png" -f $i) }
    $lobby = Get-ChildItem "$run\logs\lobby-b-*-$name.log" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1
    $rulesLog = if ($runStamp) { "$run\logs\$name-$runStamp-rules.log" } else { '' }
    $hits = foreach ($g in $r.Grep) { $n = 0; foreach ($lf in @($lobby.FullName, $rulesLog) | Where-Object { $_ -and (Test-Path $_) }) { $n += @(Select-String -Path $lf -SimpleMatch $g).Count }; "$g=$n" }
    if ($r.Probe -and $runStamp) { $pf = "$run\logs\$name-$runStamp-flight-probe.txt"; $hits += "flight-probe lines=$(if (Test-Path $pf) { @(Get-Content $pf).Count } else { 'MISSING' })" }
    $acc = ''
    if ($r.Accept -and $runStamp) { $ErrorActionPreference = "Continue"; & $py -B "$run\accept_run.py" "$run\logs" "$name-$runStamp" --json "$e16\live\accept-$name.json" 2>&1 | Out-File "$e16\live\accept-$name.txt" -Encoding utf8
      $acc = "work\e16\live\accept-$name.txt (+ .json)" }; $ErrorActionPreference = "Stop"
    $left = Get-Leftovers
    $rows += [pscustomobject]@{ Run = $name; Purpose = $r.Purpose; Seconds = [int]((Get-Date) - $t0).TotalSeconds; DX = $dx; Frames = $frames.Count
      Evidence = ($hits -join '; '); Accept = $acc; Left = "listen $($left.Listen) game $($left.Game)"; State = $stateRel; Logs = "logs\$name-$runStamp-*" }
    if ($dx -match 'DXDIALOG') { $abort = "DirectX dialog in $name ($dx): batch stopped"; break }
    if ($left.Listen -or $left.Game) { $abort = "leftovers after $name (listeners $($left.Listen), game $($left.Game)): batch stopped"; break }
  }
}
finally {
  foreach ($e in @(Get-ChildItem Env: | Where-Object { $_.Name -like 'OF_*' })) { [Environment]::SetEnvironmentVariable($e.Name, $null) }
  foreach ($k in $savedOf.Keys) { [Environment]::SetEnvironmentVariable($k, $savedOf[$k]) }
  foreach ($k in $saved.Keys) { [Environment]::SetEnvironmentVariable($k, $saved[$k]) }
  $nonLoop = if (Test-Path $connLog) { @(Get-Content $connLog | Select-Object -Skip $connStart | Where-Object { $_ -match 'NON-LOOPBACK' }) } else { @() }
  $md = @('# E16 live batch result', '', "Started from work\e16\live-batch.ps1 at $(Get-Date -Format s). Every line below is a TESTAID-driven or no-input run, not acceptance play.", '',
          "Abort: $(if ($abort) { $abort } else { 'none' })  |  non-loopback connections (conn-watch since batch start): $($nonLoop.Count)  |  listeners left at end: $((Get-Leftovers).Listen)", '',
          '| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |', '|---|---|---|---|---|---|---|---|---|')
  foreach ($x in $rows) { $md += "| $($x.Run) | $($x.Purpose) | $($x.Seconds) | $(if ($x.DX) { $x.DX } else { '-' }) | $($x.Frames) | $($x.Evidence) | $(if ($x.Accept) { $x.Accept } else { '-' }) | $($x.Left) | $($x.State) |" }
  foreach ($n in $nonLoop) { $md += "- conn-watch: $n" }
  $md | Set-Content -Encoding utf8 $Result
  "result: $Result"
}
