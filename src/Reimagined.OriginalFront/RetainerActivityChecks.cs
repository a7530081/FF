using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed partial class RetainerActivity
{
    public static void SelfTest(string project, string dir, Action<bool, string> check)
    {
        try { ExerciseRetainers(project, dir, check); }
        catch (Exception e) when (e is RuleException or InvalidOperationException or IOException or
            InvalidDataException or JsonException or KeyNotFoundException or ArgumentException)
        {
            check(false, "retainer self-test: " + (e is RuleException rule ? rule.Code : e.GetType().Name));
        }
    }

    private static void ExerciseRetainers(string project, string dir, Action<bool, string> check)
    {
        var data = RetainerActivityCatalog.Load(project);
        var bells = ReadBells(project);
        var skills = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        var items = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
        var starters = StarterData.Load(project);
        var tasks = Enumerable.Range(1, 1103).Select(data.Find).OfType<RetainerActivityCatalog.Venture>().ToArray();
        check(tasks.Length == 176 && tasks.Count(x => x.FishingLog != 0) == 8 &&
            tasks.All(t => items.Find(t.Item)?.Name == t.Name) && items.Find(21072)?.Name == "探險幣" &&
            data.Find(1) is { Category: 34, Level: 1, Item: 5291, MaxMinutes: 60, Experience: 500, Cost: 1 } &&
            data.Find(83) == null, "retainer reviewed tasks, item mappings, token and closed rows");
        check(bells.Count == 29 && bells.Values.Select(b => b.Territory).Distinct().Count() == 14 &&
            bells[4167365].Territory == 129, "retainer 29 placed bells across 14 supplied maps");

        // Synthetic settlement only. The real city quest scenes remain unmounted and untested.
        var fixture = new QuestDef(66969, "settlement fixture", 1, "all", 0, [], "all", 1, 2,
            [new(0, "accept", [1], []), new(1, "talk", [2], []), new(255, "report", [2], [])],
            new QuestRewardDef(0, 0, [], []));
        var path = Path.Combine(dir, "retainer-" + Guid.NewGuid().ToString("N"), "synthetic.json");
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        RunService Open(SaveMode mode)
        {
            var runs = new RunService(skills, path, saveMode: mode);
            runs.AttachItems(items, starters);
            runs.AttachQuests(new QuestCatalog([fixture], new Dictionary<int, HashSet<int>>()));
            return runs;
        }
        const string owner = "retainer-owner", original = "retainer-character", other = "retainer-other";
        var character = original;
        int serial = 0;
        Operation Op(string name) => new($"retainer-{name}-{Interlocked.Increment(ref serial)}", owner, character);
        const long start = 1_800_000_000;
        long now = start;
        var location = new RoomWarpState(129, bells[4167365].Feet, false, false, false, false, false, new HashSet<int>());
        ActivityContext Context(RunService runs) => new(project, runs, Op, () => runs.GetCharacter(owner, character).Career,
            () => location, () => DateTimeOffset.FromUnixTimeSeconds(now), _ => { });
        int minutes = 60, tier = 0;
        RetainerTerms Quote(Operation actor, RetainerOrder order) => new(actor, order, minutes, tier);
        string id = "";
        JsonObject Message(string op, long revision = 0, int task = 1)
        {
            var m = new JsonObject { ["ctx"] = 92L, ["type"] = "retainer-op", ["op"] = op };
            if (op is "offers" or "send" or "collect") { m["bell"] = 4167365; m["retainer"] = id; }
            if (op is "send" or "collect") m["revision"] = revision;
            if (op is "send" or "collect" or "inspect") m["task"] = task;
            return m;
        }
        static Reply Invoke(RetainerActivity a, JsonObject m) => (Reply)a.Handle(m);
        static bool Refused(Action a, string reason)
        {
            try { a(); return false; }
            catch (RuleException e) { return e.Code == reason; }
        }
        var source = Guid.NewGuid();
        var qualification = new RetainerQualifications(skills.Job("THM").SourceClassJobId, 1, 0, 0);
        using (var runs = Open(SaveMode.Deferred))
        {
            runs.CreateCharacter(Op("create"), "THM");
            runs.GetInventorySnapshot(Op("inventory"));
            var context = Context(runs);
            var closed = new RetainerActivity(context, data, bells, null);
            var host = new RetainerActivity(context, data, bells, Quote);
            var router = new ActivityRouter();
            router.Register(host);
            object? routed = null;
            check(router.TryHandle(host.MessageType, Message("status"), reply => routed = reply) &&
                routed is Reply { Ctx: 92, Accepted: true, Status: { Unlocked: false, Roster.Length: 0 } } &&
                (Attach(context) != null) == (Environment.GetEnvironmentVariable(Switch) == "1") &&
                Attach(context with { Project = dir }) == null, "retainer optional route, empty legacy role, missing data disabled");
            check(Invoke(host, Message("inspect")).Venture?.Item == 5291 &&
                Invoke(host, Message("inspect", task: 83)).Reason == "retainer-closed" &&
                Invoke(host, Message("hire")).Reason == "retainer-request" &&
                Refused(() => runs.RecordRetainer(Op("grade"), source, qualification with {Level = 2}), "retainer-owner-level"),
                "retainer no wire hire, no invented task or level above owner");
            id = runs.RecordRetainer(Op("roster"), source, qualification);
            check(Invoke(host, Message("send")).Reason == "retainer-locked" &&
                Invoke(host, Message("offers")).Reason == "retainer-locked", "retainer requires one of three completed unlocks");
            check(runs.QuestAccept(Op("accept"), 66969, 1).Accepted &&
                runs.QuestTalk(Op("talk"), 66969, 2, 1).Accepted &&
                Invoke(host, Message("send")).Reason == "retainer-locked" &&
                runs.QuestComplete(Op("complete"), 66969, 2, -1).Accepted,
                "retainer requires settled turn-in, active quest is insufficient");
            check(Invoke(host, Message("offers")).Offers?.Contains(1) == true &&
                Invoke(host, Message("send", task: 2)).Reason == "retainer-requirements" &&
                Invoke(host, Message("send", task: 308)).Reason == "retainer-requirements" &&
                Invoke(host, Message("send")).Reason == "retainer-tokens",
                "retainer class, level and bag token requirements");
            if (!runs.GrantItem(Op("tokens"), 21072, 6).Result.Accepted) throw new InvalidOperationException("fixture tokens");
            var rev = runs.Revision;
            var req = Message("send");
            bool malformed = true;
            foreach (var key in new[] { "owner", "now", "tokens", "tier", "minutes", "reward", "taskId", "job", "result" })
            {
                var forged = Message("send");
                forged[key] = 1;
                malformed &= Invoke(host, forged).Reason == "retainer-unexpected-field";
            }
            foreach (var key in new[] { "ctx", "type", "op", "revision", "task", "bell", "retainer" })
            {
                var forged = Message("send");
                forged[key] = new JsonArray();
                malformed &= !Invoke(host, forged).Accepted;
            }
            check(malformed && !Invoke(host, new JsonObject()).Accepted && runs.Revision == rev,
                "retainer rejects malformed data and forged eligibility, price, yield and timestamp");
            var initial = location;
            bool guarded = true;
            foreach (var blocked in new[] { initial with { Territory = 131 }, initial with { Feet = Vector3.Zero },
                initial with { Feet = new Vector3(float.NaN) }, initial with { InCombat = true },
                initial with { InDuty = true }, initial with { Mounted = true }, initial with { DeathReturning = true },
                initial with { ZonePending = true } })
            {
                location = blocked;
                guarded &= Invoke(host, req).Reason == "retainer-bell";
            }
            location = initial;
            check(guarded && runs.Revision == rev, "retainer requires current bell, range and available character");
            tier = 5;
            var badTier = Invoke(host, req);
            tier = 0; minutes = 61;
            var badTime = Invoke(host, req);
            minutes = 60;
            check(Invoke(closed, req).Reason == "retainer-terms-required" &&
                badTier.Reason == "retainer-terms-required" && badTime.Reason == "retainer-terms-required" &&
                runs.Revision == rev, "retainer refuses missing or invalid authority before charging");
            var delayed = new RetainerActivity(context, data, bells, (actor, order) =>
            {
                location = initial with { ZonePending = true };
                return Quote(actor, order);
            });
            check(Invoke(delayed, req).Reason == "retainer-bell" && runs.Revision == rev,
                "retainer quote cannot survive a transition");
            location = initial;
            var sent = Invoke(host, JsonNode.Parse(req.ToJsonString())!.AsObject());
            check(sent is { Accepted: true, Receipt: { Item: 21072, Quantity: -1, Changed.Count: 1, Worker.Revision: 1 } } &&
                sent.Receipt.Worker.Due == start + 3600 && Invoke(host, req).Reason == "retainer-stale" &&
                Invoke(host, Message("send", 1)).Reason == "retainer-busy" &&
                Invoke(host, Message("status")).Status?.Tokens == 5, "retainer authoritative UTC dispatch, one debit");
            now = start + 3599;
            check(Invoke(host, Message("collect", 1)).Reason == "retainer-wait" &&
                Invoke(host, Message("collect", 1, 83)).Reason == "retainer-closed",
                "retainer prevents early collection and task substitution");
            character = other;
            runs.CreateCharacter(Op("create"), "THM");
            runs.QuestGrant(Op("fixture-only"), [66970]);
            check(Invoke(host, Message("collect", 1)).Reason == "retainer-locked" &&
                Invoke(host, Message("status")).Status is { Unlocked: false, Roster.Length: 0 },
                "retainer test grant alone cannot unlock ventures");
            character = "second-unlocked";
            runs.CreateCharacter(Op("create"), "THM");
            runs.QuestAccept(Op("accept"), 66969, 1);
            runs.QuestTalk(Op("talk"), 66969, 2, 1);
            runs.QuestComplete(Op("complete"), 66969, 2, -1);
            check(Invoke(host, Message("collect", 1)).Reason == "retainer-missing" &&
                Invoke(host, Message("status")).Status is { Unlocked: true, Roster.Length: 0 } &&
                Refused(() => runs.RecordRetainer(Op("copy"), source, qualification), "retainer-already-recorded"),
                "retainer live actor change isolates roster, vendor and claims");
            character = original;
            var wrong = new RetainerActivity(context with { Op = s => Op(s) with { CharacterId = other } }, data, bells, Quote);
            check(Invoke(wrong, req).Reason == "retainer-actor", "retainer current role must match operation owner");
        }

        using (var runs = Open(SaveMode.WriteThrough))
        {
            var host = new RetainerActivity(Context(runs), data, bells, null);
            now++;
            var status = Invoke(host, Message("status"));
            check(status is { CanQuote: false, Status.Tokens: 5 } &&
                status.Status.Roster.Single() is { Ready: true, Revision: 1, Task: 1 },
                "retainer reload retains due contract without another quote");
            var stock = runs.GetInventorySnapshot(Op("bag"));
            int empty = InvContainers.Bags.Length * InvContainers.BagSize - stock.Slots.Count(x => InvContainers.IsBag(x.Container));
            var full = runs.GrantItem(Op("fill"), 6329, empty);
            var rev = runs.Revision;
            check(full.Result.Accepted && Invoke(host, Message("collect", 1)).Reason == "bag-full" &&
                runs.Revision == rev && Invoke(host, Message("status")).Status?.Roster.Single().Ready == true,
                "retainer failed deposit preserves the claim");
            var slot = runs.GetInventorySnapshot(Op("bag")).Slots.First(x => x.ItemId == 6329);
            runs.InventoryOperate(Op("space"), new InventoryRequest("discard", slot.Container, slot.Slot, SrcItem: slot.ItemId));
            var settled = Invoke(host, Message("collect", 1));
            check(settled is { Accepted: true, Receipt: { Item: 5291, Quantity: 5, Worker: { Task: null, Revision: 2, PendingExperience: 500 } } } &&
                Invoke(host, Message("collect", 1)).Reason == "retainer-stale" &&
                Invoke(host, Message("collect", 2)).Reason == "retainer-inactive",
                "retainer collect at exact deadline, defer retainer XP, prevent duplicate collection");
        }
        using (var runs = Open(SaveMode.Deferred))
        {
            var host = new RetainerActivity(Context(runs), data, bells, Quote);
            int[] amounts = [5, 7, 10, 12, 15];
            bool valid = true;
            for (tier = 1; tier <= 4; tier++)
            {
                minutes = tier + 1;
                var send = Op("send");
                var order = new RetainerOrder(id, 2 * tier, 1);
                var first = runs.RetainerTransact(send, data, order, false, now, Quote(send, order));
                var replay = runs.RetainerTransact(send, data, order, false, now + 5, Quote(send, order));
                valid &= first.Worker.Due == now + 60L * minutes && first.Worker == replay.Worker;
                now += 60 * minutes;
                var result = Invoke(host, Message("collect", 2 * tier + 1));
                valid &= result.Accepted && result.Receipt?.Quantity == amounts[tier];
            }
            var final = Invoke(host, Message("status")).Status!;
            var bag = runs.GetInventorySnapshot(Op("result"));
            check(valid && final is { Tokens: 1 } && final.Roster.Single() is { PendingExperience: 2500, Revision: 10 } &&
                bag.Slots.Where(s => s.ItemId == 5291).Sum(x => x.Quantity) == amounts.Sum(),
                "retainer five verified yield columns, deadline and operation receipt replay");
            var operations = Enumerable.Range(0, 2).Select(_ => Op("concurrent")).ToArray();
            var shared = new RetainerOrder(id, 10, 1);
            var outcomes = new bool[2];
            Parallel.For(0, 2, i =>
            {
                var op = operations[i];
                try
                {
                    runs.RetainerTransact(op, data, shared, false, now, new RetainerTerms(op, shared, 1, 0));
                    outcomes[i] = true;
                }
                catch (RuleException e) when (e.Code == "retainer-stale") { }
            });
            check(outcomes.Count(x => x) == 1 && Invoke(host, Message("status")).Status?.Tokens == 0,
                "retainer concurrent dispatches spend the last token only once");
            now += 60;
            var claims = Enumerable.Range(0, 2).Select(_ => Op("settle")).ToArray();
            var collected = new bool[2];
            Parallel.For(0, 2, i =>
            {
                try
                {
                    runs.RetainerTransact(claims[i], data, shared with { Revision = 11 }, true, now);
                    collected[i] = true;
                }
                catch (RuleException e) when (e.Code == "retainer-stale") { }
            });
            check(collected.Count(x => x) == 1 && Invoke(host, Message("status")).Status?.Roster.Single().Revision == 12,
                "retainer concurrent collections return one yield");
        }
    }
}
