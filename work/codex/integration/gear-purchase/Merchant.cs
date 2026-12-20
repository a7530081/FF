using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

internal sealed partial class PurchaseCheck
{
    sealed record Buy(int Shop, int Index, int Item, int Price);
    sealed record Plan(Buy[] Buys, Dictionary<int,int> Gear, int Cost, int ItemLevel, Dictionary<int,int> Total);

    Vector3 ValidateMerchant()
    {
        using var npcs = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/npcs/138.json")));
        var npc = npcs.RootElement.GetProperty("npcs").EnumerateArray().Single(x=>x.GetProperty("enpcBaseId").GetInt32()==1005180);
        Need(npc.GetProperty("instanceId").GetInt32()==4255857 && npc.GetProperty("spawn").GetProperty("policy").GetString()=="standing", "vendor identity");
        using var table = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/items/shops.json")));
        foreach (var shop in new[]{262343,262344})
        {
            var row = table.RootElement.GetProperty("shops").EnumerateArray().Single(x=>x.GetProperty("shop").GetInt32()==shop);
            var seller = row.GetProperty("sellers").EnumerateArray().Single(x=>x.GetProperty("enpcBase").GetInt32()==1005180);
            Need(row.GetProperty("questGate").ValueKind==JsonValueKind.Null && row.GetProperty("festival").ValueKind==JsonValueKind.Null &&
                 seller.GetProperty("path").GetString()=="ENpcData->GilShop" &&
                 seller.GetProperty("territories").EnumerateArray().Any(x=>x.GetProperty("id").GetInt32()==138) &&
                 npc.GetProperty("handlers").EnumerateArray().Any(x=>x.GetProperty("kind").GetString()=="GilShop" &&
                     x.GetProperty("handlerId").GetInt32()==shop && x.GetProperty("shopId").GetInt32()==shop), "merchant "+shop);
        }
        var p = npc.GetProperty("position").EnumerateArray().Select(x=>x.GetSingle()).ToArray();
        var at = new Vector3(p[0],p[1],p[2]);
        var geometry = maps.FieldMaps[138].Collision;
        for (int k=0;k<32;k++)
        {
            var angle=k*MathF.Tau/32;
            var v=at+new Vector3(MathF.Sin(angle),0,MathF.Cos(angle))*1.5f;
            var eye=1.4f*Vector3.UnitY;
            if (FieldTerritory.Stand(geometry,v) is {} stand && Vector3.Distance(stand,at)<2 &&
                geometry.World.HasLineOfSight(stand+eye,at+eye)) return stand;
        }
        throw new InvalidDataException("no verified floor near vendor");
    }

    Plan ShoppingList(string job, InventorySnapshot bag, Career c)
    {
        bool Legal(ItemRow row) => row.IsEquipment && row.LevelEquip<=bag.Level && items.UsableBy(row,job)
            && items.CanWear(row,c.Appearance.RaceId,c.Appearance.Gender);
        var worn = new Dictionary<int,int>();
        var bought = new List<Buy>();
        var owned = bag.Slots.Where(x=>InvContainers.Movable(x.Container) && x.Quantity>0).ToList();
        var total = owned.GroupBy(x=>x.ItemId).ToDictionary(g=>g.Key,g=>g.Sum(x=>x.Quantity));
        void Add(int shopId,int slot,int item)
        {
            var shop=shops.Find(shopId)!;
            var row=items.Find(item)!;
            var receipt=shop.Items.Select((line,index)=>(line,index)).Single(y=>y.line.Item==item);
            Need(receipt.line.Price>0 && receipt.line.Sub==receipt.index && shop.QuestGate==null &&
                Legal(row) && row.Slots.Contains(slot) && row.Blocked.All(x=>slot==0 && x==1) &&
                !total.ContainsKey(item), job+" legal unowned purchase "+item);
            bought.Add(new Buy(shopId,receipt.index,item,receipt.line.Price));
            total.Add(item,1);
            worn.Add(slot,item);
        }
        var weapon=job switch {
            "GLA"=>1659,"MRD"=>1796,"PGL"=>1728,"LNC"=>1867,"ARC"=>1937,
            "THM"=>2130,"CNJ"=>2039,"ACN"=>2185,_=>throw new InvalidDataException(job)
        };
        Add(262343,0,weapon);
        if (job=="GLA") Add(262343,1,2279);
        int[] armour=job switch {
            "GLA" or "MRD" or "LNC"=>[2830,3183,3651,3427,3886],
            "PGL" or "ARC"=>[2825,3172,3651,3427,3883],
            _=>[2835,3178,3656,3429,3881]
        };
        foreach (var (slot,item) in new[]{2,3,4,6,7}.Zip(armour)) Add(262344,slot,item);
        foreach (var slot in new[]{8,9,10,11,12})
        {
            var next=owned.Where(x=>x.Container!=InvContainers.Equipped && x.Quantity==1 && rewardGear.Contains(x.ItemId))
                .Select(x=>(x,row:items.Find(x.ItemId)!)).Where(t=>Legal(t.row) && t.row.Slots.Contains(slot))
                .OrderByDescending(t=>t.row.ItemLevel).ThenBy(t=>t.x.ItemId).First();
            worn.Add(slot,next.x.ItemId);
            owned.Remove(next.x);
        }
        int ilvl=worn.Values.Select(x=>items.Find(x)!).Sum(x=>x.ItemLevel*(x.TwoHanded?2:1))/12;
        var cost=bought.Sum(x=>x.Price);
        Need(cost<=bag.Gil && ilvl is >=70 and <=72 && total[31337]==1 && total[31691]==1 && total[31696]==1,job+" price and equipment");
        return new Plan(bought.ToArray(),worn,cost,ilvl,total);
    }

    static void VerifyInventory(InventorySnapshot bag,Plan plan)
    {
        var gear=bag.Slots.Where(x=>x.Container==InvContainers.Equipped && x.Quantity>0).ToDictionary(x=>x.Slot,x=>x.ItemId);
        var total=bag.Slots.Where(x=>InvContainers.Movable(x.Container) && x.Quantity>0)
            .GroupBy(x=>x.ItemId).ToDictionary(g=>g.Key,g=>g.Sum(x=>x.Quantity));
        Need(gear.OrderBy(x=>x.Key).SequenceEqual(plan.Gear.OrderBy(x=>x.Key)) &&
             total.OrderBy(x=>x.Key).SequenceEqual(plan.Total.OrderBy(x=>x.Key)) &&
             bag.ItemLevel==plan.ItemLevel && bag.Gil==87049-plan.Cost, bag.Job+" persisted inventory, equipped items and balance");
    }

    sealed record PurchaseProof(JsonObject Inventory,int StartingHp,int EquippedHp,int EffectiveLevel);

    PurchaseProof Purchase(string job, string dir, Plan plan)
    {
        using var bridge=new Bridge(new Args(root,dir,0,138,false,0,false,"Gear Test",false){ExplicitTerritory=true});
        bridge.Load();
        bridge.Drain();
        Need(bridge.CharacterId==Actor,job+" selected synthetic actor");
        long context=0;
        int lastStatsHp=0, effectiveLevel=0;
        JsonObject Send(JsonObject request, string kind)
        {
            bool transaction=kind is "inv-result" or "shop-result";
            if (transaction) request["ctx"]=++context;
            bridge.Handle(request);
            var messages=bridge.Drain().Select(line=>JsonNode.Parse(line)!.AsObject()).ToArray();
            foreach (var stats in messages.Where(x=>(string?)x["type"]=="stats"))
            {
                Need((string?)stats["jobId"]==job,job+" stats for selected job");
                effectiveLevel=(int)stats["level"]!;
                lastStatsHp=(int)stats["values"]!["HP"]!;
            }
            var result=messages.Single(x=>(string?)x["type"]==kind);
            if (transaction)
            {
                Need((long?)result["ctx"]==context, job+" request id "+context);
                Record("merchant",request,result);
            }
            return result;
        }
        var entered=Send(new JsonObject{["type"]="hello"},"entered");
        Need((int?)entered["territory"]==138 && (string?)entered["jobId"]==job && (int?)entered["level"]==51,job+" in 138");
        // An injected test position, not evidence of the travel route, client targeting or UI.
        bridge.Handle(new JsonObject{["type"]="pos",["x"]=(double)vendor.X,["y"]=(double)vendor.Y,["z"]=(double)vendor.Z});
        bridge.Drain();
        Need(bridge.StudyPlayerFeet() is {} actual && Vector3.Distance(actual,vendor)<.3f,job+" at merchant");
        JsonObject Sync() => Send(new JsonObject{["type"]="inv-sync"},"inv");
        static IEnumerable<JsonNode> Pieces(JsonObject bag) => bag["slots"]!.AsArray().OfType<JsonNode>()
            .Where(x=>(int)x["qty"]!>0 && InvContainers.Movable((int)x["c"]!));
        static int Count(JsonObject bag,int item) => Pieces(bag).Where(x=>(int)x["item"]! == item).Sum(x=>(int)x["qty"]!);
        var current=Sync();
        Need((int?)current["itemLevel"]==1 && (long?)current["gil"]==87049 && (string?)current["job"]==job,job+" fresh kit");
        int startingHp=(int)entered["hpMax"]!;
        Need(startingHp>0 && startingHp==lastStatsHp && effectiveLevel>0, job+" initial host HP");
        var first=plan.Buys[0];
        var refused=Send(new JsonObject {["type"]="shop-op",["op"]="buy",["shopId"]=first.Shop,["index"]=first.Index,["item"]=first.Item,["qty"]=0},"shop-result");
        Need((bool?)refused["accepted"]==false && (string?)refused["reason"]=="bad-quantity" &&
            JsonNode.DeepEquals(current,Sync()), job+" rejected purchase must not credit an item or debit Gil");
        var mismatch=Send(new JsonObject {["type"]="shop-op",["op"]="buy",["shopId"]=first.Shop,
            ["index"]=first.Index,["item"]=plan.Buys.First(b=>b.Item!=first.Item).Item,["qty"]=1},"shop-result");
        Need((bool?)mismatch["accepted"]==false && (string?)mismatch["reason"]=="item-mismatch" &&
             mismatch["changed"]!.AsArray().Count==0 && JsonNode.DeepEquals(current,Sync()),
             job+" mismatched displayed item must not purchase another row");
        long balance=87049;
        foreach (var line in plan.Buys)
        {
            Need(Count(current,line.Item)==0,job+" no duplicate purchase "+line.Item);
            var reply=Send(new JsonObject {["type"]="shop-op",["op"]="buy",["shopId"]=line.Shop,["index"]=line.Index,["item"]=line.Item,["qty"]=1},"shop-result");
            balance-=line.Price;
            Need((bool?)reply["accepted"]==true && (int?)reply["item"]==line.Item && (int?)reply["qty"]==1 &&
                 (long?)reply["total"]==line.Price && (long?)reply["gil"]==balance, job+" purchase "+line.Item+" "+reply["reason"]);
            current=Sync();
            Need(Count(current,line.Item)==1 && (long?)current["gil"]==balance && (int?)current["itemLevel"]==1,
                job+" purchase did not auto-equip "+line.Item);
        }
        foreach (var (slot,item) in plan.Gear)
        {
            var source=Pieces(current).First(x=>(int)x["item"]! == item && (int)x["c"]! != InvContainers.Equipped);
            var dest=Pieces(current).SingleOrDefault(x=>(int)x["c"]! == InvContainers.Equipped && (int)x["s"]! == slot);
            int old=(int?)dest?["item"]??0;
            if (slot==2)
            {
                var stale=Send(new JsonObject{["type"]="inv-op",["op"]="move",["srcC"]=(int)source["c"]!,
                    ["srcS"]=(int)source["s"]!,["srcItem"]=plan.Gear[3],["dstC"]=InvContainers.Equipped,
                    ["dstS"]=slot,["dstItem"]=old},"inv-result");
                Need((bool?)stale["accepted"]==false && (string?)stale["reason"]=="stale-source" &&
                    stale["changed"]!.AsArray().Count==0 && stale["truth"]!.AsArray().Count>0 &&
                    JsonNode.DeepEquals(current,Sync()),job+" stale inventory operation left no changes");
            }
            var reply=Send(new JsonObject{["type"]="inv-op",["op"]=old==0?"move":"exchange",
                ["srcC"]=(int)source["c"]!,["srcS"]=(int)source["s"]!,["srcItem"]=item,
                ["dstC"]=InvContainers.Equipped,["dstS"]=slot,["dstItem"]=old},"inv-result");
            Need((bool?)reply["accepted"]==true && (bool?)reply["equippedChanged"]==true &&
                (long?)reply["gil"]==balance && (string?)reply["job"]==job,job+" equip "+slot+"/"+item+" "+reply["reason"]);
            current=Sync();
            Need(Pieces(current).Any(x=>(int)x["c"]! == InvContainers.Equipped && (int)x["s"]! == slot &&
                (int)x["item"]! == item) && (int?)current["itemLevel"]==(int?)reply["itemLevel"],job+" equipped sync "+slot);
        }
        Need((long?)current["gil"]==balance && (int?)current["itemLevel"]==plan.ItemLevel,job+" final purchase total");
        Need(lastStatsHp>startingHp && bridge.StudySnapshot()!.Actors.Single(x=>x.Id==Actor).MaxHealth==lastStatsHp,
            job+" actual field max HP changed");
        return new PurchaseProof(current, startingHp, lastStatsHp, effectiveLevel);
    }

    static void ReloadBridge(string project,string job,string dir,PurchaseProof proof)
    {
        using var bridge=new Bridge(new Args(project,dir,0,138,false,0,false,"Gear Test",false){ExplicitTerritory=true});
        bridge.Load();
        Need(bridge.CharacterId==Actor,job+" selected previously equipped actor");
        bridge.Drain();
        bridge.Handle(new JsonObject{["type"]="hello"});
        bridge.Handle(new JsonObject{["type"]="inv-sync"});
        var messages=bridge.Drain().Select(line=>JsonNode.Parse(line)!.AsObject()).ToArray();
        JsonObject Find(string kind) => messages.Single(x=>(string?)x["type"]==kind);
        var entry=Find("entered");
        Need((int?)entry["territory"]==138 && (string?)entry["jobId"]==job && (int?)entry["level"]==51 &&
            (int?)entry["hpMax"]==proof.EquippedHp && (int?)Find("stats")["level"]==proof.EffectiveLevel &&
            bridge.StudySnapshot()!.Actors.Single(x=>x.Id==Actor).MaxHealth==proof.EquippedHp,job+" equipped HP after host restart");
        Need(JsonNode.DeepEquals(proof.Inventory,Find("inv")), job+" full inventory after host restart");
    }
}
