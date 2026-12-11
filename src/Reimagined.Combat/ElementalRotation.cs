using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// THM/BLM automatic rotation (docs/auto-rotation-design.md 3.9.1, plan step 6), enabled per job by the kit extension
/// "autoRotation": { "model": "elemental-v1" } (data/jobs/curated/thm.kit.json, blm.kit.json). It replaces the legacy
/// <c>PlanPriority</c> for those jobs only; the legacy selector stays for every other job and for catalogs without kits.
///
/// Decisions come from the actor's owned, level-legal actions (Roguelike offers change the pool) and are chosen by gameplay
/// keys plus the kit's ordered families (upgrade then base). Thresholds use the engine's own costs (<c>ManaCost</c>, the
/// catalog <c>minimumMana</c>, <c>astralSoulCost</c>, <c>HeartsMaximum</c>), never a literal 800/1600. Project V3.1 rules are
/// kept (3.7): casting the opposite element is the swap, Transpose only for the thunder build's Thunderhead, manual burst
/// policy leaves Polyglot/finishers/Manafont to the player. Source of each rule is in the comment next to it.
/// </summary>
public sealed partial class CombatWorld
{
    private const string ElementalModel = "elemental-v1";

    private bool UsesElementalRotation(ActorState actor) => RotationConfigFor(actor)?.Model == ElementalModel;

    private sealed class ElementalKit
    {
        public required DecisionContext Ctx { get; init; }
        public required List<AbilityDefinition> Owned { get; init; }
        public bool Manual { get; init; }
        public bool BurstWindow { get; init; }
        public bool UseArea { get; init; }
    }

    private ElementalKit ElementalView(ActorState actor, EnemyState? enemy)
    {
        var ctx = BuildContext(actor, enemy);
        return new ElementalKit
        {
            Ctx = ctx, Owned = ctx.Owned.ToList(), Manual = actor.BurstPolicy == "manual",
            // True cooldown buffs (Ley Lines) obey the burst policy (3.7 "Change": only cooldown buffs are gated).
            BurstWindow = actor.BurstPolicy == "cooldown" || actor.BurstPolicy == "situational" && enemy is not null &&
                (enemy.Definition.IsBoss || ctx.Nearby >= ctx.AreaThreshold),
            UseArea = ctx.Nearby >= ctx.AreaThreshold
        };
    }

    // ---------- key families (no ids in code; the kit families add the explicit upgrade order) ----------

    private static bool IsFinisher(AbilityDefinition a) => a.Tags.Contains("finisher") && Gameplay.Text(a, "manaCostMode") == "all";
    private static bool IsSoulSpender(AbilityDefinition a) => Gameplay.Number(a, "astralSoulCost") > 0;
    private static bool IsPolyglotSpender(AbilityDefinition a) => Gameplay.Number(a, "polyglotCost") > 0;
    private static bool IsParadox(AbilityDefinition a) => Gameplay.Flag(a, "requiresParadoxMarker");
    private static bool EntersFire(AbilityDefinition a) => Gameplay.Flag(a, "useWhenEnteringAstralFire");
    private static bool EntersIce(AbilityDefinition a) => Gameplay.Flag(a, "useWhenEnteringUmbralIce");
    private static bool IsArea(AbilityDefinition a) => Gameplay.Number(a, "radiusMeters") > 0;
    private static bool IsHeartGenerator(AbilityDefinition a) => Gameplay.IsAttack(a) && Gameplay.Element(a) == "ice" &&
        Gameplay.Number(a, "grantsUmbralHearts") > 0;
    private static bool IsElementFiller(AbilityDefinition a, string element) => Gameplay.IsAttack(a) && Gameplay.Element(a) == element &&
        !Gameplay.IsTransition(a) && !IsFinisher(a) && !IsSoulSpender(a) && !a.Tags.Contains("dot") && !a.Tags.Contains("control") &&
        !IsParadox(a);

    /// <summary>
    /// Umbral Hearts worth waiting for: the catalog maximum, but 0 when nothing owned can generate them in ice or nothing
    /// owned spends them (3.5 rules 2 and 3), so "wait for hearts" collapses to "do not wait".
    /// </summary>
    private int HeartTarget(ActorState actor, IEnumerable<AbilityDefinition> owned)
    {
        var list = owned.ToArray();
        var generator = list.Any(IsHeartGenerator);
        var consumer = list.Any(a => Gameplay.Element(a) == "fire" && (Gameplay.Number(a, "manaCost") > 0 ||
            Gameplay.Number(a, "allHeartsManaCostPercent", 100) < 100));
        return generator && consumer ? HeartsMaximum(actor) : 0;
    }

    private AbilityDefinition? BestOf(ActorState actor, BuildDefinition build, IEnumerable<AbilityDefinition> choices) => choices
        .Where(a => ReadyAction(actor, a))
        .OrderByDescending(a => a.Rank)
        .ThenBy(a => { var index = build.AbilityPriority.IndexOf(a.Id); return index < 0 ? int.MaxValue : index; })
        .ThenBy(a => a.Id, StringComparer.Ordinal).FirstOrDefault();

    private double GroupPotency(ActorState actor, AbilityDefinition ability, EnemyState enemy)
    {
        var radius = Gameplay.Number(ability, "radiusMeters");
        var others = radius > 0 ? enemies.Values.Count(t => t != enemy && t.Attackable && t.Position.Distance(enemy.Position) <= radius) : 0;
        return Value(actor, ability, "potency") * (1 + others * Gameplay.Number(ability, "secondaryTargetMultiplier", 1));
    }

    /// <summary>Lowest MP at which Astral Fire can still cast a fire attack (BMR MinAstralFireMP @30dea8fa25: Despair owned ? 800 : fire spell cost).</summary>
    private int MinimumAstralFireMana(ActorState actor, ElementalKit kit)
    {
        var finishers = kit.Owned.Where(IsFinisher).ToArray();
        if (finishers.Length > 0 && !kit.Manual) return (int)finishers.Min(a => Gameplay.Number(a, "minimumMana", 800));
        var spender = kit.Owned.Where(a => IsElementFiller(a, "fire")).OrderByDescending(a => a.Rank).FirstOrDefault();
        return spender is null ? 0 : ManaCost(actor, spender).Cost;
    }

    /// <summary>E9 (elemental-overkill-guard-v1, implementation_choice): each other living ally attacking this enemy is expected to
    /// land its most recent hit twice per 2.5 s GCD (a GCD plus an auto-attack or oGCD) during the cast, DoT ticks included; or the
    /// party's measured rate (TimeToKill) ends it first. E9 offline study (153, Lv35, WAR/BRD/WHM): Lv33 亡魂 (1055 HP) died 3.2-3.4 s
    /// into the player's 3.5 s Fire III four times out of four with one hit per GCD assumed.</summary>
    public const double OverkillHoldSeconds = 1.0, OverkillRecentHitSeconds = 3.0;
    private bool OverkillLikely(ActorState actor, EnemyState enemy, long castTicks)
    {
        // E19 (elemental-overkill-guard-v3, client-timed actors only): only allies that actually hit within the last
        // OverkillRecentHitSeconds count (e18-s152c 488-502: stale LastHitDamage of a BRD/WHM that had stopped hitting held 14 s)
        var others = actors.Values.Where(a => a != actor && a.Health > 0 && a.TargetId == enemy.Definition.Id &&
                (!actor.ClientTimed || a.LastHitAt >= Tick - Seconds(OverkillRecentHitSeconds))).Sum(a => (long)a.LastHitDamage);
        if (actor.ClientTimed)
        {
            // E10 (elemental-overkill-guard-v2, client-timed actors only, implementation_choice): the cast starts at the client's
            // request (up to ~0.5 s after the decision): the cast window is 0.5 s longer. Offline study 138 Lv44 (4 seeds): 7
            // "cast-fizzled" with v1. A first v2 also counted the others' damage 1.5x; against weak monsters (self-test 140 Lv24)
            // the player then never cast in a party, so that factor was dropped (a cast whose target dies retargets or fizzles,
            // client-cast-retarget-v1, instead of being cancelled).
            castTicks += TicksPerSecond / 2;
        }
        var volleys = Math.Max(1.0, castTicks / (1.25 * TicksPerSecond));
        // damage-over-time ticks (every 3 s, Enemies.UpdateDots) that land before the cast resolves, the caster's own included
        var dots = enemy.Dots.Values.Where(d => d.ExpiresAt >= Tick).Sum(d => (double)d.Potency *
            Math.Max(0, Math.Floor((Math.Min(d.ExpiresAt, Tick + castTicks) - d.NextTickAt) / 180.0) + (d.NextTickAt <= Tick + castTicks ? 1 : 0)));
        if (others <= 0 && dots <= 0) return false;
        // the party's measured damage rate on it (TimeToKill.cs, 8 s window) when there is one, else the volley estimate
        return enemy.Health <= others * volleys + dots || TimeToKill(enemy) * TicksPerSecond < castTicks;
    }

    // ---------- Tier G: one GCD decision ----------

    private void PlanElemental(PlanContext plan)
    {
        var actor = plan.Actor;
        var build = plan.Build;
        var enemy = plan.Enemy!;
        if (actor.Position.Distance(enemy.Position) > 25) return;
        var kit = ElementalView(actor, enemy);
        var ctx = kit.Ctx;
        var config = ctx.Config;
        var owned = kit.Owned;

        void PrepareMobileHardcast()
        {
            // Project order (docs/auto-combat-v31.md "AUTO 移動時的瞬發選招"): Swiftcast first, then Triplecast.
            if (owned.FirstOrDefault(a => Gameplay.Text(a, "roleEffect") == "swiftcast") is { } swift) BeginAbility(actor, swift, null, null, false);
            if (actor.InstantCharges == 0 && owned.FirstOrDefault(a => Gameplay.Number(a, "instantSpellCharges") > 0) is { } triple)
                BeginAbility(actor, triple, null, null, false);
        }
        bool Try(AbilityDefinition? ability, string rule, EnemyState? target = null)
        {
            if (ability is null) return false;
            var aim = target ?? enemy;
            var hardcast = !NaturallyInstant(actor, ability) && actor.InstantCharges == 0;
            // E9 overkill guard (implementation_choice, rule elemental-overkill-guard-v1): a hardcast is not started on a target
            // the other attackers are about to kill (its cast would end "target-removed", a visible interruption in the client);
            // another engaged target in reach is used, else the hardcast is skipped and the plan falls through.
            if (hardcast && OverkillLikely(actor, aim, CastDuration(actor, ability)))
            {
                var other = enemies.Values.Where(e => e != aim && e.Attackable && e.Enmity.Count > 0 && CanReachSpellTarget(actor, ability, e.Position) &&
                        !OverkillLikely(actor, e, CastDuration(actor, ability)))
                    .OrderByDescending(e => e.Health).ThenBy(e => e.Definition.Id, StringComparer.Ordinal).FirstOrDefault();
                if (other is null)
                {
                    // E19 (elemental-overkill-guard-v3, client-timed actors only, implementation_choice): the guard holds at most
                    // OverkillHoldSeconds; then the hardcast goes out anyway (a target that dies mid-cast retargets or fizzles without a
                    // visible interruption, client-cast-retarget-v1). Before, the hold had no end: e18-s152c 13-14 s GCD stalls.
                    if (!actor.ClientTimed) return false;
                    if (actor.OverkillHeldSince < 0 || Tick - actor.OverkillHeldSince > Seconds(3)) actor.OverkillHeldSince = Tick;
                    if (Tick - actor.OverkillHeldSince < Seconds(OverkillHoldSeconds)) return false;
                }
                else aim = other;
            }
            if (!CanReachSpellTarget(actor, ability, aim.Position)) return false;
            if (!BeginAbility(actor, ability, aim.Definition.Id, null, false, ctx.NeedsMobileCast ? PrepareMobileHardcast : null).Accepted) return false;
            actor.OverkillHeldSince = -1;
            Emit("strategy-rule", actor.Id, aim.Definition.Id, ability.Id, 0, SourceAction(ability), null, "elemental." + rule);
            return true;
        }
        AbilityDefinition? Best(Func<AbilityDefinition, bool> filter) => BestOf(actor, build, owned.Where(filter));
        AbilityDefinition? Filler(string element) =>
            (kit.UseArea ? Best(a => IsElementFiller(a, element) && IsArea(a)) : Best(a => IsElementFiller(a, element) && !IsArea(a))) ??
            Best(a => IsElementFiller(a, element));
        var polyglotOk = !kit.Manual;
        AbilityDefinition? Polyglot(bool instantOnly)
        {
            if (!polyglotOk) return null;
            // Foul at 2+ targets, Xenoglossy at 1 (RSR/BMR, re-read @ab85a41d0d / @30dea8fa25); by catalog group potency.
            var choices = owned.Where(a => IsPolyglotSpender(a) && ReadyAction(actor, a) && (!instantOnly || NaturallyInstant(actor, a)));
            return choices.OrderByDescending(a => GroupPotency(actor, a, enemy)).ThenBy(a => a.Id, StringComparer.Ordinal).FirstOrDefault();
        }
        var finishers = kit.Manual ? [] : owned.Where(a => IsFinisher(a) && ReadyAction(actor, a)).ToArray();
        AbilityDefinition? Finisher() => finishers.OrderByDescending(a => GroupPotency(actor, a, enemy))
            .ThenByDescending(a => NaturallyInstant(actor, a)).ThenBy(a => a.Id, StringComparer.Ordinal).FirstOrDefault();
        var finisherReserve = kit.Manual ? 0 : owned.Where(IsFinisher).Select(a => (int)Gameplay.Number(a, "minimumMana", 800)).DefaultIfEmpty(0).Min();
        var iceBuild = build.PreferredTags.Contains("ice") && !build.PreferredTags.Contains("fire");

        // 1. Thunder-weaver Transpose (recorded project rule, docs/auto-combat-v31.md "30 級雷脈游移"): a thunder build in ice
        //    with no fire spell to swap uses its owned Transpose to earn Thunderhead for a target that needs the DoT.
        //    The oGCD is used at GCD-ready (a bounded 0.6 s clip, implementation_choice) because ice hard casts leave no slot.
        var thunderTargets = ThunderTargets(actor, ctx, config);
        var transpose = owned.FirstOrDefault(a => Gameplay.Flag(a, "swapElement"));
        if (thunderTargets.Count > 0 && !actor.Thunderhead && actor.UmbralIce > 0 && build.PreferredTags.Contains("thunder") &&
            transpose is not null && actor.Cooldowns.GetValueOrDefault(transpose.Id) <= Tick &&
            owned.Any(a => a.Tags.Contains("dot") && Gameplay.Flag(a, "requiresThunderhead") && actor.Cooldowns.GetValueOrDefault(a.Id) <= Tick) &&
            !owned.Any(a => Gameplay.Element(a) == "fire" && !Gameplay.Flag(a, "requiresAstralFire") && ReadyAction(actor, a)) &&
            BeginAbility(actor, transpose, null, null, false).Accepted)
        {
            Emit("strategy-rule", actor.Id, null, transpose.Id, 0, SourceAction(transpose), null, "elemental.thunderhead-transpose");
            return;
        }

        // 2. Tier M: instants while moving, project order (Polyglot, Paradox, Thunder due, Firestarter Fire III, instant
        //    Despair, then Scathe; a hard cast afterwards spends Swiftcast/Triplecast through PrepareMobileHardcast).
        //    RSR @ab85a41d0d moves Paradox first and BMR @30dea8fa25 ranks Despair first; the project order is kept (3.7).
        if (ctx.NeedsMobileCast && actor.InstantCharges == 0)
        {
            if (Try(Polyglot(instantOnly: true), "move.polyglot")) return;
            if (Try(Best(a => IsParadox(a) && NaturallyInstant(actor, a)), "move.paradox")) return;
            if (TryThunder(thunderTargets, "move.thunder")) return;
            if (actor.Firestarter && Try(Best(EntersFire), "move.firestarter")) return;
            if (actor.AstralFire > 0 && Try(finishers.Where(a => NaturallyInstant(actor, a)).FirstOrDefault(), "move.finisher")) return;
            if (finishers.Length == 0 || actor.AstralFire == 0)
                if (Try(Best(a => Gameplay.Flag(a, "useWhileMoving")), "move.scathe")) return;
        }

        // 3. Neutral: enter fire from nearly full MP, else ice (BMR @30dea8fa25: MP >= 9600, i.e. 96% of 10000).
        if (actor.AstralFire == 0 && actor.UmbralIce == 0)
        {
            var fireReady = actor.Mana >= config.Threshold("neutralFireManaFraction", 0.96) * actor.MaxMana && !iceBuild;
            if (fireReady && (kit.UseArea && Try(Best(a => IsElementFiller(a, "fire") && IsArea(a)), "neutral.fire-area") ||
                    Try(Best(EntersFire), "neutral.fire3") || Try(Filler("fire"), "neutral.fire"))) return;
            if (kit.UseArea && Try(Best(a => IsElementFiller(a, "ice") && IsArea(a)), "neutral.ice-area") ||
                Try(Best(EntersIce), "neutral.blizzard3") || Try(Filler("ice"), "neutral.blizzard")) return;
        }

        // 4. Thunder upkeep: own DoT absent or within the refresh window and the target lives long enough.
        if (TryThunder(thunderTargets, "thunder")) return;

        // 5. Polyglot: never sit at the cap (the engine stops generating at the maximum, so holding a full gauge wastes it;
        //    RSR/BMR/Wrath all spend at cap), build-tag preference, or the fight is about to end (implementation_choice 10 s).
        if (actor.Polyglot > 0 && (actor.Polyglot >= PolyglotMaximum(actor) || build.PreferredTags.Contains("polyglot") ||
                ctx.EnemyTtk < config.Threshold("polyglotEndOfFightSeconds", 10)) && Try(Polyglot(instantOnly: false), "polyglot")) return;

        // 6. Ice build (recorded build identity, legacy behaviour kept): stay in ice, control packs, cash brittle targets.
        if (iceBuild)
        {
            // An active fire phase is finished with the all-MP finisher before recovery (recorded "星極火收尾" rule).
            if (actor.AstralFire > 0 && Try(Finisher(), "ice-build.finisher")) return;
            if (actor.UmbralIce == 0 && Try(Best(EntersIce), "ice-build.enter")) return;
            if (kit.UseArea && enemies.Values.Any(t => t.Attackable && !t.Definition.IsBoss && t.ControlImmuneUntil <= Tick) &&
                Try(Best(a => Gameplay.Element(a) == "ice" && a.Tags.Contains("control") && Gameplay.IsAttack(a)), "ice-build.control")) return;
            if ((enemy.BrittleByActor.GetValueOrDefault(actor.Id) > Tick ||
                 Passive(actor, "convertExcessHeartsToBarrier") is not null && actor.UmbralHearts == HeartsMaximum(actor) && actor.Barrier == 0) &&
                Try(Best(a => Gameplay.IsAttack(a) && Gameplay.Element(a) == "ice" && !IsArea(a) &&
                    (Gameplay.Number(a, "potency") >= 300 || Gameplay.Number(a, "grantsUmbralHearts") > 0)), "ice-build.shatter")) return;
            if (Try(Filler("ice"), "ice-build.filler")) return;
        }

        // 7. Astral Fire.
        if (actor.AstralFire > 0)
        {
            // a. Flare Star whenever Astral Soul pays for it; not gated by burst policy (3.7 Change; Balance; project BLM.b11).
            if (!kit.Manual && Try(Best(IsSoulSpender), "af.flare-star")) return;
            // b. Paradox in fire when it leaves the finisher reserve (RSR ShouldCastAfParadox idea; reserve from catalog minimumMana).
            var paradox = Best(IsParadox);
            if (paradox is not null && actor.Mana >= ManaCost(actor, paradox).Cost + finisherReserve && Try(paradox, "af.paradox")) return;
            // c. Firestarter Fire III: free and instant, spend it now (project-data S3/S6; it would be lost on the ice swap).
            if (actor.Firestarter && Try(Best(EntersFire), "af.firestarter")) return;
            // d. Fire spender while MP pays for it and still leaves the finisher's minimum (all costs from ManaCost).
            var spender = Filler("fire");
            if (spender is not null && actor.Mana >= ManaCost(actor, spender).Cost &&
                actor.Mana - ManaCost(actor, spender).Cost >= finisherReserve &&
                Try(spender, "af.spender")) return;
            // e. All-MP finisher (Despair single, Flare by group potency) when the spender can no longer be paid.
            if (Try(Finisher(), "af.finisher")) return;
            // f. Manafont instead of leaving fire. It is an oGCD: open a slot with an owned instant GCD if one exists,
            //    otherwise use it now (bounded 0.6 s clip). implementation_choice for the promotion (design 3.4 "deadline").
            var manafont = owned.FirstOrDefault(a => Gameplay.Number(a, "restoreManaFraction") > 0);
            if (!kit.Manual && manafont is not null && actor.Cooldowns.GetValueOrDefault(manafont.Id) <= Tick && ctx.InCombat)
            {
                if (actor.Polyglot > 0 && Try(Polyglot(instantOnly: true), "af.manafont-slot.polyglot")) return;
                if (BeginAbility(actor, manafont, null, null, false).Accepted)
                {
                    Emit("strategy-rule", actor.Id, null, manafont.Id, 0, SourceAction(manafont), null, "elemental.af.manafont-clip");
                    return;
                }
            }
            // g. Swap to ice by casting it (V3.1 free opposite-element cast).
            if (kit.UseArea && Try(Best(a => IsElementFiller(a, "ice") && IsArea(a)), "af.to-ice.area")) return;
            if (Try(Best(EntersIce), "af.to-ice.blizzard3")) return;
            if (Try(Filler("ice"), "af.to-ice")) return;
        }

        // 8. Umbral Ice.
        if (actor.UmbralIce > 0)
        {
            if (actor.UmbralIce < ElementalMaximum(actor) && !kit.UseArea && Try(Best(EntersIce), "ui.blizzard3")) return;
            var heartTarget = HeartTarget(actor, owned);
            if (actor.UmbralHearts < heartTarget &&
                Try(kit.UseArea ? Best(a => IsHeartGenerator(a) && IsArea(a)) ?? Best(IsHeartGenerator) : Best(a => IsHeartGenerator(a) && !IsArea(a)) ?? Best(IsHeartGenerator),
                    "ui.hearts")) return;
            if (Try(Best(IsParadox), "ui.paradox")) return;
            var full = actor.Mana >= config.Threshold("iceExitManaFraction", 0.96) * actor.MaxMana;
            if (full)
            {
                if (actor.Firestarter && Try(Best(EntersFire), "ui.firestarter")) return;
                if (kit.UseArea && Try(Best(a => IsElementFiller(a, "fire") && IsArea(a)), "ui.to-fire.area")) return;
                if (Try(Best(EntersFire), "ui.to-fire.fire3")) return;
                if (Try(Filler("fire"), "ui.to-fire")) return;
            }
            if (Try(Filler("ice"), "ui.refill")) return;
        }

        // 9. Never idle while a legal attack exists (3.5 rule 6).
        if (Try(Polyglot(instantOnly: false), "fallback.polyglot")) return;
        Try(FallbackAttack(actor, enemy, owned.Where(a => kit.Manual ? !IsFinisher(a) && !IsSoulSpender(a) && !IsPolyglotSpender(a) : true)),
            "fallback.attack");

        bool TryThunder(IReadOnlyList<EnemyState> targets, string rule)
        {
            if (targets.Count == 0) return false;
            var single = ResolveChain(actor, config.Family("thunderSingle")) ?? Best(a => a.Tags.Contains("dot") && !IsArea(a));
            var area = ResolveChain(actor, config.Family("thunderArea")) ?? Best(a => a.Tags.Contains("dot") && IsArea(a));
            if (single is null && area is null) return false;
            var anchors = actor.PreferredTargetId == enemy.Definition.Id && targets.Contains(enemy) ? new[] { enemy } : targets.ToArray();
            var radius = area is null ? 0 : Gameplay.Number(area, "radiusMeters");
            var group = area is null ? null : anchors.Where(t => CanReachSpellTarget(actor, area, t.Position))
                .Select(t => (Target: t, Count: targets.Count(o => o.Position.Distance(t.Position) <= radius)))
                .OrderByDescending(g => g.Count).ThenByDescending(g => g.Target == enemy).ThenByDescending(g => g.Target.Health)
                .ThenBy(g => g.Target.Definition.Id, StringComparer.Ordinal).Select(g => ((EnemyState Target, int Count)?)g).FirstOrDefault();
            var useArea = group is not null && (single is null || group.Value.Count >= ctx.AreaThreshold);
            var target = useArea ? group!.Value.Target : anchors.Where(t => single is not null && CanReachSpellTarget(actor, single, t.Position))
                .OrderByDescending(t => t == enemy).ThenByDescending(t => t.Health).ThenBy(t => t.Definition.Id, StringComparer.Ordinal).FirstOrDefault();
            var spell = useArea ? area : single;
            if (target is null && group is not null) { target = group.Value.Target; spell = area; }
            return target is not null && Try(spell, rule, target);
        }
    }

    /// <summary>
    /// Enemies that need this actor's Thunder: own DoT absent or with at most the refresh window left, and a time to kill
    /// above the gate. Window: the catalog value <c>refreshOnlyWhenRemainingBelow</c> (thm.thunder: 3 s, project-data),
    /// 6 s while moving (RSR ThunderMovementRefreshSeconds @ab85a41d0d). Gate: RSR ThunderTtkThreshold 9.0 (skip when
    /// ttk &lt;= 9). At most <c>maxDotTargets</c> enemies carry this actor's DoT (3, implementation_choice).
    /// </summary>
    private IReadOnlyList<EnemyState> ThunderTargets(ActorState actor, DecisionContext ctx, RotationConfig config)
    {
        var dots = ctx.Owned.Where(a => a.Tags.Contains("dot")).ToArray();
        if (dots.Length == 0) return [];
        var window = dots.Select(a => Gameplay.Number(a, "refreshOnlyWhenRemainingBelow", 0)).Where(v => v > 0).DefaultIfEmpty(
            config.Threshold("thunderRefreshSeconds", 3)).Max();
        if (ctx.Moving) window = Math.Max(window, config.Threshold("thunderMovingRefreshSeconds", 6));
        var gate = config.Threshold("thunderTtkMinSeconds", 9);
        var cap = (int)config.Threshold("maxDotTargets", 3);
        var carrying = enemies.Values.Count(e => e.Attackable && e.Dots.TryGetValue(actor.Id, out var d) && d.ExpiresAt > Tick + Seconds(window));
        return enemies.Values.Where(e => e.Attackable && TimeToKill(e) > gate &&
                (e.Dots.TryGetValue(actor.Id, out var dot) ? dot.ExpiresAt <= Tick + Seconds(window) : carrying < cap))
            .ToArray();
    }

    // ---------- Tier W: oGCDs in a weave slot ----------

    private void PlanElementalWeave(ActorState actor)
    {
        var enemy = NearestEnemy(actor);
        if (enemy is null) return;
        var kit = ElementalView(actor, enemy);
        var ctx = kit.Ctx;
        var config = ctx.Config;
        bool Weave(AbilityDefinition? ability, string rule, string? target = null)
        {
            if (ability is null || actor.Cooldowns.GetValueOrDefault(ability.Id) > Tick || !CanWeave(actor, ability)) return false;
            if (!BeginAbility(actor, ability, target, null, false).Accepted) return false;
            Emit("strategy-rule", actor.Id, target, ability.Id, 0, SourceAction(ability), null, "elemental.weave." + rule);
            return true;
        }
        var owned = kit.Owned;
        // 1. Lucid Dreaming only before Blizzard III is owned, outside fire, MP below 75%
        //    (RSR @ab85a41d0d AttackAbility: no Blizzard III, Umbral Ice, CurrentMp < 7500). At Lv35+ off (3.7 Change).
        if (!owned.Any(EntersIce) && actor.AstralFire == 0 && ctx.InCombat &&
            actor.Mana < config.Threshold("lucidManaFraction", 0.75) * actor.MaxMana &&
            Weave(owned.FirstOrDefault(a => Gameplay.Text(a, "roleEffect") == "lucid"), "lucid")) return;
        // 2. Amplifier when the time until Polyglot is full exceeds 10 s (BMR @30dea8fa25: MaxPolyglotIn > 10).
        var polyglotMax = PolyglotMaximum(actor);
        if (!kit.Manual && ctx.InCombat && polyglotMax > 0 && actor.Polyglot < polyglotMax && (actor.AstralFire > 0 || actor.UmbralIce > 0) &&
            ResourceAbility(actor, "polyglot") is { } polyglot)
        {
            var interval = Gameplay.Number(polyglot, "generationSeconds", 30);
            var toFull = interval - actor.PolyglotTicks / (double)TicksPerSecond + (polyglotMax - actor.Polyglot - 1) * interval;
            if (toFull > config.Threshold("amplifierMinSecondsToFullPolyglot", 10) &&
                Weave(owned.FirstOrDefault(a => Gameplay.Number(a, "grantsPolyglot") > 0), "amplifier")) return;
        }
        // 3. Manafont in fire once MP cannot pay the cheapest fire attack and no Flare Star is pending
        //    (BMR @30dea8fa25 Manafont: Fire > 0 && MP < MinAstralFireMP; RSR NeedManafont: no pending Flare Star).
        var soulSpender = owned.FirstOrDefault(IsSoulSpender);
        if (!kit.Manual && ctx.InCombat && actor.AstralFire > 0 && actor.Mana < MinimumAstralFireMana(actor, kit) &&
            (soulSpender is null || actor.AstralSoul < Gameplay.Number(soulSpender, "astralSoulCost")) &&
            Weave(owned.FirstOrDefault(a => Gameplay.Number(a, "restoreManaFraction") > 0), "manafont")) return;
        // 4. Ley Lines: true cooldown buff, obeys burst policy; standing still 2.5 s (Wrath UseLeyLines @e34e8b8489:
        //    !IsMoving && TimeStoodStill > 2.5 s); target lives 20 s (implementation_choice); not into a telegraph.
        if (kit.BurstWindow && actor.LeyLinesUntil <= Tick && ctx.StillFor(Seconds(config.Threshold("leyLinesStillSeconds", 2.5))) &&
            ctx.EnemyTtk >= config.Threshold("leyLinesTtkMinSeconds", 20) &&
            !enemies.Values.Any(t => t.Telegraph is not null && InTelegraph(actor.Position, t.Telegraph)) &&
            Weave(owned.FirstOrDefault(a => a.Tags.Contains("stationary") && Gameplay.Number(a, "castTimeMultiplier") > 0 &&
                a.Category == AbilityCategory.Active), "ley-lines")) return;
    }
}
