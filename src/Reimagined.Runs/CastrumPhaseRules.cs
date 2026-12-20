namespace Reimagined.Runs;

// 70057 offline candidate only. InstanceContent 5060 (not CFC 865) is the
// result key. Phase order follows owner recollection. Local reinforcement
// slots, HP scaling and confirmation boundaries are test conventions, not
// observed client identifiers, cutscene numbers, timings or input prompts.
public sealed class CastrumPhaseRules
{
    public enum Stage { Opening, Reinforcements, Empowered, AwaitTransition, Bound, AwaitEnd, Failed, Cleared }
    public enum Signal
    {
        OpeningHit, AddDown, EmpoweredHit, TransitionStarted, TransitionConfirmed, BoundHit,
        EndConfirmed, Death, Timeout, Abandon
    }
    public enum Slot { None, CenturionA, CenturionB, CenturionC, Tribune }
    public enum Outcome { Rejected, Accepted, Lost, Won }

    readonly string run;
    readonly int full;
    long last;
    int defeated;
    public Stage Phase { get; private set; } = Stage.Opening;
    public int Hp { get; private set; }

    public CastrumPhaseRules(string runId, int fullHp)
    {
        if (string.IsNullOrWhiteSpace(runId) || fullHp < 2)
            throw new System.ArgumentException("Invalid run or HP scale");
        run = runId;
        full = Hp = fullHp;
    }

    // Caller supplies an ordered, run-scoped event stream. EndConfirmed
    // samples survival again, even if no separate death signal arrived.
    public Outcome Apply(string runId, int content, long serial, Signal signal,
        int damage = 0, Slot add = Slot.None, bool alive = true)
    {
        if (runId != run || content != 5060 || serial <= last ||
            Phase is Stage.Failed or Stage.Cleared) return Outcome.Rejected;
        last = serial;
        if (!alive || signal is Signal.Death or Signal.Timeout or Signal.Abandon)
        {
            Phase = Stage.Failed;
            return Outcome.Lost;
        }
        if (signal is Signal.OpeningHit or Signal.EmpoweredHit or Signal.BoundHit)
        {
            if (damage <= 0 || add != Slot.None ||
                (signal, Phase) is not ((Signal.OpeningHit, Stage.Opening) or
                    (Signal.EmpoweredHit, Stage.Empowered) or (Signal.BoundHit, Stage.Bound)))
                return Outcome.Rejected;
            // Reserve the last point until the bound phase. No inferred HP trigger.
            Hp = System.Math.Max(Phase == Stage.Empowered ? 1 : 0, Hp - damage);
            if (Hp == 0) Phase = Phase == Stage.Opening ? Stage.Reinforcements : Stage.AwaitEnd;
            return Outcome.Accepted;
        }
        if (damage != 0) return Outcome.Rejected;
        if (signal == Signal.AddDown && Phase == Stage.Reinforcements &&
            (int)add >= 1 && (int)add <= 4)
        {
            int bit = 1 << ((int)add - 1);
            if ((defeated & bit) != 0) return Outcome.Rejected;
            defeated |= bit;
            if (defeated == 15)
            {
                Hp = full;
                Phase = Stage.Empowered;
            }
            return Outcome.Accepted;
        }
        if (add != Slot.None) return Outcome.Rejected;
        if (signal == Signal.TransitionStarted && Phase == Stage.Empowered && Hp < full)
        {
            Phase = Stage.AwaitTransition;
            return Outcome.Accepted;
        }
        if (signal == Signal.TransitionConfirmed && Phase == Stage.AwaitTransition)
        {
            Phase = Stage.Bound;
            return Outcome.Accepted;
        }
        if (signal == Signal.EndConfirmed && Phase == Stage.AwaitEnd)
        {
            Phase = Stage.Cleared;
            return Outcome.Won;
        }
        return Outcome.Rejected;
    }

    public sealed record Observation(string Attempt, int Content, long Serial, Signal Event,
        int Damage = 0, Slot Add = Slot.None, bool Alive = true);
}

public sealed partial class RunService
{
    // Isolated replay only. There is no front command, spawn model or live battle registration.
    public QuestOutcome ReplayCastrum5060(Operation op, IReadOnlyList<CastrumPhaseRules.Observation> observations)
    {
        try { return ReplayCastrumCore(op, observations, null); }
        catch (StaleCastrumReceipt) { return Refuse("replay-5060", 70057, "stage-receipt-required"); }
    }

    // Abort the transaction before Commit can create a receipt or increment
    // the revision. A normal denied outcome would still commit both.
    private sealed class StaleCastrumReceipt : Exception { }

    internal QuestOutcome? SettleCastrum5060(Operation op,
        IReadOnlyList<CastrumPhaseRules.Observation> observations, Guid attempt)
    {
        try { return ReplayCastrumCore(op, observations, attempt); }
        catch (StaleCastrumReceipt) { return null; }
    }

    private QuestOutcome ReplayCastrumCore(Operation op,
        IReadOnlyList<CastrumPhaseRules.Observation> observations, Guid? expectedAttempt)
    {
        var events = observations.ToArray();
        return store.Mutate(op, new { kind = "replay-5060", op.CharacterId, events }, state =>
        {
            // A snapshot, another quest, or another character may change the save
            // revision. Compare the server ticket on this character's live quest
            // while the store still holds its lock, before recording any receipt.
            if (expectedAttempt is Guid id5060 && (id5060 == Guid.Empty ||
                op.Id != BattleStageReceipt.OperationId(id5060) ||
                Eligible5060(state, op)?.Trial5060Attempt != id5060))
                throw new StaleCastrumReceipt();
            const int id = 70057;
            QuestOutcome Deny(string reason) => Refuse("replay-5060", id, reason);
            var log = LogOf(Own(state, op));
            // Mutate has already served any committed retry. A new batch cannot
            // claim a collector key or replace a live or interrupted attempt.
            if (expectedAttempt is null &&
                (op.Id.StartsWith(BattleStageReceipt.OperationPrefix, StringComparison.Ordinal) ||
                 log.Active.TryGetValue(id, out var claimed) && claimed.Trial5060Attempt != Guid.Empty))
                throw new StaleCastrumReceipt();
            if (QRules().Catalog.Find(id) is not { IsTrial:true, Previous:[66058], QuestBattleIds:[5060] } q ||
                !log.Active.TryGetValue(id, out var p) || p.Seq != 3 ||
                q.Step(3) is not { Type:"quest-battle", QuestBattleId:5060 } step ||
                !step.TargetEobjPlacements.Contains((2002252,4301817)) || q.NextSeq(3) != 4 ||
                q.Step(4) is not { Type:"enter-area", ArrivalTerritory:140 } || q.NextSeq(4) != 255)
                return Deny("wrong-stage");

            var replay = new CastrumPhaseRules(op.Id, 100);
            for (int i = 0; i < events.Length; i++)
            {
                var e = events[i];
                if (e is null || e.Serial != i + 1L) return Deny("invalid-sequence");
                var outcome = replay.Apply(e.Attempt, e.Content, e.Serial, e.Event, e.Damage, e.Add, e.Alive);
                if (outcome == CastrumPhaseRules.Outcome.Lost) return Deny("battle-lost");
                if (outcome == CastrumPhaseRules.Outcome.Rejected) return Deny("invalid-observation");
                if (outcome != CastrumPhaseRules.Outcome.Won) continue;
                if (i != events.Length - 1) return Deny("events-after-end");
                QuestRules.Advance(q,p);
                var entry = QuestRules.View(id,p);
                return new QuestOutcome("replay-5060",id,true,null,entry,false,false,null,[],entry.Slot);
            }
            return Deny("unfinished");
        });
    }
}
