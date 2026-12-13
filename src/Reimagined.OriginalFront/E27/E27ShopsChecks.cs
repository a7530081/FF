using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>
/// E27 lane wire-shops offline replay of the host entry point (<see cref="E27ShopsWire"/>) followed by the QuestHost, the same order
/// the Program.cs hook gives. The front messages are the ones work/original-client-run/e27_shops_replay_test.py gets out of EventFlow from
/// encoded client packets (docs/original-client-event-packets.md 6b): sell [2, container, slot] on 486 (MEASURED E19), buy-back [3, index] on
/// 710 (REFERENCE Kawari). The stale shop id case cannot come out of the front (its window only opens for a shop in shops.json) and is a
/// SYNTHETIC host message. Sets and restores its own switch; saves go to a temp directory; project data is read only.
/// Engineering check only, nothing here ran in the original client.
/// </summary>
public static class E27ShopsChecks
{
    /// <summary>GilShop 262151 (0x40007) "購買道具", seller 麥森塔 (shops.json; the first shop with items and a seller, as in test_event_flow a_shop).</summary>
    public const int Shop = 262151;
    /// <summary>GilShop 263244: a row of shops.json with no items, so neither ShopCatalog nor the front's load_shops keeps it.</summary>
    public const int EmptyShop = 263244;

    public static void Run(string project, Action<bool, string> check)
    {
        var before = Environment.GetEnvironmentVariable(E27ShopsWire.Switch);
        var tmp = Path.Combine(Path.GetTempPath(), "e27-shops-checks-" + Guid.NewGuid().ToString("N"));
        try
        {
            Directory.CreateDirectory(tmp);
            Body(project, tmp, check);
        }
        catch (Exception e) { check(false, "e27-shops checks threw " + e.GetType().Name + ": " + e.Message); }
        finally
        {
            Environment.SetEnvironmentVariable(E27ShopsWire.Switch, before);
            try { Directory.Delete(tmp, true); } catch (Exception) { }
        }
    }

    private static void Body(string project, string tmp, Action<bool, string> check)
    {
        var itemsJson = Path.Combine(project, "data/original-client/items/items.json");
        var items = ItemCatalog.Load(itemsJson);
        var starters = StarterData.Load(project);
        var quests = QuestCatalog.Load(Path.Combine(project, "data/original-client/quests/playable.json"));
        var shops = ShopCatalog.Load(Path.Combine(project, "data/original-client/items/shops.json"), itemsJson);
        var seq = 0;
        Operation Op(string what) => new($"e27sh-{what}-{++seq}", "owner", "character");
        var log = new List<string>();
        RunService Fresh(string tag, bool withShops = true)
        {
            var d = Path.Combine(tmp, tag); Directory.CreateDirectory(d);
            var s = new RunService(JobData.LoadManifest(Path.Combine(project, "data/jobs")), Path.Combine(d, "careers.json"));
            s.AttachItems(items, starters);
            if (withShops) s.AttachQuests(quests, shops); else s.AttachQuests(quests);
            s.CreateCharacter(Op("create"), "THM");
            return s;
        }
        JsonObject Msg(string json) => JsonNode.Parse(json)!.AsObject();
        JsonObject? Ans(object? o) => o is null ? null : JsonSerializer.SerializeToNode(o)!.AsObject();
        // the Program.cs order: hook first, QuestHost when the hook passes
        JsonObject? Route(E27ShopsWire? w, QuestHost q, JsonObject m) => Ans(w?.Guard(m)) ?? Ans(q.Handle(m));
        // one sold stack in the session buy-back list (sell goes through QuestHost as the front sends it)
        (RunService s, QuestHost q, long gilAfterSell, int unit, int qty) Sold(string tag)
        {
            var s = Fresh(tag);
            var q = new QuestHost(s, Op, log.Add);
            var it = items.Rows.Values.First(r => !r.IsEquipment && r.Stack >= 3 && !r.Untradable && r.Id > 100 && shops.SellPrice(r.Id) is > 0);
            if (!s.GrantItem(Op("grant"), it.Id, 3).Result.Accepted) throw new Exception("grant refused");
            var slot = s.GetInventorySnapshot(Op("inv")).Slots.First(x => x.ItemId == it.Id && InvContainers.IsBag(x.Container));
            var sell = Route(null, q, Msg($$"""{"type":"shop-op","op":"sell","shopId":{{Shop}},"container":{{slot.Container}},"slot":{{slot.Slot}},"qty":0,"via":"return","ctx":1}"""));
            if (sell is null || (bool?)sell["accepted"] != true) throw new Exception("sell refused: " + sell?.ToJsonString());
            return (s, q, (long)sell["gil"]!, shops.SellPrice(it.Id)!.Value, slot.Quantity);
        }

        // 1. switch
        foreach (var (v, want) in new (string?, bool)[] { (null, false), ("", false), ("0", false), ("true", false), (" 1", false), ("1", true) })
        {
            Environment.SetEnvironmentVariable(E27ShopsWire.Switch, v);
            check(E27ShopsWire.Enabled == want, $"e27-shops switch {E27ShopsWire.Switch}={(v is null ? "unset" : "'" + v + "'")} is {(want ? "on" : "off")}");
        }

        // 2. off: Attach loads nothing, an existing wire passes everything (legacy buy-back ignores the shop id)
        Environment.SetEnvironmentVariable(E27ShopsWire.Switch, null);
        {
            var (s, q, gil, unit, qty) = Sold("off");
            check(E27ShopsWire.Attach(project, s, Op, log.Add) is null, "e27-shops off: Attach returns null (the Program.cs hook leaves the field null)");
            var w = new E27ShopsWire(s, shops, Op, log.Add);
            var stale = Msg($$"""{"type":"shop-op","op":"buyback","shopId":{{EmptyShop}},"index":0,"via":"return","ctx":2}""");
            check(w.Guard(stale) is null, "e27-shops off: Guard passes a stale-shop buy-back to QuestHost");
            stale["validateShop"] = true;
            var r = Route(w, q, stale);
            check(r is not null && (bool?)r["accepted"] == true && (long)r["gil"]! == gil - unit * (long)qty,
                "e27-shops off: legacy behaviour kept, the stale-shop buy-back completes through QuestHost: " + r?.ToJsonString());
        }

        // 3. on: replay
        Environment.SetEnvironmentVariable(E27ShopsWire.Switch, "1");
        {
            var (s, q, gil, unit, qty) = Sold("on");
            var w = E27ShopsWire.Attach(project, s, Op, log.Add);
            check(w is not null, "e27-shops on: Attach gives a wire");
            // SYNTHETIC host message (unreachable from the front, see the class summary)
            var stale = Route(w, q, Msg($$"""{"type":"shop-op","op":"buyback","shopId":{{EmptyShop}},"index":0,"via":"return","ctx":7}"""));
            check(stale is not null && (string?)stale["type"] == "shop-result" && (bool?)stale["accepted"] == false && (string?)stale["reason"] == "unknown-shop"
                  && (long?)stale["ctx"] == 7 && (int?)stale["shopId"] == EmptyShop && (long)stale["gil"]! == gil && stale["buyback"]!.AsArray().Count == 1,
                "e27-shops on: stale-shop buy-back refused unknown-shop with the real gil and the unchanged buy-back list: " + stale?.ToJsonString());
            check(s.Buyback("character").Count == 1 && s.GetCharacter("owner", "character").Career.Gil == gil, "e27-shops on: the refusal leaves gil and the list untouched");
            var direct = Ans(q.Handle(Msg("""{"type":"shop-op","op":"buyback","shopId":-1,"index":0,"validateShop":false,"ctx":81}""")));
            check((string?)direct?["reason"] == "unknown-shop" && s.Buyback("character").Count == 1, "e27-shops: direct host ignores client override");
            var neg = Route(w, q, Msg("""{"type":"shop-op","op":"buyback","shopId":-1,"index":0,"ctx":8}"""));
            check((string?)neg?["reason"] == "unknown-shop", "e27-shops on: shop id -1 refused unknown-shop");
            // the refusal has QuestHost's shop-result keys
            var qkeys = q.Handle(Msg($$"""{"type":"shop-op","op":"buyback","shopId":{{Shop}},"index":9,"ctx":9}"""));
            var qk = Ans(qkeys)!.Select(p => p.Key).OrderBy(k => k, StringComparer.Ordinal).ToArray();
            var wk = stale!.Select(p => p.Key).OrderBy(k => k, StringComparer.Ordinal).ToArray();
            check(qk.SequenceEqual(wk), $"e27-shops on: refusal keys equal QuestHost shop-result keys ({string.Join(",", wk)} vs {string.Join(",", qk)})");
            check((string?)Ans(qkeys)!["reason"] == "bad-index" && w!.Guard(Msg($$"""{"type":"shop-op","op":"buyback","shopId":{{Shop}},"index":9,"ctx":9}""")) is null,
                "e27-shops on: a known shop with a bad index passes the wire and QuestHost still says bad-index");
            // front literal [3, 0] on 710 for the open window's shop: passes the wire, QuestHost buys back
            var ok = Route(w, q, Msg($$"""{"type":"shop-op","op":"buyback","shopId":{{Shop}},"index":0,"via":"return","ctx":10}"""));
            check(ok is not null && (bool?)ok["accepted"] == true && (long)ok["gil"]! == gil - unit * (long)qty && ok["buyback"]!.AsArray().Count == 0,
                "e27-shops on: the front's buy-back for its open shop completes through QuestHost: " + ok?.ToJsonString());
            // buy and sell never stop at the wire (QuestHost has its own unknown-shop for them)
            var buy = Msg($$"""{"type":"shop-op","op":"buy","shopId":{{EmptyShop}},"index":0,"item":1,"qty":1,"via":"yield","ctx":11}""");
            check(w!.Guard(buy) is null && (string?)Ans(q.Handle(buy))!["reason"] == "unknown-shop", "e27-shops on: buy passes the wire, QuestHost refuses its unknown shop");
            check(w.Guard(Msg("""{"type":"quest-op","op":"buyback","shopId":-1,"ctx":12}""")) is null, "e27-shops on: other message types pass");
            check(w.Guard(Msg("""{"type":"shop-op","op":"buyback","shopId":"x","ctx":13}""")) is null, "e27-shops on: a bad field type passes to QuestHost's failure answer");
        }
        // 4. on without a catalog: shops-unavailable
        {
            var s = Fresh("nocat", withShops: false);
            var w = new E27ShopsWire(s, null, Op, log.Add);
            var r = Ans(w.Guard(Msg($$"""{"type":"shop-op","op":"buyback","shopId":{{Shop}},"index":0,"ctx":14}""")));
            check((string?)r?["reason"] == "shops-unavailable" && (bool?)r?["accepted"] == false, "e27-shops on: no catalog answers shops-unavailable: " + r?.ToJsonString());
            check(E27ShopsWire.Attach(Path.Combine(tmp, "no-project"), s, Op, log.Add) is { } broken
                  && (string?)Ans(broken.Guard(Msg($$"""{"type":"shop-op","op":"buyback","shopId":{{Shop}},"index":0,"ctx":15}""")))?["reason"] == "shops-unavailable",
                "e27-shops on: an unreadable shops.json gives a wire that answers shops-unavailable");
        }
    }
}
