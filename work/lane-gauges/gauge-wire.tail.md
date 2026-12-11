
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
