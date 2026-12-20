using System.Numerics;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

internal static class ThunderRelay
{
    const string Owner="test-owner", Actor="test-character";
    static readonly string[] Jobs=["GLA","MRD","PGL","LNC","ARC","THM","CNJ","ACN"];
    static readonly int[] Slots=[0,1,2,3,4,6,7,8,9,10,11,12];

    public static void Verify(string nonce,string root,string output,DutyCatalog duties,ShopCatalog shops,SkillCatalog skills,
        ItemCatalog items,Vector3 feet,Vector3 center,Func<string,RunService> openCopy,Func<RunService,FieldWorlds> fieldsFor,
        Action<bool,string> check)
    {
        check(Guid.TryParseExact(nonce,"N",out var id) && id.ToString("N")==nonce && id!=Guid.Empty,"synthetic relay nonce");
        var from=root;
        foreach (var part in new[]{"work","codex","cache","arr-route-host","relay-"+nonce})
        {
            from=Path.Combine(from,part);
            check(Directory.Exists(from) && !File.GetAttributes(from).HasFlag(FileAttributes.ReparsePoint),"missing or linked synthetic directory");
        }
        string Source(string job)=>Path.Combine(from,job+".json");
        static string Digest(string file)
        {
            using var stream=File.OpenRead(file);
            return Convert.ToHexString(SHA256.HashData(stream));
        }
        var hashes=new Dictionary<string,string>();
        foreach(var job in Jobs)
        {
            var file=new FileInfo(Source(job));
            check(file.Exists && !file.Attributes.HasFlag(FileAttributes.ReparsePoint),"missing or linked synthetic input "+job);
            hashes.Add(job,Digest(file.FullName));
        }
        var prior=PriorQuests(root,check);
        var rewards=RewardSources(root,prior,items,check);
        ValidateVendors(root,check);
        var duty=duties.Duties[77];
        var dir=Path.Combine(root,"data/original-client/duties");
        int serial=0;
        Operation Op()=>new("relay77-"+ ++serial,Owner,Actor);
        foreach(var job in Jobs)
        {
            var copy=Path.Combine(output,"handoff-"+job+".json");
            File.Copy(Source(job),copy,overwrite:false);
            check(Digest(copy)==hashes[job],job+" source changed during copy");
            string Identity(Career c)=>JsonSerializer.Serialize(new {c.SelectedJobId,c.Progress,c.RewardedQuestIds,Completed=c.ClientQuests!.Completed});
            string Property(Career c)=>JsonSerializer.Serialize(new {c.Gil,c.Inventory,c.ClientInventory});
            string expected,original;
            int level,initial;
            long gil;
            (int Owned,int Points,long Cost,int Estimate) quote;
            DutyHost Host(RunService runs)
            {
                var fields=fieldsFor(runs);
                fields.LevelSync[374]=50;
                var host=new DutyHost(duties,runs,_=>Op(),_=>{},()=> (job,skills.Job(job).PartyRole,
                    runs.GetQuestSnapshot(Op()).Level,DutyHost.UnlockQuests(runs.GetQuestSnapshot(Op())).ToArray(),
                    (152,center.X,center.Y,center.Z,0)));
                host.FieldAvailable=d=>d==duty && fields.IsField(374) && fields.Territories[374].Map.Kind=="instance"
                    && FieldTerritory.Stand(fields.Territories[374].Map.Collision,feet)!=null;
                _=DutyDifficultyHost.Attach(dir,host,runs,Owner,()=>Actor,Console.WriteLine);
                check(host.CanEnterField(duty),job+" field and item gate");
                return host;
            }
            JsonObject Send(DutyHost host,string action)=>JsonSerializer.SerializeToNode(host.Handle(new JsonObject
                {["type"]="duty-op",["op"]=action,["cfc"]=77,["territory"]=374,["instanceContentRow"]=20022},++serial,false))!.AsObject();
            Career Read(RunService runs)=>runs.GetCharacter(Owner,Actor).Career;
            void Approach(RunService runs,DutyHost host)
            {
                var offer=runs.QuestAccept(Op(),69421,1009097);
                check(offer.Accepted,job+" 69421 offer "+offer.Reason);
                foreach(var npc in new[]{1009098,1033555,1009119})
                    check(runs.QuestTalk(Op(),69421,npc).Accepted,job+" dialogue "+npc);
                check(!host.Unlocked().Contains(77) && (string?)Send(host,"register")["reason"]=="duty-locked" && host.Active==null,
                    job+" cannot register before range");
                check(runs.QuestRange(Op(),69421,8361398,152,center).Accepted && host.Unlocked().Contains(77),job+" approach in 152");
            }
            void Refused(RunService runs,DutyHost host,int itemLevel)
            {
                var before=Read(runs);
                var assets=Property(before);
                var answer=Send(host,"register");
                check(itemLevel<65 && (bool?)answer["accepted"]==false && (string?)answer["reason"]=="item-level" && host.Active==null,
                    job+" expected item-level refusal at i"+itemLevel+" got "+answer);
                var after=Read(runs);
                check(after.ClientQuests!.Active[69421] is {Seq:5,ThunderRegistration:null,ThunderInstance:0,PendingDutyReturn:null}
                    && Identity(after)==expected && Property(after)==assets,job+" refusal must not register, charge or advance");
            }
            using(var runs=openCopy(copy))
            {
                var c=Read(runs);
                check(c.OwnerId==Owner && c.CharacterId==Actor && c.SelectedJobId==job && c.ActiveRunId==null &&
                    c.ClientQuests is {Active.Count:0} log && !log.Completed.Contains(69421) &&
                    !c.RewardedQuestIds.Contains(69421) && prior.All(q=>log.Completed.Contains(q) && c.RewardedQuestIds.Contains(q)),
                    job+" synthetic identity and 36 rewarded predecessors");
                expected=Identity(c);
                original=Property(c);
                var bag=runs.GetInventorySnapshot(Op());
                gil=bag.Gil;
                level=c.Progress[job].Level;
                initial=bag.ItemLevel;
                check(level>=50 && level==bag.Level && bag.Job==job && c.Gil==gil,job+" career and inventory");
                CheckAssets(bag,items,rewards,check);
                quote=Estimate(bag,c,items,shops,check);
                var host=Host(runs);
                Approach(runs,host);
                check(Property(Read(runs))==original,job+" no automatic gear change");
                Refused(runs,host,initial);
            }
            using(var runs=openCopy(copy))
            {
                check(Property(Read(runs))==original && Identity(Read(runs))==expected && runs.GetInventorySnapshot(Op()).ItemLevel==initial,
                    job+" unchanged equipment after reload");
                Refused(runs,Host(runs),initial);
            }
            Console.WriteLine($"PASS {job} L{level} 66984 -> 69421/5: equipped i{initial}, refused item-level before and after reload."+
                $" Read-only estimate: owned at most i{quote.Owned}, accessories {quote.Points}, vendor {quote.Cost}/{gil} gil -> i{quote.Estimate} (not purchased).");
        }
        foreach(var job in Jobs) check(hashes[job]==Digest(Source(job)),job+" input changed");
        Console.WriteLine("PASS 8 unchanged relay inputs, 36 prior rewards per job. No item, level, quest or experience grants.");
    }

    static int[] PriorQuests(string root,Action<bool,string> check)
    {
        using var msq=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"data/story/msq/chain.json")));
        int[]? prior=null;
        foreach(var city in new[]{"uldah","gridania","limsa"})
        {
            var route=msq.RootElement.GetProperty("routes").GetProperty(city).EnumerateArray().Select(x=>x.GetInt32()).ToArray();
            int a=Array.IndexOf(route,70057), b=Array.IndexOf(route,69421);
            check(a>=0 && b-a==36 && route[b-1]==66984,city+" chain to 69421");
            prior??=route[a..b];
            check(prior.SequenceEqual(route[a..b]),city+" shared sequence");
        }
        return prior!;
    }

    static Dictionary<int,int> RewardSources(string root,int[] prior,ItemCatalog items,Action<bool,string> check)
    {
        using var doc=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/items/quest-rewards.json")));
        var rows=doc.RootElement.GetProperty("quests").EnumerateArray().Where(row=>prior.Contains(row.GetProperty("quest").GetInt32()))
            .ToDictionary(row=>row.GetProperty("quest").GetInt32());
        check(prior.All(rows.ContainsKey),"36 reward definitions");
        foreach(var (quest,box) in new[]{(66573,31337),(69413,31691),(66898,31696)})
            check(rows[quest].GetProperty("fixed").EnumerateArray().Any(x=>x.GetProperty("item").GetInt32()==box)
                && items.Find(box) is {IsEquipment:false},"weapon box is a reward, not a weapon "+box);
        var sources=new Dictionary<int,int>();
        foreach(var (quest,row) in rows)
        foreach(var choice in row.GetProperty("options").EnumerateArray())
        {
            var id=choice.GetProperty("item").GetInt32();
            if(items.Find(id) is {IsEquipment:true} reward && reward.Slots[0]>=8) sources.Add(id,quest);
        }
        return sources;
    }

    static void CheckAssets(InventorySnapshot bag,ItemCatalog items,Dictionary<int,int> rewards,Action<bool,string> check)
    {
        var owned=bag.Slots.Where(x=>x.Quantity>0 && InvContainers.Movable(x.Container)).ToArray();
        var equipped=owned.Where(x=>x.Container==InvContainers.Equipped).ToArray();
        check(equipped.Select(x=>x.Slot).Order().SequenceEqual(new[]{0,3,4,6,7}) &&
            equipped.Single(x=>x.Slot==0).ItemId==items.StartingWeapons[bag.Job] &&
            equipped.All(x=>items.Find(x.ItemId)!.ItemLevel==(x.Slot==0 ? 1 : 5)),bag.Job+" unchanged starter equipment");
        var points=equipped.Sum(x=>items.Find(x.ItemId)!.ItemLevel*(items.Find(x.ItemId)!.TwoHanded ? 2 : 1));
        check(points/12==bag.ItemLevel && bag.ItemLevel==1,bag.Job+" real equipped average");
        check(new[]{31337,31691,31696}.All(id=>owned.Any(x=>x.ItemId==id && x.Quantity==1)),bag.Job+" unopened weapon boxes");
        var accessories=owned.Where(x=>items.Find(x.ItemId) is {IsEquipment:true} row && row.Slots[0]>=8).ToArray();
        check(accessories.Length>=5 && accessories.All(x=>x.Quantity==1 && rewards.ContainsKey(x.ItemId))
            && accessories.Select(x=>rewards[x.ItemId]).Distinct().Count()==accessories.Length,
            bag.Job+" held accessories match distinct prior quest choices");
    }

    static void ValidateVendors(string root,Action<bool,string> check)
    {
        using var db=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/items/shops.json")));
        using var map=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/npcs/138.json")));
        var npc=map.RootElement.GetProperty("npcs").EnumerateArray().Single(x=>x.GetProperty("enpcBaseId").GetInt32()==1005180);
        check(npc.GetProperty("instanceId").GetInt32()==4255857 && npc.GetProperty("spawn").GetProperty("policy").GetString()=="standing",
            "standing vendor in 138");
        foreach(var shop in new[]{262343,262344})
        {
            var row=db.RootElement.GetProperty("shops").EnumerateArray().Single(x=>x.GetProperty("shop").GetInt32()==shop);
            var seller=row.GetProperty("sellers").EnumerateArray().Single(x=>x.GetProperty("enpcBase").GetInt32()==1005180);
            check(row.GetProperty("questGate").ValueKind==JsonValueKind.Null && row.GetProperty("festival").ValueKind==JsonValueKind.Null
                && seller.GetProperty("path").GetString()=="ENpcData->GilShop"
                && seller.GetProperty("territories").EnumerateArray().Any(x=>x.GetProperty("id").GetInt32()==138)
                && npc.GetProperty("handlers").EnumerateArray().Any(x=>x.GetProperty("kind").GetString()=="GilShop"
                    && x.GetProperty("handlerId").GetInt32()==shop && x.GetProperty("shopId").GetInt32()==shop),
                "direct vendor reference "+shop);
        }
    }

    // Catalogue arithmetic only. No operation or mutable service is passed here.
    static (int Owned,int Points,long Cost,int Estimate) Estimate(InventorySnapshot bag,Career c,ItemCatalog items,
        ShopCatalog shops,Action<bool,string> check)
    {
        var job=bag.Job;
        bool Legal(ItemRow row)=>row.IsEquipment && row.LevelEquip<=bag.Level && items.UsableBy(row,job)
            && items.CanWear(row,c.Appearance.RaceId,c.Appearance.Gender);
        var available=bag.Slots.Where(x=>InvContainers.Movable(x.Container) && x.Quantity>0)
            .Select(x=>items.Find(x.ItemId)).OfType<ItemRow>().Where(Legal).ToList();
        int total=0, accessories=0;
        foreach(var slot in Slots)
        {
            // This fixture has one starting weapon, no separate offhand and no linked armour slots.
            // A single actual ring can only contribute once to the two ring positions.
            var best=available.Where(x=>x.Slots.Contains(slot)).OrderByDescending(x=>x.ItemLevel).ThenBy(x=>x.Id).FirstOrDefault();
            if(best==null) continue;
            available.Remove(best);
            total+=best.ItemLevel*(best.TwoHanded?2:1);
            if(slot>=8) accessories+=best.ItemLevel;
        }
        check(total/12<65 && accessories is 530 or 550,job+" owned-only upper bound");
        int points=accessories;
        long cost=0;
        void Price(int shopId,int slot,int item)
        {
            var shop=shops.Find(shopId)!;
            var line=shop.Items.Single(x=>x.Item==item);
            var row=items.Find(item)!;
            check(shop.QuestGate==null && line.Price>0 && Legal(row) && row.Slots.Contains(slot)
                && row.Blocked.All(x=>slot==0 && x==1),job+" compatible shop candidate "+item);
            points+=row.ItemLevel*(row.TwoHanded?2:1);
            cost+=line.Price;
        }
        int weapon=job switch
        {
            "GLA"=>1659,"MRD"=>1796,"PGL"=>1728,"LNC"=>1867,"ARC"=>1937,
            "THM"=>2130,"CNJ"=>2039,"ACN"=>2185,_=>throw new InvalidDataException(job)
        };
        Price(262343,0,weapon);
        if(job=="GLA") Price(262343,1,2279);
        int[] armour=job switch
        {
            "GLA" or "MRD" or "LNC"=>[2830,3183,3651,3427,3886],
            "PGL" or "ARC"=>[2825,3172,3651,3427,3883],
            _=>[2835,3178,3656,3429,3881]
        };
        foreach(var (slot,item) in new[]{2,3,4,6,7}.Zip(armour)) Price(262344,slot,item);
        check(points>=65*12 && cost<=bag.Gil,job+" price and item-level estimate");
        return (total/12,accessories,cost,points/12);
    }
}
