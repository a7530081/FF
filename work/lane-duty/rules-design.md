# Rules-side design note: instanced duties with 4, 8 and 24 members (lane-duty)

Status: design only, engineering reading of the current source (read-only). Nothing was compiled or run. Source reads: `src/Reimagined.Server/EncounterSet.cs`, `AuthorityHost.cs` (`AddCompanions`), `FieldWorld.QuestBattle.cs`, `src/Reimagined.Runs/Companions.cs`, `src/Reimagined.Combat/PartyMechanics.cs`, `RoleRotation.cs`, `config/dungeons/eight-party-drill.json`.
Labels as elsewhere: documented / reference / unknown; choices are `implementation_choice`.

## 1. How the current model maps

| Retail duty notion | Current model | Gap for a client duty |
|---|---|---|
| Duty (CFC row, instance territory) | `EncounterSet` (dungeon id, stages, spawns, `SceneKey`, `Bounds`, `CompanionPartySize` 4 or 8) for the Godot-era runs; **`FieldWorld.QuestBattle`** for the client route: `StartQuestBattle(career, def, todo, host, launch, tick)` starts a field session in the instance territory, keeps `Launch` (return location) and a `QuestBattleRun {Wave, Outcome, EndsAt, Reported}`, and `TakeFinishedQuestBattles` reports the result after a delay | A duty is a QuestBattle-like session with several rooms, doors, coffers and an exit; the model has waves and an outcome but no rooms/EObj state/coffers. |
| Room / pack | Stage + enemies; QuestBattle waves; field hordes | Room groups from the duty data (`rooms[].monsterGroups`), trigger = proximity or previous room cleared (implementation_choice). |
| Boss | `EnemyDefinition` with `Attacks`, `Phases`, `SpawnOnResolve`, `PartyMechanicWaves` | Boss scripts from the data file `bosses[].adaptedScript` (改編) converted to `Attacks`; spawns for adds; no source for phases (implementation_choice, labelled adapted). |
| Party | `AuthorityHost.AddCompanions`: role list tank/healer/damage/damage, doubled for size 8, minus the leader's role; `CompanionPlanner.PlanRoles(catalog, job, level, roles)`; stable roster ids `companion-<hash>(tank:0,tank:1,healer:0,healer:1,damage:0..3)` | Works for 4 and 8. 24 is not representable (below). |
| Return location | `QuestBattleRun.Launch`, `DropStaleQuestBattle` ends a run left over from a restart | Same for duties; also save a mid-duty checkpoint if a duty can be left and re-entered (not needed: a duty is one session). |
| Reward | `FinishedQuestBattle` -> story step completion | Clear exp/gil from the sheet (columns INFERRED), coffer awards via the items lane `ClientInventory`, MSQ quest step. |

## 2. What must change for 8 members

Already present: `CompanionPartySize == 8` with exactly 8 actor spawns, the eight-party drill (two tanks, two healers, four damage), `PartyMechanicWave` obligations (towers, stack) with the exclusion rule.
Needed:
- **Two tanks, main and off tank (tank swap).** Currently both AI tanks are generic tank-v1. Required: a threat-ordered main tank, an off tank that takes adds, and a swap rule for debuff-stack bosses. For the five duties here no source requires a swap (none of the BossMod links shows a stacking tank debuff); a swap is only needed for 8-player trials that have one. implementation_choice: the first tank is main; the off tank holds adds and takes the boss when the main tank is dead, or when the boss applies a vulnerability debuff (Status rows to be bound when a trial needs it).
- **Two healers:** split roles (pure healer + shield healer) are generic job kits; coverage rule: healers target by lowest HP percent with a reservation so both do not heal the same target in one GCD (implementation_choice, check whether `healer-v1` already prevents double heals).
- **Raise:** one dead member can be raised by a healer or a damage job with a raise action; with a swiftcast-style instant charge the code already holds the charge while an ally is dead (`RoleRotation` Q11 note). Duty rule: the raised member returns with the existing field raise numbers (retail raise HP, weakness and cooldown are not in a local source; implementation_choice).
- **Wipe:** all members dead = wipe. Policy (implementation_choice, no source): reset the current boss encounter, revive everyone at the room entrance, keep cleared rooms; the duty timer keeps running; a configurable cap of wipes ends the duty as `failed` (returns the character with no first-clear).
- **Level sync:** each member plays at the duty's level sync (sheet `levelSync` 18 / 19 / 20 etc.); companions already follow the leader's level; the leader is synced down by the duty rule that already exists in QuestBattle (`LevelBasis`).

## 3. What must change for 24 members

- `EncounterSet.Validate` rejects anything but 4 or 8 members and any `ActorSpawns.Count > 8`; `AuthorityHost.AddCompanions` assumes at most two copies of the four-role list. A 24-member duty (the three Crystal Tower alliance raids are MSQ-gated; none of the five duties here is one) needs: `CompanionPartySize` 24 or an alliance structure `PartyCount = 3` x 8; actor spawn lists of 24 (three formations); roster ids `tank:0..` for 23 recruits (stable ids per slot).
- **Composition:** sheet value per party T1/H2/M3/R2 (the 8-per-party sum supports reading it as the composition; confirmation INFERRED). So three tanks, six healers, fourteen damage in total, the player taking one slot. AI role coverage is not a problem for tanks/healers (`PlanRoles` allows repeats after distinct jobs run out) but the catalogue needs enough distinct jobs per role; with ten implemented jobs duplicates are inevitable (rule: duplicates allowed in the alliance, never inside one party).
- **Alliance rules:** parties A/B/C are separate targets for party-limited actions (healers heal their own party first; area buffs and shields are party-only). The combat world currently has one party concept (`Members`): a `PartyId` per actor is required for targeting filters, aggro priority and PartyMechanics `AnchorSlot`/`FrozenExcludedSlots` (slots are per party).
- **Mechanics:** alliance bosses use several simultaneous obligations per party; `PartyMechanics` obligation kinds (tower, stack) take `MinCount/MaxCount` per obligation and are fine if the slot indices are party-scoped.
- **Scale:** 24 actors with auto-casting AI plus adds: tick budget needs a measurement (engineering check on `CombatWorld` with 24 actors) before any claim.
- Not needed (single player): invitations, party finder, human replacement.

## 4. AI role coverage gaps

- Tank-only roles: provoke and shirk-like actions exist (`RoleRotation` provoke on non-tank targets, BMR TankAI AutoProtect model); there is no main/off swap and no shirk/damage-down rule.
- Healers: raise and instant-charge logic exists; co-healer coordination is open.
- Damage: melee positional rules and ranged uptime are generic; none is needed for the first duties (no positional requirement in any local source).
- Interrupt/stun/silence: no source for which boss casts need it; Hydroball (silence) etc. exist as actions but no rule uses them.
- Mechanics the AI must dodge: AoE shapes need `Omen`/`CastType`/`EffectRange` interpretation (TC sheet gives them, meanings INFERRED); `PartyMechanics` covers tower/stack only. Cone/donut/rect/circle avoidance for adds and bosses is a new capability if a boss script uses it.

## 5. Party-list and alliance-list packets for more than 4 members

| Need | Documented | Unknown |
|---|---|---|
| Up to 8 party rows | PartyList 136 (8 x 456 B; builder `e3_exp.p_party_list`; handler 0xa83a80 MEASURED) | Whether an entry with content id 0 / an NPC id displays (e3: UNPROVEN) |
| NPC members as helpers | ACS 276 (7 slots) + ACS 257 (Buddy entity) MEASURED handlers | Display path; the predicates for subkind 9 want a duty director (documented); whether the director must exist first (M12) |
| Update of HP/MP/status of rows | PartyList carries them (statuses @0x5c; MEASURED layout); UpdateHpMpTp 589 for own character | Per-member incremental update packet (retail uses a separate update); using a full PartyList each time is the existing practice |
| 9 to 24 members | nothing | Alliance list packets (client alliance structures) and Buddy index beyond 9 entries: no opcode or layout recorded (M8). Fallback (implementation_choice): show only the player's party of 8 in PartyList and treat the other 16 as non-listed NPC actors (visible, fighting, no rows) |
| Tank/healer roles on the rows | class id and level @0x55/0x57 | Role icon source (derived from class by the client) |

## 6. Data the rules host needs from this lane

`data/original-client/duties/cfc-N.json` provides per duty: territory, CFC, players, role sheet, time limit, MSQ quest link, text rows, rooms with monster groups (BNpcName verbatim), bosses with BossMod-linked actions and a 改編 script, EObj list with TC names, coffer markers with observed loot tables, exit object position, PopRange candidates. A loader should treat `placement.status` strings beginning with `legacy-only` as "do not place" and prefer `observedBasesForThisName` over the legacy base when they differ.

## 7. Checks to add when implemented (not done here)

Role plan for 4/8/24 (counts per role, no duplicate job inside one party); wipe and restart returns members; no companions persist after the duty; tank swap on a debuff; 24 actors tick cost; coffer award goes through `ClientInventory` once; return location equals the launch location.
