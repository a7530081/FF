// Adapted from takeover3/arr-city-rules/Program.cs.inc, CheckSands and CheckFuneral.
// Only the prerequisite 66393 is staged. No rewards, items or later objectives are granted.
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
foreach(var name in new[]{"ROOM_WARP","SCENES_NEW","QUEST_VARS","QUEST_ALLOW_HANDOVER","QUEST_REPORT_TRADE","QUEST_EOBJ","QUEST_EOBJ_SPAWN"})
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
var merged=QuestTrial.Resolve(original,root,sandbox,[66053,66412],Console.WriteLine);
var catalog=QuestCatalog.LoadTrial(merged,original);
Need(catalog.Find(66053)?.Step(2)?.ArrivalTerritory==212 && catalog.Find(66412)?.IsTrial==true,"registration");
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
void CheckFuneral(string job,string order,QuestCatalog trial,Func<RunService> resume)
{
    RunService Reopen()=>resume();
    const int id=66412,driver=1006362,eline=1003958;
    var s=Reopen();
    QuestEntry State()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    int Count(string key)=>State().Counters.GetValueOrDefault(key);
    RouteOffer(s,job,trial,id,eline,"funeral offer",resume);
    Yes(s.QuestTalk(Op(),id,1006361),"merchant");
    foreach(var seq in new[]{2,4})
    {
        var route=order.Select(x=>(seq==2?1006345:1006349)+"agm".IndexOf(x)).ToList();
        int index=(Array.IndexOf(SpeechOrders(),order)+(job=="ACN"?6:0))%4;
        route.Insert(index,seq==2?1006348:1006344);
        No(s.QuestTalk(Op(),id,seq==2?1006344:1006345),"wrong trip");
        No(s.QuestTalk(Op(),id,driver),"driver cannot count");
        for(int i=0;i<4;i++)
        {
            No(s.QuestHandOver(Op(),id,driver),"short load");
            Yes(s.QuestTalk(Op(),id,route[i]),"distinct pickup "+route[i]);
            s=Reopen();
            No(s.QuestTalk(Op(),id,route[i]),"duplicate pickup");
            if(i==3) break;
            Need(State().Seq==seq && Count(seq==2?"UI8AL":"UI8AH")==i+1,"pickup total");
            int special=index<=i?1:0;
            Need(seq==2?Count("UI8BH")==i+1:Count("UI8CL")==special && Count("UI8DH")==i+1-special,"pickup types");
        }
        Need(State().Seq==seq+1 && Count("UI8BH")== (seq==2?4:1) && Count("UI8BL")== (seq==2?0:3),"driver load");
        No(s.QuestHandOver(Op(),id,eline),"wrong destination");
        Yes(s.QuestHandOver(Op(),id,driver),"give load");
        s=Reopen();
        Need(State().Seq==(seq==2?4:255),"load persisted "+seq);
        No(s.QuestHandOver(Op(),id,driver),"duplicate delivery");
        Console.WriteLine($"PASS load {job} {order} trip={seq} pickups={string.Join(",",route)}");
    }
    s=CheckedReport(s,trial,id,eline,-1,"funeral report",resume);
    s=Reopen();
    RouteOffer(s,job,trial,66414,eline,"return offer",resume);
    Need(s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==66414).Counters["UI8BH"]==1,"return item");
    No(s.QuestComplete(Op(),66414,eline,0),"handover before reward");
    Yes(s.QuestHandOver(Op(),66414,1000580),"return item to sylphs");
    s=Reopen();
    s=CheckedReport(s,trial,66414,eline,"agm".IndexOf(order[0]),"return report",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(66414),"return persisted");
}

void CheckSands(string job,QuestCatalog trial,Func<RunService> resume)
{
    RunService Reopen()=>resume();
    const int id=66053;
    var s=Reopen();
    int zone=212;
    var host=new QuestHost(s,_=>Op(),_=>{}) { CurrentTerritory=()=>zone };
    bool Arrive()=> (bool)JsonSerializer.SerializeToNode(host.Handle(new JsonObject
        {["type"]="quest-op",["op"]="room-arrival",["questId"]=id,["territory"]=212}))!["accepted"]!;
    RouteOffer(s,job,trial,id,1006343,"Sands offer",resume);
    Need(!Arrive(),"briefing required");
    Yes(s.QuestTalk(Op(),id,1003281),"Sands briefing");
    zone=128;
    Need(!Arrive(),"ignore supplied territory");
    No(s.QuestInteract(Op(),id,5020000,0),"territory is not an object");
    No(s.QuestTalk(Op(),id,1007686),"resident cannot advance");
    zone=212;
    Need(Arrive() && !Arrive(),"Sands arrival once");
    s=Reopen();
    host=new QuestHost(s,_=>Op(),_=>{}) { CurrentTerritory=()=>zone };
    Need(!Arrive(),"Sands duplicate after reload");
    No(s.QuestComplete(Op(),id,1006355,-1),"investigation required");
    Yes(s.QuestTalk(Op(),id,1007467),"Sands investigation");
    s=CheckedReport(s,trial,id,1006355,-1,"Sands report",resume);
    s=Reopen();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(id),"Sands persisted");
    const int watch=69403,marques=1006672,smith=1033920,eline=1003958;
    void Stock(int seq,int bh,int bl,int ch)
    {
        s=Reopen();
        var current=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==watch);
        Need(current.Seq==seq && current.Counters.GetValueOrDefault("UI8BH")==bh &&
            current.Counters.GetValueOrDefault("UI8BL")==bl && current.Counters.GetValueOrDefault("UI8CH")==ch,
            "watch inventory "+seq);
    }
    RouteOffer(s,job,trial,watch,marques,"watch offer",resume);
    Stock(1,0,0,1);
    No(s.QuestHandOver(Op(),watch,marques),"tools not bought");
    Yes(s.QuestHandOver(Op(),watch,smith),"give pouch");
    Stock(2,1,1,0);
    No(s.QuestHandOver(Op(),watch,smith),"second pouch");
    Yes(s.QuestHandOver(Op(),watch,marques),"deliver tools");
    Stock(255,1,0,0);
    No(s.QuestComplete(Op(),watch,eline,-1),"watch trade required");
    Yes(s.QuestHandOver(Op(),watch,eline),"deliver watch");
    Stock(255,1,0,0);
    s=CheckedReport(s,trial,watch,eline,-1,"watch report",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(watch),"watch persisted");
}
string[] jobs=["GLA","PGL","THM","LNC","ARC","CNJ","MRD","ACN"];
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
        service.GrantCareerExperience(Op(),job,Enumerable.Range(1,34).Sum(RunService.CareerExperienceToNext));
        No(service.QuestAccept(Op(),66053,1006343),"missing 66393");
        service.QuestGrant(Op(),[66393]);
        CheckSands(job,catalog,Resume);
        CheckFuneral(job,SpeechOrders()[i%6],catalog,Resume);
        var snap=Resume().GetQuestSnapshot(Op());
        Need(new[]{66393,66053,69403,66412,66414}.All(q=>snap.Completed.Contains(q)) && !snap.Active.Any(),"progress after reload");
        Console.WriteLine($"PASS {job} 66053 -> 69403 -> 66412 -> 66414");
    }
    finally {current?.Dispose();}
}
Console.WriteLine($"PASS {jobs.Length} jobs, {asserts} checks, {reloads} store opens");
return 0;
}
catch(Exception e) { Console.Error.WriteLine(e); return 1; }
