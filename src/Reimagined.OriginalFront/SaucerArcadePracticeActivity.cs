using System.Globalization;
using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

// In-memory timing practice only. No entry fee, currency, quest, achievement or settlement operation.
// The measured station bindings and the illustrative timing profile are deliberately independent.
internal sealed partial class SaucerArcadePracticeActivity : IPracticeActivity
{
    internal const string Switch = "OF_SAUCER_PRACTICE";
    public string MessageType => "saucer-practice-op";

    private const int Basket = 2359297, Crane = 2359298, High = 2359299, Centre = 2359300,
        Mining = 2359301, Logging = 2359302;
    private const int OfferMs = 10_000, HitDelayMs = 180;
    private const string PracticeDirectory = "work/codex/systems/gold-saucer";
    private static bool Enabled => Environment.GetEnvironmentVariable("OF_SAUCER") == "1" &&
        Environment.GetEnvironmentVariable("OF_SAUCER_GAMES") == "1" &&
        Environment.GetEnvironmentVariable(Switch) == "1";

    private readonly object gate = new();
    private readonly ActivityContext context;
    private readonly TimeProvider clock;
    private readonly Func<int> target;
    private readonly Station[] stations;
    private Visit? visit;

    private sealed record Station(int Zone, int Machine, int ObjectId, int Placement, Vector3 Point)
    {
        public bool Near(RoomWarpState here) => Near(here.Territory, here.Feet);
        public bool Near(int territory, Vector3 feet) =>
            territory == Zone && Vector3.DistanceSquared(Point, feet) <= 16f;
        public int Duration => Machine switch { Basket => 30_000, Mining or Logging => 60_000, _ => 15_000 };
        public bool Challenge => Machine is Mining or Logging;
    }

    private sealed record Round(int Difficulty, int Target, long Origin, long LastHit, int Hits = 0, int Points = 0,
        int Gauge = 100, int? Previous = null, string? Grade = null);
    private sealed record Visit(string Owner, string Actor, Station Place, string Ticket, long Start, long Last, Round? Game);
    private sealed record Reply(long ctx, string op, bool accepted, string? reason, object? data = null)
    {
        public string type => "saucer-practice-result";
        public bool practice => true;
    }

    public static SaucerArcadePracticeActivity? Attach(ActivityContext context)
    {
        if (!Enabled) return null;
        try { return new(context, TimeProvider.System, () => RandomNumberGenerator.GetInt32(200, 801)); }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException or
            JsonException or InvalidOperationException or KeyNotFoundException or FormatException or
            ArgumentException or OverflowException or IndexOutOfRangeException)
        {
            context.Log("saucer-practice: rejected sources (" + e.GetType().Name + ")");
            return null;
        }
    }

    private SaucerArcadePracticeActivity(ActivityContext ctx, TimeProvider clock, Func<int> target)
    {
        context = ctx;
        this.clock = clock;
        this.target = target;
        stations = ReadStations(ctx.Project);
    }

    private static Station[] ReadStations(string root)
    {
        // Read the existing numeric evidence only. The source paths are fixed by this code.
        JsonDocument Evidence(string folder, string expected)
        {
            var file = new FileInfo(Path.Combine(root, PracticeDirectory, folder, "verified.json"));
            if (!file.Exists || file.Length is < 1 or > 500000 || file.Attributes.HasFlag(FileAttributes.ReparsePoint))
                throw new InvalidDataException("station-file");
            var text = File.ReadAllText(file.FullName, new UTF8Encoding(false, true))
                .Replace("\r\n", "\n", StringComparison.Ordinal);
            if (Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text))) != expected)
                throw new InvalidDataException("station-digest");
            return JsonDocument.Parse(text);
        }
        using var main = Evidence("round25-event","D612D04D7D007BAB74A3B5A89956505023FD569F6D85B636E4AA05934211B6D7");
        using var extra = Evidence("round25-challenge","6BA3810F0E373F7DDE505DA5FF023DEACE566CD86CC34D62EF37401D4ACCF25B");
        var mainBindings = main.RootElement.GetProperty("catalog").GetProperty("machines");
        var extraBindings = extra.RootElement.GetProperty("machines");
        var result = new Dictionary<int,Station>();
        for (int machine = Basket; machine <= Logging; machine++)
        {
            bool challenge = machine is Mining or Logging;
            var doc = challenge ? extra.RootElement : main.RootElement;
            var binding = (challenge ? extraBindings : mainBindings).GetProperty(machine.ToString(CultureInfo.InvariantCulture));
            var id = binding.GetProperty("object").GetInt32();
            var ids = binding.GetProperty("placements");
            if (ids.GetArrayLength() != 2) throw new InvalidDataException("station-count");
            foreach (var item in ids.EnumerateArray())
            {
                int placement = item.GetInt32();
                var row = doc.GetProperty("points").EnumerateArray().Single(x =>
                    x.GetProperty(challenge ? "placement" : "instance").GetInt32() == placement);
                if (row.GetProperty("object").GetInt32() != id || row.GetProperty("kind").GetInt32() != 45 ||
                    row.GetProperty("include").GetInt32() != 97642 ||
                    row.GetProperty("layer").GetInt32() != (challenge ? 109831 : 105800) ||
                    (challenge ? row.GetProperty("zone").GetInt32()!=388 : row.GetProperty("file").GetString()!="planmap"))
                    throw new InvalidDataException("station-binding");
                var p = row.GetProperty("xyz");
                var point = new Vector3(p[0].GetSingle(),p[1].GetSingle(),p[2].GetSingle());
                if (p.GetArrayLength() != 3 || !float.IsFinite(point.LengthSquared()))
                    throw new InvalidDataException("station-position");
                result.Add(placement,new(challenge ? 388 : 144,machine,id,placement,point));
            }
        }
        return result.Values.ToArray();
    }

    // An offer is not a game. It cannot interrupt another active practice.
    public bool InProgress { get { lock (gate) return visit?.Game != null; } }
    public void Moved(int territory, Vector3 feet)
    {
        lock (gate)
            if (visit != null && !visit.Place.Near(territory, feet)) visit = null;
    }
    public void ResetSession() { lock (gate) visit = null; }

    private static long Number(JsonNode? n)
    {
        if (n is JsonValue v)
        {
            if (v.TryGetValue<long>(out var l)) return l;
            if (v.TryGetValue<int>(out var i)) return i;
        }
        return -1;
    }

    private static string Text(JsonNode? n) =>
        n is JsonValue v && v.TryGetValue<string>(out var value) && value is {Length:<=32} ? value : "";

    private static string NewTicket() => Guid.NewGuid().ToString("N");
    private int Millis(long start, long now) => (int)Math.Min(int.MaxValue,clock.GetElapsedTime(start,now).TotalMilliseconds);

    public object Handle(JsonObject message)
    {
        lock (gate)
        {
            long ctx = 0;
            string op = "";
            try
            {
                if (message is null) return new Reply(ctx,op,false,"bad-message");
                var supplied = Number(message["ctx"]);
                ctx = Math.Max(0,supplied);
                op = Text(message["op"]);
                if (op is not ("status" or "start" or "hit" or "leave")) op = "";
                if (!Enabled) { visit=null; return new Reply(ctx,op,false,"saucer-practice-disabled"); }
                if (supplied < 0 || op.Length == 0 || Text(message["type"])!=MessageType ||
                    message.Count is <3 or >5 ||
                    message.Any(p=>p.Key switch
                    {
                        "type" or "op" or "ctx" => false,
                        "ticket" => op=="status",
                        "difficulty" => op!="start",
                        _ => true
                    }) || op!="status" && Text(message["ticket"]).Length!=32)
                    return new Reply(ctx,op,false,"bad-message");
                return Act(ctx,op,message);
            }
            catch (Exception ex) when (ex is not OutOfMemoryException)
            {
                visit=null;
                context.Log("saucer-practice: unavailable (" + ex.GetType().Name + ")");
                return new Reply(ctx,op,false,"saucer-practice-unavailable");
            }
        }
    }

    private Reply Act(long ctx,string op,JsonObject message)
    {
        Reply No(string reason) => new(ctx,op,false,reason);
        Reply Stop(string reason) { visit=null; return No(reason); }
        Reply Yes(object data) => new(ctx,op,true,null,data);
        var actor = context.Current();
        var here = context.Location();
        var id = context.Op("saucer-practice");
        if (string.IsNullOrWhiteSpace(id.OwnerId) || string.IsNullOrWhiteSpace(id.CharacterId) ||
            actor.OwnerId!=id.OwnerId || actor.CharacterId!=id.CharacterId ||
            visit is {} previous && (previous.Owner!=id.OwnerId || previous.Actor!=id.CharacterId))
            return Stop("character-changed");
        if (!here.CompletedQuests.Contains(65970) || actor.ClientQuests?.Completed.Contains(65970)!=true ||
            !actor.RewardedQuestIds.Contains(65970)) return Stop("saucer-locked");
        if (here.InCombat || here.InDuty || here.DeathReturning || here.Mounted || here.ZonePending ||
            actor.ActiveRunId!=null || actor.ClientSaucer is {Arcade:not null} or {TicketId:not null})
            return Stop("saucer-busy");
        if (here.Territory is not (144 or 388) || !float.IsFinite(here.Feet.LengthSquared()))
            return Stop("wrong-location");

        var now = clock.GetTimestamp();
        if (visit is {} active)
        {
            if (!active.Place.Near(here)) return Stop("left-station");
            if (now<active.Last) return Stop("clock-reversed");
            if (op!="status" && Text(message["ticket"])!=active.Ticket) return No("stale-ticket");
            if (Millis(active.Start,now)>=(active.Game==null ? OfferMs : active.Place.Duration))
            {
                visit=null;
                if (active.Game==null) return No("expired-offer");
                var summary = Summary(active,"timeout");
                return op=="status" ? Yes(summary) : new Reply(ctx,op,false,"expired-round",summary);
            }
            visit=active with {Last=now};
        }

        if (op=="status")
        {
            if (visit==null)
            {
                var near = stations.Where(s=>s.Near(here)).ToArray();
                if (near.Length!=1) return No("unique-station-required");
                visit = new(id.OwnerId,id.CharacterId,near[0],NewTicket(),now,now,null);
            }
            return Yes(View(visit,now));
        }
        if (visit is not {} current) return No("stale-ticket");
        if (op=="leave")
        {
            visit=null;
            return Yes(new { phase="left" });
        }
        var station = current.Place;
        if (op=="start")
        {
            if (current.Game!=null) return No("round-running");
            long tier = Number(message["difficulty"]);
            if (station.Challenge ? tier is <0 or >2 : message.ContainsKey("difficulty")) return No("bad-difficulty");
            var next = new Round((int)tier,station.Machine is Basket or Logging or Mining ? target() : 0,now,now);
            visit=current with {Ticket=NewTicket(),Start=now,Game=next};
            return Yes(View(visit,now));
        }
        if (current.Game is not {} game) return No("not-started");
        if (Millis(game.LastHit,now)<HitDelayMs) return No("too-soon");
        var updated = Hit(station,game,now);
        if (updated.Grade!=null && (station.Machine!=Basket && (!station.Challenge || updated.Gauge==0 ||
            updated.Hits>=Limit(station,updated))))
        {
            visit=null;
            return Yes(Summary(current with {Game=updated},"complete"));
        }
        visit=current with {Ticket=NewTicket(),Game=updated};
        return Yes(View(visit,now));
    }

    // Practice calibration only (0..1000). The source provides the categories and difficulty
    // counts, not a measured animation curve or a monetary quote.
    private static int Limit(Station s,Round g) => s.Machine==Mining ? 4+g.Difficulty : 10;
    private static int SweepMs(Station s,Round g) => s.Machine switch
    {
        High => 900, Centre => 850, Crane => 2_000,
        Logging => g.Difficulty switch { 0=>580, 1=>900, _=>1_350 },
        Mining => 1_100, _ => 1_000
    };

    private int Meter(Station s,Round g,long now)
    {
        int t = Millis(g.Origin,now);
        int step = SweepMs(s,g);
        if (s.Machine==Crane) return Math.Min(1000,t*1000/step);
        int pass = t%(2*step);
        return (pass<=step ? pass : 2*step-pass)*1000/step;
    }

    private const int BigX=300, BigY=700, BigRadius=145, SmallX=760, SmallY=350, SmallRadius=70;
    private static int DistanceSquared(int x,int y,int cx,int cy) => (x-cx)*(x-cx)+(y-cy)*(y-cy);
    private static string Grade(int difference) => difference switch
    {
        <=35 => nameof(SaucerArcadeResult.Excellent),
        <=100 => nameof(SaucerArcadeResult.Fine),
        <=200 => nameof(SaucerArcadeResult.Good),
        _ => "Miss"
    };

    private Round Hit(Station s,Round game,long now)
    {
        var p = Meter(s,game,now);
        var fresh = game with {LastHit=now,Previous=p,Hits=game.Hits+1};
        switch (s.Machine)
        {
            case Basket:
                bool success = Math.Abs(p-game.Target)<=65;
                return fresh with {Points=game.Points+(success ? 1 : 0),Grade=success ? nameof(SaucerArcadeResult.Basket) : "Miss",
                    Target=target(),Origin=now};
            case Crane:
                if (game.Previous is not {} x) return fresh with {Origin=now};
                return fresh with {Grade=DistanceSquared(x,p,SmallX,SmallY)<=SmallRadius*SmallRadius ?
                    nameof(SaucerArcadeResult.SmallBall) :
                    DistanceSquared(x,p,BigX,BigY)<=BigRadius*BigRadius ? nameof(SaucerArcadeResult.LargeBall) : "Miss"};
            case High: return fresh with {Grade=Grade(1000-p)};
            case Centre: return fresh with {Grade=Grade(Math.Abs(500-p))};
            case Mining:
            case Logging:
                string grade=Grade(Math.Abs(game.Target-p));
                int damage=grade switch
                {
                    nameof(SaucerArcadeResult.Excellent)=>100,
                    nameof(SaucerArcadeResult.Fine)=>40,
                    nameof(SaucerArcadeResult.Good)=>15,
                    _=>0
                };
                return fresh with {Grade=grade,Gauge=Math.Max(0,game.Gauge-damage)};
            default: throw new InvalidDataException("practice-machine");
        }
    }

    private object View(Visit v,long now)
    {
        var s=v.Place;
        var g=v.Game;
        return new
        {
            phase = g==null ? "offer" : s.Machine==Crane ? g.Hits==0 ? "x" : "y" : "running",
            machine=s.Machine, placement=s.Placement, objectId=s.ObjectId,
            ticket=v.Ticket, leftMs=(g==null ? OfferMs : s.Duration)-Millis(v.Start,now),
            difficulty=s.Challenge ? g?.Difficulty : null,
            sweepMs=g==null ? null : (int?)SweepMs(s,g),
            meter=g==null ? null : (int?)Meter(s,g,now),
            target=s.Machine switch { Basket=>g?.Target, High=>1000, Centre=>500, _=>null },
            balls=s.Machine==Crane ? new[]{new{x=BigX,y=BigY,r=BigRadius}, new{x=SmallX,y=SmallY,r=SmallRadius}} : null,
            previous=g?.Previous, grade=g?.Grade, attempts=g?.Hits,
            attemptsLeft=s.Challenge && g!=null ? Limit(s,g)-g.Hits : (int?)null,
            points=s.Machine==Basket ? g?.Points : null, gauge=s.Challenge ? g?.Gauge : null
        };
    }

    private static object Summary(Visit v,string end)
    {
        var g=v.Game!;
        int machine=v.Place.Machine;
        return new
        {
            phase="ended", end, machine, placement=v.Place.Placement, attempts=g.Hits,
            points=machine==Basket ? (int?)g.Points : null,
            band=machine==Basket ? g.Points switch { 0=>0, <=2=>1, <=4=>2, _=>3 } : (int?)null,
            grade=machine==Basket ? (g.Points>0 ? nameof(SaucerArcadeResult.Basket) : "Miss") :
                !v.Place.Challenge && end=="timeout" ? "Miss" : g.Grade,
            gauge=v.Place.Challenge ? (int?)g.Gauge : null,
            cleared=v.Place.Challenge ? g.Gauge==0 : (bool?)null
        };
    }
}
