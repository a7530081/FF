using static Reimagined.Runs.CastrumPhaseRules;

namespace Reimagined.Runs;

/// <summary>
/// Offline adapter for the existing 5060 trial only. Inputs must be
/// obtained from the server simulator, never from a client, scene result or CFC.
/// No encounter is registered and no actor IDs, timings or live HP are inferred.
/// </summary>
public sealed class BattleStageReceipt
{
    public readonly record struct Actor(uint Entity, uint Generation);
    public sealed record Actors(Actor Director, Actor Boss, Actor A, Actor B, Actor C, Actor D)
    {
        internal bool Distinct()
        {
            Actor[] all = [Director, Boss, A, B, C, D];
            return all.All(a => a.Entity != 0 && a.Generation != 0) &&
                all.DistinctBy(a => a.Entity).Count() == all.Length;
        }

        internal Slot At(Actor actor) => actor == A ? Slot.CenturionA : actor == B ? Slot.CenturionB :
            actor == C ? Slot.CenturionC : actor == D ? Slot.Tribune : Slot.None;
    }

    // The simulator owns exactly one ticket per encounter. Starting another
    // collector on the same ticket, including after a failure, is forbidden.
    public sealed class Ticket(int from, int marker, int placement, Actors actors)
    {
        int claimed;
        public Guid Id { get; } = Guid.NewGuid();
        internal Actors Roster { get; } = actors;
        internal bool Valid => from == 140 && marker == 2002252 && placement == 4301817 && Roster?.Distinct() == true;
        internal bool Claim() => Interlocked.CompareExchange(ref claimed, 1, 0) == 0;
    }

    public sealed record Snapshot(Ticket Ticket, string Owner, string Character, int Arena, int Content, bool? Alive);
    public enum Kind { Unknown, Health, TransitionStarted, TransitionConfirmed, EndConfirmed, Death, Timeout, Abandon }
    public sealed record Fact(Guid TicketId, long Serial, Actor Sender, Kind Kind, int Before = 0, int After = 0);
    public enum Status { Rejected, Accepted, Duplicate, Failed, Ready }

    readonly object sync = new();
    readonly RunService service;
    readonly Func<Snapshot?> inspect;
    readonly Snapshot original;
    readonly Operation op;
    readonly CastrumPhaseRules phases;
    readonly List<Observation> trace = [];
    Fact? last;
    bool closed;
    bool inspecting;

    BattleStageReceipt(RunService service, Func<Snapshot?> inspect, Snapshot snapshot, Operation op)
    {
        this.service = service;
        this.inspect = inspect;
        this.original = snapshot;
        this.op = op;
        phases = new(op.Id, 100); // Same normalized units as ReplayCastrum5060.
    }

    // The marker has an explicit negative branch before its positive branch
    // in the local IsAcceptEvent hook. A missing counter means zero in QuestProgress.
    public static bool CanEngage5060(QuestProgress? progress) =>
        progress is { Seq: 3, Counters: { } counters } && counters.GetValueOrDefault("UI8AL") == 0;

    internal const string OperationPrefix = "stage-5060-";
    internal static string OperationId(Guid id) => $"{OperationPrefix}{id:N}";

    public static BattleStageReceipt? Begin5060(RunService? service, Func<Snapshot?>? inspect, bool enabled = false)
    {
        if (!enabled || service is null || inspect?.Invoke() is not
            { Ticket: { Valid: true }, Arena: 1049, Content: 5060, Alive: true } s ||
            string.IsNullOrWhiteSpace(s.Owner) || string.IsNullOrWhiteSpace(s.Character)) return null;
        var op = new Operation(OperationId(s.Ticket.Id), s.Owner, s.Character);
        return service.Claim5060(op, s.Ticket) ? new(service, inspect, s, op) : null;
    }

    Status Fail()
    {
        closed = true;
        return Status.Failed;
    }

    // The monitor permits same-thread callbacks. Never recursively sample the
    // simulator or continue the outer operation after a nested interruption.
    bool InspectOrClose()
    {
        inspecting = true;
        bool valid = false;
        try
        {
            valid = inspect() == original && !closed;
            return valid;
        }
        finally
        {
            inspecting = false;
            if (!valid) closed = true;
        }
    }

    public Status Observe(Fact? fact)
    {
        lock (sync)
        {
            if (closed) return Status.Rejected;
            if (!inspecting && !InspectOrClose()) return Status.Failed;
            if (fact is null) return Fail();
            if (fact.TicketId != original.Ticket.Id) return Status.Rejected;
            if (fact == last) return Status.Duplicate;
            // A conflicting duplicate, missing fact or malformed current-ticket
            // record invalidates the entire attempt, never just that record.
            // Only foreign records and exact resends can be ignored while sampling.
            if (inspecting || fact.Serial != trace.Count + 1L || phases.Phase == Stage.Cleared) return Fail();
            var actors = original.Ticket.Roster;
            var add = Slot.None;
            var damage = 0;
            Signal signal;
            if (fact.Kind == Kind.Health)
            {
                if (fact.Before <= 0 || fact.After < 0 || fact.Before <= fact.After) return Fail();
                if (fact.Sender == actors.Boss)
                {
                    if (fact.Before != phases.Hp || (phases.Phase == Stage.Empowered && fact.After == 0)) return Fail();
                    damage = fact.Before - fact.After;
                    switch (phases.Phase)
                    {
                        case Stage.Opening: signal = Signal.OpeningHit; break;
                        case Stage.Empowered: signal = Signal.EmpoweredHit; break;
                        case Stage.Bound: signal = Signal.BoundHit; break;
                        default: return Fail();
                    }
                }
                else
                {
                    // Only actual positive-to-zero add deaths enter the ledger.
                    add = actors.At(fact.Sender);
                    if (add == Slot.None || fact.After != 0) return Fail();
                    signal = Signal.AddDown;
                }
            }
            else
            {
                if (fact.Sender != actors.Director || fact.Before != 0 || fact.After != 0) return Fail();
                switch (fact.Kind)
                {
                    case Kind.TransitionStarted: signal = Signal.TransitionStarted; break;
                    case Kind.TransitionConfirmed: signal = Signal.TransitionConfirmed; break;
                    case Kind.EndConfirmed: signal = Signal.EndConfirmed; break;
                    case Kind.Death: signal = Signal.Death; break;
                    case Kind.Timeout: signal = Signal.Timeout; break;
                    case Kind.Abandon: signal = Signal.Abandon; break;
                    default: return Fail();
                }
            }

            var result = phases.Apply(op.Id, original.Content, fact.Serial, signal, damage, add);
            if (result is Outcome.Rejected or Outcome.Lost) return Fail();
            trace.Add(new(op.Id, original.Content, fact.Serial, signal, damage, add));
            last = fact;
            return result == Outcome.Won ? Status.Ready : Status.Accepted;
        }
    }

    // Consume once. No separate reward/quest bypass. The existing replay
    // rechecks all phases and the active quest inside its own transaction.
    // The simulator owns the live snapshot. The store owns the current attempt,
    // which is checked inside the same write that advances the trial.
    public QuestOutcome? Replay()
    {
        lock (sync)
        {
            if (closed || inspecting || !InspectOrClose()) return null;
            if (phases.Phase != Stage.Cleared) return null;
            closed = true;
            return service.SettleCastrum5060(op, trace, original.Ticket.Id);
        }
    }
}

public sealed partial class RunService
{
    // Only an eligible isolated run can claim a ticket. A retry explicitly
    // supersedes the previous generation, including when its collector failed.
    // Abandon drops this exact QuestProgress and a fresh acceptance starts empty.
    internal bool Claim5060(Operation op, BattleStageReceipt.Ticket ticket) =>
        store.UpdateUntracked(op.CharacterId, state =>
        {
            if (!ticket.Valid || op.Id != BattleStageReceipt.OperationId(ticket.Id) ||
                Eligible5060(state, op) is not { } progress || !ticket.Claim()) return false;
            progress.Trial5060Attempt = ticket.Id;
            return true;
        });

    private QuestProgress? Eligible5060(SaveState state, Operation op)
    {
        if (questRules?.Catalog.Find(70057) is not
            { IsTrial: true, Level: 49, Previous: [66058], QuestBattleIds: [5060], InstanceCfcIds: [],
              IssuerNpc: 1006690, ReceiverNpc: 1006578, IssuerTerritory: 212, ReceiverTerritory: 140 } q ||
            !q.Steps.Select(s => s.Seq).SequenceEqual([0, 1, 2, 3, 4, 255]) ||
            q.Step(0) is not { Type: "accept", TargetNpcs: [1006690] } ||
            q.Step(1) is not { Type: "talk", TargetNpcs: [1006578] } ||
            q.Step(2) is not { Type: "talk", TargetNpcs: [1006633] } ||
            q.Step(3) is not { Type: "quest-battle", QuestBattleId: 5060, TargetEobjs: [2002252] } entry ||
            !entry.TargetEobjPlacements.SetEquals([(2002252, 4301817)]) ||
            q.Step(4) is not { Type: "enter-area", ArrivalTerritory: 140 } ||
            q.Step(255) is not { Type: "report", TargetNpcs: [1006578] }) return null;

        return state.Careers.TryGetValue(op.CharacterId, out var c) && c.OwnerId == op.OwnerId &&
            c.ActiveRunId is null && Level(c, c.SelectedJobId) >= q.Level &&
            c.ClientQuests is { } log && log.Completed.Contains(66058) && !log.Completed.Contains(q.Id) &&
            log.Active.TryGetValue(q.Id, out var p) && BattleStageReceipt.CanEngage5060(p) ? p : null;
    }
}
