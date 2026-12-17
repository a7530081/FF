using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>Only generated characters under the self-test scratch directory. No listener or live state.</summary>
internal static class EstateChecks
{
    public static void Run(string root, string dir, Action<bool, string> check)
    {
        try { Exercise(root, dir, check); }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException or RuleException or InvalidOperationException)
        {
            check(false, "estate self-test: " + (e is RuleException rejection ? rejection.Code : e.GetType().Name));
        }
    }

    private static void Exercise(string root, string dir, Action<bool, string> check)
    {
        var data = EstateCatalog.Load(Path.Combine(root, EstateHost.CatalogPath));
        var skills = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
        var items = ItemCatalog.Load(Path.Combine(root, "data/original-client/items/items.json"));
        var starters = StarterData.Load(root);
        const int board = 4387737, proofItem = 6320, indoor = 6601, outdoor = 6686;
        var plot = data.Plot(board)!;
        check(data.PlotCount == 300 && data.PermitCount == 45 && plot.Size == 0 && plot.District == 339 &&
            plot.StorageCapacity(false) == 200 && plot.StorageCapacity(true) == 20 &&
            data.Plot(4387476)?.StorageCapacity(false) == 300 && data.Plot(4387537)?.StorageCapacity(true) == 40 &&
            data.Compatible(plot).All(p => p.Interior == 282 && items.Find(p.Item)?.Ui == 64) &&
            items.Find(indoor)?.Ui == 77 && items.Find(outdoor)?.Ui == 76, "estate catalog, compatible permits and distinct storage limits");

        check(data.MatchesItems(items.Find) && !data.MatchesItems(id => id == 6329 ? null : items.Find(id)) &&
            data.SupportsObject(6602, false) && data.SupportsObject(6476, true) && !data.SupportsObject(16935, false) &&
            !data.SupportsObject(6602, true), "estate all 45 permits, four reviewed objects, wrong domain and special removal blocked");

        var roomChair = new EstateFurnishing(3, indoor, false, null);
        var yardChair = new EstateFurnishing(4, outdoor, true, new EstatePosition(1, 0, 2, 0));
        var house = new ClientEstateState(1, board, 5, proofItem, [roomChair, yardChair]);
        bool Invalid(ClientEstateState estate)
        {
            try { data.Describe(estate); return false; }
            catch (RuleException ex) { return ex.Code == "estate-invalid-state"; }
        }
        check(data.Describe(null) == null && data.Describe(house with { Permit = 0, Furnishings = [] }) == null &&
            data.Describe(house) is { District: 339, Interior: 282, Room: { Placed: 0, Stored: 1, RemainingStorage: 199 },
                Yard: { Placed: 1, Stored: 0, RemainingStorage: 20 } },
            "estate loaded permit derives capacities, not a placement limit");
        check(Invalid(house with { Ward = 0 }) && Invalid(house with { Placard = int.MaxValue }) &&
            Invalid(house with { Permit = 0 }) && Invalid(house with { Permit = 6323 }) &&
            Invalid(house with { Permit = 6329 }) && Invalid(house with { Furnishings = null! }) &&
            Invalid(house with { Furnishings = [null!] }),
            "estate invalid ward, board, house, permit, missing inventory and null fixture are rejected");
        check(Invalid(house with { Furnishings = [roomChair, yardChair with { Token = roomChair.Token }] }) &&
            Invalid(house with { Furnishings = [roomChair with { Token = 2 }] }) &&
            Invalid(house with { Furnishings = [roomChair with { Token = 6 }] }) &&
            Invalid(house with { Furnishings = [roomChair with { Yard = true }] }) &&
            Invalid(house with { Furnishings = [roomChair with { Item = 16935 }] }) &&
            Invalid(house with { Furnishings = [yardChair with { Position = new EstatePosition(0, 0, 0, double.PositiveInfinity) }] }),
            "estate ambiguous, pre-construction or future tokens, wrong item type and unsafe position are rejected");
        foreach (bool yard in new[] { false, true })
        {
            var entries = Enumerable.Range(3, plot.StorageCapacity(yard))
                .Select(n => new EstateFurnishing(n, yard ? outdoor : indoor, yard, null)).ToList();
            var limitCase = house with { Revision = 500, Furnishings = entries };
            var counted = data.Describe(limitCase)!;
            entries.Add(entries[0] with { Token = 499 });
            check((yard ? counted.Yard : counted.Room).RemainingStorage == 0 && Invalid(limitCase),
                "estate persisted storage capacity enforced on reload, yard " + yard);
        }

        var path = Path.Combine(dir, "estate-" + Guid.NewGuid().ToString("N"), "synthetic.json");
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        RunService Open(SaveMode mode)
        {
            var service = new RunService(skills, path, saveMode: mode);
            service.AttachItems(items, starters);
            return service;
        }
        var serial = 0;
        var owner = "fixture-owner";
        var character = "fixture-character";
        Operation Actor(string action) => new($"estate-{action}-{Interlocked.Increment(ref serial)}", owner, character);
        var current = new RoomWarpState(339, Vector3.Zero, false, false, false, false, false, new HashSet<int>());
        // The following quote, rank, placement limit and location are fixtures only.
        int rank = 9, ward = 1, company = 1, limit = 1;
        long price = 17;
        EstateApproval Approve(Operation actor, EstateRequest request, RoomWarpState location) =>
            new(actor, request, ward, location.Territory, true, price, company, rank, limit);
        EstateStanding Standing(Operation actor) => new(actor, company, rank);
        EstateHost Connect(RunService s) => new(s, data, Actor, () => current, Approve, Standing);
        JsonObject Request(string op, long revision, int placard = board) =>
            new() { ["type"] = "estate-op", ["op"] = op, ["ctx"] = 62L, ["revision"] = revision, ["placard"] = placard };
        JsonObject WithItem(RunService s, string op, long revision, int item)
        {
            var slot = s.GetInventorySnapshot(Actor("source")).Slots.First(x => x.ItemId == item && InvContainers.IsBag(x.Container));
            var message = Request(op, revision);
            message["item"] = item;
            message["container"] = slot.Container;
            message["slot"] = slot.Slot;
            if (op == "place")
            {
                message["x"] = 0.5; message["y"] = 0; message["z"] = 1; message["yaw"] = -0.5;
            }
            return message;
        }
        JsonObject WithToken(string op, long revision, long token)
        {
            var msg = Request(op, revision);
            msg["token"] = token;
            return msg;
        }
        long xp = Enumerable.Range(1, 49).Sum(RunService.CareerExperienceToNext);
        void Seed(RunService service)
        {
            service.CreateCharacter(Actor("create"), "THM");
            service.ChangeGil(Actor("seed"), 25);
        }
        var buy = new EstateRequest("buy", board, 0);
        Operation key = Actor("sale");
        EstateApproval proof = Approve(key, buy, current);

        using (var runs = Open(SaveMode.Deferred))
        {
            Seed(runs);
            var host = Connect(runs);
            var closed = new EstateHost(runs, data, Actor, () => current);
            var configured = EstateHost.Attach(runs, root, Actor, () => current);
            bool enabled = Environment.GetEnvironmentVariable("OF_HOUSING") == "1" &&
                Environment.GetEnvironmentVariable("OF_ESTATE") == "1";
            check((configured is not null) == enabled && EstateHost.Attach(runs, dir, Actor, () => current) is null &&
                (configured is null || configured.Handle(Request("buy", 0)).Reason == "estate-approval-required"),
                "estate both switches and an intact catalog are required, with no default buying authority");
            var forged = Request("buy", 0);
            forged["price"] = 1;
            forged["approved"] = true;
            var before = runs.Revision;
            check(host.Handle(null).Reason == "estate-invalid-request" &&
                host.Handle(new JsonObject { ["op"] = "status", ["ctx"] = new JsonArray() }).Reason == "estate-invalid-request" &&
                host.Handle(new JsonObject { ["op"] = "status", ["ctx"] = -1 }) is { Ctx: 0, Accepted: false } &&
                host.Handle(new JsonObject { ["op"] = "status", ["type"] = "other" }).Reason == "estate-invalid-request" &&
                host.Handle(new JsonObject { ["op"] = "no-echo" }) is { Op: "", Reason: "estate-unknown-operation" } &&
                host.Handle(new JsonObject { ["op"] = "status", ["ward"] = 1 }).Reason == "estate-unexpected-field" &&
                runs.Revision == before, "estate invalid context, message type, operation and ward cannot issue a transaction");
            check(closed.Handle(Request("buy", 0)).Reason == "estate-approval-required" &&
                host.Handle(forged).Reason == "estate-unexpected-field" &&
                host.Handle(new JsonObject { ["op"] = "inspect", ["placard"] = board }) is { Accepted: true, Plot.Permits.Length: 3 } &&
                host.Handle(new JsonObject { ["op"] = "inspect", ["placard"] = 4522070 }).Reason == "estate-wrong-territory" &&
                host.Handle(Request("buy", 0)).Reason == "estate-not-qualified" && runs.Revision == before,
                "estate inspection is local, forged authority, missing approvals and underlevel do not write");
            runs.GrantCareerExperience(Actor("level"), "THM", xp);
            var preview = host.Handle(new JsonObject { ["op"] = "inspect", ["placard"] = board });
            var offerOnly = new EstateHost(runs, data, Actor, () => current, Approve);
            var wrongActor = new EstateHost(runs, data, Actor, () => current, Approve, _ => Standing(key));
            var wrongRank = new EstateHost(runs, data, Actor, () => current, Approve, actor => new EstateStanding(actor, company, 10));
            check(preview.Plot is { LevelReady: true, RankVerified: false, RankReady: false } &&
                offerOnly.Handle(Request("buy", 0)).Reason == "estate-not-qualified" &&
                wrongActor.Handle(Request("buy", 0)).Reason == "estate-not-qualified" &&
                wrongRank.Handle(Request("buy", 0)).Reason == "estate-not-qualified",
                "estate level fifty cannot replace a verified rank, wrong actor and changed rank are rejected");
            rank = 8;
            bool rankRejected = host.Handle(Request("buy", 0)).Reason == "estate-not-qualified";
            rank = 9; company = 0;
            bool companyRejected = host.Handle(Request("buy", 0)).Reason == "estate-not-qualified";
            company = 1; price = 0;
            bool quoteRejected = host.Handle(Request("buy", 0)).Reason == "estate-unverified-sale";
            price = 26;
            bool poor = host.Handle(Request("buy", 0)).Reason == "estate-insufficient-gil";
            price = 17;
            current = current with { Territory = 641 };
            bool quest = host.Handle(Request("buy", 0, 6791259)).Reason == "estate-district-quest";
            current = current with { Territory = 339, ZonePending = true };
            check(rankRejected && companyRejected && quoteRejected && poor && quest &&
                host.Handle(Request("buy", 0)).Reason == "estate-unavailable" &&
                runs.EstateStatus(Actor("check")) is { Estate: null, Gil: 25 }, "estate rank, company, live quote, funds, quest and transition guards");
            current = current with { ZonePending = false };
            var displaced = new EstateHost(runs, data, Actor, () => current, (actor, request, location) =>
            {
                var accepted = Approve(actor, request, location);
                current = current with { Feet = Vector3.UnitX };
                return accepted;
            }, Standing);
            var displacedSale = displaced.Handle(Request("buy", 0));
            current = current with { Feet = new Vector3(float.NaN, 0, 0) };
            check(displacedSale.Reason == "estate-location-changed" &&
                host.Handle(Request("buy", 0)).Reason == "estate-unavailable" &&
                runs.EstateStatus(Actor("check")) is { Estate: null, Gil: 25 },
                "estate moving between offer and commit or an invalid location preserves the plot and wallet");
            current = current with { Feet = Vector3.Zero };
            var malformedBuy = buy with { Token = 7 };
            try
            {
                runs.ChangeEstate(key, data, malformedBuy, proof with { Request = malformedBuy }, Standing(key));
                check(false, "estate request shape");
            }
            catch (RuleException e)
            {
                check(e.Code == "estate-invalid-request" && runs.EstateStatus(Actor("check")) is { Estate: null, Gil: 25 },
                    "estate rules reject an unrelated object token even after host approval");
            }
            var purchase = runs.ChangeEstate(key, data, buy, proof, Standing(key));
            check(purchase is { Estate.Revision: 1, Gil: 8 } && purchase.Changed.Any(x => x.Container == InvContainers.Gil) &&
                host.Handle(Request("buy", 0)).Reason == "estate-stale-revision", "estate confirmed sale debits once and rejects a stale revision");
            var badProof = Actor("wrong-proof");
            try { runs.ChangeEstate(badProof, data, buy, proof); check(false, "estate operation-bound proof"); }
            catch (RuleException ex) { check(ex.Code == "estate-approval-required", "estate operation-bound proof"); }
            owner = "fixture-other";
            check(host.Handle(new JsonObject { ["op"] = "status" }).Reason == "character-owner-mismatch", "estate status is owner-only");
            character = "fixture-second";
            Seed(runs);
            runs.GrantCareerExperience(Actor("level"), "THM", xp);
            check(host.Handle(Request("buy", 0)).Reason == "estate-occupied" &&
                host.Handle(Request("store", 0)).Reason == "estate-invalid-token" &&
                runs.EstateStatus(Actor("check")).Gil == 25, "estate taken plot leaves the second wallet intact");
            owner = "fixture-owner"; character = "fixture-alt";
            Seed(runs);
            runs.GrantCareerExperience(Actor("level"), "THM", xp);
            check(host.Handle(Request("buy", 0, 4387476)).Reason == "estate-already-owned",
                "estate one personal plot per owner in this save");
            character = "fixture-character";
        }

        using (var runs = Open(SaveMode.WriteThrough))
        {
            var host = Connect(runs);
            var revision = runs.Revision;
            var replay = runs.ChangeEstate(key, data, buy, proof);
            check(replay is { Estate.Revision: 1, Gil: 8 } && runs.Revision == revision &&
                runs.EstateStatus(Actor("check")).Gil == 8, "estate deferred reopen and durable replay do not double debit");
            try
            {
                runs.ChangeEstate(key, data, buy, proof with { CurrentPrice = 19 });
                check(false, "estate reused receipt with changed quote");
            }
            catch (RuleException e) { check(e.Code == "operation-conflict" && runs.Revision == revision,
                "estate same operation with a different quote conflicts without writing"); }
            foreach (var item in new[] { proofItem, 6323, 6329, indoor, outdoor })
                if (!runs.GrantItem(Actor("grant"), item, 1).Result.Accepted) throw new InvalidOperationException("fixture item");
            var build = WithItem(runs, "build", 1, proofItem);
            var wrong = WithItem(runs, "build", 1, 6323);
            wrong["item"] = proofItem;
            ward = 2;
            var denied = host.Handle(build);
            ward = 1;
            check(denied.Reason == "estate-not-owner" && host.Handle(wrong).Reason == "estate-source-mismatch" &&
                host.Handle(WithItem(runs, "build", 1, 6323)).Reason == "estate-incompatible-permit" &&
                host.Handle(WithItem(runs, "build", 1, 6329)).Reason == "estate-incompatible-permit" &&
                host.Handle(WithItem(runs, "place", 1, outdoor)).Reason == "estate-house-required",
                "estate ward, actual bag slot, size, district and construction gate");
            var built = host.Handle(build);
            build["revision"] = 2;
            check(built is { Accepted: true, Ctx: 62, Estate.Permit: proofItem, Changed.Count: 1 } &&
                host.Handle(build).Reason == "estate-already-built" &&
                runs.GetInventorySnapshot(Actor("after-build")).Slots.All(x => x.ItemId != proofItem),
                "estate construction consumes the actual permit exactly once");
            var yard = WithItem(runs, "place", 2, outdoor);
            var malformed = (JsonObject)yard.DeepClone();
            malformed["x"] = double.NaN;
            limit = 0;
            check(host.Handle(yard).Reason == "estate-placement-unavailable" &&
                host.Handle(malformed).Reason == "estate-invalid-position", "estate missing capacity and nonfinite coordinates cannot place");
            limit = 1;
            check(host.Handle(WithItem(runs, "place", 2, indoor)).Reason == "estate-placement-unavailable" &&
                host.Handle(yard) is { Accepted: true, Estate.Revision: 3 } &&
                host.Handle(WithToken("retrieve", 3, 3)).Reason == "estate-storage-required" &&
                host.Handle(WithToken("store", 3, 3)).Accepted &&
                host.Handle(WithToken("store", 4, 3)).Reason == "estate-already-stored", "estate yard placement and single storage transfer");
            current = current with { Territory = 282 };
            check(host.Handle(WithToken("retrieve", 4, 3)).Reason == "estate-object-mismatch" &&
                host.Handle(WithItem(runs, "place", 4, indoor)).Accepted &&
                host.Handle(WithToken("store", 5, 5)) is { Accepted: true, Estate.Revision: 6 },
                "estate indoor storage is distinct and cannot retrieve a yard item");
        }
        using (var runs = Open(SaveMode.Deferred))
        {
            var host = Connect(runs);
            var held = host.Handle(new JsonObject { ["op"] = "status" });
            var bag = runs.GetInventorySnapshot(Actor("bag"));
            check(held is { Accepted: true, Estate.Revision: 6,
                Storage.Room: { Stored: 1, Placed: 0, StorageCapacity: 200, RemainingStorage: 199 },
                Storage.Yard: { Stored: 1, Placed: 0, StorageCapacity: 20, RemainingStorage: 19 } },
                "estate read-only inventory derives each domain once after a reload");
            check(held is { Estate.Permit: proofItem, Estate.Furnishings.Count: 2, Gil: 8 } &&
                held.Estate.Furnishings.All(f => f.Position is null) && bag.Slots.All(x => x.ItemId is not (indoor or outdoor)),
                "estate reopen keeps stored items out of the bag");
            int empty = InvContainers.Bags.Length * InvContainers.BagSize - bag.Slots.Count(x => InvContainers.IsBag(x.Container));
            bool filled = runs.GrantItem(Actor("fill"), 6329, empty).Result.Accepted;
            var full = host.Handle(WithToken("retrieve", 6, 5));
            check(filled && full.Reason == "bag-full" && runs.EstateStatus(Actor("check")).Estate is { Revision: 6, Furnishings.Count: 2 },
                "estate full bag rolls back withdrawal");
            foreach (var slot in runs.GetInventorySnapshot(Actor("bag")).Slots.Where(x => x.ItemId == 6329).TakeLast(2))
                runs.InventoryOperate(Actor("free"), new InventoryRequest("discard", slot.Container, slot.Slot, SrcItem: slot.ItemId));
            var replies = new EstateReply[2];
            Parallel.For(0, replies.Length, new ParallelOptions { MaxDegreeOfParallelism = 2 }, index =>
            {
                replies[index] = host.Handle(WithToken("retrieve", 6, 5));
            });
            check(replies.Count(r => r is { Accepted: true, Estate.Revision: 7, Storage.Room.Stored: 0, Changed.Count: 1 }) == 1 &&
                replies.Count(r => r.Reason == "estate-stale-revision") == 1 &&
                runs.GetInventorySnapshot(Actor("claim-race")).Slots.Count(x => x.ItemId == indoor) == 1,
                "estate concurrent same-token withdrawals return one item, one commit and one stale request");
            var returned = replies.First(r => r.Accepted);
            current = current with { Territory = 339 };
            var yard = host.Handle(WithToken("retrieve", 7, 3));
            var end = runs.GetInventorySnapshot(Actor("final"));
            check(returned.Accepted && yard is { Accepted: true, Estate.Revision: 8, Estate.Furnishings.Count: 0 } &&
                host.Handle(WithToken("retrieve", 8, 3)).Reason == "estate-object-mismatch" &&
                end.Gil == 8 && end.Slots.Count(x => x.ItemId == outdoor) == 1 && end.Slots.Count(x => x.ItemId == indoor) == 1,
                "estate repeated retrieval returns neither extra goods nor extra gil");

            // A different ward has its own plot. Fill its yard storage under the actual small-house limit.
            owner = "fixture-other";
            character = "fixture-second";
            ward = 2;
            check(host.Handle(Request("buy", 0)) is { Accepted: true, Estate.Ward: 2, Gil: 8 } &&
                runs.GrantItem(Actor("permit"), proofItem, 1).Result.Accepted &&
                host.Handle(WithItem(runs, "build", 1, proofItem)).Accepted,
                "estate same placard in a different ward can be held independently");
            int cap = plot.StorageCapacity(true);
            if (!runs.GrantItem(Actor("yard-stock"), 6476, cap + 1).Result.Accepted)
                throw new InvalidOperationException("yard stock");
            var stock = runs.GetInventorySnapshot(Actor("yard-stock")).Slots.Where(x => x.ItemId == 6476).ToArray();
            long version = 2;
            EstateResult Commit(EstateRequest request)
            {
                var actor = Actor("bulk");
                return runs.ChangeEstate(actor, data, request, Approve(actor, request, current));
            }
            foreach (var seat in stock)
            {
                var put = Commit(new EstateRequest("place", board, version, seat.ItemId, seat.Container, seat.Slot,
                    new EstatePosition(1, 0, 2, 0)));
                version = put.Estate!.Revision;
                if (put.Estate.Furnishings.Count > cap) break;
                version = Commit(new EstateRequest("store", board, version, Token: version)).Estate!.Revision;
            }
            var blocked = host.Handle(WithToken("store", version, version));
            var retained = runs.EstateStatus(Actor("yard-limit")).Estate!;
            check(blocked.Reason == "estate-storage-full" && retained.Revision == version &&
                retained.Furnishings.Count(x => x.Position is null) == cap &&
                retained.Furnishings.Count(x => x.Position is not null) == 1,
                "estate twenty stored yard fixtures leave the twenty-first placed on a full storage rejection");
            current = current with { Territory = 282 };
            runs.GrantItem(Actor("indoor-stock"), 6602, 1);
            var extra = host.Handle(WithItem(runs, "place", version, 6602));
            check(extra.Accepted && host.Handle(WithToken("store", version + 1, version + 1)).Accepted &&
                host.Handle(WithToken("retrieve", version + 2, version + 1)).Accepted &&
                runs.GetInventorySnapshot(Actor("indoor-check")).Slots.Count(x => x.ItemId == 6602) == 1,
                "estate indoor transfers still work when yard storage is full");
        }
        using (var runs = Open(SaveMode.WriteThrough))
        {
            var closed = new EstateHost(runs, data, Actor, () => current);
            current = current with { Territory = 339 };
            var held = closed.Handle(new JsonObject { ["op"] = "status" });
            check(held is { Accepted: true, Estate.Ward: 2, Estate.Permit: proofItem, Gil: 8,
                    Storage.Yard: { Stored: 20, Placed: 1, RemainingStorage: 0 }, Storage.Room.RemainingStorage: 200 } &&
                held.Estate.Furnishings.Single(f => f.Position is not null).Position == new EstatePosition(1, 0, 2, 0) &&
                closed.Handle(WithToken("retrieve", held.Estate.Revision, 3)).Reason == "estate-approval-required" &&
                runs.GetInventorySnapshot(Actor("bag")).Slots.All(x => x.ItemId != 6476),
                "estate saved placement survives restart, stored items cannot be withdrawn without a fresh authority");
            owner = "fixture-owner"; character = "fixture-character"; ward = 1;
            var original = closed.Handle(new JsonObject { ["op"] = "inspect", ["placard"] = board });
            var originalBag = runs.GetInventorySnapshot(Actor("original-bag"));
            check(original is { Accepted: true, Estate.Ward: 1, Estate.Revision: 8, Storage.Yard.RemainingStorage: 20,
                    Storage.Room.RemainingStorage: 200, Estate.Furnishings.Count: 0, Gil: 8 } &&
                originalBag.Slots.Count(x => x.ItemId == indoor) == 1 &&
                originalBag.Slots.Count(x => x.ItemId == outdoor) == 1,
                "estate switching back after restart restores only the original owner's inventory and ward");
        }
    }
}
