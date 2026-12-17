using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront.E27;

/// <summary>Real RunService transactions on a new scratch character. All fees and dialogue grants
/// in this file are artificial test inputs. No decoder, caller or price table is installed by these checks.</summary>
public static class RepairMateriaTransactionChecks
{
    private sealed class TestClock : TimeProvider
    {
        public long Seconds { get; set; }
        public override long TimestampFrequency => 1;
        public override long GetTimestamp() => Seconds;
    }

    public static void Run(string projectRoot, string dir, Action<bool, string> check)
    {
        var own = Path.Combine(dir, "repair-" + Guid.NewGuid().ToString("N"));
        try
        {
            if (Path.Exists(own)) throw new IOException("Scratch directory already exists.");
            Directory.CreateDirectory(own);
            Replay(projectRoot, Path.Combine(own, "scratch.json"), (ok, name) => check(ok, "E27 repair " + name));
        }
        catch (Exception ex) { check(false, "E27 repair replay: " + ex.GetType().Name + " " + ex.Message); }
    }

    private static void Replay(string root, string path, Action<bool, string> check)
    {
        const string owner = "repair-owner", actor = "repair-actor";
        const long npc = (1L << 32) | 4097253; // TC data/original-client/npcs/128.json
        var jobs = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
        var items = ItemCatalog.Load(Path.Combine(root, "data/original-client/items/items.json"));
        var starters = StarterData.Load(root);
        var clock = new TestClock();
        var original = new RoomWarpState(128, new Vector3(17.7157f, 40.2f, 3.952f), false, false, false, false, false, new HashSet<int>());
        var current = original;
        var character = actor;
        int refreshed = 0;
        Operation Op(string name) => new("repair-test-" + name, owner, actor);
        static JsonObject J(object o) => JsonSerializer.SerializeToNode(o)!.AsObject();
        static object T(RepairTarget t) => new { c = t.Container, s = t.Slot, item = t.ItemId };
        static RepairTarget Target(RepairSlot s) => new(s.Container, s.Slot, s.ItemId);
        static string Reject(Action run)
        {
            try { run(); return "accepted"; }
            catch (RuleException ex) { return ex.Code; }
        }
        long balance;
        NpcRepairQuote completed;
        using (var runs = new RunService(jobs, path, clock: clock, saveMode: SaveMode.Deferred))
        {
            runs.AttachItems(items, starters);
            runs.CreateCharacter(Op("create"), "THM", "Repair Test");
            var createdRevision = runs.Revision;
            check(runs.ReadInventorySlots(owner, actor).Slots.Count == 0 && runs.Revision == createdRevision,
                "read-only inventory lookup does not create an inventory");
            runs.ChangeGil(Op("fund"), 500);
            runs.WearOnDeath(Op("ko"), "ko");
            RepairView Bag() => RepairMateriaRunsAdapter.View(runs.ReadInventorySlots(owner, actor));
            var bag = Bag();
            var pair = bag.Slots.Where(s => s.Container == 1000 && s.Slot < 13 && s.Condition == 29400)
                .Take(2).Select(Target).ToArray();
            check(pair.Length == 2, "two starter pieces damaged by normal KO wear");
            if (pair.Length != 2) return;

            var look = new ItemLook(1607, 2, 3);
            var display = RepairMateriaRunsAdapter.View(new InventorySlotView(
                [new SlotChange(1000, 0, 1607, 1, false, 0, false) { Look = look }], 50));
            var cosmetic = new RepairMateriaHost(() => display, _ => { })
            {
                NpcQuote = _ => 1,
                Commit = request => new RepairCommitResult(true, null, request.Repaired, 49)
            };
            cosmetic.Handle(J(new { type = "e27-repair-npc", handler = 720915, target = npc }));
            var painted = J(cosmetic.Handle(J(new { type = "e27-repair", key = "look", mode = "npc",
                targets = new[] { new { c = 1000, s = 0, item = 1607 } } }))!)["changed"]![0]!;
            check(display.Slots.Single().Look == look && (CosmeticFields.Enabled
                ? (int?)painted["glamour"] == 1607 && (int?)painted["stains"]![1] == 3
                : painted["glamour"] is null && painted["stains"] is null), "cosmetic fields survive repair behind their own switch");

            var host = RepairMateriaRunsAdapter.Attach(runs, root, owner, () => character, () => current, _ => { }, () => refreshed++);
            var bound = host.Server!;
            void Talk(long target = npc, int handler = 720915) =>
                host.Handle(J(new { type = "e27-repair-npc", handler, target }));
            NpcRepairQuote Offer() => bound.OfferAfterVerifiedDialogue(actor, npc, pair, _ => 17);
            JsonObject Request(string key) => J(new { type = "e27-repair", key, mode = "npc", ctx = 42, targets = pair.Select(T) });
            JsonObject Send(JsonObject request) => J(host.Handle(request)!);
            string? Reason(JsonObject request) => (string?)Send(request)["reason"];
            string? Attempt(string key) => Reason(Request(key));
            var before = runs.Revision;
            check(Attempt("no-npc") == "no-repair-npc", "no talk");
            check(Reject(() => runs.QuoteNpcRepair(owner, actor, npc, Enumerable.Repeat(pair[0],
                RunService.RepairBatchLimit + 1).ToArray(), _ => 1)) == "bad-target", "bounded quote shape");
            Talk(npc + 1);
            check(host.NpcTarget is null, "unknown instance refused");
            Talk(4097253);
            check(host.NpcTarget is null, "wrong object type refused");
            Talk();
            check(host.NpcTarget == npc && Attempt("unquoted") == "dialogue-open", "talk alone cannot grant a repair");
            check(Reject(() => bound.OfferAfterVerifiedDialogue(actor, npc + 1, pair, _ => 1)) == "dialogue-mismatch",
                "dialogue bound to NPC");
            check(Reject(() => runs.QuoteNpcRepair("wrong", actor, npc, pair, _ => 1)) == "character-owner-mismatch",
                "owner checked");
            check(Reject(() => runs.QuoteNpcRepair(owner, actor, npc, pair, _ => null)) == "fee-open" &&
                  Reject(() => runs.QuoteNpcRepair(owner, actor, npc, pair, _ => 0)) == "fee-open" &&
                  Reject(() => runs.QuoteNpcRepair(owner, actor, npc, pair, _ => long.MaxValue)) == "fee-open" &&
                  Reject(() => runs.QuoteNpcRepair(owner, actor, npc, pair, _ => InvContainers.MaxGil)) == "fee-open",
                "no unknown, zero or overflowing fees");
            check(Reject(() => runs.QuoteNpcRepair(owner, actor, npc, pair, _ => bag.Gil + 1)) == "no-gil",
                "insufficient funds");
            check(Reject(() => runs.QuoteNpcRepair(owner, actor, npc, [pair[0], pair[0]], _ => 1)) == "duplicate-target" &&
                  Reject(() => runs.QuoteNpcRepair(owner, actor, npc, [pair[0], pair[1] with { ItemId = 1 }], _ => 1)) == "item-mismatch" &&
                  Reject(() => runs.QuoteNpcRepair(owner, actor, npc, [new RepairTarget(2000, 0, 1)], _ => 1)) == "container-not-repairable",
                "bad batch does not charge a partial repair");
            var q = Offer();
            check(Reason(J(new { type = "e27-repair", ctx = 42, mode = "npc", targets = pair.Select(T) })) == "no-request-key",
                "context alone is not a quote capability");
            check(Reason(J(new { type = "e27-repair", key = q.Key, mode = "npc", targets = new[] { T(pair[0]) } })) == "quote-mismatch",
                "cannot pay for part of a quoted batch");
            check(Reason(J(new { type = "e27-repair", key = q.Key, mode = "npc", targets = new[] { T(pair[0]), T(pair[0]) } })) == "duplicate-target",
                "cannot repeat one slot");
            var spoof = Request(q.Key);
            spoof["fee"] = 1;
            check(Reason(spoof) == "bad-request" && Attempt("spoof") == "quote-mismatch", "untrusted cost and key");
            var forged = Request(q.Key);
            forged["targets"]![1]!["item"] = 1;
            check(Reason(forged) == "quote-mismatch", "no item substitution");
            var invalid = Request(q.Key);
            invalid["targets"]![1]!["s"] = long.MaxValue;
            check(Reason(invalid) == "bad-target", "slot integer overflow");
            invalid["targets"]![1]!["s"] = "0";
            check(Reason(invalid) == "bad-request", "string is not an integer");
            invalid["ctx"] = new JsonObject();
            check(Reason(invalid) == "bad-request", "malformed context");
            check(Reason(J(new { type = "e27-repair", key = "self", mode = "self" })) == "self-repair-open",
                "self rule not inferred");
            Talk(npc, 9);
            check(Attempt(q.Key) == "no-repair-npc", "different handler clears prior contact");
            foreach (var invalidState in new[] { original with { InCombat = true }, original with { ZonePending = true },
                original with { InDuty = true }, original with { Territory = 129 }, original with { Mounted = true },
                original with { DeathReturning = true }, original with { Feet = new Vector3(200, 0, 0) } })
            {
                Talk();
                var active = Offer();
                current = invalidState;
                check(Attempt(active.Key) == "stale-npc", "session invalidation");
                current = original;
            }
            Talk();
            var switched = Offer();
            character = "another";
            check(Attempt(switched.Key) == "stale-npc", "character switch invalidates quote");
            character = actor;
            Talk();
            var expired = Offer();
            clock.Seconds = 31;
            check(Attempt(expired.Key) == "quote-expired", "expiry");
            check(runs.Revision == before && JsonSerializer.Serialize(Bag()) == JsonSerializer.Serialize(bag),
                "all refusals leave inventory, currency and revision unchanged");

            var stale = Offer();
            runs.WearOnDeath(Op("ko2"), "ko2");
            var afterKo = JsonSerializer.Serialize(Bag());
            check(Attempt(stale.Key) == "stale-quote" && JsonSerializer.Serialize(Bag()) == afterKo, "intervening wear");
            completed = Offer();
            var result = Send(Request(completed.Key));
            var updated = Bag();
            balance = bag.Gil - 34;
            check((bool?)result["accepted"] == true && (long?)result["gil"] == balance &&
                result["changed"]!.AsArray().Count == 3 && refreshed == 1, "one durable charge and one stat refresh");
            check(updated.Gil == balance && updated.Slots.Single(s => s.Container == 2000).Quantity == balance &&
                pair.All(t => updated.Slots.Single(s => s.Container == t.Container && s.Slot == t.Slot).Condition == 30000),
                "equipment and both currency views agree");
            check(Attempt(completed.Key) == "already-applied" && Reject(() => runs.ConfirmNpcRepair(completed)) == "already-applied" &&
                Bag().Gil == balance && refreshed == 1, "resend does not charge or refresh twice");
            check(Reject(() => Offer()) == "not-needed", "full items cannot be charged");
            runs.WearOnDeath(Op("ko3"), "ko3");
            check(Reject(() => runs.ConfirmNpcRepair(completed)) == "already-applied" &&
                Bag().Slots.Any(s => s.Container == 1000 && s.Condition == 29400) && Bag().Gil == balance,
                "old quote cannot repair newly damaged gear");
            var racing = Offer();
            var receipts = Task.WhenAll(Enumerable.Range(0, 2).Select(_ =>
                Task.Run(() => Reject(() => runs.ConfirmNpcRepair(racing))))).GetAwaiter().GetResult();
            balance -= 34;
            check(receipts.Count(r => r == "accepted") == 1 && receipts.Count(r => r == "already-applied") == 1 &&
                Bag().Gil == balance, "concurrent confirmations charged once");

            // Reach exactly zero through the real wear rule. A single confirmed slot must not
            // revive other broken pieces, and the stat reader must see the new condition.
            for (int i = 0; i < RepairMateriaHost.ConditionFull / RunService.DurabilityPerKo; i++)
                runs.WearOnDeath(Op("wear-" + i), "wear-" + i);
            check(runs.EquippedGear(owner, actor).Gear.All(s => s.Condition == 0), "broken gear reaches stat reader");
            var one = bound.OfferAfterVerifiedDialogue(actor, npc, [pair[0]], _ => 9);
            var single = J(new { type = "e27-repair", key = one.Key, mode = "npc", targets = new[] { T(pair[0]) } });
            balance -= 9;
            check((bool?)Send(single)["accepted"] == true && Bag().Gil == balance && refreshed == 2 &&
                  runs.EquippedGear(owner, actor).Gear.All(s => s.Condition == (s.Slot == pair[0].Slot ? 30000 : 0)),
                "repair revives exactly one broken item");
            runs.GrantItem(Op("gear"), 1607, 1); // Item col 86=1
            runs.GrantItem(Op("stone"), 5604, 2);
            var gear = Target(Bag().Slots.First(s => s.ItemId == 1607));
            var stone = Target(Bag().Slots.First(s => s.ItemId == 5604));
            before = runs.Revision;
            var mixed = JsonSerializer.Serialize(Bag());
            JsonObject Meld(RepairTarget g, RepairTarget m) => J(new { type = "e27-meld", key = "meld", gear = T(g), materia = T(m) });
            check(Reason(Meld(gear, stone)) == "materia-open" && Reason(Meld(gear, stone with { ItemId = 1 })) == "item-mismatch" &&
                Reason(Meld(gear, gear)) == "bad-target" && before == runs.Revision && mixed == JsonSerializer.Serialize(Bag()),
                "TC materia preflight only, no stat changes or inventory consumption");
        }
        using var reopened = new RunService(jobs, path);
        reopened.AttachItems(items, starters);
        var saved = RepairMateriaRunsAdapter.View(reopened.ReadInventorySlots(owner, actor));
        check(saved.Slots.Single(s => s.Container == InvContainers.Gil && s.Slot == 0).Quantity == saved.Gil,
            "virtual gil slot uses authoritative career gil after reload");
        check(saved.Gil == balance && saved.Slots.Count(s => s.Container == 1000 && s.Condition == 30000) == 1 &&
            saved.Slots.Single(s => s.ItemId == 5604).Quantity == 2, "durable after reopening scratch save");
        check(Reject(() => reopened.ConfirmNpcRepair(completed)) == "invalid-quote", "no capability transfer across restarts");
        var worn = Target(saved.Slots.First(s => s.Container == 1000 && s.Slot < 13 && s.Condition == 0));
        var fresh = reopened.QuoteNpcRepair(owner, actor, npc, [worn], _ => 7);
        var applied = reopened.ConfirmNpcRepair(fresh);
        check(applied.Gil == balance - 7 && Reject(() => reopened.ConfirmNpcRepair(fresh)) == "already-applied" &&
            reopened.ReadInventorySlots(owner, actor).Gil == balance - 7, "write-through durable receipt replay");
    }
}
