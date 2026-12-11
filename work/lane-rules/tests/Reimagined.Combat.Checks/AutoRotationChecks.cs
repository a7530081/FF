using Reimagined.Combat;
using Reimagined.Runs;

/// <summary>
/// Rules-level checks for the automatic rotation plan (docs/auto-rotation-design.md part 4, steps 2, 4, 5, 6): weave slots,
/// the rolling time-to-kill estimate and the Swiftcast-then-Raise slot. Headless engineering checks, not client evidence.
/// </summary>
internal static class AutoRotationChecks
{
    const long LockTicks = 36;   // planner default 0.6 s
    const long MarginTicks = 6;  // weave safety margin 0.1 s

    static bool OnGlobal(AbilityDefinition a) =>
        !(a.Gameplay.TryGetProperty("ogcd", out var og) && og.ValueKind == System.Text.Json.JsonValueKind.True) &&
        !(a.Gameplay.TryGetProperty("arrowChargeGroup", out var arrow) && arrow.ValueKind == System.Text.Json.JsonValueKind.Number && arrow.GetDouble() > 0);

    static string[] RoleJobs(SkillCatalog catalog) => catalog.Kits.Where(k => k.Value.AdditionalData is { } extra &&
            extra.TryGetValue("autoRotation", out var data) && data.ValueKind == System.Text.Json.JsonValueKind.Object &&
            data.TryGetProperty("model", out var model) && model.GetString() is "healer-v1" or "tank-v1" or "outline-v1")
        .Select(k => k.Key).OrderBy(j => j, StringComparer.Ordinal).ToArray();

    public static void Register(SkillCatalog catalog, Action<string, Action> check)
    {
        void Require(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); }
        HashSet<int> Quests() => catalog.Abilities.Select(a => a.RequiredQuestId).Where(q => q > 0).ToHashSet();

        // The same legal full kit JobSim uses: highest owned rank per family, every role/core action at the level.
        RunState FullKit(string jobId, string buildId, int level, string id)
        {
            var job = catalog.Job(jobId);
            var run = new RunState { Id = "rot-" + id, CharacterId = "rot-" + id, JobId = jobId, BuildId = buildId,
                PermanentLevelAtEntry = level, AbilityQuestsAtEntry = Quests() };
            bool Legal(AbilityDefinition a) => a.MinPermanentLevel <= level && job.CanUseClassSkill(a) && !a.UsesPassiveSlot &&
                (job.AllowedSkillIds.Contains(a.Id) || job.CoreAbilityIds.Contains(a.Id) || job.RequiredRoleAbilityIds.Contains(a.Id)) &&
                a.Category != AbilityCategory.Limit;
            var legal = catalog.Abilities.Where(Legal).ToList();
            foreach (var family in legal.Where(a => a.UsesActiveSlot).GroupBy(a => a.Family))
                run.Abilities[family.OrderByDescending(a => a.Rank).First().Id] = 1;
            foreach (var a in legal.Where(a => !a.UsesActiveSlot)) run.Abilities[a.Id] = 1;
            foreach (var start in catalog.Build(buildId).StartingAbilityIds)
                if (Legal(catalog.Ability(start)) && !run.Abilities.Keys.Any(k => catalog.Ability(k).Family == catalog.Ability(start).Family))
                    run.Abilities[start] = 1;
            return run;
        }
        EncounterDefinition Boss(int health = 2_000_000, bool attacks = true) => new("rot-boss", "Rotation boss",
            [new EnemyDefinition("boss", "Rotation boss", new CombatPoint(0, 8), health, true, 100,
                Attacks: attacks ? [new EnemyAttackDefinition("slam", "circle", 2, 4, Damage: 90, RecoverySeconds: 3),
                    new EnemyAttackDefinition("bolt", "single", 2, 2, Damage: 120, RecoverySeconds: 3, DamageKind: "magical")] : [])]);

        check("auto_weaves_fit_one_lock_window_and_never_end_inside_the_gcd_margin", () =>
        {
            // Role-rotation jobs (kit "autoRotation" healer-v1 / tank-v1 / outline-v1) weave from code, not strategy steps.
            var roleJobs = RoleJobs(catalog);
            Require(roleJobs.Length >= 7, "Expected the migrated healer/tank/outline jobs, found " + string.Join(",", roleJobs));
            var weaveJobs = catalog.Kits.Where(k => k.Value.Strategy?.Brackets.Any(b => b.Steps.Any(s => s.Weave)) == true)
                .Select(k => k.Key).Concat(["THM", "BLM"]).Concat(roleJobs).Distinct().OrderBy(j => j, StringComparer.Ordinal).ToArray();
            Require(weaveJobs.Length >= 8, "Expected the weave-rule jobs plus THM/BLM, found " + string.Join(",", weaveJobs));
            var weaves = 0;
            var weavesByJob = new Dictionary<string, int>(StringComparer.Ordinal);
            foreach (var jobId in weaveJobs)
            foreach (var level in new[] { 30, 50, 100 })
            {
                var job = catalog.Job(jobId);
                if (level < job.PromotionLevel) continue;
                var build = catalog.Builds.First(b => b.JobIds.Contains(jobId));
                var weaveIds = (catalog.Kits[jobId].Strategy?.Brackets.SelectMany(b => b.Steps) ?? []).Where(s => s.Weave && s.Id is not null)
                    .Select(s => s.Id!).ToHashSet(StringComparer.Ordinal);
                var world = new CombatWorld(catalog, Boss());
                world.AddActor("main", FullKit(jobId, build.Id, level, "main"), new CombatPoint(0, 5));
                if (catalog.Job(jobId).PartyRole != "healer")
                    world.AddActor("healer", FullKit("WHM", "whm.foundation", Math.Max(30, level), "healer"), new CombatPoint(2, 0));
                world.Advance(3600);
                var events = world.Snapshot().Events;
                foreach (var actor in events.Where(e => e.Kind == "actor-added").Select(e => e.ActorId))
                {
                    var utilities = events.Where(e => e.ActorId == actor && e.Kind == "utility-used").OrderBy(e => e.Tick).ToArray();
                    foreach (var (first, second) in utilities.Zip(utilities.Skip(1)))
                        Require(second.Tick - first.Tick >= LockTicks,
                            $"{jobId} Lv{level} {actor}: {first.AbilityId} and {second.AbilityId} share one lock window ({first.Tick}, {second.Tick}).");
                    // GCDs only: charged-arrow shots and off-global attacks have their own timers.
                    var gcds = events.Where(e => e.ActorId == actor && e.Kind == "cast-started" && e.AbilityId is { } id && OnGlobal(catalog.Ability(id)))
                        .Select(e => e.Tick).OrderBy(t => t).ToArray();
                    // A weave: a data weave step, an elemental weave, or (role rotations) a rule that fired an off-global action.
                    var actorJob = actor == "main" ? jobId : "WHM";
                    foreach (var rule in events.Where(e => e.ActorId == actor && e.Kind == "strategy-rule" &&
                                 (weaveIds.Contains(e.Detail) || e.Detail.StartsWith("elemental.weave.", StringComparison.Ordinal) ||
                                  roleJobs.Contains(actorJob) && e.AbilityId is { } rid && !OnGlobal(catalog.Ability(rid)) || roleJobs.Contains(actorJob) &&
                                  events.Any(u => u.ActorId == actor && u.Kind == "utility-used" && u.Tick == e.Tick && u.AbilityId == e.AbilityId))))
                    {
                        weaves++;
                        if (actor == "main") weavesByJob[jobId] = weavesByJob.GetValueOrDefault(jobId) + 1;
                        var next = gcds.FirstOrDefault(t => t > rule.Tick);
                        if (next == 0) continue;
                        Require(rule.Tick + LockTicks + MarginTicks <= next,
                            $"{jobId} Lv{level} {actor}: weave {rule.AbilityId} ({rule.Detail}) at {rule.Tick} ends inside the margin before the GCD at {next}.");
                    }
                }
            }
            Require(weaves > 20, "Too few weaves observed to prove the slot rule: " + weaves);
            // A solo CNJ (Lv30 cap) only weaves Swiftcast-for-Raise, Esuna, Lucid at low MP: none occur here; the party checks
            // and JobSim roles cover them.
            // PGL/MNK have no weavable action in this catalog: their only oGCD attacks (Steel Peak, Howling Fist) cost chakra, which the
            // engine does not generate (docs/auto-rotation-design.md data-gap list), so none is faked.
            var lacking = roleJobs.Where(j => j != "CNJ" && j != "PGL" && j != "MNK" && weavesByJob.GetValueOrDefault(j) < 2)
                .Select(j => $"{j}: only {weavesByJob.GetValueOrDefault(j)}").ToArray();
            Require(lacking.Length == 0, "Too few role-rotation weaves observed: " + string.Join(", ", lacking));
        });

        // "Swiftcast before Raise" (plan step 2 slot, step 9 consumer): the woven Swiftcast lands in one slot without delaying
        // the GCD, and the next GCD is the instant Raise (Q11: the reserved instant is never spent on Cure).
        check("swiftcast_for_raise_weaves_in_one_slot_without_delaying_the_gcd", () =>
        {
            var world = new CombatWorld(catalog, new EncounterDefinition("raise", "Raise slot",
                [new EnemyDefinition("boss", "Raise boss", new CombatPoint(0, 8), 2_000_000, true, 100,
                    Attacks: [new EnemyAttackDefinition("bolt", "single", 2, 1, Damage: 3000, RecoverySeconds: 6, DamageKind: "magical")])]));
            world.AddActor("dps", FullKit("THM", "thm.foundation", 30, "thm"), new CombatPoint(0, 4));
            world.AddActor("healer", FullKit("CNJ", "cnj.foundation", 20, "cnj"), new CombatPoint(3, 0), bonusHealth: 10000);
            world.Advance(3600);
            var events = world.Snapshot().Events;
            CheckSwiftRaise(events, "dps");
            var swift = events.FirstOrDefault(e => e.ActorId == "healer" && e.Kind == "utility-used" && e.AbilityId == "healer.swiftcast");
            Require(swift is not null, "The healer never used Swiftcast for a raise.");
            Require(events.Any(e => e.Kind == "actor-downed" && e.ActorId == "dps" && e.Tick < swift!.Tick), "Swiftcast fired without a dead ally.");
            var gcds = events.Where(e => e.ActorId == "healer" && e.Kind == "cast-started").Select(e => e.Tick).ToArray();
            var previous = gcds.Where(t => t < swift!.Tick).Max();
            var next = gcds.FirstOrDefault(t => t > swift!.Tick);
            Require(next > 0 && swift!.Tick + LockTicks + MarginTicks <= next && next <= previous + 150 + 1,
                $"Swiftcast {swift!.Tick} / next GCD {next} / previous GCD {previous}: the weave clipped or delayed the GCD.");
        });

        void CheckSwiftRaise(IReadOnlyList<CombatEvent> events, string fallen)
        {
            var swift = events.FirstOrDefault(e => e.ActorId == "healer" && e.Kind == "utility-used" && e.AbilityId == "healer.swiftcast");
            Require(swift is not null, "The healer never used Swiftcast for a raise.");
            var next = events.First(e => e.ActorId == "healer" && e.Kind == "cast-started" && e.Tick > swift!.Tick);
            var raised = events.FirstOrDefault(e => e.Kind == "raised" && e.ActorId == "healer" && e.TargetId == fallen && e.Tick >= swift!.Tick);
            // Instant: the raise resolves on the tick its cast starts (Kit.cs emits "raised" on resolution).
            Require(next.AbilityId == "cnj.raise" && raised is not null && raised.Tick == next.Tick,
                $"The GCD after Swiftcast ({swift!.Tick}) was {next.AbilityId} at {next.Tick}, raised at {raised?.Tick}: not the instant Raise.");
        }

        // Q11 under heal pressure: a raidwide keeps the party wounded while an ally lies dead. The heal forecast may still cast
        // Cure, but only as a hard cast: no heal lands on its own cast-start tick between Swiftcast and the Raise.
        check("healer_keeps_a_swiftcast_reserved_for_raise_off_cure_under_heal_pressure", () =>
        {
            var world = new CombatWorld(catalog, new EncounterDefinition("raise-pressure", "Raise under pressure",
                [new EnemyDefinition("boss", "Raise boss", new CombatPoint(0, 8), 2_000_000, true, 100, Attacks:
                [
                    new EnemyAttackDefinition("bolt", "single", 2, 1, Damage: 3000, RecoverySeconds: 2, DamageKind: "magical"),
                    new EnemyAttackDefinition("pulse", "circle", 2, 12, Damage: 260, RecoverySeconds: 2, TargetsPlayerPosition: false, DamageKind: "magical"),
                ])]));
            world.AddActor("dps", FullKit("THM", "thm.foundation", 30, "thm"), new CombatPoint(0, 4));
            world.AddActor("tank", FullKit("MRD", "mrd.foundation", 20, "mrd"), new CombatPoint(-1, 6), autoPilot: true, bonusHealth: 2000);
            world.AddActor("healer", FullKit("CNJ", "cnj.foundation", 20, "cnj"), new CombatPoint(3, 0), bonusHealth: 10000);
            world.DownActorForCheck("dps");
            world.Advance(1800);
            var events = world.Snapshot().Events;
            CheckSwiftRaise(events, "dps");
            var swift = events.First(e => e.ActorId == "healer" && e.Kind == "utility-used" && e.AbilityId == "healer.swiftcast");
            var raised = events.First(e => e.Kind == "raised" && e.TargetId == "dps");
            var instantHeals = events.Where(e => e.ActorId == "healer" && e.Kind == "cast-started" && e.Tick >= swift.Tick && e.Tick < raised.Tick &&
                e.AbilityId != "cnj.raise" && events.Any(h => h.Kind == "healed" && h.ActorId == "healer" && h.Tick == e.Tick && h.AbilityId == e.AbilityId)).ToArray();
            Require(instantHeals.Length == 0, "A heal consumed the reserved instant: " + string.Join(",", instantHeals.Select(e => e.AbilityId + "@" + e.Tick)));
            Require(events.Any(e => e.ActorId == "healer" && e.Kind == "healed" && e.Tick > 60), "The pressure never made the healer heal.");
        });

        // Interrupt only casts flagged interruptible (EnemyAttackDefinition.Interruptible; null = legacy: non-boss casts only).
        check("tank_interrupts_only_casts_flagged_interruptible", () =>
        {
            var world = new CombatWorld(catalog, new EncounterDefinition("interrupt", "Interrupt",
                [new EnemyDefinition("boss", "Interrupt boss", new CombatPoint(0, 8), 2_000_000, true, 100, Attacks:
                [
                    new EnemyAttackDefinition("slam", "circle", 3, 2, Damage: 60, RecoverySeconds: 4, Interruptible: false),
                    new EnemyAttackDefinition("chant", "circle", 3, 2, Damage: 60, RecoverySeconds: 4, Interruptible: true),
                    new EnemyAttackDefinition("roar", "circle", 3, 2, Damage: 60, RecoverySeconds: 4),
                ])]));
            world.AddActor("tank", FullKit("MRD", "mrd.foundation", 30, "mrd"), new CombatPoint(0, 6), autoPilot: true, bonusHealth: 10000);
            world.Advance(3600);
            var events = world.Snapshot().Events;
            var cuts = events.Where(e => e.ActorId == "tank" && e.Kind == "utility-used" && e.AbilityId == "tank.interject").ToArray();
            Require(cuts.Length > 0, "Interject was never used on the flagged cast.");
            foreach (var cut in cuts)
            {
                var cast = events.Last(e => e.Kind == "enemy-telegraph" && e.Tick <= cut.Tick);
                Require(cast.AbilityId == "chant", $"Interject at {cut.Tick} hit {cast.AbilityId}, which is not flagged interruptible.");
            }
            Require(events.Any(e => e.Kind == "enemy-telegraph" && e.AbilityId is "slam" or "roar"), "The unflagged casts never appeared.");
        });

        // Mitigation ladder (BMR TankAI UseOneMit): a tank buster gets the long cooldown first, Rampart only when the long one is
        // down, and nothing is stacked on top of an active long cooldown.
        check("tank_mitigation_ladder_uses_long_cooldown_first_and_never_stacks_on_it", () =>
        {
            var world = new CombatWorld(catalog, new EncounterDefinition("buster", "Buster",
                [new EnemyDefinition("boss", "Buster boss", new CombatPoint(0, 8), 2_000_000, true, 100, Attacks:
                    [new EnemyAttackDefinition("buster", "single", 2.5, 1, Damage: 1200, RecoverySeconds: 5)])]));
            world.AddActor("tank", FullKit("WAR", "war.foundation", 50, "war"), new CombatPoint(0, 6), autoPilot: true, bonusHealth: 10000);
            world.Advance(3600 * 2);
            var events = world.Snapshot().Events;
            var mits = events.Where(e => e.ActorId == "tank" && e.Kind == "strategy-rule" && e.Detail.StartsWith("tank.mitigate", StringComparison.Ordinal)).ToArray();
            Require(mits.Length >= 2,"Too few mitigations against a repeating buster: " + mits.Length);
            Require(mits[0].AbilityId == "mrd.vengeance", "The first buster mitigation was " + mits[0].AbilityId + ", not the long cooldown.");
            var vengeance = catalog.Ability("mrd.vengeance");
            var longSeconds = vengeance.Gameplay.GetProperty("applyStatus") is var st && st.ValueKind == System.Text.Json.JsonValueKind.Object &&
                st.TryGetProperty("seconds", out var s) ? s.GetDouble() : 15;
            foreach (var use in mits.Where(e => e.AbilityId == "mrd.vengeance"))
                foreach (var other in mits.Where(e => e.AbilityId != "mrd.vengeance" && e.Tick > use.Tick && e.Tick < use.Tick + longSeconds * 60))
                    Require(false, $"{other.AbilityId} at {other.Tick} stacked on Vengeance from {use.Tick}.");
            Require(mits.Any(e => e.AbilityId == "tank.rampart"), "Rampart never covered a buster while Vengeance was cooling.");
        });

        // Provoke when a non-tank holds a target's enmity (BMR TankAI / RSR Provoke: the tank takes back a loose enemy).
        check("tank_provokes_an_enemy_held_by_a_non_tank", () =>
        {
            var world = new CombatWorld(catalog, new EncounterDefinition("loose", "Loose enemy",
                // An enemy with no attacks threatens nobody (Enemies.CanThreatenParty) and is never "loose".
                [new EnemyDefinition("boss", "Loose boss", new CombatPoint(0, 8), 2_000_000, true, 100,
                    Attacks: [new EnemyAttackDefinition("bolt", "single", 2, 1, Damage: 30, RecoverySeconds: 3, DamageKind: "magical")])]));
            world.AddActor("dps", FullKit("THM", "thm.foundation", 30, "thm"), new CombatPoint(0, 0), autoPilot: true);
            // The tank arrives after the THM has held the boss for 30 s (a late joiner or a lost pull), already in melee reach;
            // one stance-boosted hit does not overtake that enmity, Provoke does.
            world.Advance(1800);
            world.AddActor("tank", FullKit("GLA", "gla.foundation", 30, "gla"), new CombatPoint(0, 5.5), autoPilot: true);
            world.Advance(900);
            var boss = world.Snapshot().Enemies.Single(e => e.Id == "boss");
            Require(boss.EnmityTargetId == "tank", "The boss is still on " + boss.EnmityTargetId + " after the tank joined.");
            var events = world.Snapshot().Events;
            var provoke = events.FirstOrDefault(e => e.ActorId == "tank" && e.Kind == "strategy-rule" && e.Detail == "tank.provoke-loose");
            Require(provoke is not null && provoke.TargetId is null or "boss", "The tank never provoked the boss held by the THM: " +
                string.Join(" ", events.Where(e => e.ActorId == "tank" && e.Kind is "strategy-rule" or "utility-used" or "cast-started" or "cast-cancelled")
                    .Take(14).Select(e => $"{e.Tick}:{e.Kind}:{e.AbilityId}:{e.Detail}")));
            Require(events.Count(e => e.ActorId == "tank" && e.Detail == "tank.provoke-loose" && e.Kind == "strategy-rule") <= 2,
                "Provoke fired repeatedly instead of once to take the enemy back.");
        });

        check("time_to_kill_estimate_tracks_party_damage_and_skips_one_shot_trash", () =>
        {
            var world = new CombatWorld(catalog, new EncounterDefinition("ttk", "TTK",
            [
                new EnemyDefinition("boss", "TTK boss", new CombatPoint(0, 8), 20_000, true, 100, Attacks: []),
                new EnemyDefinition("trash", "TTK trash", new CombatPoint(0, 60), 100, false, 1, Attacks: [], TargetPriority: -1)
            ]));
            world.AddActor("dps", FullKit("THM", "thm.foundation", 1, "ttk"), new CombatPoint(0, 0));
            Require(world.EstimateTimeToKill("boss") >= 999 && world.EstimateTimeToKill("trash") >= 999, "An estimate existed before any damage.");
            world.Advance(150);
            Require(world.EstimateTimeToKill("boss") >= 999, "A boss estimate appeared from fewer than 3 s or 2 hits of samples.");
            Require(world.EstimateTimeToKill("trash") == 0, "Trash within one party volley was not treated as dying (no DoT).");
            world.Advance(900);
            var snapshot = world.Snapshot();
            var hits = snapshot.Events.Where(e => e.Kind == "damage" && e.TargetId == "boss").ToArray();
            var elapsed = (snapshot.Tick - hits.First().Tick) / 60.0;
            var truth = snapshot.Enemies.Single(e => e.Id == "boss").Health / (hits.Sum(e => (double)e.Amount) / elapsed);
            var estimate = world.EstimateTimeToKill("boss");
            Require(Math.Abs(estimate - truth) <= truth * 0.3, $"Estimate {estimate:F0} s is not within 30% of {truth:F0} s.");
        });
    }
}
