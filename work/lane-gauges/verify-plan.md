# Job gauge live verification plan (zero input). Not run yet.

Goal: for each job, check at every stage in `stages.json` that (a) the HUD shows exactly the elements the stage expects and (b) the bytes the client holds match what the server sent. Then check that a spender the server allows is not refused (572). All checks are engineering or client-rendered evidence. They are not human playtesting.

Constraints: no keyboard or mouse input and no display wake. Launch the unmodified copy through the existing route. Binds are loopback only. Read memory only (`gauge_probe.py`, PROCESS_VM_READ). Capture screens with `work/original-client-run/capture_window.py`, a window crop and not the desktop.

## 1. Aids needed (TEST AIDs, labelled and env-gated like `questgrant`, OF_QUEST_TEST_AID=1, through the control file)

| aid | what it sends | exists? | why |
|---|---|---|---|
| `setlevel <lvl>` | `level_packets.levelup_packets` (UpdateClassInfo 126, AC 10, PlayerStats); rules level set to match | builder exists, aid NEW | `0x9e7810` sets PlayerState+0x8c0/+0x8c1, so traits and actions re-evaluate in session. Several level points fit in one launch |
| `questgrant <id>` | QuestCompleteList with the trait/unlock quest | exists | 68128 (BLM Polyglot), 67217, 67256 (WHM lily), 66586 (WAR bar), 66592 (PLD 盾陣) |
| `gauge <hex16>` | raw ActorGauge 987 payload | NEW | drives every byte independently of the rules (layout check) |
| `status <id> <secs>` | StatusEffectList/AddStatus for the player | NEW (status path exists for 165/3870) | stance gems 79/91, MCH 2688, BLM 3870 |
| class change | re-zone with a new PlayerSpawn class, or relog | UNKNOWN which works | THM->BLM in one session; the in-session actor ClassJob packet is unknown (`gauge-wire.md` sec. 7.1) |

## 2. Captures per check

1. Before and after each step, run `gauge_probe.py <pid> <secs> 0.1 logs/gauge_<job>.txt` in the background. It records mgr ClassJobId, gauge bytes, PlayerState class/level/sync/dirty and chara ClassJob.
2. Wait 1.5 s after each step, then crop the gauge HUD with `capture_window.py`.
3. Expected values: `stages.json` (elements per level and quest), `gauge-wire.md` sec. 5/6 (byte -> HUD index).
4. Pass criteria:
   - **Bytes.** Probe gauge+8+k equals the sent payload[2+k] **only inside the class's copy range**: PLD, DRG, BLM, SCH, SAM, GNB, RPR, SGE, PCT 2..7; MNK, BRD, WHM, SMN, AST 2..9; WAR 2; NIN 2..5; RDM 2..4; DNC 2..8; DRK and VPR 2..9 plus 0xa..0xb at gauge+0x10.
     - Exclude client-ticked fields: they are compared only at the first probe sample after the packet and must then move in the right direction. These are the BLM, DRG and BRD timers at +8, MNK +0xe, SCH and RPR +0xa, DRK +0xa/+0xc, MCH +8/+0xa, SMN +8/+0xa/+0xf, VPR +0xe, SGE +8 (down) and the WHM lily timer +0xa (up, in combat only).
     - Exclude client-owned fields: MCH +8 comes from Status 2688 and NIN +0xc is client-written.
   - **HUD.** The elements match the stage in `stages.json`.
   - **Spender (observable).**
     - Auto casts are pushed into the client's own action queue. The client then runs UseAction and sends ActionRequest 473 (`bridge_front.py` header, ~L21/L86).
     - A gauge refusal is client-local: LogMessage 572 is shown and no 473 is sent. The bridge logs `CAST player queue: no ActionRequest for ... within` (~L1821).
     - Pass = a 473 arrives for each gauge spender the rules queued. Fail = that log line plus a 572 line in the chat capture.
     - The refusal itself is a static inference (`0x89ba60`/`0x89d640`) until a live run shows it.
   - **Isolation.** Raw `gauge` steps run with the bridge gauge **off** (no `--bridge-gauge`, or a TEST AID flag that mutes `r_gauge`). Otherwise the next rules update overwrites the injected bytes.

## 3. Level points (first wave)

| job | points (setlevel) | extra aids | expected HUD change |
|---|---|---|---|
| THM 7 | 1, 20, 35 | gauge stance +1..+3 / -1..-3, hearts | `JobHudBLM0`: stack cap 1 -> 2 (trait 458) -> 3 (459) |
| BLM 25 | 35, 56 (no client gate: the enochian element shows only when the server sets bit0; trait 460 is not read), 70 (without and then with quest 68128), 80, 90, 98, 100 | `gauge` timer 30000 + enochian bit; polyglot 1..3; paradox bit; astral soul 0..6; status 3870 | Polyglot appears only at 70 + 68128; max 2 at 80, 3 at 98; paradox at 90; astral soul at 100; `JobHudBLM1` 星極量譜 opens |
| GLA 1 / PLD 19 | 1, 10, 35 (without, then `questgrant 66592`, then also `--unlock-links`), 90 | status 79; gauge oath 0/50/100; confiteor step 1..3 at 90 | gem shown at 10, lit with 79. Oath bar at 35 once Action 3542's UnlockLink 66592 is satisfied: whether `0x8aac70` takes the quest-complete branch or the unlock bitmask is not confirmed, so both aids are listed. Step 1..3 highlights 25748..25750 (vf[6]) |
| MRD 3 / WAR 21 | MRD 10, 35; WAR 35 (without and then with 66586) | status 91; beast 0/50/100 | MRD: gem only, never the bar (category 22); WAR bar at 35 + 66586 |
| CNJ 6 / WHM 24 | CNJ any (expect no HUD); WHM 52 (without and then with 67256), 74 | lilies 0..3, blood lily 0..3; combat for the timer via the existing zero-input encounter spawn (the server spawns a BNpc and the auto-cast engages it, as in the E-series combat runs), or the timer step is skipped if no encounter is available in that zone | lily gauge at 52 + 67256; blood lily at 74; timer counts up to 20 s in combat only |

The other jobs follow the same pattern from `stages.json` (one launch per job, all of its level points via `setlevel`).

## 4. Run count and batching

- One launch per ClassJob, because the class change in session is UNKNOWN. Batch all level points, quests, statuses and raw gauges for that class in one scripted control-file sequence of about 2-4 min.
- Wave 1: THM, BLM = 2 launches (1 if a re-zone class change works; try that first in the THM run).
- Wave 2: GLA, PLD, MRD, WAR, CNJ, WHM = 6 launches. CNJ is a one-minute negative check.
- Wave 3: the remaining 19 classes and jobs with a HUD (PGL, MNK, DRG, BRD, ACN, SMN, SCH, NIN, MCH, DRK, AST, SAM, RDM, GNB, DNC, RPR, SGE, VPR, PCT) plus 3 negative checks (LNC, ARC, ROG) = 22 launches.
- About 30 launches in total, at about 5 min each including startup. If a re-zone switch works, base class and job share a launch and this drops to about 20.

## 5. Order

1. THM/BLM: the probe layout check with raw `gauge`, then rules-driven play. Before that, fix the gaps in `current-coverage.md` (timer, astral soul, quest 68128).
2. GLA/PLD and CNJ/WHM (tank and healer genericity), then MRD/WAR.
3. The rest, in roughly the order of their rules implementation.

## 6. Open items the runs settle

- Whether a re-zone with a new class reopens the HUD (sec. 7.1 of `gauge-wire.md`).
- Whether Status 79/91 reach the status registry through the normal status packets (sec. 7.2).
- Live 572 refusals for BLM Fire IV/Paradox/Flare Star under wrong gauges (sec. 7.3).
