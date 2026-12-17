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

    // Shop purchases are TC inventory rows. Project ordinary ARR weapons into the
    // combat catalogue before building field equipment, without granting ownership.
    public int RegisterWeapons(ItemCatalog items, SkillCatalog skills)
    {
        var known=skills.NativeItems.Select(i=>i.SourceItemId).ToHashSet();
        int count=0;
        foreach(var id in shops.Values.SelectMany(s=>s.Items).Where(i=>i.Price>0).Select(i=>i.Item).Distinct().Order())
        {
            if(known.Contains(id) || items.Find(id) is not {} row || row.LevelEquip is <1 or >50 ||
                !row.Slots.SequenceEqual(new[]{0}) || row.Blocked.Any(slot=>slot!=1) ||
                row.MainModel==0 || Math.Max(row.Phys,row.Mag)<=0) continue;
            var jobs=skills.Jobs.Select(j=>j.Id).Where(j=>items.UsableBy(row,j)).Distinct().Order(StringComparer.Ordinal).ToArray();
            if(jobs.Length==0) continue;
            int vitality=row.Params.Where(p=>p.Param==3).Sum(p=>p.Value);
            skills.NativeItems.Add(new NativeItem("item."+id,id,row.Name,"weapon",row.LevelEquip,row.ItemLevel,row.IconId,
                jobs,Math.Min(600,vitality*3),Math.Max(row.Phys,row.Mag),false,row.MainModel.ToString(),row.SubModel.ToString(),
                0,false,row.TwoHanded?["offhand"]:[],(row.DefPhys+row.DefMag)/2,row.DefPhys,row.DefMag));
            count++;
        }
        return count;
    }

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
