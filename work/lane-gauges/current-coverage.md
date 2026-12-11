# Job gauge: what the project sends and implements today (2026-12-07, read from the code; nothing run)

Sources read (read-only): `work/original-client-run/gauge_packets.py`, `bridge_front.py` (`ELEMENTAL_GAUGE_CLASSES`, spawn init ~L442, `r_gauge` ~L2166), `src/Reimagined.OriginalFront/Program.cs` (gauge emit ~L1733, statuses ~L1786-1850), `src/Reimagined.Combat/JobResources.cs`, `State.cs`, `Casting.cs`, `CombatWorld.cs`, `data/jobs/curated/*.kit.json` (resources extracted to `kits_resources.json` by `s17_kits.py`). Another agent is editing `src/` and `work/original-client-run/`, so line numbers may drift.

## Wire side (front -> client)

| item | today | gap |
|---|---|---|
| ActorGauge 987 builder | `gauge_packets.actor_gauge_blm` (THM/BLM only, MEASURED layout, 25 tests) and the generic `actor_gauge(class_job, data)` | no builders for any other gauge class |
| init after spawn | `bridge_front` sends an empty gauge only when `char_class in (7, 25)` | every other ClassJob gets **no ActorGauge**, so the manager stays empty and no HUD opens: GLA/PGL/MRD and all jobs 19..42 show no gauge (LNC/ARC/CNJ/ROG would show none anyway, `0xef37c0`) |
| update | `r_gauge` on the rules' `gauge` message: stance = AF - UI, hearts, polyglot, enochian, paradox | **timer always 0** (the Polyglot timer bar never moves; rules have `PolyglotTicks`); **Astral Soul dropped** (`actor_gauge_blm` takes `astral_soul`, `r_gauge` does not pass it, and the Program.cs `gauge` message does not carry it) -> STATIC INFERENCE, not seen live: Flare Star (耀星, primary cost type 98 reads gauge +0xd bits 2..4) would be refused by the client's own UseAction at Lv100 (LogMessage 572, no ActionRequest 473, so the bridge logs the queue fallback) |
| dedupe key | `(stance, hearts, polyglot, paradox, enochian)` | must include astral soul and a timer resync policy |
| class -> job change | not handled for the gauge (ClassJob byte comes from `char_class` at start) | THM -> BLM needs a new ActorGauge with 25 (and the actor ClassJob change, UNKNOWN packet) |
| statuses that gauges/HUD read | 165 火苗 and 3870 雲砧 (E7/E9), role statuses 1203/1204/167/160/1191, DoTs 161/162/143/144 | missing for gauges: 79 鋼鐵信念 (PLD/GLA stance gem), 91 守護 (WAR/MRD), and all other jobs' registered statuses (lists in `gauge-wire.md` sec. 5) |
| trait/unlock quests the client checks | `QuestCompleteList` comes from the events lane (`event_flow` completed set); `questgrant` TEST AID exists | nothing marks the trait quests complete for a levelled character: BLM Polyglot HUD (trait 174, quest 68128) stays hidden at Lv70+ unless 68128 is complete; also 67217 (天語), 67256 (WHM lilies), 66586 (WAR bar), 66592 (PLD 盾陣 bar) |
| level changes | `level_packets.levelup_packets` (UpdateClassInfo then AC 10 then PlayerStats) | correct path for trait re-evaluation (`0x9e7810` sets the cache dirty bytes) |

## Rules side (server state that must drive the gauge)

| job | rules state today | sent to client |
|---|---|---|
| THM/BLM | `AstralFire`, `UmbralIce`, `UmbralHearts`, `Polyglot` + `PolyglotTicks`, `AstralSoul`, `Paradox`, `EnochianActive`, `ElementalMaximum` by level (35->3, 20->2), Firestarter, Thunderhead; damage/MP/cast use the same fields (`Casting.cs`) | stance/hearts/polyglot/paradox/enochian yes; timer no; astral soul no |
| PLD (GLA) | kit resource `oath` max 100 from Lv35 (`pld.kit.json`) | no |
| WAR (MRD) | `beastGauge` max 100 from Lv35 | no |
| WHM (CNJ) | `lily` max 3 from Lv52, `bloodLily` max 3 from Lv74 | no; note the client counts the lily timer itself (20 s, combat only) but never adds a lily: the server must add it and send it |
| ACN/SMN/SCH | `aetherflow` max 3 (ACN/SMN Lv10, SCH Lv45) | no |
| BRD | `repertoire` max 3 from Lv52 | no |
| DRG, MNK, NIN, ROG, LNC, ARC, PGL and all post-ARR jobs | no gauge resources in the kits (several have no curated kit at all) | no |

## Gap list (priority order)

1. THM/BLM: send the Polyglot/Enochian timer (from `PolyglotTicks`), send Astral Soul, grant/require the trait quests (68128 at least) for levelled tests, include astral soul in the dedupe key.
2. THM -> BLM switch: new ActorGauge with ClassJob 25 after the job change; find the actor ClassJob update (UNKNOWN) or re-zone.
3. Generic per-job gauge encoder (payload offset = gauge offset - 6) and an init ActorGauge after every spawn for every ClassJob that has a gauge class.
4. PLD/GLA, WAR/MRD, WHM/CNJ encoders from the existing kit resources + stance statuses 79/91 + PLD Confiteor step byte (vf[6] highlights).
5. Rules for the remaining jobs' gauges (none exist), then encoders using `gauge-wire.md` sec. 5.
6. Client refusals as a check (static inference): auto casts are queued into the client, which runs UseAction and checks the gauge itself. A spender the rules allow while the last sent gauge says otherwise gets LogMessage 572 and no ActionRequest 473. Add a front-side assert that compares the rules' resource with the last sent byte before queuing the cast.
