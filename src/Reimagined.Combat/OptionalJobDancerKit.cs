// Adapted from work/e27/lanes/kit-DNC/kit-DNC.patch, DancerKit.cs.
// Only the isolated job catalogue enters these handlers. See the optional-jobs audit for source limits.
using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    private sealed record DanceRun(string Kind, string StatusKey, int MaxSteps, int Steps);
    private static readonly System.Runtime.CompilerServices.ConditionalWeakTable<ActorState, DanceRun> Dances = new();

    private static bool DancerData(AbilityDefinition ability, out JsonElement data)
    {
        data = default;
        return ability.Gameplay.ValueKind == JsonValueKind.Object && ability.Gameplay.TryGetProperty("dancer", out data) && data.ValueKind == JsonValueKind.Object;
    }

    private static bool DancerGcdAction(AbilityDefinition ability) => Gameplay.IsDancerStep(ability);

    private void ExpireDance(ActorState actor)
    {
        if (Dances.TryGetValue(actor, out var run) && ActiveStatus(actor, run.StatusKey) is null)
        {
            Dances.Remove(actor);
            actor.SetGauge("dance_steps", 0);
        }
    }

    private DanceRun? ActiveDance(ActorState actor) =>
        Dances.TryGetValue(actor, out var run) && ActiveStatus(actor, run.StatusKey) is not null ? run : null;

    /// <summary>Hook: Kit.cs ApplyStatuses after the enemy-scope check. Level and probability of an applied status.</summary>
    private bool DancerStatusGate(ActorState actor, JsonElement definition)
    {
        if (actor.PermanentLevel < Prop(definition, "fromLevel", 1)) return false;
        var chance = Prop(definition, "chance", 1);
        return chance >= 1 || Roll(actor, chance);
    }

    /// <summary>Hook: Kit.cs GaugeRestriction. Dance rules and any-of status requirements; null when the ability carries no "dancer" key and no dance runs.</summary>
    private string? DancerRestriction(ActorState actor, AbilityDefinition ability)
    {
        var run = ActiveDance(actor);
        var has = DancerData(ability, out var d);
        if (run is not null)
        {
            var allowed = ability.Category == AbilityCategory.Tactical ||
                          has && (d.TryGetProperty("danceStep", out _) || d.TryGetProperty("danceFinish", out _) || FlagOf(d, "usableWhileDancing"));
            if (!allowed) return "dancing";
        }
        if (!has) return null;
        if (d.TryGetProperty("danceStart", out _) && run is not null) return "dancing";
        if (d.TryGetProperty("danceStep", out var step))
        {
            if (run is null) return "requires-dance";
            if (step.ValueKind != JsonValueKind.Number || run.Steps != step.GetInt32() || run.Steps >= run.MaxSteps) return "dance-step-mismatch";
        }
        if (d.TryGetProperty("danceFinish", out var finish) && finish.ValueKind == JsonValueKind.Object)
        {
            if (run is null) return "requires-dance";
            if (PropText(finish, "kind") != run.Kind || (int)Prop(finish, "steps") != run.Steps) return "dance-finish-mismatch";
        }
        if (d.TryGetProperty("requiresAnyStatus", out var any) && any.ValueKind == JsonValueKind.Array &&
            !any.EnumerateArray().Any(s => s.ValueKind == JsonValueKind.String && ActiveStatus(actor, s.GetString()!) is not null))
            return "requires-" + (any.EnumerateArray().FirstOrDefault().GetString() ?? "status");
        return null;
    }

    /// <summary>Hook: head of Kit.cs GaugeTransactions. Status consumption, dance state, chance gauge gain and status-conditioned gauge gain.</summary>
    private void DancerUse(ActorState actor, AbilityDefinition ability)
    {
        if (!DancerData(ability, out var d)) return;
        if (d.TryGetProperty("consumesAnyStatus", out var consumes) && consumes.ValueKind == JsonValueKind.Array)
            foreach (var s in consumes.EnumerateArray())
                if (s.ValueKind == JsonValueKind.String && ActiveStatus(actor, s.GetString()!) is { } active) { actor.Statuses.Remove(active.Id); break; }
        if (d.TryGetProperty("danceStart", out var start) && start.ValueKind == JsonValueKind.Object)
        {
            Dances.AddOrUpdate(actor, new(PropText(start, "kind"), PropText(start, "status"), (int)Prop(start, "maxSteps"), 0));
            actor.SetGauge("dance_steps", 0);
        }
        else if (d.TryGetProperty("danceStep", out _) && ActiveDance(actor) is { } run)
        {
            Dances.AddOrUpdate(actor, run with { Steps = run.Steps + 1 });
            actor.SetGauge("dance_steps", run.Steps + 1);
        }
        else if (d.TryGetProperty("danceFinish", out _) && ActiveDance(actor) is { } ending)
        {
            Dances.Remove(actor);
            actor.Statuses.Remove(ending.StatusKey);
            actor.SetGauge("dance_steps", 0);
        }
        if (d.TryGetProperty("gaugeChance", out var chances) && chances.ValueKind == JsonValueKind.Array)
            foreach (var c in chances.EnumerateArray())
                if (actor.PermanentLevel >= Prop(c, "fromLevel", 1) && (Prop(c, "chance", 1) >= 1 || Roll(actor, Prop(c, "chance", 1))))
                    AddGauge(actor, PropText(c, "gauge"), (int)Prop(c, "amount", 1));
        if (d.TryGetProperty("gaugeWithStatus", out var gain) && gain.ValueKind == JsonValueKind.Object && ActiveStatus(actor, PropText(gain, "status")) is not null)
        {
            var amount = Prop(gain, "amount");
            if (gain.TryGetProperty("amountFromLevel", out var table) && table.ValueKind == JsonValueKind.Object)
            {
                var best = -1;
                foreach (var p in table.EnumerateObject())
                    if (int.TryParse(p.Name, out var level) && level <= actor.PermanentLevel && level > best && p.Value.ValueKind == JsonValueKind.Number)
                    { best = level; amount = p.Value.GetDouble(); }
            }
            AddGauge(actor, PropText(gain, "gauge"), (int)amount);
        }
    }

    /// <summary>Hook: Kit.cs FinishUtility before the "utility-used" event. A GCD utility (dance start, step) starts the shared recast.</summary>
    private void DancerStartGcd(ActorState actor, AbilityDefinition ability)
    {
        if (!DancerGcdAction(ability)) return;
        actor.SharedRecastStartedAt = Tick;
        actor.NextCastAt = Tick + GcdTicks(actor, ability);
    }

    /// <summary>Hook: Casting.cs UseUtility (else-if before the generic data utilities). 前衝步: the client moves the dancer; only the charge is spent here.</summary>
    private CombatCommandResult? DancerUtility(ActorState actor, AbilityDefinition ability)
    {
        if (!DancerData(ability, out var d)) return null;
        if (PropText(d, "utility") == "dash") return OptionalDash(actor, ability, 10, null);
        return FlagOf(d, "gcdUtility") ? new(true, "accepted") : null;   // dance starts/steps: the effect is the state machine in DancerUse
    }
}
