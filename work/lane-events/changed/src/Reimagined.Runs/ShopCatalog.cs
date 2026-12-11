using System.Text.Json;

namespace Reimagined.Runs;

public sealed record ShopLine(int Sub, int Item, int Price);
public sealed record ShopDef(int Id, int? QuestGate, IReadOnlyList<ShopLine> Items);

/// <summary>GilShop rows (data/original-client/items/shops.json: GilShopItem lists with the buy price) plus the per-unit sell price of items.json (client-sheet).</summary>
public sealed class ShopCatalog
{
    private readonly Dictionary<int, ShopDef> shops;
    private readonly Dictionary<int, int> sell;
    public ShopCatalog(IEnumerable<ShopDef> defs, Dictionary<int, int> sellPrices) { shops = defs.ToDictionary(s => s.Id); sell = sellPrices; }
    public ShopDef? Find(int id) => shops.GetValueOrDefault(id);
    public int? SellPrice(int item) => sell.TryGetValue(item, out var p) ? p : null;
    public int Count => shops.Count;

    public static ShopCatalog Load(string shopsJson, string itemsJson)
    {
        var defs = new List<ShopDef>();
        using (var doc = JsonDocument.Parse(File.ReadAllBytes(shopsJson)))
            foreach (var s in doc.RootElement.GetProperty("shops").EnumerateArray())
            {
                var lines = s.GetProperty("items").EnumerateArray().Select(i => new ShopLine(i.GetProperty("sub").GetInt32(), i.GetProperty("item").GetInt32(), i.TryGetProperty("price", out var pr) && pr.ValueKind == JsonValueKind.Number ? pr.GetInt32() : -1)).ToList();
                if (lines.Count == 0) continue;
                defs.Add(new ShopDef(s.GetProperty("shop").GetInt32(), s.TryGetProperty("questGate", out var g) && g.ValueKind == JsonValueKind.Number ? g.GetInt32() : null, lines));
            }
        var prices = new Dictionary<int, int>();
        using (var doc = JsonDocument.Parse(File.ReadAllBytes(itemsJson)))
            foreach (var r in doc.RootElement.GetProperty("rows").EnumerateArray())
                if (r.TryGetProperty("sell", out var p) && p.ValueKind == JsonValueKind.Number) prices[r.GetProperty("id").GetInt32()] = p.GetInt32();
        return new ShopCatalog(defs, prices);
    }
}
