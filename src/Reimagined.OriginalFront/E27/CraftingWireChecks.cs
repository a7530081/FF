using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront.E27;

/// <summary>
/// E27 wire-crafting engineering checks for <see cref="CraftingWireHost"/> (never run in the client). The rules port is a STUB recorded here
/// (sys-crafting recipes.sample.json row 1: 銅礦 5106 x2, 錫礦 5107 x1, 火之碎晶 2 x1 -> 青銅錠 5056 x1), so these checks prove the
/// message contract, the switch and the attempt ownership only, not crafting rules. Depends on Reimagined.Runs and System.Text.Json only;
/// the Bridge self-test calls <see cref="Run"/> (HOOKS.md A4). Reads no environment variable.
/// </summary>
public static class CraftingWireChecks
{
    public const int Recipe = 1, Result = 5056, Copper = 5106, Tin = 5107, FireShard = 2;

    /// <summary>Records every call; Settle is idempotent per attempt key like the real port must be.</summary>
    public sealed class StubPort : ICraftingWirePort
    {
        public readonly List<string> Calls = [];
        public string? BeginReason, SettleReason, CancelReason;
        public bool Throw;
        private readonly HashSet<string> settled = new(StringComparer.Ordinal);
        public CraftingWireBegin Begin(Operation operation, int recipeId)
        {
            Calls.Add($"begin {recipeId}");
            if (Throw) throw new RuleException("stub-rule", "stub");
            return recipeId != Recipe ? new("unknown-recipe", 0, 0) : new(BeginReason, Result, 1);
        }
        public CraftingWireSettle Settle(Operation operation, int recipeId, string attemptKey)
        {
            Calls.Add($"settle {recipeId} {attemptKey}");
            if (SettleReason is { } r) return new(r, 0, 0, false, []);
            if (!settled.Add(attemptKey)) return new("already-settled", 0, 0, false, []);
            return new(null, Result, 1, false,
            [
                new SlotChange(0, 0, 0, 0, false, 0, false), new SlotChange(0, 1, 0, 0, false, 0, false),   // copper and tin stacks used up (empty = item 0)
                new SlotChange(InvContainers.Crystals, 0, 0, 0, false, 0, false), new SlotChange(0, 2, Result, 1, false, 30000, true)
            ]);
        }
        public string? Cancel(Operation operation, int recipeId, string attemptKey) { Calls.Add($"cancel {recipeId}"); return CancelReason; }
    }

    public static void Run(Action<bool, string> check)
    {
        var log = new List<string>();
        var n = 0;
        var who = "character";
        Operation Op(string what) => new($"chk-{what}-{++n}", "owner", who);
        JsonObject Send(CraftingWireHost h, JsonObject m) => JsonNode.Parse(JsonSerializer.Serialize(h.Handle(m)))!.AsObject();
        JsonObject Msg(string op, long ctx, int recipeId = 0, int attempt = 0) => new() { ["type"] = "craft-op", ["ctx"] = ctx, ["op"] = op, ["recipeId"] = recipeId, ["attempt"] = attempt };
        bool Ok(JsonObject r) => (bool)r["accepted"]!;
        string? Why(JsonObject r) => (string?)r["reason"];

        // switch off: every craft message is refused and the port is never called
        var offPort = new StubPort();
        var off = new CraftingWireHost(false, offPort, Op, log.Add);
        var o1 = Send(off, Msg("start", 1, Recipe));
        var o2 = Send(off, new JsonObject { ["type"] = "craft-sync" });
        check(!Ok(o1) && Why(o1) == "crafting-disabled" && (string?)o1["type"] == "craft-result" && (long)o1["ctx"]! == 1
            && (string?)o2["type"] == "craft-state" && (bool)o2["enabled"]! == false && offPort.Calls.Count == 0,
            "E27 wire-crafting off: start and sync are refused (crafting-disabled) and the port is never called: " + o1.ToJsonString());
        var d = JsonNode.Parse(JsonSerializer.Serialize(CraftingWireHost.Disabled(Msg("complete", 9, 0, 3))))!.AsObject();
        check(Why(d) == "crafting-disabled" && (string?)d["op"] == "complete" && (long)d["ctx"]! == 9, "E27 wire-crafting Disabled() echoes ctx/op: " + d.ToJsonString());
        check(off.Handle(new JsonObject { ["type"] = "inv-sync" }) is null, "E27 wire-crafting: a non-craft message type is not answered (null)");

        // switch on, port unbound (the HEAD state of HOOKS.md part A)
        var bare = new CraftingWireHost(true, null, Op, log.Add);
        var b1 = Send(bare, Msg("start", 2, Recipe));
        var b2 = Send(bare, new JsonObject { ["type"] = "craft-sync" });
        check(!Ok(b1) && Why(b1) == "crafting-rules-not-attached" && (bool)b2["attached"]! == false && (bool)b2["enabled"]!,
            "E27 wire-crafting on without a port: refusal crafting-rules-not-attached: " + b1.ToJsonString());

        // switch on, stub port
        var port = new StubPort();
        var host = new CraftingWireHost(true, port, Op, log.Add);
        check(Why(Send(host, Msg("start", 3, 999999))) == "unknown-recipe", "E27 wire-crafting: an unknown recipe is the port's refusal");
        check(Why(Send(host, Msg("start", 4, 0))) == "unknown-recipe" && port.Calls.Count == 1, "E27 wire-crafting: recipe 0 is refused before the port");
        check(Why(Send(host, Msg("brew", 5, Recipe))) == "unknown-op", "E27 wire-crafting: unknown op");
        check(Why(Send(host, Msg("complete", 6, 0, 1))) == "unknown-attempt" && !port.Calls.Any(c => c.StartsWith("settle")), "E27 wire-crafting: complete before start");
        port.BeginReason = "materials";
        var m1 = Send(host, Msg("start", 7, Recipe));
        check(!Ok(m1) && Why(m1) == "materials" && (int)m1["attempt"]! == 0, "E27 wire-crafting: a port refusal (materials) starts no attempt");
        port.BeginReason = null;
        var s1 = Send(host, Msg("start", 8, Recipe));
        var id = (int)s1["attempt"]!;
        check(Ok(s1) && id == 1 && (string?)s1["phase"] == "working" && (int)s1["item"]! == Result && (int)s1["qty"]! == 1 && ((JsonArray)s1["changed"]!).Count == 0,
            "E27 wire-crafting: start gives a server-owned attempt 1, working, result item from the port, no slot change: " + s1.ToJsonString());
        var sync = Send(host, new JsonObject { ["type"] = "craft-sync" });
        check((int)sync["attempt"]! == id && (int)sync["recipeId"]! == Recipe && (string?)sync["phase"] == "working", "E27 wire-crafting: craft-sync reports the working attempt: " + sync.ToJsonString());
        check(Why(Send(host, Msg("start", 9, Recipe))) == "attempt-in-progress", "E27 wire-crafting: one working attempt at a time");
        check(Why(Send(host, Msg("complete", 10, 0, id + 7))) == "unknown-attempt", "E27 wire-crafting: a foreign attempt id is refused");
        port.SettleReason = "bag-full";
        var f1 = Send(host, Msg("complete", 11, 0, id));
        check(!Ok(f1) && Why(f1) == "bag-full" && (string?)f1["phase"] == "working", "E27 wire-crafting: a settle refusal keeps the attempt working: " + f1.ToJsonString());
        port.SettleReason = null;
        var forged = Msg("complete", 12, 0, id); forged["success"] = true; forged["item"] = 1; forged["qty"] = 999; forged["craftType"] = 7; forged["level"] = 90;
        var c1 = Send(host, forged);
        var ch = (JsonArray)c1["changed"]!;
        check(Ok(c1) && (int)c1["item"]! == Result && (int)c1["qty"]! == 1 && ch.Count == 4 && (int)ch[3]!["item"]! == Result && (bool)ch[3]!["primary"]!
            && (int)ch[0]!["item"]! == 0 && (int)ch[0]!["qty"]! == 0 && (int)ch[2]!["c"]! == InvContainers.Crystals && (string?)c1["phase"] == "completed",
            "E27 wire-crafting: complete settles through the port only; client fields success/item/qty/craftType/level are ignored: " + c1.ToJsonString());
        var settles = port.Calls.Count(c => c.StartsWith("settle"));
        var r1 = Send(host, Msg("complete", 13, 0, id));
        check(!Ok(r1) && Why(r1) == "not-working" && port.Calls.Count(c => c.StartsWith("settle")) == settles, "E27 wire-crafting: a repeated complete never reaches the port again");
        var s2 = Send(host, Msg("start", 14, Recipe));
        var id2 = (int)s2["attempt"]!;
        var k1 = Send(host, Msg("cancel", 15, 0, id2));
        check(Ok(s2) && id2 == 2 && Ok(k1) && (string?)k1["phase"] == "cancelled" && ((JsonArray)k1["changed"]!).Count == 0
            && Why(Send(host, Msg("complete", 16, 0, id2))) == "not-working", "E27 wire-crafting: cancel ends the attempt; it cannot be completed afterwards");
        check(host.AttemptKey(1) != new CraftingWireHost(true, port, Op, log.Add).AttemptKey(1), "E27 wire-crafting: attempt keys differ between host instances (restart cannot reuse a settled key)");
        var s3 = Send(host, Msg("start", 18, Recipe)); var id3 = (int)s3["attempt"]!; var settlesBefore = port.Calls.Count(c => c.StartsWith("settle"));
        who = "another-career";
        var x1 = Send(host, Msg("complete", 19, 0, id3)); var x2 = Send(host, Msg("cancel", 20, 0, id3));
        who = "character";
        check(Ok(s3) && Why(x1) == "unknown-attempt" && Why(x2) == "unknown-attempt" && port.Calls.Count(c => c.StartsWith("settle")) == settlesBefore
            && Ok(Send(host, Msg("cancel", 21, 0, id3))), "E27 wire-crafting: an attempt belongs to the character that started it (another career cannot complete or cancel it)");
        var beforeReplay = port.Calls.Count;
        check(Why(Send(host, Msg("start", 18, Recipe))) == "stale-context" && beforeReplay == port.Calls.Count,
            "E27 wire-crafting: replaying a completed window's start cannot create a new attempt");
        port.Throw = true;
        var e1 = Send(host, Msg("start", 22, Recipe));
        check(!Ok(e1) && Why(e1) == "stub-rule", "E27 wire-crafting: a rules exception becomes a refusal with its code");
        port.Throw = false;
        var bad = new JsonObject { ["type"] = "craft-op", ["ctx"] = "x", ["op"] = "start" };
        check(!Ok(Send(host, bad)) && Why(Send(host, bad)) == "internal-error", "E27 wire-crafting: a bad field type is an answer, not a crash");
    }
}
