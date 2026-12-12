namespace Reimagined.OriginalFront.E27;

/// <summary>
/// E27 c5-sys-fates lane (work/e27/lanes/c5-sys-fates/STATUS.md). Default OFF and unreferenced: nothing in the host calls this class, and every
/// entry point refuses unless OF_E27_FATES=1. Single player with recruited NPC companions; automatic combat only.
///
/// One FATE occurrence: Start -> Running -> Succeeded | Failed, with per-actor contribution and a one-time settlement per actor.
/// The rules never invent a value: goal, duration and the FATE being opened must all come from the caller's catalogue entry
/// (data/original-client/e27-sys-fates/fates-2x.json). That catalogue currently opens no FATE and carries no goal or duration,
/// so Start refuses for every row ("fate-closed" / "goal-unknown" / "duration-unknown"). Reward amounts are not computed here (OPEN).
/// Nothing here was run in the client; no packet is produced.
/// </summary>
public sealed class FateSession
{
    public const string Switch = "OF_E27_FATES";
    public static bool On => Environment.GetEnvironmentVariable(Switch) == "1";

    public enum Phase { Running, Succeeded, Failed }

    /// <summary>Catalogue entry. Goal/DurationSeconds are null until a verified source exists.</summary>
    public sealed record Entry(int FateId, string Name, bool Open, int? Goal, int? DurationSeconds);

    public sealed record Settlement(int FateId, long Occurrence, uint Actor, int Contribution, bool Companion);

    private readonly Dictionary<uint, int> contributions = new();
    private readonly HashSet<uint> companions = new();
    private readonly HashSet<uint> settled = new();
    private readonly HashSet<long> credited = new();

    public Entry Fate { get; }
    public long Occurrence { get; }
    public Phase State { get; private set; } = Phase.Running;
    public int Progress { get; private set; }
    public double EndsAt { get; }

    private FateSession(Entry fate, long occurrence, double endsAt)
    {
        Fate = fate;
        Occurrence = occurrence;
        EndsAt = endsAt;
    }

    /// <summary>Null with a reason unless the switch is on and the entry is open with a positive goal and duration.</summary>
    public static FateSession? TryStart(Entry fate, long occurrence, double now, out string reason)
    {
        reason = !On ? "fates-disabled"
            : !fate.Open ? "fate-closed"
            : fate.Goal is not > 0 ? "goal-unknown"
            : fate.DurationSeconds is not > 0 ? "duration-unknown"
            : occurrence <= 0 ? "occurrence-invalid"
            : "";
        return reason.Length == 0 ? new FateSession(fate, occurrence, now + fate.DurationSeconds!.Value) : null;
    }

    /// <summary>Credit progress for one host-authoritative event (a kill or turn-in the host has already validated). Each event id counts once.
    /// Amount is capped at the remaining goal. Companions (recruited NPCs) are recorded separately so the owner can decide their share.</summary>
    public bool Credit(uint actor, long eventId, int amount, bool companion, double now)
    {
        Expire(now);
        if (!On || State != Phase.Running || actor == 0 || amount <= 0 || !credited.Add(eventId)) return false;
        int take = Math.Min(amount, Fate.Goal!.Value - Progress);
        Progress += take;
        contributions[actor] = contributions.GetValueOrDefault(actor) + take;
        if (companion) companions.Add(actor);
        if (Progress >= Fate.Goal.Value) State = Phase.Succeeded;
        return true;
    }

    /// <summary>Fails the occurrence once the duration has passed without reaching the goal.</summary>
    public void Expire(double now)
    {
        if (State == Phase.Running && now >= EndsAt) State = Phase.Failed;
    }

    public int ContributionOf(uint actor) => contributions.GetValueOrDefault(actor);

    /// <summary>Once per actor, only after success and only with a non-zero contribution. Reward amounts are OPEN and not included.</summary>
    public Settlement? Settle(uint actor)
    {
        if (!On || State != Phase.Succeeded || contributions.GetValueOrDefault(actor) <= 0 || !settled.Add(actor)) return null;
        return new Settlement(Fate.FateId, Occurrence, actor, contributions[actor], companions.Contains(actor));
    }

    /// <summary>Offline self-check (no I/O except the switch). Returns failure messages; empty = pass. Restores the switch.</summary>
    public static List<string> SelfCheck()
    {
        var fails = new List<string>();
        void Check(bool ok, string what) { if (!ok) fails.Add(what); }
        string? old = Environment.GetEnvironmentVariable(Switch);
        try
        {
            var open = new Entry(1, "test-open", true, 3, 60);
            Environment.SetEnvironmentVariable(Switch, null);
            Check(TryStart(open, 1, 0, out var r0) is null && r0 == "fates-disabled", "off refuses");
            Environment.SetEnvironmentVariable(Switch, "1");
            Check(TryStart(open with { Open = false }, 1, 0, out var r1) is null && r1 == "fate-closed", "closed refuses");
            Check(TryStart(open with { Goal = null }, 1, 0, out var r2) is null && r2 == "goal-unknown", "goal unknown refuses");
            Check(TryStart(open with { DurationSeconds = null }, 1, 0, out var r3) is null && r3 == "duration-unknown", "duration unknown refuses");
            var s = TryStart(open, 7, 100, out _)!;
            Check(s is not null && s.State == Phase.Running && s.EndsAt == 160, "start");
            Check(s!.Credit(10, 1, 1, false, 101) && !s.Credit(10, 1, 1, false, 102), "event counted once");
            Check(s.Settle(10) is null, "no settlement while running");
            Check(s.Credit(20, 2, 5, true, 103) && s.Progress == 3 && s.State == Phase.Succeeded && s.ContributionOf(20) == 2, "cap at goal");
            Check(!s.Credit(10, 3, 1, false, 104), "no credit after success");
            var a = s.Settle(10);
            Check(a is { Contribution: 1, Companion: false, Occurrence: 7 } && s.Settle(10) is null, "settle once");
            Check(s.Settle(20) is { Companion: true } && s.Settle(99) is null, "companion flagged; non-contributor refused");
            var f = TryStart(open, 8, 0, out _)!;
            Check(f.Credit(10, 1, 1, false, 10) && !f.Credit(10, 2, 1, false, 60) && f.State == Phase.Failed && f.Settle(10) is null, "timeout fails, no settlement");
            Environment.SetEnvironmentVariable(Switch, null);
            Check(!f.Credit(10, 9, 1, false, 0) && s.Settle(20) is null, "off blocks credit/settle");
        }
        finally { Environment.SetEnvironmentVariable(Switch, old); }
        return fails;
    }
}
