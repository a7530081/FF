using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

// Synthetic level, 65843 completion and approach. Retry outcomes are injected;
// the winning result must come from the field simulation, not the scene reply.
internal static class CookieFieldCheck
{
    const int Id=65856, Issuer=1001578, Wystan=1002947, Actor=1002955, Site=3817007, Receiver=1001353;
    static void Need(bool ok,string why)
    {
        if(!ok) throw new InvalidDataException("65856 "+why);
    }
    static void Yes(QuestOutcome answer,string why)=>Need(answer.Accepted,why+" "+answer.Reason);

    public static void Run(string root,string tmp,
        Func<RunService,string,QuestBattleInstanceDef,StoryQuestBattle,bool,TownLocation?,Func<string>> stage)
    {
        tmp=Path.GetFullPath(tmp);
        Need(tmp.StartsWith(Path.GetFullPath(Path.Combine(root,"work","e27","suite","results"))+
            Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase) && Path.GetFileName(tmp)=="tmp","suite scratch only");
        var dir=Directory.CreateDirectory(Path.Combine(tmp,"cookie-"+Guid.NewGuid().ToString("N"))).FullName;
        string[] switches=["OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_VARS_SEED","OF_QUEST_TRIAL","OF_QB18_TRIAL",
            "OF_QUEST_ALLOW_HANDOVER","OF_QUEST_TRADE_MULTI","OF_QUEST_BATTLE","OF_DUTY","OF_QB_PROMPT",
            "OF_QB_BIND","OF_QB_WIRE","OF_QUEST_EOBJ"];
        var old=switches.ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
        try
        {
            foreach(var key in switches) Environment.SetEnvironmentVariable(key,key switch
            {
                "OF_QUEST_TRIAL"=>"65856", "OF_QUEST_BATTLE"=>"instance", "OF_QUEST_EOBJ"=>"0",
                "OF_QB_BIND" or "OF_QB_WIRE"=>null, _=>"1"
            });
            var original=Path.Combine(root,"data/original-client/quests/playable.json");
            var battleDir=Path.Combine(root,"data/original-client/quest-battles");
            var bindings=Path.Combine(battleDir,"instance-bindings.json");
            QuestCatalog Trial(string name)=>QuestCatalog.LoadTrial(
                QuestTrial.Resolve(original,root,Path.Combine(dir,name),QuestTrial.FromEnvironment(),Console.WriteLine),original);
            Environment.SetEnvironmentVariable("OF_QB18_TRIAL","0");
            var off=Trial("off");
            Need(!off.Battles.Served(Id) && !QuestBattleInstanceDef.Load(bindings)[Id].Waive,"waiver remains closed");
            Environment.SetEnvironmentVariable("OF_QB18_TRIAL","1");
            var cat=Trial("on");
            Need(QuestCatalog.Load(original).Find(Id)==null && cat.Find(Id) is {IsTrial:true,Level:9} &&
                cat.Battles.Served(Id),"trial only");
            var table=QuestBattleInstanceDef.Load(bindings);
            Need(table[Id] is {QuestBattleId:18,HostTerritoryId:141,TerritoryTypeId:248,PromptSeq:4,BattleSeq:5},"binding");
            using var scenes=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/trial/scenes/65856.json")));
            foreach(var (seq,npc,head) in new[]{(3,Wystan,16),(4,Actor,17),(6,Wystan,27),(255,Receiver,28)})
                Need(scenes.RootElement.GetProperty("interactions").EnumerateArray().Count(x=>
                    x.GetProperty("sequence").GetInt32()==seq && x.GetProperty("actor").GetProperty("id").GetInt32()==npc &&
                    x.GetProperty("headScene").GetInt32()==head)==1,"scene "+head);
            var skills=JobData.LoadManifest(Path.Combine(root,"data/jobs"));
            var items=ItemCatalog.Load(Path.Combine(root,"data/original-client/items/items.json"));
            var starter=StarterData.Load(root);
            int serial=0;
            Operation Op()=>new("cookie-"+ ++serial,"test-owner","test-character");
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
                QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==Id);
                int Count(string key)=>Active().Counters.GetValueOrDefault(key);
                s.CreateCharacter(Op(),job);
                s.GrantCareerExperience(Op(),job,Enumerable.Range(1,8).Sum(RunService.CareerExperienceToNext));
                Need(!s.QuestAccept(Op(),Id,Issuer).Accepted,"missing prerequisite");
                s.QuestGrant(Op(),[65843]);
                Environment.SetEnvironmentVariable("OF_QB18_TRIAL","0");
                Need(!s.QuestAccept(Op(),Id,Issuer).Accepted,"do not strand a player");
                Environment.SetEnvironmentVariable("OF_QB18_TRIAL","1");
                Yes(s.QuestAccept(Op(),Id,Issuer),"accept");
                Need(Active().Seq==1 && Count("UI8BH")==4,"initial cookies");
                Yes(s.QuestTalk(Op(),Id,Wystan),"start deliveries");
                Need(Active().Seq==2 && Count("UI8CL")==4 && Count("UI8AH")==0,"cookie carry");
                int[] order=job switch {"GLA"=>[0,1,2,3],"PGL"=>[3,2,1,0],_=>[2,0,3,1]};
                for(int i=0;i<4;i++)
                {
                    int child=1002948+order[i];
                    Need(!s.QuestHandOver(Op(),Id,Wystan).Accepted && !s.QuestTalk(Op(),Id,Wystan).Accepted,"no early thanks");
                    bool Give(int item=2000239,int count=1,int result=1,int territory=141)
                    {
                        var wire=new QuestHost(s,_=>Op(),_=>{}) {CurrentTerritory=()=>territory};
                        var msg=new JsonObject {["type"]="quest-op",["op"]="hand-over",["questId"]=Id,["npc"]=child,
                            ["seq"]=2,["raw"]=new JsonArray(result,0,0),
                            ["items"]=new JsonArray(new JsonObject {["eventItemId"]=item,["count"]=count})};
                        return (bool?)JsonSerializer.SerializeToNode(wire.Handle(msg))?["accepted"]==true;
                    }
                    Need(!Give(2000212) && !Give(count:2) && !Give(result:0) && !Give(territory:130) &&
                         Count("UI8CL")==4-i && Give(),"confirmed cookie for "+child);
                    if(i==1) s=Load();
                    Need(!s.QuestHandOver(Op(),Id,child).Accepted,"cookie only once");
                    if(i<3) Need(Active().Seq==2 && Count("UI8CL")==3-i && Count("UI8AH")==i+1,"delivery "+i);
                }
                Need(Active().Seq==3 && !s.QuestTalk(Op(),Id,Actor).Accepted,"must thank first");
                Yes(s.QuestTalk(Op(),Id,Wystan),"scene 16");
                s=Load();
                Need(Active().Seq==4 && Count("UI8AL")==0 && !s.QuestTalk(Op(),Id,Actor).Accepted,"scene 17 requires victory");
                var bridge=new QuestHost(s,_=>Op(),_=>{}){CurrentTerritory=()=>141};
                var fake=new JsonObject {["type"]="quest-op",["op"]="battle-result",["questId"]=Id,["questBattleId"]=18,["won"]=true};
                Need((bool?)JsonSerializer.SerializeToNode(bridge.Handle(fake))?["accepted"]==false && Active().Seq==4,"no client win");
                var launch=new TownLocation(141,-228.47,-30.849,117.307,0);
                var spot=new QuestBattleSpot(141,launch.X,launch.Y,launch.Z,0);
                int zone=130;
                var host=new QuestBattleInstanceHost(table,cat,s,_=>Op(),Console.WriteLine,QuestBattleInstanceHost.ParseTokens(""))
                {
                    DutyOn=()=>true,SourceTerritory=()=>zone,WavesOf=qb=>QuestBattleInstanceHost.FileWaves(battleDir,qb),
                    EnterWorld=(_,_,_)=>(null,spot)
                };
                var station=new StationTrial(new(false,StationTrial.BattleInstance),cat,s,_=>Op(),Console.WriteLine){Instance=host};
                Need(!station.BattleCheck(Id,18,Actor,0,Site).Accepted,"wrong zone");
                zone=141;
                Need(!station.BattleEnter(Id,37,Actor,0,Site).Accepted &&
                    !station.BattleEnter(Id,18,1002952,0,Site).Accepted &&
                    !station.BattleEnter(Id,18,Actor,0,Site+1).Accepted &&
                    !station.BattleEnter(Id,18,0,2001851,0).Accepted,"wrong battle, guard, placement or object");
                var q=cat.Find(Id)!;
                var blocked=Active() with { Counters=new(Active().Counters) {["UI8AL"]=1} };
                Need(!host.Check(q,blocked,q.Step(4)!,false,18,Actor,0,Site).Accepted,"ACTOR6 already credited");
                foreach(var (key,bad) in new[]{("OF_QB18_TRIAL","0"),("OF_QB_BIND","strict"),
                    ("OF_QUEST_TRIAL","65843"),("OF_QUEST_TRADE_MULTI","0"),("OF_QUEST_ALLOW_HANDOVER","0"),
                    ("OF_QUEST_VARS","0"),("OF_QUEST_VARS_SEED","off"),("OF_SCENES_NEW","0"),("OF_DUTY","0"),("OF_QB_PROMPT","0"),
                    ("OF_QUEST_BATTLE","prompt"),
                    ("OF_QB_WIRE","seq=early"),("OF_QB_WIRE","noenemies")})
                {
                    var good=Environment.GetEnvironmentVariable(key);
                    Environment.SetEnvironmentVariable(key,bad);
                    Need(!station.BattleCheck(Id,18,Actor,0,Site).Accepted,"unsafe "+key+" "+bad);
                    Environment.SetEnvironmentVariable(key,good);
                }
                Yes(station.BattleCheck(Id,18,Actor,0,Site),"briefing");
                Need(host.TakePendingEnter()==null && Active().Seq==4,"cancel after check");
                foreach(var reason in new[]{"lost","timeout","abandoned"})
                {
                    Yes(station.BattleEnter(Id,18,Actor,0,Site),reason);
                    Need(host.TakePendingEnter()!=null && host.Result(reason)!.Value.Quest.Count==0 &&
                        host.Result("won")==null && host.Return()!=null && Active().Seq==4 && Count("UI8AL")==0,"retry "+reason);
                }
                Func<string>? fight=null;
                host.EnterWorld=(def,story,comp)=>
                {
                    Need(!comp && story.Enemies is [{LevelId:3872242,BNpcBaseId:549,BNpcNameId:30}] && story.Waves.Count==1,"golem");
                    fight=stage(s,job,def,story,comp,launch);
                    return (null,spot);
                };
                Yes(station.BattleEnter(Id,18,Actor,0,Site),"enter");
                Need(host.TakePendingEnter()!=null && Active().Seq==4 && fight!=null,"entry alone grants nothing");
                var result=fight!();
                var credit=host.Result(result)!.Value;
                var back=JsonSerializer.SerializeToElement(host.Return());
                Need(back.GetProperty("returnTerritory").GetInt32()==141 && host.Return()==null && host.Result(result)==null,"return once");
                Need(result=="won" && credit.Quest.Single() is {Accepted:true,Entry.Seq:6} && Active().Seq==6,"battle "+job+" "+result);
                s=Load();
                Need(!s.QuestComplete(Op(),Id,Receiver,-1).Accepted && !s.QuestTalk(Op(),Id,Actor).Accepted,"report to Wystan first");
                Yes(s.QuestTalk(Op(),Id,Wystan),"scene 27");
                Need(Active().Seq==255 && !s.QuestComplete(Op(),Id,Wystan,-1).Accepted,"receiver required");
                var paid=s.QuestComplete(Op(),Id,Receiver,-1);
                Need(paid.Accepted && paid.Reward is {Gil:179,Exp:>0} && paid.Reward.Items.Contains(new QuestRewardItemDef(4551,5)),"reward");
                s=Load();
                Need(s.GetQuestSnapshot(Op()).Completed.Contains(Id) && !s.QuestComplete(Op(),Id,Receiver,-1).Accepted,"paid once");
                Console.WriteLine($"PASS QB18 {job} four deliveries, retry, field victory, 141 return, 179 gil and 5 potions, reload");
            }
        }
        finally { foreach(var (k,v) in old) Environment.SetEnvironmentVariable(k,v); }
    }
}
