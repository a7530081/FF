
## Limit breaks (Part 3; details in `lb-pets/limit-breaks.json`, `lb-pets/limit-breaks-notes.md`)
- **Rows (T1).** 31 LB Action rows (ClassJob columns 28-30 = index.json limitBreakActionIds; BLU has none).
  - Tank 197-199: -20% for 10 s, -40% for 15 s, -80% for 12 s.
  - Melee 200-202: potency 2400 / 5250 / 9000.
  - Caster 203-205: potency 1650 / 3600 / 6150, ground circle with radius 8 / 10 / 15 m and cast 2 / 3 / 4.5 s.
  - Healer 206-208: heals 25% / 60% / 100%, and LB3 also raises.
  - Job LB3 rows and ranged-physical 4238/4239 have empty ActionTransient text, so their effect values are INF/T3.
- **Availability (v2; full rule in `lb-pets/limit-breaks-notes.md`, "Availability rule").**
  - Party of 4 or more only (T1 HowToPage 240-243). The gauge is shared.
  - Bar count (T3): light party 1 bar, plus a 2nd at the final boss; full party 3; alliance raid one gauge per party.
  - Quest battles are 1-player content (T1). Trust and Duty Support NPC LB rows exist (T1 rows). That these rows are the NPCs' LBs is INF, and which NPC fires them and when is T3.
  - PvP uses a separate per-player LB.
  - "Duties only, no field LB" is the owner's project rule; retail is unconfirmed.
- **Presentation.** The Action id alone selects the animation, VFX and camera. LB1/LB2 are shared per role and LB3 is job-unique. Keys resolve for 31/31 rows.
- **Client.** The gauge goes through ActorControl category 505, which is static exe evidence and untested. Firing uses an Effect packet with the LB action id.
- **Repo.** `src/Reimagined.Combat/LimitBreak.cs` has a gauge, a manual command and an auto rule. Its fill formula, its 0.25 damage scale and the single bar it grants solo are project rules, not the original. Only the THM/BLM LB has parsed data.
  - Tank, healer, ranged-physical and job LB3 have no handler.
  - No client wire is documented: there is no LB gauge message, addon name or opcode.
- **Auto policy (INF from the text).**
  - Never solo.
  - The healer LB fires when 2 or more members are dead (1 or more in a light party).
  - The tank uses the lowest tier that covers a telegraphed lethal raidwide.
  - Otherwise a DPS fires it as a kill shot or in burst. Prefer ranged-physical (shortest lock), then caster on stacked packs. Melee fires only on a stationary boss.
  - One LB at a time.

## Pets and summons (Part 4; details in `lb-pets/pets.json`, `lb-pets/pets-notes.md`)
- **Pet sheet (T1).** Columns 1-8 are pet-side Action ids; columns 9-14 are PetAction command ids (回收 / 跟隨 / 移動 / 待命 / 截擊 / 等待指示 / 自主戰鬥 / 協助戰鬥). 14 mechanics are recorded, with tooltip potencies (e.g. Akh Morn 7449 1300, Queen 16503 340-680, Rook 7416 160-320, Earthly Star 7440/7441 205/310) and an auto rule each.
- **Rotation engine.** Pet and demi actions need states the text parser cannot read (e.g. "亞靈神巴哈姆特顯現中"). They are never assumed available, and the bracket is labelled `partial`. In v1, SMN, SCH, MCH from Lv40, DRK Living Shadow, AST cards and NIN mudras/Bunshin had no trustworthy pps. v2 simulates them in the job modules via `sim.schedule`; `metrics.pet_pps` gives the pet share. Pet cadence and delay are INF in each module header.
- **Chocobo.** Taken from the Buddy sheets (3 stances, 10-level skill trees). Gysahl Greens last 30 min (T3). It is field only.
- **Trust / Duty Support.** DawnContent lists 67 duties; there is no local behaviour data.
- **Client unknowns.** The pet hotbar/command packets, pet action packets, the chocobo spawn subkind and pet HP sync.

## Notes for the implementer
- **Atoms `tools/job_audit/rotation_to_strategy.py` does not accept.** The derived lists use some atoms that `convert_condition` rejects:
  - `afford:<id>`: MP covers the cost under the AF/UI rules;
  - `combo.step.hitN`: comes only from translated guide entries;
  - the THM/BLM gauge names `gauge:AF / UI / UH / POLY / POLYGAP / PARADOX / AS / TH (雲砧) / FS (火苗) / SW`. They pass the regex but need gauge keys in the engine.

  Everything else is the physical-dps vocabulary.
- **Conditions are only the decision part.** Usability (text requirements, MP, cooldown, charges) is checked by the engine before a condition is evaluated. A list may therefore end in a `true` entry that is not castable at every moment, e.g. Holy Spirit when MP is short.
- **Party vs solo lists.** `st_priority` is the long-fight list with positionals hit. When the solo optimum differs, `solo_st_priority` is the list for field monsters (front-loaded and without positionals). The monster faces the player, and no text gives a positional except True North (真北: "一定時間內無視技能的方向要求"). True North was not used solo because its 45 s charge cost competes with nothing at field TTK. This is INF.
- **Tank and healer duties.** Static mitigation, shield and heal values with a text-derived use rule are in `role-duties.json`; healer heals are not simulated. Interrupt, stun, taunt and stance ladders stay as in `work/lane-rotations/tanks-healers`.

## Unknowns and gaps
- Monster HP is a T3 observation cluster for Lv ≤ 50 only. Levels above 50 have no local level mods, so no casts-to-kill is given there. Gear other than the weapon is ignored, and crit/DH/DET are at base.
- The animation lock (0.6 s) and the combo window (30 s) are INF. DoT snapshotting is INF. The MP tick (200 per 3 s) is T3. The Lucid Dreaming value (55 -> 550 per tick) is INF.
- Gauge-heavy kits (songs, cards, mudras, Kenki/Sen, dances, Lily, Addersgall, Aetherflow) are now driven by the job modules (v2). Their per-module INF assumptions are listed in each `jobs/*.py` header. BLU is not modelled.
- Party buffs use the v2 fixed 2-minute window (INF). Real cross-job alignment is not simulated.
- Healing uses the v2 duty model (INF parameters). Enmity is not simulated. Movement is not simulated (no `moving` entries in the derived lists; movement rules stay as in the guide specs).
