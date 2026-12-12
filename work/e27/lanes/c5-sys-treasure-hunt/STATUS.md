# c5-sys-treasure-hunt STATUS (尋寶／藏寶圖)

Codex proposal: work/codex/systems/task25-coverage.md row 3 "尋寶與寶圖" -> work/codex/systems/solo-round2/treasure (README.md,
rules.patch = a 21-line Python `MapHunt`, check.py). Treated as clue data; every id/name/value below was re-read from the TC sheets.
Other lanes on the topic: none for treasure maps (checked work/e27/lanes: open-*, sys-*, wire-*, fate-*, leve, xrev-*, x-*, job-*, duty*).
Neighbours: sys-gathering (library only; would be the map source) and the main-tree E24 duty coffer path (240/940/op 383 in
duty_director.py / bridge_front.py) for duty chests. Neither is touched.

**Chosen version: this lane's C# host (E27/TreasureHuntHost.cs). Codex's Python `MapHunt` is not adopted.** Reasons: its spot is picked by
the caller, its dig needs an exact Level id with no radius, and it has no unlock check and no abandon. Its open -> encounter -> claim steps
have no documented wire or data. Keeping one rules owner, in the host, avoids two rule sets.

## Deliverable
- `c5-sys-treasure-hunt.patch`: 6 NEW files. `git apply --check` from the repo root: OK, writes nothing.
  - `src/Reimagined.OriginalFront/E27/TreasureHuntHost.cs`: `TreasureHuntHost` (dig / decipher / abandon / state) and `TreasureHuntChecks` (self-test replay).
  - `work/original-client-run/e27_treasure_hunt_front.py`: observe-only 473 hook, plus a 488 log line from host results.
  - `work/original-client-run/e27_treasure_hunt_replay.json`: 20 cases.
  - `work/original-client-run/e27_treasure_hunt_test.py`: front replay test.
  - `work/original-client-run/e27_treasure_hunt_check_data.py`: re-reads the TC sheets.
  - `data/original-client/e27-sys-treasure-hunt/treasure-g1.json`: G1 data, 45 spots, with source page hashes.
- `HOOKS.md`: H1-H4 for Program.cs, F1-F3 for bridge_front.py, optional suite lines. `register.json`.
- Generators (lane only, not in the patch): `build_treasure_data.py` and `build_fixture.py`. `stage/` = the files the patch was cut from.
- **Switch `OF_TREASURE_HUNT`, default off.** Inert until the hooks are added and the switch is 1.
  - The front hook is observe-only. The 473 still goes down the existing action path, so with the switch on the only extras are the rules message and a 488 line.
  - The host refuses everything until quest 66747 is complete. That quest is not in data/original-client/quests/playable.json (MEASURED grep count 0), so today even with the switch on every dig answers `not-unlocked`.

## Decisions (接 4 / 要改 3 / 先留 5)

| # | Item | Decision | Reason / evidence |
|---|---|---|---|
| 1 | 陳舊的地圖G1 6688 -> 寶物地圖G1 2001087 (TreasureHuntRank 1) | 接 | MEASURED: TreasureHuntRank_0.exd row 1 ItemName 6688, KeyItemName 2001087, MaxPartySize 1, InstanceMap 0. Item 6688 = 陳舊的地圖G1 (StackSize 1, IsUnique), EventItem 2001087 Singular = 寶物地圖G1. Rows 0 and 1 are identical. |
| 2 | Buried spots | 接, extended | MEASURED: TreasureSpot_0.exd row 1 has 45 subrows -> Level rows (Type 40, Radius 1.0) in territories 148/152/153/154/134/135/137/138/139/180/140/141/145/146/155, 3 per territory. Codex used only (1,0) -> Level 4512071 / 148, which matches. Row 0 = one empty subrow. |
| 3 | One deciphered map at a time | 接 + abandon added | MEASURED: HowToPage 1421 says one 寶物地圖 at a time, and you must find its treasure or discard it before deciphering another. Host refuses with LogMessage 3767 and has an `abandon` op. |
| 4 | Which spot a decipher assigns | 要改 | Codex lets the caller choose. Host now draws uniformly over the 45 subrows (INFERRED; owner decision). The draw is injectable for tests. |
| 5 | Dig success test | 要改 | Codex says "no distance" and wants an exact Level id. MEASURED: GeneralAction 20 挖掘 Description has "範圍：半徑30米", and HowToPage 1431 says a correct position always finds the chest. Host: same territory and 3D distance <= 30 m (3D vs horizontal INFERRED; owner decision). Recast 10 s / CooldownGroup 67 is in the data but not enforced (client-side; OPEN). |
| 6 | Unlock | 要改 (missing in Codex) | MEASURED: Quest 66747 浪漫的寶藏獵人 (SubCts802_01211) has GeneralActionReward [19 解讀, 20 挖掘]. Both Actions 1694/1695 have UnlockLink 25. Host refuses without the quest. |
| 7 | Chest spawn, enemies, open, time limit, rewards (Codex open/claim) | 先留 | No packet doc describes 240 CreateTreasure / 940 OpenTreasure / C2S 383. They are only MEASURED-STATIC comments in duty_director.py for duty coffers. The G1 chest's Treasure row, its enemy BNpcName rows, the time limit (LogMessage 3752 exists, value unknown) and its contents are not in local data (gap-ledger I02: no chest-content table). Content stays closed; a found dig answers `chest: open`. |
| 8 | 解讀 from the client | 先留 | The client's map selection packet is not documented. The front only logs a 473 type 1 id 1694 / type 5 id 19. The host `decipher` op exists for rules callers; its inventory delegates are unbound by default, so it refuses with `inventory-unbound`. |
| 9 | Getting maps (gathering with a cooldown, HowToPage 1411) | 先留 | sys-gathering is library-only with no gather wire. The map-gathering cooldown is not measured. |
| 10 | Higher ranks, party sizes, 寶物庫 portals | 先留 | Rank rows 11+ have InstanceMap. G5 (row 5) has MaxPartySize 8. Scope is G1 solo. Whether recruited NPC companions count toward MaxPartySize is an owner decision. |
| 11 | Chat feedback via SystemLogMessage 488 | 接 | 488 layout MEASURED (inventory doc 2.1 and summary 6); the encoder equals `inventory_packets.system_log_message`. Rows: 3750 解讀成功 [Item, EventItem], 3751 附近好像沒有… [0], 3758, 3759 發現… [0], 3760, 3761 [0], 3767 [EventItem], 3788. The on-screen text is INFERRED. |
| 12 | Persistence | 先留 | Host state is memory-only (`persisted:false`). The save slot is the owner's or integrator's call. |

(Counts: 接 = 1, 2, 3, 11; 要改 = 4, 5, 6; 先留 = 7, 8, 9, 10, 12.)

## Evidence labels
- **MEASURED** (TC named_tables, read with tools/store/exdio.py; physical type/offset checked against the EXH; page sha256 in treasure-g1.json `sources`):
  - Tables: TreasureHuntRank 1; TreasureSpot 1 (45 subrows); Level x45; Item 6688; EventItem 2001087; Quest 66747; GeneralAction 19/20; Action 1694/1695; HowToPage 1411/1420/1421/1431.
  - LogMessage rows 3750-3761, 3767 and 3788, with exact bytes in `textHex`.
  - Packet docs: 473 layout (docs/original-client-travel-packets.md table) and 488 layout (docs/original-client-inventory-packets.md 2.1).
- **INFERRED**:
  - 3751/3759/3761 choose 寶箱 when IntegerParameter(1) == 0, else 傳送魔紋. This comes from reading the macro bytes `02 08 1b e4 e8 02 01 ff07 寶箱 ff0d 傳送魔紋 03` with the standard SeString expression table. The front sends param 0.
  - 3750 params = [Item row, EventItem row].
  - Also INFERRED: the dig action type (type 1 id 1695 or type 5 id 20; both accepted), uniform spot draw, and 3D distance.
- **OPEN**:
  - The dig action reply. Does the client wait for an ActionEffect, and is the action locked or greyed without the UnlockLink 25 bit in PlayerSetup?
  - The decipher wire, the map marker on the map, and the key item into container 2004 (835 to 2004 with an EventItem id is untested).
  - The chest spawn, its enemies, the time limit, contents, map gathering and its cooldown, and persistence.

## What I ran (all in the scratch folder outside the repo; nothing in the main tree was changed)
- `build_treasure_data.py` read the TC sheets and wrote 45 spots, radius 30.
- `e27_treasure_hunt_test.py`: PASS 42/42. It ran on a `git apply` of the patch into an empty scratch folder, plus copies of travel_packets.py, inventory_packets.py and tools/store/exdio.py. It includes the cross-checks against travel_packets.decode_action_request and inventory_packets.system_log_message.
- `e27_treasure_hunt_check_data.py`: PASS 18/18 (10 page hashes, names, 45 Level points, radius text, 12 LogMessage byte strings).
- .NET 8.0.428 (work/engine_route/dotnet, private artifacts path):
  - A scratch console built from TreasureHuntHost.cs alone: 0 warnings, 0 errors. `TreasureHuntChecks` on the applied tree: 23/23.
  - `git archive HEAD src` plus the new file: Reimagined.OriginalFront.csproj builds with 0 errors.
- `git apply --check work/e27/lanes/c5-sys-treasure-hunt/c5-sys-treasure-hunt.patch` from the repo root: OK.
- Not run: the main-tree build, run-suites.sh, the game, any server.

## Shortest live measurements (owner session)
1. With 66747 marked complete in a test save, look at the 挖掘 / 解讀 general actions. Usable or greyed? This settles whether the UnlockLink bit is needed.
2. Press 挖掘 once in 中拉諾西亞 (148). The bridge log shows the 473 hex. This settles type 1/1695 vs type 5/20, and whether the client stays in a locked or casting state without an ActionEffect.
3. With switch on and a host test state on spot (1,0), stand at Level 4512071 (364.9, 6.7, 60.1) and dig. Check that the chat shows 發現隱藏的寶箱！ (3759 [0]); dig 40 m away and check 附近好像沒有寶箱…… (3751 [0]). This settles the param reading.
4. With 陳舊的地圖G1 in the bag, use 解讀. Capture every C2S packet. This settles the decipher wire.

## Owner decisions (conservative defaults taken)
- Spot draw: uniform over the 45 G1 spots (default).
- Dig distance: 3D, 30 m (default, stricter than horizontal).
- G1 only, solo; NPC companions are not counted toward MaxPartySize (no party needed for G1).
- Whether quest 66747 浪漫的寶藏獵人 joins the playable quest set. Default: not added here (quest lanes own that). The system therefore stays closed.
- Chest contents and enemies: no local table. If ever created, they are an adaptation to be labelled. Default: closed.
