using System.Text.Json;
using System.Text.Json.Nodes;
using System.Security.Cryptography;
using System.Text;
using Reimagined.Runs;

// Child mode is recognised wherever the marker appears (launched as "<apphost> save-writer-child <file>" or
// "dotnet <dll> save-writer-child <file>"). A process started as a child never runs the suite (which would spawn more children).
var childMarker = Array.IndexOf(args, "save-writer-child");
if (childMarker >= 0 && childMarker + 1 < args.Length)
    return PersistenceChecks.Child(args[childMarker + 1], childMarker + 2 < args.Length && int.TryParse(args[childMarker + 2], out var parentId) ? parentId : null);
if (childMarker >= 0 || Environment.GetEnvironmentVariable(PersistenceChecks.ChildVariable) == "1")
{
    Console.Error.WriteLine("Refusing to run the check suite inside a save-writer child.");
    return 2;
}
Environment.SetEnvironmentVariable("REIMAGINED_SAVE_VERIFY", "1");
var project = FindProject();
var evidence = new List<object>();
var failed = 0;
Check("tc_hairstyle_menu_and_learning_rules_match_all_authoritative_face_pairs", () =>
{
    var options = JsonSerializer.Deserialize<CharacterAppearanceOptions>(File.ReadAllText(Path.Combine(project,"config/characters/appearance.json")),
        new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
    using var source = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project,"evidence/client/creation/tc-hairstyle-acquisition.json")));
    var results = new List<object>();
    foreach (var menu in source.RootElement.GetProperty("menus").EnumerateArray())
    {
        var number = menu.GetProperty("sourceMenuId").GetInt32();
        var identity = options.Identities.Single(i=>i.SourceMenuId==number);
        var playable = 0;
        var locked = 0;
        var wrongFace = 0;
        foreach (var style in menu.GetProperty("styles").EnumerateArray())
        {
            var hair = style.GetProperty("id").GetInt32();
            var start = style.GetProperty("availableAtCreation").GetBoolean();
            var requiredFace = style.GetProperty("requiredFaceId").GetInt32();
            if (!start && identity.HairIds.Contains(hair))
                throw new Exception($"Menu {number} permits learned hairstyle {hair}.");
            foreach (var face in identity.FaceIds)
            {
                var look = new CharacterAppearance(identity.ModelRaceCode,face,hair,RaceId:identity.RaceId,TribeId:identity.TribeId,Gender:identity.Gender);
                var expected = start && identity.Available && identity.HairIds.Contains(hair) && (requiredFace==0 || face==requiredFace);
                Equal(expected,options.Supports(look));
                if (expected) playable++;
                if (!start) locked++;
                if (requiredFace!=0 && requiredFace!=face) wrongFace++;
            }
        }
        results.Add(new {sourceMenuId=number,playablePairs=playable,learnedPairsRejected=locked,invalidFacePairsRejected=wrongFace});
    }
    Equal(32,results.Count);
    File.WriteAllText(Path.Combine(project,"evidence/client/creation/hair-eligibility-authority.json"),
        JsonSerializer.Serialize(new {passed=true,menus=results},new JsonSerializerOptions { WriteIndented=true }));
});
Check("three_origin_campaigns_reach_tc_7_3_with_new_duty_clears_correct_contacts_and_persistent_rewards", () =>
{
    var jobs=Path.Combine(project,"data/jobs");
    var jobsCatalog=SkillCatalog.Load(Path.Combine(jobs,"blackmage-v31.json"),Path.Combine(jobs,"conjurer-starter.json"),
        Path.Combine(jobs,"marauder-starter.json"),Path.Combine(jobs,"archer-starter.json"),Path.Combine(jobs,"job-promotions.json"),Path.Combine(jobs,"job-quests.json"));
    using var source=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project,"config/story/campaign.json")));
    var campaign=new Campaign(source.RootElement);
    var steps=source.RootElement.GetProperty("chapters").EnumerateArray()
        .SelectMany(ch=>ch.GetProperty("quests").EnumerateArray()).ToDictionary(q=>q.GetProperty("id").GetInt32());
    foreach(var job in new[]{"THM","CNJ","MRD"})
    {
        using var f=new Fixture(project,jobsCatalog);
        var svc=f.Service;
        var current=svc.CreateCharacter(f.Op(),job);
        var allowed=steps.Values.Where(q=>!q.TryGetProperty("cityId",out var city) || city.GetString()==current.Career.OriginTownId)
            .Select(q=>q.GetProperty("id").GetInt32()).ToArray();
        foreach(var id in allowed)
        {
            var status=campaign.Status(current.Career);
            Equal(id,status.AvailableQuestIds.Single());
            var row=steps[id];
            int? Contact(string name) => row.TryGetProperty(name,out var npc) && npc.ValueKind==JsonValueKind.Object &&
                npc.TryGetProperty("baseId",out var n) && n.ValueKind==JsonValueKind.Number ? n.GetInt32():null;
            if(Contact("issuer")>0)
                Reject("msq-wrong-issuer",()=>svc.UpdateStoryQuest(f.Op(),campaign,id,-1,true));
            current=svc.UpdateStoryQuest(f.Op(),campaign,id,Contact("issuer"),true);
            status=campaign.Status(current.Career);
            Equal(id,status.ActiveQuestId);
            if(status.RequiredRouteId is {} route)
            {
                Reject("msq-objective-incomplete",()=>svc.UpdateStoryQuest(f.Op(),campaign,id,Contact("target"),false));
                var build=jobsCatalog.Builds.First(b=>b.JobIds.Contains(job)).Id;
                var run=svc.EnterRun(f.Op(),new DungeonDefinition(route,1,["boss"]),build,42).Run!;
                svc.RecordBossDefeat(f.Op(),"boss");svc.SettleRun(f.Op(),run.Id);
            }
            if(Contact("target")>0)
                Reject("msq-wrong-contact",()=>svc.UpdateStoryQuest(f.Op(),campaign,id,-1,false));
            var receipt=f.Op();
            current=svc.UpdateStoryQuest(receipt,campaign,id,Contact("target"),false);
            var revision=current.Revision;
            svc=new RunService(jobsCatalog,f.SavePath);
            current=svc.UpdateStoryQuest(receipt,campaign,id,Contact("target"),false);
            Equal(revision,current.Revision);
            True(current.Career.UnlockFlags.Contains("msq."+id));
        }
        True(campaign.Status(current.Career).AvailableQuestIds.Count==0);
        True(current.Career.MainScenario.CompletedQuestIds.SetEquals(allowed));
        Equal(70909,allowed.Last());
    }
});
Check("intermission_trial_persists_and_queues_one_legal_choice_without_replacing_open_cards", () =>
{
    using var f = new Fixture(project);
    f.Create();
    var dungeon = new DungeonDefinition("two-stages",1,["first","last"]);
    f.Service.EnterRun(f.Op(),dungeon,"test.build",45);
    var before = f.Service.RecordBossDefeat(f.Op(),"first",20,"stage2").Run!;
    var choice = before.Intermission!;
    Equal("pending",choice.Status);
    Reject("intermission-unavailable",() => f.Service.ChooseIntermission(f.Op(),"other-run","trial"));
    Reject("invalid-intermission-option",() => f.Service.ChooseIntermission(f.Op(),choice.Id,"extra-reward"));
    var op = f.Op();
    f.Service.ChooseIntermission(op,choice.Id,"trial");
    var reloaded = new RunService(f.Catalog,f.SavePath);
    Equal("trial", reloaded.ChooseIntermission(op,choice.Id,"trial").Run!.Intermission!.Status);
    Reject("operation-conflict",() => reloaded.ChooseIntermission(op,choice.Id,"safe"));
    Reject("intermission-closed",() => reloaded.ChooseIntermission(f.Op(),choice.Id,"safe"));
    Reject("intermission-unavailable",() => reloaded.ResolveIntermission(f.Op(),"other-stage","clear"));
    var clear = f.Op();
    var won = reloaded.ResolveIntermission(clear,"stage2","clear").Run!;
    Equal("succeeded",won.Intermission!.Status);
    Equal(before.PendingChoices+1,won.PendingChoices);
    Equal(before.Offers!.Id,won.Offers!.Id);
    Equal(3,won.RerollsRemaining);
    Equal(won.PendingChoices,reloaded.ResolveIntermission(clear,"stage2","clear").Run!.PendingChoices);
    Equal(won.PendingChoices,reloaded.ResolveIntermission(f.Op(),"stage2","clear").Run!.PendingChoices);
    var selection = won.Offers.Options[0];
    var next = reloaded.SelectAbility(f.Op(),won.Offers.Id,selection.AbilityId).Run!;
    True(next.Offers != null && next.Offers.Id != won.Offers.Id && next.Offers.Options.All(o => o.AbilityId != "late.spell"));
    reloaded.RecordBossDefeat(f.Op(),"last");
    reloaded.SettleRun(f.Op(),won.Id);
    var fresh = reloaded.EnterRun(f.Op(),dungeon,"test.build",45).Run!;
    True(fresh.Intermission == null && fresh.RerollsRemaining == 3 && fresh.PendingChoices == 0);
});
Check("intermission_defaults_before_late_choice_and_failed_trials_do_not_gain_rewards", () =>
{
    foreach (var scenario in new[]{"explicit-safe","timeout","late","missed","failed","wipe","fixed"})
    {
        using var f = new Fixture(project);
        f.Create();
        var clock = new TrialClock();
        var svc = new RunService(f.Catalog,f.SavePath,clock:clock);
        svc.EnterRun(f.Op(),new("two",1,["first","last"]),"test.build",41,
            scenario=="fixed" ? RunMode.FixedChallenge : RunMode.Roguelike,["fire"]);
        var entered = svc.RecordBossDefeat(f.Op(),"first",0,"second").Run!;
        if (scenario=="fixed")
        {
            True(entered.Intermission == null);
            Reject("intermission-unavailable",() => svc.ChooseIntermission(f.Op(),"anything","trial"));
            continue;
        }
        var id = entered.Intermission!.Id;
        var pending = entered.PendingChoices;
        if (scenario is "timeout" or "late")
        {
            Reject("intermission-still-open",() => svc.ResolveIntermission(f.Op(),"second","timeout"));
            clock.Advance(15);
        }
        if (scenario is "failed" or "wipe")
        {
            svc.ChooseIntermission(f.Op(),id,"trial");
            if (scenario == "wipe") svc.FailRun(f.Op());
            else
            {
                svc.ResolveIntermission(f.Op(),"second","hit");
                svc.ResolveIntermission(f.Op(),"second","clear");
            }
            Equal("failed",f.View().Run!.Intermission!.Status);
            Equal(3,f.View().Run!.RerollsRemaining);
        }
        else
        {
            if (scenario=="timeout") svc.ResolveIntermission(f.Op(),"second","timeout");
            else if (scenario=="missed") svc.ResolveIntermission(f.Op(),"second","clear");
            else svc.ChooseIntermission(f.Op(),id,scenario=="late" ? "trial" : "safe");
            Equal("safe",f.View().Run!.Intermission!.Status);
            Equal(4,f.View().Run!.RerollsRemaining);
        }
        Equal(pending,f.View().Run!.PendingChoices);
    }
});
Check("final_intermission_quarter_rounds_up_survives_reload_and_only_settles_once_for_its_owner", () =>
{
    var old = JsonSerializer.Deserialize<IntermissionChoice>("""{"Id":"old","Status":"trial","NextEncounterId":"two","DeadlineUtcMs":12}""")!;
    True(old.FinalBonusCareerXp == 0 && !old.FinalEncounter);
    using (var legacy = new Fixture(project))
    {
        legacy.Create();
        legacy.Service.EnterRun(legacy.Op(),new("quarry",1,["first","last"],101),"test.build",42);
        var first = legacy.Service.RecordBossDefeat(legacy.Op(),"first",0,"last-stage").Run!;
        legacy.Service.ChooseIntermission(legacy.Op(),first.Intermission!.Id,"trial");
        var migrated = new RunService(legacy.Catalog,legacy.SavePath).RestoreFinalIntermission(legacy.Op(),"last-stage").Run!;
        True(migrated.Intermission is {Status:"trial",FinalEncounter:true,FinalBonusCareerXp:26});
        Equal(first.PendingChoices,migrated.PendingChoices);
    }
    foreach (var status in new[]{"succeeded","failed","safe"})
    {
        using var f = new Fixture(project);
        f.Create();
        f.Service.EnterRun(f.Op(),new("quarry",1,["first","last"],101),"test.build",42);
        var start = f.Service.RecordBossDefeat(f.Op(),"first",2,"last-stage",true).Run!;
        var rest = start.Intermission!;
        True(rest.FinalEncounter && rest.FinalBonusCareerXp==26);
        f.Service.ChooseIntermission(f.Op(),rest.Id,status == "safe" ? "safe" : "trial");
        var rejoined = new RunService(f.Catalog,f.SavePath);
        if (status=="failed") rejoined.ResolveIntermission(f.Op(),"last-stage","hit");
        var ended = rejoined.ResolveIntermission(f.Op(),"last-stage","clear").Run!;
        Equal(status,ended.Intermission!.Status);
        Equal(start.PendingChoices,ended.PendingChoices);
        rejoined.RecordBossDefeat(f.Op(),"last",3);
        var reward = status=="succeeded" ? 26 : 0;
        var settled = rejoined.SettleRun(f.Op(),start.Id);
        Equal((long)reward,settled.IntermissionCareerExperience);
        Equal(106L+reward,settled.CareerExperienceAwarded);
        var persisted = new RunService(f.Catalog,f.SavePath);
        Equal(settled.CareerExperienceAwarded,persisted.SettleRun(f.Op(),start.Id).CareerExperienceAwarded);
        Equal(6L+reward,f.View().Career.Progress["THM"].Experience);
    }
});
Check("runtime_capability_predicate_filters_drafts_without_editing_catalog", () =>
{
    using var fixture = new Fixture(project);
    fixture.Create();
    var service = new RunService(fixture.Catalog, fixture.SavePath, ability => ability.Id == "ice");
    service.EnterRun(fixture.Op(), Fixture.Dungeon(), "test.build", 123);
    var view = service.AwardRunExperience(fixture.Op(), 20);
    Equal(1, view.Run!.Offers!.Options.Count);
    Equal("ice", view.Run.Offers.Options[0].AbilityId);
    True(fixture.Catalog.Abilities.Any(ability => ability.Id == "thunder"));
});
Check("latest_settlement_tracks_commit_order_and_old_replay_cannot_replace_it", () =>
{
    using var fixture = new Fixture(project);
    fixture.Create();
    var first = fixture.Service.EnterRun(new Operation("z-first", "owner", "character"), Fixture.Dungeon(), "test.build", 1);
    fixture.Service.FailRun(fixture.Op());
    fixture.Service.SettleRun(fixture.Op(), first.Run!.Id);
    var second = fixture.Service.EnterRun(new Operation("a-second", "owner", "character"), Fixture.Dungeon(), "test.build", 2);
    fixture.Service.FailRun(fixture.Op());
    var latest = fixture.Service.SettleRun(fixture.Op(), second.Run!.Id);
    fixture.Service.SettleRun(fixture.Op(), first.Run.Id);
    var restarted = new RunService(fixture.Catalog, fixture.SavePath);
    Equal(latest, restarted.LastSettlement("owner", "character"));
});
Check("permanent_promotion_requirements_and_shared_track", () =>
{
    using var fixture = new Fixture(project);
    fixture.Create();
    Reject("job-requirements-unmet", () => fixture.Service.UnlockJob(fixture.Op(), "BLM"));
    fixture.Service.GrantCareerExperience(fixture.Op(), "THM", 43_500);
    Reject("job-requirements-unmet", () => fixture.Service.UnlockJob(fixture.Op(), "BLM"));
    fixture.Service.GrantUnlockFlag(fixture.Op(), "thm.trial");
    fixture.Service.UnlockJob(fixture.Op(), "BLM");
    var selected = fixture.Service.SelectJob(fixture.Op(), "BLM");
    Equal(30, fixture.Service.PermanentLevel(selected.Career, "BLM"));
    Equal(30, fixture.Service.PermanentLevel(selected.Career, "THM"));
});
Check("observers_never_seed_inventory_or_write_quest_receipts", () =>
{
    using var fixture = new Fixture(project);
    fixture.Create();
    var before = File.ReadAllBytes(fixture.SavePath);
    var svc = fixture.Service;
    Equal(0, svc.ReadCompletedQuests("owner", "character").Count);
    Equal(0, svc.ReadInventorySlots("owner", "character").Slots.Count);
    Reject("character-owner-mismatch", () => svc.ReadCompletedQuests("other", "character"));
    Reject("character-owner-mismatch", () => svc.ReadInventorySlots("other", "character"));
    Equal(true, before.SequenceEqual(File.ReadAllBytes(fixture.SavePath)));
});
Check("appearance_persists_across_restart_and_changes_only_outside_runs", () =>
{
    using var fixture = new Fixture(project);
    var appearance = new CharacterAppearance("c0101", 2, 3, "#ad8060", "#171717", "#557799", 0.75);
    fixture.Service.CreateCharacter(fixture.Op(), "THM", "測試旅人", appearance);
    var restarted = new RunService(fixture.Catalog, fixture.SavePath);
    Equal("測試旅人", restarted.GetCharacter("owner", "character").Career.DisplayName);
    Equal(appearance, restarted.GetCharacter("owner", "character").Career.Appearance);
    Reject("invalid-character-name", () => fixture.Service.SetAppearance(fixture.Op(), "\n", appearance));
    Reject("invalid-appearance", () => fixture.Service.SetAppearance(fixture.Op(), "旅人", appearance with { Height = double.PositiveInfinity }));
    Reject("character-owner-mismatch", () => fixture.Service.SetAppearance(new Operation("stolen", "other", "character"), "旅人", appearance));
    fixture.Enter();
    Reject("career-change-during-run", () => fixture.Service.SetAppearance(fixture.Op(), "旅人", appearance));
});
Check("earlier_save_without_appearance_loads_with_safe_defaults", () =>
{
    using var fixture = new Fixture(project);
    fixture.Create();
    var envelope = JsonNode.Parse(File.ReadAllText(fixture.SavePath))!;
    var payload = JsonNode.Parse(envelope["payload"]!.GetValue<string>())!;
    var career = payload["careers"]!["character"]!.AsObject();
    career.Remove("displayName");
    career.Remove("appearance");
    career.Remove("originTownId");
    var rewrittenPayload = payload.ToJsonString();
    envelope["payload"] = rewrittenPayload;
    envelope["sha256"] = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(rewrittenPayload)));
    File.WriteAllText(fixture.SavePath, envelope.ToJsonString());
    Equal("冒險者", fixture.View().Career.DisplayName);
    Equal(new CharacterAppearance(), fixture.View().Career.Appearance);
    Equal("uldah", fixture.View().Career.OriginTownId);
});
Check("run_level_does_not_promote_or_change_permanent_pool", () =>
{
    using var fixture = new Fixture(project);
    fixture.Create();
    fixture.Enter();
    fixture.Service.AwardRunExperience(fixture.Op(), 1000);
    var state = fixture.View();
    True(state.Run!.Level > 1);
    Equal(1, fixture.Service.PermanentLevel(state.Career, "THM"));
    Equal(1, state.Run.PermanentLevelAtEntry);
    Reject("career-change-during-run", () => fixture.Service.UnlockJob(fixture.Op(), "BLM"));
    Reject("career-change-during-run", () => fixture.Service.SelectJob(fixture.Op(), "BLM"));
    Reject("career-change-during-run", () => fixture.Service.GrantCareerExperience(fixture.Op(), "THM", 99999));
});
Check("offers_filter_prerequisites_levels_innates_and_slot_families", () =>
{
    using var fixture = new Fixture(project);
    fixture.Create();
    fixture.Enter();
    var state = fixture.Service.AwardRunExperience(fixture.Op(), 20);
    var offers = state.Run!.Offers!;
    True(offers.Options.All(option => option.AbilityId is not ("core.elements" or "fire.iv" or "late.spell" or "role.escape")));
    Equal(offers.Options.Count, offers.Options.Select(option => fixture.Catalog.Ability(option.AbilityId).Family).Distinct().Count());
    True(state.Run.Abilities.ContainsKey("core.elements"));
    True(state.Run.Abilities.ContainsKey("role.escape"));
});
Check("selection_retry_and_stale_offer_are_atomic", () =>
{
    using var fixture = new Fixture(project);
    fixture.Create();
    fixture.Enter();
    var before = fixture.Service.AwardRunExperience(fixture.Op(), 20);
    var offer = before.Run!.Offers!;
    var choice = offer.Options[0].AbilityId;
    var operation = fixture.Op();
    var first = fixture.Service.SelectAbility(operation, offer.Id, choice);
    var retry = fixture.Service.SelectAbility(operation, offer.Id, choice);
    Equal(first.Run!.ChoiceNumber, retry.Run!.ChoiceNumber);
    Equal(1, fixture.View().Run!.ChoiceNumber);
    Reject("stale-or-missing-offer", () => fixture.Service.SelectAbility(fixture.Op(), offer.Id, choice));
    Reject("operation-conflict", () => fixture.Service.SelectAbility(operation, offer.Id, "ice"));
    Equal(first.Revision, fixture.View().Revision);
});
Check("full_slots_offer_explicit_replacement_and_evolution_reuses_slot", () =>
{
    var catalog = Fixture.CatalogFixture();
    catalog.Abilities.RemoveAll(ability => ability.Id is not ("fire" or "ice" or "core.elements" or "role.escape"));
    using var fixture = new Fixture(project, catalog);
    fixture.Create();
    fixture.Enter(activeSlots: 1);
    var state = fixture.Service.AwardRunExperience(fixture.Op(), 20);
    var offer = state.Run!.Offers!;
    var option = offer.Options.Single(option => option.AbilityId == "ice");
    True(option.ReplacementRequired);
    Reject("replacement-required", () => fixture.Service.SelectAbility(fixture.Op(), offer.Id, "ice"));
    var changed = fixture.Service.SelectAbility(fixture.Op(), offer.Id, "ice", "fire");
    True(changed.Run!.Abilities.ContainsKey("ice"));
    True(!changed.Run.Abilities.ContainsKey("fire"));
});
Check("evolution_requires_owned_predecessor_and_consumes_it", () =>
{
    var catalog = Fixture.CatalogFixture();
    catalog.Abilities.RemoveAll(ability => ability.Id is not ("fire" or "fire.iv" or "core.elements" or "role.escape"));
    using var fixture = new Fixture(project, catalog);
    fixture.Create();
    fixture.Service.GrantCareerExperience(fixture.Op(), "THM", 43_500);
    fixture.Enter(activeSlots: 1);
    var state = fixture.Service.AwardRunExperience(fixture.Op(), 20);
    var offer = state.Run!.Offers!;
    Equal("fire.iv", offer.Options.Single().AbilityId);
    True(!offer.Options[0].ReplacementRequired);
    var selected = fixture.Service.SelectAbility(fixture.Op(), offer.Id, "fire.iv");
    True(!selected.Run!.Abilities.ContainsKey("fire"));
    True(selected.Run.Abilities.ContainsKey("fire.iv"));
    fixture.Service.AwardRunExperience(fixture.Op(), 1000);
    True(fixture.View().Run!.Offers is null);
});
Check("reroll_exclusion_stale_revision_and_role_basics", () =>
{
    using var fixture = new Fixture(project);
    fixture.Create();
    fixture.Enter();
    var state = fixture.Service.AwardRunExperience(fixture.Op(), 20);
    var original = state.Run!.Offers!;
    True(original.HasRerollAlternatives);
    var rerolled = fixture.Service.Reroll(fixture.Op(), original.Id);
    var oldIds = original.Options.Select(option => option.AbilityId).ToHashSet();
    Equal(2, rerolled.Run!.Offers!.Options.Count(option => !oldIds.Contains(option.AbilityId)));
    Equal(2, rerolled.Run!.RerollsRemaining);
    Reject("stale-or-missing-offer", () => fixture.Service.SelectAbility(fixture.Op(), original.Id, original.Options[0].AbilityId));
    var offer = rerolled.Run.Offers!;
    var unowned = offer.Options.First(option => !rerolled.Run.Abilities.ContainsKey(option.AbilityId));
    var excluded = fixture.Service.ExcludeAbility(fixture.Op(), offer.Id, unowned.AbilityId);
    True(excluded.Run!.ExcludedAbilities.Contains(unowned.AbilityId));
    True(excluded.Run.Offers!.Options.All(option => option.AbilityId != unowned.AbilityId));
    True(excluded.Run.Abilities.ContainsKey("role.escape"));
});
Check("exhausted_reroll_keeps_tokens_offer_and_random_state_across_reload", () =>
{
    var catalog = Fixture.CatalogFixture();
    catalog.Abilities.RemoveAll(ability => ability.Id.StartsWith("passive."));
    using var fixture = new Fixture(project,catalog);
    fixture.Create();
    fixture.Enter();
    var before = fixture.Service.AwardRunExperience(fixture.Op(),20).Run!;
    var offer = before.Offers!;
    True(!offer.HasRerollAlternatives && offer.Options.Count == 2);
    var service = new RunService(catalog,fixture.SavePath);
    var after = service.Reroll(fixture.Op(),offer.Id).Run!;
    Equal(before.RerollsRemaining,after.RerollsRemaining);
    Equal(before.RandomState,after.RandomState);
    Equal(offer.Id,after.Offers!.Id);
    var selected = service.SelectAbility(fixture.Op(),offer.Id,offer.Options[0].AbilityId).Run!;
    True(selected.Abilities.ContainsKey(offer.Options[0].AbilityId));
});
Check("or_prerequisites_and_conditional_tacticals_follow_actual_owned_skills", () =>
{
    var catalog = Fixture.CatalogFixture();
    catalog.Abilities.RemoveAll(ability => ability.Id.StartsWith("passive.", StringComparison.Ordinal));
    catalog.Abilities.Add(new AbilityDefinition { Id = "conditional.finish", Category = AbilityCategory.Passive, RequiresAny = ["fire", "ice"] });
    catalog.Abilities.Add(new AbilityDefinition { Id = "conditional.teleport", Category = AbilityCategory.Tactical, RequiresAll = ["ice"] });
    catalog.Jobs[0].RequiredRoleAbilityIds.Add("conditional.teleport");
    using var fixture = new Fixture(project, catalog);
    fixture.Create();
    fixture.Service.SetAutoPickChoices(fixture.Op(), false); // exercises the stacking contract (auto-pick now defaults on)
    fixture.Enter(activeSlots: 1);
    True(!fixture.View().Run!.Abilities.ContainsKey("conditional.teleport"));
    fixture.Service.AwardRunExperience(fixture.Op(), 50);
    var first = fixture.View().Run!.Offers!;
    var finish = first.Options.Single(option => option.AbilityId == "conditional.finish");
    fixture.Service.SelectAbility(fixture.Op(), first.Id, finish.AbilityId);
    var second = fixture.View().Run!.Offers!;
    True(second.Options.All(option => option.AbilityId != "thunder"));
    var ice = second.Options.Single(option => option.AbilityId == "ice");
    fixture.Service.SelectAbility(fixture.Op(), second.Id, "ice", ice.ReplaceableAbilityIds.Single());
    var state = fixture.View();
    True(state.Run!.Abilities.ContainsKey("conditional.teleport"));
    True(state.Run.Abilities.ContainsKey("conditional.finish"));
    True(!state.Run.Abilities.ContainsKey("fire"));
});
Check("high_level_pool_preserves_preferred_offer_pity_and_random_variation", () =>
{
    var catalog = Fixture.CatalogFixture();
    for (var i = 0; i < 300; i++)
        catalog.Abilities.Add(new AbilityDefinition { Id = "noise." + i, Category = AbilityCategory.Passive,
            JobIds = ["THM", "BLM"], MinPermanentLevel = 30, MaxRank = 1, Tags = ["other"] });
    using var fixture = new Fixture(project, catalog);
    fixture.Create();
    fixture.Service.SetAutoPickChoices(fixture.Op(), false); // exercises the stacking contract (auto-pick now defaults on)
    fixture.Service.GrantCareerExperience(fixture.Op(), "THM", 43_500);
    fixture.Enter();
    fixture.Service.AwardRunExperience(fixture.Op(), 2000);
    var gap = 0;
    var observed = new HashSet<string>();
    for (var i = 0; i < 12; i++)
    {
        var run = fixture.View().Run!;
        var offer = run.Offers!;
        var preferred = offer.Options.Any(option => catalog.Build("test.build").Prefers(catalog.Ability(option.AbilityId)));
        gap = preferred ? 0 : gap + 1;
        True(gap <= 2);
        foreach (var option in offer.Options) observed.Add(option.AbilityId);
        // Pick unrelated choices where possible so the preferred branch remains available.
        var selected = offer.Options.FirstOrDefault(option => !catalog.Build("test.build").Prefers(catalog.Ability(option.AbilityId))) ?? offer.Options[0];
        fixture.Service.SelectAbility(fixture.Op(), offer.Id, selected.AbilityId,
            selected.ReplacementRequired ? selected.ReplaceableAbilityIds[0] : null);
    }
    True(observed.Count > 6);
});
Check("two_characters_choose_independently_without_global_pause", () =>
{
    using var fixture = new Fixture(project);
    fixture.Create();
    fixture.Enter();
    fixture.Service.CreateCharacter(new Operation("other-create", "other", "other-character"), "THM");
    fixture.Service.EnterRun(new Operation("other-enter", "other", "other-character"), Fixture.Dungeon(), "test.build", 92);
    fixture.Service.AwardRunExperience(fixture.Op(), 20);
    var other = fixture.Service.AwardRunExperience(new Operation("other-xp", "other", "other-character"), 50);
    True(other.Run!.Level >= 2);
    True(fixture.View().Run!.Offers is not null);
    Reject("character-owner-mismatch", () => fixture.Service.GetCharacter("other", "character"));
});
Check("complete_loop_settlement_retry_restart_and_next_run_reset", () =>
{
    var catalog=Fixture.CatalogFixture();
    catalog.Abilities.Add(new AbilityDefinition { Id="threshold.thm", JobIds=["THM"], Category=AbilityCategory.Passive, MinPermanentLevel=2 });
    catalog.Abilities.Add(new AbilityDefinition { Id="threshold.blm", JobIds=["BLM"], Category=AbilityCategory.Passive, MinPermanentLevel=2 });
    using var fixture = new Fixture(project,catalog);
    fixture.Create();
    fixture.Service.GrantEquipment(fixture.Op(), "starter.staff");
    fixture.Service.Equip(fixture.Op(), "weapon", "starter.staff");
    fixture.Enter();
    var xpOperation = fixture.Op();
    var growth = fixture.Service.AwardRunExperience(xpOperation, 50, 50);
    fixture.Service.AwardRunExperience(xpOperation, 50, 50);
    var offer = growth.Run!.Offers!;
    fixture.Service.SelectAbility(fixture.Op(), offer.Id, offer.Options[0].AbilityId);
    fixture.Service.RecordBossDefeat(fixture.Op(), "boss", 50);
    var runId = fixture.View().Run!.Id;
    var settleOperation = fixture.Op();
    var settled = fixture.Service.SettleRun(settleOperation, runId);
    var anotherService = new RunService(fixture.Catalog, fixture.SavePath);
    var expectedReceipt=JsonSerializer.Serialize(settled);
    Equal(expectedReceipt,JsonSerializer.Serialize(anotherService.SettleRun(settleOperation, runId)));
    Equal(expectedReceipt,JsonSerializer.Serialize(anotherService.SettleRun(fixture.Op(), runId)));
    var unlocked=settled.NewlyEligibleDraftAbilities ?? throw new Exception("Missing unlock receipt");
    True(unlocked.Contains("threshold.thm"));
    True(!unlocked.Contains("threshold.blm"));
    Equal(1, fixture.View().Career.DungeonClears["dungeon"]);
    Equal(200L, settled.CareerExperienceAwarded);
    Equal(2, settled.PermanentLevelAfter);
    var next = fixture.Enter();
    Equal(1, next.Run!.Level);
    Equal(0, next.Run.ChoiceNumber);
    Equal(3, next.Run.RerollsRemaining);
    Equal(0, next.Run.ExcludedAbilities.Count);
    Equal("starter.staff", next.Career.Equipment["weapon"]);
    Equal(2, fixture.Service.PermanentLevel(next.Career, "THM"));
    True(next.Run.Abilities.ContainsKey("core.elements"));
});
Check("enemy_loot_and_field_quest_survive_restart_without_duplicate_grants", () =>
{
    using var fixture = new Fixture(project);
    fixture.Create();
    var quest = new FieldQuest("survey", "Survey", "chitin", "Chitin", 1, "boots");
    Reject("quest-not-accepted", () => fixture.Service.CompleteFieldQuest(fixture.Op(), quest));
    fixture.Service.AcceptFieldQuest(fixture.Op(), quest);
    Reject("quest-items-missing", () => fixture.Service.CompleteFieldQuest(fixture.Op(), quest));
    var run = fixture.Enter().Run!;
    var drop = fixture.Op();
    EnemyLoot[] items = [new("chitin", false), new("band", true)];
    fixture.Service.AwardEnemyLoot(drop, items);
    var recovered = new RunService(fixture.Catalog, fixture.SavePath);
    recovered.AwardEnemyLoot(drop, items);
    Equal(1, fixture.View().Career.QuestItems["chitin"]);
    Reject("career-change-during-run", () => recovered.Equip(fixture.Op(), new EquipmentDefinition("band", "Band", "accessory", 1, 70)));
    recovered.RecordBossDefeat(fixture.Op(), "boss");
    var settled = recovered.SettleRun(fixture.Op(), run.Id);
    Equal(1, settled.Loot!["band"]);
    Equal(1, recovered.SettleRun(fixture.Op(), run.Id).Loot!["chitin"]);
    recovered.CompleteFieldQuest(fixture.Op(), quest);
    recovered.CompleteFieldQuest(fixture.Op(), quest);
    var career = fixture.View().Career;
    True(career.OwnedEquipment.IsSupersetOf(["band", "boots"]));
    True(!career.QuestItems.ContainsKey("chitin"));
    Reject("equipment-level-required", () => recovered.Equip(fixture.Op(), new EquipmentDefinition("boots", "Boots", "boots", 30, 35)));
});
Check("fixed_challenge_loadout_does_not_generate_random_offers", () =>
{
    using var fixture = new Fixture(project);
    fixture.Create();
    fixture.Service.EnterRun(fixture.Op(), Fixture.Dungeon(), "test.build", 7, RunMode.FixedChallenge, ["fire", "ice"]);
    var state = fixture.Service.AwardRunExperience(fixture.Op(), 500, 30);
    Equal(1, state.Run!.Level);
    Equal(0, state.Run.PendingChoices);
    True(state.Run.Offers is null);
    Equal(30L, state.Run.EarnedCareerExperience);
});
Check("fixed_evolution_loadout_materializes_ancestors_without_extra_slots", () =>
{
    using var fixture = new Fixture(project);
    fixture.Create();
    fixture.Service.GrantCareerExperience(fixture.Op(), "THM", 43_500);
    var entered = fixture.Service.EnterRun(fixture.Op(), Fixture.Dungeon(activeSlots: 1), "test.build", 7,
        RunMode.FixedChallenge, ["fire.iv"]);
    True(entered.Run!.Abilities.ContainsKey("fire.iv"));
    True(!entered.Run.Abilities.ContainsKey("fire"));
});
Check("save_checksum_rejects_corruption_and_failed_operations_do_not_write", () =>
{
    using var fixture = new Fixture(project);
    fixture.Create();
    var prior = File.ReadAllBytes(fixture.SavePath);
    Reject("job-locked", () => fixture.Service.SelectJob(fixture.Op(), "BLM"));
    True(prior.SequenceEqual(File.ReadAllBytes(fixture.SavePath)));
    var bytes = File.ReadAllText(fixture.SavePath).Replace("character", "characteX", StringComparison.Ordinal);
    File.WriteAllText(fixture.SavePath, bytes);
    try { fixture.View(); throw new Exception("Expected checksum rejection."); }
    catch (InvalidDataException) { }
});
Check("concurrent_settlements_grant_one_reward_and_operation_payload_is_bound", () =>
{
    using var fixture = new Fixture(project);
    fixture.Create();
    fixture.Enter();
    fixture.Service.RecordBossDefeat(fixture.Op(), "boss");
    var runId = fixture.View().Run!.Id;
    var results = Enumerable.Range(0, 8).AsParallel().Select(i =>
        new RunService(fixture.Catalog, fixture.SavePath).SettleRun(new Operation("settle-" + i, "owner", "character"), runId)).ToList();
    Equal(1, results.Distinct().Count());
    Equal(1, fixture.View().Career.DungeonClears["dungeon"]);
    Equal(2, fixture.Service.PermanentLevel(fixture.View().Career, "THM"));
});

var actualCatalog = Path.Combine(project, "data/jobs/blackmage-v31.json");
if (File.Exists(actualCatalog))
{
    Check("marauder_starts_in_limsa_with_a_guaranteed_tank_kit_and_level_gated_routes", () =>
    {
        var catalog = SkillCatalog.Load(actualCatalog, Path.Combine(project, "data/jobs/marauder-starter.json"));
        using var fixture = new Fixture(project, catalog);
        var created = fixture.Service.CreateCharacter(fixture.Op(), "MRD").Career;
        Equal("limsa", created.OriginTownId);
        Equal("starter.mrd.axe", catalog.Job("MRD").StarterEquipmentId);
        var starting = fixture.Service.EnterRun(fixture.Op(), Fixture.Dungeon(), "mrd.foundation", 15).Run!;
        // Skills open by level (TC Action.ClassJobLevel): at Lv1 a Marauder owns only Heavy Swing; Rampart Lv8, Defiance Lv10,
        // Tomahawk Lv15 arrive with levels. The small Lv1 pool offers fewer cards instead of early skills.
        True(starting.Abilities.Keys.ToHashSet().SetEquals(["mrd.heavy_swing"]));
        var offer = fixture.Service.AwardRunExperience(fixture.Op(), 50).Run!.Offers!;
        True(offer.Options.Count >= 1 && offer.Options.All(option => catalog.Ability(option.AbilityId).MinPermanentLevel <= 1));
        fixture.Service.RecordBossDefeat(fixture.Op(), "boss");
        fixture.Service.SettleRun(fixture.Op(), starting.Id);
        var routeData = JsonDocument.Parse(File.ReadAllText(Path.Combine(project, "config/dungeons/windcut-quarry.json"))).RootElement;
        var route = routeData.GetProperty("dungeon");
        var region = new DungeonDefinition(route.GetProperty("id").GetString()!, route.GetProperty("minimumPermanentLevel").GetInt32(),
            route.GetProperty("requiredBossIds").EnumerateArray().Select(row => row.GetString()!).ToList());
        Equal(8, region.MinimumPermanentLevel);
        fixture.Service.GrantCareerExperience(fixture.Op(), "MRD", 2000);
        Equal(7, fixture.Service.PermanentLevel(fixture.View().Career, "MRD"));
        foreach (var mode in new[] { RunMode.Roguelike, RunMode.FixedChallenge })
            Reject("dungeon-locked", () => fixture.Service.EnterRun(fixture.Op(), region, "mrd.foundation", 16, mode, ["mrd.heavy_swing"]));
        fixture.Service.GrantCareerExperience(fixture.Op(), "MRD", 700);
        var eligible = fixture.Service.EnterRun(fixture.Op(), region, "mrd.foundation", 17, RunMode.FixedChallenge,
            ["mrd.heavy_swing","mrd.maim"]).Run!;
        Equal(8, eligible.PermanentLevelAtEntry);
        True(eligible.Abilities.ContainsKey("mrd.maim") && eligible.Abilities.ContainsKey("tank.rampart") &&
            !eligible.Abilities.ContainsKey("mrd.defiance")); // Defiance opens at Lv10
    });
    Check("overpower_is_a_guaranteed_marauder_role_skill_from_level_ten", () =>
    {
        var catalog = SkillCatalog.Load(actualCatalog, Path.Combine(project,"data/jobs/marauder-starter.json"));
        foreach (var level in new[] {9,10})
        {
            using var f = new Fixture(project,catalog);
            f.Service.CreateCharacter(f.Op(),"MRD");
            var xp = Enumerable.Range(1,level-1).Sum(x=>RunService.CareerExperienceToNext(x));
            f.Service.GrantCareerExperience(f.Op(),"MRD",xp);
            var run = f.Service.EnterRun(f.Op(),Fixture.Dungeon(),"mrd.foundation",17).Run!;
            Equal(level,run.PermanentLevelAtEntry);
            Equal(level==10,run.Abilities.ContainsKey("mrd.overpower"));
        }
    });

    Check("starting_town_survives_job_change_and_reload_and_healer_enters_with_role_essentials", () =>
    {
        var catalog = SkillCatalog.Load(actualCatalog, Path.Combine(project, "data/jobs/conjurer-starter.json"));
        using var fixture = new Fixture(project, catalog);
        var created = fixture.Service.CreateCharacter(fixture.Op(), "CNJ");
        Equal("gridania", created.Career.OriginTownId);
        var run = fixture.Service.EnterRun(fixture.Op(), Fixture.Dungeon(), "cnj.foundation", 73).Run!;
        True(run.Abilities.Keys.ToHashSet().SetEquals(["cnj.stone"])); // Cure opens at CNJ Lv2
        var offer = fixture.Service.AwardRunExperience(fixture.Op(), 50).Run!.Offers!;
        True(offer.Options.Count >= 3 && offer.Options.All(option => option.AbilityId.StartsWith("cnj.") && option.AbilityId != "cnj.aero"));
        fixture.Service.RecordBossDefeat(fixture.Op(), "boss");
        fixture.Service.SettleRun(fixture.Op(), run.Id);
        fixture.Service.UnlockJob(fixture.Op(), "THM");
        fixture.Service.SelectJob(fixture.Op(), "THM");
        var reloaded = new RunService(catalog, fixture.SavePath).GetCharacter("owner", "character");
        Equal("THM", reloaded.Career.SelectedJobId);
        Equal("gridania", reloaded.Career.OriginTownId);
    });
    Check("actual_level_one_thaumaturge_gets_usable_construct_choices", () =>
    {
        var catalog = SkillCatalog.Load(actualCatalog);
        using var fixture = new Fixture(project, catalog);
        fixture.Create();
        fixture.Service.SetAutoPickChoices(fixture.Op(), false); // exercises the stacking contract (auto-pick now defaults on)
        var entered = fixture.Service.EnterRun(fixture.Op(), Fixture.Dungeon(), "thm.foundation", 773);
        Equal(1, entered.Run!.PermanentLevelAtEntry);
        True(entered.Run.Abilities.ContainsKey("thm.blizzard"));
        var growth = fixture.Service.AwardRunExperience(fixture.Op(), 50, 20);
        True(growth.Run!.Offers!.Options.Count >= 3);
        var offer = growth.Run.Offers;
        var selected = offer.Options[0];
        fixture.Service.SelectAbility(fixture.Op(), offer.Id, selected.AbilityId);
        True(fixture.View().Run!.ChoiceNumber == 1);
        fixture.Service.RecordBossDefeat(fixture.Op(), "boss");
        var settlement = fixture.Service.SettleRun(fixture.Op(), entered.Run.Id);
        True(settlement.Cleared);
        Equal(2, settlement.PermanentLevelAfter);
    });
    Check("actual_local_audited_catalog_three_build_career_run_settlement", () =>
    {
        var catalog = SkillCatalog.Load(actualCatalog);
        True(catalog.Builds.Count >= 3);
        var sourceAbilities = catalog.Abilities.Where(ability => ability.SourceActionIds.Count > 0).ToList();
        True(sourceAbilities.Count >= 10);
        foreach (var build in catalog.Builds.Where(build => build.JobIds.Contains("BLM")))
        {
            using var fixture = new Fixture(project, catalog);
            fixture.Create();
            fixture.Service.GrantCareerExperience(fixture.Op(), "THM", 495_000);
            foreach (var flag in catalog.Job("BLM").RequiredUnlocks) fixture.Service.GrantUnlockFlag(fixture.Op(), flag);
            fixture.Service.UnlockJob(fixture.Op(), "BLM");
            fixture.Service.SelectJob(fixture.Op(), "BLM");
            var entered = fixture.Service.EnterRun(fixture.Op(), Fixture.Dungeon(), build.Id, 899);
            True(entered.Run!.Abilities.Count > 0);
            fixture.Service.AwardRunExperience(fixture.Op(), 1000, 40);
            for (var choices = 0; choices < 4 && fixture.View().Run!.Offers is not null; choices++)
            {
                var offer = fixture.View().Run!.Offers!;
                var option = offer.Options[0];
                fixture.Service.SelectAbility(fixture.Op(), offer.Id, option.AbilityId,
                    option.ReplacementRequired ? option.ReplaceableAbilityIds[0] : null);
            }
            fixture.Service.RecordBossDefeat(fixture.Op(), "boss");
            True(fixture.Service.SettleRun(fixture.Op(), entered.Run.Id).Cleared);
        }
    });
}

var persistence = new List<object>();
PersistenceChecks.Run(project, Check, persistence);

var report = new { schemaVersion = 1, executedAtUtc = DateTimeOffset.UtcNow,
    scope = "Authoritative career, build offers, role guarantees and persistent run lifecycle engineering checks. No rendered gameplay or human balance acceptance.",
    actualCatalogPresent = File.Exists(actualCatalog), passed = evidence.Count - failed, failed, checks = evidence, persistence };
File.WriteAllText(Path.Combine(project, "evidence/run-checks-v31.json"), JsonSerializer.Serialize(report, new JsonSerializerOptions { WriteIndented = true }));
Console.WriteLine(JsonSerializer.Serialize(report, new JsonSerializerOptions { WriteIndented = true }));
return failed == 0 ? 0 : 1;

void Check(string name, Action action)
{
    try { action(); evidence.Add(new { name, passed = true }); }
    catch (Exception error) { failed++; evidence.Add(new { name, passed = false, error = error.ToString() }); }
}
static void True(bool condition) { if (!condition) throw new Exception("Expected true."); }
static void Equal<T>(T expected, T actual)
{
    if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"Expected {expected}, got {actual}.");
}
static void Reject(string code, Action action)
{
    try { action(); throw new Exception("Expected rejection " + code); }
    catch (RuleException error) when (error.Code == code) { }
}
static string FindProject()
{
    var directory = new DirectoryInfo(Directory.GetCurrentDirectory());
    while (directory is not null)
    {
        if (File.Exists(Path.Combine(directory.FullName, "docs/MASTER-SPEC-V3.1.md"))) return directory.FullName;
        var nested = Path.Combine(directory.FullName, "outputs/FFXIVReimagined");
        if (File.Exists(Path.Combine(nested, "docs/MASTER-SPEC-V3.1.md"))) return nested;
        directory = directory.Parent;
    }
    throw new Exception("Project root was not found.");
}

sealed class TrialClock : TimeProvider
{
    private DateTimeOffset now = DateTimeOffset.UnixEpoch;
    public override DateTimeOffset GetUtcNow() => now;
    public void Advance(int seconds) => now = now.AddSeconds(seconds);
}

sealed class Fixture : IDisposable
{
    private int sequence;
    private readonly string directory;
    public string SavePath { get; }
    public SkillCatalog Catalog { get; }
    public RunService Service { get; }
    public Fixture(string project, SkillCatalog? catalog = null)
    {
        directory = Path.Combine(project, "state/run-checks", Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(directory);
        SavePath = Path.Combine(directory, "career.json");
        Catalog = catalog ?? CatalogFixture();
        // Tests reshape the fixture pool; the allowed list is rebuilt explicitly from the abilities the test kept or added
        // (the engine no longer treats an empty list as "allow everything").
        foreach (var job in Catalog.Jobs.Where(j => j.Name.StartsWith("Test ", StringComparison.Ordinal)))
        {
            job.AllowedSkillIds.Clear();
            job.AllowedSkillIds.AddRange(Catalog.Abilities.Where(a => a.IsPoolAbility).Select(a => a.Id));
        }
        Service = new RunService(Catalog, SavePath);
    }
    public Operation Op() => new("op-" + ++sequence, "owner", "character");
    public CharacterView Create() => Service.CreateCharacter(Op(), "THM");
    public CharacterView Enter(int activeSlots = 6) => Service.EnterRun(Op(), Dungeon(activeSlots), "test.build", 123);
    public CharacterView View() => Service.GetCharacter("owner", "character");
    public static DungeonDefinition Dungeon(int activeSlots = 6) => new("dungeon", 1, ["boss"], 100, activeSlots, 6);
    public void Dispose() => Directory.Delete(directory, recursive: true);

    // The draft pool is explicit: an empty allowed list never means "allow everything".
    static readonly List<string> FixturePool = ["fire", "ice", "thunder", "fire.iv", "late.spell", "passive.reserve", "passive.movement", "passive.focus"];
    public static SkillCatalog CatalogFixture() => new()
    {
        Jobs = [
            new JobDefinition { Id = "THM", Name = "Test thaumaturge", CoreAbilityIds = ["core.elements"], RequiredRoleAbilityIds = ["role.escape"],
                AllowedSkillIds = [.. FixturePool] },
            new JobDefinition { Id = "BLM", Name = "Test black mage", BaseJobId = "THM", ProgressionTrackId = "THM",
                PromotionLevel = 30, RequiredUnlocks = ["thm.trial"], CoreAbilityIds = ["core.elements"], RequiredRoleAbilityIds = ["role.escape"],
                AllowedSkillIds = [.. FixturePool] }
        ],
        Abilities = [
            new AbilityDefinition { Id = "core.elements", Category = AbilityCategory.Innate },
            new AbilityDefinition { Id = "role.escape", Category = AbilityCategory.Tactical },
            new AbilityDefinition { Id = "fire", Category = AbilityCategory.Active, FamilyId = "fire", Tags = ["preferred"] },
            new AbilityDefinition { Id = "ice", Category = AbilityCategory.Active, FamilyId = "ice" },
            new AbilityDefinition { Id = "thunder", Category = AbilityCategory.Active, FamilyId = "thunder" },
            new AbilityDefinition { Id = "fire.iv", Category = AbilityCategory.Evolution, FamilyId = "fire", Rank = 2,
                MinPermanentLevel = 30, RequiresAll = ["fire"], Replaces = ["fire"], Tags = ["preferred"] },
            new AbilityDefinition { Id = "late.spell", Category = AbilityCategory.Active, MinPermanentLevel = 100 },
            new AbilityDefinition { Id = "passive.reserve", Category = AbilityCategory.Passive, Tags = ["preferred"], MaxRank = 5 },
            new AbilityDefinition { Id = "passive.movement", Category = AbilityCategory.Passive },
            new AbilityDefinition { Id = "passive.focus", Category = AbilityCategory.Passive }
        ],
        Builds = [new BuildDefinition { Id = "test.build", JobIds = ["THM", "BLM"], StartingAbilityIds = ["fire"], PreferredTags = ["preferred"] }]
    };
}
