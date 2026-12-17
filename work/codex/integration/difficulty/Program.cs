using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

try { Verify(Path.GetFullPath(args.Single())); return 0; }
catch (Exception error) { Console.Error.WriteLine(error); return 1; }

static void Verify(string root)
{
    var dir = Path.Combine(root, "data", "original-client", "duties");
    var checks = 0;
    void Check(bool ok, string rule)
    {
        if (!ok) throw new InvalidOperationException(rule);
        Console.WriteLine($"PASS {++checks} {rule}");
    }
    DutyDifficultyHost.SelfTest(root, Check);
    var table = DutyDifficultyCatalog.Load(dir).Duties;
    var live = DutyCatalog.Load(dir);
    var seed = live.Duties[4];
    foreach (var d in table.Values)
    {
        var def = seed with { Cfc = d.Key.Cfc, Territory = d.Key.Territory,
            InstanceContentRow = d.Key.InstanceContentRow, TotalPlayers = d.TotalPlayers };
        foreach (string role in new[] { "tank", "healer", "damage" })
        {
            var plan = DutyParty.Plan(def.TotalPlayers, role);
            if (def.TotalPlayers == 24)
            {
                if (plan != null || d.Parties != 3 || (d.Tanks,d.Healers,d.Damage) != (d.Key.Cfc == 1010 ? (2,2,4) : (1,2,5)))
                    throw new Exception("alliance downsized");
                continue;
            }
            if (plan == null || !DutyParty.HasFullParty(plan, def.TotalPlayers) || plan.Single(p => p.Player).Role != role)
                throw new Exception("invalid party");
            var session = new DutySession(def, 2, plan, default);
            var stamp = DutyDifficultyRegistration.Capture(session);
            if ((stamp == null) != d.Candidate) throw new Exception($"invalid registration for {d.Key}");
            if (stamp == null)
            {
                if (session.Enter(1) != "difficulty-binding-required" || session.BossDown(1206) != "not-in-duty" ||
                    session.DirectorCleared(2, def.Territory, def.InstanceContentRow) || session.BossesDown.Count > 0 ||
                    session.OpenCoffer(0).Reason != "not-in-duty")
                    throw new Exception("wrong credit");
                continue;
            }
            if (!stamp.Matches(session,d.Key,2) || stamp.Matches(session,d.Key with { Cfc = 0 },2) ||
                stamp.Matches(session,d.Key with { Territory = 0 },2) ||
                stamp.Matches(session,d.Key with { InstanceContentRow = 0 },2)) throw new Exception("identity mixup");
            var wrongSize = def.TotalPlayers == 8 ? 4 : 8;
            if (DutyDifficultyRegistration.Capture(new DutySession(def with { TotalPlayers = wrongSize }, 3,
                DutyParty.Plan(wrongSize,role)!, default)) != null) throw new Exception("size substitution");
            var other = plan.First(p => !p.Player);
            var original = plan.Single(p => p.Player);
            plan[original.Slot] = original with { Player = false };
            plan[other.Slot] = other with { Player = true };
            if (stamp.Matches(session,d.Key,2)) throw new Exception("player swap");
        }
    }
    Check(true, "all 252 entries checked for three roles, identity, party size and player substitution");

    var wrongContent = seed with { Cfc = 16, Territory = 1044, UnlockQuest = 70058, InstanceContentRow = 16, Bosses = [] };
    var invalid = new DutySession(wrongContent, 5, DutyParty.Plan(4, "damage")!, default);
    Check(DutyDifficultyRegistration.Capture(invalid) == null && invalid.Enter(1) == null &&
        !invalid.DirectorCleared(5, 1044, 86) && invalid.Phase == DutyPhase.Entered,
        "CFC and content ID namespaces cannot be substituted at settlement");
    var temp = Path.Combine(AppContext.BaseDirectory, "synthetic-" + Guid.NewGuid().ToString("N"));
    Directory.CreateDirectory(temp);
    string save = Path.Combine(temp, "scratch.json");
    using var runs = new RunService(JobData.LoadManifest(Path.Combine(root, "data/jobs")), save);
    runs.AttachItems(ItemCatalog.Load(Path.Combine(root, "data/original-client/items/items.json")), StarterData.Load(root));
    const string owner = "fixture-owner";
    string actor = "";
    int sequence = 0;
    Operation Op(string kind) => new(kind + "-" + ++sequence, owner, "fixture");
    runs.CreateCharacter(Op("create"), "THM");
    var host = new DutyHost(live, runs, Op, _ => { }, () => ("THM", "damage", 50, new[] { 65781 }, (141,0d,0d,0d,0d)));
    var before = File.ReadAllBytes(save);
    Environment.SetEnvironmentVariable("OF_DUTY_DIFFICULTY", null);
    Check(DutyDifficultyHost.Attach(dir,host,runs,owner,()=>actor,Console.WriteLine) == null, "disabled by default");
    Environment.SetEnvironmentVariable("OF_DUTY_DIFFICULTY","1");
    var query = DutyDifficultyHost.Attach(dir,host,runs,owner,()=>actor,Console.WriteLine)!;
    JsonNode Query(string message) => JsonSerializer.SerializeToNode(DutyDifficultyHost.Handle(query, JsonNode.Parse(message)!.AsObject()))!;
    const string inspect = """{"type":"duty-difficulty","op":"check","cfc":65}""";
    Check((string?)Query(inspect)["reason"] == "character-unavailable", "no active character");
    actor = "fixture";
    var answer = Query(inspect)["result"]!;
    Check((bool?)answer["readyForFieldCheck"] == false && (int?)answer["player"]!["level"] == 1 &&
        (int?)answer["duty"]!["itemLevelRequired"] == 65 && (int?)answer["duty"]!["instanceContentRow"] == 20010,
        "actual service reads the active synthetic profile");
    actor = "missing";
    Check((string?)Query(inspect)["reason"] == "character-unavailable", "no profile reuse on character change");
    Check(before.SequenceEqual(File.ReadAllBytes(save)) && live.Duties.Count == 6 && host.Active == null &&
        host.Cleared.Count == 0, "no receipt, state mutation, or side registration");
    actor = "fixture";
    JsonObject Command(string op, int cfc=4, int instance=1, int territory=1036, int content=4, string? difficulty=null)
    {
        var m = new JsonObject { ["type"]="duty-op", ["op"]=op, ["cfc"]=cfc, ["kind"]="boss-down",
            ["bnpcName"]=1206, ["index"]=0, ["instance"]=instance, ["territory"]=territory, ["instanceContentRow"]=content };
        if (difficulty != null) m["difficulty"]=difficulty;
        return (JsonObject)host.Handle(m, 1, true)!;
    }
    Check((bool?)Command("register",1026)["accepted"] == false && (bool?)Command("register",65)["accepted"] == false && host.Active == null, "cannot register an inert candidate");
    Check((bool?)Command("register")["accepted"] == true && (bool?)Command("commence",instance:2)["accepted"] == false &&
        host.Active?.Phase == DutyPhase.Registered && (bool?)Command("commence")["accepted"] == true, "invalid instance before entry");
    Check((bool?)Command("event",65)["accepted"] == false && (bool?)Command("event",territory:297)["accepted"] == false &&
        (bool?)Command("event",content:20010)["accepted"] == false && (bool?)Command("event",instance:2)["accepted"] == false &&
        host.Cleared.Count == 0 && host.Active!.BossesDown.Count == 0, "no credit for wrong difficulty, territory, content or stale instance");
    var roster = host.Active!.Party;
    var dropped = roster[0];
    roster.RemoveAt(0);
    Check((bool?)Command("event")["accepted"] == false && (bool?)Command("coffer")["accepted"] == false &&
        before.SequenceEqual(File.ReadAllBytes(save)) && host.Cleared.Count == 0, "invalid roster refuses event and coffer without writing");
    roster.Insert(0,dropped);
    Check((bool?)Command("event")["accepted"] == true && (bool?)Command("event")["accepted"] == false &&
        host.Cleared.SetEquals([4]) && (bool?)Command("coffer",65)["accepted"] == false && host.Active.CoffersOpened.Count == 0 &&
        (bool?)Command("leave")["accepted"] == true, "only the matching session can clear once, no cross-duty coffer");
    Check((bool?)Command("register")["accepted"] == true && (bool?)Command("commence",instance:2)["accepted"] == true &&
        (bool?)Command("event",instance:1)["accepted"] == false && host.Active!.Phase == DutyPhase.Entered,
        "stale result rejected after re-entry");
    Check((bool?)Command("wipe",instance:1)["accepted"] == false && (bool?)Command("leave",instance:1)["accepted"] == false &&
        (bool?)Command("abandon",instance:1)["accepted"] == false && host.Active!.Wipes == 0,
        "stale control operation cannot discard a later attempt");
    host.Active!.Party.Clear();
    Check((bool?)Command("abandon",instance:2)["accepted"] == true && host.Active == null,
        "abandonment is available after roster damage");
    Check((bool?)Command("register",difficulty:"extreme")["accepted"] == false && (bool?)Command("register",territory:297)["accepted"] == false &&
        (bool?)Command("register",content:20010)["accepted"] == false && host.Active == null, "mismatched registration refused");
    Check((bool?)Command("register",difficulty:"standard")["accepted"] == true && (bool?)Command("commence",instance:3)["accepted"] == true &&
        (bool?)Command("event",instance:3,difficulty:"savage")["accepted"] == false && host.Active!.BossesDown.Count == 0,
        "explicit difficulty cannot override registration");

    var seen = new HashSet<int>();
    int? offset = 0;
    while (offset is { } page)
    {
        var reply = Query(JsonSerializer.Serialize(new { type = "duty-difficulty", op = "list", offset = page, limit = 31 }));
        if ((int?)reply["total"] != table.Count || (int?)reply["offset"] != page) throw new Exception("page mismatch");
        foreach (var e in reply["duties"]!.AsArray())
            if (!seen.Add((int)e!["cfc"]!)) throw new Exception("repeated duty");
        offset = (int?)reply["next"];
    }
    Check(seen.SetEquals(table.Keys), "paginated catalogue no gaps or duplicates");
    Check(new[] {
        """{"type":"duty-difficulty","op":"check","ctx":{},"cfc":65}""",
        """{"type":"duty-difficulty","op":"check","cfc":1.5}""",
        """{"type":"duty-difficulty","op":"check","cfc":"65"}""",
        """{"type":"duty-difficulty","op":"check","cfc":null}""",
        """{"type":"duty-difficulty","op":"list","stage":[]}""",
        """{"type":"duty-difficulty","op":"list","offset":2147483647}""",
        """{"type":"duty-difficulty","op":"list","limit":-1}""",
        """{"type":"duty-difficulty","op":"list","limit":1e1000}""",
        """{"type":"duty-difficulty","op":"list","difficulty":"invalid"}""",
        """{"type":"duty-difficulty","op":"list","stage":"unknown"}"""
    }.All(s => (bool?)Query(s)["accepted"] == false), "malformed JSON fields and unknown filters rejected");

    var scratch = Path.Combine(temp, "bad-catalog");
    Directory.CreateDirectory(scratch);
    bool RefusedIndex(string file)
    {
        File.WriteAllText(Path.Combine(scratch,"index.json"),JsonSerializer.Serialize(new { duties = new[] { new { file } } }));
        try { DutyCatalog.Load(scratch); }
        catch (InvalidDataException) { return true; }
        return false;
    }
    Check(RefusedIndex("cfc-65.json") && RefusedIndex("cfc-1026.json") && RefusedIndex("../cfc-4.json"),
        "inert rows and nonlocal file references cannot enter live index");
    File.Copy(Path.Combine(dir,"cfc-4.json"),Path.Combine(scratch,"cfc-3.json"));
    Check(RefusedIndex("cfc-3.json"), "file identity must agree with CFC");

    var scratchDir = Path.Combine(temp, "catalogue-probe", "duties");
    void CopySource(string subfolder, string file)
    {
        var parent = Path.GetFullPath(Path.Combine(scratchDir,subfolder));
        Directory.CreateDirectory(parent);
        File.Copy(Path.Combine(dir,subfolder,file), Path.Combine(parent,file));
    }
    CopySource("../catalogue","duties.json");
    CopySource("../e27-level-cap","duty-sync.json");
    foreach (var d in table.Values)
    {
        if (d.Source == "main") CopySource(".", $"cfc-{d.Key.Cfc}.json");
        else if (d.Source == "e27-2x-a") CopySource(d.Source, $"duty-{d.Key.Cfc}.json");
        else if (d.Source == "e27-2x-b") CopySource(d.Source, $"{d.Key.Cfc}.json");
        else if (d.Source == "e27-2x-c" && d.Kind == "trial") CopySource(d.Source, $"cfc-{d.Key.Cfc}.json");
    }
    CopySource("e27-2x-c","register.json");
    CopySource("e27-2x-c","raid-entries.json");
    Check(DutyDifficultyCatalog.Load(scratchDir).Duties.Count == table.Count, "reference set loads in isolation");
    bool RejectEdit(string file, Action<JsonNode> edit)
    {
        string path = Path.Combine(scratchDir,file);
        var bytes = File.ReadAllBytes(path);
        var data = JsonNode.Parse(bytes)!;
        edit(data);
        File.WriteAllText(path,data.ToJsonString());
        try { DutyDifficultyCatalog.Load(scratchDir); }
        catch (Exception error) when (error is InvalidDataException or ArgumentException or InvalidOperationException)
        {
            return DutyDifficultyHost.Attach(scratchDir,host,runs,owner,()=>actor,_=>{}) == null;
        }
        finally { File.WriteAllBytes(path,bytes); }
        return false;
    }
    Check(RejectEdit("e27-2x-c/register.json", d => d["enabled"] = true) &&
        RejectEdit("e27-2x-c/register.json", d => d["files"]![0] = "../cfc-4.json") &&
        RejectEdit("e27-2x-c/register.json", d => d["trialCfc"]![1] = 63), "mutated manifest disabled");
    Check(RejectEdit("e27-2x-c/cfc-65.json", d => d["duty"]!["instanceContentRow"] = 20003) &&
        RejectEdit("e27-2x-c/cfc-65.json", d => d["duty"]!["totalPlayers"] = 4) &&
        RejectEdit("e27-2x-c/cfc-65.json", d => d["clear"]!["trigger"] = "ordinary") &&
        RejectEdit("e27-2x-c/cfc-65.json", d => d["clear"]!["questAdvance"]![0]!["completesSeq"] = 7),
        "relabelled row, undersized roster, fabricated clear and wrong objective rejected");
    JsonNode Sheet(JsonNode raw, int cfc) => raw["duties"]!.AsArray().Single(d => (int?)d!["id"] == cfc)!;
    Check(RejectEdit("../catalogue/duties.json", d => Sheet(d,1062)["members"]!["totalPlayers"] = 4) &&
        RejectEdit("../catalogue/duties.json", d => Sheet(d,1026)["shortCode"] = "x6r7_2") &&
        RejectEdit("../catalogue/duties.json", d => Sheet(d,539)["instanceContent"]!["roundTripToCfc"] = false),
        "late-expansion reference refuses wrong party, wrong floor and broken content link");
    Console.WriteLine($"DUTY DIFFICULTY {checks}/{checks}");
}
