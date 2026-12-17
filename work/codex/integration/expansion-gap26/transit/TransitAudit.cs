using System.Numerics;

namespace LocalChecks.Transit;

// Opaque, host-local identifiers only. The trace is scoped to one accepted quest.
// Only a trusted recorder could create this input in production. No wire message,
// account, saved character, network port or reward API is used in this prototype.
internal readonly record struct Scope(Guid Character, Guid Session, Guid Attempt)
{
    internal bool Valid => Character != Guid.Empty && Session != Guid.Empty && Attempt != Guid.Empty;
}

internal enum Source { Unknown, Authority, Client, Coordinates }
internal enum Outcome { Unknown, Success, Cancelled, Interrupted, Declined, Skipped }
internal enum Cause { Unknown, Door, Quest, PublicTransport, Walking }
internal enum Phase { Disabled, Offer, Door, City, Ticket, Departure, Landing, Listener,
                     ClipStarted, ClipEnded, Handoff, Report, Observed, Rejected }

internal readonly record struct Site(int Zone, int Actor, int Instance, Vector3 Position);
internal readonly record struct Route(Cause Cause, int From, int Actor, int Instance, int? Warp, int To, int Pop);
internal readonly record struct Visit(int Actor, int Instance, Vector3 Feet, bool Active);
internal readonly record struct TravelState(bool Allowed, bool Combat, bool Duty, bool Dead, bool Mounted, bool Pending)
{
    internal bool Clear => Allowed && !(Combat || Duty || Dead || Mounted || Pending);
}

internal abstract record Fact;
internal sealed record Accepted(Visit Issuer, int OfferScene, int AcceptedScene, int Prior,
                                bool PrerequisiteMet, bool Eligible, bool Recorded) : Fact;
internal sealed record Ticket(Visit Clerk, int Scene, int Slot, bool Confirmed) : Fact;
internal sealed record Dispatch(Route Route, Visit Holder, TravelState State, bool DestinationValidated) : Fact;
internal sealed record Arrival(Route Route, Vector3 PopPosition, bool MoveApplied, bool Ready) : Fact;
internal sealed record Trigger(int Listener, int Slot, int Pop, int Scene) : Fact;
internal sealed record Clip(int Scene, int Id, bool Started) : Fact;
internal sealed record Handoff(Visit Contact, int Scene, int Slot) : Fact;
internal sealed record Report(Visit Receiver, int Scene, int Slot, bool Completed, bool RewardObserved) : Fact;
internal sealed record NextOffer(Visit Issuer, int Scene) : Fact;
internal sealed record Position(Vector3 Feet) : Fact;

// Number counts selected observations for this attempt only. Link identifies a
// host operation, shared by a dispatch, its arrival and its dependent callbacks.
internal sealed record Observation(Scope Scope, int Number, Guid Link, Source Source, Outcome Outcome,
                                   int Quest, int Seq, int Zone, Fact? Fact);

internal static class Journey
{
    internal static readonly Site Issuer = new(433, 1012329, 5853073, new(-7.3035f, .0036f, -.5036f));
    internal static readonly Site Exit = new(433, 2005334, 5822002, new(-.0014f, 1.1515f, 13.2236f));
    internal static readonly Site Desk = new(419, 1012353, 5857242, new(149.7367f, -12.2835f, -7.8585f));
    internal static readonly Site Contact = new(401, 1012351, 5857447, new(-731.1758f, -105.0891f, 470.5608f));
    internal static readonly Site Receiver = new(401, 1011952, 5811436, new(-277.6185f, -184.5967f, 741.6117f));
    internal static readonly Route Door = new(Cause.Door, 433, 2005334, 5822002, 131195, 419, 5827750);
    internal static readonly Route Flight = new(Cause.Quest, 419, 1012353, 5857242, null, 401, 5858677);
    internal static readonly Vector3 CityPop = new(14.33371f, 16.00967f, -7.500503f);
    internal static readonly Vector3 QuestPop = new(-736.1363f, -104.8224f, 464.9713f);
}

/// <summary>Checks an ordered host trace. There is no command to accept, dispatch,
/// advance, pay, offer or persist a quest. A rejected trace cannot be resumed.</summary>
internal sealed class TransitAudit
{
    private readonly Scope expected;
    private readonly HashSet<Guid> operations = [];
    private Guid current;

    internal Phase Awaiting { get; private set; }
    internal int Matched { get; private set; }

    internal TransitAudit(Scope scope, bool auditOnly = false)
    {
        expected = scope;
        Awaiting = !auditOnly ? Phase.Disabled : scope.Valid ? Phase.Offer : Phase.Rejected;
    }

    private bool Trusted(Observation e) =>
        e.Scope == expected && e.Number == Matched + 1 && e.Link != Guid.Empty &&
        e.Source == Source.Authority && e.Outcome == Outcome.Success;

    private static bool At(Visit v, Site s, float distance = 6f) =>
        v.Active && v.Actor == s.Actor && v.Instance == s.Instance &&
        Vector3.DistanceSquared(v.Feet, s.Position) <= distance * distance;

    private static bool Sent(Dispatch d, Route expected, Site s, float distance) =>
        d.State.Clear && d.DestinationValidated && d.Route == expected && At(d.Holder, s, distance);

    // Compare the authority's selected marker, not post-snap player coordinates.
    private static bool Landed(Arrival a, Route expected, Vector3 marker) =>
        a.MoveApplied && a.Ready && a.Route == expected && Vector3.DistanceSquared(a.PopPosition, marker) <= .0001f;

    internal bool Observe(Observation? e)
    {
        if (Awaiting is Phase.Disabled or Phase.Rejected or Phase.Observed) return false;
        if (e is null || !Trusted(e) || e.Quest != 67126) return Fail();

        bool begins = Awaiting is Phase.Offer or Phase.Door or Phase.Ticket or Phase.Handoff or Phase.Report;
        if (begins ? operations.Contains(e.Link) : e.Link != current) return Fail();

        var next = (Awaiting, e.Seq, e.Zone, e.Fact) switch
        {
            (Phase.Offer, 0, 433, Accepted { OfferScene: 0, AcceptedScene: 1, Prior: 67118,
                PrerequisiteMet: true, Eligible: true, Recorded: true } a)
                when At(a.Issuer, Journey.Issuer) => Phase.Door,
            (Phase.Door, 1, 433, Dispatch d) when Sent(d, Journey.Door, Journey.Exit, 8) => Phase.City,
            (Phase.City, 1, 419, Arrival a) when Landed(a, Journey.Door, Journey.CityPop) => Phase.Ticket,
            (Phase.Ticket, 1, 419, Ticket { Scene: 3, Slot: 1, Confirmed: true } t)
                when At(t.Clerk, Journey.Desk) => Phase.Departure,
            (Phase.Departure, 2, 419, Dispatch d) when Sent(d, Journey.Flight, Journey.Desk, 6) => Phase.Landing,
            (Phase.Landing, 2, 401, Arrival a) when Landed(a, Journey.Flight, Journey.QuestPop) => Phase.Listener,
            (Phase.Listener, 2, 401, Trigger { Listener: 5020000, Slot: 4, Pop: 5858677, Scene: 6 }) => Phase.ClipStarted,
            (Phase.ClipStarted, 2, 401, Clip { Scene: 6, Id: 793, Started: true }) => Phase.ClipEnded,
            (Phase.ClipEnded, 2, 401, Clip { Scene: 6, Id: 793, Started: false }) => Phase.Handoff,
            (Phase.Handoff, 3, 401, Handoff { Scene: 10, Slot: 8 } h)
                when At(h.Contact, Journey.Contact) => Phase.Report,
            (Phase.Report, 255, 401, Report { Scene: 12, Slot: 10, Completed: true, RewardObserved: true } r)
                when At(r.Receiver, Journey.Receiver) => Phase.Observed,
            _ => Phase.Rejected
        };
        if (next == Phase.Rejected) return Fail();
        if (begins) operations.Add(current = e.Link);
        Awaiting = next;
        Matched++;
        return true;
    }

    private bool Fail()
    {
        Awaiting = Phase.Rejected;
        return false;
    }

    // Pure comparison to a subsequent observed offer. This does not check or
    // confer eligibility for 67127 and never accepts it on behalf of a player.
    internal bool SameHandoff(Observation? e) => Awaiting == Phase.Observed &&
        e is { Quest: 67127, Seq: 0, Zone: 401, Fact: NextOffer { Scene: 0 } n } &&
        Trusted(e) && !operations.Contains(e.Link) && At(n.Issuer, Journey.Receiver);
}
