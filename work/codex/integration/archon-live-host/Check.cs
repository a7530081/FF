// An in-process check of the same Bridge that hosts the original-client adapter.
// No listener. The only progression injected is the prerequisite set.
using System.Globalization;
using System.Numerics;
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

public static partial class Archon
{
    const int Quest = 70057, Battle = 5060, Arena = 1049, Launch = 140;
    const string Prefix = "archon-live-host-";
    static readonly TextWriter Report = Console.Out;
    static readonly List<object> Milestones = [];
    static int checks, serial;
    static void Need(bool ok, string reason)
    {
        if (!ok) throw new InvalidDataException(reason);
        ++checks;
    }
    static T Field<T>(object instance, string key) =>
        (T)(instance.GetType().GetField(key, BindingFlags.Instance | BindingFlags.NonPublic)?.GetValue(instance)
            ?? throw new InvalidOperationException("missing field " + key));
    static string? Kind(JsonObject m) => (string?)m["type"];
    static bool Ok(JsonObject m) => (bool?)m["accepted"] == true;

    // Used by the longer finale test to keep the same freshly created server,
    // actor and exposure to the normal Bridge throughout both routes.
    public static object RunArchon(Bridge host, string fixture)
    {
        const string outer = "finale-live-host-", inner = "of-selftest-";
        var config = Field<Reimagined.OriginalFront.Args>(host,"a");
        var results = Path.GetFullPath(Path.Combine(config.ProjectRoot,"work","e27","suite","results"));
        var dir = new DirectoryInfo(fixture);
        static bool FreshName(string name, string prefix) => name.StartsWith(prefix,StringComparison.Ordinal) &&
            Guid.TryParseExact(name[prefix.Length..],"N",out _);
        Need(dir.Exists && dir.Parent is {} parent && parent.Parent?.FullName==results &&
            FreshName(parent.Name,outer) && FreshName(dir.Name,inner) && !parent.Attributes.HasFlag(FileAttributes.ReparsePoint) &&
            !dir.Attributes.HasFlag(FileAttributes.ReparsePoint) && Path.GetFullPath(config.StateDir)==dir.FullName &&
            config is { Port:0, Territory:212, SelfTest:true, TestCareerLevel:50, ClientTimed:false } &&
            !File.Exists(Path.Combine(dir.FullName,"prompt.json")) && Milestones.Count==0,
            "expected a new, isolated finale fixture");
        var test = new Scenario(host, dir.FullName);
        test.Login(212);
        Full(host,test);
        return new { quest=Quest, characterId=host.CharacterId, checks, events=Milestones.ToArray() };
    }

    static void Full(Bridge host, Scenario test, bool knockout=false)
    {
        var quest = Field<QuestCatalog>(host,"quests").Find(Quest);
        var table = Field<QuestBattleInstanceHost>(host,"qbInstance").Table;
        Need(quest is { IsTrial:true, Level:49, Previous:[66058], QuestBattleIds:[Battle] } &&
            table.Values.Count(row=>row.QuestId==Quest && row.QuestBattleId==Battle)==1,
            "host did not attach the quest and its battle");
        test.Route(quest!,knockout);
    }

    static int Main(string[] args)
    {
        try
        {
            if (args.Length != 3 || args[1] is not ("probe" or "disabled" or "full" or "minimum" or "restart" or "toggle" or "knockout"))
                throw new ArgumentException("Use check.ps1");
            CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
            var (root, mode, release) = (Path.GetFullPath(args[0]), args[1], args[2]);
            var output = new DirectoryInfo(Environment.CurrentDirectory);
            Need(output.Parent?.FullName == Path.Combine(root, "work", "e27", "suite", "results") &&
                output.Name.StartsWith(Prefix, StringComparison.Ordinal) &&
                Guid.TryParseExact(output.Name[Prefix.Length..], "N", out _) &&
                !output.Attributes.HasFlag(FileAttributes.ReparsePoint), "fresh isolated output required");
            using var log = new StreamWriter(File.Open(Path.Combine(output.FullName, "bridge.log"),
                FileMode.CreateNew, FileAccess.Write, FileShare.Read)) { AutoFlush = true };
            Console.SetOut(log);
            foreach (var key in new[]{"OF_DUTY", "OF_DUTY_COMBAT", "OF_QB_PROMPT", "OF_SCENES_NEW", "OF_QUEST_VARS",
                "OF_QUEST_EOBJ", "OF_QUEST_EOBJ_SPAWN", "OF_PARALLEL_WALK_GRAPH"})
                Environment.SetEnvironmentVariable(key, "1");
            Environment.SetEnvironmentVariable("OF_QB5060", mode == "disabled" ? null : "1");
            Environment.SetEnvironmentVariable("OF_QUEST_TRIAL", "70057");
            Environment.SetEnvironmentVariable("OF_QUEST_BATTLE", "instance");
            Environment.SetEnvironmentVariable("OF_QUEST_LOCK_INTERIM", "0");
            var dir = Path.Combine(output.FullName, "of-selftest-" + Guid.NewGuid().ToString("N"));
            Need(!Directory.Exists(dir), "unexpected character directory");
            Directory.CreateDirectory(dir);
            var config = new Reimagined.OriginalFront.Args(root, dir, 0, 212, true, 0, true, "ArchonCheck", false,
                TestCareerLevel:mode=="minimum" ? 49 : 50, ClientTimed:false, NativeMove:false) { ExplicitTerritory = true };
            if (mode=="restart") Scenario.Restart(config);
            else using (var host = Open(config))
            {
                var test = new Scenario(host, dir);
                test.Login(212);
                var quest = Field<QuestCatalog>(host, "quests").Find(Quest);
                var attached = quest?.IsTrial == true;
                var table = Field<QuestBattleInstanceHost>(host, "qbInstance").Table;
                var instance = table.Values.Any(row => row.QuestId == Quest && row.QuestBattleId == Battle);
                Report.WriteLine($"{mode} release={release} trial={attached} instance={instance}");
                Milestones.Add(new { mode, release, attached, instance });
                if (mode == "probe") test.ProbePositions();
                if (mode == "toggle") test.VerifySoloToggle();
                if (mode == "disabled")
                {
                    Need(quest == null && !instance, "disabled trial leaked");
                    test.Disabled();
                }
                if (mode is "full" or "minimum" or "knockout") Full(host,test,mode=="knockout");
            }
            if (mode is "full" or "minimum" or "restart" or "knockout")
            {
                using var resumed = Open(config with { Territory = Launch, TestCareerLevel = 0 });
                var replay = new Scenario(resumed, dir);
                replay.Login(Launch);
                replay.VerifyPaid();
            }
            using var file = new FileStream(Path.Combine(output.FullName,"result.json"),FileMode.CreateNew);
            JsonSerializer.Serialize(file, new { mode, release, checks, probeOnly = mode=="probe", quest=Quest,
                type="isolated-in-process", events=Milestones }, new JsonSerializerOptions { WriteIndented=true });
            Report.WriteLine((mode == "probe" ? "PROBE" : "PASS") + $" {checks} checks, no listener, no live-client inputs.");
            return 0;
        }
        catch (Exception ex)
        {
            Report.WriteLine($"FAIL after {checks} checks: {ex}");
            return 1;
        }
        finally { Console.SetOut(Report); }
    }

    static Bridge Open(Reimagined.OriginalFront.Args config)
    {
        var host = new Bridge(config) { QuestTrialIds = QuestTrial.FromEnvironment(), StationSwitches = StationTrial.FromEnvironment() };
        try { host.Load(); return host; }
        catch { host.Dispose(); throw; }
    }

    sealed partial class Scenario(Bridge host, string dir)
    {
        readonly RunService runs = Field<RunService>(host, "runs");
        readonly FieldWorlds fields = Field<FieldWorlds>(host, "fields");
        readonly QuestBattleInstanceHost battle = Field<QuestBattleInstanceHost>(host,"qbInstance");
        readonly string id = host.CharacterId;
        readonly string state = dir;
        readonly Bridge h = host;
        int Zone => Field<int>(h, "territory");
        Career Current() => runs.GetCharacter(Bridge.Owner, id).Career;
        Operation Op(string name) => new($"archon-{++serial}-{name}", Bridge.Owner, id);
        int Stage() => Current().ClientQuests?.Active.GetValueOrDefault(Quest)?.Seq ?? -1;
        bool Paid() => Current().RewardedQuestIds.Contains(Quest);
        string Ledger(bool includeInventory=true)
        {
            var c = Current();
            return JsonSerializer.Serialize(new { c.Gil, c.Progress, c.RewardedQuestIds, inventory=includeInventory ? c.ClientInventory : null,
                c.ClientMail, c.ClientStore, c.QuestItems });
        }
        List<JsonObject> Drain() => h.Drain().Select(row => JsonNode.Parse(row)!.AsObject()).ToList();
        List<JsonObject> Send(object msg)
        {
            h.Handle(JsonSerializer.SerializeToNode(msg)!.AsObject());
            return Drain();
        }
        void Ready()
        {
            Send(new { type="sync" });
            Send(new { type="ready" });
        }
        public void Login(int expected)
        {
            var reply = Send(new { type="hello" }).Single(m => Kind(m) == "entered");
            Need((int?)reply["territory"] == expected && Zone == expected && (string?)reply["characterId"] == id &&
                id == "local-tester" && Current().SelectedJobId == "THM", "fresh synthetic THM identity");
            Ready();
        }
        void Place(int zone, double x, double y, double z)
        {
            Need(!h.InDuty && battle.Current == null, "no positioning inside an instance");
            var cmd = FormattableString.Invariant($"travel to {zone} {x} {y} {z}");
            var response = Send(new {type="command", name=cmd});
            Need(Zone == zone && response.Count(m => Kind(m) == "zone" && (int?)m["territory"] == zone) == 1,
                "positioning aid did not reach zone " + zone);
            Ready();
            var feet = h.StudyPlayerFeet() ?? Field<Vector3>(h,"townFeet");
            Need(Vector3.Distance(feet, new((float)x, (float)y, (float)z)) <= 2,
                $"positioning aid off target {zone}: {feet}");
            Milestones.Add(new { testPosition = zone, x, y, z });
        }

        JsonObject Request(string op, int seq, int scene, int npc=0, int instance=0, int eobj=0, int kind=0,
            int result=1, int choice=-1, int qb=0)
        {
            var ctx = (long)++serial;
            var rows = Send(new { type="quest-op", ctx, op, questId=Quest, npc, instance, eobj, kind,
                result, scene, seq, choice, questBattleId=qb });
            var answer = rows.Single(m => Kind(m)=="quest-result" && (long?)m["ctx"]==ctx);
            var enter = rows.Where(m => Kind(m)=="quest-battle-enter").ToList();
            if (op=="battle-enter" && Ok(answer))
            {
                Need(enter.Count==1 && rows.IndexOf(answer)<rows.IndexOf(enter[0]) &&
                    (int?)enter[0]["questId"]==Quest && (int?)enter[0]["territory"]==Arena &&
                    (int?)enter[0]["questBattleId"]==Battle && (int?)enter[0]["cfc"]==865 &&
                    (int?)enter[0]["levelSync"]==50 && (int?)enter[0]["launch"]?["territory"]==Launch,
                    "invalid battle entrance");
            }
            else Need(enter.Count==0,"unexpected entry");
            Milestones.Add(new { op, seq, scene, npc, instance, accepted=Ok(answer),
                reason=(string?)answer["reason"], after=Stage() });
            Console.WriteLine($"check {op} stage={seq} accepted={Ok(answer)} reason={answer["reason"]} after={Stage()}");
            return answer;
        }
        JsonObject Accept() => Request("accept",0,1,1006690,4259225);
        JsonObject TurnIn(int choice=3) => Request("complete",255,12,1006578,4265821,choice:choice);
        JsonObject Prompt(string op="battle-check", int scene=7, int placement=4301817, int kind=11, int result=1) =>
            Request(op,3,scene,instance:placement,eobj:2002252,kind:kind,result:result,qb:Battle);

        void Reject(Func<JsonObject> submit,string why)
        {
            var before = Ledger();
            int stage = Stage();
            var active = battle.Current;
            var answer = submit();
            Need(!Ok(answer) && stage==Stage() && before==Ledger() && ReferenceEquals(active,battle.Current),
                $"wrongly accepted or changed state on {why}: {answer}");
        }
        public void ProbePositions()
        {
            Equip();
            Place(212,39.292,1.205,.809);
            ToRecipient();
            Place(Launch,-396.75,27.874,-739.284);
            Place(Launch,-662.24,62.347,-805.476);
            SavePoint("probe", -1);
        }
        public void Disabled()
        {
            Place(212,39.292,1.205,.809);
            runs.QuestGrant(Op("preconditions"), [66058,66236]);
            Milestones.Add(new { prerequisites=new[]{66058,66236} });
            Reject(Accept, "disabled accept");
            Need(!Paid() && Stage()==-1, "disabled quest progressed");
        }
        const int Payout = 5826;
        static (long Gil, long Exp, int Item)? paidOnce;
        static readonly int[] Gear = [10640,10922,10929,10936,10950,10957,11072,11060,11066,11078,11078];
        static readonly int[] Basic = [2133,2891,3211,3696,3467,3914,4260,4367,4158,4504,4504];

        long Earned(Career c)
        {
            var progress = c.Progress[runs.Catalog.ProgressionTrack(c.SelectedJobId)];
            return progress.Experience + Enumerable.Range(1,progress.Level-1).Sum(RunService.CareerExperienceToNext);
        }

        (long Gil, long Exp, int Item) Funds(Career c) => (c.Gil,Earned(c),c.ClientInventory?.Count(Payout) ?? 0);
        static int Seq(Career c) => c.ClientQuests?.Active.GetValueOrDefault(Quest)?.Seq ?? -1;
        void SavePoint(string label, int expected, bool paid=false)
        {
            var actual = Current();
            Need(Seq(actual)==expected && Paid()==paid && (actual.ClientQuests?.Completed.Contains(Quest)==true)==paid,
                "unexpected live quest state at " + label);
            runs.Flush();
            // Only this process's freshly minted test career file can reach this readback.
            var path = Path.Combine(state, label + ".json");
            File.Copy(Path.Combine(state, "careers.json"), path);
            using var copy = new RunService(runs.Catalog,path,saveMode:SaveMode.Deferred){OriginalKitRuns=true};
            var c = copy.GetCharacter(Bridge.Owner,id).Career;
            Need(Seq(c)==expected && c.RewardedQuestIds.Contains(Quest)==paid && Funds(c)==Funds(actual) &&
                (c.ClientQuests?.Completed.Contains(Quest)==true)==paid &&
                JsonSerializer.Serialize(c.ClientQuests?.Active.GetValueOrDefault(Quest))==
                    JsonSerializer.Serialize(actual.ClientQuests?.Active.GetValueOrDefault(Quest)),
                "undurable state at " + label);
            Milestones.Add(new { persisted=label, seq=expected, paid, gil=c.Gil, careerExp=Earned(c), item5826=Funds(c).Item });
            Report.WriteLine($"saved {label} seq={expected} paid={paid}");
        }
        void Equip()
        {
            // Starting equipment only. Its acquisition is outside this scenario.
            int[] slots = [0,2,3,4,6,7,8,9,10,11,12];
            var before = runs.GetInventorySnapshot(Op("profile"));
            int level=Field<Reimagined.OriginalFront.Args>(h,"a").TestCareerLevel;
            var items=level==49 ? Basic : Gear;
            Need(before.Job=="THM" && before.Level==level,"THM starting level");
            foreach (var (slot,item) in slots.Zip(items))
            {
                var bag = runs.GetInventorySnapshot(Op("bag")).Slots;
                var old = bag.SingleOrDefault(x=>x.Container==InvContainers.Equipped && x.Slot==slot && x.Quantity>0);
                if (old?.ItemId==item) continue;
                bool InBag(SlotChange x) => x.ItemId==item && x.Quantity==1 &&
                    x.Container!=InvContainers.Equipped && InvContainers.Movable(x.Container);
                if (!bag.Any(InBag))
                {
                    Need(runs.GrantItem(Op("fixture"),item,1).Result.Accepted,"starting item " + item);
                    bag = runs.GetInventorySnapshot(Op("bag")).Slots;
                }
                var src = bag.Single(InBag);
                var request = new InventoryRequest(old==null?"move":"exchange",src.Container,src.Slot,SrcItem:item,
                    DstContainer:InvContainers.Equipped,DstSlot:slot,DstItem:old?.ItemId ?? 0);
                Need(runs.InventoryOperate(Op("equip"),request).Result.Accepted,"starting equipment slot " + slot);
            }
            var after = runs.GetInventorySnapshot(Op("profile"));
            Need(after.ItemLevel==(level==49 ? 48 : 115) && after.Level==level && after.Job=="THM" && after.Gil==before.Gil,
                "starting fixture changed");
            Milestones.Add(new { synthetic=true, after.Job, after.Level, after.ItemLevel, startingItems=items });
        }
        void Advance(JsonObject reply, int expected)
        {
            Need(Ok(reply) && Stage()==expected && !Paid(), $"expected stage {expected}, got {Stage()}: {reply}");
        }
        void ToRecipient() => Place(Launch,-467.254,22.997,-475.189);
        JsonObject Talk1() => Request("talk",1,2,1006578,4265821);
        JsonObject Talk2() => Request("talk",2,3,1006633,4265831);
        JsonObject Arrival() => Request("room-arrival",4,11);

        void ToPrompt()
        {
            Need(Zone==212 && Stage()==-1 && !Paid() && Current().ClientQuests?.Completed.Contains(Quest)!=true,
                "70057 was already present");
            Equip();
            Place(212,39.292,1.205,.809);
            Reject(Accept,"missing prior story");
            runs.QuestGrant(Op("prior"),[66058]);
            Reject(Accept,"missing chocobo");
            runs.QuestGrant(Op("mount"),[66236]);
            Milestones.Add(new { prerequisites=new[]{66058,66236}, control="server auto combat with explicit player targets" });
            Reject(()=>Request("accept",0,1,1006690,4259226),"wrong issuer instance");
            Advance(Accept(),1);
            Reject(Accept,"repeat accept");
            Reject(Talk1,"wrong zone");
            ToRecipient();
            Reject(()=>Request("talk",1,3,1006578,4265821),"wrong scene");
            Advance(Talk1(),2);
            Reject(Talk2,"too far");
            Place(Launch,-396.75,27.874,-739.284);
            Advance(Talk2(),3);
            Reject(()=>Prompt(),"premature distant check");
            Reject(()=>TurnIn(),"before battle");
            Reject(Arrival,"arrival before battle");
            Place(Launch,-662.24,62.347,-805.476);
            Reject(()=>Prompt(kind:10),"wrong listener");
            Reject(()=>Prompt(placement:4301818),"wrong destination");
            Reject(()=>Prompt("battle-enter",result:0),"cancel prompt");
            SavePoint("prompt",3);
        }
        public void Route(QuestDef q,bool knockout)
        {
            ToPrompt();
            var before = Ledger(!knockout);
            var first = RunBattle(interrupt:!knockout,priorNonce:null,knockout:knockout);
            Need(Ledger(!knockout)==before,"lost or abandoned attempt awarded progression");
            SavePoint(knockout ? "knockout" : "abandoned",3);
            before=Ledger();
            RunBattle(interrupt:false,priorNonce:first);
            Need(Ledger()==before,"arena awarded progression before report");
            ReportAfterWin(q);
        }
        void ReportAfterWin(QuestDef q)
        {
            SavePoint("returned",4);
            Reject(()=>Request("room-arrival",4,10),"wrong return scene");
            Reject(()=>TurnIn(),"before room arrival");
            Advance(Arrival(),255);
            Reject(Arrival,"duplicate arrival");
            SavePoint("reportable",255);
            ToRecipient();
            Reject(()=>Request("complete",255,12,1006579,4265821,choice:3),"wrong recipient");
            Reject(()=>TurnIn(-1),"missing choice");
            Reject(()=>TurnIn(99999),"unknown choice");
            Award(q);
        }

        void Award(QuestDef q)
        {
            var c = Current();
            var lvl = runs.PermanentLevel(c,c.SelectedJobId);
            var basis = Funds(c);
            var table = Field<QuestCatalog>(h,"quests").QuestExp!;
            var exp = table.Career(q.Rewards.ExpFactor,q.Level,lvl,RunService.CareerExperienceToNext(lvl));
            var options = q.Rewards.OptionalItems.Select(x=>x.ItemId).ToArray();
            Need(q.Rewards.Gil==3463 && exp>0 && q.Rewards.Items.Count==0 &&
                options.SequenceEqual(new[]{3183,3191,27677,Payout}) && q.Rewards.OptionalItems[3].Count==2,
                "reward source mismatch");
            var unchanged = options.Take(3).ToDictionary(k=>k,k=>c.ClientInventory!.Count(k));
            var reply = TurnIn();
            var after = Current();
            Need(Ok(reply) && Stage()==-1 && Paid() && after.ClientQuests!.Completed.Contains(Quest) &&
                after.RewardedQuestIds.Count(qid=>qid==Quest)==1,"turn-in rejected " + reply);
            var reward = reply["reward"]!;
            Need((long?)reward["gil"]==3463 && (long?)reward["exp"]==exp &&
                (long?)reward["loot"]?["gil"]==after.Gil &&
                reward["items"]!.AsArray().Select(x=>((int)x!["item"]!,(int)x!["qty"]!)).SequenceEqual(new[]{(Payout,2)}),
                "incorrect reward receipt");
            Need(Funds(after)==(basis.Gil+3463,basis.Exp+exp,basis.Item+2) &&
                unchanged.All(p=>after.ClientInventory!.Count(p.Key)==p.Value),"incorrect balances after turn-in");
            Milestones.Add(new { paidOnce=true, deltaGil=3463, deltaCareerExp=exp, choice=3, item=Payout, quantity=2 });
            paidOnce=Funds(after);
            Reject(()=>TurnIn(),"second payout");
            SavePoint("paid", -1, paid:true);
        }
        public void VerifyPaid()
        {
            Need(Paid() && Stage()==-1 && Funds(Current())==paidOnce && Current().ClientQuests!.Completed.Contains(Quest),
                "wrong balances or progress after re-open");
            ToRecipient();
            Reject(()=>TurnIn(),"second payout after re-open");
            Need(Funds(Current())==paidOnce,"reward changed after re-open");
            SavePoint("reopened", -1, paid:true);
        }
    }
}
