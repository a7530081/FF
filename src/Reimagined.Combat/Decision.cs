using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// Shared decision primitives for automatic casting (docs/auto-rotation-design.md 3.3 to 3.5, plan steps 2 and 5):
/// the per-tick <see cref="DecisionContext"/>, the weave-slot test <see cref="CanWeave"/> and the owned-chain resolver.
/// Every input is the actor's own owned, level-legal actions and resources; nothing here asks whether the actor is the player.
/// </summary>
public sealed partial class CombatWorld
{
    /// <summary>
    /// Default oGCD animation lock for every job with a kit and no explicit value. project-data: the curated GLA/MRD/PLD/WAR
    /// kits already use 0.6 s. The tools read (BMR Basexan.CanWeave @30dea8fa25, RSR, Wrath) take the live lock from the
    /// game and define no constant, so this is not a tool value.
    /// </summary>
    internal const double DefaultAnimationLockSeconds = 0.6;

    /// <summary>True while the automatic planner (Tier E, GCD planning, weaving) is choosing for an actor.</summary>
    private bool autoDeciding;

    /// <summary>Runs an automatic decision with the planner's default lock in force.</summary>
    private T AutoDecide<T>(Func<T> decide)
    {
        var previous = autoDeciding;
        autoDeciding = true;
        try { return decide(); }
        finally { autoDeciding = previous; }
    }

    /// <summary>Weave safety margin in ticks (0.1 s), implementation_choice. No oGCD may end inside this margin before the GCD.</summary>
    internal const long WeaveSafetyMarginTicks = 6;

    /// <summary>
    /// An oGCD fits when max(cooldown left, lock left) + its own lock + the safety margin fits inside the GCD remaining
    /// (plus whole extra GCDs). Structure from BMR Basexan.CanWeave @30dea8fa25 (read 2026-12-06: Math.Max(cooldown, AnimLock)
    /// + actionLock + AnimationLockDelay &lt;= GCD + GCDLength * extraGCDs); our margin replaces its estimated lock delay.
    /// A cast in progress never leaves a slot (Tier E may clip separately).
    /// </summary>
    private bool CanWeave(ActorState actor, AbilityDefinition ability, int extraGcds = 0)
    {
        if (actor.Cast is not null) return false;
        var gcdRemaining = Math.Max(0, actor.NextCastAt - Tick);
        if (gcdRemaining <= 0 && extraGcds == 0) return false;
        var cooldownLeft = Math.Max(0, actor.Cooldowns.GetValueOrDefault(ability.Id) - Tick);
        var lockLeft = Math.Max(0, actor.AnimationLockUntil - Tick);
        return Math.Max(cooldownLeft, lockLeft) + AnimationLockTicks(actor, ability) + WeaveSafetyMarginTicks <=
            gcdRemaining + extraGcds * (long)Math.Round(2.5 * TicksPerSecond);
    }

    /// <summary>Immutable per-tick inputs for one actor (3.3). Built once; the rotation code reads only this and the catalog.</summary>
    private sealed class DecisionContext
    {
        public required ActorState Actor { get; init; }
        public required BuildDefinition Build { get; init; }
        public long Tick { get; init; }
        public long GcdRemaining { get; init; }
        public long LockRemaining { get; init; }
        public bool Moving { get; init; }
        /// <summary>Moving and outside the movement grace window: the next hard cast would need an instant source.</summary>
        public bool NeedsMobileCast { get; init; }
        public bool StillFor(long ticks) => !Moving && Actor.LastMovedAt <= Tick - ticks;
        public EnemyState? Enemy { get; init; }
        public double EnemyTtk { get; init; }
        /// <summary>Attackable enemies within 5 m of the primary target (legacy AoE counting radius).</summary>
        public int Nearby { get; init; }
        public int AreaThreshold { get; init; }
        public required IReadOnlyList<AbilityDefinition> Owned { get; init; }
        public bool InCombat { get; init; }
        public required RotationConfig Config { get; init; }
    }

    private DecisionContext BuildContext(ActorState actor, EnemyState? enemy)
    {
        var build = catalog.Build(actor.BuildId);
        var moving = (actor.MoveInput != default(CombatPoint) || ClientWalking(actor)) && !IsBound(actor);
        return new DecisionContext
        {
            Actor = actor, Build = build, Tick = Tick,
            GcdRemaining = Math.Max(0, actor.NextCastAt - Tick), LockRemaining = Math.Max(0, actor.AnimationLockUntil - Tick),
            Moving = moving, NeedsMobileCast = moving && actor.MovementGraceUntil <= Tick,
            Enemy = enemy, EnemyTtk = enemy is null ? 0 : TimeToKill(enemy),
            Nearby = enemy is null ? 0 : enemies.Values.Count(target => target.Attackable && target.Position.Distance(enemy.Position) <= 5),
            AreaThreshold = build.PreferredTags.Contains("control") ? 2 : 3,
            Owned = OwnedActions(actor),
            InCombat = enemies.Values.Any(e => e.Attackable && e.Enmity.Count > 0),
            Config = RotationConfigFor(actor) ?? RotationConfig.Empty
        };
    }

    // ---------- owned-chain resolver (3.5) ----------

    /// <summary>Owned = acquired this run, permanent level reached, effect supported by the engine.</summary>
    private bool OwnedAction(ActorState actor, AbilityDefinition ability) =>
        actor.Abilities.ContainsKey(ability.Id) && ability.MinPermanentLevel <= actor.PermanentLevel && Gameplay.Supported(ability);

    private IReadOnlyList<AbilityDefinition> OwnedActions(ActorState actor) =>
        actor.Abilities.Keys.Select(catalog.Ability).Where(ability => OwnedAction(actor, ability)).ToArray();

    /// <summary>Ready = off cooldown, element/proc/gauge prerequisites met and the MP cost affordable now.</summary>
    private bool ReadyAction(ActorState actor, AbilityDefinition ability) =>
        actor.Cooldowns.GetValueOrDefault(ability.Id) <= Tick && ResourceRestriction(actor, ability) is null &&
        GaugeRestriction(actor, ability) is null && ManaCost(actor, ability).Cost <= actor.Mana;

    /// <summary>
    /// First member of an ordered family (best first) that is owned and ready; upgrade then base fallback. A missing upgrade
    /// falls to the next owned member (Wrath takes the first learned candidate, read in the design survey).
    /// </summary>
    private AbilityDefinition? ResolveChain(ActorState actor, IEnumerable<string> chain, Func<AbilityDefinition, bool>? extra = null)
    {
        foreach (var id in chain)
        {
            if (!actor.Abilities.ContainsKey(id)) continue;
            var ability = catalog.Ability(id);
            if (OwnedAction(actor, ability) && ReadyAction(actor, ability) && (extra is null || extra(ability))) return ability;
        }
        return null;
    }

    /// <summary>
    /// Never idle while a legal attack exists (3.5 rule 6): the owned, ready, reachable attack with the highest potency at
    /// the actor's level. Draft abilities without an Action row join here through their gameplay keys.
    /// </summary>
    private AbilityDefinition? FallbackAttack(ActorState actor, EnemyState enemy, IEnumerable<AbilityDefinition> owned) =>
        owned.Where(ability => (Gameplay.IsAttack(ability) || Gameplay.IsTransition(ability)) && !IsOffGlobal(ability) && Gameplay.Number(ability, "arrowChargeGroup") == 0 &&
                ReadyAction(actor, ability) && CanReachSpellTarget(actor, ability, enemy.Position))
            .OrderByDescending(ability => Value(actor, ability, "potency", Gameplay.IsTransition(ability) ? 290 : 0))
            .ThenBy(ability => ability.Id, StringComparer.Ordinal).FirstOrDefault();

    // ---------- per-job rotation configuration (kit extension data "autoRotation") ----------

    /// <summary>
    /// Data for a migrated job, read from data/jobs/curated/&lt;job&gt;.kit.json "autoRotation". Families list catalog ability
    /// ids best first; thresholds carry their value and source. Jobs without it keep the legacy planner unchanged.
    /// </summary>
    private sealed class RotationConfig
    {
        public static readonly RotationConfig Empty = new();
        public string Model { get; init; } = "";
        public Dictionary<string, string[]> Families { get; init; } = new(StringComparer.Ordinal);
        public Dictionary<string, double> Thresholds { get; init; } = new(StringComparer.Ordinal);
        public string[] Family(string name) => Families.GetValueOrDefault(name) ?? [];
        public double Threshold(string name, double fallback) => Thresholds.TryGetValue(name, out var value) ? value : fallback;
        /// <summary>Level-banded AoE breakpoints ("areaBreakpoints": [{ "fromLevel", "targets" }]), highest band reached wins.</summary>
        public List<(int FromLevel, int Targets)> AreaBreakpoints { get; init; } = [];
        public int AreaTargets(int level, int fallback) =>
            AreaBreakpoints.Where(b => b.FromLevel <= level).OrderByDescending(b => b.FromLevel).Select(b => b.Targets).DefaultIfEmpty(fallback).First();
    }

    private readonly Dictionary<string, RotationConfig?> rotationConfigs = new(StringComparer.Ordinal);

    private RotationConfig? RotationConfigFor(ActorState actor)
    {
        if (rotationConfigs.TryGetValue(actor.JobId, out var cached)) return cached;
        RotationConfig? config = null;
        if (catalog.Kits.TryGetValue(actor.JobId, out var kit) && kit.AdditionalData is { } extra &&
            extra.TryGetValue("autoRotation", out var data) && data.ValueKind == JsonValueKind.Object &&
            data.TryGetProperty("model", out var model) && model.ValueKind == JsonValueKind.String)
        {
            var families = new Dictionary<string, string[]>(StringComparer.Ordinal);
            if (data.TryGetProperty("families", out var familyData) && familyData.ValueKind == JsonValueKind.Object)
                foreach (var family in familyData.EnumerateObject())
                {
                    if (family.Value.ValueKind != JsonValueKind.Array) continue;
                    var ids = family.Value.EnumerateArray().Where(v => v.ValueKind == JsonValueKind.String).Select(v => v.GetString()!).ToArray();
                    foreach (var id in ids)
                        if (!catalog.Abilities.Any(a => a.Id == id)) throw new InvalidDataException($"autoRotation family {family.Name}: unknown ability {id}");
                    families[family.Name] = ids;
                }
            var thresholds = new Dictionary<string, double>(StringComparer.Ordinal);
            if (data.TryGetProperty("thresholds", out var thresholdData) && thresholdData.ValueKind == JsonValueKind.Object)
                foreach (var threshold in thresholdData.EnumerateObject())
                {
                    var value = threshold.Value.ValueKind == JsonValueKind.Number ? threshold.Value
                        : threshold.Value.ValueKind == JsonValueKind.Object && threshold.Value.TryGetProperty("value", out var inner) ? inner : default;
                    if (value.ValueKind == JsonValueKind.Number) thresholds[threshold.Name] = value.GetDouble();
                }
            var breakpoints = new List<(int, int)>();
            if (data.TryGetProperty("areaBreakpoints", out var bands) && bands.ValueKind == JsonValueKind.Array)
                foreach (var band in bands.EnumerateArray())
                    if (band.ValueKind == JsonValueKind.Object && band.TryGetProperty("fromLevel", out var from) && band.TryGetProperty("targets", out var count) &&
                        from.ValueKind == JsonValueKind.Number && count.ValueKind == JsonValueKind.Number)
                        breakpoints.Add((from.GetInt32(), count.GetInt32()));
            config = new RotationConfig { Model = model.GetString()!, Families = families, Thresholds = thresholds, AreaBreakpoints = breakpoints };
        }
        rotationConfigs[actor.JobId] = config;
        return config;
    }
}
