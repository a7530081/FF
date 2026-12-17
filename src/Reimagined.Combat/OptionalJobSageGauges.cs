// Adapted from work/e27/lanes/kit-SGE/kit-sge.patch, SageGauges.cs.
// Keep a single owner for the engine's single effective barrier. An expired,
// overwritten or weaker overlapping shield cannot award a second break.
using System.Runtime.CompilerServices;
using System.Text.Json;

namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    private sealed record SageShield(ActorState Caster, KitStatus Status);
    private static readonly ConditionalWeakTable<ActorState, SageShield> SageShields = new();

    private bool OptionalSage() => Reimagined.Runs.OptionalJobCatalog.Source(catalog, "SGE")?.Selection == "SGE-B";

    private void TrackSageShield(ActorState caster, ActorState recipient, KitStatus status)
    {
        SageShields.Remove(recipient);
        if (caster.JobId == "SGE" && status.Definition.TryGetProperty("breakGaugeGain", out var gain) && gain.ValueKind == JsonValueKind.Object)
            SageShields.Add(recipient, new(caster, status));
    }

    private void SageShieldBroken(ActorState recipient)
    {
        if (!SageShields.TryGetValue(recipient, out var shield)) return;
        SageShields.Remove(recipient);
        var status = shield.Status;
        if (status.ExpiresAt <= Tick || !ReferenceEquals(recipient.Statuses.GetValueOrDefault(status.Id), status)) return;
        recipient.Statuses.Remove(status.Id);
        var selfOnly = FlagOf(status.Definition, "breakGaugeSelfOnly");
        if (selfOnly && status.SourceId != recipient.Id) return;
        if (!actors.TryGetValue(status.SourceId, out var source) || !ReferenceEquals(source, shield.Caster) || source.Health <= 0) return;
        foreach (var entry in status.Definition.GetProperty("breakGaugeGain").EnumerateObject())
        {
            if (entry.Value.ValueKind != JsonValueKind.Number) continue;
            var before = source.Gauge(entry.Name);
            AddGauge(source, entry.Name, (int)entry.Value.GetDouble());
            if (source.Gauge(entry.Name) > before)
                Emit("resource-gained", source.Id, recipient.Id, status.AbilityId, source.Gauge(entry.Name) - before, 0, null, entry.Name);
        }
    }
}
