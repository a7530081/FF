using System.Numerics;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

internal sealed partial class PurchaseCheck
{
    const string Owner = Bridge.Owner, Actor = "test-character";
    static readonly string[] Jobs = ["GLA","MRD","PGL","LNC","ARC","THM","CNJ","ACN"];
    static int serial, checks;
    static Operation Op() => new("gear-check-" + ++serial, Owner, Actor);
    static void Need(bool ok, string detail)
    {
        if (!ok) throw new InvalidDataException(detail);
        checks++;
    }
    readonly string root;
    readonly SkillCatalog skills;
    readonly ShopCatalog shops;
    readonly ItemCatalog items;
    readonly StarterData starter;
    readonly Dictionary<string,string> profile;
    readonly TerritoryCatalog maps;
    readonly Vector3 vendor;
    readonly int[] prior;
    readonly HashSet<int> rewardGear;
    readonly List<object> report = [];
    readonly List<(string group,bool ok,string reason)> receipts = [];

    void Record(string scope,JsonObject request,JsonObject result)
    {
        var type=(string)request["type"]!;
        var action=type=="duty-op" ? "."+(string)request["op"]! : "";
        var accepted=(bool)result["accepted"]!;
        receipts.Add((scope+"."+type+action,accepted,accepted ? "" : (string?)result["reason"]??"unspecified"));
    }

    object Totals()
    {
        var observed=receipts.GroupBy(x=>x.group).ToDictionary(g=>g.Key,g=>new
        {
            accepted=g.Count(x=>x.ok),refused=g.Count(x=>!x.ok),
            reasons=g.Where(x=>!x.ok).GroupBy(x=>x.reason).ToDictionary(x=>x.Key,x=>x.Count())
        });
        void Count(string name,int accepted,int refused)
        {
            var totals=observed[name];
            Need(totals.accepted==accepted && totals.refused==refused, name+" transaction counts");
        }
        Count("merchant.shop-op",49,16);
        Count("merchant.inv-op",89,8);
        Count("trial.inv-op",16,0);
        Count("trial.quest-op",80,32);
        Count("trial.duty-op.list",32,0);
        Count("trial.duty-op.register",8,40);
        Count("trial.duty-op.commence",8,24);
        Count("trial.duty-op.abandon",8,0);
        Need(observed.Count==8 && receipts.Count==410,"all counted replies");
        return observed;
    }

    static int Main(string[] args)
    {
        Console.OutputEncoding=new System.Text.UTF8Encoding(false);
        try
        {
            if (args.Length != 3 || !Guid.TryParseExact(args[1],"N",out var key) ||
                key == Guid.Empty || key.ToString("N") != args[1]) throw new InvalidDataException("Use check.ps1");
            var root = Path.GetFullPath(args[0]);
            var output = new DirectoryInfo(Environment.CurrentDirectory);
            Need(output.FullName == Path.Combine(root,"work","e27","suite","results","gear-purchase-"+args[1])
                && output.FullName == Environment.GetEnvironmentVariable("REIMAGINED_GEAR_OUTPUT"), "fresh output");
            for (var dir=output; dir!=null; dir=dir.Parent)
                Need(!dir.Attributes.HasFlag(FileAttributes.ReparsePoint), "linked output");
            var source = Path.Combine(output.FullName,"relay-"+args[1]);
            Need(!File.GetAttributes(source).HasFlag(FileAttributes.ReparsePoint), "linked handoff");
            var test = new PurchaseCheck(root,output.FullName);
            foreach (var job in Jobs)
            {
                var dir = Path.Combine(output.FullName,job);
                Need(!Directory.Exists(dir), "new role "+job);
                Directory.CreateDirectory(dir);
                var origin = Path.Combine(source,job+".json");
                Need(!File.GetAttributes(origin).HasFlag(FileAttributes.ReparsePoint), "plain input "+job);
                string Digest(string file) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(file)));
                var before = Digest(origin);
                string Copy(string file)
                {
                    var path = Path.Combine(dir,file);
                    File.Copy(origin,path,overwrite:false);
                    Need(Digest(path)==before, "copied handoff "+job);
                    return path;
                }
                Directory.CreateDirectory(Path.Combine(dir,"control"));
                var basePath = Copy(Path.Combine("control","careers.json"));
                var path = Copy("careers.json");
                test.Verify(job,dir,basePath,path);
                Need(Digest(origin)==before, "handoff changed "+job);
            }
            var transactions=test.Totals();
            var summary = new {release=args[2],checks,transactions,report=test.report,source="fresh synthetic relay",
                purchase="Bridge.Handle",entry="Bridge.Handle",profile="thunder-check",live=false,cleared=false};
            File.WriteAllText("summary.json", JsonSerializer.Serialize(summary,new JsonSerializerOptions{WriteIndented=true}));
            Console.WriteLine($"PASS purchase {Jobs.Length} jobs, {checks} checks. No listener, game client or live clear.");
            return 0;
        }
        catch(Exception e) { Console.Error.WriteLine(e); return 1; }
    }

    PurchaseCheck(string root, string output)
    {
        this.root = root;
        string Local(string relative) => Path.Combine(root,relative);
        var dutyDir = Local("data/original-client/duties");
        Need(!DutyCatalog.Load(dutyDir).Duties.ContainsKey(77), "review default duty registration");
        var duties = DutyCatalog.Load(dutyDir,false,thunderTrial:true);
        var duty = duties.Duties[77];
        Need(duty is {Cfc:77,Territory:374,InstanceContentRow:20022,TotalPlayers:8,UnlockQuest:69421,
            ThunderObservation:{NameId:2832,BaseId:2987,Placement:4712010}} &&
            DutyDifficultyCatalog.Admission(dutyDir,duties).Duties[77].ItemLevelRequired==65, "77 review binding");
        profile = LoadProfile(output);
        skills = JobData.LoadManifest(Local("data/jobs"));
        var itemPath = Local("data/original-client/items/items.json");
        items = ItemCatalog.Load(itemPath);
        shops = ShopCatalog.Load(Local("data/original-client/items/shops.json"),itemPath);
        shops.RegisterWeapons(items,skills);
        starter = StarterData.Load(root);
        using var chain = JsonDocument.Parse(File.ReadAllBytes(Local("data/story/msq/chain.json")));
        prior = chain.RootElement.GetProperty("routes").GetProperty("uldah").EnumerateArray().Select(q=>q.GetInt32())
            .SkipWhile(q=>q!=70057).TakeWhile(q=>q!=69421).ToArray();
        Need(prior.Length==36 && prior.Last()==66984,"prior quest list");
        using var loot = JsonDocument.Parse(File.ReadAllBytes(Local("data/original-client/items/quest-rewards.json")));
        rewardGear = loot.RootElement.GetProperty("quests").EnumerateArray().Where(q=>prior.Contains(q.GetProperty("quest").GetInt32()))
            .SelectMany(q=>q.GetProperty("options").EnumerateArray().Select(x=>x.GetProperty("item").GetInt32())).ToHashSet();
        maps = TerritoryCatalog.Load(root,false);
        vendor = ValidateMerchant();
    }

    RunService Open(string path)
    {
        var runs = new RunService(skills,path,CombatCapabilities.Supports,saveMode:SaveMode.Deferred) {OriginalKitRuns=true};
        runs.AttachItems(items,starter);
        return runs;
    }
    static Career Read(RunService runs) => runs.GetCharacter(Owner,Actor).Career;
    static string History(Career career) => JsonSerializer.Serialize(new {career.SelectedJobId,career.Progress,
        awarded=career.RewardedQuestIds.Order(),completed=career.ClientQuests!.Completed.Order()});

    void Verify(string job,string dir,string control,string path)
    {
        string history;
        Plan plan;
        using (var runs=Open(control))
        {
            var c=Read(runs);
            Need(c is {OwnerId:Owner,CharacterId:Actor,ActiveRunId:null} && c.SelectedJobId==job &&
                c.ClientQuests is {Active.Count:0} q && !q.Completed.Contains(69421) &&
                prior.All(id=>q.Completed.Contains(id) && c.RewardedQuestIds.Contains(id)), job+" fresh relay");
            history=History(c);
            var bag=runs.GetInventorySnapshot(Op());
            Need(bag.Job==job && bag.Level==51 && bag.Gil==87049 && bag.ItemLevel==1, job+" initial inventory");
            plan=ShoppingList(job,bag,c);
        }
        Need(TestGate(job,Path.GetDirectoryName(control)!,1)==1, job+" low equipment control");
        using (var runs=Open(control))
        {
            var c=Read(runs);
            Need(History(c)==history && c.ClientQuests!.Active[69421] is {Seq:5,ThunderRegistration:null,
                 ThunderInstance:0,PendingDutyReturn:null} && runs.GetInventorySnapshot(Op()) is {ItemLevel:1,Gil:87049},
                 job+" rejected low actor retained quest step and gear");
        }
        var immutable=SHA256.HashData(File.ReadAllBytes(control));
        var proof=Purchase(job,dir,plan);
        ReloadBridge(root,job,dir,proof);
        Need(proof.EffectiveLevel==51,job+" field stats level 51");
        using (var runs=Open(path))
        {
            var view=runs.GetCharacter(Owner,Actor);
            Need(History(view.Career)==history && view.Career.ClientQuests!.Active.Count==0, job+" unchanged story after shop");
            VerifyInventory(runs.GetInventorySnapshot(Op()),plan);
            if (view.Run is {} field)
            {
                Need(field.Mode==RunMode.Field, job+" only field to release");
                runs.EndFieldRun(Op(),field.Id);
            }
            Need(Read(runs).ActiveRunId==null, job+" released 138");
        }
        var dropped=TestGate(job,dir,plan.ItemLevel);
        using (var runs=Open(path))
        {
            var c=Read(runs);
            VerifyInventory(runs.GetInventorySnapshot(Op()),plan);
            Need(History(c)==history && c.ClientQuests!.Active[69421].Seq==5 &&
                !c.RewardedQuestIds.Contains(69421) && runs.ListCharacters("companions-"+Owner).All(x=>x.ActiveRunId==null),
                job+" abandoned without reward or orphaned companions");
        }
        Need(SHA256.HashData(File.ReadAllBytes(control)).SequenceEqual(immutable),job+" control unchanged by purchases");
        Console.WriteLine($"PASS gear {job} i1 refused, {plan.Buys.Length} purchased for {plan.Cost} Gil, equipped {plan.Gear.Count}, reloaded i{plan.ItemLevel}, thunder-check 8/8, left.");
        report.Add(new {job,initial=1,before=87049,spent=plan.Cost,after=87049-plan.Cost,bought=plan.Buys,equipped=plan.Gear,
            startingHp=proof.StartingHp,equippedHp=proof.EquippedHp,level=51,statsLevel=proof.EffectiveLevel,
            rejectedAfterUnequip=dropped,refused=new[]{"bad-quantity","item-mismatch","stale-source"},hostRestart=true,
            itemLevel=plan.ItemLevel,priorQuests=36,control="item-level",registered=true,party=8,abandoned=true,quest=69421,seq=5});
    }
}
