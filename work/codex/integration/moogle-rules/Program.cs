using Reimagined.Runs;
using Reimagined.OriginalFront;
using System.Numerics;
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;

try
{
    var root=Directory.GetCurrentDirectory();
    var dir=Directory.CreateDirectory(Path.Combine(AppContext.BaseDirectory,"synthetic-"+Guid.NewGuid().ToString("N"))).FullName;
    int n=0,count=0;
    void Need(bool test,string what){if(!test)throw new InvalidDataException(what);count++;}
    const int q=66726;
    foreach(var key in new[]{"OF_DAWN","OF_CHASE","OF_SCENES_NEW","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_VARS",
        "OF_QUEST_RANGE","OF_QUEST_RANGE_FALLBACK","OF_QUEST_EVENT_ENEMIES","OF_MOOGLE_ESCORT","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN"})
        Environment.SetEnvironmentVariable(key,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","69410,66726");
    Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
    Environment.SetEnvironmentVariable("OF_QUEST_VARS_SEED",null);
    Environment.SetEnvironmentVariable("OF_QUEST_VARS_ADVANCE",null);
    var original=Path.Combine(root,"data/original-client/quests/playable.json");
    var selected=QuestTrial.Resolve(original,root,dir,[69410,q],Console.WriteLine);
    Need(selected!=original,"trial not selected");
    var trial=QuestCatalog.LoadTrial(selected,original);
    Need(trial.Find(69410) is {IsTrial:true} && trial.Find(q) is {IsTrial:true},"missing trial or dependencies");
    var rules=new QuestRules(trial);
    var quest=trial.Find(q)!;
    // The field host cannot report 66 as supported, even though it is retained in the trial metadata.
    Need(QuestRules.MoogleEnabled,"switch");
    Need(!trial.ServedFor(quest,"instance-duty") && !trial.Reachable(q),"duty not served");
    var log=new ClientQuestLog {Completed=[66725]};
    Need(rules.AcceptBlock(log,quest,"GLA",50,1)==null,"shape "+rules.AcceptBlock(log,quest,"GLA",50,1));
    Need(rules.AcceptBlock(log,quest,"BLU",50,36)=="class","limited");
    Need(rules.AcceptBlock(log,quest,"GLA",49,1)=="level","level");
    foreach(var key in new[]{"OF_DAWN","OF_MOOGLE_ESCORT","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_CHASE",
        "OF_QUEST_TRIAL","OF_QUEST_RANGE","OF_QUEST_EVENT_ENEMIES","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_VARS","OF_SCENES_NEW"})
    {
        string? old=Environment.GetEnvironmentVariable(key);
        Environment.SetEnvironmentVariable(key,"0");
        Need(!QuestRules.MoogleEnabled && rules.AcceptBlock(log,quest,"GLA",50,1)!=null,"disabled "+key);
        Environment.SetEnvironmentVariable(key,old);
    }
    var job=JobData.LoadManifest(Path.Combine(root,"data/jobs"));
    var items=ItemCatalog.Load(Path.Combine(root,"data/original-client/items/items.json"));
    var starter=StarterData.Load(root);
    var state=Path.Combine(dir,"new-character.json");
    Operation Op(string why="q")=>new("probe-"+why+"-"+ ++n,"test","actor");
    var ranges=QuestRangeTable.Load(root);
    RunService Open(QuestCatalog? catalog=null)
    {
        var svc=new RunService(job,state,saveMode:SaveMode.Deferred);
        svc.AttachItems(items,starter);
        svc.AttachQuests(catalog??trial);
        svc.AttachQuestRange(ranges);
        return svc;
    }
    int zone=133,serial=0,ended=0;
    Vector3? feet=null,guard=null;
    Vector3 start=new(-542.9019f,11.4248f,62.269f),end=new(-318.6156f,12.2549f,-35.033f);
    string? actor=null;
    bool alive=true,arrival=false,spawn=true;
    QuestHost Host(RunService svc)
    {
        var h=new QuestHost(svc,why=>Op(why),_=>{})
        {
            CurrentTerritory=()=>zone,FieldPosition=()=>zone==133?null:feet
        };
        typeof(QuestHost).GetProperty("TownPosition",BindingFlags.NonPublic|BindingFlags.Instance)!
            .SetValue(h,(Func<Vector3?>)(()=>feet));
        Need(!h.MoogleEscortReady,"field absent");
        h.AttachMoogleEscort(id=>{
            if(!spawn||id!="actor"||actor!=null)return null;
            alive=true;arrival=false;guard=start;
            return actor="guard-"+ ++serial;
        },(id,a)=>id=="actor" && a==actor?(alive,arrival,guard):(false,false,null),(id,a)=>{
            if(id=="actor" && actor!=null && (actor==a||a==null)){actor=null;ended++;}
        });
        return h;
    }
    var s=Open();
    s.AttachQuestRange(null);
    Need(!s.MoogleRouteReady,"range table missing");
    s.AttachQuestRange(ranges);
    var host=Host(s);
    Need(host.MoogleEscortReady,"runtime ready");
    s.CreateCharacter(Op(),"GLA");
    s.GrantCareerExperience(Op(),"GLA",Enumerable.Range(1,49).Sum(RunService.CareerExperienceToNext));
    var visits=new Dictionary<int,(int z,int npc,int obj,int row,int scene,string action,Vector3 at)>
    {
        [0]=(133,1000692,0,1170796,0,"accept",new(-258.8083f,-5.7735f,-27.2374f)),
        [1]=(133,1008275,0,4491746,2,"talk",new(180.0334f,-2.2673f,-245.4838f)),
        [2]=(152,0,0,4500856,3,"range",new(-544.0504f,12.72082f,63.53429f)),
        [3]=(152,1008276,0,4491855,8,"talk",start),
        [4]=(152,0,2003347,4550125,0,"interact",end),
        [44]=(152,1008276,0,4491855,17,"escort-retry",start),
        [5]=(152,1008277,0,4491865,20,"talk",new(-317.6576f,12.2303f,-37.3028f)),
        [6]=(152,0,2003046,4516242,25,"interact",new(-318.6237f,12.2529f,-35.05f))
    };
    JsonObject Make(int i)
    {
        var p=visits[i]; zone=p.z;feet=p.at;
        var o=new JsonObject {["type"]="quest-op",["questId"]=q,["npc"]=p.npc,["instance"]=p.row,
            ["eobj"]=p.obj,["seq"]=i==44?4:i,["op"]=p.action,["scene"]=p.scene,["choice"]=-1,["result"]=1};
        if(i==2){o["listener"]=5000000;o["levelRow"]=4500856;}
        return o;
    }
    JsonObject Check(JsonObject command,bool ok,string? reason=null)
    {
        var o=JsonSerializer.SerializeToNode(host.Handle(command))!.AsObject();
        Need((bool?)o["accepted"]==ok && (reason==null || (string?)o["reason"]==reason),
            "expected "+ok+" "+reason+" on "+command.ToJsonString()+" got "+o.ToJsonString());
        Need((string?)o["op"]==(string?)command["op"] && (o["entry"]!=null)==ok &&
            (bool?)o["cleared"]==false && (bool?)o["completeFlag"]==false && o["reward"]==null &&
            o["updated"] is JsonArray {Count:0},"unexpected response shape for "+command["op"]);
        return o;
    }
    void Bad(JsonObject m,string key,JsonNode? value)
    {
        var changed=m.DeepClone().AsObject();changed[key]=value;Check(changed,false);
    }
    void EnsureState(int seq)=>Need(s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==q).Seq==seq,"stage "+seq);
    void Edges(int i)
    {
        var m=Make(i);var savedZone=zone;var savedFeet=feet;
        zone=999; Check(m,false);zone=savedZone;
        feet=savedFeet+new Vector3(0,7,0); Check(m,false);feet=null;Check(m,false);feet=savedFeet;
        foreach(string k in new[]{"seq","scene","instance","npc","eobj","result"}) {Bad(m,k,-42);Bad(m,k,null);}
        Bad(m,"territory",999);Bad(m,"cancelled",true);Bad(m,"choice",1);
        Bad(m,"arrived",true); Bad(m,"alive",true);Bad(m,"won",true);Bad(m,"op","complete");
        if(i==2){Bad(m,"listener",0); Bad(m,"levelRow",4500863);}
        if(i is 4 or 6){Bad(m,"eobj",2003057);Bad(m,"instance",4517325);}
        if(i!=0) EnsureState(i==44?4:i);
    }
    void Advance(int i)
    {
        var m=Make(i);
        var o=Check(m,true);
        int next=i==44?4:i+1;
        Need((int?)o["entry"]?["seq"]==next,"entry "+i);
        Check(m,false);EnsureState(next);
    }
    Check(Make(0),false,"prerequisite");
    s.QuestGrant(Op(),[66725]);
    foreach(var i in new[]{0,1,2}) {Edges(i);Advance(i);}
    // A failed spawn must keep the conversation retryable without giving an escort.
    Edges(3);spawn=false;Check(Make(3),false,"escort-unavailable");EnsureState(3);spawn=true;
    Need(!s.QuestTalk(Op(),q,1008276).Accepted,"direct bypass talk");
    Advance(3);Need(actor=="guard-1","first actor");
    var first=actor;
    Edges(44);
    Check(Make(44),false,"escort-active");
    Need(!s.QuestInteract(Op(),q,2003347,4550125).Accepted,"no generic click");
    Need(!s.QuestRange(Op(),q,4500863,152,end).Accepted,"warning range");
    Need(!s.QuestEventEnemyKill(Op(),q,4515258,2358).Accepted,"guard is not a kill");
    Edges(4);
    Check(Make(4),false,"escort-waiting");EnsureState(4);
    alive=false; host.ObserveMoogleEscort();Check(Make(4),false,"escort-lost");
    Need(actor==null && ended==1,"death reset");
    Advance(44);Need(first!=actor,"generation");
    host.ResetMoogleEscort();
    Check(Make(4),false,"escort-lost");Need(ended==2,"disconnect");
    Advance(44);zone=133;host.ObserveMoogleEscort();Check(Make(4),false,"escort-lost");
    Advance(44);s.Dispose();actor=null;s=Open();host=Host(s);
    Check(Make(4),false,"escort-lost");EnsureState(4);
    var replay=new MoogleEscort();
    var station=new RunService.FieldStation("test","actor",q,99,4,152);
    var retry=new RunService.MoogleSite("escort-retry",4,17,152,1008276,0,4491855,start);
    var contact=new RunService.MoogleSite("interact",4,0,152,0,2003347,4550125,end);
    foreach(var other in new[]{station with {Owner="other"},station with {Character="other"},
        station with {Territory=133},station with {Attempt=0},station with {Stage=3}})
        Need(!s.BindEscort(Op(),replay,other,retry,"wrong-session",start,out _).Accepted,"wrong field session");
    Need(!s.BindEscort(Op(),replay,station,retry,"wrong-origin",end,out _).Accepted,"guard started at end");
    // Even a real attempt cannot consume a pair of booleans in this catalog.
    Need(s.BindEscort(Op(),replay,station,retry,"control",start,out var real).Accepted && real!=null,"control bind");
    Need(!s.EscortContact(Op(),replay,real!,true,true,2003347,4550125).Accepted,"same-attempt boolean bypass");
    Need(!s.EscortContact(Op(),replay,real!,contact,end).Accepted,"no previous observation");
    Need(!s.ObserveMoogleArrival(Op(),replay,real! with {Actor="alias"},end),"wrong actor");
    Need(!s.ObserveMoogleArrival(Op(),replay,real!,start),"outside destination");
    Need(s.ObserveMoogleArrival(Op(),replay,real!,end),"control field observation");
    Need(!s.EscortContact(Op(),replay,real!,contact,start).Accepted,"stale position");
    Need(!s.EscortContact(Op(),replay,real!,true,true,2003347,4550125).Accepted,"booleans after observation");
    s.Dispose();s=Open();host=Host(s);
    Need(!s.EscortContact(Op(),replay,real!,contact,end).Accepted,"observed attempt invalid after reload");
    EnsureState(4);
    Advance(44);
    // The offline harness is intentionally kept separate from the playable trial.
    Need(s.BindEscort(Op(),replay,station,1008276,4491855,4515258,"guard-bogus")==null,"offline bind blocked");
    var spoof=new MoogleEscort.Attempt(station,Guid.NewGuid(),"forged");
    Need(!s.EscortContact(Op(),replay,spoof,true,true,2003347,4550125).Accepted,"boolean blocked");
    Need(!s.ObserveMoogleArrival(Op(),replay,spoof,end),"spoofed observation");
    Check(Make(4),false,"escort-waiting");
    // Arrived flag while physically at the start, then a real position without
    // a tick, and finally leaving the goal between observation and contact.
    arrival=true;
    host.ObserveMoogleEscort();Check(Make(4),false,"escort-waiting");
    guard=end;
    Check(Make(4),false,"escort-waiting");
    host.ObserveMoogleEscort();
    guard=start;Check(Make(4),false,"escort-waiting");
    arrival=false;guard=end;Check(Make(4),false,"escort-waiting");
    arrival=true;Check(Make(4),false,"escort-waiting");host.ObserveMoogleEscort();
    Advance(4);Need(actor==null,"released after contact");
    Edges(5);Advance(5);Edges(6);Advance(6);
    Need(!s.QuestDutyCleared(Op(),66).Accepted && !s.QuestComplete(Op(),q,1007862,-1).Accepted,"blocked duty/claim");
    var duty=JsonNode.Parse(File.ReadAllBytes(root+"/data/original-client/duties/cfc-66.json"))!["duty"]!;
    var def=new DutyDef(66,"offline",1067,8,(int)duty["levelRequired"]!,(int)duty["levelSync"]!,
        (int)duty["timeLimitMin"]!,66726,[],[],null,null,0){InstanceContentRow=20011};
    var d=new DutySession(def,72,DutyParty.Plan(8,"damage")!,(0,0,0,0,0));
    Need(!s.RegisterOfflineTrial(Op(),d),"trial registration blocked");
    Need(d.Enter(1)==null && !d.DirectorCleared(72,1067,20011),"no unregistered director clear");
    var results=new DutyQuestResults(Path.Combine(root,"data/original-client/duties/result-contracts"));
    Need(!s.ClearOfflineTrial(Op(),d,results,1067,72).Accepted && !s.ReturnOffline66(Op(),results,72,152).Accepted,"offline claims blocked");
    Check(new JsonObject{["type"]="quest-op",["op"]="duty-cleared",["cfcId"]=66},false);
    s.QuestGrant(Op(),[66726]); EnsureState(7);
    Environment.SetEnvironmentVariable("OF_MOOGLE_ESCORT","0");
    Need(!host.MoogleEscortReady,"feature disabled");
    Check(Make(6),false,"moogle-unavailable");
    s.QuestGrant(Op(),[66726]);EnsureState(7);
    Environment.SetEnvironmentVariable("OF_MOOGLE_ESCORT","1");
    s.Dispose();s=Open();host=Host(s);EnsureState(7);
    Need(!s.GetQuestSnapshot(Op()).Completed.Contains(q),"no false credit");
    s.Dispose();
    Console.WriteLine($"PASS {count} checks. Isolated QuestHost + RunService, simulated field callbacks. Ended at step 7.");
}
catch(Exception ex)
{
    Console.Error.WriteLine(ex);
    Environment.ExitCode=1;
}
