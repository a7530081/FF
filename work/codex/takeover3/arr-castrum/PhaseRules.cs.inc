// 70057 offline candidate only. InstanceContent 5060 (not CFC 865) is the
// result key. Phase order follows owner recollection. Local reinforcement
// slots, HP scaling and confirmation boundaries are test conventions, not
// observed client identifiers, cutscene numbers, timings or input prompts.
internal sealed class CastrumPhaseRules
{
    internal enum Stage { Opening, Reinforcements, Empowered, AwaitTransition, Bound, AwaitEnd, Failed, Cleared }
    internal enum Signal
    {
        OpeningHit, AddDown, EmpoweredHit, TransitionStarted, TransitionConfirmed, BoundHit,
        EndConfirmed, Death, Timeout, Abandon
    }
    internal enum Slot { None, CenturionA, CenturionB, CenturionC, Tribune }
    internal enum Outcome { Rejected, Accepted, Lost, Won }

    readonly string run;
    readonly int full;
    long last;
    int defeated;
    internal Stage Phase { get; private set; } = Stage.Opening;
    internal int Hp { get; private set; }

    internal CastrumPhaseRules(string runId, int fullHp)
    {
        if (string.IsNullOrWhiteSpace(runId) || fullHp < 2)
            throw new System.ArgumentException("Invalid run or HP scale");
        run = runId;
        full = Hp = fullHp;
    }

    // Caller supplies an ordered, run-scoped event stream. EndConfirmed
    // samples survival again, even if no separate death signal arrived.
    internal Outcome Apply(string runId, int content, long serial, Signal signal,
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

    static void Require(bool ok, string why)
    {
        if (!ok) throw new System.InvalidOperationException("70057 offline: " + why);
    }

    internal static bool Replay(string runId, bool survive) =>
        Exercise(runId, survive, new[] { Slot.CenturionA, Slot.CenturionB, Slot.CenturionC, Slot.Tribune });

    static bool Exercise(string id, bool survive, Slot[] order, Stage? interrupt = null,
        Signal failure = Signal.Death)
    {
        var r = new CastrumPhaseRules(id, 100);
        long n = 0;
        Outcome Send(Signal kind, int damage = 0, Slot add = Slot.None) =>
            r.Apply(id, 5060, ++n, kind, damage, add);
        bool Stop(Stage stage)
        {
            Require(r.Phase == stage, stage.ToString());
            Require(r.Apply(id + "-other", 5060, n + 1, Signal.Death) == Outcome.Rejected &&
                r.Apply(id, 865, n + 1, Signal.Death) == Outcome.Rejected, "wrong instance");
            if (stage != Stage.AwaitEnd)
                Require(Send(Signal.EndConfirmed) == Outcome.Rejected, "premature clear");
            if (interrupt != stage) return false;
            Require(Send(failure) == Outcome.Lost && r.Phase == Stage.Failed &&
                Send(Signal.EndConfirmed) == Outcome.Rejected, "failure is terminal");
            return true;
        }
        if (Stop(Stage.Opening)) return false;
        Require(Send(Signal.OpeningHit, 40) == Outcome.Accepted &&
            r.Apply(id, 5060, n, Signal.OpeningHit, 40) == Outcome.Rejected && r.Hp == 60 &&
            Send(Signal.OpeningHit, 60) == Outcome.Accepted, "opening HP");
        if (Stop(Stage.Reinforcements)) return false;
        Require(Send(Signal.AddDown, add: (Slot)5) == Outcome.Rejected, "unknown slot");
        foreach (var slot in order)
        {
            Require(r.Hp == 0 && Send(Signal.EmpoweredHit, 1) == Outcome.Rejected &&
                Send(Signal.AddDown, add: slot) == Outcome.Accepted &&
                Send(Signal.AddDown, add: slot) == Outcome.Rejected, "one credit per reinforcement");
        }
        if (Stop(Stage.Empowered)) return false;
        Require(r.Hp == 100 && Send(Signal.OpeningHit, 100) == Outcome.Rejected &&
            Send(Signal.BoundHit, 100) == Outcome.Rejected &&
            Send(Signal.EmpoweredHit, 75) == Outcome.Accepted && r.Hp == 25 &&
            Send(Signal.TransitionStarted) == Outcome.Accepted, "reset and empower");
        if (Stop(Stage.AwaitTransition)) return false;
        Require(Send(Signal.BoundHit, 25) == Outcome.Rejected &&
            Send(Signal.EmpoweredHit, 25) == Outcome.Rejected && r.Hp == 25 &&
            Send(Signal.TransitionConfirmed) == Outcome.Accepted, "transition");
        if (Stop(Stage.Bound)) return false;
        Require(Send(Signal.TransitionConfirmed) == Outcome.Rejected &&
            Send(Signal.BoundHit, 0) == Outcome.Rejected &&
            Send(Signal.BoundHit, 24) == Outcome.Accepted && r.Hp == 1 &&
            Send(Signal.EndConfirmed) == Outcome.Rejected &&
            Send(Signal.BoundHit, 1) == Outcome.Accepted && r.Hp == 0, "bound damage");
        if (Stop(Stage.AwaitEnd)) return false;
        Require(!interrupt.HasValue, "missed interruption point");
        var outcome = r.Apply(id, 5060, ++n, Signal.EndConfirmed, alive: survive);
        Require(outcome == (survive ? Outcome.Won : Outcome.Lost) &&
            Send(Signal.EndConfirmed) == Outcome.Rejected && Send(Signal.Death) == Outcome.Rejected,
            "unique survival receipt");
        return outcome == Outcome.Won;
    }

    internal static void Check()
    {
        Require(Replay("survive", true) && !Replay("late-death", false), "final survival");
        var slots = new[] { Slot.CenturionA, Slot.CenturionB, Slot.CenturionC, Slot.Tribune };
        foreach (var stage in new[] { Stage.Opening, Stage.Reinforcements, Stage.Empowered,
            Stage.AwaitTransition, Stage.Bound, Stage.AwaitEnd })
            foreach (var failure in new[] { Signal.Death, Signal.Timeout, Signal.Abandon })
                Require(!Exercise($"{stage}-{failure}", true, slots, stage, failure), "failure sweep");
        int count = 0;
        void Visit(int i)
        {
            if (i == slots.Length)
            {
                Require(Exercise("order-" + ++count, true, slots), "reinforcement order");
                return;
            }
            for (int j = i; j < slots.Length; j++)
            {
                (slots[i], slots[j]) = (slots[j], slots[i]);
                Visit(i + 1);
                (slots[i], slots[j]) = (slots[j], slots[i]);
            }
        }
        Visit(0);
        Require(count == 24, "all permutations");
    }
}
