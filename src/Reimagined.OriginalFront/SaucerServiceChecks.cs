using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;
using Grade = Reimagined.Runs.SaucerArcadeResult;

namespace Reimagined.OriginalFront;

internal static class SaucerServiceChecks
{
    private sealed class TestClock : TimeProvider
    {
        public DateTimeOffset Now = new(2026, 12, 16, 14, 59, 59, TimeSpan.Zero);
        public override DateTimeOffset GetUtcNow() => Now;
    }

    public static void Run(string projectRoot, string dir, Action<bool, string> check)
    {
        var before = Environment.GetEnvironmentVariable(GoldSaucerHost.Switch);
        try
        {
            var scratch = Path.Combine(dir, "saucer-" + Guid.NewGuid().ToString("N"));
            if (Path.Exists(scratch)) throw new IOException("Saucer check needs a new scratch directory");
            Directory.CreateDirectory(scratch);
            Exercise(projectRoot, Path.Combine(scratch, "synthetic.json"), check);
        }
        catch (Exception ex) { check(false, "Saucer self-test failed: " + ex.GetType().Name + " " + ex.Message); }
        finally { Environment.SetEnvironmentVariable(GoldSaucerHost.Switch, before); }
    }

    // Fixture matrix only. No test-only grant or proof path exists in the service.
    // The enclosing directory is unique and the synthetic file must not exist.
    private static void SeedSynthetic(string path)
    {
        int[] both = [65970, 66024];
        var careers = new Dictionary<string, object>();
        void Add(string id, int[] completed, int[] paid) => careers.Add(id, new
        {
            ownerId = "saucer-owner", characterId = id, selectedJobId = "THM",
            progress = new { THM = new JobProgress() }, unlockedJobs = new[] { "THM" },
            clientQuests = new { completed }, rewardedQuestIds = paid
        });
        Add("saucer-a", both, both);
        Add("saucer-b", both, both);
        Add("saucer-reward-only", [], both);
        Add("saucer-mini-grant", both, [65970]);
        Add("saucer-mini-reward", [65970], both);
        Add("saucer-missing-intro", both, [66024]);
        string payload = JsonSerializer.Serialize(new { schemaVersion = 1, careers });
        string sha256 = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(payload)));
        using var f = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None);
        JsonSerializer.Serialize(f, new { version = 1, payload, sha256 });
    }

    private static void Exercise(string root, string path, Action<bool, string> check)
    {
        SeedSynthetic(path);
        var jobs = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
        var items = ItemCatalog.Load(Path.Combine(root, "data/original-client/items/items.json"));
        var starters = StarterData.Load(root);
        var clock = new TestClock();
        var host = new GoldSaucerHost();
        var n = 0;
        Operation A(string what) => new($"sa-{what}-{++n}", "saucer-owner", "saucer-a");
        Operation B(string what) => new($"sb-{what}-{++n}", "saucer-owner", "saucer-b");
        Operation Wrong(string what) => new($"sw-{what}-{++n}", "wrong-owner", "saucer-a");
        Operation Grant(string what) => new($"sg-{what}-{++n}", "saucer-owner", "saucer-grant");
        Func<string, Operation> For(string id) => what => new($"sf-{what}-{++n}", "saucer-owner", id);
        RunService Load(SaveMode mode)
        {
            var service = new RunService(jobs, path, clock: clock, saveMode: mode);
            service.AttachItems(items, starters);
            return service;
        }
        var runs = Load(SaveMode.Deferred);
        JsonObject Send(object body, int zone = 144, Func<string, Operation>? actor = null)
        {
            var m = JsonSerializer.SerializeToNode(body)!.AsObject();
            m["type"] = GoldSaucerHost.MessageType;
            m["ctx"] = 42L;
            return SaucerServiceHost.Handle(host, runs, actor ?? A, zone, m);
        }
        static bool Ok(JsonObject r) => (bool?)r["accepted"] == true && (long?)r["ctx"] == 42;
        static bool Refused(JsonObject r, string why) => !Ok(r) && (string?)r["reason"] == why;
        SaucerView View() => runs.SaucerSync(A("sync"));
        JsonObject Open() => Send(new { op = "mini.open", revision = View().Revision });
        JsonObject Reveal(string id, int cell) => Send(new { op = "mini.reveal", id, cell, revision = View().Revision });
        JsonObject Settle(string id, int line) => Send(new { op = "mini.settle", id, line, revision = View().Revision });
        void Restart()
        {
            runs.Dispose();
            runs = Load(SaveMode.WriteThrough);
            host = new GoldSaucerHost();
        }

        try
        {
            runs.CreateCharacter(Grant("create"), "THM", "Saucer Grant");
            var sync = new { op = "mgp-sync" };
            var buy = new { op = "mgp.exchange", quantity = 500, revision = 0 };
            Environment.SetEnvironmentVariable(GoldSaucerHost.Switch, null);
            check(Refused(Send(sync), "saucer-disabled"), "Saucer disabled by default");
            Environment.SetEnvironmentVariable(GoldSaucerHost.Switch, "1");
            var beforeSync = runs.Revision;
            var initial = Send(sync, 148, Grant);
            check(Ok(initial) && (int?)initial["item"] == 29 && (long?)initial["balance"] == 0 &&
                (bool?)initial["unlocked"] == false && (bool?)initial["persisted"] == false &&
                runs.Revision == beforeSync && runs.ListCharacters("saucer-owner").All(c => c.ClientSaucer == null),
                "Saucer read-only sync has no side effects or durability guarantee");
            check(Refused(Send(buy, actor: Grant), "saucer-locked") &&
                Refused(Send(sync, actor: Wrong), "character-owner-mismatch"), "Saucer owner and quest gates");
            runs.QuestGrant(Grant("grant"), [65970,66024]);
            var mini = new { op = "mini.open", revision = 0 };
            foreach (var id in new[] { "saucer-grant", "saucer-reward-only", "saucer-missing-intro",
                                     "saucer-mini-grant", "saucer-mini-reward" })
            {
                var actor = For(id);
                var intro = id.StartsWith("saucer-mini-", StringComparison.Ordinal);
                var before = runs.Revision;
                var preview = Send(sync, actor: actor);
                check(Ok(preview) && (bool?)preview["unlocked"] == intro &&
                    (bool?)preview["miniUnlocked"] == false && (bool?)preview["persisted"] == false &&
                    (intro || Refused(Send(buy, actor: actor), "saucer-locked")) &&
                    Refused(Send(mini, actor: actor), intro ? "mini-locked" : "saucer-locked") &&
                    runs.Revision == before && runs.SaucerSync(actor("after")) is { Revision: 0, TicketId: null },
                    "Saucer completion and settlement must agree for " + id);
            }
            check(View() is { Unlocked: true, MiniUnlocked: true }, "Saucer fully settled unlocks");
            var startGil = runs.GetInventorySnapshot(A("inventory")).Gil;
            if (startGil != 0) runs.ChangeGil(A("zero"), -startGil);
            check(Refused(Send(buy), "insufficient-gil") && Refused(Send(mini, actor: B), "insufficient-mgp"),
                "Saucer cannot buy on credit");
            runs.ChangeGil(A("fund"), 5200);
            check(Refused(Send(buy, 148), "outside-saucer") &&
                Refused(Send(new { op = "mgp.exchange", quantity = 1, revision = 0, territory = 144 }, 148), "bad-message") &&
                Refused(Send(new { op = "mgp.exchange", quantity = 1, revision = 0, characterId = "saucer-b" }), "bad-message") &&
                Refused(Send(new { op = "mgp.exchange", quantity = 1 }), "bad-message") &&
                Refused(Send(new { op = "mgp.exchange", quantity = long.MaxValue, revision = 0 }), "bad-message") &&
                Refused(Send(new { op = "mgp.exchange", quantity = "1", revision = 0 }), "bad-message") &&
                new[] { int.MinValue, 0, 501, int.MaxValue }.All(q =>
                    Refused(Send(new { op = "mgp.exchange", quantity = q, revision = 0 }), "exchange-limit")) &&
                View() is { Gil: 5200, Balance: 0, Revision: 0 },
                "Saucer malformed exchange, forged actor or zone, bounds and atomic refusals");
            var exchange = A("exchange");
            var debited = Send(buy, actor: _ => exchange);
            check(Ok(debited) && (bool?)debited["persisted"] == true &&
                JsonNode.DeepEquals(debited, Send(buy, actor: _ => exchange)) &&
                Refused(Send(buy), "stale-saucer-revision") &&
                Refused(Send(new { op = "mgp.exchange", quantity = 1, revision = 1 }, actor: _ => exchange), "operation-conflict") &&
                Refused(Send(new { op = "mgp.exchange", quantity = 1, revision = 1 }), "exchange-limit") &&
                runs.GetInventorySnapshot(A("gil")).Gil == 200 && View() is { Balance: 500, Revision: 1 },
                "Saucer exchange debits exactly once, caps purchases and mirrors gil");
            var bought = Send(sync, 148);
            check(Ok(bought) && (long?)bought["balance"] == 500 && (long?)bought["revision"] == 1 &&
                (bool?)bought["persisted"] == false, "Saucer sync reads the ledger without asserting persistence");
            check(Refused(Send(new { op = "mini.open", revision = 1, numbers = new[] { 1, 2, 3 } }), "bad-message") &&
                Refused(Send(new { op = "mgp.credit", amount = 5000 }), "unknown-op"),
                "Saucer accepts no player grid or credit");

            // Two simultaneous requests carrying the same wallet revision must commit only once,
            // even when both were given fresh operation ids by the session.
            runs.ChangeGil(B("fund"), 100);
            var firstId = B("race");
            var secondId = B("race");
            var race = new { op = "mgp.exchange", quantity = 5, revision = 0 };
            var replies = new JsonObject[2];
            Parallel.Invoke(() => replies[0] = Send(race, actor: _ => firstId),
                            () => replies[1] = Send(race, actor: _ => secondId));
            check(replies.Count(Ok) == 1 && replies.Count(r => Refused(r, "stale-saucer-revision")) == 1 &&
                runs.SaucerSync(B("race-sync")) is { Balance: 5, Revision: 1 },
                "Saucer concurrent exchanges commit at most once");

            for (int line = 0; line < 8; line++)
            {
                if (line == 3)
                {
                    var prior = View();
                    check(prior.UsedToday == 3 && Refused(Open(), "daily-limit") && View().Revision == prior.Revision,
                        "Saucer enforces three purchases per reset period");
                    clock.Now = clock.Now.AddSeconds(1);
                    check(View().UsedToday == 0 && View().Balance == prior.Balance, "Saucer 15:00 UTC daily boundary");
                }
                if (line is 4 or 6) clock.Now = clock.Now.AddDays(1);
                var before = View();
                var opened = Open();
                var active = View();
                var id = active.TicketId!;
                var first = Array.FindIndex(active.Cells, x => x != 0);
                check(Ok(opened) && id != null && active.Balance == before.Balance - 10 &&
                    active.UsedToday == before.UsedToday + 1 && active.Cells.Count(x => x > 0) == 1 &&
                    opened["cells"]!.AsArray().Count(x => (int?)x > 0) == 1,
                    $"Saucer line {line} server-issued ticket with one open cell");
                if (line == 0)
                {
                    check(Refused(Open(), "ticket-active") && Refused(Reveal(id!, first), "already-revealed") &&
                        Refused(Reveal(id!, -1), "invalid-cell") && Refused(Reveal(id!, 9), "invalid-cell") &&
                        Refused(Settle(id!, 0), "reveal-incomplete") &&
                        Refused(Send(new { op = "mini.reveal", id, cell = 0, revision = 1 }, actor: B), "unknown-ticket") &&
                        Refused(Send(new { op = "mini.reveal", id, cell = 0, revision = active.Revision }, actor: Wrong),
                            "character-owner-mismatch") &&
                        runs.ListCharacters("saucer-owner").Single(c => c.CharacterId == "saucer-a")
                            .ClientSaucer!.Numbers.SequenceEqual(active.Cells),
                        "Saucer no ticket theft, premature payout, duplicate cell or concealed data leak");
                    Restart();
                    check(View().TicketId == id && View().Cells.SequenceEqual(active.Cells) && View().Balance == 490,
                        "Saucer active ticket, debit and cells survive a new service");
                }
                if (line == 3)
                {
                    clock.Now = clock.Now.AddDays(1);
                    check(View().UsedToday == 0 && Refused(Open(), "ticket-active"), "Saucer pending ticket survives reset");
                }
                var hidden = Enumerable.Range(0, 9).Where(i => active.Cells[i] == 0).ToArray();
                check(hidden.Take(3).All(i => Ok(Reveal(id!, i))) && Refused(Reveal(id!, hidden[3]), "reveal-limit"),
                    $"Saucer line {line} exactly three more cells");
                var ready = View();
                var claim = new { op = "mini.settle", revision = ready.Revision, id, line };
                if (line == 0)
                {
                    check(Refused(Settle(id!, -1), "invalid-line") && Refused(Settle(id!, 8), "invalid-line") &&
                        Refused(Send(new { op = "mini.settle", id, revision = ready.Revision, line, payout = 9999 }), "bad-message") &&
                        View().Revision == ready.Revision, "Saucer invalid lines and forged payouts preserve the ticket");
                }
                var receipt = A("settle");
                var result = Send(claim, actor: _ => receipt);
                int[][] lines = [[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];
                int[] prizes = [10000,36,720,360,80,252,108,72,54,180,72,180,119,36,306,1080,144,1800,3600];
                var cells = result["cells"]!.AsArray().Select(x => (int)x!).ToArray();
                var sum = lines[line].Sum(i => cells[i]);
                var award = prizes[sum - 6];
                check(Ok(result) && (bool?)result["persisted"] == true &&
                    cells.Order().SequenceEqual(Enumerable.Range(1, 9)) &&
                    ready.Cells.Select((v, i) => v == 0 || cells[i] == v).All(x => x) &&
                    (int?)result["payout"] == award && (int?)result["total"] == sum &&
                    View().Balance == ready.Balance + award && View().TicketId == null,
                    $"Saucer line {line} sum and server prize checked");
                if (line == 0) Restart();
                check(JsonNode.DeepEquals(result, Send(claim, actor: _ => receipt)) &&
                    Refused(Send(claim), "stale-saucer-revision") && Refused(Settle(id!, line), "unknown-ticket") &&
                    View().Balance == ready.Balance + award && runs.SaucerSync(B("sync")).Balance == 5,
                    $"Saucer line {line} receipt replay, stale revision and second settlement");
            }
            check(Refused(Send(new { op = "arcade.finish", points = 5, fee = 1 }), "unknown-op"),
                "Saucer no self-reported arcade score or price on wire");
            // Reopen in deferred mode so the placement matrix also exercises rollback and durable close.
            runs.Dispose();
            runs = Load(SaveMode.Deferred);
            TestArcade(() => runs, A, B, Wrong, () => { runs.Dispose(); runs = Load(SaveMode.Deferred); }, check);
        }
        finally { runs.Dispose(); }
    }

    private static void TestArcade(Func<RunService> service, Func<string, Operation> a, Func<string, Operation> b,
        Func<string, Operation> wrong, Action reopen, Action<bool, string> check)
    {
        static bool Refuses(string reason, Action call)
        {
            try { call(); return false; }
            catch (RuleException ex) { return ex.Code == reason; }
        }
        SaucerView Sync() => service().SaucerSync(a("arcade-sync"));
        const int fixtureFee = 3; // never a production default
        (int Machine, int Object, int[] Places, (Grade Grade, int Points, int Prize)[] Cases)[] table =
        [
            (2359297, 2004804, [5038690,5572104],
                [(Grade.Basket,1,20),(Grade.Basket,2,20),(Grade.Basket,3,30),(Grade.Basket,4,30),
                 (Grade.Basket,5,50),(Grade.Basket,6,50)]),
            (2359298, 2005036, [5460148,5646183], [(Grade.LargeBall,0,10),(Grade.SmallBall,0,25)]),
            (2359299, 2005035, [5460142,5646182], [(Grade.Good,0,10),(Grade.Fine,0,15),(Grade.Excellent,0,25)]),
            (2359300, 2005029, [5460149,5646184], [(Grade.Good,0,10),(Grade.Fine,0,15),(Grade.Excellent,0,25)])
        ];
        foreach (var (machine, obj, places, cases) in table)
        foreach (var place in places)
        {
            SaucerArcadeReceipt Start(int? fee = fixtureFee, bool yes = true, int? at = null, int zone = 144) =>
                service().SaucerArcadeStart(a("admit"), zone, Sync().Revision, machine, obj, at ?? place, fee, yes);
            var initial = Sync();
            check(Refuses("arcade-quote-required", () => Start(null)) &&
                Refuses("arcade-quote-required", () => Start(yes: false)) &&
                Refuses("arcade-quote-required", () => Start(-1)) &&
                Refuses("outside-saucer", () => Start(zone: 148)) &&
                Refuses("unknown-arcade-machine", () => Start(at: -1)) &&
                Refuses("insufficient-mgp", () => Start(int.MaxValue)) && Sync().Revision == initial.Revision && Sync().Balance == initial.Balance,
                $"Saucer arcade {place} price, confirmation, zone, placement and insufficient funds");
            var paid = Start();
            var ticket = paid.Visit;
            check(Refuses("saucer-busy", () => Start()) &&
                Refuses("saucer-busy", () => service().SaucerOperate(a("exchange"),144,"mgp.exchange",paid.Revision,1)) &&
                Refuses("unknown-arcade-visit", () => service().SaucerArcadeClose(b("close"),144,1,ticket,Grade.Cancel)) &&
                Refuses("character-owner-mismatch", () => service().SaucerArcadeClose(wrong("close"),144,paid.Revision,ticket,Grade.Cancel)) &&
                Refuses("unknown-arcade-visit", () => service().SaucerArcadeClose(a("close"),144,paid.Revision,
                    ticket with { Fee = fixtureFee + 1 },Grade.Cancel)) &&
                Refuses("invalid-arcade-result", () => service().SaucerArcadeClose(a("close"),144,paid.Revision,ticket,(Grade)999)) &&
                Refuses("invalid-arcade-result", () => service().SaucerArcadeClose(a("close"),144,paid.Revision,ticket,Grade.Basket,0)) &&
                Sync().Arcade == ticket, $"Saucer arcade {place} rejects forged tickets, wrong actor and missing price bands");
            if (place == 5038690) reopen();
            var after = service().SaucerArcadeClose(a("cancel"),144,paid.Revision,ticket,Grade.Cancel);
            check(!after.Active && after.Delta == 0 && after.Balance == initial.Balance - fixtureFee &&
                Refuses("unknown-arcade-visit", () => service().SaucerArcadeClose(a("cancel"),144,after.Revision,ticket,Grade.Cancel)),
                $"Saucer arcade {place} cancel closes once without refund");

            foreach (var (grade, points, prize) in cases)
            {
                var original = Sync();
                var op = a("admit");
                SaucerArcadeReceipt Admit() => service().SaucerArcadeStart(op,144,original.Revision,machine,obj,place,fixtureFee,true);
                var visit = Admit();
                var outcome = a("finish");
                SaucerArcadeReceipt Finish() => service().SaucerArcadeClose(outcome,144,visit.Revision,visit.Visit,grade,points);
                check(visit.Active && visit == Admit() && visit.Delta == -fixtureFee &&
                    Refuses("unknown-arcade-visit", () => service().SaucerArcadeClose(a("close"),144,visit.Revision,ticket,grade,points)),
                    $"Saucer arcade {place} old visit cannot claim the new session");
                var result = Finish();
                if (place == 5038690 && points == 1) reopen();
                check(!result.Active && result.Delta == prize && result == Finish() &&
                    Refuses("unknown-arcade-visit", () => service().SaucerArcadeClose(a("finish"),144,result.Revision,visit.Visit,grade,points)) &&
                    Sync().Balance == original.Balance - fixtureFee + prize && Sync().Arcade == null,
                    $"Saucer arcade {place} {grade} points {points} one-time payment");
            }
        }
    }
}
