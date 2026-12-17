using System.Text.Json;
using Reimagined.Runs;

var project = Path.GetFullPath(args[0]);
var jobs = Path.Combine(project, "data", "jobs");
var catalog = SkillCatalog.Load(Path.Combine(jobs, "blackmage-v31.json"), new[]
{
    "conjurer-starter.json", "marauder-starter.json", "archer-starter.json", "job-promotions.json", "job-quests.json", "quest-rewards.json"
}.Select(name => Path.Combine(jobs, name)).ToArray());

// Seed only a disposable character already created through the normal API.
// The caller supplies the test directory, authenticated owner, character and target job.
if (args is [_, "seed", var statePath, var ownerId, var characterId, var jobId])
{
    var target = catalog.JobQuestIndex.Single(row => row.JobId == jobId && row.Playable);
    var fixture = new Journey(catalog, statePath, ownerId, characterId);
    fixture.Prepare(target, false);
    Console.WriteLine($"Ready for quest {target.QuestId} through its native issuer {target.Issuer.Id}.");
    return;
}

var result = new List<object>();
var temp = Directory.CreateTempSubdirectory("reimagined-job-quests-");
try
{
    foreach (var target in catalog.JobQuestIndex)
    {
        var job = catalog.JobQuests.Single(q => q.QuestId == target.QuestId);
        var file = Path.Combine(temp.FullName, target.JobId + ".json");
        var test = new Journey(catalog, file, "owner", "pupil");
        var baseIsPlayable=catalog.Jobs.Any(j=>j.Id==job.BaseJobId && j.StartingTownId!=null);
        test.Service.CreateCharacter(test.Operation(), baseIsPlayable ? job.BaseJobId : "THM");
        test.Prepare(target, true);
        test.Complete(job);
        var recovered = new RunService(catalog, file).GetCharacter("owner", "pupil").Career;
        Check(recovered.QualifiedJobs.Contains(target.JobId) && recovered.OwnedEquipment.Contains("soul." + target.SoulCrystalItemId));
        Check(recovered.JobQuests[target.QuestId].Status == "completed" && recovered.UnlockedJobs.Contains(target.JobId) == target.Playable);
        if (target.Playable)
        {
            Check(recovered.Equipment["soul"] == "soul." + target.SoulCrystalItemId && recovered.SelectedJobId == target.JobId);
            test.Service.SelectJob(test.Operation(),job.BaseJobId);
            Check(!test.Service.GetCharacter("owner","pupil").Career.Equipment.ContainsKey("soul"));
            test.Service.SelectJob(test.Operation(),target.JobId);
            if (target.JobId=="BLM")
            {
                var fixedItem=catalog.NativeItems.Single(i=>i.Id=="item.2106");
                Check(recovered.Inventory[fixedItem.Id]==1 && recovered.Wardrobe.Contains(fixedItem.Id));
                var equipped=test.Service.Equip(test.Operation(),fixedItem.AsEquipment()).Career;
                Check(equipped.Equipment["weapon"]==fixedItem.Id);
                var options=catalog.QuestRewards.Single(q=>q.QuestId==65883).Options;
                var selected=options.First(r=>r.ItemKey.StartsWith("item.2655."));
                Check(recovered.PendingRewardChoices.Contains(65883));
                Reject("invalid-quest-reward",()=>test.Service.ClaimQuestOption(test.Operation(),65883,fixedItem.Id));
                var choose=test.Operation();
                var prize=test.Service.ClaimQuestOption(choose,65883,selected.ItemKey).Career;
                Check(!prize.PendingRewardChoices.Contains(65883) && prize.Wardrobe.Contains(selected.ItemKey));
                Check(test.Service.ClaimQuestOption(choose,65883,selected.ItemKey).Career.Inventory[selected.ItemKey]==selected.Quantity);
                Reject("quest-reward-unavailable",()=>test.Service.ClaimQuestOption(test.Operation(),65883,options[0].ItemKey));
                var restored=test.Service.ApplyAppearance(test.Operation(),"head",selected.ItemKey).Career;
                Check(restored.WornAppearances["head"]==selected.ItemKey && restored.Equipment["weapon"]==fixedItem.Id);
                Check(!test.Service.ApplyAppearance(test.Operation(),"head",null).Career.WornAppearances.ContainsKey("head"));
                var wrong=catalog.NativeItems.Single(i=>i.Id=="item.1750");
                test.Service.GrantEquipment(test.Operation(),wrong.Id);
                Check(!wrong.AsEquipment().SupportsJob("BLM") && wrong.AsEquipment().SupportsJob("WAR"));
                Check(test.Service.Equip(test.Operation(),wrong.AsEquipment()).Career.Equipment["weapon"]==wrong.Id);
                test.Service.SelectJob(test.Operation(),"THM");
                Check(test.Service.SelectJob(test.Operation(),"BLM").Career.Equipment["weapon"]==wrong.Id);
            }
            var build = catalog.Builds.First(b => b.JobIds.Contains(target.JobId));
            var entered = test.Service.EnterRun(test.Operation(), new("after-promotion", 30, ["boss"]), build.Id, 72).Run!;
            Check(entered.JobId == target.JobId && entered.Abilities.Count > 0 && entered.PermanentLevelAtEntry >= 30);
            if (target.JobId=="BRD")
                Check(build.Id=="brd.foundation" && entered.Abilities.ContainsKey("brd.mages_ballad") &&
                    entered.Abilities.ContainsKey("arc.heavy_shot") && recovered.JobQuests[66621].HeldEventItemId==0);
        }
        else
            Reject("job-locked", () => test.Service.SelectJob(test.Operation(), target.JobId));
        result.Add(new {target.JobId, target.QuestId, target.SoulCrystalItemId, target.Playable, completed = recovered.JobQuests.Count});
        Console.WriteLine($"PASS {target.JobId} {target.QuestId}");
    }
    Check(result.Count == 22);
    var original=SkillCatalog.Load(Path.Combine(jobs,"blackmage-v31.json"),new[]{"conjurer-starter.json","marauder-starter.json",
        "archer-starter.json","job-promotions.json","job-quests.json","quest-rewards.json"}.Select(n=>Path.Combine(jobs,n)).ToArray());
    var indexBard=original.JobQuests.FindIndex(q=>q.QuestId==66621);
    var priorBard=original.JobQuests[indexBard] with {QualificationOnly=true,RequiredActions=3,ObjectiveSteps=null,TurnInEventItemId=0};
    original.JobQuests[indexBard]=priorBard;
    var oldBard=original.JobQuestIndex.Single(row=>row.JobId=="BRD");
    foreach (var completed in new[]{false,true})
    {
        var path=Path.Combine(temp.FullName,"legacy-bard-"+completed+".json");
        var legacyBard=new Journey(original,path,"local","archer");
        legacyBard.Service.CreateCharacter(legacyBard.Operation(),"ARC");
        legacyBard.Prepare(oldBard,false);
        if (completed) legacyBard.Complete(priorBard);
        else
        {
            legacyBard.Service.AcceptJobQuest(legacyBard.Operation(),66621,priorBard.Issuer.Id);
            var oldRun=legacyBard.Service.EnterRun(legacyBard.Operation(),new("legacy-practice",1,["boss"]),"arc.foundation",14).Run!;
            for(var i=0;i<3;i++) legacyBard.Service.RecordJobPractice(legacyBard.Operation(),66621,oldRun.Id);
            legacyBard.Service.RecordBossDefeat(legacyBard.Operation(),"boss");
            legacyBard.Service.SettleRun(legacyBard.Operation(),oldRun.Id);
        }
        var migrated=new RunService(catalog,path);
        var restored=migrated.GetCharacter("local","archer").Career;
        Check(restored.SelectedJobId=="ARC" && restored.UnlockedJobs.Contains("BRD")==completed);
        if(completed) Check(migrated.SelectJob(legacyBard.Operation(),"BRD").Career.Equipment["soul"]=="soul.4546");
        else
        {
            Check(restored.JobQuests[66621].Status=="active" && restored.JobQuests[66621].StepIndex==0);
            Reject("job-quest-not-ready",()=>migrated.FinishJobQuest(legacyBard.Operation(),66621,priorBard.Receiver.Id));
        }
    }
    var sharedTown=new Journey(catalog,Path.Combine(temp.FullName,"same-city.json"),"forest-owner","healer");
    sharedTown.Service.CreateCharacter(sharedTown.Operation(),"CNJ");
    sharedTown.Service.GrantEquipment(sharedTown.Operation(),"starter.cnj.cane");
    sharedTown.Service.Equip(sharedTown.Operation(),"weapon","starter.cnj.cane");
    var guild=catalog.JobQuests.Single(q=>q.QuestId==65717);
    Reject("armoury-not-unlocked",()=>sharedTown.Service.AcceptJobQuest(sharedTown.Operation(),guild.QuestId,guild.Issuer.Id));
    sharedTown.Service.GrantCareerExperience(sharedTown.Operation(),"CNJ",4500);
    foreach (var id in new[]{65558,65584,65627,65717,65667,65755})
        sharedTown.Complete(catalog.JobQuests.Single(q=>q.QuestId==id));
    var secondClass=sharedTown.Service.GetCharacter("forest-owner","healer").Career;
    Check(secondClass.SelectedJobId=="ARC" && secondClass.OriginalClass=="CNJ" && secondClass.Equipment["weapon"]=="item.1889");
    var visitorAxe=catalog.NativeItems.Single(i=>i.Id=="item.1749").AsEquipment();
    var advancedAxe=catalog.NativeItems.Single(i=>i.Id=="item.1768").AsEquipment();
    Reject("equipment-unavailable",()=>sharedTown.Service.Equip(sharedTown.Operation(),visitorAxe));
    var trial=sharedTown.Service.EnterRun(sharedTown.Operation(),new("collection",1,["boss"]),"arc.foundation",3).Run!;
    sharedTown.Service.AwardEnemyLoot(sharedTown.Operation(),[new(advancedAxe.Id,true),new(visitorAxe.Id,true)]);
    sharedTown.Service.RecordBossDefeat(sharedTown.Operation(),"boss");
    sharedTown.Service.SettleRun(sharedTown.Operation(),trial.Id);
    var collected=sharedTown.Service.GetCharacter("forest-owner","healer").Career;
    Check(collected.OwnedEquipment.Contains(advancedAxe.Id) && collected.Inventory[advancedAxe.Id]==1);
    Reject("equipment-level-required",()=>sharedTown.Service.Equip(sharedTown.Operation(),advancedAxe));
    Reject("equipment-level-required",()=>sharedTown.Service.Equip(sharedTown.Operation(),"weapon",advancedAxe.Id));
    Reject("equipment-slot-mismatch",()=>sharedTown.Service.Equip(sharedTown.Operation(),"body",visitorAxe.Id));
    var foreign=sharedTown.Service.Equip(sharedTown.Operation(),visitorAxe).Career;
    Check(foreign.SelectedJobId=="ARC" && !foreign.UnlockedJobs.Contains("MRD") && foreign.Equipment["weapon"]==visitorAxe.Id);
    var firstClass=sharedTown.Service.SelectJob(sharedTown.Operation(),"CNJ").Career;
    Check(firstClass.Equipment.GetValueOrDefault("weapon")=="starter.cnj.cane");
    var ownCane=catalog.NativeItems.Single(i=>i.Id=="item.1995").AsEquipment();
    sharedTown.Service.GrantEquipment(sharedTown.Operation(),ownCane.Id);
    sharedTown.Service.Equip(sharedTown.Operation(),ownCane);
    var rested=new RunService(catalog,Path.Combine(temp.FullName,"same-city.json"));
    Check(rested.SelectJob(sharedTown.Operation(),"ARC").Career.Equipment["weapon"]==visitorAxe.Id);
    Check(rested.SelectJob(sharedTown.Operation(),"CNJ").Career.Equipment["weapon"]==ownCane.Id);
    rested.SelectJob(sharedTown.Operation(),"ARC");
    sharedTown.Service.GrantCareerExperience(sharedTown.Operation(),"ARC",1000);
    sharedTown.Complete(catalog.JobQuests.Single(q=>q.QuestId==65582));
    var oldStudyPath=Path.Combine(temp.FullName,"archer-preview.json");
    var beforeArcher=SkillCatalog.Load(Path.Combine(jobs,"blackmage-v31.json"),new[]
        {"conjurer-starter.json","marauder-starter.json","archer-starter.json","job-promotions.json","job-quests.json","quest-rewards.json"}
        .Select(n=>Path.Combine(jobs,n)).ToArray());
    for (var index=0;index<beforeArcher.JobQuests.Count;index++)
    {
        var q=beforeArcher.JobQuests[index];
        if (q.BaseJobId=="ARC" && q.Kind=="enrollment")
            beforeArcher.JobQuests[index]=q with {Kind="class",QualificationOnly=true,AnyCombatClass=false,EnrollsJobId=null};
    }
    var returning=new Journey(beforeArcher,oldStudyPath,"student-owner","student");
    returning.Service.CreateCharacter(returning.Operation(),"CNJ");
    returning.Service.GrantCareerExperience(returning.Operation(),"CNJ",4500);
    foreach (var id in new[]{65558,65584,65627,65717,65667})
        returning.Complete(beforeArcher.JobQuests.Single(q=>q.QuestId==id));
    Check(!returning.Service.GetCharacter("student-owner","student").Career.UnlockedJobs.Contains("ARC"));
    var resumed=new RunService(catalog,oldStudyPath);
    var trained=resumed.GetCharacter("student-owner","student").Career;
    Check(trained.UnlockedJobs.Contains("ARC") && trained.SelectedJobId=="CNJ" && trained.StudyJobId!= "ARC");
    Check(resumed.SelectJob(returning.Operation(),"ARC").Career.Equipment["weapon"]=="item.1889");
    var legacyPath=Path.Combine(temp.FullName,"legacy.json");
    var legacyCatalog=SkillCatalog.Load(Path.Combine(jobs,"blackmage-v31.json"),new[]
    {
        "conjurer-starter.json","marauder-starter.json","archer-starter.json","job-promotions.json","job-quests.json"
    }.Select(n=>Path.Combine(jobs,n)).ToArray());
    var legacy=new Journey(legacyCatalog,legacyPath,"returning-owner","old-career");
    legacy.Service.CreateCharacter(legacy.Operation(),"THM");
    legacy.Complete(legacyCatalog.JobQuests.Single(q=>q.QuestId==65881));
    using var document=JsonDocument.Parse(File.ReadAllText(Path.Combine(project,"config/story/campaign.json")));
    var campaign=new Campaign(document.RootElement);
    var welcome=document.RootElement.GetProperty("chapters")[0].GetProperty("quests").EnumerateArray().Single(q=>q.GetProperty("id").GetInt32()==66130);
    legacy.Service.UpdateStoryQuest(legacy.Operation(),campaign,66130,welcome.GetProperty("issuer").GetProperty("baseId").GetInt32(),true);
    legacy.Service.UpdateStoryQuest(legacy.Operation(),campaign,66130,welcome.GetProperty("target").GetProperty("baseId").GetInt32(),false);
    var upgraded=new RunService(catalog,legacyPath);
    var old=upgraded.GetCharacter("returning-owner","old-career").Career;
    Check(old.Gil==0 && upgraded.MissingQuestRewards(old).SequenceEqual(new[]{65881,66130}));
    var repaired=upgraded.RestoreQuestRewards(legacy.Operation()).Career;
    Check(repaired.Gil==catalog.QuestRewards.Where(q=>q.QuestId==65881 || q.QuestId==66130).Sum(q=>q.Gil));
    Check(repaired.Inventory.Count>0 && upgraded.MissingQuestRewards(repaired).Length==0);
    Check(upgraded.RestoreQuestRewards(legacy.Operation()).Career.Gil==repaired.Gil);
    var aiPath=Path.Combine(temp.FullName,"legacy-companions.json");
    foreach (var (owner,person,prior,expected) in new (string,string,string?,string?)[]
    {
        ("companions-team","companion-tank",null,"starter.mrd.axe"),
        ("companions-team","companion-foreign","item.1889","item.1889"),
        ("human","companion-human",null,null),
        ("companions-team","other",null,null)
    })
    {
        var party=new Journey(catalog,aiPath,owner,person);
        party.Service.CreateCharacter(party.Operation(),"MRD");
        if (prior!=null)
        {
            party.Service.GrantEquipment(party.Operation(),prior);
            party.Service.Equip(party.Operation(),"weapon",prior);
        }
        var instance=party.Service.EnterRun(party.Operation(),new("old-instance",1,["boss"]),"mrd.foundation",42).Run!;
        var reopened=new RunService(catalog,aiPath);
        var member=reopened.GetCharacter(owner,person).Career;
        Check(member.Equipment.GetValueOrDefault("weapon")==expected && member.ActiveRunId==instance.Id);
        if (expected!=null) Check(member.OwnedEquipment.Contains(expected));
        reopened.SetAutoBattle(party.Operation(),false);
        Check(new RunService(catalog,aiPath).GetCharacter(owner,person).Career.Equipment.GetValueOrDefault("weapon")==expected);
    }
    // Quest-gated skills: an existing BLM career already at Lv60 keeps its career, sees the gated skills as locked with
    // their quests, and gets each quest offered at its original issuer; one interaction accepts (and turns in where the
    // issuer receives), adapted practice counts from a run, and the skill opens once the quest is done.
    var gatePath=Path.Combine(temp.FullName,"quest-gates.json");
    var veteran=new Journey(catalog,gatePath,"owner","veteran");
    veteran.Service.CreateCharacter(veteran.Operation(),"THM");
    var blmTarget=catalog.JobQuestIndex.Single(q=>q.JobId=="BLM" && q.Playable);
    veteran.Prepare(blmTarget,false);
    veteran.Complete(catalog.JobQuests.Single(q=>q.QuestId==blmTarget.QuestId));
    Career Vet()=>veteran.Service.GetCharacter("owner","veteran").Career;
    var from=Vet().Progress["THM"].Level;
    veteran.Service.GrantCareerExperience(veteran.Operation(),"BLM",Enumerable.Range(from,60-from).Sum(RunService.CareerExperienceToNext));
    Check(Vet().SelectedJobId=="BLM" && Vet().Progress["THM"].Level==60);
    var gateView=veteran.Service.JobQuestState(Vet());
    var lockedBefore=gateView.LockedAbilities.Select(a=>a.AbilityId).ToHashSet();
    Check(new[]{"blm.freeze","blm.flare","blm.thunder_iii","blm.ley_lines","blm.blizzard_iv","blm.fire_iv"}.All(lockedBefore.Contains));
    Check(gateView.LockedAbilities.All(a=>a.QuestStatus=="not-accepted" && a.QuestId>0 && a.QuestName.Length>0));
    Check(gateView.Offers.Any(o=>o.QuestId==66610 && o.Issuer.Id>0));
    Check(!veteran.Service.EnterRun(veteran.Operation(),new("gate-probe",1,["boss"]),"blm.astral_artillery",7).Run!.AbilityQuestsAtEntry.Contains(66611));
    veteran.Service.RecordBossDefeat(veteran.Operation(),"boss");
    veteran.Service.SettleRun(veteran.Operation(),Vet().ActiveRunId!);
    Reject("job-quest-nothing-here",()=>veteran.Service.InteractJobQuest(veteran.Operation(),999999));
    var walked=new List<int>();
    for (var guard=0; guard<40; guard++)
    {
        var offer=veteran.Service.JobQuestState(Vet()).Offers.FirstOrDefault(o=>o.JobId=="BLM");
        if (offer is null) break;
        var definition=catalog.JobQuests.Single(q=>q.QuestId==offer.QuestId);
        var once=veteran.Operation();
        veteran.Service.InteractJobQuest(once,offer.Issuer.Id);
        veteran.Service.InteractJobQuest(once,offer.Issuer.Id); // a retried interaction is idempotent
        if (Vet().JobQuests[offer.QuestId].Status=="active")
        {
            Check(definition.RequiredActions>0 && definition.RequiredRouteId==null);
            var practice=veteran.Service.EnterRun(veteran.Operation(),new("field-practice",1,["boss"]),"blm.astral_artillery",11).Run!;
            for (var i=0;i<definition.RequiredActions;i++) veteran.Service.RecordJobPractice(veteran.Operation(),offer.QuestId,practice.Id);
            veteran.Service.RecordBossDefeat(veteran.Operation(),"boss");
            veteran.Service.SettleRun(veteran.Operation(),practice.Id);
            veteran.Service.InteractJobQuest(veteran.Operation(),definition.Receiver.Id);
        }
        if (Vet().JobQuests[offer.QuestId].Status=="ready") // the sheet receiver is another NPC: one talk there turns it in
            veteran.Service.InteractJobQuest(veteran.Operation(),definition.Receiver.Id,offer.QuestId);
        Check(Vet().JobQuests[offer.QuestId].Status=="completed" && Vet().UnlockFlags.Contains("jobquest."+offer.QuestId));
        walked.Add(offer.QuestId);
    }
    var after=veteran.Service.JobQuestState(Vet());
    Console.WriteLine($"gate walk {string.Join(",",walked)} locked {string.Join(",",after.LockedAbilities.Select(a=>a.AbilityId+":"+a.QuestId+":"+a.QuestStatus))} offers {string.Join(",",after.Offers.Select(o=>o.QuestId+":"+o.JobId))}");
    Check(walked.Count>=11 && after.LockedAbilities.Count==0 && !after.Offers.Any(o=>o.JobId=="BLM"));
    var opened=veteran.Service.EnterRun(veteran.Operation(),new("gate-probe-2",1,["boss"]),"blm.astral_artillery",7).Run!;
    Check(new[]{66611,66614,67218,67219}.All(opened.AbilityQuestsAtEntry.Contains));
    veteran.Service.RecordBossDefeat(veteran.Operation(),"boss");
    veteran.Service.SettleRun(veteran.Operation(),opened.Id);
    // AI companions are exempt from the quest, not from the level.
    var companion=new Journey(catalog,gatePath,"companions-owner","companion-thm");
    companion.Service.CreateCharacter(companion.Operation(),"THM");
    var human=new Journey(catalog,gatePath,"owner","human-thm");
    human.Service.CreateCharacter(human.Operation(),"THM");
    foreach (var member in new[]{companion,human})
        member.Service.GrantCareerExperience(member.Operation(),"THM",Enumerable.Range(1,29).Sum(RunService.CareerExperienceToNext));
    var aiRun=companion.Service.EnterRun(companion.Operation(),new("gate-ai",1,["boss"]),"thm.foundation",3).Run!;
    var humanRun=human.Service.EnterRun(human.Operation(),new("gate-human",1,["boss"]),"thm.foundation",3).Run!;
    Check(aiRun.AbilityQuestsAtEntry.Contains(65886) && !humanRun.AbilityQuestsAtEntry.Contains(65886) &&
        RunService.PermanentlyEligible(catalog.Job("THM"),30,aiRun.AbilityQuestsAtEntry,catalog.Ability("thm.scathe")) &&
        !RunService.PermanentlyEligible(catalog.Job("THM"),10,aiRun.AbilityQuestsAtEntry,catalog.Ability("thm.scathe")) &&
        !RunService.PermanentlyEligible(catalog.Job("THM"),30,humanRun.AbilityQuestsAtEntry,catalog.Ability("thm.scathe")));
    var gateReport=new {lockedAtStart=lockedBefore.OrderBy(x=>x,StringComparer.Ordinal).ToArray(),questsWalkedInOrder=walked,
        lockedAfter=after.LockedAbilities.Count,companionExemptFromQuestNotLevel=true};
    Console.WriteLine("PASS quest-gated skills "+JsonSerializer.Serialize(gateReport));

    var report = args is [_, "--isolated"]
        ? Path.Combine(AppContext.BaseDirectory, "job-quest-journeys.json")
        : Path.Combine(project, "evidence", "job-quest-journeys.json");
    File.WriteAllText(report, JsonSerializer.Serialize(new { passed = result.Count, routes = result,
        legacyRewardRecovery=true,exclusiveChoiceAndWardrobe=true,sameCityArcherEnrollment=true,
        legacyArcherStudyRestored=true,crossJobWeaponPersistence=true,overLevelLootCollectedButCannotEquip=true,
        activeCompanionStarterMigration=true,legacyBardQualificationRestored=true,legacyBardPracticeUpgraded=true,
        bardObjectivesPersistAcrossReload=true, questGatedSkills=gateReport }, new JsonSerializerOptions {WriteIndented = true}));
}
catch (Exception error) when (args is [_, "--isolated"])
{
    Console.Error.WriteLine("FAIL job quest journeys " + error);
    Environment.ExitCode = 1;
}
finally { temp.Delete(true); }

static void Check(bool condition)
{
    if (!condition) throw new InvalidDataException("Job progression invariant failed.");
}
static void Reject(string reason, Action action)
{
    try { action(); }
    catch (RuleException e) when (e.Code == reason) { return; }
    throw new InvalidDataException($"Expected rejection {reason}.");
}

sealed class Journey(SkillCatalog catalog, string file, string owner, string character)
{
    public RunService Service { get; } = new(catalog, file);
    public Operation Operation() => new(Guid.NewGuid().ToString("N"), owner, character);
    private Career Career => Service.GetCharacter(owner, character).Career;

    public void Prepare(JobQuestSource target, bool checkGates)
    {
        var promotion = catalog.JobQuests.Single(q => q.QuestId == target.QuestId);
        var level = Math.Max(30, promotion.RequiredLevel);
        Service.GrantCareerExperience(Operation(), Career.SelectedJobId, (long)level * (level - 1) * 50);
        if (promotion.QualificationOnly && !promotion.AnyCombatClass && promotion.BaseJobId!=Career.SelectedJobId)
            foreach (var intro in catalog.JobQuests.Where(q=>q.BaseJobId==Career.SelectedJobId && q.Kind=="class" &&
                    !q.QualificationOnly && q.RequiredLevel<=10).OrderBy(q=>q.RequiredLevel))
                Complete(intro);
        var courses = new Stack<JobQuestDefinition>();
        for (var id = promotion.RequiredClassQuestId; id != 0;)
        {
            var course = catalog.JobQuests.Single(q => q.QuestId == id);
            courses.Push(course);
            id = course.RequiredClassQuestId;
        }
        if (checkGates && courses.Count != 0 && (promotion.AnyCombatClass || !promotion.QualificationOnly))
            Expect("class-quest-incomplete", () => Service.AcceptJobQuest(Operation(), promotion.QuestId, promotion.Issuer.Id));
        foreach (var course in courses)
        {
            if (course.RequiredMsqId != 0) Service.GrantUnlockFlag(Operation(), "msq." + course.RequiredMsqId);
            Complete(course);
            if (!course.AnyCombatClass && course.QualificationOnly && Career.Progress[course.BaseJobId].Level < level)
                FinishEncounter("academy-practice", 45000, null);
        }
        if (promotion.RequiredMsqId != 0)
        {
            if (checkGates && !Career.UnlockFlags.Contains("msq." + promotion.RequiredMsqId))
                Expect("main-scenario-incomplete", () => Service.AcceptJobQuest(Operation(), promotion.QuestId, promotion.Issuer.Id));
            Service.GrantUnlockFlag(Operation(), "msq." + promotion.RequiredMsqId);
        }
    }

    public void Complete(JobQuestDefinition quest)
    {
        Expect("wrong-job-quest-npc", () => Service.AcceptJobQuest(Operation(), quest.QuestId, 0));
        var accept = Operation();
        Service.AcceptJobQuest(accept, quest.QuestId, quest.Issuer.Id);
        var status = Service.AcceptJobQuest(accept, quest.QuestId, quest.Issuer.Id).Career.JobQuests[quest.QuestId].Status;
        if (status == "active")
        {
            Expect("job-quest-not-ready", () => Service.FinishJobQuest(Operation(), quest.QuestId, quest.Receiver.Id));
            if (quest.ObjectiveSteps is {Count:>0} steps)
            {
                var later=steps[1];
                Expect("wrong-job-quest-step",()=>Service.AdvanceJobQuest(Operation(),quest.QuestId,later.Id,later.ObjectId));
                for (var i=0;i<steps.Count;i++)
                {
                    var step=steps[i];
                    Expect("wrong-job-quest-step",()=>Service.AdvanceJobQuest(Operation(),quest.QuestId,step.Id,0));
                    var op=Operation();
                    Service.AdvanceJobQuest(op,quest.QuestId,step.Id,step.ObjectId);
                    var next=Service.AdvanceJobQuest(op,quest.QuestId,step.Id,step.ObjectId).Career.JobQuests[quest.QuestId];
                    var restored=new RunService(catalog,file).GetCharacter(owner,character).Career.JobQuests[quest.QuestId];
                    if(next.StepIndex!=i+1 || restored.StepIndex!=next.StepIndex || restored.HeldEventItemId!=next.HeldEventItemId ||
                        (step.GrantsEventItemId>0 && next.HeldEventItemId!=step.GrantsEventItemId) ||
                        (i==steps.Count-1)!=(next.Status=="ready"))
                        throw new InvalidDataException("Native job objective or charm lost after retry/reload.");
                }
            }
            else FinishEncounter(quest.RequiredRouteId ?? "field-practice", 0, quest);
        }
        Expect("wrong-job-quest-npc", () => Service.FinishJobQuest(Operation(), quest.QuestId, 0));
        var foreign = new Operation(Guid.NewGuid().ToString("N"), "another-owner", character);
        Expect("character-owner-mismatch", () => Service.FinishJobQuest(foreign, quest.QuestId, quest.Receiver.Id));
        var turnIn = Operation();
        Service.FinishJobQuest(turnIn, quest.QuestId, quest.Receiver.Id);
        Service.FinishJobQuest(turnIn, quest.QuestId, quest.Receiver.Id);
    }

    private void FinishEncounter(string route, int xp, JobQuestDefinition? quest)
    {
        var build = catalog.Builds.First(b => b.JobIds.Contains(Career.SelectedJobId));
        var trial = quest?.RequiredRouteId != null;
        var run = Service.EnterRun(Operation(), new(route, 1, ["boss"], xp), build.Id, 123,
            trial ? RunMode.FixedChallenge : RunMode.Roguelike, trial ? build.StartingAbilityIds : null).Run!;
        for (var i = 0; i < (quest?.RequiredActions ?? 0); i++)
        {
            var cast = Operation();
            Service.RecordJobPractice(cast, quest!.QuestId, run.Id);
            if (Service.RecordJobPractice(cast, quest.QuestId, run.Id).Career.JobQuests[quest.QuestId].Actions != i + 1)
                throw new InvalidDataException("One cast was counted twice.");
        }
        Service.RecordBossDefeat(Operation(), "boss");
        Service.SettleRun(Operation(), run.Id);
    }
    private static void Expect(string reason, Action action)
    {
        try { action(); }
        catch (RuleException e) when (e.Code == reason) { return; }
        throw new InvalidDataException($"Expected {reason}.");
    }
}
