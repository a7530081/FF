using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront.E27;

/// <summary>
/// E27 wire-gathering offline replay of the rules side (engineering check only, never run in the client). Feeds GatheringWireHost the
/// exact gather-op messages e27_gathering_wire.py builds from a client Talk 766 / EventReturn 710 and checks the replies and the saved
/// inventory. Own RunService on a scratch save under <paramref name="dir"/>; switches are passed as an env function, never read from
/// the launching shell. RemainingSource / YieldSource below are TEST FIXTURES (no TC source: rates, yields and uses are OPEN).
/// Hook: Program.cs self-test, after TrialMoveChecks (work/e27/lanes/wire-gathering/HOOKS.md H4).
/// </summary>
public static class GatheringWireChecks
{
    public static void Run(string projectRoot, string dir, Action<bool, string> check)
    {
        // Each replay owns a new directory. Existing saves are never reused or removed.
        var own = Path.Combine(dir, "e27-gather-" + Guid.NewGuid().ToString("N"));
        try
        {
            if (Path.Exists(own)) throw new IOException("Gathering replay directory already exists");
            RunChecks(projectRoot, own, check);
        }
        catch (Exception ex) { check(false, "E27-gather self-test threw " + ex.GetType().Name + ": " + ex.Message); }
    }

    private static void RunChecks(string root, string dir, Action<bool, string> check)
    {
        Directory.CreateDirectory(dir);
        var on = (Func<string, string?>)(k => k == GatheringGate.EnvName ? "1" : null);
        var off = (Func<string, string?>)(_ => null);
        var items = ItemCatalog.Load(Path.Combine(root, GatheringWireHost.ItemsPath));
        var runs = new RunService(JobData.LoadManifest(Path.Combine(root, "data/jobs")), Path.Combine(dir, "careers.json"));
        runs.AttachItems(items, StarterData.Load(root));
        var n = 0;
        Operation Op(string what) => new($"e27g-{what}-{++n}", "e27g-owner", "e27g-char");
        runs.CreateCharacter(Op("create"), "THM", "Gather Check");
        var log = new List<string>();
        var job = "THM";
        var territory = 148;
        int Bag(int item) => runs.GetInventorySnapshot(Op("snap")).Slots.Where(s => s.ItemId == item).Sum(s => s.Quantity);
        static JsonObject J(object o) => JsonSerializer.SerializeToNode(o)!.AsObject();
        // the front's messages (e27_gathering_wire.GatherFront): open from 766 {target, handler}, select from 710 params via OF_GATHER_SELECT_MAP
        const long Target = 0x1_0000_7A3BL;          // TEST FIXTURE instance (a 766 target u64 shape: type byte 1, low dword id)
        const long Handler = (0xEEL << 16) | 30013;  // TEST FIXTURE handler type 0xEE (the real gathering handler type is OPEN)
        JsonObject Open(long ctx, int point, long target = Target) => new()
        { ["type"] = "gather-op", ["op"] = "open", ["ctx"] = ctx, ["target"] = target, ["handler"] = (0xEEL << 16) | (uint)point, ["point"] = point, ["objectType"] = 1 };
        JsonObject Sel(long ctx, int slot, int row, long target = Target) => new()
        { ["type"] = "gather-op", ["op"] = "select", ["ctx"] = ctx, ["instance"] = target, ["slot"] = slot, ["gatherRow"] = row };
        JsonObject Close(long ctx, long target = Target) => new() { ["type"] = "gather-op", ["op"] = "close", ["ctx"] = ctx, ["instance"] = target, ["reason"] = "check" };
        string R(JsonObject r) => (string?)r["reason"] ?? "ok";

        // ---- off: no host, every message is a refusal with the gate's reason; nothing changes
        var none = GatheringWireHost.TryAttach(runs, Op, log.Add, () => territory, () => job, root, off);
        var r0 = J(GatheringWireHost.Handle(none, Open(1, 30013)));
        check(none is null && (bool?)r0["accepted"] == false && R(r0) == GatheringGate.Disabled && (string?)r0["type"] == GatheringWireHost.ResultType && (long?)r0["ctx"] == 1,
            "E27-gather off (OF_GATHER unset): no host, open refused gathering-disabled: " + r0.ToJsonString());

        var host = GatheringWireHost.TryAttach(runs, Op, log.Add, () => territory, () => job, root, on)!;
        check(host is not null && host.PointCount == 3, "E27-gather on: host attached with the 3 sys-gathering points");
        var h = host!;
        check(R(J(h.Handle(Open(2, 30013)))) == "job-not-gatherer", "E27-gather THM cannot open a 採伐 node (job-not-gatherer)");
        job = "MIN";
        check(R(J(h.Handle(Open(3, 30013)))) == "wrong-node-context", "E27-gather MIN on a 採伐 (type 2) node: wrong-node-context (INFERRED job/type map)");
        job = "BTN";
        territory = 134;
        check(R(J(h.Handle(Open(4, 30013)))) == "wrong-node-context", "E27-gather BTN in territory 134 on a 148 node: wrong-node-context");
        territory = 148;
        check(R(J(h.Handle(Open(5, 30012)))) == "special-node-unverified", "E27-gather 30012 (bonus row 5) stays closed");
        check(R(J(h.Handle(Open(6, 1)))) == "unknown-point", "E27-gather unknown GatheringPoint row refused");
        check(R(J(h.Handle(Open(7, 30013, 0)))) == "no-instance", "E27-gather open without a 766 target refused");
        var r8 = J(h.Handle(Open(8, 30013)));
        check(R(r8) == "remaining-unverified", "E27-gather live default: uses per node OPEN, the open is refused: " + r8.ToJsonString());
        var r9 = J(h.Handle(Sel(9, 0, 137)));
        check(R(r9) == "no-visit" && Bag(5509) == 0, "E27-gather select without an open visit refused, bag unchanged");

        h.RemainingSource = _ => 2;                   // TEST FIXTURE
        var r10 = J(h.Handle(Open(10, 30013)));
        var mem = r10["members"]!.AsArray().Select(x => x!.AsObject()).ToList();
        check((bool?)r10["accepted"] == true && (long?)r10["instance"] == Target && (long?)r10["handler"] == Handler && (int?)r10["remaining"] == 2 &&
              mem.Any(x => (int?)x["slot"] == 0 && (int?)x["gatherRow"] == 137 && (int?)x["item"] == 5509 && (string?)x["name"] == "乳膠") &&
              mem.Any(x => (int?)x["slot"] == 1 && (int?)x["gatherRow"] == 133 && (int?)x["item"] == 5380 && (string?)x["name"] == "楓木原木"),
            "E27-gather fixture uses: 30013 opens with the TC members 137 乳膠 / 133 楓木原木: " + r10.ToJsonString());
        check(R(J(h.Handle(Open(11, 30013)))) == "visit-active", "E27-gather a second open while one is open is refused");
        var r12 = J(h.Handle(Sel(12, 0, 137)));
        check(R(r12) == "yield-unverified" && (int?)r12["attempt"] == 0 && Bag(5509) == 0, "E27-gather live default: yield OPEN, select refused, no attempt consumed");

        h.YieldSource = (_, _, _) => new GatherYield(1, 1);   // TEST FIXTURE
        check(R(J(h.Handle(Sel(13, 0, 5509)))) == "unavailable-member" && R(J(h.Handle(Sel(14, 0, 137, Target + 1)))) == "inactive-or-wrong-instance",
            "E27-gather select needs the GatheringItem row (not the Item id) and the same 766 instance");
        var r15 = J(h.Handle(Sel(15, 0, 137)));
        var loot = r15["loot"]?.AsObject();
        check((bool?)r15["accepted"] == true && (int?)r15["item"] == 5509 && (int?)r15["qty"] == 1 && (int?)r15["remaining"] == 1 && Bag(5509) == 1 &&
              h.Journal.DiscoveredGatherRows.SetEquals([137]) && loot is not null && (string?)loot["type"] == "inv-loot" && (string?)loot["source"] == "gather" &&
              loot["changed"]!.AsArray().Any(c => (int?)c!["item"] == 5509 && (int?)c["qty"] == 1) && loot["drops"]!.AsArray().Count == 1,
            "E27-gather select delivers 乳膠 x1 into the saved bag, journal row 137, inv-loot for the front: " + r15.ToJsonString());
        check(R(J(h.Handle(new JsonObject { ["type"] = "gather-op", ["op"] = "retry", ["ctx"] = 16, ["instance"] = Target, ["attempt"] = 1 }))) == "stale-result" && Bag(5509) == 1,
            "E27-gather a replayed (retry) success is refused, no second item");
        h.YieldSource = (_, _, _) => new GatherYield(1, 5);   // TEST FIXTURE: more uses than the visit has
        check(R(J(h.Handle(Sel(17, 1, 133)))) == "invalid-result" && Bag(5380) == 0, "E27-gather a yield with more uses than left is refused before any delivery");
        h.YieldSource = (_, _, _) => new GatherYield(0, 0);   // TEST FIXTURE: a miss that ends the node
        var r18 = J(h.Handle(Sel(18, 1, 133)));
        check((bool?)r18["accepted"] == true && (int?)r18["qty"] == 0 && (string?)r18["phase"] == "depleted" && r18["loot"] is null && Bag(5380) == 0 &&
              !h.Journal.DiscoveredGatherRows.Contains(133), "E27-gather zero yield: no item, no journal row, node depleted: " + r18.ToJsonString());
        var r19 = J(h.Handle(Close(19)));
        check((bool?)r19["accepted"] == true && (string?)r19["phase"] == "closed", "E27-gather close after depletion");
        check(R(J(h.Handle(Open(20, 30013)))) == "depleted", "E27-gather the depleted instance stays closed (respawn OPEN)");
        h.YieldSource = (_, _, _) => new GatherYield(2, 1);
        var r21 = J(h.Handle(Open(21, 30013, Target + 2)));
        var r22 = J(h.Handle(Sel(22, 1, 133, Target + 2)));
        var r23 = J(h.Handle(Close(23, Target + 2)));
        check((bool?)r21["accepted"] == true && (bool?)r22["accepted"] == true && Bag(5380) == 2 && (bool?)r23["accepted"] == true &&
              R(J(h.Handle(Sel(24, 1, 133, Target + 2)))) == "no-visit", "E27-gather another instance: 楓木原木 x2 delivered, closed, later select refused");
        check(R(J(h.Handle(new JsonObject { ["type"] = "gather-op", ["op"] = "dance", ["ctx"] = 25 }))) == "unknown-op", "E27-gather unknown op refused");

        // the front's wire text (python json.dumps of GatherFront messages), parsed as Program.cs parses every line
        h.YieldSource = (_, _, _) => new GatherYield(1, 0);
        var t1 = J(h.Handle(JsonNode.Parse("{\"type\": \"gather-op\", \"op\": \"open\", \"ctx\": 26, \"target\": 4294998589, \"handler\": 15627581, \"point\": 30013, \"objectType\": 1}")!.AsObject()));
        var t2 = J(h.Handle(JsonNode.Parse("{\"type\": \"gather-op\", \"op\": \"select\", \"ctx\": 27, \"instance\": 4294998589, \"slot\": 0, \"gatherRow\": 137}")!.AsObject()));
        var t3 = J(h.Handle(JsonNode.Parse("{\"type\": \"gather-op\", \"op\": \"close\", \"ctx\": 28, \"instance\": 4294998589, \"reason\": \"one attempt per window (v1)\"}")!.AsObject()));
        check((bool?)t1["accepted"] == true && (long?)t1["ctx"] == 26 && (bool?)t2["accepted"] == true && (string?)t2["phase"] == "depleted" && Bag(5509) == 2 &&
              (bool?)t3["accepted"] == true, "E27-gather the front's JSON text (u64 target, ints) is read: open/select/close on 0x10000_7A3D: " + t2.ToJsonString());

        // persistence of the delivered items (journal persistence is OPEN): a second RunService on the same save sees them
        runs.Dispose();
        using var again = new RunService(JobData.LoadManifest(Path.Combine(root, "data/jobs")), Path.Combine(dir, "careers.json"));
        again.AttachItems(items, StarterData.Load(root));
        var snap = again.GetInventorySnapshot(new Operation("e27g-reload", "e27g-owner", "e27g-char"));
        check(snap.Slots.Where(s => s.ItemId == 5509).Sum(s => s.Quantity) == 2 && snap.Slots.Where(s => s.ItemId == 5380).Sum(s => s.Quantity) == 2,
            "E27-gather delivered items survive a reload of the save");
        check(log.Any(l => l.StartsWith("gather: attempt 1 item 5509 x1", StringComparison.Ordinal)), "E27-gather host log line for the delivery");
    }
}
