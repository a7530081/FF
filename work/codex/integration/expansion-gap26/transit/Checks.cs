using System.Numerics;
using System.Text.Json;
using LocalChecks.Transit;

static class Checks
{
    private static readonly Scope Run = new(Id(71), Id(72), Id(73));
    private static readonly TravelState Clear = new(true, false, false, false, false, false);
    private static readonly Vector3 PublicPop = new(-738.3898f, -105.0891f, 463.7454f);
    private static readonly Visit PublicClerk = new(1011211, 5583054, Journey.Desk.Position, true);
    private static int count;
    private static int negatives;

    internal static void Check(bool ok, string why)
    {
        if (!ok) throw new InvalidDataException(why);
        count++;
    }

    private static Guid Id(int id) => new(id, 1, 1, new byte[8]);
    private static Visit At(Site s) => new(s.Actor, s.Instance, s.Position, true);
    private static Observation Row(int n, int operation, int seq, int zone, Fact fact) =>
        new(Run, n, Id(operation), Source.Authority, Outcome.Success, 67126, seq, zone, fact);

    private static Observation[] Trace() =>
    [
        Row(1, 1, 0, 433, new Accepted(At(Journey.Issuer), 0, 1, 67118, true, true, true)),
        Row(2, 2, 1, 433, new Dispatch(Journey.Door, At(Journey.Exit), Clear, true)),
        Row(3, 2, 1, 419, new Arrival(Journey.Door, Journey.CityPop, true, true)),
        Row(4, 3, 1, 419, new Ticket(At(Journey.Desk), 3, 1, true)),
        Row(5, 3, 2, 419, new Dispatch(Journey.Flight, At(Journey.Desk), Clear, true)),
        Row(6, 3, 2, 401, new Arrival(Journey.Flight, Journey.QuestPop, true, true)),
        Row(7, 3, 2, 401, new Trigger(5020000, 4, 5858677, 6)),
        Row(8, 3, 2, 401, new Clip(6, 793, true)),
        Row(9, 3, 2, 401, new Clip(6, 793, false)),
        Row(10, 4, 3, 401, new Handoff(At(Journey.Contact), 10, 8)),
        Row(11, 5, 255, 401, new Report(At(Journey.Receiver), 12, 10, true, true))
    ];

    private static Observation Next => Row(12, 6, 0, 401, new NextOffer(At(Journey.Receiver), 0)) with { Quest = 67127 };

    private static void Reject(IEnumerable<Observation?> trace, string why)
    {
        var audit = new TransitAudit(Run, auditOnly: true);
        foreach (var e in trace) audit.Observe(e);
        Check(audit.Awaiting != Phase.Observed && !audit.SameHandoff(Next), why);
        if (audit.Awaiting == Phase.Rejected)
            Check(!audit.Observe(Trace()[0]) && audit.Awaiting == Phase.Rejected, why + " poisoned trace");
        negatives++;
    }

    private static void Bad(int n, Fact? f) =>
        Reject(Trace().Select(e => e.Number == n ? e with { Fact = f } : e), $"facts {n} {f?.GetType().Name}");

    private static void SequenceChecks()
    {
        var events = Trace();
        var off = new TransitAudit(Run);
        Check(events.All(e => !off.Observe(e)) && off.Awaiting == Phase.Disabled && !off.SameHandoff(Next), "opt-in");
        foreach (var bad in new[] { Run with { Character = Guid.Empty }, Run with { Session = Guid.Empty }, Run with { Attempt = Guid.Empty } })
            Check(new TransitAudit(bad, true).Awaiting == Phase.Rejected, "scope");

        var audit = new TransitAudit(Run, true);
        foreach (var e in events)
        {
            Check(!audit.SameHandoff(Next), "no early offer match");
            Check(audit.Observe(e) && audit.Matched == e.Number, $"valid event {e.Number}");
        }
        Check(audit.Awaiting == Phase.Observed && audit.SameHandoff(Next), "matched");
        Check(events.All(e => !audit.Observe(e)) && audit.Matched == 11, "consumed");
        foreach (var bad in new Observation?[] { null, Next with { Source = Source.Client }, Next with { Number = 11 },
            Next with { Link = Id(5) }, Next with { Quest = 67126 }, Next with { Scope = Run with { Attempt = Id(88) } },
            Next with { Outcome = Outcome.Interrupted }, Next with { Fact = new NextOffer(At(Journey.Contact), 0) },
            Next with { Fact = new NextOffer(At(Journey.Receiver), 1) } })
            Check(!audit.SameHandoff(bad), "wrong next offer");

        foreach (var e in events)
        {
            int n = e.Number;
            Reject(events.Take(n - 1), $"partial {n}");
            Reject(events.Where(v => v != e).Select((v, i) => v with { Number = i+1 }), $"omitted {n}");
            Reject(events.Take(n-1).Append<Observation?>(null).Concat(events.Skip(n-1)), "null");
            if (n < 11) Reject(events.Take(n).Append(e).Concat(events.Skip(n)), $"replayed {n}");
            foreach (var bad in new[]
            {
                e with { Scope = Run with { Character = Id(89) } }, e with { Scope = Run with { Session = Id(89) } },
                e with { Scope = Run with { Attempt = Id(89) } }, e with { Quest = 67127 }, e with { Number = n + 1 },
                e with { Link = Guid.Empty }, e with { Seq = e.Seq + 1 }, e with { Zone = 400 }, e with { Fact = null },
                e with { Source = Source.Coordinates, Fact = new Position(Journey.QuestPop) },
                e with { Source = Source.Client }, e with { Source = Source.Unknown },
                e with { Outcome = Outcome.Unknown }, e with { Outcome = Outcome.Cancelled },
                e with { Outcome = Outcome.Declined }, e with { Outcome = Outcome.Interrupted }, e with { Outcome = Outcome.Skipped }
            }) Reject(events.Select(v => v == e ? bad : v), $"envelope {n}");
            foreach (var other in events.Skip(n))
                Reject(events.Select(v => v == e ? v with { Fact = other.Fact } :
                    v == other ? v with { Fact = e.Fact } : v), $"reordered payload {n}/{other.Number}");
        }
        foreach (int index in new[] { 2, 4, 5, 6, 7, 8 })
            Reject(events.Select((e,i) => i == index ? e with { Link = Id(99) } : e), $"cross transfer {index}");
        foreach (int index in new[] { 1, 3, 9, 10 })
            Reject(events.Select((e,i) => i == index ? e with { Link = Id(1) } : e), $"recycled operation {index}");
    }

    internal static void ReplayAt(Vector3 issuer, Vector3 door, Vector3 desk, Vector3 contact, Vector3 receiver)
    {
        var audit = new TransitAudit(Run, true);
        foreach (var e in Trace())
        {
            Fact? fact = e.Fact switch
            {
                Accepted a => a with { Issuer = a.Issuer with { Feet = issuer } },
                Dispatch d => d with { Holder = d.Holder with { Feet = d.Route == Journey.Door ? door : desk } },
                Ticket t => t with { Clerk = t.Clerk with { Feet = desk } },
                Handoff h => h with { Contact = h.Contact with { Feet = contact } },
                Report r => r with { Receiver = r.Receiver with { Feet = receiver } },
                _ => e.Fact
            };
            Check(audit.Observe(e with { Fact = fact }), $"grounded observation {e.Number}");
        }
        var next = Next with { Fact = new NextOffer(At(Journey.Receiver) with {Feet = receiver},0) };
        Check(audit.Awaiting == Phase.Observed && audit.SameHandoff(next), "grounded offer");
    }

    private static void TransitChecks()
    {
        var trace = Trace();
        var offer = (Accepted)trace[0].Fact!;
        Bad(1, offer with { Prior = 67125 });
        Bad(1, offer with { AcceptedScene = 0 });
        Bad(1, offer with { PrerequisiteMet = false });
        Bad(1, offer with { Eligible = false });
        Bad(1, offer with { Recorded = false });
        var clerk = (Ticket)trace[3].Fact!;
        Bad(4, clerk with { Scene = 7, Slot = 5 });
        Bad(4, clerk with { Slot = 5 });
        Bad(4, clerk with { Confirmed = false });
        Bad(4, clerk with { Clerk = PublicClerk });
        Bad(4, clerk with { Clerk = At(Journey.Desk) with { Instance = 5857263 } });
        Bad(4, clerk with { Clerk = At(Journey.Desk) with { Active = false } });

        foreach (int n in new[] { 2, 5 })
        {
            var dispatch = (Dispatch)trace[n-1].Fact!;
            var arrival = (Arrival)trace[n].Fact!;
            foreach (var state in new[] { Clear with { Allowed = false }, Clear with { Combat = true },
                Clear with { Duty = true }, Clear with { Dead = true }, Clear with { Mounted = true },
                Clear with { Pending = true } }) Bad(n, dispatch with { State = state });
            Bad(n, dispatch with { DestinationValidated = false });
            Bad(n, dispatch with { Holder = dispatch.Holder with { Active = false } });
            Bad(n, dispatch with { Holder = dispatch.Holder with { Feet = new Vector3(float.NaN) } });
            Bad(n, dispatch with { Holder = dispatch.Holder with { Feet = dispatch.Holder.Feet + 8.1f * Vector3.UnitX } });
            var r = dispatch.Route;
            foreach (var wrong in new[] { r with { Cause = Cause.Unknown }, r with { From = 418 }, r with { To = 397 },
                r with { Pop = 5835987 }, r with { Pop = 5866155 }, r with { Pop = 5866152 }, r with { Actor = 1011211 },
                r with { Instance = 5583054 }, r with { Warp = 131188 }, r with { Cause = Cause.PublicTransport },
                r with { Cause = Cause.Walking } })
            {
                Bad(n, dispatch with { Route = wrong });
                Bad(n + 1, arrival with { Route = wrong });
            }
            Bad(n+1, arrival with { Ready = false });
            Bad(n+1, arrival with { MoveApplied = false });
            Bad(n+1, arrival with { PopPosition = PublicPop });
            Bad(n+1, arrival with { PopPosition = new Vector3(float.PositiveInfinity) });
            Bad(n+1, new Position(arrival.PopPosition));
        }
        var regular = new Route(Cause.PublicTransport, 419, 1011211, 5583054, 131188, 401, 5835987);
        var walking = new Route(Cause.Walking, 419, 0, 5866200, null, 401, 5866155);
        foreach (var r in new[] { regular, walking, walking with { Instance = 5866213, Pop = 5866152 } })
            Reject(trace.Select(e => e.Number switch {
                5 => e with { Fact = new Dispatch(r, PublicClerk, Clear, true) },
                6 => e with { Fact = new Arrival(r, PublicPop, true, true) },
                7 => e with { Fact = new Trigger(5020000,4,r.Pop,6) }, _ => e }), "alternate route");
        var listener = (Trigger)trace[6].Fact!;
        Bad(7, listener with { Slot = 5 });
        Bad(7, listener with { Listener = 1012353 });
        Bad(7, listener with { Pop = 5835987 });
        Bad(7, listener with { Scene = 7 });
        Bad(7, new Position(Journey.QuestPop));
        for (int n = 8; n <= 9; n++)
        {
            var c = (Clip)trace[n-1].Fact!;
            Bad(n, c with { Started = !c.Started });
            Bad(n, c with { Scene = 7 });
            Bad(n, c with { Id = 794 });
        }
        var contact = (Handoff)trace[9].Fact!;
        Bad(10, contact with { Scene = 11 });
        Bad(10, contact with { Contact = contact.Contact with { Feet = Journey.QuestPop } });
        var report = (Report)trace[10].Fact!;
        Bad(11, report with { Completed = false });
        Bad(11, report with { RewardObserved = false });
        Bad(11, report with { Receiver = At(Journey.Contact) });
        Bad(11, report with { Scene = 0 });
    }

    internal static JsonElement Read(string root, string relative)
    {
        var path = new FileInfo(Path.Combine(root, relative));
        Check(path.Exists && !path.Attributes.HasFlag(FileAttributes.ReparsePoint) && path.Length is > 0 and < 8_000_000, relative);
        using var doc = JsonDocument.Parse(File.ReadAllBytes(path.FullName));
        return doc.RootElement.Clone();
    }

    private static bool Near(JsonElement xyz, Vector3 value)
    {
        if (xyz.GetArrayLength() != 3) return false;
        var position = new Vector3(xyz[0].GetSingle(), xyz[1].GetSingle(), xyz[2].GetSingle());
        return Vector3.Distance(position, value) <= .002f;
    }

    private static void RouteSources(string root)
    {
        const string assets = "data/original-client";
        var x = Read(root, $"{assets}/quests/e28-xdef-hw-1/67126.json");
        var req = x.GetProperty("requirements");
        Check(req.GetProperty("previous").GetArrayLength() == 1 && req.GetProperty("previous")[0].GetInt32() == 67118 &&
              req.GetProperty("classJobLevel").GetInt32() == 50 && req.GetProperty("categoryId").GetInt32() == 142, "prior");
        var pop = x.GetProperty("zone").GetProperty("popRanges").EnumerateArray().Single();
        Check(pop.GetProperty("territoryId").GetInt32() == Journey.Flight.To &&
              pop.GetProperty("levelRow").GetInt32() == Journey.Flight.Pop &&
              Near(pop.GetProperty("position"), Journey.QuestPop), "quest marker");

        var zones = new[] {433,419,401}.ToDictionary(id => id, id => Read(root, $"{assets}/npcs/{id}.json"));
        JsonElement Actor(Site s) => zones[s.Zone].GetProperty("npcs").EnumerateArray()
            .Single(a => a.GetProperty("instanceId").GetInt32() == s.Instance);
        foreach (var site in new[] {Journey.Issuer, Journey.Desk, Journey.Contact, Journey.Receiver})
        {
            var actor = Actor(site);
            Check(actor.GetProperty("enpcBaseId").GetInt32() == site.Actor && Near(actor.GetProperty("position"),site.Position) &&
                actor.GetProperty("handlers").EnumerateArray().Any(h => h.GetProperty("kind").GetString() == "Quest" &&
                    h.GetProperty("handlerId").GetInt32() == 67126), $"contact {site.Instance}");
        }
        var publicDesk = Actor(new Site(419, PublicClerk.Actor, PublicClerk.Instance, PublicClerk.Feet));
        Check(publicDesk.GetProperty("enpcBaseId").GetInt32() == PublicClerk.Actor &&
              Near(publicDesk.GetProperty("position"), Journey.Desk.Position) &&
              publicDesk.GetProperty("handlers").EnumerateArray().Any(h =>
                  h.GetProperty("kind").GetString() == "Warp" && h.GetProperty("handlerId").GetInt32() == 131188),
              "public desk");
        var routes = Read(root, $"{assets}/travel/warps.json").GetProperty("warps").EnumerateArray().ToArray();
        foreach (var item in new[] {Journey.Door, new Route(Cause.PublicTransport,419,1011211,5583054,131188,401,5835987)})
        {
            var route = routes.Single(r => r.GetProperty("warpRow").GetInt32() == item.Warp);
            var source = route.GetProperty("holders").EnumerateArray().Single(h =>
                h.GetProperty("sourceId").GetInt32() == item.Actor && h.GetProperty("territory").GetInt32() == item.From);
            Check(route.GetProperty("popRange").GetInt32() == item.Pop && route.GetProperty("destTerritory").GetInt32() == item.To &&
                  source.GetProperty("placements").EnumerateArray().Any(p => p.GetProperty("instanceId").GetInt32() == item.Instance),
                  $"warp {item.Warp}");
            if (item == Journey.Door) Check(Near(source.GetProperty("destPosition"), Journey.CityPop), "door exit");
        }
        var next = Read(root, "work/codex/integration/expansion-quest/plans.json").GetProperty("quests")
            .EnumerateArray().Single(q => q.GetProperty("questId").GetInt32() == 67127);
        var offer = next.GetProperty("steps")[0];
        Check(next.GetProperty("previous")[0].GetInt32() == 67126 &&
              offer.GetProperty("territory").GetInt32() == Journey.Receiver.Zone &&
              offer.GetProperty("npc").GetInt32() == Journey.Receiver.Actor &&
              offer.GetProperty("instance").GetInt32() == Journey.Receiver.Instance &&
              offer.GetProperty("scenes")[0].GetInt32() == 0, "next contact");
    }

    private static void Review(string root)
    {
        var file = Read(root, "data/original-client/quests/e28-xdef-hw-1/scenes/67126.json");
        Check(file.GetProperty("questId").GetInt32() == 67126, "scene table");
        foreach (var (seq, id, slot, scene) in new[] { (0,1012329,-1,0), (1,1012353,1,3),
                     (2,5020000,4,6), (2,1012353,5,7), (3,1012351,8,10), (255,1011952,10,12) })
        {
            var row = file.GetProperty("interactions").EnumerateArray().Single(v => v.GetProperty("headScene").GetInt32() == scene);
            var actor = row.GetProperty("actor");
            var listener = actor.GetProperty("listenerRow");
            Check(row.GetProperty("sequence").GetInt32() == seq && actor.GetProperty("id").GetInt32() == id &&
                  (listener.ValueKind == JsonValueKind.Null ? -1 : listener.GetInt32()) == slot, $"listener {scene}");
            if (scene == 6)
                Check(row.GetProperty("scenes")[0].GetProperty("cutscenes")[0].GetProperty("id").GetInt32() == 793, "clip");
            if (seq is 1 or 2) Check(!row.GetProperty("completesStep").GetBoolean(), "unconfirmed transition changed");
        }
    }

    public static int Main(string[] args)
    {
        try
        {
            RouteSources(args.Single());
            Review(args.Single());
            SequenceChecks();
            TransitChecks();
            Console.WriteLine($"host-trace checks={count} rejectedTraces={negatives} live=false grants=0");
#if TRANSIT_TERRAIN
            TerrainChecks.Verify(args.Single());
            Console.WriteLine($"with-terrain checks={count}");
#endif
            return 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine($"FAILED {ex.GetType().Name}: {ex.Message}");
            return 1;
        }
    }
}
