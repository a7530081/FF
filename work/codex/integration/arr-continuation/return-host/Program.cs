// Offline regression based on vigil-host and takeover3/arr-city-rules CheckCrystals.
// Only 66488 is granted. Eight consecutive quests, full optional reward coverage.
using Reimagined.Runs;
using Reimagined.OriginalFront;
try
{
var root=Directory.GetCurrentDirectory();
var sandbox=Directory.CreateDirectory(Path.Combine(AppContext.BaseDirectory,"fixture-"+Guid.NewGuid().ToString("N"))).FullName;
foreach(var flag in Environment.GetEnvironmentVariables().Keys.Cast<string>().Where(k=>k.StartsWith("OF_")).ToArray())
    Environment.SetEnvironmentVariable(flag,null);
foreach(var name in new[]{"SCENES_NEW","QUEST_VARS","QUEST_ALLOW_HANDOVER","QUEST_REPORT_TRADE","QUEST_EOBJ","QUEST_EOBJ_SPAWN"})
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
var merged=QuestTrial.Resolve(original,root,sandbox,[66492],Console.WriteLine);
var catalog=QuestCatalog.LoadTrial(merged,original);
Need(catalog.Find(66492)?.IsTrial==true,"66492 registration");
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

void CheckCrystals(int route,string job, Func<RunService> resume)
{
    int choice=route%4;
    var s=resume();
    QuestEntry Active(int id)=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    void Offer(int q,int issuer)
    {
        No(s.QuestAccept(Op(),q,1006491),"wrong issuer "+q);
        Yes(s.QuestAccept(Op(),q,issuer),"accept "+q);
        No(s.QuestAccept(Op(),q,issuer),"duplicate offer "+q);
    }
    void Report(int q,int npc)
    {
        No(s.QuestComplete(Op(),q,1006491,choice),"wrong receiver "+q);
        if(choice>=0) No(s.QuestComplete(Op(),q,npc,4),"invalid reward "+q);
        s=CheckedReport(s,catalog,q,npc,choice,"report "+q,resume);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(q),"completion persisted "+q);
    }
    void Trade(int q,int npc)
    {
        No(s.QuestComplete(Op(),q,npc,choice),"before trade "+q);
        No(s.QuestHandOver(Op(),q,1006491),"wrong recipient "+q);
        Yes(s.QuestHandOver(Op(),q,npc),"hand over "+q);
        Report(q,npc);
    }
    Offer(66489,1006492);
    No(s.QuestAccept(Op(),66491,1006493),"before 66489 report");
    Report(66489,1006493);
    Offer(66491,1006493);
    Trade(66491,1006495);
    const int id=66492;
    Offer(id,1006495);
    No(s.QuestInteract(Op(),id,2002501,4335308,eventItem:2000837),"out of order");
    foreach(var (seq,obj,site,item) in new[]{(1,2002327,4299848,2000742),(2,2002501,4335308,2000837)})
    {
        s=resume();
        var a=Active(id);
        Need(a.Seq==seq && a.Counters["UI8BH"]==1 && a.Counters.GetValueOrDefault("UI8BL")==2-seq,"crystal tools");
        No(s.QuestInteract(Op(),id,obj,site),"menu alone");
        No(s.QuestInteract(Op(),id,obj,site,eventItem:seq==1?2000837:2000742),"wrong tool");
        No(s.QuestInteract(Op(),id,obj,seq==1?4335308:4299848,eventItem:item),"wrong site");
        Yes(s.QuestInteract(Op(),id,obj,site,eventItem:item),"use tool");
        No(s.QuestInteract(Op(),id,obj,site,eventItem:item),"duplicate use");
    }
    Need(Active(id).Seq==3 && Active(id).Counters["UI8BH"]==1,"one heavy jar");
    No(s.QuestTalk(Op(),id,1006495),"jar required");
    Yes(s.QuestHandOver(Op(),id,1006495),"show jar");
    s=resume();
    Need(Active(id).Seq==255 && Active(id).Counters["UI8BH"]==1,"keep jar");
    Trade(id,1006493);
    Offer(66495,1006493);
    Trade(66495,1006497);
    choice=-1;
    if(s.GetQuestSnapshot(Op()).Level==41)
    {
        No(s.QuestAccept(Op(),66496,1006497),"level 42 required");
        s.GrantCareerExperience(Op(),job,RunService.CareerExperienceToNext(41));
    }
    int[][] orders=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
    void Survey(int q,int npc,int[] actors)
    {
        Offer(q,npc);
        int count=0;
        foreach(var index in orders[route%6])
        {
            int actor=actors[index];
            Yes(s.QuestTalk(Op(),q,actor),"survey");
            No(s.QuestTalk(Op(),q,actor),"already asked");
            s=resume();
            Need(Active(q).Seq==(++count==3 ? 255 : 1),"distinct interviews");
        }
        Report(q,npc);
    }
    Survey(66496,1006497,[1006498,1006499,1006500]);
    Offer(66497,1006497);
    Yes(s.QuestTalk(Op(),66497,1006502),"keeper");
    Yes(s.QuestTalk(Op(),66497,1006497),"recipient");
    Need(Active(66497).Counters["UI8BH"]==1,"feather");
    Yes(s.QuestHandOver(Op(),66497,1006501),"exchange");
    Trade(66497,1006497);
    Offer(66498,1006497);
    Yes(s.QuestTalk(Op(),66498,1007640),"ferry");
    Yes(s.QuestTalk(Op(),66498,1007540),"island");
    Trade(66498,1006503);
    Survey(66499,1006503,[1006506,1007639,1006505]);
}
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
        service.GrantCareerExperience(Op(),job,Enumerable.Range(1,40).Sum(RunService.CareerExperienceToNext));
        No(service.QuestAccept(Op(),66489,1006492),"missing 66488");
        service.QuestGrant(Op(),[66488]);
        CheckCrystals(i,job,Resume);
        var snap=Resume().GetQuestSnapshot(Op());
        Need(new[]{66488,66489,66491,66492,66495,66496,66497,66498,66499}.All(q=>snap.Completed.Contains(q)) && !snap.Active.Any(),"progress after reload");
        Console.WriteLine($"PASS {job} 66489 through 66499");
    }
    finally {current?.Dispose();}
}
Console.WriteLine($"PASS {jobs.Length} jobs, {asserts} checks, {reloads} store opens");
return 0;
}
catch(Exception e) { Console.Error.WriteLine(e); return 1; }
