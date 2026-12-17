using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.Json.Serialization;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

var console=Console.Out;
try
{
    int checks=0, serial=0;
    void Need(bool ok,string description)
    {
        if (!ok) throw new InvalidDataException(description);
        ++checks;
    }
    if (args.Length!=2 || args[1] is not ("default" or "v2")) throw new ArgumentException("host/check.ps1 mode");
    var root=Path.GetFullPath(args[0]);
    Need(typeof(Bridge).Assembly.GetType("Reimagined.OriginalFront.BatchWriter")!=null,
        "shared bridge writer");
    var output=new DirectoryInfo(Environment.CurrentDirectory);
    var bucket=output.Parent!;
    Need(bucket.Parent!.FullName==Path.Combine(root,"work","e27","suite","results") &&
        bucket.Name.StartsWith("qb59-host-",StringComparison.Ordinal) &&
        Guid.TryParseExact(bucket.Name["qb59-host-".Length..],"N",out _) &&
        Guid.TryParseExact(output.Name,"N",out _) &&
        !output.Attributes.HasFlag(FileAttributes.ReparsePoint) && !bucket.Attributes.HasFlag(FileAttributes.ReparsePoint),
        "Use only an isolated host/check.ps1 output");
    using var log=new StreamWriter(File.Open(Path.Combine(output.FullName,"bridge.log"),FileMode.CreateNew,FileAccess.Write,FileShare.Read)) {AutoFlush=true};
    Console.SetOut(log);
    foreach(var key in new[]{"OF_QB_PROMPT","OF_DUTY","OF_QB59_CONTEST","OF_SCENES_NEW","OF_QUEST_VARS"})
        Environment.SetEnvironmentVariable(key,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_BATTLE","instance");
    Environment.SetEnvironmentVariable("OF_QUEST_LOCK_INTERIM","0");
    var data=Path.Combine(root,"data","original-client");
    var catalog=QuestCatalog.Load(Path.Combine(data,"quests","playable.json"));
    var jobs=JobData.LoadManifest(Path.Combine(root,"data","jobs"));
    const int quest=66347;
    const string owner=Bridge.Owner,id="qb59-host";
    const string rock="qb59.INIT_POP_1_ROC_01";
    Operation Op(string name)=>new($"host-{++serial}-{name}",owner,id);
    var settings=new JsonSerializerOptions(JsonSerializerDefaults.Web);
    settings.Converters.Add(new JsonStringEnumConverter(JsonNamingPolicy.CamelCase));
    var standard=JsonSerializer.Deserialize<EncounterSet>(File.ReadAllText(Path.Combine(root,"config/dungeons/totorak-study.json")),settings)!;
    var staff=new EncounterSettings([standard],questEquipment:jobs.NativeItems.Where(i=>i.Slot!=null)
        .Select(i=>i.AsEquipment())).Equipment["starter.thm.staff"];
    Need(staff.SourceItemId==2055 && staff.SupportsJob("THM"),"starter weapon");
    void Scenario(string scenario)
    {
        var restart=scenario!="baseline";
        var viaSelect=scenario=="select";
        var other=viaSelect?"qb59-alt":"qb59-sibling";
        int level=restart?35:30;
        var dir=Directory.CreateDirectory(Path.Combine(output.FullName,"of-selftest-"+Guid.NewGuid().ToString("N"))).FullName;
        var file=Path.Combine(dir,"careers.json");
        console.WriteLine($"Scenario {scenario}, THM {level}");
        Console.WriteLine($"Scenario {scenario}, THM {level}");
        long before;
        string sibling;
        using(var setup=new RunService(jobs,file,saveMode:SaveMode.Deferred){OriginalKitRuns=true})
        {
            setup.AttachItems(ItemCatalog.Load(Path.Combine(data,"items/items.json")),StarterData.Load(root));
            setup.AttachQuests(catalog);
            if(viaSelect) setup.CreateCharacter(new Operation("host-sibling",owner,other),"THM");
            setup.CreateCharacter(Op("create"),"THM");
            setup.GrantCareerExperience(Op("level"),"THM",Enumerable.Range(1,level-1).Sum(RunService.CareerExperienceToNext));
            setup.GrantEquipment(Op("weapon"),staff.Id);
            setup.Equip(Op("equip"),staff);
            setup.QuestGrant(Op("prior"),[66346]);
            before=setup.GetCharacter(owner,id).Career.Gil;
            Need(!setup.GetQuestSnapshot(Op("initial")).Completed.Contains(quest),"fresh quest");
            if(!viaSelect) setup.CreateCharacter(new Operation("host-sibling",owner,other),"THM");
            sibling=JsonSerializer.Serialize(setup.GetCharacter(owner,other).Career);
        }
        // A positive lifetime avoids the unconditional shutdown path for a single connection.
        var config=new Args(root,dir,0,135,false,restart?600:0,false,"Local Contest",false,ClientTimed:true);
        Bridge NewBridge(int fallback)=>new(config with {Territory=fallback}){StationSwitches=StationTrial.FromEnvironment()};
        var b=NewBridge(135);
        bool open=true;
        void Close()
        {
            if(!open) return;
            open=false;
            b.Dispose();
        }
        try
        {
            List<JsonObject> Drain()=>b.Drain().Select(s=>JsonNode.Parse(s)!.AsObject()).ToList();
            List<JsonObject> Send(object message)
            {
                b.Handle(JsonSerializer.SerializeToNode(message)!.AsObject());
                return Drain();
            }
            List<JsonObject> Tick()
            {
                b.Tick();
                return Drain();
            }
            static string? Type(JsonObject msg)=>(string?)msg["type"];
            static JsonObject One(List<JsonObject> rows,string kind)=>rows.SingleOrDefault(r=>Type(r)==kind)
                ??throw new InvalidDataException("Missing "+kind+" in "+string.Join(",",rows.Select(Type)));
            JsonObject State()=>One(Send(new {type="quest-sync"}),"quest-state");
            int Stage()=>State()["active"]!.AsArray().Where(r=>(int?)r?["quest"]==quest).Select(r=>(int)r!["seq"]!).SingleOrDefault(-1);
            void Report(double x,double y,double z)
            {
                Send(new {type="pos",x,y,z,rot=0.0});
                Need(b.StudyPlayerFeet() is {} feet && Vector3.Distance(feet,new((float)x,(float)y,(float)z))<.2f,
                    $"position {x},{y},{z}, got {b.StudyPlayerFeet()}");
            }
            List<JsonObject> Act(string op,int npc,int instance,int seq,int scene,int questBattleId=0,int kind=0)
            {
                var rows=Send(new {type="quest-op",op,questId=quest,npc,instance,seq,scene,questBattleId,kind,
                    eobj=0,choice=-1,ctx=(long)++serial});
                var answer=One(rows,"quest-result");
                console.WriteLine($"{op} accepted={answer["accepted"]}, reason={answer["reason"]}");
                return rows;
            }
            JsonObject Quest(string op,int npc,int instance,int seq,int scene)=>One(Act(op,npc,instance,seq,scene),"quest-result");
            List<JsonObject> Battle(string op)=>Act(op,1006265,4259892,1,2,59,10);
            void Ready()
            {
                Send(new {type="sync"});
                Send(new {type="ready"});
            }
            void Start()
            {
                // Intentionally reuse the first visit seed across restarts. The actual field-run
                // identifiers must still differ when the previous contest was abandoned.
                Environment.SetEnvironmentVariable("OF_FIELD_NONCE",Bridge.SelfTestNonce);
                b.Load();
                Need(b.CharacterId==(viaSelect?other:id),$"loaded expected synthetic actor, got {b.CharacterId}");
                var enter=viaSelect ? Send(new {type="select",careerId=id}) : Send(new {type="hello"});
                var joined=One(enter,"entered");
                Need((int?)joined["territory"]==135 && (string?)joined["characterId"]==id &&
                    b.CharacterId==id && (int?)joined["level"]==level,$"field 135 on {scenario}");
                Ready();
            }
            Start();
            Send(new {type="command",name="auto off"});
            Report(710.914,66.027,-277.649);
            Need((bool?)Quest("accept",1006264,4259850,0,0)["accepted"]==true && Stage()==1,"natural accept");
            Need((bool?)One(Battle("battle-check"),"quest-result")["accepted"]==false,"too far from keeper");
            Report(703.529,65.783,-288.749);
            Need((bool?)Quest("talk",1006265,4259892,1,2)["accepted"]==false && Stage()==1,"cannot advance by talk");
            // No private host flags are modified. Compare the observable player and combat state
            // before/after each request without advancing time or sending an extra ready/sync.
            void Guard(string phase,bool loading)
            {
                string CombatState()
                {
                    var world=b.StudySnapshot() ?? throw new InvalidDataException("missing contest world");
                    return JsonSerializer.Serialize(new {world.Tick,world.EncounterId,world.EncounterComplete,
                        actors=world.Actors.Select(a=>new {a.Id,a.RunId,a.Health,a.Mana,a.Position,a.TargetId,a.Cast,a.AutoCast}),
                        enemies=world.Enemies.Select(e=>new {e.Id,e.Health,e.Position})});
                }
                var feet=b.StudyPlayerFeet() ?? throw new InvalidDataException("missing player position");
                var state=State();
                var world=CombatState();
                var auto=b.Auto;
                Need(b.CharacterId==id && b.FieldHeld==loading && Stage()==1,$"{phase}: initial state");
                void Unchanged(string request)
                {
                    Need(b.CharacterId==id && b.FieldHeld==loading && b.Auto==auto && b.StudyPlayerFeet()==feet &&
                         world==CombatState() && JsonNode.DeepEquals(state,State()),$"{phase}: state after {request}");
                }
                void Reject(object request,string? requested)
                {
                    var rows=Send(request);
                    Need(rows.Count==1 && Type(rows[0])=="select-failed" && (string?)rows[0]["reason"]=="instance-active" &&
                        (string?)rows[0]["careerId"]==requested,$"{phase}: reject select {requested ?? "invalid"}");
                    Unchanged("select");
                }
                Reject(new {type="select",careerId=id},id);
                Reject(new {type="select",careerId="not valid"},"not valid");
                Reject(new {type="select",careerId=8},null);
                Reject(new {type="select"},null);
                Reject(new {type="select",careerId=other},other);
                Reject(new {type="select",careerId="qb59-new",job="THM",startTerritory=135},"qb59-new");
                var registration=Send(new {type="duty-op",op="register",ctx=(long)++serial,cfc=4});
                var refusal=One(registration,"duty-result");
                Need((bool?)refusal["accepted"]==false && (string?)refusal["reason"]=="quest-battle-busy" &&
                    (int?)refusal["ctx"]==serial && !b.InDuty,$"{phase}: busy on CFC 4 {refusal.ToJsonString()}");
                Unchanged("register");
                var hello=Send(new {type="hello"});
                var current=One(hello,"entered");
                Need(hello.All(m=>Type(m) is "entered" or "stats") && (string?)current["characterId"]==id &&
                    (int?)current["territory"]==307 && Vector3.Distance(feet,new((float)current["x"]!,
                        (float)current["y"]!,(float)current["z"]!))<.01f,$"{phase}: repeated hello reports current position");
                Unchanged("hello");
                console.WriteLine($"{phase}: 6 selects refused, hello stayed on 307, held={loading}");
            }
            // Both legs enter through the same keeper. The retry confirms only host-issued player actions.
            // Neither leg sends damage, objective events, a battle result, an outcome or a quest grant.
            void Race(bool win,string? stop=null)
            {
                var label=stop??(win?"retry":"loss");
                Send(new {type="command",name=win?"auto on":"auto off"});
                Need(b.Auto==win,"battle mode");
                Need((bool?)One(Battle("battle-check"),"quest-result")["accepted"]==true,"keeper check");
                var enter=One(Battle("battle-enter"),"quest-battle-enter");
                Need((int?)enter["territory"]==307 && (int?)enter["cfc"]==354 && (int?)enter["levelSync"]==34 &&
                    (int?)enter["questId"]==quest && (int?)enter["questBattleId"]==59 && (int?)enter["launch"]?["territory"]==135,
                    "instance admission");
                if(!restart) Guard($"{label} loading",true);
                Ready();
                if(win) Send(new {type="player-target",target=rock});
                int confirmed=0,advances=0,busyUntil=0,exited=-1,ended=-1;
                int hits=0,damage=0,firstHit=-1,bombAt=-1,rockHealth=0;
                var spawns=new Dictionary<string,int>();
                var spells=new SortedSet<int>();
                var due=new List<(int Tick,JsonObject Message)>();
                for(int n=1;n<=180*CombatWorld.TicksPerSecond;n++)
                {
                    var rows=new List<JsonObject>();
                    foreach(var d in due.Where(d=>d.Tick<=n).ToList())
                    {
                        due.Remove(d);
                        rows.AddRange(Send(new {type="confirm",seq=++serial,actionId=(int)d.Message["actionId"]!,
                            target=(string?)d.Message["target"],intent=(string?)d.Message["instance"],clientT=Bridge.Now()}));
                    }
                    rows.AddRange(Tick());
                    foreach(var m in rows)
                    {
                        var type=Type(m);
                        if(type=="spawn" && exited<0)
                        {
                            var actor=(string)m["id"]!;
                            if((string?)m["kind"]=="ally") throw new InvalidDataException("Unexpected companion");
                            if(actor.StartsWith("qb59.",StringComparison.Ordinal))
                            {
                                spawns.Add(actor,(int)m["bnpcBase"]!);
                                if(actor==rock) rockHealth=(int)m["hpMax"]!;
                                if(actor=="qb59.INIT_POP_2_BOM_01") bombAt=n;
                            }
                        }
                        if(type=="effect" && (string?)m["source"]==id && (string?)m["target"]==rock &&
                            (bool?)m["heal"]==false && (int?)m["amount"] is >0 and var amount)
                        {
                            hits++;
                            damage+=amount;
                            spells.Add((int)m["actionId"]!);
                            if(firstHit<0) firstHit=n;
                        }
                        if(type=="intent" && (string?)m["source"]==id && win)
                            due.Add((Math.Max(n,busyUntil)+2,m));
                        if(type=="intent-expired")
                            due.RemoveAll(d=>(string?)d.Message["instance"]==(string?)m["instance"]);
                        if(type=="confirmed" && (bool?)m["accepted"]==true)
                        {
                            confirmed++;
                            if((double?)m["castSeconds"] is >0 and var cs)
                                busyUntil=n+(int)Math.Ceiling(cs*CombatWorld.TicksPerSecond);
                        }
                        if(type=="quest-battle-state")
                        {
                            console.WriteLine($"{label}: tick {n}, confirms {confirmed}, {m.ToJsonString()}");
                            Need(ended<0 && (int?)m["questId"]==quest && (int?)m["questBattleId"]==59 &&
                                (string?)m["phase"]==(win?"won":"lost") && (int?)m["questSeq"]==1,"natural outcome");
                            Need(Stage()==1,"still stage 1 before arrival");
                            ended=n;
                        }
                        if(type=="duty-result" && (string?)m["action"]=="return")
                        {
                            Need(exited<0 && ended>0 && n>ended && (string?)m["kind"]=="quest-battle" &&
                                (int?)m["returnTerritory"]==135 && (string?)m["outcome"]==(win?"won":"lost"),
                                "return after result");
                            exited=n;
                        }
                        if(type=="quest-result" && (int?)m["questId"]==quest && (bool?)m["accepted"]==true)
                        {
                            Need(win && exited>0 && (int?)m["entry"]?["seq"]==255,"only advance on victory and return");
                            advances++;
                        }
                    }
                    if(!restart && n==30)
                    {
                        Need(spawns.Count==3 && ended<0 && (!win || confirmed>0),"active race with visible actors");
                        Guard($"{label} running",false);
                    }
                    if(!restart && n==ended) Guard($"{label} decided",false);
                    // Effects are emitted on alternating diff ticks. Wait one complete diff after the
                // adjudication so the killing hit is visible, still well before the 180-tick return.
                if((stop=="mid-fight" && n==300) || (stop=="after-win" && ended>0 && n==ended+2))
                    {
                        Need(hits>0 && exited<0 && advances==0 && Stage()==1 && (stop=="mid-fight" ? ended<0 : damage>=rockHealth),
                            $"actual fight interrupted {stop}: hits {hits} damage {damage}/{rockHealth} exited {exited} advanced {advances}");
                        return;
                    }
                    if(exited<0) continue;
                    var arrival=One(rows,"zone");
                    Need((int?)arrival["territory"]==135 && b.StudyPlayerFeet() is {} feet &&
                        Vector3.Distance(feet,new(703.529f,65.783f,-288.749f))<.2f,"back at keeper");
                    console.WriteLine($"{label}: {spawns.Count} actors, HP {rockHealth}, {hits} hits, {damage} total, actions [{string.Join(',',spells)}], bomb tick {bombAt}");
                    Need(rockHealth>0 && spawns.GetValueOrDefault("qb59.INIT_POP_1_KAI_01")==1769 &&
                        spawns.GetValueOrDefault(rock)==1770 && spawns.GetValueOrDefault("qb59.INIT_POP_1_ROC_02")==1771,
                        "rival and both boulders visible");
                    Need(win ? spawns.Count==4 && spawns.GetValueOrDefault("qb59.INIT_POP_2_BOM_01")==1772 &&
                        bombAt>firstHit && bombAt<ended : spawns.Count==3 && bombAt<0,"bomb only during retry");
                    Need(win ? hits>0 && firstHit>0 && damage>=rockHealth && spells.Contains(141) :
                        hits==0 && damage==0,"real player effects on the large boulder");
                    Need((confirmed>0)==win && advances==(win?1:0) && Stage()==(win?255:1),"retry or report");
                    console.WriteLine($"{label}: returned at tick {n}, stage {Stage()}");
                    Ready();
                    return;
                }
                throw new InvalidDataException($"{label} timed out, {confirmed} confirms, ended={ended}, exited={exited}");
            }
            CharacterView Saved()
            {
                // Only the closed, synthetic career created for this scenario is inspected.
                if(open) throw new InvalidOperationException("close the bridge first");
                using var testStore=new RunService(jobs,file,saveMode:SaveMode.Deferred){OriginalKitRuns=true};
                return testStore.GetCharacter(owner,id);
            }
            void Reload(int fallback)
            {
                b=NewBridge(fallback);
                open=true;
                Start();
            }
            void Interrupt(string reason)
            {
                Race(true,reason);
                var old=b.StudySnapshot()!.Actors.Single(a=>a.Id==id).RunId;
                if(reason=="after-win" || viaSelect)
                {
                    var end=typeof(Bridge).GetMethod("CloseFrontSession",
                        System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic);
                    Need(end?.Invoke(b,null) is true && b.FieldHeld && b.Drain().Count==0,
                        "active contest disconnect stops host and drops pending replies");
                }
                Close();
                var stale=Saved();
                console.WriteLine($"{reason}: saved {stale.Run?.DungeonId}, level {stale.Run?.PermanentLevelAtEntry}, cap {stale.Run?.LevelCap}");
                Need(stale.Run is { DungeonId:"quest-battle.59", LevelCap:34, PermanentLevelAtEntry:34 } &&
                    stale.Run.Id==old && stale.Career.TownLocation?.TerritoryId==135,"actual outstanding battle on disk");
                // Choose 137 as a conflicting startup fallback. Recovery must follow the saved keeper, even on select.
                Reload(137);
                var snapshot=b.StudySnapshot()!;
                var fresh=snapshot.Actors.Single(a=>a.Id==id).RunId;
                Need(fresh!=old && !b.FieldHeld && !b.InDuty && Stage()==1 && b.StudyPlayerFeet() is {} feet &&
                     Vector3.Distance(feet,new(703.529f,65.783f,-288.749f))<.2f &&
                     !snapshot.Enemies.Any(e=>e.Id.StartsWith("qb59.",StringComparison.Ordinal)),
                     "recovered in public field at keeper");
                Send(new {type="command",name="auto off"});
                // Let the old return delay elapse. No pending result or credit may survive the restart.
                for(int i=0;i<4*CombatWorld.TicksPerSecond;i++)
                    if(Tick().Any(m=>Type(m) is "quest-battle-state" or "quest-result" or "duty-result" or "zone"))
                        throw new InvalidDataException("old outcome replayed after restart");
                Need(Stage()==1 && (bool?)One(Battle("battle-check"),"quest-result")["accepted"]==true,
                    "no old credit, can challenge again");
                Close();
                var resumed=Saved();
                console.WriteLine($"{reason}: recovered {resumed.Run?.DungeonId}, level {resumed.Run?.PermanentLevelAtEntry}, cap {resumed.Run?.LevelCap}");
                Need(resumed.Run is { DungeonId:"field.135", PermanentLevelAtEntry:35, LevelCap:0 } &&
                    resumed.Run.Id==fresh && resumed.Career.Gil==before,"fresh, unsynced public field without reward");
                Reload(135);
                Need(Stage()==1,"recovery persisted");
            }
            if(restart)
            {
                Interrupt("mid-fight");
                if(viaSelect)
                {
                    // The primary recovery case below already proves final hand-in. Here the same character was
                    // selected after another synthetic career loaded, so prove the second admission by losing normally.
                    Race(false);
                    return;
                }
                Interrupt("after-win");
            }
            Race(false);
            Race(true);
            JsonObject TurnIn()=>Quest("complete",1006266,4258355,255,5);
            Need((bool?)TurnIn()["accepted"]==false && Stage()==255,"report requires territory 137");
            Send(new {type="command",name="auto off"});
            var zones=Send(new {type="zonejump",exitId=2453666L});
            for(int n=0;n<180 && !zones.Any(m=>Type(m)=="zone");n++) zones.AddRange(Tick());
            Need((int?)One(zones,"zone")["territory"]==137,"135 to 137");
            Ready();
            Report(560.357,20.753,455.894);
            var report=TurnIn();
            Need((bool?)report["accepted"]==true && (bool?)report["completeFlag"]==true &&
                (int?)report["reward"]?["gil"]==2416 && (int?)report["reward"]?["exp"] is >0,"report and grant once");
            var repeat=TurnIn();
            Need((bool?)repeat["accepted"]==false && repeat["reward"] is null && Stage()==-1 &&
                State()["completed"]!.AsArray().Count(row=>(int?)row==quest)==1,"no duplicate report");
            // A blanket ban on all selection would also pass the negative cases.
            var normal=Send(new {type="select",careerId=id});
            var resumed=One(normal,"entered");
            Need(!normal.Any(m=>Type(m)=="select-failed") && (string?)resumed["characterId"]==id &&
                (int?)resumed["territory"]==137 && b.FieldHeld,"selection available again outside the contest");
            Ready();
            Need(!b.FieldHeld && Stage()==-1 && State()["completed"]!.AsArray().Count(row=>(int?)row==quest)==1,
                "normal ready keeps completed progress");
        }
        finally { Close(); }
        using(var saved=new RunService(jobs,file,saveMode:SaveMode.Deferred){OriginalKitRuns=true})
        {
            saved.AttachItems(ItemCatalog.Load(Path.Combine(data,"items/items.json")),StarterData.Load(root));
            saved.AttachQuests(catalog);
            Need(saved.ListCharacters(owner).Count==2 && JsonSerializer.Serialize(saved.GetCharacter(owner,other).Career)==sibling,
                "no sibling update or new career");
            var gil=saved.GetCharacter(owner,id).Career.Gil;
            Need(gil==before+2416 && saved.GetQuestSnapshot(Op("saved")).Completed.Contains(quest),
                 $"durable single reward {before} to {gil}");
        }
    }
    Scenario("baseline");
    Scenario("startup");
    Scenario("select");
    console.WriteLine($"PASS QB59 synthetic Bridge {args[1]}, {checks} checks. Loss, retry, return 135, report 137, persisted reward once.");
    return 0;
}
catch(Exception error)
{
    Console.Error.WriteLine(error);
    return 1;
}
finally { Console.SetOut(console); }
