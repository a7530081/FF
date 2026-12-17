using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

try
{
    Validate();
    return 0;
}
catch (Exception error)
{
    Console.Error.WriteLine("BRD audit failed: " + error.Message);
    return 1;
}

static void Validate()
{
    // Run only against the review row. No character, service, saves or reward API.
    const int Quest = 66621, Box = 2002364, Inspect = 1007834, Report = 1006750, Item = 2000813;
    const string Count = "UI8BH";
    var output = new DirectoryInfo(AppContext.BaseDirectory).Parent!.Parent!.Parent!;
    if (output.Name != ".artifacts" || output.Parent?.Name != "brd-gate")
        throw new InvalidOperationException("Use verify.ps1.");
    var here = output.Parent.FullName;
    var root = Path.GetFullPath(Path.Combine(here, "../../../.."));
    string PathQ(string file) => Path.Combine(root, "data/original-client/quests", file);
    var results = new List<string>();
    void Check(bool value, string label)
    {
        if (!value) throw new InvalidDataException(label);
        results.Add(label);
    }

    static JsonNode Read(string path) => JsonNode.Parse(File.ReadAllBytes(path))!;
    static JsonNode Find(JsonNode rows, string field, int id) =>
        rows.AsArray().Single(row => (int)row![field]! == id)!;

    var scene = Read(Path.Combine(root, "data/story/scenes/66621.json"));
    var arc = Find(Read(PathQ("class-ARC-BRD.json"))["quests"]!, "questId", Quest);
    var map = Read(PathQ("scenes/66621.json"));
    var brd = Read(PathQ("e27-job-BRD/66621.json"));
    var source = Find(Read(PathQ("definitions-e25d.json"))["quests"]!, "questId", Quest);
    var vars = Read(PathQ("quest-vars.json"));
    var patch = Read(Path.Combine(here, "66621-no-seed.patch.json"));
    var live = QuestCatalog.Load(PathQ("playable.json"));
    var review = QuestCatalog.LoadStationReview(PathQ("definitions-e25d.json"), (_,_)=>{}, true);
    var q = review.Find(Quest) ?? throw new InvalidDataException("Missing review definition");
    Check(live.Find(Quest) is null, "No live registration");
    Check(new[] {arc, scene, map, brd, source}.All(v => (int)v["questId"]! == Quest &&
        (string)v["nativeId"]! == "JobBrd300_01085"), "All five inputs describe the same quest");
    Check(JsonNode.DeepEquals(brd["steps"], source["steps"]), "BRD staging equals review steps");
    Check(q.Level == 30 && q.PreviousJoin == "all" && q.Previous.SequenceEqual([65612,66049]) &&
          q.IssuerNpc == 1000200 && q.ReceiverNpc == Report, "Level, both prerequisites and endpoints");
    Check(q.Step(3) is {Type:"interact-eobj",TargetEobjs:[Box],TargetEobjPlacements.Count:0}
       && q.Step(4) is {Type:"investigate",TargetNpcs:[Inspect],TargetEobjs.Count:0}
       && q.Step(255) is {Type:"report",TargetNpcs:[Report],ReportTradeNpc:Report},
       "Parser preserves NPC-only investigation and recognizes final trade");
    var area = source["steps"]![3]!["areaRows"]![0]!["rows"]![0]!;
    Check((int)area["levelId"]! == 4305278 && (int)area["territoryId"]! == 153 &&
          (int)area["levelType"]! == 51 && (int)area["object"]! == 0 &&
          source["steps"]![3]!["targetEobj"]![0]!["levelRow"] is null,
          "The area is not a box placement");
    Check((int)source["steps"]![4]!["targetEnpc"]![0]!["levelRow"]! == 4305235 &&
          (int)source["steps"]![5]!["targetEnpc"]![0]!["levelRow"]! == 4254700,
          "Distinct level rows for inspection and report");
    foreach (var (define, value) in new[]{("ITEM0",Item),("ACTOR2",Inspect),("ACTOR1",Report),("EOBJECT0",Box),("LOC_WS",114)})
        Check((int)arc["defines"]![define]! == value && (int)scene["defines"]![define]!["value"]! == value,
              $"Cross-check {define}");

    JsonArray Hook(string name) => scene["hooks"]![name]!["steps"]!.AsArray();
    JsonArray Calls(int index) => Find(scene["scenes"]!, "scene", index)["steps"]!.AsArray();
    JsonNode Method(int index, string name) => Calls(index).Single(x => (string)x!["method"]! == name)!;
    var bindings = arc["luaBindings"]!;
    var trades = Hook("GetNpcTradeItemInfo");
    Check(trades.Count == 3 && trades[2]!["args"]!.AsArray().Count == 0 &&
          bindings["tradeItems"]!.AsArray().Count == 2, "Two possible trade clauses, then empty");
    var expected = new[]{ (Index:0,Seq:4,Actor:"ACTOR2",Name:"SEQ_4",Speaker:"PUKNOPOKI",Scene:7),
                          (Index:1,Seq:255,Actor:"ACTOR1",Name:"SEQ_FINISH",Speaker:"JEHANTEL",Scene:9) };
    foreach (var stage in expected)
    {
        var clause = trades[stage.Index]!;
        var binding = bindings["tradeItems"]![stage.Index]!;
        var condition = string.Join(" and ", Enumerable.Range(0, 4+stage.Index)
            .Select(n => $"not (p2 == SEQ_{n})").Append($"p2 == {stage.Name}").Append($"p3 == {stage.Actor}"));
        Check((string)clause["condition"]! == condition && (string)binding["condition"]! == condition &&
              (string)binding["actorDefine"]! == stage.Actor &&
              (int)binding["items"]![0]!["eventItemId"]! == Item &&
              (string)clause["args"]![0]!["expr"]! == "{1={1=ITEM0, 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]",
              $"Trade quantity and actor at {stage.Seq}");
        var offer = Method(stage.Scene, "NpcTrade");
        var ret = Calls(stage.Scene).Single(x => x!["condition"]?.ToString() == $"ret#{offer["id"]} == 1")!;
        Check((string)Method(stage.Scene,"Talk")["speakerKey"]! == stage.Speaker &&
              ((string)Method(stage.Scene,"SetNpcTradeItem")["args"]![1]!["expr"]!).Contains("GetNpcTradeItemInfo") &&
              (string)offer["args"]![0]!["define"]! == "NPC_TRADE_INVENTORY_MODE_EVENT" &&
              (int)ret["args"]![0]!["result"]! == (int)offer["id"]!,
              $"Scene {stage.Scene} has one matching speaker and a positive trade return");
    }
    Check((string)Method(10,"QuestCompleted")["condition"]! == $"ret#{Method(10,"QuestReward")["id"]}" &&
          (string)Method(10,"CancelNpcTrade")["condition"]! == $"not (ret#{Method(10,"QuestReward")["id"]})",
          "Reward acknowledgement and cancellation are distinct");
    Check((string)Method(11,"EquipQuestModel")["args"]![0]!["define"]! == "JOBSTONE_MODEL" &&
          (string)Method(11,"LearningAction")["args"]![1]!["define"]! == "LOC_WS" &&
          Calls(11).All(x => (string)x!["method"]! is not ("NpcTrade" or "QuestReward" or "QuestCompleted")),
          "Scene 11 is presentation only and cannot certify a trade");
    Check((string)Method(8,"Talk")["textKey"]! == (string)Method(12,"Talk")["textKey"]!,
          "Shared line does not distinguish 8 from 12");
    Check((string)Hook("GetGimmickState")[0]!["args"]![0]!["expr"]! == "p0:IsBattleNpcTriggerOwner(p1, p2, false)" &&
          (string)Hook("IsAcceptEvent")[0]!["condition"]! ==
          "p1:GetQuestSequence(p0:GetQuestId()) == SEQ_3 and p3 == EOBJECT0 and 1 <= p1:GetQuestUI8AL(p0:GetQuestId())" &&
          (bool)Hook("IsAcceptEvent")[0]!["args"]![0]! == false,
          "Box repeats and trigger ownership are separate checks");
    Check(Hook("GetEventItems").Take(3).All(x => (string)x!["args"]![0]!["define"]! == "ITEM0" &&
          (string)x!["args"]![1]!["expr"]! == "p1:GetQuestUI8BH(p0:GetQuestId())") &&
          map["eventItemVars"]!.AsArray().Select(x => (int)x!["sequence"]!).SequenceEqual([3,4,255]),
          "Visibility of UI8BH does not imply a starting quantity");
    Check((int)source["steps"]![3]!["interactions"]![1]!["headScene"]! == 7 &&
          (int)source["steps"]![4]!["interactions"]![0]!["headScene"]! == 11 &&
          (int)map["interactions"]![4]!["headScene"]! == 7 && (int)map["interactions"]![5]!["headScene"]! == 11 &&
          !(bool)map["readiness"]!["mappedForPlay"]!,
          "Conflict in inferred scene routing is still open");

    // Apply only the narrow RFC 6902 subset used here. All edits stay on one in-memory row.
    static JsonNode Apply(JsonNode input, JsonNode ops)
    {
        var row = input["quests"]![281]!.DeepClone();
        var modified = new HashSet<string>(StringComparer.Ordinal);
        foreach (var op in ops.AsArray())
        {
            string path = (string)op!["path"]!;
            if (!path.StartsWith("/quests/281/", StringComparison.Ordinal))
                throw new InvalidDataException("Patch leaves the one permitted row");
            var parts = path.Split('/').Skip(3).ToArray();
            var node = row;
            foreach (string key in parts)
                node = (node is JsonArray a ? a[int.Parse(key)] : node[key]) ?? throw new InvalidDataException(path);
            switch ((string)op["op"]!)
            {
                case "test" when modified.Count == 0:
                    if (!JsonNode.DeepEquals(node, op["value"])) throw new InvalidDataException(path);
                    break;
                case "replace" when path is "/quests/281/seqs/0/items/0" or "/quests/281/seqs/1/items/0" or "/quests/281/seqs/2/items/0":
                    if (!modified.Add(path)) throw new InvalidDataException(path);
                    node.ReplaceWith(op["value"]!.DeepClone());
                    break;
                default: throw new InvalidDataException("Unsupported change: "+path);
            }
        }
        if (modified.Count != 3) throw new InvalidDataException("Expected three item guard changes");
        return row;
    }
    var modified = Apply(vars, patch);
    var isolated = Path.Combine(output.FullName, "draft-vars.json");
    File.WriteAllText(isolated, new JsonObject { ["quests"] = new JsonArray(modified) }.ToJsonString());
    var draft = q with { Vars = QuestVarTable.Load(isolated).Find(Quest) };
    foreach (int seq in new[]{3,4,255})
        Check(q.Vars?.At(seq)?.Items is [{EventItemId:Item,Var:Count,Seed:1}] &&
              draft.Vars?.At(seq)?.Items is [{EventItemId:Item,Var:Count,Seed:null,PerCredit:0}],
              $"No inferred item seed or automatic credit at {seq}");
    var changed = vars["quests"]![281]!["seqs"]![0]!["items"]![0]!;
    changed["seed"] = 2;
    try
    {
        Apply(vars,patch);
        throw new InvalidOperationException("Refused to detect stale input");
    }
    catch (InvalidDataException ex) when (ex.Message == "/quests/281/seqs/0/items")
    {
        Check(true, "Reject stale source");
    }

    var modes = new List<object>();
    foreach (var (label, varsOn, seed, keep) in new[] {
        ("off",false,true,false), ("normal",true,true,false),
        ("keep",true,true,true), ("seed-off",true,false,false) })
    {
        Environment.SetEnvironmentVariable(QuestVars.Switch, varsOn ? "1" : null);
        Environment.SetEnvironmentVariable(QuestVars.SeedSwitch, seed ? null : "off");
        Environment.SetEnvironmentVariable(QuestVars.AdvanceSwitch, keep ? "keep" : null);
        Environment.SetEnvironmentVariable("OF_QUEST_LOCK_INTERIM","0");
        Environment.SetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER","1");
        Environment.SetEnvironmentVariable("OF_SCENES_NEW","1");
        Environment.SetEnvironmentVariable("OF_QUEST_REPORT_TRADE","1");
        foreach (var def in new[]{q, draft})
        {
            bool original = ReferenceEquals(def,q);
            var rules = new QuestRules(new QuestCatalog([def],new Dictionary<int,HashSet<int>>()));
            var log = new ClientQuestLog();
            string? Gate(string job, int level) => rules.AcceptBlock(log,def,job,level,5);
            Check(Gate("ARC",30) == "prerequisite", "Both prerequisites missing");
            log.Completed.Add(65612);
            Check(Gate("ARC",30) == "prerequisite", "Missing MSQ");
            log.Completed.Clear();
            log.Completed.Add(66049);
            Check(Gate("ARC",30) == "prerequisite", "Missing ARC");
            log.Completed.Add(65612);
            Check(Gate("ARC",29) == "level" && Gate("LNC",30) == "class" && Gate("ARC",30) == null,
                "ARC level 30 and both synthetic prerequisites required");
            var (p,entry) = rules.Accept(log,def,5);
            Check(entry.Seq == 1 && !rules.Talk(log,def,Inspect).Ok &&
                  rules.Talk(log,def,Report).Entry?.Seq == 2 && !rules.Interact(log,def,Box).Ok &&
                  rules.Talk(log,def,Inspect).Entry?.Seq == 3, "Correct NPC order up to box");
            int before = p.Counters.GetValueOrDefault(Count);
            Check(before == (original && varsOn && seed ? 1 : 0), "Inspect count on entering 3");
            Check(!rules.HandOver(log,def,Inspect,Item).Ok && !rules.Talk(log,def,Inspect).Ok &&
                  !rules.Interact(log,def,Box+1).Ok && rules.CompleteBlock(log,def,Report) == "not-ready" &&
                  p.Seq == 3 && p.Counters.GetValueOrDefault(Count) == before, "No premature trades or other objects");
            // Upstream authorization is absent. Diagnose only what the existing rule does with a bare base id.
            Check(rules.Interact(log,def,Box).Entry?.Seq == 4, "Bare base ID advances in generic rule only");
            int after = p.Counters.GetValueOrDefault(Count);
            Check(after == (original && varsOn && seed ? 1 : 0), "Inspect count on entering 4");
            Check(!rules.Interact(log,def,Box).Ok && !rules.Interact(log,def,Inspect).Ok &&
                  rules.Talk(log,def,Inspect).Reason == "not-a-talk-step" &&
                  rules.HandOver(log,def,Inspect,Item).Reason == "not-a-hand-over-step" &&
                  !rules.HandOver(log,def,Report,Item).Ok && !rules.HandOver(log,def,Inspect,Item+1).Ok &&
                  rules.CompleteBlock(log,def,Report) == "not-ready" && p.Seq == 4 &&
                  p.ReportTradeConfirmed == 0 && !log.Completed.Contains(Quest), "No replay, talk, handover or early report at 4");
            modes.Add(new { mode=label, data=original ? "review" : "draft", onEntering3=before,
                             afterBareBaseId=after, blockedSequence=p.Seq });
        }
    }

    // Negative controls only. Never call Complete, grant, skill, inventory or class-change routines.
    foreach (var invalid in new[]{"talk","deliver-item"})
    {
        var variant = draft with { Steps=draft.Steps.Select(s=>s.Seq==4 ? s with {Type=invalid} : s).ToArray() };
        var rules = new QuestRules(new QuestCatalog([variant],new Dictionary<int,HashSet<int>>()));
        var log = new ClientQuestLog();
        log.Active[Quest] = new QuestProgress { Seq=4, AcceptJob=5 };
        var result = invalid == "talk" ? rules.Talk(log,variant,Inspect) : rules.HandOver(log,variant,Inspect,Item+1);
        Check(result.Entry?.Seq==255 && !log.Active[Quest].Counters.ContainsKey(Count),
              $"Unsafe mutation '{invalid}' can bypass inspection without the item");
        Check(rules.CompleteBlock(log,variant,Report) == "trade-first" &&
              !rules.HandOver(log,variant,Inspect,Item).Ok && !log.Completed.Contains(Quest),
              "Final receiver still requires separate confirmation");
    }
    // A synthetic, already-at-report row illustrates why enabling report trade alone is unsafe.
    {
        var rules = new QuestRules(new QuestCatalog([draft],new Dictionary<int,HashSet<int>>()));
        var log = new ClientQuestLog();
        log.Active[Quest] = new QuestProgress { Seq=255, AcceptJob=5 };
        Check(rules.CompleteBlock(log,draft,Report) == "trade-first" &&
              !rules.HandOver(log,draft,Inspect,Item).Ok && log.Active[Quest].ReportTradeConfirmed == 0,
              "Synthetic report requires the correct receiver");
        Check(rules.HandOver(log,draft,Report,Item+1).Ok && rules.CompleteBlock(log,draft,Report) == null &&
              log.Active[Quest].ReportTradeConfirmed == Report && !log.Completed.Contains(Quest),
              "Generic report can accept the wrong item and cannot prove ownership");
    }

    var payload = new { quest=Quest, scope="Review only, no registration or rewards", checks=results.Count,
        distinctAssertions=results.Distinct().Count(),
        stages=modes, correctedSeeds=new[]{3,4,255},
        npcTradeInfo=new[]{new {seq=4, actor=Inspect, item=Item, quantity=1, candidateScene=7},
                           new {seq=255, actor=Report, item=Item, quantity=1, candidateScene=9}},
        unsafeControls=new[]{"talk reaches 255 without item","deliver-item accepts wrong item at 4",
                             "generic report confirms a wrong item at 255"},
        open=new[]{"EObj placement and battle trigger","legitimate item source and carry",
                   "NPC and scene order including 6, 8, 11 and 12","trade receipts and reward confirmation"},
        live=false, ready=false };
    var report=JsonSerializer.Serialize(payload, new JsonSerializerOptions{WriteIndented=true})+"\n";
    File.WriteAllText(Path.Combine(output.FullName,"verified.json"),report);
    Console.WriteLine($"PASS {results.Count} offline checks. 66621 OPEN. No grants.");
}
