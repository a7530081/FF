// Offline WhiteTrailRun and MissionRun from takeover3/arr-city-rules.
// Only standalone mode grants the 66726 prerequisite and a level 50 test kit.
// Each target is approached with a test position, then defeated in FieldWorld.
using Reimagined.Runs;
using Reimagined.OriginalFront;
using System.Text.Json;
using System.Text.Json.Nodes;

try
{
var root=Directory.GetCurrentDirectory();
var join=args.Length==2 && args[0]=="--relay" && Guid.TryParseExact(args[1],"N",out _);
if(args.Length!=0 && !join) throw new ArgumentException("expected --relay and a fixture nonce");
var relay=join?Path.Combine(root,"work","codex","cache","arr-route-host","relay-"+args[1]):null;
if(relay!=null && (!Directory.Exists(relay) || new DirectoryInfo(relay).Attributes.HasFlag(FileAttributes.ReparsePoint)))
    throw new InvalidDataException("missing synthetic relay");
var sandbox=Directory.CreateDirectory(Path.Combine(AppContext.BaseDirectory,"fixture-"+Guid.NewGuid().ToString("N"))).FullName;
foreach(var flag in Environment.GetEnvironmentVariables().Keys.Cast<string>().Where(k=>k.StartsWith("OF_")).ToArray())
    Environment.SetEnvironmentVariable(flag,null);
var itemsPath = Path.Combine(root, "data/original-client/items/items.json");
var items = ItemCatalog.Load(itemsPath);
var starter = StarterData.Load(root);
var shops = ShopCatalog.Load(Path.Combine(root, "data/original-client/items/shops.json"), itemsPath);
var skills = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
shops.RegisterWeapons(items,skills);
var original = Path.Combine(root, "data/original-client/quests/playable.json");
int token = 0;
Operation Op() => new("trail-" + ++token,"test-owner","test-character");
void Yes(QuestOutcome action, string label) => Need(action.Accepted, $"{label}: {action.Reason}");
void No(QuestOutcome action, string label) => Need(!action.Accepted, label);
int asserts=0,reloads=0;
void Need(bool ok,string why) { if(!ok) throw new InvalidDataException(why); asserts++; }
var plain=QuestCatalog.Load(original);
string[] gates=["OF_WHITE_TRAIL","OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_RANGE",
    "OF_QUEST_RANGE_FALLBACK","OF_QUEST_VARS_SEED"];
foreach(var key in gates) Environment.SetEnvironmentVariable(key,"1");
Environment.SetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER","1");
Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","66728");
QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
    Path.Combine(sandbox,"trail-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
foreach(var key in gates.Append("OF_QUEST_VARS_COMPLETE"))
{
    var old=Environment.GetEnvironmentVariable(key);
    Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
    Need(Read(key).Find(66728)==null,"unsafe WhiteTrail "+key);
    Environment.SetEnvironmentVariable(key,old);
}
var cat=Read("on");
void CheckSavedReward(RunService service,QuestCatalog catalog,int quest,InventorySnapshot before,int choice=-1)
{
    var rewards=catalog.Find(quest)!.Rewards;
    var after=service.GetInventorySnapshot(Op());
    Need(after.Gil-before.Gil==rewards.Gil,"saved gil "+quest);
    var expected=rewards.Items.ToList();
    if(choice>=0) expected.Add(rewards.OptionalItems[choice]);
    else Need(rewards.OptionalItems.Count==0,"missing choice "+quest);
    foreach(int item in expected.Concat(rewards.OptionalItems).Select(x=>x.ItemId).Distinct())
    {
        int Count(InventorySnapshot bag)=>bag.Slots.Where(x=>x.ItemId==item).Sum(x=>x.Quantity);
        Need(Count(after)-Count(before)==expected.Where(x=>x.ItemId==item).Sum(x=>x.Count),
            $"saved item {quest}/{item} choice={choice}");
    }
}
RunService CheckedReport(RunService service,QuestCatalog catalog,int id,int npc,int choice,string label,Func<RunService> resume)
{
    var before=service.GetInventorySnapshot(Op());
    Yes(service.QuestComplete(Op(),id,npc,choice),label);

    var saved=resume();
    CheckSavedReward(saved,catalog,id,before,choice);
    static string Progress(RunService svc) => System.Text.Json.JsonSerializer.Serialize(
        svc.GetCharacter("test-owner","test-character").Career.Progress);
    var paid = Progress(saved);
    No(saved.QuestComplete(Op(),id,npc,choice),"duplicate report "+id);
    Need(Progress(saved)==paid,"duplicate experience "+id);
    saved=resume();
    CheckSavedReward(saved,catalog,id,before,choice);
    Need(Progress(saved)==paid,"persisted duplicate experience "+id);
    Console.WriteLine($"PASS saved report {id} choice={choice}");
    return saved;
}
var manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
void EquipTrialKit(RunService s,string job,int level)
{
    var kit=skills.NativeItems.Where(x=>x.Slot is not null and not "soul" && x.RequiredLevel<=level &&
        x.ItemLevel<=level && x.AllowedJobs.Contains(job) && (x.OccupiedSlots.Count==0 || x.Slot=="weapon"))
        .GroupBy(x=>x.Slot).Select(g=>g.OrderByDescending(x=>x.ItemLevel).ThenBy(x=>x.SourceItemId).First()).ToArray();
    var weapon=kit.Single(x=>x.Slot=="weapon");
    foreach(var item in kit.Where(x=>!weapon.OccupiedSlots.Contains(x.Slot!)))
    {
        s.GrantEquipment(Op(),item.Id);
        s.Equip(Op(),item.AsEquipment());
    }
}
Reimagined.Server.FieldWorlds WesternWorld(RunService s,string job,int territory=140)
{
    var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
        Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
    return new(manorMaps,s,skills,travel,
        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
        area=>area==territory?Path.Combine(root,$"data/original-client/spawns/{territory}.json"):null)
        {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,SpecRotations=true,
         NonceSource=()=>"western-"+job+"-"+Op().Id};
}

string ConfirmFieldDeath(RunService s, Reimagined.Server.FieldWorlds field, QuestHost host,
    string job, System.Numerics.Vector3 feet, int q, int seq, int row, int name, int zone=140)
{
    const string actor="test-character";
    long tick=1;
    var career=s.GetCharacter("test-owner",actor).Career;
    field.EnterAt(career,zone,feet,0,tick);
    host.RefreshSpawns();
    Need(field.QuestSpawnIssues.Count==0,string.Join(",",field.QuestSpawnIssues));
    var mob=field.QuestMonsters(actor).Single(m=>QuestHost.TryEventIdentity(m.Id,out var id,out var step,out var level)
        && (id,step,level,m.BNpcNameId)==(q,seq,row,name));
    No(s.QuestEventEnemyKill(Op(),q,row,name),"direct kill");
    Need(!host.OnEnemyDefeated(name,"live",mob.Id).Any(),"live "+row);
    Need(!host.OnEnemyDefeated(name,"ambient").Any(),"ambient "+row);
    bool killed=false;
    int seen=0;
    while(tick<60*180 && !killed)
    {
        field.Tick(++tick);
        if(tick%30==2 && field.View(career,tick)!.Monsters.Any(m=>m.Id==mob.Id))
            field.Command(career,Op(),"field-engage",JsonSerializer.SerializeToElement(new {targetId=mob.Id}),tick,out _);
        foreach(var death in field.KillEvents.Skip(seen).ToArray())
        {
            seen++;
            if(death.MonsterId!=mob.Id) continue;
            var key=death.MonsterId+"-"+death.Generation;
            Need(!host.OnEnemyDefeated(999,key+"-bad",death.MonsterId).Any() &&
                host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Count==1 &&
                !host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Any(),"one confirmed defeat "+row);
            killed=true;
        }
    }
    Need(killed,"western field death "+q+" "+job+" "+row);
    field.Leave(actor,"western-return",tick);
    return mob.Id;
}

// Bind the internal test initializers used by the original in-assembly suite.
static void Bind(QuestHost host,string name,object value) =>
    (typeof(QuestHost).GetProperty(name,System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic)
        ?? throw new MissingMemberException(name)).SetValue(host,value);
QuestCatalog MissionCatalog()
{
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","69415");
    QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,"mission-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    Environment.SetEnvironmentVariable("OF_SCENES_NEW","0");
    Need(Read("off").Find(69415)==null && plain.Find(69415)==null,"mission off");
    Environment.SetEnvironmentVariable("OF_SCENES_NEW","1");
    var cat=Read("on");
    Need(cat.Find(69415) is {IsTrial:true},"mission trial");
    var log=new ClientQuestLog();
    log.Completed.Add(69414);
    log.Active.Add(66881,new QuestProgress {Seq=1});
    var rules=new QuestRules(cat);
    Need(rules.AcceptBlock(log,cat.Find(69415)!,"PGL",50,2)=="legacy-mission-active","legacy active blocks mission");
    log.Active.Clear();
    log.Completed.Add(66881);
    Need(rules.AcceptBlock(log,cat.Find(69415)!,"PGL",50,2)==null,"completed legacy allowed");
    return cat;
}

void MissionRun(string job,QuestCatalog catalog,int choice,Func<RunService> resume)
{
    var s=resume();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(69414),"mission handoff");
    int zone=351;
    var feet=new System.Numerics.Vector3(1.043f,-2,-45.766f);
    QuestHost Host()
    {
        var h=new QuestHost(s,_=>Op(),Console.WriteLine)
            {CurrentTerritory=()=>zone,FieldPosition=()=>zone==140?feet:null};
        Bind(h,"TownPosition",new Func<System.Numerics.Vector3?>(()=>zone==351?feet:null));
        return h;
    }
    var host=Host();
    JsonNode? reward=null;
    bool Send(string op,int seq,int npc,int site,int scene,int pick=-1,bool cancel=false)
    {
        var reply=JsonSerializer.SerializeToNode(host.Handle(new JsonObject{["type"]="quest-op",["op"]=op,
            ["questId"]=69415,["seq"]=seq,["npc"]=npc,["instance"]=site,["scene"]=scene,
            ["result"]=1,["choice"]=pick,["cancelled"]=cancel}));
        reward=reply?["reward"];
        return (bool?)reply?["accepted"]==true;
    }
    Need(!Send("accept",0,1007724,4498513,0,cancel:true) && Send("accept",0,1007724,4498513,0),"mission accept");
    zone=140;
    Need(!Send("talk",1,1008595,4620020,2),"mission distance");
    feet=new(79.611f,46.311f,-251.668f);
    Need(!Send("talk",1,1008595,4620020,3) && Send("talk",1,1008595,4620020,2),"mission first");
    s=resume();
    host=Host();
    feet=new(59.617f,45.145f,-215.9f);
    Need(!Send("talk",2,1002058,3629824,4) && Send("talk",2,1002058,3629823,4),"mission Fufulupa");
    feet=new(57.693f,44.999f,-220.918f);
    bool Pay(int pick,int scene=7)=>Send("complete",255,1008597,4620221,scene,pick);
    var before=s.GetInventorySnapshot(Op());
    Need(!Pay(-1) && !Pay(4) && !Pay(choice,5) && !Pay(choice,6) && Pay(choice),"mission report");
    int expected=new[]{6237,6238,6239,5825}[choice];
    Need((long?)reward?["gil"]==1220 && reward?["items"] is JsonArray {Count:1} grants &&
        (int?)grants[0]?["item"]==expected && (int?)grants[0]?["qty"]==(choice==3?2:1) &&
        (bool?)reward?["loot"]?["accepted"]==true,"mission reward "+reward);
    s=resume();
    host=Host();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(69415) && !Pay(choice),"mission persisted");
    CheckSavedReward(resume(),catalog,69415,before,choice);
    Console.WriteLine($"PASS Mission {job} choice={choice}");
}

void WhiteTrailRun(string job,int index,Func<RunService> resume)
{
    var s=resume();
    const int q=66728;
    const string actor="test-character";
    Yes(s.QuestAccept(Op(),66727,1006751),"accept 66727");
    No(s.QuestComplete(Op(),66727,1006693,-1),"missing report");
    Yes(s.QuestTalk(Op(),66727,1003027),"council");
    s=resume();
    s=CheckedReport(s,cat,66727,1006693,-1,"council",resume);
    No(s.QuestAccept(Op(),69414,1006693),"no skipping 66728");
    int zone=212;
    var start=new System.Numerics.Vector3(39.315f,1.215f,.823f);
    var feet=start;
    Reimagined.Server.FieldWorlds? field=null;
    QuestHost Host()
    {
        var h=new QuestHost(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
            {StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>zone==140?feet:null};
        Bind(h,"TownPosition",new Func<System.Numerics.Vector3?>(()=>zone==212?feet:null));
        Bind(h,"WhiteTrailTrial",true);
        Bind(h,"WhiteTrailCorpses",new Func<IEnumerable<string>>(()=>field?.QuestMonsters(actor)
            .Where(m=>m.State=="Dead").Select(m=>m.Id)??[]));
        return h;
    }
    var host=Host();
    void Reload(){s=resume();host=Host();}
    QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
    JsonNode? reward=null;
    bool Send(string op,int seq,int npc,int place,int scene,bool cancel=false,int result=1)
    {
        var req=new JsonObject{["type"]="quest-op",["questId"]=q,["op"]=op,["seq"]=seq,["npc"]=npc,
            ["instance"]=place,["scene"]=scene,["result"]=result,["choice"]=-1,["cancelled"]=cancel};
        if(op=="range"){req["listener"]=5000000;req["levelRow"]=place;}
        var reply=JsonSerializer.SerializeToNode(host.Handle(req));
        reward=reply?["reward"];
        return (bool?)reply?["accepted"]==true;
    }
    bool Report()=>Send("complete",255,1006693,4497337,34);
    bool Stranger()=>Send("talk",7,1007751,4504923,30);
    Need(!Send("accept",0,1006693,4497337,0,true) && Send("accept",0,1006693,4497337,0),"trail offer");
    feet=new(-2.823f,-3,-56.225f);
    Need(!Send("talk",1,1007478,4330030,3) && Send("talk",1,1007478,4330030,2),"Urianger");
    zone=140;
    int total=0;
    foreach(var (seq,range,scene,centre,rows) in new (int,int,int,System.Numerics.Vector3,(int row,int name)[])[]{
        (2,4502916,4,new(-459.174f,24.43f,-371.367f),[]),
        (3,4502918,9,new(-470.731f,22.712f,-439.574f),[(4502922,692),(4502923,692),(4502924,692)]),
        (4,4502919,14,new(-386.752f,30.223f,-500.925f),[(4502925,693)]),
        (5,4502920,19,new(-367.219f,16.521f,-628.392f),[(4502927,694),(4502928,694)]),
        (6,4502921,24,new(-327.528f,14.765f,-782.975f),[(4502929,695),(4502930,695),(4502931,697),(4502932,697)])})
    {
        bool Reach(int offset=0,bool cancel=false)=>Send("range",seq,0,range+offset,scene,cancel);
        Reload();
        Need(Entry().Seq==seq && !s.QuestFieldSpawns(Op()).Any(),"dormant "+seq);
        feet=centre+new System.Numerics.Vector3(10,0,0);
        Need(!Reach(),"far "+seq);
        feet=centre;
        Need(!Reach(1) && !Reach(cancel:true) && !Stranger() && Reach() && !Reach(),"one trigger "+seq);
        Reload();
        if(seq==2){Need(Entry().Seq==3,"opening");continue;}
        var pending=rows.ToList();
        if(index%2==1) pending.Reverse();
        while(pending.Count>0)
        {
            Need(Entry().Counters.GetValueOrDefault("UI8AL")==rows.Length-pending.Count &&
                Entry().Vars[0]==rows.Length-pending.Count,"trail counter "+seq);
            var desired=s.QuestFieldSpawns(Op());
            Need(Entry().Seq==seq && desired.Select(d=>((int)d.LayoutInstanceId,d.BNpcNameId)).Order()
                .SequenceEqual(pending.Order()),"pending "+seq+" "+pending.Count);
            var (row,name)=pending[0];
            var spawn=desired.Single(d=>d.LayoutInstanceId==row);
            feet=new((float)spawn.X,(float)spawn.Y,(float)spawn.Z);
            field=WesternWorld(s,job);
            string dead=ConfirmFieldDeath(s,field,host,job,feet,q,seq,row,name);
            field=null;
            pending.RemoveAt(0);
            total++;
            Reload();
            Need(!host.OnEnemyDefeated(name,"stale",dead).Any() &&
                Entry().Seq==(pending.Count==0?seq+1:seq),"single progress "+row);
        }
    }
    feet=new(-325.185f,14.694f,-784.359f);
    Need(total==10 && Stranger() && !Stranger() && !Report(),"stranger");
    zone=212;
    feet=start;
    var before=s.GetInventorySnapshot(Op());
    Need(Report() && (long?)reward?["gil"]==2642 && !Report(),"trail paid once");
    Reload();
    Need(!Report(),"trail duplicate after reload");
    CheckSavedReward(s,cat,q,before);
    Yes(s.QuestAccept(Op(),69414,1006693),"69414 accept");
    No(s.QuestHandOver(Op(),69414,1010954),"wrong manual recipient");
    Yes(s.QuestHandOver(Op(),69414,1007478),"manual");
    s=resume();
    No(s.QuestHandOver(Op(),69414,1007478),"manual once");
    Yes(s.QuestTalk(Op(),69414,1010954),"Tataru");
    s=CheckedReport(s,cat,69414,1007724,-1,"Rising Stones",resume);
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(69414),"69414 persisted");
    Console.WriteLine($"PASS WhiteTrail {job} through 69414, 10 field kills");
}
var mission=MissionCatalog();
var offline=join?QuestCatalog.LoadOfflineContinuation(root):null;
string[] jobs=["THM","GLA","PGL","LNC","ARC","CNJ","MRD","ACN"];
for(int i=0;i<jobs.Length;i++)
{
    var job=jobs[i];
    string path=Path.Combine(relay??sandbox,job+".json");
    if(join) Need(File.Exists(path) && !File.GetAttributes(path).HasFlag(FileAttributes.ReparsePoint),"missing relay file");
    RunService? current=null;
    var activeCatalog=offline??cat;
    RunService Resume()
    {
        current?.Dispose();
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",activeCatalog==mission?"69415":activeCatalog==cat?"66728":null);
        reloads++;
        // Match the production save mode across all catalog changes.
        current=new RunService(skills,path,saveMode:SaveMode.Deferred);
        current.AttachItems(items,starter);
        current.AttachQuests(activeCatalog,shops);

        return current;
    }
    try
    {
        var service=Resume();
        if(join)
        {
            var saved=service.GetQuestSnapshot(Op());
            Need(service.GetCharacter("test-owner","test-character").Career.SelectedJobId==job &&
                new[]{70058,66711,69410,69411,69412,69413,66725,66726}.All(saved.Completed.Contains) &&
                !saved.Active.Any() && !saved.Completed.Contains(66727),"dawn handoff");
            No(service.QuestComplete(Op(),66726,offline!.Find(66726)!.ReceiverNpc,-1),"previous receipt after restart");
        }
        else
        {
            service.CreateCharacter(Op(),job);
            service.GrantCareerExperience(Op(),job,Enumerable.Range(1,49).Sum(RunService.CareerExperienceToNext));
            EquipTrialKit(service,job,50);
            No(service.QuestAccept(Op(),66727,1006751),"needs 66726");
            service.QuestGrant(Op(),[66726]);
        }
        activeCatalog=mission;
        No(Resume().QuestAccept(Op(),69415,1007724),"needs 69414");
        activeCatalog=cat;
        WhiteTrailRun(job,i,Resume);
        activeCatalog=mission;
        MissionRun(job,mission,i%4,Resume);
        var snap=Resume().GetQuestSnapshot(Op());
        Need(new[]{66726,66727,66728,69414,69415}.All(snap.Completed.Contains) && !snap.Active.Any(),"four reports persisted");
    }
    finally {current?.Dispose();}
}
Console.WriteLine($"PASS {jobs.Length} jobs, {asserts} checks, {reloads} store opens");
return 0;
}
catch(Exception e) { Console.Error.WriteLine(e); return 1; }
