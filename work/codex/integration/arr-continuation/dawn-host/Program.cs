// Derived from takeover3/arr-city-rules CheckDawn and ChaseRun.
// Synthetic level 50 with 70058 granted. Field combat at the supplied test position.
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
Operation Op() => new("dawn-" + ++token,"test-owner","test-character");
void Yes(QuestOutcome action, string label) => Need(action.Accepted, $"{label}: {action.Reason}");
void No(QuestOutcome action, string label) => Need(!action.Accepted, label);
int asserts=0,reloads=0;
void Need(bool ok,string why) { if(!ok) throw new InvalidDataException(why); asserts++; }
var plain=QuestCatalog.Load(original);
string[] flags=["OF_CHASE","OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_RANGE",
    "OF_QUEST_RANGE_FALLBACK","OF_QUEST_VARS_SEED"];
var allFlags=flags.Concat(new[]{"OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER"}).ToArray();
foreach(var key in allFlags) Environment.SetEnvironmentVariable(key,"1");
Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","69410");
QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
    Path.Combine(sandbox,"chase-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
foreach(var key in flags.Append("OF_QUEST_VARS_COMPLETE"))
{
    var old=Environment.GetEnvironmentVariable(key);
    Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
    Need(Read(key).Find(69410)==null,"unsafe Chase "+key);
    Environment.SetEnvironmentVariable(key,old);
}
var cat=Read("on");
Need(plain.Find(69410)==null && cat.Find(69410) is {IsTrial:true},"Chase opt-in");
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
static string[] SpeechOrders()=>["agm","amg","gam","gma","mag","mga"];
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
void Dawn(string job,int westChoice,string order,Func<RunService> resume)
{
    var s=resume();
    const int dawn=66711,dawnMinfilia=1006693,alphinaud=1007722;
    No(s.QuestAccept(Op(),dawn,dawnMinfilia),"missing 70058");
    s.QuestGrant(Op(),[70058]);
    s=resume();
    Yes(s.QuestAccept(Op(),dawn,dawnMinfilia),"2.1 after finale reload");
    int[] speakers=[1007533,1007534,1007531,1007530,1007478];
    int shift=westChoice;
    if(order[1]>order[2]) Array.Reverse(speakers);
    for(int visit=0;visit<speakers.Length;visit++)
    {
        int speaker=speakers[(visit+shift)%speakers.Length];
        No(s.QuestComplete(Op(),dawn,alphinaud,westChoice),"2.1 needs five distinct talks");
        Yes(s.QuestTalk(Op(),dawn,speaker),"2.1 interview "+speaker);
        if(visit==2) s=resume();
        No(s.QuestTalk(Op(),dawn,speaker),"2.1 no repeat interview");
        Need(s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==dawn).Seq==(visit==4?255:1),"2.1 interview threshold");
    }
    No(s.QuestComplete(Op(),dawn,alphinaud,-1),"2.1 needs reward choice");
    No(s.QuestAccept(Op(),69410,1006693),"needs 66711");
    s=CheckedReport(s,cat,dawn,alphinaud,westChoice,"Dawn",resume);
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(dawn),"Dawn persisted");
}
void ChaseRun(string job,int index,Func<RunService> resume)
{
    const int search=69410;
    const string actor="test-character";
    var s=resume();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(66711),"Dawn persisted");
    EquipTrialKit(s,job,50);
    int zone=212;
    var feet=new System.Numerics.Vector3(39.315f,1.215f,.823f);
    Reimagined.Server.FieldWorlds? field=null;
    QuestHost Host()
    {
        var h=new QuestHost(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
        {
            StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>zone==137?feet:null
        };
        // The original suite compiles in the host assembly. Bind its three internal
        // initializer properties here without changing the production API.
        void Bind(string name,object value) =>
            (typeof(QuestHost).GetProperty(name,System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic)
                ?? throw new MissingMemberException(name)).SetValue(h,value);
        Bind("ChaseTrial",true);
        Bind("TownPosition",new Func<System.Numerics.Vector3?>(()=>zone==212?feet:null));
        Bind("ChaseCorpses",new Func<IEnumerable<string>>(()=>field?.QuestMonsters(actor)
            .Where(m=>m.State=="Dead").Select(m=>m.Id)??[]));
        return h;
    }
    var host=Host();
    void Reload(){s=resume();host=Host();}
    QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==search);
    JsonNode? reward=null;
    bool Send(string op,int seq,int npc,int place,int scene,int choice=-1,bool cancel=false,int result=1)
    {
        var req=new JsonObject{["type"]="quest-op",["questId"]=search,["op"]=op,["seq"]=seq,["npc"]=npc,
            ["instance"]=place,["scene"]=scene,["result"]=result,["choice"]=choice,["cancelled"]=cancel};
        if(op=="range") req["listener"]=5000000;
        var reply=JsonSerializer.SerializeToNode(host.Handle(req));
        reward=reply?["reward"];
        return (bool?)reply?["accepted"]==true;
    }
    bool Search(int place=8308399)=>Send("range",5,0,place,8);
    bool Rescue()=>Send("talk",6,1007738,4500963,13);
    bool Report(int choice)=>Send("complete",255,1007752,4497680,14,choice);
    Need(!Send("accept",0,1006693,4497337,0,cancel:true) && Send("accept",0,1006693,4497337,0),"chase offer");
    feet=new(2.515f,0,4.593f);
    Need(Send("talk",1,1007722,4497327,2),"briefing");
    zone=137;
    feet=new(619.017f,23.885f,455.121f);
    Need(!Send("talk",2,1032973,4258385,4) && Send("talk",2,1006273,4258385,3),"landing");
    int mask=0;
    foreach(int slot in index%2==0?new[]{0,1}:new[]{1,0})
    {
        feet=slot==0?new(-116.561f,86.052f,-5.846f):new(-25.841f,71.754f,-36.776f);
        bool Ask(int delta=0)=>Send("talk",3,slot==0?1006309:1006306,(slot==0?4258213:4258196)+delta,5+slot);
        Need(!Ask(1) && Ask() && !Ask(),"Chase interview "+slot);
        mask|=1<<slot;
        Reload();
        var e=Entry();
        Need(mask==3?e.Seq==4:e.Seq==3 && e.Counters["chaseMask"]==mask && e.Vars[0]==1 && !Ask(),"interviews persisted");
    }
    feet=new(10.635f,71.478f,-16.595f);
    Need(Send("talk",4,1006305,4258062,7) && !Search() && Entry().Counters["chaseStarted"]==0,"dormant chase");
    var centre=new System.Numerics.Vector3(26.998f,54.107f,486.18f);
    feet=centre+new System.Numerics.Vector3(5.4f,0,5.4f);
    Need(!Search(),"outside cylinder radius");
    feet=centre+new System.Numerics.Vector3(0,2.1f,0);
    Need(!Search(),"above cylinder");
    feet=centre;
    zone=138;
    Need(!Search(),"wrong territory");
    zone=137;
    Need(!Search(4500972) && !Rescue() && !Send("talk",5,1007738,4500963,8) &&
        s.QuestFieldSpawns(Op()).Count==0 && Search() && !Search(),"range trigger once");
    Reload();
    Need(!Rescue() && Entry().Counters["chaseStarted"]==1 && s.QuestFieldSpawns(Op()).Count==1,"enemy survives reload");
    feet=new(24.234f,53.235f,487.526f);
    var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
        Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
    Reimagined.Server.FieldWorlds World()=>new(manorMaps,s,skills,travel,
        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
        area=>area==137?Path.Combine(root,"data/original-client/spawns/137.json"):null)
        {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,SpecRotations=true,
         NonceSource=()=>"chase-"+job+"-"+Op().Id};
    field=World();
    long tick=1;
    var career=s.GetCharacter("test-owner",actor).Career;
    field.EnterAt(career,zone,feet,0,tick);
    host.RefreshSpawns();
    Need(field.QuestSpawnIssues.Count==0 && !Search(),string.Join(",",field.QuestSpawnIssues));
    var mob=field.QuestMonsters(actor).Single();
    Need(QuestHost.TryEventIdentity(mob.Id,out var q,out var step,out var row) &&
        (q,step,row,mob.BNpcNameId)==(search,5,4500980,687),"enemy identity");
    No(s.QuestEventEnemyKill(Op(),search,row,687),"direct kill");
    Need(!host.OnEnemyDefeated(687,"ambient").Any() && !host.OnEnemyDefeated(687,"wrong",mob.Id+"0").Any() &&
        !host.OnEnemyDefeated(687,"live",mob.Id).Any() && !host.OnEnemyDefeated(34,"wrong-name",mob.Id).Any() && Entry().Seq==5,"no unrelated kills");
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
            Need(host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Count==1 &&
                !host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Any(),"one confirmed defeat");
            killed=true;
        }
    }
    Need(killed && Entry().Seq==6 && field.QuestMonsters(actor).Count==0,"Chase field death "+job);
    field.Leave(actor,"chase-return",tick);
    field=null;
    Reload();
    feet=new(29.142f,54.013f,484.966f);
    Need(!Search() && Rescue() && !Rescue() && Entry().Seq==255 && !Report(0),"rescued");
    feet=new(-35.09f,70.345f,4.057f);
    int choice=index%4;
    var before=s.GetInventorySnapshot(Op());
    Need(!Report(-1) && !Report(4) && Report(choice) && (long?)reward?["gil"]==2642 &&
        !Report(choice),"chase reward once");
    Reload();
    CheckSavedReward(s,cat,search,before,choice);
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(search),"chase persisted");
    foreach(var (id,issuer,targets,receiver) in new (int,int,int[],int)[]{
        (69411,1007739,[],1006693),(69412,1006693,[1006693],1006530),
        (69413,1006530,[1003785,1006693],1000168),(66725,1000168,[1003027],1000692)})
    {
        s=resume();
        Yes(s.QuestAccept(Op(),id,issuer),"post-Chase accept "+id);
        foreach(int npc in targets)
        {
            No(s.QuestComplete(Op(),id,receiver,choice),"no skipped interview "+id);
            Yes(s.QuestTalk(Op(),id,npc),"post-Chase interview "+id);
        }
        if(id==69412)
        {
            No(s.QuestComplete(Op(),id,receiver,choice),"require relocation proposal");
            No(s.QuestHandOver(Op(),id,issuer),"wrong relocation recipient");
            Yes(s.QuestHandOver(Op(),id,receiver),"deliver relocation proposal");
            s=resume();
            // A confirmed delivery must survive reload without another handover.
        }
        No(s.QuestComplete(Op(),id,receiver,-1),"reward selection "+id);
        s=CheckedReport(s,cat,id,receiver,choice,"post-Chase report "+id,resume);
        No(s.QuestComplete(Op(),id,receiver,choice),"no duplicate "+id);
    }
    Need(resume().GetQuestSnapshot(Op()).Completed.Contains(66725),"Mog persisted");
    Console.WriteLine($"PASS Chase {job} order={index%2} choice={choice} through 66725");
}
// Replay the existing stage-receipts escort contract without granting its prerequisite.
var offline=QuestCatalog.LoadOfflineContinuation(root);
void Escort(RunService s,Func<RunService> restart)
{
    const int id=66726,cfc=66,area=1067,contentId=20011;
    const string owner="test-owner",character="test-character";
    var contracts=new DutyQuestResults(Path.Combine(root,"data/original-client/duties/result-contracts"));
    void Check(bool ok,string why)=>Need(ok,why);
    void Yes(QuestOutcome result)=>Need(result.Accepted,result.Reason ?? "escort");
    var row=offline.Find(id)!;
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(66725),"missing prior report");
    Yes(s.QuestAccept(Op(),id,row.IssuerNpc));
    No(s.QuestDutyCleared(Op(),cfc),"raw clear");
    No(s.QuestComplete(Op(),id,row.ReceiverNpc,-1),"early report");
    Yes(s.QuestTalk(Op(),id,1008275));
    Check(!s.QuestRange(Op(),id,4500856,152,new(0,0,0)).Accepted,"outside pier");
    Yes(s.QuestRange(Op(),id,4500856,152,new(-544.05f,12.72f,63.53f)));
    Yes(s.QuestTalk(Op(),id,1008276));
    var escort=new MoogleEscort();
    var station=new RunService.FieldStation(owner,character,id,1,4,152);
    MoogleEscort.Attempt Start(long number)=>s.BindEscort(Op(),escort,station with {Attempt=number},
        1008276,4491855,4515258,"guard") ?? throw new InvalidDataException("escort binding");
    var interrupted=Start(1);
    s=restart();
    Check(!s.EscortContact(Op(),escort,interrupted,true,true,2003347,4550125).Accepted,"escort expired after restart");
    escort=new MoogleEscort();
    var lost=Start(2);
    Check(!s.EscortContact(Op(),escort,lost,false,true,2003347,4550125).Accepted,"not reached");
    Check(!s.EscortContact(Op(),escort,lost,true,false,2003347,4550125).Accepted,"lost");
    var retry=Start(3);
    Check(!s.EscortContact(Op(),escort,lost,true,true,2003347,4550125).Accepted,"stale escort");
    Yes(s.EscortContact(Op(),escort,retry,true,true,2003347,4550125));
    Yes(s.QuestTalk(Op(),id,1008277));
    Yes(s.QuestInteract(Op(),id,2003046,4516242));
    var data=JsonNode.Parse(File.ReadAllBytes(root+$"/data/original-client/duties/cfc-{cfc}.json"))!["duty"]!;
    var trialDef=new DutyDef((int)data["cfc"]!,"offline",(int)data["territoryType"]!,
        (int)data["totalPlayers"]!,(int)data["levelRequired"]!,(int)data["levelSync"]!,
        (int)data["timeLimitMin"]!,(int)data["unlock"]!["msqQuest"]!["id"]!,[],[],null,null,0)
        { InstanceContentRow=(int)data["instanceContentRow"]! };
    DutySession AttemptTrial()=>new(trialDef,72,DutyParty.Plan(8,"damage")!,(0,0,0,0,0));
    var bad=AttemptTrial();
    bad.Party.RemoveAt(1);
    Check(!s.RegisterOfflineTrial(Op(),bad),"undersized refused");
    var stale=AttemptTrial();
    var current=AttemptTrial();
    Check(s.RegisterOfflineTrial(Op(),stale) && stale.Enter(1)==null &&
        stale.DirectorCleared(72,area,contentId),"old session");
    Check(s.RegisterOfflineTrial(Op(),current) && current.Enter(2)==null,"new session");
    Check(!s.ClearOfflineTrial(Op(),stale,contracts,area,72).Accepted &&
        !current.DirectorCleared(72,area,cfc) && current.DirectorCleared(72,area,contentId),"session binding");
    Check(!s.ClearOfflineTrial(Op(),current,contracts,area,73).Accepted,"instance binding");
    Yes(s.ClearOfflineTrial(Op(),current,contracts,area,72));
    Check(!s.ClearOfflineTrial(Op(),current,contracts,area,72).Accepted && current.Leave()==null,"one result");
    No(s.ReturnOffline66(Op(),contracts,72,1067),"wrong return");
    Yes(s.ReturnOffline66(Op(),contracts,72,152));
    Yes(s.QuestComplete(Op(),id,row.ReceiverNpc,-1));
}
string[] jobs=["THM","GLA","PGL","LNC","ARC","CNJ","MRD","ACN"];
for(int i=0;i<jobs.Length;i++)
{
    var job=jobs[i];
    string path=Path.Combine(relay??sandbox,job+".json");
    RunService? current=null;
    var activeCatalog=cat;
    RunService Resume()
    {
        current?.Dispose();
        reloads++;
        // Match OriginalFront.Program. Escort and trial bindings are session-only.
        current=new RunService(skills,path,saveMode:SaveMode.Deferred);
        current.AttachItems(items,starter);
        current.AttachQuests(activeCatalog,shops);
        if(activeCatalog==offline) current.AttachQuestRange(QuestRangeTable.Load(root));
        return current;
    }
    try
    {
        var service=Resume();
        if(join)
        {
            var saved=service.GetQuestSnapshot(Op());
            Need(service.GetCharacter("test-owner","test-character").Career.SelectedJobId==job &&
                new[]{70057,66573,69408,69409,70058,66711}.All(saved.Completed.Contains) &&
                !saved.Active.Any() && !saved.Completed.Contains(69410),"finale handoff");
            No(service.QuestComplete(Op(),66711,1007722,i%4),"previous receipt after restart");
        }
        else
        {
            service.CreateCharacter(Op(),job);
            service.GrantCareerExperience(Op(),job,Enumerable.Range(1,49).Sum(RunService.CareerExperienceToNext));
            Dawn(job,i%4,SpeechOrders()[i%6],Resume);
        }
        ChaseRun(job,i,Resume);
        var snap=Resume().GetQuestSnapshot(Op());
        Need(new[]{70058,66711,69410,69411,69412,69413,66725}.All(snap.Completed.Contains) && !snap.Active.Any(),"six reports persisted");
        activeCatalog=offline;
        Escort(Resume(),Resume);
        var end=Resume();
        Need(end.GetQuestSnapshot(Op()).Completed.Contains(66726),"escort completion persisted");
        No(end.QuestComplete(Op(),66726,offline.Find(66726)!.ReceiverNpc,-1),"duplicate after restart");
    }
    finally {current?.Dispose();}
}
Console.WriteLine($"PASS {jobs.Length} jobs, {asserts} checks, {reloads} store opens");
return 0;
}
catch(Exception e) { Console.Error.WriteLine(e); return 1; }
