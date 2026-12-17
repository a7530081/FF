using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed partial class CompanyActivity
{
    public static void SelfTest(string project, string dir, Action<bool, string> check)
    {
        string? original = Environment.GetEnvironmentVariable(CompanyActivityRules.Switch);
        try
        {
            Environment.SetEnvironmentVariable(CompanyActivityRules.Switch, "1");
            Exercise(project, dir, check);
        }
        catch (Exception e) when (e is RuleException or InvalidOperationException or IOException or UnauthorizedAccessException
            or InvalidDataException or JsonException or ArgumentException)
        {
            check(false, "company checks: " + (e is RuleException rule ? rule.Code : e.GetType().Name));
        }
        finally { Environment.SetEnvironmentVariable(CompanyActivityRules.Switch, original); }
    }

    private static void Exercise(string project, string dir, Action<bool, string> check)
    {
        var kit = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        var inventory = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
        var starters = StarterData.Load(project);
        var catalog = CompanyActivityCatalog.Load(project, inventory);
        check(catalog.StockCount == 857 && catalog.GateCount == 21 && catalog.Gate(65665) == null &&
            catalog.Find(1, 6) is { Company: 1, ItemId: 6017, RequiredRank: 1, Seals: 200 } &&
            catalog.Find(10, 6) is { Company: 2, ItemId: 6018, RequiredRank: 1, Seals: 200 } &&
            catalog.Find(19, 6) is { Company: 3, ItemId: 6019, RequiredRank: 1, Seals: 200 },
            "company 857 nonblank rows, 21 membership gates and three rank-one vouchers");
        check(Enumerable.Range(1, 3).All(g => catalog.Company(g)?.SealItem == g + 19 &&
            catalog.Desk(g) != null && Enumerable.Range(1, 19).All(r => catalog.Grade(g, r) != null)),
            "company 57 rank names, three suppliers and three distinct currencies");

        // No state from a player is used. Fixtures with hypothetical verified balances exist only in a fresh test directory.
        var folder = Directory.CreateDirectory(Path.Combine(dir, "company-" + Guid.NewGuid().ToString("N"))).FullName;
        var path = Path.Combine(folder, "generated.json");
        const string owner = "company-offline";
        var entrants = new Dictionary<string, object>();
        int[] rescue = [66217, 66220];
        void Add(string character, int[] done, int[] paid, ClientCompanyAccount? account, ClientInventory? held = null) =>
            entrants.Add(character, new { characterId = character, ownerId = owner, selectedJobId = "THM",
                progress = new { THM = new JobProgress() }, unlockedJobs = new[] { "THM" },
                clientQuests = new { completed = done }, rewardedQuestIds = paid, clientCompany = account,
                clientInventory = held ?? new ClientInventory() });
        var proof = new ClientCompanyAccount(1, 1, 500, 0);
        Add("old", rescue, rescue, null);
        Add("faked", rescue, [], proof);
        Add("partial", [66217], [66217], proof);
        Add("conflict", [66217, 66220, 66221], rescue, proof);
        Add("wrong", rescue, rescue, proof with { Company = 2 });
        Add("rank", rescue, rescue, proof with { Rank = 20 });
        Add("invalid", rescue, rescue, proof with { Seals = 200001 });
        Add("poor", rescue, rescue, proof with { Seals = 199 });
        var full = new ClientInventory();
        foreach (int bag in InvContainers.Bags)
        for (int slot = 0; slot < InvContainers.Capacity(bag); slot++)
            full.Set(bag, slot, new ItemStack { ItemId = 5594 });
        Add("full", rescue, rescue, proof, full);
        Add("primary", rescue, rescue, proof);
        Add("other", rescue, rescue, proof);
        Add("senior", rescue, rescue, proof with { Rank = 9 });
        Add("second", [66216, 66219], [66216, 66219], new(2, 7, 200, 0));
        Add("third", [66218, 66221], [66218, 66221], new(3, 8, 200, 0));
        string payload = JsonSerializer.Serialize(new { schemaVersion = 1, careers = entrants });
        string hash = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(payload)));
        using (var file = new FileStream(path, FileMode.CreateNew))
            JsonSerializer.Serialize(file, new { version = 1, payload, sha256 = hash });

        int seq = 0;
        string active = "primary";
        Operation Actor(string action) => new($"gc-{++seq}-{action}", owner, active);
        var now = DateTimeOffset.UnixEpoch;
        var desk = catalog.Desk(1)!;
        var position = new RoomWarpState(desk.Territory, desk.Position, false, false, false, false, false, new HashSet<int>());
        var current = position;
        RunService Open(SaveMode mode)
        {
            var service = new RunService(kit, path, saveMode: mode);
            service.AttachItems(inventory, starters);
            return service;
        }
        static JsonObject Request(string op) => new() { ["type"] = "company-op", ["op"] = op, ["ctx"] = 13 };
        static JsonObject QuoteRequest(int cat = 1, int subrow = 6)
        {
            var result = Request("quote");
            result["category"] = cat;
            result["subrow"] = subrow;
            return result;
        }

        using (var runs = Open(SaveMode.Deferred))
        {
            Career Selected() => runs.GetCharacter(owner, active).Career;
            var context = new ActivityContext(project, runs, Actor, Selected, () => current, () => now, _ => {});
            var host = Attach(context)!;
            CompanyReply Send(JsonObject request) => (CompanyReply)host.Handle(request);
            bool Gate(int quest, string? reason)
            {
                var request = Request("quest-check");
                request["quest"] = quest;
                return Send(request).Data is CompanyQuestCheck response && response.Block == reason;
            }
            JsonObject Purchase()
            {
                var quote = (CompanyQuote)Send(QuoteRequest()).Data!;
                var request = QuoteRequest();
                request["op"] = "exchange";
                request["instance"] = desk.Instance;
                request["ticket"] = quote.Ticket;
                request["revision"] = quote.Revision;
                return request;
            }

            var router = new ActivityRouter();
            router.Register(host);
            CompanyReply? status = null;
            check(router.TryHandle("company-op", Request("status"), o => status = (CompanyReply)o) &&
                status is { Ctx: 13, Accepted: true, Data: CompanyProfile { Account: { Company: 1, Rank: 1, Seals: 500 } } },
                "company routed read under the current actor");
            check(Attach(context with { Project = folder })!.Handle(Request("status")) is CompanyReply { Accepted: false },
                "company unavailable registry is not a blank shop");
            check(Gate(66237, null) && Gate(66236, "company-wrong-company") && Gate(67100, "company-rank-too-low"),
                "company faction-only and minimum-rank quest conditions checked separately");
            active = "senior";
            check(Gate(67100, null) && CompanyActivityRules.VerifiedRank(Selected()) == (1, 9),
                "company verified senior balance enables the rank gate, no quest granted");
            active = "old";
            check(CompanyActivityRules.PaidCompany(Selected()) == 1 && Gate(66237, null) &&
                Gate(67100, "company-account-unverified") && Send(QuoteRequest()).Data is CompanyQuote { Ticket: null } &&
                !JsonSerializer.Serialize(Selected()).Contains("ClientCompany", StringComparison.Ordinal),
                "company old character can identify its faction without inventing a rank, seals or account");
            foreach (var id in new[] { "faked", "partial", "conflict", "wrong", "rank", "invalid", "poor" })
            {
                active = id;
                check(Send(QuoteRequest()).Data is CompanyQuote { Block: not null, Ticket: null },
                    "company no usable quote for " + id);
            }
            active = "second";
            check(CompanyActivityRules.VerifiedRank(Selected()) == (2, 7) && Gate(66665, null) &&
                Gate(66668, "company-rank-too-low") && Send(QuoteRequest(10)).Data is CompanyQuote { Block: null },
                "company second branch and rank seven/eight split");
            active = "third";
            check(CompanyActivityRules.VerifiedRank(Selected()) == (3, 8) && Gate(66669, null) &&
                Send(QuoteRequest(19)).Data is CompanyQuote { Block: null }, "company third branch and voucher");
            active = "primary";

            var unexpected = Request("status");
            unexpected["rank"] = 9;
            var malformed = QuoteRequest();
            malformed["category"] = JsonNode.Parse("1.5");
            var invalidCtx = Request("status");
            invalidCtx["ctx"] = new JsonArray();
            check(!Send(unexpected).Accepted && !Send(malformed).Accepted && !Send(invalidCtx).Accepted &&
                !Send(Request("promote")).Accepted && !Send(Request("grant")).Accepted &&
                !Send(QuoteRequest(-1)).Accepted && !Send(QuoteRequest(1, 999)).Accepted &&
                Send(QuoteRequest(10)).Data is CompanyQuote { Block: "company-wrong-company", Ticket: null },
                "company stale, malformed, unauthorized and cross-company requests");
            var itemList = Request("list");
            itemList["category"] = 1;
            check(Send(itemList).Data is CompanyStock[] { Length: > 0 } rows && rows.All(s => s.Company == 1 && s.ItemId > 0),
                "company filtered list preserves subrow ids");
            var swap = Purchase();
            active = "other";
            check(Send(swap).Reason == "company-invalid-quote", "company cannot reuse a quote for a second character at the same revision");
            active = "primary";
            var expired = Purchase();
            now = now.AddSeconds(31);
            check(Send(expired).Reason == "company-quote-expired", "company expired quote");
            var wrongDesk = Purchase();
            wrongDesk["instance"] = catalog.Desk(2)!.Instance;
            check(Send(wrongDesk).Reason == "company-wrong-merchant", "company wrong NPC instance");
            var samples = new[] { position with { InDuty = true }, position with { InCombat = true },
                position with { ZonePending = true }, position with { Mounted = true }, position with { DeathReturning = true },
                position with { Territory = 0 }, position with { Feet = new Vector3(float.NaN) }, position with { Feet = Vector3.Zero } };
            bool blockedAll = true;
            foreach (var sample in samples)
            {
                current = sample;
                blockedAll &= Send(Purchase()).Reason == "company-merchant-out-of-reach";
            }
            current = position;
            check(blockedAll && runs.Revision == 0, "company eight invalid visits refused without writes");

            active = "full";
            check(Send(Purchase()).Reason == "bag-full" && runs.CompanyStatus(Actor("full-check")).Seals == 500 &&
                runs.Revision == 0, "company no debit if a full bag blocks delivery");
            active = "primary";
            var oldQuote = Purchase();
            var changed = Purchase();
            changed["subrow"] = 0;
            check(Send(oldQuote).Reason == "company-invalid-quote" && Send(changed).Reason == "company-invalid-quote" &&
                runs.Revision == 0, "company rejects substituted stock and a replaced quote");
            var pending = Purchase();
            var cloned = Attach(context)!;
            check(cloned.Handle(pending) is CompanyReply { Reason: "company-invalid-quote" } && runs.Revision == 0,
                "company a fresh host cannot consume a previous visit's quote");
            var paid = Purchase();
            var forged = (JsonObject)paid.DeepClone();
            forged["seals"] = 1;
            check(!Send(forged).Accepted && runs.Revision == 0, "company self-quoted discount rejected");
            var first = Send(paid);
            check(first is { Accepted: true, Data: CompanyReceipt { Balance: { Seals: 300, Revision: 1 } } } &&
                !Send(paid).Accepted && runs.Revision == 1, "company exchange pays once at server price");
            check(Send(Purchase()).Reason == "unique-already-owned" && runs.CompanyStatus(Actor("status")).Seals == 300 &&
                runs.Revision == 1, "company duplicate unique item rolls back the debit");
            Environment.SetEnvironmentVariable(CompanyActivityRules.Switch, null);
            check(Attach(context) == null && Send(Request("status")).Reason == "company-disabled" &&
                CompanyActivityRules.VerifiedRank(Selected()) == null, "company disabled and existing host closed");
            Environment.SetEnvironmentVariable(CompanyActivityRules.Switch, "1");
        }

        using (var again = Open(SaveMode.WriteThrough))
        {
            check(again.CompanyStatus(Actor("reload")) is { Seals: 300, Rank: 1, Revision: 1 } &&
                again.ReadInventorySlots(owner, active).Slots.Single(row => row.ItemId == 6017).Quantity == 1,
                "company deferred reload persists stock and currency");
            var purchase = Actor("single");
            var response = again.ExchangeCompanyItem(purchase, catalog, 1, 0, desk.Instance, 1);
            var replay = again.ExchangeCompanyItem(purchase, catalog, 1, 0, desk.Instance, 1);
            check(response.Balance.Seals == 288 && response.Balance == replay.Balance &&
                again.CompanyStatus(Actor("post-replay")) is { Revision: 2, Seals: 288 },
                "company durable receipt replays once");
            bool stale = false;
            try { again.ExchangeCompanyItem(Actor("late"), catalog, 1, 0, desk.Instance, 1); }
            catch (RuleException e) { stale = e.Code == "company-stale-revision"; }
            check(stale && again.CompanyStatus(Actor("post-stale")) is { Revision: 2, Seals: 288 }, "company stale revision cannot spend");
        }
        using var final = Open(SaveMode.Deferred);
        check(final.CompanyStatus(Actor("final")).Seals == 288 &&
            final.ReadInventorySlots(owner, active).Slots.Single(row => row.ItemId == 5594).Quantity == 1,
            "company write-through reload preserves one purchase");
        var receiptA = Actor("first-window");
        var receiptB = Actor("second-window");
        bool TryPay(Operation receipt)
        {
            try { return final.ExchangeCompanyItem(receipt, catalog, 1, 0, desk.Instance, 2).Balance.Revision == 3; }
            catch (RuleException e) when (e.Code == "company-stale-revision") { return false; }
        }
        var attempts = new[] { Task.Run(() => TryPay(receiptA)), Task.Run(() => TryPay(receiptB)) };
        bool[] results = Task.WhenAll(attempts).GetAwaiter().GetResult();
        check(results.Count(ok => ok) == 1 && final.CompanyStatus(Actor("concurrent")) is { Revision: 3, Seals: 276 } &&
            final.ReadInventorySlots(owner, active).Slots.Single(row => row.ItemId == 5594).Quantity == 2,
            "company two requests for the same revision debit only once");
    }
}
