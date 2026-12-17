using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// Automatic rotations for healers, tanks and outline-quality starting classes (docs/auto-rotation-design.md 3.6, 3.9.2,
/// 3.9.3, plan steps 8 and 9), enabled per job by the kit extension "autoRotation": { "model": "healer-v1" | "tank-v1" |
/// "outline-v1" } in data/jobs/curated/&lt;job&gt;.kit.json. A migrated job plans its whole GCD here (the data strategy steps
/// of data/jobs/strategies are not run for it) and its weave tier in <see cref="PlanRoleWeave"/>. Jobs and catalogs without
/// the extension keep the legacy planner unchanged. Every decision reads the actor's owned, level-legal actions by gameplay
/// key; ids appear only in kit data. Thresholds come from the kit (value + source); the fallbacks below repeat the kit values.
/// Sources re-read 2026-12-06 (web read only): BMR = awgil/ffxiv_bossmod @30dea8fa25, RSR = RotationSolverReborn @ab85a41d0d,
/// WRA = WrathCombo @e34e8b8489. Behaviour borrowed from GPL/BSD/LGPL code is re-implemented, not copied.
/// </summary>
public sealed partial class CombatWorld
{
    private const string HealerModel = "healer-v1";
    private const string TankModel = "tank-v1";
    private const string OutlineModel = "outline-v1";

    private bool UsesRoleRotation(ActorState actor) => RotationConfigFor(actor)?.Model is HealerModel or TankModel or OutlineModel;

    // ---------- shared helpers ----------

    private readonly Dictionary<string, long> downSince = new(StringComparer.Ordinal);

    /// <summary>Ticks since a dead ally was first seen dead by a planner (approximate: starts at the first observation).</summary>
    private long DownedFor(ActorState ally)
    {
        if (ally.Health > 0) { downSince.Remove(ally.Id); return 0; }
        if (!downSince.TryGetValue(ally.Id, out var at)) downSince[ally.Id] = at = Tick;
        return Tick - at;
    }

    /// <summary>
    /// Q11: a migrated healer that holds an instant charge while an ally is dead keeps it for the raise; neither the forecast
    /// heal pricing nor <c>BeginAbility</c> spends it on another spell (RSR WHM_Reborn SwiftLogic: heals bail out while
    /// Swiftcast is up and a raise is pending).
    /// </summary>
    private bool InstantReservedForRaise(ActorState actor) =>
        actor.InstantCharges > 0 && RotationConfigFor(actor)?.Model == HealerModel &&
        actors.Values.Any(ally => ally != actor && ally.Health <= 0 && ally.PendingRaiseHealth == 0) && actor.Abilities.Keys.Any(id => Raises(catalog.Ability(id)));

    /// <summary>Predicted HP fraction at the end of the forecast window (0 when it dies) and whether a heal can save it
    /// (BMR PartyHealth: a single pending hit of at least max HP excludes the member).</summary>
    private (double Fraction, bool Savable) PredictedHealth(ActorState ally, long horizonTicks)
    {
        var upcoming = UpcomingHealthEvents(ally, Tick + horizonTicks);
        var outcome = ProjectHealth(ally, upcoming);
        return (outcome.DeathAt.HasValue ? 0 : (double)outcome.Health / ally.MaxHealth, !upcoming.Any(e => e.Amount <= -ally.MaxHealth));
    }

    private bool RoleUse(ActorState actor, AbilityDefinition? ability, string? target, string rule, bool weave = false)
    {
        if (ability is null || actor.Cooldowns.GetValueOrDefault(ability.Id) > Tick) return false;
        if (weave && !CanWeave(actor, ability)) return false;
        if (!BeginAbility(actor, ability, target, null, false).Accepted) return false;
        Emit("strategy-rule", actor.Id, target, ability.Id, 0, SourceAction(ability), null, rule);
        return true;
    }

    private static IEnumerable<System.Text.Json.JsonElement> SelfStatuses(AbilityDefinition ability) =>
        StatusDefinitions(ability, "applyStatus").Where(d => PropText(d, "target") == "self");

    private bool InCombat() => enemies.Values.Any(e => e.Attackable && e.Enmity.Count > 0);

    private bool IsDotAction(AbilityDefinition a) => Gameplay.IsAttack(a) && !IsOffGlobal(a) &&
        (a.Tags.Contains("dot") || StatusDefinitions(a, "applyStatus").Any(d => PropText(d, "target") == "target" && Prop(d, "dotPotency") > 0));

    private long DotRemaining(ActorState actor, AbilityDefinition dot, EnemyState enemy)
    {
        foreach (var definition in StatusDefinitions(dot, "applyStatus").Where(d => PropText(d, "target") == "target"))
            return EnemyStatus(enemy, actor.Id, PropText(definition, "id")) is { } status ? Math.Max(0, status.ExpiresAt - Tick) : 0;
        return enemy.Dots.TryGetValue(actor.Id, out var own) && own.AbilityId == dot.Id ? Math.Max(0, own.ExpiresAt - Tick) : 0;
    }

    /// <summary>
    /// DoT upkeep with a time-to-kill gate: refresh at most <c>dotRefreshSeconds</c> before expiry (WRA WHM simple 3 s),
    /// skip targets dying within <c>dotTtkMinSeconds</c> (RSR DyingTimeToKill 10; BMR useOnDyingTarget false), and keep the
    /// DoT on at most <c>maxDotTargets</c> enemies (BMR xan WHM SelectDotTarget 2). Primary target first.
    /// </summary>
    private bool TryDot(ActorState actor, RotationConfig config, IReadOnlyList<AbilityDefinition> owned, EnemyState enemy, string rule)
    {
        var window = Seconds(config.Threshold("dotRefreshSeconds", 3));
        var gate = config.Threshold("dotTtkMinSeconds", 10);
        var cap = (int)config.Threshold("maxDotTargets", 2);
        foreach (var dot in owned.Where(IsDotAction).OrderByDescending(a => a.Rank).ThenBy(a => a.Id, StringComparer.Ordinal))
        {
            var carrying = enemies.Values.Count(e => e.Attackable && DotRemaining(actor, dot, e) > window);
            var target = enemies.Values.Where(e => e.Attackable && TimeToKill(e) > gate && CanReachSpellTarget(actor, dot, e.Position) &&
                    (DotRemaining(actor, dot, e) is var left && left > 0 ? left <= window : carrying < cap))
                .OrderByDescending(e => e == enemy).ThenBy(e => e.Position.Distance(actor.Position)).ThenBy(e => e.Definition.Id, StringComparer.Ordinal)
                .FirstOrDefault();
            if (target is not null && RoleUse(actor, dot, target.Definition.Id, rule)) return true;
        }
        return false;
    }

    private int EnemiesAround(CombatPoint center, double radius) =>
        enemies.Values.Count(e => e.Attackable && e.Position.Distance(center) <= radius && geometry.HasLineOfSight(center, e.Position));

    /// <summary>Enemies an attack would hit: around the caster for caster-centred areas, else around the target.</summary>
    private int AreaHits(ActorState actor, AbilityDefinition ability, EnemyState enemy) =>
        EnemiesAround(Gameplay.Flag(ability, "areaCenteredOnCaster") ? actor.Position : enemy.Position, Gameplay.Number(ability, "radiusMeters"));

    // ---------- GCD ----------

    private void PlanRole(ActorState actor)
    {
        var config = RotationConfigFor(actor)!;
        var owned = OwnedActions(actor);
        if (config.Model == HealerModel && PlanHealerSupport(actor, config, owned)) return;
        var enemy = NearestEnemy(actor);
        if (enemy is null) { PlanOutOfCombatGauge(actor, owned); return; }   // E27 rotation-PGL hook (PugilistGauges.cs): 鐵山鬥氣 between pulls
        actor.TargetId = enemy.Definition.Id;
        if (config.Model == HealerModel) { if (!PlanSpecGcd(actor, enemy)) PlanHealerDamage(actor, config, owned, enemy); return; }
        if (config.Model == OutlineModel)
        {
            // Song and charged-arrow handling stay the legacy selectors (they have their own timers, docs/job-rotations.md 6).
            var plan = new PlanContext(actor, catalog.Build(actor.BuildId)) { Enemy = enemy, TargetAcquired = true, Known = Acquired(actor) };
            PlanSelector("song", plan);
            if (PlanSelector("charged-arrow", plan)) return;
        }
        if (PlanSpecGcd(actor, enemy)) return;   // E22 spec rotation (SpecRotation.cs); the loop below stays the fallback
        if (OptionalActor(actor, "PCT") && PctOutlineMotif(actor, owned)) return;
        PlanDamageLoop(actor, config, owned, enemy);
    }

    /// <summary>
    /// Healer GCD support tier (3.9.3 Tier E/G): instant raise, area heal, forecast single heal, raise without Swiftcast,
    /// lily spenders. Returns true when a GCD was started (or the forecast holds one).
    /// </summary>
    private bool PlanHealerSupport(ActorState actor, RotationConfig config, IReadOnlyList<AbilityDefinition> owned)
    {
        var build = catalog.Build(actor.BuildId);
        var forecast = Seconds(config.Threshold("forecastSeconds", 4));
        var living = actors.Values.Where(a => a.Health > 0).Select(a => (Ally: a, Pred: PredictedHealth(a, forecast)))
            .Where(p => p.Pred.Savable).ToArray();
        var dying = living.Any(p => p.Pred.Fraction <= 0);
        var raise = owned.FirstOrDefault(Raises);
        var fallen = raise is null ? null : RaiseTarget(actor, raise, config);

        // 1. Raise with the instant already up, unless a living member dies first (a heal outranks it; the instant is kept).
        if (fallen is not null && actor.InstantCharges > 0 && !dying && RoleUse(actor, raise, fallen.Id, "heal.raise")) return true;
        // 2. Area heal when the party is evenly low (BMR ShouldHealInArea: Count > 1, stddev <= 0.25, average <= 0.75 within 15 y).
        if (PlanAreaHeal(actor, config, owned, living)) return true;
        // 3. Single heal: the forecast planner (gate build.HealBelowHealthFraction 0.65 = RSR _healthSingleSpell 0.65).
        if (build.HealBelowHealthFraction > 0 && PlanHealing(actor, build)) return true;
        // 4. Raise. With the instant: now. Swiftcast ready soon: no hard cast, a short GCD opens the weave slot for it
        //    (RSR EmergencyAbility: Swiftcast after a GCD). Swiftcast more than 8 s away (BMR Slowcast swiftcastCD > 8) or no
        //    enemy left: hard cast when not moving and no telegraph lands on the caster inside the cast (BMR hardcast mode;
        //    the telegraph guard is implementation_choice).
        if (fallen is not null)
        {
            if (actor.InstantCharges > 0 && RoleUse(actor, raise, fallen.Id, "heal.raise")) return true;
            var swift = owned.FirstOrDefault(a => Gameplay.Text(a, "roleEffect") == "swiftcast");
            var swiftIn = swift is null ? double.MaxValue : Math.Max(0, actor.Cooldowns.GetValueOrDefault(swift.Id) - Tick) / (double)TicksPerSecond;
            var castEnd = Tick + CastDuration(actor, raise!);
            var threatened = enemies.Values.Any(e => e.Telegraph is { } t && t.ResolvesAt <= castEnd &&
                (t.Shape == "single" ? e.AttackTargetId == actor.Id : InTelegraph(actor.Position, t)));
            var moving = (actor.MoveInput != default(CombatPoint) || ClientWalking(actor)) && !IsBound(actor);
            if ((swiftIn > config.Threshold("hardcastRaiseSwiftcastAwaySeconds", 8) || !enemies.Values.Any(e => e.Attackable)) &&
                !moving && !threatened && RoleUse(actor, raise, fallen.Id, "heal.raise-hardcast")) return true;
        }
        // 5. Lilies: Misery at a full Blood Lily, a lily heal when the gauge is full and its Blood Lily gain still fits
        //    (BMR xan WHM: Lily == 3 -> Solace; BloodLily == 3 -> Misery; RSR: Solace needs BloodLily < 3).
        //    BMR spends a capped lily only once Misery is unlocked; before that a capped lily costs nothing, a Solace costs a GCD.
        var target = NearestEnemy(actor);
        var miseries = owned.Where(a => Gameplay.IsAttack(a) && !IsOffGlobal(a) && GaugeMap(a, "gaugeCost").Any()).ToArray();
        foreach (var misery in miseries)
            if (target is not null && GaugeRestriction(actor, misery) is null && RoleUse(actor, misery, target.Definition.Id, "dps.misery")) return true;
        foreach (var lily in owned.Where(a => miseries.Length > 0 && Gameplay.IsHeal(a) && !Gameplay.Flag(a, "healArea") && GaugeMap(a, "gaugeCost").Any()))
        {
            var full = GaugeMap(lily, "gaugeCost").All(g => GaugeMaximum(actor, g.Id) > 0 && actor.Gauge(g.Id) >= GaugeMaximum(actor, g.Id));
            var fits = GaugeMap(lily, "gaugeGain").All(g => GaugeMaximum(actor, g.Id) <= 0 || actor.Gauge(g.Id) + g.Amount <= GaugeMaximum(actor, g.Id));
            var patient = living.OrderBy(p => (double)p.Ally.Health / p.Ally.MaxHealth).ThenBy(p => p.Ally.Id, StringComparer.Ordinal).FirstOrDefault().Ally;
            if (full && fits && patient is not null && RoleUse(actor, lily, patient.Id, "heal.lily-cap")) return true;
        }
        return false;
    }

    private ActorState? RaiseTarget(ActorState healer, AbilityDefinition raise, RotationConfig config) => actors.Values
        .Where(a => a != healer && a.Health <= 0 && a.PendingRaiseHealth == 0 && DownedFor(a) >= Seconds(config.Threshold("raiseDelaySeconds", 3)) &&
            CanReachSpellTarget(healer, raise, a.Position) &&
            !actors.Values.Any(o => o.Cast is { } c && Raises(c.Ability) && c.TargetId == a.Id))
        // BMR RaiseUtil.FindRaiseTargets order: healer, tank, then others.
        .OrderByDescending(a => catalog.Job(a.JobId).PartyRole switch { "healer" => 5, "tank" => 4, _ => 2 })
        .ThenBy(a => a.Id, StringComparer.Ordinal).FirstOrDefault();

    private bool PlanAreaHeal(ActorState actor, RotationConfig config, IReadOnlyList<AbilityDefinition> owned,
        IReadOnlyList<(ActorState Ally, (double Fraction, bool Savable) Pred)> living)
    {
        var near = living.Where(p => p.Ally.Position.Distance(actor.Position) <= config.Threshold("areaHealRadiusMeters", 15)).ToArray();
        if (near.Length < 2) return false;
        var average = near.Average(p => p.Pred.Fraction);
        var spread = Math.Sqrt(near.Average(p => (p.Pred.Fraction - average) * (p.Pred.Fraction - average)));
        if (spread > config.Threshold("areaHealSpread", 0.25) || average > config.Threshold("areaHealAverage", 0.75)) return false;
        bool HotMissing(AbilityDefinition a) => StatusDefinitions(a, "applyStatus").Any(d => PropText(d, "target") == "party" &&
            ActiveStatus(actor, PropText(d, "id")) is null);
        // BMR AutoWHM order: lily area heal, (Cure III), Medica; Medica II when its HoT is absent. Gauge heals first,
        // then a missing HoT, then the strongest heal.
        var areas = owned.Where(a => Gameplay.IsHeal(a) && Gameplay.Flag(a, "healArea") && !IsOffGlobal(a))
            .OrderByDescending(a => GaugeMap(a, "gaugeCost").Any()).ThenByDescending(HotMissing)
            .ThenByDescending(a => Value(actor, a, "healPotency")).ThenBy(a => a.Id, StringComparer.Ordinal);
        foreach (var heal in areas)
        {
            if (!HotMissing(heal) && StatusDefinitions(heal, "applyStatus").Any(d => PropText(d, "target") == "party") &&
                areas.Any(other => other != heal && !StatusDefinitions(other, "applyStatus").Any())) continue;
            var radius = Gameplay.Number(heal, "radiusMeters", 15);
            var center = Gameplay.Flag(heal, "areaCenteredOnCaster") ? actor : near.Select(p => p.Ally)
                .Where(a => CanReachSpellTarget(actor, heal, a.Position))
                .OrderByDescending(a => near.Count(p => p.Ally.Position.Distance(a.Position) <= radius)).ThenBy(a => a.Id, StringComparer.Ordinal).FirstOrDefault();
            if (center is not null && RoleUse(actor, heal, center.Id, "heal.party")) return true;
        }
        return false;
    }

    /// <summary>Healer damage when nobody needs healing (3.9.3 Tier G 3-6): DoT with TTK gate, Holy, filler.</summary>
    private void PlanHealerDamage(ActorState actor, RotationConfig config, IReadOnlyList<AbilityDefinition> owned, EnemyState enemy)
    {
        if (TryDot(actor, config, owned, enemy, "dot.upkeep")) return;
        // Holy: 3 targets within 8 y (RSR Holy AoeCount 3; BMR xan WHM Level == 70 ? 2 : 3), kit "areaBreakpoints".
        foreach (var holy in owned.Where(a => Gameplay.IsAttack(a) && !IsOffGlobal(a) && Gameplay.Flag(a, "areaCenteredOnCaster")))
            if (AreaHits(actor, holy, enemy) >= config.AreaTargets(actor.PermanentLevel, 3) && RoleUse(actor, holy, enemy.Definition.Id, "aoe.holy")) return;
        RoleUse(actor, FallbackAttack(actor, enemy, owned.Where(a => !GaugeMap(a, "gaugeCost").Any())), enemy.Definition.Id, "fallback.attack");
    }

    /// <summary>
    /// Combo / gauge / DoT / proc loop for tanks and outline jobs (3.9.2 Tier G; 3.9.4 outline). Combos come from the
    /// catalog's <c>comboAfter</c> chains; single versus area is chosen at combo step 1 by the kit's level-banded
    /// <c>areaBreakpoints</c> and kept mid-chain (3.6.2).
    /// </summary>
    private void PlanDamageLoop(ActorState actor, RotationConfig config, IReadOnlyList<AbilityDefinition> owned, EnemyState enemy)
    {
        var areaTargets = config.AreaTargets(actor.PermanentLevel, 3);
        var gcds = owned.Where(a => Gameplay.IsAttack(a) && !IsOffGlobal(a) && Gameplay.Number(a, "arrowChargeGroup") == 0).ToArray();
        bool IsArea(AbilityDefinition a) => Gameplay.Number(a, "radiusMeters") > 0;
        bool Spender(AbilityDefinition a) => GaugeMap(a, "gaugeCost").Any();
        bool Proc(AbilityDefinition a) => Gameplay.Flag(a, "requiresHawksEye") || Gameplay.Text(a, "requiresStatus").Length > 0;
        bool Ranged(AbilityDefinition a) => Gameplay.Flag(a, "preservesCombo") && Gameplay.Number(a, "rangeMeters", 25) > 5;
        bool Reach(AbilityDefinition a) => Gameplay.Flag(a, "areaCenteredOnCaster") ? AreaHits(actor, a, enemy) > 0 : CanReachSpellTarget(actor, a, enemy.Position);
        bool Try(AbilityDefinition? a, string rule) => a is not null && Reach(a) && RoleUse(actor, a, enemy.Definition.Id, rule);
        AbilityDefinition? Best(IEnumerable<AbilityDefinition> list) => list.Where(a => ReadyAction(actor, a) && Reach(a))
            .OrderByDescending(a => Value(actor, a, "potency")).ThenBy(a => a.Id, StringComparer.Ordinal).FirstOrDefault();

        // 0. Out of reach of every melee action: the ranged combo-preserving attack (WRA Tomahawk !InMeleeRange; BMR > 5 y).
        if (!gcds.Any(a => !Ranged(a) && Reach(a)) && Try(Best(gcds.Where(Ranged)), "ranged.uptime")) return;
        // 1. Procs (Straight Shot / Wide Volley): area version at the breakpoint.
        var procs = gcds.Where(Proc).ToArray();
        if (Try(Best(procs.Where(a => IsArea(a) && AreaHits(actor, a, enemy) >= areaTargets)), "proc.area") || Try(Best(procs.Where(a => !IsArea(a))), "proc")) return;
        // 2. DoTs (outline jobs only; tank kits have none).
        if (TryDot(actor, config, gcds, enemy, "dot.upkeep")) return;
        // 3. Gauge spender at >= its cost (WRA simple 50, RSR BeastGauge >= 50) unless the combo buff that the spender
        //    needs is down and the next combo gain still fits (WRA HasSurgingTempest; BMR riskOvercappingGauge).
        var buffIds = gcds.SelectMany(a => StatusDefinitions(a, "comboApplyStatus")).Select(d => PropText(d, "id")).Where(id => id.Length > 0).Distinct().ToArray();
        var buffDown = buffIds.Any(id => ActiveStatus(actor, id) is null);
        var nextGain = gcds.Where(a => ComboReady(actor, a) || !HasComboAfter(a)).SelectMany(a => GaugeMap(a, "comboGaugeGain")).Select(g => g.Amount).DefaultIfEmpty(0).Max();
        var spenders = gcds.Where(a => Spender(a) && GaugeRestriction(actor, a) is null &&
            (!buffDown || GaugeMap(a, "gaugeCost").Any(g => GaugeMaximum(actor, g.Id) > 0 && actor.Gauge(g.Id) + nextGain > GaugeMaximum(actor, g.Id)))).ToArray();
        if (Try(Best(spenders.Where(a => IsArea(a) && AreaHits(actor, a, enemy) >= areaTargets)), "gauge.cyclone") ||
            Try(Best(spenders.Where(a => !IsArea(a))), "gauge.inner-beast")) return;
        // 4. Combo continuation, keeping the chain chosen at step 1.
        var next = gcds.Where(a => ComboReady(actor, a) && !Spender(a)).ToArray();
        if (next.Length > 0)
        {
            var areaChain = actor.LastWeaponskill is { } last && IsArea(catalog.Ability(last));
            var chain = next.Where(a => IsArea(a) == areaChain).DefaultIfEmpty(next[0]).ToArray();
            // Buff upkeep: refresh at <= 10 s left (WRA WAR advanced WAR_SurgingRefreshRange 10; storms_eye adds 30 s capped at 60).
            var upkeep = chain.FirstOrDefault(a => StatusDefinitions(a, "comboApplyStatus").Any(d =>
                ActiveStatus(actor, PropText(d, "id")) is not { } s || s.ExpiresAt - Tick <= Seconds(config.Threshold("comboBuffRefreshSeconds", 10))));
            if (Try(upkeep, areaChain ? "aoe.combo" : "combo.upkeep")) return;
            // Low HP: the combo heal (project combo-heal selector, MRD.b6).
            if (actor.Health <= actor.MaxHealth * 0.5 && Try(chain.FirstOrDefault(a => Gameplay.Number(a, "comboHeal") > 0), "combo.heal")) return;
            var plain = chain.Where(a => !StatusDefinitions(a, "comboApplyStatus").Any()).OrderByDescending(a => Gameplay.Number(a, "comboPotency"))
                .ThenBy(a => a.Id, StringComparer.Ordinal).FirstOrDefault() ?? chain.First();
            if (Try(plain, areaChain ? "aoe.combo" : "combo.next")) return;
        }
        // 5. Combo start: area starter at the level breakpoint, else the single starter.
        var starters = gcds.Where(a => !HasComboAfter(a) && !Spender(a) && !Proc(a) && !IsDotAction(a) && !Ranged(a)).ToArray();
        if (Try(Best(starters.Where(a => IsArea(a) && AreaHits(actor, a, enemy) >= areaTargets)), "aoe.start")) return;
        if (Try(Best(starters.Where(a => !IsArea(a))), "combo.start")) return;
        // 6. Never idle while a legal attack exists (3.5 rule 6).
        RoleUse(actor, FallbackAttack(actor, enemy, gcds), enemy.Definition.Id, "fallback.attack");
    }

    // ---------- weave tier ----------

    private void PlanRoleWeave(ActorState actor)
    {
        var config = RotationConfigFor(actor)!;
        var owned = OwnedActions(actor);
        var enemy = NearestEnemy(actor);
        var inCombat = InCombat();
        var forecast = Seconds(config.Threshold("forecastSeconds", 4));
        if (config.Model == HealerModel)
        {
            var lockBefore = actor.AnimationLockUntil;
            PlanHealerWeave(actor, config, owned, enemy, inCombat, forecast);
            if (actor.AnimationLockUntil == lockBefore && actor.Cast is null) PlanSpecWeave(actor, enemy);   // E22: damage/utility oGCDs after support
            return;
        }
        if (inCombat && PlanInterrupt(actor, owned, config.Model == TankModel ? "tank.interrupt" : "role.interrupt")) return;
        if (config.Model == TankModel && PlanTankDuties(actor, config, owned, enemy, inCombat, forecast)) return;
        // Self heal (Second Wind) below half HP in combat (project data rule role.second-wind).
        if (inCombat && actor.Health < actor.MaxHealth * config.Threshold("selfHealBelowFraction", 0.5) &&
            RoleUse(actor, owned.FirstOrDefault(a => IsOffGlobal(a) && Gameplay.IsHeal(a)), actor.Id, "role.second-wind", true)) return;
        if (catalog.RoleActionsLoaded && inCombat && PlanRoleActionWeave(actor, owned, enemy, config.Threshold("selfHealBelowFraction", 0.5))) return;
        if (inCombat && PlanGaugeGenerator(actor, owned)) return;
        if (enemy is null || !inCombat) return;
        if (PlanSpecWeave(actor, enemy)) return;   // E22: the spec owns burst and oGCD damage when it covers the level
        PlanBurstWeave(actor, config, owned, enemy);
    }

    /// <summary>
    /// Off-GCD gauge generators of outline and healer kits (Aetherflow): used in combat when every point it grants still fits under the
    /// gauge maximum, so a spender (Lustrate, Fester, Painflare) has something to spend and nothing is wasted. Same rule as the tank
    /// planner's generator step (BMR VeynWAR ShouldUseInfuriate; RSR BeastGauge &lt;= 50); attacks that also grant gauge stay in the burst weave.
    /// </summary>
    private bool PlanGaugeGenerator(ActorState actor, IReadOnlyList<AbilityDefinition> owned)
    {
        foreach (var generator in owned.Where(a => IsOffGlobal(a) && !Gameplay.IsAttack(a) && !Gameplay.IsHeal(a) && GaugeMap(a, "gaugeGain").Any()))
            if (GaugeMap(generator, "gaugeGain").All(g => GaugeMaximum(actor, g.Id) > 0 && actor.Gauge(g.Id) + g.Amount <= GaugeMaximum(actor, g.Id)) &&
                RoleUse(actor, generator, actor.Id, "gauge.generate", true)) return true;
        return false;
    }

    /// <summary>Interrupt a flagged-interruptible cast, else stun it (BMR TankAI: in combat, CastInfo.Interruptible, within 3 y;
    /// RSR Low Blow: not a boss, Interject cooling). The range check is the action's own (BeginAbility).</summary>
    private bool PlanInterrupt(ActorState actor, IReadOnlyList<AbilityDefinition> owned, string rule)
    {
        var interrupts = owned.Where(a => Gameplay.Flag(a, "interrupt")).ToArray();
        var stuns = owned.Where(a => Gameplay.Number(a, "stunSeconds") > 0).OrderByDescending(IsOffGlobal).ToArray();
        if (interrupts.Length == 0 && stuns.Length == 0) return false;
        foreach (var caster in enemies.Values.Where(e => e.Attackable && e.Telegraph is not null && e.Enmity.Count > 0 && CastInterruptible(e))
                     .OrderBy(e => e.Position.Distance(actor.Position)).ThenBy(e => e.Definition.Id, StringComparer.Ordinal))
        {
            foreach (var cut in interrupts) if (RoleUse(actor, cut, caster.Definition.Id, rule, true)) return true;
            if (caster.Definition.IsBoss || caster.ControlImmuneUntil > Tick) continue;
            foreach (var stun in stuns) if (RoleUse(actor, stun, caster.Definition.Id, rule, true)) return true;
        }
        return false;
    }

    /// <summary>
    /// Tank duties (3.6.9, 3.9.2 Tier E/W): invulnerability, provoke, mitigation ladder by predicted HP, Oath overcap,
    /// stance, gauge generator. BMR xan TankAI AutoMit: PendingHPRatio &lt; 0.8 short mitigation, &lt; 0.6 or own tankbuster
    /// UseOneMit (long first, else Rampart + short; skipped while long, or Rampart and short, are active), PendingHPRaw &lt;= 0
    /// invulnerability; WRA PLD Hallowed Ground at HP &lt;= 20.
    /// </summary>
    private bool PlanTankDuties(ActorState actor, RotationConfig config, IReadOnlyList<AbilityDefinition> owned, EnemyState? enemy,
        bool inCombat, long forecast)
    {
        var predicted = PredictedHealth(actor, forecast).Fraction;
        var fraction = (double)actor.Health / actor.MaxHealth;
        bool Reduces(AbilityDefinition a) => SelfStatuses(a).Any(d => Prop(d, "damageTakenMultiplier", 1) < 1 || Prop(d, "blockFraction") > 0 && FlagOf(d, "alwaysBlock"));
        // Short mitigation: paid with a gauge (Sheltron) or marked "mitigationTier": "short" in the data (Raw Intuition, a 25 s recast).
        bool Short(AbilityDefinition a) => GaugeMap(a, "gaugeCost").Any() || Gameplay.Text(a, "mitigationTier") == "short";
        bool Active(AbilityDefinition a) => SelfStatuses(a).Any(d => ActiveStatus(actor, PropText(d, "id")) is not null);
        if (inCombat)
        {
            // Invulnerability (damageTakenMultiplier 0) or a health floor (Holmgang: hits cannot drop HP below 1).
            var invulnerable = owned.FirstOrDefault(a => IsOffGlobal(a) && SelfStatuses(a).Any(d => Prop(d, "damageTakenMultiplier", 1) == 0 || Prop(d, "healthFloor") > 0));
            if ((predicted <= 0 || fraction <= config.Threshold("invulnerableBelowFraction", 0.2)) &&
                RoleUse(actor, invulnerable, actor.Id, "tank.invulnerable", true)) return true;
            // Provoke an enemy that attacks a non-tank (BMR TankAI AutoProtect).
            var provoke = owned.FirstOrDefault(a => Gameplay.Flag(a, "provoke"));
            var loose = enemies.Values.Where(e => e.Attackable && e.Enmity.Count > 0 && EnmityTarget(e) is { } victim && victim != actor &&
                    catalog.Job(victim.JobId).PartyRole != "tank")
                .OrderBy(e => e.Position.Distance(actor.Position)).ThenBy(e => e.Definition.Id, StringComparer.Ordinal).FirstOrDefault();
            if (provoke is not null && loose is not null && RoleUse(actor, provoke, loose.Definition.Id, "tank.provoke-loose", true)) return true;

            var longs = owned.Where(a => Reduces(a) && !Short(a) && SelfStatuses(a).All(d => Prop(d, "damageTakenMultiplier", 1) > 0)).ToArray();
            var shorts = owned.Where(a => Reduces(a) && Short(a)).ToArray();
            var rampart = owned.FirstOrDefault(a => Gameplay.Number(a, "damageReduction") > 0);
            var longActive = longs.Any(Active);
            var shortActive = shorts.Any(Active);
            var rampartActive = actor.MitigationUntil > Tick;
            var buster = enemies.Values.Any(e => e.Telegraph is { } t && t.Shape == "single" && e.AttackTargetId == actor.Id &&
                t.ResolvesAt <= Tick + Seconds(config.Threshold("tankbusterWindowSeconds", 4)));
            if ((buster || predicted < config.Threshold("longMitigationBelowFraction", 0.6)) && !(longActive || rampartActive && shortActive))
            {
                var rule = buster ? "tank.mitigate-buster" : "tank.mitigate-low";
                foreach (var mit in longs) if (RoleUse(actor, mit, actor.Id, rule, true)) return true;
                if (!rampartActive && RoleUse(actor, rampart, actor.Id, rule, true)) return true;
                if (!shortActive) foreach (var mit in shorts) if (RoleUse(actor, mit, actor.Id, rule, true)) return true;
            }
            // Reprisal (雪仇, role action, roleEffect "reprisal"): enemies within 5 m deal 10% less. Used on the ladder's trigger (a tank
            // buster inside the window, or predicted HP below the long-mitigation fraction) while it is not already on the nearest enemy.
            // implementation_choice: no tool-reference rule was read for it; the threshold is the ladder's own.
            if ((buster || predicted < config.Threshold("longMitigationBelowFraction", 0.6)) && enemy is not null && enemy.ReprisalUntil <= Tick &&
                RoleUse(actor, owned.FirstOrDefault(a => Gameplay.Text(a, "roleEffect") == "reprisal"), actor.Id, "tank.reprisal", true)) return true;
            if (predicted < config.Threshold("shortMitigationBelowFraction", 0.8) && !shortActive)
                foreach (var mit in shorts) if (RoleUse(actor, mit, actor.Id, "tank.mitigate-short", true)) return true;
            // Thrill of Battle (maximum HP up and an immediate heal): when the tank is hurt or about to be (design 3.9.2: below 0.60
            // HP; implementation_choice for using the predicted value as well).
            foreach (var boost in owned.Where(a => IsOffGlobal(a) && SelfStatuses(a).Any(d => Prop(d, "maxHealthMultiplier", 1) > 1)))
                if (!Active(boost) && Math.Min(fraction, predicted) < config.Threshold("thrillBelowFraction", 0.6) &&
                    RoleUse(actor, boost, actor.Id, "tank.thrill", true)) return true;
            // Gap closer (Onslaught): out of melee reach of the nearest enemy and in range of the dash (BMR TankAI / RSR: close the gap).
            if (enemy is not null && actor.Position.Distance(enemy.Position) > 3.5)
                foreach (var dash in owned.Where(a => IsOffGlobal(a) && Gameplay.Flag(a, "gapCloser") && CanReachSpellTarget(actor, a, enemy.Position)))
                    if (RoleUse(actor, dash, enemy.Definition.Id, "tank.gap-close", true)) return true;
            // Oath overcap: spend a gauge-cost mitigation at the gauge maximum in combat (RSR WhenToSheltron 100, WRA 100); a
            // full gauge is otherwise wasted (JobSim simulate counted 95 points of Oath overcap on a harmless dummy).
            foreach (var mit in shorts)
                if (!Active(mit) && GaugeMap(mit, "gaugeCost").Any() &&
                    GaugeMap(mit, "gaugeCost").All(g => GaugeMaximum(actor, g.Id) > 0 && actor.Gauge(g.Id) >= GaugeMaximum(actor, g.Id)) &&
                    RoleUse(actor, mit, actor.Id, "gauge.sheltron", true)) return true;
        }
        // Stance on when it is off and no other living tank holds a stance (3.6.9; the ability toggles, so never press it when on).
        var stance = owned.FirstOrDefault(a => Gameplay.Number(a, "stanceEnmityMultiplier") > 1);
        if (stance is not null && actor.StanceEnmityMultiplier <= 1 &&
            !actors.Values.Any(a => a != actor && a.Health > 0 && catalog.Job(a.JobId).PartyRole == "tank" && a.StanceEnmityMultiplier > 1) &&
            RoleUse(actor, stance, actor.Id, "tank.stance", true)) return true;
        if (!inCombat) return false;
        // Gauge generator without overcap (BMR VeynWAR ShouldUseInfuriate: Gauge > 50 never; RSR BeastGauge <= 50).
        foreach (var generator in owned.Where(a => IsOffGlobal(a) && !Gameplay.IsAttack(a) && GaugeMap(a, "gaugeGain").Any()))
            if (GaugeMap(generator, "gaugeGain").All(g => GaugeMaximum(actor, g.Id) <= 0 || actor.Gauge(g.Id) + g.Amount <= GaugeMaximum(actor, g.Id)) &&
                RoleUse(actor, generator, actor.Id, "gauge.infuriate", true)) return true;
        return false;
    }

    /// <summary>
    /// Burst buffs and off-GCD damage. Buffs (Berserk, Fight or Flight, Raging Strikes, Barrage) in reach of the target, not
    /// under the manual policy, on a boss or a target living 15 s (project-data ttk 15; RSR/WRA use no gate). Off-GCD attacks
    /// while the buff is up or more than 15 s away (BMR xan PLD / WRA PLD: Circle of Scorn and Spirits Within when Fight or
    /// Flight cooldown &gt; 15).
    /// </summary>
    private void PlanBurstWeave(ActorState actor, RotationConfig config, IReadOnlyList<AbilityDefinition> owned, EnemyState enemy)
    {
        bool Buff(AbilityDefinition a) => a.Tags.Contains("burst") && !Gameplay.IsAttack(a) && Gameplay.Number(a, "songDamageMultiplier") == 0 &&
            !GaugeMap(a, "gaugeGain").Any();
        var buffs = owned.Where(Buff).ToArray();
        var melee = owned.Any(a => Gameplay.IsAttack(a) && Gameplay.Number(a, "rangeMeters", 25) <= 3);
        var inReach = !melee || actor.Position.Distance(enemy.Position) <= 3.5;
        if (actor.BurstPolicy != "manual" && inReach && (enemy.Definition.IsBoss || TimeToKill(enemy) >= config.Threshold("burstTtkMinSeconds", 15)))
            foreach (var buff in buffs)
            {
                if (Gameplay.Number(buff, "grantsHawksEyeSeconds") > 0 && (actor.HawksEye?.ExpiresAt ?? 0) > Tick) continue;
                if (Gameplay.Number(buff, "outgoingDamageMultiplier") > 1 && actor.RagingStrikes is { } rs && rs.ExpiresAt > Tick) continue;
                if (RoleUse(actor, buff, actor.Id, "burst.buff", true)) return;
            }
        var buffUp = buffs.Any(b => SelfStatuses(b).Any(d => ActiveStatus(actor, PropText(d, "id")) is not null));
        var buffAway = buffs.Length == 0 || buffs.All(b => actor.Cooldowns.GetValueOrDefault(b.Id) - Tick > Seconds(config.Threshold("ogcdHoldForBuffSeconds", 15)));
        if (buffUp || buffAway || actor.BurstPolicy == "manual")
            // Only instant ones: pld.spirits_within / gla.circle_of_scorn have no castSeconds, so the engine gives them its 2 s
            // default cast; weaving those would start a cast (data gap recorded in docs/auto-rotation-design.md 4.2).
            foreach (var attack in owned.Where(a => IsOffGlobal(a) && Gameplay.IsAttack(a) && Gameplay.Number(a, "arrowChargeGroup") == 0 &&
                         NaturallyInstant(actor, a) && GaugeRestriction(actor, a) is null &&
                         (!Gameplay.Flag(a, "gapCloser") || ChargesAvailable(actor, a) >= MaxCharges(actor, a))))
                if ((Gameplay.Flag(attack, "areaCenteredOnCaster") ? AreaHits(actor, attack, enemy) > 0 : CanReachSpellTarget(actor, attack, enemy.Position)) &&
                    RoleUse(actor, attack, enemy.Definition.Id, "ogcd.damage", true)) return;
    }

    /// <summary>
    /// Healer weave tier (3.9.3 Tier E/W): Swiftcast for a raise, emergency oGCD heal, Esuna, Regen on the tank,
    /// Presence of Mind, Lucid Dreaming. Esuna and Regen are utilities in this engine (no GCD), so they live here.
    /// </summary>
    private void PlanHealerWeave(ActorState actor, RotationConfig config, IReadOnlyList<AbilityDefinition> owned, EnemyState? enemy,
        bool inCombat, long forecast)
    {
        // 1. Swiftcast while a raise target waits and the raise is affordable (RSR RaisePlayerBySwift; BMR Swiftcast mode).
        var raise = owned.FirstOrDefault(Raises);
        if (raise is not null && actor.InstantCharges == 0 && RaiseTarget(actor, raise, config) is not null && actor.Mana >= ManaCost(actor, raise).Cost &&
            RoleUse(actor, owned.FirstOrDefault(a => Gameplay.Text(a, "roleEffect") == "swiftcast"), actor.Id, "heal.raise-swift", true)) return;
        // 1b. Thin Air (next spell costs nothing): before a raise that costs at least thinAirMinCost MP once the instant is up
        //     (design 3.6.5: WRA, BMR, RSR); for a heal only with every charge held, so the last charge stays for a raise.
        var thinAir = owned.FirstOrDefault(a => IsOffGlobal(a) && StatusDefinitions(a, "applyStatus").Any(d => FlagOf(d, "freeNextSpell")));
        if (thinAir is not null && (inCombat || raise is not null) && ActiveStatus(actor, PropText(StatusDefinitions(thinAir, "applyStatus").First(), "id")) is null)
        {
            var minCost = config.Threshold("thinAirMinCost", 1000);
            var raising = raise is not null && actor.InstantCharges > 0 && RaiseTarget(actor, raise, config) is not null && ManaCost(actor, raise).Cost >= minCost;
            var expensive = owned.Where(a => Gameplay.IsHeal(a) && !IsOffGlobal(a) && !Raises(a)).Select(a => ManaCost(actor, a).Cost).DefaultIfEmpty(0).Max() >= minCost;
            var hurt = inCombat && ChargesAvailable(actor, thinAir) >= MaxCharges(actor, thinAir) && expensive &&
                actors.Values.Any(a => a.Health > 0 && PredictedHealth(a, forecast) is { Savable: true } p && p.Fraction <= config.Threshold("ogcdHealFraction", 0.5));
            if ((raising || hurt) && RoleUse(actor, thinAir, actor.Id, raising ? "heal.thin-air-raise" : "heal.thin-air", true)) return;
        }
        // 2. Emergency oGCD heal: Benediction-type (full heal) at predicted <= 0.25 (WRA 20, RSR 0.30; between them,
        //    implementation_choice); other oGCD heals at <= 0.5 (BMR Tetragrammaton ratio < 0.5).
        if (inCombat)
            foreach (var heal in owned.Where(a => Gameplay.IsHeal(a) && IsOffGlobal(a) && !Gameplay.Flag(a, "healArea") &&
                         !a.Tags.Contains("survival")))
            {
                var full = Gameplay.Flag(heal, "healFullHealth");
                var threshold = full ? config.Threshold("emergencyHealFraction", 0.25) : config.Threshold("ogcdHealFraction", 0.5);
                var patient = actors.Values.Where(a => a.Health > 0 && CanReachSpellTarget(actor, heal, a.Position))
                    .Select(a => (Ally: a, Pred: PredictedHealth(a, forecast))).Where(p => p.Pred.Savable && p.Pred.Fraction <= threshold)
                    .OrderBy(p => p.Pred.Fraction).ThenBy(p => p.Ally.Id, StringComparer.Ordinal).FirstOrDefault().Ally;
                if (patient is not null && RoleUse(actor, heal, patient.Id, full ? "heal.benediction" : "heal.ogcd", true)) return;
            }
        // 2b. Party oGCDs (Asylum: heal over time on the caster's spot; Temperance: party mitigation; Assize: area attack and heal).
        //     Area average and spread as the GCD area heal (BMR PartyHealth); an incoming raidwide within partyMitigationWindowSeconds
        //     (design 3.9.3: five seconds) triggers the shield/mitigation tools; Asylum needs the caster standing still.
        if (inCombat && PlanPartyWeave(actor, config, owned, enemy, forecast)) return;
        // 3. Esuna: removable debuff that outlasts the next GCD + 1.14 s (BMR HealerAI) on a member at >= 40% HP (WRA 40).
        var cleanse = owned.FirstOrDefault(a => Gameplay.Flag(a, "cleanseOrWard"));
        if (cleanse is not null)
        {
            var gcdLeft = Math.Max(0, actor.NextCastAt - Tick);
            bool Worth(ActorState a, string key) => key == "bind" ||
                a.Poisons.TryGetValue(key, out var p) && p.ExpiresAt - Tick > gcdLeft + Seconds(config.Threshold("cleanseMinRemainingSeconds", 1.14));
            var patient = actors.Values.Where(a => a.Health > 0 && RemovableStatus(a) is { } key && Worth(a, key) &&
                    a.Health >= a.MaxHealth * config.Threshold("cleanseAboveFraction", 0.4) && CanReachSpellTarget(actor, cleanse, a.Position))
                .OrderBy(a => (double)a.Health / a.MaxHealth).ThenBy(a => a.Id, StringComparer.Ordinal).FirstOrDefault();
            if (patient is not null && RoleUse(actor, cleanse, patient.Id, "heal.esuna", true)) return;
        }
        // 4. Regen on the tank: absent, tank HP below 80% and above 30% (WRA WHM advanced Regen HP upper 80 / lower 30;
        //    RSR RegenHeal 0.3).
        var regen = owned.FirstOrDefault(a => StatusDefinitions(a, "applyStatus").Any(d => PropText(d, "target") == "ally" && Prop(d, "hotPotency") > 0));
        var tank = actors.Values.Where(a => a.Health > 0 && catalog.Job(a.JobId).PartyRole == "tank").OrderBy(a => a.Id, StringComparer.Ordinal).FirstOrDefault();
        if (inCombat && regen is not null && tank is not null)
        {
            var hot = StatusDefinitions(regen, "applyStatus").First(d => PropText(d, "target") == "ally");
            var fraction = (double)tank.Health / tank.MaxHealth;
            if (ActiveStatus(tank, PropText(hot, "id")) is null && fraction < config.Threshold("regenBelowFraction", 0.8) &&
                fraction > config.Threshold("regenAboveFraction", 0.3) && CanReachSpellTarget(actor, regen, tank.Position) &&
                RoleUse(actor, regen, tank.Id, "heal.regen", true)) return;
        }
        if (!inCombat) return;
        if (PlanGaugeGenerator(actor, owned)) return;
        // 5. Presence of Mind after 3 GCDs of combat (WRA NumberOfGcdsUsed >= 3, read as 7.5 s) on a target living 10 s
        //    (RSR ModifyPresenceOfMindPvE TimeToKill 10); not under the manual policy.
        var haste = owned.FirstOrDefault(a => Gameplay.Number(a, "hasteMultiplier") is > 0 and < 1);
        if (haste is not null && actor.BurstPolicy != "manual" && enemy is not null && actor.HasteUntil <= Tick &&
            CombatSeconds() >= config.Threshold("presenceAfterCombatSeconds", 7.5) && TimeToKill(enemy) >= config.Threshold("presenceTtkMinSeconds", 10) &&
            RoleUse(actor, haste, actor.Id, "burst.presence", true)) return;
        // 6. Lucid Dreaming at MP <= 70% (BMR xan WHM: MP <= MaxMP * 0.7, in combat).
        if (actor.LucidUntil <= Tick && actor.Mana <= actor.MaxMana * config.Threshold("lucidManaFraction", 0.7) &&
            RoleUse(actor, owned.FirstOrDefault(a => Gameplay.Text(a, "roleEffect") == "lucid"), actor.Id, "role.lucid", true)) return;
    }

    /// <summary>
    /// Healer party oGCDs of the weave tier (design 3.9.3 Tier W 2, 3, 7). Asylum-type: an oGCD whose status is a party heal over time;
    /// Temperance-type: an oGCD whose party status reduces damage taken; Assize-type: an oGCD that attacks and heals
    /// (<c>attackHealPotency</c>). Thresholds are kit data (implementation_choice unless the kit says otherwise).
    /// </summary>
    private bool PlanPartyWeave(ActorState actor, RotationConfig config, IReadOnlyList<AbilityDefinition> owned, EnemyState? enemy, long forecast)
    {
        var radius = config.Threshold("areaHealRadiusMeters", 15);
        var near = actors.Values.Where(a => a.Health > 0 && a.Position.Distance(actor.Position) <= radius)
            .Select(a => (Ally: a, Pred: PredictedHealth(a, forecast))).Where(p => p.Pred.Savable).ToArray();
        if (near.Length < 2 && !owned.Any(a => a.Gameplay.TryGetProperty("attackHealPotency", out _))) return false;
        var average = near.Length == 0 ? 1 : near.Average(p => p.Pred.Fraction);
        var spread = near.Length == 0 ? 0 : Math.Sqrt(near.Average(p => (p.Pred.Fraction - average) * (p.Pred.Fraction - average)));
        var window = Seconds(config.Threshold("partyMitigationWindowSeconds", 5));
        var raidwide = near.Length >= 2 && enemies.Values.Any(e => e.Telegraph is { } t && t.Shape != "single" && t.ResolvesAt <= Tick + window &&
            near.Count(p => InTelegraph(p.Ally.Position, t)) >= 2);
        var moving = actor.MoveInput != default(CombatPoint) || ClientWalking(actor);
        bool PartyStatus(AbilityDefinition a, Func<System.Text.Json.JsonElement, bool> match) =>
            StatusDefinitions(a, "applyStatus").Any(d => PropText(d, "target") == "party" && match(d));
        bool Absent(AbilityDefinition a) => !StatusDefinitions(a, "applyStatus").Any(d => ActiveStatus(actor, PropText(d, "id")) is not null);
        foreach (var hot in owned.Where(a => IsOffGlobal(a) && !Gameplay.IsAttack(a) && !Gameplay.IsHeal(a) && PartyStatus(a, d => Prop(d, "hotPotency") > 0)))
            if (Absent(hot) && !moving && near.Length >= 2 && (raidwide || average <= config.Threshold("areaHealAverage", 0.75) && spread <= config.Threshold("areaHealSpread", 0.25)) &&
                RoleUse(actor, hot, actor.Id, "heal.party-hot", true)) return true;
        foreach (var shield in owned.Where(a => IsOffGlobal(a) && !Gameplay.IsAttack(a) && !Gameplay.IsHeal(a) && PartyStatus(a, d => Prop(d, "damageTakenMultiplier", 1) < 1)))
            if (Absent(shield) && near.Length >= 2 && (raidwide || average <= config.Threshold("partyMitigationBelowFraction", 0.6)) &&
                RoleUse(actor, shield, actor.Id, "heal.party-mitigation", true)) return true;
        foreach (var assize in owned.Where(a => IsOffGlobal(a) && Gameplay.Number(a, "attackHealPotency") > 0 && GaugeRestriction(actor, a) is null))
        {
            var hits = enemy is not null && Gameplay.Number(assize, "potency") > 0 && AreaHits(actor, assize, enemy) > 0;
            if ((hits || near.Length >= 2 && average <= config.Threshold("assizeAverageFraction", 0.85)) && RoleUse(actor, assize, actor.Id, "heal.assize", true)) return true;
        }
        return false;
    }

    /// <summary>
    /// Whether the enemy's current cast may be interrupted: the attack's explicit <c>Interruptible</c> flag, else the legacy
    /// rule (any non-boss telegraph), so content without the flag behaves as before.
    /// </summary>
    private static bool CastInterruptible(EnemyState enemy) =>
        enemy.Telegraph is not null && (enemy.PendingAttack?.Interruptible ?? !enemy.Definition.IsBoss);
}
