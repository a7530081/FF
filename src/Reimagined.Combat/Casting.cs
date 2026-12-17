using Reimagined.Runs;

namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    private CombatCommandResult BeginAbility(ActorState actor, AbilityDefinition ability, string? targetId,
        CombatPoint? destination, bool manual, Action? prepareHardcast = null)
    {
        if (actor.Health <= 0) return new(false, "actor-downed");
        if (autoDeciding && targetId != null && !AllowedObjective(actor, targetId) && enemies.ContainsKey(targetId))
            return new(false, "objective-target-required");
        if (Incapacitated(actor)) return new(false, "incapacitated");                       // E25 monster statuses
        if (Silenced(actor) && !IsOffGlobal(ability) && !Gameplay.Flag(ability, "weaponskill")) return new(false, "silenced");
        if (!actor.JobWeaponReady) return new(false, "weapon-job-mismatch");
        if (!Gameplay.Supported(ability)) return new(false, "ability-effect-unimplemented");
        if (actor.Cooldowns.GetValueOrDefault(ability.Id) > Tick) return new(false, "cooldown");
        // E24 timing (e24-dsas: an ARC companion fired Bloodletter and a weaponskill in the same tick): on the original-kit route the
        // charged arrows obey the shared 0.6 s animation lock and the no-action-while-casting rule like every other action
        if (actor.OriginalKit && Gameplay.Number(ability,"arrowChargeGroup") > 0 && (actor.AnimationLockUntil > Tick || actor.Cast is not null && !actor.ClientTimed))
            return new(false, actor.Cast is not null ? "actor-busy" : "animation-locked");
        if (Gameplay.Number(ability,"arrowChargeGroup") > 0) return ShootChargedArrow(actor,ability,targetId);
        // Weaving: nothing starts inside another action's animation lock (legacy data never sets a lock).
        if (actor.AnimationLockUntil > Tick) return new(false, "animation-locked");
        var offGlobal = IsOffGlobal(ability);
        // E24 timing audit item 7: nothing is used while a cast is in progress (an AI companion used Surecast/Addle mid-cast; the
        // player's own client refuses such requests, so only rules-driven actors were affected). Limit breaks keep their own path.
        if (actor.Cast is not null && actor.OriginalKit && !actor.ClientTimed && ability.Category != AbilityCategory.Limit) return new(false, "actor-busy");
        var clientIntent = autoDeciding && actor.ClientTimed && !confirmingIntent;     // E8 ClientTimed.cs
        if (clientIntent && actor.Intent is not null) return new(false, "awaiting-client-request");
        if (OptionalActor(actor, "DNC") && DancerGcdAction(ability) && (actor.Cast is not null || actor.NextCastAt > Tick))
            return new(false, "actor-busy");
        if (!Gameplay.IsAttack(ability) && !Gameplay.IsTransition(ability) && !Gameplay.IsHeal(ability) && !Raises(ability) && !CastRole(ability) && !CastSelfUtility(ability))
            return clientIntent ? (ClientUtilityRestriction(actor, ability, targetId) is { } blocked ? new(false, blocked) : Intend(actor, ability, targetId ?? actor.Id))
                : UseUtility(actor, ability, targetId, destination);
        if (actor.Cast is not null || !offGlobal && actor.NextCastAt > Tick) return new(false, "actor-busy");
        var target = SpellTarget(actor, ability, targetId);
        if (target is null) return new(false, "no-living-target");
        if (!CanReachSpellTarget(actor, ability, target.Value.Position))
            return new(false, "target-out-of-range-or-sight");
        var reason = ResourceRestriction(actor, ability) ?? GaugeRestriction(actor, ability);
        if (reason is not null) return new(false, reason);
        var (manaCost, consumesHeart) = ManaCost(actor, ability);
        if (actor.Mana < manaCost) return new(false, "insufficient-mana");
        if (clientIntent && ClientIntentRestriction(actor, ability, target.Value.Id, target.Value.Position) is { } refused) return new(false, refused);
        // E11 original-front-manual-move-v1: the human is walking in its own client, which does not start a hard cast while moving
        // (the project's movement-grace passive is not known to the client, so it does not apply here)
        var naturallyInstant = NaturallyInstant(actor, ability) || OptionalActor(actor, "PCT") && PctInstant(actor, ability);
        if (clientIntent && ClientWalking(actor) && !naturallyInstant &&
            actor.InstantCharges == 0) return new(false, "client-walking");
        if (clientIntent) return Intend(actor, ability, target.Value.Id);
        if (!naturallyInstant && actor.InstantCharges == 0) prepareHardcast?.Invoke();
        // Q11: an automatic healer keeps a Swiftcast taken for a pending raise for the raise itself (RoleRotation.cs).
        var usesInstantCharge = !naturallyInstant && actor.InstantCharges > 0 &&
            !(autoDeciding && !Raises(ability) && InstantReservedForRaise(actor));
        var instant = naturallyInstant || usesInstantCharge;
        if (!instant && !IsBound(actor) && actor.MovementGraceUntil <= Tick && (actor.MoveInput.X != 0 || actor.MoveInput.Z != 0) &&
            (rules.MovementInterruptsHardcasts || Gameplay.Flag(ability, "requiresStationaryCast"))) return new(false, "requires-stationary-cast");
        var haste = actor.HasteUntil > Tick ? actor.HasteMultiplier : 1;
        var instance = actor.Id + ":" + ++actor.CastCounter;
        var duration = instant ? 0 : CastDuration(actor,ability);
        if (!CastSelfUtility(ability) && !Gameplay.IsHeal(ability) && !Gameplay.Flag(ability, "areaCenteredOnCaster")) actor.TargetId = target.Value.Id;
        actor.Cast = new PendingCast(instance, ability, target.Value.Id, Tick, Tick + duration,
            manaCost, consumesHeart, instant, usesInstantCharge, actor.Position, destination, manual);
        // One shared GCD cadence (per-skill length from data, 2.5 s by default); oGCD actions do not touch it.
        if (!offGlobal)
        {
            actor.SharedRecastStartedAt = Tick;
            actor.NextCastAt = Tick + Math.Max(duration, (long)Math.Ceiling(GcdTicks(actor, ability) * haste));
        }
        if (offGlobal || MaxCharges(actor, ability) > 1 || Gameplay.Text(ability, "cooldownGroup").Length > 0) SpendCharge(actor, ability);
        if (duration == 0 && AnimationLockTicks(actor, ability) is var lockTicks and > 0) actor.AnimationLockUntil = Tick + lockTicks;
        Emit("cast-started", actor.Id, target.Value.Id, ability.Id, 0, SourceAction(ability), instance);
        if (duration == 0) ResolveCast(actor);
        return new(true, "accepted");
    }

    // Self-targeted utilities on the shared recast need the normal cast, MP and interrupt path.
    private static bool CastSelfUtility(AbilityDefinition ability) => Gameplay.Flag(ability, "castSelfUtility") || Gameplay.IsCanvasCast(ability);

    /// <summary>E10 (rule role-sleep-cast-v1, implementation_choice from the TC Action sheet): Sleep 25880 and Repose 16560 are GCD
    /// spells with a 2.5 s cast, 2.5 s recast and MP 800 / 600 in TC (CastType 1, CooldownGroup 58), not instant utilities: with
    /// castSeconds in the data they take the spell path (range, sight, MP at resolve) and the sleep lands when the cast resolves.</summary>
    private static bool CastRole(AbilityDefinition ability) =>
        Gameplay.Text(ability, "roleEffect") == "sleep" && Gameplay.Number(ability, "castSeconds") > 0;

    private long CastDuration(ActorState actor,AbilityDefinition ability)
    {
        var seconds=Gameplay.Number(ability,"castSeconds",Gameplay.IsTransition(ability)?3.5:2);
        var element=Gameplay.Element(ability);
        if ((element=="fire" && actor.UmbralIce>=3) || (element=="ice" && actor.AstralFire>=3)) seconds*=0.5;
        // E24 timing audit item 5: Roguelike cast passives (cancelled 2026-12-08) are unknown to the original client; on the
        // original-kit route the rules' cast must equal the client's, so they do not apply.
        if(!actor.OriginalKit)
            foreach(var id in actor.Abilities.Keys)
            {
                var passive=catalog.Ability(id);
                if(passive.UsesPassiveSlot) seconds*=Gameplay.Number(passive,"castTimeMultiplier",1);
            }
        if (OptionalActor(actor, "PCT")) seconds = PctCastSeconds(actor, ability, seconds);
        if (OptionalActor(actor, "SAM")) seconds = SamuraiSpeed(actor, SpeedScaled(actor, SamuraiCastBase(actor, ability, seconds)));
        else seconds=SpeedScaled(actor,seconds);
        if (OptionalActor(actor, "AST")) seconds = Math.Max(0, seconds - AstCastReduction(actor, ability));
        if(actor.LeyLinesUntil>Tick && actor.Position.Distance(actor.LeyLinesPosition)<=3) seconds*=0.85;
        if(actor.HasteUntil>Tick) seconds*=actor.HasteMultiplier;
        return (long)Math.Ceiling(seconds*TicksPerSecond);
    }

    /// <summary>E24 timing audit item 5: spell/skill speed shortens GCD and cast. TC truncates the scaled time to 10 ms
    /// (implementation_choice pending verification of the exact rounding chain; the factor itself is PlayerStatPipeline's).</summary>
    private static double SpeedScaled(ActorState actor, double seconds) =>
        actor.SpeedFactor == 1 || seconds <= 0 ? seconds : Math.Floor(seconds * actor.SpeedFactor * 100 + 1e-9) / 100;

    private int HealingAmount(ActorState caster,AbilityDefinition spell) => Gameplay.Flag(spell, "healFullHealth") ? 1_000_000 :
        (int)Math.Round(Value(caster,spell,"healPotency")*caster.WeaponMultiplier*TraitMultiplier(caster,spell,"healMultiplier"));

    private (string Id, CombatPoint Position)? SpellTarget(ActorState actor, AbilityDefinition ability, string? id)
    {
        if (CastSelfUtility(ability) || Gameplay.Flag(ability, "areaCenteredOnCaster")) return (actor.Id, actor.Position);
        if (Raises(ability))
        {
            var fallen = id is null ? null : actors.GetValueOrDefault(id);
            return fallen is { Health: <= 0 } ? (fallen.Id, fallen.Position) : null;
        }
        if (Gameplay.IsHeal(ability))
        {
            var ally = id is null ? actor : actors.GetValueOrDefault(id);
            return ally is { Health: > 0 } ? (ally.Id, ally.Position) : null;
        }
        var enemy = id is null ? NearestEnemy(actor) : enemies.GetValueOrDefault(id);
        return enemy is { Attackable:true } ? (enemy.Definition.Id, enemy.Position) : null;
    }

    private bool CanReachSpellTarget(ActorState actor, AbilityDefinition ability, CombatPoint position) =>
        actor.Position.Distance(position) <= Gameplay.Number(ability, "rangeMeters", 25) &&
        geometry.HasLineOfSight(actor.Position, position);

    private string? ResourceRestriction(ActorState actor, AbilityDefinition ability)
    {
        if (Gameplay.Flag(ability,"requiresHawksEye") && (actor.HawksEye?.ExpiresAt ?? 0) <= Tick) return "requires-hawks-eye";
        if (Gameplay.Flag(ability, "requiresAstralFire") && actor.AstralFire == 0) return "requires-astral-fire";
        if (Gameplay.Flag(ability, "requiresUmbralIce") && actor.UmbralIce == 0) return "requires-umbral-ice";
        if (Gameplay.Flag(ability, "requiresThunderhead") && !actor.Thunderhead) return "requires-thunderhead";
        if (Gameplay.Flag(ability, "requiresParadoxMarker") && !actor.Paradox) return "requires-paradox";
        if (Gameplay.Number(ability, "polyglotCost") > actor.Polyglot) return "insufficient-polyglot";
        if (Gameplay.Number(ability, "astralSoulCost") > actor.AstralSoul) return "insufficient-astral-soul";
        if (Gameplay.Text(ability, "manaCostMode") == "all" && actor.Mana < Gameplay.Number(ability, "minimumMana", 800))
            return "below-finisher-mana-minimum";
        return null;
    }

    private Dictionary<string,int> SkillManaCosts(ActorState actor)
    {
        var costs = new Dictionary<string,int>();
        var known = Acquired(actor);
        var multiplier = PassiveManaMultiplier(known);
        foreach (var ability in known)
        {
            if (Gameplay.Number(ability,"manaCost") > 0 || Gameplay.Text(ability,"manaCostMode") == "all" ||
                Gameplay.Flag(ability,"requiresParadoxMarker"))
                costs[ability.Id] = ManaCost(actor,ability,multiplier).Cost;
        }
        return costs;
    }

    private static double PassiveManaMultiplier(IEnumerable<AbilityDefinition> known)
    {
        var multiplier = 1.0;
        foreach (var ability in known)
            if (ability.UsesPassiveSlot) multiplier *= Gameplay.Number(ability,"manaCostMultiplier",1);
        return multiplier;
    }

    private (int Cost, bool Heart) ManaCost(ActorState actor, AbilityDefinition ability, double? passiveMultiplier = null)
    {
        var element = Gameplay.Element(ability);
        if (Gameplay.Text(ability, "manaCostMode") == "all")
        {
            var percent=(int)Gameplay.Number(ability,"allHeartsManaCostPercent",100);
            return actor.UmbralHearts>0 && percent<100 ? (actor.Mana*percent/100,true) : (actor.Mana,false);
        }
        if (Gameplay.Flag(ability, "requiresParadoxMarker")) return (actor.UmbralIce > 0 ? 0 : 1600, false);
        if (actor.Firestarter && Gameplay.Flag(ability, "useWhenEnteringAstralFire")) return (0, false);
        if (FreeNextSpell(actor, ability)) return (0, false);
        var cost = Gameplay.Number(ability, "manaCost", 0);
        if (element == "ice" && actor.UmbralIce > 0 || element == "ice" && actor.AstralFire > 0 ||
            element == "fire" && actor.UmbralIce > 0) return (0, false);
        var consumesHeart = cost>0 && element == "fire" && actor.AstralFire > 0 && actor.UmbralHearts > 0;
        if (element == "fire" && actor.AstralFire > 0 && !consumesHeart) cost *= 2;
        cost *= passiveMultiplier ?? PassiveManaMultiplier(Acquired(actor));
        return ((int)Math.Ceiling(cost), consumesHeart);
    }

    private void ResolveCast(ActorState actor)
    {
        var cast = actor.Cast;
        if (cast is null) return;
        if (FizzleClientCast(actor)) return;      // E10 client-cast-retarget-v1
        actor.Cast = null;
        if (cast.Ability.Category == AbilityCategory.Limit) { ResolveLimitBreak(actor, cast); return; }
        var recipient = SpellTarget(actor, cast.Ability, cast.TargetId);
        var restriction = ResourceRestriction(actor, cast.Ability);
        // A Manafont used during an all-MP cast changes the resources available at execution.
        var allMana=Gameplay.Text(cast.Ability,"manaCostMode")=="all";
        var (manaCost,consumesHeart)=allMana ? ManaCost(actor,cast.Ability) : (cast.ManaCost,cast.ConsumesHeart);
        // E10 (rule client-cast-resolve-v1, implementation_choice, client-timed actors only): the unmodified client checked range and
        // sight when its own cast started and lets the cast complete; a target that walked out of reach meanwhile (chasing the tank)
        // still takes the spell, and a lost target fizzles (no cost) instead of a cancel that would end the client's cast with ACS 700.
        // Offline study 138 Lv44 seeds 1/3/4: four "target-or-resource-invalidated" cancels.
        if (actor.ClientTimed && actor.Health > 0 && Hostile(cast.Ability) && restriction is null && actor.Mana >= manaCost && recipient is null)
        {
            Emit("cast-fizzled", actor.Id, cast.TargetId, cast.Ability.Id, 0, SourceAction(cast.Ability), cast.Id, "no-target-at-resolve",
                cast.StartedAt, cast.CompletesAt);
            return;
        }
        var reachOk = recipient is not null && (actor.ClientTimed && Hostile(cast.Ability) || CanReachSpellTarget(actor, cast.Ability, recipient.Value.Position));
        if (recipient is null || actor.Health <= 0 || actor.Mana < manaCost || !reachOk || restriction is not null)
        {
            Emit("cast-cancelled", actor.Id, cast.TargetId, cast.Ability.Id, 0, SourceAction(cast.Ability), cast.Id,
                restriction ?? "target-or-resource-invalidated", cast.StartedAt, cast.CompletesAt);
            return;
        }
        var ability = cast.Ability;
        var element = Gameplay.Element(ability);
        actor.Mana -= manaCost;
        if (consumesHeart && allMana) actor.UmbralHearts=0;
        else if (consumesHeart)
        {
            var economy = Passive(actor, "chancePreserveHeart");
            if (economy is not null && Roll(actor, Gameplay.Number(economy, "chancePreserveHeart")))
                Emit("passive-triggered", actor.Id, null, economy.Id, 1, 0, cast.Id, "heart-preserved");
            else actor.UmbralHearts = Math.Max(0, actor.UmbralHearts - 1);
        }
        if (cast.UsesInstantCharge && actor.InstantCharges > 0) actor.InstantCharges--;
        if (CastSelfUtility(ability))
        {
            FinishUtility(actor, ability, actor.Id, cast);
            Emit("cast-completed", actor.Id, actor.Id, ability.Id, manaCost, SourceAction(ability), cast.Id,
                castStartedAt: cast.StartedAt, resolvesAt: cast.CompletesAt);
            return;
        }
        if (CastRole(ability))
        {
            // role-sleep-cast-v1: the role effect lands when the cast resolves
            var role = UseRole(actor, ability, recipient.Value.Id);
            Emit(role is { Accepted: true } ? "cast-completed" : "cast-cancelled", actor.Id, recipient.Value.Id, ability.Id, manaCost, SourceAction(ability), cast.Id,
                role is { Accepted: true } ? "" : role?.Reason ?? "role-effect-failed", cast.StartedAt, cast.CompletesAt);
            return;
        }
        if (Raises(ability))
        {
            Revive(actor, actors[recipient.Value.Id], ability, cast.Id);
            ConsumeStacks(actor, ability);
            Emit("cast-completed", actor.Id, recipient.Value.Id, ability.Id, manaCost, SourceAction(ability), cast.Id,
                castStartedAt: cast.StartedAt, resolvesAt: cast.CompletesAt);
            return;
        }
        if (Gameplay.IsHeal(ability))
        {
            var ally = actors[recipient.Value.Id];
            // Area heals restore every living ally within the radius of the chosen ally (data: healArea + radiusMeters).
            var healed = Gameplay.Flag(ability, "healArea")
                ? actors.Values.Where(other => other.Health > 0 && other.Position.Distance(ally.Position) <= Gameplay.Number(ability, "radiusMeters", 15))
                    .OrderBy(other => other.Id, StringComparer.Ordinal).ToArray()
                : new[] { ally };
            var amount = 0;
            foreach (var other in healed.Where(other => other != ally))
                Emit("healed", actor.Id, other.Id, ability.Id, RestoreHealth(actor, other, HealingAmount(actor, ability)), SourceAction(ability), cast.Id,
                    castStartedAt: cast.StartedAt, resolvesAt: cast.CompletesAt);
            amount = RestoreHealth(actor, ally, HealingAmount(actor,ability));
            ApplyStatuses(actor, ability, "applyStatus", null, ally, cast.Id);
            GaugeTransactions(actor, ability, false);
            ConsumeStacks(actor, ability);
            RollProc(actor, ability, cast.Id);
            Emit("healed", actor.Id, ally.Id, ability.Id, amount, SourceAction(ability), cast.Id,
                castStartedAt: cast.StartedAt, resolvesAt: cast.CompletesAt);
            Emit("cast-completed", actor.Id, ally.Id, ability.Id, manaCost, SourceAction(ability), cast.Id,
                castStartedAt: cast.StartedAt, resolvesAt: cast.CompletesAt);
            return;
        }
        var centeredOnCaster = Gameplay.Flag(ability, "areaCenteredOnCaster");
        var enemy = centeredOnCaster ? null : enemies[recipient.Value.Id];
        actor.Polyglot -= (int)Gameplay.Number(ability, "polyglotCost");
        actor.AstralSoul -= (int)Gameplay.Number(ability, "astralSoulCost");
        var beforeFire = actor.AstralFire;
        var beforeIce = actor.UmbralIce;
        var beforeHearts = actor.UmbralHearts;
        var potency = Value(actor, ability, "potency", Gameplay.IsTransition(ability) ? 290 : 0);
        var positional = Gameplay.Text(ability, "positional");
        if (enemy is not null && positional.Length > 0 && PositionalMet(actor, enemy, positional))
            potency = Value(actor, ability, "positionalPotency", potency);
        potency += GaugePotencyBonus(actor, ability);   // E27 rotation-PGL hook (PugilistGauges.cs): 功力 bonus, spends one point
        potency = E28MonkPotency(actor, ability, enemy, potency);   // E27 kit-MNK hook
        if (Gameplay.Flag(ability,"requiresHawksEye")) actor.HawksEye = null;
        var procChance = Gameplay.Number(ability,"hawksEyeChance");
        if (actor.PermanentLevel >= Math.Max(2, Gameplay.Number(ability,"hawksEyeFromLevel")) && procChance > 0 && Roll(actor,procChance))
            actor.HawksEye = new("hawks-eye",actor.Id,Tick + Seconds(Gameplay.Number(ability,"hawksEyeSeconds")),0,0,3861,Tick);
        var damageBuff = (actor.RagingStrikes?.ExpiresAt ?? 0) > Tick ? actor.RagingStrikesMultiplier : 1;
        damageBuff *= SongDamageMultiplier(actor);
        var comboMet = false;
        if (Gameplay.Flag(ability, "weaponskill"))
        {
            if (ComboReady(actor, ability))
            {
                comboMet = true;
                potency = Value(actor, ability, "comboPotency", potency);
                var restored = RestoreHealth(actor, actor, (int)Gameplay.Number(ability,"comboHeal"));
                if (restored>0) Emit("healed",actor.Id,actor.Id,ability.Id,restored,SourceAction(ability),cast.Id);
            }
            // Combo-preserving weaponskills (for example a ranged pull) neither advance nor break the chain.
            if (!Gameplay.Flag(ability, "preservesCombo"))
            {
                actor.LastWeaponskill = ability.Id;
                actor.ComboUntil = Tick + (long)(Gameplay.Number(ability, "comboSeconds", 30) * TicksPerSecond);
            }
        }
        if (OptionalActor(actor, "MCH")) potency += MachinistPotencyBonus(actor, ability);
        if (OptionalActor(actor, "SAM")) potency = SamuraiPotency(actor, ability, enemy, comboMet, potency);
        if (OptionalViper(actor)) potency = VprPotency(actor, ability, potency);
        potency += Gameplay.Number(ability, "potencyPerRank") * (actor.Abilities.GetValueOrDefault(ability.Id, 1) - 1);
        if (OptionalActor(actor, "RPR")) potency += ReaperPotencyBonus(actor, ability);
        potency *= actor.WeaponMultiplier * damageBuff;
        var statusBuff = OutgoingMultiplier(actor, ability);
        if (actor.JobId == "WAR") statusBuff *= WarKitOutgoing(actor, ability);   // E28 kit-WAR hook
        if (statusBuff != 1) potency *= statusBuff;
        if (element == "fire" && actor.AstralFire > 0) potency *= 1 + 0.2 * actor.AstralFire + 0.2;
        // E24 gauge audit 3 (T1 traits 296/458/459): Astral Fire lowers ice damage 10/20/30%, Umbral Ice lowers fire damage 10/20/30%
        if (element == "ice" && actor.AstralFire > 0) potency *= 1 - 0.1 * Math.Min(3, actor.AstralFire);
        if (element == "fire" && actor.UmbralIce > 0) potency *= 1 - 0.1 * Math.Min(3, actor.UmbralIce);
        if (EnochianActive(actor)) potency *= 1 + Gameplay.AtLevel(ResourceAbility(actor, "enochian")!,
            "sourceBonusByPermanentLevel", actor.PermanentLevel, 0.05);
        // Damage mastery traits: an owned innate source bonus that does not depend on an elemental aspect.
        foreach (var id in actor.Abilities.Keys)
        {
            var mastery = catalog.Ability(id);
            if (mastery.Category == AbilityCategory.Innate && Gameplay.Text(mastery, "resource").Length == 0 &&
                !Gameplay.Flag(mastery, "requiresAnyElementalAspect") &&
                mastery.Gameplay.TryGetProperty("sourceBonusByPermanentLevel", out _))
                potency *= 1 + Gameplay.AtLevel(mastery, "sourceBonusByPermanentLevel", actor.PermanentLevel, 0.1);
        }
        foreach (var id in actor.Abilities.Keys)
        {
            var passive = catalog.Ability(id);
            if (!passive.UsesPassiveSlot) continue;
            var filter = Gameplay.Text(passive, "elementFilter");
            if (filter.Length == 0 || filter == element) potency *= Gameplay.Number(passive, "potencyMultiplier", 1);
            if (element == "fire" && (actor.MoveInput == default || IsBound(actor)) && actor.LastMovedAt <= cast.StartedAt)
                potency *= Gameplay.Number(passive, "stationaryFirePotencyMultiplier", 1);
        }
        var radius = Gameplay.Number(ability, "radiusMeters");
        var targets = radius > 0 ? enemies.Values.Where(target => target.Attackable &&
            target.Position.Distance(recipient.Value.Position) <= radius &&
            (!centeredOnCaster || geometry.HasLineOfSight(actor.Position, target.Position))).ToArray()
            : enemy is null ? [] : new[] { enemy };
        foreach (var target in targets)
        {
            var hitPotency=enemy is null || target==enemy ? potency : potency*Gameplay.Number(ability,"secondaryTargetMultiplier",1);
            var taken = EnemyTakenMultiplier(target);
            if (OptionalActor(actor, "RPR")) taken *= OwnTargetMultiplier(actor, target);
            if (taken != 1) hitPotency *= taken;
            DamageEnemy(target, actor, ability, Shatter(actor, target, ability, (int)Math.Round(hitPotency)), cast.Id,
                cast.StartedAt, cast.CompletesAt);
            if (target.Health <= 0) continue;
            if (Gameplay.Number(ability, "dotSeconds") > 0)
                target.Dots[actor.Id] = new DotState(actor.Id, ability.Id, (int)Math.Round(Value(actor, ability, "dotPotency") * damageBuff),
                    Tick + (long)(Gameplay.Number(ability, "dotSeconds") * TicksPerSecond), Tick + 3 * TicksPerSecond);
            if (element == "ice" && ability.Tags.Contains("control") && target.ControlImmuneUntil <= Tick && !target.Definition.IsBoss)
            {
                target.FrozenUntil = Tick + 90;
                target.ControlImmuneUntil = Tick + 450;
                Emit("control", actor.Id, target.Definition.Id, ability.Id, 90, SourceAction(ability), cast.Id, "frozen");
            }
        }
        GaugeTransactions(actor, ability, comboMet);
        foreach (var target in targets.Where(target => target.Health > 0))
        {
            ApplyStatuses(actor, ability, "applyStatus", target, null, cast.Id, enemyScope: true);
            if (comboMet) ApplyStatuses(actor, ability, "comboApplyStatus", target, null, cast.Id, enemyScope: true);
        }
        ApplyStatuses(actor, ability, "applyStatus", null, null, cast.Id, enemyScope: false);
        if (comboMet) ApplyStatuses(actor, ability, "comboApplyStatus", null, null, cast.Id, enemyScope: false);
        ExtendStatuses(actor, ability);
        ConsumeStacks(actor, ability);
        AfterAttackResolved(actor, ability, enemy, cast.Id);
        if ((actor.JobId == "RPR" || actor.Statuses.Count != 0) && OptionalJobCatalog.Source(catalog, "RPR") != null)
            ReaperAfterHit(actor, ability, targets, cast.Id);
        if (OptionalActor(actor, "MCH")) MachinistHit(actor, ability, targets);
        RollProc(actor, ability, cast.Id);
        if (enemy is not null && Gameplay.Element(ability) == "thunder")
            Conduct(actor, enemy, (int)potency, cast.Id, targets.Select(target => target.Definition.Id).ToHashSet(StringComparer.Ordinal));
        if (cast.Instant && Passive(actor, "instantSpellsGrantMovementGrace") is { } weave)
        {
            actor.MovementGraceUntil = Tick + 300;
            Emit("passive-triggered", actor.Id, null, weave.Id, 300, 0, cast.Id, "movement-grace");
        }
        if (element == "fire")
        {
            if (Gameplay.Flag(ability,"useWhenEnteringAstralFire")) actor.Firestarter = false;
            // E24 gauge audit 3 (T1 tooltip 141 [2-100]「在處於靈極冰狀態時只會解除該狀態」): Fire in Umbral Ice only removes it (no Astral Fire, no Thunderhead)
            if (Gameplay.Flag(ability, "oppositeElementOnlyClears") && actor.UmbralIce > 0) actor.UmbralIce = 0;
            else SetElement(actor, "fire", (int)Gameplay.Number(ability, "grantsAstralFire", Gameplay.IsTransition(ability) ? 3 : 1));
            if (SoulMaximum(actor) > 0)
                actor.AstralSoul = Math.Min(SoulMaximum(actor), actor.AstralSoul + (int)Gameplay.Number(ability, "grantsAstralSoul"));
            // Firestarter-style marker: an owned innate that names this action as its trigger (data, not ids in code).
            var starter = actor.Abilities.Keys.Select(catalog.Ability).FirstOrDefault(a => Gameplay.Flag(a, "nextFireShiftInstantAndFree"));
            if (starter is not null && TriggeredBy(starter, SourceAction(ability)) && Roll(actor, Gameplay.Number(starter, "sourceTriggerChance", 0.4)))
                actor.Firestarter = true;
        }
        if (element == "ice")
        {
            // E24 gauge audit 3 (T1 tooltip 142 [1-100]「在處於星極火狀態時只會解除該狀態」): Blizzard in Astral Fire only removes it
            if (Gameplay.Flag(ability, "oppositeElementOnlyClears") && actor.AstralFire > 0) { actor.AstralFire = 0; actor.AstralSoul = 0; }
            else SetElement(actor, "ice", (int)Gameplay.Number(ability, "grantsUmbralIce", Gameplay.IsTransition(ability) ? 3 : 1));
            if (actor.UmbralIce > 0)
                actor.Mana = Math.Min(actor.MaxMana, actor.Mana + (actor.UmbralIce >= 3 ? 10000 : actor.UmbralIce == 2 ? 5000 : 2500));
        }
        if (Gameplay.Number(ability, "grantsUmbralHearts") > 0) GrantHearts(actor, (int)Gameplay.Number(ability, "grantsUmbralHearts"));
        if (Gameplay.Flag(ability, "requiresThunderhead")) actor.Thunderhead = false;
        if (Gameplay.Flag(ability, "requiresParadoxMarker"))
        {
            actor.Paradox = false;
            if (actor.AstralFire > 0) actor.Firestarter = true;
        }
        // Transition markers are earned by the actual elemental state change.
        if (ParadoxEligible(actor) &&
            (beforeFire >= 3 && actor.UmbralIce > 0 || beforeIce >= 3 && beforeHearts >= 3 && actor.AstralFire > 0)) actor.Paradox = true;
        Emit("cast-completed", actor.Id, recipient.Value.Id, ability.Id, manaCost, SourceAction(ability), cast.Id,
            castStartedAt: cast.StartedAt, resolvesAt: cast.CompletesAt);
    }

    private void SetElement(ActorState actor, string element, int stacks)
    {
        if (element == "fire")
        {
            if (actor.AstralFire == 0) actor.Thunderhead = true;
            actor.AstralFire = Math.Min(ElementalMaximum(actor), Math.Max(stacks, actor.AstralFire + (stacks < 3 ? 1 : 0)));
            actor.UmbralIce = 0;
        }
        else
        {
            if (actor.UmbralIce == 0) actor.Thunderhead = true;
            actor.UmbralIce = Math.Min(ElementalMaximum(actor), Math.Max(stacks, actor.UmbralIce + (stacks < 3 ? 1 : 0)));
            actor.AstralFire = 0;
            actor.AstralSoul = 0;
        }
    }

    private CombatCommandResult UseUtility(ActorState actor, AbilityDefinition ability, string? targetId, CombatPoint? destination)
    {
        if (UseRole(actor, ability, targetId) is { } role) return role;
        if (OptionalActor(actor, "PCT") && PctUtility(actor, ability, targetId) is { } paintMove) return paintMove;
        if (catalog.RoleActionsLoaded && UseRoleAction(actor, ability, targetId) is { } roleAction) return roleAction;
        if (GaugeRestriction(actor, ability) is { } missing) return new(false, missing);
        if (OptionalActor(actor, "MCH") && MachinistUtility(actor, ability, targetId) is { } detonation) return detonation;
        if (UseDuty(actor, ability, targetId) is { } duty) return duty;
        if (Gameplay.Number(ability,"songDamageMultiplier") > 1)
        {
            if (!enemies.Values.Any(enemy => enemy.Attackable)) return new(false,"requires-combat");
            var interval = Seconds(Gameplay.Number(ability,"repertoireIntervalSeconds"));
            actor.Song = new(ability,Tick,Tick+Seconds(Gameplay.Number(ability,"durationSeconds")),Tick+interval);
            targetId = actor.Id;
        }
        else if (Gameplay.Flag(ability,"cleanseOrWard"))
        {
            var ally = targetId == null ? actor : actors.GetValueOrDefault(targetId);
            if (ally is not { Health: > 0 }) return new(false,"no-living-target");
            if (!CanReachSpellTarget(actor,ability,ally.Position)) return new(false,"target-out-of-range-or-sight");
            ApplyPaean(actor,ally,ability);
            targetId = ally.Id;
        }
        else if (Gameplay.Flag(ability, "useOutsideCombat"))
        {
            // E24 gauge audit 3 (T1 tooltip 16506 [35-57]/[58-100]): usable in and out of combat while in Umbral Ice. In combat: Umbral Ice +1
            // (heart +1 from Lv58: GrantHearts is capped by the owned heart maximum) and MP by Umbral Ice stacks 2500/5000/10000 (stacks after
            // the +1: pre/post is not stated, OPEN). Out of combat: maximum Umbral Ice (and hearts) and +10000 MP when MP is not full.
            if (actor.UmbralIce == 0) return new(false, "requires-umbral-ice");
            if (actor.NextCastAt > Tick || actor.Cast is not null) return new(false, "actor-busy");
            var inCombat = enemies.Values.Any(enemy => enemy.Health > 0 && enemy.Attackable);
            if (inCombat)
            {
                SetElement(actor, "ice", Math.Min(ElementalMaximum(actor), actor.UmbralIce + 1));
                GrantHearts(actor, (int)Gameplay.Number(ability, "grantsUmbralHeart", 1));
                actor.Mana = Math.Min(actor.MaxMana, actor.Mana + (actor.UmbralIce >= 3 ? 10000 : actor.UmbralIce == 2 ? 5000 : 2500));
            }
            else
            {
                SetElement(actor, "ice", ElementalMaximum(actor));
                GrantHearts(actor, HeartsMaximum(actor));
                actor.Mana = Math.Min(actor.MaxMana, actor.Mana + 10000);
            }
            actor.SharedRecastStartedAt = Tick;
            actor.NextCastAt = Tick + 150;
        }
        else if (Gameplay.Flag(ability, "swapElement"))
        {
            if (actor.AstralFire == 0 && actor.UmbralIce == 0) return new(false, "no-element-to-swap");
            SetElement(actor, actor.AstralFire > 0 ? "ice" : "fire", 1);
        }
        else if (Gameplay.Number(ability, "restoreManaFraction") > 0)
        {
            if (Gameplay.Flag(ability, "requiresAstralFire") && actor.AstralFire == 0) return new(false, "requires-astral-fire");
            actor.Mana = actor.MaxMana;
            actor.AstralFire = ElementalMaximum(actor);
            actor.UmbralIce = 0;
            actor.Thunderhead = true;
            GrantHearts(actor, HeartsMaximum(actor));
            if (ParadoxEligible(actor)) actor.Paradox = true;
        }
        else if (Gameplay.Number(ability, "stanceEnmityMultiplier") > 1)
        {
            actor.StanceEnmityMultiplier = actor.StanceEnmityMultiplier > 1 ? 1 : Gameplay.Number(ability, "stanceEnmityMultiplier");
        }
        else if (Gameplay.Number(ability,"outgoingDamageMultiplier") > 1)
        {
            actor.RagingStrikesMultiplier=Gameplay.Number(ability,"outgoingDamageMultiplier");
            actor.RagingStrikes=new("raging-strikes",actor.Id,Tick + Seconds(Gameplay.Number(ability,"durationSeconds")),0,0,125,Tick);
        }
        else if (Gameplay.Number(ability,"hasteMultiplier") is >0 and <1)
        {
            actor.HasteMultiplier=Gameplay.Number(ability,"hasteMultiplier");
            actor.HasteUntil=Tick+Seconds(Gameplay.Number(ability,"durationSeconds"));
        }
        else if (Gameplay.Number(ability, "damageReduction") > 0)
        {
            var duration = Gameplay.Number(ability, "durationSeconds");
            foreach (var passive in Acquired(actor).Where(skill => skill.UsesPassiveSlot))
                duration *= Gameplay.Number(passive, "mitigationDurationMultiplier", 1);
            actor.DamageReduction = Gameplay.Number(ability, "damageReduction");
            actor.MitigationUntil = Tick + Seconds(duration);
        }
        else if (Gameplay.Number(ability, "barrierFraction") > 0)
        {
            actor.Barrier = (int)(actor.MaxHealth * Gameplay.Number(ability, "barrierFraction"));
            actor.BarrierUntil = Tick + (long)(Gameplay.Number(ability, "durationSeconds", 20) * TicksPerSecond);
        }
        else if (Gameplay.Number(ability, "instantSpellCharges") > 0)
        {
            if (actor.InstantCharges > 0) return new(false, "instant-buff-already-active");
            actor.InstantCharges = (int)Gameplay.Number(ability, "instantSpellCharges");
            actor.InstantUntil = Tick + 15 * TicksPerSecond;
        }
        else if (Gameplay.Number(ability, "grantsPolyglot") > 0)
        {
            if (actor.AstralFire == 0 && actor.UmbralIce == 0) return new(false, "requires-elemental-aspect");
            actor.Polyglot = Math.Min(PolyglotMaximum(actor), actor.Polyglot + (int)Gameplay.Number(ability, "grantsPolyglot"));
        }
        else if (ability.Tags.Contains("stationary") && Gameplay.Number(ability, "castTimeMultiplier") > 0)
        {
            if (actor.LeyLinesUntil > Tick) return new(false, "owned-field-still-active");
            actor.LeyLinesPosition = actor.Position;
            actor.LeyLinesStartedAt = Tick;
            actor.LeyLinesUntil = Tick + (long)(Gameplay.Number(ability, "durationSeconds", 20) * TicksPerSecond);
        }
        else if (Gameplay.Flag(ability, "requiresOwnedLeyLines") || Gameplay.Flag(ability, "relocateOwnedLeyLines"))
        {
            if (actor.LeyLinesUntil <= Tick) return new(false, "no-owned-field");
            if (Gameplay.Flag(ability, "relocateOwnedLeyLines")) actor.LeyLinesPosition = actor.Position;
            else
            {
                if (IsBound(actor)) return new(false, "bound");
                if (actor.Position.Distance(actor.LeyLinesPosition) > Gameplay.Number(ability, "maximumDistanceMeters", 25))
                    return new(false, "field-out-of-range");
                if (!geometry.CanStand(actor.LeyLinesPosition) || !geometry.HasLineOfSight(actor.Position, actor.LeyLinesPosition))
                    return new(false, "field-out-of-sight-or-geometry");
                CancelCast(actor, "tactical-movement");
                actor.Position = actor.LeyLinesPosition;
            }
        }
        else if (Gameplay.Flag(ability, "requiresAllyTarget"))
        {
            if (IsBound(actor)) return new(false, "bound");
            var ally = targetId is null ? null : actors.GetValueOrDefault(targetId);
            if (ally is null || ally.Id == actor.Id || ally.Health <= 0 ||
                actor.Position.Distance(ally.Position) > Gameplay.Number(ability, "maximumDistanceMeters", 25) ||
                !geometry.CanStand(ally.Position) || !geometry.HasLineOfSight(actor.Position, ally.Position)) return new(false, "invalid-ally-movement");
            CancelCast(actor, "tactical-movement");
            actor.Position = ally.Position;
        }
        else if (OutOfCombatGaugeUse(actor, ability) is { } outOfCombat) { if (!outOfCombat.Accepted) return outOfCombat; }   // E27 rotation-PGL hook (鐵山鬥氣)
        else if (OptionalActor(actor, "GNB") && GapCloserUtility(actor, ability, targetId) is { } dash)
        {
            if (!dash.Accepted) return dash;
        }
        else if (OptionalActor(actor, "DNC") && DancerUtility(actor, ability) is { } danceStep)
        {
            if (!danceStep.Accepted) return danceStep;
        }
        // Generic data utilities: status, gauge or extension effects only (for example a stance-free self buff).
        else if (!StatusDefinitions(ability, "applyStatus").Any() && !GaugeMap(ability, "gaugeGain").Any() &&
                 !StatusDefinitions(ability, "extendsStatus").Any())
            return new(false, "ability-effect-unimplemented");
        FinishUtility(actor, ability, targetId);
        return new(true, "accepted");
    }
}
