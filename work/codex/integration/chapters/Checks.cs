using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

internal static class Program
{
    private static int checks;
    private static void Expect(bool result, string name)
    {
        if (!result) throw new InvalidDataException(name);
        checks++;
    }

    private static void Reject(Action action, string name)
    {
        try { action(); }
        catch (InvalidDataException) { checks++; return; }
        throw new InvalidDataException(name);
    }

    private static int Main(string[] args)
    {
        try
        {
            Run(args[0], args[1]);
            Console.WriteLine($"CHAPTER CHECKS {checks}/{checks}");
            return 0;
        }
        catch (Exception e)
        {
            // A failing isolated probe must return a normal process error, not show a desktop exception.
            Console.Error.WriteLine($"CHAPTER CHECK FAILED after {checks}: {e.GetType().Name} {e.Message}");
            return 1;
        }
    }

    private static void Run(string project, string output)
    {
        foreach (var key in Environment.GetEnvironmentVariables().Keys.Cast<string>()
                     .Where(k => k.StartsWith("OF_", StringComparison.OrdinalIgnoreCase)).ToArray())
            Environment.SetEnvironmentVariable(key, null);
        var client = Path.Combine(project, "data", "original-client");
        var quests = Path.Combine(client, "quests");
        var file = Path.Combine(quests, "playable.json");
        var basic = QuestCatalog.Load(file);
        var p = new QuestSnapshot([], [], [], 50, "THM", 7);
        var before = JsonSerializer.Serialize(p);
        var zones = new HashSet<int>();
        var duties = new HashSet<int>();
        var core = ChapterReadiness.Load(project, basic, id => zones.Add(id), id => duties.Add(id));
        var off = core.Inspect(p, "THM");
        Expect(off.Total == 1035 && off.Registered == 143 && off.Checkable == 0 &&
               off.Completed == 0 && off.Active == 0, "base summary");
        Expect(off.Chapters.Select(c => c.Total).SequenceEqual([218,80,138,162,157,155,125]) &&
               off.Chapters.Select(c => c.Registered).SequenceEqual([106,37,0,0,0,0,0]), "version groups");
        Expect(off.Chapters.Sum(c => c.MissingScene) == 34 && off.Chapters.Sum(c => c.NeedsDuty) == 81 &&
               off.Chapters.Sum(c => c.MissingRegistration) == 892, "aggregate evidence");
        Expect(zones.Count == 320 && off.Chapters.All(c => c.MissingZone == 0), "one read per zone");
        Expect(duties.Count == 95 && off.Chapters.All(c => c.MissingDuty == 0), "one read per duty");
        Expect(off.Chapters[0].Next is {Quest:66130,Status:"blocked",Reasons:["scene-disabled"]}, "scene gate");
        Expect(core.Explain(p, "THM", -1) == null && core.Explain(p, "THM", int.MaxValue) == null, "unknown IDs");

        var all = ChapterReadiness.Load(project, basic, _ => true, _ => true);
        var none = ChapterReadiness.Load(project, basic, _ => false, _ => false);
        Environment.SetEnvironmentVariable("OF_SCENES_NEW", "1");
        foreach (var (job, start) in new[] { ("GLA",66130),("PGL",66130),("THM",66130),("MRD",65643),
                     ("ACN",65643),("ARC",65575),("LNC",65575),("CNJ",65575) })
        {
            var player = p with {Job = job, JobId = QuestCatalog.ClassJobIds[job]};
            var result = all.Inspect(player, job);
            Expect(result.Chapters[0].Next?.Quest == start, "origin route " + job);
            Expect(result.Checkable <= 1 && all.Explain(player, job, start)?.Status is "checkable" or "blocked",
                "one starting route " + job);
            var bad = all.Explain(player, job, start == 66130 ? 65643 : 66130)!;
            Expect(bad.Reasons.Contains("other-origin") && bad.Status == "blocked", "wrong origin " + job);
        }
        Expect(all.Explain(p, "THM", 66130)?.Status == "checkable" &&
               none.Explain(p, "THM", 66130) is {Status:"blocked",MissingZones:[182]}, "zone check");
        Expect(all.Explain(p, "THM", 66105)!.Reasons.Contains("class"), "wrong starter variant");
        Expect(all.Explain(p with { JobId = 26 }, "THM", 66130)!.Reasons.Contains("job-unknown") &&
               all.Inspect(p,"OTHER").Checkable == 0, "invalid selection");
        var started = new QuestEntry(0, 66130, 255, 0, 7, [], new());
        var active = p with { Active = [started] };
        Expect(all.Inspect(active,"THM") is {Active:1,Completed:0,Checkable:0} a &&
               a.Chapters[0].Next is {Quest:66130,Status:"active"}, "current active comes first");
        var complete = p with {Completed=[66130, 900000]};
        Expect(all.Inspect(complete,"THM") is {Completed:1,Active:0} &&
               all.Explain(complete,"THM",66130) is { Status: "completed" }, "only MSQ credit");
        Expect(all.Explain(complete,"THM",66106)!.MissingPrerequisites.Length == 0, "predecessor done");
        var full = p with {Active=Enumerable.Range(0,30).Select(i=>started with { Slot=i, Quest=900000+i }).ToList()};
        Expect(all.Explain(full,"THM",66130)!.Reasons.Contains("quest-log-full"), "use real log capacity");
        Expect(all.Explain(p,"THM",65781) is {AnyPrerequisite:true,MissingPrerequisites:[66209,66210],
            RequiredDuties:[4],Registered:false}, "OR prerequisite");
        Expect(all.Explain(p with {Completed=[66210]},"THM",65781) is {MissingPrerequisites:[],Status:"blocked"},
            "OR does not grant registration");
        Expect(all.Explain(p with {Completed=[66322]},"THM",66335) is {AnyPrerequisite:false,MissingPrerequisites:[66323]},
            "AND prerequisite");
        var withAliases = new QuestCatalog(basic.Quests.Values, new Dictionary<int,HashSet<int>> { [66323]=[900101] });
        var aliases = ChapterReadiness.Load(project, withAliases, _ => true, _ => true);
        Expect(aliases.Explain(p with {Completed=[66322,900101]},"THM",66335) is {MissingPrerequisites:[]},
            "registry aliases");
        Expect(none.Explain(p,"THM",70057) is {Battles:[5060],RequiredDuties:[],Registered:false}, "battle not a dungeon");
        Expect(none.Explain(p,"THM",70058) is {RequiredDuties:[16,830],MissingDuties:[16,830]}, "two ARR entries");
        Expect(none.Explain(p,"THM",70907) is {RequiredDuties:[1028,1061],MissingDuties:[1028,1061]}, "7.3 order");
        Expect(none.Explain(p,"THM",67881) is {DutyReferences:[60],RequiredDuties:[]}, "unlinked duty reference");
        Expect(none.Explain(p,"THM",68025) is {DutyReferences:[59,243],RequiredDuties:[243]}, "one repeated reference");
        Expect(none.Explain(p,"THM",68068) is {DutyReferences:[263,243],RequiredDuties:[263]}, "second repeated reference");
        Expect(none.Explain(p,"THM",68089) is {DutyReferences:[247,242,239],RequiredDuties:[247,239]},
            "mixed duty references");
        var last = none.Explain(p, "THM", 70907)!;
        last.RequiredDuties[0] = last.DutyReferences[0] = last.MissingDuties[0] = last.MissingPrerequisites[0] = 1;
        Expect(none.Explain(p,"THM",70907) is {RequiredDuties:[1028,1061],DutyReferences:[1028,1061],
            MissingDuties:[1028,1061]} restored && restored.MissingPrerequisites[0] != 1, "detached arrays");
        Expect(none.Explain(p,"THM",67982)!.MissingZones.Contains(612) &&
               none.Explain(p,"THM",67982)!.Reasons.Contains("not-registered"), "zone evidence");
        Expect(none.Explain(p,"THM",66347) is {Status:"blocked",Battles:[59]}, "unproven battle stays blocked");

        // Read the existing optional definition without starting an application or initializing any player store.
        var scratch = Path.Combine(output, "checks");
        Directory.CreateDirectory(scratch);
        var isolated = Path.Combine(scratch, "registry.json");
        var copy = new JsonObject { ["quests"] = new JsonArray(JsonNode.Parse(
            File.ReadAllBytes(Path.Combine(quests,"trial","65781.json")))) };
        File.WriteAllText(isolated, copy.ToJsonString());
        var route = QuestCatalog.LoadTrial(isolated, file).Find(65781)!;
        var trial = basic.WithIsolatedTrial(route);
        var waiting = p with {Completed = [66210]};
        Environment.SetEnvironmentVariable("OF_DUTY","1");
        var withDuty = ChapterReadiness.Load(project, trial, _ => true, id => id == 4);
        var noDuty = ChapterReadiness.Load(project, trial, _ => true, _ => false);
        Expect(withDuty.Explain(waiting,"THM",65781) is {Registered:true,Status:"checkable",Reasons:[]}, "registered duty");
        Expect(noDuty.Explain(waiting,"THM",65781) is {Status:"blocked",MissingDuties:[4]}, "field check");
        var drift = basic.WithIsolatedTrial(route with {Level=1});
        Expect(ChapterReadiness.Load(project, drift, _ => true, _ => true)
            .Explain(waiting,"THM",65781)!.Reasons.Contains("definition-mismatch"), "catalog mismatch");

        Environment.SetEnvironmentVariable("OF_E27_EXPANSION_NPCS","1");
        Environment.SetEnvironmentVariable("OF_EXPANSION_SCENE_PROOF","1");
        const string prior = "67125,67127,67132,67136,67178,67778,67891,69546,69549,69550,70062";
        const string list = "67125,67127,67132,67136,67149,67178,67778,67891,69546,69549,69550,70062";
        var items = ItemCatalog.Load(Path.Combine(client,"items","items.json"));
        var adv = p with {Level=80, Completed=[69548]};
        var eligible = p with { Level=52, Completed=[67148] };
        ExpansionQuestTrials Routes(string selection, bool map=true, bool scenes=true, bool supply=false) =>
            ExpansionQuestTrials.Load(basic, project, selection, scenes, id => id != 398 || map, items, _ => { },supply);
        Expect(ExpansionQuestTrials.RequestsTerrain398(list) && !ExpansionQuestTrials.RequestsTerrain398(prior)
            && !ExpansionQuestTrials.RequestsTerrain398("67149,67149"), "398 map selection");
        var closed = Routes(list);
        var eleven = ChapterReadiness.Load(project, closed.Catalog, id => id != 398, _ => false);
        Expect(eleven.Inspect(adv,"THM").Registered == 154 && closed.Routes.Count == 11 &&
            !closed.Routes.ContainsKey(67149), "398 switch off retains eleven");
        Expect(eleven.Explain(eligible, "THM", 67149) is {Registered:false,Status:"blocked",MissingZones:[398]} absent &&
            absent.Reasons.Contains("not-registered"), "398 absent from both tables");
        Environment.SetEnvironmentVariable("OF_E27_HW_398","1");
        var missingMap = Routes(list, map:false);
        Expect(missingMap.Routes.Count == 11 && !missingMap.Routes.ContainsKey(67149), "398 absent from terrain");
        Expect(Routes(prior).Catalog.Find(67149) == null, "no automatic registration");
        Expect(Routes("67149", scenes:false).Catalog.Find(67149) == null, "398 missing scene switch");
        Environment.SetEnvironmentVariable("OF_E27_EXPANSION_NPCS","0");
        Expect(Routes("67149").Catalog.Find(67149) == null, "398 missing NPC switch");
        Environment.SetEnvironmentVariable("OF_E27_EXPANSION_NPCS","1");
        Environment.SetEnvironmentVariable("OF_EXPANSION_SCENE_PROOF","0");
        Expect(Routes(list).Routes.Count==10,"unassigned scenes never use incomplete dialogue");
        Environment.SetEnvironmentVariable("OF_EXPANSION_SCENE_PROOF","1");
        var er = Routes(list);
        var loaded = ChapterReadiness.Load(project, er.Catalog, _ => true, _ => false);
        var summary = loaded.Inspect(adv,"THM");
        Expect(summary.Registered == 155 && summary.Chapters.Select(x => x.Registered).SequenceEqual([106,37,8,0,3,1,0]),
            "twelve expansion registrations including optional terrain");
        Expect(loaded.Explain(eligible, "THM", 67149) is
            { Registered:true, Status:"checkable", Version:"3.x", MissingZones:[], MissingPrerequisites:[], Reasons:[] },
            "398 loaded and eligible");
        Expect(loaded.Explain(eligible with { Level=51 }, "THM", 67149) is {Status:"blocked"} tooEarly &&
            tooEarly.Reasons.Contains("level"), "398 minimum level");
        Expect(loaded.Explain(adv, "THM", 67149) is { Status:"blocked", MissingPrerequisites:[67148] },
            "398 does not waive 67148");
        var lostTerrain = ChapterReadiness.Load(project, er.Catalog, id => id != 398, _ => false);
        Expect(lostTerrain.Explain(eligible, "THM", 67149) is { Registered:true,Status:"blocked",MissingZones:[398] },
            "398 cannot be recommended without a current map");
        Expect(loaded.Inspect(eligible, "THM").Chapters[2].Next is { Quest:67149,Status:"checkable" } &&
            loaded.Inspect(eligible with {Completed=[67148,67149]}, "THM").Chapters[2].Next?.Quest != 67149,
            "398 advances only on recorded completion");
        Expect(loaded.Explain(adv, "THM", 69549) is {Status:"checkable"} &&
               loaded.Explain(adv, "THM", 69550) is {Status:"blocked", MissingPrerequisites:[69549]}, "expansion order");
        var next = adv with { Completed=[69548,69549]};
        Expect(loaded.Explain(next,"THM",69550) is {Status:"checkable"}, "unlock follow-up");
        foreach (var id in list.Split(',').Select(int.Parse))
            Expect(!loaded.Explain(adv,"THM",id)!.Reasons.Contains("definition-mismatch"), "expansion matching " + id);
        const string actions = list+",67122,67129";
        Expect(Routes(actions).Routes.Count==12,"missing action switches do not disturb the dialogue selection");
        foreach (var flag in new[]{"OF_QUEST_ITEM_RECEIPTS","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_VARS","OF_QUEST_EMOTE"})
            Environment.SetEnvironmentVariable(flag,"1");
        var extra=Routes(actions);
        var interactive=ChapterReadiness.Load(project, extra.Catalog,_=>true,_=>false);
        var fourteen=interactive.Inspect(adv,"THM");
        Expect(extra.Routes.Count==14 && fourteen.Registered==157 &&
            fourteen.Chapters.Select(x=>x.Registered).SequenceEqual([106,37,10,0,3,1,0]),"two extra interactive routes");
        foreach (var (id,previous) in new[]{(67122,67121),(67129,67128)})
        {
            Expect(interactive.Explain(adv,"THM",id) is { Registered:true,Status:"blocked" } missing &&
                missing.MissingPrerequisites.SequenceEqual([previous]),"missing interaction predecessor "+id);
            Expect(interactive.Explain(adv with {Completed=[previous]}, "THM",id) is
                { Registered:true,Status:"checkable",Reasons:[] },"preflight only "+id);
            Expect(interactive.Explain(adv with {Completed=[previous],Level=49}, "THM",id) is
                { Status:"blocked" } low && low.Reasons.Contains("level"),"interaction level "+id);
        }
        const string fieldActions = actions+",67121,67128";
        string[] fieldFlags = ["OF_HW_SUPPLY_397","OF_HW_PATROL_401","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_EVENT_ENEMIES"];
        foreach (var flag in fieldFlags) Environment.SetEnvironmentVariable(flag,"1");
        Expect(Routes(fieldActions).Routes.Count==15,"supply still needs confirmed spawns");
        var fieldPack = Routes(fieldActions, supply:true);
        var fieldIndex = ChapterReadiness.Load(project,fieldPack.Catalog,_=>true,_=>false);
        var sixteen = fieldIndex.Inspect(adv,"THM");
        Expect(fieldPack.Routes.Count==16 && sixteen.Registered==159 &&
            sixteen.Chapters.Select(x=>x.Registered).SequenceEqual([106,37,12,0,3,1,0]),"two field trials");
        foreach (var (id,previous) in new[]{(67121,67120),(67128,67127)})
        {
            Expect(fieldIndex.Explain(adv,"THM",id) is { Registered:true,Status:"blocked" } priorField &&
                priorField.MissingPrerequisites.SequenceEqual([previous]),"missing field predecessor "+id);
            Expect(fieldIndex.Explain(adv with {Completed=[previous]},"THM",id) is
                { Registered:true,Status:"checkable",Reasons:[] },"field preflight "+id);
            Expect(fieldIndex.Explain(adv with {Completed=[previous],Level=49},"THM",id) is
                {Status:"blocked"} fieldLow && fieldLow.Reasons.Contains("level"),"field level "+id);
        }
        foreach (var flag in fieldFlags) Environment.SetEnvironmentVariable(flag,null);
        foreach (var flag in new[]{"OF_QUEST_ITEM_RECEIPTS","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_VARS","OF_QUEST_EMOTE"})
            Environment.SetEnvironmentVariable(flag,null);
        // ExpansionQuestBridge validates category 142 against the actual item table.
        // Do not recommend a battle-only quest to a crafter when OF_DOH makes that a known job.
        Environment.SetEnvironmentVariable("OF_DOH", "1");
        var jobs = QuestCatalog.ClassJobIds;
        Expect(jobs.Count == 30 && jobs.Keys.Count(k => !items.CategoryAllows(142, k)) == 11,
            "registered class matrix");
        using var sheet = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(client,"items","items.json")));
        var categories = sheet.RootElement.GetProperty("classJobCategories");
        var sheetJobs = categories.GetProperty("1").GetProperty("jobs").EnumerateArray()
            .Select(x => x.GetString()!).ToArray();
        Expect(sheetJobs.Length == 42 && sheetJobs.Distinct().Count() == 42, "all sheet jobs");
        foreach (var (id, category, allowed) in new[] { (66130,1,42), (66131,130,41), (66711,142,30) })
        {
            var def = er.Catalog.Find(id)!;
            var group = categories.GetProperty(category.ToString());
            var expected = group.GetProperty("jobs").EnumerateArray().Select(x => x.GetString()!).ToHashSet();
            Expect(def.StartClassJobId == 0 && def.CategoryName == group.GetProperty("nameTc").GetString() &&
                expected.Count == allowed && expected.IsSubsetOf(sheetJobs), $"unrestricted starter category {category}");
            foreach (var job in sheetJobs)
                Expect(QuestRules.ClassAllows(def, job, 7) == expected.Contains(job) &&
                    items.CategoryAllows(category, job) == expected.Contains(job), $"sheet class {category}/{job}");
        }
        Expect(QuestRules.ClassAllows(basic.Find(66104)!, "THM", 1) &&
            !QuestRules.ClassAllows(basic.Find(66104)!, "THM", 7), "original starter remains fixed");
        foreach (int id in new[] {66131,66711,67149})
            Expect(!QuestRules.ClassAllows(er.Catalog.Find(id)!, "BLU", 7) &&
                !QuestRules.ClassAllows(er.Catalog.Find(id)!, "unknown", 7), $"restricted or unknown job {id}");
        var jobCatalog = JobData.LoadManifest(Path.Combine(project,"data","jobs"));
        var jobQuests = jobCatalog.JobQuests.Where(j => j.Kind is "class" or "job" or "promotion")
            .Select(j => j.QuestId).ToHashSet();
        Expect(jobQuests.Count > 0 && QuestRules.CategoryJobs.Values.Any(j => j.Contains("PGL")),
            "specific job categories and promotion data present");
        var chapters = er.Catalog.Quests.Values.Where(q => loaded.Explain(p,"THM",q.Id) != null).ToArray();
        Expect(chapters.Length == summary.Registered, "all registered chapters cross-checked");
        foreach (var q in chapters)
            Expect(!QuestRules.CategoryJobs.ContainsKey(q.CategoryName) && !jobQuests.Contains(q.Id),
                $"MSQ does not trigger job quest restrictions {q.Id}");
        Console.WriteLine($"CATEGORY sheet={sheetJobs.Length} groups=3 msq={chapters.Length} jobQuestOverlaps=0");
        var gates = er.Catalog.Quests.Values.Where(q => q.CategoryName == er.Catalog.Find(67149)!.CategoryName &&
            loaded.Explain(p, "THM", q.Id) != null).ToArray();
        Expect(gates.Length == 49 && gates.All(g => g.StartClassJobId == 0), "battle-only MSQ categories");
        int divergent = 0, offers = 0;
        foreach (var q in gates)
        {
            foreach (var (job, jobId) in jobs)
            {
                bool permitted = items.CategoryAllows(142, job);
                var character = p with { Level=100, Job=job, JobId=jobId, Completed=q.Previous.ToList() };
                var eligibility = loaded.Explain(character,"THM",q.Id)!;
                if (!permitted && eligibility.Status == "checkable") offers++;
                if (eligibility.Reasons.Contains("class") == permitted) divergent++;
            }
        }
        Console.WriteLine($"CATEGORY 142 rows={gates.Length} jobs={jobs.Count} mismatches={divergent} wrongOffers={offers}");
        Expect(divergent == 0 && offers == 0, "chapter and actual item category checks agree");
        foreach (var (id, category) in new[] { (66130,1), (66131,130) })
            foreach (var (job, jobId) in jobs)
            {
                var def = er.Catalog.Find(id)!;
                var character = p with { Level=100, Job=job, JobId=jobId, Completed=def.Previous.ToList() };
                Expect(loaded.Explain(character,"THM",id)!.Reasons.Contains("class") != items.CategoryAllows(category,job),
                    $"unrelated category {category} preserved");
            }
        Environment.SetEnvironmentVariable("OF_DOH", null);
        Expect(JsonSerializer.Serialize(p) == before && basic.Quests.Count == 189, "no snapshot or catalog mutation");
        var outputJson = JsonSerializer.Serialize(loaded.Inspect(next,"THM"));
        Expect(!outputJson.Contains("THM") && !outputJson.Contains("Owner") && !outputJson.Contains("Character") &&
            !outputJson.Contains("Inventory") && !outputJson.Contains("Flags"), "report privacy");

        Reject(() => all.Inspect(p with { Completed=[66130,66130] }, "THM"), "duplicated completion");
        Reject(() => all.Inspect(active with { Completed=[66130] }, "THM"), "active and completed");
        Reject(() => all.Inspect(p with { Active=[started,started with { Quest=66105 }] }, "THM"), "slot overlap");
        Reject(() => all.Inspect(p with { Active=[started,started with { Slot=1 }] }, "THM"), "duplicate active");
        Reject(() => all.Inspect(p with { Active=[started with { Slot=30 }] }, "THM"), "slot out of bounds");
        Reject(() => all.Inspect(p with { Active=[started with { Seq=256 }] }, "THM"), "step out of bounds");
        Reject(() => all.Inspect(p with { Level=0 }, "THM"), "bad level");

        var alternatives = JsonNode.Parse(File.ReadAllBytes(Path.Combine(project,"data","story","msq","chain.json")))!
            ["alternativeGroups"]!.AsObject();
        int pairs = 0;
        foreach (var group in alternatives)
        {
            var members = group.Value!.AsArray().Select(x => x!.GetValue<int>()).ToArray();
            foreach (int picked in members)
            {
                foreach (int other in members.Where(i => picked != i))
                {
                    var withChoice = p with { Completed = [picked] };
                    var pendingChoice = p with { Active = [started with { Quest = picked }] };
                    Expect(all.Explain(withChoice, "THM", other)!.Reasons.Contains("other-choice") &&
                        all.Explain(pendingChoice, "THM", other)!.Reasons.Contains("other-choice"),
                        $"exclusive options {picked} {other}");
                    pairs++;
                }
            }
        }
        Expect(pairs == 28, "verified alternatives");
        var late = all.Inspect(p with { Completed=[70058] }, "THM");
        Expect(late is { Completed:1, Checkable:1 } && late.Chapters[0] is {Next:null, Checkable:0} &&
            late.Chapters[1].Next is {Quest:66711,Status:"checkable"}, "no old city recommendations / no inferred credit");
        var skipped = all.Explain(p with { Completed=[70058] }, "THM", 66130)!;
        Expect(skipped.Status == "blocked" && skipped.Reasons.Contains("prior-uncredited"), "uncredited earlier row");
        var interrupted = all.Inspect(active with { Completed=[70058] }, "THM");
        Expect(interrupted.Chapters[0].Next is {Quest:66130,Status:"active"}, "active remains visible");
        var lastChapter = all.Inspect(p with { Completed=[70909] }, "THM");
        Expect(lastChapter.Completed == 1 && lastChapter.Chapters.All(c => c.Next == null),
            "terminal history cannot recommend old branches");

        var source = Path.Combine("work","codex","integration","chapters","index.json");
        var badPath = Path.Combine(scratch,source);
        Directory.CreateDirectory(Path.GetDirectoryName(badPath)!);
        var index = File.ReadAllText(Path.Combine(project,source)).Replace("\r\n","\n");
        File.WriteAllText(badPath,index.Replace("\n","\r\n"));
        Expect(ChapterReadiness.Load(scratch,basic,_=>true,_=>true).Inspect(p,"THM").Total == 1035,"line endings");
        File.WriteAllText(badPath,index.Replace("70907","70909"));
        Reject(() => ChapterReadiness.Load(scratch,basic,_=>true,_=>true), "changed index");
        File.WriteAllText(badPath,"{}");
        Reject(() => ChapterReadiness.Load(scratch,basic,_=>true,_=>true), "empty index");
        File.WriteAllText(badPath,new string(' ',256001));
        Reject(() => ChapterReadiness.Load(scratch,basic,_=>true,_=>true), "oversize index");

        var data = JsonNode.Parse(index)!["rows"]!.AsArray();
        foreach (var row in data)
        {
            int id = row!["id"]!.GetValue<int>();
            var info = none.Explain(p,"THM",id)!;
            Expect(info.Quest == id && info.Registered == basic.Quests.ContainsKey(id) &&
                   !info.Reasons.Contains("definition-mismatch") && info.Status == "blocked" &&
                   info.Reasons.Contains("zone-missing"), "per-row consistency " + id);
        }
    }
}
