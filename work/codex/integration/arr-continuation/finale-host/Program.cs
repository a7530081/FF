// Adapted from takeover3/arr-city-rules CheckUniform. Offline synthetic fixtures only.
// IC5060 uses isolated synthetic actor observations. Duty credits use server-side callbacks, not real clears.
// IC5061 uses a field simulation for each job with scripted abandon and an optional retry kit.
using Reimagined.Runs;
using static Reimagined.Runs.BattleStageReceipt;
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
foreach(var name in new[]{"QUEST_EVENT_ENEMIES","QUEST_RANGE","QUEST_RANGE_FALLBACK","QB5061","DUTY_CASTRUM_TRIAL","DUTY_PRAETORIUM_TRIAL","DUTY_ULTIMA_TRIAL","DUTY","DUTY_COMBAT","WORKSHOP_TRIAL","QB_PROMPT","QUEST_EMOTE","ROOM_WARP","SCENES_NEW","QUEST_VARS","QUEST_ALLOW_HANDOVER","QUEST_REPORT_TRADE","QUEST_EOBJ","QUEST_EOBJ_SPAWN"})
    Environment.SetEnvironmentVariable("OF_"+name,"1");
Environment.SetEnvironmentVariable("OF_QUEST_BATTLE","instance");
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

var plain=QuestCatalog.Load(original);
var dutyRoot=Path.Combine(root,"data/original-client/duties");
var dutyData=DutyCatalog.Load(dutyRoot,false);
var castrumCatalog=DutyCatalog.Load(dutyRoot,false,castrumTrial:true);
var praetorium=DutyCatalog.Load(dutyRoot,false,praetoriumTrial:true,ultimaTrial:true);
var manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
Need(manorMaps.RegisterFinaleTrial(),"finale terrain");
var bindings=QuestBattleInstanceDef.Load(Path.Combine(root,"data/original-client/quest-battles/instance-bindings.json"));
CastrumChecks.Check();
    var uniformPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"uniform"),[69408,69409,70058],Console.WriteLine);
    // TC IsAcceptDirectorResult checks SEQ_3 despite the static result listener on 4.
    // No playable registration until the battle world and encounter are bound.
    var westDoc=JsonNode.Parse(File.ReadAllBytes(uniformPath))!.AsObject();
    var westRow=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"work/codex/takeover3/arr-city-rules/70057-isolated.json")))!;
    var westSteps=westRow["steps"]!.AsArray();
    var westEntry=westSteps.Single(x=>(int)x!["seq"]! == 3)!;
    var westReturn=westSteps.Single(x=>(int)x!["seq"]! == 4)!;
    Need((int)westEntry["targetEobj"]![0]!["eobjId"]! == 2002252 &&
        (int)westEntry["targetEobj"]![0]!["levelRow"]! == 4301817,"west marker");
    Need((int)westEntry["questBattleId"]! ==5060 && (int)westReturn["arrivalTerritory"]! ==140,"west battle and return");
    westDoc["quests"]!.AsArray().Add(westRow);
    Need(plain.Find(69409)==null && !dutyData.Duties.ContainsKey(15),"Castrum closed by default");
    foreach(var flag in new[]{"OF_DUTY","OF_DUTY_COMBAT","OF_DUTY_CASTRUM_TRIAL","OF_SCENES_NEW"})
    {
        Environment.SetEnvironmentVariable(flag,"0");
        Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"castrum-off"),[69409],Console.WriteLine)==original,"Castrum closed "+flag);
        Environment.SetEnvironmentVariable(flag,"1");
    }
    Need(plain.Find(70058)==null && bindings[70058].AllBound,"finale trial only");
    bool OnDisk(string path)=>File.Exists(Path.Combine(root,"data/original-client",path));
    Need(QuestTrial.FinaleFiles(OnDisk),"finale prerequisites");
    foreach(var file in new[]{"duties/cfc-16.json","duties/cfc-830.json","spawns/encounters/1044.json",
        "spawns/encounters/1048.json","quest-battles/instance-qb5061.json","npcs/1053.json","travel/zone-lines.json",
        "spawns/1044.json","spawns/1048.json"})
        Need(!QuestTrial.FinaleFiles(p=>p==file ? !OnDisk(p) : OnDisk(p)),"finale missing or shadowed "+file);
    foreach(var (flag,value) in new[]{("OF_QB_WIRE","companions, NoEnemies"),("OF_DUTY_PRAETORIUM_TRIAL","0"),("OF_DUTY_ULTIMA_TRIAL","0"),("OF_DUTY","0"),("OF_QB5061","0"),("OF_QB_BIND","strict"),("OF_DUTY_COMBAT","0"),("OF_NO_TRAVEL","1")})
    {
        var saved=Environment.GetEnvironmentVariable(flag);
        Environment.SetEnvironmentVariable(flag,value);
        Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"finale-off"),[70058],Console.WriteLine)==original,"finale closed "+flag);
        Environment.SetEnvironmentVariable(flag,saved);
    }
    var westPath=Path.Combine(sandbox,"west-865.json");
    File.WriteAllText(westPath,westDoc.ToJsonString());
    var uniformTrial=QuestCatalog.LoadTrial(westPath,original);
    Need(plain.Find(70057)==null && uniformTrial.Find(70057)?.IsTrial==true,"west isolated");
    CheckArchonBinding();
void CheckArchonBinding()
{
    const int quest=70057;
    var bindings=QuestBattlePrompt.Discover(original)!;
    Need(!QuestBattlePrompt.ArchonTrial && !QuestBattlePrompt.BattleTable.Load(bindings).ByQuest.ContainsKey(quest),
        "5060 defaults off");
    var flags=new Dictionary<string,string?> {["OF_QB5060"]="1",["OF_QUEST_TRIAL"]="70057"};
    var saved=flags.ToDictionary(x=>x.Key,x=>Environment.GetEnvironmentVariable(x.Key));
    try
    {
        foreach(var (key,value) in flags) Environment.SetEnvironmentVariable(key,value);
        var trial=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/trial/70057.json")))!;
        var isolated=Path.Combine(sandbox,"reviewed-archon.json");
        File.WriteAllText(isolated,new JsonObject{["quests"]=new JsonArray(trial)}.ToJsonString());
        var reviewed=QuestCatalog.LoadTrial(isolated,original);
        var q=reviewed.Find(quest)!;
        Need(reviewed.ServedFor(q,"quest-battle") && reviewed.ServedFor(q,"eobj-interact") &&
            QuestBattleInstanceDef.Load(bindings).TryGetValue(quest,out var def) &&
            def is {QuestBattleId:5060,PromptSeq:3,PromptScene:7,RequestKind:11,AllBound:true,Cfc:865,
                HostTerritoryId:140,TerritoryTypeId:1049,Enemies.Count:6},"5060 reviewed route");
        using var probe=new RunService(skills,Path.Combine(sandbox,"reviewed-archon-state.json"),saveMode:SaveMode.Deferred);
        probe.AttachQuests(reviewed);
        Need(probe.ArchonReady && !reviewed.ServedFor(q with {Level=48},"quest-battle"),"5060 strict shape");
        CheckArchonReceiver(probe);
        foreach(var (key,value) in new[]{("OF_QB5060","0"),("OF_QUEST_TRIAL","70058"),("OF_QUEST_VARS","0"),
            ("OF_QUEST_BATTLE","aid-win"),("OF_QB_PROMPT","0"),("OF_DUTY","0"),("OF_DUTY_COMBAT","0"),
            ("OF_QUEST_EOBJ","0"),("OF_QUEST_EOBJ_SPAWN","0"),("OF_SCENES_NEW","0"),("OF_QB_BIND","strict"),
            ("OF_QB_WIRE","NoEnemies"),("OF_QB_WIRE","seq=early"),("OF_QB_WIRE","names=candidate"),
            ("OF_QB_PROMPT_WIRE","check=none"),("OF_QB_PROMPT_WIRE","yes=ct823")})
        {
            var old=Environment.GetEnvironmentVariable(key);
            try
            {
                Environment.SetEnvironmentVariable(key,value);
                Need(!probe.ArchonReady && !reviewed.Battles.Served(quest),"5060 refused "+key+"="+value);
            }
            finally { Environment.SetEnvironmentVariable(key,old); }
        }
        var path=Path.Combine(sandbox,"instance-bindings.json");
        var binding=Path.Combine(sandbox,"instance-qb5060.json");
        void Absent(string why)=>Need(!QuestBattlePrompt.BattleTable.Load(path).ByQuest.ContainsKey(quest) &&
            !QuestBattleInstanceDef.Load(path).ContainsKey(quest),"5060 "+why);
        File.WriteAllText(path,"{\"battles\":[]}");
        Absent("missing sidecar");
        var content=File.ReadAllText(Path.Combine(Path.GetDirectoryName(bindings)!,"instance-qb5060.json"));
        File.WriteAllText(binding,content+" ");
        Absent("sidecar differs");
        File.WriteAllText(binding,content.ReplaceLineEndings("\r\n"));
        Need(QuestBattlePrompt.BattleTable.Load(path).Served(quest),"5060 CRLF copy");
        File.WriteAllText(path,"{\"battles\":[{\"questId\":70057,\"questBattleId\":59}]}");
        Absent("conflicting generic quest");
        File.WriteAllText(path,"{\"battles\":[{\"questId\":70058,\"questBattleId\":5060}]}");
        Absent("conflicting generic content");
    }
    finally { foreach(var (key,value) in saved) Environment.SetEnvironmentVariable(key,value); }
}
// The actual QuestHost.Handle drives each interaction. Only the world callback is
// a probe: it returns a refusal and never starts a field or reports victory.
void CheckArchonReceiver(RunService service)
{
    const int id=70057;
    service.AttachItems(items,starter);
    service.CreateCharacter(Op(),"PGL");
    RouteLevel(service,"PGL",49);
    service.QuestGrant(Op(),[66058,66238]);
    int zone=212, checks=0, enters=0;
    System.Numerics.Vector3? feet=null;
    var receiver=new QuestHost(service,_=>Op(),_=>{}) {CurrentTerritory=()=>zone,FieldPosition=()=>feet};
    receiver.StationBattleCheck=(q,b,n,e,r)=>
    {
        Need((q,b,n,e,r)==(id,5060,0,2002252,4301817),"5060 routed marker check");
        checks++;
        return new QuestOutcome("battle-check",q,true,null,null,false,false,null,[]);
    };
    receiver.StationBattleEnter=(q,b,n,e,r,i)=>
    {
        Need((q,b,n,e,r,i)==(id,5060,0,2002252,4301817,0),"5060 routed marker enter");
        enters++;
        return new QuestOutcome("battle-enter",q,false,"synthetic-world-not-started",null,false,false,null,[]);
    };
    bool Submit(string action,int seq,int scene,int npc,int row,int? choice=null,int kind=11,int? result=1,bool cancelled=false)
    {
        bool battle=action is "battle-enter" or "battle-check";
        var reply=receiver.Handle(new JsonObject{["type"]="quest-op",["op"]=action,["questId"]=id,
            ["seq"]=seq,["scene"]=scene,["npc"]=npc,["instance"]=row,["choice"]=choice,["cancelled"]=cancelled,
            ["kind"]=battle?kind:0,["questBattleId"]=battle?5060:0,["eobj"]=battle?2002252:0,["result"]=result});
        return (bool?)JsonSerializer.SerializeToNode(reply)!["accepted"]==true;
    }
    bool Offer()=>Submit("accept",0,1,1006690,4259225);
    Need(!Offer(),"5060 no server position");
    feet=new(39.292f,1.205f,.809f);
    Need(!Submit("accept",0,0,1006690,4259225) && !Submit("accept",0,1,1006690,4259225,cancelled:true) &&
        Offer() && !Offer(),"5060 offer confirmation exactly once");
    feet=new(-467.254f,22.997f,-475.189f);
    Need(!Submit("talk",1,2,1006578,4265821),"5060 briefing in wrong zone");
    zone=140;
    Need(Submit("talk",1,2,1006578,4265821) && !Submit("talk",2,3,1006633,4265831),"5060 field briefing and distant actor");
    feet=new(-396.75f,27.874f,-739.284f);
    Need(Submit("talk",2,3,1006633,4265831) && !Submit("battle-check",3,7,0,4301817),"5060 approach and distant marker");
    feet=new(-662.24f,62.3475f,-805.4759f);
    Need(!Submit("battle-enter",3,7,0,4301817,result:null) && !Submit("battle-enter",3,7,0,4301817,result:0) &&
        !Submit("battle-check",3,7,0,4301817,kind:10) && !Submit("battle-check",3,6,0,4301817) &&
        !Submit("battle-check",3,7,0,4301818) && !Submit("battle-check",2,7,0,4301817) &&
        checks==0 && enters==0,"5060 invalid prompt never delegated");
    Need(Submit("battle-check",3,7,0,4301817,result:null) && !Submit("battle-enter",3,7,0,4301817) &&
        checks==1 && enters==1 && service.ArchonEntryReady(Op()),"5060 only a checked request reaches the callback");
    Need(!Submit("room-arrival",4,11,0,0) && !Submit("battle-result",3,7,0,4301817),"5060 no self-award");
    CollectWest(service);
    zone=1049;
    Need(!Submit("room-arrival",4,11,0,0),"5060 no report in arena");
    zone=140;
    Need(!Submit("room-arrival",4,7,0,0) && Submit("room-arrival",4,11,0,0,result:null) &&
        !Submit("room-arrival",4,11,0,0),"5060 return exactly once");
    Need(!Submit("complete",255,12,1006578,4265821,3),"5060 remote reward refused");
    feet=new(-467.254f,22.997f,-475.189f);
    var before=service.GetInventorySnapshot(Op());
    Need(!Submit("complete",255,12,1006578,4265821) && !Submit("complete",255,12,1006578,4265821,4) &&
        Submit("complete",255,12,1006578,4265821,5826) && !Submit("complete",255,12,1006578,4265821,3),
        "5060 reward choice and duplicate refusal");
    CheckSavedReward(service,uniformTrial,id,before,3);
    Console.WriteLine("PASS 70057 QuestHost interactions, synthetic battle and report");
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
void RouteLevel(RunService service,string job,int target)
{
    int level=service.GetQuestSnapshot(Op()).Level;
    if(level>=target) return;
    service.GrantCareerExperience(Op(),job,Enumerable.Range(level,target-level).Sum(RunService.CareerExperienceToNext));
    Need(service.GetQuestSnapshot(Op()).Level>=target,"synthetic route level");
}
// This test is deliberately synthetic. No client, spawn identities or timing are inferred.
// Keep the old batch input for negative tests and for checking the persisted receipt only.
Operation CollectWest(RunService service)
{
    var roster = new Actors(new(1,1),new(2,1),new(3,1),new(4,1),new(5,1),new(6,1));
    Snapshot Attempt() => new(new Ticket(140,2002252,4301817,roster),"test-owner","test-character",1049,5060,true);
    var world=Attempt();
    BattleStageReceipt Begin() => Begin5060(service,()=>world,enabled:true)
        ?? throw new InvalidDataException("west no collector for synthetic attempt");
    Fact[] Facts()
    {
        var id=world.Ticket.Id;
        return [
            new(id,1,roster.Boss,Kind.Health,100,0),
            new(id,2,roster.A,Kind.Health,1,0),
            new(id,3,roster.B,Kind.Health,1,0),
            new(id,4,roster.C,Kind.Health,1,0),
            new(id,5,roster.D,Kind.Health,1,0),
            new(id,6,roster.Boss,Kind.Health,100,25),
            new(id,7,roster.Director,Kind.TransitionStarted),
            new(id,8,roster.Director,Kind.TransitionConfirmed),
            new(id,9,roster.Boss,Kind.Health,25,0),
            new(id,10,roster.Director,Kind.EndConfirmed)
        ];
    }

    // Snapshot reads through the operation store change its revision. Keep them outside a live ticket.
    var before=service.GetInventorySnapshot(Op());
    var invalid=Begin();
    var first=Facts();
    Need(invalid.Observe(first[0])==Status.Accepted &&
        invalid.Observe(first[1] with {Sender=new(roster.A.Entity,2)})==Status.Failed &&
        invalid.Observe(first[1])==Status.Rejected && invalid.Replay()==null,"west changed actor generation");

    world=Attempt();
    var late=Begin();
    var lost=Facts();
    foreach (var fact in lost[..^1]) Need(late.Observe(fact)==Status.Accepted,"west before late death");
    world=world with {Alive=false};
    Need(late.Observe(lost[^1])==Status.Failed && late.Replay()==null,"west death before end");
    Need(service.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==70057).Seq==3,"west retryable after defeat");

    world=Attempt();
    var receipt=Begin();
    Need(Begin5060(service,()=>world,enabled:true)==null && receipt.Observe(lost[0])==Status.Rejected,
        "west single collector and stale attempt");
    var stream=Facts();
    foreach (var fact in stream[..^1])
    {
        Need(receipt.Observe(fact)==Status.Accepted && receipt.Observe(fact)==Status.Duplicate,
            "west ordered fact "+fact.Serial);
    }
    Need(receipt.Replay()==null,"west lethal hit alone cannot settle");
    Need(receipt.Observe(stream[^1])==Status.Ready && receipt.Observe(stream[^1])==Status.Duplicate,
        "west living director confirmation");
    Need(receipt.Replay() is {Accepted:true,Entry.Seq:4,Reward:null,CompleteFlag:false} &&
        receipt.Replay()==null,"west single settlement");
    var after=service.GetInventorySnapshot(Op());
    Need(before.Gil==after.Gil && before.Slots.SequenceEqual(after.Slots),"west no loot before report");
    // This key must match Begin5060, so a post-reload batch retry can only read that committed result.
    return new("stage-5060-"+world.Ticket.Id.ToString("N"),world.Owner,world.Character);
}
void Replay(string job,string order,QuestCatalog trial,IReadOnlyDictionary<int,QuestBattleInstanceDef> table, Func<RunService> resume, Func<RunService> basic)
{
    const int minfilia=1006573,sandsLeader=1006690;
    var s=resume();
    QuestEntry Active(int id)=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    const int west=70057,liaison=1006578,adalbert=1006633;
    RouteLevel(s,job,49);
    No(s.QuestAccept(Op(),west,minfilia),"west wrong Minfilia");
    // Independent sidequest prerequisite in this synthetic replay.
    if (!s.GetQuestSnapshot(Op()).Completed.Any(x=>x is 66236 or 66237 or 66238))
        s.QuestGrant(Op(),[66236]);
    Yes(s.QuestAccept(Op(),west,sandsLeader),"west accept");
    No(s.QuestTalk(Op(),west,adalbert),"west briefing required");
    Yes(s.QuestTalk(Op(),west,liaison),"west briefing");
    var early=Op();
    Need(s.ReplayCastrum5060(early,CastrumChecks.Trace(early)).Reason=="wrong-stage" &&
        Active(west).Seq==2,"west no complete trace at seq2");
    Yes(s.QuestTalk(Op(),west,adalbert),"west approach");
    No(s.QuestInteract(Op(),west,2002252,4301817),"west no click victory");
    No(s.QuestRoomArrival(Op(),west,140,4,11),"west premature landing");
    No(s.QuestBattleResult(Op(),west,865,true),"west CFC is not content");
    string westAttempt=job+"-"+order;
    // Load the actual instance table even though the quest row above is only a fixture.
    // A standalone receipt demonstration must never be mistaken for an enabled world.
    var beforeGate=s.GetInventorySnapshot(Op());
    var westHost=new QuestBattleInstanceHost(table,trial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(""))
    {
        DutyOn=()=>true, SourceTerritory=()=>140,
        EnterWorld=(_,_,_)=>throw new InvalidDataException("unexpected 5060 live entry")
    };
    var westGate=new StationTrial(new(false,StationTrial.BattleInstance),trial,s,_=>Op(),_=>{}){Instance=westHost};
    Need(Active(west).Seq==3 && !table.ContainsKey(west),"review new 5060 instance binding");
    Need(westGate.BattleCheck(west,5060,0,2002252,4301817) is {Accepted:false,Reason:"not-in-allow-list"} &&
         westGate.BattleEnter(west,5060,0,2002252,4301817) is {Accepted:false,Reason:"not-in-allow-list"},
         "5060 must be refused by the instance table");
    Need(westHost.Current==null && westHost.TakePendingEnter()==null && westHost.Result("won")==null,
         "no live 5060 outcome without entry");
    var westFront=new QuestHost(s,_=>Op(),_=>{}){CurrentTerritory=()=>140};
    var raw=JsonSerializer.SerializeToNode(westFront.Handle(new JsonObject{
        ["type"]="quest-op",["op"]="battle-result",["questId"]=west,["questBattleId"]=5060,["won"]=true}))!;
    Need((bool?)raw["accepted"]==false && (string?)raw["reason"]=="instance-result-required",
         "5060 front raw win refused");
    Need(s.QuestBattleResult(Op(),west,5060,true) is {Accepted:false,Reason:"phase-replay-required"},
         "5060 rules raw win refused");
    s=resume();
    var afterGate=s.GetInventorySnapshot(Op());
    Need(Active(west).Seq==3 && !s.GetQuestSnapshot(Op()).Completed.Contains(west) &&
         afterGate.Gil==beforeGate.Gil && beforeGate.Slots.SequenceEqual(afterGate.Slots),"5060 refusal persisted");
    Console.WriteLine($"PASS IC5060 gate {job} no binding, no world, no raw win, seq 3 on reload");
    void RejectWest(string reason, Func<CastrumPhaseRules.Observation[],CastrumPhaseRules.Observation[]> change)
    {
        var op=Op();
        var rejected=s.ReplayCastrum5060(op,change(CastrumChecks.Trace(op)));
        Need(!rejected.Accepted && rejected.Reason==reason && Active(west).Seq==3,
            $"west expected {reason}, got {rejected.Reason}");
    }
    RejectWest("invalid-observation",t=>{t[1]=t[1] with {Attempt="other"};return t;});
    RejectWest("invalid-observation",t=>{t[1]=t[1] with {Content=865};return t;});
    RejectWest("invalid-sequence",t=>{t[2]=t[1];return t;});
    RejectWest("invalid-observation",t=>{t[2]=t[2] with {Add=t[1].Add};return t;});
    RejectWest("unfinished",t=>t[..^1]);
    RejectWest("events-after-end",t=>[..t,t[^1] with {Serial=t.Length+1}]);
    RejectWest("battle-lost",t=>{t[^1]=t[^1] with {Alive=false};return t;});
    s=resume();
    Need(Active(west).Seq==3,"west retry persisted");
    var westOp=CollectWest(s);
    var trace=CastrumChecks.Trace(westOp);
    var repeated=Op();
    No(s.ReplayCastrum5060(repeated,CastrumChecks.Trace(repeated)),"west already advanced");
    Console.WriteLine($"PASS IC5060 synthetic actor receipt {westAttempt} failure and retry");
    No(s.QuestBattleResult(Op(),west,5060,true),"west duplicate result");
    s=resume();
    Need(Active(west).Seq==4,"west landing persisted");
    Yes(s.ReplayCastrum5060(westOp,trace),"west same receipt after reload");
    try
    {
        s.ReplayCastrum5060(westOp,CastrumChecks.Trace(westOp,false));
        throw new InvalidDataException("west accepted altered receipt");
    }
    catch(RuleException e) when(e.Code=="operation-conflict") {}
    Need(Active(west).Seq==4,"west replay did not advance landing");
    Console.WriteLine($"PASS IC5060 receipt {westAttempt} persisted replay and conflict");
    No(s.QuestComplete(Op(),west,liaison,-1),"west return required");
    No(s.QuestRoomArrival(Op(),west,1049,4,11),"west still in arena");
    No(s.QuestRoomArrival(Op(),west,140),"west missing return scene");
    No(s.QuestRoomArrival(Op(),west,140,3,11),"west stale sequence");
    No(s.QuestRoomArrival(Op(),west,140,4,7),"west wrong scene");
    Yes(s.QuestRoomArrival(Op(),west,140,4,11),"west return");
    No(s.QuestRoomArrival(Op(),west,140,4,11),"west duplicate return");
    No(s.QuestComplete(Op(),west,adalbert,-1),"west wrong recipient");
    No(s.QuestComplete(Op(),west,liaison,-1),"west needs reward choice");
    No(s.QuestComplete(Op(),west,liaison,4),"west reward out of bounds");
    var westChoice=Array.IndexOf(new[]{"THM","GLA","PGL","LNC","ARC","CNJ","MRD","ACN"},job)%4;
    s=CheckedReport(s,trial,west,liaison,westChoice,"west report",resume);
    No(s.QuestComplete(Op(),west,liaison,westChoice),"west duplicate reward");
    Need(basic().GetQuestSnapshot(Op()).Completed.Contains(west),"west saved");
    const int road=66573,morale=69408,contact=1006638,leader=1006647,reporter=1006646;
    s=resume();
    No(s.QuestAccept(Op(),morale,contact),"road still pending");
    int roadZone=140;
    System.Numerics.Vector3 roadFeet=new(-467.254f,22.997f,-475.189f);
    var roadHost=new QuestHost(s,_=>Op(),_=>{}){CurrentTerritory=()=>roadZone,FieldPosition=()=>roadFeet};
    bool Road(string action,int seq,int scene,int npc,int instance)
    {
        var reply=roadHost.Handle(new JsonObject{["type"]="quest-op",["op"]=action,["questId"]=road,["seq"]=seq,
            ["scene"]=scene,["npc"]=npc,["instance"]=instance,["result"]=1,["choice"]=-1});
        return (bool?)JsonSerializer.SerializeToNode(reply)!["accepted"]==true;
    }
    Need(Road("accept",0,0,liaison,4265821),"road offer at the Western Thanalan liaison");
    var beforeRoad=s.GetInventorySnapshot(Op());
    bool RefusedRoad(int scene=2,int instance=4268906)=>!Road("complete",255,scene,contact,instance) &&
        Active(road).Seq==255 && s.GetInventorySnapshot(Op()).Gil==beforeRoad.Gil;
    Need(RefusedRoad(),"road no remote report");
    roadZone=147;
    Need(RefusedRoad(),"road no distant report");
    roadFeet=new(38.009f,4.054f,420.279f);
    Need(RefusedRoad(3) && RefusedRoad(instance:4268907),"road exact scene and placement");
    No(s.QuestComplete(Op(),road,liaison,-1),"road wrong contact");
    s=CheckedReport(s,trial,road,contact,-1,"road to northern Thanalan",resume);
    Yes(s.QuestAccept(Op(),morale,contact),"morale offer");
    No(s.QuestEmote(Op(),morale,1006648,30),"no morale before orders");
    Yes(s.QuestTalk(Op(),morale,leader),"morale briefing");
    No(s.QuestEmote(Op(),morale,leader,30),"morale wrong target");
    int encouraged=0;
    foreach(char letter in order)
    {
        int soldier=1006648+"agm".IndexOf(letter);
        No(s.QuestTalk(Op(),morale,soldier),"talk cannot encourage");
        No(s.QuestEmote(Op(),morale,soldier,59),"salute cannot encourage");
        var post=soldier switch
        {
            1006648 => new System.Numerics.Vector3(-76.103f,49.987f,-59.495f),
            1006649 => new System.Numerics.Vector3(-34.521f,47,32.743f),
            _ => new System.Numerics.Vector3(-85.173f,48,-34.404f)
        };
        var pos=System.Numerics.Vector3.Zero;
        var fieldHost=new QuestHost(s,_=>Op(),_=>{}){CurrentTerritory=()=>147,FieldPosition=()=>pos};
        Need(fieldHost.OnEmote(30,soldier.ToString())==null,"no remote encouragement");
        pos=post;
        var bypass=fieldHost.Handle(new JsonObject{["type"]="quest-op",["op"]="emote",["questId"]=morale,
            ["npc"]=soldier,["seq"]=2,["scene"]=24,["emote"]=30});
        Need((bool?)JsonSerializer.SerializeToNode(bypass)!["accepted"]==false,"no quest-op emote shortcut");
        Need(fieldHost.OnEmote(30,soldier.ToString())!=null,"observed encouragement");
        s=resume();
        No(s.QuestEmote(Op(),morale,soldier,30),"no repeated encouragement");
        if (++encouraged<3)
            Need(Active(morale).Seq==2 && Active(morale).Counters.GetValueOrDefault("UI8AL")==encouraged,"morale persisted count");
    }
    Need(Active(morale).Seq==255,"morale report ready");
    No(s.QuestComplete(Op(),morale,reporter,-1),"morale reward required");
    s=CheckedReport(s,trial,morale,reporter,westChoice,"morale reward",resume);
    No(s.QuestComplete(Op(),morale,reporter,westChoice),"morale duplicate");
    Need(basic().GetQuestSnapshot(Op()).Completed.Contains(morale),"morale saved");
    const int fort=69409,raubahn=1006657;
    s=resume();
    RouteLevel(s,job,50);
    Yes(s.QuestAccept(Op(),fort,reporter),"Castrum offer");
    bool FortOpen()=>DutyHost.UnlockQuests(s.GetQuestSnapshot(Op())).Contains(fort);
    var castrum=new DutyHost(castrumCatalog,s,_=>Op(),_=>{},()=>
    {
        var snap=s.GetQuestSnapshot(Op());
        return (job,skills.Job(job).PartyRole,snap.Level,DutyHost.UnlockQuests(snap).ToList(),(147,-294.79,88,-225.148,0.0));
    });
    long clock15=0;
    JsonNode FortOp(string op)=>JsonSerializer.SerializeToNode(castrum.Handle(new JsonObject
        {["type"]="duty-op",["op"]=op,["cfc"]=15},++clock15))!;
    Need(!FortOpen() && (string?)FortOp("register")["reason"]=="duty-locked","Castrum locked before briefing");
    No(s.QuestDutyCleared(Op(),15),"Castrum no early advance");
    Yes(s.QuestTalk(Op(),fort,raubahn),"Castrum briefing");
    Need(FortOpen() && Active(fort).Seq==2,"Castrum unlocked");
    No(s.QuestTalk(Op(),fort,raubahn),"Castrum no reminder clear");
    No(s.QuestDutyCleared(Op(),16),"Castrum wrong duty");
    Need((string?)FortOp("register")["action"]=="ready" && (int)FortOp("commence")["territory"]! ==1043 &&
        (int)FortOp("abandon")["returnTerritory"]! ==147 && Active(fort).Seq==2,"Castrum abandon");
    Need((string?)FortOp("register")["action"]=="ready","Castrum retry");
    var fortSession=castrum.Active!;
    int serial15=fortSession.Instance;
    var party15=fortSession.Party;
    var fortHost=new QuestHost(s,_=>Op(),_=>{});
    var awardHook=typeof(QuestHost).GetMethod("OnDutyAward",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic)!;
    bool FortCredit()=> (bool)JsonSerializer.SerializeToNode(awardHook.Invoke(fortHost,[15,fortSession]))!["accepted"]!;
    Need(!fortSession.DirectorCleared(serial15,1043,15) && !FortCredit(),"Castrum must enter");
    Need((string?)FortOp("commence")["action"]=="enter" && party15.Count==4 && party15.Count(x=>x.Player)==1,"Castrum party");
    Need(fortSession.BossDown(2118,4302710,1438)=="castrum-result-required" &&
        fortSession.BossDown(2118,4249676,2027)=="castrum-result-required" &&
        fortSession.BossDown(2118,4302710,14542)=="castrum-result-required" &&
        fortSession.BossesDown.Count==0 && !FortCredit(),"Castrum ambiguous deaths");
    Need(!fortSession.DirectorCleared(serial15+1,1043,15) && !fortSession.DirectorCleared(serial15,1044,15) &&
        !fortSession.DirectorCleared(serial15,1043,16) && !FortCredit(),"Castrum foreign result");
    Need(!(bool)JsonSerializer.SerializeToNode(fortHost.Handle(new JsonObject
        {["type"]="quest-op",["op"]="duty-cleared",["cfcId"]=15}))!["accepted"]!,"Castrum raw clear refused");
    No(s.QuestComplete(Op(),fort,raubahn,westChoice),"Castrum incomplete");
    int paid15=0;
    castrum.StoreClear=(_,_,_)=>paid15++;
    var raw15=JsonSerializer.SerializeToNode(castrum.Handle(new JsonObject
        {["type"]="duty-op",["op"]="event",["kind"]="boss-down",["bnpcName"]=2118},++clock15))!;
    Need((string?)raw15["reason"]=="castrum-placement-required" &&
        castrum.OnInstanceDefeat(1043,2118,false,clock15,4249676,2027)==null &&
        castrum.OnInstanceDefeat(1043,2118,false,clock15,4302710,14542)==null &&
        castrum.OnInstanceDefeat(1044,557,false,clock15,4248226,1882)==null &&
        castrum.OnInstanceDefeat(1043,557,true,clock15,4248226,1882)==null && fortSession.BossesDown.Count==0,"Castrum invalid events");
    void Record15(long site,int nameId,int baseId)
    {
        var msg=JsonSerializer.SerializeToNode(castrum.OnInstanceDefeat(1043,nameId,false,++clock15,site,baseId))!;
        bool done15=fortSession.BossesDown.Count==3;
        Need((string?)msg["action"]==(done15?"award":"state") &&
            castrum.OnInstanceDefeat(1043,nameId,false,clock15,site,baseId)==null &&
            paid15==(done15?1:0) && (done15 || (!FortCredit() && Active(fort).Seq==2)),"Castrum field result");
    }
    foreach(var key15 in order)
    {
        var target15=fortSession.Duty.Bosses["agm".IndexOf(key15)];
        var spawn15=target15.RequiredSpawn!.Value;
        Record15(spawn15.Instance,target15.BNpcNameId,spawn15.Base);
    }
    Need(paid15==1 && !fortSession.DirectorCleared(serial15,1043,15) &&
        FortCredit() && !FortCredit() && Active(fort).Seq==255,"Castrum three unique deaths clear once");
    Need((int)FortOp("leave")["returnTerritory"]! ==147 && castrum.Active==null && !FortCredit(),"Castrum exit");
    s=resume();
    No(s.QuestComplete(Op(),fort,reporter,westChoice),"Castrum wrong recipient");
    No(s.QuestComplete(Op(),fort,raubahn,-1),"Castrum choose reward");
    s=CheckedReport(s,trial,fort,raubahn,westChoice,"Castrum report",resume);
    No(s.QuestComplete(Op(),fort,raubahn,westChoice),"Castrum duplicate report");
    Need(basic().GetQuestSnapshot(Op()).Completed.Contains(fort),"Castrum persisted");
    const int last=70058,pilot=1006668,shadow=1039201,finalLeader=1006692;
    s=resume();
    Yes(s.QuestAccept(Op(),last,raubahn),"final offer");
    bool PraetoriumOpen()=>DutyHost.UnlockQuests(s.GetQuestSnapshot(Op())).Contains(last);
    bool UltimaOpen()=>DutyHost.UltimaUnlocked(s.GetQuestSnapshot(Op()));
    Need(!PraetoriumOpen() && !UltimaOpen(),"no early unlock");
    No(s.QuestDutyCleared(Op(),16),"briefing first");
    Yes(s.QuestTalk(Op(),last,pilot),"airship briefing");
    Need(PraetoriumOpen() && !UltimaOpen(),"only Praetorium");
    foreach(var (seq,cfc,zone,ic,minutes) in new[]{(2,16,1044,86,120),(4,830,1048,20082,60)})
    {
        var duty=praetorium.Duties[cfc];
        int launch=cfc==16?147:1053;
        var finaleHost=new DutyHost(praetorium,s,_=>Op(),_=>{},()=>
            (job,skills.Job(job).PartyRole,50,DutyHost.UnlockQuests(s.GetQuestSnapshot(Op())).ToList(),(launch,-115.185,47.372,28.674,0.0)));
        finaleHost.FinaleLanding=(stage,code,src)=>{
            if(manorMaps.FinaleReturn(stage,code,src) is not {} landing) return null;
            var p=landing.Pop.Position;
            return (landing.Territory,p.X,p.Y,p.Z,landing.Pop.Facing);
        };
        long clock16=0;
        JsonNode Op16(string op)=>JsonSerializer.SerializeToNode(finaleHost.Handle(new JsonObject
            {["type"]="duty-op",["op"]=op,["cfc"]=cfc},++clock16))!;
        Need((string?)Op16("register")["action"]=="ready" && (int)Op16("commence")["territory"]! ==zone &&
            (int)Op16("abandon")["returnTerritory"]! ==launch && Active(last).Seq==seq,"finale abandon "+cfc);
        Need((string?)Op16("register")["action"]=="ready" && (string?)Op16("commence")["action"]=="enter","finale retry "+cfc);
        var session=finaleHost.Active!;
        var handler=new QuestHost(s,_=>Op(),_=>{});
        bool Award(int id)=>(bool)JsonSerializer.SerializeToNode(awardHook.Invoke(handler,[id,session]))!["accepted"]!;
        int other=cfc==16?830:16;
        Need(Active(last).Seq==seq && session.Phase==DutyPhase.Entered && !Award(cfc),"entered without clear");
        No(s.QuestDutyCleared(Op(),other),"wrong duty order");
        No(s.QuestBattleResult(Op(),last,5061,true),"no solo skip");
        No(s.QuestRoomArrival(Op(),last,1053),"no early return");
        Need(!session.DirectorCleared(seq,zone,cfc) && !session.DirectorCleared(seq,zone+1,ic) &&
            !session.DirectorCleared(seq+1,zone,ic) && session.BossDown(1)=="director-result-required","wrong result");
        if(cfc==16)
        {
            Need(finaleHost.OnInstanceDefeat(zone,2134,false,clock16,4329522,1972)==null &&
                finaleHost.OnInstanceDefeat(zone,2136,false,clock16,4329501,410)==null &&
                finaleHost.OnInstanceDefeat(zone,2136,false,clock16,4312515,2032)==null &&
                finaleHost.OnInstanceDefeat(zone,2136,false,clock16,4305650,14453)==null &&
                finaleHost.OnInstanceDefeat(zone,2135,true,clock16,4305469,1437)==null &&
                finaleHost.OnInstanceDefeat(1048,2135,false,clock16,4305469,1437)==null,"Praetorium placement guards");
            void Record16(long site,int nameId,int baseId)
            {
                var msg=JsonSerializer.SerializeToNode(finaleHost.OnInstanceDefeat(zone,nameId,false,++clock16,site,baseId))!;
                Need((string?)msg["action"]==(session.BossesDown.Count==3?"award":"state") &&
                    finaleHost.OnInstanceDefeat(zone,nameId,false,clock16,site,baseId)==null,"Praetorium credit once");
                if(session.BossesDown.Count<3) Need(!Award(cfc),"no partial credit");
            }
            foreach(var key in order)
            {
                var boss16=duty.Bosses["agm".IndexOf(key)];
                var loc=boss16.RequiredSpawn!.Value;
                Record16(loc.Instance,boss16.BNpcNameId,loc.Base);
            }
        }
        else
        {
            object? Hit(long site,int basis)=>finaleHost.OnInstanceDefeat(zone,2137,false,++clock16,site,basis);
            Need(!session.DirectorCleared(session.Instance,zone,ic) && Hit(4305719,1975)==null &&
                Hit(4305689,1975)==null && Hit(4305689,14592)==null &&
                finaleHost.OnInstanceDefeat(zone,2137,true,clock16,4305689,1974)==null &&
                finaleHost.OnInstanceDefeat(1044,2137,false,clock16,4305689,1974)==null,"Ultima wrong order");
            void Record830(long site,int nameId,int basis)
            {
                var answer=JsonSerializer.SerializeToNode(Hit(site,basis))!;
                Need(nameId==2137 && Hit(site,basis)==null,"Ultima credit once");
                if(site==4305689)
                    Need((string?)answer["action"]=="state" && session.UltimaSecondPhase && session.BossesDown.Count==0 &&
                        !session.DirectorCleared(session.Instance,zone,ic) && !Award(cfc),"Ultima no early award");
                else Need((string?)answer["action"]=="award" && session.BossesDown.SetEquals([2137]),"Ultima final award once");
            }
            { Record830(4305689,2137,1974); Record830(4305719,2137,1975); }
        }
        Need(!Award(other) && Award(cfc) && !Award(cfc),"distinct duty result");
        Need((int)Op16("leave")["returnTerritory"]! ==1053,"finale return "+cfc);
        Need(!Award(cfc),"stale result");
        s=resume();
        Need(Active(last).Seq==seq+1 && UltimaOpen()==(seq==4),"return pending");
        var entryScene=seq==2 ? 10 : 19;
        No(s.QuestRoomArrival(Op(),last,zone,seq+1,entryScene),"not at staging");
        No(s.QuestRoomArrival(Op(),last,1053),"missing arrival identity");
        No(s.QuestRoomArrival(Op(),last,1053,seq+1,seq==2?19:10),"wrong staging scene");
        No(s.QuestRoomArrival(Op(),last,1053,seq==2?5:3,seq==2?19:10),"arrival from a different visit");
        Need(Active(last).Seq==seq+1,"stale arrival cannot advance");
        Yes(s.QuestRoomArrival(Op(),last,1053,seq+1,entryScene),"staging");
        No(s.QuestRoomArrival(Op(),last,1053,seq+1,entryScene),"no duplicate staging");
        Need(UltimaOpen(),"Ultima available after first return");
    }
    No(s.QuestTalk(Op(),last,shadow),"talk cannot win");
    No(s.QuestBattleResult(Op(),last,5060,true),"wrong solo");
    No(s.QuestBattleResult(Op(),last,5061,false),"solo retry");
    var soloHost=new QuestHost(s,_=>Op(),_=>{});
    Need(!(bool)JsonSerializer.SerializeToNode(soloHost.Handle(new JsonObject{["type"]="quest-op",
        ["op"]="battle-result",["questId"]=last,["questBattleId"]=5061,["won"]=true}))!["accepted"]!,"raw win refused");
    Need(Active(last).Seq==6,"must win");
    var trial5061=table[last] with {Enemies=[]};
    var roster5061=new Dictionary<int,QuestBattleInstanceDef>{{last,trial5061}};
    int source5061=1053;
    var arena5061=new QuestBattleInstanceHost(roster5061,trial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(job=="GLA"?"":"companions"))
    {
        DutyOn=()=>true, SourceTerritory=()=>source5061,
        PlacementReady=(d,story)=>Reimagined.Server.FieldWorlds.QuestBattleGrounded(manorMaps.FieldMaps[d.HostTerritoryId],story),
        EnterWorld=(_,_,_)=>throw new InvalidOperationException("no empty finale")
    };
    var entry5061=new StationTrial(StationTrial.Parse(null,"instance",""),trial,s,_=>Op(),_=>{}) {Instance=arena5061};
    string? Probe5061(int npc,int instance)=>entry5061.BattleCheck(last,5061,npc,0,instance).Reason;
    Need(Probe5061(1006669,9164247)=="wrong-finale-placement" && Probe5061(shadow,9164248)=="wrong-finale-placement","solo placement");
    source5061=1052;
    Need(Probe5061(shadow,9164247)=="wrong-finale-placement","solo wrong side");
    source5061=1053;
    roster5061[last]=trial5061 with {Cfc=830};
    Need(Probe5061(shadow,9164247)=="wrong-finale-content","solo wrong duty");
    roster5061[last]=trial5061;
    Need(Probe5061(shadow,9164247)=="quest-battle-enemies-unbound" &&
        entry5061.BattleEnter(last,5061,shadow,0,9164247).Reason=="quest-battle-enemies-unbound" &&
        arena5061.TakePendingEnter()==null && Active(last).Seq==6,"no unbound entry");
    {
        Need(table[last].Enemies is [{LevelRow:4305720,BNpcBaseId:1976,BNpcNameId:2143,Boss:true}],"legacy boss");
        var pop=manorMaps.Maps[1053].Pops[9163577];
        var start5061=pop.Position;
        roster5061[last]=table[last];
        var questDir=Path.Combine(root,"data/original-client/quest-battles");
        var diskWaves=QuestBattleInstanceHost.FileWaves(questDir,5061);
        Need(diskWaves is {Count:0},"review changed 5061 generic proposal");
        var soloData=QuestBattleInstanceHost.Story(table[last],"bound",diskWaves);
        Need(soloData.Enemies.Count==1 && soloData.Waves.Count==1 && soloData.Waves[0].Members.Count==1,
            "empty generic proposal must not erase reviewed solo");
        Need(QuestBattleInstanceHost.Story(table[last],"none",diskWaves).Enemies.Count==0 &&
            QuestBattleInstanceHost.Story(table[last] with {QuestBattleId=9999},"bound",diskWaves).Enemies.Count==0,
            "fallback must stay local to 5061");
        arena5061.WavesOf=_=>[["other"]];
        Need(Probe5061(shadow,9164247)=="wrong-finale-content" &&
             entry5061.BattleEnter(last,5061,shadow,0,9164247).Reason=="wrong-finale-content" &&
             arena5061.TakePendingEnter()==null && arena5061.Current==null,"reject wrong wave");
        arena5061.WavesOf=_=>[["legacy4305720"],["legacy4305720"]];
        Need(Probe5061(shadow,9164247)=="wrong-finale-content","reject duplicate wave");
        arena5061.WavesOf=_=>[["legacy4305720"]];
        Need(Probe5061(shadow,9164247)==null,"valid explicit solo wave");
        arena5061.WavesOf=qb=>QuestBattleInstanceHost.FileWaves(questDir,qb);
        var boss=table[last].Enemies.Single();
        foreach(var bad in new[]{boss with {LevelRow=4305721}, boss with {BNpcBaseId=1975},
            boss with {BNpcNameId=2144}, boss with {Param="other"}, boss with {Boss=false}})
        {
            roster5061[last]=table[last] with {Enemies=[bad]};
            Need(Probe5061(shadow,9164247)=="wrong-finale-content" && arena5061.Current==null && Active(last).Seq==6,
                "invalid solo actor");
        }
        foreach(var badFloor in new[]{table[last] with {Enemies=[boss with {Y=1000000}]},
            table[last] with {StartX=double.NaN},table[last] with {Enemies=[boss with {Z=double.PositiveInfinity}]}})
        {
            roster5061[last]=badFloor;
            Need(Probe5061(shadow,9164247)=="quest-battle-no-floor" &&
                entry5061.BattleEnter(last,5061,shadow,0,9164247).Reason=="quest-battle-no-floor" &&
                arena5061.Current==null && arena5061.TakePendingEnter()==null && Active(last).Seq==6,
                "invalid floor refused before world transfer");
        }
        roster5061[last]=table[last];
        Need(Probe5061(shadow,9164247)==null,"reviewed 5061 entry with disk waves");
        var travel5061=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
            Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
        int attemptSeed=0;
        var fields5061=new Reimagined.Server.FieldWorlds(manorMaps,s,skills,travel5061,
            skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[]){ClientLoadingHold=false,NonceSource=()=>"arr5061-"+job+"-"+attemptSeed++};
        fields5061.LevelSync[1052]=50;
        var launch=new TownLocation(1053,start5061.X,start5061.Y,start5061.Z,pop.Facing);
        const string who="test-character";
        long tick=1;
        arena5061.EnterWorld=(def,story,companions)=>{
            Need(!companions && def.TerritoryTypeId==1052,"solo only");
            fields5061.StartQuestBattleInstance(s.GetCharacter("test-owner",who).Career,story,manorMaps.FieldMaps[1044],launch,tick,false);
            return (null,new QuestBattleSpot(1053,start5061.X,start5061.Y,start5061.Z,pop.Facing));
        };
        bool soloWon=false;
        for(int attempt=0;attempt<3 && !soloWon;attempt++)
        {
            if(attempt==2)
            {
                // Only the isolated retry receives a level-50 loadout, never alter combat stats directly.
                var kit=skills.NativeItems.Where(x=>x.Slot is not null and not "soul" && x.RequiredLevel<=50 &&
                    x.ItemLevel<=130 && x.AllowedJobs.Contains(job) && (x.OccupiedSlots.Count==0 || x.Slot=="weapon"))
                    .GroupBy(x=>x.Slot).Select(g=>g.OrderByDescending(x=>x.ItemLevel).ThenBy(x=>x.SourceItemId).First()).ToArray();
                Need(kit.Any(x=>x.Slot=="weapon"),"no retry weapon "+job);
                var main=kit.Single(x=>x.Slot=="weapon");
                kit=kit.Where(x=>!main.OccupiedSlots.Contains(x.Slot!)).ToArray();
                foreach(var item in kit)
                {
                    s.GrantEquipment(Op(),item.Id);
                    s.Equip(Op(),item.AsEquipment());
                }
                Console.WriteLine($"5061 {job} synthetic retry gear {string.Join(",",kit.Select(x=>x.SourceItemId))}");
            }
            Yes(entry5061.BattleEnter(last,5061,shadow,0,9164247),"solo enter");
            Need(arena5061.TakePendingEnter()!=null && arena5061.TakePendingEnter()==null,"one entry");
            fields5061.Tick(++tick);
            Need(fields5061.QuestBattleEnemiesAlive(who)==1 && fields5061.QuestBattleOutcome(who)==null,"live solo enemy");
            if(attempt==0)
            {
                Need(!fields5061.EndQuestBattle(who,"won",tick) && fields5061.QuestBattleOutcome(who)==null,
                    "explicit end cannot replace field victory");
                Need(fields5061.EndQuestBattle(who,"abandoned",++tick),"abandon");
            }
            else
            {
                var route=fields5061.WaitQuestBattleRoutes(who,TimeSpan.FromSeconds(10));
                Need(route.Missing.Count==0,$"solo path {job}: {route.Missing.Count} missing in {route.Ms}ms, first {route.Missing.FirstOrDefault()}");
                var fighter=s.GetCharacter("test-owner",who).Career;
                Need(fighter.AutoBattle && fields5061.Command(fighter,Op(),"field-engage",
                    JsonSerializer.SerializeToElement(new {targetId="qb5061.legacy4305720"}),tick,out _),"solo target");
                long until=tick+60*180;
                while(tick<until && fields5061.QuestBattleOutcome(who)==null) fields5061.Tick(++tick);
                Need(fields5061.QuestBattleOutcome(who) is "won" or "lost",
                    $"solo {job} outcome={fields5061.QuestBattleOutcome(who)} tick={tick}");
            }
            string expected=fields5061.QuestBattleOutcome(who)!;
            soloWon=expected=="won";
            Need(!soloWon || (fields5061.QuestBattleEnemiesAlive(who)==0 &&
                fields5061.View(s.GetCharacter("test-owner",who).Career,tick)?.QuestBattle?.Enemies is
                    [{MonsterId:"qb5061.legacy4305720",State:"dead"}]),"victory requires recorded defeat");
            Console.WriteLine($"5061 {job} attempt {attempt} {expected} at {tick}");
            tick+=600;
            var result5061=fields5061.TakeFinishedQuestBattles(tick).Single();
            Need(result5061.Outcome==expected && result5061.Launch==launch && !fields5061.TakeFinishedQuestBattles(tick).Any(),"one return");
            fields5061.Leave(who,"solo-return",tick,launch);
            var applied=arena5061.Result(result5061.Outcome);
            Need(applied!=null && applied.Value.Quest.Count==(expected=="won"?1:0) && arena5061.Result("won")==null,"one result");
            Need(arena5061.Return()!=null && arena5061.Return()==null && Active(last).Seq==(expected=="won"?7:6),"solo retry or return");
        }
        Need(soloWon,"solo retry failed "+job);
        Console.WriteLine($"5061 {job} legacy spawn, abandon and field victory and return at tick {tick}");
    }
    No(s.QuestBattleResult(Op(),last,5061,true),"duplicate solo");
    s=resume();
    No(s.QuestComplete(Op(),last,finalLeader,-1),"return first");
    No(s.QuestRoomArrival(Op(),last,1053,7,30),"wrong last landing");
    No(s.QuestRoomArrival(Op(),last,212,7,19),"wrong final scene");
    Yes(s.QuestRoomArrival(Op(),last,212,7,30),"Sands return");
    int ItemCount(int id)=>s.GetInventorySnapshot(Op()).Slots.Where(x=>x.ItemId==id).Sum(x=>x.Quantity);
    int mountKeys=ItemCount(6008),fantasia=ItemCount(6221);
    const int dawn=66711,dawnMinfilia=1006693,alphinaud=1007722;
    No(s.QuestAccept(Op(),dawn,dawnMinfilia),"2.1 locked before 70058 report");
    s=CheckedReport(s,trial,last,finalLeader,-1,"final report",resume);
    No(s.QuestComplete(Op(),last,finalLeader,-1),"duplicate final report");
    s=basic();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(last) && ItemCount(6008)==mountKeys+1 &&
        ItemCount(6221)==fantasia+1,"both rewards once after reload");
    // Continue with the same character and default catalog. No completion grants.
    Yes(s.QuestAccept(Op(),dawn,dawnMinfilia),"2.1 after finale reload");
    int[] speakers=[1007533,1007534,1007531,1007530,1007478];
    int shift=westChoice;
    if(order[1]>order[2]) Array.Reverse(speakers);
    for(int visit=0;visit<speakers.Length;visit++)
    {
        int speaker=speakers[(visit+shift)%speakers.Length];
        No(s.QuestComplete(Op(),dawn,alphinaud,westChoice),"2.1 needs five distinct talks");
        Yes(s.QuestTalk(Op(),dawn,speaker),"2.1 interview "+speaker);
        if(visit==2) s=basic();
        No(s.QuestTalk(Op(),dawn,speaker),"2.1 no repeat interview");
        Need(s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==dawn).Seq==(visit==4?255:1),"2.1 interview threshold");
    }
    No(s.QuestComplete(Op(),dawn,alphinaud,-1),"2.1 needs reward choice");
    s=CheckedReport(s,plain,dawn,alphinaud,westChoice,"2.1 report",basic);
    s=basic();
    No(s.QuestComplete(Op(),dawn,alphinaud,westChoice),"2.1 no duplicate reward");
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(dawn),"2.1 persisted");
    Console.WriteLine($"PASS 70058->66711 {job} {order} reward={westChoice}");
}

string[] jobs=["THM","GLA","PGL","LNC","ARC","CNJ","MRD","ACN"];
for(int i=0;i<jobs.Length;i++)
{
    var job=jobs[i];
    string path=Path.Combine(relay??sandbox,job+".json");
    Need(!File.Exists(path),"fresh synthetic character");
    RunService? current=null;
    RunService Open(QuestCatalog catalog)
    {
        current?.Dispose();
        reloads++;
        current=new RunService(skills,path,saveMode:SaveMode.Deferred);
        current.AttachItems(items,starter);
        current.AttachQuests(catalog,shops);
        return current;
    }
    try
    {
        var s=Open(uniformTrial);
        s.CreateCharacter(Op(),job);
        RouteLevel(s,job,49);
        No(s.QuestAccept(Op(),70057,1006690),"no 66058 prerequisite");
        s.QuestGrant(Op(),[66058]);
        Replay(job,SpeechOrders()[i%6],uniformTrial,bindings,()=>Open(uniformTrial),()=>Open(plain));
        var snap=Open(plain).GetQuestSnapshot(Op());
        Need(new[]{70057,66573,69408,69409,70058,66711}.All(q=>snap.Completed.Contains(q)) && !snap.Active.Any(),"progress after reload");
    }
    finally {current?.Dispose();}
}
Console.WriteLine($"PASS {jobs.Length} jobs, {asserts} checks, {reloads} store opens");
return 0;
}
catch(Exception e) { Console.Error.WriteLine(e); return 1; }
