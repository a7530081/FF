# E2: static protocol recovery for the installed TC client

Date: 2026-12-05. Experiment E2 from `docs/original-client-route.md` §7.

**Result: PASS.**
- All 72 published TW 7.3 server opcodes land on live cases of the zone dispatcher (100%; pass mark ≥80%).
- 4 of 4 published TW client opcodes appear on the client's send path. 2 of them disagree on payload size (see §3).
- Payload sizes recorded in the exe agree with Kawari for 14 of 16 named packets that have a recorded size. The 2 that differ are ActorControlSelf (32 vs 40) and InitZone (112 vs 136); both grew in Global after 7.3.

**Opinion: GO for E1** (local logging stub). Opcode recovery is no longer the blocking risk. The remaining unknowns are runtime behaviour, not unreadable code. They are listed in §7.

Scope and rules:
- Static analysis only, on a local copy at `work/original-client-study/ffxiv_dx11.exe` (git-ignored by `work/` in `.gitignore`).
- Copy SHA-256: `D0A0673B3869F208B786FDC4741174B8EA27E6604D441DF82C6B5FCD2D1EAD10`, image base 0x140000000.
- Nothing was launched, attached, patched or connected, and no official server was contacted.

Tools:
- Python 3.12 venv in `work/original-client-study/venv` with `capstone` and `pefile` from PyPI. No other binaries.
- Scripts, all in `work/original-client-study/`:
  - `e2_pe.py`: loader
  - `e2_switch.py`: switch finder
  - `e2_dispatch.py`: dispatcher tables
  - `e2_sizes.py`: recorder sizes
  - `e2_client.py`: send sites
  - `e2_xref.py`: RIP-relative xrefs
  - `e2_emit.py`: writes the JSON

Addresses below are RVAs (add 0x140000000 for virtual addresses).

Machine-readable output: `data/original-client/opcodes-tc-7.3.json` (746 server cases, 299 client send sites, the lobby table and the obfuscation parameters).

Confidence labels:
- **verified**: the disassembly shows it directly, or a published TW value matches the dispatcher.
- **likely**: two or more independent structural clues agree (slot order, recorded size, obfuscation set, handler constants).
- **guess**: one clue or analogy only.
- **conflict**: the evidence disagrees.

## 1. Zone server→client dispatch

There are two dispatchers. Both switch on `opcode − 0x65` over 0..0x380, i.e. opcodes 101..997. Neither computes or hides the opcodes at runtime: they are plain jump tables.

| Dispatcher | RVA | Shape | Cases |
|---|---|---|---|
| Forwarder | 0x1fb22d0 | `movzx eax,[pkt+2]; add eax,-0x65; cmp eax,0x380; jmp [table 0x1fb4ba8]`. Each case does `mov rax,[rcx]; lea r9,[hdr+0x10]; jmp [rax+slot*8]` on a handler interface. | 746 opcodes, each to a **distinct vtable slot** (slots 2..747) |
| Main receive | 0x17c0bc0 (20.9 KB) | Runs the 7.2+ deobfuscation prologue (§4c), then `jmp [table 0x17c4f4c]`. Cases call concrete handlers, and for many packets also the duty-recorder hook `0x8099f0(opcode, size)`. | 673 opcodes |

The vtable slot index is the stable, source-ordered identity of each packet; only the opcode is shuffled per build. This is the same property `xivdev/opcodediff` uses.

**Proof that the slot order is the declaration order** (verified):
- The published TW names sort into the obvious families:
  - ActorControl / Self / Target / UpdateHpMpTp / Effect: slots 227-231
  - EventPlay, 4, 8 … 255: slots 333-340
  - EventStart, EventFinish: 342-343
  - Airship / Submarine: 552-559
  - PlayerSpawn, NpcSpawn: 271-272
  - ItemInfo … UpdateInventorySlot: 313-320
- The slot order also lines up with the sequential 3.x opcodes in Sapphire's `ServerIpcs.h` with a constant offset over long runs:
  - 3.x MarketPrice 0x1AD … UpdateItem 0x1B6 map to slots 311 … 320 (offset 118);
  - 3.x EventPlay2 0x1C3 … PopEventState 0x1CD map to slots 333 … 343 (offset 118).
- Main-dispatcher cases that share one handler body form size families:
  - EffectResult ×4 (216-219)
  - EffectResultBasic ×6 (221-226)
  - SystemLogMessage ×5 (414-418)
  - EventPlay ×8
  - UpdateEventScene ×8 (345-352)
  - ResumeEventScene ×8 (354-361)
  - Notice ×5 (375-379)

  These counts match the Global name lists.

**Recorded payload sizes (verified).** The duty-recorder hook in the main dispatcher stores `(opcode, payload size)` constants for 98 opcodes; `e2_sizes.py` lists them. Examples:

| Packet | TC size | Kawari size |
|---|---|---|
| PlayerSpawn | 664 | 664 |
| NpcSpawn | 656 | 656 |
| ActorCast | 32 | 32 |
| ActorMove | 16 | 16 |
| ActorControl | 24 | 24 |
| ActorControlTarget | 32 | 32 |
| UpdateHpMpTp | 8 | 8 |
| EventStart | 24 | 24 |
| EventFinish | 16 | 16 |
| StatusEffectList | 384 | 384 |
| StatusEffectList3 | 360 | 360 |
| ActorSetPos | 24 | 24 |
| PrepareZoning | 16 | 16 |
| ActorGauge | 16 | 16 |
| ActorControlSelf | 32 | 40 (Kawari 7.58) |
| InitZone | 112 | 136 (Kawari 7.58) |
| Effect | 120 | 124 (ActionEffect1, 7.58) |

So the TC structs are 7.3-era: a Kawari commit from about Aug 2025 is the right struct base, not HEAD.

## 2. Validation against FFXIVOpcodes (TW 7.3)

Source: `https://raw.githubusercontent.com/karashiiro/FFXIVOpcodes/master/opcodes.min.json`, raw JSON re-read 2026-12-05 (repo head ca02b50, 2026-12-02).
- TW 7.3 has 72 ServerZone and 4 ClientZone entries, and no lobby entries.
- The values quoted in the earlier summary are confirmed: InitZone 916, PlayerSpawn 159, NpcSpawn 198, ActorCast 166, Effect 872.

| Check | Result |
|---|---|
| Server opcodes present as non-default cases in the forwarder | **72/72 (100%)** |
| … also in the main dispatcher | 72/72 |
| Slot order semantically coherent (families contiguous, Sapphire 3.x order) | yes, all 72 (§1) |
| Recorded size matches Kawari (where both exist) | 14/16; the 2 differences are Global growth after 7.3 |
| Client opcodes found at send sites | 4/4: 911 and 355 (payload 24 and 48, both = Kawari); 544 and 188 present but send only 8 bytes (**conflict** with Kawari BuyMarketBoardItem 40 / EditSearchInfo 216; the TW labels may be wrong or the struct differs) |

Labels to treat carefully: TW `ResultDialog` 752 and `DesynthResult` 168 sit inside the ResumeEventScene ×8 family (slots 356/357, shared handler). They are probably event-resume packets that the community named after their observed content.

## 3. Milestone opcodes not in the public TW list

Server→client. Full evidence for each row is in the JSON (`server_zone[].evidence`).

| Need | TC opcode | Label | Evidence |
|---|---|---|---|
| InitZone, PlayerSetup, PlayerSpawn, NpcSpawn, ActorMove, ActorControl/Self/Target, Effect (ActionEffect1), ActorCast, UpdateHpMpTp, StatusEffectList, EventStart/EventPlay*/EventFinish, Logout, PrepareZoning, ContainerInfo/ItemInfo/CurrencyCrystalInfo/UpdateInventorySlot, ActorGauge | 916, 483, 159, 198, 222, 921/522/791, 872, 166, 589, 851, 721/502…/177, 550, 474, 103/416/298/835, 987 | verified | published TW, §2 |
| PartyList | **136** | likely | slot 283 = 3.x UpdateParty (just before InitZone); size 3672 = Kawari; obfuscated |
| AoeEffect8/16/24/32 | **335 / 175 / 619 / 186** | likely | slots 234-237 after Effect; obfuscated; sizes 632/1208/1784/2360 (+576 per 8 targets; Effect is −4 vs Kawari, as is 632 vs 636) |
| ActorFreeSpawn / DeleteActor | **706** | likely | slot 274 after the spawns (3.x Delete); 8 B |
| ObjectDespawn | **584** | likely | slot 289 after ObjectSpawn; 8 B |
| UpdateHate / UpdateHater | **801 / 984** | likely | slots 286/287 = 3.x HateList/HaterList; 984 is 264 B = Kawari HaterList |
| ModelEquip (Equip) | **420** | likely | slot 300 in the 3.x Equip area; obfuscated (Kawari scrambles Equip); 72 B = Kawari |
| QuestActiveList | **398** | likely | slot 362 (3.x Quests, offset 118); handler bound 0x1E = 30 active quests |
| UpdateQuest | **718** | likely | slot 363; indexes the 30-slot quest array |
| QuestCompleteList | **503** | likely | slot 364; handler size 0x2EF = 751 = Kawari `COMPLETED_QUEST_BITMASK_SIZE` |
| QuestFinish | 419 | guess | slot 365 (3.x QuestCompleteFlag); u16 id + flag |
| QuestTracker | 820 | guess | slot 380 (3.x Tracking); handler count 10 |
| Obfuscation seed packet | **944** | likely | slot 285; the dispatcher reads mode/seeds from it (§4c) |
| FirstAttack | 824 | guess | slot 296; 16 B |
| NpcSpawn2 (large) | 985 | guess | slot 273; obfuscated; 1024 B |
| Init/InitResponse, Ping reply, Director vars, UpdateRecastTimes, PlayerClassInfo | — | unknown | no unique size or anchor; take from the E1 stub or from 3.x alignment later |

**Client→server (verified send mechanism).** Every zone send builds `{u32 opcode; u64 size_incl_16B_header; payload}` on the stack and calls one of three thunks: 0x45c420, 0x45c3e0, 0x45c400. Each thunk loads `[rcx+8]`, then calls a wrapper (0x1bc71e0 or 0x1bc72f0) that loads `[rcx+0xa70]` and calls the same sender, 0x1bccdd0.
- `e2_client.py` resolves 299 call sites into **182 distinct opcodes**: 92 via 0x45c420, 90 via 0x45c3e0, 0 via 0x45c400, and the two sets are disjoint. The table has opcode, payload size, call site and function.
- Names:
  - verified: UpdatePosition 911 (24 B), InventoryModify 355 (48 B);
  - likely: UpdatePositionInstance **603** (40 B, sent by the function next to 911's);
  - unknown, size-only candidates: ActionRequest (Kawari 32 B; TC 32-B payload candidates 108, 117, 119, 220, 473, 599, 620, 669, 681, 749, 792, 818, 864, 947); FinishLoading (72 B; candidates 133, 866); EventHandlerTalk/Return, ClientTrigger, Logout, ZoneJump.
- Client opcodes reveal themselves in a logging stub by payload content. That is cheaper and more certain than further static work, so the names are left open.

## 4. Lobby, compression, obfuscation

**a) Lobby** (verified).
- The receive dispatcher is at 0x1bf5760: `movzx [pkt+2]`, cases 1..0x17 plus 0x1F4/0x1F5, forwarding to vtable slots 2..13. Live cases: 1, 2, 12, 13, 14, 15, 16, 21, 22, 23, 500, 501.
- That is exactly the Sapphire 3.x lobby enum and the Kawari Global lobby set, so **lobby opcodes are not shuffled in TC**:
  - SyncReply 1
  - Nack/Error 2
  - LoginReply / ServiceAccountList 12
  - ServiceLoginReply / CharList 13
  - CharaMakeReply 14
  - GameLoginReply / EnterWorld 15
  - UpdateRetainerSlots 16
  - DistWorldInfo 21
  - XiCharacterInfo 22
  - DistRetainerInfo 23
- Client lobby opcodes (3, 4, 5, 11) were not traced: likely the same.
- **Blowfish key base:** at 0x1bf0020 and 0x1bf01c1 the lobby crypt object is filled with `+8 = 0x12345678`, `+0x10 = 0x1C21` and 32 zeroed phrase bytes. This is the Kawari `generate_encryption_key` layout `[0x12345678][key u32][version u16][phrase]` → MD5 → Blowfish.
  - **TC `LOBBY_GAME_VERSION` = 7201 (0x1C21)**: verified constant, likely role.
  - Global Kawari uses 7500.
  - The Blowfish P-array (0x243F6A88 at RVA 0x2716ad0) and MD5 are statically linked.
  - Whether the key u32 is little-endian, as in Kawari, is likely and should be confirmed in E1.

**b) Compression** (verified).
- Receive path 0x1beb6c0 reads bundle header byte `+0x21`:
  - 1 → zlib inflate (0x1f5aac0…), then sets the byte to 0;
  - 2 → Oodle decode (0x1c3cd50 → oo2net 0x1d205e0/0x1d20780), then sets the byte to 0;
  - **any other value (0) → data used as-is.**

  So the server may send **uncompressed** zone bundles.
- Send path 0x1bed860 / 0x1c33918: if the connection has an Oodle context (`[rbx+0x80e8]` and a provider object), the client **always marks outgoing bundles 2 (Oodle)** via 0x1c3c710.
- **The server must therefore Oodle-decode client packets** (OodleNetwork1 TCP with the same dictionary/state). Options:
  - the proprietary DLL (owner approval needed);
  - a clean reimplementation;
  - an experiment to see whether the zone connection is created without an Oodle context (unknown).
- Bundle magic is not checked anywhere: the 16-byte magic constant is absent from the exe.

**c) 7.2+ obfuscation** (verified control flow).
- In the main dispatcher prologue (0x17c0c04-0x17c0d16):
  - for **InitZone (916)** it reads `mode = payload[0x15]`, `seed1 = ~payload[0x16]`, `seed2 = ~payload[0x17]`, `seed3 = ~u32 payload[0x18]`;
  - for **opcode 944** it reads the same fields at payload 6/7/8/0xC.
- Key setup depends on the mode byte:
  - Only if **mode == 0xFA** does it derive the three keys with 0x17c62e0 (sets 0..2; the same algorithm as Kawari/Unscrambler).
  - Otherwise it stores random keys below the threshold `[rdi+0x18]+[rdi+0x1c]`. The check at 0x17c0d2c (`jb 0x17c1be9`) then **skips all unscrambling**.
- Keys are chosen by `opcode % 3`. The per-opcode table is at 0x21ad900 (248 entries) and is in the exe, so a scrambler could be built statically if ever needed.
- The 19 scrambled opcodes: 136, 142, 147, 159, 166, 175, 186, 198, 335, 385, 420, 438, 619, 737, 816, 851, 872, 921, 985. The TC set is wider than Kawari's (it includes ActorCast, Effect, ActorControl and the AoE family).
- **Conclusion:** send InitZone with mode ≠ 0xFA (e.g. 0) and packets are accepted un-obfuscated. The static proof is strong; the runtime behaviour, including the initial key state before the first InitZone, is unverified.

## 5. Command line (verified)

- `0xc8510` (game init) handles these literal arguments:
  - `SYS.Language=`, `language=`
  - `SYS.Region=`, `region=`
  - `IsSteam=`, `IsFreeTrial=`, `resetConfig=`
  - `CallerWindow=`, `UserPath=`
  - `DEV.TestSID=`, also scanned by `strstr`; the crash handler at 0x5935e reads `DEV.TestSID=` and `CallerWindow=` too.
- It then applies every argument through 0x946a0 twice:
  - prefix **`DEV`** to the dev-config object `this+0x460`;
  - prefix **`SYS`** to the system config `this+0x10`.

  So `DEV.<key>=value` works for every key of the dev-config table at 0x1fe3b38 (`<FINAL FANTASY XIV Dev Config File>`). That `0x946a0` does prefix matching is likely, judged from its call shape.
- Literal `DEV.*` strings in the exe: only `DEV.TestSID` / `DEV.TestSID=` (and `DEV.IsFreeTrial` handled as `IsFreeTrial=`).
- Dev-config keys, usable as `DEV.<key>=`:
  - System: ConfigVersion, AssertMode, GameMode, TestCaseConditional, TestCaseCategory, CharaUpdateVariance, GameObjectManagerHasCopyTable, TargetSystemOptimized, UseInputThread, UseSqPack, UseSqPackCategoryArray, NumberOfAvailableSPU, Performance*/Resource*, VersionMaskLabel, ExPackMaskLabel, VirtualRelease, DataPathType, MaxEntitledExpansionID, SoundEnable, Bookmark*, **TestSID, IgnoreVer**, DebugDirPath, AssetBrowser, NcutTestID, CutsceneMenuRecentPath, FakeInstalledExpansionID, UseWatchDog, UseRapidPatch, DebugRequiredFilesListPath, CutSceneIDViewType, DebugEventGridInfo, GFxMode, PadEnable, SystemATK.
  - Debug: LuaDebugger, PathAutoTest, GameQuitMessageBox.
  - Network:
    - **LobbyHost01-12 and LobbyHost98, LobbyPort01-12 and LobbyPort98, LobbyRetryCount, LobbyRetryInterval, LobbyPing**
    - FrontHost/FrontPort/FrontProtocol, UseCfgFrontend
    - **AutoLogin, Ticket, World, ZoneName, SqexID, StandAloneLogin**
    - KeepAliveChat/IntervalChat, KeepAliveZone/IntervalZone
    - **SaveDataBankHost/Port/Mode**, DktWebHost/Port, **GMServerHost**
  - Patch: SkipBootupVercheck, SkipLauncherCISLogin, SkipLauncherVercheck, AnotherRepo*, KickClient(Path).
  - DebugMenu and ToolMenu: DebugMenuArgs…, Communicator*.
  - UI: FTC* fly-text colours.
- Default: LobbyHost01 = `neolobby01.ffxiv.com`.
- `StandAloneLogin`, `ZoneName` and `IgnoreVer` look useful for a local server, but what they do is unknown (not traced).

## 6. Local logging lobby stub (design for E1; not written as a file, not run)

Constraints: bind to 127.0.0.1 only; the client is started by the owner with `DEV.LobbyHost01=127.0.0.1 DEV.LobbyPort01=54994 DEV.GMServerHost=127.0.0.1 DEV.SaveDataBankHost=127.0.0.1 DEV.TestSID=<dummy>`, with a hosts/firewall block for every official host.

The stub:
1. Accepts the TCP connection.
2. Logs every bundle: the 0x28-byte header (size +0x18, conn type +0x1c, segment count +0x1e, compression +0x21, uncompressed size +0x24), then each segment header (size, source, target, type) and IPC header (opcode +2).
3. Answers lobby segment type 9 (key exchange). It records the client phrase and key, then derives `MD5([0x12345678][key][7201 u16][phrase])` and decrypts the following segments with Blowfish.
4. Writes a hex log to `work/` and never forwards anything.

Minimal Python skeleton (stdlib only; Blowfish to be supplied by a small pure-Python implementation):

```python
import socket, struct, hashlib, time
LOG = open('work/e1-lobby.log', 'a')
def bundles(sock):
    buf = b''
    while True:
        d = sock.recv(65536)
        if not d: return
        buf += d
        while len(buf) >= 0x28:
            size = struct.unpack_from('<I', buf, 0x18)[0]
            if len(buf) < size: break
            yield buf[:size]; buf = buf[size:]
s = socket.socket(); s.bind(('127.0.0.1', 54994)); s.listen(1)
c, _ = s.accept()
for b in bundles(c):
    LOG.write(f'{time.time():.3f} conn={b[0x1c]} segs={struct.unpack_from("<H", b, 0x1e)[0]} '
              f'comp={b[0x21]} {b.hex()}\n'); LOG.flush()
    # E1 step 2: parse segment type 9, derive key = md5(pack('<II H', 0x12345678, key, 7201) + phrase),
    # reply with the encryption-init segment, then decrypt lobby IPC (opcodes 3/4/5/11 expected).
```

## 7. Still unknown

- **Runtime acceptance** of an un-obfuscated InitZone (mode ≠ 0xFA) and of uncompressed zone bundles. The static evidence is strong; test in E1.
- **Oodle decode of client→server bundles.** Needs a decoder; whether the client can be put in a no-Oodle state is unknown.
- **Client opcode names** beyond 911/355/603. 182 opcodes are extracted with sizes, but ActionRequest, ClientTrigger, EventHandlerTalk/Return, FinishLoading, ZoneJump and Logout are unnamed. Get them from the E1 log.
- The 544/188 size conflict with the FFXIVOpcodes TW labels.
- Server: Init/InitResponse, Ping, Director packets, UpdateRecastTimes, PlayerClassInfo, the Buddy/duty-helper party packet. These are among the 746 slots and the 3.x alignment narrows them, but they are unnamed.
- The exact semantics of 0x946a0 (DEV/SYS application) and of `StandAloneLogin`/`IgnoreVer`.
- Structs: the sizes say 7.3-era; field layouts are not verified beyond size.

## Sources

- FFXIVOpcodes (MIT): https://github.com/karashiiro/FFXIVOpcodes, raw `opcodes.min.json`, read 2026-12-05.
- Kawari (AGPL-3): https://codeberg.org/redstrate/Kawari `master`
  - `resources/data/opcodes.yml` (names and sizes, current Global)
  - `resources/data/constants.yml` (`LOBBY_GAME_VERSION: 7500`, `COMPLETED_QUEST_BITMASK_SIZE: 751`)
  - `core/src/packet/{encryption,compression,scrambler}.rs`
- Sapphire (AGPL-3): https://github.com/SapphireServer/Sapphire `master` and `ThreePointThree` `src/common/Network/PacketDef/{Server,Client}Ipcs.h` (3.x sequential opcodes), and `develop5.58` `Ipcs.h`.
- Local copies of these web files: `work/original-client-study/web/` (git-ignored).
