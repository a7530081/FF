using Reimagined.Combat;
using Reimagined.Runs;

/// <summary>
/// Party limit break (Combat/LimitBreak.cs): gauge bars by party size and fill, the TC Action rows 203-205 as the source of
/// cast/range/radius/potency, manual refusals, Meteor resolution and the no-chore auto rule. Engineering checks only.
/// </summary>
internal static class LimitBreakChecks
{
    public static void Register(SkillCatalog catalog, Action<string, Action> check)
    {
        void Require(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); }
        RunState Run(string id, string job, int level, bool? autoLimit = null) => new()
        {
            Id = "run-" + id, CharacterId = id, JobId = job, BuildId = job == "BLM" ? "blm.umbral_tempest" : "thm.foundation",
            PermanentLevelAtEntry = level, AutoLimitBreak = autoLimit,
            AbilityQuestsAtEntry = catalog.Abilities.Select(a => a.RequiredQuestId).Where(q => q > 0).ToHashSet(),
            Abilities = new(StringComparer.Ordinal) { ["thm.blizzard"] = 1 },
        };
        EnemyDefinition Enemy(string id, double x, double z, bool boss, int health = 1_000_000) =>
            new(id, "Limit validation " + id, new CombatPoint(x, z), health, boss, 30, Attacks: []);
        // p0 is the leader (BLM Lv30 unless given); the others are THM companions (autopilot). Auto-casting is off unless asked.
        CombatWorld World(int members, IReadOnlyList<EnemyDefinition> enemies, string leaderJob = "BLM", bool autoCast = false)
        {
            var world = new CombatWorld(catalog, new EncounterDefinition("limit-test", "Limit validation", enemies));
            for (var i = 0; i < members; i++)
            {
                world.AddActor("p" + i, Run("p" + i, i == 0 ? leaderJob : "THM", 30), new CombatPoint(-2 + 0.5 * i, 0), i > 0);
                world.SetAutoCast("p" + i, autoCast);
            }
            return world;
        }
        LimitGaugeSnapshot Gauge(CombatWorld world) => world.Snapshot().LimitBreak!;

        check("limit_gauge_bars_follow_party_size_and_fill_from_time_damage_and_hits", () =>
        {
            Require(CombatWorld.LimitBarsFor(1) == 1 && CombatWorld.LimitBarsFor(4) == 2 && CombatWorld.LimitBarsFor(5) == 3 &&
                CombatWorld.LimitBarsFor(8) == 3, "Bars by party size changed.");
            var world = World(4, [Enemy("dummy", 0, 8, false, 4000)]);
            var start = Gauge(world);
            Require(start.Bars == 2 && start.Maximum == 20000 && start.UnitsPerBar == 10000 && start.Value == 0 && start.InCombat,
                "A four-member party does not start with an empty two-bar gauge.");
            world.Advance(60);
            Require(Gauge(world).Value == 50, $"One second in combat gave {Gauge(world).Value}, expected 50.");
            Require(world.RequestAbility("p0", "thm.blizzard", "dummy").Accepted, "Manual Blizzard refused.");
            world.Advance(150);
            var hit = world.Snapshot().Events.Single(e => e.Kind == "damage" && e.AbilityId == "thm.blizzard");
            var expected = 50 + 150 * 50 / 60.0 + 2500.0 * hit.Amount / 4000;
            Require(Math.Abs(Gauge(world).Value - expected) <= 2, $"Damage fill {Gauge(world).Value} != {expected:0.0} for a {hit.Amount} hit.");
            var quiet = World(1, [Enemy("gone", 0, 8, false)]);
            quiet.RemoveEnemy("gone", "test");
            quiet.Advance(600);
            Require(Gauge(quiet).Value == 0 && !Gauge(quiet).InCombat && Gauge(quiet).Bars == 1, "The gauge filled out of combat or a solo actor has more than one bar.");
            var hurt = World(1, [Enemy("biter", 0, 2, false) with { Attacks = [new EnemyAttackDefinition("bite", TelegraphSeconds: 0.5, Radius: 3, Damage: 100)] }]);
            hurt.Advance(300);
            var taken = hurt.Snapshot().Events.Where(e => e.Kind == "enemy-hit").Sum(e => e.Amount);
            Require(taken > 0 && Gauge(hurt).Value >= 300 * 50 / 60 + 2000 * taken / 1000 - 2, $"Damage taken {taken} did not add its share ({Gauge(hurt).Value}).");
        });

        check("limit_break_rows_come_from_tc_actions_203_204_205_and_follow_job_and_level", () =>
        {
            var world = World(8, [Enemy("boss", 0, 10, true)]);
            world.SetLimitGauge(30000);
            var rows = Gauge(world).Abilities;
            var blm = rows.Where(r => r.ActorId == "p0").OrderBy(r => r.Tier).ToArray();
            Require(blm.Select(r => r.AbilityId).SequenceEqual(["caster.skyshard", "caster.starstorm", "blm.meteor"]), "BLM limit breaks are not the three caster rows.");
            Require(blm.Select(r => r.SourceActionId).SequenceEqual([203, 204, 205]), "Source Action rows are not 203/204/205.");
            Require(blm.Select(r => r.CastSeconds).SequenceEqual([2.0, 3.0, 4.5]) && blm.Select(r => r.RadiusMeters).SequenceEqual([8.0, 10.0, 15.0]) &&
                blm.All(r => r.RangeMeters == 25) && blm.Select(r => r.Potency).SequenceEqual([1650, 3600, 6150]),
                "Cast/effect range/range/potency differ from the TC rows (2.0/3.0/4.5 s, 8/10/15 m, 25 m, 1650/3600/6150).");
            Require(blm.All(r => r.Ready), "A full three-bar gauge does not ready every BLM limit break.");
            Require(rows.Where(r => r.ActorId == "p1").Select(r => r.AbilityId).SequenceEqual(["caster.skyshard", "caster.starstorm"]),
                "THM must own Skyshard and Starstorm but not Meteor (catalog: Meteor is BLM only).");
        });

        check("limit_break_refusals_name_the_reason", () =>
        {
            var four = World(4, [Enemy("boss", 0, 10, true), Enemy("far", 0, 40, false)]);
            CombatCommandResult Ask(CombatWorld w, string actor, string ability, string? target = "boss") => w.RequestLimitBreak(actor, ability, target);
            Require(Ask(four, "p0", "blm.fire_iv").Reason == "limit-break-unknown-ability", "A loadout action passed as a limit break.");
            Require(Ask(four, "p1", "blm.meteor").Reason == "limit-break-wrong-job", "THM was allowed Meteor.");
            Require(Ask(four, "p0", "blm.meteor").Reason == "limit-break-party-too-small", "Meteor (3 bars) allowed in a two-bar party.");
            Require(Ask(four, "p0", "caster.starstorm").Reason == "limit-break-gauge-not-full", "An empty gauge fired.");
            four.SetLimitGauge(20000);
            Require(Ask(four, "p0", "caster.starstorm", "nobody").Reason == "limit-break-invalid-target", "Unknown target accepted.");
            Require(Ask(four, "p0", "caster.starstorm", "far").Reason == "limit-break-target-out-of-range", "A target 40 m away accepted (range 25 m).");
            var calm = World(4, [Enemy("boss", 0, 10, true)]);
            calm.SetLimitGauge(20000);
            calm.RemoveEnemy("boss", "test");
            Require(Ask(calm, "p0", "caster.starstorm", null).Reason == "limit-break-not-in-combat", "A limit break out of combat was accepted.");
            Require(Gauge(four).Value == 20000, "A refused request consumed the gauge.");
        });

        check("manual_meteor_cancels_a_hardcast_lands_its_tc_area_and_spends_three_bars_once", () =>
        {
            var world = World(8, [Enemy("boss", 0, 10, true), Enemy("add-in", 6, 18, false), Enemy("add-out", 0, 30, false)]);
            world.SetLimitGauge(30000);
            Require(world.RequestAbility("p0", "thm.blizzard", "boss").Accepted, "Blizzard hardcast refused.");
            world.Advance(10);
            var accepted = world.RequestLimitBreak("p0", "blm.meteor", "boss");
            Require(accepted.Accepted, "Meteor refused with a full three-bar gauge: " + accepted.Reason);
            var state = world.Snapshot();
            var caster = state.Actors.Single(a => a.Id == "p0");
            Require(caster.Cast is { AbilityId: "blm.meteor", SourceActionId: 205 } cast && cast.CompletesAt - cast.StartedAt == 270,
                "Meteor is not a 4.5 s (270 tick) cast of Action 205.");
            Require(state.Events.Any(e => e.Kind == "cast-cancelled" && e.AbilityId == "thm.blizzard" && e.Detail == "limit-break"), "The manual limit break did not cancel the hardcast.");
            var used = state.Events.Single(e => e.Kind == "limit-break-used");
            Require(used.ActorId == "p0" && used.AbilityId == "blm.meteor" && used.Amount == 3 && used.SourceActionId == 205 && used.Detail == "manual:tier-3",
                "limit-break-used event is missing its actor, ability, tier or source row.");
            Require(state.LimitBreak!.Value == 0 && state.LimitBreak.LastUsedBy == "p0" && state.LimitBreak.LastAbilityId == "blm.meteor",
                "Meteor did not spend the three bars at cast start.");
            world.SetLimitGauge(30000);
            Require(world.RequestLimitBreak("p1", "caster.starstorm", "boss").Reason == "limit-break-in-progress", "A second limit break started during Meteor.");
            world.SetLimitGauge(0);
            world.SyncLoadout("p0", Run("p0", "BLM", 30)); // a draft during the cast must not interrupt it
            world.Advance(270);
            var after = world.Snapshot();
            var hits = after.Events.Where(e => e.Kind == "damage" && e.AbilityId == "blm.meteor").ToArray();
            var expected = (int)Math.Round(6150 * CombatWorld.LimitDamageScale);
            Require(hits.Length == 2 && hits.All(h => h.Amount == expected) && hits.Select(h => h.TargetId).OrderBy(t => t).SequenceEqual(["add-in", "boss"]),
                $"Meteor hits {string.Join(",", hits.Select(h => h.TargetId + "=" + h.Amount))}; expected boss and add-in (15 m) at {expected}.");
            Require(after.Events.Any(e => e.Kind == "cast-completed" && e.AbilityId == "blm.meteor" && e.SourceActionId == 205), "No cast-completed for Meteor.");
            Require(after.LimitBreak!.Value < 1000, $"Meteor's own damage filled the gauge ({after.LimitBreak.Value}).");
        });

        check("auto_limit_break_fires_once_on_a_boss_with_a_full_gauge_by_the_designated_member", () =>
        {
            // Trash only: a full gauge is held.
            var trash = World(4, [Enemy("trash", 0, 10, false)], autoCast: true);
            trash.SetLimitGauge(20000);
            trash.Advance(240);
            Require(!trash.Snapshot().Events.Any(e => e.Kind == "limit-break-used"), "The auto rule fired on a non-boss.");
            // Boss, gauge one bar short of full: held.
            var partial = World(4, [Enemy("boss", 0, 10, true)], autoCast: true);
            partial.SetLimitGauge(15000);
            partial.Advance(30);
            Require(!partial.Snapshot().Events.Any(e => e.Kind == "limit-break-used"), "The auto rule fired before the gauge was full.");
            // Boss, full two-bar gauge: the leader (BLM) fires its best limit break allowed by two bars, exactly once.
            var boss = World(4, [Enemy("boss", 0, 10, true)], autoCast: true);
            boss.SetLimitGauge(20000);
            boss.Advance(400);
            var used = boss.Snapshot().Events.Where(e => e.Kind == "limit-break-used").ToArray();
            Require(used.Length == 1 && used[0].ActorId == "p0" && used[0].AbilityId == "caster.starstorm" && used[0].Detail == "auto:tier-2",
                $"Auto use: {string.Join(",", used.Select(e => e.ActorId + ":" + e.AbilityId + ":" + e.Detail))}.");
            Require(boss.Snapshot().Events.Count(e => e.Kind == "damage" && e.AbilityId == "caster.starstorm") == 1, "Starstorm did not land once.");
            // Leader's setting off (career setting via the run): nobody fires.
            var held = new CombatWorld(catalog, new EncounterDefinition("limit-test", "held", [Enemy("boss", 0, 10, true)]));
            held.AddActor("p0", Run("p0", "BLM", 30, autoLimit: false), new CombatPoint(-2, 0));
            for (var i = 1; i < 4; i++) held.AddActor("p" + i, Run("p" + i, "THM", 30), new CombatPoint(-2 + 0.5 * i, 0), true);
            held.SetLimitGauge(20000);
            held.Advance(400);
            Require(!held.Snapshot().Events.Any(e => e.Kind == "limit-break-used") && held.Snapshot().LimitBreak!.Value == 20000 &&
                !held.Snapshot().LimitBreak!.AutoActorIds.Contains("p0"), "The leader's off setting did not hold the gauge for a manual limit break.");
            // Leader's auto-battle off but limit break setting on: the first companion that owns a limit break fires instead.
            var manualLeader = World(4, [Enemy("boss", 0, 10, true)], autoCast: true);
            manualLeader.SetAutoCast("p0", false);
            manualLeader.SetLimitGauge(20000);
            manualLeader.Advance(400);
            var companion = manualLeader.Snapshot().Events.Where(e => e.Kind == "limit-break-used").ToArray();
            Require(companion.Length == 1 && companion[0].ActorId == "p1" && companion[0].AbilityId == "caster.starstorm",
                "With the leader casting manually, companion p1 did not take the limit break.");
        });
    }
}
