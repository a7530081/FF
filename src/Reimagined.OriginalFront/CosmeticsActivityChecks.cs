using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed partial class CosmeticsActivity
{
    private sealed class TestTime : TimeProvider
    {
        public long Seconds { get; set; }
        public override long TimestampFrequency => TimeSpan.TicksPerSecond;
        public override long GetTimestamp() => Seconds * TimestampFrequency;
    }

    public static void SelfTest(string project, string dir, Action<bool, string> check) => Replay(project, dir, check, null);

    internal static void Replay(string project, string dir, Action<bool, string> check, Action<string, JsonObject>? capture)
    {
        var before = Environment.GetEnvironmentVariable(CosmeticFields.Switch);
        try { VerifyLooks(project, dir, check, capture); }
        catch (Exception e)
        {
            check(false, $"cosmetics exception: {(e is RuleException err ? err.Code : e.GetType().Name)} {e.Message}");
        }
        finally { Environment.SetEnvironmentVariable(CosmeticFields.Switch, before); }
    }

    private static void VerifyLooks(string project, string dir, Action<bool, string> check, Action<string, JsonObject>? capture)
    {
        var path = Path.Combine(dir, "cosmetics-" + Guid.NewGuid().ToString("N"), "synthetic.json");
        var skills = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        var items = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
        var starters = StarterData.Load(project);
        var shops = ShopCatalog.Load(Path.Combine(project, "data/original-client/items/shops.json"),
            Path.Combine(project, "data/original-client/items/items.json"));
        var time = new TestTime();
        const int head = 2, hat = 2655, source = 2643, tradeable = 2650;
        const int white = 5729, gray = 5730, remove = 5728, prism = 21800, dispel = 7621;
        const string owner = "cosmetics-test";
        var character = "fixture-1";
        var serial = 0;
        Operation Actor(string what) => new("look-" + what + "-" + ++serial, owner, character);
        // Synthetic settlement only. Does not model these quests or enable a live unlock.
        static QuestDef Fixture(int id) => new(id, "fixture", 1, "fixture", 0, [], "all", 1, 2,
            [new(0, "accept", [1], []), new(1, "talk", [2], []), new(255, "report", [2], [])],
            new QuestRewardDef(0, 0, [], []));
        RunService Open(SaveMode mode)
        {
            var runs = new RunService(skills, path, clock: time, saveMode: mode);
            runs.AttachItems(items, starters);
            runs.AttachQuests(new QuestCatalog([Fixture(66235), Fixture(66957), Fixture(68553)],
                new Dictionary<int, HashSet<int>>()), shops);
            return runs;
        }
        void Settle(RunService runs, int quest)
        {
            var start = runs.QuestAccept(Actor("accept"), quest, 1);
            var middle = runs.QuestTalk(Actor("talk"), quest, 2, 1);
            var end = runs.QuestComplete(Actor("report"), quest, 2, 0);
            check(start.Accepted && middle.Accepted && end.Accepted && end.CompleteFlag,
                "cosmetics fixture settlement " + quest + " " + start.Reason + middle.Reason + end.Reason);
        }
        var location = new RoomWarpState(140, Vector3.Zero, false, false, false, false, false, new HashSet<int>());
        ActivityContext Context(RunService r) => new(project, r, Actor, () => r.GetCharacter(owner, character).Career,
            () => location, () => DateTimeOffset.UnixEpoch, _ => { });
        static JsonObject Json(object value) => JsonSerializer.SerializeToNode(value, new JsonSerializerOptions
            { PropertyNamingPolicy = JsonNamingPolicy.CamelCase })!.AsObject();
        static JsonObject Request(object data)
        {
            var m = Json(data);
            m["type"] = "cosmetics-op";
            m["ctx"] = 42L;
            return m;
        }
        static JsonObject Dye(int channel, int stain) =>
            Request(new { op = "preview", action = "dye", slot = head, @base = hat, channel, stain });
        static JsonObject Clear() => Request(new { op = "preview", action = "dispel", slot = head, @base = hat });
        static JsonObject Confirm(string? token) => Request(new { op = "confirm", token });
        static JsonObject Inspect() => Request(new { op = "status", slot = head });
        static SlotChange Find(RunService s, int item) => s.ReadInventorySlots(owner, "fixture-1").Slots
            .First(p => p.ItemId == item && p.Container != InvContainers.Equipped);
        static JsonObject ProjectWith(SlotChange at) =>
            Request(new { op = "preview", action = "project", slot = head, @base = hat,
                container = at.Container, sourceSlot = at.Slot, sourceItem = at.ItemId });
        static void FixtureItem(RunService runs, Operation op, int id, int qty)
        {
            var award = runs.GrantItem(op, id, qty);
            if (!award.Result.Accepted) throw new InvalidDataException($"cosmetics fixture item {id}: {award.Result.Reason}");
        }
        static int Count(RunService s, int id) => s.GetCharacter(owner, "fixture-1").Career.ClientInventory!.Count(id);
        static string? Refusal(Action action)
        {
            try { action(); return null; } catch (RuleException e) { return e.Code; }
        }

        using (var runs = Open(SaveMode.Deferred))
        {
            var ctx = Context(runs);
            Environment.SetEnvironmentVariable(CosmeticFields.Switch, null);
            var old = new ItemStack { ItemId = hat };
            var slot = new SlotChange(1000, head, hat, 1, false, 30000, false);
            check(Attach(ctx) == null && !Json(old).ContainsKey("look") && !Json(slot).ContainsKey("look") &&
                !Json(CosmeticFields.Slot(slot with { Look = new(0, 1, 0) })).ContainsKey("stains"),
                "cosmetics disabled and unmodified stacks keep original shape");
            Environment.SetEnvironmentVariable(CosmeticFields.Switch, "1");
            check(Attach(ctx with { Project = dir }) == null, "cosmetics missing catalog refused");
            var activity = Attach(ctx) ?? throw new InvalidDataException("cosmetics catalog unavailable");
            var data = runs.LoadCosmetics(project);
            check(data.DyeCount(hat) == 1 && data.DyeCount(source) == 2 && data.DyeCount(2983) == 2 &&
                data.Material(128) == 0 && data.Material(0) == remove && data.Material(1) == white &&
                data.Prism == prism && data.Dispel == dispel, "cosmetics sheet join and empty rows");
            var routes = new ActivityRouter();
            routes.Register(activity);
            CosmeticReply Send(JsonObject m)
            {
                CosmeticReply? result = null;
                routes.TryHandle("cosmetics-op", m, response => result = (CosmeticReply)response);
                return result ?? throw new InvalidDataException("cosmetic route");
            }
            foreach (var id in new[] { "fixture-1", "fixture-2" })
            {
                character = id;
                runs.CreateCharacter(Actor("create"), "THM");
                runs.GrantCareerExperience(Actor("level"), "THM", Enumerable.Range(1, 14).Sum(RunService.CareerExperienceToNext));
                runs.GetInventorySnapshot(Actor("init"));
            }
            runs.QuestGrant(Actor("unpaid"), [66235, 66957]);
            var unpaid = runs.InspectCosmetic(data, Actor("unpaid-check"), 3);
            check(!unpaid.DyeUnlocked && !unpaid.ProjectionUnlocked, "cosmetics unpaid quest grant does not unlock changes");
            Settle(runs, 68553);
            check(runs.InspectCosmetic(data, Actor("other-check"), 3).ProjectionUnlocked,
                "cosmetics second valid unlock works independently");
            character = "fixture-1";
            foreach (int item in new[] { hat, source, tradeable, white, gray, prism, dispel }) FixtureItem(runs, Actor("item"), item, 1);
            var physical = Find(runs, hat);
            check(runs.InventoryOperate(Actor("equip"), new InventoryRequest("exchange", physical.Container, physical.Slot,
                1, hat, InvContainers.Equipped, head)).Result.Accepted, "cosmetics equip fixture through normal inventory");
            var projection = ProjectWith(Find(runs, source));
            var gear = runs.EquippedGear(owner, character).Gear.Single(x => x.Slot == head);
            var view = Send(Inspect());
            var rev = runs.Revision;
            check(view is { Accepted: true, Ctx: 42, View: { Base: hat, Look: null, Channels: 1, ProjectionUnlocked: false } }
                && Send(projection) is { Accepted: false, Token: null, Preview.Material: prism, Reason: "cosmetics-projection-locked" }
                && Send(Dye(1, 1)).Reason == "cosmetics-dye-locked" && runs.Revision == rev, "cosmetics locked read-only preview");
            var spoof = Dye(1, 1);
            spoof["completed"] = true;
            check(!Send(spoof).Accepted && !Send(new JsonObject { ["type"] = 17 }).Accepted &&
                !Send(Request(new { op = "status", slot = true })).Accepted &&
                !Send(Request(new { op = "status", slot = 13 })).Accepted &&
                !Send(Confirm("missing")).Accepted && runs.Revision == rev, "cosmetics malformed and forged requests refused");
            check(!Send(JsonNode.Parse("""{"type":"cosmetics-op","op":"status","slot":2,"slot":13}""")!.AsObject()).Accepted &&
                !Send(Request(new { op = "status", slot = int.MinValue })).Accepted &&
                !Send(Request(new { op = "preview", action = "dye", slot = 2, @base = hat, stain = 1.1, channel = 1 })).Accepted &&
                !Send(Request(new { op = "status", slot = new int[] { 2 } })).Accepted && runs.Revision == rev,
                "cosmetics duplicate keys, invalid shapes and fractional ids");
            Settle(runs, 66235);
            Settle(runs, 66957);
            check(Send(Inspect()).View is { DyeUnlocked: true, ProjectionUnlocked: true } &&
                Send(Dye(2, 1)).Reason == "cosmetics-dye-channel" && Send(Dye(1, 128)).Reason == "cosmetics-unknown-stain" &&
                Send(Clear()).Reason == "cosmetics-not-projected", "cosmetics quest proof and channel limits");
            var fake = ProjectWith(Find(runs, source));
            fake["sourceItem"] = hat;
            check(Send(fake).Reason == "cosmetics-no-source" &&
                Send(ProjectWith(Find(runs, tradeable))).Reason == "cosmetics-source-binding-open",
                "cosmetics expected source and binding safety");
            foreach (var incompatible in new[] { 2658, 6972, 2653, 13324 })
            {
                FixtureItem(runs, Actor("incompatible"), incompatible, 1);
                check(Send(ProjectWith(Find(runs, incompatible))).Reason == "cosmetics-incompatible-look" &&
                    Count(runs, prism) == 1, "cosmetics source level, slot, job or gender restriction " + incompatible);
            }
            const int twoChannelWeapon = 45053;
            FixtureItem(runs, Actor("weapon"), twoChannelWeapon, 1);
            var weapon = Find(runs, twoChannelWeapon);
            var equipped = runs.InventoryOperate(Actor("weapon-equip"), new("exchange", weapon.Container,
                weapon.Slot, 1, twoChannelWeapon, InvContainers.Equipped, 0));
            var hidden = Request(new { op = "preview", action = "dye", slot = 0, @base = twoChannelWeapon, channel = 2, stain = 1 });
            check(equipped.Result.Accepted && Send(hidden) is { Accepted: false, Reason: "cosmetics-weapon-channel-open", Token: null }
                && Count(runs, white) == 1, "cosmetics never charge for unsupported second weapon colour");
            var first = Send(projection);
            check(first is { Accepted: true, Preview.Material: prism, Token.Length: 32 } &&
                Send(Request(new { op = "cancel", token = first.Token })).Accepted &&
                !Send(Confirm(first.Token)).Accepted && Count(runs, prism) == 1, "cosmetics cancellation");
            var guarded = Send(projection);
            character = "fixture-2";
            _ = Send(Request(new { op = "status", slot = 3 }));
            character = "fixture-1";
            check(Send(Confirm(guarded.Token)).Reason == "cosmetics-invalid-quote",
                "cosmetics switching away and back invalidates the old quote");
            guarded = Send(projection);
            location = location with { InDuty = true };
            check(Send(Confirm(guarded.Token)).Reason == "cosmetics-busy", "cosmetics duty change cancels pending request");
            location = location with { InDuty = false };
            var switched = Send(projection);
            character = "fixture-2";
            check(Send(Confirm(switched.Token)).Reason == "cosmetics-invalid-quote" && Count(runs, prism) == 1,
                "cosmetics confirmation cannot cross characters");
            character = "fixture-1";
            var late = Send(projection);
            time.Seconds += 31;
            check(Send(Confirm(late.Token)).Reason == "cosmetics-expired" && Count(runs, prism) == 1, "cosmetics expired preview");
            var stale = Send(projection);
            runs.ChangeGil(Actor("external"), 1);
            check(Send(Confirm(stale.Token)).Reason == "cosmetics-stale" && Count(runs, prism) == 1, "cosmetics revision changes prevent stale debit");
            var issue = Send(projection);
            var paid = Send(Confirm(issue.Token));
            check(paid is { Accepted: true, Changed.Length: 2 } && !Send(Confirm(issue.Token)).Accepted &&
                Count(runs, prism) == 0 && Count(runs, source) == 1 && Count(runs, hat) == 1 &&
                Send(Inspect()).View is { Channels: 2, Look.Glamour: source } &&
                runs.EquippedGear(owner, character).Gear.Single(x => x.Slot == head) == gear,
                "cosmetics prism consumed once without source or stat loss");
            var palette = Send(Dye(1, 1));
            check(Send(Confirm(palette.Token)).Accepted && Count(runs, white) == 0 &&
                Send(Dye(1, 1)).Reason == "cosmetics-no-change" && Send(Dye(2, 1)).Reason == "cosmetics-no-material",
                "cosmetics dye debit once and no free dye");
            var direct = runs.PreviewCosmetic(data, Actor("preview"), 140, new("dye", head, hat, Channel: 2, Stain: 2));
            check(Refusal(() => runs.ConfirmCosmetic(direct, Actor("confirm"), 141)) == "cosmetics-invalid-quote",
                "cosmetics cross-zone quote refused");
            runs.ConfirmCosmetic(direct, Actor("confirm"), 140);
            check(Refusal(() => runs.ConfirmCosmetic(direct, Actor("retry"), 140)) == "cosmetics-already-applied" &&
                Count(runs, gray) == 0 && Send(Inspect()).View?.Look == new ItemLook(source, 1, 2) &&
                Send(Dye(1, 0)).Reason == "cosmetics-no-material", "cosmetics replay receipt and both stain channels");
        }

        using (var r = Open(SaveMode.WriteThrough))
        {
            var activity = Attach(Context(r)) ?? throw new InvalidDataException("cosmetics reload");
            CosmeticReply Send(JsonObject m) => (CosmeticReply)activity.Handle(m);
            var inventory = new InventoryHost(r, Actor, _ => { });
            var snap = Json(inventory.Sync());
            capture?.Invoke("projected", snap);
            var model = snap["equipped"]!.AsArray().Single(x => (int?)x!["slot"] == head)!;
            check((int?)model["item"] == hat && (int?)model["glamour"] == source &&
                (string?)model["glamourMain"] == items.Find(source)!.MainModel.ToString() &&
                (int?)model["stains"]![1] == 2 && Send(Inspect()).View?.Look == new ItemLook(source, 1, 2),
                "cosmetics full inventory sync after reload keeps physical and projected models");
            var bag = 34;
            var from = r.InventoryOperate(Actor("unequip"), new("move", InvContainers.Equipped, head, 1, hat, 3, bag));
            var back = r.InventoryOperate(Actor("equip"), new("move", 3, bag, 1, hat, InvContainers.Equipped, head));
            check(from.Result.Accepted && from.Result.Changed.Single(x => x.ItemId == hat).Look == new ItemLook(source, 1, 2) &&
                back.Result.Accepted && back.Equipped.Single(x => x.Slot == head).Look == new ItemLook(source, 1, 2),
                "cosmetics look travels with item and survives equip");
            // Same item id, HQ, quantity and condition. Only the look distinguishes the pieces.
            FixtureItem(r, Actor("duplicate"), hat, 1);
            var plain = Find(r, hat);
            var swap = new InventoryRequest("exchange", plain.Container, plain.Slot, 1, hat, InvContainers.Equipped, head, 1, hat);
            var switched = r.InventoryOperate(Actor("swap"), swap);
            var restored = r.InventoryOperate(Actor("swap-back"), swap);
            check(switched.Result.Changed.Count == 2 && switched.Equipped.Single(x => x.Slot == head).Look == null &&
                restored.Result.Changed.Count == 2 && restored.Equipped.Single(x => x.Slot == head).Look == new ItemLook(source, 1, 2),
                "cosmetics exchanging equal ids keeps the decorated piece distinct");
            var moved = r.InventoryOperate(Actor("to-bag"), new("move", InvContainers.Equipped, head, 1, hat, 3, bag));
            r.AttachE27Market(new E27MarketCatalog([new(hat, 1, 1, 113, 2, true, 0)], "fixture"));
            r.E27MarketRetainers = 1;
            var offer = r.E27MarketList(Actor("market"), 3, bag, 1, 100, 0, 1);
            check(moved.Result.Accepted && !offer.Accepted && offer.Reason == "not-marketable" &&
                r.GetCharacter(owner, character).Career.ClientInventory!.Get(3, bag)?.Look == new ItemLook(source, 1, 2),
                "cosmetics market rejects unsupported decorated listings without removing the stack");
            r.InventoryOperate(Actor("from-bag"), new("move", 3, bag, 1, hat, InvContainers.Equipped, head));
            var wear = r.WearOnDeath(Actor("wear"), "test-death");
            check(wear.Result.Changed.Single(x => x.Slot == head) is { Condition: 29400, Look: { Glamour: source, Stain1: 1, Stain2: 2 } },
                "cosmetics durability update retains look");
            var stored = r.InventoryOperate(Actor("store"), new("move", InvContainers.Equipped, head, 1, hat, 3, bag));
            const int shop = 262181;
            var sold = r.ShopSell(Actor("sell"), shop, 3, bag);
            var listing = r.Buyback(character).Single();
            check(stored.Result.Accepted && sold.Accepted && listing.Condition == 29400 && listing.Look == new ItemLook(source, 1, 2) &&
                (int?)Json(CosmeticFields.Buyback(listing))["glamour"] == source, "cosmetics buyback entry retains identity");
            var operation = Actor("buyback");
            var purchase = r.ShopBuyback(operation, shop, 0, true);
            var returned = purchase.Changed.Single(x => x.ItemId == hat);
            check(purchase.Accepted && returned.Look == new ItemLook(source, 1, 2) && returned.Condition == 29400 &&
                r.ShopBuyback(operation, shop, 0, true).Accepted && r.Buyback(character).Count == 0 && Count(r, hat) == 2 &&
                r.GetCharacter(owner, character).Career.ClientInventory!.Get(plain.Container, plain.Slot) is { Look: null, Condition: 30000 },
                "cosmetics buyback exactly once, leaves identical neighbour untouched");
            var reequipped = r.InventoryOperate(Actor("reequip"), new("move", returned.Container, returned.Slot, 1, hat, InvContainers.Equipped, head));
            check(reequipped.Result.Accepted && reequipped.Equipped.Single(x => x.Slot == head).Look == new ItemLook(source, 1, 2),
                "cosmetics repurchased garment can be equipped");
            FixtureItem(r, Actor("clean"), remove, 1);
            var wash = Send(Dye(1, 0));
            check(Send(Confirm(wash.Token)).Accepted && Count(r, remove) == 0 &&
                Send(Inspect()).View?.Look == new ItemLook(source, 0, 2), "cosmetics remove one stain with solvent");
            Environment.SetEnvironmentVariable(CosmeticFields.Switch, null);
            var off = Json(inventory.Sync());
            capture?.Invoke("disabled", off);
            check(!Send(Clear()).Accepted && off["equipped"]!.AsArray().All(x => x!["glamour"] == null) &&
                off["slots"]!.AsArray().All(x => x!["stains"] == null), "cosmetics switched off hides stored appearance");
            Environment.SetEnvironmentVariable(CosmeticFields.Switch, "1");
            var undo = Send(Clear());
            check(Send(Confirm(undo.Token)).Accepted && Count(r, dispel) == 0 && Send(Inspect()).View is { Look: null, Channels: 1 },
                "cosmetics dispel clears projection and both stains");
            capture?.Invoke("cleared", Json(inventory.Sync()));
        }
        using var final = Open(SaveMode.Deferred);
        check(final.GetCharacter(owner, character).Career.ClientInventory!.Get(InvContainers.Equipped, head) is { ItemId: hat, Look: null }
            && Count(final, source) == 1 && Count(final, white) + Count(final, gray) + Count(final, prism) + Count(final, dispel) == 0,
            "cosmetics final persisted physical state and costs");
    }
}
