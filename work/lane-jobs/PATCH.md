# lane-jobs: per-class progression data, hotbar, gauge, companion rendering (offline preparation lane)

Scope: engineering checks only. Nothing here was run against the game, the rules host or a socket; no live file was written.
Everything lives under `work/lane-jobs/`. Evidence tiers: MEASURED = read from a local TC sheet / repo file / exe-derived doc in this repo;
REFERENCE = public source named in the repo docs; INFERRED = ours; implementation_choice = a decision proposed here.

## 0. Files

| Path | What |
|---|---|
| `gen_progression.py` | generator (reads TC sheets through `tools/job_audit/local_excel.py`, plus `data/jobs`, `items`, `catalogue`); writes only under `changed/` |
| `changed/data/original-client/progression/{GLA,PGL,MRD,LNC,ARC,CNJ,THM,ACN,ROG}.json` | per class: `actions` (TC Action rows Lv1..50, class + job + role, names verbatim, same 13 fields as `thm-progression.json` plus `owner/usableBy/range/actionCombo/rulesImplemented/rulesAbilities`), `traits` (TC Trait), `byLevel`, `hotbar` (class and each job), `gauge`, `jobs[].jobStone`, `clientGates`, `companionLook`, `rules.models` |
| `changed/data/original-client/progression/later-jobs.json` | MCH DRK AST SAM RDM BLU GNB DNC RPR SGE VPR PCT: action id/name/level 1..100 (data only) |
| `changed/data/original-client/level-health.json` | live file + `SMN`, `SCH`, `NIN` rows (see 5.3) |
| `hotbar_dat.py` | HOTBAR.DAT decoder / slot patcher (format measured from two files, see 1) |
| `make_patches.py`, `patches/*.patch`, `changed/work/...`, `changed/src/...` | patched copies of `bridge_front.py`, `level_packets.py`, `Program.cs` and unified diffs against the live text; `baseline.sha256` = hashes of the live bytes they were built from |
| `test_jobs_data.py` | 190 pure-Python checks (all pass); writes `rules-vs-sheet.json` |

Regenerate: `python -B work/lane-jobs/gen_progression.py && python -B work/lane-jobs/make_patches.py && python -B work/lane-jobs/test_jobs_data.py`.
`thm-progression.json` is untouched; `THM.json` reproduces its 16 rows exactly (regression check) and adds the job rows (BLM) and traits.
Job-only rows are tagged `owner: job`; role actions `owner: role` (usable per `usableBy`). Levels are 1..50 as in the THM file.

## 1. Why the new character's hotbar is empty (and what that does and does not explain)

Evidence:
- No packet in `zone_c.py`, `bridge_front.py`, `e3_exp.py`, `inventory_*` sends hotbar contents (grep, comments aside). `docs/original-client-features.md` 3.3: hotbar is client-local.
- The client keeps it in `userdata/FFXIV_CHR<content id>/HOTBAR.DAT`. Decoded (XOR 0x31 body, 8-byte records `u32 id, u8 block, u8 bar, u8 slot, u8 slotType`, block = ClassJob row, slotType 1 = Action; layout in `hotbar_dat.py`, MEASURED from the two files only, no checksum found, client acceptance of a patched file UNVERIFIED).
- `...0002/HOTBAR.DAT` (the GLA test character) today already has Fast Blade (9) in block 1 bar 0 slot 0, and the first action of every other ClassJob in its block (block 19 PLD 9, 25 BLM 142, 26 ACN 163, 28 SCH 17869, 29 ROG 2240...). `...0001` is identical except THM/BLM slots 3..7 and bar 10 (extra actions 144, 7560, 25880, 25793, 7562): the only difference between the two files is the THM/BLM hand layout; who wrote it is not recorded.
- Timeline: `...0002` created 2026-12-06 16:40:53, the e11-cm2 screenshot (empty bars 1 and 2, clock 16:41) is from that first login; HOTBAR.DAT was rewritten at 20:53 and 21:31 (later logins). So the file state at the time of the screenshot is unknown. **Mechanism: UNRESOLVED.** Two candidates: (H1) the client writes the default (first action per ClassJob) only when it saves the file and shows it from the second login on; (H2) first-login population is not done by the client. Cheapest discriminator = owner checklist step 3 (second login of the same new character).
- Consequence for auto combat: the auto-cast path does not use the hotbar. The front queues the action with ActorControlSelf 0x750 and the client runs UseAction itself (`play.md` E4 "原生詠唱條"). An empty hotbar therefore does not by itself stop casting; it only hides the GCD sweep and prevents manual play.
- So the layout data is for (a) seeding `HOTBAR.DAT` with `hotbar_dat.py` (offline, before launching the copied client; never overwrite, write a new file, back up the original) and (b) documentation. **No hook for a hotbar packet is proposed because none is known.**

Layouts (implementation_choice: `data/jobs/rotations/<job>.json` order from the lowest level bracket up, then sheet level; 12 per bar, bars 0..1; the owner's THM bar already holds actions above the character level, how the client shows unlearned slots is not recorded here):
GLA 先鋒劍 戰逃反應 暴亂劍 日全蝕 鐵壁 …; MRD 重劈 凶殘裂 狂暴 鐵壁 超壓斧 …; CNJ 巨岩 療傷 勁風 沉靜 醫治 …; LNC 精準刺 貫通刺 龍劍 …; ARC 直線射擊 強力射擊 猛者強擊 毒咬箭 …; ACN 毀滅 卡邦庫爾召喚 守護之光 醫術 …; PGL 連擊 正拳 崩拳 …; THM 火焰 暴雪 星靈移位 雷電 昏亂 催眠 … (full lists: `hotbar.<ABBR>.slots` in each file).

## 2. Per-job readiness (player with automatic casting on the original client)

Rank = how close the player of that class is to working like THM today. "Rules" = `data/jobs/curated/<job>.kit.json` model and `rulesImplemented` count over the Lv1..50 rows of that class file. Class phase = Lv1..29 (class stays until the job quest + crystal at Lv30).

| # | Class (jobs) | Creatable | Rules model, rows implemented | Client-side blockers seen in the sheet data | Readiness |
|---|---|---|---|---|---|
| 1 | CNJ (WHM) | yes | healer-v1, 19/21 (Cure/Stone/Aero cast-time spells, range 25/30) | none at Lv1..29 in the cost columns; 6 quest-gated rows (UnlockLink); friendly-target heals go through the utility intent path | highest: ranged cast-time spell like THM; the existing stand-off (16-18 m) already fits |
| 2 | ARC (BRD) | yes | outline-v1, 17/21 | Straight Shot (98) PrimaryCostType 102 (unknown meaning) at Lv2; BRD gauge/songs unmeasured | high at Lv1 (Heavy Shot 97 plain), uncertain from Lv2 |
| 3 | ACN (SMN, SCH) | yes | outline-v1 (SMN) / healer-v1 (SCH), 23/42 | Ruin 163 plain; Summon Carbuncle 25798 / Eos 17215 not in the rules (no pet); cost types 71 (gems) and 30 (Aetherflow) | medium: Ruin loop works in principle, no pet |
| 4 | MRD (WAR) | yes | tank-v1, 22/22 | Lv1..29 clean; Beast Gauge cost (type 22, Lv35+ Inner Release family 49/51) needs a gauge | **melee: blocked by stand-off, see 3a** |
| 5 | GLA (PLD) | yes | tank-v1, 21/22 (only 27 保護 missing) | Lv1..29 clean; Oath cost (type 41, 27/3542) from Lv35 | **melee: blocked by stand-off, see 3a** |
| 6 | LNC (DRG) | yes | outline-v1, 13/19 | combos 4, positionals unmodelled in Lv1..29 rules; 83 龍劍 / 94 / 36951 missing | melee + 3a |
| 7 | PGL (MNK) | yes | outline-v1, 12/22 | **Bootshine 53, True Strike 54, Snap Punch 56: PrimaryCostType 101, value 577 at Lv1** (unknown requirement, probably a form/status); chakra (type 28) from Lv15; forms and positionals not in the rules | lowest of the creatable classes: the first GCD may be refused by the client |
| 8 | ROG (NIN) | **no** (ItemStartingWeapon 0, StartingTown 0) | outline-v1, 10/22 | Ninjutsu 2260 cost type 10 / status 496, 2258 type 101/586; mudra/Ninki not in the rules | not playable from character creation; companion only |
| - | THM (BLM) | yes | elemental-v1, 22/22 | working reference | done |

## 3. Gap table (what is missing to let the player play each class with automatic casting)

Applies to every non-THM player class:
- **3a. Melee stand-off (MEASURED from code, not yet from a run).** The rules emit a client intent only if the target is within `range - min(2.5, 0.1*range)`: for `gla.fast_blade` `rangeMeters` 3 gives 2.7 m centre distance (`ClientTimed.cs` `ClientIntentRestriction`, constants at l.42/44/54). The OriginalFront player roams/approaches to a stand-off of 18 m / 16 m (`Program.cs` `RoamStandOff = 18` l.718, `ApproachStandOff = 16`, `ApproachReach = 20` l.788). A melee player therefore never gets an intent: this fits "no automatic combat" for GLA. Needs a per-class stand-off (about 2.5 m for melee) and a range rule that adds the target hit radius the client uses (the client tests range + both hitbox radii, `ClientTimed.cs` doc l.36-44). Positionals (PGL/LNC/ROG) are separate.
- **3b. Gauge/resource cost types.** Types other than 3 (MP) and 0 are checked by the client against client state. Only type 10 = status is measured (Thunderhead 3870 -> `bridge_front.REQUIRED_STATUS`). Per class the rows are listed in `clientGates.nonMpCost`: PGL 101/577, 28; ARC 102; MRD 22; GLA/PLD 41; ACN/SMN/SCH 30, 71; NIN 101, 10, 4. Each needs its meaning measured (exe `0x89ba60`-> `0x89cffc` path used for type 10) and either a status entry (`EmitStatuses`/`StatusEffectList`) or a gauge packet.
- **3c. Quest-gated actions.** `clientGates.questGated` lists every row with `UnlockLink` (e.g. GLA 24 投盾 65798, 29 深奧之靈 66591; ACN 25805 火神召喚 66627). The client refuses them until its own quest-complete flag is set; the packet that sets it is UNKNOWN (`play.md` E5 gap 8, THM Scathe/Manaward). Hotbar-only work cannot fix it.
- **3d. Combos.** `clientGates.combo` (GLA 3, MRD 4, LNC 4, ROG 2). The rules own the combo state. Whether the unmodified client blocks a combo follow-up when it has no combo state is UNMEASURED (no combo packet was ever sent). Measure with the first Fast Blade -> Riot Blade pair.
- **3e. Instant weaponskills.** Cast-less actions (`instantWeaponskills`: GLA 7, PGL 9, MRD 9, LNC 7, ARC 6, ROG 5) take the "no 0x750 ActorCast echo" path that is documented but never run live (`play.md` E4 "瞬發動作"; only the oGCDs of THM ran). Weaponskill GCD uses `Attribute[45] SkillSpeed`, which `level_packets.player_stats` fills at BaseSpeed (MEASURED formula, so factor 1000 holds); not run for a non-THM job.
- **3f. Auto-attack.** The rules auto-attack (`AutoAttack.cs`, ids 7/8) is host-side damage; no client-side auto-attack state is started for a player. UNMEASURED whether the client needs one.
- **3g. Weapon.** `JobWeaponReady` ("weapon-job-mismatch") depends on the career's equipped weapon: charamake gives the TC starter weapon (`test_charamake.py` 45/45), so only the job-stone switch at Lv30 can break it.
- **3h. HP/MP of the new player.** Town select returns hp 0 / mp 0 and the zone side shows 100 / 10000 (`charamake.md` gap 7).

Per class extras:
- GLA/PLD: tank-v1 + `oath` resource (PLD) has no client gauge; Provoke/Shirk are role rows.
- MRD/WAR: `beastGauge` resource; Berserk/Infuriate rows need the type-22 cost resolved.
- LNC/DRG: no resource in the kit; Dragoon gauge (Life of the Dragon, Firstminds' Focus) not modelled. 
- PGL/MNK: forms (Opo-opo/Raptor/Coeurl), chakra, positionals: none modelled; `positional/positionalPotency` keys exist only in `pugilist-starter.json`.
- ARC/BRD: `repertoire` resource exists; songs have `BardSong.cs`; ARC Straight Shot type 102 open.
- CNJ/WHM: `lily`, `bloodLily` resources; Raise needs the party/utility path (works for companions).
- ACN/SMN: aetherflow in the kit, **no pet summon at all in the rules** (25798/25802-25807 absent from every catalog); pet spawn needs 5.4 (below). SCH: Eos (17215 朝日召喚) absent; fairy gauge unmodelled.
- ROG/NIN: mudra system (2259/2261/2263 印 + 2260 忍術), Ninki, Huton: none in the rules; ROG is not creatable.

## 4. Gauge: which JobGauge packet layout applies

Only the THM/BLM layout is documented and MEASURED (`gauge_packets.py`: ActorGauge 987, 16 bytes, byte 0 = ClassJob, THM 7 and BLM 25 share one gauge class). The exe handler is generic: `0x8b4bd0` builds a gauge per ClassJob via the switch `0x8b4ff0 (ClassJob-1)`, then copies payload bytes 2..7 into the gauge object (gauge field offset - 6 = payload offset). No other job's layout is in this repo, no ClientStructs checkout is local, and none was typed from memory.

| Job | Layout | Status | Rules resource that would feed it |
|---|---|---|---|
| THM, BLM | stance i8 @4, hearts @5, polyglot @6, flags @7, timer u16 @2 | documented (`gauge_packets.actor_gauge_blm`) | `astralFire`, `umbralIce`, `umbralHearts`, `polyglot`, `paradox`, `enochian` (Program.cs `type = "gauge"` l.1549) |
| PLD | unknown | unknown | `oath` |
| WAR | unknown | unknown | `beastGauge` |
| GLA MRD PGL LNC ARC CNJ ACN ROG | the class phase has no gauge in the client (assumption INFERRED, not checked) | n/a | - |
| MNK | unknown | unknown | none in the kit (chakra/forms/Nadi unmodelled) |
| DRG | unknown | unknown | none |
| BRD | unknown | unknown | `repertoire`, `BardSong.cs` state |
| WHM | unknown | unknown | `lily`, `bloodLily` |
| SMN | unknown | unknown | `aetherflow` (no pet/attunement state) |
| SCH | unknown | unknown | `aetherflow` (no fairy gauge) |
| NIN | unknown | unknown | none |

Measurement recipe (offline, on the exe copy `work/original-client-study/ffxiv_dx11.exe`, like the BLM study): per ClassJob read the vtable chosen at `0x8b4ff0`, its vf[1] copy routine and the HUD filler (`0xe7f170` is the BLM one) to get field offsets and sizes. Until then: keep `ELEMENTAL_GAUGE_CLASSES` (THM/BLM only). Optional experiment, UNMEASURED, safe to skip: `gauge_packets.actor_gauge(class_job)` (generic zero-data packet) in `after_spawn` so the manager has the right ClassJob; whether the client then opens an empty HUD or logs an error is unknown.
Rules side for the Program.cs gauge message: `ResourceView` (JobResources.cs) already exposes every kit resource generically (`resources` view); the emit at l.1549 only copies the BLM fields. A generic `{type: "gauge", jobId, resources: {...}}` is the hook once layouts exist.

## 5. Companions: what is wrong, exact fields

### 5.1 Missing job icon (SCH, NIN; also SMN, MCH...)
- `bridge_front.py` l.79-80 `CLASSJOB` has no `SMN`, `SCH`, `NIN` (and no later job). `CLASSJOB.get(job, 0)` therefore yields **class 0** in: the NpcSpawn class byte (CommonSpawn +0x77, `e3_exp.p_npc_spawn` l.86, call at `bridge_front.py` l.979), the PartyList class byte (+0x55, `e3_exp.p_party_list` l.166, call at l.1645 in `_send_partylist`) and the ally StatusEffectList class (l.1043). PLD (19) is in the table, hence its icon. ClassJob ids used: SMN 27, SCH 28, ROG 29, NIN 30, MCH 31 ... PCT 42 (catalogue `job-quests.json`, TC ClassJob). Also `BASE_CLASS` (l.90) lacks 27, 28, 30 (affects only the helper-row DataId path `dataid()`; `DAWN_ROW_BY_CLASSJOB` l.89 has no entry for 26 ACN or 29 ROG either, falls back to `e3_helper_dataid`).
- Fix: patch `patches/work__original-client-run__bridge_front.py.patch`.

### 5.2 Look (all companions of jobs without a LOOK row look like gladiators)
- `LOOK_BY_JOB` (l.83-84) knows GLA PLD MRD WAR CNJ WHM ARC BRD THM BLM only; **PGL MNK LNC DRG ACN SMN SCH ROG NIN** fall back to `'1002296'` (懦弱的劍術士, a Gladiator quest NPC). `look()` (l.118-124) then takes the weapon and armour from that ENpcBase row, so SCH wears a sword and shield, NIN too.
- Only 10 generic ENpcBase rows exist in `appearance-tc.json` (`companionCandidates`: 1010355 面色蒼白的劍術士, 1010356 精疲力盡的幻術士, 1010357 不負責任的弓術士, 1010358 步履蹣跚的咒術士, 1002296 懦弱的劍術士, 1000515 剛毅的幻術士, 1005993, 1004703, 1008798, 1005694); none is a lancer/pugilist/arcanist/scholar/ninja, so the body can stay generic and the **weapon and class-specific gear** come from `companionLook` (per class and job, levels 1,5,10..50): real TC Item rows from the class's shop/quest pools, class-specific `ClassJobCategory` only (the recommended Lv1 set in `starter-and-progression.json` uses all-class glamour items 陸行鳥套裝 / 遠征航空帽, which are filtered out here, so low levels get the weapon only). Packing: weapons = `ModelMain` raw u64 & 0xFFFFFFFFFFFF (as `weapon_u64`); armour = `raw & 0xFFFF | ((raw>>16)&0xFF)<<16` **INFERRED** (items.json modelNote); Waist has no spawn slot, RingRight/RingLeft map to `RightRing/LeftRing` of `GEAR_SLOTS`.
- Examples (data): ACN Lv1 風化魔導書 item 2142 (raw 4295034540, no off hand); ROG/NIN Lv1 風化小刀 item 7952 (main and off-hand both raw 30066935561: the off-hand model is the dagger's `subModel`); GLA Lv1 風化短劍 1601 + 雙蛇紋章盾 (off hand chosen by the same ilvl/level rule); MRD Lv1 風化戰斧.
- Fix: patched `look(job, level)` + `look_gear`, call site l.976 passes `m.get('level')`.

### 5.3 HP shows 1000 (SCH, NIN; SMN)
- `level-health.json` `maxHp` holds 16 keys (GLA..BLM, ACN, ROG) and **no SMN, SCH, NIN**; `Bridge.LoadLevelHealth` (`Program.cs` l.194-203) returns `: 1000` for an unknown job, which becomes `hp`/`hpMax` in the spawn (`Program.cs` l.1503) and then the PartyList `hp/hp_max` (`e3_exp.p_party_list`, @0x44/0x48). The same floor of 1000 also applies below Lv15 for every job (table values below 1000 are 1000: `floor` note in the file), so a Lv5 party shows 1000 for all.
- Fix: `changed/data/original-client/level-health.json`: SMN and SCH = the other HpModifier-105 row (WHM/BLM/BRD/PGL all share it, so this is exact), NIN (HpModifier 108, no equal row) = implementation_choice approximation `max(1000, round10(10*(12+6.625*(L-1)))*108//100)`; the same method reproduces ROG's row within 10 HP (check in the test). The formula in the file header does not reproduce its own table (525 of 800 values differ), so it was not used.
- Separate: `_send_partylist` runs on `party`/`status` events, not on `r_hp` (l.1001-1038): the list's HP is only as fresh as the last status/party message while the actor itself gets UpdateHpMpTp. Whether the client list tracks the actor's HP is not measured; hook = call `_send_partylist` (rate-limited) from `r_hp` for allies.

### 5.4 Fairy / pet
- Spawn side: `e3_exp.p_party_list` writes INVALID at +0x3c (pet entity id), `bridge_front` never spawns a pet actor, and the rules summon nothing (SCH 17215 朝日召喚 Lv4 cast 1.5 s cost type 3 value 2; ACN 25798 卡邦庫爾召喚 Lv2 cast 1.5 s; 25802-25807 gems/primals: none appears in `abilities[].sourceActionIds` of any `data/jobs/*.json`).
- Names found in the local BNpcName sheet (names only; this is not placement or model evidence): 1398 朝日小仙女, 1399 夕月小仙女, 1400 卡邦庫爾-黃寶石, 1401 卡邦庫爾-綠寶石, 4149 / 5478 卡邦庫爾-紅寶石, 2095 -琥珀石 etc.
- **Unresolved:** the Pet/PetMirage rows and the BNpcBase/ModelChara that bind a summon to its model are not in `named_tables/exd` (no `Pet.exh`); `ModelChara.exh` exists but nothing links a Pet to it locally. Checked: BNpcName substrings (歐斯, 塞勒涅, 卡邦, 朝日, 小仙女), `ls named_tables/exd | grep -i pet`. Needed for an NpcSpawn of the pet: BNpcBase + ModelChara + owner = the companion's actor id (`p_npc_spawn(owner=...)` exists), battalion, and the pet entity id in the party row. Do not invent the binding; record and continue.

## 6. Hook points (by function; diffs are built, not applied)

Baselines (live bytes the patches were built from; re-run `make_patches.py` if `test_jobs_data.py` prints `LIVE FILE CHANGED`):
```
78f7285d58109c9da8bff6626a99d387ea79d8c639cffbb2fd0a07d70a4c78fa  work/original-client-run/bridge_front.py   (LF)
6201c91eec9f0904d346cf3f4f4c1f8b2c53dacf29d25a4651a9cb02c938ad1d  work/original-client-run/level_packets.py  (LF)
cb014335062ca73286cc6c67ab60878450f76086d8c2148bd434fa783e9eec72  src/Reimagined.OriginalFront/Program.cs    (LF)
b24fc76f450e22cfb53f3068015f65d8c5c4cd5d133bb9b8ac9ece8c9d363595  data/original-client/level-health.json     (CRLF)
```
(`zone_c.py` is CRLF, `gauge_packets.py` LF; neither is patched.) `bridge_front.py` and `Program.cs` were seen growing while this lane ran, so hashes must be re-checked before applying.

| File / function | Change | Status |
|---|---|---|
| `bridge_front.py` `CLASSJOB`, `BASE_CLASS` | add SMN SCH NIN and later jobs | patched copy parses (ast), not run |
| `bridge_front.py` `look()`, new `look_gear()`, call in `r_spawn` | per-job weapon/gear from `progression/<CLASS>.json` `companionLook` | parses, not run |
| `level_packets.py` `class_progression()`, `actions_by_level()`, `CLASS_OF_JOB` | generic loader next to `thm_actions_by_level` (unchanged); `_regen` untouched | parses, not run |
| `Program.cs` `LoadSheetActions` | also read `progression/*.json` (sheet cast/recast vs rules for all jobs) | **not compiled**; the Python replica finds 0 mismatches (`rules-vs-sheet.json`) |
| `data/original-client/level-health.json` | SMN SCH NIN | data, test-checked |
| `data/original-client/progression/*.json` | new data | test-checked against the TC sheet |

Hooks described but not written (need owner decisions or measurement):
1. `Program.cs` `RoamStandOff`/`Approach()`/`ApproachStandOff`: take the stand-off from the player's job (melee about 2.5 m, ranged 16-18 m); `ClientTimed.cs` `ClientIntentRestriction`: use the melee range plus hit radius for `rangeMeters <= 6`. 
2. `Program.cs` `EmitStatuses`: status entries for the type-10 costs of other jobs once identified (`clientGates.nonMpCost`).
3. `bridge_front.after_spawn` / `r_gauge` and `Program.cs` gauge emit: generic resources view -> per-job packet builders in `gauge_packets.py`, after measurement (4).
4. Hotbar: write `HOTBAR.DAT` with `hotbar_dat.py` before launch (`Play-Original.ps1` already copies userdata per character; the content id of a new character is only known after the rules create it, so seeding must run after character creation and before the second login), optional.
5. Job-stone switch at Lv30 (`jobs[].jobStone` in each file: quest id/name, crystal item, hotbar block `from -> to`; the block of the job (PLD 19, BLM 25...) holds its own bar). Packets on switch: `UpdateClassInfo` with the job id, `PlayerStats(class_job=job)`, gauge for the job, class byte of the local spawn (CommonSpawn +0x77, how the client re-reads it UNMEASURED); `features.md` 3.1 row "Job change by weapon swap" is UNTESTED. The switch is triggered only by the rules' career `SelectedJobId` (job quest + crystal, `data/jobs/job-promotions.json`); a run-level offer never grants a permanent job (AGENTS.md). Note the THM file already mirrors block 7 into block 25.
6. Party list: `r_hp` should refresh `_send_partylist` for allies (5.3).

## 7. Checks written

`work/lane-jobs/test_jobs_data.py` (190 checks, 0 failures, no sockets, nothing started): every action id exists in the TC Action sheet with identical name/level/cast/recast/UnlockLink; levels 1..50; `byLevel` ascending, complete, consistent; owner/usableBy; hotbar <= 12 per bar and <= 2 bars, unique, visible to the job, hotbar + overflow = all visible rows; hotbar block = ClassJob row; job stone has quest, level 30 and crystal; THM regression against `thm-progression.json` (13 fields); level-health rows (SMN/SCH exact, existing rows untouched, NIN approximation error 10 HP on ROG); companionLook items real, class-specific, level-appropriate; later jobs; HOTBAR.DAT decode/encode byte-identical on both files, GLA layout applies in memory and reads back, unknown slot rejected; patched copies parse; baseline drift report; no socket import. Information lines: rules-vs-sheet mismatches 0; NIN approximation error.
Not done: compiling `Program.cs`; running `test_bridge.py`, `test_zone_c.py` or `--self-test` (they start sockets/servers; not allowed in this lane); any client run.

## 8. 擁有者檢查表（實機，依序）

先備份 `work\original-client-run\userdata`。以下每一步都記下結果；沒有做過的不要當作已驗證。

1. 套用修補（協調者合併 `patches\` 與 `changed\data\` 後）重新啟動 `Play-Original.cmd`。
2. 依序建立八個起始職業各一隻：劍術士、格鬥士、斧術士、槍術士、弓箭手、幻術士、咒術士、秘術士。**不能建立盜賊**（不可建立，TC 的 ClassJob 沒有起始武器與起始城）；忍者要之後由規則端的職業任務與水晶取得。
3. 每個新角色第一次進世界時看熱鍵列：第 1 列第 1 格是否有該職業的第一個技能（劍術士：先鋒劍；格鬥士：連擊；斧術士：重劈；槍術士：精準刺；弓箭手：強力射擊；幻術士：巨岩；咒術士：火焰／暴雪；秘術士：毀滅）。
4. 登出（關閉遊戲），同一角色**再登入一次**，再看熱鍵列。若第二次才有，記為「預設熱鍵在第二次登入出現」（假設 H1）；若兩次都空，記為 H2，並用 `hotbar_dat.py` 產生檔案（先備份原 `HOTBAR.DAT`）再試。
5. 站在怪物旁（近戰職業要自己走到怪物旁約 3 公尺內），在聊天輸入 `auto on`（或寫入 `play-control.txt`）：是否有第一次自動施放？記下技能名稱、有沒有施放條、傷害浮字、技能列的轉圈、紅字訊息（例如「目標在射程之外。」「無法指定目標。」「MP不足。」）。
6. 近戰職業不靠近、站在原處：是否完全不自動出手（預期：不會出手，對應缺口 3a）？
7. 連按約 2 分鐘：連擊（先鋒劍 → 暴亂劍）是否正常、格鬥士連擊 53 是否被用戶端拒絕（預期可能被拒，PrimaryCostType 101）。
8. 招募同伴（`recruit pld sch nin`、`recruit mnk drg smn`）：隊伍列表是否顯示每個職業的圖示、等級、HP 是否不再是 1000、武器是否合職業（學者的魔導書、忍者的雙刀）、學者有沒有小仙女（預期沒有，缺口 5.4）。
9. 記錄所有「與預期不同」的結果與擷圖檔名，回報給協調者；不要把任何一項寫成已完成。
