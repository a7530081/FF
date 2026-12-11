# 測試資料需求（MEASURED-static／OPEN）
此清單來自逐檔路徑常數與本地import／ProjectReference；是保守候選，不保證動態路徑及最小fixture完整。沒有執行測試。
所有套件即使有data/config仍可能缺work歷史fixture、套件或state碰撞資料；不能宣稱只上傳data/config就完整通過。

## work/original-client-run/test_bridge.py

直接資料路徑：未發現直接常數；不等於不需資料.
間接候選：`data`、`data/ContainerInfo/PlayerStats/PlayerSetup/UpdateClassInfo/PrepareZoning/InitZone`、`data/conn`、`data/conn/conn`、`data/data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`data/src/dst/type`、`data/tests/zone`、`data/type`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：`bnpc-models.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_charamake.py

直接資料路徑：`data`、`data/jobs`、`data/original-client/charamake-tc.json`.
間接候選：`data`、`data/ContainerInfo/PlayerStats/PlayerSetup/UpdateClassInfo/PrepareZoning/InitZone`、`data/conn`、`data/conn/conn`、`data/data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`data/src/dst/type`、`data/type`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：`lobby-characters.json`、`lobby-characters.json`、`lobby-characters.json`、`charamake-tc.json`、`lobby-characters.json`、`careers.json`、`careers.json`、`careers.json`、`careers.json`、`none.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_duty_director.py

直接資料路徑：`state`、`state/cfc/state/entered`、`state/cleared`、`state/entered`、`state/entered/x/y/z/rot/timeLimitMin/party`、`state/wipes`.
間接候選：`data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：無.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_duty_flow.py

直接資料路徑：`data`、`data/original-client/duties`.
間接候選：`data`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/travel/territories.json`、`state`、`state/ready`.
另有檔名常數（基底／讀寫角色待對照）：無.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_duty_front.py

直接資料路徑：`state`、`state/entered/x/y/z/rot/party`.
間接候選：`data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：無.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_duty_sastasha.py

直接資料路徑：未發現直接常數；不等於不需資料.
間接候選：`data`、`data/original-client/duties`.
另有檔名常數（基底／讀寫角色待對照）：無.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_e13_aids.py

直接資料路徑：未發現直接常數；不等於不需資料.
間接候選：`data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：無.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_e15.py

直接資料路徑：`data`、`data/original-client/level-health.json/utf-8-sig`.
間接候選：`data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：`level-health.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_e17_flight.py

直接資料路徑：未發現直接常數；不等於不需資料.
間接候選：`data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：`golden-default.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_e19_front.py

直接資料路徑：未發現直接常數；不等於不需資料.
間接候選：`data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：無.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_e20_front.py

直接資料路徑：未發現直接常數；不等於不需資料.
間接候選：`data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：無.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_e24_timing.py

直接資料路徑：未發現直接常數；不等於不需資料.
間接候選：`data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：無.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_e3.py

直接資料路徑：`data`、`data/tests/zone`.
間接候選：`data`、`data/ContainerInfo/PlayerStats/PlayerSetup/UpdateClassInfo/PrepareZoning/InitZone`、`data/conn`、`data/conn/conn`、`data/data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`data/src/dst/type`、`data/type`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：`e3_acs_live.json`、`tiny_mandragora.bin`、`action_result.bin`、`action_request.bin`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_event_flow.py

直接資料路徑：`data/original-client/items/shops.json`、`data/original-client/npcs`、`data/original-client/npcs/130.json`、`data/original-client/quests`、`data/original-client/quests/playable.json`、`data/original-client/quests/scenes`.
間接候選：`data`、`data/original-client/charamake-tc.json`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`.
另有檔名常數（基底／讀寫角色待對照）：`data/original-client/npcs/130.json`、`data/original-client/quests/playable.json`、`data/original-client/quests/playable.json`、`data/original-client/items/shops.json`、`data/original-client/quests/playable.json`、`data/original-client/quests/playable.json`、`data/original-client/quests/playable.json`、`data/original-client/quests/playable.json`、`data/original-client/quests/playable.json`、`%d.json`、`data/original-client/quests/playable.json`、`130.json`、`data/original-client/quests/playable.json`、`data/original-client/quests/playable.json`、`work/e24/quest-tools/out/playable.installed-before-e24.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_event_hooks.py

直接資料路徑：`data`、`data/original-client`、`data/original-client/items/shops.json/items/shops.json`.
間接候選：`data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：`shops.json`、`shops.json`、`playable.json`、`playable.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_event_packets.py

直接資料路徑：`data`、`data/tests/zone/server`.
間接候選：無已解析路徑.
另有檔名常數（基底／讀寫角色待對照）：`event_play.bin`、`event_start.bin`、`event_start_invitational.bin`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_gauge_packets.py

直接資料路徑：`data`.
間接候選：`data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：`work/lane-gauges/gauge_wire.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_inventory_flow.py

直接資料路徑：未發現直接常數；不等於不需資料.
間接候選：`data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：無.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_inventory_hooks.py

直接資料路徑：未發現直接常數；不等於不需資料.
間接候選：`data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：無.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_inventory_packets.py

直接資料路徑：`data`、`data/tests/zone`.
間接候選：無已解析路徑.
另有檔名常數（基底／讀寫角色待對照）：`inventory_modify.bin`、`item_info.bin`、`equip.bin`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_level_packets.py

直接資料路徑：未發現直接常數；不等於不需資料.
間接候選：`data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：無.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_lobby_b.py

直接資料路徑：`data`、`state`.
間接候選：`data`、`data/original-client/charamake-tc.json`.
另有檔名常數（基底／讀寫角色待對照）：`lobby-characters.json`、`careers.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_mount_actions.py

直接資料路徑：`data`、`data/original-client/mounts/mount-actions.json`.
間接候選：`data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：`mount-actions.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_scene_flow.py

直接資料路徑：`data`、`data/original-client`.
間接候選：`data`、`data/original-client/charamake-tc.json`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`.
另有檔名常數（基底／讀寫角色待對照）：`%d.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_store_flow.py

直接資料路徑：`data`、`data/original-client/store/catalogue.json`、`data/original-client/store/unlock-items.json`.
間接候選：`data`、`data/original-client/store/unlock-items.json`.
另有檔名常數（基底／讀寫角色待對照）：`unlock-items.json`、`catalogue.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_store_hooks.py

直接資料路徑：未發現直接常數；不等於不需資料.
間接候選：`data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：無.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_store_host.py

直接資料路徑：`data`.
間接候選：`data`、`state`.
另有檔名常數（基底／讀寫角色待對照）：`data.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_store_overlay.py

直接資料路徑：`data`.
間接候選：`data`、`state`.
另有檔名常數（基底／讀寫角色待對照）：`work/lane-store-impl/build/overlay-test-session.json`、`data.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_store_page.py

直接資料路徑：`data`、`data/original-client/store/catalogue.json`、`data/original-client/store/store-page-map.json`.
間接候選：`data`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`.
另有檔名常數（基底／讀寫角色待對照）：`store-page-map.json`、`catalogue.json`、`m.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_store_web.py

直接資料路徑：`data`、`state`.
間接候選：`data`、`state`.
另有檔名常數（基底／讀寫角色待對照）：`static/data.json`、`logs/store-web.json`、`data.json`、`i.json`、`j.json`、`i.json`、`data.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_travel_flow.py

直接資料路徑：`data`、`data/original-client/travel`、`data/original-client/travel/../../../changed/data/original-client/travel`.
間接候選：`data`、`data/original-client/travel/territories.json`.
另有檔名常數（基底／讀寫角色待對照）：`territories.json`、`territories.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_travel_front.py

直接資料路徑：未發現直接常數；不等於不需資料.
間接候選：`data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：無.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_travel_packets.py

直接資料路徑：`data`、`data/original-client`.
間接候選：無已解析路徑.
另有檔名常數（基底／讀寫角色待對照）：`opcodes-tc-7.3.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_world_e19.py

直接資料路徑：未發現直接常數；不等於不需資料.
間接候選：`data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：無.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## work/original-client-run/test_zone_c.py

直接資料路徑：`data`、`data/ContainerInfo/PlayerStats/PlayerSetup/UpdateClassInfo/PrepareZoning/InitZone`、`data/conn`、`data/conn/conn`、`data/data`、`data/original-client/opcodes-tc-7.3.json`、`data/src/dst/type`、`data/type`.
間接候選：`data`、`data/original-client`、`data/original-client/charamake-tc.json`、`data/original-client/duties`、`data/original-client/gauge-wire.json`、`data/original-client/mounts/mount-actions.json`、`data/original-client/opcodes-tc-7.3.json`、`data/original-client/progression`、`data/original-client/quests/guild-join-results.json`、`data/original-client/quests/playable.json`、`data/original-client/store/store-page-map.json`、`data/original-client/store/unlock-items.json`、`data/original-client/thm-progression.json`、`data/original-client/travel/flight-e17.json`、`data/original-client/travel/territories.json`、`data/original-client/travel/unlock-gates.json`、`data/original-client/weather/weather-rates.json`、`state`、`state/ready`、`state/walkto/aethernet/evpair/cond/evmenu/evfinish/evscene/evtalk/evreturn/setpos/evopen`.
另有檔名常數（基底／讀寫角色待對照）：`opcodes-tc-7.3.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## tests/Reimagined.Combat.Checks/Reimagined.Combat.Checks.csproj

直接資料路徑：`config/dungeons/totorak-study.json`、`data/jobs`、`state/conversion-cache/territories/f1r1/collision/collision.rcol`.
間接候選：`data`、`data/original-client/charamake-tc.json`、`data/original-client/items/starter-and-progression.json`、`data/story/scenes/{questId}.json`.
另有檔名常數（基底／讀寫角色待對照）：`save.json`、`archer-actions.json`、`evidence/combat/mobile-instant-planning.json`、`evidence/combat/auto-astral-finishers.json`、`evidence/combat/umbral-heart-costs.json`、`config/dungeons/totorak-study.json`、`evidence/combat-checks-v31.json`、`state/conversion-cache/territories/f1r1/collision/collision.rcol`、`config/dungeons/totorak-study.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## tests/Reimagined.Domain.Checks/Reimagined.Domain.Checks.csproj

直接資料路徑：未發現直接常數；不等於不需資料.
間接候選：無已解析路徑.
另有檔名常數（基底／讀寫角色待對照）：`world.json`、`domain-checks.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## tests/Reimagined.Duty.Checks/Reimagined.Duty.Checks.csproj

直接資料路徑：`data/jobs`、`data/original-client/duties`、`data/original-client/items/items.json`、`state`.
間接候選：`data`、`data/original-client/charamake-tc.json`、`data/original-client/items/starter-and-progression.json`、`data/story/scenes/{questId}.json`.
另有檔名常數（基底／讀寫角色待對照）：`data/original-client/items/items.json`、`careers.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## tests/Reimagined.Geometry.Checks/Reimagined.Geometry.Checks.csproj

直接資料路徑：`state/conversion-cache/territories`、`state/conversion-cache/territories/f1r1/collision/collision.rcol`、`state/conversion-cache/territories/w1t1/collision/collision.rcol`、`state/conversion-cache/territories/w1t1/collision/gate-input.json`.
間接候選：無已解析路徑.
另有檔名常數（基底／讀寫角色待對照）：`gate-input.json`、`evidence/territories/mover-step-invariance.json`、`evidence/territories/w1t1/stair-descent.json`、`collision-checks.json`、`state/conversion-cache/territories/f1r1/collision/collision.rcol`、`state/conversion-cache/territories/w1t1/collision/collision.rcol`、`state/conversion-cache/territories/w1t1/collision/gate-input.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## tests/Reimagined.Items.Checks/Reimagined.Items.Checks.csproj

直接資料路徑：`data/jobs`、`data/original-client/items/items.json`、`data/original-client/items/loot.json`、`state`.
間接候選：`data`、`data/original-client/charamake-tc.json`、`data/original-client/items/starter-and-progression.json`、`data/story/scenes/{questId}.json`.
另有檔名常數（基底／讀寫角色待對照）：`data/original-client/items/items.json`、`data/original-client/items/loot.json`、`data/original-client/items/loot.json`、`careers.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## tests/Reimagined.JobEngine.Checks/Reimagined.JobEngine.Checks.csproj

直接資料路徑：`data`、`data/jobs`、`state/server-v31/careers.json`.
間接候選：`data`、`data/original-client/charamake-tc.json`、`data/original-client/items/starter-and-progression.json`、`data/story/scenes/{questId}.json`.
另有檔名常數（基底／讀寫角色待對照）：`actions.json`、`actions.json`、`traits.json`、`curated/cnj.json`、`gladiator-starter.json`、`gladiator-starter.json`、`strategies/gla.json`、`evidence/jobs/quest-gates-applied.json`、`job-quests.json`、`evidence/jobs/level-bracket-job-copy.json`、`state/server-v31/careers.json`、`careers-copy.json`、`results.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## tests/Reimagined.JobQuests.Checks/Reimagined.JobQuests.Checks.csproj

直接資料路徑：`config/story/campaign.json`、`data`、`data/jobs`.
間接候選：`data`、`data/original-client/charamake-tc.json`、`data/original-client/items/starter-and-progression.json`、`data/story/scenes/{questId}.json`.
另有檔名常數（基底／讀寫角色待對照）：`blackmage-v31.json`、`conjurer-starter.json`、`marauder-starter.json`、`archer-starter.json`、`job-promotions.json`、`job-quests.json`、`quest-rewards.json`、`blackmage-v31.json`、`conjurer-starter.json`、`marauder-starter.json`、`archer-starter.json`、`job-promotions.json`、`job-quests.json`、`quest-rewards.json`、`same-city.json`、`same-city.json`、`archer-preview.json`、`blackmage-v31.json`、`conjurer-starter.json`、`marauder-starter.json`、`archer-starter.json`、`job-promotions.json`、`job-quests.json`、`quest-rewards.json`、`legacy.json`、`blackmage-v31.json`、`conjurer-starter.json`、`marauder-starter.json`、`archer-starter.json`、`job-promotions.json`、`job-quests.json`、`config/story/campaign.json`、`legacy-companions.json`、`quest-gates.json`、`job-quest-journeys.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## tests/Reimagined.JobSim/Reimagined.JobSim.csproj

直接資料路徑：`data/jobs`、`data/jobs/curated`、`data/jobs/curated/auto-rotation-models.json`.
間接候選：`data`、`data/original-client/charamake-tc.json`、`data/original-client/items/starter-and-progression.json`、`data/story/scenes/{questId}.json`.
另有檔名常數（基底／讀寫角色待對照）：`blackmage-v31.json`、`conjurer-starter.json`、`marauder-starter.json`、`archer-starter.json`、`job-promotions.json`、`job-quests.json`、`data/jobs/curated/auto-rotation-models.json`、`.kit.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## tests/Reimagined.Quests.Checks/Reimagined.Quests.Checks.csproj

直接資料路徑：`data`、`data/jobs`、`data/original-client/items/items.json`、`data/original-client/items/shops.json`、`data/original-client/quest-battles`、`data/original-client/quest-battles/7.json`、`data/original-client/quests/data-ready-e25c.json`、`data/original-client/quests/data-ready-e25d.json`、`data/original-client/quests/definitions-e25c.json`、`data/original-client/quests/definitions-e25d.json`、`data/original-client/quests/kill-bindings.json`、`data/original-client/quests/playable.json`.
間接候選：`data`、`data/original-client/charamake-tc.json`、`data/original-client/items/starter-and-progression.json`、`data/story/scenes/{questId}.json`.
另有檔名常數（基底／讀寫角色待對照）：`data/original-client/items/items.json`、`data/original-client/quests/playable.json`、`data/original-client/items/shops.json`、`careers.json`、`data/original-client/quest-battles/7.json`、`gating-class-quests.json`、`data/original-client/quests/playable.json`、`work/e25c/out/playable-before-e25c.json`、`data/original-client/quests/definitions-e25c.json`、`data/original-client/quests/data-ready-e25c.json`、`data-ready.json`、`data/original-client/quests/kill-bindings.json`、`p.json`、`data/original-client/quests/data-ready-e25d.json`、`data/original-client/quests/definitions-e25d.json`、`ready.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## tests/Reimagined.Runs.Checks/Reimagined.Runs.Checks.csproj

直接資料路徑：`config/characters/appearance.json`、`config/dungeons/windcut-quarry.json`、`config/story/campaign.json`、`data/jobs`、`data/jobs/blackmage-v31.json`、`data/jobs/conjurer-starter.json`、`data/jobs/marauder-starter.json`、`state/run-checks`、`state/server-v31/careers.json`.
間接候選：`data`、`data/original-client/charamake-tc.json`、`data/original-client/items/starter-and-progression.json`、`data/story/scenes/{questId}.json`.
另有檔名常數（基底／讀寫角色待對照）：`career.json`、`career.json`、`career.json`、`career.json`、`career.json`、`state/server-v31/careers.json`、`blackmage-v31.json`、`conjurer-starter.json`、`marauder-starter.json`、`archer-starter.json`、`job-promotions.json`、`job-quests.json`、`quest-rewards.json`、`reference.json`、`careers.json`、`config/characters/appearance.json`、`evidence/client/creation/tc-hairstyle-acquisition.json`、`evidence/client/creation/hair-eligibility-authority.json`、`blackmage-v31.json`、`conjurer-starter.json`、`marauder-starter.json`、`archer-starter.json`、`job-promotions.json`、`job-quests.json`、`config/story/campaign.json`、`data/jobs/blackmage-v31.json`、`data/jobs/marauder-starter.json`、`config/dungeons/windcut-quarry.json`、`data/jobs/marauder-starter.json`、`data/jobs/conjurer-starter.json`、`evidence/run-checks-v31.json`、`career.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## tests/Reimagined.Server.Checks/Reimagined.Server.Checks.csproj

直接資料路徑：`config/dungeons/eight-party-drill.json`、`config/dungeons/totorak-study.json`、`config/dungeons/windcut-quarry.json`、`config/job-trials.json`、`config/story/battle-routes.json`、`config/travel/field-hunts.json`、`config/travel/fields.json`、`config/travel/flight.json`、`config/travel/mounts.json`、`data`、`data/jobs`、`data/jobs/spec-rotations`、`data/original-client/items/item-food.json`、`data/original-client/items/items.json`、`data/original-client/items/starter-and-progression.json`、`data/original-client/level-health.json`、`data/original-client/monster-hp-v3.json`、`data/original-client/quests/playable.json`、`data/original-client/spawns`、`data/story/msq/enemy-bindings.json`、`data/story/msq/scene-map.json`、`data/story/scenes/66130.json`、`state`、`state/character/career/characterId`、`state/character/career/dungeonClears/totorak.study`、`state/character/run`、`state/character/run/abilities`、`state/character/run/intermission/status`、`state/character/run/level`、`state/character/run/permanentLevelAtEntry`、`state/character/run/rerollsRemaining`、`state/combat/actors`、`state/conversion-cache/field-hunts`、`state/idle/roaming`、`state/location`、`state/server-checks`、`state/server-v31/careers.json`、`state/territory`、`state/territory/territoryId`、`state/type`.
間接候選：`config/characters/appearance.json`、`config/dungeons/eight-party-drill.json`、`config/dungeons/totorak-study.json`、`config/dungeons/windcut-quarry.json`、`config/job-trials.json`、`config/story/battle-routes.json`、`config/story/campaign.json`、`config/travel/field-hunts.json`、`config/travel/fields.json`、`config/travel/flight.json`、`config/travel/mounts.json`、`data`、`data/jobs`、`data/original-client/charamake-tc.json`、`data/original-client/field-output-parity.json`、`data/original-client/items/starter-and-progression.json`、`data/original-client/items/stat-caps.json`、`data/original-client/level-health.json`、`data/original-client/monster-hp-v2.json`、`data/original-client/monster-hp-v3.json`、`data/original-client/monster-skills.json`、`data/original-client/thm-progression.json`、`data/original-client/trait-damage.json`、`data/story/msq`、`data/story/scenes/{questId}.json`、`data/story/scenes/{q}.json`、`data/territories/geometry-gate.json`、`data/territories/npcs`、`data/territories/served-index.json`、`data/territories/travel-index.json`、`state`、`state/conversion-cache/field-hunts`、`state/conversion-cache/territories`、`state/conversion-cache/towns/uldah/district.json`、`state/server-v31`.
另有檔名常數（基底／讀寫角色待對照）：`config/dungeons/totorak-study.json`、`config/dungeons/windcut-quarry.json`、`config/dungeons/eight-party-drill.json`、`config/job-trials.json`、`config/story/battle-routes.json`、`config/travel/field-hunts.json`、`config/travel/fields.json`、`config/travel/mounts.json`、`config/travel/flight.json`、`field-careers.json`、`setting.json`、`setting.json`、`config/dungeons/totorak-study.json`、`config/dungeons/windcut-quarry.json`、`config/dungeons/eight-party-drill.json`、`config/job-trials.json`、`config/story/battle-routes.json`、`config/travel/field-hunts.json`、`config/travel/fields.json`、`config/travel/mounts.json`、`config/travel/flight.json`、`field.json`、`config/dungeons/totorak-study.json`、`config/dungeons/windcut-quarry.json`、`config/dungeons/eight-party-drill.json`、`config/job-trials.json`、`config/story/battle-routes.json`、`config/travel/field-hunts.json`、`config/travel/fields.json`、`config/travel/mounts.json`、`config/travel/flight.json`、`data/original-client/level-health.json`、`careers.json`、`data/original-client/items/items.json`、`data/original-client/items/starter-and-progression.json`、`careers.json`、`pacing-careers.json`、`{id}.json`、`{id}.json`、`data/original-client/items/items.json`、`data/original-client/items/item-food.json`、`e22-spec-careers.json`、`data/original-client/items/items.json`、`data/original-client/items/starter-and-progression.json`、`work/lane-jobquests/out/unlock-rules.json`、`e22-questlock-careers.json`、`e23-interim-careers.json`、`data/original-client/quests/playable.json`、`data/original-client/items/items.json`、`data/original-client/items/starter-and-progression.json`、`data/original-client/monster-hp-v3.json`、`data/original-client/items/items.json`、`{id}.json`、`{id}.json`、`pacing-checks.json`、`territory-checks.json`、`pacing-only-checks.json`、`in-process-checks.json`、`careers.json`、`server-checks-v31.json`、`config/dungeons/totorak-study.json`、`config/dungeons/windcut-quarry.json`、`config/dungeons/eight-party-drill.json`、`config/job-trials.json`、`config/story/battle-routes.json`、`config/travel/field-hunts.json`、`config/travel/fields.json`、`config/travel/mounts.json`、`config/travel/flight.json`、`story-careers.json`、`enemy-bindings-probe.json`、`absent.json`、`data/story/msq/enemy-bindings.json`、`data/story/scenes/66130.json`、`data/story/msq/scene-map.json`、`state/server-v31/careers.json`、`real-save-copy.json`、`evidence/server/msq-step-runtime.json`、`config/dungeons/totorak-study.json`、`config/dungeons/windcut-quarry.json`、`config/dungeons/eight-party-drill.json`、`config/job-trials.json`、`config/story/battle-routes.json`、`config/travel/field-hunts.json`、`config/travel/fields.json`、`config/travel/mounts.json`、`config/travel/flight.json`、`territory-careers.json`、`config/dungeons/totorak-study.json`、`config/dungeons/windcut-quarry.json`、`config/dungeons/eight-party-drill.json`、`config/job-trials.json`、`config/story/battle-routes.json`、`config/travel/field-hunts.json`、`config/travel/fields.json`、`config/travel/mounts.json`、`config/travel/flight.json`、`town-careers.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## tests/Reimagined.Store.Checks/Reimagined.Store.Checks.csproj

直接資料路徑：`data/jobs`、`data/original-client/items/items.json`、`data/original-client/store/catalogue.json`、`data/original-client/travel`.
間接候選：`data`、`data/original-client/charamake-tc.json`、`data/original-client/items/starter-and-progression.json`、`data/story/scenes/{questId}.json`.
另有檔名常數（基底／讀寫角色待對照）：`data/original-client/store/catalogue.json`、`work/lane-store-impl/drop/data/original-client/store/catalogue.json`、`data/original-client/items/items.json`、`careers.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## tests/Reimagined.Travel.Checks/Reimagined.Travel.Checks.csproj

直接資料路徑：`data/jobs`、`data/original-client/items/items.json`、`data/original-client/travel`、`data/original-client/travel/flight-e17.json`、`state`.
間接候選：`data`、`data/original-client/charamake-tc.json`、`data/original-client/items/starter-and-progression.json`、`data/story/scenes/{questId}.json`.
另有檔名常數（基底／讀寫角色待對照）：`data/original-client/items/items.json`、`careers.json`、`data/original-client/travel/flight-e17.json`.
依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。

## 已知不能僅靠data/config解除的限制

- Quests原檢查另讀work/e25c/out/playable-before-e25c.json等歷史fixture。
- Runs原測試有state真實存檔複製及state/evidence寫入，不能把私人成果當一般測試fixture上傳。
- Server原測試會寫state/server-checks，部分依賴轉換碰撞／markers；state不能整包上傳解決。
- Python有工作目錄歷史備份、原版exe/Kawari跨檢、瀏覽器／商城子程序等條件；離線資料充足不代表所有測試環境充足。
- 沒遊戲環境的可執行性需後續逐套件隔離驗證；本任務不建置或啟動服務。
