using System.Numerics;
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

public static partial class CrownProbe
{
    const int Quest=66726, Cfc=66, Arena=1067;
    static readonly string Root=Directory.GetCurrentDirectory();
    static readonly string Output=Path.GetFullPath(Path.Combine(AppContext.BaseDirectory,"../../.."));
    static readonly TextWriter Status=Console.Out;
    static readonly List<object> Proof=[];
    static Bridge host=null!;
    static RunService runs=null!;
    static DutyHost duty=null!;
    static FieldWorlds fields=null!;
    static string actor="", state="";
    static int count;
    static long serial;
    static int Zone=>Get<int>(host,"territory");
    static Career Read()=>runs.GetCharacter(Bridge.Owner,actor).Career;
    static Operation Op()=>new($"crown-probe-{++serial}",Bridge.Owner,actor);
    static int Step=>Read().ClientQuests?.Active.GetValueOrDefault(Quest)?.Seq??-1;
    static T Get<T>(object source,string key)=>(T)(source.GetType().GetField(key,
        BindingFlags.NonPublic|BindingFlags.Instance)?.GetValue(source)??throw new InvalidDataException(key));
    static void Must(bool ok,string why){count++;if(!ok)throw new InvalidDataException(why);}
    static void Record(object data){Proof.Add(data);Status.WriteLine(JsonSerializer.Serialize(data));}
    static JsonObject[] Act(JsonObject input)
    {
        host.Handle(input);
        return host.Drain().Select(x=>JsonNode.Parse(x)!.AsObject()).ToArray();
    }
    static void Ready()=>Act(new JsonObject{["type"]="ready"});
    static void Position(Vector3 p)=>Act(new JsonObject {["type"]="pos",["x"]=(double)p.X,["y"]=(double)p.Y,
        ["z"]=(double)p.Z,["rot"]=0.0});
    static int Main(string[] args)
    {
        try
        {
            var dir=new DirectoryInfo(Output);
            const string prefix="crown-host-";
            string parent=Path.GetRelativePath(Root,dir.Parent!.FullName).Replace('\\','/');
            Must(parent is ("work/codex/cache/duty27-test66" or "work/e27/suite/results") &&
                dir.Name.StartsWith(prefix,StringComparison.Ordinal) && Guid.TryParseExact(dir.Name[prefix.Length..],"N",out _),
                "unexpected results path");
            for(var p=dir;p!=null;p=p.Parent)Must(!p.Attributes.HasFlag(FileAttributes.ReparsePoint),"linked output");
            foreach(var key in Environment.GetEnvironmentVariables().Keys.OfType<string>()
                .Where(n=>n.StartsWith("OF_",StringComparison.OrdinalIgnoreCase)).ToArray()) Environment.SetEnvironmentVariable(key,null);
            if(args is ["--stage",var stage,..]){VerifyLoadedPackage(stage);args=args[2..];}
            bool seedOnly=args is ["--check-seed",..];
            if(seedOnly)args=args[1..];
            Must(args is ["--profile","uldah-crown" or "gridania-crown" or "limsa-crown"],"select city");
            profile=args[1];
            ConfigureProfile(seedOnly);
            state=Path.Combine(Output,"of-selftest-"+Guid.NewGuid().ToString("N"));
            Must(!Directory.Exists(state) && !Directory.CreateDirectory(state).Attributes.HasFlag(FileAttributes.ReparsePoint),"fresh fixture");
            using var log=new StreamWriter(File.Open(Path.Combine(Output,profile+".log"),FileMode.CreateNew,FileAccess.Write,FileShare.Read)){AutoFlush=true};
            Console.SetOut(log);
            try
            {
                using(var instance=CrownFixture.Open(Root,state))
                {
                    host=instance;
                    actor=host.CharacterId;
                    runs=Get<RunService>(host,"runs");
                    fields=Get<FieldWorlds>(host,"fields");
                    duty=Get<DutyHost>(host,"dutyHost");
                    var before=Read();
                    var inv=runs.GetInventorySnapshot(Op());
                    Must(Zone==152 && !host.InDuty && !host.InDutyWorld && duty.Active==null &&
                        !duty.Cleared.Contains(Cfc) && inv is {Job:"THM",Level:50,ItemLevel:115} &&
                        before.RewardedQuestIds.Count==0 && before.ClientQuests is {} logState &&
                        logState.Completed.SequenceEqual([66725]) && logState.Active.Count==1 &&
                        logState.Active[Quest] is {Seq:7,MoogleRoute:true,PendingDutyReturn:null},"unexpected starting state");
                    var sync=Act(new JsonObject{["type"]="quest-sync"}).Last(x=>(string?)x["type"]=="quest-state");
                    Must((int?)sync["active"]!.AsArray().Single(x=>(int?)x?["quest"]==Quest)!["seq"]==7,"seq 7 not loaded");
                    Record(new{start=Step,zone=Zone,inv.Job,inv.Level,inv.ItemLevel,initialCompleted=new[]{66725},cleared=false,paid=false});
                    if(!seedOnly)Complete();
                    runs.Flush();
                }
                if(!seedOnly)VerifyClosed();
                string kind=seedOnly?"initial":"result";
                using var file=File.Open(Path.Combine(Output,$"{kind}-{profile}.json"),FileMode.CreateNew);
                JsonSerializer.Serialize(file,new {profile,release,applied,modules=Modules(),checks=count,characterId=actor,
                    fixture=Path.GetFileName(state),initialSeq=7,seedOnly,simulatedInput=true,positionAssist=true,
                    liveClient=false,quest=Quest,cfc=Cfc,milestones=Proof},new JsonSerializerOptions{WriteIndented=true});
                file.WriteByte((byte)'\n');
                Status.WriteLine($"PASS {profile} {kind}, {count} checks");
                return 0;
            }
            catch(Exception ex){Console.WriteLine(ex);throw;}
            finally{Console.SetOut(Status);}
        }
        catch(Exception ex){Console.Error.WriteLine(ex);return 1;}
    }
}
