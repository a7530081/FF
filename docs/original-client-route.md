# Original TC client + self-written local server: feasibility study

Date: 2026-12-05. Status: research only. Nothing was launched, patched, copied or connected, and no experiment was run.
Scope: can the installed client at `D:/Download/FINAL FANTASY XIV TC` run offline against a private local server, in the style of Sapphire or Kawari? Would that cost less than the current Godot + .NET re-creation for the owner's minimum, which is (1) automatic combat and (2) NPC party members fighting alongside, including in dungeons?

Confidence labels:
- **verified**: seen directly in local files or my own static scan, or in source code fetched from the web.
- **likely**: a web page or repo states it, but it was read through a summarising fetch tool or by analogy with the Global client, and was not checked against this build.
- **unknown**: must be tested.

Scratch scripts are in `work/original-client-study/`. They are read-only scanners and wrote nothing outside that folder.

---

## 1. The installed client

| Item | Finding | Confidence | Evidence |
|---|---|---|---|
| Game version | `game/ffxivgame.ver` = `2026.11.05.0000.0000`. ex1/ex2 = `2026.10.26.0000.0000`; ex3/ex4/ex5 = `2026.11.05.0000.0000`. | verified | the `.ver` files |
| Content patch | Taiwan 7.3: the MSQ ends at Quest 70909. This is **not** a copy of Global 7.3 (Global build 2025.07–08). It is a separate build made in Nov 2026 with 7.3 content. Whether its packet structs equal Global 7.3 or come from a later engine branch is **unknown**. | verified (content) / unknown (structs) | `docs/references/tw-7-3/FFXIV_TW_7_3_Reference.md` (lines 493, 663, 1226) |
| Executable | `game/ffxiv_dx11.exe`: 50,148,096 B, PE32+ x64 (machine 0x8664), link timestamp 1793808658 (≈ 2026-11). Imports d3d11/dxgi, so it is **DX11 x64**. No DX9 or 32-bit exe is present. | verified | `pe_scan.py` |
| Packing / protection | Standard MSVC sections only (`.text .rdata .data .pdata _RDATA .rsrc .reloc`). No packer sections. No strings for EasyAntiCheat, BattlEye, nProtect, XIGNCODE, Themida, VMProtect or Denuvo. No `.sys` driver is referenced or shipped. Only `IsDebuggerPresent` is present (normal crash-handler use). The exe carries an Authenticode signature from SQUARE ENIX CO., LTD. via DigiCert. It imports WINTRUST/`WinVerifyTrust`; what it verifies is unknown. Steam API strings are present (shared Global code base). | verified (static) | `pe_scan.py`, `s4.py` |
| Oodle | Oodle Network is **statically linked** into the exe (`OodleNetwork1UDP_Train_State_Counting`, `OodleNetwork_SelectDictionaryFromPackets`, `oodle2`). | verified | `s4.py` |
| Boot / launcher | `boot/FfxivLauncherTC.exe` (143 KB) is a .NET Framework 4 WinForms stub (`Userjoy.Ffxiv.Launcher`), signed by USERJOY TECHNOLOGY CO., LTD. Its only URL is `https://user-cdn.ffxiv.com.tw/launcher/ob/`, so it most likely downloads the real launcher. | verified (strings) | `s3.py` |
| Command-line keys in the exe | ASCII: `DEV.TestSID=`, `SYS.Language=`, `SYS.Region=`, `language=`, `region=`, `IsSteam=`, `DEV.IsFreeTrial=`, `resetConfig=`. Config keys: `LobbyHost01..`, `LobbyPort01..`, `GMServerHost`, `SaveDataBankHost/Port/Mode`, `MaxEntitledExpansionID`. Hard-coded default hosts are the Global `neolobby01..12/98.ffxiv.com`, `frontier.ffxiv.com` and `config-dl.ffxiv.com`, so a TC launcher must override them. | verified | `s2.py` (offsets 0x1fe2f88, 0x1fd2df4, 0x1fe4fa8) |
| How TC launches the game | The open-source third-party TC launcher starts `game/ffxiv_dx11.exe` **directly, with plain-text args**: `DEV.LobbyHost01=neolobby01.ffxiv.com.tw DEV.LobbyPort01=54994 DEV.GMServerHost=frontier.ffxiv.com.tw DEV.TestSID=<sid> SYS.resetConfig=0 DEV.SaveDataBankHost=config-dl.ffxiv.com.tw`. The SID comes from the UserJoy HTTPS API. The same mechanism is what Sapphire and Kawari use with `DEV.LobbyHost0x=127.0.0.1`, so the redirect should need **no exe patch**. | likely (source read, not tested) | https://github.com/cycleapple/XIVTCLauncher `Services/LoginService.cs`; TemporalStasis README https://github.com/NotNite/TemporalStasis |

## 2. Open-source server emulators and protocol data

| Project | Target | Status / notes | Licence, language | Confidence |
|---|---|---|---|---|
| **Sapphire** (SapphireServer/Sapphire) | master: 3.3 (2016). develop branch `develop5.58`: 5.58. | Self-described research project; "expect a lot of things unimplemented or broken". C++ quest scripts. The project already uses its `data/bnpcs` spawn JSON (`docs/territory-spawns.md`). | AGPL-3.0, C++17 + MySQL | likely |
| **Kawari** (redstrate; moved to Codeberg; GitHub mirror archived 2026-10-12) | Global only, current patch, never rolls back. Codeberg says 7.58h1 (2026.11.25). Windows client only. | Opening sequences, quest accept/complete with EXP and gil, overworld mobs that wander and respawn, actions and auto-attack, FATEs (basic), instanced content with directors, Sastasha walk-through (Mar 2026, "scripting API still rough"), parties, housing, Duty Support content list. **No evidence of Trust/Duty-Support NPC members fighting.** Lua scripts: about 20 job folders of actions, 2 content scripts (`m6d1.lua`, `s1d1_re.lua`), quest events. Battle NPC placement comes from "drop-in" JSON captured from retail. | AGPL-3, Rust 92% + Lua | likely (blog and repo listing) |
| Kodama | 1.x only | n/a | | likely |

Sources:
- https://github.com/SapphireServer/Sapphire
- https://codeberg.org/redstrate/Kawari
- https://github.com/redstrate/Kawari (archived mirror; tree listing via api.github.com)
- Kawari progress reports 16–22 at https://www.redstrate.com/blog/ (2025-12 … 2026-09)

**Distance to this TC client.** Kawari's history passed 7.3 in Aug–Sep 2025 ("updated Unscrambler data for 7.3h1", 2025-08-24). It offers two bases, and neither fits as-is.
- **(a) A 7.3-era commit.** Its structs most likely match the TC 7.3 content, but it predates Sastasha, FATEs, the battle-packet fixes (Jul 2026) and party work.
- **(b) HEAD.** It has those features but 7.58 structs. Every changed struct would have to be back-ported to 7.3.

Either way the opcodes must be replaced with TC values. The project is .NET, so the realistic choice is to fork Kawari (Rust) or to re-implement its protocol layer in C#. AGPL is harmless for a private, never-distributed build; record it.

**Opcode tables.** FFXIVOpcodes (https://github.com/karashiiro/FFXIVOpcodes, MIT) has a **TW 7.3** entry beside Global/CN/KR 7.58h. The TW entry is a **parser subset**:

| Opcode group | TW 7.3 entries | Comparison |
|---|---|---|
| ServerZoneIpcType | 72 | Global has 171 |
| ClientZoneIpcType | 4 (InventoryModify, MarketBoardPurchase, SetSearchInfo, UpdatePosition) | |
| Lobby | 0 | |

These values came through a summarising fetch and should be re-checked before use:
- TW: InitZone 916, PlayerSpawn 159, NpcSpawn 198, ActorCast 166, Effect 872.
- Global 7.3 (`Ipcs.cs` at commit 4c3745e): InitZone 0x016C, PlayerSpawn 0x01D0, ActorCast 0x01BD.

So TC opcodes **differ from Global 7.3** (likely). Separately maintained TC tooling exists:
- a TC Dalamud fork on branch `tc-7.30`, based on yanmucorp's CN fork: https://github.com/ffxiv-tc-port/Dalamud
- a TC plugin repo: https://github.com/ffxiv-tc-port/DalamudPluginsTC

Both show that TC signatures/offsets are being tracked by someone (likely).

**How opcodes are derived.** `xivdev/opcodediff` (https://github.com/xivdev/opcodediff) aligns the packet-handler vtables of **two executables, one with known opcodes**. It uses radare2, deep traces, embeddings and Needleman-Wunsch for major patches. The owner has **no Global 7.3 exe**, and fetching one is not allowed here. That makes the cheap automatic route a **blocker**. The fallbacks are:
1. Static reverse engineering of the TC exe's zone dispatcher, with the 72 known TW opcodes as a validation set and Kawari 7.3 struct sizes as fingerprints.
2. A local logging stub that records what the client sends (client→server opcodes appear naturally).
3. Reading the TC Dalamud fork for any opcode or signature data.

Effort: days for the vtable plus known sizes; several weeks to name about 100+ opcodes with confidence (unknown).

**Missing from the public TW table but needed for the first milestone** (by name, from Kawari/Global):
- Server: quest lists (active/completed/update/finish/tracker), hate list / hate rank, party list/update, AoE Effect8/16/24/32, ActorFreeSpawn/Despawn, Equip/ModelEquip, Ping/Pong, map discovery, director/instance vars, init-search/config packets.
- Client: ActionRequest, ClientTrigger (target, auto-attack toggle, emotes), EventHandlerTalk/Return/Yield, ZoneLine/zone jump, Ping, FinishLoading/"ready", Chat, Logout.
- Lobby: all of it. Lobby opcodes historically do not get scrambled, but that is unknown for TC.

## 3. Encryption, compression and obfuscation

- **Lobby.** Blowfish keyed with `MD5(0x12345678 ‖ client key ‖ LOBBY_GAME_VERSION ‖ phrase)`, per Kawari `core/src/packet/encryption.rs` (verified in source). `LOBBY_GAME_VERSION` is build-specific; the **TC value is unknown**. A logging stub would show the client's key phrase. Getting the version constant needs either a static search or trial.
- **Zone compression.** Packet headers allow Uncompressed / ZLib / Oodle (Kawari `compression.rs`, verified). Kawari decodes client packets with `OodleNetwork1TCP_Decode` from the proprietary `oodle-network-shared` DLL (`oodle.rs`, verified). The TC client links Oodle statically (verified), so it almost certainly sends Oodle-compressed packets.

  Whether the server can **send** uncompressed packets is likely: Kawari supports sending `Uncompressed`. Whether it can **avoid** Oodle when **decoding** the client's packets is **unknown**. Options:
  - obtain the Oodle Network DLL; this is a binary download and needs the owner's approval;
  - call the copy inside the exe; TemporalStasis lists this as a future idea;
  - find whether the client can be told not to compress.
- **7.2+ obfuscation.** It applies to some fields of SpawnPlayer, SpawnNpc, Equip, StatusEffectList/3 and PartyList (Kawari `scrambler.rs`, verified). Keys come from per-patch tables (`resources/data/scrambler/*.bin`) plus a day table and seeds.

  Kawari issue #9 (Mar 2025, Global 7.2) said a flag set in InitZone tells the client to expect obfuscation, so "we can simply never send the flag". Kawari later implemented scrambling anyway (Aug 2025, issue closed). For **this TC build**, whether an unflagged InitZone is still accepted is **unknown**. If it is not, the scrambler tables would have to be produced for this build (Unscrambler, https://github.com/perchbirdd/Unscrambler, per-build data). The server only needs to *speak* the protocol; obfuscation is server→client only.

## 4. Auto-combat on the original client

**(a) Server-driven.** The server is authoritative for damage, HP/MP and statuses in every packet. Kawari scripts `PlayerAutoAttack_00007.lua` server-side (verified file name), and retail auto-attacks are server-generated Effects after a client toggle. So server-emitted Effect packets with the local player as source are a real precedent: **likely** to animate and apply HP/MP correctly.

Unknown, must be tested: whether a server-initiated ActorCast/Effect for the local player, with no ActionRequest:
- shows the local cast bar;
- starts the hotbar GCD/recast sweep;
- moves the camera/target;
- is ignored or rejected by the client's own ActionManager state.

Some UI lag is expected. Resource gauges (BLM/THM job gauge) are pushed by the server (`ActorGauge`, in the TW list).

**(b) Client plugin.** The plugin decides the next action and calls the game's own `ActionManager.UseAction`, so the client sends a normal ActionRequest and every UI behaves as retail. This is how existing rotation plugins work (likely). A TC Dalamud build exists (API 12/13, `tc-7.30`, .NET 9), plus the XIVTCLauncher injector.

Unknown, must be tested: whether it injects and runs when the client is connected to a local server. Kawari docs say Chronofoil and other tools work with Kawari, so this is likely for Global and unknown for TC.

Synergy: the project's .NET planner (`src/Reimagined.Combat`) could in principle be referenced from a C# plugin. Constraint: any test must run only against the local server, never the owner's live TC account.

**Recommendation for the experiment:** test (a) first because it needs nothing injected. Fall back to (b) if the hotbar/GCD state is wrong.

## 5. NPC party members

**Retail data model.** The client keeps Trust/Squadron/companion members in `UIState.Buddy`, a 9-entry `BuddyMember` array with EntityId, HP, `DataId` (→ DawnGrowMember for Trust) and a status manager. It also keeps `DutyHelperInfo`: 7 duty-helper members plus `ENpcIds`. Source: https://github.com/aers/FFXIVClientStructs `Client/Game/UI/Buddy.cs` (verified struct; the server packet that fills it is **unknown**).

Kawari has `duty_support_information.rs`, which is only the 80-entry DawnContent availability list (verified), and `trust_information.rs` (not read). Its PartyList entry (456 B × 8) has no NPC handling (verified). Kawari shows **no evidence of Trust members fighting** in any report up to 2026-09 (likely absent).

**Server-simulated alternative.**
- Spawn NPCs as BattleNpcs with NpcSpawn (TW opcode known), using a party-member/buddy subkind, and drive their movement (ActorMove) and actions (ActorCast/Effect with the NPC as source) from server AI.
- To show them in the party list, either fill PartyList with NPC entity IDs or use the Buddy/duty-helper path.

Both display paths are **unknown, must be tested**. If neither renders, the NPCs still fight visibly; they just lack party-list frames.

The server must implement:
- NPC AI (follow, target, rotation);
- hate/aggro;
- the party HP/status updates;
- for dungeons, the director, plus BNpc placement data that the client does not contain.

The project's existing .NET AI, which uses the same skill rules for player and AI, maps directly onto this server-side role.

## 6. Content to write and what existing data can feed it

- **Per quest.** The client already contains the scene scripts: 6,697 `game_script/*.luab`, of which 5,415 are under `quest/` (verified, `nj4h96/index/assets.sqlite`, table `scripts`). So dialogue, cutscene and scene playback come free. The server writes the quest's sequence logic: which NPC talk starts which scene id, todo/flags, kills/items, rewards. That is one Lua or C# script per quest, as in Kawari/Sapphire. `data/story/msq/*` and `data/story/quests` (step lists, ENEMY# kill bindings, scene ids) can generate most of this.
- **Per monster.** BNpcBase/BNpcName/level/HP plus a placement. The client has no spawn data; the project already binds `data/territories/*` and Sapphire `bnpcs` JSON (`docs/territory-spawns.md`), so this transfers. Monster AI and abilities need server scripts, and the existing .NET combat rules can supply them.
- **Per dungeon.** A director script (doors, phases, boss mechanics), placement, NPC-party AI. Kawari's Sastasha shows this is heavy work ("insanely complex").
- **What transfers vs. what is discarded.**
  - Transfers: the rules, data, IDs and server logic.
  - Becomes unnecessary: the Godot client, asset conversion, UI re-creation, animation, VFX, sound, renderer and presentation-fidelity work.
- **What of V3.1 is dropped under the two-item minimum.** The original client cannot show:
  - Roguelike run drafts or offer cards;
  - custom skills outside the Action sheet;
  - recommended-build UI;
  - custom HUD.

  These would need a client plugin (ImGui overlay) or data mods to a *copy* of the sqpack (the installation stays read-only). Permanent progression, job identity, auto-casting and NPC parties remain feasible server-side.

**First milestone:** log in → stand in Ul'dah → accept and finish the first 5 MSQ quests → one field fight with auto-combat and one NPC companion. Effort figures are rough, for agent-driven work, and the variance is dominated by unknowns.

| # | Work | Estimate | Blocking unknowns |
|---|---|---|---|
| 0 | Retire risks with experiments E1–E3 (§7) | ~1 week | — |
| 1 | Opcode/struct recovery for about 100–150 lobby/zone opcodes, using the 72 known as a check | 2–6 weeks | No reference exe; TC structs vs Global 7.3 |
| 2 | Transport | 1–2 weeks | TC `LOBBY_GAME_VERSION`; Oodle decode source; obfuscation flag acceptance; lobby opcodes |
| 3 | Lobby: character list, creation or a seeded character; zone init; spawn in Ul'dah; movement; zoning | 1–2 weeks | Whether a seeded character can skip creation; opening director requirements |
| 4 | Opening plus 5 MSQ quests: EventStart/EventPlay with client luab scenes; quest list/update packets; rewards | 1–2 weeks | Quest packet opcodes; luab scene arguments |
| 5 | Field fight: BNpc spawn/AI/hate; server combat rules; auto-combat via 4a (or 4b) | 1–2 weeks | Local-player server-cast UI behaviour; Dalamud TC on a local server |
| 6 | One NPC companion: spawn, AI, party-list display | 1–3 weeks | Which packet fills Buddy/party list for NPCs |

Total: roughly 2–4 months, with a long tail if step 1 or step 6 goes badly.

## 7. Recommendation

**Conditional GO for experiments, NO-GO for committing yet.**

For the owner's minimum, this route is probably **less total work** than finishing a re-created client to the V2/V3.1 visual and audio acceptance bar. The original client gives renderer, models, animation, VFX, sound, music, UI and cutscene playback with zero conversion. The server-side work (rules, AI, quest logic, placement) is the part the project has already built in .NET.

The costs:
- **Product scope:** the V3.1 roguelike drafting UI cannot be shown without a plugin.
- **A reverse-engineering front-loaded schedule** on a regional build that no public emulator supports.
- **ToS:** the route violates the game's terms of service even if used privately. It stays private only if nothing ever contacts official servers.

**Top risks and the cheapest experiment for each.** None of these was run. All are local only: no official server, no live account.

1. **Cannot obtain a complete enough TC opcode/struct set.**
   - E2: time-box 2 days of static analysis of `ffxiv_dx11.exe` in Ghidra or radare2, reading it from the install without modifying it.
   - Find the zone receive dispatcher and its case table, check that the 72 published TW opcodes land on handlers whose struct sizes match Kawari 7.3 structs, and count how many of the milestone's packets can be identified.
   - Pass: ≥ 80% matched, and sizes agree with 7.3.
2. **Transport or handshake fails** (redirect, lobby key/version, Oodle, obfuscation flag).
   - E1: a logging lobby/zone stub on 127.0.0.1 (e.g. TemporalStasis-style or a Kawari 7.3 fork with opcodes nulled).
   - Start the client by hand with `DEV.LobbyHost01=127.0.0.1 DEV.LobbyPort01=<p> DEV.GMServerHost=127.0.0.1 DEV.SaveDataBankHost=127.0.0.1 DEV.TestSID=<dummy>` and a hosts/loopback block for every official host.
   - Record the key phrase/version and whether the first zone packet arrives Oodle-compressed.
   - Pass: reach character select.
3. **The client will not display server-driven own-player casting or NPC party members acceptably.**
   - E3: once E1 reaches the zone, send one server-initiated ActorCast plus Effect for the local player, and spawn one BattleNpc with a party-member subkind plus PartyList/Buddy entries.
   - Observe the cast bar, GCD sweep, animation, MP and party frames.
   - Fallback check: a TC-Dalamud plugin calling `UseAction`, against the local server only.

Decision rule: if E1 and E2 pass within about 1–2 weeks, adopt the route for the minimum product and port the .NET rules and AI server-side. If E2 fails, the regional build is the wrong base; stay with the current client.

## Sources

Local:
- `D:/Download/FINAL FANTASY XIV TC/game/ffxivgame.ver`, `sqpack/ex*/ex*.ver`, `game/ffxiv_dx11.exe`, `boot/FfxivLauncherTC.exe` (static byte scans only)
- `D:/Download/nj4h96/index/assets.sqlite` (read-only, table `scripts`)
- `docs/references/tw-7-3/FFXIV_TW_7_3_Reference.md`, `docs/territory-spawns.md`, `docs/main-scenario.md`, `docs/server-v31.md`, `docs/auto-combat-v31.md`

Web, read 2026-12-05 and partly through a summarising fetcher, so re-check exact numbers:
- SapphireServer/Sapphire
- codeberg.org/redstrate/Kawari and github.com/redstrate/Kawari: `core/src/packet/{encryption,compression,oodle,scrambler}.rs`, `core/src/ipc/zone/{party_misc.rs,server/duty_support_information.rs}`, issue #9
- redstrate.com Kawari progress reports 16, 17, 18, 21, 22
- docs.xiv.zone/kawari/setup
- karashiiro/FFXIVOpcodes `opcodes.json` (TW 7.3 entry) and `FFXIVOpcodes/Ipcs.cs` @4c3745e (Global 7.3)
- xivdev/opcodediff
- NotNite/TemporalStasis
- perchbirdd/Unscrambler
- cycleapple/XIVTCLauncher `Services/LoginService.cs`
- ffxiv-tc-port/Dalamud, ffxiv-tc-port/DalamudPluginsTC
- aers/FFXIVClientStructs `Client/Game/UI/Buddy.cs`
