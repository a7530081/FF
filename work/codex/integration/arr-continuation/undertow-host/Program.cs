// One synthetic relay, three independent processes. Only the director result is
// synthetic here. No commands register this trial on the production host.
// Adapted from duty-availability/LeviathanChecks.cs (CFC72), and
// takeover3/arr-city-rules/Program.cs.inc (Underground, Unrest, Uprising).
using Reimagined.Server;
using Reimagined.Runs;
using Reimagined.OriginalFront;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Numerics;

try
{
var root=Directory.GetCurrentDirectory();

if(args.Length!=3 || args[0]!="--relay" || !Guid.TryParseExact(args[1],"N",out _) ||
    args[2] is not ("project" or "report" or "follow"))
    throw new ArgumentException("requires --relay, a fresh Tidal nonce and a phase");
var phase=args[2];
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
Operation Op() => new("undertow-" + phase + "-" + ++token,"test-owner","test-character");
void Yes(QuestOutcome action, string label) => Need(action.Accepted, $"{label}: {action.Reason}");
void No(QuestOutcome action, string label) => Need(!action.Accepted, label);
int asserts=0,reloads=0;
void Need(bool ok,string why) { if(!ok) throw new InvalidDataException(why); asserts++; }
var plain=QuestCatalog.Load(original);

int[] prior=[70057,66573,69408,69409,70058,66711,69410,69411,69412,69413,66725,66726,
    66727,66728,69414,69415,66882,66883,69416,69417,66888,69418,66892,66894,66895,66896];
int[] route=[66897,66898,66899,66978,66979,69419,69420,66982,66983,66984];
using(var chain=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"data/story/msq/chain.json"))))
{
    foreach(string city in new[]{"uldah","gridania","limsa"})
    {
        var ids=chain.RootElement.GetProperty("routes").GetProperty(city).EnumerateArray().Select(x=>x.GetInt32()).ToArray();
        int start=Array.IndexOf(ids,66896);
        Need(start>=0 && ids.Skip(start+1).Take(route.Length+1).SequenceEqual(route.Append(69421)),"sequence "+city);
    }
}

const int quest=66897,cfc=72,territory=281,content=20017,room=7101;
(DutyDef Definition,DutyQuestResults Results,QuestCatalog Offline) CheckContract()
{
    // Keep the same local evidence and guards as the reviewed CFC72 fixture.
    const int marker=4600249;
    const string bg="o1fa";
    ResetProfile();
    foreach(string flag in new[]{"OF_DUTY","OF_DUTY_DIFFICULTY","OF_PARALLEL_WALK_GRAPH"})
        Environment.SetEnvironmentVariable(flag,"1");
    string data=Path.Combine(root,"data/original-client");
    string duties=Path.Combine(data,"duties");
    static JsonNode Read(string path)=>JsonNode.Parse(File.ReadAllBytes(path))!;
    static Vector3 Pos(JsonNode point)=>new((float)point[0]!, (float)point[1]!, (float)point[2]!);
    var sheet=Read(Path.Combine(duties,"cfc-72.json"));
    var row=sheet["duty"]!;
    var contract=Read(Path.Combine(duties,"result-contracts/72.json"));
    var objective=contract["objectives"]!.AsArray().Single()!;
    Need((int)row["cfc"]! == cfc && (int)row["territoryType"]! == territory &&
         (string?)row["bg"] == bg && (int)row["instanceContentRow"]! == content &&
         (int)row["unlock"]!["msqQuest"]!["id"]! == quest && (int)row["totalPlayers"]! == 8 &&
         (int)row["levelRequired"]! == 50 && (int)row["levelSync"]! == 50, "duty identity");
    Need((int)contract["cfc"]! == cfc && (int)contract["territory"]! == territory &&
         (int)contract["quest"]! == quest && (int)contract["partySize"]! == 8 &&
         (int)contract["clearSequence"]!.AsArray().Single()! == 1 && (int)objective["seq"]! == 1 &&
         (int)objective["result"]! == 5010000 && (bool)objective["acceptsClear"]! &&
         (int)objective["territories"]!.AsArray().Single()! == territory, "result row");
    var candidate=Read(Path.Combine(duties,"e27-2/cfc-72.json"));
    var boss=candidate["boss"]!;
    Need((bool?)contract["registered"] == false && contract.AsObject().ContainsKey("finalDeathBinding") &&
         contract["finalDeathBinding"]==null && (string?)candidate["registration"]!["state"]=="held" &&
         (bool?)candidate["registration"]!["registered"]==false && boss.AsObject().ContainsKey("finalBody") &&
         boss["finalBody"]==null && (string?)boss["nameVerdict"]=="candidate-conflicting" &&
         (int)boss["bnpcNameId"]! == 2550 && (int)boss["alsoNameRows"]!.AsArray().Single()! == 2505 &&
         boss["rejectedBases"]!.AsArray().Select(x=>(int)x!["bnpcBase"]!).Order().SequenceEqual([2696,2765]) &&
         boss["heldBodies"]!.AsArray().Select(x=>(int)x!["bnpcBase"]!).Order().SequenceEqual([2663,2695]) &&
         sheet["bosses"]!.AsArray().Count==0 && sheet["monsterGroups"]!.AsArray().Count==0 &&
         !File.Exists(Path.Combine(data,"spawns/encounters/281.json")), "review changed battle evidence");
    Need(!DutyCatalog.Load(duties).Duties.ContainsKey(cfc) &&
         QuestCatalog.Load(Path.Combine(data,"quests/playable.json")).Find(quest)==null,
         "unreviewed live registration");

    var packs=Read(Path.Combine(root,"work/codex/integration/terrain-runtime/packs.json"))["packs"]!.AsArray();
    var pack=packs.Single(p=>(int)p!["territoryId"]! == territory)!;
    Need((int)pack["cfc"]! == cfc && (string?)pack["kind"]=="instance" && (string?)pack["bgName"]==bg &&
         (int)pack["sites"]!.AsArray().Single()! == marker && pack["pops"]!.AsArray().Count==0,
         "reviewed private site");
    var original=Read(Path.Combine(root,"work/codex/cache/territories/o1fa/scene/markers.json"))["markers"]!;
    var mechanic=original["popRanges"]!.AsArray().Single()!;
    Need((int)mechanic["InstanceId"]! == 4621154 && (string?)mechanic["layer"]=="LVD_gimmick_01" &&
         sheet["entrance"]!["nearestPopRange"]==null, "mechanic marker is not an approved player start");
    var site=original["eventObjects"]!.AsArray().Single(x=>(int)x!["InstanceId"]! == marker)!;
    var eobj=sheet["eventObjects"]!.AsArray().Single(x=>(int)x!["instanceId"]! == marker)!;
    var arrival=sheet["entrance"]!["marker"]!;
    var point=Pos(arrival["position"]!);
    Need((int)site["nativeData"]!["ParentData"]!["BaseId"]! == 2000182 &&
         (int)eobj["eobjBase"]! == 2000182 && (int)arrival["instanceId"]! == marker &&
         Vector3.Distance(point,Pos(site["position"]!))<0.02f &&
         Vector3.Distance(point,Pos(eobj["position"]!))<0.02f &&
         (string?)sheet["entrance"]!["tier"]=="INFERRED", "candidate marker alignment");
    Need(TerritoryCatalog.Load(root,false).Map(territory)==null, "baseline exposes private map");
    Environment.SetEnvironmentVariable("OF_EXPANSION_TERRAIN","1");
    var maps=TerritoryCatalog.Load(root,false);
    Need(maps.Map(territory)==null && !maps.RegisterInstance(territory,"f1fb",null) &&
         !maps.RegisterInstance(374,bg,null) && maps.Map(territory)==null, "foreign map registration");
    Need(maps.RegisterInstance(territory,bg,(string?)row["placeName"]), "private map load");
    var map=maps.Map(territory)!;
    Need(map is {Kind:"instance", TerritoryId:territory, BgName:bg, Exits.Count:0, Pops.Count:0} &&
         map.BgPath==(string?)pack["bgPath"] && map.Collision.World.TriangleCount==2612 &&
         map.Collision.World.TriangleCount==(int)pack["triangles"]!, "collision and private bounds");
    var floor=FieldTerritory.Stand(map.Collision,point) ?? throw new InvalidDataException("no entry floor");
    Need(Vector3.Distance(floor,point)<=2 && maps.RegisterInstance(territory,bg,null) &&
         ReferenceEquals(map,maps.Map(territory)), "grounding and stable map identity");

    var catalog=QuestCatalog.LoadOfflineContinuation(root);
    var q=catalog.Find(quest)!;
    Need(q is {IsTrial:true,IssuerNpc:1008693,ReceiverNpc:1002694} && q.Previous.SequenceEqual([66896]) &&
         q.InstanceCfcIds.SequenceEqual([cfc]) && q.Step(1)?.Type=="instance-entry" &&
         q.NextSeq(1)==255 && q.Step(255)?.Type=="report", "offline quest binding");
    var results=new DutyQuestResults(Path.Combine(duties,"result-contracts"));
    var def=new DutyDef(cfc,(string)row["tcName"]!,territory,8,50,50,(int)row["timeLimitMin"]!,
        quest,[],[],[floor.X,floor.Y,floor.Z],null,0) {InstanceContentRow=content};

    ResetProfile();
    return (def,results,catalog);
}
var (definition,results,offline)=CheckContract();
string[] underground=["OF_UNDERGROUND","OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_VARS",
    "OF_SCENES_NEW","OF_QUEST_VARS_SEED"];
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
var maps=Reimagined.Server.TerritoryCatalog.Load(root,false);
Reimagined.Server.FieldWorlds WesternWorld(RunService s,string job,int territory=140)
{
    var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
        Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
    return new(maps,s,skills,travel,
        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
        area=>area==territory?Path.Combine(root,$"data/original-client/spawns/{territory}.json"):null)
        {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,SpecRotations=true,
         NonceSource=()=>"undertow-field-"+job+"-"+Op().Id};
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
    field.Leave(actor,"undertow-return",tick);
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
    foreach(var flag in flags.Append("OF_QUEST_VARS_COMPLETE"))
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
(long Gil,int Items) Balance(RunService runs)
{
    var bag=runs.GetInventorySnapshot(Op());
    return (bag.Gil,bag.Slots.Where(s=>s.ItemId==7060).Sum(s=>s.Quantity));
}

void MustWait(RunService runs)
{
    var next=runs.QuestAccept(Op(),66898,1001029);
    Need(!next.Accepted && next.Reason=="prerequisite","66898 must wait for 66897 report: "+next.Reason);
}
void RunRoute(string job,int variant)
{
    const string actor="test-character";
    string path=Path.Combine(relay,job+".json");
    if(!File.Exists(path) || File.GetAttributes(path).HasFlag(FileAttributes.ReparsePoint))
        throw new InvalidDataException("missing Tidal relay "+job);
    int killBaseline=deaths;
    RunService? currentService=null;
    RunService Open(QuestCatalog catalog)
    {
        currentService?.Dispose();
        var runs=currentService=new RunService(skills,path,saveMode:SaveMode.Deferred);
        reloads++;
        runs.AttachItems(items,starter);
        runs.AttachQuests(catalog,shops);
        Need(runs.GetCharacter("test-owner",actor).Career.SelectedJobId==job,"job switch "+job);
        return runs;
    }
    var trialQuest=offline.Find(quest)!;
    var role=skills.Job(job).PartyRole;
    DutySession Attempt(int id=room,DutyDef? from=null)=>
        new(from??definition,id,DutyParty.Plan(8,role)!,(0,0,0,0,0));
    void Project(RunService runs)
    {
        No(runs.QuestComplete(Op(),66896,1008693,-1),"briefing duplicate after restart");
        MustWait(runs);
        Need(CompanionPlanner.PlanFullDuty(skills,job,50,Attempt().Party) is {Count:7},"role plan "+job);
        Need(!runs.RegisterOfflineTrial(Op(),Attempt()), "registration before acceptance");
        Need(runs.QuestAccept(Op(),quest,trialQuest.IssuerNpc).Accepted, "quest accepted");
        int Stage()=>runs.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==quest).Seq;
        var before=Balance(runs);
        Need(Stage()==1 && !runs.QuestComplete(Op(),quest,trialQuest.ReceiverNpc,-1).Accepted &&
             !runs.QuestDutyCleared(Op(),cfc).Accepted, "no early report or raw CFC result");

        MustWait(runs);
        // A process-local attempt must expire when the deferred store is reopened.
        var expired=Attempt();
        Need(runs.RegisterOfflineTrial(Op(),expired) && expired.Enter(1)==null &&
            expired.DirectorCleared(room,territory,content),"synthetic attempt before reload");
        runs=Open(offline);
        Need(!runs.ClearOfflineTrial(Op(),expired,results,territory,room).Accepted &&
            Stage()==1 && Balance(runs)==before,"reloaded receipt must fail");
        var shortParty=Attempt();
        shortParty.Party.RemoveAt(1);
        Need(!runs.RegisterOfflineTrial(Op(),shortParty) && !runs.RegisterOfflineTrial(Op(),Attempt(0)) &&
             !runs.RegisterOfflineTrial(Op(),Attempt(from:definition with {Territory=374})) &&
             !runs.RegisterOfflineTrial(Op(),Attempt(from:definition with {InstanceContentRow=cfc})),
             "bad identity or undersized party");
        var missing=Attempt();
        Need(missing.Enter(1)==null && !missing.DirectorCleared(room,territory,content),
             "unregistered receipt");
        DutySession Enter(int number)
        {
            var trial=Attempt(number);
            Need(DutyParty.HasFullParty(trial.Party,8) && runs.RegisterOfflineTrial(Op(),trial) &&
                 !runs.RegisterOfflineTrial(Op(),trial) && trial.Enter(1)==null, "fresh full-party session");
            return trial;
        }
        QuestOutcome Apply(DutySession session,int observed=room,int zone=territory)=>
            runs.ClearOfflineTrial(Op(),session,results,zone,observed);
        var abandoned=Enter(room-2);
        Need(abandoned.Wipe()==null && !Apply(abandoned,room-2).Accepted && Stage()==1,
             "wipe without a result");
        Need(abandoned.Leave()==null && !abandoned.DirectorCleared(room-2,territory,content) &&
             !Apply(abandoned,room-2).Accepted && Stage()==1, "withdrawal cannot complete quest");
        var oldRoom=Enter(room-1);
        Need(oldRoom.DirectorCleared(room-1,territory,content), "synthetic previous room");
        var stale=Enter(room);
        Need(stale.DirectorCleared(room,territory,content), "synthetic superseded attempt");
        var current=Enter(room);
        Need(!Apply(oldRoom,room-1).Accepted && !Apply(oldRoom).Accepted, "different room");
        Need(!Apply(stale).Accepted, "different attempt reusing the same room");
        Need(!Apply(current).Accepted && !current.DirectorCleared(room+1,territory,content) &&
             !current.DirectorCleared(room,374,content) && !current.DirectorCleared(room,territory,cfc),
             "unearned or mismatched result");
        foreach(int name in new[]{2505,2550})
            foreach(int basis in new[]{2663,2695,2696,2765})
                Need(current.BossDown(name,baseId:basis)=="not-a-boss" &&
                     current.Phase==DutyPhase.Entered && !current.BossesDown.Any(),
                     $"unproven name/base {name}/{basis}");
        var member=current.Party[^1];
        current.Party.RemoveAt(current.Party.Count-1);
        Need(!current.DirectorCleared(room,territory,content), "lost member before result");
        current.Party.Add(member);
        Need(current.DirectorCleared(room,territory,content) &&
             !current.DirectorCleared(room,territory,content), "synthetic director result once");
        current.Party.RemoveAt(current.Party.Count-1);
        Need(!Apply(current).Accepted, "lost member before projection");
        current.Party.Add(member);
        Need(!Apply(current,room+1).Accepted && !Apply(current,zone:374).Accepted &&
             !runs.QuestDutyCleared(Op(),cfc,current).Accepted, "projection requires bound observation");
        Need(Stage()==1 && Balance(runs)==before, "failed probes moved quest or awarded items");
        var moved=Apply(current);
        Need(moved.Accepted && moved.Entry is {Quest:quest,Seq:255} && Stage()==255 &&
             !Apply(current).Accepted && current.Leave()==null, "one projection to report");
        Need(!runs.QuestComplete(Op(),quest,trialQuest.IssuerNpc,-1).Accepted && Balance(runs)==before,
             "wrong receiver or award before report");

        MustWait(runs);
        Need(!runs.RegisterOfflineTrial(Op(),Attempt()) && Stage()==255 &&
            Balance(runs)==before,"pending report unclaimed");
    }
    void Report(RunService runs)
    {
        var before=Balance(runs);
        MustWait(runs);
        Need(!runs.RegisterOfflineTrial(Op(),Attempt()) &&
            !runs.QuestDutyCleared(Op(),cfc).Accepted &&
            !runs.QuestComplete(Op(),quest,trialQuest.IssuerNpc,-1).Accepted &&
            Balance(runs)==before,"no payment before report");
        var expected=(before.Gil+2908,before.Items+5);
        Need(runs.QuestComplete(Op(),quest,trialQuest.ReceiverNpc,-1).Accepted &&
             !runs.QuestComplete(Op(),quest,trialQuest.ReceiverNpc,-1).Accepted && Balance(runs)==expected,
             "single quest award");

        var restored=Open(offline);
        var log=restored.GetQuestSnapshot(Op());
        Need(log.Completed.Contains(quest) && log.Active.All(q=>q.Quest!=quest) &&
             !restored.QuestComplete(Op(),quest,trialQuest.ReceiverNpc,-1).Accepted && Balance(restored)==expected,
             "single award after reload");

    }

    void Underground()
    {
        const int q=66898,giver=1001029,recipient=1008694;
        var keys=underground;
        var cat=plain;
        var s=Open(cat);
        var before=s.GetInventorySnapshot(Op());
        int town=129;
        var feet=new Vector3(9.193f,20.981f,-15.184f);
        QuestHost Host()
        {
            var h=new QuestHost(s,_=>Op(),Console.WriteLine){CurrentTerritory=()=>town};
            Bind(h,"TownPosition",new Func<Vector3?>(()=>feet));
            return h;
        }
        var host=Host();
        void Reload(){s=Open(cat);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        JsonNode? response=null;
        bool Send(string op,int scene,int count=1,int item=2001216,bool cancel=false)
        {
            var offer=op=="accept";
            var m=new JsonObject{["type"]="quest-op",["questId"]=q,["op"]=op,["npc"]=offer?giver:recipient,
                ["seq"]=offer?0:255,["scene"]=scene,["instance"]=offer?4054953:4629228,["choice"]=-1,["result"]=1,["cancelled"]=cancel};
            if(op=="hand-over")
            {
                m["raw"]=new JsonArray(1);m["eventItem"]=item;
                m["items"]=new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=count});
            }
            response=JsonSerializer.SerializeToNode(host.Handle(m));
            return (bool?)response?["accepted"]==true;
        }
        No(s.QuestAccept(Op(),66899,1008696),"no letter yet");
        foreach(var k in keys.Skip(1))
        {
            Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_SEED"?"off":"0");
            No(s.QuestAccept(Op(),q,giver),"disabled "+k);
            Environment.SetEnvironmentVariable(k,"1");
        }
        Need(!Send("accept",0,cancel:true) && Send("accept",0),"letter offer "+response);
        Reload();
        Need(Entry().Seq==255 && Entry().Vars[1]==16 && !Send("hand-over",2),"letter seed and range");
        feet=new(-117.259f,10,154.761f);town=128;
        Need(!Send("hand-over",2),"wrong territory");
        town=129;
        No(s.QuestHandOver(Op(),q,recipient),"untyped trade");
        No(s.QuestHandOver(Op(),q,recipient,2001215),"different event item");
        Need(!Send("complete",3) && !Send("hand-over",2,2) && !Send("hand-over",2,cancel:true) &&
            !Send("hand-over",2,item:2001215) && !Send("hand-over",3) && Send("hand-over",2),"letter trade "+response);
        Reload();
        Need(Entry().Vars[1]==0 && Entry().ReportTradeConfirmed==recipient && !Send("hand-over",2),"trade persisted");
        Environment.SetEnvironmentVariable("OF_UNDERGROUND","0");
        No(s.QuestComplete(Op(),q,recipient,-1),"no switch bypass");
        Environment.SetEnvironmentVariable("OF_UNDERGROUND","1");
        Need(!Send("complete",3,cancel:true) && Send("complete",3),"report "+response);
        Need((long?)response?["reward"]?["gil"]==1517 && response?["reward"]?["items"] is JsonArray {Count:1} rewards &&
            (int?)rewards[0]?["item"]==31696 && (int?)rewards[0]?["qty"]==1,"coffer "+response);
        Reload();
        Need(!Send("complete",3),"no duplicate");
        CheckSavedReward(s,cat,q,before);
        void Reward(int id,int npc,int gil,int[] choices)
        {
            var bag=s.GetInventorySnapshot(Op());
            int pick=variant%choices.Length;
            No(s.QuestComplete(Op(),id,npc,-1),"missing choice");
            No(s.QuestComplete(Op(),id,npc,choices.Length),"bad choice");
            var result=s.QuestComplete(Op(),id,npc,pick);
            Yes(result,"reward "+id);
            Need(result.Reward?.Gil==gil && result.Reward.Items is [var item] && item.ItemId==choices[pick] &&
                item.Count==(item.ItemId==5825?2:1),"reward mismatch "+id);
            Reload();
            No(s.QuestComplete(Op(),id,npc,pick),"duplicate "+id);
            CheckSavedReward(s,cat,id,bag,pick);
        }
        Yes(s.QuestAccept(Op(),66899,1008696),"accept 66899");
        Reload();
        Reward(66899,1008579,7000,[7301,7317,7327,5825]);
        Yes(s.QuestAccept(Op(),66978,1008579),"accept 66978");
        No(s.QuestComplete(Op(),66978,1008623,0),"missing talk");
        Yes(s.QuestTalk(Op(),66978,1009239),"talk 66978");
        Reload();
        Reward(66978,1008623,658,[7337,7347,5825]);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(66978),"persisted");

    }
    void Unrest()
    {
        const int q=66979;
        var cat=Trial(q,"OF_UNREST","OF_QUEST_EMOTE","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_VARS_SEED");
        var s=Open(cat);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(66978),"unrest handoff");
        var before=s.GetInventorySnapshot(Op());
        int zone=130;
        int[] npc=[1008623,1008700,1004576,1001484,1001605,1006359,1009049,1009049];
        int[] id=[4620907,4620906,4101490,2464927,3955852,4264496,4841545,4841545];
        int[] scene=[0,2,3,4,6,9,13,16],seq=[0,1,2,3,3,4,5,255];
        Vector3[] spots=[new(24.895f,6.973f,-80.022f),new(-132.516f,4.074f,-111.922f),
            new(-141.637f,4.1f,-114.663f),new(93.248f,.341f,-272.572f),new(94.488f,.32f,-272.576f),
            new(177.219f,-1,-317.835f),new(187.569f,-1,-302.911f)];
        var feet=spots[0];

        QuestHost Host()
        {
            var h=new QuestHost(s,_=>Op(),Console.WriteLine)
                {CurrentTerritory=()=>zone,FieldPosition=()=>zone==141?feet:null};
            Bind(h,"TownPosition",new Func<Vector3?>(()=>zone==130?feet:null));
            Bind(h,"UnrestTrial",true);
            return h;
        }
        var host=Host();
        void Reload(){s=Open(cat);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        JsonNode? response=null;
        bool Send(int n,int pick=-1,int? sc=null,int? instance=null,bool cancel=false)
        {
            var op=n==0?"accept":n==7?"complete":"talk";
            var m=new JsonObject{["type"]="quest-op",["questId"]=q,["op"]=op,["npc"]=npc[n],["seq"]=seq[n],
                ["scene"]=sc??scene[n],["instance"]=instance??id[n],["choice"]=pick,["result"]=1,["cancelled"]=cancel};
            response=JsonSerializer.SerializeToNode(host.Handle(m));
            return (bool?)response?["accepted"]==true;
        }
        foreach(int n in new[]{0,1,2})
        {
            feet=spots[n];
            Need(!Send(n,cancel:true) && !Send(n,sc:scene[n]+1) && Send(n),"unrest city "+n+" "+response);
            Reload();
        }
        int first=3+variant%2,second=7-first;
        feet=spots[first];
        Need(!Send(first),"outside field");
        zone=141;
        Need(!Send(first,instance:id[second]) && !Send(first,sc:scene[first]+1) && Send(first),"guard one "+response);
        Reload();
        Need(Entry().Seq==3 && Entry().Vars[0]==1 && Entry().Counters["guardMask"]==(1<<(first-3)) &&
            !Send(first) && !Send(first,sc:scene[first]+1),"one unique guard");
        feet=spots[5];
        Need(!Send(5) && !Send(second),"missing guard and too far");
        feet=spots[second];
        Need(Send(second),"guard two");
        Reload();
        feet=spots[5];
        Need(Entry().Seq==4 && Send(5),"guard report");
        feet=spots[6];
        Need(host.OnEmote(35,"1009049")==null && Send(6),"trembling man");
        Reload();
        int pick=variant%4;
        No(s.QuestComplete(Op(),q,1009049,pick),"missing emote");
        Need(!Send(7,pick) && host.OnEmote(35,null)==null && host.OnEmote(35,"1006359")==null &&
            host.OnEmote(11,"1009049")==null,"targeted soothe only");
        feet=spots[5];
        Need(host.OnEmote(35,"1009049")==null,"distant emote");
        feet=spots[6];
        Need(host.OnEmote(35,"1009049")!=null && host.OnEmote(35,"1009049")==null,"one soothe");
        Reload();
        Need(Entry().Seq==255 && Entry().ReportEmoteConfirmed && Entry().Counters["soothed"]==1,"soothe persisted");
        Need(!Send(7,pick,15) && !Send(7,pick,17) && !Send(7,pick,cancel:true) && !Send(7) && !Send(7,4) &&
            Send(7,pick),"unrest choice "+response);
        Need((long?)response?["reward"]?["gil"]==517 && response?["reward"]?["items"] is JsonArray {Count:1} loot &&
            (int?)loot[0]?["item"]==new[]{7303,7319,7329,5825}[pick] && (int?)loot[0]?["qty"]==(pick==3?2:1),"unrest reward "+response);
        Reload();
        Need(!Send(7,pick) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"unrest once");

        CheckSavedReward(s,cat,q,before,pick);
    }
    void Uprising()
    {
        const int q=69419;
        var cat=Trial(q,"OF_UPRISING","OF_QUEST_EVENT_ENEMIES","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_VARS_SEED");
        var s=Open(cat);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(66979),"uprising handoff");
        var before=s.GetInventorySnapshot(Op());
        int zone=141;
        var start=new Vector3(187.569f,-1,-302.911f);
        var feet=start;
        Reimagined.Server.FieldWorlds? field=null;

        QuestHost Host()
        {
            var h=new QuestHost(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
                {StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet};
            Bind(h,"UprisingTrial",true);
            Bind(h,"UprisingCorpses",new Func<IEnumerable<string>>(()=>field?.QuestMonsters(actor)
                .Where(m=>m.State=="Dead").Select(m=>m.Id)??[]));
            return h;
        }
        var host=Host();
        void Reload(){s=Open(cat);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        JsonNode? reward=null;
        bool Send(int stage,int scene,int choice=-1,bool cancel=false)
        {
            bool leader=stage is 0 or 255;
            var req=new JsonObject{["type"]="quest-op",["op"]=stage==0?"accept":stage==255?"complete":"talk",
                ["questId"]=q,["seq"]=stage,["npc"]=leader?1009049:1009050,["instance"]=leader?4841545:4841623,
                ["scene"]=scene,["choice"]=choice,["result"]=1,["cancelled"]=cancel};
            var reply=JsonSerializer.SerializeToNode(host.Handle(req));
            reward=reply?["reward"];
            return (bool?)reply?["accepted"]==true;
        }
        Need(!Send(0,0,cancel:true) && Send(0,0),"uprising offer");
        Reload();
        Need(!Send(1,2) && !s.QuestFieldSpawns(Op()).Any(),"remote contact");
        var point=new Vector3(57.42f,-5.29f,-1.266f);
        feet=point;
        zone=140;
        Need(!Send(1,2),"wrong zone");
        zone=141;
        Need(!Send(1,15) && !Send(1,2,cancel:true) && Send(1,2),"contact");
        Reload();
        Need(!Send(1,2) && !Send(2,15),"already engaged");
        int[] rows=[4841637,4841638,4841640,4841641,4841642,4841643,4841644];
        int[] names=[2868,2868,2868,2868,2868,2869,2870];
        int[] bases=[2852,2852,3114,3115,3115,3116,3117];
        var pending=rows.ToList();
        if(variant%2==1) pending.Reverse();
        while(pending.Count>0)
        {
            var mobs=s.QuestFieldSpawns(Op());
            Need(Entry().Seq==1 && Entry().Counters["uprisingKills"]==7-pending.Count &&
                mobs.Select(m=>(int)m.LayoutInstanceId).Order().SequenceEqual(pending.Order()),"pending "+pending.Count);
            int row=pending[0],i=Array.IndexOf(rows,row);
            var mob=mobs.Single(m=>m.LayoutInstanceId==row);
            Need(mob.BNpcBaseId==bases[i] && mob.BNpcNameId==names[i],"identity "+row);
            feet=new((float)mob.X,(float)mob.Y,(float)mob.Z);
            field=WesternWorld(s,job,141);
            var dead=ConfirmFieldDeath(s,field,host,job,feet,q,1,row,mob.BNpcNameId,141);
            field=null;
            pending.RemoveAt(0);
            Reload();
            Need(!host.OnEnemyDefeated(mob.BNpcNameId,"stale",dead).Any(),"stale death");
        }
        feet=point;
        Need(Entry().Seq==2 && !s.QuestFieldSpawns(Op()).Any() && !Send(2,2) && Send(2,15),"post-fight");
        Reload();
        feet=start;
        int pick=variant%3;
        int[] rewards=[7339,7349,5825];
        Need(Entry().Seq==255 && !Send(255,21) && !Send(255,21,3) && Send(255,21,pick),"report");
        Need((long?)reward?["gil"]==1200 && (int?)reward?["items"]?[0]?["item"]==rewards[pick] &&
            (int?)reward?["items"]?[0]?["qty"]==(pick==2?2:1),"award "+reward);
        Reload();
        Need(!Send(255,21,pick),"duplicate");

        CheckSavedReward(s,cat,q,before,pick);
        cat=plain;
        Reload();
        void Next(int id,int giver,int[] contacts,int receiver,int[] choices)
        {
            var bag=s.GetInventorySnapshot(Op());
            Yes(s.QuestAccept(Op(),id,giver),"accept "+id);
            Reload();
            foreach(int npc in contacts)
            {
                No(s.QuestComplete(Op(),id,receiver,0),"early "+id);
                Yes(s.QuestTalk(Op(),id,npc),"talk "+npc);
                Reload();
            }
            No(s.QuestComplete(Op(),id,receiver,-1),"missing choice");
            int index=variant%choices.Length;
            var r=s.QuestComplete(Op(),id,receiver,index);
            Yes(r,"reward "+id);
            Need(r.Reward?.Gil==0 && r.Reward.Items is [var item] && item.ItemId==choices[index] &&
                item.Count==(item.ItemId==5825?2:1),"item "+id);
            Reload();
            No(s.QuestComplete(Op(),id,receiver,index),"duplicate "+id);
            CheckSavedReward(s,cat,id,bag,index);
        }
        Next(69420,1009049,[1009055,1009056,1009175],1004576,[7302,7318,7328,5825]);
        Next(66982,1004576,[],1001821,[7338,7348,5825]);
        Next(66983,1009057,[],1008579,[7300,7316,7326,5825]);
        Next(66984,1008579,[1000168,1003027],1009097,[7336,7346,5825]);

    }
    try
    {
        ResetProfile();
        foreach(var key in underground) Environment.SetEnvironmentVariable(key,"1");
        var start=Open(offline);
        var snapshot=start.GetQuestSnapshot(Op());
        var completed=snapshot.Completed.ToHashSet();
        Need(prior.All(completed.Contains) && !completed.Contains(69421) &&
            !route.Skip(1).Any(completed.Contains),"expected Tidal completion set "+job);
        switch(phase)
        {
            case "project":
                Need(!snapshot.Active.Any() && !completed.Contains(quest),"must start immediately after 66896");
                Project(start);
                break;
            case "report":
                Need(snapshot.Active is [{Quest:quest,Seq:255}] && !completed.Contains(quest),"must have unclaimed 66897");
                Report(start);
                break;
            case "follow":
                Need(!snapshot.Active.Any() && completed.Contains(quest),"must have reported 66897");
                var before=Balance(start);
                No(start.QuestComplete(Op(),quest,trialQuest.ReceiverNpc,-1),"duplicate report in new process");
                Need(!start.RegisterOfflineTrial(Op(),Attempt()) && Balance(start)==before,"no second reward");
                Underground();
                Unrest();
                Uprising();
                break;
        }
        ResetProfile();
        var end=Open(offline);
        var saved=end.GetQuestSnapshot(Op());
        if(phase=="report") completed.Add(quest);
        if(phase=="follow") completed.UnionWith(route.Skip(1));
        Need(completed.SetEquals(saved.Completed) && !saved.Completed.Contains(69421),"unexpected quest progress "+job);
        if(phase=="project")
            Need(saved.Active is [{Quest:quest,Seq:255}],"missing pending report");
        else Need(!saved.Active.Any(),"unexpected active quest "+job);
        Need(deaths-killBaseline==(phase=="follow"?7:0),"unexpected field events "+job);
        Console.WriteLine($"PASS {job} {phase} synthetic CFC72, {deaths-killBaseline} field kills, 69421 pending");
    }
    finally {currentService?.Dispose();ResetProfile();}
}

string[] jobs=["THM","GLA","PGL","LNC","ARC","CNJ","MRD","ACN"];
for(int i=0;i<jobs.Length;i++) RunRoute(jobs[i],i);
Console.WriteLine($"PASS Undertow {phase} {jobs.Length} jobs, {asserts} checks, {reloads} store opens, {deaths} field kills");
return 0;
}
catch(Exception e) { Console.Error.WriteLine(e); return 1; }
