// Relay only, after Trail. The existing test-owner characters must still have
// their ten next MSQ rows pending. No standalone bootstrapping or injected wins.
// Wrap WatchRun, InquiryRun, ScoutsRun and GatesRun from takeover3/arr-city-rules
// with the production deferred store and a real FieldWorld for each field death.
using Reimagined.Runs;
using Reimagined.OriginalFront;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Numerics;

try
{
var root=Directory.GetCurrentDirectory();
if(args.Length!=2 || args[0]!="--relay" || !Guid.TryParseExact(args[1],"N",out _))
    throw new ArgumentException("requires a fresh --relay nonce from Trail");
var relay=Path.Combine(root,"work","codex","cache","arr-route-host","relay-"+args[1]);
if(!Directory.Exists(relay) || new DirectoryInfo(relay).Attributes.HasFlag(FileAttributes.ReparsePoint))
    throw new InvalidDataException("missing synthetic relay");
var sandbox=Directory.CreateDirectory(Path.Combine(AppContext.BaseDirectory,"fixture-"+Guid.NewGuid().ToString("N"))).FullName;
void ResetProfile()
{
    foreach(var flag in Environment.GetEnvironmentVariables().Keys.Cast<string>().Where(k=>k.StartsWith("OF_")).ToArray())
        Environment.SetEnvironmentVariable(flag,null);
}
ResetProfile();
var itemsPath = Path.Combine(root, "data/original-client/items/items.json");
var items = ItemCatalog.Load(itemsPath);
var starter = StarterData.Load(root);
var shops = ShopCatalog.Load(Path.Combine(root, "data/original-client/items/shops.json"), itemsPath);
var skills = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
shops.RegisterWeapons(items,skills);
var original = Path.Combine(root, "data/original-client/quests/playable.json");
int token = 0;
Operation Op() => new("tidal-" + ++token,"test-owner","test-character");
void Yes(QuestOutcome action, string label) => Need(action.Accepted, $"{label}: {action.Reason}");
void No(QuestOutcome action, string label) => Need(!action.Accepted, label);
int asserts=0,reloads=0;
void Need(bool ok,string why) { if(!ok) throw new InvalidDataException(why); asserts++; }
var plain=QuestCatalog.Load(original);

var route=new[]{66882,66883,69416,69417,66888,69418,66892,66894,66895,66896};
using(var order=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"data/story/msq/chain.json"))))
{
    foreach(string city in new[]{"uldah","gridania","limsa"})
    {
        var ids=order.RootElement.GetProperty("routes").GetProperty(city).EnumerateArray().Select(x=>x.GetInt32()).ToArray();
        int start=Array.IndexOf(ids,69415);
        Need(start>=0 && ids.Skip(start+1).Take(route.Length+1).SequenceEqual(route.Append(66897)),"chain after Trail "+city);
    }
}
var ranges=QuestRangeTable.Load(root);
int deaths=0;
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
var maps=Reimagined.Server.TerritoryCatalog.Load(root,false);
Reimagined.Server.FieldWorlds WesternWorld(RunService s,string job,int territory=140)
{
    var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
        Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
    return new(maps,s,skills,travel,
        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
        area=>area==territory?Path.Combine(root,$"data/original-client/spawns/{territory}.json"):null)
        {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,SpecRotations=true,
         NonceSource=()=>"tidal-field-"+job+"-"+Op().Id};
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
            deaths++;
            killed=true;
        }
    }
    Need(killed,"field death "+q+" "+job+" "+row);
    field.Leave(actor,"tidal-return",tick);
    return mob.Id;
}

// Bind the internal test initializers used by the original in-assembly suite.
static void Bind(QuestHost host,string name,object value) =>
    (typeof(QuestHost).GetProperty(name,System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic)
        ?? throw new MissingMemberException(name)).SetValue(host,value);

var catalogs=new Dictionary<int,QuestCatalog>();
QuestCatalog Trial(int id,params string[] flags)
{
    ResetProfile();
    foreach(var flag in flags) Environment.SetEnvironmentVariable(flag,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",id.ToString());
    if(catalogs.TryGetValue(id,out var known)) return known;
    QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,id+"-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    // Flip one prerequisite at a time. Do not let a cached overlay hide missing switches.
    foreach(var flag in id==69415 ? flags : flags.Append("OF_QUEST_VARS_COMPLETE"))
    {
        var old=Environment.GetEnvironmentVariable(flag);
        Environment.SetEnvironmentVariable(flag,flag=="OF_QUEST_VARS_COMPLETE"?"first":flag=="OF_QUEST_VARS_SEED"?"off":"0");
        Need(Read(flag).Find(id)==null,"unsafe trial "+id+" "+flag);
        Environment.SetEnvironmentVariable(flag,old);
    }
    var cat=Read("on");
    Need(plain.Find(id)==null && cat.Find(id) is {IsTrial:true},"trial opt-in "+id);
    catalogs.Add(id,cat);
    return cat;
}

void RunRoute(string job,int index)
{
    const string actor="test-character";
    string path=Path.Combine(relay,job+".json");
    if(!File.Exists(path) || File.GetAttributes(path).HasFlag(FileAttributes.ReparsePoint))
        throw new InvalidDataException("missing Trail handoff "+job);
    int startKills=deaths;
    RunService? current=null;
    RunService Resume(QuestCatalog catalog)
    {
        current?.Dispose();
        current=new RunService(skills,path,saveMode:SaveMode.Deferred);
        reloads++;
        current.AttachItems(items,starter);
        current.AttachQuests(catalog,shops);
        return current;
    }
    RunService Report(RunService service,int quest,int receiver,int choice=-1) =>
        CheckedReport(service,plain,quest,receiver,choice,"report "+quest,()=>Resume(plain));

    void TrialStep(int q)
    {
        var cat=q switch
        {
            66882 or 66888=>Trial(q,q==66882?"OF_CRYSTAL_THEFT":"OF_CARAVAN","OF_QUEST_EVENT_ENEMIES",
                "OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_VARS_SEED"),
            66883=>Trial(q,"OF_INQUIRY","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_ALLOW_HANDOVER",
                "OF_QUEST_RANGE","OF_QUEST_RANGE_FALLBACK","OF_QUEST_VARS_SEED"),
            66894=>Trial(q,"OF_SCOUTS","OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_RANGE",
                "OF_QUEST_RANGE_FALLBACK","OF_QUEST_VARS_SEED","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_REPORT_TRADE"),
            66895=>Trial(q,"OF_GATES","OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_RANGE",
                "OF_QUEST_RANGE_FALLBACK","OF_QUEST_VARS_SEED"),
            _=>throw new ArgumentOutOfRangeException(nameof(q))
        };
        var s=Resume(cat);
        var previous=cat.Find(q)!.Previous.Single();
        var snapshot=s.GetQuestSnapshot(Op());
        Need(snapshot.Completed.Contains(previous) && !snapshot.Active.Any() && !snapshot.Completed.Contains(q),
            "handoff "+previous+" -> "+q);
        int zone=q is 66894 or 66895 ? 138:140;
        var start=new Vector3(65.9025f,-3.1251f,61.447f);
        var feet=zone==138 ? start:new Vector3(57.693f,44.999f,-220.918f);
        Reimagined.Server.FieldWorlds? field=null;
        QuestHost Host()
        {
            var h=new QuestHost(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
            {
                CurrentTerritory=()=>zone,FieldPosition=()=>zone is 140 or 138 ? feet:null,
                StationEventEnemies=q!=66883
            };
            string feature=q switch
            {
                66882=>"CrystalTheft",66883=>"Inquiry",66888=>"Caravan",66894=>"Scouts",66895=>"Gates",
                _=>throw new ArgumentOutOfRangeException(nameof(q))
            };
            Bind(h,"TownPosition",new Func<Vector3?>(()=>zone is 130 or 131 ? feet:null));
            Bind(h,feature+"Trial",true);
            if(q==66883) s.AttachQuestRange(ranges);
            else Bind(h,feature+"Corpses",new Func<IEnumerable<string>>(()=>field?.QuestMonsters(actor)
                .Where(m=>m.State=="Dead").Select(m=>m.Id)??[]));
            return h;
        }
        var host=Host();
        void Reload(){s=Resume(cat);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        JsonNode? reward=null;
        bool Send(string op,int stage,int npc,int site,int scene,int choice=-1,bool cancel=false,int obj=0,
            int item=0,int qty=1,int result=1)
        {
            var req=new JsonObject{["type"]="quest-op",["op"]=op,["questId"]=q,["seq"]=stage,["npc"]=npc,
                ["instance"]=site,["scene"]=scene,["result"]=result,["choice"]=choice,["cancelled"]=cancel};
            if(obj!=0) req["eobj"]=obj;
            if(item!=0) req["eventItem"]=item;
            if(op=="range"){req["listener"]=5000000;req["levelRow"]=site;}
            if(op=="hand-over")
            {
                req["raw"]=new JsonArray(result);
                req["items"]=new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=qty});
            }
            var reply=JsonSerializer.SerializeToNode(host.Handle(req));
            reward=reply?["reward"];
            return (bool?)reply?["accepted"]==true;
        }
        const int leader=1006614;
        const int watchStage=2;
        var before=s.GetInventorySnapshot(Op());
        if(q==66882)
        {
            bool Watch(int obj=2003561,int site=4620227,bool cancel=false)=>Send("interact",2,0,site,7,cancel:cancel,obj:obj);
            bool Speak()=>Send("talk",3,1008598,4620226,11);
            bool Pay(int pick)=>Send("complete",255,1002058,3629823,14,pick);
            Need(!Send("accept",0,1008597,4620221,0,cancel:true) && Send("accept",0,1008597,4620221,0),"theft offer");
            feet=new(59.617f,45.145f,-215.9f);
            Need(!Send("talk",1,1002058,3629823,4) && Send("talk",1,1002058,3629823,3) && !Watch(),"theft briefing");
            feet=new(175.079f,52.658f,-51.644f);
            zone=141;
            Need(!Watch(),"wrong watch zone");
            zone=140;
            Need(!Watch(2003562,4620228) && !Watch(site:4620228) && !Watch(cancel:true) &&
                !s.QuestFieldSpawns(Op()).Any() && Watch() && !Watch(),"one watch");
            Reload();
            var pending=new List<int>{4620255,4620256,4620257,4620258};
            if(index%2==1) pending.Reverse();
            if(index%4>=2) (pending[1],pending[2])=(pending[2],pending[1]);
            while(pending.Count>0)
            {
                feet=new(140.471f,55.323f,-33.043f);
                Need(!Speak() && Entry().Seq==watchStage && Entry().Counters["theftStarted"]==1 &&
                    Entry().Counters["theftKills"]==4-pending.Count && Entry().Vars[0]==0,"theft count");
                var desired=s.QuestFieldSpawns(Op());
                Need(desired.Select(d=>(int)d.LayoutInstanceId).Order().SequenceEqual(pending.Order()) &&
                    desired.All(d=>d.BNpcNameId==2670 && d.BNpcBaseId==(d.LayoutInstanceId<=4620256?2853:2877)),"theft pending");
                var row=pending[0];
                var spawn=desired.Single(d=>d.LayoutInstanceId==row);
                feet=new((float)spawn.X,(float)spawn.Y,(float)spawn.Z);
                field=WesternWorld(s,job);
                string dead=ConfirmFieldDeath(s,field,host,job,feet,q,watchStage,row,2670);
                field=null;
                pending.RemoveAt(0);
                Reload();
                Need(!host.OnEnemyDefeated(2670,"stale",dead).Any() &&
                    Entry().Seq==(pending.Count==0?3:2),"theft unique placement");
            }
            feet=new(140.471f,55.323f,-33.043f);
            Need(Speak() && !Speak() && !Pay(0),"theft witness");
            Reload();
            feet=new(59.617f,45.145f,-215.9f);
            int choice=index%3;
            Need(!Pay(-1) && !Pay(3) && Pay(choice),"theft payment");
            int expected=new[]{6240,6241,5825}[choice];
            Need((long?)reward?["gil"]==939 && reward?["items"] is JsonArray {Count:1} grants &&
                (int?)grants[0]?["item"]==expected && (int?)grants[0]?["qty"]==(choice==2?2:1) &&
                (bool?)reward?["loot"]?["accepted"]==true,"theft loot");
            Reload();
            Need(!Pay(choice) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"theft persisted");
            CheckSavedReward(s,cat,q,before,choice);
            Console.WriteLine($"PASS CrystalTheft {job} four field kills choice={choice} relay");

        }
        if(q==66883)
        {
            void Talk(int step,int npc,int site,int scene,Vector3 pos)
            {
                feet=pos;
                Need(!Send("talk",step,npc,site,scene,cancel:true) && !Send("talk",step,npc,site,scene+1) &&
                    Send("talk",step,npc,site,scene) && !Send("talk",step,npc,site,scene),"inquiry talk "+step);
            }
            Need(!Send("accept",0,1008597,4620221,0,cancel:true) && Send("accept",0,1008597,4620221,0),"inquiry offer");
            Talk(1,1008600,4620866,2,new(-516.321f,14.934f,-370.45f));
            Reload();
            zone=131;
            bool Reach(int site=4663959)=>Send("range",2,0,site,4);
            feet=new(-20.829f,27.892f,77.591f);
            Need(!Reach() && !Reach(4663960),"lower floor and marker");
            var center=new Vector3(-22.45782f,39.92665f,84.0106f);
            feet=center+new Vector3(-1.552914f,0,5.795555f)*1.01f;
            Need(!Reach(),"outside short rotated axis");
            feet=center+new Vector3(0,6.1f,0);
            Need(!Reach(),"above gate");
            feet=center+new Vector3(7.727406f,0,2.070552f)*.96f+
                new Vector3(-1.552914f,0,5.795555f)*.96f;
            zone=130;
            Need(!Reach(),"wrong town");
            zone=131;
            Need(!Reach(4663960) && Reach() && !Reach(),"inside rotated corner");
            zone=130;
            Talk(3,1008604,4620867,9,new(34.803f,7.2f,-93.913f));
            Talk(4,1008608,4620898,13,new(33.201f,7.187f,-95.381f));
            Talk(5,1001353,3146810,16,new(21.073f,7.45f,-78.782f));
            zone=131;
            Reload();
            Need(Entry().Seq==6 && Entry().Vars.Take(3).SequenceEqual([0,1,16]),"inquiry inventory "+string.Join(",",Entry().Vars));
            foreach(var first in index%2==0 ? new[]{true,false} : new[]{false,true})
            {
                int npc=first?1001966:1001968,site=first?3642870:3642872,item=first?2001202:2001203;
                feet=first?new(126.757f,3.983f,-83.848f):new(136.095f,3.983f,-67.857f);
                bool Give(int delta=0,int count=1,bool cancelled=false)=>Send("hand-over",6,npc,site,first?20:22,
                    cancel:cancelled,item:item+delta,qty:count);
                No(s.QuestHandOver(Op(),q,npc),"unverified delivery");
                Need(!Give(first?1:-1) && !Give(count:2) && !Give(cancelled:true) && Give(),"delivery "+npc);
                Reload();
                Need(!Give(),"no second delivery");
                if(first==(index%2==0))
                    Need(Entry().Seq==6 && Entry().Vars.Take(3).SequenceEqual(first?new[]{0,16,16}:new[]{1,1,0}),
                        "only one delivered "+string.Join(",",Entry().Vars));
            }
            Need(Entry().Seq==7 && Entry().Vars.Take(3).All(v=>v==0),"delivery clear");
            zone=130;
            Talk(7,1001353,3146810,27,new(21.073f,7.45f,-78.782f));
            Talk(8,1008608,4620898,31,new(33.201f,7.187f,-95.381f));
            zone=131;
            feet=new(-18.254f,36.01f,57.967f);
            int pick=index%4;
            bool Pay(int option,int scene=37)=>Send("complete",255,1008616,4620632,scene,option);
            Need(!Pay(pick,35) && !Pay(pick,36) && !Pay(-1) && !Pay(4) && Pay(pick),"inquiry report");
            Need(reward?["items"] is JsonArray {Count:1} grants && (int?)grants[0]?["item"]==new[]{5736,5766,5750,5824}[pick] &&
                (int?)grants[0]?["qty"]==3 && (bool?)reward?["loot"]?["accepted"]==true,"inquiry loot");
            Reload();
            Need(!Pay(pick) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"inquiry persisted");
            CheckSavedReward(s,cat,q,before,pick);
            s=Resume(plain);
            Yes(s.QuestAccept(Op(),69416,1008616),"refuge");
            Yes(s.QuestTalk(Op(),69416,1008700),"refuge talk");
            s=Report(s,69416,1008623,pick);
            Yes(s.QuestAccept(Op(),69417,1008623),"children");
            Yes(s.QuestTalk(Op(),69417,1008639),"children first");
            Yes(s.QuestTalk(Op(),69417,1008628),"children second");
            int[] kids=[1008635,1008636,1008637];
            if(index%2==1) Array.Reverse(kids);
            for(int n=0;n<3;n++)
            {
                int npc=kids[(index/2+n)%3];
                No(s.QuestComplete(Op(),69417,1008639,0),"missing child");
                Yes(s.QuestTalk(Op(),69417,npc),"child "+npc);
                s=Resume(plain);
                No(s.QuestTalk(Op(),69417,npc),"child twice");
                var child=s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==69417);
                Need(n==2?child.Seq==255:child.Seq==3 && child.Vars[0]==n+1,"child progress");
            }
            s=Report(s,69417,1008639,index%3);
            Need(s.GetQuestSnapshot(Op()).Completed.Contains(69417),"children persisted");
            Console.WriteLine($"PASS Inquiry {job} order={index%2} reward={pick} children through 69417 relay");

        }
        if(q==66888)
        {
            var old=new ClientQuestLog();
            old.Completed.Add(69417);
            old.Active.Add(66887,new QuestProgress{Seq=1});
            var rules=new QuestRules(cat);
            Need(rules.AcceptBlock(old,cat.Find(q)!,job,50,2)!=null,"active legacy conflict");
            old.Active.Clear();
            old.Completed.Add(66887);
            Need(rules.AcceptBlock(old,cat.Find(q)!,job,50,2)==null,"completed legacy compatible");
            bool Spot(int obj=2003573,int site=4622363,bool cancel=false)=>Send("interact",2,0,site,10,cancel:cancel,obj:obj);
            bool Driver()=>Send("talk",3,1008640,4622378,17);
            bool Reward(int pick)=>Send("complete",255,1008623,4620907,26,pick);
            feet=new(-497.943f,19.051f,-354.741f);
            Need(!Send("accept",0,1008639,4622302,0,cancel:true) && Send("accept",0,1008639,4622302,0),"caravan offer");
            feet=new(-388.676f,22.995f,-350.931f);
            Need(!Send("talk",1,1008640,4622201,3) && Send("talk",1,1008632,4622201,3) && !Spot(),"first driver");
            Reload();
            feet=new(184.656f,52.146f,29.071f);
            zone=141;
            Need(!Spot(),"wrong zone");
            zone=140;
            Need(!Spot(2003570,4677129) && !Spot(2003570,4677130) && !Spot(site:4677130) &&
                !Spot(cancel:true) && !s.QuestFieldSpawns(Op()).Any() && Spot() && !Spot(),"unique lookout");
            Reload();
            feet=new(126.199f,49.265f,-173.212f);
            Need(!Driver() && Entry().Seq==2 && Entry().Counters["caravanStarted"]==1,"requires field death");
            var target=s.QuestFieldSpawns(Op()).Single();
            Need((target.LayoutInstanceId,target.BNpcBaseId,target.BNpcNameId)==(4622373,2848,2672),"eye identity");
            feet=new((float)target.X,(float)target.Y,(float)target.Z);
            Need(Math.Abs(target.X-194.879)<.01 && Math.Abs(target.Y-52.368)<.01 && Math.Abs(target.Z-18.414)<.01,"eye Level coordinates");
            field=WesternWorld(s,job);
            string eye=ConfirmFieldDeath(s,field,host,job,feet,q,watchStage,4622373,2672);
            field=null;
            Reload();
            Need(!host.OnEnemyDefeated(2672,"stale",eye).Any() && Entry().Seq==3 && !s.QuestFieldSpawns(Op()).Any(),"no stale eye");
            feet=new(126.199f,49.265f,-173.212f);
            Need(!Send("talk",3,1008632,4622378,17) && !Send("talk",3,1008640,4622378,18)
                && Driver() && !Driver() && !Reward(0),"second driver");
            Reload();
            zone=130;
            feet=new(24.895f,6.973f,-80.022f);
            int option=index%4;
            Need(!Reward(-1) && !Reward(4) && Reward(option),"caravan payment");
            Need((long?)reward?["gil"]==1220 && reward?["items"] is JsonArray {Count:1} loot &&
                (int?)loot[0]?["item"]==new[]{6242,6243,6244,5825}[option] && (int?)loot[0]?["qty"]==(option==3?2:1)
                && (bool?)reward?["loot"]?["accepted"]==true,"caravan loot");
            Reload();
            Need(!Reward(option) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"caravan persisted");
            CheckSavedReward(s,cat,q,before,option);
            s=Resume(plain);
            Yes(s.QuestAccept(Op(),69418,1008623),"settlers");
            foreach(int npc in new[]{1006530,1008659,1008547})
            {
                No(s.QuestComplete(Op(),69418,1008554,-1),"settlers early");
                Yes(s.QuestTalk(Op(),69418,npc),"settlers "+npc);
                s=Resume(plain);
            }
            s=Report(s,69418,1008554);
            Yes(s.QuestAccept(Op(),66892,1008542),"leaders");
            Yes(s.QuestTalk(Op(),66892,1002694),"leaders talk");
            No(s.QuestComplete(Op(),66892,1006614,-1),"leaders missing choice");
            s=Report(s,66892,1006614,index%3);
            Need(s.GetQuestSnapshot(Op()).Completed.Contains(66892),"leaders persisted");
            Console.WriteLine($"PASS Caravan {job} through 66892 option={option} relay");

        }
        if(q==66894)
        {
            var rules=new QuestRules(cat);
            var prior=new ClientQuestLog();
            prior.Completed.Add(66892);
            prior.Active.Add(66893,new QuestProgress{Seq=1});
            Need(rules.AcceptBlock(prior,cat.Find(q)!,job,50,2)!=null,"active 66893");
            prior.Active.Clear();
            prior.Completed.Add(66893);
            Need(rules.AcceptBlock(prior,cat.Find(q)!,job,50,2)==null,"finished 66893");
            bool Medicine(int item=2001214,int site=4628572,int result=1)=>Send("interact",1,1008683,site,3,item:item,result:result);
            bool Reach(int site=4628585,bool cancel=false)=>Send("range",2,0,site,5,cancel:cancel);
            bool Recover(int n,int scene=-1)=>Send("talk",3,1008684+n,4628578+n,scene);
            bool Trade(int item=2001215,int count=2,bool cancel=false)=>Send("hand-over",255,leader,4266613,16,item:item,qty:count,cancel:cancel);
            bool Pay(int pick)=>Send("complete",255,leader,4266613,17,choice:pick);
            Need(!Send("accept",0,leader,4266613,0,cancel:true) && Send("accept",0,leader,4266613,0),"scouts offer");
            Reload();
            Need(Entry().Vars[1]==16 && !Medicine(),"one dose, wrong position");
            No(s.QuestTalk(Op(),q,1008683),"talk cannot heal");
            feet=new(-208.4368f,-38.9905f,-113.2972f);
            Need(!Medicine(2001215) && !Medicine(site:4628595) && !Medicine(result:0) && Medicine() && !Medicine(),"medicine once");
            Reload();
            Need(Entry().Seq==2 && Entry().Vars[1]==0 && Entry().Counters["scoutsStarted"]==0 && !Reach(),"range dormant");
            feet=new(-450.853f,-41.902f,-238.767f);
            zone=140;
            Need(!Reach(),"scouts wrong zone");
            zone=138;
            Need(!Reach(4628601) && !Reach(cancel:true) && !s.QuestFieldSpawns(Op()).Any() && Reach() && !Reach(),"scouts range");
            Reload();
            var pending=new List<int>{4628586,4628587,4628588};
            if(index%2==1) pending.Reverse();
            if(index%4>=2) (pending[0],pending[1])=(pending[1],pending[0]);
            while(pending.Count>0)
            {
                Need(Entry().Seq==2 && Entry().Counters["scoutsStarted"]==1 &&
                    Entry().Counters["scoutsKills"]==3-pending.Count && Entry().Vars[0]==0,"scout battle counters");
                feet=new(-451.753f,-41.982f,-237.718f);
                Need(!Recover(0) && !Send("talk",2,1008684,4628578,10),"no early recovery");
                var desired=s.QuestFieldSpawns(Op());
                Need(desired.Select(d=>(int)d.LayoutInstanceId).Order().SequenceEqual(pending.Order()) &&
                    desired.All(d=>d.BNpcNameId==2677 && d.BNpcBaseId==2861+d.LayoutInstanceId-4628586),"scout pending");
                int row=pending[0];
                var spawn=desired.Single(d=>d.LayoutInstanceId==row);
                feet=new((float)spawn.X,(float)spawn.Y,(float)spawn.Z);
                field=WesternWorld(s,job,138);
                string dead=ConfirmFieldDeath(s,field,host,job,feet,q,2,row,2677,138);
                field=null;
                pending.RemoveAt(0);
                Reload();
                Need(!host.OnEnemyDefeated(2677,"stale",dead).Any(),"stale scout death");
            }
            Need(Entry().Seq==3 && Entry().Counters["scoutsMask"]==0 && !s.QuestFieldSpawns(Op()).Any(),"scouts clear");
            int first=index%2;
            foreach(int n in new[]{first,1-first})
            {
                feet=n==0 ? new(-451.7528f,-41.9822f,-237.7178f) : new(-450.3203f,-41.8309f,-240.1302f);
                No(s.QuestTalk(Op(),q,1008684+n),"raw recovery");
                Need(!Recover(n,10+n) && !Send("talk",3,1008684+n,4628579-n,-1) && Recover(n),"unique recovery "+n);
                Reload();
                Need(!Recover(n),"no duplicate recovery");
                if(n==first) Need(Entry().Seq==3 && Entry().Counters["scoutsMask"]==(1<<n) &&
                    Entry().Vars.Take(2).SequenceEqual([1,16]),"first recovery persisted");
            }
            Need(Entry().Seq==255 && Entry().Vars[1]==32 && !Trade(),"two bodies, wrong site");
            feet=start;
            No(s.QuestHandOver(Op(),q,leader),"raw scout trade");
            int option=index%4;
            Need(!Pay(option) && !Trade(count:1) && !Trade(2001214) && !Trade(cancel:true) && Trade(),"trade pair");
            Reload();
            Need(Entry().ReportTradeConfirmed==leader && Entry().Vars[1]==0 && !Trade(),"trade once");
            Need(!Pay(-1) && !Pay(4) && Pay(option),"scouts choice");
            int chosen=new[]{6247,6248,6249,5825}[option];
            Need((long?)reward?["gil"]==1502 && reward?["items"] is JsonArray {Count:2} loot &&
                loot.Any(x=>(int?)x?["item"]==7059 && (int?)x?["qty"]==5) &&
                loot.Any(x=>(int?)x?["item"]==chosen && (int?)x?["qty"]==(option==3?2:1)) &&
                (bool?)reward?["loot"]?["accepted"]==true,"scouts rewards "+reward);
            Reload();
            Need(!Pay(option) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"scouts paid once");
            CheckSavedReward(s,cat,q,before,option);
            Console.WriteLine($"PASS Scouts {job} through 66894 option={option} relay");

        }
        if(q==66895)
        {
            Need(!Send("accept",0,leader,4266613,0,cancel:true) && Send("accept",0,leader,4266613,0),"gates offer");
            Reload();
            int[] ranges=[4628666,4628667,4628668,4628669,4628672];
            int[] scenes=[2,5,15,20,32];
            Vector3[] centers=[new(-235.494f,-41.723f,-234.434f),new(-204.723f,-42,-248.499f),
                new(-241.603f,-42,-305.382f),new(-193.873f,-41.34f,-319.894f),new(-296.694f,-41.715f,-329.537f)];
            int[][] layouts=[[4628675,4628676],[4628678,4628679],[4628680,4628681,4628682,4628683],
                [4628684,4628685,4628687,4628688],[4628692,4628693,4628694]];
            int[] bases=[2890,2890,2892,2892,2896];
            for(int seq=1;seq<=3;seq++)
            {
                int branch=seq==1 ? index%2 : seq==2 ? 2+index/2%2 : 4;
                bool Reach(int i)=>Send("range",seq,0,ranges[i],scenes[i]);
                Need(Entry().Seq==seq && Entry().Counters["gateRange"]==0 && !s.QuestFieldSpawns(Op()).Any(),"gates dormant "+seq);
                feet=centers[branch]+new Vector3(0,4,0);
                Need(!Reach(branch),"gates vertical");
                feet=centers[branch];zone=140;
                Need(!Reach(branch),"gates zone");
                zone=138;
                Need(!Send("range",seq,0,ranges[branch],scenes[branch]+1) &&
                    !Send("range",seq,0,ranges[branch],scenes[branch],cancel:true) && Reach(branch) && !Reach(branch),"gates range "+branch);
                Reload();
                if(seq<3)
                {
                    feet=centers[branch^1];
                    Need(!Reach(branch^1),"cannot switch branch");
                }
                var pending=layouts[branch].ToList();
                if((index+seq)%2==0) pending.Reverse();
                while(pending.Count>0)
                {
                    Need(Entry().Seq==seq && Entry().Counters["gateRange"]==ranges[branch] &&
                        Entry().Counters["gateKills"]==layouts[branch].Length-pending.Count,"gates restore");
                    var mobs=s.QuestFieldSpawns(Op());
                    Need(mobs.Select(m=>(int)m.LayoutInstanceId).Order().SequenceEqual(pending.Order()),"gates pending");
                    int row=pending[0];
                    var mob=mobs.Single(m=>m.LayoutInstanceId==row);
                    Need(mob.BNpcBaseId==bases[branch]+Array.IndexOf(layouts[branch],row),"gate enemy base");
                    feet=new((float)mob.X,(float)mob.Y,(float)mob.Z);
                    field=WesternWorld(s,job,138);
                    string death=ConfirmFieldDeath(s,field,host,job,feet,q,seq,row,mob.BNpcNameId,138);
                    field=null;
                    pending.RemoveAt(0);
                    Reload();
                    Need(!host.OnEnemyDefeated(mob.BNpcNameId,"stale",death).Any(),"old gate death");
                }
            }
            Need(Entry().Seq==4 && !s.QuestFieldSpawns(Op()).Any(),"gate clearance");
            feet=new(-404.834f,-32.810f,-297.225f);
            Need(!Send("talk",4,1008698,4628697,44) && Send("talk",4,1008706,4628697,43),"rendezvous");
            Reload();
            bool Pay(int choice)=>Send("complete",255,1008803,4629167,50,choice:choice);
            int option=index%3;
            Need(Entry().Seq==255 && !Pay(option),"report location");
            feet=new(-418.905f,-35.721f,-400.5f);
            Need(!Pay(-1) && !Pay(3) && Pay(option),"gates choice");
            Need((long?)reward?["gil"]==2283 && reward?["items"] is JsonArray {Count:1} loot &&
                (int?)loot[0]?["item"]==new[]{6250,6251,5825}[option] && (int?)loot[0]?["qty"]==(option==2?2:1) &&
                (bool?)reward?["loot"]?["accepted"]==true,"gates rewards "+reward);
            Reload();
            Need(!Pay(option) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"gate payment once");
            CheckSavedReward(s,cat,q,before,option);
            s=Resume(plain);
            Yes(s.QuestAccept(Op(),66896,1008803),"leviathan briefing offer");
            foreach(int npc in new[]{1002694,1008679,1008692})
            {
                No(s.QuestComplete(Op(),66896,1008693,-1),"briefing premature report");
                Yes(s.QuestTalk(Op(),66896,npc),"briefing "+npc);
                s=Resume(plain);
            }
            s=Report(s,66896,1008693);
            Need(s.GetQuestSnapshot(Op()).Completed.Contains(66896),"briefing persisted");
            Console.WriteLine($"PASS Gates {job} through 66896 route={index%4} relay");

        }

    }
    try
    {
        var mission=Trial(69415,"OF_SCENES_NEW");
        var prior=Resume(mission);
        var saved=prior.GetQuestSnapshot(Op());
        var originalIds=saved.Completed.ToHashSet();
        Need(prior.GetCharacter("test-owner",actor).Career.SelectedJobId==job &&
            new[]{70057,66573,69408,69409,70058,66711,69410,69411,69412,69413,66725,66726,66727,66728,69414,69415}
                .All(originalIds.Contains) && !saved.Active.Any() && !route.Any(originalIds.Contains) && !originalIds.Contains(66897),
            "Trail handoff "+job);
        No(prior.QuestComplete(Op(),69415,mission.Find(69415)!.ReceiverNpc,index%4),"mission duplicate after restart");
        // Each trial also runs the plain rows immediately after it, if any.
        foreach(int id in new[]{66882,66883,66888,66894,66895}) TrialStep(id);
        ResetProfile();
        var end=Resume(plain);
        var snap=end.GetQuestSnapshot(Op());
        Need(end.GetCharacter("test-owner",actor).Career.SelectedJobId==job && !snap.Active.Any() &&
            snap.Completed.ToHashSet().SetEquals(originalIds.Concat(route)),"unexpected completion set "+job);
        Need(plain.Find(66897)==null && deaths-startKills==17,"pending CFC72 or missing field events "+job);
        Console.WriteLine($"PASS {job} through 66896, {deaths-startKills} field kills, 66897 still pending");
    }
    finally {current?.Dispose();ResetProfile();}
}

string[] jobs=["THM","GLA","PGL","LNC","ARC","CNJ","MRD","ACN"];
for(int i=0;i<jobs.Length;i++) RunRoute(jobs[i],i);
Console.WriteLine($"PASS Tidal {jobs.Length} jobs, {asserts} checks, {reloads} store opens, {deaths} field kills");
return 0;
}
catch(Exception e) { Console.Error.WriteLine(e); return 1; }
