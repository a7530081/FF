using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront.E27;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

// Local journal only. Mission start, credit, completion and payout have no trusted evidence path.
internal sealed class LeveActivity : ILocalActivity
{
    private sealed record Desk(int Handler, int Territory, Vector3 Position, LeveJournal.Row[] Rows);
    private sealed record Permit(string Key, string Owner, string Character, string Job, int Territory,
        long Version, DateTimeOffset Issued, Desk? Desk);
    private readonly ActivityContext context;
    private readonly LeveJournal.Catalog? catalog;
    private readonly Dictionary<int, Desk> desks = [];
    private Permit? pending;
    private const int StockCap = 100; // Inferred in the supplied limits, not measured client behaviour.
    private const int PerPeriod = 3;
    private static readonly TimeSpan Period = TimeSpan.FromHours(12);
    public string MessageType => "leves-op";

    public static LeveActivity? Attach(ActivityContext context) => Attach(context, LeveJournal.SwitchOn());
    private static LeveActivity? Attach(ActivityContext context, bool enabled) => enabled ? new(context) : null;

    private LeveActivity(ActivityContext context)
    {
        this.context = context;
        try
        {
            JsonNode Read(string path) => JsonNode.Parse(File.ReadAllText(
                Path.Combine(context.Project, "data/original-client", path))) ?? throw new InvalidDataException();
            var source = Read("e27-sys-leves/leve-journal.json");
            var places = Read("e27-open-levequest/levemete-table.json");
            var rules = LeveJournal.Catalog.Parse(source);
            var limits = source["limits"]!;
            if ((string?)source["schema"] != "e27-sys-leves/leve-journal/1" ||
                (string?)places["schema"] != "e27-open-levequest/levemete/1" ||
                (int?)source["battleLeves"] != rules.Rows.Count || rules.AcceptedCap != 16 || rules.SeqAccepted != 1 ||
                (int?)limits["allowanceCapInferred"] != StockCap ||
                (int?)limits["allowanceRegenInferred"]?["amount"] != PerPeriod ||
                (int?)limits["allowanceRegenInferred"]?["everyHours"] != Period.TotalHours)
                throw new InvalidDataException();
            foreach (var place in places["levemetes"]!.AsArray())
            {
                var rows = rules.Rows.Values.Where(r => r.Levemete == (int)place!["enpcBaseId"]!).OrderBy(r => r.Id).ToArray();
                if (rows.Length == 0) continue;
                var layout = place!["clientLayoutPlacement"]!.AsArray();
                if (layout.Count != 1 || (string?)layout[0]?["spawnPolicy"] != "standing") continue;
                var placement = layout[0]!;
                var p = placement["position"]!.AsArray().Select(v => (float)v!).ToArray();
                int territory = (int)placement["territory"]!;
                int instance = rows[0].LevelLevemete;
                int handler = (int)place["handlers"]!.AsArray().Single()!["handlerId"]!;
                // Same placeholder handling as the E27 journal data. Never drop a real gate.
                var gates = place["gateQuests"]!.AsArray().Select(g => (int)g!).Where(g => g != 65536).ToHashSet();
                if (p.Length != 3 || !p.All(float.IsFinite) || territory <= 0 || instance <= 0 || handler <= 0 ||
                    !rules.GateQuests.TryGetValue(handler, out var required) || required.Length == 0 ||
                    !gates.SetEquals(required) || required.Any(q => q <= 0) ||
                    rows.Length != (int?)place["byType"]?["battle"] ||
                    rows.Any(r => r.LevelLevemete != instance || r.Handler != handler || r.Id <= 0 ||
                        r.AllowanceCost is <= 0 or > StockCap || r.ClassJobLevel <= 0 || !rules.ClassJobs.ContainsKey(r.ClassJobCategory)))
                    throw new InvalidDataException();
                desks.Add(instance, new Desk(handler, territory, new Vector3(p[0], p[1], p[2]), rows));
            }
            if (desks.Count == 0) throw new InvalidDataException();
            catalog = rules;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or JsonException or InvalidOperationException
            or InvalidDataException or NullReferenceException or FormatException or OverflowException or ArgumentException)
        {
            desks.Clear();
            context.Log("leves: catalog unavailable (" + e.GetType().Name + ")");
        }
    }

    private static RuleException Refuse(string reason) => new(reason, reason);
    private static string? Text(JsonNode? node) => node is JsonValue v && v.TryGetValue<string>(out var s) ? s : null;
    private static long Number(JsonNode? node) => node is not JsonValue v ? -1 :
        v.TryGetValue<long>(out var l) ? l : v.TryGetValue<int>(out var i) ? i : -1;

    private static void CheckPlace(Desk desk, RoomWarpState location)
    {
        if (desk.Territory != location.Territory) throw Refuse("wrong-territory");
        // The same conservative eight metre interaction limit as RoomWarpHost.
        var distance = Vector3.Distance(desk.Position, location.Feet);
        if (!float.IsFinite(distance) || distance > 8f) throw Refuse("too-far");
    }

    private void CheckGate(Desk desk, LeveActivityView view)
    {
        if (!catalog!.GateQuests[desk.Handler].All(view.Completed.Contains)) throw Refuse("gate-closed");
        if (!desk.Rows.Any(r => catalog.ClassJobs[r.ClassJobCategory].Contains(view.Job))) throw Refuse("classjob");
        if (!desk.Rows.Any(r => catalog.ClassJobs[r.ClassJobCategory].Contains(view.Job) && view.Level >= r.ClassJobLevel))
            throw Refuse("level-below");
    }

    // No starting grant. The first unlocked desk sets a per-character anchor. Compute whole periods
    // lazily, advancing the anchor even at cap, so a debit cannot draw banked periods a second time.
    private static ClientLeveState Balance(ClientLeveState? saved, DateTimeOffset now)
    {
        if (saved is null) return new(0, now, 0, []);
        if (saved.Version <= 0 || saved.Allowances is < 0 or > StockCap || saved.IssuedThrough == default)
            throw Refuse("invalid-journal");
        if (now < saved.IssuedThrough) throw Refuse("clock-regressed");
        var n = (now - saved.IssuedThrough).Ticks / Period.Ticks;
        return saved with { IssuedThrough = saved.IssuedThrough.AddTicks(n * Period.Ticks),
            Allowances = (int)Math.Min(StockCap, saved.Allowances + n * PerPeriod) };
    }

    private static object No(long ctx, string reason) => new { type = "leves-result", ctx, accepted = false, reason };

    public object Handle(JsonObject message)
    {
        long ctx = 0;
        lock (desks)
        {
            var permit = pending;
            pending = null;
            try
            {
                if (message is null || Number(message["ctx"]) < 0) return No(0, "bad-ctx");
                ctx = Number(message["ctx"]);
                if (Text(message["type"]) != MessageType) return No(ctx, "bad-type");
                if (catalog is null) return No(ctx, "catalog-unavailable");
                var action = Text(message["op"]);
                if (action is "start" or "retry" or "fail" or "kill" or "succeed" or "complete") return No(ctx, "objective-open");
                if (action is "claim" or "reward") return No(ctx, "reward-open");
                if (action is not ("open" or "journal" or "accept" or "abandon")) return No(ctx, "bad-op");
                var change = action is "accept" or "abandon";
                if (message.Count != (change ? 5 : action == "open" ? 4 : 3)) return No(ctx, "bad-fields");
                var op = context.Op("leves-" + action);
                var career = context.Current();
                if (career.OwnerId != op.OwnerId || career.CharacterId != op.CharacterId) return No(ctx, "character-changed");
                var here = context.Location();
                if (here.Territory <= 0 || here.ZonePending || here.InDuty || here.DeathReturning || here.InCombat || here.Mounted ||
                    !float.IsFinite(here.Feet.LengthSquared())) return No(ctx, "busy");
                var now = context.UtcNow().ToUniversalTime();
                if (now == default) return No(ctx, "bad-clock");
                var view = context.Runs.ReadLeveJournal(op);
                var current = Balance(view.Journal, now);
                var journal = LeveJournal.RestoreAccepted(catalog, current.Allowances, current.Accepted);
                Desk? desk = null;
                if (action == "open")
                {
                    long instance = Number(message["instance"]);
                    if (instance is <= 0 or > int.MaxValue || !desks.TryGetValue((int)instance, out desk)) return No(ctx, "no-levemete");
                    CheckPlace(desk, here);
                    CheckGate(desk, view);
                    if (view.Journal is null)
                        current = context.Runs.ChangeLeveJournal(op, 0, action, 0, live =>
                        {
                            CheckGate(desk, live);
                            if (live.Job != view.Job) throw Refuse("job-changed");
                            return new ClientLeveState(1, now, 0, []);
                        });
                }
                if (change)
                {
                    long requested = Number(message["leveId"]);
                    if (requested is <= 0 or > int.MaxValue) return No(ctx, "bad-leve");
                    int id = (int)requested;
                    if (permit is null || permit.Key != Text(message["ticket"]) || permit.Character != op.CharacterId ||
                        permit.Owner != op.OwnerId || permit.Job != view.Job || permit.Territory != here.Territory ||
                        permit.Version != current.Version || (action == "accept") != (permit.Desk != null) ||
                        now < permit.Issued || now - permit.Issued >= TimeSpan.FromSeconds(30)) return No(ctx, "stale-ticket");
                    if (permit.Desk is { } issuer)
                    {
                        CheckPlace(issuer, here);
                        if (!issuer.Rows.Any(r => r.Id == id)) return No(ctx, "wrong-levemete");
                    }
                    current = context.Runs.ChangeLeveJournal(op, permit.Version, action, id, live =>
                    {
                        if (live.Job != permit.Job) throw Refuse("job-changed");
                        var balance = Balance(live.Journal, now);
                        journal = LeveJournal.RestoreAccepted(catalog, balance.Allowances, balance.Accepted);
                        var result = action == "accept" ? journal.Accept(id, live.Job, live.Level, live.Completed.Contains)
                            : journal.Abandon(id);
                        if (!result.Ok) throw Refuse(result.Code);
                        return new ClientLeveState(checked(balance.Version + 1), balance.IssuedThrough,
                            journal.Allowances, journal.Accepted.Select(e => e.LeveId).ToArray());
                    });
                }
                else if (desk != null || current.Accepted.Length != 0)
                    pending = new Permit(Guid.NewGuid().ToString("N"), op.OwnerId, op.CharacterId, view.Job,
                        here.Territory, current.Version, now, desk);
                return new { type = "leves-result", ctx, accepted = true, reason = "ok", ticket = pending?.Key,
                    allowances = current.Allowances, acceptedCap = catalog.AcceptedCap, version = current.Version,
                    entries = journal.Accepted.Select(e => new { leveId = e.LeveId, sequence = e.Sequence }).ToArray(),
                    offers = desk?.Rows.Where(r => r.ClassJobLevel <= view.Level && catalog.ClassJobs[r.ClassJobCategory].Contains(view.Job)
                        && !current.Accepted.Contains(r.Id)).Select(r => new { leveId = r.Id, level = r.ClassJobLevel, cost = r.AllowanceCost }).ToArray() };
            }
            catch (RuleException e) { return No(ctx, e.Code); }
            catch (Exception e) when (e is JsonException or InvalidDataException or IOException or InvalidOperationException or ArgumentException
                or NullReferenceException or FormatException or OverflowException or UnauthorizedAccessException or KeyNotFoundException)
            {
                context.Log("leves: rejected (" + e.GetType().Name + ")");
                return No(ctx, "invalid-state");
            }
        }
    }

    public static void SelfTest(string project, string dir, Action<bool, string> check)
    {
        var scratch = Path.Combine(dir, "leves-" + Guid.NewGuid().ToString("N"));
        if (Path.Exists(scratch)) throw new IOException("expected fresh leve test path");
        Directory.CreateDirectory(scratch);
        var path = Path.Combine(scratch, "synthetic.json");
        var jobs = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        var now = DateTimeOffset.UnixEpoch.AddDays(1000);
        var place = new RoomWarpState(148, new Vector3(55.005f, -6f, 40.8088f), false, false, false, false, false, new HashSet<int>());
        var here = place;
        string character = "leve-a";
        var serial = 0;
        Operation Op(string label) => new($"levetest-{++serial}-{label}", "leve-owner", character);
        ActivityContext Ports(RunService s) => new(project, s, Op, () => s.GetCharacter("leve-owner", character).Career,
            () => here, () => now, _ => { });
        ActivityRouter Route(ActivityContext context)
        {
            var router = new ActivityRouter();
            router.Register(Attach(context, true));
            return router;
        }
        static JsonObject Call(ActivityRouter route, string op, int id = 0, string? key = null, Action<JsonObject>? edit = null)
        {
            var input = new JsonObject { ["type"] = "leves-op", ["op"] = op, ["ctx"] = 42 };
            if (op == "open") input["instance"] = id == 0 ? 1672782 : id;
            if (op is "accept" or "abandon") { input["ticket"] = key; input["leveId"] = id; }
            edit?.Invoke(input);
            JsonObject? result = null;
            if (!route.TryHandle("leves-op", input, o => result = JsonSerializer.SerializeToNode(o)!.AsObject()))
                throw new InvalidOperationException("missing leve route");
            if ((string?)result?["type"] != "leves-result" || result["ctx"] == null ||
                ((bool?)result["accepted"] != ((string?)result["reason"] == "ok")))
                throw new InvalidOperationException("invalid leve response");
            return result;
        }
        static string? Ticket(JsonObject r) => (string?)r["ticket"];
        static string? Why(JsonObject r) => (string?)r["reason"];
        static int Stock(JsonObject r) => (int?)r["allowances"] ?? -1;
        static bool Single(JsonObject r) => r["entries"]?.AsArray().Count == 1 &&
            (int?)r["entries"]![0]!["leveId"] == 537 && (int?)r["entries"]![0]!["sequence"] == 1;
        void Is(bool good, string label) => check(good, "leves " + label);
        string? interrupted;
        using (var s = new RunService(jobs, path))
        {
            var ports = Ports(s);
            var off = new ActivityRouter();
            off.Register(Attach(ports, false));
            Is(!off.Routes.Any(), "disabled");
            Is(Why(Call(Route(ports with { Project = scratch }), "open")) == "catalog-unavailable", "missing tables");
            var live = Attach(ports, true)!;
            Is(live.desks.Count == 18 && live.desks.Values.Sum(d => d.Rows.Length) == 149, "standing desk bindings");
            Is(live.catalog is not null && LeveJournal.SelfCheck(live.catalog).Count == 0, "existing E27 journal replay");
            var route = new ActivityRouter();
            route.Register(live);
            Is(Why(Call(route, "journal")) == "unknown-character", "missing character");
            s.CreateCharacter(Op("create"), "THM");
            var rev = s.Revision;
            var mismatch = Route(ports with { Op = label => Op(label) with { OwnerId = "another-owner" } });
            Is(Why(Call(mismatch, "journal")) == "character-changed", "session operation does not match the character");
            Is(Stock(Call(route, "journal")) == 0 && s.Revision == rev && s.ReadLeveJournal(Op("get")).Journal is null,
                "old character has no journal after inquiry");
            Is(Why(Call(route, "open")) == "gate-closed", "locked desk");
            s.QuestGrant(Op("fixture-gate"), [65756]);
            Is(Why(Call(route, "open")) == "level-below", "level checked from career");
            s.GrantCareerExperience(Op("fixture-level"), "THM", Enumerable.Range(1, 9).Sum(RunService.CareerExperienceToNext));
            Is(Why(Call(route, "open", 3958072)) == "no-levemete", "unplaced issuer");
            here = place with { Territory = 140 };
            Is(Why(Call(route, "open")) == "wrong-territory", "territory");
            here = place with { Feet = new Vector3(float.NaN, 0, 0) };
            Is(Why(Call(route, "open")) == "busy", "invalid feet");
            here = place with { InDuty = true };
            Is(Why(Call(route, "open")) == "busy", "in duty");
            Is(new[] { place with { Mounted = true }, place with { InCombat = true },
                place with { DeathReturning = true }, place with { ZonePending = true } }.All(blocked =>
                {
                    here = blocked;
                    return Why(Call(route, "open")) == "busy";
                }), "mounted, combat, death return, zone transition");
            here = place;
            var first = Call(route, "open");
            Is(Stock(first) == 0 && first["offers"]?.AsArray().Count == 10 &&
                Why(Call(route, "accept", 537, Ticket(first))) == "no-allowance", "no free starting grant");
            now = now.AddHours(12).AddTicks(-1);
            Is(Stock(Call(route, "journal")) == 0, "partial period");
            now = now.AddTicks(1);
            var ready = Call(route, "open");
            Is(Stock(ready) == 3 && (long?)ready["ctx"] == 42, "one whole period");
            here = place with { Feet = place.Feet + new Vector3(8.1f, 0, 0) };
            Is(Why(Call(route, "accept", 537, Ticket(ready))) == "too-far", "moved between open and accept");
            here = place;
            string? Open() => Ticket(Call(route, "open"));
            Is(Why(Call(route, "accept", 567, Open())) == "wrong-levemete", "unrelated row");
            var expired = Open();
            now = now.AddSeconds(30);
            Is(Why(Call(route, "accept", 537, expired)) == "stale-ticket", "expiry boundary");
            var old = Open();
            character = "leve-b";
            s.CreateCharacter(Op("create"), "THM");
            Is(Why(Call(route, "accept", 537, old)) == "stale-ticket" && Stock(Call(route, "journal")) == 0, "character switched");
            character = "leve-a";
            Is(Why(Call(route, "accept", 537, Open(), m => m["allowances"] = 100)) == "bad-fields", "forged balance");
            Is(Why(Call(route, "open", edit: m => m["ctx"] = new JsonObject())) == "bad-ctx" &&
                Why(Call(route, "open", edit: m => m["op"] = new JsonArray())) == "bad-op" &&
                Why(Call(route, "open", edit: m => m["instance"] = long.MaxValue)) == "no-levemete" &&
                Why(Call(route, "accept", 537, Open(), m => m["leveId"] = false)) == "bad-leve", "malformed inputs");
            var other = Route(ports);
            var stale = Ticket(Call(other, "open"));
            var key = Open();
            var accepted = Call(route, "accept", 537, key);
            Is(Stock(accepted) == 2 && Single(accepted), "accepted and debited");
            rev = s.Revision;
            Is(Why(Call(route, "accept", 537, key)) == "stale-ticket" &&
                Why(Call(other, "accept", 538, stale)) == "stale-ticket" &&
                Why(Call(route, "accept", 537, Open())) == "already-accepted" && s.Revision == rev, "replays and stale parallel view");
            route.Observe(new ActivityDefeat(148, 1, "synthetic", null));
            Is(new[] { "start", "retry", "fail", "kill", "succeed", "complete", "claim", "reward" }.All(op =>
                Why(Call(route, op)) == (op is "claim" or "reward" ? "reward-open" : "objective-open")) && s.Revision == rev,
                "no objective credit or reward");
            interrupted = Ticket(Call(route, "journal"));
        }
        using (var s = new RunService(jobs, path, saveMode: SaveMode.Deferred))
        {
            var route = Route(Ports(s));
            var loaded = Call(route, "journal");
            Is(Single(loaded) && Stock(loaded) == 2 && Why(Call(route, "abandon", 537, interrupted)) == "stale-ticket",
                "reload retains entries and debit, discards tickets");
            var key = Ticket(Call(route, "journal"));
            var gone = Call(route, "abandon", 537, key);
            Is(Stock(gone) == 2 && gone["entries"]?.AsArray().Count == 0 &&
                Why(Call(route, "abandon", 537, key)) == "stale-ticket", "abandon once without refund");
            now = now.AddHours(12 * 70);
            var full = Call(route, "open");
            Is(Stock(full) == StockCap && Stock(Call(route, "accept", 537, Ticket(full))) == 99 &&
                Stock(Call(route, "journal")) == 99, "no stockpiling beyond cap");
            s.Flush();
        }
        using (var s = new RunService(jobs, path))
        {
            var route = Route(Ports(s));
            var loaded = Call(route, "journal");
            Is(Single(loaded) && Stock(loaded) == 99 && Stock(Call(route, "abandon", 537, Ticket(loaded))) == 99,
                "deferred write through reload");
            now = now.AddHours(-1);
            Is(Why(Call(route, "journal")) == "clock-regressed", "clock rollback");
        }
        using (var s = new RunService(jobs, path))
        {
            now = now.AddHours(1);
            var route = Route(Ports(s));
            var final = Call(route, "journal");
            Is(Stock(final) == 99 && final["entries"]?.AsArray().Count == 0 && s.GetCharacter("leve-owner", character).Career.Gil == 0,
                "abandon persisted with no reward");
            // Fill the journal using two standing issuers for the same gate. The seventeenth must
            // fail without changing the store, even though stock remains available.
            JsonObject Take(int instance, int id) => Call(route, "accept", id, Ticket(Call(route, "open", instance)));
            Is(Enumerable.Range(537, 10).All(id => Why(Take(1672782, id)) == "ok"), "first ten entries");
            here = place with { Feet = new Vector3(120.1617f, -6.7621f, -97.1737f) };
            Is(Enumerable.Range(501, 6).All(id => Why(Take(2648030, id)) == "ok"), "second desk fills remaining entries");
            var before = s.Revision;
            Is(Why(Take(2648030, 519)) == "cap" && s.Revision == before, "seventeenth entry refused without debit");
        }
        using (var s = new RunService(jobs, path))
        {
            var loaded = Call(Route(Ports(s)), "journal");
            Is(Stock(loaded) == 83 && loaded["entries"]?.AsArray().Count == 16, "full journal persists");
        }
    }
}
