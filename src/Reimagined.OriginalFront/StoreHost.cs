using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>
/// 水晶商城 (adapted store, 改編; work/lane-store-impl, new file). Rules-side adapter between the Python front (store_flow.py) and
/// RunService.Store.cs. It only builds JSON-line messages; the Bridge emits them. Message contract (HOOKS.md section 2):
///
///   front -> rules  {"type":"store-sync"}                                       -> {"type":"store-state", ...}   unlock lists + balance
///   front -> rules  {"type":"store-op","ctx":n,"op":"buy","entry":id|"name":TC name,"piece":id,"via":"fitting|chat","mail":bool}
///   front -> rules  {"type":"store-op","ctx":n,"op":"quote","entry"|"name"}     -> store-result accepted=true, nothing changes (confirm mode)
///   front -> rules  {"type":"store-op","ctx":n,"op":"claim"}                    -> store-result (mailbox into the bag)
///   front -> rules  {"type":"store-op","ctx":n,"op":"customize","customize":[26 ints]}   (aesthetician, REF-only flow, default off)
///                                                                               -> {"type":"store-result","ctx",..}
///   front -> rules  {"type":"item-use",...} (the existing message)              -> {"type":"item-result", ..., "unlock":{...}} for unlock items
///   rules -> front  {"type":"inv-loot","source":"store-currency",...}           a 戰利水晶 award (existing r_inv_loot handles it)
///
/// Slot objects are the InventoryHost shape {c, s, item, qty, hq, cond, primary}. Refusals are results, never exceptions.
/// Switches are read by the caller (Program.cs HOOK): OF_STORE (store-sync/op, item use of unlock items), OF_STORE_CURRENCY (awards).
/// </summary>
public sealed class StoreHost(RunService runs, Func<string, Operation> op, Action<string> say)
{
    private readonly HashSet<string> awardKeys = new(StringComparer.Ordinal);

    private static object Slot(SlotChange c) => new { c = c.Container, s = c.Slot, item = c.ItemId, qty = c.Quantity, hq = c.Hq, cond = c.Condition, primary = c.Primary };

    private static object Unlock(StoreUnlockDef u, bool newly) => new
    {
        kind = u.Kind, sheet = u.Sheet, row = u.Row, acs = u.Acs, args = u.Args.ToArray(), log = u.LogMessage, logParams = (u.LogParams ?? []).ToArray(),
        emoteRow = u.EmoteRow, order = u.MountOrder, newly
    };

    public object Sync()
    {
        try { return State(runs.StoreSync(op("store-sync"))); }
        catch (RuleException e) { say("store: sync failed: " + e.Code); return new { type = "store-state", error = e.Code }; }
    }

    private static object State(StoreSnapshot s) => new
    {
        type = "store-state", currency = StoreCatalog.Currency, minions = s.Minions, orchestrion = s.Orchestrion, glassesStyles = s.GlassesStyles,
        unlockLinks = s.UnlockLinks, mounts = s.Mounts, mountOrders = s.MountOrders, balance = s.Balance, mailbox = s.Mailbox,
        earned = s.Earned, spent = s.Spent, customize = s.CustomizeOverride
    };

    /// <summary>store-sync / store-op. Unknown ops are refused results.</summary>
    public object Handle(JsonObject m)
    {
        var type = (string?)m["type"] ?? "";
        if (type == "store-sync") return Sync();
        var ctx = (long?)m["ctx"] ?? 0;
        var name = (string?)m["op"] ?? "";
        try
        {
            switch (name)
            {
                case "buy":
                case "quote":
                {
                    var entry = Entry(m);
                    if (entry <= 0) return Refused(ctx, name, "not-for-sale", StoreRules.LogUnavailable, m);
                    var piece = (int?)m["piece"] ?? 0;
                    if (name == "quote") return Quote(ctx, entry, piece, m);
                    var mail = (bool?)m["mail"] ?? false;
                    var r = runs.StoreBuy(op("store-buy"), entry, piece, mail);
                    say(r.Accepted ? $"store: bought {string.Join(",", r.Bought.Select(b => b.ItemId))} for {r.Total} (balance {r.Balance}{(mail ? ", mailed" : "")})"
                                   : $"store: buy {entry}/{piece} refused: {r.Reason}");
                    return Purchase(ctx, name, (string?)m["via"] ?? "chat", r);
                }
                case "claim":
                    return Purchase(ctx, name, "mail", runs.StoreClaimMail(op("store-claim")));
                case "customize":
                {
                    var arr = (m["customize"] as JsonArray)?.Select(x => (int?)x ?? -1).ToArray() ?? [];
                    var s = runs.StoreSetCustomize(op("store-customize"), arr);
                    return new { type = "store-result", ctx, op = name, accepted = true, reason = (string?)null, state = State(s) };
                }
                default:
                    return Refused(ctx, name, "unknown-op", 0, m);
            }
        }
        catch (RuleException e)
        {
            say($"store: {name} failed: {e.Code}");
            return Refused(ctx, name, e.Code, 0, m);
        }
    }

    /// <summary>entry id, or the TC name (verbatim, the owner's chat text) of a sold item.</summary>
    private int Entry(JsonObject m)
    {
        if ((int?)m["entry"] is { } id and > 0) return id;
        if ((string?)m["name"] is { Length: > 0 } n && runs.StoreCatalogue?.FindByName(n) is { } p) return p.ItemId;
        return 0;
    }

    private object Quote(long ctx, int entry, int piece, JsonObject m)
    {
        var cat = runs.StoreCatalogue;
        if (cat is null) return Refused(ctx, "quote", "store-unavailable", 0, m);
        var products = cat.Resolve(entry, piece);
        if (products.Count == 0) return Refused(ctx, "quote", "not-for-sale", StoreRules.LogUnavailable, m);
        return new
        {
            type = "store-result", ctx, op = "quote", accepted = true, reason = (string?)null, entry, piece, via = (string?)m["via"] ?? "chat",
            bought = products.Select(p => new { item = p.ItemId, qty = 1, price = p.Price, name = p.Name, category = p.Category, onSale = p.OnSale, held = p.Held }).ToArray(),
            total = products.Sum(p => p.Price), changed = Array.Empty<object>()
        };
    }

    private static object Refused(long ctx, string name, string why, int log, JsonObject m) => new
    {
        type = "store-result", ctx, op = name, accepted = false, reason = why, log, entry = (int?)m["entry"] ?? 0, piece = (int?)m["piece"] ?? 0,
        via = (string?)m["via"] ?? "chat", bought = Array.Empty<object>(), total = 0, balance = -1, mailed = false, changed = Array.Empty<object>()
    };

    private static object Purchase(long ctx, string name, string via, StorePurchase r) => new
    {
        type = "store-result", ctx, op = name, accepted = r.Accepted, reason = r.Reason, log = r.LogMessage, entry = r.EntryId, via,
        bought = r.Bought.Select(b => new { item = b.ItemId, qty = b.Quantity, price = b.Price }).ToArray(), total = r.Total, balance = r.Balance,
        mailed = r.Mailed, currency = StoreCatalog.Currency, changed = r.Changed.Select(Slot).ToArray()
    };

    /// <summary>
    /// Item use of an unlock item (ItemAction type 1322 / 853 / 2633 / 25183 / 37312). Null = not an unlock item: the caller goes on with its
    /// own ItemUse (potions, food). The answer keeps the existing item-result shape (accepted, actionType, inv) and adds `unlock`.
    /// </summary>
    public object? ItemUse(JsonObject m)
    {
        var raw = (int?)m["item"] ?? 0; var item = raw % 1_000_000;
        var cat = runs.StoreCatalogue;
        if (cat?.UnlockOf(item) is not { } def) return null;
        var seq = (int?)m["seq"] ?? 0; var hq = raw >= 1_000_000 || ((bool?)m["hq"] ?? false);
        var c = (int?)m["c"] ?? -1; var s = (int?)m["s"] ?? -1; var ctx = (long?)m["ctx"] ?? 0;
        var actionType = def.Kind switch { "mount" => 1322, "minion" => 853, "unlock-link" => 2633, "orchestrion" => 25183, "facewear" => 37312, _ => 0 };
        try
        {
            var u = runs.StoreUseItem(op("store-use"), c, s, item);
            say(u.Accepted ? $"store: item {item} used -> {def.Kind} {def.Row}{(u.Newly ? " (new)" : "")}" : $"store: item {item} refused: {u.Reason}");
            var inv = new
            {
                type = "inv-result", ctx, op = "consume", accepted = u.Accepted, reason = u.Reason, changed = u.Changed.Select(Slot).ToArray(),
                truth = Array.Empty<object>(), equippedChanged = false, itemLevel = (int?)null, equipped = Array.Empty<object>(), job = "", level = 0, gil = 0L
            };
            return new
            {
                type = "item-result", seq, item, hq, accepted = u.Accepted, reason = u.Reason, log = u.LogMessage, actionType,
                amount = 0, statusId = 0, param = 0, seconds = 0.0, recastSeconds = 0.0, inv, unlock = Unlock(def, u.Newly)
            };
        }
        catch (RuleException e)
        {
            say($"store: item use {item} failed: {e.Code}");
            return new { type = "item-result", seq, item, hq, accepted = false, reason = "store " + e.Code, log = 0 };
        }
    }

    private object? Gain(StoreAward a, string source)
    {
        if (a.Quantity <= 0)
        {
            if (a.Reason is not null and not "duplicate-key") say($"store: {source} award skipped: {a.Reason}");
            return null;
        }
        return new
        {
            type = "inv-loot", source = "store-currency", why = source, bnpcName = 0, accepted = true, reason = (string?)null,
            drops = new[] { new { item = StoreCatalog.Currency, qty = a.Quantity } }, changed = a.Changed.Select(Slot).ToArray(), itemLevel = (int?)null, gil = 0L,
            balance = a.Balance, rule = a.Rule
        };
    }

    /// <summary>Field kill (Program.cs HOOK next to inventory.OnEnemyDefeated). Rank = FieldMonsterHpV3.Rank (1/2/5/9); null = nothing dropped.</summary>
    public object? OnEnemyDefeated(int level, int rank, string killKey)
    {
        if (!awardKeys.Add("kill/" + killKey)) return null;
        try { return Gain(runs.StoreAwardKill(op("store-kill"), level, rank, killKey), "kill"); }
        catch (RuleException e) { say("store: kill award failed: " + e.Code); return null; }
    }

    /// <summary>Duty clear (DutyHost boss-down HOOK). dutyClass may be null: StoreCurrency.ClassOf uses the party size. First clear is decided by
    /// the persisted ClientStoreState.ClearedDuties, not by the caller.</summary>
    public object? OnDutyClear(string? dutyClass, int totalPlayers, int level, int cfc, string clearKey)
    {
        if (!awardKeys.Add("duty/" + clearKey)) return null;
        try { return Gain(runs.StoreAwardDuty(op("store-duty"), StoreCurrency.ClassOf(dutyClass, totalPlayers), level, cfc, clearKey), "duty-clear"); }
        catch (RuleException e) { say("store: duty award failed: " + e.Code); return null; }
    }

    /// <summary>Host-side chat command fallback ("store buy &lt;id|TC name&gt; [mail]", "store mail", "store balance"); the front normally sends store-op itself.</summary>
    public object? Command(string text)
    {
        var t = text.Trim();
        if (!t.StartsWith("store", StringComparison.OrdinalIgnoreCase)) return null;
        var rest = t[5..].Trim();
        if (rest.StartsWith("buy ", StringComparison.OrdinalIgnoreCase))
        {
            var arg = rest[4..].Trim(); var mail = false;
            if (arg.EndsWith(" mail", StringComparison.OrdinalIgnoreCase)) { mail = true; arg = arg[..^5].Trim(); }
            var m = new JsonObject { ["type"] = "store-op", ["op"] = "buy", ["via"] = "chat", ["mail"] = mail };
            if (int.TryParse(arg, out var id)) m["entry"] = id; else m["name"] = arg;
            return Handle(m);
        }
        if (rest.Equals("mail", StringComparison.OrdinalIgnoreCase)) return Handle(new JsonObject { ["type"] = "store-op", ["op"] = "claim" });
        if (rest.Equals("balance", StringComparison.OrdinalIgnoreCase) || rest.Length == 0) return Sync();
        say("store: usage 'store buy <item id|TC name> [mail]', 'store mail', 'store balance'");
        return null;
    }
}
