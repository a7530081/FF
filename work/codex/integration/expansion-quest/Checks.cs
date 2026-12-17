using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;
using Reimagined.OriginalFront;

try
{
    return RunChecks();
}
catch (Exception ex)
{
    Console.Error.WriteLine(ex);
    return 1;
}

static int RunChecks()
{
    const string all = "67125,67127,67132,67136,67149,67178,67778,67891,69546,69549,69550,70062";
    var root = Path.GetFullPath(Environment.CurrentDirectory);
    var data = Path.Combine(root,"data","original-client");
    var original = QuestCatalog.Load(Path.Combine(data,"quests","playable.json"));
    var items = ItemCatalog.Load(Path.Combine(data,"items","items.json"));
    Environment.SetEnvironmentVariable("OF_E27_HW_398",null);
    Environment.SetEnvironmentVariable("OF_E27_EXPANSION_NPCS",null);
    var legacy=ExpansionQuestTrials.Load(original,root,all,true,_=>true,items,_=>{});
    var gated=ExpansionQuestTrials.Load(original,root,"67125,67127,67132,67778",true,_=>true,items,_=>{});
    Environment.SetEnvironmentVariable("OF_E27_HW_398","1");
    var noNpc=ExpansionQuestTrials.Load(original,root,"67149",true,_=>throw new Exception("map was read too early"),items,_=>{});
    Environment.SetEnvironmentVariable("OF_E27_EXPANSION_NPCS","1");
    Environment.SetEnvironmentVariable("OF_E27_HW_398",null);
    var noTerrain=ExpansionQuestTrials.Load(original,root,all,true,z=>z!=398 || UnexpectedMap(),items,_=>{});
    static bool UnexpectedMap()=>throw new Exception("disabled terrain should not be consulted");
    var noIo=ExpansionQuestTrials.Load(original,"not-a-project","67149",true,_=>UnexpectedMap(),items,_=>{});
    Environment.SetEnvironmentVariable("OF_E27_HW_398","1");
    var no398=ExpansionQuestTrials.Load(original,root,all,true,z=>z!=398,items,_=>{});
    var trials = ExpansionQuestTrials.Load(original,root,all,true,_=>true,items,Console.WriteLine);
    int checks = 0;
    void Check(bool ok,string detail)
    {
        if (!ok) throw new InvalidOperationException(detail);
        checks++;
    }
    Check(legacy.Routes.Keys.Order().SequenceEqual([67136,67178,67891,69546,69549,69550,70062]),
        "NPCs off must leave only the original seven trials");
    Check(gated.Routes.Count==0 && ReferenceEquals(gated.Catalog,original),"gated NPC selection must fail closed");
    Check(trials.Routes.Count==12,"expected all twelve reviewed routes");
    int[] ids = [67125,67127,67132,67136,67149,67178,67778,67891,69546,69549,69550,70062];
    Check(ReferenceEquals(noNpc.Catalog,original) && ReferenceEquals(noIo.Catalog,original),
        "398 needs both opt-ins, even when explicitly selected");
    Check(noTerrain.Routes.Keys.Order().SequenceEqual(ids.Where(i=>i!=67149)) &&
        no398.Routes.Keys.Order().SequenceEqual(ids.Where(i=>i!=67149)),
        "missing terrain or disabled trial isolates 67149 only");
    var others=ExpansionQuestTrials.Load(original,root,"67136",true,z=>z!=398 || UnexpectedMap(),items,_=>{});
    Check(others.Routes.Keys.SequenceEqual([67136]),"no implicit 67149 or unused map I/O");
    var prizeMissing=new ItemCatalog(items.Rows.Values.Where(i=>i.Id!=11079),new Dictionary<int,string[]>(),
        new Dictionary<string,int>());
    Check(ExpansionQuestTrials.Load(original,root,"67149",true,_=>true,prizeMissing,_=>{}).Routes.Count==0,
        "one absent HQ choice blocks the route");
    Check(original.Quests.Count+ids.Length==trials.Catalog.Quests.Count && ids.All(id=>original.Find(id)==null),
        "catalog extension must leave original unchanged");
    Check(ReferenceEquals(original.Battles,trials.Catalog.Battles) &&
        original.Aliases.All(p=>trials.Catalog.Aliases[p.Key].SetEquals(p.Value)), "catalog companions");
    Check(original.QuestExp?.ExpToNext.Length==60 && trials.Catalog.QuestExp?.ExpToNext.Length==100,
        "opt-in EXP expansion");
    foreach (var (a,b) in new[] { (original.QuestExp!.ExpToNext,trials.Catalog.QuestExp!.ExpToNext),
        (original.QuestExp.ScaledQuestXp,trials.Catalog.QuestExp.ScaledQuestXp),
        (original.QuestExp.QuestExpModifier,trials.Catalog.QuestExp.QuestExpModifier) })
        Check(a.SequenceEqual(b.Take(60)) && b.Length==100,"preserved EXP rows");

    Check(ExpansionQuestTrials.RequestsTerrain398(all) && ExpansionQuestTrials.RequestsTerrain398(" 67149 ") &&
        ExpansionQuestTrials.RequestsTerrain398("67178 , 67149,67136") && !ExpansionQuestTrials.RequestsTerrain398("67136,67178"),
        "398 selection accepts only an explicitly included route");
    foreach (var bad in new string?[] { null,""," ","all","*","67116","67117","67118","67119","67136,",
                "67136,67136","067136","67136,unknown","67136,70061","上線","-67136","67136/67178",
                "67149,",",67149","67149,67149","67149, 67149","67149,77777","67149,67119","67149, 67125,67125","067149","６７１４９" })
    {
        Check(!ExpansionQuestTrials.RequestsTerrain398(bad),"invalid terrain selection "+bad);
        var disabled = ExpansionQuestTrials.Load(original,root,bad,true,
            _=>throw new Exception("unrequested map access"),items,_=>{});
        Check(ReferenceEquals(original,disabled.Catalog) && disabled.Routes.Count==0,"invalid selection "+bad);
    }
    Check(ReferenceEquals(ExpansionQuestTrials.Load(original,root,all,false,_=>true,items,_=>{}).Catalog,original),
        "scenes off");
    Check(ReferenceEquals(ExpansionQuestTrials.Load(original,root,all,true,_=>false,items,_=>{}).Catalog,original),
        "no map, no EXP replacement");
    var subset = ExpansionQuestTrials.Load(original,root," 67136 , 67178 ",true,zone=>zone!=145,items,_=>{});
    Check(subset.Routes.Keys.SequenceEqual([67178]) && subset.Catalog.Find(67136)==null,"isolate map failures");
    var noPrize = new ItemCatalog(items.Rows.Values.Where(i=>i.Id!=37080),new Dictionary<int,string[]>(),
        new Dictionary<string,int>());
    var missing = ExpansionQuestTrials.Load(original,root,all,true,_=>true,noPrize,_=>{});
    Check(missing.Routes.Count==ids.Length-1 && missing.Catalog.Find(70062)==null,"missing guaranteed item");
    var noChoice = new ItemCatalog(items.Rows.Values.Where(i=>i.Id!=10698),new Dictionary<int,string[]>(),
        new Dictionary<string,int>());
    var absentOption = ExpansionQuestTrials.Load(original,root,all,true,_=>true,noChoice,_=>{});
    Check(absentOption.Routes.Count==ids.Length-1 && absentOption.Catalog.Find(67127)==null,"missing HQ option");
    var noInterior = ExpansionQuestTrials.Load(original,root,all,true,z=>z!=433,items,_=>{});
    Check(ids.Except(noInterior.Routes.Keys).SequenceEqual([67125,67132,67778]),"all routes using a missing indoor zone stay closed");
    var mismatch = QuestCatalog.Load(Path.Combine(data,"quests","playable.json"));
    mismatch.QuestExp!.ExpToNext[59]++;
    Check(ReferenceEquals(ExpansionQuestTrials.Load(mismatch,root,all,true,_=>true,items,_=>{}).Catalog,mismatch),
        "incompatible EXP data");
    var collision = ExpansionQuestTrials.Load(trials.Catalog,root,all,true,_=>true,items,_=>{});
    Check(collision.Routes.Count==0 && ReferenceEquals(collision.Catalog,trials.Catalog),"catalog collision");
    foreach (var id in ids)
    {
        var q = trials.Catalog.Find(id)!;
        Check(q.IsTrial && q.Previous.Count==1 && q.PreviousJoin=="all" && !trials.Catalog.Reachable(id),
            $"no automatic route or prerequisites {id}");
        Check(new QuestRules(trials.Catalog).AcceptBlock(new(),q,"PGL",100,2)=="prerequisite",
            $"missing prerequisite {id}");
    }

    // This executable is a stand-alone, offline process. Its environment changes are not persisted.
    Environment.SetEnvironmentVariable("OF_EXPANSION_QUEST_TRIAL",null);
    Environment.SetEnvironmentVariable("OF_SCENES_NEW","1");
    Environment.SetEnvironmentVariable("OF_QUEST_EXP_V0",null);
    var off = ExpansionQuestBridge.Attach(original,root,_=>true,_=>{},items);
    Check(ReferenceEquals(original,off.Catalog) && ids.All(id=>!off.Contains(id)),"off by default");
    Environment.SetEnvironmentVariable("OF_EXPANSION_QUEST_TRIAL",all);
    var bridge = ExpansionQuestBridge.Attach(original,root,_=>true,_=>{},items);
    Check(!bridge.Contains(67116) && !bridge.Contains(67119),"dedicated trial preserved");
    var plans = trials.Routes;
#if LOCAL_MAPS
    var maps = Reimagined.Server.TerritoryCatalog.Load(root, eager:false);
    var withMaps = ExpansionQuestBridge.Attach(original,root,zone=>maps.Map(zone)!=null,Console.WriteLine,items);
    var zones = plans.Values.SelectMany(r=>r.Sites).Select(s=>s.Territory).Distinct().Order().ToArray();
    Check(zones.All(zone=>maps.Map(zone)!=null) && ids.All(id=>withMaps.Catalog.Find(id)?.IsTrial==true),
        "actual territory catalog lacks one or more reviewed zones");
    Console.WriteLine($"TerritoryCatalog verified {zones.Length} maps: {string.Join(',',zones)}");
    bridge=withMaps;
#endif
    int serial = 0;
    JsonObject Msg(int id,ExpansionQuestSite step,int choice=-1)
    {
        var m=new JsonObject
        {
            ["type"]="quest-op",["ctx"]=(long)++serial,["questId"]=id,["op"]=step.Op,["seq"]=step.Seq,["npc"]=step.Npc,
            ["instance"]=step.Instance,["scene"]=step.Scenes[^1],["scenes"]=JsonSerializer.SerializeToNode(step.Scenes),
            ["result"]=1,["choice"]=choice
        };
        if (id==67778 && step.Seq==2) m["cutsceneDone"]=new JsonArray(4);
        return m;
    }
    int sites = 0;
    foreach (var (id,route) in plans)
    {
        foreach (var s in route.Sites)
        {
            sites++;
            var q = route.Definition;
            var msg = Msg(id,s,s.Op=="complete" && q.Rewards.OptionalItems.Count>0 ? 0 : -1);
            var state = new QuestSnapshot(s.Seq==0 ? [] : [new(0,id,s.Seq,0,2,[],new())],[..q.Previous],[],q.Level,"PGL",2);
            bool Allow(JsonObject? message=null,QuestSnapshot? snapshot=null,Vector3? where=null,int? zone=null) =>
                bridge.Allow(id,s.Op,message??msg,zone??s.Territory,where??s.Position,()=>snapshot??state);
            void Rejected(string key,JsonNode? value)
            {
                var edited = msg.DeepClone().AsObject();
                edited[key] = value;
                Check(!Allow(edited),$"unexpected {key} for {id}/{s.Seq}");
            }
            Check(Allow(),$"valid scene {id}/{s.Seq}");
            Check(!Allow(zone:s.Territory+1) && !Allow(where:s.Position+new Vector3(0,6.1f,0)) &&
                !Allow(where:new(float.NaN,0,0)) && !bridge.Allow(id,s.Op,msg,s.Territory,null,()=>state),
                "map, height and missing feet");
            Check(!Allow(snapshot:state with { Completed=[] }) &&
                !Allow(snapshot:state with { Completed=[..q.Previous,id] }) &&
                !Allow(snapshot:state with { Level=q.Level-1 }) &&
                !Allow(snapshot:state with { Job="CRP" }) && !Allow(snapshot:state with { Job="BLU" }) &&
                !Allow(snapshot:state with { Job="UNKNOWN" }),"state gates");
            Check(Allow(snapshot:state with { Job="VPR",JobId=0 }),"category 142 uses the authoritative job code");
            Check(!Allow(snapshot:state with { Active=[new(1,id,s.Seq+1,0,2,[],new())] }),"stage gate");
            Rejected("npc",s.Npc+1);
            Rejected("instance",s.Instance+1);
            Rejected("seq",null);
            Rejected("scene",s.Scenes[^1]+1);
            Rejected("scenes",new JsonArray());
            Rejected("scenes",new JsonArray(888));
            if (s.Scenes.Length>1) Rejected("scenes",JsonSerializer.SerializeToNode(s.Scenes.Reverse().ToArray()));
            if (id==67778 && s.Seq==2)
            {
                Rejected("cutsceneDone",null);
                Rejected("cutsceneDone",new JsonArray());
                Rejected("cutsceneDone",new JsonArray(1171,1172));
                Rejected("cutsceneDone",new JsonArray(4,4));
                Rejected("cutsceneDone",new JsonArray(5));
            }
            else Rejected("cutsceneDone",new JsonArray(4));
            Rejected("result",0);
            Rejected("cancelled",true);
            Rejected("items",new JsonArray());
            Rejected("eobj",1);
            Rejected("eventAction",9);
            Rejected("token","invalid");
            Rejected("choice",888888);
            if (q.Rewards.OptionalItems.Count>0 && s.Op=="complete")
            {
                Rejected("choice",null);
                foreach (var option in q.Rewards.OptionalItems)
                    Check(Allow(Msg(id,s,option.ItemId)),"reward id");
            }
        }
    }

    // All files are created beneath this offline build, with unique paths. No player data or game process.
    var scratch = Directory.CreateDirectory(Path.Combine(AppContext.BaseDirectory,"scratch",Guid.NewGuid().ToString("N")));

    // Stage only approved public project data under a new isolated directory. Never alter source files.
    var staging = Path.Combine(scratch.FullName,"validation");
    string Stage(string path)
    {
        var target = Path.Combine(staging,path);
        Directory.CreateDirectory(Path.GetDirectoryName(target)!);
        File.Copy(Path.Combine(root,path),target);
        return target;
    }
    var manifest = Stage("work/codex/integration/expansion-quest/plans.json");
    var expSource = Stage("data/original-client/e27-level-cap/quest-exp-1-100.json");
    foreach (var (lane,id) in new[] { ("hw-1",67136),("hw-2",67178) })
    {
        Stage($"data/original-client/quests/e28-xdef-{lane}/{id}.json");
        Stage($"data/original-client/quests/e28-xdef-{lane}/scenes/{id}.json");
        Stage($"data/story/msq/quests/{id}.json");
    }
    foreach (var source in new[]{"original-client/quests/e28-xdef-hw-1/67149.json",
        "original-client/quests/e28-xdef-hw-1/scenes/67149.json","story/msq/quests/67149.json",
        "original-client/npcs/398.json"}) Stage("data/"+source);
    bool Staged398()=>ExpansionQuestTrials.Load(original,staging,"67149",true,_=>true,items,_=>{}).Routes.Count==1;
    Check(!Staged398(),"398 route requires its native scene actors");
    var script=Stage("data/story/scenes/67149.json");
    Check(Staged398(),"398 route requires all three actor matches");
    File.AppendAllText(script," ");
    Check(!Staged398(),"398 route must reject a modified scene script");
    Stage("data/original-client/npcs/156.json");
    Stage("data/original-client/npcs/418.json");
    int[] Selected()=>ExpansionQuestTrials.Load(original,staging,"67136,67178",true,_=>true,items,_=>{}).Routes.Keys.Order().ToArray();
    Check(Selected().SequenceEqual([67178]),"missing NPC table must isolate one candidate");
    var area = Stage("data/original-client/npcs/145.json");
    Check(Selected().SequenceEqual([67136,67178]),"restored NPC table");
    var saved = File.ReadAllText(area);
    void Tamper(Action<JsonNode> edit)
    {
        var table = JsonNode.Parse(saved)!;
        var npc = table["npcs"]!.AsArray().Single(n=>(int)n!["instanceId"]! == 5852813)!;
        edit(npc);
        File.WriteAllText(area,table.ToJsonString());
        Check(Selected().SequenceEqual([67178]),"changed NPC must deny only that route");
    }
    Tamper(n=>n["position"]![1]=1000);
    Tamper(n=>n["spawn"]!["questIds"]=new JsonArray(100));
    Tamper(n=>n["instanceId"]=0);
    Tamper(n=>n["enpcBaseId"]=1);
    Tamper(n=>n["levelRow"]!["territory"]=135);
    Tamper(n=>n["handlers"]=new JsonArray());
    File.WriteAllText(area,saved);
    foreach (var path in new[] {"data/original-client/quests/e28-xdef-hw-1/67136.json",
        "data/original-client/quests/e28-xdef-hw-1/scenes/67136.json","data/story/msq/quests/67136.json"})
    {
        var target = Path.Combine(staging,path);
        var contents = File.ReadAllBytes(target);
        File.AppendAllText(target," ");
        Check(Selected().SequenceEqual([67178]),"unreviewed data must not load");
        File.WriteAllBytes(target,contents);
    }
    foreach (var source in new[]{"original-client/quests/e28-xdef-hw-4/67778.json",
        "original-client/quests/e28-xdef-hw-4/scenes/67778.json","story/msq/quests/67778.json",
        "original-client/npcs/419.json","original-client/npcs/433.json"}) Stage("data/"+source);
    int[] WithClip()=>ExpansionQuestTrials.Load(original,staging,"67178,67778",true,_=>true,items,_=>{}).Routes.Keys.Order().ToArray();
    Check(WithClip().SequenceEqual([67178]),"no dialogue-only fallback for missing cutscene source");
    var clipSource=Stage("data/story/scenes/67778.json");
    Check(WithClip().SequenceEqual([67178,67778]),"independent native scene lookup");
    File.WriteAllText(clipSource,File.ReadAllText(clipSource).Replace("1172","1171",StringComparison.Ordinal));
    Check(WithClip().SequenceEqual([67178]),"wrong clip sequence must isolate 67778");
    File.AppendAllText(expSource," ");
    Check(Selected().Length==0,"changed EXP table");
    File.Copy(Path.Combine(data,"e27-level-cap","quest-exp-1-100.json"),expSource,true);
    File.WriteAllText(manifest,File.ReadAllText(manifest).ReplaceLineEndings("\r\n"));
    Check(Selected().Length==2,"CRLF checkout");
    File.AppendAllText(manifest," ");
    Check(Selected().Length==0,"changed manifest");

    var jobs = JobData.LoadManifest(Path.Combine(root,"data","jobs"));
    using var runs = new RunService(jobs,Path.Combine(scratch.FullName,"fixture.json"),saveMode:SaveMode.Deferred);
    runs.AttachItems(items,StarterData.Load(root));
    var fixture = bridge.Catalog;
    // Test-only prerequisites are completed through the standard rules. No quest-grant in the success path.
    foreach (var previous in plans.Values.Select(r=>r.Definition.Previous.Single()).Distinct())
        if (fixture.Find(previous)==null)
            fixture = fixture.WithIsolatedTrial(new QuestDef(previous,"fixture",1,"",0,[],"all",11,12,
                [new(0,"accept",[11],[]),new(255,"report",[12],[])],new(0,0,[],[])){ IsTrial=true });
    runs.AttachQuests(fixture);
    Operation Op(string label)=>new($"{label}-{++serial}","fixture","actor");
    runs.CreateCharacter(Op("create"),"PGL");
    runs.GrantCareerExperience(Op("level"),"PGL",Enumerable.Range(1,89).Sum(RunService.CareerExperienceToNext));
    QuestSnapshot Snap()=>runs.GetQuestSnapshot(Op("snapshot"));
    int territory=0;
    Vector3 feet=default;
    var host = new QuestHost(runs,Op,_=>{})
    {
        ExpansionGate=(q,action,m)=>!bridge.Contains(q) || bridge.Allow(q,action,m,territory,feet,Snap)
    };
    JsonObject Send(JsonObject m) => JsonSerializer.SerializeToNode(host.Handle(m))!.AsObject();
    bool Accepted(JsonObject m) => (bool?)Send(m)["accepted"]==true;
    Check(Snap().Level==90,"synthetic level");
    Send(new JsonObject {["type"]="quest-grant",["quests"]=new JsonArray(67135,67136,12345)});
    Check(Snap().Completed.Count==0,"grant with a protected prerequisite must be atomic");
    foreach (var id in ids)
    {
        var route = plans[id];
        var q = route.Definition;
        int before = q.Previous.Single();
        if (before!=69549)
        {
            territory=route.Sites[0].Territory;
            feet=route.Sites[0].Position;
            Check(!Accepted(Msg(id,route.Sites[0])),"host requires prerequisite");
            Check(runs.QuestAccept(Op("test-condition"),before,11).Accepted &&
                runs.QuestComplete(Op("test-condition"),before,12,-1).Accepted,"synthetic prerequisite");
        }
        else Check(Snap().Completed.Contains(69549),"69549 must unlock 69550 naturally");

        foreach (var site in route.Sites)
        {
            territory=site.Territory;
            feet=site.Position;
            var m = Msg(id,site,site.Op=="complete" && q.Rewards.OptionalItems.Count>0 ? 0 : -1);
            if (site.Op!="complete") m.Remove("choice");
            m = JsonNode.Parse(m.ToJsonString())!.AsObject();
            if (site.Seq==1 && route.Sites.Count==4)
            {
                var skipped=route.Sites[^1];
                var previousFeet=feet;
                territory=skipped.Territory;
                feet=skipped.Position;
                Check(!Accepted(Msg(id,skipped,0)),"valid final NPC cannot skip either intermediate step");
                territory=site.Territory;
                feet=previousFeet;
            }
            var wrong = m.DeepClone().AsObject();
            wrong["instance"]=0;
            Check(!Accepted(wrong),$"host placement {id}");
            int level = Snap().Level;
            var answer = Send(m);
            Check((bool?)answer["accepted"]==true,$"host refused {id}/{site.Seq} {answer["reason"]}");
            Check(!Accepted(m),$"replay blocked {id}/{site.Seq}");
            if (site.Op=="complete")
            {
                Check((bool?)answer["completeFlag"]==true && Snap().Completed.Contains(id) &&
                    !Snap().Active.Any(e=>e.Quest==id),$"final state {id}");
                var reward = answer["reward"]!.AsObject();
                var expected = q.Rewards.Items.Concat(q.Rewards.OptionalItems.Take(1));
                Check((long?)reward["exp"]==bridge.Catalog.QuestExp!.Career(q.Rewards.ExpFactor,q.Level,level,
                    RunService.CareerExperienceToNext(level)),"level-specific EXP");
                Check((long?)reward["gil"]==q.Rewards.Gil &&
                    reward["items"]!.AsArray().Select(node=>((int)node!["item"]!,(int)node["qty"]!))
                        .SequenceEqual(expected.Select(r=>(r.ItemId,r.Count))),$"reward {id}");
            }
        }
    }
    Check(sites==36 && plans.Values.SelectMany(r=>r.Sites).Sum(s=>s.Scenes.Length)==49,
        "36 controlled steps and 49 scene callbacks");
    Check(plans.Values.SelectMany(r=>r.Sites).Select(s=>s.Territory).Distinct().Count()==14,
        "14 reviewed territory mappings");
    Console.WriteLine($"PASS {ids.Length} trial routes, {sites} host operations, {checks} checks.");
    return 0;
}
