using System.Numerics;
using System.Text.Json;
using Reimagined.Runs;
using static Reimagined.Runs.MistUnlockFlow;
using Act = Reimagined.Runs.MistUnlockFlow.Action;

internal static class Checks
{
    private sealed record SuccessOnly : Fact;
    private static readonly Identity Player = new("synthetic-mist", Guid.Parse("1f6c1305-66b3-4a7d-a473-66b37bbe17ef"));
    private static readonly Identity Other = Player with { Character = "another-character" };
    private static readonly Identity OtherAttempt = Player with { Attempt = Guid.Parse("d0b8bf49-bbcc-49c7-85e9-42d0b8f56abf") };
    private static readonly List<(Host Host, Evidence Evidence)> History = [];
    private static readonly List<string> Sequence = [];
    private static int assertions, rejected, replays, cancellations, repeats, requests;
    private static MistUnlockFlow flow = Start(Player, 10);
    private static Host host = new(Player, 10, 135, Vector3.Zero, 5, true, true, true, false);

    private static void Assert(bool condition, string message)
    {
        assertions++;
        if (!condition) throw new InvalidDataException($"{flow.Current} r{flow.Revision}: {message}");
    }

    private static Evidence Observe(Fact? fact) => new(Player, host.Visit, flow.Revision, Quest, fact);

    private static void Refuse(Host context, Evidence evidence)
    {
        var r = flow.Step(context, evidence);
        Assert(r.Outcome == Act.Rejected && ReferenceEquals(r.Next, flow) && r.Reason.Length != 0,
            $"accepted invalid {evidence.Observation}, got {r.Outcome}");
        rejected++;
    }
    private static void Refuse(Fact? fact) => Refuse(host, Observe(fact));

    private static void Commit(Fact fact, Act action, Phase expected)
    {
        var e = Observe(fact);
        // Apply generic negative controls to every legitimate transition, including settlement.
        Refuse(new SuccessOnly());
        Refuse(null);
        Refuse(host, e with { Who = Other });
        Refuse(host, e with { Who = OtherAttempt });
        Refuse(host, e with { QuestId = Quest + 1 });
        Refuse(host, e with { Visit = host.Visit + 1 });
        Refuse(host, e with { Revision = flow.Revision + 1 });
        Refuse(host with { Who = Other }, e);
        Refuse(host with { Who = OtherAttempt }, e);
        Refuse(host with { Zone = 136 }, e);
        Refuse(host with { Level = 4 }, e);
        Refuse(host with { Ready = false }, e);
        Refuse(host with { Grounded = false }, e);
        Refuse(host with { Interactable = false }, e);
        Refuse(host with { Completed = true }, e);
        Refuse(host with { Feet = new(float.PositiveInfinity, 0, 0) }, e);
        Refuse(host with { Feet = new(0, float.NaN, 0) }, e);
        var result = flow.Step(host, e);
        Assert(result.Outcome == action && result.Next.Current == expected && result.Next.Revision == flow.Revision + 1,
            $"expected {action}/{expected} from {fact}, got {result.Outcome}/{result.Next.Current} {result.Reason}");
        Assert(result == flow.Step(host, e), "transition not pure");
        Assert(result.Next.Owner == Player && result.Next.Visit == host.Visit, "lost owner or visit");
        if (action is Act.Cancelled or Act.Repeat or Act.Opened)
            Assert(result.Next.Current == flow.Current, "unearned phase progress");
        Assert((result.Next.Ticket != null) == (action == Act.Opened), "ticket state");
        if (action == Act.Cancelled) cancellations++;
        if (action == Act.Repeat) repeats++;
        if (action == Act.RequestSettlement) requests++;
        History.Add((host, e));
        flow = result.Next;
        // Include a replay of the just-consumed event, all earlier callbacks and old visits.
        foreach (var old in History) { Refuse(old.Host, old.Evidence); replays++; }
    }

    private static void Dialogue(JsonElement actor, int scene, Result branch, Phase target, bool retry)
    {
        int npc = actor.GetProperty("Base").GetInt32();
        long instance = actor.GetProperty("Instance").GetInt64();
        host = host with { Feet = Point(actor.GetProperty("Position")) };
        Assert(host.Zone == actor.GetProperty("Zone").GetInt32(), "unexpected route actor");
        var open = new Talk(scene, npc, instance);
        Refuse(new TalkEnd(flow.Revision, scene, npc, instance, branch));
        Refuse(open with { Scene = 90 });
        Refuse(open with { Npc = npc + 1 });
        Refuse(open with { Instance = instance + 1 });
        Refuse(host with { Feet = host.Feet + new Vector3(7,0,0) }, Observe(open));
        Refuse(host with { Visit = host.Visit + 1 }, Observe(open) with { Visit = host.Visit + 1 });
        Commit(open, Act.Opened, flow.Current);
        var close = new TalkEnd(flow.Ticket!.Value, scene, npc, instance, branch);
        Refuse(open);
        Refuse(close with { Ticket = close.Ticket - 1 });
        Refuse(close with { Scene = scene + 1 });
        Refuse(close with { Npc = npc + 1 });
        Refuse(close with { Instance = instance + 1 });
        foreach (var invalid in Enum.GetValues<Result>().Where(x => x != branch)) Refuse(close with { Branch = invalid });
        Refuse(host with { Feet = host.Feet - new Vector3(0,0,7) }, Observe(close));
        if (retry)
        {
            Refuse(new Cancel(close.Ticket + 1));
            Commit(new Cancel(close.Ticket), Act.Cancelled, flow.Current);
            Refuse(close);
            Commit(open, Act.Opened, flow.Current);
            Refuse(close); // Even if wrapped in a fresh observation, the cancelled ticket is stale.
            close = close with { Ticket = flow.Ticket!.Value };
        }
        var action = scene is 4 or 7 ? Act.Repeat : scene == 6 ? Act.RequestSettlement : Act.Advanced;
        Commit(close, action, target);
        Refuse(close);
        if (scene is not (4 or 7)) Sequence.Add($"scene-{scene}");
    }

    private static Vector3 Point(JsonElement a) => new(a[0].GetSingle(), a[1].GetSingle(), a[2].GetSingle());

    private static void Walk(JsonElement route, JsonElement? observed)
    {
        int from = route.GetProperty("from").GetInt32(), to = route.GetProperty("to").GetInt32();
        long exit = route.GetProperty("exit").GetInt64(), pop = route.GetProperty("pop").GetInt64();
        bool inbound = to == 339;
        Assert(host.Zone == from, "wrong walking source");
        // If supplied, use the actual accepted host positions from the independent Bridge replay.
        // Otherwise these are the two recorded reference samples, never claimed as a fresh replay.
        Vector3 trigger = observed is { } step ? Point(step.GetProperty("trigger")) :
            inbound ? new(598.8592f,61.490074f,-107.96929f) : new(-10.127227f,48.34696f,-169.45479f);
        Vector3 landing = observed is { } sample ? Point(sample.GetProperty("landed")) :
            inbound ? new(-9.994f,50.26f,-139.756f) : new(594.491f,61.876f,-117.846f);
        var crossing = new Crossing(Travel.Walk,exit,to,pop,host.Visit + 1,true);
        Refuse(crossing); // Still at the NPC. A true flag alone cannot create an exit.
        host = host with { Feet = trigger };
        foreach (var other in Enum.GetValues<Travel>().Where(k => k != Travel.Walk)) Refuse(crossing with { Kind = other });
        Refuse(crossing with { Exit = 6066195 });
        Refuse(crossing with { Destination = 136 });
        Refuse(crossing with { Pop = 4664433 });
        Refuse(crossing with { ExpectedVisit = host.Visit });
        Refuse(crossing with { ExitArmedAndInside = false });
        Refuse(new Landed(flow.Revision,Travel.Walk,exit,pop,true,true));
        Commit(crossing, Act.Opened, flow.Current);
        var stale = new Landed(flow.Ticket!.Value, Travel.Walk,exit,pop,true,true);
        Commit(new Cancel(stale.Ticket), Act.Cancelled, flow.Current);
        Commit(crossing, Act.Opened, flow.Current);
        Refuse(crossing);
        var arrived = stale with { Ticket = flow.Ticket!.Value };
        Refuse(arrived); // Still in the source visit.
        host = host with { Zone = to, Feet = landing, Visit = crossing.ExpectedVisit };
        Refuse(stale);
        Refuse(arrived with { Committed = false });
        Refuse(arrived with { OutsideExit = false });
        Refuse(arrived with { Exit = exit + 1 });
        Refuse(arrived with { Pop = 6066198 });
        Refuse(arrived with { Pop = 4664433 });
        foreach (var other in Enum.GetValues<Travel>().Where(k => k != Travel.Walk)) Refuse(arrived with { Kind = other });
        Refuse(host with { Visit = host.Visit - 1 }, Observe(arrived) with { Visit = host.Visit - 1 });
        Refuse(host with { Visit = host.Visit + 1 }, Observe(arrived) with { Visit = host.Visit + 1 });
        Refuse(host with { Feet = new(-64.066f,2.066f,93.610f) }, Observe(arrived));
        Refuse(host with { Feet = host.Feet + new Vector3(2,0,0) }, Observe(arrived));
        Commit(arrived, Act.Advanced, inbound ? Phase.Intro : Phase.Report);
        Refuse(arrived);
        Sequence.Add($"walk-{from}-{to}");
    }

    private static void Intro()
    {
        long arrival = flow.Arrival ?? throw new InvalidDataException("missing walking arrival");
        var play = new StartIntro(arrival, Origin.Territory, 3, 414);
        Refuse(new Talk(5,1005881,4575561));
        Refuse(new FinishIntro(flow.Revision,3,414,Playback.Ended,true));
        Refuse(play with { Arrival = arrival - 1 });
        Refuse(play with { Source = Origin.Npc });
        Refuse(play with { Source = Origin.Unknown });
        Refuse(play with { Scene = 4 });
        Refuse(play with { Cutscene = 413 });
        Refuse(host with { Visit = host.Visit + 1 }, Observe(play) with { Visit = host.Visit + 1 });
        var stale = new List<FinishIntro>();
        foreach (var stopped in new[] { Playback.Skipped, Playback.Interrupted })
        {
            Commit(play, Act.Opened, Phase.Intro);
            var ended = new FinishIntro(flow.Ticket!.Value,3,414,stopped,true);
            Commit(ended, Act.Cancelled, Phase.Intro);
            stale.Add(ended with { Playback = Playback.Ended });
            Refuse(stale[^1]);
            Assert(flow.Arrival == arrival, "lost valid walking arrival on interruption");
        }
        Commit(play, Act.Opened, Phase.Intro);
        var finish = new FinishIntro(flow.Ticket!.Value,3,414,Playback.Ended,true);
        Refuse(play);
        foreach (var old in stale) Refuse(old);
        Refuse(finish with { Scene = 5 });
        Refuse(finish with { Cutscene = 415 });
        Refuse(finish with { Playback = Playback.Unknown });
        Refuse(finish with { SceneEnded = false });
        Refuse(new Talk(5,1005881,4575561));
        Commit(finish, Act.Advanced, Phase.Recruit);
        Assert(flow.Arrival == null, "arrival retained after cutscene");
        Refuse(finish);
        Refuse(play);
        Sequence.Add("scene-3-cutscene-414");
    }

    // Run the shortest path with no retries and no scenes 4/7. Interleave two
    // independent attempts at identical revision numbers to catch cross-routing.
    private static void ParallelCleanRoutes(JsonElement actors)
    {
        var starts = new[] { Start(Player,10), Start(Other,10) };
        var runs = starts.ToArray();
        var visits = 10L;
        int zone = 135, settlements = 0;
        void Pair(Vector3 feet, Fact fact, Act expected)
        {
            var worlds = runs.Select(r => new Host(r.Owner,visits,zone,feet,5,true,true,true,false)).ToArray();
            var facts = runs.Select(r => new Evidence(r.Owner,visits,r.Revision,Quest,fact)).ToArray();
            for (int i=0;i<2;i++)
            {
                var mine = runs[i];
                var foreign = 1-i;
                Assert(mine.Step(worlds[i],facts[foreign]).Outcome == Act.Rejected, "crossed callback");
                Assert(mine.Step(worlds[foreign],facts[foreign]).Outcome == Act.Rejected, "crossed character");
                // The issuer, guard, recruit and location are identical. The
                // actor identity must still be enforced on both channels.
                var accepted = mine.Step(worlds[i],facts[i]);
                Assert(accepted.Outcome == expected, $"shortest path: {fact}: {accepted.Reason}");
                runs[i] = accepted.Next;
                Assert(runs[i].Step(worlds[i],facts[i]).Outcome == Act.Rejected, "reused event");
                if (expected == Act.RequestSettlement) settlements++;
            }
        }
        void Speak(int actorIndex, int scene, Result branch)
        {
            var a = actors[actorIndex];
            int npc = a.GetProperty("Base").GetInt32();
            int instance = a.GetProperty("Instance").GetInt32();
            var point = Point(a.GetProperty("Position"));
            Pair(point,new Talk(scene,npc,instance),Act.Opened);
            Pair(point,new TalkEnd(runs[0].Ticket!.Value,scene,npc,instance,branch),
                scene == 6 ? Act.RequestSettlement : Act.Advanced);
        }
        void TravelPair(int destination, long exit, long pop)
        {
            var sample = History.First(e => e.Evidence.Observation is Crossing c && c.Exit == exit);
            var arrival = History.First(e => e.Evidence.Observation is Landed l && l.Exit == exit);
            Pair(sample.Host.Feet,new Crossing(Travel.Walk,exit,destination,pop,visits+1,true),Act.Opened);
            visits++;
            zone = destination;
            Pair(arrival.Host.Feet,new Landed(runs[0].Ticket!.Value,Travel.Walk,exit,pop,true,true),Act.Advanced);
        }
        Speak(0,0,Result.OfferConfirmed);
        Speak(0,1,Result.QuestAccepted);
        Speak(1,2,Result.DialogueEnded);
        TravelPair(339,4387469,4323020);
        var at = History.First(e => e.Evidence.Observation is StartIntro).Host.Feet;
        Pair(at,new StartIntro(runs[0].Arrival!.Value,Origin.Territory,3,414),Act.Opened);
        Pair(at,new FinishIntro(runs[0].Ticket!.Value,3,414,Playback.Ended,true),Act.Advanced);
        Speak(2,5,Result.DialogueEnded);
        TravelPair(135,4323017,4374794);
        Speak(0,6,Result.RewardConfirmed);
        Assert(starts.All(s=>s.Current==Phase.Offer && s.Revision==0), "immutable starts changed");
        Assert(runs.All(r=>r.Current==Phase.SettlementRequested && r.Revision==16 && r.Ticket==null)
            && settlements == 2, "one settlement request per shortest route");
    }

    private static void Test(JsonElement input)
    {
        var actors = input.GetProperty("actors");
        var plan = input.GetProperty("plan");
        var samples = input.GetProperty("samples");
        Assert(samples.GetArrayLength() is 0 or 2, "expected a full walking pair or no fixture");
        foreach (var who in new[] { new Identity("",Player.Attempt), new Identity(Player.Character,Guid.Empty) })
        {
            try { Start(who,1); throw new InvalidDataException("invalid owner accepted"); }
            catch (ArgumentException) { assertions++; }
        }
        try { Start(Player,0); throw new InvalidDataException("invalid visit accepted"); }
        catch (ArgumentOutOfRangeException) { assertions++; }
        Refuse(new Talk(6,1002579,3882427));
        Refuse(new Cancel(0));
        Refuse(new StartIntro(0, Origin.Territory,3,414));
        Dialogue(actors[0],0,Result.OfferConfirmed,Phase.Accept,true);
        Dialogue(actors[0],1,Result.QuestAccepted,Phase.Gate,true);
        Refuse(new Talk(4,1005529,4505904));
        Dialogue(actors[1],2,Result.DialogueEnded,Phase.WalkIn,false);
        Dialogue(actors[1],4,Result.DialogueEnded,Phase.WalkIn,false);
        Refuse(new StartIntro(flow.Revision,Origin.Territory,3,414));
        Walk(plan[3], samples.GetArrayLength()==0 ? null : samples[0]);
        Intro();
        Refuse(new Talk(7,1005881,4575561));
        Dialogue(actors[2],5,Result.DialogueEnded,Phase.WalkOut,false);
        Dialogue(actors[2],7,Result.DialogueEnded,Phase.WalkOut,false);
        Refuse(new Talk(6,1002579,3882427));
        Walk(plan[6], samples.GetArrayLength()==0 ? null : samples[1]);
        Dialogue(actors[0],6,Result.RewardConfirmed,Phase.SettlementRequested,true);
        Refuse(new Talk(6,1002579,3882427));
        Assert(requests == 1 && repeats == 2 && cancellations == 7, "unexpected branch counts");
        Assert(Sequence.SequenceEqual(new[]{"scene-0","scene-1","scene-2","walk-135-339","scene-3-cutscene-414",
            "scene-5","walk-339-135","scene-6"}), "route mismatch");
        ParallelCleanRoutes(actors);
    }

    public static int Main()
    {
        try
        {
            using var doc = JsonDocument.Parse(Console.In.ReadToEnd());
            Test(doc.RootElement);
            Console.WriteLine(JsonSerializer.Serialize(new
            {
                status = "PASS", modelOnly = true, liveClient = false, ui8al = "OPEN",
                assertions, rejected, replays, repeats, cancellations, settlementRequests = requests,
                additionalCleanRoutes = 2, requestsPerCleanRoute = 1,
                visitSamples = doc.RootElement.GetProperty("samples").GetArrayLength(), sequence = Sequence
            }));
            return 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine(ex);
            return 1;
        }
    }
}
