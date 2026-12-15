using Reimagined.Runs;
using Reimagined.OriginalFront;
using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;

// Synthetic quest prerequisite, equipment, level and approach. No synthetic defeat or trial item grants.
internal static class ShipPartsCheck
{
    private const int Quest=65951;
    private const string Who="test-character";
    private sealed record Part(int Object,int Site,int Guard,Vector3 Position,string Counter,string Inventory);
    private static readonly Part[] Parts=[
        new(2000769,3781818,3781826,new(-145.0947f,1.072f,709.1324f),"UI8AL","UI8CH"),
        new(2000770,3781824,3781831,new(-185.6821f,-.1174f,694.6738f),"UI8BH","UI8CL"),
        new(2000771,3781825,3781834,new(-168.8411f,1.9741f,659.327f),"UI8BL","UI8BL")
    ];

    private static void Need(bool ok,string label)
    {
        if(!ok) throw new InvalidDataException("65951 "+label);
    }

    public static void Run(string root,string tmp)
    {
        tmp=Path.GetFullPath(tmp);
        Need(tmp.StartsWith(Path.GetFullPath(Path.Combine(root,"work","e27","suite","results"))+
            Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase) && Path.GetFileName(tmp)=="tmp","suite scratch only");
        var dir=Directory.CreateDirectory(Path.Combine(tmp,"ship-"+Guid.NewGuid().ToString("N"))).FullName;
        string[] switches=["OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN",
            "OF_QUEST_EVENT_ENEMIES","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_SHIP_PARTS","OF_QUEST_TRIAL"];
        var original=switches.ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
        try
        {
            foreach(var key in switches) Environment.SetEnvironmentVariable(key,key=="OF_QUEST_TRIAL"?"65951,65949":"1");
            var basePath=Path.Combine(root,"data/original-client/quests/playable.json");
            var catalog=QuestCatalog.LoadTrial(QuestTrial.Resolve(basePath,root,dir,[Quest,65949],Console.WriteLine),basePath);
            Need(QuestCatalog.Load(basePath).Find(Quest)==null && catalog.Find(Quest) is {IsTrial:true,ShipParts:true} &&
                catalog.Find(65949) is {IsTrial:true},"isolated catalog");
            var maps=Reimagined.Server.TerritoryCatalog.Load(root,false);
            var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
                Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
            var skills=JobData.LoadManifest(Path.Combine(root,"data/jobs"));
            var items=ItemCatalog.Load(Path.Combine(root,"data/original-client/items/items.json"));
            var starter=StarterData.Load(root);
            int serial=0;
            Operation Op()=>new("ship-"+ ++serial,"test-owner",Who);
            foreach(var job in new[]{"MRD","ACN"})
            {
                var file=Path.Combine(dir,job,"synthetic.json");
                RunService Load()
                {
                    var run=new RunService(skills,file);
                    run.AttachItems(items,starter);
                    run.AttachQuests(catalog);
                    return run;
                }
                var s=Load();
                s.CreateCharacter(Op(),job);
                s.GrantCareerExperience(Op(),job,Enumerable.Range(1,9).Sum(RunService.CareerExperienceToNext));
                var kit=skills.NativeItems.Where(x=>x.Slot is not null and not "soul" && x.RequiredLevel<=10 &&
                    x.ItemLevel<=10 && x.AllowedJobs.Contains(job) && (x.OccupiedSlots.Count==0 || x.Slot=="weapon"))
                    .GroupBy(x=>x.Slot).Select(g=>g.OrderByDescending(x=>x.ItemLevel).ThenBy(x=>x.SourceItemId).First()).ToArray();
                var weapon=kit.Single(x=>x.Slot=="weapon");
                foreach(var gear in kit.Where(x=>!weapon.OccupiedSlots.Contains(x.Slot!)))
                {
                    s.GrantEquipment(Op(),gear.Id);
                    s.Equip(Op(),gear.AsEquipment());
                }
                Need(!s.QuestAccept(Op(),Quest,1002274).Accepted,"previous quest required");
                s.QuestGrant(Op(),[65948]);
                Need(s.QuestAccept(Op(),Quest,1002274).Accepted && s.QuestTalk(Op(),Quest,1002456).Accepted,"briefing");
                QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==Quest);
                int Count(string key)=>Active().Counters.GetValueOrDefault(key);
                Need(Active().Seq==2 && s.QuestFieldSpawns(Op()).Count==0,"no ambush on briefing");
                int zone=135;
                Vector3 feet=Vector3.Zero;
                Reimagined.Server.FieldWorlds? field=null;
                QuestHost Host()=>new QuestHost(s,_=>Op(),Console.WriteLine,desired=>{
                    if(field==null) return;
                    field.SetQuestSpawns(Who,desired,true);
                    Need(!field.QuestSpawnIssues.Any(),string.Join(",",field.QuestSpawnIssues));
                })
                {
                    StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
                    ShipPartsTrial=true,ShipPartActors=()=>field?.QuestMonsters(Who).Select(x=>x.Id) ?? []
                };
                var host=Host();
                bool Send(JsonObject m)
                {
                    m["type"]="quest-op";
                    m["questId"]=Quest;
                    return (bool?)JsonSerializer.SerializeToNode(host.Handle(m))?["accepted"]==true;
                }
                bool Click(Part p,int? site=null)=>Send(new JsonObject {
                    ["op"]="interact",["seq"]=2,["eobj"]=p.Object,["instance"]=site??p.Site
                });
                int collected=0;
                foreach(var part in job=="MRD"?Parts:Parts.Reverse().ToArray())
                {
                    field=new Reimagined.Server.FieldWorlds(maps,s,skills,travel,
                        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
                        id=>id==135?Path.Combine(root,"data/original-client/spawns/135.json"):null)
                        {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,
                         SpecRotations=true,NonceSource=()=>"ship-"+job+"-"+part.Site};
                    var career=s.GetCharacter("test-owner",Who).Career;
                    var ground=Reimagined.Server.FieldTerritory.Stand(maps.FieldMaps[135].Collision,part.Position,1.5f,6f)
                        ?? throw new InvalidDataException("ship part ground "+part.Site);
                    long tick=1;
                    field.EnterAt(career,135,ground,0,tick);
                    feet=Vector3.Zero;
                    Need(!Click(part),"distant part");
                    feet=ground;
                    zone=134;
                    Need(!Click(part),"wrong territory");
                    zone=135;
                    Need(!Click(part,part.Guard) && field.QuestMonsters(Who).Count==0,"wrong layout");
                    Need(Click(part),"trigger "+part.Site);
                    var guard=field.QuestMonsters(Who).Single();
                    Need(QuestHost.TryEventIdentity(guard.Id,out var q,out var seq,out var row) &&
                        (q,seq,row,guard.BNpcNameId)==(Quest,2,part.Guard,570),"guard identity");
                    Need(!Click(part),"guard alive refuses pickup");
                    host.RefreshSpawns();
                    Need(field.QuestMonsters(Who).Single().Id==guard.Id && Active().Seq==2 && Count(part.Counter)==0,
                         "no pickup while guarded");
                    Need(!host.OnEnemyDefeated(570,"ambient-"+part.Site).Any() &&
                         !host.OnEnemyDefeated(570,"stale-"+part.Site,guard.Id+"0").Any() &&
                         s.QuestFieldSpawns(Op()).Single().LayoutInstanceId==part.Guard,"only current actor");
                    int seen=0;
                    bool credited=false;
                    while(tick<60*180 && !credited)
                    {
                        field.Tick(++tick);
                        if(tick%30==2 && field.View(career,tick)!.Monsters.Any(m=>m.Id==guard.Id))
                            field.Command(career,Op(),"field-engage",JsonSerializer.SerializeToElement(new {targetId=guard.Id}),tick,out _);
                        foreach(var death in field.KillEvents.Skip(seen).ToArray())
                        {
                            seen++;
                            if(death.MonsterId!=guard.Id) continue;
                            var key=death.MonsterId+"-"+death.Generation;
                            Need(host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Count==1 &&
                                 !host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Any(),"kill once");
                            credited=true;
                        }
                    }
                    Need(credited && field.QuestMonsters(Who).Count==0 && Active().Seq==2 &&
                        Count(part.Counter)==0,"guard death alone cannot collect "+part.Site);
                    field.Leave(Who,"finished",tick);
                    field=null;
                    s=Load();
                    host=Host();
                    Need(s.QuestFieldSpawns(Op()).Count==0 && Click(part) && !Click(part),"pickup once after reload "+part.Site);
                    collected++;
                    Need(collected<3 ? Active().Seq==2 && Count(part.Counter)==1 && Count(part.Inventory)==1 :
                        Active().Seq==3 && Count("UI8BH")==1 && Count("UI8BL")==1 && Count("UI8CH")==1,"part counters");
                    Console.WriteLine($"PASS 65951 {job} guard={guard.Id} site={part.Site} ticks={tick} pickup after reload");
                }
                bool Trade(int result=1,bool cancelled=false,int last=2000224,int count=1)
                {
                    JsonObject Item(int id,int qty)=>new(){["eventItemId"]=id,["count"]=qty};
                    return Send(new JsonObject {
                        ["op"]="hand-over",["seq"]=3,["npc"]=1002456,["instance"]=3781814,["scene"]=21,
                        ["result"]=result,["cancelled"]=cancelled,
                        ["items"]=new JsonArray(Item(2000222,1),Item(2000223,1),Item(last,count))
                    });
                }
                Need(!Trade() && !s.QuestHandOver(Op(),Quest,1002456).Accepted,"no remote or generic trade");
                feet=new(-94.865f,2.371f,734.303f);
                Need(!Trade(0) && !Trade(cancelled:true) && !Trade(last:2000222) && !Trade(count:2) &&
                    Active().Seq==3,"no invalid trade");
                s=Load();
                host=Host();
                Need(Trade() && !Trade() && Active().Seq==255 &&
                    new[]{"UI8BH","UI8BL","UI8CH"}.All(k=>Count(k)==0),"trade once after reload");
                var paid=s.QuestComplete(Op(),Quest,1002238,-1);
                Need(paid.Accepted && paid.Reward is {Gil:234,Exp:>0} &&
                    !s.QuestComplete(Op(),Quest,1002238,-1).Accepted,"single reward");
                s=Load();
                Need(s.GetQuestSnapshot(Op()).Completed.Contains(Quest) &&
                     s.QuestAccept(Op(),65949,1002238).Accepted,"reward persisted and next offer");
                Console.WriteLine($"PASS 65951 {job} delivery, gil=234, reload and 65949");
                Need(!s.QuestTalk(Op(),65949,1002240).Accepted &&
                     s.QuestTalk(Op(),65949,1002237).Accepted &&
                     s.QuestTalk(Op(),65949,1002240).Accepted &&
                     !s.QuestTalk(Op(),65949,1002464).Accepted &&
                     !s.QuestTalk(Op(),65949,1002465).Accepted &&
                     s.QuestTalk(Op(),65949,1002463).Accepted,"65949 ordered talks");
                s=Load();
                Need(!s.QuestComplete(Op(),65949,1002238,0).Accepted &&
                     !s.QuestComplete(Op(),65949,1002237,-1).Accepted &&
                     !s.QuestComplete(Op(),65949,1002237,4).Accepted,"65949 receiver and choice");
                int chosen=job=="MRD"?1753:2146;
                var award=s.QuestComplete(Op(),65949,1002237,job=="MRD"?0:chosen);
                Need(award.Accepted && award.Reward is {Gil:220,Exp:>0} &&
                     award.Reward.Items.Contains(new QuestRewardItemDef(chosen,1)),"65949 reward");
                s=Load();
                Need(s.GetQuestSnapshot(Op()).Completed.Contains(65949) &&
                     !s.QuestComplete(Op(),65949,1002237,0).Accepted,"65949 persisted once");
                Console.WriteLine($"PASS 65949 {job} three talks, item={chosen}, gil=220 and reload");
            }
        }
        finally { foreach(var (key,value) in original) Environment.SetEnvironmentVariable(key,value); }
    }
}
