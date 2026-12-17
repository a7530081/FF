using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

try { return CheckAll(); }
catch (Exception e) { Console.Error.WriteLine(e); return 1; }

static int CheckAll()
{
    const string selection="66957,68553,66235";
    var root=Environment.CurrentDirectory;
    string client=Path.Combine(root,"data","original-client");
    string itemPath=Path.Combine(client,"items","items.json");
    var quests=QuestCatalog.Load(Path.Combine(client,"quests","playable.json"));
    var items=ItemCatalog.Load(itemPath);
    var shops=ShopCatalog.Load(Path.Combine(client,"items","shops.json"),itemPath);
    int passed=0;
    void Check(bool yes,string reason)
    {
        if (!yes) throw new InvalidOperationException(reason);
        passed++;
    }
    static void Set(string key,string? value)=>Environment.SetEnvironmentVariable(key,value);
    var flags=new[]{"OF_E27_GLAMOUR","OF_SCENES_NEW","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_VARS"};
    foreach (string flag in flags) Set(flag,"1");
    Set("OF_QUEST_VARS_SEED",null);
    Set("OF_QUEST_VARS_ADVANCE","keep");
    Set("OF_QUEST_EXP_V0",null);

#if LOCAL_MAPS
    var maps=Reimagined.Server.TerritoryCatalog.Load(root,eager:false);
    bool Served(int id)=>maps.Map(id)!=null;
    Check(Served(140) && Served(156),"required town/field maps");
#else
    bool Served(int id)=>id is 128 or 129 or 135 or 140 or 145 or 152 or 156 or 198 or 351 or 418;
#endif
    UnlockRouteTrials Load()=>UnlockRouteTrials.Load(quests,root,Served,_=>{},items);
    foreach (string? s in new string?[] { null,"","all","66235,,66957","066235","66957,66957","66235,65970",
        "66024","66750","65997","66049","67116","-66957" })
    {
        Set("OF_UNLOCK_ROUTE_TRIAL",s);
        Check(ReferenceEquals(Load().Catalog,quests),"reject selection "+s);
    }
    Set("OF_UNLOCK_ROUTE_TRIAL",selection);
    foreach (var flag in flags)
    {
        Set(flag,"0");
        Check(ReferenceEquals(Load().Catalog,quests),"disabled primary flag "+flag);
        Set(flag,"1");
    }
    Set("OF_QUEST_VARS_SEED","off");
    Check(ReferenceEquals(Load().Catalog,quests),"quest seeds disabled");
    Set("OF_QUEST_VARS_SEED",null);
    var routes=UnlockRouteTrials.Load(quests,root,Served,Console.WriteLine,items);
    Check(routes.Routes.Count==3 && routes.Catalog.Quests.Count==quests.Quests.Count+3,"reviewed trials");
    Check(ReferenceEquals(routes.Catalog.QuestExp,quests.QuestExp) && ReferenceEquals(routes.Catalog.Battles,quests.Battles),
        "shared tables retained");
    Check(quests.Find(66049)!=null && ReferenceEquals(quests.Find(66049),routes.Catalog.Find(66049)),"existing MSQ untouched");
    var onlyNorth=UnlockRouteTrials.Load(quests,root,id=>id==156,_=>{},items);
    Check(onlyNorth.Routes.Keys.SequenceEqual([66957]),"map isolation");
    var noJuice=new ItemCatalog(items.Rows.Values.Where(r=>r.Id!=4745),new Dictionary<int,string[]>(),new Dictionary<string,int>());
    var noTrade=UnlockRouteTrials.Load(quests,root,Served,_=>{},noJuice);
    Check(noTrade.Routes.Count==2 && !noTrade.Routes.ContainsKey(66235),"missing inventory item");
    Set("OF_EXPANSION_SCENE_PROOF","1");
    Set("OF_EXPANSION_QUEST_TRIAL","67136,67178,67891,69546,69549,69550,70062");
    var expansion=ExpansionQuestBridge.Attach(quests,root,Served,_=>{},items);
    var bridge=UnlockRouteBridge.Attach(expansion.Catalog,root,Served,_=>{},items);
    Check(bridge.Catalog.Quests.Count==quests.Quests.Count+10 &&
        ReferenceEquals(bridge.Catalog.QuestExp,expansion.Catalog.QuestExp) &&
        bridge.Catalog.QuestExp?.ExpToNext.Length==100,"seven expansion and three unlock routes coexist");
    Check(!expansion.Contains(66957) && !bridge.Contains(67136),"independent operation filters");
    Check(!bridge.Contains(66049) && !bridge.Contains(65970),"no unrelated interception");

    var scratch=Directory.CreateDirectory(Path.Combine(AppContext.BaseDirectory,"scratch",Guid.NewGuid().ToString("N")));
    var jobs=JobData.LoadManifest(Path.Combine(root,"data","jobs"));
    using var service=new RunService(jobs,Path.Combine(scratch.FullName,"synthetic.json"),saveMode:SaveMode.Deferred);
    service.AttachItems(items,StarterData.Load(root));
    service.AttachQuests(bridge.Catalog,shops);
    int serial=0,zone=0;
    string actor="";
    Vector3 feet=default;
    Operation Op(string purpose)=>new($"unlock-{purpose}-{++serial}","fixture",actor);
    QuestSnapshot Snap()=>service.GetQuestSnapshot(Op("snapshot"));
    var host=new QuestHost(service,Op,_=>{})
    {
        ExpansionGate=(id,action,m)=>(!expansion.Contains(id) || expansion.Allow(id,action,m,zone,feet,Snap)) &&
            (!bridge.Contains(id) || bridge.Allow(id,action,m,zone,feet,Snap))
    };
    JsonObject Send(JsonObject m)=>JsonSerializer.SerializeToNode(host.Handle(JsonNode.Parse(m.ToJsonString())!.AsObject()))!.AsObject();
    static bool Accepted(JsonObject answer)=>(bool?)answer["accepted"]==true;
    JsonObject Message(int id,UnlockRouteStep s)
    {
        zone=s.Territory;
        feet=s.Position;
        var m=new JsonObject
        {
            ["type"]="quest-op",["ctx"]=++serial,["op"]=s.Op,["questId"]=id,["npc"]=s.Npc,["instance"]=s.Instance,
            ["seq"]=s.Seq,["scene"]=s.Scenes[^1],["scenes"]=JsonSerializer.SerializeToNode(s.Scenes),["result"]=1
        };
        if (s.Op=="complete") m["choice"]=-1;
        if (s.EventItem!=0) { m["eventItem"]=s.EventItem; m["qty"]=1; }
        if (s.Item!=0) { m["item"]=s.Item; m["qty"]=1; }
        return m;
    }

    int Count(int id)=>service.GetInventorySnapshot(Op("bag")).Slots.Where(s=>s.ItemId==id).Sum(s=>s.Quantity);
    void Buy(int quantity)
    {
        var shop=shops.Find(262807)!;
        var index=shop.Items.ToList().FindIndex(i=>i.Item==4745);
        Check(index>=0 && shop.Items[index].Price==7,"local juice price");
        Check(service.ChangeGil(Op("funds"),quantity*7).Result.Accepted,"test funds");
        var answer=service.ShopBuy(Op("buy"),shop.Id,index,quantity);
        Check(answer.Accepted && answer.Total==quantity*7 && Count(4745)==quantity,"ordinary juice purchase");
    }

    actor="coexistence";
    service.CreateCharacter(Op("new"),"PGL");
    Send(new JsonObject {["type"]="quest-grant",["quests"]=new JsonArray(67135,66049)});
    Check(!Snap().Completed.Any(),"combined gate protects expansion prerequisites");
    var unrelated=Message(66049,routes.Routes[66235].Steps[0]);
    Check((string?)Send(unrelated)["reason"]=="wrong-npc","existing MSQ remains on its own handler");
    // The class prerequisite is already a live catalog entry. Exercise the three original branch
    // predicates and the actual accept/report rules with a fresh in-memory journal per branch.
    var existing=bridge.Catalog.Find(66049)!;
    var rule=new QuestRules(bridge.Catalog);
    Check(existing.PreviousJoin=="any" && existing.Previous.SequenceEqual([66219,66220,66221]) &&
        existing.IssuerNpc==1005128 && existing.ReceiverNpc==1000168,"original campaign route identity");
    Check(rule.AcceptBlock(new(),existing,"PGL",20,2)=="prerequisite","original route still locked");
    foreach (var oath in existing.Previous)
    {
        var journal=new ClientQuestLog();
        journal.Completed.Add(oath);
        Check(rule.AcceptBlock(journal,existing,"PGL",19,2)=="level" &&
            rule.AcceptBlock(journal,existing,"PGL",20,2)==null,"original route branch "+oath);
        var accepted=rule.Accept(journal,existing,2);
        Check(accepted.Entry.Seq==255 && rule.CompleteBlock(journal,existing,existing.ReceiverNpc)==null &&
            rule.CompleteBlock(journal,existing,existing.IssuerNpc)!=null,"existing handoff "+oath);
    }
    int successful=0;
    foreach (int n in new[]{66957,68553,66235,1,2})
    {
        actor="subject-"+n;
        int id=n<3 ? 66235 : n;
        var route=routes.Routes[id];
        var other=UnlockRouteTrials.Alternative(id);
        service.CreateCharacter(Op("new"),"PGL");
        Check(!Accepted(Send(Message(id,route.Steps[0]))),"level requirement");
        service.GrantCareerExperience(Op("level"),"PGL",Enumerable.Range(1,14).Sum(RunService.CareerExperienceToNext));
        Check(Snap().Level==15 && Snap().Completed.Count==0,"natural start");
        Send(new JsonObject {["type"]="quest-grant",["quests"]=new JsonArray(id,66049)});
        Check(Snap().Completed.Count==0,"test grant is not an unlock");
        Check(!Accepted(Send(Message(id,route.Steps[^1]))),"no early reward");
        foreach (var s in route.Steps)
        {
            var m=Message(id,s);
            void Reject(string key,JsonNode? bad)
            {
                var variant=m.DeepClone().AsObject();
                variant[key]=bad;
                Check(!Accepted(Send(variant)),$"unexpected {key} {id}/{s.Seq}");
            }
            Reject("instance",s.Instance+1);
            Reject("npc",s.Npc+1);
            Reject("scene",s.Scenes[^1]+1);
            Reject("scenes",new JsonArray(777));
            Reject("cancelled",true);
            Reject("result",0);
            Reject("qty",2);
            Reject("eventItem",555555);
            Reject("item",4746);
            feet+=new Vector3(0,7,0);
            Check(!Accepted(Send(m)),"server position");
            feet=s.Position; zone++;
            Check(!Accepted(Send(m)),"server zone");
            zone=s.Territory;
            if (s.EventItem!=0)
            {
                Reject("eventItem",null);
                Reject("eventItem",s.EventItem==2001238 ? 2002416 : 2001238);
                var noItem=Snap() with { Active=[Snap().Active.Single() with { Vars=new int[6] }] };
                Check(!bridge.Allow(id,s.Op,m,zone,feet,()=>noItem),"event item must be held before trade");
            }
            if (s.Item!=0)
            {
                Reject("item",null);
                Reject("qty",null);
                Check(Count(4745)==0 && !Accepted(Send(m)) && Snap().Active.Single().Seq==255,"no free dye");
                Buy(n==1 ? 1 : 2);
                if (n==2)
                {
                    int occupied=service.GetInventorySnapshot(Op("before")).Slots.Count(c=>InvContainers.IsBag(c.Container) && c.ItemId>0);
                    int free=InvContainers.BagSize*InvContainers.Bags.Length-occupied;
                    Check(service.GrantItem(Op("fill"),21800,free*999).Result.Accepted,"fill bags with synthetic stock");
                    var refused=Send(m);
                    Check(!Accepted(refused) && (string?)refused["reason"]=="reward-bag-full" && Count(4745)==2 && Count(5735)==0 &&
                        !Snap().Completed.Contains(id) && Snap().Active.Single().Seq==255,
                        "failed reward must not consume juice or complete quest");
                    continue;
                }
            }
            var answer=Send(m);
            Check(Accepted(answer),$"refused {id}/{s.Seq} {answer["reason"]}");
            Check(!Accepted(Send(m)),"replay protection");
            if (s.Op!="complete")
            {
                var entry=Snap().Active.Single();
                int expected=route.Definition.NextSeq(s.Seq)!.Value;
                Check(entry.Seq==expected && entry.Vars[1]>>4==
                    ((id==66957 && expected==1) || (id==68553 && expected==255) ? 1 : 0),"UI8BH event item");
            }
            else
            {
                var reward=answer["reward"]!.AsObject();
                Check(Snap().Completed.Contains(id) && Snap().Active.Count==0 && (bool?)answer["completeFlag"]==true,"final state");
                Check((bool?)reward["loot"]!["accepted"]==true && (string?)reward["loot"]!["source"]=="quest" &&
                    reward["loot"]!["changed"]!.AsArray().Count>0,"inventory reply");
                foreach (var i in route.Definition.Rewards.Items) Check(Count(i.ItemId)==i.Count,"reward quantity");
                if (id==66235)
                {
                    Check(Count(4745)==(n==1 ? 0 : 1),"consume exactly one bottle");
                    var drops=reward["loot"]!["drops"]!.AsArray();
                    Check(drops.Count==3 && drops.All(d=>(int?)d!["qty"]==3),"three dye stacks");
                    var changed=reward["loot"]!["changed"]!.AsArray();
                    Check(changed.Count==(n==1 ? 3 : 4),"only final state for a reused inventory slot");
                }
                Check(service.GetCharacter("fixture",actor).Career.RewardedQuestIds.Contains(id),"paid marker");
                successful++;
            }
            if (other!=0)
            {
                Check(!Accepted(Send(Message(other,routes.Routes[other].Steps[0]))),"mutually exclusive route");
                Check(!service.QuestAccept(Op("conflict"),other,routes.Routes[other].Definition.IssuerNpc).Accepted,
                    "server also enforces exclusion");
            }
        }
    }
    Check(successful==4,"expected both glamour variants and two dye stack cases");
    Console.WriteLine($"PASS {passed} checks, three isolated unlock trials, four successful completions and one atomic refusal");
    return 0;
}
