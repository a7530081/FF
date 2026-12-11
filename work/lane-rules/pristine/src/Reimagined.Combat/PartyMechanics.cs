namespace Reimagined.Combat;

// All times are encounter-relative 60 Hz ticks. Party slots select identities at warning start.
public sealed record PartyMechanicWave(long StartsAtTick, int DurationTicks, IReadOnlyList<PartyObligation> Obligations);
public sealed record PartyObligation(string Id, string Kind, double Radius, int MinCount, int MaxCount,
    CombatPoint? Origin = null, int? AnchorSlot = null, IReadOnlyList<int>? FrozenExcludedSlots = null,
    IReadOnlyList<string>? Roles = null, IReadOnlyList<int>? ExcludedStatusIds = null,
    int SharedDamage = 0, int FailurePartyDamage = 0);
public sealed record PartyMechanicSnapshot(string Id, string Kind, CombatPoint? Origin, double Radius, int MinCount,
    int MaxCount, string? AnchorActorId, string[] AssignedActorIds, string[] ExcludedActorIds, string PlanStatus,
    long StartedAt, long ResolvesAt);

public sealed partial class CombatWorld
{
    private sealed class Obligation(PartyObligation spec, long starts, long ends, string? anchor, HashSet<string> excluded)
    {
        public readonly PartyObligation Spec = spec;
        public readonly string Instance = $"party:{starts}:{spec.Id}";
        public readonly long StartsAt = starts, ResolvesAt = ends;
        public readonly string? Anchor = anchor;
        public readonly HashSet<string> FrozenExclusions = excluded;
        public HashSet<string> Assigned = new(StringComparer.Ordinal);
        public string PlanStatus = "infeasible";
    }

    private readonly Queue<PartyMechanicWave> pendingWaves = new();
    private readonly List<Obligation> activeObligations = [];
    private long partyEncounterStart;
    private bool hasPartyMechanics;

    private void ResetPartyMechanics(EncounterDefinition encounter)
    {
        var waves = (encounter.PartyMechanicWaves ?? []).OrderBy(w=>w.StartsAtTick).ToArray();
        var ids = new HashSet<string>(StringComparer.Ordinal);
        long previousEnd = 0;
        foreach (var wave in waves)
        {
            if (wave.StartsAtTick <= previousEnd || wave.StartsAtTick > 360000 || wave.DurationTicks is < 1 or > 36000 ||
                wave.Obligations == null || wave.Obligations.Count is < 1 or > 8 || wave.Obligations.Sum(o=>o.MinCount) > 8)
                throw new ArgumentException("Invalid or overlapping party mechanic wave; put simultaneous obligations in one wave.");
            previousEnd = wave.StartsAtTick + wave.DurationTicks;
            foreach (var o in wave.Obligations)
            {
                if (string.IsNullOrWhiteSpace(o.Id) || !ids.Add(o.Id) || !FiniteRange(o.Radius,.05,100) ||
                    o.MinCount < 1 || o.MaxCount < o.MinCount || o.MaxCount > 8 || o.SharedDamage < 0 || o.FailurePartyDamage < 0 ||
                    (o.Kind switch { "tower" => o.Origin is not {} p || !geometry.CanStand(p) || o.AnchorSlot != null,
                        "stack" => o.Origin != null || o.AnchorSlot is null or < 0 or > 7, _ => true }) ||
                    (o.FrozenExcludedSlots ?? []).Any(i=>i is < 0 or > 7) ||
                    (o.ExcludedStatusIds ?? []).Any(i=>i<=0) || (o.Roles ?? []).Any(role=>role is not ("tank" or "healer" or "damage")))
                    throw new ArgumentException($"Invalid party obligation {o.Id}.");
            }
        }
        pendingWaves.Clear();
        activeObligations.Clear();
        foreach (var wave in waves) pendingWaves.Enqueue(wave);
        partyEncounterStart = Tick;
        hasPartyMechanics = waves.Length > 0;
    }

    private CombatPoint? CircleCenter(Obligation o) => o.Anchor == null ? o.Spec.Origin :
        actors.GetValueOrDefault(o.Anchor) is {Health:>0} anchor ? anchor.Position : null;

    private bool Eligible(Obligation o, ActorState a) => a.Health > 0 && !o.FrozenExclusions.Contains(a.Id) &&
        (o.Spec.Roles is not { Count:>0 } roles || roles.Contains(catalog.Job(a.JobId).PartyRole)) &&
        (o.Spec.ExcludedStatusIds is not {Count:>0} excluded || !ActorStatuses(a).Any(s=>
            s.ExpiresAt > Tick && s.SourceStatusId is {} id && excluded.Contains(id)));

    private bool Inside(Obligation o, ActorState a) =>
        CircleCenter(o) is {} p && a.Position.Distance(p) <= o.Spec.Radius + 1e-8;

    private void UpdatePartyAssignments()
    {
        var started = false;
        if (pendingWaves.TryPeek(out var wave) && Tick >= partyEncounterStart + wave.StartsAtTick)
        {
            pendingWaves.Dequeue();
            foreach (var o in wave.Obligations)
            {
                var anchor = actors.Values.FirstOrDefault(a=>a.PartySlot==o.AnchorSlot)?.Id;
                var excluded = actors.Values.Where(a=>o.FrozenExcludedSlots?.Contains(a.PartySlot)==true)
                    .Select(a=>a.Id).ToHashSet(StringComparer.Ordinal);
                var active = new Obligation(o,Tick,Tick+wave.DurationTicks,anchor,excluded);
                activeObligations.Add(active);
                Emit("party-mechanic-started","world",anchor,o.Id,0,0,active.Instance,o.Kind,resolvesAt:active.ResolvesAt);
            }
            started = true;
        }
        if (activeObligations.Count == 0 || (!started && (Tick-activeObligations[0].StartsAt)%6 != 0)) return;

        // A human standing in a circle may contribute to this plan. Only NPCs receive movement.
        var fixedIds = new HashSet<string>(StringComparer.Ordinal);
        var next = activeObligations.ToDictionary(o=>o,o=>new HashSet<string>(StringComparer.Ordinal));
        foreach (var a in actors.Values)
        {
            var anchor = activeObligations.FirstOrDefault(o=>o.Anchor==a.Id && Eligible(o,a));
            var choices = activeObligations.Where(o=>Eligible(o,a) && Inside(o,a)).ToArray();
            var current = anchor ?? (!a.AutoPilot && choices.Length==1 ? choices[0] : null);
            if (current == null) continue;
            next[current].Add(a.Id);
            fixedIds.Add(a.Id);
        }

        // A maximum bipartite matching supports role-restricted towers without using anyone twice.
        var slots = activeObligations.SelectMany(o=>Enumerable.Repeat(o,Math.Max(0,o.Spec.MinCount-next[o].Count))).ToArray();
        var candidates = slots.Select(o=>actors.Values.Where(a=>a.AutoPilot && !fixedIds.Contains(a.Id) &&
                Eligible(o,a) && ReachableByDeadline(o,a))
            .OrderByDescending(a=>o.Assigned.Contains(a.Id)).ThenBy(a=>a.Position.Distance(CircleCenter(o)!.Value))
            .ThenBy(a=>a.PartySlot).Select(a=>a.Id).ToArray()).ToArray();
        var actorSlots = new Dictionary<string,int>(StringComparer.Ordinal);
        bool Fill(int slot, HashSet<string> visited)
        {
            foreach (var id in candidates[slot])
            {
                if (!visited.Add(id)) continue;
                if (actorSlots.TryGetValue(id,out var previous) && !Fill(previous,visited)) continue;
                actorSlots[id] = slot;
                return true;
            }
            return false;
        }
        foreach (var slot in Enumerable.Range(0,slots.Length).OrderBy(i=>candidates[i].Length))
            Fill(slot,new(StringComparer.Ordinal));
        foreach (var (id,slot) in actorSlots) next[slots[slot]].Add(id);
        foreach (var o in activeObligations)
        {
            o.Assigned = next[o];
            o.PlanStatus = CircleCenter(o) != null && o.Assigned.Count >= o.Spec.MinCount &&
                o.Assigned.Count <= o.Spec.MaxCount ? "assigned" : "infeasible";
        }
    }

    private bool ReachableByDeadline(Obligation o, ActorState a)
    {
        if (CircleCenter(o) is not {} center) return false;
        var distance = a.Position.Distance(center);
        if (distance <= o.Spec.Radius) return true;
        var travelBudget = (o.ResolvesAt-Tick+1) * 4.5 * MovementMultiplier(a) / TicksPerSecond;
        if (distance-o.Spec.Radius > travelBudget || !geometry.HasLineOfSight(a.Position,center)) return false;
        var direction = Direction(a.Position,center);
        for (var step=.5; step < distance-o.Spec.Radius*.75; step+=.5)
            if (!geometry.CanStand(new(a.Position.X+direction.X*step,a.Position.Z+direction.Z*step,a.Position.Y))) return false;
        return true;
    }

    private bool FollowPartyAssignment(ActorState a)
    {
        if (activeObligations.Count == 0) return false;
        var task = activeObligations.FirstOrDefault(o=>o.Assigned.Contains(a.Id) && Eligible(o,a));
        if (task != null && CircleCenter(task) is {} center)
        {
            a.MoveInput = a.Position.Distance(center) > task.Spec.Radius * .75 ? SteerDirection(a.Nav,a.Id,a.Position,center) : default;
            return true;
        }
        var unwanted = activeObligations.FirstOrDefault(o=>Inside(o,a));
        if (unwanted == null) return false;
        a.MoveInput = Direction(CircleCenter(unwanted)!.Value,a.Position);
        return true;
    }

    private void ResolvePartyMechanics()
    {
        if (activeObligations.Count == 0 || activeObligations[0].ResolvesAt > Tick) return;
        // Freeze every simultaneous result before the first damage packet can change another circle.
        var present = activeObligations.ToDictionary(o=>o,o=>actors.Values.Where(a=>Eligible(o,a) && Inside(o,a)).ToArray());
        var multiple = present.Values.SelectMany(list=>list).GroupBy(a=>a.Id).Where(g=>g.Count()>1)
            .Select(g=>g.Key).ToHashSet(StringComparer.Ordinal);
        foreach (var (o,inside) in present)
        {
            var participants = inside.Where(a=>!multiple.Contains(a.Id)).ToArray();
            var count = participants.Length;
            var outcome = o.Spec.Kind=="stack" && !present[o].Any(a=>a.Id==o.Anchor) ? "anchor-unavailable" :
                inside.Length!=count ? "overlap" : count<o.Spec.MinCount ? "underfilled" :
                count>o.Spec.MaxCount ? "overfilled" : "success";
            Emit("party-mechanic-resolved","world",o.Anchor,o.Spec.Id,count,0,o.Instance,outcome);
            foreach (var a in participants)
                Emit("party-mechanic-participant","world",a.Id,o.Spec.Id,1,0,o.Instance);
            if (count>0 && o.Spec.SharedDamage>0)
            {
                var share = (int)Math.Ceiling(o.Spec.SharedDamage/(double)count);
                foreach (var a in participants) HurtActor(a,"world",o.Spec.Id,share,o.Instance,"party-mechanic-hit");
            }
            if (outcome!="success" && o.Spec.FailurePartyDamage>0)
                foreach (var a in actors.Values) HurtActor(a,"world",o.Spec.Id,o.Spec.FailurePartyDamage,o.Instance,"party-mechanic-failure-hit");
        }
        activeObligations.Clear();
    }

    private IReadOnlyList<PartyMechanicSnapshot> PartyMechanicSnapshots() => activeObligations.Select(o=>
        new PartyMechanicSnapshot(o.Spec.Id,o.Spec.Kind,CircleCenter(o),o.Spec.Radius,o.Spec.MinCount,o.Spec.MaxCount,
            o.Anchor,o.Assigned.Order(StringComparer.Ordinal).ToArray(),
            o.FrozenExclusions.Concat(actors.Values.Where(a=>!Eligible(o,a)).Select(a=>a.Id)).Distinct().Order(StringComparer.Ordinal).ToArray(),
            o.PlanStatus,o.StartsAt,o.ResolvesAt)).ToArray();
}
