using System;
using System.Numerics;

namespace Reimagined.Runs;

/// <summary>
/// Pure, opt-in candidate for 66750. No catalog registration, I/O, rewards or UI8AL writes.
/// Only the host may construct evidence from its own dispatch, position, transfer and
/// playback observations. Never bind a packet body directly to Host or Evidence.
/// Keep one current immutable value per attempt and compare its Revision on commit.
/// </summary>
public sealed record MistUnlockFlow
{
    public const int Quest = 66750;
    // These are model phases, not client sequence numbers.
    public enum Phase { Offer, Accept, Gate, WalkIn, Intro, Recruit, WalkOut, Report, SettlementRequested }
    public enum Action { Rejected, Opened, Advanced, Repeat, Cancelled, RequestSettlement }
    public enum Travel { Unknown, Walk, Teleport, Ferry, Warp }
    public enum Result { Unknown, OfferConfirmed, QuestAccepted, DialogueEnded, RewardConfirmed }
    public enum Origin { Unknown, Territory, Npc }
    public enum Playback { Unknown, Ended, Skipped, Interrupted }

    public readonly record struct Identity(string Character, Guid Attempt);
    public readonly record struct Host(Identity Who, long Visit, int Zone, Vector3 Feet, int Level,
        bool Ready, bool Grounded, bool Interactable, bool Completed);
    public readonly record struct Evidence(Identity Who, long Visit, long Revision, int QuestId, Fact? Observation);
    public readonly record struct Decision(MistUnlockFlow Next, Action Outcome, string Reason);

    public abstract record Fact;
    public sealed record Talk(int Scene, int Npc, long Instance) : Fact;
    public sealed record TalkEnd(long Ticket, int Scene, int Npc, long Instance, Result Branch) : Fact;
    // ExitArmedAndInside must come from the actual host exit check at waist height.
    public sealed record Crossing(Travel Kind, long Exit, int Destination, long Pop, long ExpectedVisit, bool ExitArmedAndInside) : Fact;
    public sealed record Landed(long Ticket, Travel Kind, long Exit, long Pop, bool Committed, bool OutsideExit) : Fact;
    public sealed record StartIntro(long Arrival, Origin Source, int Scene, int Cutscene) : Fact;
    public sealed record FinishIntro(long Ticket, int Scene, int Cutscene, Playback Playback, bool SceneEnded) : Fact;
    public sealed record Cancel(long Ticket) : Fact;

    public Identity Owner { get; }
    public Phase Current { get; private init; }
    public long Visit { get; private init; }
    public long Revision { get; private init; }
    public long? Arrival { get; private init; }
    private Fact? Pending { get; init; }
    public long? Ticket => Pending is null ? null : Revision;

    private MistUnlockFlow(Identity owner, long visit)
    {
        Owner = owner;
        Visit = visit;
    }

    public static MistUnlockFlow Start(Identity owner, long visit)
    {
        if (string.IsNullOrWhiteSpace(owner.Character) || owner.Attempt == Guid.Empty)
            throw new ArgumentException("A character and a fresh host-owned attempt are required.", nameof(owner));
        if (visit <= 0) throw new ArgumentOutOfRangeException(nameof(visit));
        return new(owner, visit);
    }

    private readonly record struct Site(int Zone, int Npc, long Instance, Vector3 Point);
    private static readonly Site Issuer = new(135, 1002579, 3882427, new(508.0385f, 79.1741f, -61.9561f));
    private static readonly Site Guard = new(135, 1005529, 4505904, new(593.2255f, 61.7342f, -113.9624f));
    private static readonly Site Soldier = new(339, 1005881, 4575561, new(-18.6016f, 49.0249f, -113.4152f));
    private readonly record struct Route(int From, long Exit, int To, long Pop, Vector3 Landing,
        Vector3 Centre, Vector3 Extents, float Yaw)
    {
        // Independent coarse check of the two known boxes in zone-lines.json.
        // The authoritative trigger test still belongs to TerritoryExit.Contains.
        public bool AtExit(Vector3 feet)
        {
            var p = Vector3.Abs(Vector3.Transform(feet + .9f * Vector3.UnitY - Centre, Matrix4x4.CreateRotationY(-Yaw)));
            // The transformed source values have been rounded in the travel table.
            return p.X <= Extents.X + .01f && p.Y <= Extents.Y + .01f && p.Z <= Extents.Z + .01f;
        }
    }
    private static readonly Route In = new(135, 4387469, 339, 4323020, new(-9.994401f, 50.25964f, -139.7558f),
        new(601.545f, 103.689f, -101.899f), new(8.889f, 47.011f, 6.87f), .3036f);
    private static readonly Route Out = new(339, 4323017, 135, 4374794, new(594.4913f, 61.87566f, -117.8461f),
        new(-10.166f, 48.24f, -178.03f), new(9.503f, 4.764f, 8.614f), 0);

    private (int Scene, Site Site, Result Result, Phase Next)? Dialogue() => Current switch
    {
        Phase.Offer => (0, Issuer, Result.OfferConfirmed, Phase.Accept),
        Phase.Accept => (1, Issuer, Result.QuestAccepted, Phase.Gate),
        Phase.Gate => (2, Guard, Result.DialogueEnded, Phase.WalkIn),
        Phase.WalkIn => (4, Guard, Result.DialogueEnded, Phase.WalkIn),
        Phase.Recruit => (5, Soldier, Result.DialogueEnded, Phase.WalkOut),
        Phase.WalkOut => (7, Soldier, Result.DialogueEnded, Phase.WalkOut),
        Phase.Report => (6, Issuer, Result.RewardConfirmed, Phase.SettlementRequested),
        _ => null
    };

    private Decision Reject(string reason) => new(this, Action.Rejected, reason);
    private Decision Record(Action outcome, Phase phase, Fact? pending = null, long? visit = null, long? arrival = null)
    {
        var updated = this with
        {
            Revision = checked(Revision + 1), Current = phase, Pending = pending, Visit = visit ?? Visit,
            Arrival = phase == Phase.Intro ? arrival ?? Arrival : null
        };
        return new(updated, outcome, "");
    }

    public Decision Step(Host host, Evidence evidence)
    {
        if (Current == Phase.SettlementRequested || host.Completed) return Reject("already-closed");
        if (host.Who != Owner || evidence.Who != Owner) return Reject("different-attempt-or-character");
        if (evidence.QuestId != Quest || evidence.Revision != Revision || evidence.Visit != host.Visit)
            return Reject("wrong-quest-or-stale-observation");
        if (host.Level < 5 || !host.Ready || !host.Grounded || !host.Interactable ||
            !float.IsFinite(host.Feet.X) || !float.IsFinite(host.Feet.Y) || !float.IsFinite(host.Feet.Z))
            return Reject("host-not-ready");

        var fact = evidence.Observation;
        // Only a pending, successfully committed zone line may change the visit.
        if (Pending is Crossing transfer && fact is Landed landing)
        {
            var route = Current == Phase.WalkIn ? In : Out;
            if (landing.Ticket != Ticket || landing.Kind != Travel.Walk || !landing.Committed || !landing.OutsideExit ||
                landing.Exit != transfer.Exit || landing.Pop != transfer.Pop || host.Zone != route.To || host.Visit != transfer.ExpectedVisit ||
                !(Vector3.DistanceSquared(host.Feet, route.Landing) < 1f)) return Reject("unmatched-landing");
            return Current == Phase.WalkIn
                ? Record(Action.Advanced, Phase.Intro, visit: host.Visit, arrival: Revision + 1)
                : Record(Action.Advanced, Phase.Report, visit: host.Visit);
        }
        var zone = Current is Phase.Intro or Phase.Recruit or Phase.WalkOut ? 339 : 135;
        if (host.Visit != Visit || host.Zone != zone) return Reject("wrong-visit-or-zone");

        if (fact is Cancel cancel)
            return Pending != null && cancel.Ticket == Ticket
                ? Record(Action.Cancelled, Current) : Reject("no-matching-open");

        if (Pending is Talk open)
        {
            if (fact is not TalkEnd end || end.Ticket != Ticket || end.Scene != open.Scene ||
                end.Npc != open.Npc || end.Instance != open.Instance || Dialogue() is not { } expected ||
                end.Branch != expected.Result || !Near(host, expected.Site)) return Reject("unmatched-dialogue");
            var action = expected.Next == Current ? Action.Repeat :
                expected.Next == Phase.SettlementRequested ? Action.RequestSettlement : Action.Advanced;
            return Record(action, expected.Next);
        }
        if (Pending is StartIntro playback)
        {
            if (fact is not FinishIntro finish || finish.Ticket != Ticket || finish.Scene != playback.Scene ||
                finish.Cutscene != playback.Cutscene) return Reject("unmatched-playback");
            // A known interrupted/skipped playback retires its ticket. No inference
            // about whether the real client allows a skip to advance this quest.
            if (finish.Playback is Playback.Interrupted or Playback.Skipped)
                return Record(Action.Cancelled, Current);
            if (finish.Playback != Playback.Ended || !finish.SceneEnded) return Reject("end-proof-missing");
            return Record(Action.Advanced, Phase.Recruit);
        }
        if (Pending != null) return Reject("transfer-pending");

        if (fact is Talk talk && Dialogue() is { } role && talk.Scene == role.Scene &&
            talk.Npc == role.Site.Npc && talk.Instance == role.Site.Instance && Near(host, role.Site))
            return Record(Action.Opened, Current, talk);

        if (fact is Crossing start && Current is Phase.WalkIn or Phase.WalkOut)
        {
            var route = Current == Phase.WalkIn ? In : Out;
            if (host.Zone != route.From || start.Kind != Travel.Walk || !start.ExitArmedAndInside ||
                start.Exit != route.Exit || start.Destination != route.To || start.Pop != route.Pop ||
                start.ExpectedVisit <= Visit || !route.AtExit(host.Feet))
                return Reject("not-the-paired-walk");
            return Record(Action.Opened, Current, start);
        }
        if (fact is StartIntro intro && Current == Phase.Intro && intro.Source == Origin.Territory &&
            intro.Arrival == Arrival && intro.Scene == 3 && intro.Cutscene == 414)
            return Record(Action.Opened, Current, intro);

        return Reject("unexpected-evidence");
    }

    // 6 m follows the local UnlockRouteBridge convention. It is not a client measurement.
    private static bool Near(Host host, Site site) =>
        host.Zone == site.Zone && Vector3.DistanceSquared(host.Feet, site.Point) <= 36f;
}
