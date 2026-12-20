using System.Numerics;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;

internal static class ScholarHost
{
    const int Quest = 66633, Stone = 4550, Equipment = InvContainers.Equipped;
    const string Prefix = "scholar-host-";
    static int checks, serial;
    static readonly List<object> Evidence = [];
    static readonly (int Territory,int Npc,int Site,int Scene,Vector3 Feet)[] Sites = [
        (129,1000895,1673275,1,new(-335.744f,12.894f,1.388f)),
        (128,1006757,4254781,2,new(-4.45f,44.999f,-250.558f)),
        (137,1007835,4305741,4,new(-8.011f,40.635f,192.767f)),
        (137,1007836,4305751,9,new(31.373f,34.08f,222.775f)),
        (128,1006757,4254781,12,new(-4.45f,44.999f,-250.558f))];
    static void Need(bool ok, string why)
    {
        if (!ok) throw new InvalidDataException(why);
        checks++;
    }
    static void Event(string stage, object detail)
    {
        Evidence.Add(new { stage, detail });
        Console.WriteLine("SCH " + stage + " " + JsonSerializer.Serialize(detail));
    }
    static string? Kind(JsonObject o) => (string?)o["type"];
    static int Main(string[] args)
    {
        try
        {
            Run(args);
            return 0;
        }
        catch (Exception e)
        {
            Console.Error.WriteLine("FAIL scholar host " + e);
            return 1;
        }
    }

    static void Run(string[] args)
    {
        if (args.Length!=2 || args[1]!="source" && !System.Text.RegularExpressions.Regex.IsMatch(args[1], "^v2-[a-z0-9_]{8}$"))
            throw new InvalidOperationException("Use check.ps1 -Source or -Stage.");
        var root=Path.GetFullPath(args[0]);
        string Local(string p)=>Path.Combine(root,p);
        var output=new DirectoryInfo(Environment.CurrentDirectory);
        Need(output.Parent?.FullName==Path.GetFullPath(Local("work/e27/suite/results")) &&
            output.Name.StartsWith(Prefix,StringComparison.Ordinal) && Guid.TryParseExact(output.Name[Prefix.Length..],"N",out _) &&
            !output.Attributes.HasFlag(FileAttributes.ReparsePoint) &&
            !File.Exists(Path.Combine(output.FullName,"summary.json")), "new GUID output directory required");
        string? selection=Environment.GetEnvironmentVariable("OF_LOCAL_SERVICES");
        if (selection!=null)
        {
            // Use the same process-local selector as Program.Main without starting a listener.
            var services=typeof(Bridge).Assembly.GetType("Reimagined.OriginalFront.LocalServiceProfile",true)!;
            Need(selection=="systems" && Environment.GetEnvironmentVariable("OF_SOUL_CRYSTALS")==null &&
                Environment.GetEnvironmentVariable("OF_CLASS_CHANGE")==null &&
                services.GetMethod("Apply",BindingFlags.Static|BindingFlags.NonPublic)!.Invoke(null,null) is true,
                "systems profile");
        }
        Need(Environment.GetEnvironmentVariable("OF_SOUL_CRYSTALS")=="1" &&
            Environment.GetEnvironmentVariable("OF_CLASS_CHANGE")=="1" &&
            Environment.GetEnvironmentVariable("OF_QUEST_LOCK_INTERIM")=="0" &&
            Environment.GetEnvironmentVariable("OF_QUEST_TEST_AID")==null, "strict configuration");
        static string Digest(string path)
        {
            using var stream=File.OpenRead(path);
            return Convert.ToHexString(SHA256.HashData(stream)).ToLowerInvariant();
        }
        var inputs=new[] {"data/jobs/arcanist-starter.json", "data/jobs/job-quests.json",
            "data/jobs/generated/sch/actions.json","data/jobs/curated/sch.kit.json",
            "data/original-client/quests/playable.json"}.ToDictionary(rel=>rel,rel=>Digest(Local(rel)));
        string? release=null;
        if (args[1]!="source")
        {
            using var manifest=JsonDocument.Parse(File.ReadAllBytes(Local("work/e27/suite/"+args[1]+"/package/manifest.json")));
            release=manifest.RootElement.GetProperty("release").GetString();
            Need(release!=null,"stage release");
        }
        var catalog=JobData.LoadManifest(Local("data/jobs"));
        var items=ItemCatalog.Load(Local("data/original-client/items/items.json"));
        var starter=StarterData.Load(root);
        var rows=QuestCatalog.Load(Local("data/original-client/quests/playable.json"));
        var q=rows.Find(Quest)!;
        Need(q.Level==30 && q.Previous.Order().SequenceEqual([65997,66049]) &&
            q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,255]) &&
            q.Steps.Select(s=>s.TargetNpcs.Single()).SequenceEqual(Sites.Select(a=>a.Npc)) &&
            q.Rewards.Items.Single(i=>i.ItemId==Stone).Count==1, "existing quest row");
        Need(catalog.JobQuests.Any(j=>j.QuestId==Quest && j.SoulCrystalItemId==Stone &&
            j.TargetJobId=="SCH" && j.BaseJobId=="ACN" && j.RequiredLevel==30), "promotion source");
        Need(catalog.Ability("sch.adloquium").RequiredQuestId==Quest &&
            catalog.Ability("sch.succor").RequiredQuestId==66634, "SCH skill gate source");
        Event("source",new { id=q.Id,reachable=rows.Reachable(Quest),capabilities=q.Capabilities, clientPlayed=false });
        var learned=catalog.Ability("sch.adloquium");
        var scholar=catalog.Job("SCH");
        Need(learned.Category==AbilityCategory.Tactical && !learned.IsPoolAbility && !learned.UsesActiveSlot &&
            !learned.UsesPassiveSlot && !scholar.DraftPoolIds!.Contains(learned.Id) && learned.SourceActionIds.Contains(185),
            "185 must stay a non-draft tool");
        Need(!RunService.PermanentlyEligible(scholar,29,new HashSet<int>{Quest},learned) &&
            !RunService.PermanentlyEligible(scholar,35,new HashSet<int>(),learned) &&
            !RunService.PermanentlyEligible(catalog.Job("ACN"),35,new HashSet<int>{Quest},learned) &&
            RunService.PermanentlyEligible(scholar,30,new HashSet<int>{Quest},learned),
            "185 eligibility requires level, quest and job");
        var results = new List<object>();
        void Verify(string purpose, int level, int[] prerequisites, bool strayStone=false, string job="ACN")
        {
            string actor="scholar-"+purpose;
            string state=Path.Combine(output.FullName,purpose);
            Need(!Path.Exists(state),"fresh role required");
            Directory.CreateDirectory(state);
            string data=Path.Combine(state,"careers.json");
            Operation Op()=>new("scholar-test-"+ ++serial,Bridge.Owner,actor);
            // No copy of a player, no quest/object receipts imported.
            using (var setup=new RunService(catalog,data,CombatCapabilities.Supports,saveMode:SaveMode.Deferred)
                { OriginalKitRuns=true, OriginalSoulCrystals=true, QuestLockInterim=false })
            {
                setup.CreateCharacter(Op(),job);
                setup.GrantCareerExperience(Op(),job,Enumerable.Range(1,level-1).Sum(RunService.CareerExperienceToNext));
                setup.AttachItems(items,starter);
                setup.AttachQuests(rows);
                setup.QuestGrant(Op(),prerequisites);
                if (strayStone) Need(setup.GrantItem(Op(),Stone,1).Result.Accepted,"negative-only item fixture");
                Need(!setup.GetCharacter(Bridge.Owner,actor).Career.RewardedQuestIds.Contains(Quest),"prepaid");
            }
            var success=purpose is "promotion" or "skill-lock";
            string? earned=null, equipped=null, removed=null;
            long xp=0;
            for (int pass=0;pass<(success ? 4 : 1);pass++)
            {
                int area=pass switch {0=>129,1=>128,_=>137};
                if (pass==2 && purpose=="skill-lock")
                {
                    // This compatibility check runs only between closed bridge instances on the
                    // just-earned crystal. The legacy build and the real field use separate runs.
                    using var legacy=new RunService(catalog,data,CombatCapabilities.Supports,saveMode:SaveMode.Deferred)
                        { OriginalKitRuns=false, OriginalSoulCrystals=true, QuestLockInterim=false };
                    legacy.AttachItems(items,starter);
                    legacy.AttachQuests(rows);
                    var older=legacy.EnterFieldRun(Op(),"scholar-test","sch.foundation",1).Run!;
                    Need(!older.OriginalKit && older.JobId=="SCH" && older.Abilities.ContainsKey(learned.Id) &&
                        !older.Abilities.ContainsKey("sch.succor") && older.Abilities.ContainsKey("sch.ruin") &&
                        older.Abilities.ContainsKey("sch.physick"),"legacy foundation and tactical eligibility");
                    Need(legacy.EndFieldRun(Op(),older.Id).Run==null,"closed legacy compatibility run");
                    Event("legacy-foundation",new { purpose, action185=true, draft=false });
                }
                using var host=new Bridge(new Args(root,state,0,area,false,0,false,"Scholar probe",false)
                    { ExplicitTerritory=true });
                host.Load();
                host.Drain();
                Need(host.CharacterId==actor,"character identity");
                // Inspection only. Production operations all enter via Handle, except
                // positioning, which uses the host's own arrival helper.
                const BindingFlags flags=BindingFlags.Instance|BindingFlags.NonPublic;
                var runs=(RunService)typeof(Bridge).GetField("runs",flags)!.GetValue(host)!;
                Need(runs.OriginalSoulCrystals && runs.OriginalKitRuns && !runs.QuestLockInterim,"strict host settings");
                Career Person()=>runs.GetCharacter(Bridge.Owner,actor).Career;
                JsonObject[] Send(JsonObject message)
                {
                    host.Handle(message);
                    return host.Drain().Select(line=>JsonNode.Parse(line)!.AsObject()).ToArray();
                }
                JsonObject Reply(JsonObject message,string kind)
                {
                    var replies=Send(message);
                    var response=replies.Single(r=>Kind(r)==kind);
                    Need(message["ctx"]==null || (long?)message["ctx"]==(long?)response["ctx"],"correlation "+kind);
                    return response;
                }
                JsonObject Inv()=>Reply(new() { ["type"]="inv-sync" }, "inv");
                JsonObject Log()=>Reply(new() { ["type"]="quest-sync" }, "quest-state");
                static JsonObject[] Stones(JsonObject inv)=>inv["slots"]!.AsArray().Select(s=>s!.AsObject())
                    .Where(s=>(int)s["item"]! == Stone).ToArray();
                void Position(int index)
                {
                    var target=Sites[index];
                    var p=target.Feet;
                    var place=typeof(Bridge).GetMethod("ArriveTravel",flags)!;
                    Need(place.Invoke(host,[target.Territory,(double)p.X,(double)p.Y,(double)p.Z,0d,"scholar fixture"]) is true,
                        "fixture placement "+index);
                    host.Drain();
                    var loc=Person().TownLocation!;
                    var feet=host.StudyPlayerFeet() ?? new Vector3((float)loc.X,(float)loc.Y,(float)loc.Z);
                    Need(Vector3.Distance(feet,p)<4f,"fixture distance "+index);
                }
                JsonObject SendQuest(int index, bool expected, int? npc=null)
                {
                    var a=Sites[index];
                    int seq=index==4 ? 255 : index;
                    string action=index switch {0=>"accept",4=>"complete",_=>"talk"};
                    var message=new JsonObject {["type"]="quest-op",["ctx"]=(long)++serial,["op"]=action,["seq"]=seq,
                        ["questId"]=Quest,["territory"]=a.Territory,["npc"]=npc??a.Npc,["scene"]=a.Scene,["instance"]=a.Site,
                        ["choice"]=-1};
                    var answer=Reply(message,"quest-result");
                    string? reason=(string?)answer["reason"];
                    Need((bool?)answer["accepted"]==expected && (int?)answer["questId"]==Quest && (string?)answer["op"]==action,
                        $"{purpose} {action}/{seq} expected {expected} got {answer["accepted"]} reason {reason}");
                    if (!expected)
                    {
                        Need(answer["reward"]==null && !string.IsNullOrWhiteSpace(reason),"unexpected award");
                        Event("refused",new {purpose,action,seq,reason});
                    }
                    return answer;
                }
                void NoReward()
                {
                    var c=Person();
                    Need(!c.RewardedQuestIds.Contains(Quest) && !c.UnlockedJobs.Contains("SCH") &&
                        !c.QualifiedJobs.Contains("SCH") && !c.UnlockFlags.Contains("jobquest.66633") &&
                        !c.JobQuests.ContainsKey(Quest) && c.SelectedJobId==job,"premature SCH");
                    Need(Stones(Inv()).Length==(strayStone ? 1 : 0),"unearned stone");
                }
                void Paid(string active)
                {
                    var c=Person();
                    Need(c.RewardedQuestIds.Contains(Quest) && c.UnlockedJobs.Contains("SCH") &&
                        c.QualifiedJobs.Contains("SCH") && c.UnlockFlags.Contains("jobquest.66633") &&
                        c.JobQuests[Quest].Status=="completed" && c.SelectedJobId==active && !c.UnlockedJobs.Contains("SMN") &&
                        !c.Progress.ContainsKey("SCH") && c.Progress["ACN"].Experience==xp,"promotion ledger "+active);
                    var item=Stones(Inv()).Single();
                    Need((int)item["qty"]! == 1 && ((int)item["c"]! == Equipment)==(active=="SCH") &&
                        (active!="SCH" || (int)item["s"]! == 13),"stone count and position");
                }
                void Kit(string expected)
                {
                    var player=host.StudySnapshot()!.Actors.Single(a=>a.Id==actor);
                    var run=runs.GetCharacter(Bridge.Owner,actor).Run!;
                    var ability=catalog.Ability("sch.adloquium");
                    var sch=catalog.Job("SCH");
                    Event("binding",new { purpose,pass,expected,run.JobId,run.PermanentLevelAtEntry,ability.MinPermanentLevel,
                        ability.RequiredQuestId,ability.Category,ability.JobIds,ability.RequiresAny,ability.Replaces,
                        allowed=sch.AllowedSkillIds.Contains(ability.Id),core=sch.CoreAbilityIds.Contains(ability.Id),
                        role=sch.RequiredRoleAbilityIds.Contains(ability.Id), present=run.Abilities.ContainsKey(ability.Id),
                        questGatePresent=run.AbilityQuestsAtEntry.Contains(Quest),
                        eligibleForActualJob=RunService.PermanentlyEligible(catalog.Job(run.JobId),level,run.AbilityQuestsAtEntry,ability)});
                    Need(player.JobId==expected && player.Abilities.ContainsKey("sch.adloquium")== (expected=="SCH") &&
                        !player.Abilities.ContainsKey("sch.succor"),"field actions "+expected+" "+string.Join(",",player.Abilities.Keys));
                    Event("kit",new {purpose,pass,expected,level,action185=player.Abilities.ContainsKey("sch.adloquium"),
                        action186=player.Abilities.ContainsKey("sch.succor")});
                }
                void Change(bool on,int bag,int slot,int item,bool accepted,string? reason=null)
                {
                    var before=Inv().ToJsonString();
                    var message=new JsonObject {["type"]="inv-op",["op"]=on ? "exchange":"move",["ctx"]=(long)++serial,
                        ["srcC"]=on?bag:Equipment,["srcS"]=on?slot:13,["srcItem"]=item,["srcQ"]=1,
                        ["dstC"]=on?Equipment:bag,["dstS"]=on?13:slot,["dstItem"]=0,["dstQ"]=0};
                    var replies=Send(message);
                    var response=replies.Single(r=>Kind(r)=="inv-result");
                    Need((long?)response["ctx"]==serial && (bool?)response["accepted"]==accepted &&
                        (reason==null || (string?)response["reason"]==reason),"soul request "+response["reason"]);
                    if (!accepted)
                    {
                        Need(replies.All(r=>Kind(r) is not ("class-change" or "zone")) &&
                            Inv().ToJsonString()==before,"refused equip modified inventory or changed class");
                        return;
                    }
                    string target=on ? "SCH" : "ACN";
                    Need((string?)response["job"]==target && (int?)response["level"]==level &&
                        (bool?)response["equippedChanged"]==true,"inventory result "+target);
                    foreach (var kind in new[]{"class-change","zone","stats"})
                    {
                        var change=replies.Single(r=>Kind(r)==kind);
                        Need((string?)change["jobId"]==target && (int?)change["level"]==level,"wrong "+kind);
                    }
                    Paid(target);
                }
                var hello=Reply(new(){["type"]="hello"},"entered");
                string active=pass==2 ? "SCH" : job;
                Need((string?)hello["characterId"]==actor && (int?)hello["territory"]==area &&
                    (string?)hello["jobId"]==active && (int?)hello["level"]==level,"reopen "+purpose+" "+pass);
                var snapshot=Inv();
                Need((string?)snapshot["job"]==active && (int?)snapshot["level"]==level,"inventory class");
                if (pass==0)
                {
                    NoReward();
                    Position(0);
                    if (strayStone)
                    {
                        var s=Stones(snapshot).Single();
                        Change(true,(int)s["c"]!,(int)s["s"]!,Stone,false,"soul-job-locked");
                        NoReward();
                        Position(2);
                        Kit("ACN");
                        NoReward();
                        Event("stray-stone-rejected",new {purpose,level});
                        continue;
                    }
                    if (!success)
                    {
                        SendQuest(0,false);
                        NoReward();
                        Need(Log()["active"]!.AsArray().All(e=>(int?)e!["quest"]!=Quest),"denial leaves no active entry");
                        continue;
                    }
                    SendQuest(0,false,npc:Sites[1].Npc);
                    for (int k=0;k<4;k++)
                    {
                        if (k>0) Position(k);
                        if (k==1) SendQuest(4,false);
                        var result=SendQuest(k,true);
                        int next=k==3 ? 255 : k+1;
                        Need((int?)result["entry"]?["seq"]==next && result["reward"]==null,"progress "+k);
                        Need((int?)Log()["active"]!.AsArray().Single(e=>(int?)e!["quest"]==Quest)!["seq"]==next,"journal "+k);
                        NoReward();
                    }
                    Position(4);
                    SendQuest(4,false,npc:Sites[0].Npc);
                    NoReward();
                    var completed=SendQuest(4,true);
                    var item=completed["reward"]!["items"]!.AsArray().Single()!;
                    Need((bool?)completed["completeFlag"]==true && (bool?)completed["cleared"]==true &&
                        (int?)item["item"]==Stone && (int?)item["qty"]==1,"reward");
                    xp=Person().Progress["ACN"].Experience;
                    Paid("ACN");
                    Need(Log()["completed"]!.AsArray().Count(id=>(int?)id==Quest)==1,"completion");
                    earned=Inv().ToJsonString();
                    SendQuest(4,false);
                    Need(Inv().ToJsonString()==earned && Person().Progress["ACN"].Experience==xp,"no double pay");
                    Event("report",new {purpose,level,item=Stone,active="ACN",xp,siteFixture=true,battle83=false});
                }
                else if (pass==1)
                {
                    Need(snapshot.ToJsonString()==earned,"first reopen");
                    Paid("ACN");
                    SendQuest(4,false);
                    var s=Stones(snapshot).Single();
                    int bag=(int)s["c"]!,slot=(int)s["s"]!;
                    Change(true,bag,slot,Stone-1,false,"stale-source");
                    Paid("ACN");
                    Change(true,bag,slot,Stone,true);
                    equipped=Inv().ToJsonString();
                    Position(2);
                    Kit("SCH");
                    Paid("SCH");
                    Position(4);
                    Need(Inv().ToJsonString()==equipped,"gear unchanged on return");
                    Event("manual-equip",new {purpose,level,active="SCH",slot=13});
                }
                else if (pass==2)
                {
                    Need(snapshot.ToJsonString()==equipped,"equipped reopen");
                    Paid("SCH");
                    Kit("SCH");
                    var s=Stones(JsonNode.Parse(earned!)!.AsObject()).Single();
                    int bag=(int)s["c"]!,slot=(int)s["s"]!;
                    Change(false,bag,slot,Stone-1,false,"stale-source");
                    Paid("SCH");
                    Change(false,bag,slot,Stone,true);
                    Kit("ACN");
                    removed=Inv().ToJsonString();
                    Event("manual-remove",new {purpose,level,active="ACN"});
                }
                else
                {
                    Need(snapshot.ToJsonString()==removed,"removed reopen");
                    Paid("ACN");
                    Kit("ACN");
                    results.Add(new {purpose,level,strictGates=true,completed=Quest,count=1,fieldChanged=true,reopens=3});
                }
            }
        }
        Verify("promotion",30,[65997,66049]);
        Verify("skill-lock",35,[65997,66049]);
        Verify("no-class",30,[66049]);
        Verify("no-story",30,[65997]);
        Verify("low",29,[65997,66049]);
        Verify("wrong-class",30,[65997,66049],job:"THM");
        Verify("stray",30,[65997,66049],true);
        Verify("unpaid",30,[65997,66049,Quest],true);
        Verify("under-level-unpaid",29,[65997,66049,Quest],true);
        Need(inputs.All(pair=>Digest(Local(pair.Key))==pair.Value),"job or quest data changed during check");
        var summary=new { label=args[1], release, selection, inputs, checks, quest=Quest, forcedPositions=true, testedClient=false, testedTravel=false,
            testedBattle83=false, sourceReachable=rows.Reachable(Quest), results, events=Evidence };
        using var file=new FileStream(Path.Combine(output.FullName,"summary.json"),FileMode.CreateNew,FileAccess.Write);
        JsonSerializer.Serialize(file,summary,new JsonSerializerOptions{WriteIndented=true});
        Console.WriteLine("PASS scholar host "+checks+" checks, strict skills, position-assisted rules, no battle 83 or live client");
    }
}
