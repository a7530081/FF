# Spec: capability `instance-duty` (E28, read-only spec writer, 2026-12-13)

Written by a read-only spec writer at HEAD 182ae008. Nothing was built, run or played. The only commands run were:
- read-only Python lookups of local data;
- read-only static disassembly of the study copy `work/original-client-study/ffxiv_dx11.exe` with `work/e26/ref/tools/combat-timing_disasm.py`, plus two throw-away scanners in the session scratchpad (call-target scan, rip-relative scan).

The reference folder was not used for anything stated here, except where a line says REF.

**Labels**
- **MEASURED-live** (file:line): seen in a live trace or a live doc entry.
- **MEASURED-static** (file:line or exe address): code, data, a sheet or a disassembly read now. Exe addresses are VAs in the TC 7.3 study copy, image base 0x140000000.
- **INFERRED**: the best-evidenced reading, not seen in the client.
- **OPEN**: unknown. Each OPEN has a live-checklist line (§10).
- **REF**: Kawari (local copy `work/world-evidence-pack/v2/research_completion/combat_stats/repositories/redstrate__Kawari/source`, international build). Used as a clue only, re-checked against the TC exe where stated.

**Sibling spec.** `work/e28/specs/duty-unlock-effect.md` owns the "duty unlocked" bits. It covers the PlayerSetup arrays 0xa7a..0xb10, ACS 131, `content-sync`/`content-state`/`content-unlock`, `OF_CONTENT_UNLOCK*` and `data/original-client/duties/content-unlocks.json`. This spec **consumes** it and does not redefine it. My own read of the PlayerSetup copy routine agrees with its table (§1.3). §1.4 adds one static fact to its OPEN O2 (the main-command gate).

---

## 0. Summary: what is missing between "DutyHost exists" and "a 2.0 quest with a dungeon is normally playable"

| # | Gap | Today | Needed (this spec) |
|---|---|---|---|
| G1 | The client finder is locked | live3: 「無法使用該指令」, no packet (MEASURED-live work/e28/live3.md:117-119). PlayerSetup content bytes are all zero (MEASURED-static zone_c.py:121-160 writes nothing in 0xa7a..0xb10) | duty-unlock-effect (bits), plus the MSQ mode `OF_CONTENT_UNLOCK_MSQ` for every duty file. §1.4 shows that main command 33 enablement is computed from those bits |
| G2 | Finder registration → entry | duty_finder.py tokens exist, all default off (duty_finder.py:16-23). Entry by `duty start` aid is MEASURED-live (docs/original-client-play.md:3387-3470) | Turn the finder path on in Play-Trial with an auto-commence fallback, plus a quest-aware `command` entry fallback (§5, §7 V1/V2) |
| G3 | Only 6 duties are loadable | index.json lists 4, 2, 3, 56, 66, 1 (MEASURED-static data/original-client/duties/index.json) | index entries for 6, 8, 11, 15, 57, 58 (tracked files), bosses from blk-duty-bosses, lane files converted where an encounter source exists (§4.3) |
| G4 | The clear advances the wrong steps | `DutyCleared` advances any active quest whose current step is `instance-entry` with that CFC (ClientQuests.cs:460-472). The definitions type the post-duty step as `instance-entry` too (66488 seq 3 and 4, 66055 seq 2 and 3, ...: §11). So a repeat clear of the same duty advances the post-duty step. DutyQuestResults restricts this, but it is keyed by CFC only (DutyQuestResults.cs:10, :29 `contracts.Add(cfc, …)` throws on a duplicate), and nothing calls it (grep: only its own file) | `(cfc, quest)` key, wired into the duty-cleared path, with contract-restricted advance (§3, §4.1) |
| G5 | The post-duty step (pseudo listener 5020000) has no trigger | 66050 seq 3 has `dutyClearCfcId: 0` ("result outside the dungeon", ClientQuests.cs:36). No code advances it, so it is a dead end today. Same for 66337/3, 66488/4, 66055/3, 69421/6, 65620/5, 65611/5, 65902/4, 65905/4, 66726/8 | new `content-result` step trigger after the return (§4.2, variant V3) |
| G6 | Boss-down credit by name only | Program.cs:2774-2776 passes `corpseD.BNpcNameId`. Helpers and earlier appearances carry the boss name (blk-duty-bosses READY.md "Hazards"). CFC 11 spawns five 1680 bodies, and CFC 8 three 1279 bodies (§4.4) | per-duty credit rule `auto` (base / all-placements / name) (§4.4, V4) |
| G7 | Cleared state is lost | DutyHost.Cleared is memory only (DutyHost.cs:15, :22) | persist in the quest log; send the completed bits (ACS 130 / PlayerSetup 0xac6..) (§4.5) |
| G8 | Recruited NPC party | FillParty + AI companions already work for 4-player duties (MEASURED-live docs/original-client-play.md:2879-2894, party list 4). 8-player plans exist (ClientDuties.cs `DutyParty.Plan` 8) and were never run | no new design; 8-player is INFERRED and goes on the live checklist (§10) |

---

## 1. Evidence inventory

### 1.1 Already MEASURED-live (reuse unchanged)
- Duty entry, director, level sync, party and return for Sastasha, via the `duty start 4` test aid with no other input. Covered: director chain ACS 100 → CT 801 → 834 → ACS 109 0x40000001, exit Yes/No window, return to the launch point, TerminateDirector 3 s after the return with `OF_DUTY_TERMINATE=after` (docs/original-client-play.md:3387-3470; window e25-dsas25-111.png).
- e24-dsas: duty name, timer 83:29, party list of 4, chest op 383 payload `0100f040 00000000` (docs/original-client-play.md:2879-2894).
- Clear presentation: ACS 109 0x40000002 {WinBGM 18}, then ACS 130 and ACS 131 (docs/original-client-play.md:3105, E20).
- An event handler that is open in the client is released by EventStart + EventFinish (live3.md defect list; F59742-F59753).
- The quest event handler id equals the quest row id. Example: handler 0x10f11 for quest 69393 (MEASURED-live work/e28/live3.md:109).

### 1.2 Finder packets (MEASURED-static offsets, never seen live)
From duty_finder.py:1-35 and work/e26/ref/duty.md. Summarised in §2.

### 1.3 Content bits (MEASURED-static, my own read; agrees with duty-unlock-effect §1.2)
- PlayerSetup handler 0x1409ddf90..0x1409e1f7b. `rsi` is the PlayerState object (UIState+0xA38, the `rcx` of setter 0x1409e6d70). Byte-copy run: **packet 0xa7a..0xb10 (151 B) → PlayerState+0x661 (= UIState+0x1099)**, at 0x1409e14ef.
- The same scan reproduces the known mount copy, packet 0x2cc → PS+0x2ed, cited at zone_c.py:299. So the scan method is consistent.
- 151 = 76 unlocked bytes (1+28+18+10+14+3+2) + 75 completed bytes (28+18+10+14+3+2).
- Unlocked dungeons start at 0xa97. Completed dungeons start at 0xae2. Completed trials start at 0xafe.
- ACS 130 (case 0x140a7d52c) and ACS 131 (case 0x140a7d55a) share one layout:
  - `edi = [rsp+0x70]` (p1), `bl = ([rsp+0x78] == 1)` (p2);
  - then setter 0x1418930a0 (completed) or 0x141892bb0 (unlocked), followed by refresh 0x140b6a0c0 / 0x140b69fc0.
- **This resolves duty_director.py:33,241-243 "params UNKNOWN"**: ACS 130 is {p1 = InstanceContent row, p2 = 1}. The current sender already uses that shape (`self.row, 1`). MEASURED-static.
- Index ranges, from both setters:
  - id 1..103 → dungeons, 18 B;
  - 10001.. → guildhests, 10 B;
  - 20001.. → trials, 14 B;
  - 30001.. → raids, 28 B;
  - 40001.. → 3 B;
  - 50001.. → 2 B.
  - Bit = id − base, LSB-first (setter 0x1409e6d30).

### 1.4 New: the main-command gate (narrows duty-unlock-effect O2)
- 0x141892a80 returns true when **any byte** of the six unlocked arrays is non-zero. It walks the table at 0x1421c8a60: 6 × {u8 type, u32 count}, with bases UIState+0x109A/+0x10B6/+0x10C8/+0x10D2/+0x10E0/+0x10E3. Otherwise it returns true when one of two fixed IC ids (table 0x1421c8a90) passes IsInstanceContentUnlocked 0x141892d60. MEASURED-static.
- Callers (call scan): 0x140a2a3cd and 0x140a51235.
- At 0x140a51235: `r8b = (r12 != 0) && (0x141892a80() || byte[0x142959c31]&1 || byte[0x142940d47] >= 3 || byte[0x142940d46]&1)`, then `call 0x140e2f280(rbp, edx = 0x21, r8b)`. MEASURED-static.
- 0x140e2f280 writes bit `edx` of the bitset at `[rcx+0x3c0]`. Polarity, MEASURED-static from the setter body: with r8b = 1 it clears the bit (`not edi; and [rax+rbp], edi` at 0x140e2f2f3), with r8b = 0 it sets the bit (`or` at 0x140e2f305). Getter 0x140e2f250 returns `setae` = true when the bit is clear (ref symbol AgentHUD.IsMainCommandEnabled; address re-checked). So **r8b = 1 means enabled**.
- 0x21 = 33 = MainCommand row 33 「任務搜尋器」 (local MainCommand sheet; same reading in work/e28/specs/login-unlock-state.md:85-87, which this agrees with).
- Second login input (MEASURED-static copy, meaning OPEN): 0x142940d46 / 0x142940d47 = PlayerState+0x6fe / +0x6ff. My PlayerSetup copy map fills them from packet bytes **0xa8** and **0xa5** (0x1409e1376 / 0x1409e1383). So PlayerSetup 0xa5 >= 3 or 0xa8 bit 0 would also enable command 33, without any content bit. Meaning unknown; this is not used as the default, only as fallback variant `OF_DUTY_FINDER_GATE=flag` (§7).
- **INFERRED**: the finder lock of live3 defect 2 is this gate. No content bit and neither flag was set (zone_c.py writes neither 0xa5 nor 0xa8), so command 33 was disabled. One set dungeon bit is enough to enable it. Live check §10 L1.

### 1.5 Quest-side listeners (MEASURED-static)
- Scene listener pseudo ids per quest seq (data/original-client/quests/scenes/<q>.json `interactions[].trigger == "duty-entry"`):
  - 5010000 = inside-duty result;
  - 5020000 = `listenerKind: "duty"` post-duty result.
  - Example, 66050 seq 3: actor 5020000, listenerRow 3, scene 4, `hasCutscene: true`, ToDo text 「向巴斯卡隆報告」 (definitions-e25d.json 66050 seq 3).
  - tools/story/_msq_opening_steps.py:298 classifies 5010000/5020000 as "instance or battle result".
- Result contracts (`data/original-client/duties/result-contracts/<cfc>.json`) give per quest seq the listener result (5010000 / 5020000), the territories and `acceptsClear`. Example 11.json: seq 3 = 5010000 @1042 acceptsClear true; seq 4 = 5020000 @132 acceptsClear false.
- 65781 scene 5 (seq 3, 黃衫隊警備兵) contains `ScreenImage UNLOCK_IMAGE_DUNGEON_SASTASHA` and `LogMessageContentOpen(INSTANCEDUNGEON0=4)`. A `p1:IsContentFinderUnlocked()` branch picks image 1098 or 1097 (data/story/scenes/65781.json scenes[5] steps 13-14). So the Sastasha unlock belongs to the end of seq 3. This is duty-unlock-effect's `OF_CONTENT_UNLOCK_MSQ=scene` evidence.

### 1.6 Current code that this spec changes (MEASURED-static)
- DutyHost.cs:
  - 102-182 Handle: register at :114-125 (duty-locked :120, party-size :122), commence :127-135, boss-down :137-152, coffer :154-170, wipe :172, leave/abandon :177-182;
  - 53 RoleJobs, 79 FillParty.
- Program.cs:
  - 249-265 DutyHost creation (OF_DUTY=1);
  - 269-284 duty combat worlds (need `spawns/encounters/<territory>.json`);
  - 2298-2321 DutyAnswer (award → quest-op duty-cleared :2311-2317; return → ArriveTravel :2319-2320);
  - 2774-2780 boss-down from deaths.
- bridge_front.py:
  - 717 finder ops; 718 chest; 762 `duty` aid;
  - 2482 r_duty_result; 2510 _duty_zone_in; 2528 _duty_client_trigger;
  - 3260 duty_enter_zone.
- duty_finder.py: 168-207 client ops, 157-165 commence, ready path from :222.
- ClientDuties.cs:
  - DutyDef from cfc-N.json (bosses need `bnpcNameId` + `tcName`);
  - DutySession.BossDown clears when every `final` is down.

---

## 2. Packets

All server packets go through the existing IPC framing (zone_c.py recorder). C2S = client → server.

### 2.1 C2S (finder)

| Op | Size | Layout | Label | Use |
|---|---|---|---|---|
| 330 QueueDuties | 40 B | +0 u8 ?, +8 u64 settings, **+0x1A 5 × u16 ContentFinderCondition**, +0x24 u8 | offsets MEASURED-static (duty_finder.py:7); never seen live | register the first CFC (+0x1A). Change: try the 5 in order, first one the rules accept (§5.1) |
| 635 QueueRoulette | 24 B | unparsed | MEASURED-static size | log only (roulettes are out of scope) |
| 797 | 8 B | +0 u8 | MEASURED-static size; meaning INFERRED withdraw | `finder-797` token, off by default (the client may send it after our own 871) |
| 929 | 8 B | +0 u8 | MEASURED-static size; REF Kawari ContentFinderAction {0 accept, 1 withdraw, 2 timeout} → INFERRED same | `finder-929`: commence when byte 0 == 0, withdraw when 1 or 2 (change from today's "any 929 = commence", duty_finder.py:197-201) |
| 119 ClientTrigger 819 | 20 B | +0 u16 819, +4 p1 u8 forced | MEASURED-static (duty_director.py:59) | leave duty (existing) |
| 119 ClientTrigger 801 | | p1 1/2 | MEASURED-live E25-A | director init return (existing) |
| 383 chest | 8 B | `0100f040 00000000` | MEASURED-live docs/original-client-play.md:2879-2894 | existing |
| 506 EnterTerritory (event start by the client) | as today | handler, type 15 | MEASURED-live for handlers 0x13000x and 0x8003xxxx; **never seen with a quest handler** (logs grep) | V3 `client506` listens for a quest handler 0x1xxxx here (§7) |

### 2.2 S2C

| Packet | Bytes (little-endian) | Label | When |
|---|---|---|---|
| 871 QueueUpdate | 40 B: +0 u8 state, +1 u8 ClassJob, +2 u8, +8 u64 settings, +0x10 u8, +0x13 bit0, +0x14 5 × u32 CFC | offsets MEASURED-static, names INFERRED (duty_finder.py:84-93) | on rules `ready` (state = OF_DUTY_FINDER_STATES[0], default 1) |
| 388 Notify | 40 B: +0 u8 type, +2 u8, +8 u64 settings, +0x10 u64, +0x1C u32 CFC | offsets MEASURED-static, names INFERRED (duty_finder.py:95-103) | after 871 (type default 3 = REF "found") |
| 871 with state 0 | 40 B, all zeros | INFERRED (sent today at duty_finder.py:151, :236, :256) | refusal or withdraw |
| 120 (queue clear candidate) | 16 B zeros | REF Kawari UnkContentFinder "or the content finder gets stuck"; TC opcode 120 INFERRED (work/e26/ref/duty.md) | V2 `finder-120`: after a withdraw/timeout and after the duty enter, to clear the finder UI |
| ActorControlSelf 522, cat 131 | 32 B `83 00 00 00` + p1 u32 IC + p2 u32 1 + 20 × 00 | MEASURED-static (§1.3) | owned by duty-unlock-effect |
| ActorControlSelf 522, cat 130 | 32 B `82 00 00 00` + p1 u32 IC + p2 u32 1 + 20 × 00 | MEASURED-static (§1.3); sent today at clear (duty_director.py:241-245) | unchanged at the clear; plus the login bits (§4.5) |
| PlayerSetup 483 completed arrays | 0xac6 raids 28 B, **0xae2 dungeons 18 B**, 0xaf4 guildhests 10 B, **0xafe trials 14 B**, 0xb0c 3 B, 0xb0f 2 B | MEASURED-static copy (§1.3); effect INFERRED | login: bits for every persisted cleared duty's IC (`OF_DUTY_PERSIST=1`) |
| Director chain (ACS 100/109/101, 834, 240/940/926) | unchanged | MEASURED-live / MEASURED-static | unchanged |
| EventStart / EventPlay / EventFinish for the post-duty scene | existing builders `event_packets.event_start(target, handler, type, flags, arg)`; Session class event_flow.py (EnterTerritory session at :1308) | carrier MEASURED-live (opening handler 0x130003 type 15 arg = territory, work/e26/specs/opening-talk-diagnosis.md:96,260); for a quest handler INFERRED | V3 `zonein` (§4.2) |

Byte vectors for tests:
- ACS 130 for IC 4: `82000000 04000000 01000000` + 20 × `00`.
- ACS 131 for IC 20002: `83000000 224e0000 01000000` + 20 × `00`.
- PlayerSetup with completed CFC 4 (IC 4): byte 0xae2 |= 0x08.
- PlayerSetup with completed CFC 57 (IC 20002): byte 0xafe |= 0x02.

---

## 3. Quest-definition and data fields

### 3.1 Result contracts (`data/original-client/duties/result-contracts/<cfc>.json`)

Existing fields: `cfc, territory, quest, clearSequence[], objectives[{seq, result, territories[], acceptsClear}], partySize, allowUndersized, finalDeathBinding, registered`.

Changes:
- **Key = (cfc, quest).** Several files may name the same cfc. The file name becomes `<cfc>-<quest>.json`; the old `<cfc>.json` still loads. The manifest requires this because CFC 60 → 67881 (HW) and CFC 59 → 68025 (SB) collide with the 2.0 rows (work/e27/lanes/INTEGRATION-MANIFEST.md:25, :563).
- `finalDeathBinding: null` (all 17 files) means the contract does not say which death clears. Under every `OF_DUTY_RESULTS` value the clear is decided only by DutySession (§4.4). The contract only maps an accepted clear to quest seqs.
- New optional `postClear: {seq, result: 5020000, territories[], scene | null, mode: "zonein" | "chain"}`. The builder derives it from `objectives[]`: the first objective after a `clearSequence` seq with result 5020000 and `acceptsClear: false`. The scene comes from the scenes file's `duty-entry` interaction of that seq (`headScene`). Today the derived values are:

| quest | cfc | clear seq | postClear seq | territories | scene |
|---|---|---|---|---|---|
| 66337 | 6 | 2 | 3 | [148] | 4 |
| 66488 | 11 | 3 | 4 | [132] | none (no interaction) |
| 66055 | 58 | 2 | 3 | [130] | 7 |
| 69421 | 77 | 5 | 6 | [152] | none |
| 65620 | 79 | 4 | 5 | [155] | duty-entry seq 5 |
| 65611 | 27 | 4 | 5 | [155] | duty-entry seq 5 |
| 65902 | 32 | 3 | 4 | [156] | 20 |
| 65905 | 84 | 3 | 4 | [351] | 7 |
| 70058 | 16 / 830 | 2 / 4 | 3 / 5 | [1053] | quest-battle owned; not here |

- New contracts (no file today, generic DutyCleared used): 4→65781 [4], 2→66213 [2], 3→66196 [3], 1→66050 [2] + postClear seq 3 (territories OPEN: no objective file; scene 4), 15→69409 [2] (exists).
  - Builder `tools/duty_audit/build_result_contracts.py` emits these from the Quest sheet ToDo rows (listener 5010000/5020000 + Level territory), the same way the 17 existing files were made.
  - If the ToDo Level territory cannot be read, `territories: null` = "any non-duty territory" (INFERRED).
- `registered` stays the per-file switch. The loader reads all files and serves only `registered: true` ones unless `OF_DUTY_RESULTS=all` (§7).
- **59/60/61 → 65899 (`clearSequence: []`) must stay inert.** The loader must accept an empty clearSequence as "no advance" instead of throwing: today `confirmed.SequenceEqual(sequences)` passes for [] = [], so it loads. Keep that, and add a check.

### 3.2 QuestStepDef (ClientQuests.cs)
- Keep `dutyClearCfcId` (:37/:228): null = legacy, 0 = result outside the dungeon, >0 = this cfc only.
- New optional `contentResult: {cfcId, territories: int[] | null, scene: int | null}` on the post-clear step. It is filled by the projection (§4.1) from the contract, not stored in playable.json. Step type stays `instance-entry` for compatibility with the generator and the status file.
- No change for steps of type `quest-battle`. 70058 / 65879 / 66196 seq 5 belong to the quest-battle capability.

### 3.3 Duty files (`cfc-N.json` and `index.json`)
- `bosses[]` entries keep `role, bnpcNameId, tcName`. New optional `creditBases: int[]` and `rejectedBases: int[]`, copied verbatim from blk-duty-bosses `boss-<cfc>.json` `bosses[].creditBases[].bnpcBase` / `rejectedForDeathCredit`. ClientDuties.cs DutyBoss gets `IReadOnlySet<int>? CreditBases`.
- DutyDef gets `int InstanceContentRow` from `duty.instanceContentRow` (same field as duty-unlock-effect §3.3; one change, not two).
- index.json additions in §4.3.

---

## 4. Rules-host changes (src/Reimagined.Runs, src/Reimagined.OriginalFront)

### 4.1 DutyQuestResults: (cfc, quest) key, and wired in
- `Dictionary<(int Cfc, int Quest), Contract>`. A duplicate pair is still an error. `Contract(Territory, Quest, Sequences, PostClear?)`.
- `Apply(catalog, log, session, observedTerritory)` loops over **every** contract of `session.Duty.Cfc`. For each, it keeps today's checks: Phase Cleared, territory match, quest active, seq ∈ Sequences, InstanceCfcIds contains cfc. It then advances through the projected step (DutyQuestResults.cs:42-45) and returns all entries.
- After the advance, it records `log.PendingContentResult[quest] = (cfc, postClear.seq)` when the contract has postClear.
- A contract-less quest falls back to today's `QuestRules.DutyCleared` (ClientQuests.cs:460-472), **with two additions**:
  - A step with `DutyClearCfcId == 0` never accepts a clear (today null-or-equal; 0 never equals a cfc, so this already holds).
  - **Generic pending derivation**: after the fallback advances seq N, the pending content-result is recorded when the new step N+1 meets both conditions. It is still `instance-entry`. It has `DutyClearCfcId == 0`, or a `duty-entry` interaction with actor 5020000 (definitions `interactions[]`, MEASURED-static, e.g. 66050 seq 3). The record is `log.PendingContentResult[quest] = (cfc, N+1)`, with territories null and scene = that interaction's `headScene`. So 66050 works with or without a generated contract.
  - A quest that has a contract never uses the fallback for that cfc. This stops a repeat clear from advancing a post-duty step.
- RunService: new `QuestDutyResult(op, session, territory)` replaces the `duty-cleared {cfcId}` call in Program.cs:2311-2317. It is selected by `OF_DUTY_RESULTS` (§7 V5). Under `legacy` the old quest-op `duty-cleared` stays byte-identical.

### 4.2 Post-duty step (`content-result`)
- New quest-op `content-result {questId, cfcId, territory}` → `QuestRules.ContentResult(log, q, cfc, territory)`. It advances the active step only when all of these hold:
  - `log.PendingContentResult[q] == (cfc, step.Seq)`;
  - `territories` is null or contains `territory`.
  - It then clears the pending entry.
  - Refusals: `not-pending`, `wrong-territory`, `wrong-seq`.
- `PendingContentResult` is persisted with the quest log (same object as `Attuned`, ClientQuests.cs:311). A relog before the trigger keeps it.
- Program.cs: after `ArriveTravel(... "duty return")` (:2320), and on every later zone arrival (the existing zone hook), emit `duty-result {action: "content-result-ready", questId, cfc, seq, scene, territory}` for each pending entry whose territory matches (or is null). Mode `chain` instead calls ContentResult at once inside DutyAnswer, right after the clear entries, with no scene.
- The front answers with `quest-op content-result` after the scene's EventFinish (§5.3). The rules emit the usual `quest-update`.

### 4.3 Duty catalogue (data, no code)

| CFC | File | Bosses | Combat world | Action |
|---|---|---|---|---|
| 4, 2, 3, 1, 56 | tracked, in index | present | spawns/encounters 1036, 1037, 1038, 1039, 1045 | none |
| 66 | tracked, in index | 1 | **none for 1067** (index.json gap list) | stays unclearable |
| 6, 8, 11 | tracked cfc-6/8/11.json | 1 each | 1040, 1041, 1042 | **add index entries** |
| 15, 57, 58 | tracked | `[]` | 1043, 1046, 1047 | add index entries, apply blk-duty-bosses (`work/e27/lanes/blk-duty-bosses/blk-duty-bosses.patch`; it wins `bosses[]` over duty-1, manifest §67) |
| 16 | tracked | `[]` | 1044 | quest-battle path (70058); index entry only for the QB host |
| 27, 32, 830 | tracked | `[]` | **none** (1062, 1063, 1048) | bosses from blk-duty-bosses; no combat world, so stays closed (gap) |
| 59, 60, 61, 72, 77, 79, 84 | tracked | `[]` | **none** (292-294, 281, 374, 377, 426); no e28 enc lane (enc-arr-d4 is empty) | closed (gap) |
| 17-25, 26/28/29/30 | lane only: duty2x-a `duties/e27-2x-a/duty-N.json`, duty2x-b `duties/e27-2x-b/N.json` | lane | e28 enc lanes enc-x2-d1 (17-25) / enc-x2-d2 (26, 28-30); not in spawns/encounters | convert to `cfc-N.json` + index entry **only** where an encounter hook is wired (enc HOOKS.md item 1, `E28_ENC_*` switch). Otherwise closed |
| 5, 7, 9, 10, 12, 13, 14 | **none** | – | enc-arr-d3 has 9/12/13 scripts only | closed: "no duty file" (duty-unlock-effect §1.6) |

New DutyHost rule (`OF_DUTY_NO_WORLD`): a catalogue duty is refused at register with `no-combat-world` (default) when its combat world spawns no `ambient` placement of every `final` BNpcName. Having no encounter file at all is the same case. So the finder never sends the player into an arena where nothing can clear. Today every duty of group A (§11) passes: see the §4.4 table, MEASURED-static over spawns/encounters/1036-1047.json.

### 4.4 Boss credit (which death clears)
- `OnInstanceDefeat(territory, nameId, baseId, instanceId, retreated, tick)`. Program.cs:2776 passes `corpseD.BNpcBaseId` and the placement's instance id. The spawn record carries the base (FieldWorld.OriginalSpawns.cs:102 uses per-base actions). If the corpse view lacks it, add it there.
- The combat world spawns only `ambient` groups (MEASURED-static FieldWorld.OriginalSpawns.cs:5, :44). The final-boss placements that are actually spawned, read from spawns/encounters (MEASURED-static):

| CFC | final (BNpcName) | spawned ambient bases (placements) | credit source | effective rule (`auto`) |
|---|---|---|---|---|
| 4 | 1206 海虎牙 鄧恩 | 417 (1) | – | name (single body) |
| 2 | 73 主宰者 加爾梵斯 | 76 (1) | – | name |
| 3 | 101 強腕的居格斯 | 112 (1) | – | name |
| 1 | 444 霸星蛛蠍 | 259 (1) | – | name |
| 56 | 1185 伊弗利特 | 207, 401 (1+1) | enc-arr-d1 HOOKS.md item 3: 401 is a same-name helper | base {207} (INFERRED: the non-helper body) |
| 6 | 422 阿芒迪娜女士 | 255 (1) | – | name |
| 8 | 1279 阿傑特 | 428, 429, 989 (1 each, LVD_BNPC_02) | duty-1 FINAL e27-1/8.json: base OPEN, 9020 helper | **all-placements** (every spawned 1279 body dead) |
| 11 | 1680 足枷冰龍 | 434 (1, LVD_boss), 1455 (1, LVD_boss), 1456 (3, LVD_mboss_02) | duty-1 FINAL e27-1/11.json: final 1455 INFERRED; 434/9020/1456 rejected | base {1455} |
| 15 | 2118 莉維亞・薩斯・尤尼烏斯 | 1438, 2027 (1 each) | blk-duty-bosses creditBases [14542] is **not spawned** (candidateClusters only) | all-placements of {1438, 2027} |
| 57 | 1801 泰坦 | 246, 434 | blk-duty-bosses [246] | base {246} |
| 58 | 1644 迦樓羅 | 239, 1570 | blk-duty-bosses [239] | base {239} |

- `auto` rule (DutyHost, computed once at duty-world registration and logged `DUTY credit cfc N: base{…}|all-placements|name`):
  - effective = creditBases ∩ spawned bases of the final name, minus rejectedBases. Sources: duty file `creditBases` (from blk-duty-bosses, or duty-1 `finalBoss.bnpcBase`, which is INFERRED in both).
  - If that is empty and the final name has more than one spawned placement → all-placements.
  - Otherwise → name.
- `base` = effective set only (refuse when empty). `name` = today's rule.
- Without this, CFC 11 clears when the first 1456 body in the mid room dies, and CFC 8 on any of three bodies. Result contract 11 already says "five same-name legacy final instances; final death cannot use name alone".

### 4.5 Persistence of cleared duties
- `ClientQuestLog.DutyCleared : SortedSet<int>` (CFC), saved with the career like `Attuned`.
- DutyHost.Cleared is initialised from it, and StoreClear adds to it (DutyHost.cs:142-143). `firstClear` then survives relogs (gil/exp first-clear rules).
- `duty-state` (DutyHost.cs:74) already returns `cleared[]`. Add `clearedIc[]` (the DutyDef.InstanceContentRow of each).
- Front at login, under `OF_DUTY_PERSIST=1`: set the completed bits in PlayerSetup (0xac6.. table §2.2) from `duty-state.clearedIc` before the PlayerSetup send. It uses the same request pattern as duty-unlock-effect's content-sync (zone_c.py burst_a), and the two may share one request. INFERRED effect: the finder shows "cleared" marks, and the quest prerequisite `Quest.InstanceContent[]` (66671, 66946, 65966) becomes checkable.
- The rules-side gate for those quests (accept requires cleared CFC) is a one-line catalogue check, `QuestDef.RequiresCleared[]`. Add it, but every cfc it names (5, 7, 14) has no duty file, so those quests stay closed (§11).

### 4.6 Registration and entry rules (DutyHost.Handle)
- `register` keeps its checks and adds three:
  - (a) `no-combat-world` (§4.3);
  - (b) `content-locked` when duty-unlock-effect is active (`ContentUnlocked` set present) and the IC is not in it. This replaces `duty-locked`, which stays the reason when that capability is off;
  - (c) `ctx` and an optional `cfcs[]` (the 5 from op 330): the first accepted one wins, and the reply carries `cfc`.
- New op `go {questId?}` (command variant V2): picks the active quest step's cfc and registers it.
  - The active quest step is `instance-entry` with a contract seq or the legacy rule.
  - The lowest quest id wins when several are waiting. The choice is logged.
  - Then commence follows at once, exactly like the `duty start` aid but with unlock checks on (no skipUnlock).
  - Refusals: `no-waiting-quest`, plus every register refusal.
- `commence withdraw` is accepted only in phase Registered. Today it has no phase check (DutyHost.cs:130), and duty_finder.py:24-28 works around that.

---

## 5. Front changes (work/original-client-run)

### 5.1 duty_finder.py
- 330: pass `cfcs = q['cfcs']` (all 5 non-zero u16 at +0x1A) in `duty-op register`. The rules choose.
- 929: byte 0 = 0 → commence; 1/2 → withdraw (REF meaning, INFERRED). Log the raw bytes always.
- New token `finder-autocommence=<s>` (default 0 = off): commence after s seconds in READY when no 929 has arrived. Play-Trial sets 8 s, so a wrong 929 reading cannot strand the player.
- New token `finder-120`: send S2C 120 (16 B zeros) after a withdraw, a refusal and the duty enter (INFERRED, REF).
- Refusal reasons appear in chat as a SystemTalk-style echo (existing `say` path), so the player knows why nothing happened (`no-combat-world`, `content-locked`, `level`).

### 5.2 Command entry (V2)
- Chat command `duty go` (in the same text-command block as bridge_front.py:762; with `OF_DUTY_ENTRY` containing `command`) → `duty-op go`. This is not a test aid: it is the player's entry when the finder cannot be used. It is labelled 改編 in docs/original-client-play.md.
- Optional `talk` mode (off by default): when a `talk` interaction of an `instance-entry` step with `completesStep false` finishes (e.g. 65781 seq 4 NPCs), offer the existing Yes/No (EventPlay of the duty-confirm window is OPEN), so it is **not** in Play-Trial.

### 5.3 Post-duty scene (V3)
- On `duty-result action content-result-ready` (rules) and after the zone-in's FinishZoning (the same point where the opening EnterTerritory is answered, bridge_front.py:3017-3050):
  - `zonein` (default): when no event is open, start Session(`ContentResult`, handler = questId, target = player id, ev_type = EnterTerritory (15), arg = territory). This is the existing Session class (event_flow.py:1308 pattern). Play `scene` with `cutscene_flags()` when the scenes file marks it as a cutscene, wait for the return, and send EventFinish.
  - Then send `quest-op content-result {questId, cfcId, territory}`. With `scene == null`: send the op at once, with no event.
  - `client506`: do nothing on zone-in. When the client itself sends 506 with handler == questId, answer it as above. If no 506 arrives within 5 s of FinishZoning, fall back to `zonein` (logged `CONTENT-RESULT no client 506`).
  - `chain`: the rules already advanced. The front plays nothing.
- Guard: never start the session while the duty director is active (`b.duty_director is not None`) or while another event is open. Retry on the next zone-in.

### 5.4 Login bits
- `OF_DUTY_PERSIST=1`: completed bits from `duty-state` (§4.5).
- The unlocked bits come from duty-unlock-effect's `OF_CONTENT_UNLOCK`. Play-Trial must set `OF_CONTENT_UNLOCK=1` **and** `OF_CONTENT_UNLOCK_MSQ=scene` for this capability. The duty files' msqQuest rows are the only unlock source for the MSQ dungeons. `scene` follows 65781 scene 5 and falls back to `accept` when no scene is resolvable (duty-unlock-effect §2).

---

## 6. State machine (one character)

```
                   login: PlayerSetup unlocked bits (content-state) + completed bits (duty-state.clearedIc)
                                              |
[locked] --quest scene/complete--> [unlocked] (ACS 131 live; finder main command 33 enabled, §1.4)
                                              |
        client 330 {cfcs}  or  chat "duty go"  |  -> rules register: refusals -> 871 state 0 (+120) -> [unlocked]
                                              v
                                       [registered] --ready--> front 871 + 388 --> [ready-pending]
                                              |                                    | 929 b0=0 | autocommence s | `duty start` aid
                                              |                                    | 929 b0=1/2 | timeout 45 s | zone change -> withdraw -> [unlocked]
                                              v                                    v
                                       rules commence -> enter {party} -> instanced InitZone -> [entered]
                                              |  director ACS100 / CT801 / 834 / ACS109 commence (MEASURED-live)
                                              |  AI party (FillParty) joins; level sync
              wipe -> ACS109 0x40000005/6 ----+---- timeout -> abandon -> [returning]
                                              |
           final boss death (creditBases) --->[cleared]: award{firstClear,gil,exp}; ACS109 0x40000002, ACS130, ACS131
                                              |  DutyQuestResults.Apply: (cfc,quest) contracts advance clear seq -> quest-update
                                              |  pending content-result recorded (persisted)
                       coffers (op 383) ------+
                       CT 819 / exit EObj ----v
                                       [returning] -> return {launch point} -> ArriveTravel -> TerminateDirector after 3 s
                                              v
                                       [field] zone-in: pending content-result whose territory matches?
                                              |  yes -> EnterTerritory session (questId, scene) -> EventFinish -> quest-op content-result
                                              v
                                       quest seq N+1 -> N+2 (talk / report as normal)
```

Invariants (tests §9):
- At most one DutySession.
- `withdraw` only from registered/ready.
- The clear advances only the contract seq.
- A pending content-result is consumed once.
- Nothing in this list fires with every switch unset.

---

## 7. Switches and variants

The rules host and the front read the same environment. With all values unset, behaviour is byte-identical to now: OF_DUTY unset → no DutyHost, Program.cs:249.

| Switch | Values (default = code default) | Play-Trial.cmd | Play-Original.cmd | Label |
|---|---|---|---|---|
| `OF_DUTY` | `1` / unset | `1` | unchanged | existing |
| `OF_DUTY_WIRE` | comma tokens | `finder,finder-929,finder-autocommence=8,spawnid` | unchanged | finder offsets MEASURED-static, meaning INFERRED |
| `OF_DUTY_ENTRY` (**V1/V2**) | `finder` / `command` / `finder,command` / `talk` / unset | `finder,command` | unchanged | finder INFERRED (never seen live); command = 改編 |
| `OF_DUTY_FINDER_STATES` | `a,b[,c]` (default 1,3,1) | unchanged | unchanged | INFERRED, A/B values (existing) |
| `OF_DUTY_POSTCLEAR` (**V3**) | `zonein` / `client506` / `chain` / `off` | `zonein` | unchanged | INFERRED |
| `OF_DUTY_CREDIT` (**V4**) | `auto` / `base` / `all-placements` / `name` | `auto` | unchanged | INFERRED; per-duty table §4.4 |
| `OF_DUTY_FINDER_GATE` | unset / `flag` | unset | unchanged | `flag`: also set PlayerSetup 0xa5 = 3 so command 33 opens without a content bit (§1.4; meaning OPEN, fallback only) |
| `OF_DUTY_WIRE` token `support-log` | log CT 2653/2654 and every Talk/EventStart on an EObj inside 30 m of a duty entrance, with raw bytes | in Play-Trial | unchanged | measurement only (O7) |
| `OF_DUTY_RESULTS` (**V5**) | `contracts` (registered files + generic fallback) / `all` (every contract file) / `legacy` (today) | `all` | unchanged | contracts are MEASURED-static data; effect INFERRED |
| `OF_DUTY_NO_WORLD` | `refuse` / `allow` | `refuse` | unchanged | implementation_choice |
| `OF_DUTY_PERSIST` | `1` / unset | `1` | unchanged | completed bits INFERRED; persistence engineering |
| `OF_CONTENT_UNLOCK`, `OF_CONTENT_UNLOCK_MSQ` | see duty-unlock-effect §2 | `1`, `scene` | unchanged | sibling capability. **Conflict:** duty-unlock-effect §2 puts `accept` in Play-Trial. This spec asks for `scene`, because 65781 scene 5 carries the unlock image/log, and `accept` would set the bit before scene 5 and suppress image 1098 (§1.5). Its `scene` mode falls back to `accept` when no scene is resolvable, so `scene` is never worse. If the integrator builds duty-unlock-effect without `scene`, `accept` also serves every group-A quest. One line in Play-Trial, set once |
| `OF_DUTY_TERMINATE` | existing | `after` (MEASURED-live E25-A) | unchanged | MEASURED-live |

Play-Trial.cmd block, one line per capability so a single line turns each off. To insert before `call "%~dp0Play-Original.cmd"`:
```
rem E28 instance-duty (work/e28/specs/instance-duty.md); delete a line to turn that part off
set OF_DUTY=1
set OF_DUTY_ENTRY=finder,command
set OF_DUTY_WIRE=finder,finder-929,finder-autocommence=8,spawnid,support-log
set OF_DUTY_POSTCLEAR=zonein
set OF_DUTY_CREDIT=auto
set OF_DUTY_RESULTS=all
set OF_DUTY_PERSIST=1
set OF_DUTY_TERMINATE=after
```
Nothing here is MEASURED-live except entry, director, party and return through the aid path. So every line is INFERRED and carries a live-checklist entry (§10).

---

## 8. Ambiguities and the chosen variant

| Question | Evidence | Chosen (default) | Alternative (switch value) |
|---|---|---|---|
| Is one content bit enough to open the finder? | gate §1.4 MEASURED-static; polarity not traced | yes: bits from duty-unlock-effect | `OF_CONTENT_UNLOCK=acs` (live ACS 131 replay) |
| What does 929 mean? | REF only | b0 = 0 commence, 1/2 withdraw | `finder-autocommence` decides alone (drop `finder-929`) |
| Is 388 type 3 the "duty ready" window? | REF only | 871 state 1 + 388 type 3 | `OF_DUTY_FINDER_STATES=…` |
| Does the post-duty scene start from the server or the client? | no live record with a quest handler | server on zone-in (`zonein`) | `client506`, `chain` |
| Which deaths clear? | blk-duty-bosses hazards; spawned placements §4.4 | `auto` per duty | `base`, `all-placements`, `name` |
| How does the original 7.3 player enter? | the journal text of 66050 seq 2 says to examine the entrance and pick 「和NPC同伴進入」 or the 劇情輔助器 menu (definitions-e25d.json 66050 seq 2 `journalText`, MEASURED-static). The quest scripts have no such choice (66488 scene 6 is a salute, scene 7 a cutscene; 66050 scene 3 a talk) | finder + `duty go` (改編) | after a `support-log` capture: entrance-EObj menu or Duty Support (O7) |
| Repeat clear of a cleared quest step | contracts | only contract seq | `OF_DUTY_RESULTS=legacy` |

---

## 9. Offline tests to write

Ephemeral loopback ports, temp save dirs, no game, never `state/original-client` or `careers.json`.

**Python** `work/original-client-run/test_duty_entry.py` (run-suites glob):
1. 330 with cfcs [0, 4, 0, 0, 0] and [11, 4, 0, 0, 0] → `duty-op register` carries `cfcs` in order.
2. 929 bytes `00…` → commence, `01…` → withdraw, `02…` → withdraw. Without `finder-929` → log only.
3. `finder-autocommence=8` with a fake clock → commence after 8 s in READY. Not in REGISTERING. Not after a withdraw.
4. Refusal `no-combat-world` → 871 state 0 bytes (40 B, +0 = 0), plus 120 (16 B zeros) only with `finder-120`.
5. `duty go` chat → `duty-op go`. With `OF_DUTY_ENTRY` unset → nothing sent.
6. content-result-ready {66050, cfc 1, seq 3, scene 4, territory T}, then a fake FinishZoning:
   - EventStart(target = player, handler 66050, type 15, arg T), EventPlay scene 4;
   - after the fake return, EventFinish, then `quest-op content-result`.
   - With an open event → deferred to the next zone-in.
   - Inside a duty → deferred.
7. `client506`: a fake 506 with handler 66050 → same packets. No 506 in 5 s → `zonein` fallback, once.
8. Login completed bits: duty-state clearedIc [4, 20002] → PlayerSetup differs from the off run only at 0xae2 (0x08) and 0xafe (0x02).
9. Identity: every switch unset → PlayerSetup and the send list are byte-identical to the module-absent run (pattern test_e17_flight.py:138-157).

**.NET** `tests/Reimagined.Duty.Checks` (+ OriginalFront SelfTest group "E28 instance-duty"):
1. DutyQuestResults loads `59-65899.json` and `59-68025.json` fixtures together without throwing. A clear of 59 advances 68025 at its seq and never advances 65899 (`clearSequence: []`).
2. 66488 at seq 3 + clear 11 → seq 4, pending (11, 4). A second clear 11 at seq 4 → no change (this is the bug today).
3. ContentResult: wrong territory → `wrong-territory`. Right one → seq 255, pending cleared. Second call → `not-pending`.
4. 66050 with **no** contract file: clear 1 at seq 2 → seq 3, and the generic derivation records pending (1, 3) with scene 4. Seq 3 never advances by a clear (`dutyClearCfcId 0`). It advances only by content-result. The same test with a generated `1-66050.json` gives the same result.
5. Boss credit `auto`:
   - Garuda (58): base 1570 refused `not-credit-base`, base 239 clears.
   - 石衛塔 (11): a 1456 death never clears, 1455 clears.
   - 布雷福洛克斯 (8): two of three 1279 deaths do not clear, the third does.
   - 南方堡 (15): creditBase 14542 not spawned → all-placements of 1438 + 2027.
   - `OF_DUTY_CREDIT=name` → the first death clears (old rule).
   - A duty whose final name has no spawned placement → register refused `no-combat-world`.
6. register: `no-combat-world` for 27 with `OF_DUTY_NO_WORLD=refuse`; `content-locked` with a ContentUnlocked set lacking IC 6.
7. `go`: active 65781 seq 4 → registers 4 and commences. No waiting quest → `no-waiting-quest`.
8. `commence withdraw` in phase Entered → refused `not-registered`, session kept.
9. Persistence: clear 4, save, recreate the bridge on the same temp dir → `duty-state.cleared` contains 4 and `clearedIc` contains 4; the second clear has `firstClear: false`.
10. Pending content-result survives a save/reload.
11. Full replay (SelfTest, OF_QUEST_TEST_AID=1): quest-grant prerequisites, accept 66488, run to seq 3, `duty go`, enter, kill the final (test aid `duty clear` is not used: the death goes through OnInstanceDefeat), award, leave, zone-in, content-result, report 255. Every step goes through a rules op.

Data checks:
- `tools/duty_audit/check_result_contracts.py`: each (cfc, quest) is unique; postClear is derivable; every quest id has a definition or is listed as out of scope.
- `tools/duty_audit/check_duty_data.py`: existing count checks (`counts.bosses` == len(bosses)).
- Run `tools/job_audit/check_enemy_names.py`, because duty boss/spawn sources change (index entries 6/8/11/15/57/58, bosses from blk-duty-bosses).
- Fast tier: `sh work/e14/run-suites.sh work/e28/w-<stage> fast`.

---

## 10. Live-checklist lines (append to work/e28/live-checklist.md)

- L1 `instance-duty` INFERRED: after the MSQ reaches Sastasha (65781 seq 3 scene 5, or `quest-grant`), does the main menu Duty Finder open (no 「無法使用該指令」), and is 天然要害沙斯塔夏溶洞 listed? If not: `OF_CONTENT_UNLOCK=acs`, then relog.
- L2 `instance-duty` INFERRED: Join Sastasha from the finder. The front log must show `client 330 ... cfc 4`, then 871/388. Does a "duty ready" window appear? Record what the client sends (929 bytes). If there is no window: `OF_DUTY_FINDER_STATES=1,2,1` and `1,4,1`. Entry must still happen after 8 s (`finder-autocommence`).
- L3 `instance-duty` INFERRED (改編): `duty go` in chat at 66488 seq 3 (or 65781 seq 4) enters the duty with 3 NPC members. Alternative: `OF_DUTY_ENTRY=finder`.
- L4 `instance-duty` INFERRED: kill the final boss of 石衛塔 (or Garuda for 66055). The clear banner and music must play, and the journal must move to the next step. If the clear fires on a helper death: report BNpcBase / spawn id. `OF_DUTY_CREDIT=name` restores the old rule.
- L5 `instance-duty` INFERRED: after leaving 66050's 托托・拉克千獄 (or 66055's 迦樓羅討伐戰), a cutscene plays on arrival and the journal moves to the report step. If the client sends its own 506 with the quest handler, `OF_DUTY_POSTCLEAR=client506`. If the cutscene breaks the client, `OF_DUTY_POSTCLEAR=chain`.
- L6 `instance-duty` INFERRED: an 8-player trial with 7 NPC members (Garuda 58 is 4-player, so use the next 8-player duty that gets a combat world). Does the party list show 8?
- L7 `instance-duty` INFERRED: relog after a clear. The finder shows the duty as cleared (PlayerSetup 0xae2). A second clear gives no first-clear bonus. Alternative: `OF_DUTY_PERSIST` unset.
- L9 `instance-duty` OPEN (measurement): stand at the 托托・拉克千獄 or 石衛塔 entrance and examine it, then open the main menu 親信戰友 (MainCommand 82). Copy the `support-log` lines (CT 2653/2654, EObj Talk raw bytes) into live notes. This decides the original entry variant (O7).
- L8 `instance-duty` INFERRED: registering a listed duty without a combat world (e.g. 凜冽洞天披雪大冰壁) gives a chat refusal, and the finder does not hang. If it hangs, add `finder-120` to `OF_DUTY_WIRE`.

---

## 11. 2.0 quests (v2 `instance-duty` list) and what this capability does for each

Definition sources:
- "tracked" = data/original-client/quests/definitions-e25d.json (+ playable registration by the quest lanes);
- lane = the lane named in arr-quest-status-v2.json.

Other closed tokens come from that file.

**A. Playable once this spec + duty-unlock-effect land (no other closed token):**

| Quest | Name | CFC | Clear seq / post seq | Definition lane | Needs besides this spec |
|---|---|---|---|---|---|
| 65781 | 挑戰沙斯塔夏之人 | 4 | 4 / – | gap-cap-2 | unlock msq `scene` |
| 66213 | 在塔姆塔拉的深處 | 2 | 2 / – | tracked | – |
| 66050 | 千獄深處的響聲 | 1 | 2 / 3 (scene 4, territory OPEN → null) | gap-order-3 | V3 |
| 66368 | 布雷福洛克斯的乳酪 | 8 | 3 / – | gap-cap-1 | index entry 8; credit all-placements (§4.4) |
| 66488 | 石衛塔霸主 | 11 | 3 / 4 (132, no scene) | tracked | index entry 11; creditBases [1455] / rejected [434, 9020, 1456] copied from duty-1 FINAL e27-1/11.json |
| 66055 | 暴虐風神迦樓羅 | 58 | 2 / 3 (130, scene 7) | gap-cap-1 | index 58 + blk-duty-bosses |
| 69409 | 南方堡死戰 | 15 | 2 / – | gap-cap-2 | index 15 + blk-duty-bosses |
| 65899 | 艾奧傑亞的支柱 | 59/60/61 | none: talk-only; the clear must not advance it | gap-cap-2 | generator: drop the token when a quest has no instance-entry step (contracts `clearSequence: []`) |

**B. This capability's part done; still closed by another token (9 quests):**
- 66337 達爾坦庫爾家的悲劇 (CFC 6, 2/3 scene 4, eobj-interact, scene lane gap-order-2).
- 66393 憤怒土神泰坦 (57, eobj-interact; blk-duty-bosses).
- 66196 消失在銅鈴中的夢 (3, seq 3; seq 5 quest-battle; gap-data-5).
- 65879 凶猛火神伊弗利特 (56 via quest-battle + eobj; gap-cap-1).
- 66457 獻給親愛的戰友 (unlock-only, eobj-interact; gap-unlock-1).
- 66628 / 66631 (SMN; the token is spurious, since there is no instance-entry step; quest-battle; job-SMN).
- 66627, 70058 (missing-data; job-SMN / none).
- Not counted: 70127 (missing-data, QB only, no instance).

**C. Duty exists, but there is no combat world (stays closed; gap = encounter source for the territory):**
- 65611 別有洞天 (27 / 1062);
- 65902 前往密約之塔 (32 / 1063);
- 66897 決戰利姆薩・羅敏薩 (72 / 281);
- 69421 制裁之雷 (77 / 374; + eobj);
- 65620 冷若霜雪的冰神濕婆 (79 / 377);
- 65905 迎戰尊嚴王 (84 / 426; gap-cap-3);
- 66726 大逆不道 (66 / 1067; + eobj + event-enemies; gap-data-1).

Their contracts, bosses and post seqs are ready (§3.1). The only missing piece is `spawns/encounters/<territory>.json`, or an e28 enc lane with a hook (enc-arr-d4 is empty).

**D. Lane duty file + e28 encounter lane exist; playable only if the integrator converts the file and wires the enc hook:**
- 65630 禍起沙斯塔夏 (28; duty2x-b + enc-x2-d2; gap-unlock-1);
- 66677 神秘地圖 (22; duty2x-a + enc-x2-d1; gap-unlock-1);
- 67061 夙願得償 (25; duty2x-a + enc-x2-d1);
- 67060 / 67062 (24 / 23; + eobj-interact; gap-unlock-1).

**E. Closed (exact gap: no duty data file for the CFC in any lane):**
- 65632 (9);
- 65893 (13, + 20/21/27);
- 65894 (5, + 19/22/28);
- 65895 (10, + 18/23/26);
- 65896 (14, + 17/24/25);
- 65966 (14 cleared gate + 29);
- 65967 (10 + 30);
- 66671 (gate 5);
- 66946 (gate 7);
- 66664 / 66665 / 66666 (CFC 13, also grand-company) and 66667 / 66668 / 66669 (CFC 5, also grand-company);
- relics 66655-66663 and 67115 (CFC 74/75 lane-only, 59-61 without a world, 14 without a file; relic job lanes);
- out of scope: 66060, 66211, 66572, 66672, 66718.

Count: **A = 8 quests** (7 sole + 65899) become normally playable. B gets its duty half (9 quests). C (7) and D (5) wait for encounter sources or conversion. E (25 incl. relics, plus 5 out of scope) stays closed with the gap stated.

**Lane versions chosen** (work/codex/takeover2 compared by name):
- duty-1, duty-2, duty-3, duty2x-b, duty2x-c: lane FINAL (READY.md exists); no Codex version.
- duty2x-a: lane FINAL, which already merged the Codex corrections (manifest §64; duty2x-a READY.md). The Codex proposal adds only candidate labels for 20/24, so FINAL is used.
- blk-duty-bosses: lane patch + READY.md (no FINAL folder; manifest §67 applies the lane patch); no Codex version.
- gap-unlock-2: lane FINAL; its READY.md already compared and rejected the Codex copy.
- e28 enc lanes: READY.md where present; enc-arr-d4 has no output.

---

## 12. OPEN

- O1: the duty-ready window and the client's answer (388 / 929). Live L2.
- O2: polarity is now MEASURED-static (r8b = 1 enables, §1.4). Still open: whether the agent reruns 0x140a51235 after a live ACS 131 without a relog. Live L1.
- O3: whether the client sends 506 with a quest handler after a duty, and which scene/type it expects. Live L5.
- O4: the 66050 post-clear territory (no contract; Quest ToDo Level row not yet read). The builder or `null`.
- O5: 8-player NPC party list. Live L6.
- O6: the meaning of the completed bits in the finder UI. Live L7.
- O7: Duty Support (MainCommand 82 「親信戰友」; REF CT 2653/2654 and DutySupportInformation, TC opcode unknown). This is the original 7.3 solo route for the DawnContent duties (1, 2, 3, 4, 6, 8, 11, 15, 16, 27, 32, 56, 57, 58, 830). It is not specified here. A later variant `OF_DUTY_ENTRY=support` needs the TC opcode first. The `support-log` token (§7) and L9 capture the client's side. The 66050 journal names the entrance menu 「和NPC同伴進入」, so the entrance EObj's own handler (not the quest script) is the other candidate.
