// Adapted from takeover3/arr-city-rules/Program.cs.inc, CheckInvestigation through CheckRosaries.
// Synthetic level 38 character with matching equipment. Only 66414 staged as a prerequisite.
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
foreach(var name in new[]{"QUEST_EVENT_ENEMIES","QUEST_RANGE","QUEST_RANGE_FALLBACK","ROOM_WARP","SCENES_NEW","QUEST_VARS","QUEST_ALLOW_HANDOVER","QUEST_REPORT_TRADE","QUEST_EOBJ","QUEST_EOBJ_SPAWN"})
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
var merged=QuestTrial.Resolve(original,root,sandbox,[66054,66422,66425,66426,66446,66447],Console.WriteLine);
var catalog=QuestCatalog.LoadTrial(merged,original);
Need(new[]{66054,66422,66425,66426,66446,66447}.All(id=>catalog.Find(id)?.IsTrial==true),"registration");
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
var ranges=QuestRangeTable.Load(root);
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
    // Legacy encounters trust a matching field event. Never credit a synthetic death before combat.
    if(q is 66425 or 69406 or 66518 or 66522 or 66537 or 66538)
    {
        var rejected=s.QuestEventEnemyKill(Op(),q,row,0);
        Need(!rejected.Accepted && rejected.Reason=="wrong-bnpcname","cargo missing identity "+row);
        Need(!host.OnEnemyDefeated(1988,"wrong-name",mob.Id).Any(),"cargo wrong identity "+row);
    }
    else if(q is not (66463 or 66475 or 66446 or 66054 or 66422 or 66345 or 66346 or 66348 or 66357 or 66358 or 66386 or 69401))
    {
        No(s.QuestEventEnemyKill(Op(),q,row,name),"direct kill");
        Need(!host.OnEnemyDefeated(name,"live",mob.Id).Any(),"live "+row);
    }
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
void CoastFieldDeath(RunService s,string job,QuestHost originalHost,StoryQuestSpawn spawn)
{
    int area=spawn.TerritoryId, id=spawn.QuestId, row=checked((int)spawn.LayoutInstanceId);
    var field=WesternWorld(s,job,area);
    var feet=new System.Numerics.Vector3((float)spawn.X,(float)spawn.Y,(float)spawn.Z);
    var host=new QuestHost(s,_=>Op(),_=>{},list=>field.SetQuestSpawns("test-character",list,true))
        {StationEventEnemies=true,CurrentTerritory=()=>area,FieldPosition=()=>feet};
    var dead=ConfirmFieldDeath(s,field,host,job,feet,id,spawn.TodoIndex,row,spawn.BNpcNameId,area);
    originalHost.RefreshSpawns();
    Need(!originalHost.OnEnemyDefeated(spawn.BNpcNameId,"stale-"+dead,dead).Any(),"duplicate coastal death "+row);
    Console.WriteLine($"PASS coast death {job} quest={id} zone={area} row={row}");
}
void CheckRosaries(string job,string order,QuestCatalog trial,Func<RunService> resume)
{
    RunService Reopen()=>resume();
    const int id=66447, knight=1006384, driver=1006413;
    var s=Reopen();
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    RouteOffer(s,job,trial,id,knight,"clues offer",resume);
    Yes(s.QuestTalk(Op(),id,1006412),"clues inquiry");
    Yes(s.QuestTalk(Op(),id,driver),"clues permission");
    No(s.QuestInteract(Op(),id,2002137,0),"clues scenery");
    int count=0,items=0;
    foreach(char ch in order)
    {
        int i="agm".IndexOf(ch),obj=2002139+i,site=4293141+i;
        No(s.QuestHandOver(Op(),id,driver),"clues incomplete search");
        No(s.QuestInteract(Op(),id,obj,site+1),"clues wrong crate");
        Yes(s.QuestInteract(Op(),id,obj,site),"clues inspection");
        s=Reopen();
        No(s.QuestInteract(Op(),id,obj,site),"clues repeat");
        if(i<2) items++;
        var a=Active();
        if(++count<3) Need(a.Seq==3 && a.Counters["UI8AH"]==count && a.Counters["UI8CH"]==items &&
            a.Counters[new[]{"UI8BH","UI8BL","UI8AL"}[i]]==1,"clues progress");
        else Need(a.Seq==4 && a.Counters["UI8BH"]==2,"clues both rosaries");
    }
    No(s.QuestHandOver(Op(),id,knight),"clues show first");
    Yes(s.QuestHandOver(Op(),id,driver),"clues show pair");
    s=Reopen();
    Need(Active().Seq==255 && Active().Counters["UI8BH"]==2,"clues returned pair");
    No(s.QuestComplete(Op(),id,knight,-1),"clues trade first");
    Yes(s.QuestHandOver(Op(),id,knight),"clues deliver");
    {
        s=Reopen();
        QuestProgress Pending()=>s.GetCharacter("test-owner","test-character").Career.ClientQuests!.Active[id];
        Need(Pending().ReportTradeConfirmed==knight && Active().Counters["UI8BH"]==2,"clues delivery persisted");
        var confirmed=JsonSerializer.Serialize(Pending());
        var before=JsonSerializer.Serialize(s.GetInventorySnapshot(Op()));
        Yes(s.QuestHandOver(Op(),id,knight),"reopen clues reward");
        s=Reopen();
        Need(JsonSerializer.Serialize(Pending())==confirmed && JsonSerializer.Serialize(s.GetInventorySnapshot(Op()))==before,
            "clues reopened reward changed progress or inventory");
    }
    s=CheckedReport(s,trial,id,knight,-1,"clues reward",resume);
    s=Reopen(); Need(s.GetQuestSnapshot(Op()).Completed.Contains(id),"clues persisted");
    {
        var paid=JsonSerializer.Serialize(s.GetInventorySnapshot(Op()));
        No(s.QuestHandOver(Op(),id,knight),"clues trade after payment");
        Need(JsonSerializer.Serialize(Reopen().GetInventorySnapshot(Op()))==paid,"clues payment changed");
        Console.WriteLine($"PASS clues {job} {order} crates={count} pair={items} reopen=unchanged");
    }
}

void CheckSteelVigil(string job,string order,QuestCatalog trial,Func<RunService> resume)
{
    RunService Reopen()=>resume();
    const int id=66446, knight=1006384, francel=1006407;
    var s=Reopen();
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    RouteOffer(s,job,trial,id,knight,"vigil offer",resume);
    foreach(int actor in Enumerable.Range(francel,4)) No(s.QuestTalk(Op(),id,actor),"vigil warning");
    var host=new QuestHost(s,_=>Op(),_=>{}){StationEventEnemies=true,CurrentTerritory=()=>155};
    var mob=s.QuestFieldSpawns(Op()).Single(x=>x.QuestId==id);
    Need(mob is {LayoutInstanceId:4293113,BNpcBaseId:1904},"vigil placement");
    var key="q"+mob.Key+".1";
    No(s.QuestEventEnemyKill(Op(),id,4293113,0),"vigil missing name");
    Need(host.OnEnemyDefeated(1991,"ambient").Count==0 && host.OnEnemyDefeated(1989,"mismatch",key).Count==0 &&
        Active().Seq==1,"vigil identity");
    CoastFieldDeath(s,job,host,mob);
    s=Reopen();
    Need(Active().Seq==2 && !s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==id),"vigil after battle");
    int count=0;
    foreach(char ch in order)
    {
        int npc=1006408+"agm".IndexOf(ch);
        No(s.QuestTalk(Op(),id,francel),"vigil reminder");
        No(s.QuestComplete(Op(),id,knight,-1),"vigil early report");
        Yes(s.QuestTalk(Op(),id,npc),"vigil rescue");
        s=Reopen();
        No(s.QuestTalk(Op(),id,npc),"vigil repeat");
        if(++count<3) Need(Active().Seq==2 && Active().Counters["UI8AL"]==count,"vigil one credit per rescue");
        else Need(Active().Seq==3,"vigil all rescued");
    }
    No(s.QuestComplete(Op(),id,knight,-1),"vigil Francel pending");
    Yes(s.QuestTalk(Op(),id,francel),"vigil Francel");
    {
        s=Reopen();
        Need(Active().Seq==255,"vigil report ready after reload");
    }
    s=CheckedReport(s,trial,id,knight,-1,"vigil report",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(id),"vigil persisted");
    Console.WriteLine($"PASS vigil {job} {order} rescues={count}");
}

void CheckHouses(string job,string order,QuestCatalog trial,Func<RunService> resume,int sample=0)
{
    RunService Reopen()=>resume();
    const int id=66426, houses=66433, knight=1006384;
    var s=Reopen();
    QuestEntry Active(int q)=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
    No(s.QuestAccept(Op(),houses,knight),"houses locked");
    RouteOffer(s,job,trial,id,1006382,"Carilleaut offer",resume);
    No(s.QuestTalk(Op(),id,knight),"password wrong actor");
    Need(Active(id).Counters.GetValueOrDefault("UI8BH")==0,"no letter yet");
    Yes(s.QuestTalk(Op(),id,1006383),"Francel conversation");
    s=Reopen();
    Need(Active(id).Seq==255 && Active(id).Counters["UI8BH"]==1,"letter persisted");
    No(s.QuestComplete(Op(),id,knight,4),"invalid letter reward");
    int choice=sample%4;
    s=CheckedReport(s,trial,id,knight,choice,"deliver without trade",resume);
    s=Reopen();
    RouteOffer(s,job,trial,houses,knight,"four houses",resume);
    var visits=new[]{(1006395,"UI8AL"),(1006396,"UI8BH"),(1006377,"UI8BL")};
    var seen=new HashSet<int>();
    foreach(var ch in order)
    {
        int npc=visits["agm".IndexOf(ch)].Item1;
        No(s.QuestComplete(Op(),houses,knight,-1),"inquiries pending");
        Yes(s.QuestTalk(Op(),houses,npc),"house interview");
        seen.Add(npc);
        s=Reopen();
        No(s.QuestTalk(Op(),houses,npc),"house repeat");
        var a=Active(houses);
        if(seen.Count<3)
            Need(a.Seq==1 && visits.All(v=>a.Counters.GetValueOrDefault(v.Item2)==(seen.Contains(v.Item1)?1:0)),"distinct interviews");
        else Need(a.Seq==255,"three interviews");
    }
    s=CheckedReport(s,trial,houses,knight,-1,"houses report",resume);
    Console.WriteLine($"PASS houses {job} {order} choice={choice} visits={seen.Count}");
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(houses),"houses persisted");
}

void CheckCargo(string job,string order,QuestCatalog trial,QuestRangeTable ranges,Func<RunService> resume)
{
    RunService Reopen()=>resume();
    const int id=66425,npc=1006380;
    var s=Reopen();
    s.AttachQuestRange(ranges);
    var pos=new System.Numerics.Vector3(4.62f,206.33f,465.75f);
    QuestHost Host()=>new(s,_=>Op(),_=>{}){StationEventEnemies=true,CurrentTerritory=()=>155,FieldPosition=()=>pos};
    var host=Host();
    RouteOffer(s,job,trial,id,npc,"cargo offer",resume);
    No(s.QuestRange(Op(),id,4290068,155,pos+new System.Numerics.Vector3(0,5,0)),"cargo height");
    No(s.QuestRange(Op(),id,4290068,155,pos+new System.Numerics.Vector3(7,0,0)),"cargo radius");
    No(s.QuestEventEnemyKill(Op(),id,4290078,1989),"cargo dormant");
    var sites=new[]{(2002261,4291275,"UI8CH"),(2002111,4290066,"UI8CL"),(2002110,4290065,"UI8DH")};
    int count=0;
    foreach(char ch in order)
    {
        var (obj,site,item)=sites["agm".IndexOf(ch)];
        No(s.QuestInteract(Op(),id,obj,site+1),"cargo wrong placement");
        No(s.QuestHandOver(Op(),id,npc),"cargo missing");
        if(ch=='a')
        {
            Need(!s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==id),"cargo asleep");
            Need((bool)JsonSerializer.SerializeToNode(host.Handle(new JsonObject
                {["type"]="quest-op",["op"]="range",["questId"]=id,["levelRow"]=4290068}))!["accepted"]!,"cargo range");
            No(s.QuestRange(Op(),id,4290068,155,pos),"cargo duplicate range");
            var mobs=s.QuestFieldSpawns(Op()).Where(x=>x.QuestId==id).OrderBy(x=>x.LayoutInstanceId).ToArray();
            Need(mobs.Length==3,"cargo enemies");
            for(int i=0;i<3;i++)
            {
                No(s.QuestInteract(Op(),id,obj,site),"cargo guarded");
                var key="q"+mobs[i].Key+".1";
                {
                    CoastFieldDeath(s,job,host,mobs[i]);
                    s=Reopen();
                    s.AttachQuestRange(ranges);
                    host=Host();
                    var remaining=s.QuestFieldSpawns(Op()).Where(x=>x.QuestId==id).Select(x=>x.LayoutInstanceId).Order();
                    Need(remaining.SequenceEqual(mobs.Skip(i+1).Select(x=>x.LayoutInstanceId)),"cargo survivors after reload");
                }
                var a=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
                Need(a.Seq==1 && a.Counters["UI8BL"]==i+1 && a.Counters.GetValueOrDefault("UI8AH")==count,"cargo separate counts");
            }
        }
        Yes(s.QuestInteract(Op(),id,obj,site),"cargo object");
        s=Reopen();
        s.AttachQuestRange(ranges);
        host=Host();
        No(s.QuestInteract(Op(),id,obj,site),"cargo repeat");
        var e=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
        if(++count<3) Need(e.Seq==1 && e.Counters["UI8AH"]==count && e.Counters[item]==1,"cargo progress");
        else Need(e.Seq==255 && new[]{"UI8BH","UI8BL","UI8CH"}.All(k=>e.Counters[k]==1),"cargo ready");
    }
    No(s.QuestComplete(Op(),id,npc,-1),"cargo premature report");
    Yes(s.QuestHandOver(Op(),id,npc),"cargo delivery");
    s=CheckedReport(s,trial,id,npc,-1,"cargo complete",resume);
    Console.WriteLine($"PASS cargo {job} {order} guarded={order.IndexOf('a')}");
}
void CheckRider(string job,string order,QuestCatalog trial,QuestRangeTable ranges,Func<RunService> resume,int sample=0)
{
    RunService Reopen()=>resume();
    const int id=66422, rider=1006731;
    var s=Reopen();
    s.AttachQuestRange(ranges);
    int zone=154;
    var pos=new System.Numerics.Vector3(50.788f,234.915f,348.784f);
    QuestHost Host()=>new(s,_=>Op(),_=>{}){StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>pos};
    var host=Host();
    bool Enter()=> (bool)JsonSerializer.SerializeToNode(host.Handle(new JsonObject
        {["type"]="quest-op",["op"]="range",["questId"]=id,["levelRow"]=4289908}))!["accepted"]!;
    RouteOffer(s,job,trial,id,1006372,"rider offer",resume);
    Need(!Enter(),"wrong zone");
    zone=155;
    var center=pos;
    pos.X+=4;
    Need(!Enter(),"outside radius");
    pos=center;
    pos.Y+=4;
    Need(!Enter(),"outside height");
    pos=center;
    No(s.QuestRange(Op(),id,4289908),"no host position");
    No(s.QuestTalk(Op(),id,rider),"rider before range");
    No(s.QuestEventEnemyKill(Op(),id,4289901,1989),"before encounter");
    Need(!s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==id) && Enter() && !Enter(),"rider activation once");
    var mobs=s.QuestFieldSpawns(Op()).Where(x=>x.QuestId==id).OrderBy(x=>x.LayoutInstanceId).ToArray();
    Need(mobs.Length==2 && mobs[0] is {LayoutInstanceId:4289901,BNpcBaseId:724} &&
        mobs[1] is {LayoutInstanceId:4289905,BNpcBaseId:725},"rider enemies");
    if(order[0]>order[1]) Array.Reverse(mobs);
    Need(host.OnEnemyDefeated(1989,"ambient").Count==0,"ambient excluded");
    for(int i=0;i<2;i++)
    {
        No(s.QuestTalk(Op(),id,rider),"rider pending");
        var key="q"+mobs[i].Key+".1";
        CoastFieldDeath(s,job,host,mobs[i]);
        s=Reopen();
        s.AttachQuestRange(ranges);
        host=Host();
        if(i==0) Need(s.QuestFieldSpawns(Op()).Single(x=>x.QuestId==id).LayoutInstanceId==mobs[1].LayoutInstanceId,"wrong rider survivor");
        var a=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
        Need(a.Seq==1 && a.Counters["UI8AL"]==i+1 && s.QuestFieldSpawns(Op()).Count(x=>x.QuestId==id)==1-i,"rider survived reload");
    }
    Yes(s.QuestTalk(Op(),id,rider),"rider rescued");
    Yes(s.QuestTalk(Op(),id,1006372),"rider report");
    Yes(s.QuestTalk(Op(),id,1006376),"observatory stairs");
    s=CheckedReport(s,trial,id,1006377,-1,"rider complete",resume);
    s=Reopen();
    RouteOffer(s,job,trial,66423,1006378,"Durendaire offer",resume);
    Yes(s.QuestTalk(Op(),66423,1006379),"Durendaire inquiry");
    Yes(s.QuestTalk(Op(),66423,1006378),"Durendaire return");
    s=CheckedReport(s,trial,66423,1006380,sample%4,"Durendaire reward",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(66423),"Durendaire persisted");
    Console.WriteLine($"PASS rider {job} {order} first={mobs[0].LayoutInstanceId} choice={sample%4}");
}

void CheckInvestigation(string job,string order,QuestCatalog trial,Func<RunService> resume,int sample=0)
{
    RunService Reopen()=>resume();
    const int id=66054,marques=1006672,iliud=1006355;
    var s=Reopen();
    QuestEntry State()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    RouteOffer(s,job,trial,id,marques,"investigation offer",resume);
    Need(State().Counters.GetValueOrDefault("UI8BH")==0 && !s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==id),"no early ambush");
    No(s.QuestEventEnemyKill(Op(),id,4296987,1988),"before search");
    No(s.QuestInteract(Op(),id,2002105,4296987),"wrong site");
    Yes(s.QuestInteract(Op(),id,2002105,4296977),"search chapel");
    s=Reopen();
    No(s.QuestInteract(Op(),id,2002105,4296977),"repeat search");
    var spy=s.QuestFieldSpawns(Op()).Single(x=>x.QuestId==id);
    Need(spy is {TerritoryId:145,LayoutInstanceId:4296987,BNpcNameId:1988,BNpcBaseId:1902},"investigation identity");
    No(s.QuestEventEnemyKill(Op(),id,4296987,0),"missing identity");
    No(s.QuestEventEnemyKill(Op(),id,4296987,1989),"wrong identity");
    var host=new QuestHost(s,_=>Op(),_=>{}){StationEventEnemies=true};
    Need(host.OnEnemyDefeated(1988,"ambient").Count==0,"investigation ambient");
    CoastFieldDeath(s,job,host,spy);
    s=Reopen();
    Need(State().Seq==2 && State().Counters["UI8BH"]==1 && !s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==id),"after ambush");
    No(s.QuestHandOver(Op(),id,iliud),"briefing first");
    Yes(s.QuestTalk(Op(),id,marques),"ambush report");
    Need(State().Seq==255 && State().Counters["UI8BH"]==1,"item persists");
    No(s.QuestComplete(Op(),id,iliud,0),"trade first");
    Yes(s.QuestHandOver(Op(),id,iliud),"give evidence");
    s=Reopen();
    s=CheckedReport(s,trial,id,iliud,"agm".IndexOf(order[0]),"investigation reward",resume);
    s=Reopen();
    RouteOffer(s,job,trial,66419,iliud,"airship offer",resume);
    Yes(s.QuestTalk(Op(),66419,1002780),"airship heading");
    s=CheckedReport(s,trial,66419,1006371,-1,"airship report",resume);
    RouteOffer(s,job,trial,66420,1006371,"mountain offer",resume);
    s=CheckedReport(s,trial,66420,1006372,sample%4,"observatory",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(66420),"observatory persisted");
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
        service.GrantCareerExperience(Op(),job,Enumerable.Range(1,37).Sum(RunService.CareerExperienceToNext));
        No(service.QuestAccept(Op(),66054,1006672),"missing 66414");
        service.QuestGrant(Op(),[66414]);
        EquipTrialKit(service,job,38);
        var order=SpeechOrders()[i%6];
        CheckInvestigation(job,order,catalog,Resume,i);
        CheckRider(job,order,catalog,ranges,Resume,i);
        CheckCargo(job,order,catalog,ranges,Resume);
        CheckHouses(job,order,catalog,Resume,i);
        CheckSteelVigil(job,order,catalog,Resume);
        CheckRosaries(job,order,catalog,Resume);
        var snap=Resume().GetQuestSnapshot(Op());
        Need(new[]{66414,66054,66419,66420,66422,66423,66425,66426,66433,66446,66447}.All(q=>snap.Completed.Contains(q)) && !snap.Active.Any(),"progress after reload");
        Console.WriteLine($"PASS {job} 66054 through 66447");
    }
    finally {current?.Dispose();}
}
Console.WriteLine($"PASS {jobs.Length} jobs, {asserts} checks, {reloads} store opens");
return 0;
}
catch(Exception e) { Console.Error.WriteLine(e); return 1; }
