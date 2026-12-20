// In-process integration test. The only precondition grant is 66725 on a fresh synthetic role.
using System.Numerics;
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

public static partial class MoogleProbe
{
    const int Id=66726;
    static readonly string Root=Directory.GetCurrentDirectory();
    static readonly string Output=Path.GetFullPath(Path.Combine(AppContext.BaseDirectory,"../../.."));
    static readonly TextWriter Status=Console.Out;
    static readonly List<object> Proof=[];
    static Bridge host=null!;
    static RunService runs=null!;
    static FieldWorlds fields=null!;
    static QuestHost receiver=null!;
    static string actor="", state="", gear="";
    static int count;
    static long next;
    static int Zone=>Get<int>(host,"territory");
    static int Step=>Read().ClientQuests?.Active.GetValueOrDefault(Id)?.Seq??-1;
    static Operation Op()=>new($"escort-{++next}",Bridge.Owner,actor);
    static Career Read()=>runs.GetCharacter(Bridge.Owner,actor).Career;
    static T Get<T>(object instance,string key)=>(T)(instance.GetType().GetField(key,
        BindingFlags.NonPublic|BindingFlags.Instance)?.GetValue(instance)??throw new InvalidDataException(key));
    static void Must(bool ok,string why){count++;if(!ok)throw new InvalidDataException(why);}
    static void Record(object data){Proof.Add(data);Status.WriteLine(JsonSerializer.Serialize(data));}
    static int spawns,moves,despawns;
    static string? shown;
    static List<string> Drain()
    {
        var messages=host.Drain();
        foreach(string line in messages)
        {
            if(!line.Contains("escort-",StringComparison.Ordinal))continue;
            var packet=JsonNode.Parse(line)!.AsObject();
            var type=(string?)packet["type"];
            if(type=="party")throw new InvalidDataException("escort added to party");
            if((string?)packet["id"] is not {} id || !id.StartsWith("escort-",StringComparison.Ordinal))continue;
            if(type=="spawn")
            {
                Must((string?)packet["kind"]=="escort" && (int?)packet["quest"]==Id &&
                    (int?)packet["placement"]==4515258 && (int?)packet["bnpcBase"]==2482 &&
                    (int?)packet["bnpcName"]==2358 && (int?)packet["hp"]>0,"bad escort projection");
                shown=id;
                ++spawns;
            }
            if(type=="move" && id==shown)++moves;
            if(type=="despawn" && id==shown)++despawns;
        }
        return messages;
    }
    static JsonObject[] Act(JsonObject input)
    {
        host.Handle(input);
        return Drain().Select(x=>JsonNode.Parse(x)!.AsObject()).ToArray();
    }
    static void Position(Vector3 p)=>Act(new JsonObject {["type"]="pos",["x"]=(double)p.X,["y"]=(double)p.Y,
        ["z"]=(double)p.Z,["rot"]=0.0});
    static string Ledger(Career c)=>JsonSerializer.Serialize(new {c.CharacterId,c.Gil,c.Progress,
        c.RewardedQuestIds,c.ClientInventory,c.ClientMail,c.ClientQuests!.Completed});
    static int Main(string[] args)
    {
        try
        {
            var dir=new DirectoryInfo(Output);
            const string prefix="moogle-host-";
            Must(dir.Parent?.FullName==Path.GetFullPath(Path.Combine(Root,"work/e27/suite/results")) &&
                 dir.Name.StartsWith(prefix,StringComparison.Ordinal) && Guid.TryParseExact(dir.Name[prefix.Length..],"N",out _),
                 "unexpected result root");
            for(var p=dir;p!=null;p=p.Parent) Must(!p.Attributes.HasFlag(FileAttributes.ReparsePoint),"linked output");
            foreach(var key in Environment.GetEnvironmentVariables().Keys.OfType<string>()
                .Where(n=>n.StartsWith("OF_",StringComparison.OrdinalIgnoreCase)).ToArray()) Environment.SetEnvironmentVariable(key,null);
            if(args is ["--stage",var stage,..]){ VerifyLoadedPackage(stage);args=args[2..]; }
            var preview=args is ["--dawn-overlay",..];
            if(preview)args=args[1..];
            Must(args is ["--profile","uldah-escort" or "gridania-escort" or "limsa-escort"],"select a city");
            profile=args[1];
            ConfigureProfile(preview);
            state=Path.Combine(Output,"of-selftest-"+Guid.NewGuid().ToString("N"));
            Must(!Directory.Exists(state) && !Directory.CreateDirectory(state).Attributes.HasFlag(FileAttributes.ReparsePoint),"fresh fixture");
            using var log=new StreamWriter(File.Open(Path.Combine(Output,profile+".log"),FileMode.CreateNew,FileAccess.Write,FileShare.Read)){AutoFlush=true};
            Console.SetOut(log);
            try
            {
                Test();
                using var file=File.Open(Path.Combine(Output,$"result-{profile}.json"),FileMode.CreateNew);
                JsonSerializer.Serialize(file,new {profile,release,applied,modules=Modules(),checks=count,characterId=actor,
                    fixture=Path.GetFileName(state),level=50,job="THM",ilvl=115,initialCompleted=new[]{66725},
                    simulatedSceneInput=true,initialPlacementAssist=true,fieldWalk=true,liveClient=false,
                    quest=Id,finalSeq=7,duty=66,registered=false,awarded=false,milestones=Proof},new JsonSerializerOptions{WriteIndented=true});
                file.WriteByte((byte)'\n');
                Status.WriteLine($"PASS {profile} {count} checks, 66726 stopped at 7, CFC 66 refused, no award");
                return 0;
            }
            catch(Exception ex) { Console.WriteLine(ex); throw; }
            finally {Console.SetOut(Status);}
        }
        catch(Exception ex){Console.Error.WriteLine(ex);return 1;}
    }
    static void Test()
    {
        var options=new Reimagined.OriginalFront.Args(Root,state,0,133,false,0,true,"EscortCheck",false,
            TestCareerLevel:50,ClientTimed:true,NativeMove:false){ExplicitTerritory=true};
        string ledger;
        using(var instance=new Bridge(options){QuestTrialIds=QuestTrial.FromEnvironment(),StationSwitches=StationTrial.FromEnvironment()})
        {
            host=instance;
            host.Load();
            Act(new JsonObject{["type"]="hello"});
            Act(new JsonObject{["type"]="ready"});
            Act(new JsonObject{["type"]="command",["name"]="auto off"});
            actor=host.CharacterId;
            runs=Get<RunService>(host,"runs");
            fields=Get<FieldWorlds>(host,"fields");
            receiver=Get<QuestHost>(host,"questHost");
            var catalog=Get<QuestCatalog>(host,"quests");
            var duty=Get<DutyHost>(host,"dutyHost");
            Must(!host.Auto && !host.InDuty && duty.Active==null && Zone==133 && receiver.MoogleEscortReady &&
                catalog.Find(Id) is {IsTrial:true} && !catalog.Reachable(Id),"wrong host or trial");
            var fresh=Read();
            Must((fresh.ClientQuests?.Active.Count??0)==0 && (fresh.ClientQuests?.Completed.Count??0)==0 &&
                fresh.RewardedQuestIds.Count==0,"role must be fresh");
            Outfit();
            Position(Stops[0].Point);
            Rejected(0,"missing prerequisite",expected:"prerequisite");
            runs.QuestGrant(Op(),[66725]);
            Must(Read().ClientQuests!.Completed.SequenceEqual([66725]) && Read().RewardedQuestIds.Count==0,
                "wrong starting ledger");
            ledger=Ledger(Read());
            Journey(duty);
            Must(Step==7 && !host.InDuty && !host.InDutyWorld && duty.Active==null && Equipped()==gear &&
                actor==host.CharacterId && Ledger(Read())==ledger,"payment or duty before release");
            runs.Flush();
        }
        // Verify only the character created above, after the owning Bridge has closed.
        var path=Path.Combine(state,"careers.json");
        Must(File.Exists(path) && !new FileInfo(path).Attributes.HasFlag(FileAttributes.ReparsePoint),"fixture store");
        using var reopened=new RunService(runs.Catalog,path);
        var saved=reopened.GetCharacter(Bridge.Owner,actor).Career;
        Must(Ledger(saved)==ledger && saved.ClientQuests!.Active[Id].Seq==7 && saved.RewardedQuestIds.Count==0,
            "closed host did not persist stop at 7");
        Record(new{checkpoint="closed-host",seq=7,receiptCount=saved.RewardedQuestIds.Count});
    }
    static string Equipped()
    {
        var inventory=runs.GetInventorySnapshot(Op());
        Must(inventory.Job=="THM" && inventory.Level>=50 && inventory.ItemLevel==115, "fixture kit");
        return JsonSerializer.Serialize(inventory.Slots.Where(x=>x.Container==InvContainers.Equipped && x.Quantity>0)
            .OrderBy(x=>x.Slot).Select(x=>new {x.Slot,x.ItemId}));
    }
    static void Outfit()
    {
        // Same synthetic setup as DutyAvailability's adjusted THM probe. No shop or quest claims.
        int[] slots=[0,2,3,4,6,7,8,9,10,11,12];
        int[] kit=[10640,10922,10929,10936,10950,10957,11072,11060,11066,11078,11078];
        var initial=runs.GetInventorySnapshot(Op());
        Must(initial.Job=="THM" && initial.Level==50, "initial level or class");
        foreach (var (slot,id) in slots.Zip(kit))
        {
            Must(runs.GrantItem(Op(),id,1).Result.Accepted,$"fixture item {id}");
            var bag=runs.GetInventorySnapshot(Op()).Slots;
            var piece=bag.Single(x=>x.ItemId==id && x.Quantity==1 && x.Container!=InvContainers.Equipped &&
                InvContainers.Movable(x.Container));
            var old=bag.SingleOrDefault(x=>x.Container==InvContainers.Equipped && x.Slot==slot && x.Quantity>0);
            var request=new InventoryRequest(old==null?"move":"exchange",piece.Container,piece.Slot,
                SrcItem:id,DstContainer:InvContainers.Equipped,DstSlot:slot,DstItem:old?.ItemId??0);
            Must(runs.InventoryOperate(Op(),request).Result.Accepted,$"equip {id}");
        }
        gear=Equipped();
        Must(initial.Gil==Read().Gil, "starting gil");
    }
}
