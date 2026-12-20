// Adapted from takeover3/arr-city-rules/Program.cs.inc, LoadWind58Probe, CheckWind58 and letter handover.
// Synthetic level 44, prerequisite 66511. Injected CFC58 callback, no combat.
using Reimagined.Runs;
using Reimagined.OriginalFront;
using System.Text.Json;
using System.Text.Json.Nodes;

try
{
var root=Directory.GetCurrentDirectory();
var sandbox=Directory.CreateDirectory(Path.Combine(AppContext.BaseDirectory,"fixture-"+Guid.NewGuid().ToString("N"))).FullName;
foreach(var flag in Environment.GetEnvironmentVariables().Keys.Cast<string>().Where(k=>k.StartsWith("OF_")).ToArray())
    Environment.SetEnvironmentVariable(flag,null);
foreach(var name in new[]{"DUTY","DUTY_COMBAT","DUTY_GARUDA_TRIAL","ROOM_WARP","SCENES_NEW","QUEST_VARS","QUEST_ALLOW_HANDOVER","QUEST_REPORT_TRADE"})
    Environment.SetEnvironmentVariable("OF_"+name,"1");

var itemsPath = Path.Combine(root, "data/original-client/items/items.json");
var items = ItemCatalog.Load(itemsPath);
var starter = StarterData.Load(root);
var shops = ShopCatalog.Load(Path.Combine(root, "data/original-client/items/shops.json"), itemsPath);
var skills = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
shops.RegisterWeapons(items,skills);
var original = Path.Combine(root, "data/original-client/quests/playable.json");
int token = 0;
Operation Op() => new("city-" + ++token,"test-owner","test-character");
void Yes(QuestOutcome action, string label) => Need(action.Accepted, $"{label}: {action.Reason}");
void No(QuestOutcome action, string label) => Need(!action.Accepted, label);
int asserts=0,reloads=0;
void Need(bool ok,string why) { if(!ok) throw new InvalidDataException(why); asserts++; }
var merged=QuestTrial.Resolve(original,root,sandbox,[66055],Console.WriteLine);
var catalog=QuestCatalog.LoadTrial(merged,original);
Need(new[]{66055}.All(id=>catalog.Find(id)?.IsTrial==true),"registration");
void RouteOffer(RunService s,string job,QuestCatalog trial,int id,int npc,string label,Func<RunService> resume)
{
    Need(s.GetQuestSnapshot(Op()).Level>=trial.Find(id)!.Level,job+" level");
    Yes(s.QuestAccept(Op(),id,npc),label);
}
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
(DutyCatalog Catalog,Reimagined.Server.FieldSpawn[] Targets) LoadWind58Probe()
{
    Need(manorMaps.RegisterInstance(1047,"r1fa","Garuda"),"Garuda arena collision");
    var garudaPath=Path.Combine(root,"data/original-client/spawns/encounters/1047.json");
    var garudaRows=JsonNode.Parse(File.ReadAllBytes(garudaPath))!;
    DutyBoss WindCandidate()=>DutyCatalog.GarudaCandidate(JsonSerializer.SerializeToElement(garudaRows));
    var windBoss=WindCandidate();
    var windCatalog=DutyCatalog.Load(Path.Combine(root,"data/original-client/duties"),false,garudaTrial:windBoss);
    var windArena=Reimagined.Server.FieldTerritory.Load(manorMaps.FieldMaps[1047],root,[],datasetPath:garudaPath);
    var windTargets=windArena.Spawns.Where(x=>x.BNpcNameId==1644).OrderBy(x=>x.InstanceId).ToArray();
    Need(!DutyCatalog.Load(Path.Combine(root,"data/original-client/duties")).Duties.ContainsKey(58) && !windCatalog.Duties.ContainsKey(57) &&
        windTargets.Select(x=>(x.InstanceId,x.BNpcBaseId)).SequenceEqual([(4246177L,239),(4246419L,1570)]),"Garuda same-name placements");
    Need(manorMaps.RegisterGarudaStaging() && manorMaps.Maps.ContainsKey(331) && !manorMaps.FieldMaps.ContainsKey(331) &&
        QuestTrial.AfterStepMove(root,66055,1) is { Territory:331,PopRange:4313619 } && QuestTrial.AfterStepMove(root,66055,2)==null,"Garuda staging");
    var windDuty=windCatalog.Duties[58];
    var windEntry=windDuty.Entrance!;
    using(var markers58=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"state/conversion-cache/territories/r1fa/scene/markers.json"))))
    {
        var marker=markers58.RootElement.GetProperty("markers").GetProperty("eventObjects").EnumerateArray()
            .Single(x=>x.GetProperty("InstanceId").GetInt32()==4247837);
        Need(marker.GetProperty("nativeData").GetProperty("BoundInstanceId").GetInt32()==4246117 &&
            marker.GetProperty("position").EnumerateArray().Select(x=>x.GetDouble()).SequenceEqual(windEntry),"Garuda adapted entry source");
    }
    var windFloor=Reimagined.Server.FieldTerritory.Stand(windArena.Map.Collision,new((float)windEntry[0],(float)windEntry[1],(float)windEntry[2]));
    Need(windFloor is {} ground58 && Math.Abs(ground58.Y-windEntry[1])<1,"Garuda adapted entry ground");
    return (windCatalog,windTargets);
}

void CheckWind58(string job,string order,QuestCatalog trial,
    (DutyCatalog Catalog,Reimagined.Server.FieldSpawn[] Targets) probe,Func<RunService> resume)
{
    var (catalog58,targets58)=probe;
    RunService Reopen()=>resume();
    const int id=66055,npc=1007690;
    var s=Reopen();
    var host=new DutyHost(catalog58,s,_=>Op(),_=>{},()=>
    {
        var snap=s.GetQuestSnapshot(Op());
        return (job,skills.Job(job).PartyRole,snap.Level,DutyHost.UnlockQuests(snap).ToList(),
            (331,-110.703,6.36321,-36.2384,0.0));
    });
    long tick=0;
    JsonNode Duty(string op)=>JsonSerializer.SerializeToNode(host.Handle(new JsonObject
        {["type"]="duty-op",["op"]=op,["cfc"]=58},++tick))!;
    var quests=new QuestHost(s,_=>Op(),_=>{});
    var awardHook=typeof(QuestHost).GetMethod("OnDutyAward",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic)!;
    bool Credit()=> (bool)JsonSerializer.SerializeToNode(awardHook.Invoke(quests,[58,host.Active]))!["accepted"]!;
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    RouteOffer(s,job,trial,id,1006492,"Garuda offer",resume);
    Need((string?)Duty("register")["reason"]=="duty-locked","Garuda locked");
    Yes(s.QuestTalk(Op(),id,npc),"Garuda open");
    No(s.QuestTalk(Op(),id,npc),"Garuda reminder");
    No(s.QuestRoomArrival(Op(),id,130),"no early landing");
    No(s.QuestDutyCleared(Op(),8),"wrong dungeon");
    void Enter()
    {
        Need((string?)Duty("register")["action"]=="ready","Garuda ready");
        var enter=Duty("commence");
        Need((int)enter["territory"]! ==1047 && enter["party"]!.AsArray().Count==4,"Garuda party");
    }
    Enter();
    Need(!Credit() && (int)Duty("abandon")["returnTerritory"]! ==331 && Seq()==2,"Garuda abandoned");
    Enter();
    var raw=JsonSerializer.SerializeToNode(host.Handle(new JsonObject {["type"]="duty-op",["op"]="event",
        ["kind"]="boss-down",["bnpcName"]=1644},++tick))!;
    Need((string?)raw["reason"]=="garuda-placement-required","no raw wind credit");
    Need(host.OnInstanceDefeat(1047,1644,true,++tick,4246177,239)==null &&
        host.OnInstanceDefeat(1041,1644,false,++tick,4246177,239)==null &&
        host.OnInstanceDefeat(1047,1644,false,++tick,4246177,1570)==null &&
        host.OnInstanceDefeat(1047,1644,false,++tick,4246419,239)==null && !Credit(),"wrong wind identity");
    Need(host.OnInstanceDefeat(1047,1644,false,++tick,4246419,1570)==null && !Credit() && Seq()==2,"same-name alternate cannot clear");
    void Defeat(long site,int nameId,int basis)
    {
        var award=JsonSerializer.SerializeToNode(host.OnInstanceDefeat(1047,nameId,false,++tick,site,basis))!;
        Need((string?)award["action"]=="award" && Credit() && !Credit() && Seq()==3 &&
            host.OnInstanceDefeat(1047,nameId,false,++tick,site,basis)==null,"Garuda one award");
    }
    Need(host.Active!.BossDown(targets58[0].BNpcNameId)!=null && !Credit(),"Garuda no name-only result");
    Defeat(targets58[0].InstanceId,targets58[0].BNpcNameId,targets58[0].BNpcBaseId);
    var exit=Duty("leave");
    Need((int)exit["returnTerritory"]! ==130 && (double)exit["x"]! ==-40.7974 && !Credit(),"Garuda airship");
    s=Reopen();
    Need(Seq()==3,"Garuda saved award");
    No(s.QuestComplete(Op(),id,1006730,0),"Garuda no early report");
    No(s.QuestRoomArrival(Op(),id,331),"Garuda wrong arrival");
    Yes(s.QuestRoomArrival(Op(),id,130),"Garuda arrival");
    No(s.QuestRoomArrival(Op(),id,130),"Garuda arrival once");
    Need(Seq()==255,"Garuda report ready");
    s=CheckedReport(s,trial,id,1006730,0,"Garuda report",resume);
    s=Reopen(); Need(s.GetQuestSnapshot(Op()).Completed.Contains(id),"Garuda persisted");
    Console.WriteLine($"PASS Wind58 {job} {order} synthetic=True return=130 award=1");
    int choice="agm".IndexOf(order[0]);
    No(s.QuestAccept(Op(),66514,1007473),"spark first");
    RouteOffer(s,job,trial,66056,1006730,"spark",resume);
    No(s.QuestComplete(Op(),66056,1006730,choice),"wrong Alphinaud");
    s=CheckedReport(s,trial,66056,1007630,choice,"Sands reward",resume);
    RouteOffer(s,job,trial,66514,1007473,"counterattack",resume);
    s=CheckedReport(s,trial,66514,1006380,choice,"observatory",resume);
    s=Reopen(); Need(s.GetQuestSnapshot(Op()).Completed.Contains(66514),"observatory saved");
    RouteOffer(s,job,trial,66516,1006380,"letter",resume);
    No(s.QuestComplete(Op(),66516,1006518,choice),"letter missing");
    No(s.QuestHandOver(Op(),66516,1006518),"wrong recipient");
    Yes(s.QuestHandOver(Op(),66516,1006517),"letter received");
    s=Reopen();
    No(s.QuestHandOver(Op(),66516,1006517),"duplicate letter");
    s=CheckedReport(s,trial,66516,1006518,choice,"letter reward",resume);
}
var probe=LoadWind58Probe();
string[] jobs=["THM","GLA","PGL","LNC","ARC","CNJ","MRD","ACN"];
for(int i=0;i<jobs.Length;i++)
{
    var job=jobs[i];
    string path=Path.Combine(sandbox,job+".json");
    RunService? current=null;
    RunService Resume()
    {
        current?.Dispose();
        reloads++;
        current=new RunService(skills,path);
        current.AttachItems(items,starter);
        current.AttachQuests(catalog,shops);
        return current;
    }
    try
    {
        var service=Resume();
        service.CreateCharacter(Op(),job);
        service.GrantCareerExperience(Op(),job,Enumerable.Range(1,43).Sum(RunService.CareerExperienceToNext));
        No(service.QuestAccept(Op(),66055,1006492),"missing 66511");
        service.QuestGrant(Op(),[66511]);
        var order=SpeechOrders()[i%6];
        CheckWind58(job,order,catalog,probe,Resume);
        var snap=Resume().GetQuestSnapshot(Op());
        Need(new[]{66511,66055,66056,66514,66516}.All(q=>snap.Completed.Contains(q)) && !snap.Active.Any(),"progress after reload");
        Console.WriteLine($"PASS {job} 66055 through 66516 synthetic events");
    }
    finally {current?.Dispose();}
}
Console.WriteLine($"PASS {jobs.Length} jobs, {asserts} checks, {reloads} store opens");
return 0;
}
catch(Exception e) { Console.Error.WriteLine(e); return 1; }
