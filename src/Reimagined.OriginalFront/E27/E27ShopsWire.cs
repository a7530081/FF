using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>
/// E27 lane wire-shops (work/e27/lanes/wire-shops/STATUS.md): host entry point for the shops system pack (work/codex/systems/shops,
/// work/e26/plan/systems-wiring.md section 3). The pack's only rule is "a buy-back names a known gil shop"; ShopBuy and ShopSell already refuse
/// an unknown shop (RunService.Quests.cs ShopBuy/ShopSell "unknown-shop"), ShopBuyback does not look at the shop id.
///
/// Switch OF_SHOP_BUYBACK_VALIDATE (host-owned environment variable, read at call time, only the exact value "1" enables; the name is the one
/// proposed in systems-wiring.md and used by lane sys-shops). Off or unattached: <see cref="Guard"/> returns null and the message goes to
/// QuestHost unchanged. On: a buy-back whose shop id is not in shops.json is answered here with the same shop-result shape as QuestHost
/// (accepted false, reason "unknown-shop" / "shops-unavailable", the character's gil and the current buy-back list); every other shop-op,
/// and a buy-back naming a known shop, falls through to QuestHost.
///
/// Uses only public RunService / ShopCatalog members (no Runs change). The catalog is a second read-only load of the same two files that
/// Program.cs passes to AttachQuests. Engineering only: nothing here ran in the original client.
/// </summary>
public sealed class E27ShopsWire
{
    public const string Switch = "OF_SHOP_BUYBACK_VALIDATE";
    public static bool Enabled => Environment.GetEnvironmentVariable(Switch) == "1";

    private readonly RunService runs;
    private readonly ShopCatalog? catalog;
    private readonly Func<string, Operation> op;
    private readonly Action<string> say;

    public E27ShopsWire(RunService runs, ShopCatalog? catalog, Func<string, Operation> op, Action<string> say)
    {
        this.runs = runs; this.catalog = catalog; this.op = op; this.say = say;
    }

    /// <summary>The Program.cs hook: null while the switch is off (nothing is loaded); otherwise the wire with its own read-only catalog copy.
    /// A catalog that cannot be read gives a wire that answers "shops-unavailable" for every buy-back (the client is never left waiting).</summary>
    public static E27ShopsWire? Attach(string project, RunService runs, Func<string, Operation> op, Action<string> say)
    {
        if (!Enabled) return null;
        ShopCatalog? cat = null;
        try { cat = ShopCatalog.Load(Path.Combine(project, "data/original-client/items/shops.json"), Path.Combine(project, "data/original-client/items/items.json")); }
        catch (Exception e) { say("e27-shops: shops.json not readable (" + e.GetType().Name + "): buy-back answers shops-unavailable"); }
        say($"e27-shops: buy-back shop check on ({Switch}=1), {cat?.Count ?? 0} shops");
        return new E27ShopsWire(runs, cat, op, say);
    }

    /// <summary>Returns the shop-result refusal for a buy-back naming an unknown shop, or null (the message goes on to QuestHost).</summary>
    public object? Guard(JsonObject m)
    {
        if (!Enabled) return null;
        if ((string?)m["type"] != "shop-op" || (string?)m["op"] != "buyback") return null;
        long ctx; int shopId, index;
        try { ctx = (long?)m["ctx"] ?? 0; shopId = (int?)m["shopId"] ?? 0; index = (int?)m["index"] ?? 0; }
        catch (Exception) { return null; }     // a bad field type: QuestHost answers it with its own failure shape
        var reason = catalog is null ? "shops-unavailable" : catalog.Find(shopId) is null ? "unknown-shop" : null;
        if (reason is null) return null;
        var o = op("shop-buyback-validated");
        long gil = 0;
        object[] bb = [];
        try
        {
            gil = runs.GetCharacter(o.OwnerId, o.CharacterId).Career.Gil;
            bb = runs.Buyback(o.CharacterId).Select(b => (object)new { shopId = b.ShopId, item = b.Item, qty = b.Qty, price = b.UnitPrice, hq = b.Hq, cond = b.Condition }).ToArray();
        }
        catch (RuleException e) { say("e27-shops: character not readable for the refusal: " + e.Code); }
        say($"shops: buyback refused: {reason} (e27-shops, shop {shopId}, index {index})");
        return new { type = "shop-result", ctx, op = "buyback", accepted = false, reason, shopId, item = 0, qty = 0, total = 0L, changed = Array.Empty<object>(), gil, buyback = bb };
    }
}
