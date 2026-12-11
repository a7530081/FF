# Job gauge wire format, TC 7.3 client (lane-gauges, offline static analysis)

Scope: how the owner's TC 7.3 client (exe copy `work/original-client-study/ffxiv_dx11.exe`, byte-identical to `work/original-client-run/game/ffxiv_dx11.exe`) receives, stores, ticks, gates and displays job gauge data, for every ClassJob that has a gauge. Static analysis only (capstone over the read-only exe copy). Nothing here was observed in a running client; every live claim is for `verify-plan.md`.

Tags: **MEASURED-STATIC** = read from this exe (RVA given). **REF** = aers/FFXIVClientStructs `296b9cb` (bundled in `work/world-evidence-pack/v2/research_completion/combat_stats/repositories/aers__FFXIVClientStructs/source/FFXIVClientStructs/FFXIV/Client/Game/Gauge/JobGauges.cs`, `.../Client/UI/AddonJobHud*.cs`, MIT). It is newer than this exe (it has a BeastmasterGauge; this exe's switch stops at ClassJob 42), so a measured reader wins on conflict. **INFERRED** = our reading of measured code. **UNKNOWN** = not found. **TC** = local TC sheets (read-only).

Scripts (re-runnable, `work/original-client-study/venv/Scripts/python.exe -I -B work/lane-gauges/<script>`): `s2_table.py` (switch), `s3_vfdump.py`, `s4_traits.py`, `s6_mgrrefs.py`, `s7_fillers.py`, `s10_track.py`, `s11_helpers.py`, `s12_tick.py`, `s13_costsw.py`, `s15_costcases.py`, `s16_costjoin.py`, `s19_gates.py`, `s20_manual.py`, `s21_addonnames.py`, `s22_dirty.py`, `s23_dirtycallers.py`, `s25_costflow.py`, then `build_docs.py` (writes this file, `gauge_wire.json`, `stages.json`). Disassembly is in `dumps/`.

## 1. Wire path (MEASURED-STATIC)

| step | where | what |
|---|---|---|
| opcode | zone dispatcher B case `0x17c482d` | **ActorGauge, opcode 987 (0x3DB)**, payload 16 bytes (recorder `0x808a40` logs size 0x10). The segment's source actor id is not used. Skipped while byte `0x290e5a3` bit 2 is set (INFERRED: replay playback). REF FFXIVOpcodes Ipcs_tw.cs / machina TraditionalChinese.txt agree on 0x3DB. |
| handler | `0x8b4bd0` (`JobGaugeManager::Set`, manager singleton at `0x290de00`, size 0x60) | `mgr+0x00` CurrentGauge pointer, `mgr+0x08` the gauge object (vtable at +0, data from +8), `mgr+0x58` ClassJobId. If a gauge exists and `payload[0] == mgr+0x58`: gauge `vf[3]` (update copy). Otherwise `0x8b4e00`: destroy the old gauge, set `mgr+0x58 = payload[0]`, build the gauge class for that ClassJob (jump table `0x8b4ff0`, index ClassJob-1, 42 entries), call `vf[1]` (create copy) and `vf[9]` (register traits/statuses/actions). |
| payload | every `vf[1]`/`vf[3]` | **byte 0 = ClassJob id**; byte 1 never read; **payload[2+k] -> gauge[8+k]**, i.e. payload offset = gauge field offset - 6. How many bytes are copied depends on the class (section 5); bytes after the copied range are ignored. |
| ClassJobs without a gauge class | `0x8b4ff0` entries 8..18 (DoH/DoL) and 36 (BLU) jump to `0x8b4fbc` | nothing is built; the HUD never opens. |
| shared gauge classes | `0x8b4ff0` | GLA 1 + PLD 19, PGL 2 + MNK 20, MRD 3 + WAR 21, LNC 4 + DRG 22, ARC 5 + BRD 23, CNJ 6 + WHM 24, THM 7 + BLM 25, ACN 26 + SMN 27, ROG 29 + NIN 30 share one class (same vtable). SCH 28 has its own class. A class -> job change still needs a new ActorGauge with the job's id (the HUD compares exact ids, below). |
| per-frame tick | `vf[2]`, called from `0x860cff` through wrapper `0x8b4ac0` | Counts u16 timers down by `Framework.FrameDeltaTimeMSInt(+0x16d8) * trunc(GameSpeedMultiplier(+0x17b8)*100)/100`, clamped at 0. Exceptions: WHM `0x8ad370` counts the lily timer (+0xa) **up**, only in combat (`LocalPlayer+0x1d4` bit 2), only with trait 196 and fewer than 3 lilies, capped at ActionParam row 69 (TC 200/100 -> 20 s PvE); SGE `0x8b2c00` likewise uses a trait and an ActionParam row (count-up INFERRED by the same shape). The tick never changes stacks or counters: only a new ActorGauge does. |
| ActorControl hook | `vf[4]` via `0x8b4c70` from ActorControl `0xa81126` | Only MNK `0x8ac8c0` (param 0x600), BRD `0x8ad170` (0x5ee), DNC `0x8b2100` (0x5f8) react: they call a JobHud UI routine (`0xe4e980/0xe4e940/0xe4e960`, INFERRED: a HUD effect). Every other class returns false. No ActorControl writes gauge fields. |
| status hook | `vf[5]` via wrapper `0x8b4ae0` from the StatusManager (`0x8617c3`) | Only MCH `0x8b0020`: Status 2688 (TC 過熱) -> `gauge+8 = duration * const` (u16). MCH `vf[3]` keeps +8 on update, so **the MCH overheat timer comes from the status, not from the packet**. |
| action-step query | `vf[6]` | PLD `0x8ac270`: Actions 25748/25749/25750 (TC 信念之劍/真理之劍/英勇之劍) highlighted when `gauge+0xc == 1/2/3`; DRK `0x8b0380`: 36928/36929/36930 (血紅亂/報應/戮山) when `gauge+0x10 == 0/1/2`; GNB `0x8b22d0`, AST `0x8b0920`, SAM `0x8b0ee0`, VPR `0x8b3740` similar (ids in the dumps). **The server must drive these step bytes or the hotbar combo glow is wrong.** |
| client-written fields | `0x85ad5c`, `0x85ccab` (ClassJob 29/30) | the client itself writes NIN `gauge+0xc` (mudra state) and `vf[1]` clears it. |

Without any ActorGauge the manager stays empty and no gauge HUD opens (MEASURED: `0x8b4e00` is the only writer of `mgr+0x58`; its only caller `0x8b4bd0` is reached from the packet case and the replay player `0x80af70`).

## 2. HUD opening and the addons (MEASURED-STATIC unless noted)

- `0xef9bf0` (from HUD update `0xe2e934`) opens the gauge when: the controller is enabled (agent +0x58 byte +0x18, created enabled at `0xe2ca46`), the agent is active, no gauge addon is already open, the gate **`0xef37c0(ClassJob)`** passes and **`mgr+0x58 == the local character's ClassJob`** (`0xef4520 -> 0x859f50`: CharacterData +0x2a, or 0 while TransformationId +0x24 is set).
- `0xef37c0` allows **GLA 1, PGL 2, MRD 3, THM 7 and every job 19..42 except ROG 29 and BLU 36**. LNC 4, ARC 5, CNJ 6 and ROG 29 have a gauge object (the server may send it) but **no HUD**. It also refuses while `0x5d4580(0x290d328)` or `0xdae70` is true (INFERRED: UI-hidden / cutscene states). No level, trait or quest is read here.
- Addon id passed to `0xe5720`: GLA 0x22a, PGL 0x22b, MRD 0x22c, THM 0x22d; ClassJob 19..28 -> id + 0x21b (PLD 0x22e .. SCH 0x237); 30..36 -> + 0x21a (NIN 0x238 .. RDM 0x23d); 37..42 -> + 0x219 (GNB 0x23e .. PCT 0x243). **Base classes get their own id**, so a GLA and a PLD are distinct HUD instances.
- Addon names per id are INFERRED from the order of `JobHud*` string references at `0x103439..0x104b67` (one group per id, 26 groups): GLA `JobHudPLD0`; PGL `JobHudMNK1`+`JobHudMNK0`; MRD `JobHudWAR0`; THM `JobHudBLM0`; PLD `JobHudPLD0`; MNK `MNK1`+`MNK0`; WAR `WAR0`; DRG `DRG0`; BRD `BRD0`; WHM `WHM0`; BLM `BLM0`+`BLM1`; ACN `SMN1`+`SMN0`; SMN `SMN1`+`SMN0`; SCH `ACN0`+`SCH0`; NIN `NIN1v70`+`NIN0`; MCH `MCH0`; DRK `DRK0`+`DRK1`; AST `AST0`; SAM `SAM1`+`SAM0`; RDM `RDM0`; GNB `GNB0`; DNC `DNC0`+`DNC1`; RPR `RRP0`+`RRP1`; SGE `GFF0`+`GFF1`; VPR `RDB0`+`RDB1`; PCT `RPM0`+`RPM1`. TC `Hud` rows name the gauges (e.g. 46 元素量譜, 103 星極量譜, 40 忠義量譜, 42 獸魂量譜, 45 百合花莖量譜).
- Data path: one filler per gauge class writes a number array through `0x605130(array, index, value)` every UI update (fillers `0xe7e870..0xe80a70`, listed per class in section 5 with every index and its source). Each filler first checks `mgr+0x58` against its ClassJob ids. Filler `0xe7f7b0` accepts **ACN 26 and SCH 28** and reads SCH-layout offsets (+8 Aetherflow, +9 Fairy, +0xa Seraph timer); for ACN that object is the SMN class, and the ACN HUD group (`SMN1`, `SMN0`) does not include `ACN0`, so its ACN output is probably unused: **UNRESOLVED, check live**.
- First-unlock notices: TC `JobHudManual` (81 rows: Column0 id, Column5 kind 1 Action / 2 Trait / 3 unknown, Column2 Guide row, Column3 Hud row) and `JobHudManualPriority` (26 rows, per HUD). Example row 39: Action 141 火焰 Lv2 -> Hud 46 元素量譜, Guide 52. These are the TC trigger list used as the backbone of `stages.json`. The notice is hidden by `--tutorial-seen 1` in `zone_c.py`. Kind 3 ids (125, 166, 193, 199, 205, 209) are UNKNOWN.

## 3. What the client decides by itself (MEASURED-STATIC)

The HUD fillers call small gauge helpers. Four kinds of gate occur; all are evaluated on the client from state the server has already sent:

| gate | query | evaluated by | server must provide |
|---|---|---|---|
| trait unlocked | `0x9e61d0(PlayerState 0x2940648, traitId)`, cache map +0x8b0 (filled by `vf[9]` -> `0x9e5b00`) | `0x9e7f60`: Trait row +0xf (ClassJobCategory) must be non-zero and include the **current** ClassJob (PlayerState +0x7e); class level (`0x9e7690`) >= Trait.Level (+0x10); then Trait.Quest (+4): 0 passes, < 0x10000 tests unlock bit array `0x2959a3c`, otherwise `0xc6c500` (quest completion). | the class level (UpdateClassInfo 126) **and the completed-quest list** when Trait.Quest != 0. Traits 276 龍血精通 and 496 抽卡效果提高II have ClassJobCategory 0 in this TC build, so they are never unlocked. |
| action available | `0x9e6360(actionId)`, cache map +0x8a0 (filled by `vf[9]` -> `0x9e5fd0`) | `0x8a0920(ActionManager 0x2722d30, type 1, id)`: `0x8aac70` UnlockLink (Action +4): 0 passes, else `UIState 0x293fc10 -> 0xa4c340`; ClassJobCategory includes the class; level >= Action.ClassJobLevel (+0x27). | level and the unlock link / quest state (e.g. 3542 盾陣 UnlockLink 66592). |
| status present | `0x9e6310(statusId)`, map +0x890 (filled by `vf[9]` -> `0x9e5d60`) and `0x861320` StatusManager.HasStatus | INFERRED: refreshed from the local player's status list | the status on the player (StatusEffectList / effect results). E.g. PLD stance gem = Status 79 鋼鐵信念, WAR = 91 守護, DRK = 743 深惡痛絕, GNB = 1833 王家之盾. For THM/BLM the status list (3212.. 星極火 etc.) is registered only on the IsPvP (`0x9c7580`) branch; GLA/PLD register theirs on the PvE branch (`0x8ac2ed`). |
| constant / ActionParam | `0x7f2de0(row)` | ActionParam (TC) PvE/PvP value x100 ms | nothing (timer maxima: row 27 = 30 s Enochian/Polyglot, row 69 = 20 s lily, others listed in the dumps). |

**Cache invalidation (batching):** both caches are recomputed when `PlayerState+0x8c0/+0x8c1` are set to 1. The writers are the level setter `0x9e7810` (callers: UpdateClassInfo handler `0xa724f0`, `0xa72f20` (unidentified), ActorControl 10 LevelUpEffect at `0xa7431a`, `0x18957ea`, `0x1898ba3`), the synced-level setter `0x9e2890` and two stand-alone setters `0x9e64d0`/`0x9e6da0` (no direct callers: INFERRED vtable / quest-completion paths). So **a level change through UpdateClassInfo re-evaluates trait and action gates in-session**; a class change additionally needs the actor's ClassJob (CharacterData +0x2a) to change, which no analysed packet writes (ActorControl 5 only plays effect 0x75): **UNKNOWN**, see verify-plan.

## 4. Client rules that read the gauge (the "effects must correspond" side)

| function | what (MEASURED-STATIC) |
|---|---|
| `0x8966a0` MP/cost | THM/BLM magic: fire aspect cost 0 when `gauge+0xa < 0` (Umbral Ice), x2 when `> 0` and `gauge+0xb == 0` (no hearts); ice aspect cost 0 when element != 0. Fire III (152) costs 0 with Status 165. |
| `0x895180` cast time | fire halved at `gauge+0xa == -3`, ice halved at `+3`; Fire III 0 s with Status 165. |
| `0x89ba60` primary resource check, switch on Action.PrimaryCostType (+0x2b) | flow-followed (`s25_costflow.py`): type 22 (WAR 原初之魂 etc.) and 41 (PLD 盾陣 etc.): `gauge+8 >= cost`; 23 (BLM 穢濁/異言): `gauge+0xc` Polyglot; 57/56 (WHM 安慰之心/狂喜之心, 苦難之心): `gauge+0xc` lilies / `+0xd` blood lily; 98 (耀星): `gauge+0xd` Astral Soul bits. Failure returns 0x23c (572). Other types: `costcases.json` from a case-slice heuristic, **UNVERIFIED** (known misattributions). |
| `0x89d640` secondary check, switch on Action.SecondaryCostType (+0x2c) | 11 (穢濁/異言): element byte then Polyglot; 48 (冰寒/超暴雪/靈極魂): element byte compared (polarity UNRESOLVED); 49 (魔泉/火光/超火焰/絕望) and 63 go to the default case `0x89f20b`: no gauge check there. |
| `0x8a2fe0`, `0x898e80`, `0x8a4450`, `0x8c29bb`, `0xefa1bd` | further ClassJob-specific gauge comparisons (GNB, RPR, MCH, SAM, ... immediates in `mgr_refs.json`); not decoded (INFERRED: action-usability/replacement and hotbar display). |
| `0x89cffc` | Thunder-family actions need Status 3870 雲砧 (PrimaryCostType 10, value = Status row). The same cost type gates many procs; `stages.json` lists them per job. |

So for every job: if the server's rules grant a gauge resource but the ActorGauge does not carry it, the client refuses the spender itself (572), and if the server omits a proc status the client refuses the proc action. The gauge bytes and statuses are not cosmetic.


## 5. Per-gauge-class field tables (generated by build_docs.py)

Payload offset = gauge offset - 6 (MEASURED: every vf[1]/vf[3] copies payload[2+k] to gauge[8+k]). Payload byte 0 = ClassJob, byte 1 is never read, bytes past the copied range are ignored. Field tag: MEASURED-STATIC = a HUD filler, gauge helper, per-frame tick or client cost check in this exe reads/writes it (RVA given); REF = only ClientStructs `JobGauges.cs` (newer than this exe; the measured reader wins on conflict); UNKNOWN = copied but no reader found. The meaning column for non-wave jobs is the REF name: only the byte usage is MEASURED.

### GLA 1/PLD 19

- gauge class vtable `0x20562d0`; vf[1] create-copy `0x8ac220`, vf[3] update-copy `0x8ac250`, vf[2] tick `0x8ac240`, vf[9] registration `0x8ac2b0`; object size 0x10 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3, 4, 5, 6, 7] (p2..+4->g0x8, p6..+2->g0xc)
- client per-frame tick writes: none
- ClassJob 1 GLA: HUD allowed by 0xef37c0 = True; addon id 0x22a (JobHudPLD0, names INFERRED from registry order); number-array fillers ['0xe7e870']
- ClassJob 19 PLD: HUD allowed by 0xef37c0 = True; addon id 0x22e (JobHudPLD0, names INFERRED from registry order); number-array fillers ['0xe7e870']
- statuses registered by vf[9] (0x9e5d60, queried by 0x9e6310): Status 79 鋼鐵信念; Status 1368 安魂祈禱; Status 2673 神聖魔法效果提高
- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): Action 28 鋼鐵信念 (Lv10, UnlockLink 0); Action 3542 盾陣 (Lv35, UnlockLink 66592); Action 25748 信念之劍 (Lv90, UnlockLink 0)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | MEASURED-STATIC | filler 0xe7e870[2] = u8[g+0x8]<br>cost check primary:41 (0x89c0ca): Oath Gauge >= cost else 0x23c [MEASURED flow-followed] | PaladinGauge.OathGauge (byte) |
| 3 | 0x9 | yes | UNKNOWN | - | - |
| 4 | 0xa | yes | REF | - | PaladinGauge.ConfiteorComboTimer (ushort) |
| 5 | 0xb | yes | UNKNOWN | - | - |
| 6 | 0xc | yes | REF | - | PaladinGauge.ConfiteorComboStep (byte) |
| 7 | 0xd | yes | UNKNOWN | - | - |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe7e870[0] <- 0x8ac140: registered Status 79 鋼鐵信念
- 0xe7e870[1] <- 0x8ac1c0: Action 3542 盾陣 (Lv35, UnlockLink 66592)
- 0xe7e870[4] <- 0x8ac160: Action 28 鋼鐵信念 (Lv10, UnlockLink 0)

### PGL 2/MNK 20

- gauge class vtable `0x2056340`; vf[1] create-copy `0x8ac5c0`, vf[3] update-copy `0x8ac670`, vf[2] tick `0x8ac5d0`, vf[9] registration `0x8ac680`; object size 0x10 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3, 4, 5, 6, 7, 8, 9] (p2..+8->g0x8)
- client per-frame tick writes: ['0xe']
- ClassJob 2 PGL: HUD allowed by 0xef37c0 = True; addon id 0x22b (JobHudMNK1, JobHudMNK0, names INFERRED from registry order); number-array fillers ['0xe7e940']
- ClassJob 20 MNK: HUD allowed by 0xef37c0 = True; addon id 0x22f (JobHudMNK1, JobHudMNK0, names INFERRED from registry order); number-array fillers ['0xe7e940']
- traits registered by vf[9] (0x9e5b00): Trait 160 鬥氣累積提高 (Lv38, ClassJob 20, quest 0); Trait 428 鐵山靠精通 (Lv54, ClassJob 20, quest 67564); Trait 429 空鳴拳精通 (Lv74, ClassJob 20, quest 0); Trait 433 震腳效果提高 (Lv60, ClassJob 20, quest 67567); Trait 512 爆裂腳精通 (Lv86, ClassJob 20, quest 0); Trait 513 鬥魂旋風腳精通 (Lv90, ClassJob 20, quest 0); Trait 577 象形拳 (Lv92, ClassJob 20, quest 0)
- statuses registered by vf[9] (0x9e5d60, queried by 0x9e6310): Status 110 震腳; Status 2513 無相身形; Status 107 魔猿形; Status 108 盜龍形; Status 109 猛虎形; Status 1182 義結金蘭：鬥氣
- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): Action 74 雙龍腳 (Lv50, UnlockLink 0); Action 61 雙掌打 (Lv18, UnlockLink 0); Action 66 破碎拳 (Lv30, UnlockLink 0); Action 36940 鐵山鬥氣 (Lv15, UnlockLink 66094)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | MEASURED-STATIC | filler 0xe7e940[18] = u8[g+0x8]<br>cost check secondary:73 (0x89e003) reads byte+0x8 for 25764 必殺技 [UNVERIFIED: case-slice heuristic] | MonkGauge.Chakra (byte) |
| 3 | 0x9 | yes | MEASURED-STATIC | filler 0xe7e940[3] = u8[g+0x9]<br>cost check secondary:73 (0x89e003) reads byte+0x9 for 25764 必殺技 [UNVERIFIED: case-slice heuristic] | MonkGauge.BeastChakra1 (BeastChakraType) |
| 4 | 0xa | yes | MEASURED-STATIC | filler 0xe7e940[4] = u8[g+0xa]<br>cost check secondary:122 (0x89eaa7) reads word+0xa for 25761 鐵山靠, 25763 空鳴拳 [UNVERIFIED: case-slice heuristic] | MonkGauge.BeastChakra2 (BeastChakraType) |
| 5 | 0xb | yes | MEASURED-STATIC | filler 0xe7e940[5] = u8[g+0xb] | MonkGauge.BeastChakra3 (BeastChakraType) |
| 6 | 0xc | yes | MEASURED-STATIC | filler 0xe7e940[15] = (u8[g+0xc] and 3)<br>filler 0xe7e940[16] = ((u8[g+0xc] shr 2) and 3)<br>filler 0xe7e940[17] = ((u8[g+0xc] shr 4) and 3) | MonkGauge.BeastChakraStacks (byte) |
| 7 | 0xd | yes | MEASURED-STATIC | filler 0xe7e940[6] = (u8[g+0xd] and 1)<br>filler 0xe7e940[7] = ((u8[g+0xd] shr 1) and 1) | MonkGauge.Nadi (NadiFlags) |
| 8 | 0xe | yes | MEASURED-STATIC | filler 0xe7e940[9] = u16[g+0xe]<br>per-frame tick vf[2] | MonkGauge.BlitzTimeRemaining (ushort) |
| 9 | 0xf | yes | UNKNOWN | - | - |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe7e940[1] <- 0x8ac450: Trait 433 震腳效果提高 (Lv60, ClassJob 20, quest 67567)
- 0xe7e940[2] <- 0x8ac480: Trait 433 震腳效果提高 (Lv60, ClassJob 20, quest 67567)
- 0xe7e940[10] <- 0x8ac500: constant 3
- 0xe7e940[19] <- 0x8ac420: Action 36940 鐵山鬥氣 (Lv15, UnlockLink 66094)
- 0xe7e940[20] <- 0x8ac4b0: StatusManager Status 1182 義結金蘭：鬥氣
- 0xe7e940[12] <- 0x8ac3d0: Action 74 雙龍腳 (Lv50, UnlockLink 0)
- 0xe7e940[13] <- 0x8ac3d0: Action 74 雙龍腳 (Lv50, UnlockLink 0)
- 0xe7e940[14] <- 0x8ac3d0: Action 74 雙龍腳 (Lv50, UnlockLink 0)

### MRD 3/WAR 21

- gauge class vtable `0x20563b0`; vf[1] create-copy `0x8aca00`, vf[3] update-copy `0x8aca20`, vf[2] tick `0x8aca10`, vf[9] registration `0x8aca30`; object size 0x10 (zeroed by 0x8b4e00).
- payload bytes copied: [] ()
- client per-frame tick writes: none
- ClassJob 3 MRD: HUD allowed by 0xef37c0 = True; addon id 0x22c (JobHudWAR0, names INFERRED from registry order); number-array fillers ['0xe7ebd0']
- ClassJob 21 WAR: HUD allowed by 0xef37c0 = True; addon id 0x230 (JobHudWAR0, names INFERRED from registry order); number-array fillers ['0xe7ebd0']
- traits registered by vf[9] (0x9e5b00): Trait 249 獸魂 (Lv35, ClassJob 21, quest 66586)
- statuses registered by vf[9] (0x9e5d60, queried by 0x9e6310): Status 91 守護
- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): Action 48 守護 (Lv10, UnlockLink 0)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | no | MEASURED-STATIC | filler 0xe7ebd0[2] = u8[g+0x8]<br>cost check primary:22 (0x89bd89): Beast Gauge >= cost (Action.PrimaryCostValue) else 0x23c [MEASURED flow-followed]<br>cost check primary:22 (0x89bd89): Beast Gauge >= cost else 0x23c [MEASURED flow-followed] | WarriorGauge.BeastGauge (byte) |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe7ebd0[0] <- 0x8ac920: registered Status 91 守護
- 0xe7ebd0[1] <- 0x8ac9a0: Trait 249 獸魂 (Lv35, ClassJob 21, quest 66586)
- 0xe7ebd0[4] <- 0x8ac940: Action 48 守護 (Lv10, UnlockLink 0)

### LNC 4/DRG 22

- gauge class vtable `0x2056420`; vf[1] create-copy `0x8acc40`, vf[3] update-copy `0x8acd00`, vf[2] tick `0x8acc60`, vf[9] registration `0x8acd20`; object size 0x10 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3, 4, 5, 6, 7] (p2..+4->g0x8, p6..+2->g0xc)
- client per-frame tick writes: ['0x8']
- ClassJob 4 LNC: HUD allowed by 0xef37c0 = False; addon id None (-, names INFERRED from registry order); number-array fillers ['0xe7ec80']
- ClassJob 22 DRG: HUD allowed by 0xef37c0 = True; addon id 0x231 (JobHudDRG0, names INFERRED from registry order); number-array fillers ['0xe7ec80']
- traits registered by vf[9] (0x9e5b00): Trait 163 紅蓮龍血 (Lv70, ClassJob 22, quest 68450); Trait 276 龍血精通 (Lv0, ClassJob 0, quest 0); Trait 508 長槍精通III (Lv90, ClassJob 22, quest 0)
- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): Action 3555 武神槍 (Lv60, UnlockLink 67231)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | MEASURED-STATIC | filler 0xe7ec80[3] = u16[g+0x8]<br>per-frame tick vf[2] | DragoonGauge.LotdTimer (short) |
| 3 | 0x9 | yes | UNKNOWN | - | - |
| 4 | 0xa | yes | MEASURED-STATIC | filler 0xe7ec80[2] = u8[g+0xa] | DragoonGauge.LotdState (byte) |
| 5 | 0xb | yes | REF | - | DragoonGauge.EyeCount (byte) |
| 6 | 0xc | yes | MEASURED-STATIC | filler 0xe7ec80[5] = u8[g+0xc] | DragoonGauge.FirstmindsFocusCount (byte) |
| 7 | 0xd | yes | UNKNOWN | - | - |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe7ec80[0] <- 0x8acb60: Action 3555 武神槍 (Lv60, UnlockLink 67231)
- 0xe7ec80[1] <- 0x8acbe0: Trait 508 長槍精通III (Lv90, ClassJob 22, quest 0)
- 0xe7ec80[4] <- 0x8acad0: Trait 276 龍血精通 (Lv0, ClassJob 0, quest 0); ActionParam row (timer max)

### ARC 5/BRD 23

- gauge class vtable `0x2056490`; vf[1] create-copy `0x8acfc0`, vf[3] update-copy `0x8ad070`, vf[2] tick `0x8acfd0`, vf[9] registration `0x8ad080`; object size 0x10 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3, 4, 5, 6, 7, 8, 9] (p2..+8->g0x8)
- client per-frame tick writes: ['0x8']
- ClassJob 5 ARC: HUD allowed by 0xef37c0 = False; addon id None (-, names INFERRED from registry order); number-array fillers ['0xe7ed60']
- ClassJob 23 BRD: HUD allowed by 0xef37c0 = True; addon id 0x232 (JobHudBRD0, names INFERRED from registry order); number-array fillers ['0xe7ed60']
- traits registered by vf[9] (0x9e5b00): Trait 287 靈魂吟唱 (Lv80, ClassJob 23, quest 0); Trait 448 戰歌效果提高 (Lv90, ClassJob 23, quest 0); Trait 446 絕峰箭效果提高 (Lv86, ClassJob 23, quest 0)
- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): Action 114 賢者的敘事謠 (Lv30, UnlockLink 66621)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | MEASURED-STATIC | filler 0xe7ed60[1] = u16[g+0x8]<br>per-frame tick vf[2] | BardGauge.SongTimer (ushort) |
| 3 | 0x9 | yes | UNKNOWN | - | - |
| 4 | 0xa | yes | UNKNOWN | - | - |
| 5 | 0xb | yes | UNKNOWN | - | - |
| 6 | 0xc | yes | MEASURED-STATIC | filler 0xe7ed60[3] = u8[g+0xc]<br>cost check primary:32 (0x89bf1d) reads byte+0xc for 7404 完美音調 [UNVERIFIED: case-slice heuristic] | BardGauge.Repertoire (byte) |
| 7 | 0xd | yes | MEASURED-STATIC | filler 0xe7ed60[10] = u8[g+0xd]<br>cost check primary:59 (0x89c38c) reads byte+0xd for 16496 絕峰箭 [UNVERIFIED: case-slice heuristic] | BardGauge.SoulVoice (byte) |
| 8 | 0xe | yes | REF | - | BardGauge.RadiantFinaleCoda (byte) |
| 9 | 0xf | yes | MEASURED-STATIC | filler 0xe7ed60[0] = (u8[g+0xf] and 3)<br>filler 0xe7ed60[5] = ne(('test', 'u8[g+0xf]', 3))<br>filler 0xe7ed60[14] = ((u8[g+0xf] shr 4) and 1)<br>filler 0xe7ed60[15] = ((u8[g+0xf] shr 5) and 1)<br>filler 0xe7ed60[16] = ((u8[g+0xf] shr 6) and 1)<br>cost check primary:32 (0x89bf1d) reads byte+0xf for 7404 完美音調 [UNVERIFIED: case-slice heuristic]<br>cost check primary:81 (0x89c85e) reads byte+0xf for 25785 光明神的最終樂章 [UNVERIFIED: case-slice heuristic] | BardGauge.SongFlags (SongFlags) |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe7ed60[2] <- 0x8ace40: ActionParam row (timer max)
- 0xe7ed60[4] <- 0x8acf00: Action 114 賢者的敘事謠 (Lv30, UnlockLink 66621)
- 0xe7ed60[7] <- 0x8acea0: Trait 287 靈魂吟唱 (Lv80, ClassJob 23, quest 0)
- 0xe7ed60[8] <- 0x8acf60: Trait 448 戰歌效果提高 (Lv90, ClassJob 23, quest 0)
- 0xe7ed60[9] <- 0x8acf90: Trait 446 絕峰箭效果提高 (Lv86, ClassJob 23, quest 0)

### CNJ 6/WHM 24

- gauge class vtable `0x2056500`; vf[1] create-copy `0x8ad360`, vf[3] update-copy `0x8ad4b0`, vf[2] tick `0x8ad370`, vf[9] registration `0x8ad4c0`; object size 0x10 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3, 4, 5, 6, 7, 8, 9] (p2..+8->g0x8)
- client per-frame tick writes: ['0xa']
- ClassJob 6 CNJ: HUD allowed by 0xef37c0 = False; addon id None (-, names INFERRED from registry order); number-array fillers ['0xe7f050']
- ClassJob 24 WHM: HUD allowed by 0xef37c0 = True; addon id 0x233 (JobHudWHM0, names INFERRED from registry order); number-array fillers ['0xe7f050']
- traits registered by vf[9] (0x9e5b00): Trait 179 巨岩精通 (Lv18, ClassJob 6, quest 0); Trait 181 巨岩精通II (Lv54, ClassJob 24, quest 67257); Trait 182 巨岩精通III (Lv64, ClassJob 24, quest 0); Trait 308 巨岩精通IV (Lv72, ClassJob 24, quest 0); Trait 487 閃耀精通 (Lv82, ClassJob 24, quest 0); Trait 196 神秘百合 (Lv52, ClassJob 24, quest 67256); Trait 309 安慰之心效果提高 (Lv74, ClassJob 24, quest 0)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | UNKNOWN | - | - |
| 3 | 0x9 | yes | UNKNOWN | - | - |
| 4 | 0xa | yes | MEASURED-STATIC | filler 0xe7f050[4] = u16[g+0xa]<br>per-frame tick vf[2] | WhiteMageGauge.LilyTimer (short) |
| 5 | 0xb | yes | UNKNOWN | - | - |
| 6 | 0xc | yes | MEASURED-STATIC | filler 0xe7f050[2] = u8[g+0xc]<br>cost check primary:57 (0x89c36d): Lilies >= cost else 0x23c [MEASURED flow-followed] | WhiteMageGauge.Lily (byte) |
| 7 | 0xd | yes | MEASURED-STATIC | filler 0xe7f050[3] = u8[g+0xd]<br>cost check primary:56 (0x89c34e): Blood Lily >= cost else 0x23c [MEASURED flow-followed] | WhiteMageGauge.BloodLily (byte) |
| 8 | 0xe | yes | UNKNOWN | - | - |
| 9 | 0xf | yes | UNKNOWN | - | - |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe7f050[0] <- 0x8ad1d0: Trait 196 神秘百合 (Lv52, ClassJob 24, quest 67256)
- 0xe7f050[1] <- 0x8ad230: Trait 309 安慰之心效果提高 (Lv74, ClassJob 24, quest 0)

### THM 7/BLM 25

- gauge class vtable `0x2056570`; vf[1] create-copy `0x8adad0`, vf[3] update-copy `0x8adbe0`, vf[2] tick `0x8adb40`, vf[9] registration `0x8adc00`; object size 0x30 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3, 4, 5, 6, 7] (p2..+4->g0x8, p6..+2->g0xc)
- client per-frame tick writes: ['0x8']
- ClassJob 7 THM: HUD allowed by 0xef37c0 = True; addon id 0x22d (JobHudBLM0, names INFERRED from registry order); number-array fillers ['0xe7f170']
- ClassJob 25 BLM: HUD allowed by 0xef37c0 = True; addon id 0x234 (JobHudBLM0, JobHudBLM1, names INFERRED from registry order); number-array fillers ['0xe7f170']
- traits registered by vf[9] (0x9e5b00): Trait 458 極性精通II (Lv20, ClassJob 7, quest 0); Trait 459 極性精通III (Lv35, ClassJob 7, quest 0); Trait 465 極性精通V (Lv90, ClassJob 25, quest 0); Trait 174 天語效果提高 (Lv70, ClassJob 25, quest 68128); Trait 297 通曉效果提高 (Lv80, ClassJob 25, quest 0); Trait 615 通曉效果提高II (Lv98, ClassJob 25, quest 0); Trait 616 星極火效果提高 (Lv100, ClassJob 25, quest 0)
- statuses registered by vf[9] (0x9e5d60, queried by 0x9e6310): Status 3212 星極火; Status 3213 星極火II; Status 3381 星極火III; Status 3214 靈極冰; Status 3215 靈極冰II; Status 3382 靈極冰III; Status 3222 靈魂共鳴

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | MEASURED-STATIC | filler 0xe7f170[10] = u16[g+0x8]<br>per-frame tick vf[2] | BlackMageGauge.EnochianTimer (short) |
| 3 | 0x9 | yes | UNKNOWN | - | - |
| 4 | 0xa | yes | MEASURED-STATIC | filler 0xe7f170[1] via helper 0x8ad880 (byte+0xa)<br>filler 0xe7f170[5] = i8[g+0xa]<br>filler 0xe7f170[17] = g(('cmp', 'u8[g+0xa]', 0))<br>cost check secondary:11 (0x89dc9a): element byte compared, then Polyglot +0xc (Foul/Xenoglossy) [MEASURED flow-followed]<br>cost check secondary:48 (0x89db6b): element byte compared with r15b (Freeze/Blizzard IV/Umbral Soul); polarity not resolved [MEASURED flow-followed] | BlackMageGauge.ElementStance (sbyte) |
| 5 | 0xb | yes | MEASURED-STATIC | filler 0xe7f170[1] via helper 0x8ad880 (byte+0xb)<br>filler 0xe7f170[9] = u8[g+0xb] | BlackMageGauge.UmbralHearts (byte) |
| 6 | 0xc | yes | MEASURED-STATIC | filler 0xe7f170[12] = u8[g+0xc]<br>cost check primary:23 (0x89c1bb): Polyglot >= cost else 0x23c [MEASURED flow-followed] | BlackMageGauge.PolyglotStacks (byte) |
| 7 | 0xd | yes | MEASURED-STATIC | filler 0xe7f170[2] via helper 0x8ad8a0 (byte+0xd)<br>filler 0xe7f170[14] = ((u8[g+0xd] shr 1) and 1)<br>filler 0xe7f170[18] = ((u8[g+0xd] shr 2) and 7)<br>cost check primary:98 (0x89cfa5): Astral Soul bits (Flare Star) [MEASURED flow-followed] | BlackMageGauge.BitFieldD (byte), BlackMageGauge.EnochianFlags (EnochianFlags) |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe7f170[0] <- 0x8ad840: constant 1
- 0xe7f170[1] <- 0x8ad880: reads gauge byte+0xa, byte+0xb
- 0xe7f170[2] <- 0x8ad8a0: reads gauge byte+0xd
- 0xe7f170[3] <- 0x8ad8b0: Trait 174 天語效果提高 (Lv70, ClassJob 25, quest 68128)
- 0xe7f170[4] <- 0x8ad980: Trait 465 極性精通V (Lv90, ClassJob 25, quest 0)
- 0xe7f170[6] <- 0x8ad780: Trait 459 極性精通III (Lv35, ClassJob 7, quest 0); Trait 458 極性精通II (Lv20, ClassJob 7, quest 0)
- 0xe7f170[11] <- 0x8ad7e0: ActionParam row (timer max)
- 0xe7f170[13] <- 0x8ad910: Trait 615 通曉效果提高II (Lv98, ClassJob 25, quest 0); Trait 297 通曉效果提高 (Lv80, ClassJob 25, quest 0)
- 0xe7f170[16] <- 0x8ad9b0: Trait 616 星極火效果提高 (Lv100, ClassJob 25, quest 0)

### ACN 26/SMN 27

- gauge class vtable `0x20565e0`; vf[1] create-copy `0x8ae690`, vf[3] update-copy `0x8ae7e0`, vf[2] tick `0x8ae6a0`, vf[9] registration `0x8ae7f0`; object size 0x10 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3, 4, 5, 6, 7, 8, 9] (p2..+8->g0x8)
- client per-frame tick writes: ['0xa', '0xf', '0x8']
- ClassJob 26 ACN: HUD allowed by 0xef37c0 = True; addon id 0x235 (JobHudSMN1, JobHudSMN0, names INFERRED from registry order); number-array fillers ['0xe7f330', '0xe7f3a0', '0xe7f7b0']
- ClassJob 27 SMN: HUD allowed by 0xef37c0 = True; addon id 0x236 (JobHudSMN1, JobHudSMN0, names INFERRED from registry order); number-array fillers ['0xe7f330', '0xe7f3a0']
- traits registered by vf[9] (0x9e5b00): Trait 217 毀滅精通 (Lv30, ClassJob 26, quest 65997); Trait 473 毀滅精通II (Lv54, ClassJob 27, quest 67638); Trait 476 毀滅精通III (Lv72, ClassJob 27, quest 0); Trait 477 迸裂精通 (Lv74, ClassJob 27, quest 0); Trait 478 迸裂精通II (Lv82, ClassJob 27, quest 0); Trait 474 乙太蓄能精通 (Lv58, ClassJob 27, quest 67640); Trait 178 龍神附體效果提高 (Lv70, ClassJob 27, quest 68165); Trait 468 紅寶石召喚精通 (Lv30, ClassJob 27, quest 66627); Trait 469 黃寶石召喚精通 (Lv35, ClassJob 27, quest 66628); Trait 470 綠寶石召喚精通 (Lv45, ClassJob 27, quest 66631); Trait 481 內力迸發II (Lv90, ClassJob 27, quest 0); Trait 466 乙太蓄能效果提高 (Lv15, ClassJob 26, quest 66639); Trait 467 乙太蓄能效果提高II (Lv22, ClassJob 26, quest 0)
- statuses registered by vf[9] (0x9e5d60, queried by 0x9e6310): Status 2724 深紅旋風預備; Status 2725 螺旋氣流預備; Status 2853 山崩預備; Status 4403 深紅強襲預備
- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): Action 166 乙太超流 (Lv45, UnlockLink 0); Action 16508 吸取能量 (Lv10, UnlockLink 0); Action 25800 乙太蓄能 (Lv6, UnlockLink 0); Action 3581 龍神附體 (Lv58, UnlockLink 67640); Action 36992 烈日龍神召喚 (Lv100, UnlockLink 0)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | MEASURED-STATIC | filler 0xe7f3a0[6] = u16[g+0x8]<br>filler 0xe7f7b0[0] = u8[g+0x8]<br>cost check secondary:73 (0x89e003) reads byte+0x8 for 25822 星極超流, 25883 寶石耀, 25884 寶石輝 [UNVERIFIED: case-slice heuristic]<br>cost check secondary:115 (0x89e8ba) reads word+0x8 for 25799 守護之光 [UNVERIFIED: case-slice heuristic]<br>per-frame tick vf[2] | SummonerGauge.SummonTimer (ushort) |
| 3 | 0x9 | yes | MEASURED-STATIC | filler 0xe7f7b0[3] = u8[g+0x9]<br>cost check secondary:73 (0x89e003) reads byte+0x9 for 25822 星極超流, 25883 寶石耀, 25884 寶石輝 [UNVERIFIED: case-slice heuristic] | - |
| 4 | 0xa | yes | MEASURED-STATIC | filler 0xe7f3a0[17] = u16[g+0xa]<br>filler 0xe7f7b0[8] = u16[g+0xa]<br>cost check secondary:126 (0x89e686) reads word+0xa for 163 毀滅, 172 中毀滅, 3579 大毀滅 [UNVERIFIED: case-slice heuristic]<br>per-frame tick vf[2] | SummonerGauge.AttunementTimer (ushort) |
| 5 | 0xb | yes | UNKNOWN | - | - |
| 6 | 0xc | yes | MEASURED-STATIC | cost check secondary:100 (0x89e4f2) reads byte+0xc for 25798 卡邦庫爾召喚 [UNVERIFIED: case-slice heuristic] | SummonerGauge.ReturnSummon (byte) |
| 7 | 0xd | yes | MEASURED-STATIC | cost check secondary:100 (0x89e4f2) reads byte+0xd for 25798 卡邦庫爾召喚 [UNVERIFIED: case-slice heuristic] | SummonerGauge.ReturnSummonGlam (byte) |
| 8 | 0xe | yes | MEASURED-STATIC | filler 0xe7f3a0[16] via helper 0x8ae2b0 (byte+0xe)<br>cost check secondary:115 (0x89e8ba) reads byte+0xe for 25799 守護之光 [UNVERIFIED: case-slice heuristic]<br>cost check secondary:116 (0x89e993) reads byte+0xe for 25802 紅寶石召喚, 25803 黃寶石召喚, 25804 綠寶石召喚 [UNVERIFIED: case-slice heuristic] | SummonerGauge.BitFieldE (byte), SummonerGauge.Attunement (byte) |
| 9 | 0xf | yes | MEASURED-STATIC | filler 0xe7f330[0] = (u8[g+0xf] and 3)<br>filler 0xe7f3a0[0] = (u8[g+0xf] and 3)<br>filler 0xe7f3a0[9] via helper 0x8ae270 (byte+0xf)<br>filler 0xe7f3a0[10] via helper 0x8ae270 (byte+0xf)<br>filler 0xe7f3a0[11] via helper 0x8ae270 (byte+0xf)<br>cost check primary:30 (0x89be6d) reads byte+0xf for 181 潰爛爆發, 3578 痛苦火光, 36990 壞死爆發 [UNVERIFIED: case-slice heuristic]<br>cost check primary:71 (0x89c590) reads byte+0xf for 25802 紅寶石召喚, 25803 黃寶石召喚, 25804 綠寶石召喚 [UNVERIFIED: case-slice heuristic]<br>cost check secondary:65 (0x89e284) reads byte+0xf for 7429 龍神迸發 [UNVERIFIED: case-slice heuristic]<br>cost check secondary:66 (0x89df04) reads byte+0xf for 7427 龍神召喚 [UNVERIFIED: case-slice heuristic]<br>cost check secondary:115 (0x89e8ba) reads byte+0xf for 25799 守護之光 [UNVERIFIED: case-slice heuristic]<br>per-frame tick vf[2] | SummonerGauge.AetherFlags (AetherFlags) |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe7f330[1] <- 0x8ae4c0: Action 16508 吸取能量 (Lv10, UnlockLink 0)
- 0xe7f3a0[1] <- 0x8ae4c0: Action 16508 吸取能量 (Lv10, UnlockLink 0)
- 0xe7f3a0[2] <- 0x8ae4f0: Action 25800 乙太蓄能 (Lv6, UnlockLink 0)
- 0xe7f3a0[3] <- 0x8ae520: Trait 474 乙太蓄能精通 (Lv58, ClassJob 27, quest 67640)
- 0xe7f3a0[4] <- 0x8ae580: Trait 178 龍神附體效果提高 (Lv70, ClassJob 27, quest 68165); Action 36992 烈日龍神召喚 (Lv100, UnlockLink 0)
- 0xe7f3a0[8] <- 0x8ae5c0: Trait 467 乙太蓄能效果提高II (Lv22, ClassJob 26, quest 0); Trait 466 乙太蓄能效果提高 (Lv15, ClassJob 26, quest 66639); Action 25800 乙太蓄能 (Lv6, UnlockLink 0)
- 0xe7f3a0[9] <- 0x8ae270: reads gauge byte+0xf
- 0xe7f3a0[10] <- 0x8ae270: reads gauge byte+0xf
- 0xe7f3a0[11] <- 0x8ae270: reads gauge byte+0xf
- 0xe7f3a0[16] <- 0x8ae2b0: reads gauge byte+0xe
- 0xe7f7b0[1] <- 0x8af090: Action 166 乙太超流 (Lv45, UnlockLink 0)
- 0xe7f7b0[2] <- 0x8af010: StatusManager Status 1222 異想的融光
- 0xe7f7b0[5] <- 0x8af0f0: Action 7437 乙太契約 (Lv70, UnlockLink 68463); Action 16545 熾天召喚 (Lv80, UnlockLink 0)
- 0xe7f7b0[6] <- 0x8af160: constant 1

### SCH 28

- gauge class vtable `0x2056650`; vf[1] create-copy `0x8af1e0`, vf[3] update-copy `0x8af2a0`, vf[2] tick `0x8af200`, vf[9] registration `0x8af2c0`; object size 0x10 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3, 4, 5, 6, 7] (p2..+4->g0x8, p6..+2->g0xc)
- client per-frame tick writes: ['0xa']
- ClassJob 28 SCH: HUD allowed by 0xef37c0 = True; addon id 0x237 (JobHudACN0, JobHudSCH0, names INFERRED from registry order); number-array fillers ['0xe7f7b0']
- traits registered by vf[9] (0x9e5b00): Trait 214 炎法精通 (Lv54, ClassJob 28, quest 67209); Trait 184 炎法精通II (Lv64, ClassJob 28, quest 0); Trait 312 炎法精通III (Lv72, ClassJob 28, quest 0); Trait 491 炎法精通IV (Lv82, ClassJob 28, quest 0)
- statuses registered by vf[9] (0x9e5d60, queried by 0x9e6310): Status 3094 秘策
- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): Action 166 乙太超流 (Lv45, UnlockLink 0); Action 7437 乙太契約 (Lv70, UnlockLink 68463); Action 16545 熾天召喚 (Lv80, UnlockLink 0)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | MEASURED-STATIC | filler 0xe7f7b0[0] = u8[g+0x8] | ScholarGauge.Aetherflow (byte) |
| 3 | 0x9 | yes | MEASURED-STATIC | filler 0xe7f7b0[3] = u8[g+0x9] | ScholarGauge.FairyGauge (byte) |
| 4 | 0xa | yes | MEASURED-STATIC | filler 0xe7f7b0[8] = u16[g+0xa]<br>per-frame tick vf[2] | ScholarGauge.SeraphTimer (short) |
| 5 | 0xb | yes | UNKNOWN | - | - |
| 6 | 0xc | yes | REF | - | ScholarGauge.DismissedFairy (byte) |
| 7 | 0xd | yes | UNKNOWN | - | - |
| 9 | 0xf | no | MEASURED-STATIC | cost check primary:30 (0x89be6d) reads byte+0xf for 167 吸取能量, 188 野戰治療陣, 189 生命活性法 [UNVERIFIED: case-slice heuristic] | - |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe7f7b0[1] <- 0x8af090: Action 166 乙太超流 (Lv45, UnlockLink 0)
- 0xe7f7b0[2] <- 0x8af010: StatusManager Status 1222 異想的融光
- 0xe7f7b0[5] <- 0x8af0f0: Action 7437 乙太契約 (Lv70, UnlockLink 68463); Action 16545 熾天召喚 (Lv80, UnlockLink 0)
- 0xe7f7b0[6] <- 0x8af160: constant 1

### ROG 29/NIN 30

- gauge class vtable `0x20566c0`; vf[1] create-copy `0x8af6f0`, vf[3] update-copy `0x8af720`, vf[2] tick `0x8af710`, vf[9] registration `0x8af730`; object size 0x10 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3, 4, 5] (p2..+4->g0x8); NOTE vf[1] also clears g+0xc (NIN mudra byte, written by the client itself at 0x85ad5c/0x85ccab)
- client per-frame tick writes: none
- ClassJob 29 ROG: HUD allowed by 0xef37c0 = False; addon id None (-, names INFERRED from registry order); number-array fillers ['0xe7f950']
- ClassJob 30 NIN: HUD allowed by 0xef37c0 = True; addon id 0x238 (JobHudNIN1v70, JobHudNIN0, names INFERRED from registry order); number-array fillers ['0xe7f950']
- traits registered by vf[9] (0x9e5b00): Trait 250 活殺自在效果提高 (Lv76, ClassJob 30, quest 0); Trait 165 集氣法 (Lv62, ClassJob 30, quest 0); Trait 280 集氣法II (Lv78, ClassJob 30, quest 0)
- statuses registered by vf[9] (0x9e5d60, queried by 0x9e6310): Status 496 結印; Status 497 活殺自在; Status 1186 天地人; Status 1316 隱遁; Status 1317 三印自在; Status 3211 月影雷獸牙預備; Status 4305 是生滅法預備
- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): Action 3563 強甲破點突 (Lv54, UnlockLink 67221)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | MEASURED-STATIC | filler 0xe7f950[0] = u8[g+0x8] | NinjaGauge.Ninki (byte) |
| 3 | 0x9 | yes | UNKNOWN | - | - |
| 4 | 0xa | yes | MEASURED-STATIC | filler 0xe7f950[5] = u8[g+0xa] | NinjaGauge.Kazematoi (byte) |
| 5 | 0xb | yes | UNKNOWN | - | - |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe7f950[3] <- 0x8af5f0: Trait 165 集氣法 (Lv62, ClassJob 30, quest 0)
- 0xe7f950[4] <- 0x8af650: Action 3563 強甲破點突 (Lv54, UnlockLink 67221)

### MCH 31

- gauge class vtable `0x2056730`; vf[1] create-copy `0x8afe00`, vf[3] update-copy `0x8aff50`, vf[2] tick `0x8afe10`, vf[9] registration `0x8aff70`; object size 0x10 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3, 4, 5, 6, 7, 8, 9] (p2..+8->g0x8); NOTE vf[3] keeps g+0x8 (MCH overheat timer is set by vf[5] from Status 2688 過熱 duration, not by the packet)
- client per-frame tick writes: ['0xa', '0x8']
- ClassJob 31 MCH: HUD allowed by 0xef37c0 = True; addon id 0x239 (JobHudMCH0, names INFERRED from registry order); number-array fillers ['0xe7fa50']
- traits registered by vf[9] (0x9e5b00): Trait 294 升變 (Lv80, ClassJob 31, quest 0)
- statuses registered by vf[9] (0x9e5d60, queried by 0x9e6310): Status 3149 過熱; Status 3158 分析
- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): Action 17209 超荷 (Lv30, UnlockLink 67233); Action 2864 車型浮游砲塔 (Lv40, UnlockLink 67235)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | MEASURED-STATIC | filler 0xe7fa50[6] = u16[g+0x8]<br>per-frame tick vf[2] | MachinistGauge.OverheatTimeRemaining (short) |
| 3 | 0x9 | yes | UNKNOWN | - | - |
| 4 | 0xa | yes | MEASURED-STATIC | filler 0xe7fa50[13] = u16[g+0xa]<br>per-frame tick vf[2] | MachinistGauge.SummonTimeRemaining (short) |
| 5 | 0xb | yes | UNKNOWN | - | - |
| 6 | 0xc | yes | MEASURED-STATIC | filler 0xe7fa50[2] = u8[g+0xc]<br>cost check primary:61 (0x89c3d3) reads byte+0xc for 17209 超荷 [UNVERIFIED: case-slice heuristic] | MachinistGauge.Heat (byte) |
| 7 | 0xd | yes | MEASURED-STATIC | filler 0xe7fa50[8] = u8[g+0xd] | MachinistGauge.Battery (byte) |
| 8 | 0xe | yes | REF | - | MachinistGauge.LastSummonBatteryPower (byte) |
| 9 | 0xf | yes | MEASURED-STATIC | filler 0xe7fa50[5] = (u8[g+0xf] and 1)<br>filler 0xe7fa50[11] = ((u8[g+0xf] shr 1) and 1) | MachinistGauge.TimerActive (byte) |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe7fa50[0] <- 0x8afd10: Action 17209 超荷 (Lv30, UnlockLink 67233)
- 0xe7fa50[1] <- 0x8afd70: Trait 294 升變 (Lv80, ClassJob 31, quest 0); Action 2864 車型浮游砲塔 (Lv40, UnlockLink 67235)
- 0xe7fa50[12] <- 0x8afde0: Trait 294 升變 (Lv80, ClassJob 31, quest 0)

### DRK 32

- gauge class vtable `0x20567a0`; vf[1] create-copy `0x8b0200`, vf[3] update-copy `0x8b0360`, vf[2] tick `0x8b0220`, vf[9] registration `0x8b03c0`; object size 0x18 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3, 4, 5, 6, 7, 8, 9, 10, 11] (p2..+8->g0x8, p10..+2->g0x10)
- client per-frame tick writes: ['0xa', '0xc']
- ClassJob 32 DRK: HUD allowed by 0xef37c0 = True; addon id 0x23a (JobHudDRK0, JobHudDRK1, names INFERRED from registry order); number-array fillers ['0xe7fc40']
- traits registered by vf[9] (0x9e5b00): Trait 271 暗黑精通 (Lv74, ClassJob 32, quest 0); Trait 158 暗血 (Lv62, ClassJob 32, quest 0)
- statuses registered by vf[9] (0x9e5d60, queried by 0x9e6310): Status 743 深惡痛絕
- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): Action 3629 深惡痛絕 (Lv10, UnlockLink 0); Action 16466 暗黑波動 (Lv30, UnlockLink 67590); Action 7393 至黑之夜 (Lv70, UnlockLink 68455)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | MEASURED-STATIC | filler 0xe7fc40[2] = u8[g+0x8] | DarkKnightGauge.Blood (byte) |
| 3 | 0x9 | yes | MEASURED-STATIC | filler 0xe7fc40[10] = a(('cmp', 'u8[g+0x9]', 0)) | DarkKnightGauge.DarkArtsState (byte) |
| 4 | 0xa | yes | MEASURED-STATIC | filler 0xe7fc40[8] = u16[g+0xa]<br>per-frame tick vf[2] | DarkKnightGauge.DarksideTimer (ushort) |
| 5 | 0xb | yes | UNKNOWN | - | - |
| 6 | 0xc | yes | MEASURED-STATIC | filler 0xe7fc40[11] = u16[g+0xc]<br>per-frame tick vf[2] | DarkKnightGauge.ShadowTimer (ushort) |
| 7 | 0xd | yes | UNKNOWN | - | - |
| 8 | 0xe | yes | UNKNOWN | - | - |
| 9 | 0xf | yes | UNKNOWN | - | - |
| 10 | 0x10 | yes | REF | - | DarkKnightGauge.DeliriumStep (ushort) |
| 11 | 0x11 | yes | UNKNOWN | - | - |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe7fc40[0] <- 0x8b0070: Trait 158 暗血 (Lv62, ClassJob 32, quest 0)
- 0xe7fc40[1] <- 0x8b00d0: Action 3629 深惡痛絕 (Lv10, UnlockLink 0)
- 0xe7fc40[4] <- 0x8b0050: registered Status 743 深惡痛絕
- 0xe7fc40[6] <- 0x8b0130: Trait 271 暗黑精通 (Lv74, ClassJob 32, quest 0); Action 16466 暗黑波動 (Lv30, UnlockLink 67590)
- 0xe7fc40[7] <- 0x8b01a0: Action 7393 至黑之夜 (Lv70, UnlockLink 68455)

### AST 33

- gauge class vtable `0x2056810`; vf[1] create-copy `0x8b0860`, vf[3] update-copy `0x8b0910`, vf[2] tick `0x8b0900`, vf[9] registration `0x8b0960`; object size 0x30 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3, 4, 5, 6, 7, 8, 9] (p2..+8->g0x8)
- client per-frame tick writes: none
- ClassJob 33 AST: HUD allowed by 0xef37c0 = True; addon id 0x23b (JobHudAST0, names INFERRED from registry order); number-array fillers ['0xe7fe10']
- traits registered by vf[9] (0x9e5b00): Trait 186 燒灼精通 (Lv46, ClassJob 33, quest 0); Trait 314 燒灼精通II (Lv72, ClassJob 33, quest 0); Trait 187 凶星精通 (Lv54, ClassJob 33, quest 67558); Trait 188 凶星精通II (Lv64, ClassJob 33, quest 0); Trait 315 凶星精通III (Lv72, ClassJob 33, quest 0); Trait 497 凶星精通IV (Lv82, ClassJob 33, quest 0); Trait 496 抽卡效果提高II (Lv0, ClassJob 0, quest 0); Trait 498 重力精通 (Lv82, ClassJob 33, quest 0)
- statuses registered by vf[9] (0x9e5d60, queried by 0x9e6310): Status 1224 地星主宰; Status 1248 巨星主宰; Status 4331 逆行預備
- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): Action 37017 星極抽卡 (Lv30, UnlockLink 0); Action 37022 小奧秘卡 (Lv70, UnlockLink 0)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | MEASURED-STATIC | filler 0xe7fe10[2] = (u16[g+0x8] and 15)<br>filler 0xe7fe10[3] = ((u16[g+0x8] shr 4) and 15)<br>filler 0xe7fe10[5] = (u16[g+0x8] shr 12)<br>cost check secondary:73 (0x89e003) reads byte+0x8 for 37019 出卡I, 37020 出卡II, 37021 出卡III [UNVERIFIED: case-slice heuristic] | AstrologianGauge.CardsBacking (ushort), AstrologianGauge.Cards (short) |
| 3 | 0x9 | yes | MEASURED-STATIC | filler 0xe7fe10[4] = (u8[g+0x9] and 15)<br>cost check secondary:73 (0x89e003) reads byte+0x9 for 37019 出卡I, 37020 出卡II, 37021 出卡III [UNVERIFIED: case-slice heuristic] | - |
| 4 | 0xa | yes | MEASURED-STATIC | filler 0xe7fe10[6] = u8[g+0xa] | AstrologianGauge.CurrentDraw (AstrologianDraw) |
| 5 | 0xb | yes | UNKNOWN | - | - |
| 6 | 0xc | yes | UNKNOWN | - | - |
| 7 | 0xd | yes | UNKNOWN | - | - |
| 8 | 0xe | yes | UNKNOWN | - | - |
| 9 | 0xf | yes | UNKNOWN | - | - |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe7fe10[0] <- 0x8b05c0: Action 37017 星極抽卡 (Lv30, UnlockLink 0)
- 0xe7fe10[1] <- 0x8b0600: Action 37022 小奧秘卡 (Lv70, UnlockLink 0)

### SAM 34

- gauge class vtable `0x2056880`; vf[1] create-copy `0x8b0e90`, vf[3] update-copy `0x8b0ec0`, vf[2] tick `0x8b0eb0`, vf[9] registration `0x8b0f20`; object size 0x10 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3, 4, 5, 6, 7] (p2..+4->g0x8, p6..+2->g0xc)
- client per-frame tick writes: none
- ClassJob 34 SAM: HUD allowed by 0xef37c0 = True; addon id 0x23c (JobHudSAM1, JobHudSAM0, names INFERRED from registry order); number-array fillers ['0xe7ff00']
- traits registered by vf[9] (0x9e5b00): Trait 215 劍氣精通 (Lv52, ClassJob 34, quest 0); Trait 519 風雅精通 (Lv86, ClassJob 34, quest 0)
- statuses registered by vf[9] (0x9e5d60, queried by 0x9e6310): Status 3201 回天
- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): Action 7867 居合術 (Lv30, UnlockLink 0); Action 16487 照破 (Lv80, UnlockLink 0)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | MEASURED-STATIC | cost check secondary:73 (0x89e003) reads byte+0x8 for 7867 居合術, 16483 燕回返 [UNVERIFIED: case-slice heuristic] | - |
| 3 | 0x9 | yes | MEASURED-STATIC | cost check secondary:73 (0x89e003) reads byte+0x9 for 7867 居合術, 16483 燕回返 [UNVERIFIED: case-slice heuristic] | - |
| 4 | 0xa | yes | REF | - | SamuraiGauge.Kaeshi (KaeshiAction) |
| 5 | 0xb | yes | MEASURED-STATIC | filler 0xe7ff00[0] = u8[g+0xb] | SamuraiGauge.Kenki (byte) |
| 6 | 0xc | yes | MEASURED-STATIC | filler 0xe7ff00[4] = u8[g+0xc] | SamuraiGauge.MeditationStacks (byte) |
| 7 | 0xd | yes | MEASURED-STATIC | filler 0xe7ff00[6] = (u8[g+0xd] and 1)<br>filler 0xe7ff00[7] = ((u8[g+0xd] shr 1) and 1)<br>filler 0xe7ff00[8] = ((u8[g+0xd] shr 2) and 1)<br>cost check primary:40 (0x89c020) reads byte+0xd for 7495 葉隱 [UNVERIFIED: case-slice heuristic] | SamuraiGauge.SenFlags (SenFlags) |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe7ff00[3] <- 0x8b0e30: Action 16487 照破 (Lv80, UnlockLink 0)
- 0xe7ff00[5] <- 0x8b0dd0: Trait 215 劍氣精通 (Lv52, ClassJob 34, quest 0)
- 0xe7ff00[9] <- 0x8b0d70: Action 7867 居合術 (Lv30, UnlockLink 0)

### RDM 35

- gauge class vtable `0x20568f0`; vf[1] create-copy `0x8b12a0`, vf[3] update-copy `0x8b13e0`, vf[2] tick `0x8b13d0`, vf[9] registration `0x8b1400`; object size 0x50 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3] (p2..+2->g0x8)
- client per-frame tick writes: none
- ClassJob 35 RDM: HUD allowed by 0xef37c0 = True; addon id 0x23d (JobHudRDM0, names INFERRED from registry order); number-array fillers ['0xe80030']
- traits registered by vf[9] (0x9e5b00): Trait 195 搖盪效果提高 (Lv62, ClassJob 35, quest 0); Trait 303 散碎精通 (Lv66, ClassJob 35, quest 0); Trait 482 魔法劍效果提高 (Lv68, ClassJob 35, quest 0); Trait 484 赤魔法精通III (Lv84, ClassJob 35, quest 0)
- statuses registered by vf[9] (0x9e5d60, queried by 0x9e6310): Status 3877 顯貴衝擊預備; Status 3875 魔法劍術
- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): Action 7503 搖盪 (Lv2, UnlockLink 0); Action 16530 焦熱 (Lv80, UnlockLink 0); Action 25858 決斷 (Lv90, UnlockLink 0)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | MEASURED-STATIC | filler 0xe80030[1] = u8[g+0x8] | RedMageGauge.WhiteMana (byte) |
| 3 | 0x9 | yes | MEASURED-STATIC | filler 0xe80030[0] = u8[g+0x9] | RedMageGauge.BlackMana (byte) |
| 4 | 0xa | no | MEASURED-STATIC | filler 0xe80030[8] = u8[g+0xa]<br>cost check secondary:75 (0x89e06c) reads byte+0xa for 7504 回刺, 7512 交擊斬, 7513 劃圓斬 [UNVERIFIED: case-slice heuristic] | RedMageGauge.ManaStacks (byte) |
| 8 | 0xe | no | MEASURED-STATIC | filler 0xe80030[3] via helper 0x8b1220 (byte+0xe) | - |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe80030[3] <- 0x8b1220: reads gauge byte+0xe
- 0xe80030[4] <- 0x8b11c0: Action 7503 搖盪 (Lv2, UnlockLink 0)
- 0xe80030[7] <- 0x8b1270: Trait 482 魔法劍效果提高 (Lv68, ClassJob 35, quest 0)

### GNB 37

- gauge class vtable `0x20569d0`; vf[1] create-copy `0x8b2280`, vf[3] update-copy `0x8b22b0`, vf[2] tick `0x8b22a0`, vf[9] registration `0x8b2340`; object size 0x10 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3, 4, 5, 6, 7] (p2..+4->g0x8, p6..+2->g0xc)
- client per-frame tick writes: none
- ClassJob 37 GNB: HUD allowed by 0xef37c0 = True; addon id 0x23e (JobHudGNB0, names INFERRED from registry order); number-array fillers ['0xe801d0']
- traits registered by vf[9] (0x9e5b00): Trait 257 晶壤裝填 (Lv30, ClassJob 37, quest 0); Trait 427 晶壤裝填效果提高 (Lv88, ClassJob 37, quest 0)
- statuses registered by vf[9] (0x9e5d60, queried by 0x9e6310): Status 1833 王家之盾; Status 1842 撕喉預備; Status 1843 裂膛預備; Status 1844 穿目預備; Status 2686 超高速; Status 3839 命運之印預備; Status 2002 撕喉預備; Status 2003 裂膛預備; Status 2004 穿目預備; Status 3041 超高速預備; Status 4293 命運之印預備
- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): Action 16142 王家之盾 (Lv10, UnlockLink 0)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | MEASURED-STATIC | filler 0xe801d0[4] = u8[g+0x8]<br>cost check secondary:73 (0x89e003) reads byte+0x8 for 16155 續劍 [UNVERIFIED: case-slice heuristic] | GunbreakerGauge.Ammo (byte) |
| 3 | 0x9 | yes | MEASURED-STATIC | cost check secondary:73 (0x89e003) reads byte+0x9 for 16155 續劍 [UNVERIFIED: case-slice heuristic] | - |
| 4 | 0xa | yes | REF | - | GunbreakerGauge.MaxTimerDuration (short) |
| 5 | 0xb | yes | UNKNOWN | - | - |
| 6 | 0xc | yes | REF | - | GunbreakerGauge.AmmoComboStep (byte) |
| 7 | 0xd | yes | UNKNOWN | - | - |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe801d0[0] <- 0x8b2180: Action 16142 王家之盾 (Lv10, UnlockLink 0)
- 0xe801d0[1] <- 0x8b21e0: Trait 257 晶壤裝填 (Lv30, ClassJob 37, quest 0)
- 0xe801d0[2] <- 0x8b2160: registered Status 1833 王家之盾
- 0xe801d0[3] <- 0x8b2240: Trait 427 晶壤裝填效果提高 (Lv88, ClassJob 37, quest 0)

### DNC 38

- gauge class vtable `0x2056960`; vf[1] create-copy `0x8b1e40`, vf[3] update-copy `0x8b1e70`, vf[2] tick `0x8b1e60`, vf[9] registration `0x8b1e90`; object size 0x10 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3, 4, 5, 6, 7] (p2..+4->g0x8, p6..+2->g0xc)
- client per-frame tick writes: none
- ClassJob 38 DNC: HUD allowed by 0xef37c0 = True; addon id 0x23f (JobHudDNC0, JobHudDNC1, names INFERRED from registry order); number-array fillers ['0xe802a0']
- traits registered by vf[9] (0x9e5b00): Trait 252 幻扇 (Lv30, ClassJob 38, quest 0); Trait 255 伶俐 (Lv76, ClassJob 38, quest 0)
- statuses registered by vf[9] (0x9e5d60, queried by 0x9e6310): Status 1823 閉式舞姿; Status 2698 提拉納預備; Status 3868 結束動作預備
- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): Action 15997 標準舞步 (Lv15, UnlockLink 0)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | MEASURED-STATIC | filler 0xe802a0[13] = u8[g+0x8] | DancerGauge.Feathers (byte) |
| 3 | 0x9 | yes | MEASURED-STATIC | filler 0xe802a0[14] = u8[g+0x9]<br>cost check primary:54 (0x89c2f1) reads byte+0x9 for 16005 劍舞 [UNVERIFIED: case-slice heuristic] | DancerGauge.Esprit (byte) |
| 4 | 0xa | yes | MEASURED-STATIC | filler 0xe802a0[1] via helper 0x8b1940 (byte+0xa)<br>filler 0xe802a0[4] = u8[g+0xa] | DancerGauge._danceSteps (FixedSizeArray4<byte>) |
| 5 | 0xb | yes | MEASURED-STATIC | filler 0xe802a0[5] = u8[g+0xb] | - |
| 6 | 0xc | yes | MEASURED-STATIC | filler 0xe802a0[6] = u8[g+0xc] | - |
| 7 | 0xd | yes | MEASURED-STATIC | filler 0xe802a0[1] via helper 0x8b1940 (byte+0xd)<br>filler 0xe802a0[7] = u8[g+0xd] | - |
| 8 | 0xe | no | MEASURED-STATIC | filler 0xe802a0[3] = u8[g+0xe] | DancerGauge.StepIndex (byte) |
| 9 | 0xf | no | MEASURED-STATIC | cost check secondary:91 (0x89e2bf) reads byte+0xf for 15989 瀑瀉, 15990 噴泉, 15991 逆瀑瀉 [UNVERIFIED: case-slice heuristic] | - |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe802a0[0] <- 0x8b18e0: Action 15997 標準舞步 (Lv15, UnlockLink 0)
- 0xe802a0[1] <- 0x8b1940: reads gauge byte+0xa, byte+0xd
- 0xe802a0[11] <- 0x8b1820: Trait 252 幻扇 (Lv30, ClassJob 38, quest 0)
- 0xe802a0[12] <- 0x8b1880: Trait 255 伶俐 (Lv76, ClassJob 38, quest 0)

### RPR 39

- gauge class vtable `0x2056a40`; vf[1] create-copy `0x8b27d0`, vf[3] update-copy `0x8b2920`, vf[2] tick `0x8b2880`, vf[9] registration `0x8b2940`; object size 0x30 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3, 4, 5, 6, 7] (p2..+4->g0x8, p6..+2->g0xc)
- client per-frame tick writes: ['0xa']
- ClassJob 39 RPR: HUD allowed by 0xef37c0 = True; addon id 0x240 (JobHudRRP0, JobHudRRP1, names INFERRED from registry order); number-array fillers ['0xe804f0']
- traits registered by vf[9] (0x9e5b00): Trait 379 靈魂 (Lv50, ClassJob 39, quest 0); Trait 384 魂衣 (Lv80, ClassJob 39, quest 69614)
- statuses registered by vf[9] (0x9e5d60, queried by 0x9e6310): Status 2595 回退預備; Status 2860 回退預備
- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): Action 24398 團契 (Lv90, UnlockLink 0)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | MEASURED-STATIC | filler 0xe804f0[2] = u8[g+0x8] | ReaperGauge.Soul (byte) |
| 3 | 0x9 | yes | MEASURED-STATIC | filler 0xe804f0[3] = u8[g+0x9] | ReaperGauge.Shroud (byte) |
| 4 | 0xa | yes | MEASURED-STATIC | filler 0xe804f0[9] = a(('cmp', 'u16[g+0xa]', 0))<br>filler 0xe804f0[12] = u16[g+0xa]<br>cost check secondary:112 (0x89e64a) reads word+0xa for 24398 團契 [UNVERIFIED: case-slice heuristic]<br>per-frame tick vf[2] | ReaperGauge.EnshroudedTimeRemaining (ushort) |
| 5 | 0xb | yes | UNKNOWN | - | - |
| 6 | 0xc | yes | MEASURED-STATIC | filler 0xe804f0[10] = u8[g+0xc]<br>cost check primary:82 (0x89c44c) reads byte+0xc for 24398 團契 [UNVERIFIED: case-slice heuristic] | ReaperGauge.LemureShroud (byte) |
| 7 | 0xd | yes | MEASURED-STATIC | filler 0xe804f0[11] = u8[g+0xd] | ReaperGauge.VoidShroud (byte) |
| 10 | 0x10 | no | MEASURED-STATIC | cost check secondary:113 (0x89e6cd) reads dword+0x10 for 24373 切割, 24374 增盈切割, 24375 地獄切割 [UNVERIFIED: case-slice heuristic] | - |
| 14 | 0x14 | no | MEASURED-STATIC | cost check secondary:113 (0x89e6cd) reads dword+0x14 for 24373 切割, 24374 增盈切割, 24375 地獄切割 [UNVERIFIED: case-slice heuristic] | - |
| 18 | 0x18 | no | MEASURED-STATIC | cost check secondary:113 (0x89e6cd) reads dword+0x18 for 24373 切割, 24374 增盈切割, 24375 地獄切割 [UNVERIFIED: case-slice heuristic] | - |
| 26 | 0x20 | no | MEASURED-STATIC | cost check secondary:113 (0x89e6cd) reads dword+0x20 for 24373 切割, 24374 增盈切割, 24375 地獄切割 [UNVERIFIED: case-slice heuristic] | - |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe804f0[0] <- 0x8b2650: Trait 379 靈魂 (Lv50, ClassJob 39, quest 0)
- 0xe804f0[1] <- 0x8b2690: Trait 384 魂衣 (Lv80, ClassJob 39, quest 69614)
- 0xe804f0[8] <- 0x8b26d0: Trait 384 魂衣 (Lv80, ClassJob 39, quest 69614)

### SGE 40

- gauge class vtable `0x2056ab0`; vf[1] create-copy `0x8b2be0`, vf[3] update-copy `0x8b2d20`, vf[2] tick `0x8b2c00`, vf[9] registration `0x8b2d40`; object size 0x10 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3, 4, 5, 6, 7] (p2..+4->g0x8, p6..+2->g0xc)
- client per-frame tick writes: ['0x8']
- ClassJob 40 SGE: HUD allowed by 0xef37c0 = True; addon id 0x241 (JobHudGFF0, JobHudGFF1, names INFERRED from registry order); number-array fillers ['0xe806f0']
- traits registered by vf[9] (0x9e5b00): Trait 374 攻擊魔法精通 (Lv72, ClassJob 40, quest 0); Trait 376 攻擊魔法精通II (Lv82, ClassJob 40, quest 0); Trait 370 蛇膽 (Lv45, ClassJob 40, quest 0); Trait 373 蛇刺 (Lv66, ClassJob 40, quest 0)
- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): Action 24290 均衡 (Lv30, UnlockLink 0)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | MEASURED-STATIC | filler 0xe806f0[6] = u16[g+0x8]<br>per-frame tick vf[2] | SageGauge.AddersgallTimer (short) |
| 3 | 0x9 | yes | UNKNOWN | - | - |
| 4 | 0xa | yes | MEASURED-STATIC | filler 0xe806f0[4] = u8[g+0xa] | SageGauge.Addersgall (byte) |
| 5 | 0xb | yes | MEASURED-STATIC | filler 0xe806f0[5] = u8[g+0xb]<br>cost check primary:69 (0x89c4ea) reads byte+0xb for 24304 箭毒, 24316 箭毒II [UNVERIFIED: case-slice heuristic] | SageGauge.Addersting (byte) |
| 6 | 0xc | yes | MEASURED-STATIC | filler 0xe806f0[1] = (u8[g+0xc] and 1) | SageGauge.Eukrasia (byte) |
| 7 | 0xd | yes | UNKNOWN | - | - |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe806f0[0] <- 0x8b2ac0: Action 24290 均衡 (Lv30, UnlockLink 0)
- 0xe806f0[2] <- 0x8b2b00: Trait 370 蛇膽 (Lv45, ClassJob 40, quest 0)
- 0xe806f0[3] <- 0x8b2b40: Trait 373 蛇刺 (Lv66, ClassJob 40, quest 0)
- 0xe806f0[7] <- 0x8b2b80: ActionParam row (timer max)

### VPR 41

- gauge class vtable `0x2056b20`; vf[1] create-copy `0x8b3660`, vf[3] update-copy `0x8b3720`, vf[2] tick `0x8b3680`, vf[9] registration `0x8b3830`; object size 0x18 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3, 4, 5, 6, 7, 8, 9, 10, 11] (p2..+8->g0x8, p10..+2->g0x10)
- client per-frame tick writes: ['0xe']
- ClassJob 41 VPR: HUD allowed by 0xef37c0 = True; addon id 0x242 (JobHudRDB0, JobHudRDB1, names INFERRED from registry order); number-array fillers ['0xe80830']
- traits registered by vf[9] (0x9e5b00): Trait 528 飛蛇之魂 (Lv82, ClassJob 41, quest 0); Trait 530 飛蛇之魂效果提高 (Lv88, ClassJob 41, quest 0); Trait 531 祖靈之魂 (Lv90, ClassJob 41, quest 0); Trait 533 祖靈之魂效果提高 (Lv96, ClassJob 41, quest 0)
- statuses registered by vf[9] (0x9e5d60, queried by 0x9e6310): Status 3661 ; Status 3662 ; Status 3663 ; Status 3664 ; Status 3655 ; Status 3656 ; Status 3645 銳牙【側擊】; Status 3646 銳牙【側裂】; Status 3647 銳牙【背擊】; Status 3648 銳牙【背裂】; Status 3649 大銳牙【亂擊】; Status 3650 大銳牙【亂裂】; Status 3672 蛇銳牙【咬創】 ; Status 3772 蛇銳牙【穿裂】 ; Status 4078 ; Status 4080 ; Status 4085 ; Status 4086 ; Status 4087 ; Status 4088 ; Status 4089 ; Status 4090 ; Status 4091 ; Status 4092 ; Status 4093 ; Status 4081 ; Status 4082 ; Status 4083 ; Status 4084 
- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): Action 34606 壹之牙【咬創】 (Lv1, UnlockLink 0); Action 34607 壹之牙【穿裂】 (Lv10, UnlockLink 0); Action 34608 貳之牙【猛襲】 (Lv5, UnlockLink 0); Action 34609 貳之牙【疾速】 (Lv20, UnlockLink 0); Action 34610 參之牙【側擊】 (Lv30, UnlockLink 0); Action 34611 參之牙【側裂】 (Lv30, UnlockLink 0); Action 34612 參之牙【背擊】 (Lv30, UnlockLink 0); Action 34613 參之牙【背裂】 (Lv30, UnlockLink 0); Action 34616 貳之大牙【猛襲】 (Lv40, UnlockLink 0); Action 34617 貳之大牙【疾速】 (Lv45, UnlockLink 0); Action 34618 參之大牙【亂擊】 (Lv50, UnlockLink 0); Action 34619 參之大牙【亂裂】 (Lv50, UnlockLink 0)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | MEASURED-STATIC | filler 0xe80830[5] = u8[g+0x8]<br>cost check primary:87 (0x89c8f0) reads byte+0x8 for 34633 飛蛇之尾 [UNVERIFIED: case-slice heuristic]<br>cost check secondary:73 (0x89e003) reads byte+0x8 for 35920 蛇尾術, 35921 雙牙連術, 35922 雙牙亂術 [UNVERIFIED: case-slice heuristic] | ViperGauge.RattlingCoilStacks (byte) |
| 3 | 0x9 | yes | MEASURED-STATIC | filler 0xe80830[12] = u8[g+0x9]<br>cost check secondary:73 (0x89e003) reads byte+0x9 for 35920 蛇尾術, 35921 雙牙連術, 35922 雙牙亂術 [UNVERIFIED: case-slice heuristic] | ViperGauge.AnguineTribute (byte) |
| 4 | 0xa | yes | MEASURED-STATIC | filler 0xe80830[8] = u8[g+0xa]<br>cost check primary:88 (0x89c921) reads byte+0xa for 34626 祖靈降臨 [UNVERIFIED: case-slice heuristic] | ViperGauge.SerpentOffering (byte) |
| 5 | 0xb | yes | MEASURED-STATIC | cost check secondary:136 (0x89ed5e) reads byte+0xb for 34606 壹之牙【咬創】, 34607 壹之牙【穿裂】, 34614 壹之大牙【咬創】 [UNVERIFIED: case-slice heuristic] | ViperGauge.DreadCombo (DreadCombo) |
| 6 | 0xc | yes | MEASURED-STATIC | cost check secondary:136 (0x89ed5e) reads byte+0xc for 34606 壹之牙【咬創】, 34607 壹之牙【穿裂】, 34614 壹之大牙【咬創】 [UNVERIFIED: case-slice heuristic] | - |
| 7 | 0xd | yes | UNKNOWN | - | - |
| 8 | 0xe | yes | MEASURED-STATIC | filler 0xe80830[14] = u16[g+0xe]<br>cost check secondary:135 (0x89ec6d) reads word+0xe for 34620 壹之蛇【強碎】, 34623 壹之大蛇【強碎】, 34626 祖靈降臨 [UNVERIFIED: case-slice heuristic]<br>per-frame tick vf[2] | ViperGauge.ReawakenedTimer (ushort) |
| 9 | 0xf | yes | UNKNOWN | - | - |
| 10 | 0x10 | yes | REF | - | ViperGauge.SerpentComboState (byte) |
| 11 | 0x11 | yes | UNKNOWN | - | - |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe80830[0] <- 0x8b3400: Action 34610 參之牙【側擊】 (Lv30, UnlockLink 0)
- 0xe80830[1] <- 0x8b3320: Trait 528 飛蛇之魂 (Lv82, ClassJob 41, quest 0)
- 0xe80830[6] <- 0x8b3350: Trait 530 飛蛇之魂效果提高 (Lv88, ClassJob 41, quest 0)
- 0xe80830[7] <- 0x8b3390: Trait 531 祖靈之魂 (Lv90, ClassJob 41, quest 0)
- 0xe80830[13] <- 0x8b33c0: Trait 533 祖靈之魂效果提高 (Lv96, ClassJob 41, quest 0)

### PCT 42

- gauge class vtable `0x2056b90`; vf[1] create-copy `0x8b4290`, vf[3] update-copy `0x8b42c0`, vf[2] tick `0x8b42b0`, vf[9] registration `0x8b42e0`; object size 0x10 (zeroed by 0x8b4e00).
- payload bytes copied: [2, 3, 4, 5, 6, 7] (p2..+4->g0x8, p6..+2->g0xc)
- client per-frame tick writes: none
- ClassJob 42 PCT: HUD allowed by 0xef37c0 = True; addon id 0x243 (JobHudRPM0, JobHudRPM1, names INFERRED from registry order); number-array fillers ['0xe80a70']
- traits registered by vf[9] (0x9e5b00): Trait 537 調色值 (Lv60, ClassJob 42, quest 0); Trait 538 顏料魔法效果提高 (Lv80, ClassJob 42, quest 0); Trait 542 調色板效果提高 (Lv90, ClassJob 42, quest 0); Trait 545 彩繪效果提高IV (Lv96, ClassJob 42, quest 0)
- statuses registered by vf[9] (0x9e5d60, queried by 0x9e6310): Status 3674 減色混合; Status 3691 色調反轉; Status 3675 乙太色調; Status 3676 乙太色調II; Status 4100 乙太色調; Status 4101 乙太色調II; Status 4102 減色混合; Status 4105 絨球彩繪; Status 4106 翅膀彩繪; Status 4107 獸爪彩繪; Status 4108 尖牙彩繪; Status 4124 絨球素描; Status 4125 翅膀素描; Status 4126 獸爪素描; Status 4127 尖牙素描
- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): Action 34664 絨球彩繪 (Lv30, UnlockLink 0); Action 34668 重錘彩繪 (Lv50, UnlockLink 0); Action 34669 星空彩繪 (Lv70, UnlockLink 0); Action 34686 油性坦培拉塗層 (Lv88, UnlockLink 0); Action 34651 勁風之綠 (Lv5, UnlockLink 0); Action 34657 中勁風之綠 (Lv35, UnlockLink 0); Action 34652 水花之藍 (Lv15, UnlockLink 0); Action 34658 中水花之藍 (Lv45, UnlockLink 0); Action 34654 巨岩之純黃 (Lv60, UnlockLink 0); Action 34660 中巨岩之純黃 (Lv60, UnlockLink 0); Action 34655 雷電之品紅 (Lv60, UnlockLink 0); Action 34661 中雷電之品紅 (Lv60, UnlockLink 0)

| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |
|---|---|---|---|---|---|
| 2 | 0x8 | yes | MEASURED-STATIC | cost check primary:91 (0x89ca11) reads byte+0x8 for 34683 減色混合 [UNVERIFIED: case-slice heuristic]<br>cost check secondary:73 (0x89e003) reads byte+0x8 for 34689 動物彩繪, 34690 武器彩繪, 34691 風景彩繪 [UNVERIFIED: case-slice heuristic] | PictomancerGauge.PalleteGauge (byte) |
| 3 | 0x9 | yes | MEASURED-STATIC | cost check secondary:73 (0x89e003) reads byte+0x9 for 34689 動物彩繪, 34690 武器彩繪, 34691 風景彩繪 [UNVERIFIED: case-slice heuristic] | - |
| 4 | 0xa | yes | MEASURED-STATIC | cost check primary:92 (0x89ca5f) reads byte+0xa for 34662 神聖之白, 34663 隕星之黑 [UNVERIFIED: case-slice heuristic]<br>cost check secondary:139 (0x89efb4) reads byte+0xa for 34678 重錘敲章 [UNVERIFIED: case-slice heuristic] | PictomancerGauge.Paint (byte) |
| 5 | 0xb | yes | MEASURED-STATIC | filler 0xe80a70[6] = cmovne(0\|4; ('test', 'u8[g+0xb]', 8))<br>filler 0xe80a70[7] = ((u8[g+0xb] shr 4) and 1) | PictomancerGauge.CanvasFlags (CanvasFlags) |
| 6 | 0xc | yes | MEASURED-STATIC | filler 0xe80a70[4] = cmovne(0\|1; ('test', 'u8[g+0xc]', 16))<br>filler 0xe80a70[5] = cmove((cmove(((u8[g+0xc] and 1) or 2)\|(u8[g+0xc] and 1); ('test', 'u8[g+0xc]', 16)) or 4)\|cmove(((u8[g+0xc] and 1) or 2)\|(u8[g+0xc] and 1); ('test', 'u8[g+0xc]', 16)); ('test', 'u8[g+0xc]', 16))<br>cost check primary:95 (0x89cb8b) reads byte+0xc for 34676 莫古利激流 [UNVERIFIED: case-slice heuristic] | PictomancerGauge.CreatureFlags (CreatureFlags) |
| 7 | 0xd | yes | UNKNOWN | - | - |

Client-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):

- 0xe80a70[0] <- 0x8b41a0: Action 34664 絨球彩繪 (Lv30, UnlockLink 0)
- 0xe80a70[1] <- 0x8b4200: Action 34668 重錘彩繪 (Lv50, UnlockLink 0)
- 0xe80a70[2] <- 0x8b4230: Action 34669 星空彩繪 (Lv70, UnlockLink 0)
- 0xe80a70[3] <- 0x8b41d0: Trait 545 彩繪效果提高IV (Lv96, ClassJob 42, quest 0)


Field tag totals over all gauge classes: {'MEASURED-STATIC': 92, 'REF': 11, 'UNKNOWN': 41}


## 6. Wave-1/2 payloads in plain terms (what the server sends)

16-byte ActorGauge payload: `[0] ClassJob, [1] 0, [2..] data`. Offsets below are payload offsets.

### THM 7 / BLM 25 (元素量譜; BLM also 星極量譜 = `JobHudBLM1`, Hud 103)

| payload | size | meaning | HUD index (filler `0xe7f170`) | tag |
|---|---|---|---|---|
| 2 | u16 | Enochian/Polyglot timer, ms, counted down by the client; shown against 30000 (ActionParam 27) | [10] value, [11] max | MEASURED-STATIC (tick `0x8adb40`) |
| 4 | i8 | +1..+3 Astral Fire, -1..-3 Umbral Ice, 0 none | [5] stacks, [17] fire?, [1] element active (with hearts) | MEASURED-STATIC |
| 5 | u8 | Umbral Hearts 0..3 | [9] | MEASURED-STATIC |
| 6 | u8 | Polyglot stacks | [12]; spender check `0x89c40b` | MEASURED-STATIC |
| 7 | u8 | bit0 Enochian active, bit1 Paradox, bits 2..4 Astral Soul 0..6 | [2] enochian, [14] paradox, [18] astral soul; Flare Star check `0x89cfca` | MEASURED-STATIC |
| 3, 8..15 | - | unused (byte 3 is copied but never read) | - | UNKNOWN (unused) |

Client-side caps/gates: stacks cap [6] = 1 / 2 (trait 458 Lv20) / 3 (trait 459 Lv35); Polyglot enabled [3] = trait 174 (Lv70, **quest 68128**); Polyglot max [13] = 1 / 2 (trait 297 Lv80) / 3 (trait 615 Lv98); Paradox enabled [4] = trait 465 (Lv90); Astral Soul enabled [16] = trait 616 (Lv100). No element duration exists in this build (indices 7/8 never written). Enochian visible = server bit0 (trait 460 天語 Lv56, quest 67217, is not read by the client).

### GLA 1 / PLD 19 (忠義量譜, `JobHudPLD0`)

| payload | size | meaning | HUD index (`0xe7e870`) | tag |
|---|---|---|---|---|
| 2 | u8 | Oath Gauge 0..100 | [2] value, [3] = 100; spender check `0x89ca49` (types 41) | MEASURED-STATIC |
| 4 | u16 | Confiteor combo timer (REF name) | - | REF |
| 6 | u8 | Confiteor step 1..3 (highlights 25748/25749/25750 via `vf[6]` `0x8ac270`) | - | MEASURED-STATIC (vf6) |
| 3, 7 | - | copied, not read (5 is the high byte of the u16 at 4) | - | UNKNOWN |

Gates: [0] stance gem lit = Status 79 鋼鐵信念 on the player (registered status); [1] Oath bar shown = Action 3542 盾陣 available (Lv35, **UnlockLink 66592**; JobHudManual instead names Trait 209 忠義精通 Lv35, quest 66592: same level and quest, different row); [4] stance gem shown = Action 28 鋼鐵信念 available (Lv10).

### MRD 3 / WAR 21 (獸魂量譜, `JobHudWAR0`)

| payload | size | meaning | HUD index (`0xe7ebd0`) | tag |
|---|---|---|---|---|
| 2 | u8 | Beast Gauge 0..100 | [2] value, [3] = 100; spender check type 22 | MEASURED-STATIC |

Only payload byte 2 is copied (`vf[1]` `0x8aca00`). Gates: [0] Status 91 守護 on the player; [1] bar shown = Trait 249 獸魂 (Lv35, **quest 66586**, ClassJobCategory 22 = WAR only in TC, so a MRD of any level shows the stance gem but never the Beast bar); [4] Action 48 守護 available (Lv10).

### CNJ 6 / WHM 24 (百合花莖量譜, `JobHudWHM0`; CNJ has no HUD)

| payload | size | meaning | HUD index (`0xe7f050`) | tag |
|---|---|---|---|---|
| 4 | u16 | lily timer ms, **counted up** by the client in combat (cap 20000 = ActionParam 69) | [4] value, [5] max | MEASURED-STATIC (tick `0x8ad370`) |
| 6 | u8 | Lilies 0..3 | [2]; spender check type 57 | MEASURED-STATIC |
| 7 | u8 | Blood Lily 0..3 | [3]; spender check type 56 | MEASURED-STATIC |
| 2, 3, 8, 9 | - | copied (8 bytes), not read (5 is the high byte of the u16 at 4) | - | UNKNOWN |

Gates: [0] lily gauge = Trait 196 神秘百合 (Lv52, **quest 67256**); [1] blood lily = Trait 309 安慰之心效果提高 (Lv74). The client only advances the timer itself; the lily count only changes when the server sends a new gauge.

## 7. Biggest unknowns

1. **In-session class change of the displayed actor** (CharacterData +0x2a): no analysed packet writes it; without it the HUD stays closed after an ActorGauge for another ClassJob. Re-zone (new PlayerSpawn with the new class) is the fallback.
2. **Status-registry refresh** (`PlayerState+0x890`): which packet/path updates the per-status bytes queried by `0x9e6310` (stance gems, PvP elements). INFERRED from the StatusManager; verify live with Status 79/91.
3. **Secondary cost type 48 polarity** (Blizzard IV/Freeze/Umbral Soul) and where Fire IV/Despair/Flare/Paradox usability is enforced (secondary 49 and Paradox's primary 76 have no gauge read in the two switches; `0x8a2fe0` undecoded).
4. **Number-array index meanings for non-wave jobs**: indices and sources are MEASURED; names are only REF (ClientStructs `AddonJobHud*.cs` data structs do not follow index order, e.g. WAR).
5. **ACN aetherflow** (`0xe7f7b0` accepts ACN but reads SCH layout; ACN HUD group has no `ACN0`).
6. **JobHudManual kind 3** ids and the Hud ids for VPR/PCT kind-3 rows.
7. Cost-type cases outside the wave jobs are a case-slice heuristic (`costcases.json`): re-run `s25_costflow.py` with their types before relying on them.
