using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

internal static partial class Probe
{
    // NPC eligibility and opening a client menu are checked separately in chapter-coverage/shops.py.
    // The same last visible row must survive the host's indexed purchase and inventory update.
    sealed record Sale(int Shop,int Index,int Item,int Price,int? Gate);
    sealed partial class Session
    {
        public Sale[] ShopOffers(out int placements, out int links, out int maps, out int lines)
        {
            var data=Path.Combine(Root,"data/original-client");
            var loaded=Field<ShopCatalog>(runs,"shopCatalog");
            var shops=new SortedSet<int>();
            placements=links=maps=lines=0;
            // Use the public territory list. The loaded bridge also attaches instance maps.
            foreach(var zone in Served())
            {
                Require(world.Map(zone)!=null,"public shop territory unavailable");
                using var file=JsonDocument.Parse(CanonicalBytes(Path.Combine(data,"npcs",zone+".json")));
                Require(file.RootElement.GetProperty("territory").GetInt32()==zone,"shop map");
                var previous=links;
                foreach(var npc in file.RootElement.GetProperty("npcs").EnumerateArray())
                {
                    var seen=new HashSet<int>();
                    foreach(var h in npc.GetProperty("handlers").EnumerateArray())
                    {
                        if(h.GetProperty("kind").GetString()!="GilShop") continue;
                        int id=h.GetProperty("handlerId").GetInt32();
                        if(loaded.Find(id)==null) continue;
                        Require(seen.Add(id),"duplicate shop handler");
                        shops.Add(id);
                        links++;
                    }
                    if(seen.Count>0) placements++;
                }
                if(links!=previous) maps++;
            }
            using var table=JsonDocument.Parse(CanonicalBytes(Path.Combine(data,"items","shops.json")));
            var offers=new List<Sale>();
            foreach(var row in table.RootElement.GetProperty("shops").EnumerateArray())
            {
                var id=row.GetProperty("shop").GetInt32();
                if(!shops.Remove(id)) continue;
                var stock=loaded.Find(id)!;
                int n=0;
                foreach(var raw in row.GetProperty("items").EnumerateArray())
                {
                    var line=stock.Items[n++];
                    Require(line.Item==raw.GetProperty("item").GetInt32() && line.Price>0 &&
                        line.Price==raw.GetProperty("price").GetInt32(),"loaded stock differs from menu");
                }
                Require(n>0 && n==stock.Items.Count,"stock size");
                var last=stock.Items[^1];
                offers.Add(new Sale(id,n-1,last.Item,last.Price,stock.QuestGate));
                lines+=n;
            }
            Require(offers.Count>0 && shops.Count==0,"shop identity");
            return offers.ToArray();
        }

        JsonObject Buy(Sale s,int item)
        {
            long ctx=++serial;
            var reply=Act(new JsonObject { ["type"]="shop-op", ["op"]="buy", ["ctx"]=ctx, ["via"]="yield",
                ["shopId"]=s.Shop, ["index"]=s.Index, ["item"]=item, ["qty"]=1 })
                .Single(m=>(string?)m["type"]=="shop-result");
            Require((long?)reply["ctx"]==ctx && (int?)reply["shopId"]==s.Shop &&
                (string?)reply["op"]=="buy",$"unmatched shop receipt {reply["ctx"]}/{reply["shopId"]}/{reply["op"]}/{reply["reason"]}");
            return reply;
        }

        public void ShopBasket(Row sample,int basket,Sale[] lines)
        {
            Fresh(sample,"-s"+basket);
            var gates=lines.Where(s=>s.Gate!=null).Select(s=>s.Gate!.Value).Distinct().ToArray();
            if(gates.Length>0) runs.QuestGrant(Operation(),gates);
            // One synthetic funding operation per disposable shopper. Never a real duty result.
            long budget=lines.Sum(s=>(long)s.Price);
            runs.AwardDutyClear(Operation(),4,budget,0);
            var before=Read();
            Require(before.Gil>=budget && gates.All(id=>before.ClientQuests!.Completed.Contains(id)),
                "shop fixture prerequisites");
            var stale=Buy(lines[0],int.MaxValue);
            Require((bool?)stale["accepted"]==false && (string?)stale["reason"]=="item-mismatch" &&
                Ledger(Read())==Ledger(before),"stale menu debited funds");
            foreach(var line in lines)
            {
                int was=before.ClientInventory!.Count(line.Item);
                var receipt=Buy(line,line.Item);
                var after=Read();
                Require((bool?)receipt["accepted"]==true && (int?)receipt["item"]==line.Item &&
                    (int?)receipt["qty"]==1 && (long?)receipt["total"]==line.Price &&
                    (long?)receipt["gil"]==after.Gil && before.Gil-after.Gil==line.Price &&
                    after.ClientInventory!.Count(line.Item)==was+1,
                    $"shop {line.Shop} index {line.Index} {receipt["reason"]} item={receipt["item"]} x{receipt["qty"]} total={receipt["total"]} gil={receipt["gil"]} saved={before.Gil}->{after.Gil} qty={was}->{after.ClientInventory?.Count(line.Item)}");
                before=after;
            }
            // Career owns the persisted balance. ClientInventory.Gil is JSON-ignored work space.
            var snapshot=runs.GetInventorySnapshot(Operation());
            Require(snapshot.Gil==before.Gil && lines.Select(x=>x.Item).Distinct().All(id=>
                snapshot.Slots.Where(x=>x.ItemId==id).Sum(x=>x.Quantity)==before.ClientInventory!.Count(id)),
                "inventory sync differs from purchased ledger");
        }
    }

    static int CheckShops(string stage,Row[] catalog)
    {
        using var s=new Session();
        var offers=s.ShopOffers(out var positions,out var links,out var maps,out var checkedLines);
        int baskets=0;
        foreach(var group in offers.Chunk(32))
            s.ShopBasket(catalog[0],++baskets,group);
        CheckModules(stage);
        var total=offers.Sum(o=>(long)o.Price);
        WriteNew("shops.json",new {stage,release,modules,profileHash,synthetic=true,liveClient=false,
            menuSelection="last",maps,positions,links,checkedLines,baskets,staleRejected=baskets,total,offers});
        Progress.WriteLine($"SHOPS {release} maps={maps} positions={positions} links={links} lines={checkedLines} paid={offers.Length} gil={total} staleRejected={baskets}");
        return 0;
    }
}
