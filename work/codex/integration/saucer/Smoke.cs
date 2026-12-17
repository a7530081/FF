using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

var passed = 0;
var failed = 0;
void Check(bool ok, string message)
{
    if (ok) passed++;
    else { failed++; Console.Error.WriteLine("FAIL: " + message); }
}
if (args.Length is not (2 or 3) || args.Length == 3 && args[2] != "--writer-fault")
    throw new ArgumentException("Expected project root, isolated output directory and optional --writer-fault");
GoldSaucerChecks.Run(args[0], Check);
SaucerServiceChecks.Run(args[0], args[1], Check);
try { Counters(args[0], args[1], Check); }
catch (Exception e) { Check(false, "Counter check: " + e.GetType().Name + " " + e.Message); }
try { WalletBoundaries(args[0], args[1], Check); }
catch (Exception e) { Check(false, "Wallet boundary check: " + e.GetType().Name + " " + e.Message); }
if (args.Length == 3)
{
    if (!OperatingSystem.IsWindows()) throw new PlatformNotSupportedException("This test requires Windows file sharing.");
    try { WriterFault(args[0], args[1], Check); }
    catch (Exception e) { Check(false, "Writer fault check: " + e.GetType().Name + " " + e.Message); }
}
Console.WriteLine($"Saucer: {passed} passed, {failed} failed");
return failed == 0 ? 0 : 1;

static void Counters(string root, string scratch, Action<bool,string> check)
{
    var counters = SaucerCounters.Load(root, _ => { }) ?? throw new InvalidDataException("missing counters");
    Vector3 desk = new(-58.8739f,1.6f,27.6345f), broker = new(-49.2812f,1.6022f,22.2194f);
    check(Vector3.DistanceSquared(counters.Exchange, desk) < 1e-6f &&
        Vector3.DistanceSquared(counters.Lottery, broker) < 1e-6f, "Both reviewed placements load");
    foreach (var op in new[] {"mgp.exchange", "mini.open", "mini.reveal", "mini.settle"})
    {
        var here = op == "mgp.exchange" ? desk : broker;
        var other = op == "mgp.exchange" ? broker : desk;
        check(counters.Near(op,144,here) && !counters.Near(op,144,other) && !counters.Near(op,388,here),
            op + " checks counter and territory");
        check(counters.Near(op,144,here + 4f * Vector3.UnitX) &&
            !counters.Near(op,144,here + 4.01f * Vector3.UnitX) &&
            !counters.Near(op,144,here + 4.01f * Vector3.UnitY) &&
            !counters.Near(op,144,new Vector3(float.NaN,here.Y,here.Z)), op + " enforces 3D boundary");
    }
    check(!counters.Near("unknown",144,desk) && !counters.Near("mgp-sync",144,desk),
        "Counter validation permits only the four wallet writes");

    // A deliberately small chart exercises failure modes without copying a map.
    static JsonObject Counter(int id, int npc, int handler, Vector3 v) => new()
    {
        ["instanceId"]=id, ["enpcBaseId"]=npc, ["position"]=new JsonArray(v.X,v.Y,v.Z),
        ["levelRow"]=new JsonObject { ["row"]=id, ["match"]="instanceId", ["territory"]=144, ["distance"]=0 },
        ["spawn"]=new JsonObject { ["policy"]="standing" },
        ["handlers"]=new JsonArray(new JsonObject { ["kind"]="CustomTalk", ["handlerId"]=handler })
    };
    var one = Counter(5580999,1011038,721136,desk);
    var two = Counter(5126537,1010445,721122,broker);
    bool Trial(Action<JsonArray>? disturb, bool write = true)
    {
        var dir = Path.Combine(scratch, "counter-" + Guid.NewGuid().ToString("N"));
        if (Path.Exists(dir)) throw new IOException("Counter probe requires an empty directory");
        if (write)
        {
            var folder = Directory.CreateDirectory(Path.Combine(dir, "data", "original-client", "npcs"));
            var rows = new JsonArray(one.DeepClone(),two.DeepClone());
            disturb?.Invoke(rows);
            using var stream = new FileStream(Path.Combine(folder.FullName, "144.json"), FileMode.CreateNew);
            JsonSerializer.Serialize(stream, new { schema="original-client-npcs/1", territory=144, bg="w1eb", npcs=rows });
        }
        int warnings = 0;
        var result = SaucerCounters.Load(dir, _ => warnings++);
        return write && disturb == null ? result != null && warnings == 0 : result == null && warnings == 1;
    }
    check(Trial(null), "Synthetic layout control");
    check(Trial(null,false), "Missing placement source disables the desks");
    check(Trial(r => r.Add(r[0]!.DeepClone())), "Duplicate desk");
    check(Trial(r => r.RemoveAt(1)), "Missing broker");
    check(Trial(r => r[0]!["enpcBaseId"]=1010445), "Desk identity mismatch");
    check(Trial(r => r[1]!["handlers"]![0]!["handlerId"]=721136), "Wrong dialogue handler");
    check(Trial(r => r[0]!["levelRow"]!["territory"]=388), "Mismatched placement territory");
    check(Trial(r => r[1]!["position"]![1]=8), "Wrong height");
    check(Trial(r => r[0]!["spawn"]!["policy"]="conditional"), "Conditional desk");
    check(Trial(r => r[1]!["position"]=new JsonArray(1,2)), "Malformed placement");
}

static string Seed(string scratch, object careers)
{
    var dir = Path.Combine(scratch, "saucer-test-" + Guid.NewGuid().ToString("N"));
    if (Path.Exists(dir)) throw new IOException("Wallet probe requires an empty directory");
    Directory.CreateDirectory(dir);
    var path = Path.Combine(dir, "synthetic.json");
    var payload = JsonSerializer.Serialize(new { schemaVersion = 1, careers });
    var sha256 = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(payload)));
    using var file = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None);
    JsonSerializer.Serialize(file, new { version = 1, payload, sha256 });
    return path;
}

static void WalletBoundaries(string root, string scratch, Action<bool,string> check)
{
    const int limit = 9_999_999;
    var careers = new Dictionary<string, object>();
    var ticket = Guid.NewGuid().ToString("N");
    int[] settled = [65970,66024];
    void Add(string id, int balance, bool opened = false) => careers.Add(id, new
    {
        characterId = id, ownerId = "owner", selectedJobId = "THM", gil = 5000L,
        progress = new { THM = new JobProgress() }, unlockedJobs = new[] { "THM" },
        clientQuests = new { completed = settled }, rewardedQuestIds = settled,
        clientSaucer = new ClientSaucerState { Balance = balance, TicketId = opened ? ticket : null,
            Day = DateOnly.FromDateTime(DateTime.UtcNow.AddDays(-2)).DayNumber,
            Used = opened ? 1 : 0, Numbers = opened ? [1,2,3,4,0,0,0,0,0] : [] }
    });
    Add("exchange", 499);
    Add("eligible", limit - 10_000 + 10);
    Add("overflow", limit - 10_000 + 11);
    Add("prize", limit - 10_000, true);
    Add("bad", limit + 1);
    var path = Seed(scratch, careers);
    var jobs = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
    using var runs = new RunService(jobs, path, saveMode: SaveMode.Deferred);
    int n = 0;
    Operation Op(string id) => new($"guard-{++n}", "owner", id);
    static bool Refused(string code, Action change)
    {
        try { change(); return false; }
        catch (RuleException e) { return e.Code == code; }
    }
    check(Refused("exchange-limit", () => runs.SaucerOperate(Op("exchange"), 144, "mgp.exchange", 0, 2)) &&
        runs.SaucerSync(Op("exchange")) is { Balance:499, Gil:5000, Revision:0 } &&
        runs.SaucerOperate(Op("exchange"), 144, "mgp.exchange", 0, 1) is { Balance:500, Gil:4990, Revision:1 },
        "Exchange caps the total, retains partial holdings and bills ten gil");
    check(runs.SaucerOperate(Op("eligible"), 144, "mini.open", 0) is { Balance:9_989_999, UsedToday:1 },
        "Ticket may reserve the last ten thousand points of headroom");
    check(Refused("mgp-overflow", () => runs.SaucerOperate(Op("overflow"), 144, "mini.open", 0)) &&
        runs.SaucerSync(Op("overflow")) is { Balance:9_990_010, UsedToday:0, TicketId:null, Revision:0 },
        "One point short of headroom neither debits nor consumes daily quota");
    check(runs.SaucerOperate(Op("prize"), 144, "mini.settle", 0, 0, ticket) is
        { Balance:limit, Payout:10_000, Total:6, UsedToday:0 } &&
        runs.SaucerSync(Op("prize")) is { Balance:limit, TicketId:null, Revision:1 },
        "Carry-over settlement at the exact wallet ceiling consumes no new ticket");
    check(Refused("invalid-saucer-state", () => runs.SaucerSync(Op("bad"))),
        "Wallet greater than its ceiling is not accepted");
}

// Windows-only integration probe. Temporarily deny replacement of a uniquely
// created synthetic ledger. No hook or fault-injection path in the service.
static void WriterFault(string root, string scratch, Action<bool,string> check)
{
    var actor = new
    {
        characterId = "test", ownerId = "owner", selectedJobId = "THM", gil = 30L,
        progress = new { THM = new JobProgress() }, unlockedJobs = new[] { "THM" },
        clientQuests = new { completed = new[] { 65970 } }, rewardedQuestIds = new[] { 65970 }
    };
    var path = Seed(scratch, new { test = actor });
    var jobs = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
    var host = new GoldSaucerHost();
    var previous = Environment.GetEnvironmentVariable(GoldSaucerHost.Switch);
    var oldError = Console.Error;
    using var output = new StringWriter();
    JsonObject Send(RunService runs, string id, bool buy)
    {
        var request = new JsonObject { ["type"] = "saucer-op", ["ctx"] = 17L,
            ["op"] = buy ? "mgp.exchange" : "mgp-sync" };
        if (buy) { request["quantity"] = 3; request["revision"] = 0L; }
        return SaucerServiceHost.Handle(host, runs, _ => new Operation(id, "owner", "test"), 144, request);
    }
    try
    {
        Environment.SetEnvironmentVariable(GoldSaucerHost.Switch, "1");
        using (var runs = new RunService(jobs, path, saveMode: SaveMode.Deferred))
        {
            JsonObject refused;
            JsonObject view;
            bool pending;
            try
            {
                Console.SetError(output);
                using var guard = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read);
                refused = Send(runs, "one", true);
                view = Send(runs, "view", false);
                pending = !runs.WhenDurable(runs.Revision).IsCompleted;
            }
            finally { Console.SetError(oldError); }
            check(output.ToString().Contains("[save-writer]", StringComparison.Ordinal) &&
                (bool?)refused["accepted"] == false &&
                (string?)refused["reason"] == "saucer-persistence-unconfirmed" && refused["persisted"] == null,
                "Synthetic file refused replacement and host withheld confirmation");
            check(pending && (bool?)view["accepted"] == true && (bool?)view["persisted"] == false &&
                (long?)view["balance"] == 3 && (long?)view["gil"] == 0 && (long?)view["revision"] == 1,
                "Pending balance read is never a durability assertion");
            check(runs.WhenDurable(runs.Revision).Wait(TimeSpan.FromSeconds(10)),
                "Pending balance persists after lock release");
            var replay = Send(runs, "one", true);
            check((bool?)replay["persisted"] == true && (long?)replay["balance"] == 3 &&
                (long?)replay["gil"] == 0 && (long?)replay["revision"] == 1,
                "Retry with same operation after recovery charged once");
        }
        using var restored = new RunService(jobs, path, saveMode: SaveMode.WriteThrough);
        var after = Send(restored, "view", false);
        check((bool?)after["persisted"] == false && (long?)after["balance"] == 3 &&
            (long?)after["gil"] == 0 && (long?)after["revision"] == 1 &&
            (string?)Send(restored, "different", true)["reason"] == "stale-saucer-revision",
            "Recovered ledger survives reopen and rejects stale duplicate");
    }
    finally { Environment.SetEnvironmentVariable(GoldSaucerHost.Switch, previous); }
}
