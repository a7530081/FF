# Original client: feature audit and restoration roadmap

Date: 2026-12-06. Read-only audit. Nothing was launched, no port was bound, no source was edited. Scripts and raw outputs: `work/feature-audit/` (`mine_all.py` -> `ipc_all_summary.json`, `mine_ipc.py`, `mine_detail.py`, `cand.py` -> `cand.txt`).

Evidence labels used in every table:
- **LOG** = seen in run logs under `work/original-client-run/logs` (all no-input runs, see 2.1).
- **FRAME** = a frame file exists (named).
- **CODE** = implemented in our code, never confirmed live.
- **REF** = inferred from the pinned reference sources (Kawari commit `4d92fd36`, a 7.58-era tree: ZoneInit 136 B; FFXIVOpcodes TW 7.3; Machina TraditionalChinese.txt; FFXIVClientStructs). Read-only, untrusted, emulator sources are reference implementations and not truth. Names marked **(community)** come from those lists, not from our exe.
- **UNTESTED** = no log line and no frame. This is the default status in section 3.

---

## 1. What the server handles today

### 1.1 Lobby (`lobby_b.py`, port 54994) - all LOG-confirmed on the way to the world

| Client opcode | Meaning | Reply |
|---|---|---|
| 5 LoginEx, 6 ShandaLogin (1456 B) | Blowfish key probe and login (LOG 38x ShandaLogin, 38x ServiceLogin, 36x GameLogin) | LoginReply 12, DistWorldInfo 21, DistRetainerInfo 23 |
| 3 ServiceLogin (24 B) | account and character list | ServiceLoginReply 13 (2472 B, up to 8 characters from `state/original-client/lobby-characters.json`) |
| 4 GameLogin (32 B) | character chosen | GameLoginReply 15 (160 B: zone host 127.0.0.1:54995) |
| 11 CharaMake (496 B) | reserve name / create / delete / rename... | CharaMakeReply 14, Nack 2. **Patched in `pending-charamake/*.patch` only; not applied to live files and never seen in a log** (reserve/create/delete = CODE). Other actions (rename, remake, move, retainer) answer Nack. |

Any other lobby opcode: logged as "unrecognised lobby opcode" (0 occurrences in all lobby logs).

### 1.2 Zone and chat connection (`zone_c.py`, port 54995)

Segment level: Setup(1) -> Initialize(2), KeepAliveRequest(7)/Response(8), chat connection (conn_type 2) -> `ChatLoginReply` (chat op 2). **Chat-connection IPC is logged only**: `on_segment` forwards to `e3.on_client_ipc` only when `kind == 'zone'` (zone_c.py ~line 299). The docs say `/say recruit` works through client op 674, but 674 was never seen in any log (0 occurrences) and Kawari sends chat on the chat connection. The /say command path is therefore **CODE only and probably unreachable**; the working control path is `play-control.txt` (LOG: 319 `play-1796526565` front lines).

Client -> server handled in code:

| Opcode | Name / source | What we do | Evidence |
|---|---|---|---|
| 632 (120 B) | InitRequest (named from our logs) | triggers burst A (login data + InitZone) | LOG 36/36 runs |
| 866 (72 B) | FinishLoading (our logs) | triggers PlayerSpawn | LOG 36/36 |
| 119 (32 B) | ClientTrigger (community name) | only sub-command 0xC9 (=201 FinishZoning) acted on: LOADWAIT log, `ready` to rules, ZoneIn reply (`--e3-load zonein`) | LOG |
| 911 (24 B) | UpdatePosition (TW verified) | forwarded to rules at 10 Hz | LOG 7491 |
| 603 (40 B) | UpdatePositionInstance (likely) | same decode | UNTESTED (0 in logs) |
| 316 (32 B) | ping with coordinates | `PingReply` 499 only with `--e3-load pong` (Play-Original uses `all`) | LOG 631 (reply: CODE) |
| 473 / 117 / 115 | ActionRequest / with position / with target position | validated by rules, native-echo matching | LOG 953 (473 only) |
| 527 (24 B) | ZoneJump | rules `zonejump{exitId}` -> `zone_change` | **0 in logs** (CODE; docs list it as needing the owner) |
| 674 (1056 B) | SendChatMessage | commands recruit/disband/auto/manual/engage/goto | **0 in logs**, see chat note |

Server -> client we send (TC opcode, size; "CODE" unless noted; all of these were accepted without error in no-input runs, which is LOG for "accepted" and FRAME only where a doc names one):

| Group | Packets |
|---|---|
| Login burst | ContainerInfo 103 x23 containers, **all empty** (0 items); PlayerStats 337 (level-scaled, `level_packets.py`); PlayerSetup 483 (2848 B: name, class, levels[32], tutorial flag 0x866 bit 7); UpdateClassInfo 126; PrepareZoning 474; InitZone 916 (mode 0, no obfuscation); PlayerSpawn 159 |
| Load gate | QuestActiveList 398 (empty), QuestCompleteList 503 (empty), DailyQuests 682, DailyQuestRepeatFlags 698 (all zero; INFERRED to shorten the 46 s load), PingReply 499 |
| World actors | NpcSpawn 198 (monsters with BNpcName/ModelChara/NpcEquip, companions with customize+gear), DeleteActor 706, ActorMove 222, ActorSetPos 937 (warp), UpdateHpMpTp 589, StatusEffectList 851, PartyList 136 (up to 8 x 456 B), UpdateHate 801 / UpdateHater 984 |
| Combat | ActorCast 166, Effect 872, AoeEffect8 335 (only behind `--e3-aoe`; 16/24/32 defined, unused), ActorGauge 987 (THM/BLM-family gauge) |
| ActorControl 921 categories | 2 (state), 4 (combat on/off), 6 (death), 14, 15 (cancel cast), 23 (HoT/heal flytext), 81 (raise), 200 (raise VFX), plus ActorControlTarget 791 (50) |
| ActorControlSelf 522 categories | 7 (EXP log message), 9 (ClassJob update), 10 (level-up effect), 16 (start recast), 43 (UI EXP), 200 (ZoneIn), 257 / 276 (duty-helper slot fill for the party list), 521 (item level), 608 (equip display flags), 700 (reject action), 0x750 (our cast-queue category used by the in-memory patch E4_CAST_QUEUE) |
| Defined, not sent | WeatherChange 233 (8 B), InitResponse / UnkZoneLoad1/2 (no TC opcode known), AoeEffect16/24/32, ActorControlTarget except 50 |

**Not implemented at all (no packet, no handler):** items (ItemInfo 416, UpdateInventorySlot 835, CurrencyCrystalInfo 298, InventoryTransaction 596/464/836), ModelEquip 420 (equipment is only baked into PlayerSpawn/NpcSpawn model fields), events (EventStart 721, EventPlay 502 and the numbered variants, EventFinish 177), SystemLogMessage 488, quest updates (UpdateQuest 718, QuestFinish 419, QuestTracker 820), ObjectSpawn 786 (EventObject), any ENpc spawn, weather, map/aetheryte data, Playtime 273, FreeCompanyInfo 119 and every social list.

### 1.3 Rules link (`bridge_front.py` <-> `Reimagined.OriginalFront/Program.cs`, 127.0.0.1:54996 JSON lines)

- front -> rules: `hello, sync, ready, pos, command, request, confirm, intent-failed, zonejump`.
- rules -> front: `spawn, despawn, move, hp, status, cast, intent, confirmed, intent-expired, cancel, effect, death, raise, party, combat, warp, level, gauge, result, log, mode`.
- Rules side owns: THM career (`state/original-client/careers.json`), career EXP (40/kill + `CareerExperienceToNext`), draft offers auto-taken by build preference (no UI), 8-job starter equipment on `careers.json`, field monsters, companion AI, loot rolled by `FieldWorlds.Reward` -> `RunService.AwardEnemyLoot`. **That loot lands in `career.OwnedEquipment` / `career.Inventory` only; no packet tells the client**, and `career.Inventory` is `id -> count` with no container, slot or stack index (gap for stage 1).

---

## 2. What the client asked for and got no answer

### 2.1 Coverage and method (read this before trusting the counts)

- Source: 87 log files (43 `*stdout.log`, 43 `lobby-b-*.log` copies, 1 `play-*-front.log`), de-duplicated by (timestamp, connection, IPC number, opcode): **10,655 distinct client IPC events in 36 runs** (`mine_all.py`).
- Every one of these runs was **no-input** (agent-launched, auto-login, screenshots only). No window was ever opened by a human in a logged run. The only `-play` tagged log is the agent's E4 run. **The baseline therefore covers login, loading, idle in the world, and server-driven combat; it contains no "opened a window" traffic.** Window-opening opcodes are unknown and are on the owner-capture list (section 5).
- Run length 63-400 s. Phase split used: login/loading (before PlayerSpawn), first 5 s after spawn, in-world.

### 2.2 Counts (three separate numbers)

1. **Distinct client opcodes that arrived with no handler: 8** (of 14 seen): 479, 677, 510, 580, 386, 499, 646, 492 = **936 packets, 8.8% of all 10,655**. (316 is answered only with `--e3-load pong`; 119 is partly handled.)
2. **ClientTrigger (119) sub-commands ignored: 9 of 10 seen** (only 0xC9 acted on) = 536 of 572 trigger packets.
3. **Static client send-site opcodes never seen live: 171 of 182** (`data/original-client/opcodes-tc-7.3.json`: 182 distinct, 11 of them seen: 911, 473, 119, 479, 510, 677, 580, 386, 866, 646, 492; 316, 632, 499 are not in the static table). The 171 include everything behind windows, NPC talk, items, travel and settings.

### 2.3 The unhandled opcodes

All names are **community-list guesses by payload size plus content plus sender cluster**, not identifications. TC only publishes 4 client names (911, 355, 544, 188; 544 and 188 conflict: 8 B instead of 40/216). Sender cluster addresses are exe RVAs from `e2_client.json`.

| Op | Size | Count (runs) | When | Payload | Candidate (community) | Confidence |
|---|---|---|---|---|---|---|
| **479** | 16 | **604** (33) | first at spawn+<5 s, then **every 10.00 s** (median 10.00, p10 9.79, p90 10.15; same cadence as ping 316) | u32 + f32 x,y,z; xyz equals the player position (run `play`: 398.4, 87.2, 175.0 = rules `entered`); **exactly one distinct u32 per run**, repeated | `NewDiscovery {layout_id u32, pos}` (Kawari, 16 B). Reads as a map-discovery (sub-area / aetheryte / MapRange) request that the client **retries every 10 s because nothing answers**. Sender 0x81d4fe/0x81d610 is next to ZoneJump 527 (0x81ee8e). Top ids: 4098244 (149 packets), 2066013 (118), 4098719, 4098665 | likely; not checked against planmap layout ids |
| **677** | 16 | 72 (36) | spawn+<1 s, twice per login: byte 10 = 1 then 2, rest zero (u16 `7f00` garbage in tail) | `00..00 0000 01 00 007f0000` / `...02...` | `SocialListRequest {u64 community_id, u16 next_index, u8 request_type (1 Party, 2 Friends...), u8 sequence}` (Kawari). 11 send sites in 0x912970-0x941569 fits one request type per social agent | likely (type 1 = party, 2 = friends) |
| **510** | 8 | 72 (36) | spawn+<1 s, twice per login, all zero | `0000000000000000` | 8 B login-time requests in Kawari: `RequestBlacklist {u16 sequence + 6 pad}`, `RequestPlaytime`, `RequestFellowships`, `RequestCrossworldLinkshells`, `RequestMailbox`, `SetClientLanguage`, `UnkCall2`. Single site 0x9264f0 | candidates only; docs E7 found a "Blacklist InfoProxy loaded" flag that is cleared until a blacklist answer, which makes RequestBlacklist the best fit for one of 510/580 |
| **580** | 8 | 54 (36) | same burst, once or twice | all zero | same candidate set; single site 0x91c6f0 | candidates only |
| **386** | 8 | 54 (36) | same burst | zero, or `0001000000000000` (17x) | same candidate set; 2 sites 0x91f400/0x91f4e0 | candidates only |
| **499** | 8 | 36 (36) | once per login | `07000000` | TC send site not in static table; our logs call it ZoneInitAck (E3 0x1bcbfc0) | unknown |
| **646** | 8 | 36 (36) | once per login | `0100 xxxx 88020000`-style, varying | 14 sites in 0x92b310-0x92e4e2 (agent cluster) | unknown |
| **492** | 8 | 8 (2: e10d, E1 `zone_c`) | in-world, pairs `04000000 66020000` then `00000000 66020000` (and `7b010000`) while companions were moving/fighting | u32 flag + u32 id | 2 sites at 0x5f9f70 (same cluster as UpdatePosition 911 / 603) | unknown (looks like a start/stop toggle of an object id) |

ClientTrigger (119) sub-commands, 572 packets (u32/u16 command is the first field; Kawari `ClientTriggerCommand` names are **(community)**):

| Cmd | Count | Phase | Community name | Handled |
|---|---|---|---|---|
| 0xC9 = 201 | 36 | end of load | FinishZoning | yes |
| 0xC81 = 3201 | 36 | start of load | BeginLoading | no |
| 0x3EA = 1002 | 36 | login | **no name in Kawari** | no |
| 0x330 = 816 | 36 | login | **no name in Kawari** (808 DirectorTrigger is a neighbour) | no |
| 0x132 = 306 | 85 | login and idle | ShownActiveHelp | no |
| 0x3F3 = 1011 | 72 | login | **no name in Kawari** (1009 is OpenSharedFATEWindow) | no |
| 0x1 | 153 | in-world | ToggleWeapon (draw/sheathe) | no |
| 0x3 | 59 | in-world | SetTarget | no (our auto-targeting ignores the player's own target) |
| 0x4 | 57 | in-world | SetSoftTarget | no |
| 0x328 = 808 | 2 | in-world | DirectorTrigger | no |

Note: the `0x1`/`0x3`/`0x4` hits come from the client's own auto behaviour (draw weapon on combat, auto-target); nobody pressed keys.

### 2.4 Read-only reference naming: the pinned lists

`data/original-client/opcodes-tc-7.3.json` carries 746 server cases (94 with names: 72 TW published + our "likely/guess" additions) and 182 client send sites (4 TW names). Machina `TraditionalChinese.txt` in the pinned pack lists server-side names only. Useful verified-or-likely TC server opcodes for the roadmap: ContainerInfo 103, CurrencyCrystalInfo 298, ItemInfo 416, UpdateInventorySlot 835, InventoryActionAck 836, InventoryTransaction 596, InventoryTransactionFinish 464, ModelEquip/Equip 420 (72 B recorded = Kawari, **scrambled family**), EventStart 721 (24 B), EventFinish 177 (16 B), EventPlay 502 (+ EventPlay4 221, 8 647, 16 588, 32 764, 64 349, 128 626, 255 946), SystemLogMessage 488, Examine 746, Playtime 273, FreeCompanyInfo 119, ObjectSpawn 786 (64 B), UpdateQuest 718, QuestFinish 419 (guess), QuestTracker 820 (guess), MarketBoard* 362/381/493/923, Retainer 693, CraftingLog 109, GatheringLog 936, Logout 550, CFNotify 388, DesynthResult 168 / ResultDialog 752 (probably EventResume family, treat carefully).
Recorded payload sizes exist in our dispatcher table for 420, 721, 177, 786 only. **For 416, 835, 596, 464, 836, 298 the TC size is not recorded** (they are not in the duty recorder). Kawari sizes (UpdateItem 64, InventoryTransaction 48, Finish 16, ActionAck 16, CurrencyCrystalInfo 24, ContainerInfo 16) are the starting guess; ContainerInfo 16 B is already accepted live by 23 x 36 login bursts.

---

## 3. Feature inventory

Columns: status / packets and source / TC data needed / depends on / size / verification.
Default status is **UNTESTED**. "Native" means the client does it with no server involvement. Verification codes: **R** = packet replay or unit vector against recorded bytes (engineering only), **F** = no-input frame capture (`capture_window.py`, runs 3-6 min) can show it, **H** = needs the owner's hands (a window must be opened or a key pressed); for H the plan is to log every client IPC with payload during the owner's session (the logs already do this) and bring the log back.

### 3.1 Character

| Feature | Status | Packets / source | TC data | Depends | Size | Verify |
|---|---|---|---|---|---|---|
| Equipment change per slot (weapon, off hand, head..feet, ears, neck, wrists, 2 rings; soul crystal) | UNTESTED. Today gear exists only as model ids baked into PlayerSpawn; Character window equipment list is **inferred empty** (23 empty ContainerInfo) | client InventoryModify **355** (48 B, TW verified) = ItemOperation {context, kind Move/Exchange..., src actor/container/slot/stack/item, dst ...}; server InventoryTransaction 596, UpdateInventorySlot 835 x2, InventoryTransactionFinish 464, InventoryActionAck 836, then ModelEquip 420, PlayerStats 337, ActorControlSelf 521 (item level). REF: Kawari `servers/world/src/zone_connection/item.rs`, `core/src/ipc/zone/client/item_operation.rs` | Item sheet (ModelMain/Sub, EquipSlotCategory, ClassJobCategory, LevelEquip, stats), container ids (Equipped 1000...) | inventory display (3.2) | L, **hard** | R for 355 decode (replay needs one real capture); H to trigger |
| Armoury chest (containers 3200-3209, 3300) | UNTESTED; containers announced empty | ContainerInfo 103 + ItemInfo 416 per container (REF Kawari `send_container`) | Item sheet, per-job slot rule | equipment | M | H |
| Gear sets | UNTESTED | client EquipGearset (72 B) / EquipGearset2 (128 B) **(community)**; TC has 72 B at 133 and 866 (866 is FinishLoading) and 128 B at 118, so only 118 is a size candidate, unnamed | gearset save is client-side local data plus a server record; unknown | equipment | M | H |
| Glamour / dye / glamour plates | UNTESTED | PrepareCastGlamour (439) etc. are ClientTrigger commands **(community)**, DyeInformation 24 B | Stain, GlamourDresser sheets | equipment | M-L | H |
| Job change by weapon swap | UNTESTED | server side: after equip of a different weapon send UpdateClassInfo 126 + ClassJob in PlayerSetup parts + hotbar/job gauge swap (REF Kawari `change_class_based_on_weapon`, `_soul_crystal`). Rules already forbid weapon-driven job swap as a "run-level offer"; permanent job change = Roguelike rule: **must come from rules** | ClassJobCategory, ClassJob.ItemStartingWeapon | equipment, hotbar, gauge | M, normal after 355 works | H |
| Attributes window | UNTESTED; PlayerStats 337 (144 B) sent; level-scaled values (`level_packets.py`) | PlayerStats recomputed on equip | BaseParam, Item stats | equipment | S | H |
| Character window item level / equipment flags | UNTESTED; ActorControlSelf 521/608 exist in code | | | | S | H |

### 3.2 Inventory

| Feature | Status | Packets | Data | Depends | Size | Verify |
|---|---|---|---|---|---|---|
| Inventory display (4 bags x 35, crystals, currency, key items, armoury) | UNTESTED. Containers announced with 0 items; rules hold items as `id->count` | ContainerInfo 103 (accepted), ItemInfo 416, CurrencyCrystalInfo 298; sizes of 416/298 **unverified in TC** | Item, ItemUICategory, stack sizes | **rules inventory model with container/slot** (currently missing) | L, hard (size/handler check) | R sizes against exe handler (static, read-only), H display |
| Item move / split / merge / swap / discard / sort | UNTESTED | 355 with kinds Move, Split, Merge, Discard, Exchange (REF `ItemOperationKind`) | | display | M | H |
| Gil and currencies, tomestones, key items | UNTESTED; gil exists in rules (`career.Gil`) | CurrencyCrystalInfo 298 (container 2000 gil), key items container 2004 | Item rows | display | S | H |
| Item use (potions, food, teleport tickets) | UNTESTED | ClientTrigger/ActionRequest with action type Item (473 `type` field), server Effect + inventory update | Item.ItemAction, Status | display, combat | M | H |
| Loot -> inventory (the missing piece of the loop) | **Client unaware today.** Rules roll drops; no packet | ItemInfo/UpdateInventorySlot for the new slot, SystemLogMessage 488 "obtained", ActorControl loot VFX not needed | Item.Name verbatim | display | M | F (a kill in a no-input run, then the owner opens the bag) |
| Materia meld / extract, repair, desynthesis | UNTESTED, low priority for the V3.1 route | RequestMateriaMeld, RequestRepair, RepairItem **(community ClientTrigger)**, DesynthResult 168 | Materia, ItemRepair | equipment | M each | H |
| Retainers, market board | stub only (see 3.10) | | | | | |

### 3.3 Hotbars and actions

| Feature | Status | Notes | Size | Verify |
|---|---|---|---|---|
| Hotbar contents and save | **Native.** Hotbar is client-side (local DAT in the copied `userdata`); E3 doc: starts empty; the owner must drag actions | LOG: hotbar GCD sweep and recast shown for slot 1 in E4-E7 frames when an action was present (`evidence/original-client/e4-central-castbar-blizzard.png`). Whether the client also uploads hotbar to server settings: **unknown** (config-upload ops never seen) | S (document) | F/H |
| Action learn display | Native: client derives learned actions from level; message after our UpdateClassInfo (play doc E5 table, INFERRED) | S | F |
| Macros | Native, client-side; **untested** | S | H |
| Job gauge | THM/BLM family sent by `gauge_packets.py` (FRAME: `e6`/`e7` docs list gauge frames). Other jobs: **no gauge packets**; E6 notes every non-BLM family gauge is a different packet | M per family; normal | F |
| Action cost / recast / GCD | Native with server queue stub (E4-E9, many FRAME shots) | | | |
| Role actions, limit break | UNTESTED; Limit Break is a client bar plus ActionRequest | | M | H |

### 3.4 Targeting and combat UI

| Feature | Status | Packets | Size | Verify |
|---|---|---|---|---|
| Enmity list / hate | CODE: UpdateHate 801, UpdateHater 984 sent; e3 doc says visible in E3.4 frames | | S | F |
| Target, focus target, target of target, soft target | Client sends ClientTrigger 3/4 (LOG 59/57 packets, ignored); server never mirrors target into rules (rules pick targets). Focus/ToT are client-side. Player target changes do not steer auto-casting | S-M | F/H |
| Markers (head marks, waymarks) | UNTESTED | PlaceFieldMarker 969, PlaceFieldMarkerPreset 586 (TW verified); client ApplyFieldMarkerPreset (104 B) **(community)** | S | H |
| Status effect bar | FRAME `e9d-ally-status-regen-158-...` (companions), player status docs E7-E9 | | done | |
| Death / raise | FRAME `e9d-TESTAID-brd-down-...` (respawn-style raise) | | done | |
| Limit break gauge | UNTESTED | | M | H |

### 3.5 Movement and travel

| Feature | Status | Packets / reference | Data | Depends | Size | Verify |
|---|---|---|---|---|---|---|
| Walking, jump, collision | Native; UpdatePosition 911 forwarded (LOG 7491). Server does not enforce | | | | done | F |
| Zone lines | CODE: ZoneJump 527 (24 B) -> rules `zonejump` -> PrepareZoning + InitZone. **0 occurrences in logs; only `goto` console warps were exercised** (E5: territory changes by `goto`) | exit ids from `data/territories` ExitRange | | | M | H (walk into a zone line), R decode (`decode_zonejump`) |
| Teleport (aetheryte menu), Return, Aethernet | UNTESTED. Client Teleport window is Native but needs the **aetheryte attune list** from PlayerSetup (offsets in the 2848 B packet; not filled) and a teleport request ClientTrigger (TeleportQuery 202 community); rules already have fares (`TravelBook`, `teleport-fee-v1`) | PlayerSetup attune bitmask, ClientTrigger 202, then PrepareZoning/InitZone | Aetheryte, TerritoryType | PlayerSetup layout | L, hard | H |
| Aetheryte attune | UNTESTED (needs ENpc/EventObject + event scene, see 3.6) | EventStart/EventPlay + `NewDiscovery` family | | events | L | H |
| Mounts, sprint, swimming, flying | UNTESTED. Sprint/mount are actions through 473; mount needs server-side status + `ActorControl` (Mount, 101 Dismount trigger community) and mount unlock bitmask in PlayerSetup; swimming/flying client-native but flag-gated | | | PlayerSetup | M each | H |
| Weather / time | `WeatherChange` 233 defined, **not sent** (default weather from InitZone u16) | | | | S | F |
| Fall damage, jump pads, gimmicks | UNTESTED | FallFromArena 24 B community | | | S | H |

### 3.6 NPC interaction (the next big gap after items)

| Feature | Status | Packets | Data | Depends | Size | Verify |
|---|---|---|---|---|---|---|
| Town and quest NPCs standing in the world | **No ENpc is ever spawned.** The client has the EventNPC placements in level files (550/433/366 in 140/141/145, see `original-client-spawns.md`), the server must send them | NpcSpawn 198 with ENpcBase/ModelChara/NpcEquip, ObjectSpawn 786 for EventObjects | `data/territories/npcs` (WP04), ENpcResident names verbatim | | M | F |
| Talk | UNTESTED | client StartTalkEvent (16 B) **(community)**; server EventStart 721 (24 B), EventPlay 502 family, EventFinish 177 (16 B); client EventYieldHandler / EventReturnHandler (size-ambiguous) | quest `luab` scripts are in the client; **server must drive the scene state machine per script** | ENpc spawn | L, **hard** | H |
| Shops buy/sell | UNTESTED | REF Kawari `events/shop.rs` (event + inventory transactions) | Shop, GilShopItem | events, inventory | L | H |
| Quest accept / progress / complete / journal / tracker | UNTESTED; QuestActiveList/CompleteList sent empty to unblock loading. Rules have the full story runtime (`docs/server-v31.md`, `StoryQuestHost`) but nothing reaches the client | QuestActiveList 398, UpdateQuest 718, QuestFinish 419 (guess), QuestTracker 820 (guess), event packets above | Quest sheet, Level rows | events | L, hard | H |
| Cutscenes | Native scenes inside scripts; server only sequences EventPlay/Resume; opening cutscene intentionally skipped (charamake doc gap 2) | | | events | L | H |
| Inn, guilds, class/job guild (job quests, weapon give) | UNTESTED | events + inventory (quest rewards) | job quest data exists (`data/story/jobquests`) | quests, inventory | L | H |
| Crafting, gathering, fishing | out of scope for V3.1 priority | | | | | |

### 3.7 Map and navigation

| Feature | Status | Notes | Size | Verify |
|---|---|---|---|---|
| Map window, minimap | Native from TerritoryType / PlaceName; minimap visible in E1 frames (`evidence/original-client/c1-...`). Discovery state: client keeps asking (op 479 x10 s) | answer `NewDiscovery` family (needs the server opcode, unknown) | S-M | F |
| Quest / FATE / hunt markers on map | UNTESTED; requires quest list and Level rows | | M | H |
| Aetheryte on map | needs attune list, see 3.5 | | | |

### 3.8 Party and NPC companions

| Feature | Status | Notes | Size | Verify |
|---|---|---|---|---|
| Recruit / disband companions | CODE+FRAME: `recruit` command in `play-control.txt`; party list frames e5-e9 (e.g. `e9d-ally-status-regen-158-...`). **No in-game UI to recruit** (Duty Support / Trust window not served) | M | F |
| Party list | PartyList 136 + duty-helper slot fill 257/276 (E5-E7 FRAME; name override "其他遊戲角色" fixed by InitZone flag 0x0002) | done | F |
| Duty entry with NPC party, duty finder window | UNTESTED. Client Duty Support: OpenDutySupportWindow/RegisterDutySupport (ClientTrigger 2653/2654 **community**), server DawnContent availability list (`duty_support_information`-style packet, TC opcode unknown), CFNotify 388 (TW verified), director packets | DawnContent sheet | L, hard | H |
| Companion death, raise, healing | FRAME `e9d-TESTAID-*` (marked test aid) | | done | |

### 3.9 Progression

| Feature | Status | Notes | Size | Verify |
|---|---|---|---|---|
| Level / EXP | FRAME (E5-E7 level-up frames: `docs/original-client-play.md` E5 table), gain message via ActorControlSelf 7 | done | F |
| Class / job change, unlock | UNTESTED (see 3.1; job unlock must follow rules) | M | H |
| Skill learning display | client-derived, INFERRED | S | F |
| Achievements, hunting log, collections | UNTESTED; Playtime 273 (TW verified) and the unnamed login requests may feed them | S-M | H |
| Duty/quest "complete" rewards | rules grant (gil/items); client unaware | see loot | |

### 3.10 Social / system windows to stub cleanly (single-player build)

All UNTESTED. The login burst shows the client **already requests** party list (677 type 1), friends (677 type 2), and several 8 B lists (510/580/386, candidates blacklist/playtime/fellowships/CWLS/mailbox/language). Goal: answer with empty lists so each window opens empty and no error text appears.

| Window | Request (community) | Server reply (community name; TC opcode mostly unknown) | Size |
|---|---|---|---|
| Friend list, blacklist | SocialListRequest(2), RequestBlacklist | SocialList / BlackList (REF `core/src/ipc/zone/social_list.rs`, `black_list.rs`) | S, normal once opcodes known |
| Free company | RequestFreeCompanyShortMessage, FC events | FreeCompanyInfo 119 (TW verified), FreeCompanyDialog 473 | S |
| Linkshell / CWLS | RequestCrossworldLinkshells, CreateLocalLinkshellRequest... | empty lists | S |
| Market board | MarketBoardPurchase 544 (8 B, **conflict**), RequestMarketBoardItems | 362/381/493/923 listing packets (TW verified names) with "no listings" | M |
| Mail | RequestMailbox | empty mailbox | S |
| Retainers | | RetainerInformation 693 empty | S |
| PvP, housing, Gold Saucer, FATE window, Trade, Duel | various ClientTrigger commands (community) | ignore; they open a client window that queries nothing the server must answer; verify no hang | S |
| Search info / adventurer plate | RequestSearchInfo, EditSearchInfo (216 B, TC 858) | UpdateSearchInfo 646 server / ExamineSearchInfo 657 | S |

### 3.11 Settings persisted by the server

| Feature | Status | Notes | Size | Verify |
|---|---|---|---|---|
| Keybinds, HUD layout, config | **Client-local `userdata` copy** (the copied folder is compared before/after: 77 files unchanged, per play doc E9 safety log; i.e. runs did not change settings). Whether the TC client also uploads UISAVE to the server: **never seen** (needs the owner to change a setting; candidate client ops are the 200-216 B group TC 801/944/966/257 at the 0xc80000 cluster, 208 B) | S-M | H |
| Config upload (`Config` 8 B community, SaveDataBank) | UNTESTED; `SaveDataBankHost` command-line key exists in the exe (route doc) | S | H |
| Logout / exit | rules `bye`; client LogOut (8 B) not seen | S | H |

---

## 4. Ordered roadmap

Principle: break the core loop first (create character -> enter world -> fight with recruited NPC party -> EXP/loot -> **equip the loot** -> next quest/dungeon), then what the player touches most, then stubs. Model difficulty: **hard** = protocol reverse engineering against the exe/references, **normal** = data plumbing from known structures.

Parallelism note: `zone_c.py`, `bridge_front.py`, `Program.cs` are the shared choke points and other agents edit them. Each stage below should add one **new module** (`inventory_packets.py`, `event_front.py`, `social_stubs.py`) and a 1-3 line hook in the front, plus a new rules-side file, so stages can run in parallel.

### Stage 0 - Close the login noise (S, normal, any time, parallel with everything)
- Fix chat-connection dispatch (zone_c.py line ~299) so `/say` commands can reach the bridge, or document `play-control.txt` as the only control path; add logging of **all** client IPC with hex on chat connection.
- Add a persistent "unhandled client opcode" counter + hex sample in the front log (one line per new op) so every owner session produces a capture.
- Answer the 8 unhandled login ops with empty/neutral replies once their TC server opcodes are found (cheapest first: 677 party/friends, 510/580/386, 479). This is blocked on opcode discovery (section 5, U1-U3).
- Verification: R + F (compare the 10 s repetition of 479 gone in the next no-input run: a clean, no-input, automatic check).

### Stage 1 - Items become real: inventory, equipment, loot (L, **hard**, the first thing the owner asked for)
Packet detail (all REF unless stated):
1. **Rules model first (normal, C#):** give `career` a container/slot/stack inventory (`id -> count` is not enough), TC Item ids per slot, container ids (Equipped 1000, Inventory1-4 0-3, Armoury 3200-3209, currency 2000, key items 2004), and map `OwnedEquipment/Equipment` onto it. New rules message `inventory{...}` over the existing link.
2. **Display (hard, small packets):** replace the 23 empty ContainerInfo by ContainerInfo(n items) + ItemInfo 416 per slot + CurrencyCrystalInfo 298 for gil. Verify TC handler sizes statically first (416, 835, 596, 464, 836, 298 have **no recorded size**; recorded 420 = 72). Only after that send.
3. **Equip change (hard):** decode 355 (48 B) -> rules `Equip` (existing `RunService.Equip` already checks level/job/slot); reply InventoryTransaction 596 + UpdateInventorySlot 835 for both slots + InventoryTransactionFinish 464 (and/or InventoryActionAck 836), then ModelEquip 420 (72 B, in `SCRAMBLED` set 420: our unscrambled send path is accepted for PlayerSpawn/NpcSpawn, **but must be re-verified for 420**), PlayerStats 337 recomputation, ActorControlSelf 521. **2026-12-06 更正（見 docs/original-client-inventory-packets.md）：解除欄位鎖定的是 InventoryActionAck 836 type 7 回送 355 的 ctx；596＋835 不是必要條件。**
4. **Loot -> bag (normal after 2):** on rules `AwardEnemyLoot`/quest rewards, send ItemInfo for the new slot and a SystemLogMessage 488 line; gil via CurrencyCrystalInfo.
5. **Item use / discard / sort / split (normal after 3).**
6. **Job change by weapon swap:** only as a rules-approved effect (rules decide; front sends UpdateClassInfo/PlayerSetup parts).
Verification: R against real 355 bytes captured once from the owner (replay vector into `test_zone_c.py` style test); F for equipped-model changes (spawn model change is visible without UI after the owner equips); H for windows.
Depends on: unknown U4-U6 resolved by one owner capture.

### Stage 2 - Spawn and talk: ENpc, events, quests, shops (L, **hard**)
- Spawn ENpc/EventObject from `data/territories/npcs` (NpcSpawn 198 / ObjectSpawn 786). Normal data plumbing, FRAME-checkable without input (they should stand in Ul'dah).
- Event state machine: client StartTalkEvent -> EventStart 721 -> EventPlay* -> client EventYield/Return -> EventFinish 177. Per quest script (client already has the `luab`), the server must reproduce the scene ids / param blocks. Start with **one** talk: aetheryte attune or a shop (shop first: it needs events + stage-1 inventory and gives gil sinks).
- Quest list sync: QuestActiveList 398 / UpdateQuest 718 / QuestFinish 419 / QuestTracker 820 from the rules `StoryQuestHost`. Journal and map markers follow.
- Class/job guild quests (weapon given on completion -> equip via stage 1).
- Depends on: U7 (event opcode fields), stage 1 for rewards. Parallel with stage 3 (different files).

### Stage 3 - Travel and zones (M-L, hard then normal)
- ZoneJump 527 live verification (decode exists), zone-line exits from `data/territories`.
- Aetheryte attune bitmask in PlayerSetup (offset search in the 2848 B packet), teleport request (ClientTrigger 202 TeleportQuery) -> PrepareZoning/InitZone (rules `TerritoryTravel.Teleport` exists), return, aethernet.
- Weather packet (233) and time; mounts/sprint.
- Parallel with stage 2.

### Stage 4 - Party flow and duties (L, hard)
- Duty Support / Trust window: DawnContent list packet (TC opcode unknown), RegisterDutySupport, director packets, CFNotify 388, instance entry; recruit/leave around content as in the AGENTS amendment (members only present while content needs a party).
- Needs the rules dungeon runtime on the front (not started on this route). Depends on stage 2 events (entry NPC) and on instance packets (U8).

### Stage 5 - Hotbar/gauge/job breadth (M, normal, parallel from day one)
- Job gauge packets for tank/healer/others from `gauge_packets.py` pattern (each family needs its own handler measurement).
- Limit break, role actions, macro/hotbar persistence tests (mostly native).
- Hotbar cannot be verified without input; plan one owner session.

### Stage 6 - Map, markers, progression windows (M, normal)
- `NewDiscovery`-style answer (U3), quest/FATE markers, hunting log, achievements, Playtime.

### Stage 7 - Social and system stubs (S each, normal once opcodes known)
- Empty lists for friend list, blacklist, FC, linkshell, mail, retainers, market board, search info, PvP/housing/Gold Saucer entry points; ensure no error dialog. Mostly derived from the unhandled login requests, so many can ship in Stage 0 as soon as their reply opcodes are known.

### Stage 8 - Settings persistence (S-M, hard-ish unknown)
- Keybind/HUD/config upload (needs the owner to change a setting once; capture the resulting client ops).

Parallel groups: {Stage 0, Stage 5} any time; {Stage 1} first; {Stage 2, Stage 3} after the first stage-1 slice (shared: quest rewards need items); Stage 4 after 2; Stages 6-8 last. Difficulty hint for agents: hard for the first half of 1 (display + 355), 2 (events), 3 (teleport/PlayerSetup), 4; normal for rules-model work, ENpc spawn, stubs, gauge families.

---

## 5. Unknowns and what to capture

| # | Unknown | Why it matters | Capture / method |
|---|---|---|---|
| U1 | TC server opcodes for the social lists, blacklist, playtime, mail, linkshell, retainer replies | cannot answer 677/510/580/386/499/646 | static: slot-order alignment in `e2_dispatch.json` against Kawari ServerZone order near known anchors (Playtime 273, FreeCompanyInfo 119, RetainerInformation 693); then replay guess one at a time in a no-input run and watch for repeated requests ceasing |
| U2 | What 510, 580, 386, 499, 646, 492 are | | the senders have fixed RVAs (0x9264f0, 0x91c6f0, 0x91f400, 0x92b310-0x92e4e2, 0x5f9f70): read the caller chains with the capstone loader (`work/original-client-study/e2_pe.py`); no launch required |
| U3 | Whether 479's u32 is a MapRange/aetheryte layout id and which server packet ends the retry | map discovery, attune | check the u32 values (4098244, 2066013, 4098719, 4098665) in cached planmap/planevent layers; then try sending a discovery-shaped reply |
| U4 | Real 355 bytes (container ids, kind values) | equipment | one owner session: open the Character window and move/swap/equip one item once the bag is populated (needs stage 1 display); client logs hex already |
| U5 | TC sizes/layout of ItemInfo 416, UpdateInventorySlot 835, InventoryTransaction 596, Finish 464, ActionAck 836, CurrencyCrystalInfo 298 | all item packets | static handler read (like E7 did for PlayerSetup); Kawari sizes as prior |
| U6 | Does an unscrambled ModelEquip 420 get accepted (family is in `SCRAMBLED`)? | live gear change | no-input run with 420 sent after spawn, check the model change frame |
| U7 | EventStart/EventPlay field layout and per-script scene state for TC quests; which TC client opcodes are EventYield/Return | NPC talk, shops, quests | owner talks to one NPC in a **real-capture-free** way is impossible (no ENpc is spawned); first spawn one ENpc, let the owner click, read the StartTalkEvent hex; statically read the EventPlay handlers 502/221/647/588/764/349/626/946 |
| U8 | Instance/duty packets, Duty Support list opcode | NPC party duty entry | static slot alignment + Kawari `duty_support_information`, owner capture of the Duty Support window opening |
| U9 | Does the client upload hotbar/keybind/HUD data to the server? | settings persistence | owner changes one keybind and one hotbar slot; compare client op list before/after (client ops 801/944/966/257 at the 0xc80000 cluster are candidates, size 208) |
| U10 | Names of ClientTrigger 0x3EA(1002), 0x330(816), 0x3F3(1011) | login behaviour | not in Kawari; static caller read |
| U11 | Whether `/say` on the chat connection is dispatched (opcode 674 never seen) | in-game control | owner types a chat line; log both connections with hex |
| U12 | Window-opening traffic of any kind (Character, Inventory, Teleport, Journal, Duty Finder, Map) | the whole section 2 for windows | one scripted owner session (list of 10 windows, 10 s each); logs already capture all client IPC with payload |

Evidence limits: nothing in sections 3-4 was validated against a human playing; all statuses are UNTESTED unless a LOG or FRAME is named. All sizes quoted from Kawari are REF and unconfirmed for TC.
