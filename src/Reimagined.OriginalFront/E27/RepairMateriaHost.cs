using System.Text.Json.Nodes;

namespace Reimagined.OriginalFront.E27;

// E27 lane wire-repair-materia: rules-side entry of 修理 (repair) and 魔晶石 (materia) for the Python front.
// Default off: OF_REPAIR=1 (literal) enables; with the switch unset Program.cs never constructs this class and nothing calls it.
// Evidence and open items: work/e27/lanes/wire-repair-materia/STATUS.md. Engineering code only, never run against the client.
//
// Messages (JSON lines, same transport as InventoryHost):
//   front -> rules {"type":"e27-repair-npc","handler":720915,"target":<u64>}   a Talk 766 to a repair CustomTalk NPC (observe only)
//   front -> rules {"type":"e27-repair","ctx":..,"key":"..","mode":"npc|self","targets":[{"c":1000,"s":0,"item":..}]}
//   front -> rules {"type":"e27-meld","ctx":..,"key":"..", ...}                                          always refused (materia-open)
//   rules -> front {"type":"e27-repair-result","ctx","key","mode","accepted","reason","changed":[{c,s,item,qty,hq,cond,primary}],
//                   "equippedChanged":false,"gil"}   the shape inventory_flow.reply_to_server_change already reads
//
// The wire request that carries "repair this item" / "meld this materia" is OPEN (not in docs/original-client-*-packets.md), so no
// front decoder exists yet; the entry points are complete so that one measured decoder is the only missing piece on the front.

/// <summary>One container slot as the host sees it (Condition 30000 = 100 %, ClientInventory.cs ItemStack).</summary>
public sealed record RepairSlot(int Container, int Slot, int ItemId, int Quantity, bool Hq, int Condition);

/// <summary>The inventory view a request is checked against.</summary>
public sealed record RepairView(IReadOnlyList<RepairSlot> Slots, long Gil);

/// <summary>What must be written atomically: each slot's new condition and the gil charge. The writer must re-check the slots itself.</summary>
public sealed record RepairCommit(string RequestKey, string Mode, IReadOnlyList<RepairSlot> Repaired, long GilCost);

/// <summary>The writer's answer: the slots as written (gil slot 2000/0 included when gil changed) and the gil after the write.</summary>
public sealed record RepairCommitResult(bool Accepted, string? Reason, IReadOnlyList<RepairSlot> Changed, long Gil);

public sealed class RepairMateriaHost(Func<RepairView> view, Action<string> say)
{
    public const string Switch = "OF_REPAIR";
    public const string NpcMessage = "e27-repair-npc", RepairMessage = "e27-repair", MeldMessage = "e27-meld", ResultMessage = "e27-repair-result";
    public const int ConditionFull = 30000;       // ItemInfo +0x22, 30000 = 100 % (docs/original-client-inventory-packets.md 2.1)
    public const int GilContainer = 2000, GilItem = 1, EquippedContainer = 1000;
    /// <summary>CustomTalk 720915 "CmnDefNpcRepair_00019" (handler type 0x0B, row 19): the handler of every repair NPC in data/original-client/npcs.</summary>
    public const int RepairNpcHandler = 720915;

    public static bool On(Func<string, string?> env) => env(Switch) == "1";
    public static bool SwitchOn => On(Environment.GetEnvironmentVariable);

    /// <summary>NPC fee per item id. OPEN: ItemRepairPrice (101 rows, one u16) has no measured index, so the default is no quote (refused).</summary>
    public Func<int, long?>? NpcQuote { get; set; }

    /// <summary>The atomic writer. OPEN: RunService has no public method that sets ItemStack.Condition; null = every repair is refused.</summary>
    public Func<RepairCommit, RepairCommitResult>? Commit { get; set; }

    // Keys of ACCEPTED requests only (refusals have no side effect, so the same key may succeed later). Never reset: lives as long as this
    // host object (one rules process); zone change, character switch or a reconnect do not clear it (STATUS.md).
    private readonly HashSet<string> applied = new(StringComparer.Ordinal);
    private long? npcTarget;

    /// <summary>Last repair NPC the client talked to (target u64), or null. INFERRED gate of this lane (LogMessage 1399 exists; when the
    /// client itself enforces proximity is unmeasured). Never reset, like the ledger.</summary>
    public long? NpcTarget => npcTarget;

    /// <summary>One message from the front. Returns the answer to emit, or null when the message needs no answer.</summary>
    public object? Handle(JsonObject m)
    {
        var type = (string?)m["type"] ?? "";
        var ctx = (long?)m["ctx"] ?? 0;
        if (type == NpcMessage)
        {
            if (((int?)m["handler"] ?? 0) != RepairNpcHandler) { say("repair: npc message with a non-repair handler ignored"); return null; }
            npcTarget = (long?)m["target"] ?? 0;
            say($"repair: client talked to a repair NPC (target {npcTarget:x}); the CustomTalk scene answer is OPEN");
            return null;
        }
        var key = (string?)m["key"] ?? (ctx != 0 ? $"ctx:{ctx}" : "");
        var mode = (string?)m["mode"] ?? (type == MeldMessage ? "meld" : "");
        if (key.Length == 0) return Refuse(ctx, key, mode, "no-request-key");
        if (applied.Contains(key)) return Refuse(ctx, key, mode, "already-applied");   // a resend: nothing applied twice, no stale values resent
        var (answer, accepted) = type switch
        {
            RepairMessage => Repair(ctx, key, mode, m["targets"] as JsonArray),
            MeldMessage => (Refuse(ctx, key, mode, "materia-open"), false),
            _ => (Refuse(ctx, key, mode, "unknown-message"), false)
        };
        if (accepted) applied.Add(key);
        return answer;
    }

    private (object, bool) Repair(long ctx, string key, string mode, JsonArray? targets)
    {
        (object, bool) No(string reason) => (Refuse(ctx, key, mode, reason), false);
        if (mode == "self") return No("self-repair-open");     // level gate, gain and material rule unmeasured
        if (mode != "npc") return No("unknown-mode");
        if (npcTarget is null) return No("no-repair-npc");    // LogMessage 1399 這裡無法進行修理。 (row only, no wire)
        if (targets is null || targets.Count == 0) return No("no-target");
        RepairView v;
        try { v = view(); }                                    // the hooked view is RunService.GetInventorySnapshot, a store.Mutate that may throw
        catch (Exception e) { say("repair: view failed: " + e.Message); return No("view-failed"); }
        var plan = new List<RepairSlot>();
        long fee = 0;
        foreach (var t in targets)
        {
            if (t is not JsonObject o) return No("bad-target");
            int c = (int?)o["c"] ?? -1, s = (int?)o["s"] ?? -1, item = (int?)o["item"] ?? 0;
            if (plan.Any(p => p.Container == c && p.Slot == s)) return No("duplicate-target");
            var slot = v.Slots.FirstOrDefault(x => x.Container == c && x.Slot == s);
            if (slot is null || slot.ItemId == 0 || (item != 0 && slot.ItemId != item)) return No("item-mismatch");
            if (!Repairable(c)) return No("container-not-repairable");
            if (slot.Condition >= ConditionFull) return No("not-needed");           // LogMessage 1394
            if (NpcQuote?.Invoke(slot.ItemId) is not { } q || q < 0) return No("fee-open");
            fee += q;
            plan.Add(slot with { Condition = ConditionFull });
        }
        if (fee > v.Gil) return No("no-gil");                                     // LogMessage 1387
        if (Commit is null) return No("commit-open");
        RepairCommitResult r;
        try { r = Commit(new RepairCommit(key, mode, plan, fee)); }
        catch (Exception e) { say("repair: commit failed: " + e.Message); return No("commit-failed"); }
        if (!r.Accepted) return No(r.Reason ?? "commit-refused");
        say($"repair: {plan.Count} item(s) repaired for {fee} gil");
        return (Result(ctx, key, mode, true, null, r.Changed, r.Gil), true);
    }

    /// <summary>Bags, equipped and armoury hold gear (ClientInventory.cs InvContainers); gil and crystals do not.</summary>
    public static bool Repairable(int c) => c is >= 0 and <= 3 or EquippedContainer or 3500 or (>= 3200 and <= 3209) or 3300;

    private object Refuse(long ctx, string key, string mode, string reason)
    {
        say($"repair: {mode} request {key} refused: {reason}");
        return Result(ctx, key, mode, false, reason, [], null);
    }

    private static object Result(long ctx, string key, string mode, bool accepted, string? reason, IReadOnlyList<RepairSlot> changed, long? gil) => new
    {
        type = ResultMessage, ctx, key, mode, accepted, reason,
        changed = changed.Select(c => new { c = c.Container, s = c.Slot, item = c.ItemId, qty = c.Quantity, hq = c.Hq, cond = c.Condition, primary = false }).ToArray(),
        equippedChanged = false, gil
    };
}
