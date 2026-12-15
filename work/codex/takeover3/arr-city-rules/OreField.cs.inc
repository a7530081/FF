using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

// Synthetic prerequisite, level, equipment and approach. Every defeat is a FieldWorlds kill event.
internal static class OreFieldCheck
{
    private const int Quest=65843, Issuer=1001447, Zone=141;
    private const string Who="test-character";
    private static readonly int[] Rows=[3785130,3785131,3785134];

    private static void Need(bool ok,string label)
    {
        if (!ok) throw new InvalidDataException("65843 "+label);
    }

    public static void Run(string root,string tmp)
    {
        tmp=Path.GetFullPath(tmp);
        Need(tmp.StartsWith(Path.GetFullPath(Path.Combine(root,"work","e27","suite","results"))+
            Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase) && Path.GetFileName(tmp)=="tmp","suite scratch only");
        var dir=Directory.CreateDirectory(Path.Combine(tmp,"ore-"+Guid.NewGuid().ToString("N"))).FullName;
        string[] switches=["OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN",
            "OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS_SEED","OF_QUEST_TRIAL"];
        var previous=switches.ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
        try
        {
            foreach(var k in switches) Environment.SetEnvironmentVariable(k,k=="OF_QUEST_TRIAL"?"65843":"1");
            var basePath=Path.Combine(root,"data/original-client/quests/playable.json");
            QuestCatalog Trial(string name)=>QuestCatalog.LoadTrial(
                QuestTrial.Resolve(basePath,root,Path.Combine(dir,name),[Quest],Console.WriteLine),basePath);
            foreach(var k in switches.Where(k=>k!="OF_QUEST_TRIAL"))
            {
                Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Trial(k).Find(Quest)==null,"missing gate "+k);
                Environment.SetEnvironmentVariable(k,"1");
            }
            var catalog=Trial("enabled");
            Need(QuestCatalog.Load(basePath).Find(Quest)==null &&
                catalog.Find(Quest) is {IsTrial:true,Level:4},"isolated level 4 trial");
            var maps=Reimagined.Server.TerritoryCatalog.Load(root,false);
            var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
                Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
            var skills=JobData.LoadManifest(Path.Combine(root,"data/jobs"));
            var items=ItemCatalog.Load(Path.Combine(root,"data/original-client/items/items.json"));
            var starter=StarterData.Load(root);
            var site=Reimagined.Server.FieldTerritory.Stand(maps.FieldMaps[Zone].Collision,new(25.6908f,13.1063f,47.829f),1.5f,6f)
                ?? throw new InvalidDataException("65843 missing ground at fissure");
            int serial=0;
            Operation Op()=>new("ore-"+ ++serial,"test-owner",Who);
            foreach(var (job,choice) in new[]{("GLA",1603),("PGL",1682),("THM",2107)})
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
                s.GrantCareerExperience(Op(),job,Enumerable.Range(1,3).Sum(RunService.CareerExperienceToNext));
                var kit=skills.NativeItems.Where(x=>x.Slot is not null and not "soul" && x.RequiredLevel<=4 &&
                    x.ItemLevel<=5 && x.AllowedJobs.Contains(job) && (x.OccupiedSlots.Count==0 || x.Slot=="weapon"))
                    .GroupBy(x=>x.Slot).Select(g=>g.OrderByDescending(x=>x.ItemLevel).ThenBy(x=>x.SourceItemId).First()).ToArray();
                var weapon=kit.Single(x=>x.Slot=="weapon");
                foreach(var gear in kit.Where(x=>!weapon.OccupiedSlots.Contains(x.Slot!)))
                {
                    s.GrantEquipment(Op(),gear.Id);
                    s.Equip(Op(),gear.AsEquipment());
                }
                int zone=Zone;
                Vector3 feet=site;
                Reimagined.Server.FieldWorlds? field=null;
                QuestHost Host()=>new QuestHost(s,_=>Op(),Console.WriteLine,desired=>{
                    if(field==null) return;
                    field.SetQuestSpawns(Who,desired,true);
                    Need(field.QuestSpawnIssues.Count==0,string.Join(",",field.QuestSpawnIssues));
                })
                {
                    StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
                    OreTrial=true,OreActors=()=>field?.QuestMonsters(Who).Select(x=>x.Id) ?? []
                };
                var host=Host();
                QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==Quest);
                int Count(string key)=>Active().Counters.GetValueOrDefault(key);
                bool Place(int scene=1,int result=1,int item=2000212,int instance=3505674,bool cancel=false)
                {
                    var m=new JsonObject {["type"]="quest-op",["op"]="interact",["questId"]=Quest,["seq"]=1,
                        ["scene"]=scene,["result"]=result,["eventItem"]=item,["eobj"]=2000268,["instance"]=instance,
                        ["cancelled"]=cancel};
                    return (bool?)JsonSerializer.SerializeToNode(host.Handle(m))?["accepted"]==true;
                }
                Need(!s.QuestAccept(Op(),Quest,Issuer).Accepted,"missing prerequisite");
                s.QuestGrant(Op(),[69388]);
                Need(s.QuestAccept(Op(),Quest,Issuer).Accepted && Active().Seq==1 && Count("UI8BH")==1,"ore seeded");
                Need(!s.QuestInteract(Op(),Quest,2000268,3505674).Accepted && !Place(result:0) && !Place(cancel:true) &&
                    !Place(item:2000213) && !Place(scene:2) && !Place(instance:3505675),"invalid placement");
                zone=140;
                Need(!Place(),"wrong territory");
                zone=Zone;
                feet=default;
                Need(!Place(),"too far");
                feet=site;
                Need(Count("UI8BH")==1 && Count("UI8AL")==0 && s.QuestFieldSpawns(Op()).Count==0 &&
                     !s.QuestComplete(Op(),Quest,Issuer,choice).Accepted,"no spawns or credit before placement");
                HashSet<int> killed=[];
                foreach(var wave in new[]{1,2})
                {
                    field=new Reimagined.Server.FieldWorlds(maps,s,skills,travel,
                        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
                        id=>id==Zone?Path.Combine(root,"data/original-client/spawns/141.json"):null)
                        {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,
                         SpecRotations=true,NonceSource=()=>"ore-"+job+"-"+wave};
                    var career=s.GetCharacter("test-owner",Who).Career;
                    long tick=1;
                    field.EnterAt(career,Zone,site,0,tick);
                    if(wave==1)
                    {
                        Need(Place(),"confirmed placement");
                        Need(!s.QuestEventEnemyKill(Op(),Quest,3785131,575).Accepted &&
                             !s.QuestEventEnemyKill(Op(),Quest,3785130,0).Accepted &&
                             Count("UI8AL")==0,"future placement and wrong enemy rejected");
                    }
                    host.RefreshSpawns();
                    Need(!Place() && Count("UI8BH")==0 && Count("UI8AL")==killed.Count,"placement consumed once");
                    var expected=wave==1?Rows[..1]:Rows[1..];
                    var actors=new Dictionary<string,int>();
                    foreach(var monster in field.QuestMonsters(Who))
                    {
                        Need(QuestHost.TryEventIdentity(monster.Id,out var q,out var seq,out var row) &&
                            (q,seq,monster.BNpcNameId)==(Quest,1,575),"actor identity");
                        actors.Add(monster.Id,row);
                    }
                    Need(actors.Values.Order().SequenceEqual(expected),"placement set "+wave);
                    Need(!host.OnEnemyDefeated(575,"ambient-"+wave).Any() &&
                         !host.OnEnemyDefeated(575,"stale-"+wave,actors.Keys.First()+"0").Any() &&
                         Count("UI8AL")==killed.Count,"ambient or stale kill");
                    int seen=0;
                    while(tick<60*180 && actors.Count>0)
                    {
                        field.Tick(++tick);
                        if(tick%30==2)
                        {
                            var target=actors.Keys.First();
                            if(field.View(career,tick)!.Monsters.Any(m=>m.Id==target))
                                field.Command(career,Op(),"field-engage",JsonSerializer.SerializeToElement(new {targetId=target}),tick,out _);
                        }
                        foreach(var death in field.KillEvents.Skip(seen).ToArray())
                        {
                            seen++;
                            if(!actors.Remove(death.MonsterId,out var row)) continue;
                            var key=death.MonsterId+"-"+death.Generation;
                            Need(killed.Add(row) && host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Count==1 &&
                                !host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Any(),"distinct defeat "+row);
                            if(killed.Count<3)
                                Need(Active().Seq==1 && Count("UI8AL")==killed.Count &&
                                    !s.QuestComplete(Op(),Quest,Issuer,choice).Accepted,"partial kills");
                        }
                    }
                    Need(actors.Count==0 && killed.Count==(wave==1?1:3),"combat "+job+" wave "+wave);
                    Need(field.QuestMonsters(Who).Count==(wave==1?2:0),"next wave or clear");
                    field.Leave(Who,"finished",tick);
                    field=null;
                    s=Load();
                    host=Host();
                    Need(Active().Seq==(wave==1?1:255) && Count("UI8BH")==0,"persisted phase");
                    Console.WriteLine($"PASS 65843 {job} wave={wave} kills={killed.Count} ticks={tick} reload");
                }
                Need(killed.SetEquals(Rows) && !s.QuestComplete(Op(),Quest,Issuer,-1).Accepted,"choice required");
                var paid=s.QuestComplete(Op(),Quest,Issuer,choice);
                Need(paid.Accepted && paid.Reward is {Gil:0,Exp:>0} &&
                    paid.Reward.Items.Contains(new QuestRewardItemDef(choice,1)),"chosen reward "+choice);
                s=Load();
                Need(s.GetQuestSnapshot(Op()).Completed.Contains(Quest) && s.QuestFieldSpawns(Op()).Count==0 &&
                    !s.QuestComplete(Op(),Quest,Issuer,choice).Accepted,"reward persisted once");
                Console.WriteLine($"PASS 65843 {job} three kills, reward={choice}, reload");
            }
        }
        finally {foreach(var (k,v) in previous) Environment.SetEnvironmentVariable(k,v);}
    }
}
