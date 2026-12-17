using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>
/// 水晶商城 (adapted store, 改編; work/lane-store-impl, new file). Rules-side adapter between the Python front (store_flow.py) and
/// RunService.Store.cs. It only builds JSON-line messages; the Bridge emits them. Message contract (HOOKS.md section 2):
///
///   front -> rules  {"type":"store-sync"}                                       -> {"type":"store-state", ...}   unlock lists + balance
///   front -> rules  {"type":"store-op","ctx":n,"op":"buy","entry":id|"name":TC name,"piece":id,"via":"fitting|chat","mail":bool}
///   web orders may supply expectedTotal and expectedItems. A stale confirmation is refused before payment.
///   front -> rules  {"type":"store-op","ctx":n,"op":"quote","entry"|"name"}     -> eligible pieces and total, or a refusal (read-only)
///   front -> rules  {"type":"store-op","ctx":n,"op":"claim"}                    -> store-result (mailbox into the bag)
///   front -> rules  {"type":"store-op","ctx":n,"op":"customize","customize":[26 ints]}   (aesthetician, REF-only flow, default off)
///                                                                               -> {"type":"store-result","ctx",..}
///   front -> rules  {"type":"item-use",...} (the existing message)              -> {"type":"item-result", ..., "unlock":{...}} for unlock items
///   rules -> front  {"type":"inv-loot","source":"store-currency",...}           a 戰利水晶 award (existing r_inv_loot handles it)
///
/// Slot objects are the InventoryHost shape {c, s, item, qty, hq, cond, primary}. Refusals are results, never exceptions.
/// Program gates the store. The experimental customize operation additionally requires OF_STORE_SALON=1 here.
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
        unlockLinks = s.UnlockLinks, mounts = s.Mounts, mountOrders = s.MountOrders, balance = s.Balance, mailbox = s.Mailbox, inDelivery = s.InDelivery ?? [],
        earned = s.Earned, spent = s.Spent, customize = s.CustomizeOverride, cannotEquip = s.CannotEquip ?? []
    };

    /// <summary>store-sync / store-op. Reject malformed fields before invoking a mutation.</summary>
    public object Handle(JsonObject m)
    {
        var name = m["op"] is JsonValue code && code.TryGetValue<string>(out var word) &&
            word is "buy" or "quote" or "claim" or "customize" ? word : "";
        if (m["type"] is not JsonValue tag || !tag.TryGetValue<string>(out var type)) return Refused(0, name, "bad-type", 0);
        if ((name == "customize" || m.ContainsKey("customize")) && (name != "customize" || type != "store-op"))
            return Refused(0, name, "bad-customize", 0);
        if (type == "store-sync") return Sync();
        if (type != "store-op") return Refused(0, name, "bad-type", 0);
        var ctx = 0L;
        if (m.TryGetPropertyValue("ctx", out var context))
        {
            if (context is not JsonValue val) return Refused(0, name, "bad-context", 0);
            if (!val.TryGetValue(out ctx))
            {
                if (!val.TryGetValue<int>(out var small)) return Refused(0, name, "bad-context", 0);
                ctx = small;
            }
        }
        var entry = 0; var piece = 0; var via = "chat";
        try
        {
            switch (name)
            {
                case "buy":
                case "quote":
                {
                    if (m.TryGetPropertyValue("entry", out var product))
                    {
                        if (product is not JsonValue id || !id.TryGetValue(out entry) || entry <= 0)
                            return Refused(ctx, name, "not-for-sale", StoreRules.LogUnavailable);
                    }
                    else if (m["name"] is JsonValue label && label.TryGetValue<string>(out var text) &&
                             runs.StoreCatalogue?.FindByName(text) is { } named) entry = named.ItemId;
                    else return Refused(ctx, name, "not-for-sale", StoreRules.LogUnavailable);
                    if (m.TryGetPropertyValue("piece", out var part) && (part is not JsonValue sub || !sub.TryGetValue(out piece) || piece < 0))
                        return Refused(ctx, name, "bad-piece", StoreRules.LogUnavailable, entry);
                    if (m.TryGetPropertyValue("via", out var origin))
                    {
                        if (origin is not JsonValue channel || !channel.TryGetValue<string>(out var source))
                            return Refused(ctx, name, "bad-via", StoreRules.LogUnavailable, entry, piece);
                        via = source;
                    }
                    var mail = false;
                    if (m.TryGetPropertyValue("mail", out var flag) && (flag is not JsonValue b || !b.TryGetValue(out mail)))
                        return Refused(ctx, name, "bad-mail", StoreRules.LogUnavailable, entry, piece, via);
                    if (name == "quote") return Quote(ctx, entry, piece, via);
                    int? expectedTotal = null;
                    int[]? expectedItems = null;
                    if (m.TryGetPropertyValue("expectedTotal", out var amount))
                    {
                        if (amount is not JsonValue value || !value.TryGetValue<int>(out var price) || price <= 0)
                            return Refused(ctx, name, "bad-quote", StoreRules.LogUnavailable, entry, piece, via);
                        expectedTotal = price;
                    }
                    if (m.TryGetPropertyValue("expectedItems", out var selection))
                    {
                        if (expectedTotal is null || selection is not JsonArray { Count: > 0 } list)
                            return Refused(ctx, name, "bad-quote", StoreRules.LogUnavailable, entry, piece, via);
                        expectedItems = list.Select(x => x is JsonValue v && v.TryGetValue<int>(out var item) ? item : 0).ToArray();
                        if (expectedItems.Any(i => i is <= 0 or >= StoreCatalog.SetIdBase))
                            return Refused(ctx, name, "bad-quote", StoreRules.LogUnavailable, entry, piece, via);
                    }
                    var r = runs.StoreBuy(op("store-buy"), entry, piece, mail, expectedTotal, expectedItems);
                    say(r.Accepted ? $"store: bought {string.Join(",", r.Bought.Select(b => b.ItemId))} for {r.Total} (balance {r.Balance}{(mail ? ", mailed" : "")})"
                                   : $"store: buy {entry}/{piece} refused: {r.Reason}");
                    return Purchase(ctx, name, via, r);
                }
                case "claim":
                    return Purchase(ctx, name, "mail", runs.StoreClaimMail(op("store-claim")));
                case "customize":
                {
                    // The store switch alone never authorizes the experimental salon.
                    if (runs.StoreCatalogue is null || Environment.GetEnvironmentVariable("OF_STORE") != "1" ||
                        Environment.GetEnvironmentVariable("OF_STORE_SALON") != "1")
                        return Refused(ctx, name, "salon-disabled", 0);
                    if (ctx < 0 || m.Any(pair => pair.Key is not ("type" or "op" or "ctx" or "customize")))
                        return Refused(ctx, name, "bad-customize", 0);
                    if (m["customize"] is not JsonArray { Count: 26 } fields) return Refused(ctx, name, "bad-customize", 0);
                    var arr = fields.Select(x => x is JsonValue value && value.TryGetValue<int>(out var n) ? n : -1).ToArray();
                    if (arr.Any(x => x is < 0 or > 255)) return Refused(ctx, name, "bad-customize", 0);
                    var s = runs.StoreSetCustomize(op("store-customize"), arr);
                    return new { type = "store-result", ctx, op = name, accepted = true, reason = (string?)null, state = State(s) };
                }
                default:
                    return Refused(ctx, name, "unknown-op", 0);
            }
        }
        catch (RuleException e)
        {
            say($"store: {name} failed: {e.Code}");
            return Refused(ctx, name, e.Code, 0, entry, piece, via);
        }
    }

    private object Quote(long ctx, int entry, int piece, string via)
    {
        var quote = runs.StoreQuote(op("store-quote"), entry, piece);
        if (!quote.Accepted) return Refused(ctx, "quote", quote.Reason!, quote.LogMessage, entry, piece, via);
        return new
        {
            type = "store-result", ctx, op = "quote", accepted = true, reason = (string?)null, entry, piece, via,
            bought = quote.Products.Select(p => new { item = p.ItemId, qty = 1, price = p.Price, name = p.Name, category = p.Category, onSale = p.OnSale, held = p.Held }).ToArray(),
            total = quote.Total, changed = Array.Empty<object>()
        };
    }

    private static object Refused(long ctx, string name, string why, int log, int entry = 0, int piece = 0, string via = "chat") => new
    {
        type = "store-result", ctx, op = name, accepted = false, reason = why, log, entry, piece, via,
        bought = Array.Empty<object>(), total = 0, balance = -1, mailed = false, changed = Array.Empty<object>()
    };

    private object Purchase(long ctx, string name, string via, StorePurchase r) => new
    {
        type = "store-result", ctx, op = name, accepted = r.Accepted, reason = r.Reason, log = r.LogMessage, entry = r.EntryId, via,
        bought = r.Bought.Select(b => new { item = b.ItemId, qty = b.Quantity, price = b.Price }).ToArray(), total = r.Total, balance = r.Balance,
        mailed = r.Mailed, currency = StoreCatalog.Currency, changed = r.Changed.Select(Slot).ToArray(),
        state = r.Accepted && r.Mailed ? State(runs.StoreView(op("store-view"))) : null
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
