using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

// Synthetic prerequisite, level, equipment and approach. Every defeat is a FieldWorlds kill event.
internal static class StoneFieldCheck
{
    private const int Quest=66039, Issuer=1002061, Zone=140;
    private const string Who="test-character";
    private static readonly int[] Rows=[3952090,3952281,3952286];
    private static readonly int[] Objects=[2001368,2001369,2001735];
    private static readonly int[] Instances=[3951891,3951893,4161181];
    private static readonly Vector3[] Sites=[new(297.566f,62.547f,-194.049f),new(293.019f,63.493f,-236.133f),
        new(318.346f,63.545f,-200.930f)];
    private static readonly Vector3[] Enemies=[new(300.888f,62.0901f,-197.889f),new(297.981f,62.5f,-237.569f),
        new(322.005f,62.9738f,-201.107f)];

    private static void Need(bool ok,string label)
    {
        if (!ok) throw new InvalidDataException("66039 "+label);
    }

    public static void Run(string root,string tmp)
    {
        tmp=Path.GetFullPath(tmp);
        Need(tmp.StartsWith(Path.GetFullPath(Path.Combine(root,"work","e27","suite","results"))+
            Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase) && Path.GetFileName(tmp)=="tmp","suite scratch only");
        var dir=Directory.CreateDirectory(Path.Combine(tmp,"stone-"+Guid.NewGuid().ToString("N"))).FullName;
        string[] switches=["OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN",
            "OF_QUEST_EVENT_ENEMIES","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_REPORT_TRADE","OF_QUEST_VARS_SEED","OF_QUEST_TRIAL"];
        var previous=switches.ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
        try
        {
            foreach(var k in switches) Environment.SetEnvironmentVariable(k,k=="OF_QUEST_TRIAL"?"66039,69389":"1");
            var basePath=Path.Combine(root,"data/original-client/quests/playable.json");
            QuestCatalog Trial(string name)=>QuestCatalog.LoadTrial(
                QuestTrial.Resolve(basePath,root,Path.Combine(dir,name),[Quest,69389],Console.WriteLine),basePath);
            foreach(var k in switches.Where(k=>k!="OF_QUEST_TRIAL"))
            {
                Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Trial(k).Find(Quest)==null,"missing gate "+k);
                Environment.SetEnvironmentVariable(k,"1");
            }
            var catalog=Trial("enabled");
            Need(QuestCatalog.Load(basePath).Find(Quest)==null &&
                catalog.Find(Quest) is {IsTrial:true,Level:10},"isolated level 10 trial");
            var maps=Reimagined.Server.TerritoryCatalog.Load(root,false);
            var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
                Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
            var skills=JobData.LoadManifest(Path.Combine(root,"data/jobs"));
            var items=ItemCatalog.Load(Path.Combine(root,"data/original-client/items/items.json"));
            var starter=StarterData.Load(root);
            using var dataset=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/spawns/140.json")));
            var swarm=dataset.RootElement.GetProperty("ambient").EnumerateArray().Single(g=>
                g.GetProperty("bnpcName").GetProperty("id").GetProperty("value").GetInt32()==298 &&
                g.GetProperty("bnpcBase").GetProperty("value").GetInt32()==136);
            var points=swarm.GetProperty("points").EnumerateArray().ToArray();
            Need(points.Length==27 && catalog.Find(69389)?.Step(1)?.Kills is [{BNpcNameId:328,EventLevelRow:4142933}],
                "swarm and baron data");
            var anchors=points.Where(x=>x.GetProperty("level").GetInt32()==10).Select(x=>{
                var pos=x.GetProperty("position");
                return (Id:"m140."+x.GetProperty("instanceId").GetInt64(),
                    Spot:Reimagined.Server.FieldTerritory.Stand(maps.FieldMaps[140].Collision,
                        new Vector3(pos[0].GetSingle(),pos[1].GetSingle(),pos[2].GetSingle()),1.5f,6f));
            }).Where(x=>x.Spot.HasValue).Take(4).ToArray();
            Need(anchors.Select(x=>x.Id).Distinct().Count()==4,"four distinct level 10 swarm points");
            int serial=0;
            Operation Op()=>new("stone-"+ ++serial,"test-owner",Who);
            foreach(var (job,choice,quantity,order) in new[]{("GLA",2662,1,new[]{0,1,2}),("PGL",2661,1,new[]{1,2,0}),
                                                       ("THM",5824,2,new[]{2,0,1})})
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
                int zone=Zone;
                Vector3 feet=default;
                Reimagined.Server.FieldWorlds? field=null;
                QuestHost Host()=>new QuestHost(s,_=>Op(),Console.WriteLine,desired=>{
                    if(field==null) return;
                    field.SetQuestSpawns(Who,desired,true);
                    Need(field.QuestSpawnIssues.Count==0,string.Join(",",field.QuestSpawnIssues));
                })
                {
                    StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
                    StoneTrial=true,OreActors=()=>field?.QuestMonsters(Who).Select(x=>x.Id) ?? []
                };
                var host=Host();
                QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==Quest);
                int Count(string key)=>Active().Counters.GetValueOrDefault(key);

                bool Accepted(JsonObject m)=>(bool?)JsonSerializer.SerializeToNode(host.Handle(m))?["accepted"]==true;
                bool Search(int i,int? scene=null,int? instance=null,int? obj=null,bool cancel=false)=>
                    Accepted(new JsonObject {["type"]="quest-op",["op"]="interact",["questId"]=Quest,["seq"]=1,
                        ["scene"]=scene??(2+3*i),["eobj"]=obj??Objects[i],["instance"]=instance??Instances[i],["cancelled"]=cancel});
                bool Trade(int item=2000369,int quantityGiven=3,int result=1,int npc=Issuer,bool cancel=false)=>
                    Accepted(new JsonObject {["type"]="quest-op",["op"]="hand-over",["questId"]=Quest,["seq"]=255,
                        ["scene"]=10,["instance"]=3629834,["npc"]=npc,["raw"]=new JsonArray(result,0,0),["cancelled"]=cancel,
                        ["items"]=new JsonArray(new JsonObject {["eventItemId"]=item,["count"]=quantityGiven})});
                Need(!s.QuestAccept(Op(),Quest,Issuer).Accepted,"missing 65864");
                s.QuestGrant(Op(),[65864]);
                Need(s.QuestAccept(Op(),Quest,Issuer).Accepted && Active().Seq==1 && Count("UI8AH")==0,"accept");
                HashSet<int> killed=[];
                foreach(int i in order)
                {
                    var other=(i+1)%3;
                    feet=Sites[i];
                    zone=141;
                    Need(!Search(i),"wrong zone");
                    zone=Zone;
                    feet=Sites[other];
                    Need(!Search(i),"too far");
                    // Place a synthetic player near both the search site and the attacker. Pathfinding is not under test.
                    feet=Reimagined.Server.FieldTerritory.Stand(maps.FieldMaps[Zone].Collision,
                        Vector3.Lerp(Sites[i],Enemies[i],0.7f),1.5f,6f) ?? throw new InvalidDataException("66039 ground "+i);
                    Need(Vector3.DistanceSquared(feet,Sites[i])<=36 && !Search(i,cancel:true) &&
                        !Search(i,obj:Objects[other]) && !Search(i,instance:Instances[other]) && !Search(i,scene:2+3*other),
                        "invalid site "+i);
                    Need(!s.QuestEventEnemyKill(Op(),Quest,Rows[i],901).Accepted && s.QuestFieldSpawns(Op()).Count==0 &&
                        !s.QuestComplete(Op(),Quest,Issuer,choice).Accepted && !Trade(),"no credit before search "+i);
                    Need(Search(i) && !Search(i) && s.QuestFieldSpawns(Op()).Count==1,"single ambush "+i);
                    Need(!s.QuestEventEnemyKill(Op(),Quest,Rows[other],901).Accepted &&
                        !s.QuestEventEnemyKill(Op(),Quest,Rows[i],575).Accepted,"reject wrong placement and name");
                    s=Load();
                    host=Host();
                    field=new Reimagined.Server.FieldWorlds(maps,s,skills,travel,
                        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
                        id=>id==Zone?Path.Combine(root,"data/original-client/spawns/140.json"):null)
                        {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,
                         SpecRotations=true,NonceSource=()=>"stone-"+job+"-"+i};
                    var career=s.GetCharacter("test-owner",Who).Career;
                    long tick=1;
                    field.EnterAt(career,Zone,feet,0,tick);
                    host.RefreshSpawns();
                    var monster=field.QuestMonsters(Who).Single();
                    Need(QuestHost.TryEventIdentity(monster.Id,out var q,out var seq,out var row) &&
                        (q,seq,monster.BNpcNameId,row)==(Quest,1,901,Rows[i]),"persisted actor "+i);
                    Need(!host.OnEnemyDefeated(901,"ambient-"+i).Any() &&
                         !host.OnEnemyDefeated(901,"stale-"+i,monster.Id+"0").Any() &&
                         Count("UI8AH")==killed.Count && Count("UI8CH")==killed.Count,"no ambient stones");
                    int seen=0;
                    while(tick<60*180 && !killed.Contains(row))
                    {
                        field.Tick(++tick);
                        if(tick%30==2 && field.View(career,tick)!.Monsters.Any(m=>m.Id==monster.Id))
                            field.Command(career,Op(),"field-engage",JsonSerializer.SerializeToElement(new {targetId=monster.Id}),tick,out _);
                        foreach(var death in field.KillEvents.Skip(seen).ToArray())
                        {
                            seen++;
                            if(death.MonsterId!=monster.Id) continue;
                            var key=death.MonsterId+"-"+death.Generation;
                            Need(killed.Add(row) && host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Count==1 &&
                                !host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Any(),"distinct defeat "+row);
                        }
                    }
                    Need(killed.Contains(row) && field.QuestMonsters(Who).Count==0,"combat "+job+" row "+row);
                    field.Leave(Who,"finished",tick);
                    field=null;
                    s=Load();
                    host=Host();
                    Need(!Search(i) && !s.QuestEventEnemyKill(Op(),Quest,row,901).Accepted &&
                         s.QuestFieldSpawns(Op()).Count==0,"no repeat after reload "+i);
                    if(killed.Count<3)
                        Need(Active().Seq==1 && Count("UI8AH")==killed.Count && Count("UI8CH")==killed.Count &&
                             !Trade() && !s.QuestComplete(Op(),Quest,Issuer,choice).Accepted,"partial recovery");
                    Console.WriteLine($"PASS 66039 {job} site={i} enemy={row} kills={killed.Count} ticks={tick} reload");
                }
                Need(killed.SetEquals(Rows) && Active().Seq==255 && Count("UI8BH")==3,"three recovered stones");
                feet=new(240.999f,58.318f,-160.998f);
                Need(!Trade(item:2000212) && !Trade(quantityGiven:2) && !Trade(result:0) && !Trade(cancel:true) &&
                    !Trade(npc:1002065) && !s.QuestComplete(Op(),Quest,Issuer,choice).Accepted,"reject malformed or cancelled trade");
                Need(Trade() && Count("UI8BH")==0 && !Trade() && !s.QuestComplete(Op(),Quest,Issuer,-1).Accepted,
                    "confirm trade once then cancel reward");
                s=Load();
                host=Host();
                Need(Active().Seq==255 && Count("UI8BH")==0 && !Trade(),"confirmed trade survives reload");
                var paid=s.QuestComplete(Op(),Quest,Issuer,choice);
                Need(paid.Accepted && paid.Reward is {Gil:0,Exp:>0} &&
                    paid.Reward.Items.Contains(new QuestRewardItemDef(choice,quantity)),"chosen reward "+choice);
                s=Load();
                Need(s.GetQuestSnapshot(Op()).Completed.Contains(Quest) && s.QuestFieldSpawns(Op()).Count==0 &&
                    !s.QuestComplete(Op(),Quest,Issuer,choice).Accepted,"reward persisted once");
                Console.WriteLine($"PASS 66039 {job} confirmed trade, reward={choice} qty={quantity}, reload");
                // Same character and gear. Approaches and territory transitions are synthetic.
                // Only real FieldWorlds death records may update the ordinary and quest kill counters.
                void WinFight(int territory,Vector3 location,string? ambientId)
                {
                    zone=territory;
                    feet=location;
                    host=Host();
                    var world=new Reimagined.Server.FieldWorlds(maps,s,skills,travel,
                        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
                        id=>id==zone?Path.Combine(root,$"data/original-client/spawns/{zone}.json"):null)
                        {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,
                         SpecRotations=true,NonceSource=()=>"route-"+job+"-"+(ambientId??"baron")};
                    field=world;
                    var career=s.GetCharacter("test-owner",Who).Career;
                    long tick=1;
                    world.EnterAt(career,zone,feet,0,tick);
                    host.RefreshSpawns();
                    string target;
                    if(ambientId==null)
                    {
                        var enemy=world.QuestMonsters(Who).Single();
                        target=enemy.Id;
                        Need(QuestHost.TryEventIdentity(target,out var q,out var seq,out var row) &&
                            (q,seq,row,enemy.BNpcNameId)==(69389,1,4142933,328),"baron identity");
                    }
                    else
                    {
                        Need(world.QuestMonsters(Who).Count==0,"ordinary swarm only");
                        target=ambientId;
                    }
                    int seen=0;
                    bool won=false;
                    while(!won && tick<60*180)
                    {
                        world.Tick(++tick);
                        if(tick%30==2 && world.View(career,tick)!.Monsters.Any(m=>m.Id==target))
                            world.Command(career,Op(),"field-engage",JsonSerializer.SerializeToElement(new {targetId=target}),tick,out _);
                        foreach(var death in world.KillEvents.Skip(seen).ToArray())
                        {
                            seen++;
                            if(death.MonsterId!=target) continue;
                            var key=death.MonsterId+"-"+death.Generation;
                            Need(death.BNpcNameId==(ambientId==null?328:298) &&
                                 host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Count==1 &&
                                 !host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Any(),"credit once "+target);
                            won=true;
                        }
                    }
                    Need(won && world.QuestMonsters(Who).Count==0,"field defeat "+job+" "+target);
                    world.Leave(Who,"finished",tick);
                    field=null;
                    s=Load();
                    Console.WriteLine($"PASS {job} zone={territory} target={target} ticks={tick} reload");
                }
                void Yes(QuestOutcome result,string action)=>Need(result.Accepted,action+" "+result.Reason);
                Yes(s.QuestAccept(Op(),65865,Issuer),"swarm offer");
                for(int n=0;n<anchors.Length;n++)
                {
                    Need(!s.QuestComplete(Op(),65865,1002058,0).Accepted,"incomplete swarms");
                    WinFight(140,anchors[n].Spot!.Value,anchors[n].Id);
                    var swarmEntry=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==65865);
                    Need(n==3 ? swarmEntry.Seq==255 :
                        swarmEntry.Seq==1 && swarmEntry.Counters.GetValueOrDefault("UI8AL")==n+1,"swarm death "+n);
                }
                Yes(s.QuestComplete(Op(),65865,1002058,0),"four swarms");
                Yes(s.QuestAccept(Op(),65866,1002058),"letter offer");
                Need(!s.QuestComplete(Op(),65866,1001605,-1).Accepted,"dispatch requires talk");
                Yes(s.QuestTalk(Op(),65866,1001604),"dispatch talk");
                Need(!s.QuestComplete(Op(),65866,1001605,-1).Accepted && !s.QuestHandOver(Op(),65866,1001604).Accepted,
                     "dispatch requires correct recipient");
                void ReportItem(int quest,int npc,int gil)
                {
                    int Remaining()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==quest).Counters.GetValueOrDefault("UI8BH");
                    Need(Remaining()==1,"one item before delivery "+quest);
                    (zone,int site,int scene,int item)=quest==65866 ? (141,3955852,3,2000377) : (140,3629823,1,2000381);
                    host=Host();
                    bool Give(int qty=1,int result=1,int wrong=0)=>Accepted(new JsonObject {
                        ["type"]="quest-op",["op"]="hand-over",["questId"]=quest,["seq"]=255,["npc"]=npc,
                        ["scene"]=scene,["instance"]=site+wrong,["raw"]=new JsonArray(result),
                        ["items"]=new JsonArray(new JsonObject {["eventItemId"]=item,["count"]=qty})});
                    Need(!Give(qty:2) && !Give(result:0) && !Give(wrong:1) && Remaining()==1 &&
                        Give() && !Give(),"confirmed single delivery "+quest);
                    Need(Remaining()==0,"consumed "+quest);
                    // Fixed rewards have no optional choice. Simulate closing the reward scene by omitting completion.
                    s=Load();
                    Need(Remaining()==0,"consumption persisted "+quest);
                    var report=s.QuestComplete(Op(),quest,npc,-1);
                    Need(report.Accepted && report.Reward?.Gil==gil && !s.QuestComplete(Op(),quest,npc,-1).Accepted,
                        "fixed reward after reload "+quest+" "+report.Reason);
                }
                ReportItem(65866,1001605,188);
                Yes(s.QuestAccept(Op(),69389,1001605),"baron offer");
                Need(!s.QuestComplete(Op(),69389,1001605,0).Accepted,"baron must die");
                var baronPoint=Reimagined.Server.FieldTerritory.Stand(maps.FieldMaps[141].Collision,
                    new(128.118f,29.617f,-13.033f),1.5f,6f) ?? throw new InvalidDataException("baron ground");
                WinFight(141,baronPoint,null);
                Need(s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==69389).Seq==255 &&
                    !s.QuestComplete(Op(),69389,1001605,-1).Accepted,"baron choice required");
                Yes(s.QuestComplete(Op(),69389,1001605,0),"baron report");
                Yes(s.QuestAccept(Op(),65868,1001605),"heirloom offer");
                Need(!s.QuestComplete(Op(),65868,1002058,-1).Accepted,"heirloom trade required");
                ReportItem(65868,1002058,196);
                Yes(s.QuestAccept(Op(),65869,1002058),"65869 offer");
                Yes(s.QuestComplete(Op(),65869,1002066,0),"65869 report");
                Yes(s.QuestAccept(Op(),65870,1002067),"65870 offer");
                Yes(s.QuestComplete(Op(),65870,1002068,0),"65870 report");
                var final=Load().GetQuestSnapshot(Op());
                Need(final.Active.Count==0 && new[]{66039,65865,65866,69389,65868,65869,65870}.All(final.Completed.Contains),
                    "all seven reports persisted");
                Console.WriteLine($"PASS {job} 66039 through 65870, four swarms, letter, baron, three reports, reload");
            }
        }
        finally {foreach(var (k,v) in previous) Environment.SetEnvironmentVariable(k,v);}
    }
}
