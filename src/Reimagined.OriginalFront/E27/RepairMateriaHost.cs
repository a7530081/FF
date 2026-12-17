using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront.E27;

// E27 lane wire-repair-materia: rules-side entry of 修理 (repair) and 魔晶石 (materia) for the Python front.
// Default off: OF_REPAIR=1 (literal) enables; with the switch unset Program.cs never constructs this class and nothing calls it.
// Evidence and open items: work/e27/lanes/wire-repair-materia/STATUS.md. Engineering code only, never run against the client.
//
// Messages (JSON lines, same transport as InventoryHost):
//   front -> rules {"type":"e27-repair-npc","handler":720915,"target":<u64>}   a Talk 766 to a repair CustomTalk NPC (observe only)
//   front -> rules {"type":"e27-repair","ctx":..,"key":"..","mode":"npc|self","targets":[{"c":1000,"s":0,"item":..}]}
//   front -> rules {"type":"e27-meld","ctx":..,"key":"..", ...}                                          always refused, optional read-only preview
//   rules -> front {"type":"e27-repair-result","ctx","key","mode","accepted","reason","changed":[{c,s,item,qty,hq,cond,primary}],
//                   "equippedChanged":false,"gil"}   the shape inventory_flow.reply_to_server_change already reads
//
// The wire request that carries "repair this item" / "meld this materia" is OPEN (not in docs/original-client-*-packets.md), so no
// front decoder exists yet. A verified NPC dialogue and authoritative per-slot quote must precede confirmation.

/// <summary>One container slot as the host sees it (Condition 30000 = 100 %, ClientInventory.cs ItemStack).</summary>
public sealed record RepairSlot(int Container, int Slot, int ItemId, int Quantity, bool Hq, int Condition)
{
    public ItemLook? Look { get; init; }
}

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

    internal RepairMateriaRunsAdapter.Session? Server { get; init; }

    // Legacy in-memory replay only. A bound server never consults either of these delegates.
    public Func<int, long?>? NpcQuote { get; set; }

    public Func<RepairCommit, RepairCommitResult>? Commit { get; set; }

    // Only used for friendly duplicate diagnostics. The authoritative one-use key is never
    // accepted by a new session, even after this bounded cache forgets the result.
    private readonly HashSet<string> applied = new(StringComparer.Ordinal);
    private readonly Queue<string> recent = new();
    private long? npcTarget;
    public long? NpcTarget => npcTarget;

    private static long Number(JsonNode? node, long fallback = 0)
    {
        if (node is null) return fallback;
        if (node is JsonValue v && v.TryGetValue<long>(out long n)) return n;
        if (node is JsonValue i && i.TryGetValue<int>(out int k)) return k;
        throw new FormatException("Integer required");
    }

    internal static bool TryTarget(JsonNode? node, out RepairTarget target)
    {
        target = null!;
        if (node is not JsonObject o || o.Count != 3 ||
            Number(o["c"], -1) is < 0 or > int.MaxValue || Number(o["s"], -1) is < 0 or > int.MaxValue ||
            Number(o["item"]) is < 1 or > int.MaxValue) return false;
        target = new RepairTarget((int)Number(o["c"]), (int)Number(o["s"]), (int)Number(o["item"]));
        return true;
    }

    public object? Handle(JsonObject m)
    {
        string key = "", mode = "";
        long ctx = 0;
        bool talk = false;
        try
        {
            var type = (string?)m["type"] ?? "";
            talk = type == NpcMessage;
            if (talk)
            {
                npcTarget = null;
                Server?.Observe(null);
                if (Number(m["handler"]) != RepairNpcHandler) return null;
                var target = Number(m["target"]);
                if (target > 0 && (Server is null || Server.Observe(target))) npcTarget = target;
                return null;
            }

            ctx = Number(m["ctx"]);
            if (ctx < 0) return Refuse(0, "", "", "bad-request");
            key = (string?)m["key"] ?? (Server is null && ctx != 0 ? $"ctx:{ctx}" : "");
            mode = (string?)m["mode"] ?? (type == MeldMessage ? "meld" : "");
            if (key.Length > 128 || key.Any(char.IsControl) || mode.Length > 16 || mode.Any(char.IsControl))
                return Refuse(ctx, "", "", "bad-request");
            if (string.IsNullOrWhiteSpace(key)) return Refuse(ctx, "", mode, "no-request-key");
            if (applied.Contains(key)) return Refuse(ctx, key, mode, "already-applied");
            if (type == MeldMessage)
            {
                if (Server is null) return Refuse(ctx, key, mode, "materia-open");
                if (mode != "meld" || m.Any(p => p.Key is not ("type" or "ctx" or "key" or "mode" or "gear" or "materia")))
                    return Refuse(ctx, key, mode, "bad-request");
                var reason = Server.MeldRefusal(m, out var preview);
                var refusal = Refuse(ctx, key, mode, reason);
                if (preview is null) return refusal;
                var response = JsonSerializer.SerializeToNode(refusal)!.AsObject();
                response["preview"] = new JsonObject
                {
                    ["readOnly"] = true, ["grade"] = preview.Grade, ["baseParamId"] = preview.BaseParamId,
                    ["estimatedBaseValue"] = preview.EstimatedBaseValue, ["minimumItemLevel"] = preview.MinimumItemLevel,
                    ["gearItemLevel"] = preview.GearItemLevel, ["totalStandardSlots"] = preview.TotalStandardSlots,
                    ["remainingSlots"] = null, ["effectiveValue"] = null
                };
                return response;
            }
            if (type != RepairMessage) return Refuse(ctx, key, mode, "unknown-message");

            if (Server is not null && m.Any(p => p.Key is not ("type" or "ctx" or "key" or "mode" or "targets")))
                return Refuse(ctx, key, mode, "bad-request");
            var (answer, accepted) = Repair(ctx, key, mode, m["targets"] as JsonArray);
            if (accepted)
            {
                applied.Add(key);
                recent.Enqueue(key);
                if (recent.Count > 256) applied.Remove(recent.Dequeue());
            }
            return answer;
        }
        catch (RuleException ex) { return talk ? null : Refuse(ctx, key, mode, ex.Code); }
        catch (Exception ex) when (ex is FormatException or OverflowException or InvalidOperationException or ArgumentException or JsonException)
        {
            return talk ? null : Refuse(0, "", "", "bad-request");
        }
        catch (Exception ex)
        {
            say($"repair: service unavailable ({ex.GetType().Name})");
            return talk ? null : Refuse(ctx, key, mode, "service-unavailable");
        }
    }

    private (object, bool) Repair(long ctx, string key, string mode, JsonArray? targets)
    {
        (object, bool) No(string reason) => (Refuse(ctx, key, mode, reason), false);
        if (mode == "self") return No("self-repair-open");     // level gate, gain and material rule unmeasured
        if (mode != "npc") return No("unknown-mode");
        if (npcTarget is null) return No("no-repair-npc");    // LogMessage 1399 這裡無法進行修理。 (row only, no wire)
        if (targets is null || targets.Count == 0) return No("no-target");
        if (targets.Count > RunService.RepairBatchLimit) return No("bad-target");
        if (Server is not null)
        {
            var exact = new List<RepairTarget>();
            var seen = new HashSet<(int, int)>();
            foreach (var t in targets)
            {
                if (!TryTarget(t, out var target)) return No("bad-target");
                if (!seen.Add((target.Container, target.Slot))) return No("duplicate-target");
                exact.Add(target);
            }
            var written = Server.Confirm(key, exact);
            return written.Accepted
                ? (Result(ctx, key, mode, true, null, written.Changed, written.Gil), true)
                : No(written.Reason ?? "commit-refused");
        }

        // Compatibility with the standalone in-memory Golden wire replay.
        RepairView v;
        try { v = view(); }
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
            if (NpcQuote?.Invoke(slot.ItemId) is not { } q || q <= 0 || q > InvContainers.MaxGil - fee) return No("fee-open");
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
        say($"repair: request refused ({reason})");
        return Result(ctx, key, mode, false, reason, [], null);
    }

    private static object Result(long ctx, string key, string mode, bool accepted, string? reason, IReadOnlyList<RepairSlot> changed, long? gil) => new
    {
        type = ResultMessage, ctx, key, mode, accepted, reason,
        changed = changed.Select(c => CosmeticFields.Slot(
            new SlotChange(c.Container, c.Slot, c.ItemId, c.Quantity, c.Hq, c.Condition, false) { Look = c.Look })).ToArray(),
        equippedChanged = false, gil
    };
}
