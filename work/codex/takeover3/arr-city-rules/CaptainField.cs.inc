using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

// Synthetic prerequisite, level and approach. Only the actual field result may unlock the report.
// Retry paths deliberately inject non-winning outcomes before running the four waves.
internal static class CaptainFieldCheck
{
    const int Id=65872, Issuer=1002071, Actor=1003816, Site=3931797, Receiver=1002058;
    const int Letter=66164, Momodi=1001353;
    static void Need(bool ok,string why)
    {
        if(!ok) throw new InvalidDataException("QB39 "+why);
    }
    static void Yes(QuestOutcome answer,string why)=>Need(answer.Accepted,why+" "+answer.Reason);

    public static void Run(string root,string tmp,
        Func<RunService,string,QuestBattleInstanceDef,StoryQuestBattle,bool,TownLocation?,Func<string>> stage)
    {
        tmp=Path.GetFullPath(tmp);
        Need(tmp.StartsWith(Path.GetFullPath(Path.Combine(root,"work","e27","suite","results"))+
            Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase) && Path.GetFileName(tmp)=="tmp","suite scratch only");
        var dir=Directory.CreateDirectory(Path.Combine(tmp,"captain-"+Guid.NewGuid().ToString("N"))).FullName;
        string[] switches=["OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_VARS_SEED","OF_QUEST_TRIAL","OF_QB39",
            "OF_QUEST_ALLOW_HANDOVER","OF_QUEST_REPORT_TRADE","OF_QUEST_BATTLE","OF_DUTY","OF_QB_PROMPT",
            "OF_QB_BIND","OF_QB_WIRE"];
        var old=switches.ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
        try
        {
            foreach(var key in switches) Environment.SetEnvironmentVariable(key,key switch
            {
                "OF_QUEST_TRIAL"=>"65872", "OF_QUEST_BATTLE"=>"instance",
                "OF_QB_BIND" or "OF_QB_WIRE"=>null, _=>"1"
            });
            var original=Path.Combine(root,"data/original-client/quests/playable.json");
            var battleDir=Path.Combine(root,"data/original-client/quest-battles");
            var bindings=Path.Combine(battleDir,"instance-bindings.json");
            QuestCatalog Trial(string name)=>QuestCatalog.LoadTrial(
                QuestTrial.Resolve(original,root,Path.Combine(dir,name),QuestTrial.FromEnvironment(),Console.WriteLine),original);
            Environment.SetEnvironmentVariable("OF_QB39","0");
            Need(!Trial("off").Battles.Served(Id) && !QuestBattleInstanceDef.Load(bindings).ContainsKey(Id),"off");
            Environment.SetEnvironmentVariable("OF_QB39","1");
            var cat=Trial("on");
            Need(QuestCatalog.Load(original).Find(Id)==null && cat.Find(Id) is {IsTrial:true,Level:14} &&
                cat.Battles.Served(Id),"trial only");
            var table=QuestBattleInstanceDef.Load(bindings);
            Need(table[Id] is {QuestBattleId:39,HostTerritoryId:140,TerritoryTypeId:273,Cfc:337,LevelSync:18,
                PromptSeq:1,BattleSeq:1},"binding");
            using var scenes=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/e27-gap-order-4/scenes/65872.json")));
            foreach(var (seq,npc,head) in new[]{(0,Issuer,0),(1,Actor,2),(255,Receiver,9)})
                Need(scenes.RootElement.GetProperty("interactions").EnumerateArray().Count(x=>
                    x.GetProperty("sequence").GetInt32()==seq && x.GetProperty("actor").GetProperty("id").GetInt32()==npc &&
                    x.GetProperty("headScene").GetInt32()==head)==1,"scene "+head);
            var skills=JobData.LoadManifest(Path.Combine(root,"data/jobs"));
            var items=ItemCatalog.Load(Path.Combine(root,"data/original-client/items/items.json"));
            var starter=StarterData.Load(root);
            int serial=0;
            Operation Op()=>new("captain-"+ ++serial,"test-owner","test-character");
            foreach(var job in new[]{"GLA","PGL","THM"})
            {
                var file=Path.Combine(dir,job,"synthetic.json");
                RunService Load()
                {
                    var run=new RunService(skills,file);
                    run.AttachItems(items,starter);
                    run.AttachQuests(cat);
                    return run;
                }
                var s=Load();
                QuestEntry Active(int id=Id)=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id);
                s.CreateCharacter(Op(),job);
                s.GrantCareerExperience(Op(),job,Enumerable.Range(1,13).Sum(RunService.CareerExperienceToNext));
                Need(!s.QuestAccept(Op(),Id,Issuer).Accepted,"missing prerequisite");
                s.QuestGrant(Op(),[65870]);
                Yes(s.QuestAccept(Op(),Id,Issuer),"accept");
                s=Load();
                Need(Active().Seq==1 && Active().Counters.GetValueOrDefault("UI8AL")==0 &&
                    !s.QuestTalk(Op(),Id,Actor).Accepted && !s.QuestComplete(Op(),Id,Receiver,-1).Accepted &&
                    !s.QuestAccept(Op(),Letter,Receiver).Accepted,"requires victory");
                var bridge=new QuestHost(s,_=>Op(),_=>{}){CurrentTerritory=()=>140};
                var fake=new JsonObject {["type"]="quest-op",["op"]="battle-result",["questId"]=Id,["questBattleId"]=39,["won"]=true};
                Need((bool?)JsonSerializer.SerializeToNode(bridge.Handle(fake))?["accepted"]==false && Active().Seq==1,"no client win");
                var launch=new TownLocation(140,-235.2147,15.9088,-293.1201,0);
                var spot=new QuestBattleSpot(140,launch.X,launch.Y,launch.Z,0);
                int zone=130;
                QuestBattleInstanceHost Host(string tokens)=>new(table,cat,s,_=>Op(),Console.WriteLine,QuestBattleInstanceHost.ParseTokens(tokens))
                {
                    DutyOn=()=>true,SourceTerritory=()=>zone,WavesOf=qb=>QuestBattleInstanceHost.FileWaves(battleDir,qb),
                    EnterWorld=(_,_,_)=>(null,spot)
                };
                var host=Host("");
                var station=new StationTrial(new(false,StationTrial.BattleInstance),cat,s,_=>Op(),Console.WriteLine){Instance=host};
                Need(!station.BattleCheck(Id,39,Actor,0,Site).Accepted,"wrong zone");
                zone=140;
                Need(!station.BattleEnter(Id,37,Actor,0,Site).Accepted &&
                    !station.BattleEnter(Id,39,1004307,0,Site).Accepted &&
                    !station.BattleEnter(Id,39,Actor,0,Site+1).Accepted &&
                    !station.BattleEnter(Id,39,Actor,0,0).Accepted &&
                    !station.BattleEnter(Id,39,0,2001852,0).Accepted,"wrong battle, actor, placement or object");
                var q=cat.Find(Id)!;
                var blocked=Active() with { Counters=new(Active().Counters) {["UI8AL"]=1} };
                Need(!host.Check(q,blocked,q.Step(1)!,true,39,Actor,0,Site).Accepted,"already credited");
                foreach(var token in new[]{"seq=early","noenemies"})
                    Need(!Host(token).Check(q,Active(),q.Step(1)!,true,39,Actor,0,Site).Accepted,"unsafe "+token);
                foreach(var (key,bad) in new[]{("OF_QB39","0"),("OF_QB_BIND","strict"),("OF_QUEST_TRIAL","65843"),
                    ("OF_SCENES_NEW","0"),("OF_DUTY","0"),("OF_QB_PROMPT","0"),("OF_QUEST_BATTLE","prompt")})
                {
                    var good=Environment.GetEnvironmentVariable(key);
                    Environment.SetEnvironmentVariable(key,bad);
                    Need(!station.BattleCheck(Id,39,Actor,0,Site).Accepted,"unsafe "+key+" "+bad);
                    Environment.SetEnvironmentVariable(key,good);
                }
                Yes(station.BattleCheck(Id,39,Actor,0,Site),"briefing");
                Need(host.TakePendingEnter()==null && Active().Seq==1,"cancel after check");
                foreach(var reason in new[]{"lost","timeout","abandoned"})
                {
                    Yes(station.BattleEnter(Id,39,Actor,0,Site),reason);
                    Need(host.TakePendingEnter()!=null && host.Result(reason)!.Value.Quest.Count==0 &&
                        host.Result("won")==null && host.Return()!=null && Active().Seq==1 &&
                        Active().Counters.GetValueOrDefault("UI8AL")==0,"retry "+reason);
                }
                Yes(station.BattleEnter(Id,39,Actor,0,Site),"trial closed during battle");
                Need(host.TakePendingEnter()!=null,"trial entry");
                Environment.SetEnvironmentVariable("OF_QB39","0");
                var stale=host.Result("won")!.Value;
                Need(stale.Quest.Count==0 && JsonSerializer.SerializeToElement(stale.State).GetProperty("phase").GetString()=="lost" &&
                    host.Return()!=null && Active().Seq==1,"stale win must not advance");
                Environment.SetEnvironmentVariable("OF_QB39","1");
                Func<string>? fight=null;
                host.EnterWorld=(def,story,comp)=>
                {
                    Need(!comp && story.Allies is [{LevelId:4093947,BNpcBaseId:953,Wave:1}],"story ally");
                    Need(story.Waves.Count==4 && story.Waves.All(w=>w.Members.Count==1) &&
                        story.Waves.Select(w=>w.Members.Single()).SequenceEqual(["INIT_POP_01","INIT_POP_02","INIT_POP_03","INIT_POP_04"]) &&
                        story.Enemies.OrderBy(e=>e.Wave).Select(e=>(e.LevelId,e.BNpcBaseId,e.BNpcNameId)).SequenceEqual(
                            [(4093955L,954,1381),(4093957L,955,1380),(4093961L,956,1277),(4093962L,956,1277)]),"four waves");
                    fight=stage(s,job,def,story,comp,launch);
                    return (null,spot);
                };
                Yes(station.BattleEnter(Id,39,Actor,0,Site),"enter");
                var enter=JsonSerializer.SerializeToElement(host.TakePendingEnter());
                Need(enter.GetProperty("territory").GetInt32()==273 && enter.GetProperty("cfc").GetInt32()==337 &&
                    Active().Seq==1 && fight!=null,"entry alone grants nothing");
                var result=fight!();
                var credit=host.Result(result)!.Value;
                var back=JsonSerializer.SerializeToElement(host.Return());
                Need(back.GetProperty("returnTerritory").GetInt32()==140 && host.Return()==null && host.Result(result)==null,"return once");
                Need(result=="won" && credit.Quest.Single() is {Accepted:true,Entry.Seq:255} && Active().Seq==255,"battle "+job+" "+result);
                s=Load();
                Need(!s.QuestComplete(Op(),Id,Actor,-1).Accepted,"wrong receiver");
                var paid=s.QuestComplete(Op(),Id,Receiver,-1);
                Need(paid.Accepted && paid.Reward is {Gil:220,Exp:>0} && paid.Reward.Items.Contains(new QuestRewardItemDef(4564,5)),"reward");
                s=Load();
                Need(!s.QuestComplete(Op(),Id,Receiver,-1).Accepted,"paid once");
                Yes(s.QuestAccept(Op(),Letter,Receiver),"sunset offer");
                int Remaining()=>Active(Letter).Counters.GetValueOrDefault("UI8BH");
                bool Deliver(int count=1,int confirm=1,int territory=130,int item=2000396)
                {
                    var wire=new QuestHost(s,_=>Op(),_=>{}){CurrentTerritory=()=>territory};
                    var m=new JsonObject {["type"]="quest-op",["op"]="hand-over",["questId"]=Letter,["seq"]=255,
                        ["npc"]=Momodi,["instance"]=3146810,["scene"]=1,["result"]=confirm,["raw"]=new JsonArray(confirm),
                        ["items"]=new JsonArray(new JsonObject {["eventItemId"]=item,["count"]=count})};
                    return (bool?)JsonSerializer.SerializeToNode(wire.Handle(m))?["accepted"]==true;
                }
                Need(!s.QuestComplete(Op(),Letter,Momodi,-1).Accepted && !Deliver(count:2) && !Deliver(confirm:0) &&
                    !Deliver(territory:140) && !Deliver(item:2000381) && Remaining()==1,"one sealed letter");
                Need(Deliver() && Remaining()==0 && !Deliver(),"debit once");
                s=Load();
                Need(Remaining()==0 && s.QuestComplete(Op(),Letter,Momodi,-1) is {Accepted:true,Reward.Gil:220},"sunset reward");
                s=Load();
                var done=s.GetQuestSnapshot(Op());
                Need(done.Active.Count==0 && done.Completed.Contains(Id) && done.Completed.Contains(Letter) &&
                     !s.QuestComplete(Op(),Letter,Momodi,-1).Accepted,"persisted");
                Console.WriteLine($"PASS QB39 {job} four waves, ally, 140 return, 65872 and 66164 paid once, reload");
            }
        }
        finally { foreach(var (k,v) in old) Environment.SetEnvironmentVariable(k,v); }
    }
}
