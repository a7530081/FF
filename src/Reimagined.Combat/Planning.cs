using Reimagined.Runs;

namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    private EnemyState? NearestEnemy(ActorState actor)
    {
        if (!actor.AutoPilot && actor.PreferredTargetId is { } id && enemies.TryGetValue(id, out var selected) && selected.Attackable)
            return selected;
        if (actor.AutoPilot && actor.PullTargetId is { } pickup && enemies.TryGetValue(pickup, out var nextPack) && nextPack.Attackable)
            return nextPack;
        if (actor.AutoPilot && actor.JobWeaponReady && actors.Count > 1 && catalog.Job(actor.JobId).PartyRole == "tank")
        {
            var loose = enemies.Values.Where(mob => mob.Attackable && !mob.Definition.IsBoss && mob.Enmity.Count > 0 &&
                    mob.Position.Distance(actor.Position) <= 15 && geometry.HasLineOfSight(actor.Position,mob.Position))
                .Select(mob => (Mob:mob, Victim:EnmityTarget(mob)))
                .Where(pair => pair.Victim != null && pair.Mob.Enmity.GetValueOrDefault(pair.Victim.Id) > 0 &&
                    catalog.Job(pair.Victim.JobId).PartyRole != "tank")
                .OrderByDescending(pair => catalog.Job(pair.Victim!.JobId).PartyRole == "healer")
                .ThenBy(pair => pair.Mob.Position.Distance(actor.Position)).FirstOrDefault();
            if (loose.Mob != null) return loose.Mob;
        }
        return enemies.Values.Where(enemy => enemy.Attackable)
            .OrderByDescending(enemy => enemy.Definition.TargetPriority).ThenBy(enemy => actor.Position.Distance(enemy.Position))
            .ThenBy(enemy => enemy.Definition.Id, StringComparer.Ordinal).FirstOrDefault();
    }

    private IReadOnlyList<AbilityDefinition> Acquired(ActorState actor) => actor.Abilities.Keys.Select(catalog.Ability).ToArray();

    private static bool NaturallyInstant(ActorState actor, AbilityDefinition ability) =>
        Gameplay.Number(ability, "castSeconds", Gameplay.IsTransition(ability) ? 3.5 : 2) == 0 ||
        actor.Firestarter && Gameplay.Flag(ability, "useWhenEnteringAstralFire") ||
        Gameplay.Number(ability, "instantAtPermanentLevel", 101) <= actor.PermanentLevel;

    /// <summary>
    /// The planner runs the actor's strategy steps in order (data/jobs/strategies/&lt;job&gt;.json for the level bracket, else
    /// the default step list). A step is either a data rule (conditions -> ability ids) or a generic selector that chooses
    /// abilities by gameplay keys. The default list reproduces the pre-data planner exactly.
    /// </summary>
    private void PlanCast(ActorState actor)
    {
        // Migrated healer/tank/outline jobs (kit "autoRotation") plan their whole GCD in RoleRotation.cs.
        if (UsesRoleRotation(actor)) { PlanRole(actor); return; }
        var build = catalog.Build(actor.BuildId);
        var plan = new PlanContext(actor, build);
        foreach (var step in StrategySteps(actor))
        {
            if (step.Selector is { } selector)
            {
                if (RunSelector(selector, plan)) return;
            }
            else if (RunRule(step, plan)) return;
        }
    }

    private sealed class PlanContext(ActorState actor, BuildDefinition build)
    {
        public ActorState Actor { get; } = actor;
        public BuildDefinition Build { get; } = build;
        public EnemyState? Enemy { get; set; }
        public bool TargetAcquired { get; set; }
        public IReadOnlyList<AbilityDefinition>? Known { get; set; }
    }

    private AbilityDefinition? OwnedBy(ActorState actor, Func<AbilityDefinition, bool> predicate) =>
        actor.Abilities.Keys.Select(catalog.Ability).FirstOrDefault(predicate);

    private bool RunSelector(string selector, PlanContext plan)
    {
        var actor = plan.Actor;
        var build = plan.Build;
        switch (selector)
        {
            case "heal-forecast":
                return build.HealBelowHealthFraction > 0 && PlanHealing(actor, build);
            case "cleanse":
                PlanCleanse(actor);
                return false;
            case "acquire-target":
                return AcquireTarget(plan);
        }
        if (!plan.TargetAcquired && AcquireTarget(plan)) return true;
        return PlanSelector(selector, plan);
    }

    private bool AcquireTarget(PlanContext plan)
    {
        var actor = plan.Actor;
        plan.TargetAcquired = true;
        var enemy = NearestEnemy(actor);
        plan.Enemy = enemy;
        if (enemy is null)
        {
            var recovery = OwnedBy(actor, ability => Gameplay.Flag(ability, "useOutsideCombat"));
            if (actor.UmbralIce > 0 && (actor.UmbralHearts < 3 || actor.UmbralIce < 3 || actor.Mana < actor.MaxMana) &&
                recovery is not null)
                BeginAbility(actor, recovery, null, null, false);
            return true;
        }
        actor.TargetId = enemy.Definition.Id;
        plan.Known = Acquired(actor);
        return false;
    }

    private void PlanCleanse(ActorState actor)
    {
        if (OwnedBy(actor, ability => Gameplay.Flag(ability, "cleanseOrWard")) is { } paean)
        {
            if (actor.Cooldowns.GetValueOrDefault(paean.Id) <= Tick)
            {
                var patient = actors.Values.Where(ally => ally.Health > 0 && RemovableStatus(ally) != null &&
                    CanReachSpellTarget(actor,paean,ally.Position)).OrderBy(ally => (double)ally.Health / ally.MaxHealth)
                    .ThenBy(ally => ally.Id,StringComparer.Ordinal).FirstOrDefault();
                if (patient != null) BeginAbility(actor,paean,patient.Id,null,false);
            }
        }
    }

    /// <summary>Generic selectors after a target exists. Each picks abilities by gameplay keys only.</summary>
    private bool PlanSelector(string selector, PlanContext plan)
    {
        var actor = plan.Actor;
        var build = plan.Build;
        var enemy = plan.Enemy!;
        var known = plan.Known!;
        switch (selector)
        {
            case "song":
            {
                var song = known.Where(a => Gameplay.Number(a,"songDamageMultiplier") > 1)
                    .Where(a => actor.Cooldowns.GetValueOrDefault(a.Id) <= Tick || known.Count(k => Gameplay.Number(k,"songDamageMultiplier") > 1) == 1)
                    .OrderBy(a => Gameplay.Number(a,"songPriority")).FirstOrDefault();
                if (song != null && actor.Song == null && actor.BurstPolicy != "manual") BeginAbility(actor,song,actor.Id,null,false);
                return false;
            }
            case "charged-arrow":
            {
                var arrow = known.FirstOrDefault(a => Gameplay.Number(a,"arrowChargeGroup") > 0 && Gameplay.Number(a,"radiusMeters") == 0);
                var areaArrow = known.FirstOrDefault(a => Gameplay.Number(a,"arrowChargeGroup") > 0 && Gameplay.Number(a,"radiusMeters") > 0);
                if (areaArrow != null && (arrow == null || enemies.Values.Count(t => t.Attackable &&
                        t.Position.Distance(enemy.Position) <= Gameplay.Number(areaArrow,"radiusMeters")) >= 3)) arrow = areaArrow;
                if (arrow != null) BeginAbility(actor,arrow,enemy.Definition.Id,null,false);
                return !enemy.Attackable;
            }
            case "haste-on-boss":
                if (enemy.Definition.IsBoss && actor.BurstPolicy!="manual")
                {
                    var haste=known.FirstOrDefault(ability => Gameplay.Number(ability,"hasteMultiplier") is >0 and <1);
                    if (haste!=null && actor.HasteUntil<=Tick) BeginAbility(actor,haste,null,null,false);
                }
                return false;
            case "mitigation-on-telegraph":
                if (actor.MitigationUntil <= Tick && enemies.Values.Any(target => target.Telegraph is { } warning && InTelegraph(actor.Position, warning)))
                {
                    var mitigation = known.FirstOrDefault(ability => Gameplay.Number(ability, "damageReduction") > 0);
                    if (mitigation is not null) BeginAbility(actor, mitigation, null, null, false);
                }
                return false;
            case "barrier-when-low":
                if (actor.Health < actor.MaxHealth * 0.4 && actor.Barrier == 0)
                {
                    var barrier = known.FirstOrDefault(ability => Gameplay.Number(ability, "barrierFraction") > 0);
                    if (barrier is not null) BeginAbility(actor, barrier, null, null, false);
                }
                return false;
            case "combo-heal":
                if (actor.Health <= actor.MaxHealth * .5 && Tick < actor.ComboUntil)
                {
                    var recovery = known.FirstOrDefault(ability => Gameplay.Number(ability, "comboHeal") > 0 && ComboReady(actor, ability));
                    if (recovery != null && BeginAbility(actor, recovery, enemy.Definition.Id, null, false).Accepted) return true;
                }
                return false;
            case "area-sweep":
            {
                var sweep = known.FirstOrDefault(ability => Gameplay.Flag(ability, "areaCenteredOnCaster") && Gameplay.IsAttack(ability));
                if (sweep != null)
                {
                    var radius = Gameplay.Number(sweep, "radiusMeters");
                    var targets = enemies.Values.Count(target => target.Attackable && actor.Position.Distance(target.Position) <= radius &&
                        geometry.HasLineOfSight(actor.Position, target.Position));
                    if (targets >= 2 && BeginAbility(actor, sweep, null, null, false).Accepted) return true;
                }
                return false;
            }
            case "priority":
                // Migrated jobs (kit "autoRotation") use the owned-chain rotation; every other job keeps the legacy selector.
                if (UsesElementalRotation(actor)) { if (!(plan.Enemy is { } aspectTarget && PlanSpecGcd(actor, aspectTarget))) PlanElemental(plan); }
                else PlanPriority(actor, build, enemy, known);
                return true;
            default:
                throw new InvalidOperationException("Unknown strategy selector " + selector);
        }
    }

    /// <summary>The generic priority selector: burst, resources, DoT upkeep, element/caster logic, procs, combo and fillers.</summary>
    private void PlanPriority(ActorState actor, BuildDefinition build, EnemyState enemy, IReadOnlyList<AbilityDefinition> known)
    {
        if (actor.Position.Distance(enemy.Position) > 25) return;
        var nearby = enemies.Values.Count(target => target.Attackable && target.Position.Distance(enemy.Position) <= 5);
        var areaThreshold = build.PreferredTags.Contains("control") ? 2 : 3;
        var moving = (actor.MoveInput != default(CombatPoint) || ClientWalking(actor)) && !IsBound(actor);
        var burstAllowed = actor.BurstPolicy == "cooldown" || actor.BurstPolicy == "situational" &&
            (enemy.Definition.IsBoss || nearby >= areaThreshold || PolyglotMaximum(actor) > 0 && actor.Polyglot >= PolyglotMaximum(actor));
        // Utilities are chosen by their effect keys, never by ability id.
        void Utility(Func<AbilityDefinition, bool> effect)
        {
            if (OwnedBy(actor, effect) is { } ability) BeginAbility(actor, ability, enemy.Definition.Id, null, false);
        }
        static bool Role(AbilityDefinition ability, string effect) => Gameplay.Text(ability, "roleEffect") == effect;
        if (actor.AstralFire == 0 && actor.Mana < actor.MaxMana * 0.8) Utility(a => Role(a, "lucid"));
        var needsMobileCast = moving && actor.MovementGraceUntil <= Tick;
        void PrepareMobileHardcast()
        {
            Utility(a => Role(a, "swiftcast"));
            if (actor.InstantCharges == 0) Utility(a => Gameplay.Number(a, "instantSpellCharges") > 0);
        }
        // An all-MP finisher loses its opportunity when the next filler empties the fire phase.
        // Situational AUTO can spend that remainder on an ordinary enemy. Manual keeps both finishers.
        var finishers = actor.AstralFire > 0 && actor.BurstPolicy != "manual"
            ? known.Where(ability => ability.Tags.Contains("finisher") && Gameplay.Text(ability, "manaCostMode") == "all" &&
                ResourceRestriction(actor, ability) is null && actor.Cooldowns.GetValueOrDefault(ability.Id) <= Tick &&
                CanReachSpellTarget(actor, ability, enemy.Position)).ToArray()
            : Array.Empty<AbilityDefinition>();
        if (burstAllowed && actor.AstralFire > 0 && actor.Mana <= 1600 && finishers.Length == 0) Utility(a => Gameplay.Number(a, "restoreManaFraction") > 0);
        if (burstAllowed && actor.Polyglot < PolyglotMaximum(actor)) Utility(a => Gameplay.Number(a, "grantsPolyglot") > 0);
        if (burstAllowed) Utility(a => Gameplay.Number(a, "outgoingDamageMultiplier") > 1);
        var available = known.Where(ability => Gameplay.Number(ability,"arrowChargeGroup")==0 && (Gameplay.IsAttack(ability) || Gameplay.IsTransition(ability)) &&
                ResourceRestriction(actor, ability) is null && actor.Cooldowns.GetValueOrDefault(ability.Id) <= Tick &&
                (burstAllowed || !ability.Tags.Contains("burst") || needsMobileCast && actor.BurstPolicy != "manual" &&
                    Gameplay.Number(ability,"polyglotCost") > 0 && NaturallyInstant(actor,ability))).ToArray();

        bool Try(AbilityDefinition? ability, EnemyState? target = null) => ability is not null &&
            BeginAbility(actor, ability, (target ?? enemy).Definition.Id, null, false,
                needsMobileCast ? PrepareMobileHardcast : null).Accepted;
        AbilityDefinition? Best(IEnumerable<AbilityDefinition> choices) => choices
            .OrderByDescending(ability => ability.Rank)
            .ThenBy(ability => { var index = build.AbilityPriority.IndexOf(ability.Id); return index < 0 ? int.MaxValue : index; })
            .ThenBy(ability => ability.Id, StringComparer.Ordinal).FirstOrDefault();
        AbilityDefinition? ElementFiller(string element) => Best(available.Where(ability =>
            Gameplay.Element(ability) == element && !Gameplay.IsTransition(ability) &&
            !ability.Tags.Contains("finisher") && Gameplay.Number(ability, "astralSoulCost") == 0 &&
            !ability.Tags.Contains("dot") && !ability.Tags.Contains("control") &&
            (nearby >= areaThreshold ? Gameplay.Number(ability, "radiusMeters") > 0 : Gameplay.Number(ability, "radiusMeters") == 0))) ??
            Best(available.Where(ability => Gameplay.Element(ability) == element && !Gameplay.IsTransition(ability) &&
                !ability.Tags.Contains("finisher") && Gameplay.Number(ability, "astralSoulCost") == 0 && !ability.Tags.Contains("dot")));

        double TargetGroupPotency(AbilityDefinition ability)
        {
            var radius=Gameplay.Number(ability,"radiusMeters");
            var others=radius>0 ? enemies.Values.Count(target=>target!=enemy && target.Attackable &&
                target.Position.Distance(enemy.Position)<=radius) : 0;
            return Value(actor,ability,"potency")*(1+others*Gameplay.Number(ability,"secondaryTargetMultiplier",1));
        }
        var fire = ElementFiller("fire");
        var fireCost = fire is null ? actor.MaxMana + 1 : ManaCost(actor, fire).Cost;
        var finisher = finishers.Where(ability => actor.Mana - fireCost < Gameplay.Number(ability, "minimumMana", 800) ||
                burstAllowed && actor.Mana <= Math.Max(1600, fireCost))
            .OrderByDescending(TargetGroupPotency).ThenByDescending(ability => NaturallyInstant(actor, ability)).FirstOrDefault();
        var polyglot = available.Where(ability=>Gameplay.Number(ability,"polyglotCost")>0)
            .OrderByDescending(TargetGroupPotency).FirstOrDefault();
        var preferPolyglot = moving || actor.Polyglot >= PolyglotMaximum(actor) || build.PreferredTags.Contains("polyglot");
        var delayedPolyglot = needsMobileCast && polyglot is not null && !NaturallyInstant(actor,polyglot);
        if (preferPolyglot && !delayedPolyglot && Try(polyglot)) return;
        if (Try(Best(available.Where(ability => Gameplay.Flag(ability, "requiresParadoxMarker"))))) return;
        if (Try(Best(available.Where(ability => Gameplay.Flag(ability,"requiresHawksEye"))))) return;
        var dots = available.Where(ability => ability.Tags.Contains("dot")).ToArray();
        var transpose = OwnedBy(actor, a => Gameplay.Flag(a, "swapElement"));
        var needsTranspose = dots.Length == 0 && !actor.Thunderhead && actor.UmbralIce > 0 &&
            build.PreferredTags.Contains("thunder") && transpose is not null &&
            actor.Cooldowns.GetValueOrDefault(transpose.Id) <= Tick &&
            !available.Any(ability => Gameplay.Element(ability) == "fire" && !Gameplay.Flag(ability, "requiresAstralFire"));
        if (needsTranspose)
        {
            // A fresh Thunder build can draft its DoT before any fire spell. Only consider
            // the owned, ready spells whose missing prerequisite the real stance change grants.
            dots = known.Where(ability => ability.Tags.Contains("dot") && Gameplay.Flag(ability, "requiresThunderhead") &&
                actor.Cooldowns.GetValueOrDefault(ability.Id) <= Tick && ResourceRestriction(actor, ability) == "requires-thunderhead").ToArray();
        }
        if (dots.Length > 0)
        {
            var single = Best(dots.Where(ability => Gameplay.Number(ability, "radiusMeters") == 0));
            var area = Best(dots.Where(ability => Gameplay.Number(ability, "radiusMeters") > 0));
            var freshTargets = enemies.Values.Where(target => target.Attackable &&
                (!target.Dots.TryGetValue(actor.Id, out var dot) || dot.ExpiresAt <= Tick + 180)).ToArray();
            var anchors = actor.PreferredTargetId == enemy.Definition.Id && freshTargets.Contains(enemy)
                ? new[] { enemy } : freshTargets;
            var radius = area is null ? 0 : Gameplay.Number(area, "radiusMeters");
            var groups = area is null ? null : anchors.Where(target => CanReachSpellTarget(actor, area, target.Position))
                .Select(target => new { Target = target, Count = freshTargets.Count(other => other.Position.Distance(target.Position) <= radius) })
                .OrderByDescending(group => group.Count).ThenByDescending(group => group.Target == enemy)
                .ThenByDescending(group => group.Target.Health).ThenBy(group => group.Target.Definition.Id, StringComparer.Ordinal).FirstOrDefault();
            var useArea = groups != null && (single is null || groups.Count >= areaThreshold);
            var target = useArea ? groups!.Target : anchors.Where(target => single != null && CanReachSpellTarget(actor, single, target.Position))
                .OrderByDescending(target => target == enemy).ThenByDescending(target => target.Health)
                .ThenBy(target => target.Definition.Id, StringComparer.Ordinal).FirstOrDefault();
            var spell = useArea ? area : single;
            if (target is null && groups != null) { target = groups.Target; spell = area; }
            if (target != null &&
                (!needsTranspose || BeginAbility(actor, transpose!, null, null, false).Accepted) &&
                Try(spell, target)) return;
        }
        if (needsMobileCast && actor.Firestarter &&
            Try(Best(available.Where(ability => Gameplay.Flag(ability,"useWhenEnteringAstralFire"))))) return;
        if (needsMobileCast && actor.InstantCharges == 0 && finisher is null)
        {
            if (Try(Best(available.Where(ability => Gameplay.Flag(ability, "useWhileMoving"))))) return;
        }
        if (delayedPolyglot && Try(polyglot)) return;
        if (burstAllowed)
        {
            var soul = Best(available.Where(ability => Gameplay.Number(ability, "astralSoulCost") > 0));
            if (Try(soul)) return;
            var ley = known.FirstOrDefault(ability => ability.Tags.Contains("stationary") && Gameplay.Number(ability, "castTimeMultiplier") > 0 &&
                ability.Category == AbilityCategory.Active);
            if (ley is not null && !enemies.Values.Any(target => target.Telegraph is not null && InTelegraph(actor.Position, target.Telegraph)))
                BeginAbility(actor, ley, null, null, false);
        }
        if (Try(finisher)) return;
        var iceBuild = build.PreferredTags.Contains("ice") && !build.PreferredTags.Contains("fire");
        if (iceBuild)
        {
            if (actor.UmbralIce == 0 && Try(Best(available.Where(ability => Gameplay.Flag(ability, "useWhenEnteringUmbralIce"))))) return;
            if (nearby >= areaThreshold && enemies.Values.Any(target => target.Attackable && !target.Definition.IsBoss && target.ControlImmuneUntil <= Tick) &&
                Try(Best(available.Where(ability => Gameplay.Element(ability) == "ice" && ability.Tags.Contains("control"))))) return;
            if ((enemy.BrittleByActor.GetValueOrDefault(actor.Id) > Tick ||
                 Passive(actor, "convertExcessHeartsToBarrier") is not null && actor.UmbralHearts == 3 && actor.Barrier == 0) &&
                Try(Best(available.Where(ability => Gameplay.Element(ability) == "ice" &&
                    (Gameplay.Number(ability, "potency") >= 300 || Gameplay.Number(ability, "grantsUmbralHearts") > 0))))) return;
            if (Try(ElementFiller("ice"))) return;
        }
        var ice = ElementFiller("ice");
        if (actor.AstralFire > 0)
        {
            if (actor.Mana >= fireCost && Try(fire)) return;
            if (Try(Best(available.Where(ability => Gameplay.Flag(ability, "useWhenEnteringUmbralIce"))))) return;
            if (Try(ice)) return;
        }
        if (actor.UmbralIce > 0 && actor.Mana < actor.MaxMana * 0.8 && Try(ice)) return;
        if (actor.UmbralIce > 0 && actor.Abilities.Keys.Any(id => Gameplay.Text(catalog.Ability(id), "resource") == "umbralHearts") && actor.UmbralHearts < 3)
        {
            if (Try(Best(available.Where(ability => Gameplay.Element(ability) == "ice" && Gameplay.Number(ability, "grantsUmbralHearts") > 0)))) return;
        }
        if (fire is not null || available.Any(ability => Gameplay.Flag(ability, "useWhenEnteringAstralFire")))
        {
            if (actor.AstralFire == 0 && Try(Best(available.Where(ability => Gameplay.Flag(ability, "useWhenEnteringAstralFire"))))) return;
            if (Try(fire)) return;
        }
        // A legitimate level-one Thaumaturge has only Blizzard, so its fallback
        // stays useful without unlocking an unavailable fire spell or spawning one.
        if (Try(ice)) return;
        if (Try(polyglot)) return;
        var fillers = available.Where(ability => Gameplay.Flag(ability, "filler") && CanReachSpellTarget(actor, ability, enemy.Position));
        var combo = fillers.FirstOrDefault(ability => ComboReady(actor, ability));
        if (Try(combo)) return;
        Try(Best(fillers.Where(ability => !HasComboAfter(ability))));
    }

    private void ThinkMovement(ActorState actor)
    {
        foreach (var area in areas.Values)
        {
            if (area.ExpiresAt < Tick || actor.Position.Distance(area.Origin) > area.Definition.Radius) continue;
            actor.MoveInput = Direction(area.Origin, actor.Position);
            return;
        }
        foreach (var enemy in enemies.Values)
        {
            if (enemy.Telegraph is null || !InTelegraph(actor.Position, enemy.Telegraph)) continue;
            var warning = enemy.Telegraph;
            var away = Direction(warning.Origin, actor.Position);
            if (warning.Shape == "donut") away = new(-away.X, -away.Z);
            if (warning.Shape is "cone" or "line") away = new(-warning.Direction.Z, warning.Direction.X);
            actor.MoveInput = away;
            return;
        }
        if (FollowPartyAssignment(actor)) return;
        if (catalog.Job(actor.JobId).PartyRole == "tank" && (actors.Count > 1 || actor.PullTargetId != null) && TankPullMovement(actor)) return;
        var nearest = NearestEnemy(actor);
        if (nearest is { Definition.IsBoss: true } && catalog.Job(actor.JobId).PartyRole == "tank" &&
            FaceBossAwayFromParty(actor,nearest)) return;
        // With real walls (3D geometry) a companion in range but out of sight keeps walking around the obstacle.
        actor.MoveInput = nearest is not null && (actor.Position.Distance(nearest.Position) > catalog.Build(actor.BuildId).ApproachDistance ||
            terrain is not null && actor.Position.Distance(nearest.Position) > 2 && !geometry.HasLineOfSight(actor.Position, nearest.Position))
            ? SteerDirection(actor.Nav, actor.Id, actor.Position, nearest.Position) : default;
    }

    private bool FaceBossAwayFromParty(ActorState tank, EnemyState boss)
    {
        if (!tank.AutoCast || !tank.JobWeaponReady || tank.Position.Distance(boss.Position) > 4 ||
            boss.Enmity.GetValueOrDefault(tank.Id) <= 0 || EnmityTarget(boss) != tank ||
            !(boss.AttackOverride ?? boss.Definition.Attacks ?? []).Any(attack =>
                !attack.RandomTarget && !attack.TargetsPlayerPosition && attack.Shape is "cone" or "line")) return false;
        var allies = actors.Values.Where(ally => ally != tank && ally.Health > 0 && ally.Position.Distance(boss.Position) <= 25).ToArray();
        if (allies.Length == 0) return false;
        var center = new CombatPoint(allies.Average(ally=>ally.Position.X), allies.Average(ally=>ally.Position.Z));
        if (center.Distance(boss.Position) < 1) return false;
        var away = Direction(center,boss.Position);
        var parking = new CombatPoint(boss.Position.X + away.X * 2, boss.Position.Z + away.Z * 2, boss.Position.Y);
        if (!geometry.CanStand(parking) || !geometry.HasLineOfSight(tank.Position,parking) ||
            enemies.Values.Any(enemy => enemy.Telegraph is { } warning && InTelegraph(parking,warning)) ||
            areas.Values.Any(area => area.ExpiresAt > Tick && parking.Distance(area.Origin) <= area.Definition.Radius)) return false;
        tank.MoveInput = tank.Position.Distance(parking) > .6 ? SteerDirection(tank.Nav,tank.Id,tank.Position,parking) : default;
        return true;
    }

    private bool TankPullMovement(ActorState tank)
    {
        // Never move the human-controlled actor. ThinkMovement is the companion/autopilot entry point.
        if (tank.RegroupUntil > Tick) { tank.MoveInput = default; return true; }
        var destination = tank.PullTargetId is { } id ? enemies.GetValueOrDefault(id) : null;
        bool Supported() => tank.Health >= tank.MaxHealth * .6 && actors.Values.Any(ally =>
            catalog.Job(ally.JobId).PartyRole == "healer" && ally.Health > ally.MaxHealth * .5 &&
            ally.Mana >= ally.MaxMana * .2 && ally.Position.Distance(tank.Position) <= 18 &&
            geometry.HasLineOfSight(tank.Position, ally.Position));
        if (tank.PullTargetId == null)
        {
            if (Tick % 12 != 0 || !tank.AutoCast || !tank.JobWeaponReady || !Supported()) return false;
            var mobile = enemies.Values.Where(e => e.Attackable && !e.Definition.IsBoss && e.Definition.PursuitSpeed > 0).ToArray();
            bool Held(EnemyState e) => e.Enmity.GetValueOrDefault(tank.Id) > 0 && EnmityTarget(e) == tank;
            if (!mobile.Any(e => Held(e) && e.Position.Distance(tank.Position) <= 6)) return false;
            destination = mobile.Where(e => !Held(e) && e.Position.Distance(tank.Position) is > 5 and <= 15 &&
                    geometry.HasLineOfSight(tank.Position, e.Position))
                .OrderBy(e => e.Position.Distance(tank.Position)).FirstOrDefault();
            if (destination == null) return false;
            tank.PullTargetId = destination.Definition.Id;
            tank.PullDeadline = Tick + 4 * TicksPerSecond;
            Emit("tank-pull-started",tank.Id,tank.PullTargetId,null,0,0,null);
        }
        if (destination == null || !destination.Attackable || !tank.AutoCast || Tick >= tank.PullDeadline ||
            !Supported() || !geometry.HasLineOfSight(tank.Position,destination.Position) ||
            tank.Position.Distance(destination.Position) <= 3)
        {
            Emit("tank-pull-stopped",tank.Id,tank.PullTargetId,null,0,0,null);
            tank.PullTargetId = null;
            tank.RegroupUntil = Tick + 3 * TicksPerSecond;
            tank.MoveInput = default;
        }
        else tank.MoveInput = SteerDirection(tank.Nav,tank.Id,tank.Position,destination.Position);
        return true;
    }
}
