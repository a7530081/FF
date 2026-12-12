# Spec: capability `duty-unlock-effect` (E28, read-only spec writer, 2026-12-13)

v2 token `duty-unlock-effect`, status missing, blocks 4, sole 4: 66406 古神殿的陰影, 66515 調查澤梅爾要塞, 66925 腐朽魔都, 66947 再次陷入困境的盟友 (work/e28/capabilities.json:58; plan.md:43).
The same effect is missing for the 5 gap-unlock-1 register quests (66233, 66300, 66550, 66744, 66752). They can be completed today, but completing them unlocks nothing (WAVE3-SUMMARY.md:14, INTEGRATION-MANIFEST.md:1524).

Marks used in this spec:
- MEASURED-live: a live trace line.
- MEASURED-static: local code, data or exe bytes read for this spec. Exe reads are of `ffxiv_dx11.exe` sha256 d0a0673b3869f208b786fdc4741174b8ea27e6604d441df82c6b5fcd2d1ead10, through work/lane-instance-wire/_w.py. The reproducer is in §10.
- INFERRED: reasoned from the above.
- OPEN: needs a live session.
- REF: the reference folder D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10 (Kawari / FFXIVClientStructs copies). Clue only, nothing executed; every value was re-checked against the TC exe or sheets.

## 0. Summary

The old OPEN item "where the client stores 'duty unlocked'" (duty_flow.py:163-165, duty-packets.md:166, gap-unlock-2 S3) is now answered from the TC exe. All of this is MEASURED-static:

| Item | Answer | Evidence |
|---|---|---|
| Live unlock packet | ActorControlSelf 522, category **131**, p1 = **InstanceContent row id**, p2 = 1 to set (any other value clears) | AC switch case 0xa7d55a (work/lane-instance-wire/s2_ac_switch.txt:230-233). The case reads `[rsp+0x70]` (= p1) and `cmp [rsp+0x78],1` (= p2), then calls setter 0x1892bb0(id, p2==1). The switch prologue 0xa73dd5/0xa73dda stores r8/r9 to `[rsp+0x70]/[rsp+0x78]`; cat 100 uses the same two slots as handler/contentId (duty_director.py:31 MEASURED-STATIC) |
| Where the bit lives | PlayerState (TC base 0x2940648) unlocked-content bit arrays, indexed by InstanceContent id range | setter 0x1892bb0 range table, bit setter 0x9e6d30 (byte = bit>>3, mask 1<<(bit&7), LSB-first) |
| Login copy | PlayerSetup 483 payload bytes copied 1:1 into those arrays (packet offset = PlayerState offset + 0x419 in this region) | PlayerSetup handler 0x9ddf90..0x9e1f7c, byte moves `movzx eax,[rdi+X]; mov [rsi+Y],al`, e.g. 0x9e1668/0x9e166f: packet 0xa97 -> PS+0x67e |
| Client predicate the quest Lua calls | `IsInstanceContentUnlocked(ic)` = Lua 0xb84e40 -> getter 0x1892d60. For 2.0 dungeons this is the bit test above | Lua registration 0xb88abe (name 0x206a7e0). Getter path for InstanceContent rows with type 2: see §1.3 |
| Content Finder itself | `IsContentFinderUnlocked()` = Lua 0xb85210 -> 0xa2a3c0(-1). It is **true as soon as any byte of the six unlocked-content arrays is non-zero** (0x1892a80) | 0x1892a80 loops over raids 0x2940caa, dungeons 0x2940cc6, guildhests 0x2940cd8, trials 0x2940ce2, CC 0x2940cf0 and frontline 0x2940cf3, and returns true on the first non-zero byte |

So the effect is: rules derive "unlocked InstanceContent rows" from the persisted completed-quest log. The front sends one ACS 131 after the completing quest's packets, and sets the same bits in PlayerSetup at every login. There is **no dedicated client -> server packet**: the trigger is the existing reward-scene return (op 486), and the consumer is the existing Duty Finder C2S 330 (§1.1).

## 1. Evidence inventory

### 1.1 Client -> server (nothing new)

| Packet | Role here | Evidence |
|---|---|---|
| EventReturn op 486 of the reward scene, params `[1, item?, 0, 0]` | the trigger: the rules complete the quest on it, and only then may the bit be set | MEASURED-live: live3.md:32 (F12331 return op=486, then F12337 UpdateQuest clear, F12338 QuestCompleteFlag) and live3.md:60 (F34625 -> F34629-F34639). This order already exists: event_flow.py:942-960 |
| C2S 330 QueueDuties, CFC at +0x1A (5 x u16) | the consumer: once the duty is listed, the client may register for it | MEASURED-static offsets, never seen live (duty_finder.py:7). The front maps it to rules `duty-op register` (duty_finder.py:15-16) |
| none at login | the client reads the bits from PlayerSetup | MEASURED-live: no packet when the finder was opened (live3.md:119) |

### 1.2 Server -> client

**ACS 131 UnlockInstanceContent** (ActorControlSelf, opcode 522, 32 B; zone_c.py:27 MEASURED recorder; builder `p_acs` travel_packets.py:253 / duty_director.py:71):

```
+0x00 u16 category = 131 (0x83)     MEASURED-static (switch table 0xa811a4, case 0xa7d55a)
+0x02 u16 pad 0
+0x04 u32 p1 = InstanceContent row   MEASURED-static (setter range checks on this value, §1.3)
+0x08 u32 p2 = 1 (set) / 0 (clear)   MEASURED-static (`cmp dword [rsp+0x78],1; sete bl`)
+0x0c..+0x1f zero                    (p3..p6 unread by this case)
example IC 10: 83000000 0a000000 01000000 0000000000000000000000000000000000000000
```

After the setter, the case also calls 0xb69fc0 on the object at 0x295b1a0. That function walks the event-handler map at `[rcx+0x40]` and, for handlers whose `+0x22` u16 is 0x1d, calls refresh vfuncs +0x760/+0x670/+0x6a0/+0x6d0/+0x6e0/+0x6d8/+0x6a8/+0x6b0. The path contains no LogMessage or ScreenImage call (MEASURED-static). So ACS 131 itself is silent, and the unlock image/log comes from the quest Lua (§1.4). INFERRED: replaying it at login shows nothing.

Local traces: there is no `ACS131` / `UnlockInstanceContent` line in any of the 96 files under work/original-client-run/logs (searched). The duty-clear chain that would send it (duty_director.py:241-245) has never run live. So nothing about ACS 131 is MEASURED-live.

REF only: Kawari actor_control.rs:340-347 (`UnlockInstanceContent { id: u32 "Index into InstanceContent Excel sheet", unlocked: u32 bool }`, magic 131) and servers/world/src/zone_connection/lua.rs:255-300. Kawari sets the persisted array (dungeon bit = id-1) and sends ACS 131. This matches the TC exe.

**PlayerSetup 483 (2848 B) unlocked/completed content arrays.** Payload-relative offsets, all copied byte by byte by 0x9ddf90 (MEASURED-static; contiguous for every byte listed):

| Array | PlayerSetup offset | Length | PlayerState | InstanceContent id range -> bit | Set by |
|---|---:|---:|---|---|---|
| special content | 0xa7a | 1 | +0x661 | via InstanceContentType byte 4 (not 2.0) | — |
| unlocked raids | 0xa7b | 28 | +0x662 | 30001..30153 -> id-30001 | ACS 131 |
| **unlocked dungeons** | **0xa97** | **18** | +0x67e | **1..103 -> id-1** | ACS 131 |
| unlocked guildhests | 0xaa9 | 10 | +0x690 | 10001..10014 -> id-10001 | ACS 131 |
| unlocked trials | 0xab3 | 14 | +0x69a | 20001..20105 -> id-20001 | ACS 131 |
| unlocked crystalline conflict | 0xac1 | 3 | +0x6a8 | 40001..40044 | ACS 131 |
| unlocked frontline | 0xac4 | 2 | +0x6ab | 50001..50006 | ACS 131 |
| completed raids | 0xac6 | 28 | +0x6ad | as above | ACS 130 |
| completed dungeons | 0xae2 | 18 | +0x6c9 | 1..103 -> id-1 | ACS 130 |
| completed guildhests | 0xaf4 | 10 | +0x6db | | ACS 130 |
| completed trials | 0xafe | 14 | +0x6e5 | | ACS 130 |

The ranges come from setter 0x1892bb0: `id-1 <= 0x66` -> cat 1, 18 B; `id-0x2711 <= 0xd` -> cat 2, 10 B; `id-0x4e21 <= 0x68` -> cat 3, 14 B; `id-0x7531 <= 0x98` -> cat 0, 28 B; `id-0x9c41 <= 0x2b` -> cat 4, 3 B; `id-0xc351 <= 5` -> cat 5, 2 B. Ids 15001..15027 and 35001..35032 hit categories 7 / 12, which are outside the jump table and so are ignored by ACS 131. The completed setter 0x18930a0 is the same table, with targets 0x2940cf5.. (completed dungeons 0x2940d11 = PS+0x6c9). No current PlayerSetup writer touches 0xa7a..0xb08: zone_c.py:121-160, travel_packets.py:89-105 and the store lane's orchestrion 0x9dd..0xa3f were read (MEASURED-static).

ACS 130 (SetContentClearFlag) has the same layout, case 0xa7d52c (s2_ac_switch.txt:225-228). It is already sent by duty_director.py:241-245 at a duty clear. This capability **does not** change it. The completed arrays are recorded here for the duty-clear-gate work (66671, 66946).

### 1.3 The getter, and why a set bit is enough for the 2.0 dungeons

`IsInstanceContentUnlocked(ic)` (Lua 0xb84e40) does three things:
1. It reads InstanceContent row `ic` through 0x1893570 (MEASURED-static: a thin wrapper of 0x7f94d0, sheet 143) and compares byte row+0x67 with PlayerState MaxExpansion (0x29406c2 = PS+0x7a). The exh has no column starting at 0x67, so the meaning (required expansion) is INFERRED.
2. It calls getter 0x1892d60(ic). The getter reads the InstanceContent row (sheet 143 = `InstanceContent` in root.exl:1662; 0x7f94d0 `mov edx,0x8f`) and the InstanceContentType row of its byte +0x9e (sheet 144 = `InstanceContentType`, root.exl:1668; 0x7f9530 `mov edx,0x90`).
3. The getter then branches (MEASURED-static):
   - ICT byte +4 != 0: test the special-content bit.
   - Else IC u16 +0x96 != 0: quest/other check 0xb56830 (or always true for type 0x11).
   - Else ICT byte +5 bit 0 clear: **always unlocked**.
   - Else type 8 / 0xd: special paths.
   - Else: the category bit test of §1.2. The id goes through 0x1896880 (MEASURED-static), which uses the same ranges as the setter. For 1..103 it returns category 2 and index id-1, and the getter's jump table maps category 2 to the dungeon array 0x2940cc6. The bit read is 0x9e6d70; the setter's clear branch is 0x9e6d57 (`not r10b; and`).

`IsContentFinderUnlocked` "any non-zero byte" (0x1892a80) is MEASURED-static. It reads the table at 0x21c8a60, six (category, size) pairs (1,28) (2,18) (3,10) (4,14) (5,3) (6,2): every byte of the six unlocked arrays. The second loop also asks the getter for InstanceContent 51001 and 61001 (table 0x21c8a90).

Local sheet values (named_tables/exd, read with tools/store/exdio.py; MEASURED-static; in-memory offset = exh column offset INFERRED):
- InstanceContent rows 4, 5, 7, 9, 10, 12, 13, 14, 17, 18, 19, 20, 21, 22 all have u16 +0x96 = 0 and type +0x9e = 2.
- InstanceContentType row 2 = `000005fb003d0000`: byte +4 = 0, byte +5 = 0x3d, and packed bool 0 at +5 (exh column type 25) is set.

So for every 2.0 dungeon in scope, the client answers from the dungeon bit array alone. The quest-complete list does not unlock them. INFERRED from the same branch: type 2 rows would read as always unlocked if bit 0 were clear. It is set, which is consistent with the quest scripts that test this predicate.

### 1.4 What the quest scripts expect (timing)

| Quest | Scene | Lines (data/story/scenes/<id>.json) | Consequence |
|---|---|---|---|
| 66515 | 2 (reward) | `ScreenImage UNLOCK_IMAGE_DUNGEON(83)`, `Wait 60`, `LogMessage UNLOCK_ADD_NEW_CONTENT_TO_CF(3702)` all under `p1:IsInstanceContentUnlocked(INSTANCEDUNGEON0 = 13) == false`; `ScreenImage 91` under `IsContentFinderUnlocked() == false` | The bit must still be clear while scene 2 plays. **Send ACS 131 only after the scene-2 return.** If it is sent earlier, the image and log 3702 are suppressed (MEASURED-static script, effect INFERRED) |
| 66406 | 2 (reward) | `ScreenImage 91` (+ Wait 120) under `ret#10 and IsContentFinderUnlocked() == false`; `ScreenImage 88`, `LogMessage 3702`, two SystemTalk lines (開放了「任務搜…」) under `ret#10` | Image 91 appears only if no content bit was set before (finder still locked). Otherwise the same as above |
| 66925 / 66947 | 3 | ScreenImage 186 / 181 + LogMessage 3702, unconditional (gap-unlock-2 STATUS.md per-quest table) | Order is not visible. Keep "after" for consistency |
| 66233 | 1 | `InstanceDungeonOpenDisplay(INSTANCEDUNGEON_W1D2_RE = 7, UNLOCK_IMAGE_DUNGEON = 73)` under `ret#13` | Client-side display only |
| 65781 (MSQ, instance-requires, not in scope) | 5 | `ScreenImage 1098/1097` by `IsContentFinderUnlocked()`, `ScreenImage UNLOCK_IMAGE_DUNGEON_SASTASHA(74)`, `LogMessageContentOpen(INSTANCEDUNGEON0 = 4)` | Evidence for the MSQ variants of §2 (Sastasha has no Quest.InstanceContentUnlock row) |

The rule this gives (INFERRED, best-evidenced): the bit goes out with or after the completion packets of the same quest (UpdateQuest clear, QuestCompleteFlag, rewards; event_flow.py:942-960), never before the reward-scene return. This already holds when the rules emit the unlock after the quest-result (§4.3).

### 1.5 Source data: which quest unlocks which InstanceContent

MEASURED-static, the local Quest sheet column `InstanceContentUnlock` (an InstanceContent row, not a CFC). Recorded in data/original-client/quests/unlocks.json `sets.dungeon-unlock`, role `instance-unlock` (13 rows). The 4 sole quests were re-derived against the sheets by gap-unlock-2 (`pendingEffects[].instanceContentRow`, gap-unlock-2.patch:243-255, 534-546, 889-900; READY.md:9). For the other 9, the lanes record only the CFC id. The InstanceContent rows with the same id exist with type 2 (§1.3), but IC == CFC has to be asserted by the builder from the sheets (§3.1). The bit vectors below assume IC == CFC and are checked there.

| Quest | Name | Lv | IC row | CFC | CFC name | bit -> PlayerSetup byte / mask | Definition lane |
|---|---|---:|---:|---:|---|---|---|
| 66233 | 日影地修練所的邀請 | 19 | 7 | 7 | 魔獸領域日影地修練所 | 6 -> 0xa97 / 0x40 | gap-unlock-1 |
| 66300 | 埋在聖堂中的疑惑 | 32 | 9 | 9 | 古代遺跡喀恩埋沒聖堂 | 8 -> 0xa98 / 0x01 | gap-unlock-1 |
| 66457 | 獻給親愛的戰友 | 35 | 12 | 12 | 流沙迷宮樵鳴洞 | 11 -> 0xa98 / 0x08 | gap-unlock-1 (held: eobj-interact) |
| 66515 | 調查澤梅爾要塞 | 41 | 13 | 13 | 山中戰線澤梅爾要塞 | 12 -> 0xa98 / 0x10 | gap-unlock-2 |
| 66550 | 黃金之谷 | 44 | 5 | 5 | 毒霧洞窟黃金谷 | 4 -> 0xa97 / 0x10 | gap-unlock-1 |
| 66406 | 古神殿的陰影 | 47 | 10 | 10 | 神靈聖域放浪神古神殿 | 9 -> 0xa98 / 0x02 | gap-unlock-2 |
| 66671 | 古堡惡靈 | 50 | 14 | 14 | 邪教駐地無限城古堡 | 13 -> 0xa98 / 0x20 | gap-unlock-1 (held: duty-clear-gate CFC 5; prev 70058) |
| 66744 | 魅惑航路的歌聲 | 50 | 17 | 17 | 領航明燈天狼星燈塔 | 16 -> 0xa99 / 0x01 | gap-unlock-1 (prev 70058) |
| 66751 | 食人莊園 | 50 | 19 | 19 | 惡靈府邸靜語莊園 | 18 -> 0xa99 / 0x04 | gap-data-2 (needs eobj-interact) |
| 66752 | 逝於銅鈴銅山 | 50 | 18 | 18 | 騷亂坑道銅鈴銅山 | 17 -> 0xa99 / 0x02 | gap-unlock-1 (prev 70058) |
| 66925 | 腐朽魔都 | 50 | 22 | 22 | 腐壞遺跡無限城市街古跡 | 21 -> 0xa99 / 0x20 | gap-unlock-2 (prev 70058; also defined by side-shroud: take gap-unlock-2, its FINAL/READY.md:33) |
| 66946 | 挑戰日影地修練所 | 50 | 21 | 21 | 劍鬥領域日影地修練所 | 20 -> 0xa99 / 0x10 | gap-unlock-1 (held: duty-clear-gate CFC 7; prev 70058) |
| 66947 | 再次陷入困境的盟友 | 50 | 20 | 20 | 紛爭要地布雷福洛克斯野營地 | 19 -> 0xa99 / 0x08 | gap-unlock-2 (prev 70058) |

The two lanes use different shapes. gap-unlock-1 writes `unlock.effects[] {kind:"duty-unlock", cfcId}` inside the record (gap-unlock-1.patch:4431-4456, 66233). gap-unlock-2 writes `e27gu2.pendingEffects[] {kind:"instance-content-unlock", instanceContentRow, cfc}`. Registration into playable.json drops the `e27gu1`/`e27gu2` blocks (gap-unlock-1 READY.md:12). The runtime therefore must not read either shape. §3 defines the one field and the table.

Codex alternative: work/codex/takeover2/gap-unlock-2 (proposal.patch, verified.json, verify.py) has the same 4 links (66406->10, 66515->13, 66925->22, 66947->20) and no consumer design. gap-unlock-2 READY.md:5-8 already chose the lane version, and this spec agrees for the data. There is no Codex proposal for the effect itself, and nothing to compare.

### 1.6 Current code (MEASURED-static)

- src/Reimagined.Runs/ClientDuties.cs:34 reads only `duty.unlock.msqQuest.id` into `DutyDef.UnlockQuest`. ClientDuties.cs:16 DutyDef has no InstanceContent row, although the files carry `duty.instanceContentRow` (e.g. cfc-4.json).
- src/Reimagined.OriginalFront/DutyHost.cs:66-70 `Unlocked()` = catalogue duties with `UnlockQuest == 0 || QuestsSeen.Contains(UnlockQuest)`, plus level. QuestsSeen = completed ∪ active (Program.cs:2282-2292). This is the existing INFERRED "MSQ accept unlocks" rule (duty_flow.py:158-162).
- DutyHost exists only with OF_DUTY=1 (Program.cs:249-265). Cleared/unlocked state is in memory only (DutyHost.cs:15).
- Completed quests are persisted in the quest log: RunService.Quests.cs:233, 254, 275 (`log.Completed.Add`). quest-grant (TEST AID, Program.cs:777) completes prerequisites through the same log.
- Quest completion reaches the front as `quest-result`/`quest-update` with `completeFlag` (QuestHost.cs:183-195). It is emitted from Program.cs:776-795 (quest-op), Program.cs:2244 (won quest battle, ctx 0) and the duty-cleared path (QuestHost `updated`).
- Front: event_flow.py:942-960 turns `completeFlag` into QuestCompleteFlag. zone_c.py:266-321 burst_a builds PlayerSetup once per login connection. A zone change does not resend it (travel_flow.py:11, burst_a stage guard zone_c.py:267). No code sends ACS 131 outside a duty clear (duty_director.py:241-245).
- No data file exists for CFC 5, 7, 9, 10, 12, 13 or 14 (data/original-client/duties/ and all e27 lane patches searched). CFC 17-22 exist only as duty2x-a `duties/e27-2x-a/duty-N.json`, which index.json does not read (duty2x-a READY.md:23).

## 2. Switches

Read by both the rules host and the front. The launcher sets the environment. With every value unset, the behaviour is byte-identical to now.

| Switch | Values | Default (code) | Play-Trial.cmd | Play-Original.cmd | Meaning |
|---|---|---|---|---|---|
| `OF_CONTENT_UNLOCK` | `0` / `1` / `login` / `acs` | `0` | `1` | unchanged (unset) | `1`: PlayerSetup bits at login and ACS 131 live after the completing quest (MEASURED-static carrier). `login`: PlayerSetup only; a new unlock shows after relog (fallback if ACS 131 misbehaves live). `acs`: no PlayerSetup patch; ACS 131 live, plus a replay of every unlocked row once per connection after the first FinishZoning (fallback if the 0xa97 copy is wrong live) |
| `OF_CONTENT_UNLOCK_MSQ` | `0` / `scene` / `accept` / `complete` | `0` | `scene` | unchanged | Unlock source for duties that have **no** Quest.InstanceContentUnlock row but whose duty file names an MSQ quest (`duty.unlock.msqQuest`, e.g. CFC 4 <- 65781). `scene` (Trial): the builder resolves the scene that has `LogMessageContentOpen(INSTANCEDUNGEON#)` / `ScreenImage UNLOCK_IMAGE_DUNGEON*` (65781 scene 5) to the step `seq` whose scene plan contains it (`msqRows[].seq`). "Passed" means the quest is completed, or active with its current seq after that seq, so the bit goes out with the UpdateQuest that leaves that step, after the scene played. INFERRED; it keeps 65781's `IsContentFinderUnlocked()==false` branch (image 1098) reachable for a first-duty character. A row whose seq cannot be resolved uses `accept`. `accept`: the quest is active or completed (the existing DutyHost rule, DutyHost.cs:69, INFERRED). It sets the bit before scene 5, so 1097 would show instead of 1098. `complete`: completed only. `0`: no client bits for MSQ duties. The rules side then keeps the old `UnlockQuest`/QuestsSeen test for them (§4.2), so `0` never locks a duty that is reachable today |
| `OF_CONTENT_UNLOCK_UNSERVED` | `0` / `1` | `1` | `1` | unchanged | `1`: send the bit even when the rules have no duty file for the CFC, so the finder lists it like the original. A registration (C2S 330) is then refused by the rules: `unknown-duty` with OF_DUTY=1, `duty-disabled` without it (Program.cs:829). What the client shows after a refused 330 is OPEN (§8 O7). `0`: only bits for catalogue duties |

These are INFERRED where live evidence is missing. The carrier, offsets and index are MEASURED-static. "The finder then lists the duty" and "the scripts show image/log 3702" are INFERRED/OPEN and go on the live checklist (§7). Live3 measured nothing here, so nothing in this capability is MEASURED-live.

## 3. Quest-definition fields and data

### 3.1 Generated table (runtime source): `data/original-client/duties/content-unlocks.json`

Builder `tools/duty_audit/build_content_unlocks.py` and checker `tools/duty_audit/check_content_unlocks.py`. Same convention as tools/story/build_msq.py: read-only sheets at `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd` through tools/story/_msq_schema.py and the pinned `state/test-work/story-schemas` Quest/InstanceContent/ContentFinderCondition yml. The builder writes only `--out`.

```json
{ "schema": "content-unlocks/1", "source": "Quest.InstanceContentUnlock (TC sheet) ; InstanceContent -> ContentFinderCondition.Content",
  "exeLayout": {"carrier": "ActorControlSelf 522 cat 131 {p1 InstanceContent row, p2 1}", "playerSetup": {"dungeon": [2711, 18], "raid": [2683, 28], "guildhest": [2729, 10], "trial": [2739, 14]}},
  "rows": [ {"questId": 66406, "questName": "古神殿的陰影", "instanceContent": 10, "cfc": 10, "cfcName": "神靈聖域放浪神古神殿",
             "category": "dungeon", "bit": 9, "contentType": 2, "source": "quest-complete", "label": "MEASURED"} , ... ],
  "msqRows": [ {"questId": 65781, "instanceContent": 4, "cfc": 4, "category": "dungeon", "bit": 3,
                "source": "msq", "scene": 5, "seq": null, "label": "INFERRED", "from": "data/original-client/duties/cfc-4.json duty.unlock.msqQuest + duty.instanceContentRow"} ] }
```

(`exeLayout` offsets are decimal: 2711 = 0xa97, 2683 = 0xa7b, 2729 = 0xaa9, 2739 = 0xab3.)

`rows` holds every Quest row with a non-zero InstanceContentUnlock in the 2.0 set (the 13 of §1.5) or the whole sheet. The whole sheet is harmless, because only completed quests count. Names are verbatim from the TC sheets. Retired variants (66060, 66211, 66572, 66672, 66718) are excluded (capabilities.json:71).

`msqRows` holds every duty file (index.json plus the registered e27 duty folders) with `duty.unlock.msqQuest`. `scene` is filled from data/story/scenes/<q>.json when exactly one scene of the quest has `LogMessageContentOpen` / `UNLOCK_IMAGE_DUNGEON*` naming that INSTANCEDUNGEON define. Otherwise `scene` is null.

Checker assertions (errors):
- (a) IC row == the sheet value for every row, and `cfc` == the CFC whose Content links to that IC.
- (b) `category`/`bit` follow the §1.2 ranges, and an id outside every range is an error.
- (c) the InstanceContentType of each row has packed-bool +5 bit 0 set; if clear, the warning says "client treats as always unlocked".
- (d) gap-unlock-1 `unlock.effects[].cfcId` and gap-unlock-2 `pendingEffects[].instanceContentRow` agree with the table for every quest they define.
- (e) no retired quest.
- (f) any registered playable record with `instanceContentUnlock` agrees.

### 3.2 Per-quest field (data only, cross-check)

When a lane record is copied into playable.json, write the top-level `"instanceContentUnlock": <IC row>` (int, the sheet column verbatim; absent = none). Map it from gap-unlock-1 `unlock.effects[kind=duty-unlock].cfcId` through the table (CFC -> IC), and from gap-unlock-2 `e27gu2.pendingEffects[kind=instance-content-unlock].instanceContentRow`.

ClientQuests.cs QuestDef gets `public int InstanceContentUnlock { get; init; }` (default 0; old files load unchanged). It is used only by the self-test and checker (f). The **runtime reads only the table (3.1)**. Reason: a quest completed by quest-grant, or one defined in a lane folder that is not registered, still unlocks its duty in the original, and one source avoids drift.

### 3.3 Duty files

ClientDuties.cs: DutyDef gets `int InstanceContentRow` from `duty.instanceContentRow` (0 when absent). Nothing else changes.

## 4. Rules-host protocol additions

### 4.1 Messages (JSON lines, same link as travel-sync / store-sync)

| Direction | Message | When |
|---|---|---|
| front -> rules | `{"type":"content-sync"}` | burst_a, before PlayerSetup, when `OF_CONTENT_UNLOCK` is `1` or `login` (and on the `acs` replay) |
| rules -> front | `{"type":"content-state","mode":"1","msq":"accept","unlocked":[{"ic":10,"cfc":10,"category":"dungeon","bit":9,"questId":66406,"source":"quest-complete","served":false}, ...]}` | answer to content-sync. With the switch off: `{"type":"content-state","mode":"0","unlocked":[]}`, so the front's login wait ends at once (same pattern as TravelHost.NotAttached) |
| rules -> front | `{"type":"content-unlock","ic":13,"cfc":13,"category":"dungeon","bit":12,"questId":66515,"source":"quest-complete","served":false}` | pushed after the message that made the derived set grow (§4.3). Never sent with the switch off |

`served` = a DutyDef exists for that CFC in the loaded catalogue (false when OF_DUTY is unset). With `OF_CONTENT_UNLOCK_UNSERVED=0`, rows with `served:false` are left out of both messages.

### 4.2 Code

- New `src/Reimagined.Runs/ContentUnlocks.cs` (pure, no IO except Load; Duty.Checks can compile it like ClientDuties.cs):
  - `record ContentUnlockRow(int QuestId, int Ic, int Cfc, string Category, int Bit, string Source, int? Scene)`.
  - `static ContentUnlocks Load(string path)`.
  - `IReadOnlyList<ContentUnlockRow> Derive(IReadOnlyCollection<int> completed, IReadOnlyCollection<int> active, string msqMode, Func<int,int,bool>? passedScene)`:
    - `rows` where QuestId ∈ completed.
    - Plus `msqRows` by mode: accept = completed ∪ active; complete = completed; scene = completed, or active with current seq after the row's `seq` (passedScene; fallback accept when `seq` is null).
    - Distinct by Ic, ordered by Ic.
  - `static (string Category, int Bit)? Index(int ic)` implements the §1.2 table exactly (ranges from 0x1892bb0).
- `Program.cs` (Bridge):
  - Field `ContentUnlocks? contentUnlocks` loaded when `OF_CONTENT_UNLOCK` != 0 and the file exists. A missing file gives a Say line and acts as off.
  - Field `HashSet<int> contentSent` (IC rows the front already has in this session).
  - `case "content-sync"`: derive from `runs.GetQuestSnapshot(Op("content-sync"))` (Completed + Active; the same call as DutyWho, Program.cs:2289), emit content-state, set contentSent = derived.
  - `void ContentPush()`: derive again, and for every IC not in contentSent, Emit content-unlock and add it.
  - Call ContentPush right after the `Emit(questAnswer)` of the quest-op / quest-grant block (Program.cs:778-780), after the QB result loop (Program.cs:2244), and after the duty-cleared quest update.
  - It is a no-op when contentUnlocks is null.
- `DutyHost.Unlocked()` (only when contentUnlocks != null, through a new optional `Func<IReadOnlyCollection<int>>? ContentUnlocked` that returns the derived IC set). A duty is unlocked iff level passes and one of these holds:
  - (a) `InstanceContentRow ∈ ContentUnlocked()`, or
  - (b) no content-unlock row or msq row targets its IC and `UnlockQuest == 0` (the old lenient case), or
  - (c) `UnlockQuest != 0 && QuestsSeen.Contains(UnlockQuest)` (the old MSQ rule, DutyHost.cs:69). This is kept in every MSQ mode, so the rules never lock a duty that is reachable today; the MSQ mode only decides when the client bit goes out.

  With ContentUnlocked null, the old expression is used unchanged, byte-identical for Duty.Checks.
- Persistence: none new. The set is derived from the persisted quest log (RunService.Quests.cs:233/254/275), so a reload, relog or quest-grant gives the same result. careers.json gets no new field.

### 4.3 State machine (rules, per session)

```
          content-sync                      quest-op/QB/duty -> quest-result(completeFlag) | accept (msq mode)
 [idle] ------------------> [synced: sent = D0] ----------------------------------------------> recompute D1
                                  ^                                                            |
                                  |      for ic in D1 - sent: Emit content-unlock(ic); sent += ic
                                  +------------------------------------------------------------+
 disconnect / new login: sent is rebuilt by the next content-sync (the client's PlayerSetup is authoritative per connection)
 abandon of an msq-accept quest: D shrinks; nothing is sent (no ACS 131 p2=0 in this capability: the original never re-locks; INFERRED). The next login drops the bit.
```

The order is guaranteed by the single outbox (Program.cs:646-652). content-unlock always follows the quest-result that caused it.

## 5. Front (work/original-client-run)

- `travel_packets.py` (next to PS_* at :89-105): constants `PS_CONTENT_SPECIAL = 0xa7a`, `PS_CONTENT_UNLOCKED = {'raid': (0xa7b, 28, 30001), 'dungeon': (0xa97, 18, 1), 'guildhest': (0xaa9, 10, 10001), 'trial': (0xab3, 14, 20001), 'cc': (0xac1, 3, 40001), 'frontline': (0xac4, 2, 50001)}`, `PS_CONTENT_COMPLETED` (0xac6/0xae2/0xaf4/0xafe), `content_index(ic) -> (category, bit) | None` (same ranges as the exe), `ps_set_content(buf, ic, on=True)` (refuses an out-of-range id, LSB-first), `p_unlock_instance_content(ic, on=True) = p_acs(131, ic, 1 if on else 0)`.
- `bridge_front.py` LINK: `self.content = None; self.content_ev`, `request_content(timeout=10)` like request_travel (:332-339), and a `'content-state'` branch next to the travel-state branch (:441). `r_content_unlock(m)` handler, plus a dedupe set `content_sent` per connection.
- `zone_c.py` burst_a (:306-321): when the mode is `1` or `login` and the bridge is on, call `cs = bf.LINK.request_content(10)` before PlayerSetup, then `tp.ps_set_content(b, row['ic'])` for each row, and log `CONTENT login unlock bits: ic [...] bytes 0xa97=<hex>`. This runs after the mount/store patches and touches only 0xa7a..0xac5.
- Live unlock: `r_content_unlock(m)` sends one ActorControlSelf `p_unlock_instance_content(m['ic'])` when the mode is `1` or `acs` and the IC is not in content_sent, and logs `CONTENT ACS 131 ic %d cfc %d quest %d (after quest-result)`. Under `login` it only logs `CONTENT unlock %d recorded; client sees it after relog`. Under `acs`: on the first FinishZoning (CT 201) of a connection, send content-sync, then one ACS 131 per row not yet sent.
- Order guard (INFERRED requirement, §1.4): if an event session of `m['questId']` is still open in evflow (the reward scene not returned), hold the ACS 131 until that session's EventFinish. Normally it is already finished, because the rules complete only on the return (event_flow.py:942-960).
- With `OF_CONTENT_UNLOCK` unset: no request, no handler output, PlayerSetup unchanged. A test asserts this (§6).

## 6. Offline tests to write (ephemeral loopback ports, temp save dirs, no game)

Python `work/original-client-run/test_content_unlock.py` (picked up by run-suites glob):
1. **Index vectors (exe ranges):**
   - ic 10 -> byte 0xa98 mask 0x02; 13 -> 0xa98/0x10; 20 -> 0xa99/0x08; 22 -> 0xa99/0x20; 5 -> 0xa97/0x10; 4 -> 0xa97/0x08.
   - 30001 -> 0xa7b/0x01; 10001 -> 0xaa9/0x01; 20001 -> 0xab3/0x01; 40001 -> 0xac1/0x01; 50001 -> 0xac4/0x01.
   - Refused, buffer unchanged: 0, 104, 10015, 15001, 35001, 50007.
2. **ACS bytes:** `p_unlock_instance_content(10)` == bytes.fromhex('830000000a00000001000000' + '00'*20), 32 B, opcode 522.
3. **Identity off:** with OF_CONTENT_UNLOCK unset, a fake-LINK burst_a gives a PlayerSetup and send list byte-identical to the module-absent run, and `content-sync` is never sent (pattern of test_e17_flight.py:138-157).
4. **Login patch:** content-state with ic [10, 13] -> PlayerSetup differs from the off run only at 0xa98 (0x12). All other 2847 bytes are equal.
5. **Order:** replay quest-result {questId 66406, cleared, completeFlag, reward} then content-unlock {ic 10}. The sent list ends `..., UpdateQuest(clear), QuestCompleteFlag(66406), ..., ActorControlSelf(cat 131, 10, 1)`, and ACS 131 never comes before QuestCompleteFlag.
6. **Dedupe:** two content-unlock {ic 10} -> one ACS 131.
7. **Modes:**
   - `login`: no live ACS 131.
   - `acs`: no PlayerSetup patch; after a fake CT 201 exactly one ACS 131 per state row, and none on a second CT 201.
   - `0`: nothing.
8. **Open-session hold:** content-unlock while the evflow session of that quest is open -> ACS 131 is sent only after that session's EventFinish.

.NET:
- `tests/Reimagined.Duty.Checks` (compile ContentUnlocks.cs):
  1. Load a fixture table (13 rows of §1.5). `Index(ic)` equals the Python vectors.
  2. Derive: Completed {66406} -> [10]. Active-only {66406} -> [] (completion only). msq accept: Active {65781} -> [4]; complete -> []; 0 -> []. msq scene with fixture row seq 2: Active {65781 at seq 1} -> []; at seq 3 -> [4]; seq null -> same as accept.
  3. DutyHost with ContentUnlocked: a CFC 17 fixture DutyDef (IC 17) is locked before 66744 completes and unlocked after. With ContentUnlocked null, every existing Duty.Checks result is unchanged.
- OriginalFront SelfTest group "E28 content-unlock" (OF_CONTENT_UNLOCK=1, temp state dir, fixture table):
  4. content-sync on a fresh career -> `unlocked: []`.
  5. quest-grant 66515 (OF_QUEST_TEST_AID=1) -> exactly one content-unlock {ic 13, cfc 13, bit 12, category dungeon, served false}, after the quest-result line.
  6. A second content-sync -> state contains 13, with no new push.
  7. Save, recreate the bridge on the same temp dir, content-sync -> still 13 (persistence via the quest log only).
  8. OF_CONTENT_UNLOCK unset -> content-state mode "0", and no content-unlock line in the whole replay.
- Data: `tools/duty_audit/check_content_unlocks.py` (§3.1 a-f) on the generated table. It runs in the fast tier only when the sheets are present (skip with a reason otherwise, like duty2x-a).
- No spawn source changes, so tools/job_audit/check_enemy_names.py is not needed for this capability. Run the fast tier: `sh work/e14/run-suites.sh work/e28/w-<stage> fast`.

## 7. Live checklist lines (the implementer appends these to work/e28/live-checklist.md)

- `duty-unlock-effect` INFERRED: after completing 66515 (or questgrant 66406), check the reward scene shows ScreenImage 83/88 and the log 「任務搜尋器的「通常任務」中增加了新的任務。」, then that 山中戰線澤梅爾要塞 / 神靈聖域放浪神古神殿 is listed in the Duty Finder. If the scene skips the image, ACS 131 arrived too early. If the duty is listed only after relog, set `OF_CONTENT_UNLOCK=login` to confirm PlayerSetup and report ACS 131. If it is listed in neither case, use `OF_CONTENT_UNLOCK=acs`.
- `duty-unlock-effect` INFERRED: after relog, the same duty is still listed, and the front log shows `CONTENT login unlock bits ... 0xa98=12`. If it is not listed, set `OF_CONTENT_UNLOCK=acs` (login replay through ACS 131).
- `duty-unlock-effect` INFERRED (cross-check for login-unlock-state): with any content bit set (e.g. `OF_CONTENT_UNLOCK_MSQ=scene` and 65781 past scene 5), does the main-menu Duty Finder still say 「無法使用該指令」? The exe says IsContentFinderUnlocked = "any content bit set" (0x1892a80), but the main-command gate itself is not traced. Alternative: `OF_CONTENT_UNLOCK_MSQ=0`.
- `duty-unlock-effect` INFERRED: on a new character at 65781 scene 5 (`OF_CONTENT_UNLOCK_MSQ=scene`), check which image shows: 1098 means the finder was still locked (expected), 1097 means a bit was set too early. Then check that 天然要害沙斯塔夏溶洞 is listed after that step. Alternative: `OF_CONTENT_UNLOCK_MSQ=accept`.
- `duty-unlock-effect` INFERRED: a listed duty without rules data (CFC 10 / 13 / 5 / 7 / 9) -> registering it must give a refusal line, not a stuck finder. If the finder hangs, set `OF_CONTENT_UNLOCK_UNSERVED=0`.

## 8. OPEN items

- O1: does the client accept ACS 131 at runtime as the static path says (Duty Finder list refresh, no message)? Live only.
- O2: is the main-menu Duty Finder lock (live3.md:119, defect 2) the same predicate 0xa2a3c0? The callers 0xcda9d0 and 0xce9cd1 test a2a3c0 with masks -3 / r15-5. On failure 0xcda9d0 uses 0x5b (= the scripts' SCREENIMAGE1 91) and then calls 0xa4ce10(0x293fc10, 0x86). The getter passes the same object 0x293fc10 to 0xa4c310, the unlock-link test (zone_c.py:155-157). So 0x86 = 134 is more likely an UnlockLink id than a LogMessage row (INFERRED). TC MainCommand row 33 任務搜尋器 has no column with value 134 (MEASURED-static: Icon 46, others 5/2/23/1). Owned by login-unlock-state: test UnlockLink 134 there. This capability only provides the content bits.
- O3: the MSQ source for duties without InstanceContentUnlock (Sastasha 4, etc.): accept versus the scene-5 moment (65781). The variant switch covers both, but neither is measured.
- O4: IC == CFC for the 9 gap-unlock-1/gap-data-2 rows has to be asserted by the builder from the sheets (§3.1 a). It is measured for the 4 sole quests.
- O5: completed-content bits (0xae2, ACS 130) for the duty-clear gate of 66671 / 66946 are out of scope here. DutyHost.Cleared is not persisted (DutyHost.cs:15).
- O7: what the client shows after the rules refuse a C2S 330 for a listed duty without rules data (no S2C answer is specified in duty_finder.py). Live only.
- O6: whether the reward scenes of 66925 / 66947 are scene 3 or 4 (gap-unlock-2 STATUS.md) is a hand-in question for those quests, not for the unlock.

## 9. Quests this unblocks (2.0) and what each still needs

"Unlock recorded" = the quest completes and the duty becomes unlocked (rules set + client bit). "Duty enterable" is the separate `instance-duty` capability with a duty file. Data comes from FINAL patches only (READY.md exists for both lanes).

| Quest | Definition (FINAL) | Unlock recorded after this capability | Still needs to be normally reachable | Duty enterable |
|---|---|---|---|---|
| 66406 古神殿的陰影 | gap-unlock-2/FINAL/gap-unlock-2.patch -> e27-gap-unlock-2/66406.json | yes | registration (owner decision WAVE3 5.1, now covered by this capability) | no file for CFC 10 |
| 66515 調查澤梅爾要塞 | gap-unlock-2 | yes | registration | no file for CFC 13 |
| 66925 腐朽魔都 | gap-unlock-2 (not side-shroud) | yes | prerequisite 70058 playable or questgrant | duty2x-a duty-22 (not in index.json) |
| 66947 再次陷入困境的盟友 | gap-unlock-2 | yes | prerequisite 70058 | duty2x-a duty-20 (not in index.json) |
| 66300 埋在聖堂中的疑惑 | gap-unlock-1/FINAL/gap-unlock-1.patch -> e27-gap-unlock-1/66300.json | yes | registration | no file for CFC 9 |
| 66550 黃金之谷 | gap-unlock-1 | yes | registration | no file for CFC 5 |
| 66233 日影地修練所的邀請 | gap-unlock-1 | yes | prerequisite 66110 (not listed; questgrant) | no file for CFC 7 |
| 66744 魅惑航路的歌聲 | gap-unlock-1 | yes | prerequisite 70058 | duty2x-a duty-17 |
| 66752 逝於銅鈴銅山 | gap-unlock-1 | yes | prerequisite 70058 | duty2x-a duty-18 |
| 66457 獻給親愛的戰友 | gap-unlock-1 (held) | yes, once completable | eobj-interact (OF_QUEST_EOBJ), order-dp OPEN | no file for CFC 12 |
| 66751 食人莊園 | gap-data-2 | yes, once completable | eobj-interact (receiver EObj 2003023) | duty2x-a duty-19 |
| 66671 古堡惡靈 | gap-unlock-1 (held) | yes, once completable | duty-clear gate CFC 5, prerequisite 70058 | no file for CFC 14 |
| 66946 挑戰日影地修練所 | gap-unlock-1 (held) | yes, once completable | duty-clear gate CFC 7, prerequisite 70058 | duty2x-a duty-21 |

Count: the 4 sole quests leave `duty-unlock-effect` closed. 66406 and 66515 become normally playable once registered. 66925 and 66947 additionally need 70058. 5 gap-unlock-1 quests get their missing effect, and 4 more get it once their other capability lands. With `OF_CONTENT_UNLOCK_MSQ=scene` (Trial), the MSQ dungeons named by duty files (CFC 4 and the other index.json duties) also get client bits. That serves the instance-duty quests (60, plan.md:23) and is INFERRED.

## 10. Reproducer for the exe reads (read-only)

`PYTHONIOENCODING=utf-8 work/original-client-study/venv/Scripts/python.exe -B -c "import sys; sys.path.insert(0,'work/lane-instance-wire'); from _w import *; [print(dfunc(a,n)) for a,n in ((0xa7d52c,0x60),(0x1892bb0,0x190),(0x18930a0,0x160),(0x9e6d30,0x30),(0x1892d60,0x320),(0x1892a80,0x100),(0xa2a3c0,0x50),(0xb84e40,0x90),(0xb85210,0x60),(0xb69fc0,0xf8),(0xa73d80,0xa0),(0xa7ab4f,0x20))]"` from the repo root. For the PlayerSetup copy map, scan the function containing 0x9df566 (func_of -> 0x9ddf90..0x9e1f7c) for `movzx eax, byte ptr [rdi + X]` / `mov byte ptr [rsi + Y], al` pairs.

Sheet bytes: tools/store/exdio.py `Exh('InstanceContent')` / `Exh('InstanceContentType')` over the TC named_tables export. Sheet ids: root.exl:1662 (InstanceContent,143) and root.exl:1668 (InstanceContentType,144).
