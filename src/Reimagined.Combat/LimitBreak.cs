using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// Party limit break (docs/server-v31.md "Limit break"). One gauge per combat world, shared by every member (the
/// dungeon party or the field session with its companions). The gauge, its fill and the damage scale are a project
/// balance rule; the limit-break actions themselves (tier, cast time, range, effect range, potency) are read verbatim
/// from the generated TC Action rows (data/jobs/generated/&lt;job&gt;/actions.json, ActionCategory 9 極限爆發).
/// Limit breaks are not in the loadout or the draft pool: eligibility is job, permanent level and the filled bars.
/// </summary>
public sealed partial class CombatWorld
{
    /// <summary>Gauge units per bar (project rule).</summary>
    public const int LimitUnitsPerBar = 10000;
    /// <summary>Fill while the party is in combat: units per second (project rule; one bar in 200 s from time alone).</summary>
    public const double LimitFillPerSecond = 50;
    /// <summary>Fill for damage dealt: dealing one enemy's whole maximum health gives this many units (a quarter bar).</summary>
    public const double LimitFillPerEnemyHealth = 2500;
    /// <summary>Fill for damage dealt to a boss: a boss's whole maximum health gives one bar (current dungeons last about 25 s).</summary>
    public const double LimitFillPerBossHealth = 10000;
    /// <summary>Fill for damage taken: losing one member's whole maximum health gives this many units (a fifth of a bar).</summary>
    public const double LimitFillPerMemberHealth = 2000;
    /// <summary>Project damage scale on the verbatim TC potency (6150 for Meteor), so a boss of 1200-3900 health is not deleted.</summary>
    public const double LimitDamageScale = 0.25;

    private double limitGauge;
    private string? limitLastUsedBy, limitLastAbilityId;
    private long limitLastUsedAt;
    private readonly Dictionary<string, LimitAction?> limitActions = new(StringComparer.Ordinal);

    private sealed record LimitAction(int Tier, int SourceActionId, double CastSeconds, double RangeMeters, double RadiusMeters, int Potency);

    /// <summary>Bars for a party size (project rule following the light/full party split): 1 alone, 2 for 2-4, 3 for 5-8.</summary>
    public static int LimitBarsFor(int partySize) => partySize <= 1 ? 1 : partySize <= 4 ? 2 : 3;

    public int LimitGaugeValue => (int)Math.Floor(limitGauge + 1e-6);
    /// <summary>
    /// E22 original limit-break rules (CombatRules.OriginalLimitBreak; work/lane-rotations/derive/lb-pets/limit-breaks.json, T3
    /// consolegameswiki "Limit Break"): no limit break solo or in the open field (<see cref="LimitBreakArea"/> false), 2 bars in a light
    /// party (2-4), 3 in a full party (5-8); the gauge fills only with time in combat, per 3 s server tick 180 units in a light party and
    /// 220 in a full party (T3 maxima), no fill from damage dealt or taken (the project fill is off). The damage scale stays the project
    /// rule (LimitDamageScale). No client wire is known for the gauge (no LB message, addon or opcode documented): OPEN.
    /// </summary>
    public bool LimitBreakArea { get; set; } = true;
    /// <summary>E23 original bars (work/lane-rotations/derive/lb-pets/limit-breaks-notes.md "Availability rule": gauge only with 4+ members,
    /// T1 HowToPage 240-243; bar count by party size and trash vs boss, T1 HowToPage 243 + T3): under 4 members 0; light party (4-7) 1 bar, a 2nd bar
    /// at the final boss (max 2, T3); full party (8) 3 bars from the start (T3). E22 gave light parties 2 bars at once (corrected).</summary>
    public static int OriginalLimitBarsFor(int partySize, bool finalBoss = false) => partySize < 4 ? 0 : partySize < 8 ? (finalBoss ? 2 : 1) : 3;
    /// <summary>Set by the duty host when the final boss is engaged (light party gains its 2nd bar). False outside duties.</summary>
    public bool LimitFinalBoss { get; set; }
    private int LimitBars => !LimitBreakArea ? 0 : rules.OriginalLimitBreak ? OriginalLimitBarsFor(actors.Count, LimitFinalBoss) : LimitBarsFor(actors.Count);
    private int LimitMaximum => LimitBars * LimitUnitsPerBar;
    private int LimitBarsFilled => (int)Math.Floor((limitGauge + 1e-6) / LimitUnitsPerBar);
    private bool LimitInCombat => actors.Values.Any(actor => actor.Health > 0) && enemies.Values.Any(enemy => enemy.Attackable);
    private bool LimitBreakInProgress => actors.Values.Any(actor => actor.Cast?.Ability.Category == AbilityCategory.Limit);

    public void SetAutoLimitBreak(string actorId, bool enabled) => RequireActor(actorId).AutoLimitBreak = enabled;

    /// <summary>Test and tooling hook: set the gauge directly (clamped to the party's bars).</summary>
    public void SetLimitGauge(int units) => limitGauge = Math.Clamp(units, 0, LimitMaximum);

    /// <summary>Manual limit break (command <c>limit-break</c>): cancels the member's current cast and ignores its recast.</summary>
    public CombatCommandResult RequestLimitBreak(string actorId, string abilityId, string? targetId = null)
    {
        var actor = RequireActor(actorId);
        var ability = catalog.Abilities.FirstOrDefault(a => a.Id == abilityId);
        if (ability is null || ability.Category != AbilityCategory.Limit) return new(false, "limit-break-unknown-ability");
        return BeginLimitBreak(actor, ability, targetId, manual: true);
    }

    private CombatCommandResult BeginLimitBreak(ActorState actor, AbilityDefinition ability, string? targetId, bool manual)
    {
        if (actor.Health <= 0) return new(false, "actor-downed");
        if (!actor.JobWeaponReady) return new(false, "weapon-job-mismatch");
        if (!catalog.Job(actor.JobId).CanUseClassSkill(ability)) return new(false, "limit-break-wrong-job");
        if (ability.MinPermanentLevel > actor.PermanentLevel) return new(false, "limit-break-level-locked");
        var data = LimitData(actor, ability);
        if (data is null) return new(false, "limit-break-effect-unimplemented");
        if (!LimitInCombat) return new(false, "limit-break-not-in-combat");
        if (data.Tier > LimitBars) return new(false, "limit-break-party-too-small");
        if (LimitBarsFilled < data.Tier) return new(false, "limit-break-gauge-not-full");
        if (LimitBreakInProgress) return new(false, "limit-break-in-progress");
        var target = targetId is null
            ? actor.TargetId is { } current && enemies.TryGetValue(current, out var selected) && selected.Attackable ? selected : NearestEnemy(actor)
            : enemies.GetValueOrDefault(targetId);
        if (target is not { Attackable: true }) return new(false, "limit-break-invalid-target");
        if (actor.Position.Distance(target.Position) > data.RangeMeters || !geometry.HasLineOfSight(actor.Position, target.Position))
            return new(false, "limit-break-target-out-of-range");
        if (!manual && (actor.Cast is not null || actor.AnimationLockUntil > Tick)) return new(false, "actor-busy");
        if (actor.Cast is not null) CancelCast(actor, "limit-break");
        limitGauge = Math.Max(0, limitGauge - data.Tier * LimitUnitsPerBar);
        var instance = actor.Id + ":" + ++actor.CastCounter;
        var duration = (long)Math.Ceiling(data.CastSeconds * TicksPerSecond);
        actor.TargetId = target.Definition.Id;
        // The area is placed where the target stood when the cast started (TC TargetArea: a ground point).
        actor.Cast = new PendingCast(instance, ability, target.Definition.Id, Tick, Tick + duration, 0, false, duration == 0, false,
            actor.Position, target.Position, manual);
        actor.NextCastAt = Math.Max(actor.NextCastAt, Tick + duration);
        limitLastUsedBy = actor.Id;
        limitLastAbilityId = ability.Id;
        limitLastUsedAt = Tick;
        Emit("limit-break-used", actor.Id, target.Definition.Id, ability.Id, data.Tier, data.SourceActionId, instance,
            (manual ? "manual" : "auto") + ":tier-" + data.Tier);
        Emit("cast-started", actor.Id, target.Definition.Id, ability.Id, 0, data.SourceActionId, instance);
        if (duration == 0) ResolveCast(actor);
        return new(true, "accepted");
    }

    private void ResolveLimitBreak(ActorState actor, PendingCast cast)
    {
        var data = LimitData(actor, cast.Ability)!;
        var center = cast.Destination ?? actor.Position;
        var damage = (int)Math.Round(data.Potency * LimitDamageScale * actor.WeaponMultiplier);
        var targets = enemies.Values.Where(enemy => enemy.Attackable && enemy.Position.Distance(center) <= data.RadiusMeters)
            .OrderBy(enemy => enemy.Definition.Id, StringComparer.Ordinal).ToArray();
        foreach (var target in targets)
            DamageEnemy(target, actor, cast.Ability, damage, cast.Id, cast.StartedAt, cast.CompletesAt);
        Emit("cast-completed", actor.Id, cast.TargetId, cast.Ability.Id, 0, data.SourceActionId, cast.Id, "limit-break:" + targets.Length,
            castStartedAt: cast.StartedAt, resolvesAt: cast.CompletesAt);
    }

    /// <summary>
    /// Auto rule (no-chore default): when the gauge is full and a boss is the target, the party's designated member fires
    /// its highest limit break that the filled bars allow. Designated member: the party leader (lowest party slot) decides
    /// with its own setting; if the leader allows it, the first member in slot order whose auto-casting is on, whose own
    /// setting is on and who owns a usable limit break fires (the leader first). Only that member tries, so one gauge
    /// never fires twice and nobody else pre-empts a busy designated member.
    /// </summary>
    private bool TryAutoLimitBreak(ActorState actor)
    {
        if (!actor.AutoLimitBreak || !LimitInCombat || LimitBarsFilled < LimitBars || LimitBreakInProgress) return false;
        if (LimitHolder() != actor) return false;
        var best = BestLimit(actor);
        if (best is null) return false;
        var boss = actor.TargetId is { } id && enemies.TryGetValue(id, out var current) && current.Attackable && current.Definition.IsBoss
            ? current
            : enemies.Values.Where(enemy => enemy.Attackable && enemy.Definition.IsBoss &&
                    enemy.Position.Distance(actor.Position) <= best.Value.Data.RangeMeters)
                .OrderBy(enemy => enemy.Position.Distance(actor.Position)).ThenBy(enemy => enemy.Definition.Id, StringComparer.Ordinal)
                .FirstOrDefault();
        if (boss is null) return false;
        return BeginLimitBreak(actor, best.Value.Ability, boss.Definition.Id, manual: false).Accepted;
    }

    private ActorState? LimitHolder()
    {
        var ordered = actors.Values.OrderBy(member => member.PartySlot).ThenBy(member => member.Id, StringComparer.Ordinal).ToArray();
        if (ordered.Length == 0 || !ordered[0].AutoLimitBreak) return null;
        return ordered.FirstOrDefault(member => member.Health > 0 && member.AutoCast && member.JobWeaponReady && member.AutoLimitBreak &&
            BestLimit(member) is not null);
    }

    private (AbilityDefinition Ability, LimitAction Data)? BestLimit(ActorState actor)
    {
        (AbilityDefinition, LimitAction)? best = null;
        foreach (var (ability, data) in LimitBreaksOf(actor))
            if (data.Tier <= LimitBarsFilled && data.Tier <= LimitBars && (best is null || data.Tier > best.Value.Item2.Tier)) best = (ability, data);
        return best;
    }

    private IEnumerable<(AbilityDefinition Ability, LimitAction Data)> LimitBreaksOf(ActorState actor)
    {
        var job = catalog.Job(actor.JobId);
        foreach (var ability in catalog.Abilities)
        {
            if (ability.Category != AbilityCategory.Limit || ability.MinPermanentLevel > actor.PermanentLevel || !job.CanUseClassSkill(ability)) continue;
            if (LimitData(actor, ability) is { } data) yield return (ability, data);
        }
    }

    /// <summary>
    /// The limit-break action as TC data: tier from the catalog (partyLimitLevel, ClassJob limit break 1-3), cast, range,
    /// effect range and potency from the generated Action row of the member's job (or any job that lists it).
    /// Null when the row carries no potency (tank and healer limit breaks have no handler yet).
    /// </summary>
    private LimitAction? LimitData(ActorState actor, AbilityDefinition ability)
    {
        var key = actor.JobId + "\0" + ability.Id;
        if (limitActions.TryGetValue(key, out var cached)) return cached;
        LimitAction? result = null;
        var tier = (int)Gameplay.Number(ability, "partyLimitLevel");
        var source = ability.SourceActionIds.FirstOrDefault();
        var rec = catalog.Kits.TryGetValue(actor.JobId, out var kit) && kit.Generated?.Actions.GetValueOrDefault(source) is { } own ? own
            : catalog.Kits.Values.Select(k => k.Generated?.Actions.GetValueOrDefault(source)).FirstOrDefault(r => r is not null);
        if (tier is >= 1 and <= 3 && rec is { LimitBreakTier: { } sheetTier } && sheetTier == tier)
        {
            var potency = rec.Brackets.Where(b => b.FromLevel <= actor.PermanentLevel && b.Values.ContainsKey("potency"))
                .Select(b => b.Values["potency"]).LastOrDefault();
            if (potency > 0 && rec.RangeMeters > 0 && rec.EffectRangeMeters > 0)
                result = new LimitAction(tier, rec.Id, rec.CastSeconds, rec.RangeMeters, rec.EffectRangeMeters, (int)potency);
        }
        limitActions[key] = result;
        return result;
    }

    private void FillLimitFromDamageDealt(EnemyState enemy, int damage)
    {
        if (damage > 0) AddLimit((enemy.Definition.IsBoss ? LimitFillPerBossHealth : LimitFillPerEnemyHealth) * damage / Math.Max(1, enemy.Definition.MaxHealth));
    }

    private void FillLimitFromDamageTaken(ActorState actor, int damage)
    {
        if (damage > 0) AddLimit(LimitFillPerMemberHealth * damage / Math.Max(1, actor.MaxHealth));
    }

    private void AddLimit(double units, bool passive = false)
    {
        if (units <= 0 || !LimitInCombat || LimitBars == 0) return;
        if (rules.OriginalLimitBreak && !passive) return;   // E22: original gauge fills with time only
        var before = LimitBarsFilled;
        limitGauge = Math.Min(LimitMaximum, limitGauge + units);
        if (LimitBarsFilled > before)
            Emit("limit-gauge-bar", "world", null, null, LimitBarsFilled, 0, null, LimitBarsFilled + "/" + LimitBars);
    }

    /// <summary>Per tick: clamp to the party's bars, empty on a wipe, fill with time in combat.</summary>
    private void UpdateLimitGauge()
    {
        if (limitGauge > LimitMaximum) limitGauge = LimitMaximum;
        if (actors.Count > 0 && actors.Values.All(actor => actor.Health <= 0))
        {
            if (limitGauge > 0) Emit("limit-gauge-reset", "world", null, null, 0, 0, null, "wipe");
            limitGauge = 0;
            return;
        }
        if (rules.OriginalLimitBreak)
        {
            if (Tick % (3 * TicksPerSecond) == 0) AddLimit(actors.Count >= 5 ? 220 : 180, passive: true);
            return;
        }
        AddLimit(LimitFillPerSecond / TicksPerSecond);
    }

    private LimitGaugeSnapshot LimitView()
    {
        var inCombat = LimitInCombat;
        var busy = LimitBreakInProgress;
        var abilities = new List<LimitAbilitySnapshot>();
        foreach (var actor in actors.Values)
            foreach (var (ability, data) in LimitBreaksOf(actor))
                abilities.Add(new LimitAbilitySnapshot(actor.Id, ability.Id, data.Tier, data.SourceActionId,
                    actor.Health > 0 && actor.JobWeaponReady && inCombat && !busy && data.Tier <= LimitBars && data.Tier <= LimitBarsFilled,
                    data.CastSeconds, data.RangeMeters, data.RadiusMeters, data.Potency));
        return new LimitGaugeSnapshot(LimitGaugeValue, LimitMaximum, LimitUnitsPerBar, LimitBars, LimitBarsFilled, inCombat, abilities,
            actors.Values.Where(actor => actor.AutoLimitBreak).Select(actor => actor.Id).ToArray(), limitLastUsedBy, limitLastAbilityId,
            limitLastUsedAt);
    }
}
