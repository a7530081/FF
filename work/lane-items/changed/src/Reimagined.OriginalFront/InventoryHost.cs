using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>
/// Rules-side adapter between the Python protocol front and <see cref="RunService"/>'s TC inventory (RunService.Items.cs). It only builds the
/// JSON-line messages (the Bridge emits them) and never touches sockets. Message shapes are the contract documented in work/lane-items/PATCH.md:
///
///   front -> rules  {"type":"inv-sync"}                                  -> {"type":"inv", ...}              the whole inventory
///   front -> rules  {"type":"inv-op","ctx":..,"op":"move|exchange|split|merge|discard","srcC","srcS","srcQ","srcItem","dstC","dstS","dstQ","dstItem"}
///                                                                          -> {"type":"inv-result","ctx":.., ...}
///   rules -> front  {"type":"inv-loot","source":"kill|grant|gil", ...}                                         a server-side gain
///
/// Every slot object is {c, s, item, qty, hq, cond, primary}; item 0 = empty slot.
/// </summary>
public sealed class InventoryHost(RunService runs, Func<string, Operation> op, Action<string> say)
{
    private readonly HashSet<string> lootKeys = new(StringComparer.Ordinal);

    private static object Slot(SlotChange c) => new { c = c.Container, s = c.Slot, item = c.ItemId, qty = c.Quantity, hq = c.Hq, cond = c.Condition, primary = c.Primary };
    private static object Equipped(EquippedModel e) => new { slot = e.Slot, item = e.ItemId, main = e.MainModel, sub = e.SubModel, hq = e.Hq };

    /// <summary>The whole inventory for the login batches. The first call for a character seeds the starter gear (persisted).</summary>
    public object Sync()
    {
        var snap = runs.GetInventorySnapshot(op("inv-sync"));
        foreach (var n in snap.Notes) say("inventory: " + n);
        return new { type = "inv", slots = snap.Slots.Select(Slot).ToArray(), gil = snap.Gil, itemLevel = snap.ItemLevel, equipped = snap.Equipped.Select(Equipped).ToArray(), job = snap.Job, level = snap.Level };
    }

    /// <summary>One client InventoryModify. A refusal (or any rules exception) is an accepted:false result carrying the server's truth, never a crash.</summary>
    public object Operate(JsonObject m)
    {
        var ctx = (long?)m["ctx"] ?? 0;
        var name = (string?)m["op"] ?? "";
        int I(string k) => (int?)m[k] ?? 0;
        var request = new InventoryRequest(name, I("srcC"), I("srcS"), I("srcQ"), I("srcItem"), I("dstC"), I("dstS"), I("dstQ"), I("dstItem"));
        try
        {
            var o = runs.InventoryOperate(op("inv-op"), request);
            if (!o.Result.Accepted) say($"inventory: refused {name} {request.SrcContainer}/{request.SrcSlot} -> {request.DstContainer}/{request.DstSlot}: {o.Result.Reason}");
            return Result(ctx, name, o);
        }
        catch (RuleException e)
        {
            say($"inventory: {name} failed: {e.Code}");
            return new { type = "inv-result", ctx, op = name, accepted = false, reason = e.Code, changed = Array.Empty<object>(), truth = Array.Empty<object>(),
                equippedChanged = false, itemLevel = 0, equipped = Array.Empty<object>(), job = "", level = 0, gil = 0L };
        }
    }

    private static object Result(long ctx, string name, InventoryOutcome o) => new
    {
        type = "inv-result", ctx, op = name, accepted = o.Result.Accepted, reason = o.Result.Reason,
        changed = o.Result.Changed.Select(Slot).ToArray(), truth = o.Result.Truth.Select(Slot).ToArray(),
        equippedChanged = o.Result.EquippedChanged, itemLevel = o.Result.ItemLevel, equipped = o.Equipped.Select(Equipped).ToArray(),
        job = o.Job, level = o.Level, gil = o.Gil
    };

    private static object Gain(string source, InventoryOutcome o, IEnumerable<LootDrop>? drops, int bnpcName = 0) => new
    {
        type = "inv-loot", source, bnpcName, accepted = o.Result.Accepted, reason = o.Result.Reason,
        drops = (drops ?? []).Select(d => new { item = d.ItemId, qty = d.Quantity }).ToArray(),
        changed = o.Result.Changed.Select(Slot).ToArray(), itemLevel = o.Result.ItemLevel, gil = o.Gil
    };

    /// <summary>
    /// An enemy was defeated: roll the loot.json relations of its BNpcName (implementation_choice chances) into the bag. At most once per
    /// kill key. Returns null when nothing dropped, so no message is sent. Items go to the human character only (AI companions have no bag).
    /// </summary>
    public object? OnEnemyDefeated(int bnpcNameId, string killKey)
    {
        if (!lootKeys.Add(killKey)) return null;
        try
        {
            var o = runs.GrantEnemyLoot(op("inv-loot"), bnpcNameId, killKey);
            foreach (var n in o.Notes ?? []) say("inventory: " + n);
            return o.Loot is { Count: > 0 } drops ? Gain("kill", o, drops, bnpcNameId) : null;
        }
        catch (RuleException e) { say($"inventory: loot failed: {e.Code}"); return null; }
    }

    /// <summary>TEST AID (labelled, never part of acceptance play): "grant 5594 3" puts items into the bag/armoury, "gil 500" changes gil.</summary>
    public object? TestGrant(string command)
    {
        var parts = command.Split(' ', StringSplitOptions.RemoveEmptyEntries);
        try
        {
            if (parts is ["grant", var id] && int.TryParse(id, out var one)) return Gain("grant", runs.GrantItem(op("inv-grant"), one, 1), [new LootDrop(one, 1)]);
            if (parts is ["grant", var id2, var q] && int.TryParse(id2, out var item) && int.TryParse(q, out var qty))
                return Gain("grant", runs.GrantItem(op("inv-grant"), item, qty), [new LootDrop(item, qty)]);
            if (parts is ["gil", var g] && long.TryParse(g, out var delta)) return Gain("gil", runs.ChangeGil(op("inv-gil"), delta), null);
        }
        catch (RuleException e) { say($"test aid {command}: {e.Code}"); return null; }
        say("test aid: usage 'grant <itemId> [qty]' or 'gil <delta>'");
        return null;
    }
}
