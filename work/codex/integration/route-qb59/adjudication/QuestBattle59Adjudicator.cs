using System.Numerics;
using System.Threading;

namespace Reimagined.Runs;

/// <summary>
/// Isolated observer for the four reviewed positions of the local QB59 fixture.
/// Its only input is a server-owned, completed tick, never a peer's requested result.
/// No encounter, progression, payout or persistence is created here.
/// </summary>
internal sealed class QuestBattle59Adjudicator(Func<QuestBattle59Adjudicator.Frame?> read)
{
    internal enum Outcome { Rejected, Running, Won, Lost, Contested }
    internal readonly record struct Result(Outcome Outcome, string Reason);

    internal readonly record struct Actor(ulong Entity, uint Generation)
    {
        internal bool Valid => Entity != 0 && Generation != 0;
    }

    // Origin is the immutable placement, not the actor's feet after movement.
    internal readonly record struct Site(Actor Actor, int Placement, int BaseId, int NameId, Vector3 Origin)
    {
        internal bool Matches(int placement, int baseId, int nameId, Vector3 origin) =>
            Actor.Valid && Placement == placement && BaseId == baseId && NameId == nameId &&
            Vector3.DistanceSquared(Origin, origin) <= .001f * .001f;
    }

    internal sealed record Roster(Actor Player, Site Rival, Site Large, Site Small, Site Bomb)
    {
        internal bool Valid()
        {
            if (!Player.Valid ||
                !Rival.Matches(4295469, 1769, 2073, new(701.150f, 65.783f, -288.316f)) ||
                !Large.Matches(4295470, 1770, 2074, new(693.744f, 66.364f, -296.279f)) ||
                !Small.Matches(4295472, 1771, 2075, new(690.974f, 66.178f, -289.845f)) ||
                !Bomb.Matches(4295473, 1772, 1385, new(692.347f, 66.086f, -288.887f)))
                return false;
            Actor[] all = [Player, Rival.Actor, Large.Actor, Small.Actor, Bomb.Actor];
            return all.DistinctBy(a => a.Entity).Count() == all.Length;
        }
    }

    // The server issues this reference once after verifying the active quest and
    // reserving all four actor generations, including the not-yet-visible bomb.
    internal sealed class Ticket(string owner, string character, long startTick, Roster roster)
    {
        private int state; // 0 unused, 1 active, 2 closed or revoked.
        internal Guid Id { get; } = Guid.NewGuid();
        internal string Owner { get; } = owner;
        internal string Character { get; } = character;
        internal long StartTick { get; } = startTick;
        internal Roster Roster { get; } = roster;
        internal bool Claim() => Interlocked.CompareExchange(ref state, 1, 0) == 0;
        internal bool Active => Volatile.Read(ref state) == 1;
        internal bool TryEnd() => Interlocked.CompareExchange(ref state, 2, 1) == 1;
        internal void Revoke() => Interlocked.Exchange(ref state, 2);
    }

    internal enum Phase { None, Active, Left }
    internal enum BombPhase { Absent, Armed, Defused, Detonated }
    internal readonly record struct Countdown(BombPhase Phase, long? Due = null);
    internal sealed record Frame(
        Ticket Session, string Owner, string Character, int Quest, int Sequence, int Battle,
        int From, int EntryNpc, int EntryPlacement, int Arena, Roster Roster, Phase Phase, bool Sealed,
        long Tick, int PlayerHp, int RivalHp, int LargeHp, int SmallHp, Countdown Bomb,
        Actor? LargeBreaker = null, bool RivalHit = false);

    private readonly object gate = new();
    private Frame? prior;

    private static bool Bound(Frame f) => f is
    {
        Quest: 66347, Sequence: 1, Battle: 59, From: 135, EntryNpc: 1006265, EntryPlacement: 4259892,
        Arena: 307, Phase: Phase.Active, Sealed: true, Session: not null, Roster: not null, Tick: >= 0,
        PlayerHp: >= 0, RivalHp: >= 0, LargeHp: >= 0, SmallHp: >= 0
    } && !string.IsNullOrWhiteSpace(f.Owner) && !string.IsNullOrWhiteSpace(f.Character) &&
        f.Owner == f.Session.Owner && f.Character == f.Session.Character && f.Roster == f.Session.Roster;

    internal Result Begin()
    {
        lock (gate)
        {
            if (prior != null) return new(Outcome.Rejected, "already-running");
            var f = read();
            if (f == null || !Bound(f) || !f.Roster.Valid() || f.Tick != f.Session.StartTick ||
                f.Tick == long.MaxValue || f.PlayerHp == 0 || f.RivalHp == 0 || f.LargeHp == 0 ||
                f.SmallHp == 0 || f.LargeBreaker != null || f.RivalHit || f.Bomb != default)
                return new(Outcome.Rejected, "invalid-start");
            if (!f.Session.Claim()) return new(Outcome.Rejected, "spent-ticket");
            prior = f;
            return new(Outcome.Running, "started");
        }
    }

    internal Result Close()
    {
        lock (gate) return Finish(Outcome.Rejected, "closed");
    }

    private Result Finish(Outcome outcome, string reason)
    {
        var session = prior?.Session;
        prior = null;
        if (session != null && !session.TryEnd()) return new(Outcome.Rejected, "revoked");
        return new(outcome, reason);
    }

    // Never infer spawn time from HP or an encounter timer. The first armed
    // snapshot must carry the server's future deadline. A missing explosion
    // at that deadline is a gap, not evidence that the player won the race.
    private static bool CountdownConsistent(Countdown previous, Frame f)
    {
        var current = f.Bomb;
        return previous.Phase switch
        {
            BombPhase.Absent => current == default ||
                (current.Phase == BombPhase.Armed && current.Due > f.Tick),
            BombPhase.Armed => current.Due == previous.Due && current.Phase switch
            {
                BombPhase.Armed or BombPhase.Defused => f.Tick < current.Due,
                BombPhase.Detonated => f.Tick == current.Due,
                _ => false
            },
            BombPhase.Defused => current == previous,
            _ => false
        };
    }

    internal Result Observe()
    {
        lock (gate)
        {
            if (prior is not { } last) return new(Outcome.Rejected, "not-running");
            Frame? f;
            try { f = read(); }
            catch
            {
                Finish(Outcome.Rejected, "source-failed");
                throw;
            }
            if (f == null || !last.Session.Active || !ReferenceEquals(f.Session, last.Session) || !Bound(f))
                return Finish(Outcome.Rejected, "invalid-session");
            if (f == last) return new(Outcome.Running, "duplicate");
            if (last.Tick == long.MaxValue || f.Tick != last.Tick + 1)
                return Finish(Outcome.Contested, "tick-gap-or-conflict");
            if (!CountdownConsistent(last.Bomb, f))
                return Finish(Outcome.Contested, "countdown-unconfirmed");
            if (f.LargeHp > last.LargeHp || f.SmallHp > last.SmallHp || f.RivalHp > last.RivalHp)
                return Finish(Outcome.Contested, "unexpected-health-reset");
            if ((f.LargeHp > 0 && f.LargeBreaker != null) ||
                (f.LargeHp == 0 && f.LargeBreaker != f.Roster.Player))
                return Finish(Outcome.Contested, "large-breaker-unconfirmed");

            // Complete post-tick state, not callback arrival order, decides ties.
            bool broken = f.LargeHp == 0, other = f.SmallHp == 0, exploded = f.Bomb.Phase == BombPhase.Detonated;
            bool dead = f.PlayerHp == 0, down = f.RivalHp == 0;
            bool contact = !down && (f.RivalHit || f.RivalHp < last.RivalHp);
            int events = (broken ? 1 : 0) + (other ? 1 : 0) + (exploded ? 1 : 0) +
                (dead ? 1 : 0) + (down ? 1 : 0) + (contact ? 1 : 0);
            if (events > 1) return Finish(Outcome.Contested, "simultaneous");
            if (contact) return Finish(Outcome.Contested, "rival-hit");
            if (dead) return Finish(Outcome.Lost, "player-down");
            if (down) return Finish(Outcome.Lost, "rival-down");
            if (other) return Finish(Outcome.Lost, "small-first");
            if (exploded) return Finish(Outcome.Lost, "exploded");
            if (broken) return Finish(Outcome.Won, "large-first");
            prior = f;
            return new(Outcome.Running, "observed");
        }
    }
}
