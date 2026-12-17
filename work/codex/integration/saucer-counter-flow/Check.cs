#if SAUCER_CHECKS_ONLY
using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

// Compiled only in this runner so private host state does not need a public setter.
// Never enter Program.Main, start a listener, or add a test-only branch to the product.
public sealed partial class Bridge
{
    internal bool CounterZoneRegistered => territories.Map(144) != null;
    internal long CounterRevision => runs.Revision;
    internal RoomWarpState CounterState => RoomWarpNow();

    internal void CounterAtDesk(bool realMap)
    {
        if (!a.SelfTest || a.Port != 0 || fields.Present(CharacterId) || InDuty)
            throw new InvalidDataException("This fixture requires an isolated town.");
        if (realMap) EnterTerritory(144);
        else
        {
            // The supplied NPC table does not make an unregistered map playable.
            // Exercise the actual denial first. Set a synthetic *town context* only
            // for testing the desk handler, never to report an arrival or save a location.
            if (CounterZoneRegistered) throw new InvalidDataException("Unexpected map");
            if (territory != 144)
            {
                try
                {
                    EnterTerritory(144);
                    throw new InvalidDataException("Unregistered map was entered");
                }
                catch (ArgumentException ex) when (ex.Message == "territory not served: 144") { }
                territory = 144;
            }
        }
    }

    internal void CounterMissingData()
    {
        if (saucerCounters == null || !a.SelfTest || a.Port != 0)
            throw new InvalidDataException("Expected isolated host and registered counters");
        // Simulate absence of the static NPC table without touching the real map.
        saucerCounters = SaucerCounters.Load(a.StateDir, _ => { });
        if (saucerCounters != null) throw new InvalidDataException("Unexpected counter fixture");
    }

    internal void CounterReturn(bool returning) => deathReturning = returning;
}

internal static class SaucerCounterCheck
{
    private const int Zone = 144;
    private const string Actor = "counter-synthetic";
    private const string Denied = "saucer-unavailable";
    private const string Far = "saucer-counter-required";
    private const string Stale = "stale-saucer-revision";
    private const string Change = "mgp.exchange";
    private const string Buy = "mini.open";
    private const string Scratch = "mini.reveal";
    private const string Finish = "mini.settle";
    private static string project = "";
    private static string fresh = "";
    private static Vector3 exchange, ticket;
    private static long serial = (1L << 51) + 20;
    private static int checks, changes, denials;
    private static bool? registered;
    private static readonly string ProcessRun = Guid.NewGuid().ToString("N");
    private static int StartingDay() => DateOnly.FromDateTime(DateTime.UtcNow.AddHours(-15)).DayNumber;
    private static readonly int FirstDay = StartingDay();
    private static int ticketDay = FirstDay;

    // A daily reset can occur between two bridge processes. It may release
    // today's allowance but must not mutate the active ticket or the ledger.
    private static bool Equivalent(JsonObject left, JsonObject right)
    {
        if (JsonNode.DeepEquals(left, right)) return true;
        if (StartingDay() <= ticketDay || (int?)left["usedToday"] != 1 || (int?)right["usedToday"] != 0) return false;
        var afterReset = left.DeepClone().AsObject();
        afterReset["usedToday"] = 0;
        return JsonNode.DeepEquals(afterReset, right);
    }

    private static void EndPhase(string phase, string id, JsonObject wallet)
    {
        // This checkpoint only contains the last public, masked response and the
        // synthetic receipt reference. The next host gets no hints from it.
        using var file = new FileStream(Path.Combine(fresh, phase + ".json"), FileMode.CreateNew, FileAccess.Write, FileShare.None);
        JsonSerializer.Serialize(file, new { phase, processRun = ProcessRun, ticketDay, id, wallet, checks, changes, denials, registered, serial });
    }

    private static (string Id, JsonObject Wallet) Previous(string phase)
    {
        var previous = JsonNode.Parse(File.ReadAllBytes(Path.Combine(fresh, phase + ".json")))!.AsObject();
        checks = (int)previous["checks"]!;
        changes = (int)previous["changes"]!;
        denials = (int)previous["denials"]!;
        registered = (bool)previous["registered"]!;
        serial = (long)previous["serial"]!;
        ticketDay = (int)previous["ticketDay"]!;
        Check((string?)previous["phase"] == phase && (string?)previous["processRun"] != ProcessRun, "New host process");
        return ((string)previous["id"]!, previous["wallet"]!.AsObject());
    }
    private static void Check(bool ok, string question)
    {
        if (!ok) throw new InvalidDataException(question);
        checks++;
    }

    private static string Seed(string name, int[] complete, int[] paid, bool mounted = false)
    {
        var dir = Path.Combine(fresh, name);
        if (Path.Exists(dir)) throw new InvalidDataException("Scenario must be new");
        Directory.CreateDirectory(dir);
        var careers = new Dictionary<string,object>
        {
            [Actor] = new
            {
                ownerId = Bridge.Owner, characterId = Actor, selectedJobId = "THM",
                progress = new { THM = new JobProgress { Level = 24 } }, unlockedJobs = new[] { "THM" },
                gil = 5200, clientQuests = new { completed = complete }, rewardedQuestIds = paid,
                clientTravel = new ClientTravelState { Mounted = mounted ? 1 : 0 }
            }
        };
        var payload = JsonSerializer.Serialize(new { schemaVersion = 1, careers });
        var sha256 = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(payload)));
        using var f = new FileStream(Path.Combine(dir, "careers.json"), FileMode.CreateNew, FileAccess.Write, FileShare.None);
        JsonSerializer.Serialize(f, new { version = 1, payload, sha256 });
        return dir;
    }

    private static Bridge Boot(string name, int zone = 130, bool combat = false, bool duty = false)
    {
        Environment.SetEnvironmentVariable("OF_DUTY", duty ? "1" : null);
        var bridge = new Bridge(new Args(project, name, 0, zone, combat, 0, true, "Counter", combat,
            ClientTimed: false, NativeMove: false));
        try
        {
            bridge.Load();
            Check(bridge.CharacterId == Actor, "Synthetic career selected");
            registered ??= bridge.CounterZoneRegistered;
            Check(registered == bridge.CounterZoneRegistered, "Territory catalog changed");
            var start = Send(bridge, new { type = "hello" });
            var entered = start.Single(r => (string?)r["type"] == "entered");
            Check((int?)entered["territory"] == zone && bridge.CounterState.ZonePending, "Host load and hello");
            return bridge;
        }
        catch
        {
            bridge.Dispose();
            throw;
        }
    }

    private static List<JsonObject> Send(Bridge b, object message)
    {
        b.Handle(JsonNode.Parse(JsonSerializer.Serialize(message))!.AsObject());
        return b.Drain().Select(m => JsonNode.Parse(m)!.AsObject()).ToList();
    }

    private static void Ready(Bridge b)
    {
        Send(b, new { type = "ready" });
        Check(!b.CounterState.ZonePending, "Ready after zone arrival");
    }

    private static void Position(Bridge b, Vector3 p)
    {
        Send(b, new { type = "pos", x = (double)p.X, y = (double)p.Y, z = (double)p.Z, rot = 0d });
        Check(Vector3.DistanceSquared(b.CounterState.Feet, p) < .000001f, "Bridge position changed");
    }

    private static JsonObject Query(Bridge bridge, string op, object? args = null, long? context = null)
    {
        var ctx = context ?? ++serial;
        var body = JsonSerializer.SerializeToNode(args)?.AsObject() ?? new JsonObject();
        body["type"] = "saucer-op";
        body["op"] = op;
        body["ctx"] = ctx;
        var all = Send(bridge, body);
        var answers = all.Where(x => (string?)x["type"] == "saucer-result").ToArray();
        Check(answers.Length == 1 && (long?)answers[0]["ctx"] == ctx && (string?)answers[0]["op"] == op,
            "Single, correctly correlated reply " + op);
        return answers[0];
    }

    private static JsonObject Sync(Bridge bridge)
    {
        long before = bridge.CounterRevision;
        var r = Query(bridge, "mgp-sync");
        Check((bool?)r["accepted"] == true && (bool?)r["persisted"] == false && (int?)r["item"] == 29 &&
              before == bridge.CounterRevision, "Read-only sync never certifies a write");
        r.Remove("ctx");
        return r;
    }

    private static void Deny(Bridge b, string op, object args, string reason, long? ctx = null)
    {
        long before = b.CounterRevision;
        var wallet = Sync(b);
        var r = Query(b, op, args, ctx);
        Check((bool?)r["accepted"] == false && (string?)r["reason"] == reason &&
              r["balance"] == null && r["id"] == null && r["cells"] == null && r["payout"] == null,
              $"Denied {op}, wanted {reason}, received {r["reason"]}");
        Check(Equivalent(wallet, Sync(b)) && before == b.CounterRevision,
              $"Denied {op} did not affect wallet or character");
        denials++;
    }

    private static JsonObject Commit(Bridge b, string op, object args, int expectedAfter)
    {
        long context = ++serial;
        var r = Query(b, op, args, context);
        Check((bool?)r["accepted"] == true && (long?)r["revision"] == expectedAfter &&
              (bool?)r["persisted"] == true, $"Commit {op}, {r["reason"]}");
        // Replay the same UI request id and a fresh one. The first accepted write
        // must be durable and both client retries must observe a stale wallet.
        Deny(b, op, args, Stale, context);
        Deny(b, op, args, Stale);
        var s = Sync(b);
        Check(new[] { "gil", "balance", "revision" }.All(k => JsonNode.DeepEquals(s[k], r[k])) &&
              (JsonNode.DeepEquals(s["usedToday"], r["usedToday"]) ||
               StartingDay() > ticketDay && (int?)r["usedToday"] == 1 && (int?)s["usedToday"] == 0),
            "Read after acknowledged write " + op);
        if (op != Finish)
            Check(JsonNode.DeepEquals(s["cells"], r["cells"]) && JsonNode.DeepEquals(s["id"], r["id"]),
                "Read after purchase or reveal " + op);
        changes++;
        return r;
    }

    private static void AllWrites(Bridge b, string rejection)
    {
        string id = Guid.Empty.ToString("N");
        Deny(b, Change, new { revision = 0, quantity = 1 }, rejection);
        Deny(b, Buy, new { revision = 0 }, rejection);
        Deny(b, Scratch, new { revision = 0, id, cell = 0 }, rejection);
        Deny(b, Finish, new { revision = 0, id, line = 1 }, rejection);
    }

    private static int[] Places(JsonObject r, int revealed)
    {
        var cells = r["cells"]!.AsArray().Select(c => (int)c!).ToArray();
        var known = cells.Where(c => c != 0).ToArray();
        Check(cells.Length == 9 && known.Length == revealed && known.Distinct().Count() == revealed &&
              known.All(n => n is >= 1 and <= 9), "Only revealed, non-repeating cells");
        return cells;
    }

    private static void CloseWindow(Bridge b)
    {
        var before = Sync(b);
        Send(b, new { type = "event-abort", handler = 721122, reason = "command" });
        Check(Equivalent(before, Sync(b)), "Event abort does not refund or forfeit the ticket");
        Deny(b, "mini.cancel", new { revision = (long)before["revision"]!, id = (string?)before["id"] }, "unknown-op");
    }

    private static void TestGates()
    {
        int[] done = [65970,66024];
        using (var b = Boot(Seed("missing", done, done)))
        {
            Ready(b);
            b.CounterAtDesk(registered!.Value);
            b.CounterMissingData();
            Position(b, exchange);
            Deny(b, Change, new { revision = 0, quantity = 1 }, Far);
            Position(b, ticket);
            Deny(b, Buy, new { revision = 0 }, Far);
            Deny(b, Scratch, new { revision = 0, cell = 1, id = Guid.Empty.ToString("N") }, Far);
            Deny(b, Finish, new { revision = 0, line = 1, id = Guid.Empty.ToString("N") }, Far);
        }
        Environment.SetEnvironmentVariable("OF_SAUCER", null);
        using (var b = Boot(Seed("off", done, done)))
        {
            Ready(b);
            b.CounterAtDesk(registered!.Value);
            Position(b, exchange);
            var before = b.CounterRevision;
            foreach (string op in new[] { "mgp-sync", Change, Buy, Scratch, Finish })
            {
                var r = Query(b, op, new { revision = 0, quantity = 5 });
                Check((bool?)r["accepted"] == false && (string?)r["reason"] == "saucer-disabled" &&
                      r["balance"] == null && r["id"] == null && b.CounterRevision == before,
                    "Disabled service does not expose a ledger");
                denials++;
            }
        }
        Environment.SetEnvironmentVariable("OF_SAUCER", "1");
        using (var b = Boot(Seed("locked", done, [])))
        {
            Ready(b);
            b.CounterAtDesk(registered!.Value);
            Position(b, exchange);
            Deny(b, Change, new { revision = 0, quantity = 1 }, "saucer-locked");
            Position(b, ticket);
            Deny(b, Buy, new { revision = 0 }, "saucer-locked");
        }
        using (var b = Boot(Seed("intro-only", done, [65970])))
        {
            Ready(b);
            b.CounterAtDesk(registered!.Value);
            Position(b, exchange);
            Commit(b, Change, new { revision = 0, quantity = 15 }, 1);
            Position(b, ticket);
            Deny(b, Buy, new { revision = 1 }, "mini-locked");
        }
        using (var b = Boot(Seed("ride", done, done, true)))
        {
            Ready(b);
            b.CounterAtDesk(registered!.Value);
            Position(b, exchange);
            Check(b.CounterState.Mounted, "Mounted fixture");
            AllWrites(b, Denied);
        }
        using (var b = Boot(Seed("fight", done, done), zone: 140, combat: true))
        {
            Ready(b);
            for (int tick = 0; tick < 15 * 60 && !b.CounterState.InCombat; tick++)
            {
                b.Tick();
                b.Drain();
            }
            Check(b.CounterState is { InCombat: true, InDuty: false, DeathReturning: false, ZonePending: false },
                "Real field in combat");
            AllWrites(b, Denied);
        }
        int[] admitted = [65970, 66024, 65781];
        using (var b = Boot(Seed("duty", admitted, admitted), duty: true))
        {
            Ready(b);
            var list = Send(b, new { type = "duty-op", op = "register", cfc = 4, ctx = ++serial });
            var register = list.Single(x => (string?)x["type"] == "duty-result");
            Check((bool?)register["accepted"] == true, "Duty registration " + register["reason"]);
            var response = Send(b, new { type = "duty-op", op = "commence", answer = "accept", cfc = 4, ctx = ++serial });
            var admit = response.Single(x => (string?)x["type"] == "duty-result");
            Check((bool?)admit["accepted"] == true && b.InDuty, "Duty entrance " + admit["reason"]);
            Ready(b);
            Check(b.CounterState is { InDuty: true, InCombat: false, DeathReturning: false, ZonePending: false },
                "Duty is the only unavailable state");
            AllWrites(b, Denied);
        }
    }

    private static void TestWallet(string phase)
    {
        int[] done = [65970,66024];
        var state = phase == "purchase" ? Seed("wallet", done, done) : Path.Combine(fresh, "wallet");
        var pay = new { quantity = 500, revision = 0 };
        var open = new { revision = 1 };
        JsonObject before;
        string id;
        if (phase == "purchase")
        {
            using var b = Boot(state);
            Ready(b);
            Position(b, exchange);
            Deny(b, Change, pay, Far); // correct coordinates, wrong map
            Position(b, ticket);
            Deny(b, Buy, new { revision = 0 }, Far);
            var initial = Sync(b);
            Check((long?)initial["balance"] == 0 && (long?)initial["gil"] == 5200 && (long?)initial["revision"] == 0 &&
                  (bool?)initial["unlocked"] == true && (bool?)initial["miniUnlocked"] == true, "New wallet");
            Send(b, new { type = "hello" });
            b.CounterAtDesk(registered!.Value);
            Position(b, exchange);
            Check(b.CounterState is { ZonePending: true, InDuty: false, DeathReturning: false, Mounted: false },
                "Awaiting zone readiness");
            AllWrites(b, Denied);
            Ready(b);
            Check(b.CounterState.Territory == Zone, "Desk rule context");
            b.CounterReturn(true);
            Check(b.CounterState is { DeathReturning: true, ZonePending: false, Mounted: false, InCombat: false, InDuty: false },
                "Death return is the only unavailable state");
            AllWrites(b, Denied);
            b.CounterReturn(false);
            Deny(b, Change, new { quantity = 500, revision = 0, territory = 144 }, "bad-message");
            Deny(b, Change, new { quantity = 500, revision = 0, characterId = Actor }, "bad-message");
            Deny(b, Change, new { quantity = 500, revision = 0, distance = 0 }, "bad-message");
            Deny(b, Change, new { quantity = 501, revision = 0 }, "exchange-limit");
            Position(b, ticket);
            Deny(b, Change, pay, Far);
            Position(b, exchange + Vector3.UnitY * 4.01f);
            Deny(b, Change, pay, Far);
            Position(b, exchange + Vector3.UnitX * 4.01f);
            Deny(b, Change, pay, Far);
            Deny(b, Change, new { quantity = 500, revision = 0, x = exchange.X, y = exchange.Y, z = exchange.Z }, Far);
            Position(b, exchange + Vector3.UnitX * 4);
            var bought = Commit(b, Change, pay, 1);
            Check((long?)bought["balance"] == 500 && (long?)bought["gil"] == 200, "500 exchange debited once");
            Deny(b, Change, new { revision = 1, quantity = 1 }, "exchange-limit");
            Deny(b, Buy, open, Far);
            Position(b, ticket + Vector3.UnitY * 4.01f);
            Deny(b, Buy, open, Far);
            Position(b, ticket + Vector3.UnitX * 4);
            Deny(b, Buy, new { revision = 1, numbers = new[] { 1, 2, 3 } }, "bad-message");
            ticketDay = StartingDay();
            var started = Commit(b, Buy, open, 2);
            Check((long?)started["balance"] == 490 && (int?)started["usedToday"] == 1 &&
                  (long?)started["gil"] == 200, "One paid ticket");
            id = (string)started["id"]!;
            Check(Guid.TryParseExact(id, "N", out _), "Opaque ticket reference");
            int[] history = Places(started, 1);
            int cell = Array.IndexOf(history, 0);
            Deny(b, Buy, new { revision = 2 }, "ticket-active");
            Deny(b, Finish, new { revision = 2, id, line = 6 }, "reveal-incomplete");
            Deny(b, Scratch, new { revision = 2, cell, id = Guid.Empty.ToString("N") }, "unknown-ticket");
            var uncover = new { revision = 2, id, cell };
            Position(b, exchange);
            Deny(b, Scratch, uncover, Far);
            Position(b, ticket);
            var next = Places(Commit(b, Scratch, uncover, 3), 2);
            Check(next[cell] > 0 && Enumerable.Range(0,9).All(i => i == cell || history[i] == next[i]),
                "Only requested cell changed");
            Deny(b, Scratch, new { revision = 3, id, cell }, "already-revealed");
            CloseWindow(b);
            EndPhase("purchase", id, Sync(b));
            return;
        }

        // Construct a fresh host on the same *synthetic* ledger. Recover from
        // losing the previous acknowledgement without using a client ticket grid.
        (id, before) = Previous(phase == "resume" ? "purchase" : "resume");
        var settle = new { revision = 5, id, line = 6 };
        if (phase == "resume")
        {
            using var b = Boot(state);
            Check(Equivalent(before, Sync(b)), "Ticket survived a new host");
            Ready(b);
            Deny(b, Scratch, new { revision = 3, id, cell = 4 }, Far);
            b.CounterAtDesk(registered!.Value);
            Position(b, ticket);
            Deny(b, Buy, open, Stale);
            Deny(b, Buy, new { revision = 3 }, "ticket-active");
            int[] history = Places(before, 2);
            for (int revision = 3; revision <= 4; revision++)
            {
                int cell = Array.LastIndexOf(history, 0);
                var next = Places(Commit(b, Scratch, new { revision, id, cell }, revision + 1), revision);
                Check(next[cell] > 0 && Enumerable.Range(0, 9).All(i => i == cell || history[i] == next[i]),
                    "Cells unchanged after resuming");
                history = next;
            }
            Deny(b, Scratch, new { revision = 5, id, cell = Array.IndexOf(history, 0) }, "reveal-limit");
            Deny(b, Finish, new { revision = 5, id, line = 8 }, "invalid-line");
            Deny(b, Finish, new { revision = 5, id, line = 6, payout = 10000 }, "bad-message");
            CloseWindow(b);
            Position(b, ticket + 4.01f * Vector3.UnitY);
            Deny(b, Finish, settle, Far);
            Position(b, ticket);
            b.CounterReturn(true);
            Deny(b, Finish, settle, Denied);
            b.CounterReturn(false);
            var result = Commit(b, Finish, settle, 6);
            var final = Places(result, 9);
            Check(Enumerable.Range(0, 9).All(i => history[i] == 0 || final[i] == history[i]), "Settlement preserves reveals");
            int total = final[0] + final[4] + final[8];
            int[] baseAward = [10000,36,720,360,80,252,108,72,54,180,72,180,119,36,306,1080,144,1800,3600];
            int payout = baseAward[total - 6];
            Check((int?)result["total"] == total && (int?)result["payout"] == payout &&
                (long?)result["balance"] == 490 + payout && (long?)result["gil"] == 200 &&
                (string?)result["id"] == id, "Diagonal scored once by server");
            before = Sync(b);
            Check(before["id"] == null && before["cells"]!.AsArray().Count == 0 &&
                before["payout"] == null && ((int?)before["usedToday"] == 1 ||
                StartingDay() > ticketDay && (int?)before["usedToday"] == 0), "No live ticket after settlement");
            Deny(b, Finish, new { revision = 6, id, line = 6 }, "unknown-ticket");
            EndPhase("resume", id, before);
            return;
        }
        using (var b = Boot(state))
        {
            Check(Equivalent(before, Sync(b)), "Final amount survived new host");
            Ready(b);
            b.CounterAtDesk(registered!.Value);
            Position(b, ticket);
            Deny(b, Finish, settle, Stale);
            Deny(b, Finish, new { revision = 6, id, line = 6 }, "unknown-ticket");
            Position(b, exchange);
            Deny(b, Change, pay, Stale);
        }
    }

    public static int Main(string[] args)
    {
        var console = Console.Out;
        try
        {
            if (args.Length != 4 || !Guid.TryParseExact(args[2], "N", out _) ||
                args[3] is not ("purchase" or "resume" or "verify")) throw new ArgumentException("Use check.ps1");
            string phase = args[3];
            project = Path.GetFullPath(args[0]);
            var parent = Path.GetFullPath(args[1]);
            var allowed = Path.GetFullPath(Path.Combine(project, "work/e27/suite/results"));
            if (!string.Equals(Path.GetDirectoryName(parent), allowed, StringComparison.OrdinalIgnoreCase) ||
                !Path.GetFileName(parent).StartsWith("saucer-counter-", StringComparison.Ordinal) ||
                !Directory.Exists(parent) || File.GetAttributes(parent).HasFlag(FileAttributes.ReparsePoint))
                throw new InvalidDataException("Need a new suite folder");
            fresh = Path.Combine(parent, args[2]);
            if (phase == "purchase")
            {
                if (Path.Exists(fresh)) throw new InvalidDataException("Scratch collision");
                Directory.CreateDirectory(fresh);
            }
            if (!Directory.Exists(fresh) || File.GetAttributes(fresh).HasFlag(FileAttributes.ReparsePoint))
                throw new InvalidDataException("Scratch directory missing");
            if (phase != "purchase")
            {
                var dir = Path.Combine(fresh, "wallet");
                if (!Directory.Exists(dir) || File.GetAttributes(dir).HasFlag(FileAttributes.ReparsePoint))
                    throw new InvalidDataException("Synthetic wallet missing");
            }
            foreach (var name in Environment.GetEnvironmentVariables().Keys.Cast<string>()
                .Where(k => k.StartsWith("OF_", StringComparison.OrdinalIgnoreCase)).ToArray())
                Environment.SetEnvironmentVariable(name, null);
            Environment.SetEnvironmentVariable("OF_SAUCER", "1");
            var positions = SaucerCounters.Load(project, _ => { }) ?? throw new InvalidDataException("Counters unavailable");
            exchange = positions.Exchange;
            ticket = positions.Lottery;
            Check(Vector3.Distance(exchange, ticket) > 8, "The two local counter radii are disjoint");
            using var log = new StreamWriter(new FileStream(Path.Combine(fresh, phase + ".log"), FileMode.CreateNew));
            Console.SetOut(log);
            TestWallet(phase);
            if (phase != "verify") return 0;
            TestGates();
            Console.SetOut(console);
            var summary = new
            {
                checks, changes, denials, zone144Registered = registered,
                syntheticTown = registered == false, realClient = false, hostProcesses = 3,
                flags = new[] { "currency", "ticket", "resend", "reopen", "death-return", "zone-pending", "mount", "field-combat", "duty" }
            };
            var report = JsonSerializer.Serialize(summary);
            File.WriteAllText(Path.Combine(fresh, "summary.json"), report + "\n");
            Console.WriteLine(report);
            return 0;
        }
        catch (Exception e)
        {
            Console.SetOut(console);
            Console.Error.WriteLine($"Counter check failed {e.GetType().Name}: {e.Message}");
            Console.Error.WriteLine(e.StackTrace);
            return 1;
        }
    }
}
#endif
