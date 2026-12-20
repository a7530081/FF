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
    /// <summary>E21 class change by weapon: called with the target class before the equip is applied; true = the class was switched.</summary>
    public Func<string, bool>? ClassChange { get; set; }
    public Func<bool>? ArtisanWindow { get; set; }
    public Action<InventoryOutcome>? ArtisanChanged { get; set; }
    public Func<InventoryRequest, InventoryOutcome>? SoulChange { get; set; }
    public Func<InventoryRequest, InventoryOutcome?>? HeavenswardWeapon { get; set; }
    public bool SafeReceipt { get; init; } = Environment.GetEnvironmentVariable("OF_INVENTORY_RECEIPT") == "1";

    public static CharacterAppearance? StarterAppearance(JsonObject message, bool enabled)
    {
        if (!enabled || message["race"] is not JsonValue r || !r.TryGetValue<int>(out var race)
            || message["tribe"] is not JsonValue t || !t.TryGetValue<int>(out var tribe)
            || message["gender"] is not JsonValue g || !g.TryGetValue<int>(out var gender)
            || race is < 1 or > 8 || gender is < 0 or > 1 || tribe < 2 * race - 1 || tribe > 2 * race) return null;
        return new CharacterAppearance(RaceId: race, TribeId: tribe, Gender: gender);
    }

    private static object Slot(SlotChange c) => CosmeticFields.Slot(c);
    private static object Equipped(EquippedModel e) => CosmeticFields.Equipped(e);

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
            if (runs.OriginalSoulCrystals && SoulChange != null && RunService.TouchesSoul(request))
                return Result(ctx, name, SoulChange(request));
            if (RunService.TouchesMainHand(request) && HeavenswardWeapon?.Invoke(request) is { } transaction)
                return Result(ctx, name, transaction);
            if (RunService.TouchesMainHand(request) && runs.ArtisanToolSource(op("artisan-probe"), request) is { } previous)
            {
                var changed = runs.ArtisanToolChange(op("artisan-equip"), request, ArtisanWindow?.Invoke() == true);
                if (changed.Result.Accepted && changed.Job != previous) ArtisanChanged?.Invoke(changed);
                return Result(ctx, name, changed);
            }
            if (ClassChange is not null && runs.WeaponClassChangeTarget(op(SafeReceipt ? "inv-class-v2" : "inv-class-probe"), request, SafeReceipt) is { } target)
                say(ClassChange(target) ? $"inventory: class change to {target} by weapon" : $"inventory: class change to {target} refused");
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

    /// <summary>E19 item use: one item of the stack at (container, slot) is used up; the inv-result shape (accepted, changed slots).</summary>
    public object Consume(long ctx, int container, int slot, int item)
    {
        try { return Result(ctx, "consume", runs.InventoryOperate(op("inv-consume"), new InventoryRequest("consume", container, slot, 1, item))); }
        catch (RuleException e)
        {
            return new { type = "inv-result", ctx, op = "consume", accepted = false, reason = e.Code, changed = Array.Empty<object>(), truth = Array.Empty<object>(),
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
    /// <summary>E24 (owner: the coffer opened but nothing arrived): a duty coffer item goes through the same inv-loot message as kill
    /// loot (the front writes the container slot and the obtain chat line). Single player: the item goes straight to the human, no
    /// need/greed roll (改編: the party loot window is not shown). Returns the message, or null when the grant was refused.</summary>
    public (bool Accepted, string? Reason, object? Message) OnCofferItem(int itemId, string cofferKey)
    {
        if (!lootKeys.Add("coffer/" + cofferKey)) return (false, "already-granted", null);
        try
        {
            var o = runs.GrantItem(op("inv-coffer"), itemId, 1);
            if (!o.Result.Accepted && DutySession.RetryCoffer(o.Result.Reason)) lootKeys.Remove("coffer/" + cofferKey);
            return (o.Result.Accepted, o.Result.Reason, Gain("coffer", o, [new LootDrop(itemId, 1)]));
        }
        catch (RuleException e)
        {
            if (DutySession.RetryCoffer(e.Code)) lootKeys.Remove("coffer/" + cofferKey);
            say($"inventory: coffer item failed: {e.Code}");
            return (false, e.Code, null);
        }
    }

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

    /// <summary>E21 KO durability (original-front-death-durability-v1, 2 % per KO): the changed equipped slots go to the client as inv-loot (source "ko-wear").</summary>
    public object? OnPlayerKo(string koKey)
    {
        try { var o = runs.WearOnDeath(op("inv-ko-wear"), koKey); return o.Result.Changed.Count == 0 ? null : Gain("ko-wear", o, null); }
        catch (RuleException e) { say($"inventory: ko wear failed: {e.Code}"); return null; }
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
