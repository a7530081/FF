// In-process service acceptance from one fresh 66711 fixture or Finale's same-run handoff.
using System.Numerics;
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

public static partial class DawnProbe
{
    static readonly string Root=Directory.GetCurrentDirectory();
    static readonly string Output=Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../.."));
    static readonly TextWriter Status=Console.Out;
    static readonly int[] Route=[69410,69411,69412,69413,66725];
    static readonly string[] Switches=["DAWN","CHASE","QUEST_EVENT_ENEMIES","QUEST_VARS","SCENES_NEW","QUEST_RANGE",
        "QUEST_RANGE_FALLBACK","QUEST_VARS_SEED","QUEST_REPORT_TRADE","QUEST_ALLOW_HANDOVER"];
    static readonly List<object> Proof=[];
    static string State="", actor="", gear="";
    static int count;
    static long index;
    static Bridge host=null!;
    static RunService runs=null!;
    static FieldWorlds fields=null!;
    static QuestCatalog quests=null!;
    static bool strict, reverse;
    static T Get<T>(object instance,string key)=>(T)(instance.GetType().GetField(key, BindingFlags.Instance|BindingFlags.NonPublic)
        ?.GetValue(instance)??throw new InvalidDataException(key));
    static void Must(bool ok,string why) { count++; if(!ok)throw new InvalidDataException(why); }
    static int Zone=>Get<int>(host,"territory");
    static int Step(int q)=>Read().ClientQuests?.Active.GetValueOrDefault(q)?.Seq??-1;
    static Career Read()=>runs.GetCharacter(Bridge.Owner,actor).Career;
    static Operation Op()=>new($"dawn-fixture-{++index}",Bridge.Owner,actor);
    static string Assets(string name)=>Path.Combine(Root,"data/original-client",name);
    static JsonObject[] Drain()=>host.Drain().Select(x=>JsonNode.Parse(x)!.AsObject()).ToArray();
    static JsonObject[] Act(JsonObject action) { host.Handle(action); return Drain(); }
    static void Ready()=>Act(new JsonObject {["type"]="ready"});
    static bool Ok(JsonObject answer)=>(bool?)answer["accepted"]==true;
    static void Drive(bool value)
    {
        Act(new JsonObject {["type"]="command",["name"]=value ? "auto on" : "auto off"});
        Must(host.Auto==value,"auto combat");
    }
    static bool GuidName(string name,string prefix)=>name.StartsWith(prefix,StringComparison.Ordinal) &&
        Guid.TryParseExact(name[prefix.Length..],"N",out _);
    static void CheckOutput(bool linked)
    {
        var dir=new DirectoryInfo(Output);
        Must(GuidName(dir.Name,linked?"finale-live-host-":"dawn-live-host-") &&
            dir.Parent?.FullName==Path.GetFullPath(Path.Combine(Root,"work/e27/suite/results")),"unexpected result root");
        for(var p=dir;p!=null;p=p.Parent)
            Must(!p.Attributes.HasFlag(FileAttributes.ReparsePoint),"unexpected linked result path");
    }
    static int Main(string[] args)
    {
        try
        {
            CheckOutput(false);
            if (args is ["--stage",var stage,..]) { VerifyLoadedPackage(stage); args=args[2..]; }
            bool baseline=args is ["--historical-baseline",..];
            if(baseline || args is ["--strict",..]) args=args[1..];
            if (args is ["--reverse",..]) { reverse=true; args=args[1..]; }
            Must(args is ["--profile","manual" or "uldah-dawn" or "limsa-dawn" or "gridania-dawn"],"invalid arguments");
            profile=args[1];
            // The baseline is only for reproducing the earlier package's missing checks.
            Must(!baseline || profile=="manual" && release=="v2-6b12dbec55250cb5","baseline expects the historical build");
            strict=!baseline;
            State=Path.Combine(Output,"of-selftest-"+Guid.NewGuid().ToString("N"));
            Must(!Directory.Exists(State), "existing state");
            Directory.CreateDirectory(State);
            using var log=new StreamWriter(File.Open(Path.Combine(Output,profile+".log"),FileMode.CreateNew,FileAccess.Write,FileShare.Read)){AutoFlush=true};
            Console.SetOut(log);
            try
            {
                foreach (var k in Environment.GetEnvironmentVariables().Keys.OfType<string>()
                    .Where(n=>n.StartsWith("OF_",StringComparison.OrdinalIgnoreCase)).ToArray()) Environment.SetEnvironmentVariable(k,null);
                if (profile=="manual")
                {
                    foreach(var key in Switches) Environment.SetEnvironmentVariable("OF_"+key,"1");
                    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","69410");
                }
                else ConfigureProfile();
                var options=new Reimagined.OriginalFront.Args(Root, State, 0, 212, true, 0, true,
                    "DawnCheck", false, TestCareerLevel:50, ClientTimed:false, NativeMove:false){ExplicitTerritory=true};
                Bridge? current=null;
                Bridge Start(Reimagined.OriginalFront.Args settings)
                {
                    current=new Bridge(settings) {
                        QuestTrialIds=QuestTrial.FromEnvironment(),StationSwitches=StationTrial.FromEnvironment()
                    };
                    current.Load();
                    return current;
                }
                Bridge Reconnect(Bridge previous)
                {
                    Must(ReferenceEquals(current,previous),"unexpected reconnect owner");
                    var next=options with {Territory=Zone,TestCareerLevel=0,AutoEngage=false};
                    previous.Dispose();
                    current=null;
                    var fresh=Start(next);
                    foreach(var action in new[]{"hello","ready"}) fresh.Handle(new JsonObject {["type"]=action});
                    fresh.Drain();
                    return fresh;
                }
                object result;
                try { result=Run(Start(options),false,strict?Reconnect:null); }
                finally { current?.Dispose(); }
                using var output=File.Open(Path.Combine(Output,$"result-{profile}.json"),FileMode.CreateNew);
                JsonSerializer.Serialize(output,result,new JsonSerializerOptions{WriteIndented=true});
                output.WriteByte((byte)'\n');
                Status.WriteLine($"{(strict?"PASS":"HISTORICAL ONLY")} {count} service checks {profile} on one THM from 66711 through 66725");
                return 0;
            }
            finally { Console.SetOut(Status); }
        }
        catch(Exception e){ Console.Error.WriteLine(e); return 1; }
    }
    public static object Continue(Bridge instance,string fixture,Func<Bridge,Bridge>? reconnect=null)
    {
        CheckOutput(true);
        State=Path.GetFullPath(fixture);
        strict=true;
        release="linked";
        profile=Environment.GetEnvironmentVariable("OF_ARR_PROFILE")??"linked";
        return Run(instance,true,reconnect);
    }
    static void Bind(Bridge instance)
    {
        host=instance;
        runs=Get<RunService>(host,"runs");
        fields=Get<FieldWorlds>(host,"fields");
        quests=Get<QuestCatalog>(host,"quests");
    }
    static object Run(Bridge instance,bool linked,Func<Bridge,Bridge>? reconnect)
    {
        var options=Get<Reimagined.OriginalFront.Args>(instance,"a");
        Must(host is null && options.SelfTest && options.Port==0 && Path.GetFullPath(options.StateDir)==State &&
            Path.GetDirectoryName(State)==Output && GuidName(Path.GetFileName(State),"of-selftest-") &&
            !new DirectoryInfo(State).Attributes.HasFlag(FileAttributes.ReparsePoint),"unexpected fixture");
        Bind(instance);
        if(!linked){Act(new JsonObject{["type"]="hello"});Ready();}
        actor=instance.CharacterId;
        Must(Environment.GetEnvironmentVariable("OF_DAWN")=="1" && RunService.ChaseEnabled && Zone==212 && !instance.InDuty && quests.Find(69410)?.IsTrial==true &&
            Route.All(q=>quests.Find(q)!=null),"missing route or wrong start");
        Drive(false);
        var initial=Read();
        Must((initial.ClientQuests?.Active.Count??0)==0 && !Route.Any(q=>
            initial.ClientQuests?.Completed.Contains(q)==true || initial.RewardedQuestIds.Contains(q)),"already attempted");
        var prior=initial.RewardedQuestIds.ToArray();
        if(linked)
        {
            Must(initial.ClientQuests!.Completed.Contains(66711) && prior.Contains(66711),"missing 66711 handoff");
            gear=Equipped();
        }
        else
        {
            Must((initial.ClientQuests?.Completed.Count??0)==0 && prior.Length==0, "not fresh");
            Outfit();
            var offer=new Site(212,1006693,4497337,0);
            Stand(offer);
            Deny("missing prerequisite","accept",69410,0,offer);
            runs.QuestGrant(Op(),[66711]);
            Must(Read().ClientQuests!.Completed.SequenceEqual([66711]) && Read().RewardedQuestIds.Count==0,
                "66711 marker should not grant payment");
        }
        Chase();
        Later(reconnect);
        var last=Read();
        Must(last.ClientQuests!.Active.Count==0 && Route.All(q=>last.ClientQuests.Completed.Contains(q)) &&
            last.RewardedQuestIds.Order().SequenceEqual(prior.Concat(Route).Order()),"final ledger");
        return new {characterId=actor,finalQuest=66725,checks=count,milestones=Proof,profile,release,modules=Modules(),applied,
            linked,strict,reverse,tradeReconnect=reconnect!=null,completionSeed=linked ? Array.Empty<int>() : new[]{66711},startingKit=linked?"retained":"fixture",
            syntheticScenes=true,syntheticPositioning=true,liveClient=false};
    }
}
