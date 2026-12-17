using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

var project = args.Length > 0 ? Path.GetFullPath(args[0]) : Path.GetFullPath("outputs/FFXIVReimagined");
// The selective runner supplies its existing per-run directory. Never accept
// an arbitrary destination or change the input project for isolated checks.
var suiteOutput = Environment.GetEnvironmentVariable("REIMAGINED_SUITE_OUTPUT");
if (suiteOutput != null)
{
    var results = Path.Combine(project, "work/e27/suite/results");
    if (!Path.IsPathFullyQualified(suiteOutput) ||
        !System.Text.RegularExpressions.Regex.IsMatch(Path.GetRelativePath(results, suiteOutput),
            @"\A[0-9]{8}-[0-9]{6}-impacted-[a-f0-9]{8}\z") ||
        !Directory.Exists(suiteOutput) || File.GetAttributes(suiteOutput).HasFlag(FileAttributes.ReparsePoint))
    {
        Console.Error.WriteLine("Expected an existing isolated suite result directory.");
        return 2;
    }
}
var reportRoot = suiteOutput ?? project;
var catalog = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
var checks = new List<object>();
var failed = 0;

void Require(bool condition, string detail)
{
    if (!condition) throw new InvalidOperationException(detail);
}

void Check(string name, Action test)
{
    try { test(); checks.Add(new { name, passed = true }); Console.WriteLine("PASS " + name); }
    catch (Exception error) { failed++; checks.Add(new { name, passed = false, error = error.Message }); Console.WriteLine("FAIL " + name + " " + error.Message); }
}

RunState Run(string job = "THM", int level = 1, string build = "thm.foundation", params string[] selected)
{
    var state = new RunState { Id = "run-1", CharacterId = "character-1", JobId = job,
        BuildId = build, PermanentLevelAtEntry = level,
        // Fixture characters have done their class/job quests; the quest gate itself is checked through RunService (Paean).
        AbilityQuestsAtEntry = catalog.Abilities.Select(a => a.RequiredQuestId).Where(q => q > 0).ToHashSet() };
    foreach (var ability in catalog.Abilities.Where(ability => ability.Category == AbilityCategory.Innate &&
        ability.MinPermanentLevel <= level && ability.JobIds.Contains(job))) state.Abilities[ability.Id] = 1;
    foreach (var id in selected.Length == 0 ? ["thm.blizzard"] : selected) state.Abilities[id] = 1;
    return state;
}

EncounterDefinition Dummy(int count = 1, int health = 10000000, IReadOnlyList<EnemyAttackDefinition>? attacks = null) =>
    new("test-encounter", "Rule validation", Enumerable.Range(0, count).Select(index => new EnemyDefinition(
        "enemy-" + index, "Original visual monster validation", new CombatPoint(0.8 * index, 8),
        health, true, 30, Attacks: attacks ?? [])).ToArray());

Check("paean_requires_bard_level_and_completed_quest_for_preview_entry_and_cast", () =>
{
    const string id = "brd.wardens_paean";
    var temp = Directory.CreateTempSubdirectory("paean-");
    try
    {
        var service = new RunService(catalog,Path.Combine(temp.FullName,"save.json"));
        var dungeon = new DungeonDefinition("test",1,["boss"]);
        Operation Op() => new(Guid.NewGuid().ToString("N"),"owner","bard");
        bool Preview() => service.PreviewStartingBuilds("owner","bard",dungeon)["brd.foundation"].ContainsKey(id);
        service.CreateCharacter(Op(),"ARC");
        service.GrantCareerExperience(Op(),"ARC",Enumerable.Range(1,33).Sum(RunService.CareerExperienceToNext));
        service.GrantUnlockFlag(Op(),"jobquest.66621");
        service.UnlockJob(Op(),"BRD");
        service.SelectJob(Op(),"BRD");
        Require(!Preview(),"Lv34 granted Paean.");
        service.GrantCareerExperience(Op(),"ARC",RunService.CareerExperienceToNext(34));
        Require(!Preview(),"Lv35 without the quest granted Paean.");
        service.GrantUnlockFlag(Op(),"jobquest.66622");
        Require(Preview(),"The quest reward is absent from the starting preview.");
        var run = service.EnterRun(Op(),dungeon,"brd.foundation",1).Run!;
        Require(run.Abilities.ContainsKey(id) && run.AbilityQuestsAtEntry.Contains(66622),"Missing on real entry.");
        var world = new CombatWorld(catalog,Dummy()); world.AddActor("bard",run,new(0,0));
        Require(world.RequestAbility("bard",id).Accepted,"The acquired tactical could not be used on oneself.");
    }
    finally { temp.Delete(true); }
});

Check("paean_cleans_one_removable_status_or_wards_one_enemy_application_without_negating_damage", () =>
{
    const string id="brd.wardens_paean";
    var attack=new EnemyAttackDefinition("pulse",Radius:2,Damage:10,TelegraphSeconds:.25,RecoverySeconds:.5,
        TargetsPlayerPosition:false,BindSeconds:5,SourceBindStatusId:13,Poison:new("uncleansable",0,30,3));
    var kit=Run("BRD",35,"brd.foundation",id);
    kit.AbilityQuestsAtEntry.Add(66622);
    var world=new CombatWorld(catalog,Dummy(attacks:[attack]));
    world.AddActor("bard",kit,new(30,8));
    world.AddActor("ally",Run(),new(0,8));
    world.AddActor("far",Run(),new(-1,8));
    world.SetAutoCast("bard",false); world.SetAutoCast("ally",false); world.SetAutoCast("far",false);
    Require(world.RequestAbility("bard",id,"far").Reason=="target-out-of-range-or-sight" &&
        world.RequestAbility("bard",id,"enemy-0").Reason=="no-living-target","Invalid targets started a cooldown.");
    Require(world.RequestAbility("bard",id,"ally").Accepted,"30m boundary failed.");
    ActorSnapshot Ally() => world.Snapshot().Actors.Single(a=>a.Id=="ally");
    var ward=Ally().Statuses!.Single();
    Require(ward is {SourceId:"bard",SourceStatusId:866,ExpiresAt:1800} &&
        world.Snapshot().Actors.Single(a=>a.Id=="bard").NextCastAt==0,"Wrong status, duration or GCD.");
    Require(world.RequestAbility("bard",id).Reason=="cooldown","45s recast not enforced.");
    world.Advance(106);
    Require(Ally().Health==990 && Ally().Statuses!.Single().Id=="uncleansable" &&
        world.Snapshot().Events.Count(e=>e.Kind=="status-prevented"&&e.TargetId=="ally")==1,
        "The first hit should still damage and poison, but lose its removable Bind.");
    world.Advance(45);
    Require(Ally().Statuses!.Any(s=>s.SourceStatusId==13),"Second bind was also prevented.");
    world.Advance(2549);
    Require(world.RequestAbility("bard",id,"ally").Accepted,"Recast should be ready at the exact 45s boundary.");
    Require(Ally().Statuses!.Single().Id=="uncleansable" && world.Snapshot().Events.Any(e=>
        e.Kind=="status-cleansed" && e.SourceActionId==3561 && e.TargetId=="ally"),"Cleanse removed extra effects or also granted the ward.");

    var waiting=new CombatWorld(catalog,Dummy(attacks:[attack with {TelegraphSeconds=31}]));
    waiting.AddActor("bard",kit,new(0,8)); waiting.SetAutoCast("bard",false);
    Require(waiting.RequestAbility("bard",id).Accepted,"Self ward failed.");
    waiting.Advance(1800);
    Require(waiting.Snapshot().Actors.Single().Statuses!.Count==0,"Ward survived its exact expiry.");
    waiting.Advance(155);
    Require(waiting.Snapshot().Actors.Single().Statuses!.Any(s=>s.SourceStatusId==13),"An expired ward still blocked.");
    var auto=new CombatWorld(catalog,Dummy(attacks:[attack with {Poison=new("removable",0,30,3,Removable:true)}]));
    auto.AddActor("bard",kit,new(10,8)); auto.AddActor("ally",Run(),new(0,8)); auto.SetAutoCast("ally",false);
    auto.Advance(107);
    var recipient=auto.Snapshot().Actors.Single(a=>a.Id=="ally");
    Require(recipient.Statuses!.Single().Id=="removable" && auto.Snapshot().Events.Any(e=>
        e.Kind=="utility-used" && e.SourceActionId==3561 && e.TargetId=="ally" && e.Tick>105),
        "AUTO spent Paean early or did not remove exactly one effect on a real party member.");
});

Check("overpower_hits_visible_enemies_around_the_wielder_and_preserves_target_and_gcd", () =>
{
    EnemyDefinition Mob(string id, double x, double z, bool targetable = true) =>
        new(id,id,new(x,z),9000,Attacks:[new("bite",Damage:0)],Targetable:targetable);
    foreach (var job in new[] { "MRD", "WAR" })
    foreach (var stance in new[] { true, false })
    {
        var enemies = new[] { Mob("near",-2,0), Mob("boundary",5,0), Mob("far",5.01,0),
            Mob("occluded",0,2), Mob("untargetable",1,0,false) };
        var world = new CombatWorld(catalog,new("circle","circle",enemies),new OccludedSpellTarget());
        world.AddActor("tank",Run(job,30,job == "WAR" ? "war.foundation" : "mrd.foundation",
            "mrd.overpower","mrd.defiance","mrd.heavy_swing"),new(0,0));
        world.SetAutoCast("tank",false);
        if (!stance)
        {
            Require(world.RequestAbility("tank","mrd.defiance").Accepted,"Could not turn off Defiance.");
            // Real kits (data/jobs manifest): the stance toggle holds the oGCD animation lock; wait it out before the weaponskill.
            world.Advance((int)Math.Max(0, world.Snapshot().Actors.Single().AnimationLockUntil - world.Tick));
        }
        var swingAt = world.Tick;
        Require(world.SetTarget("tank","far").Accepted,"Could not select distant enemy.");
        var overpower = world.RequestAbility("tank","mrd.overpower","far");
        Require(overpower.Accepted,$"Distant selection blocked caster area ({job}, stance {stance}): {overpower.Reason}.");
        var result = world.Snapshot();
        var hits = result.Events.Where(e=>e.Kind=="damage" && e.AbilityId=="mrd.overpower").ToArray();
        Require(hits.Length==2 && hits.All(e=>e.SourceActionId==41 && e.Amount==110) &&
            hits.Select(e=>e.TargetId).ToHashSet().SetEquals(["near","boundary"]),"Wrong wounds, radius or line of sight.");
        foreach (var victim in result.Enemies)
        {
            var expected = victim.Id is "near" or "boundary" ? 110 * (stance ? 50 : 5) : 0;
            Require((victim.EnmityByActor?.GetValueOrDefault("tank") ?? 0)==expected,"Wrong threat on " + victim.Id);
        }
        var actor = result.Actors.Single();
        Require(actor.TargetId=="far" && actor.NextCastAt==swingAt+150,"Casting changed target or cadence.");
        Require(!world.RequestAbility("tank","mrd.heavy_swing","near").Accepted,"The weaponskill did not lock the shared recast.");
    }
    var emptyWorld = new CombatWorld(catalog,new("empty-circle","empty-circle",[Mob("distant",20,0)]));
    emptyWorld.AddActor("tank",Run("MRD",10,"mrd.foundation","mrd.overpower"),new(0,0));
    emptyWorld.SetAutoCast("tank",false);
    emptyWorld.SetTarget("tank",null);
    Require(emptyWorld.RequestAbility("tank","mrd.overpower").Accepted,"No enemy selection should be necessary.");
    Require(emptyWorld.Snapshot().Events.All(e=>e.Kind!="damage"),"An empty-radius swing dealt damage.");
    emptyWorld.Advance(149);
    Require(!emptyWorld.RequestAbility("tank","mrd.overpower").Accepted,"Empty swing did not spend its recast.");
    emptyWorld.Advance();
    Require(emptyWorld.RequestAbility("tank","mrd.overpower").Accepted,"Recast did not end at 2.5 seconds.");
});

Check("mismatched_weapon_blocks_manual_auto_and_companion_job_actions", () =>
{
    foreach (bool ai in new[] {false,true})
    {
        var world=new CombatWorld(catalog,Dummy());
        var run=Run("ARC",6,"arc.foundation","arc.heavy_shot","arc.raging_strikes");
        world.AddActor("archer",run,new(0,0),autoPilot:ai,jobWeaponReady:false);
        world.SetMoveInput("archer",1,0);
        foreach(var id in run.Abilities.Keys.Where(id=>id.StartsWith("arc.")))
            Require(world.RequestAbility("archer",id,"enemy-0").Reason=="weapon-job-mismatch","Manual skill accepted: "+id);
        world.SetAutoCast("archer",true);
        world.Advance(360);
        var snapshot=world.Snapshot();
        var actor=snapshot.Actors.Single();
        Require(!actor.JobWeaponReady && actor.AutoCast && actor.Mana==actor.MaxMana,"Incorrect weapon or auto state");
        Require(actor.AbilityCooldowns!.Count==0 && actor.NextCastAt==0,"Rejected skill consumed a cooldown");
        Require(!snapshot.Events.Any(e=>e.ActorId=="archer" && e.Kind is "cast-started" or "cast-completed" or "utility-used"),"Automatic action used");
        if(!ai) Require(actor.Position.X>0,"Weapon mismatch blocked movement");
    }
});

Check("ai_tank_brings_pursuing_mobs_together_with_healer_support_and_stops_when_support_leaves", () =>
{
    foreach (var pattern in new[] { "supported", "out-of-range", "healer-leaves", "healer-loses-sight", "human" })
    {
        var nip = new EnemyAttackDefinition("nip","single",.5,Damage:10);
        EnemyDefinition Mob(string id, double x) => new(id,id,new(x,0),20000,Attacks:[nip],PursuitSpeed:1.4);
        var corridor = new HealerDoorway();
        var world = new CombatWorld(catalog,new("two-packs","Two packs",[Mob("near",1),Mob("far",13)]),corridor);
        var tank = Run("MRD",15,"mrd.foundation","mrd.heavy_swing","mrd.overpower","mrd.defiance","mrd.tomahawk");
        world.AddActor("tank",tank,new(0,0),autoPilot:pattern!="human");
        world.AddActor("healer",Run("CNJ",15,"cnj.foundation","cnj.cure"),new(pattern=="out-of-range"?30:-3,0));
        world.SetAutoCast("healer",false);
        Require(world.RequestAbility("tank","mrd.heavy_swing","near").Accepted,"Initial tag failed.");
        world.Advance(24);
        var started=world.Snapshot().Events.Any(e => e.Kind=="tank-pull-started" && e.TargetId=="far");
        Require(started == (pattern is "supported" or "healer-leaves" or "healer-loses-sight"),"Wrong pull start for " + pattern);
        if (pattern=="healer-leaves") world.RemoveActor("healer");
        if (pattern=="healer-loses-sight") corridor.Closed=true;
        world.Advance(420);
        var result=world.Snapshot();
        if (started) Require(result.Events.Any(e=>e.Kind=="tank-pull-stopped" && (pattern=="supported" || e.Tick<=26)),
            "Failed to stop with the pack or after losing healer.");
        if (pattern=="supported")
        {
            var hits=result.Events.Where(e=>e.Kind=="damage" && e.AbilityId=="mrd.overpower").GroupBy(e=>e.InstanceId);
            Require(hits.Any(group=>group.Select(e=>e.TargetId).Distinct().Count()==2) &&
                result.Enemies.All(e=>e.EnmityTargetId=="tank"),"Pull failed to collect and hold both mobs.");
        }
        if (pattern=="human") Require(result.Actors.Single(a=>a.Id=="tank").Position==new CombatPoint(0,0),
            "AUTO moved a human-controlled tank.");
    }
});

Check("tank_recovers_a_healers_loose_enemy_with_ranged_enmity_without_redirecting_a_locked_hit", () =>
{
    var windup = new EnemyAttackDefinition("bite","single",4,Damage:60);
    var world = new CombatWorld(catalog,new("loose-add","Loose add",[
        new EnemyDefinition("held","Held",new(0,1),20000,Attacks:[windup]),
        new EnemyDefinition("loose","Loose",new(12,0),20000,Attacks:[windup])]));
    world.AddActor("tank",Run("WAR",30,"mrd.foundation","mrd.defiance","mrd.tomahawk","mrd.heavy_swing"),new(0,0));
    world.AddActor("healer",Run("CNJ",15,"cnj.foundation","cnj.stone","cnj.cure"),new(11,0));
    world.SetAutoCast("tank",false);
    world.SetAutoCast("healer",false);
    world.RequestAbility("tank","mrd.heavy_swing","held");
    world.RequestAbility("healer","cnj.stone","loose");
    world.Advance(150);
    EnemySnapshot Loose() => world.Snapshot().Enemies.Single(e=>e.Id=="loose");
    Require(Loose().EnmityTargetId=="healer" && Loose().AttackTargetId=="healer","Failed to set up a locked attack on healer.");
    world.SetAutoPilot("tank",true);
    world.SetAutoCast("tank",true);
    world.Advance();
    Require(Loose().EnmityTargetId=="tank" && Loose().AttackTargetId=="healer" &&
        world.Snapshot().Events.Any(e=>e.Kind=="damage" && e.AbilityId=="mrd.tomahawk" && e.TargetId=="loose"),
        "Tank failed to separate threat recovery from the already locked attack.");
});

Check("ai_tank_faces_an_enmity_aimed_boss_cleave_away_from_the_backline", () =>
{
    foreach (var pilot in new[]{true,false})
    {
        var cleave = new EnemyAttackDefinition("frontal","cone",1,Radius:10,Damage:160,TargetsPlayerPosition:false);
        var world = new CombatWorld(catalog,new("boss-facing","Boss facing",[
            new EnemyDefinition("boss","Boss",new(0,0),50000,true,Attacks:[cleave])]));
        world.AddActor("tank",Run("MRD",10,"mrd.foundation","mrd.defiance","mrd.heavy_swing"),new(0,2),autoPilot:pilot);
        world.AddActor("mage",Run(),new(0,7));
        world.SetAutoCast("mage",false);
        world.RequestAbility("tank","mrd.heavy_swing","boss");
        world.Advance(151);
        var state=world.Snapshot();
        var aim=state.Events.Single(e=>e.Kind=="enemy-telegraph").AttackFootprint!;
        Require((aim.Direction.Z < 0)==pilot && aim.Origin==new CombatPoint(0,0),"Boss facing did not follow the actual tank position.");
        Require(state.Actors.Single(a=>a.Id=="mage").Health==(pilot?1000:840),"Unexpected backline cleave result.");
    }
});

Check("ballad_radius_duplicates_proc_recharge_expiry_and_manual_policy", () =>
{
    const string song="brd.mages_ballad", arrow="arc.bloodletter";
    var world=new CombatWorld(catalog,Dummy());
    var bard=Run("BRD",30,"brd.foundation","arc.heavy_shot",arrow,song);
    foreach (var id in new[]{"bard","duet"}) world.AddActor(id,bard,new(0,0));
    foreach (var (id,pos) in new[]{("near",50.0),("far",50.01)}) world.AddActor(id,Run(),new(pos,0));
    foreach (var id in new[]{"bard","duet","near","far"})world.SetAutoCast(id,false);
    ActorSnapshot Actor(string id)=>world.Snapshot().Actors.Single(a=>a.Id==id);
    foreach (var id in new[]{"bard","duet"})Require(world.RequestAbility(id,song).Accepted,"Song rejected");
    Require(Actor("bard").BardSong is {StartedAt:0,ExpiresAt:2700} && Actor("near").Statuses!.Count(s=>s.SourceStatusId==2217)==1 &&
        !Actor("far").Statuses!.Any(s=>s.SourceStatusId==2217),"50m edge/non-stacking");
    Require(world.RequestAbility("bard",arrow,"enemy-0").Accepted && world.Snapshot().Events.Last(e=>e.Kind=="damage").Amount==131,"rounded +1% once");
    world.Advance(36);
    Require(world.RequestAbility("bard",arrow,"enemy-0").Accepted && Actor("bard").ArrowCharges is {Available:0,Maximum:2,NextChargeAt:900},"shared charges");
    Require(world.RequestAbility("bard",arrow,"enemy-0").Reason=="cooldown" && Actor("bard").NextCastAt==0,"oGCD/empty charges");
    world.Advance(864);
    var procs=world.Snapshot().Events.Where(e=>e.ActorId=="bard" && e.Kind=="repertoire-triggered").ToArray();
    Require(procs.Any(e=>e.Amount==450) && procs.All(e=>e.Tick%180==0) && Actor("bard").ArrowCharges!.Available>0,"Repertoire restored actual charge time");
    world.RemoveActor("duet");
    Require(Actor("near").Statuses!.Single(s=>s.SourceStatusId==2217).SourceId=="bard","remaining singer");
    world.Advance(1800);
    Require(Actor("bard").BardSong==null && !Actor("near").Statuses!.Any(s=>s.SourceStatusId==2217) &&
        world.RequestAbility("bard",song).Reason=="cooldown","45s duration / 120s cooldown");
    var idle=new CombatWorld(catalog);idle.AddActor("bard",bard,new(0,0));idle.SetAutoCast("bard",false);
    Require(idle.RequestAbility("bard",song).Reason=="requires-combat","Out-of-combat song");
    var auto=new CombatWorld(catalog,Dummy());auto.AddActor("bard",bard,new(0,0));auto.SetBurstPolicy("bard","manual");auto.Advance();
    Require(auto.Snapshot().Actors[0].BardSong==null,"Manual holds song");auto.SetBurstPolicy("bard","situational");auto.Advance(150);
    Require(auto.Snapshot().Actors[0].BardSong!=null,"AUTO never sang");
});

Check("archer_mobile_shots_hawks_eye_raging_strikes_and_venom_ticks", () =>
{
    var world=new CombatWorld(catalog,Dummy());
    const string heavy="arc.heavy_shot", straight="arc.straight_shot", buff="arc.raging_strikes", venom="arc.venomous_bite";
    world.AddActor("archer",Run("ARC",6,"arc.foundation",heavy,straight,buff,venom),new(0,-17));
    world.SetAutoCast("archer",false);
    bool Shoot(string id) => world.RequestAbility("archer",id,"enemy-0").Accepted;
    bool HasStatus(int row) => world.Snapshot().Actors.Single().Statuses!.Any(s=>s.SourceStatusId==row);
    Require(!Shoot(straight),"Straight Shot lost its proc requirement.");
    world.SetMoveInput("archer",0,-1);world.Advance();
    Require(!Shoot(heavy),"Heavy Shot connected beyond 25m.");
    world.SetMoveInput("archer",0,1);world.Advance(2);
    Require(Shoot(heavy) && world.Snapshot().Events.Any(e=>e.Kind=="damage" && e.SourceActionId==97 && e.Amount==160),
        "Moving at the edge of range prevented the instant shot.");
    world.SetMoveInput("archer",0,0);
    for (var i=0;i<100 && !HasStatus(3861);i++) {world.Advance(150);Require(Shoot(heavy),"Heavy Shot failed.");}
    var eye=world.Snapshot().Actors.Single().Statuses!.Single(s=>s.SourceStatusId==3861);
    Require(eye.ExpiresAt-eye.StartedAt==1800,"Hawk's Eye duration should be 30 seconds.");
    world.Advance(150);Require(Shoot(straight) && !HasStatus(3861),"Straight Shot failed to consume Hawk's Eye.");
    Require(Shoot(buff) && HasStatus(125) && !Shoot(buff),"Burst buff did not lock its cooldown.");
    world.Advance(150);Require(Shoot(venom),"Venomous Bite failed.");
    Require(world.Snapshot().Events.Any(e=>e.Kind=="damage" && e.SourceActionId==100 && e.Amount==115),"Raging Strikes did not affect the bite.");
    var shotEvents = world.Snapshot().Events
        .Where(e=>e.ActorId=="archer" && (e.Kind=="cast-completed" || e.Kind=="utility-used"))
        .GroupBy(e=>e.SourceActionId).Select(group=>group.First()).OrderBy(e=>e.Tick).ToArray();
    Require(shotEvents.Select(e=>e.SourceActionId).ToHashSet().SetEquals([97,98,100,101]),"Missing original archer action events.");
    if (args.Contains("--archer-events"))
    {
        var output=Path.Combine(reportRoot,"evidence/combat");
        Directory.CreateDirectory(output);
        File.WriteAllText(Path.Combine(output,"archer-actions.json"),JsonSerializer.Serialize(
            new {characterLevel=6,encounterId="test-encounter",events=shotEvents},
            new JsonSerializerOptions(JsonSerializerDefaults.Web){WriteIndented=true}));
    }
    world.Advance(180);
    Require(world.Snapshot().Events.Any(e=>e.Kind=="damage" && e.SourceActionId==100 && e.Amount==17 && e.Tick==world.Tick),"No snapshotted poison tick.");
    world.Advance(1050);Require(!HasStatus(125) && !Shoot(buff),"Buff expiry/cooldown incorrect.");
    world.SetAutoCast("archer",true);world.Advance(1800);
    Require(world.Snapshot().Events.Any(e=>e.Kind=="damage" && e.SourceActionId==98),"Automatic archer never used its unlocked proc.");
});

Check("horde_pursuit_melee_lock_and_kiting_ordinary_enemies_hold_position", () =>
{
    var attack=new EnemyAttackDefinition("field-nip",Radius:1.85,TelegraphSeconds:1.8,TargetsPlayerPosition:false);
    var pursuer=new EnemyDefinition("pursuer","rat",new(0,6),200,Attacks:[attack],PursuitSpeed:1.8,MeleeReach:1.15);
    var stationary=pursuer with {Id="stationary",Position=new(9,9),PursuitSpeed=0};
    var world=new CombatWorld(catalog,new("horde","horde",[pursuer,stationary]));
    world.AddActor("player",Run(),new(0,0));
    world.SetAutoCast("player",false);
    world.Advance(90);
    var first=world.Snapshot().Enemies[0];
    Require(Math.Abs(first.Position.Z-3.3)<0.02 && first.Telegraph==null,"Pack failed to approach before telegraph.");
    world.Advance(75);
    var warning=world.Snapshot().Enemies[0].Telegraph!;
    Require(warning.Origin.Distance(new(0,1.15))<0.02,"Melee warning must originate at the pursuer.");
    world.SetMoveInput("player",1,0);
    world.Advance(100);
    var running=world.Snapshot();
    Require(running.Enemies[0].Position==warning.Origin && running.Actors[0].Position.Distance(warning.Origin)>4,
        "Player could not kite the winding-up enemy.");
    world.Advance(22);
    var chased=world.Snapshot();
    Require(chased.Enemies[0].Position.X>0 && chased.Enemies[1].Position==stationary.Position &&
        !chased.Events.Any(e=>e.Kind=="enemy-hit" && e.ActorId=="pursuer"),"Kiting, recovery pursuit or stationary dungeon behavior changed.");
});

CombatWorld World(RunState run, int targets = 1)
{
    var world = new CombatWorld(catalog, Dummy(targets));
    world.AddActor("player", run, new CombatPoint(0, 0));
    return world;
}

Check("equipped_weapon_and_separate_physical_magical_defense_change_authoritative_results", () =>
{
    foreach (var kind in new[]{"physical","magical"})
    {
        var attack=new EnemyAttackDefinition("armor-check","circle",.15,Radius:15,Damage:900,RecoverySeconds:20,DamageKind:kind);
        var world=new CombatWorld(catalog,Dummy(attacks:[attack]));
        world.AddActor("player",Run(),new(0,0),weaponPower:18,physicalDefense:250,magicalDefense:0);
        world.Advance(200);
        var events=world.Snapshot().Events;
        Require(events.First(e=>e.Kind=="enemy-hit").Amount==(kind=="physical" ? 720:900),"Damage type did not use the matching armor.");
        Require(events.First(e=>e.Kind=="damage").Amount==198,"A ten-point weapon upgrade should raise 180 potency by ten percent.");
    }
});

Check("career_one_uses_only_acquired_blizzard_and_keeps_mana_bounded", () =>
{
    var world = World(Run());
    world.Advance(1000);
    var state = world.Snapshot();
    Require(state.Events.Any(item => item.Kind == "damage" && item.SourceActionId == 142), "Blizzard never struck.");
    Require(state.Events.Where(item => item.Kind == "cast-started").All(item => item.AbilityId == "thm.blizzard"), "An unavailable spell was manufactured.");
    Require(state.Actors[0].Mana is >= 0 and <= 10000 && state.Actors[0].UmbralIce == 1 &&
        state.Actors[0].ElementalMaximum == 1, "Career-one ice capacity rules failed.");
    Require(!world.RequestAbility("player", "thm.fire").Accepted, "Fire unlocked before permanent level two.");
});

Check("e24_timing_original_kit_cast_equals_sheet_speed_factor_applies_and_no_mid_cast_utilities", () =>
{
    // lane-timing-audit items 5 and 7: on the original-kit route a Roguelike cast passive does not shorten the cast; the
    // spell-speed factor shortens cast and GCD (10 ms truncation, implementation_choice); a rules-driven actor uses nothing mid-cast.
    long CastTicks(bool originalKit, double speed)
    {
        var run = Run(level: 2, selected: ["thm.blizzard", "thm.quick_incantation"]);
        run.OriginalKit = originalKit;
        var world = World(run);
        world.SetAutoCast("player", false);
        world.SetPlayerStats("player", 1, 1, 1, speed);
        Require(world.RequestAbility("player", "thm.blizzard").Accepted, "Blizzard rejected.");
        var started = world.Snapshot().Events.Last(e => e.Kind == "cast-started");
        return started.ResolvesAt!.Value - started.CastStartedAt!.Value;
    }
    var legacy = CastTicks(false, 1); var kit = CastTicks(true, 1); var fast = CastTicks(true, 0.9);
    Require(kit == 120, $"Original-kit Blizzard cast must be the TC sheet 2.0 s (Action 142 Cast100ms 20 = 120 ticks), got {kit}.");
    Require(legacy < kit, $"The historical draft passive no longer shortens the legacy cast ({legacy}).");
    Require(fast == 108, $"Speed factor 0.9 must give a 1.80 s cast (108 ticks), got {fast}.");

    var hazard = new EnemyDefinition("hazard", "Interrupting hazard", new(0, 1), 1000,
        Targetable: false, Attacks: [new("interrupt", TelegraphSeconds: .25, Radius: 3, InterruptsCast: true)]);
    var focus = new EnemyDefinition("focus", "Spell target", new(0, 8), 10000, Attacks: []);
    var w2 = new CombatWorld(catalog, new("interrupt-test-kit", "Interrupt test", [hazard, focus]));
    var r2 = Run("BLM", 86, "blm.astral_artillery", "thm.blizzard", "caster.addle", "caster.surecast");
    r2.OriginalKit = true;
    w2.AddActor("caster", r2, new(0, 0));
    Require(w2.RequestAbility("caster", "thm.blizzard", "focus").Accepted, "Failed to start Blizzard.");
    w2.SetAutoCast("caster", true);
    w2.Advance(125);
    var ev = w2.Snapshot().Events;
    var first = ev.First(e => e.AbilityId == "thm.blizzard" && e.Kind == "cast-started");
    Require(!ev.Any(e => e.Kind == "utility-used" && e.Tick > first.CastStartedAt && e.Tick < first.ResolvesAt),
        "An original-kit rules actor used a utility during its own cast.");
});

Check("e24_pld_oath_gains_5_per_auto_attack_and_gla_class_has_none", () =>
{
    // owner: the Oath gauge looked empty/full only. PLD 忠義: unlock 35, +5 per auto-attack hit (TC trait 209, PLD-only, gauge-rules.json).
    var lastInfo = "";
    int? Oath(string job, int level)
    {
        var mob = new EnemyDefinition("mob", "mob", new(0, 1.5), 900000, Attacks: [new("bite", Damage: 0)]);
        var world = new CombatWorld(catalog, new("oath", "oath", [mob])) { AutoAttacks = true };
        world.AddActor("tank", Run(job, level, "gla.foundation", "gla.fast_blade"), new(0, 0));
        Require(world.SetTarget("tank", "mob").Accepted, "No target.");
        Require(world.RequestAbility("tank", "gla.fast_blade", "mob").Accepted, "Fast Blade rejected (engage).");
        world.SetAutoCast("tank", true);
        world.Advance(60 * 20);
        var a = world.Snapshot().Actors.Single();
        lastInfo = $"resources [{string.Join(",", (a.Resources ?? new Dictionary<string, ResourceSnapshot>()).Keys)}] autos {world.Snapshot().Events.Count(e => e.AbilityId == CombatWorld.AutoAttackId)}";
        return a.Resources is { } r && r.TryGetValue("oath", out var o) ? o.Value : null;
    }

    var pld = Oath("PLD", 40); var info = lastInfo; var gla = Oath("GLA", 40); var low = Oath("PLD", 30);
    Require(pld is > 0 && pld % 5 == 0, $"PLD Lv40 Oath after 20 s of auto-attacks must be a positive multiple of 5, got {pld} ({info}).");
    Require(gla is null or 0, $"GLA has no Oath gauge (TC trait 209 is PLD-only), got {gla}.");
    Require(low is null or 0, $"PLD below Lv35 has no Oath gauge, got {low}.");
});

Check("e24_gauge_diff_mythril_tempest_beast_gain_from_74_and_freecure_frees_cure2", () =>
{
    // gauge-rules.json MRD/WAR beastGauge gain 16462 (T1 tooltip [74-100]「獲得20點獸魂」); CNJ/WHM freecure (status 155) on Cure 120
    int Beast(int level)
    {
        var mob = new EnemyDefinition("mob", "mob", new(0, 1.5), 900000, Attacks: [new("bite", Damage: 0)]);
        var world = new CombatWorld(catalog, new("beast", "beast", [mob]));
        world.AddActor("tank", Run("WAR", level, "mrd.foundation", "mrd.overpower", "war.mythril_tempest"), new(0, 0));
        world.SetAutoCast("tank", false);
        Require(world.RequestAbility("tank", "mrd.overpower", "mob").Accepted, "Overpower rejected.");
        world.Advance(160);
        var mt = world.RequestAbility("tank", "war.mythril_tempest", "mob"); Require(mt.Accepted, $"Mythril Tempest rejected: {mt.Reason}.");
        world.Advance(30);
        var a = world.Snapshot().Actors.Single();
        return a.Resources is { } r && r.TryGetValue("beastGauge", out var g) ? g.Value : 0;
    }
    var at73 = Beast(73); var at74 = Beast(74);
    Require(at74 - at73 == 20, $"Mythril Tempest combo adds 20 Beast Gauge from Lv74 only: Lv73 {at73}, Lv74 {at74}.");
    var cure = catalog.Ability("cnj.cure"); var cure2 = catalog.Ability("whm.cure2");
    Require(cure.Gameplay.GetProperty("procStatus").GetProperty("sourceStatusId").GetInt32() == 155, "Cure carries the Freecure proc (status 155).");
    Require(cure2.Gameplay.GetProperty("consumesStatus").GetString() == "freecure", "Cure II consumes Freecure.");
});

Check("e24_fire_in_umbral_ice_only_clears_and_astral_fire_stops_mana_regen", () =>
{
    // T1 tooltips 141 / 142: Fire in Umbral Ice and Blizzard in Astral Fire only remove the opposite element; trait 296: no natural MP in AF
    var world = World(Run(level: 2, selected: ["thm.blizzard", "thm.fire"]));
    world.SetAutoCast("player", false);
    Require(world.RequestAbility("player", "thm.blizzard").Accepted, "Blizzard rejected.");
    world.Advance(300);
    Require(world.Snapshot().Actors[0].UmbralIce == 1, "Blizzard did not grant Umbral Ice.");
    Require(world.RequestAbility("player", "thm.fire").Accepted, "Fire rejected.");
    world.Advance(300);
    var a = world.Snapshot().Actors[0];
    Require(a.UmbralIce == 0 && a.AstralFire == 0, $"Fire in Umbral Ice must only clear it (AF {a.AstralFire}, UI {a.UmbralIce}).");
    Require(world.RequestAbility("player", "thm.fire").Accepted, "Second Fire rejected.");
    world.Advance(300);
    a = world.Snapshot().Actors[0];
    Require(a.AstralFire == 1, "Fire from no element must grant Astral Fire 1.");
    var mana = a.Mana;
    world.Advance(600);
    Require(world.Snapshot().Actors[0].AstralFire == 0 || world.Snapshot().Actors[0].Mana <= mana, "MP regenerated naturally during Astral Fire.");
    Require(world.RequestAbility("player", "thm.blizzard").Accepted, "Blizzard in AF rejected.");
    world.Advance(300);
    a = world.Snapshot().Actors[0];
    Require(a.UmbralIce == 0 && a.AstralFire == 0, $"Blizzard in Astral Fire must only clear it (AF {a.AstralFire}, UI {a.UmbralIce}).");
});

Check("moving_hardcast_continues_at_forty_five_percent_speed_and_commits_once", () =>
{
    var world = World(Run(level: 2, selected: ["thm.blizzard", "thm.fire"]));
    world.SetAutoCast("player", false);
    Require(world.RequestAbility("player", "thm.fire").Accepted, "Initial Fire rejected.");
    world.Advance(20);
    world.SetMoveInput("player", 1, 0);
    world.Advance(160);
    var state = world.Snapshot();
    Require(state.Actors[0].Mana == 9200 && state.Enemies[0].Health == 9999820, "Moving Fire failed to pay/strike exactly once.");
    Require(!state.Events.Any(item => item.Kind == "cast-cancelled"), "Movement interrupted the default Roguelike cast.");
    Require(Math.Abs(state.Actors[0].Position.X - 7.875) < 0.001, "Hardcast speed was not45% followed by normal movement.");
});

Check("initial_passives_and_blizzard_rank_change_actual_cast_and_damage", () =>
{
    var baseline = World(Run());
    baseline.SetAutoCast("player", false);
    baseline.RequestAbility("player", "thm.blizzard");
    var slow = baseline.Snapshot().Actors[0].Cast!;
    baseline.Advance(130);
    var originalDamage = baseline.Snapshot().Events.Single(item => item.Kind == "damage").Amount;
    var improvedRun = Run(selected: ["thm.blizzard", "thm.quick_incantation", "thm.frugal_formula", "thm.frost_prism"]);
    improvedRun.Abilities["thm.blizzard"] = 3;
    var improved = World(improvedRun);
    improved.SetAutoCast("player", false);
    improved.RequestAbility("player", "thm.blizzard");
    var fast = improved.Snapshot().Actors[0].Cast!;
    Require(fast.CompletesAt - fast.StartedAt < slow.CompletesAt - slow.StartedAt, "Cast modifier was dormant.");
    improved.Advance(130);
    var state = improved.Snapshot();
    Require(state.Events.Single(item => item.Kind == "cast-completed").Amount == 320, "Mana economy was dormant.");
    Require(state.Events.Single(item => item.Kind == "damage").Amount == 259 && originalDamage == 180, "Potency/rank modifiers were dormant.");
});

Check("loadout_update_preserves_resources_and_interrupts_removed_spell", () =>
{
    var run = Run(level: 2, selected: ["thm.blizzard", "thm.fire"]);
    var world = World(run);
    world.SetAutoCast("player", false);
    world.RequestAbility("player", "thm.fire");
    world.Advance(150);
    var before = world.Snapshot().Actors[0];
    run.Abilities["thm.frugal_formula"] = 1;
    world.SyncLoadout("player", run);
    var after = world.Snapshot().Actors[0];
    Require(before.Mana == after.Mana && before.AstralFire == after.AstralFire, "Draft selection reset combat resources.");
    Require(world.RequestAbility("player", "thm.fire").Accepted, "Second Fire not available.");
    run.Abilities.Remove("thm.fire");
    world.SyncLoadout("player", run);
    Require(world.Snapshot().Actors[0].Cast is null, "Removed spell continued casting.");
});

Check("astral_spending_automatically_transitions_to_ice_without_negative_mana", () =>
{
    var run = Run("BLM", 60, "blm.astral_artillery", "blm.fire_iv", "blm.blizzard_iv");
    var world = World(run);
    for (var i = 0; i < 6000; i++)
    {
        world.Advance();
        var actor = world.Snapshot().Actors[0];
        Require(actor.Mana is >= 0 and <= 10000, "Mana escaped bounds.");
    }
    var casts = world.Snapshot().Events.Where(item => item.Kind == "cast-started").Select(item => item.AbilityId).ToArray();
    Require(casts.Contains("blm.fire_iv") && casts.Contains("blm.ice_shift") && casts.Contains("blm.blizzard_iv"), "Resource planner did not execute real fire/ice recovery.");
    Require(!world.RequestAbility("player", "blm.flare_star").Accepted, "Unavailable endgame burst accepted.");
});

Check("area_selection_and_thunder_refresh_follow_acquired_relationships", () =>
{
    var run = Run("BLM", 100, "blm.thunder_weaver", "blm.fire_iv", "blm.blizzard_iv", "blm.high_thunder", "blm.high_thunder_ii");
    var world = World(run, 3);
    world.Advance(6000);
    var state = world.Snapshot();
    var thunder = state.Events.Where(item => item.Kind == "cast-started" && item.AbilityId == "blm.high_thunder_ii").ToArray();
    Require(thunder.Length >= 2, "AoE Thunder never refreshed.");
    Require(!state.Events.Any(item => item.Kind == "cast-started" && item.AbilityId == "blm.high_thunder"), "Single target Thunder chosen over acquired group variant.");
    Require(thunder.Zip(thunder.Skip(1)).All(pair => pair.Second.Tick - pair.First.Tick >= 1200), "DoT recast as an independent cooldown loop.");
    Require(state.Events.Any(item => item.InstanceId?.Contains(":dot:") == true), "Thunder did not tick.");
});

Check("thunder_spreads_to_the_actual_pack_and_respects_a_locked_single_target", () =>
{
    foreach (var lockSingle in new[] { false, true })
    {
        var isolated = new EnemyDefinition("solo","Isolated",new(0,4),50000,Attacks: []);
        var group = Enumerable.Range(0,3).Select(i => new EnemyDefinition("pack-" + i, "Group", new(10+i,9),10000,Attacks: []));
        var world = new CombatWorld(catalog,new("two-groups","Two groups",[isolated,..group]));
        world.AddActor("player",Run("BLM",100,"blm.thunder_weaver","thm.blizzard","blm.high_thunder","blm.high_thunder_ii"),new(0,0));
        world.SetAutoCast("player",false);
        if (lockSingle) Require(world.SetTarget("player","solo").Accepted,"Lock failed.");
        Require(world.RequestAbility("player","thm.blizzard","solo").Accepted,"Ice setup failed.");
        world.Advance(150);
        world.SetAutoCast("player",true);
        world.Advance();
        var events = world.Snapshot().Events;
        var cast = events.Single(e => e.Kind == "cast-completed" && e.AbilityId!.Contains("high_thunder"));
        var hits = events.Where(e => e.Kind == "damage" && e.InstanceId == cast.InstanceId).ToArray();
        Require(lockSingle ? cast.AbilityId == "blm.high_thunder" && hits.Length == 1 && cast.TargetId == "solo" :
            cast.AbilityId == "blm.high_thunder_ii" && hits.Length == 3 && hits.All(e => e.TargetId!.StartsWith("pack-")),
            "Thunder shape and selected target disagreed with the actual group.");
    }
});

Check("three_builds_produce_different_resource_and_cast_profiles", () =>
{
    var profiles = new Dictionary<string, int>();
    foreach (var (build, spells) in new[]
    {
        ("blm.astral_artillery", new[] { "blm.fire_iv", "blm.blizzard_iv", "blm.despair", "blm.flare_star", "blm.ley_lines", "blm.high_thunder" }),
        ("blm.umbral_tempest", new[] { "blm.high_blizzard_ii", "blm.freeze", "blm.blizzard_iv", "blm.foul", "blm.high_thunder", "blm.flare" }),
        ("blm.thunder_weaver", new[] { "blm.high_thunder", "blm.high_thunder_ii", "blm.xenoglossy", "thm.scathe", "blm.fire_iv", "blm.blizzard_iv" })
    })
    {
        var world = World(Run("BLM", 100, build, spells), 3);
        world.Advance(6000);
        profiles[build] = world.Snapshot().Events.Count(item => item.Kind == "cast-started" &&
            item.AbilityId is "blm.fire_iv" or "blm.fire_shift");
    }
    Require(profiles["blm.astral_artillery"] > profiles["blm.umbral_tempest"], "Ice build is the same fire rotation.");
    Require(profiles["blm.umbral_tempest"] == 0, "Ice safety preference was ignored.");
});

Check("level_30_thunder_without_fire_renews_dots_with_the_owned_transpose", () =>
{
    var run = Run("BLM", 30, "blm.thunder_weaver", "thm.blizzard", "thm.thunder", "thm.transpose");
    var world = World(run);
    world.Advance(6000);
    var events = world.Snapshot().Events;
    var thunder = events.Where(e => e.Kind == "cast-completed" && e.SourceActionId == 144).ToArray();
    var shifts = events.Where(e => e.Kind == "utility-used" && e.SourceActionId == 149).ToArray();
    Require(thunder.Length >= 4 && shifts.Length > 0, "The first Thunderhead was the last DoT.");
    Require(thunder.Zip(thunder.Skip(1)).All(p => p.Second.Tick - p.First.Tick is >= 1260 and <= 1440),
        "Thunder was clipped early or allowed to lapse while a legal transition was ready.");
    // Transpose is an oGCD: with the planner's 0.6 s animation lock (auto-rotation plan step 2) the Thunder it enables
    // starts once the lock ends, no longer on the same tick (docs/auto-rotation-design.md 3.7).
    Require(shifts.All(s => thunder.Any(t => t.Tick >= s.Tick && t.Tick <= s.Tick + 45 && t.TargetId == "enemy-0")),
        "An unnecessary Transpose spent resources before a real Thunder cast.");
    var noLightning = World(Run("BLM", 30, "blm.thunder_weaver", "thm.blizzard", "thm.transpose"));
    noLightning.Advance(2400);
    Require(!noLightning.Snapshot().Events.Any(e => e.Kind=="utility-used" && e.SourceActionId==149),
        "The planner changed stance without an acquired Thunder spell.");
    var fire = World(Run("BLM", 30, "blm.thunder_weaver", "thm.fire", "thm.blizzard", "thm.thunder", "thm.transpose"));
    fire.Advance(3600);
    Require(fire.Snapshot().Events.Any(e => e.Kind=="cast-completed" && e.SourceActionId==141) &&
        !fire.Snapshot().Events.Any(e => e.Kind=="utility-used" && e.SourceActionId==149), "Interrupted a working fire cycle.");
});

Check("drafted_polyglot_spender_uses_real_target_count_and_owned_alternatives", () =>
{
    const string foul="blm.foul", xeno="blm.xenoglossy";
    foreach (var (level,targets,spacing,options,expected) in new (int,int,double,string[],string)[] {
        (70,1,0,[foul],foul),(80,3,1,[xeno],xeno),(80,1,0,[foul,xeno],xeno),
        (80,2,5,[foul,xeno],foul),(80,3,5.1,[foul,xeno],xeno)})
    {
        var run=Run("BLM",level,"blm.astral_artillery","thm.blizzard");
        var encounter=Dummy(targets);
        var enemies=encounter.Enemies.Select((enemy,i)=>enemy with {Position=new CombatPoint(i*spacing,8)}).ToArray();
        var world=new CombatWorld(catalog,encounter with {Enemies=enemies});
        world.AddActor("player",run,new CombatPoint(0,0));
        world.SetBurstPolicy("player","cooldown");
        world.Advance(4000);
        foreach(var id in options) run.Abilities[id]=1;
        world.SyncLoadout("player",run);
        world.Advance(400);
        var hits=world.Snapshot().Events.Where(e=>e.Kind=="damage" && options.Contains(e.AbilityId)).ToArray();
        Require(hits.Length>0 && hits.All(e=>e.AbilityId==expected), $"No appropriate spender at Lv{level}, targets={targets}");
        if(expected==foul && targets==2)
        {
            var splash=hits.Where(e=>e.InstanceId==hits[0].InstanceId).Select(e=>e.Amount).Order().ToArray();
            Require(splash.Length==2 && Math.Abs(splash[0]-splash[1]*.75)<=1,"Secondary Foul potency");
        }
    }
});

Check("manual_burst_policy_holds_resource_until_player_requests_it", () =>
{
    var run = Run("BLM", 100, "blm.thunder_weaver", "blm.fire_iv", "blm.blizzard_iv", "blm.xenoglossy");
    var world = World(run);
    world.SetBurstPolicy("player", "manual");
    world.Advance(4000);
    Require(!world.Snapshot().Events.Any(item => item.Kind == "cast-started" && item.AbilityId == "blm.xenoglossy"), "Manual burst fired automatically.");
    world.SetAutoCast("player", false);
    world.Advance(200);
    Require(world.RequestAbility("player", "blm.xenoglossy").Accepted, "Manual burst could not spend held Polyglot.");
    Require(world.Snapshot().Events.Count(item => item.Kind == "damage" && item.AbilityId == "blm.xenoglossy") == 1, "Manual burst hit repeatedly.");
});

Check("mobile_auto_reserves_instant_buffs_for_a_castable_hardcast", () =>
{
    const string swift = "caster.swiftcast", triple = "blm.triplecast";
    var samples = new List<object>();
    void MoveAuto(CombatWorld w)
    {
        w.SetMoveInput("player", 1, 0);
        w.SetAutoCast("player", true);
        w.Advance();
    }
    void Expect(CombatWorld w, string label, string spell, string? buff = null, int charges = 0)
    {
        var s = w.Snapshot();
        var actions = s.Events.Where(e => e.Tick == s.Tick && e.ActorId == "player").ToArray();
        var used = actions.SingleOrDefault(e => e.Kind == "utility-used" && e.AbilityId is swift or triple);
        var cast = actions.SingleOrDefault(e => e.Kind == "cast-started");
        Require(cast?.AbilityId == spell && used?.AbilityId == buff && s.Actors[0].InstantCharges == charges,
            $"{label}: spell={cast?.AbilityId}, buff={used?.AbilityId}, charges={s.Actors[0].InstantCharges}");
        if (buff is not null) Require(used!.Sequence < cast!.Sequence && cast.ResolvesAt == s.Tick,
            label + ": buff was not applied to this spell");
        samples.Add(new {label, tick=s.Tick, spell, buff, charges, resolvesAt=cast!.ResolvesAt});
    }
    CombatWorld MovingWorld(int level, params string[] skills)
    {
        var w = World(Run("BLM",level,"blm.astral_artillery",skills));
        w.SetAutoCast("player",false);
        return w;
    }
    var mobile = MovingWorld(80, swift, triple, "thm.scathe", "thm.blizzard");
    MoveAuto(mobile);
    Expect(mobile,"native moving filler","thm.scathe");
    mobile.Advance(149);
    Require(!mobile.Snapshot().Actors[0].AbilityCooldowns!.ContainsKey(swift), "Swiftcast during shared recast");

    foreach (var (level, spell, needed) in new[] {
        (70,"blm.foul",true), (79,"blm.foul",true), (80,"blm.foul",false), (80,"blm.xenoglossy",false)})
    {
        var w = MovingWorld(level, swift, triple, spell, "thm.blizzard");
        Require(w.RequestAbility("player","thm.blizzard").Accepted, "Could not enter ice");
        w.Advance(2000);
        MoveAuto(w);
        Expect(w,$"{spell} at {level}",spell,needed ? swift : null);
    }
    foreach (var (level, spell) in new[] {
        (45,"blm.thunder_iii"), (64,"blm.thunder_iv"), (92,"blm.high_thunder"), (92,"blm.high_thunder_ii")})
    {
        var w = MovingWorld(level, swift, spell, "thm.blizzard");
        Require(w.RequestAbility("player","thm.blizzard").Accepted, "Thunderhead setup");
        w.Advance(150);
        MoveAuto(w);
        Expect(w,spell+" with Thunderhead",spell);
        Require(w.Snapshot().Actors[0].Cast is null && !w.Snapshot().Actors[0].Thunderhead,
            "Thunderhead spell did not complete immediately");
    }
    var proc = MovingWorld(100,swift,triple,"blm.manafont","thm.fire");
    Require(proc.RequestAbility("player","blm.fire_shift").Accepted, "Astral Fire setup");
    proc.Advance(210);
    Require(proc.RequestAbility("player","blm.manafont").Accepted, "Paradox setup");
    MoveAuto(proc);
    Expect(proc,"held Paradox marker","blm.paradox");
    Require(proc.Snapshot().Actors[0].Firestarter, "Paradox did not yield Firestarter immediately");
    proc.Advance(149);
    proc.Advance();
    Expect(proc,"held Firestarter","blm.fire_shift");
    Require(!proc.Snapshot().Actors[0].Firestarter, "Firestarter remained after Fire III");

    foreach (var level in new[]{99,100})
    {
        var w = MovingWorld(level,swift,"blm.despair");
        Require(w.RequestAbility("player","blm.fire_shift").Accepted, "Despair aspect setup");
        w.Advance(210);
        Require(w.RequestAbility("player","blm.despair").Accepted, "Despair failed with Astral Fire");
        var start = w.Snapshot().Events.Last(e => e.Kind=="cast-started");
        Require(start.ResolvesAt-start.CastStartedAt == (level==99 ? 120 : 0), $"Despair cast ticks at {level}");
        samples.Add(new {label="Despair trait",level,castTicks=start.ResolvesAt-start.CastStartedAt});
    }
    foreach (var level in new[]{79,80})
    {
        var w = MovingWorld(level,"thm.blizzard","blm.foul");
        Require(w.RequestAbility("player","thm.blizzard").Accepted, "Foul aspect setup");
        w.Advance(2000);
        Require(w.RequestAbility("player","blm.foul").Accepted, "Foul failed with Polyglot");
        var start = w.Snapshot().Events.Last(e=>e.Kind=="cast-started");
        Require(start.ResolvesAt-start.CastStartedAt == (level==79 ? 120 : 0) &&
            w.Snapshot().Actors[0].NextCastAt-w.Tick == 150, $"Foul cast/recast ticks at {level}");
        samples.Add(new {label="Foul trait",level,castTicks=start.ResolvesAt-start.CastStartedAt,recastTicks=150});
    }
    var active = MovingWorld(80,swift,triple,"thm.blizzard");
    Require(active.RequestAbility("player",triple).Accepted,"Held Triplecast was not ready");
    MoveAuto(active);
    Expect(active,"use existing charges","blm.fire_shift",charges:2);

    foreach (var policy in new[]{"situational","manual"})
    {
        var ordinary = Dummy();
        var w = new CombatWorld(catalog,ordinary with { Enemies=[ordinary.Enemies[0] with { IsBoss=false }] });
        w.AddActor("player",Run("BLM",80,"blm.astral_artillery",swift,"thm.scathe","thm.blizzard","blm.xenoglossy"),new(0,0));
        w.SetAutoCast("player",false);
        w.SetBurstPolicy("player",policy);
        Require(w.RequestAbility("player","thm.blizzard").Accepted,"Polyglot setup");
        w.Advance(2000);
        Require(w.Snapshot().Actors[0].Polyglot==1 && w.Snapshot().Actors[0].PolyglotMaximum==2,"Partial Polyglot setup");
        MoveAuto(w);
        Expect(w,"ordinary enemy and one Polyglot: "+policy,policy=="manual" ? "thm.scathe" : "blm.xenoglossy");
    }

    var hard = MovingWorld(80,swift,triple,"thm.blizzard");
    MoveAuto(hard);
    Expect(hard,"first moving hardcast","blm.fire_shift",swift);
    var ready = hard.Snapshot().Actors[0].NextCastAt;
    hard.Advance((int)(ready-hard.Tick-1));
    Require(!hard.Snapshot().Actors[0].AbilityCooldowns!.ContainsKey(triple), "Triplecast during shared recast");
    hard.Advance();
    Expect(hard,"Swiftcast on cooldown","blm.ice_shift",triple,2);

    var grace = MovingWorld(100,swift,triple,"thm.scathe","blm.mobile_weave","thm.blizzard");
    Require(grace.RequestAbility("player","thm.scathe").Accepted, "Failed to start full-speed casting grace");
    grace.Advance(150);
    MoveAuto(grace);
    Require(grace.Snapshot().Actors[0].Cast is not null && grace.Snapshot().Actors[0].MovementMultiplier == 1 &&
        !grace.Snapshot().Actors[0].AbilityCooldowns!.ContainsKey(swift), "Grace wasted a buff or slowed the player");
    var occluded = new CombatWorld(catalog,Dummy(),new OccludedSpellTarget());
    occluded.AddActor("player",Run("BLM",80,"blm.astral_artillery",swift,triple,"thm.blizzard"),new(0,0));
    MoveAuto(occluded);
    Require(!occluded.Snapshot().Events.Any(e=>e.Kind=="utility-used" || e.Kind=="cast-started"),
        "Target behind obstruction consumed a cooldown");

    Directory.CreateDirectory(Path.Combine(reportRoot,"evidence/combat"));
    File.WriteAllText(Path.Combine(reportRoot,"evidence/combat/mobile-instant-planning.json"), JsonSerializer.Serialize(
        new {passed=true, unobstructedTargetRequired=true, respectsGcd=true, fullSpeedGracePreserved=true, samples},
        new JsonSerializerOptions { WriteIndented=true }));
});

Check("shared_spell_cadence_and_native_instant_do_not_spend_triplecast", () =>
{
    var run = Run("BLM", 100, "blm.thunder_weaver", "blm.foul", "blm.triplecast", "blm.amplifier", "thm.fire");
    var world = World(run);
    world.SetAutoCast("player", false);
    Require(world.RequestAbility("player", "blm.fire_shift").Accepted, "Fire entry failed.");
    Require(!world.RequestAbility("player", "thm.fire").Accepted, "Simultaneous GCD casts were accepted.");
    world.Advance(210);
    Require(world.RequestAbility("player", "blm.amplifier").Accepted, "Amplifier failed in elemental aspect.");
    Require(world.RequestAbility("player", "blm.triplecast").Accepted, "Triplecast failed.");
    Require(world.RequestAbility("player", "blm.foul").Accepted, "Foul failed with held resource.");
    Require(!world.RequestAbility("player", "thm.fire").Accepted, "Instant Foul bypassed shared GCD.");
    for (var index = 0; index < 3; index++)
    {
        world.Advance(150);
        Require(world.RequestAbility("player", "thm.fire").Accepted, "Triplecast Fire failed.");
        Require(world.Snapshot().Actors[0].Cast is null, "Naturally instant Foul consumed a Triplecast charge.");
    }
    world.Advance(150);
    Require(world.RequestAbility("player", "thm.fire").Accepted && world.Snapshot().Actors[0].Cast is not null,
        "Triplecast charges were inexhaustible.");
});

Check("auto_astral_finishers_use_remaining_mana_and_available_targets", () =>
{
    const string flare="blm.flare", despair="blm.despair", filler="blm.fire_iv", scathe="thm.scathe", font="blm.manafont";
    var rows=new List<object>();
    void Scenario(string name, int count, string policy, string expected, string[] draws,
        bool moving=false, bool frugal=false, bool boss=true, string build="blm.astral_artillery")
    {
        var dummy=Dummy(count);
        var world=new CombatWorld(catalog,dummy with {Enemies=dummy.Enemies.Select(e=>e with {IsBoss=boss}).ToArray()});
        var run=Run("BLM",100,build,draws.Append(filler).ToArray());
        world.AddActor("player",run,new(0,0));
        world.SetAutoCast("player",false);
        world.SetBurstPolicy("player",policy);
        void Manual(string skill,int ticks)
        {
            Require(world.RequestAbility("player",skill).Accepted,name+" failed setup "+skill);
            world.Advance(ticks);
        }
        Manual("blm.fire_shift",210);
        for(int i=0;i<(frugal?5:4);i++) Manual(filler,150);
        var before=world.Snapshot().Actors.Single();
        Require(before.Mana==(frugal?2000:1600),name+" has unexpected setup MP "+before.Mana);
        if(moving) world.SetMoveInput("player",1,0);
        world.SetAutoCast("player",true);
        var start=world.Tick;
        world.Advance();
        var after=world.Snapshot();
        var cast=after.Events.Single(e=>e.ActorId=="player" && e.Tick>start && e.Kind=="cast-started");
        Require(cast.AbilityId==expected,$"{name} selected {cast.AbilityId} instead of {expected}");
        world.SetAutoCast("player",false);
        if(moving) world.SetMoveInput("player",0,0);
        world.Advance(150);
        var result=world.Snapshot();
        var payment=result.Events.Single(e=>e.Kind=="cast-completed" && e.InstanceId==cast.InstanceId);
        var hits=result.Events.Where(e=>e.Kind=="damage" && e.InstanceId==cast.InstanceId).ToArray();
        Require(hits.Length==(expected==flare?count:1),name+" actual hit count differed");
        if(expected==despair || expected==flare)
            Require(payment.Amount==before.Mana && result.Actors.Single().Mana==0,name+" did not spend remaining MP");
        if(expected==despair) Require(cast.ResolvesAt==cast.CastStartedAt,name+" level-100 Despair should be instant");
        if(draws.Contains(font))
        {
            Require(!result.Events.Any(e=>e.AbilityId==font && e.Tick>=start),name+" restored over the finisher");
            world.SetAutoCast("player",true);world.Advance();
            Require(world.Snapshot().Events.Any(e=>e.AbilityId==font && e.Kind=="utility-used" && e.Tick>payment.Tick),name+" failed to restore after finishing");
        }
        rows.Add(new {name, policy, build, boss, moving, targets=count, acquired=draws, manaBefore=before.Mana,
            action=cast.AbilityId,sourceActionId=cast.SourceActionId,castTicks=cast.ResolvesAt-cast.CastStartedAt,
            spent=payment.Amount,manaAfter=result.Actors.Single().Mana,hits=hits.Select(h=>new {h.TargetId,h.Amount})});
    }
    Scenario("only Flare, single ordinary target",1,"situational",flare,[flare],boss:false);
    Scenario("only Despair, three targets",3,"cooldown",despair,[despair]);
    Scenario("both finishers, single target",1,"cooldown",despair,[flare,despair]);
    Scenario("both finishers, two targets",2,"cooldown",flare,[flare,despair]);
    Scenario("both finishers, three targets",3,"situational",flare,[flare,despair]);
    Scenario("last moving GCD, natural instant",1,"situational",despair,[flare,despair,scathe],moving:true,boss:false);
    Scenario("last moving GCD, only Flare",1,"cooldown",flare,[flare,scathe],moving:true);
    Scenario("manual reserve, stationary",1,"manual",filler,[flare,despair]);
    Scenario("manual reserve, moving",1,"manual",scathe,[flare,despair,scathe],moving:true);
    Scenario("frugal filler would leave 720 MP",1,"cooldown",flare,[flare,"thm.frugal_formula"],frugal:true);
    Scenario("Manafont after the finisher",1,"cooldown",despair,[despair,font]);
    Scenario("ice build finishes its active fire phase before recovery",1,"situational",flare,[flare,"blm.freeze"],build:"blm.umbral_tempest");
    var path=Path.Combine(reportRoot,"evidence/combat/auto-astral-finishers.json");
    Directory.CreateDirectory(Path.GetDirectoryName(path)!);
    File.WriteAllText(path,JsonSerializer.Serialize(new {passed=true,scenarios=rows},new JsonSerializerOptions{WriteIndented=true}));
});

Check("flare_uses_every_heart_once_while_free_fire_and_despair_preserve_them", () =>
{
    var measures=new List<object>();
    var testedLevel=0;
    CombatWorld Field(int level)
    {
        testedLevel=level;
        string[] selected=level==100 ? ["thm.fire","blm.freeze","blm.flare","blm.flare_star","blm.manafont","blm.despair"]
            : ["thm.fire","blm.freeze","blm.flare"];
        var w=World(Run("BLM",level,"blm.astral_artillery",selected));
        w.SetAutoCast("player",false);
        Cast(w,"blm.ice_shift");
        Cast(w,"blm.freeze");
        Cast(w,"blm.fire_shift");
        return w;
    }
    ActorSnapshot Cast(CombatWorld w,string id)
    {
        var before=w.Snapshot().Actors[0];
        var request=w.RequestAbility("player",id);
        Require(request.Accepted,id+" "+request.Reason);
        w.Advance(210);
        var after=w.Snapshot().Actors[0];
        var commit=w.Snapshot().Events.Last(e=>e.AbilityId==id && e.Kind=="cast-completed");
        var quoted=before.SkillManaCosts!.TryGetValue(id,out var displayed);
        Require(quoted==(id!="blm.flare_star") && displayed==commit.Amount,
            $"{id}: quoted MP {displayed}, committed {commit.Amount}");
        measures.Add(new {level=testedLevel,action=commit.SourceActionId,spent=commit.Amount,
            manaBefore=before.Mana,manaAfter=after.Mana,heartsBefore=before.UmbralHearts,heartsAfter=after.UmbralHearts,
            soulBefore=before.AstralSoul,soulAfter=after.AstralSoul});
        return after;
    }
    foreach (var (level,hearts) in new[]{(57,0),(58,1),(58,2),(58,3)})
    {
        var w=Field(level);
        for (var count=w.Snapshot().Actors[0].UmbralHearts;count>hearts;count--) Cast(w,"thm.fire");
        var before=w.Snapshot().Actors[0];
        Require(before.UmbralHearts==hearts,"Incorrect number of generated hearts");
        var remaining=Cast(w,"blm.flare");
        Require(remaining.UmbralHearts==0 && remaining.Mana==(hearts==0 ? 0 : before.Mana-before.Mana*66/100),
            $"Flare with {hearts} hearts");
    }
    var world=Field(100);
    var old=world.Snapshot().Actors[0];
    Require(world.RequestAbility("player","blm.flare").Accepted,"First Flare did not begin");
    world.Advance(60);
    world.SpawnEncounter(Dummy());
    world.Advance(150);
    var cancelled=world.Snapshot().Actors[0];
    Require(cancelled.Mana==old.Mana && cancelled.UmbralHearts==old.UmbralHearts && cancelled.AstralSoul==0,
        "An interrupted Flare spent MP or hearts");
    var a=Cast(world,"blm.flare");
    var b=Cast(world,"blm.flare");
    Require(a.Mana==3400 && a.AstralSoul==3 && b.Mana==0 && b.AstralSoul==6,"Two Flares failed to build six soul");
    Require(world.RequestAbility("player","blm.flare").Reason=="below-finisher-mana-minimum","A third Flare cast without MP");
    Require(world.RequestAbility("player","blm.manafont").Accepted,"Manafont failed");
    var proc=Cast(world,"blm.paradox");
    Require(proc.Firestarter && proc.UmbralHearts==3 && proc.Mana==8400,"Paradox setup");
    var star=Cast(world,"blm.flare_star");
    Require(star.Mana==proc.Mana && star.UmbralHearts==3 && star.AstralSoul==0 && star.Firestarter,
        "Flare Star should spend only six Astral Soul");
    var fire=Cast(world,"blm.fire_shift");
    Require(fire.Mana==star.Mana && fire.UmbralHearts==3 && !fire.Firestarter,"Firestarter Fire III cost MP or hearts");
    var despair=Cast(world,"blm.despair");
    Require(despair.Mana==0 && despair.UmbralHearts==3,"Despair should drain MP and keep hearts");
    var during=Field(100);
    Cast(during,"blm.flare");
    Require(during.RequestAbility("player","blm.flare").Accepted && during.RequestAbility("player","blm.manafont").Accepted,
        "Could not test Manafont during a Flare cast");
    during.Advance(150);
    var final=during.Snapshot().Actors[0];
    Require(final.Mana==3400 && final.UmbralHearts==0 && final.AstralSoul==6,
        "Flare ignored the updated MP and hearts at completion");
    var path=Path.Combine(reportRoot,"evidence/combat/umbral-heart-costs.json");
    File.WriteAllText(path,JsonSerializer.Serialize(new {passed=true,cancelledPreservedResources=true,
        manafontDuringFlare=true,casts=measures},new JsonSerializerOptions {WriteIndented=true}));
});

Check("hotbar_quotes_healer_discounts_and_omits_non_mp_actions", () =>
{
    var healer=World(Run("CNJ",6,"cnj.foundation","cnj.cure","cnj.efficient_cast"));
    healer.SetAutoCast("player",false);
    var prices=healer.Snapshot().Actors[0].SkillManaCosts!;
    Require(prices["cnj.cure"]==320 && !prices.ContainsKey("cnj.efficient_cast"),"Healing discount or passive price");
    Require(healer.RequestAbility("player","cnj.cure","player").Accepted,"Cure failed");
    healer.Advance(150);
    Require(healer.Snapshot().Events.Single(e=>e.Kind=="cast-completed").Amount==prices["cnj.cure"],
        "Displayed discounted Cure cost differs from committed MP");
    var archer=World(Run("ARC",6,"arc.foundation","arc.heavy_shot","arc.raging_strikes"));
    Require(archer.Snapshot().Actors[0].SkillManaCosts!.Count==0,"Non-MP weaponskills or buffs were quoted");
});

Check("hearts_soul_paradox_and_polyglot_have_real_generators_and_costs", () =>
{
    var run = Run("BLM", 100, "blm.astral_artillery", "blm.fire_iv", "blm.blizzard_iv", "blm.flare_star", "blm.xenoglossy");
    var world = World(run);
    world.SetAutoCast("player", false);
    Require(!world.RequestAbility("player", "blm.flare_star").Accepted, "Soul burst accepted without six soul.");
    Require(!world.RequestAbility("player", "blm.xenoglossy").Accepted, "Polyglot spender accepted without generator.");
    world.RequestAbility("player", "blm.ice_shift"); world.Advance(210);
    world.RequestAbility("player", "blm.blizzard_iv"); world.Advance(150);
    Require(world.Snapshot().Actors[0].UmbralHearts == 3, "Blizzard IV failed to generate hearts.");
    world.RequestAbility("player", "blm.fire_shift"); world.Advance(150);
    Require(world.Snapshot().Actors[0].Paradox, "Three hearts and ice did not generate Paradox on fire entry.");
    for (var index = 0; index < 6; index++)
    {
        Require(world.RequestAbility("player", "blm.fire_iv").Accepted, "Fire IV generator rejected.");
        world.Advance(150);
    }
    var actor = world.Snapshot().Actors[0];
    Require(actor.AstralSoul == 6 && actor.UmbralHearts == 0 && actor.Mana == 2800, "Fire costs, hearts or soul generation are wrong.");
    Require(world.RequestAbility("player", "blm.flare_star").Accepted, "Six-soul burst rejected.");
    world.Advance(150);
    Require(world.Snapshot().Actors[0].AstralSoul == 0, "Soul was not spent.");
    world.Advance(1800);
    Require(world.Snapshot().Actors[0].Polyglot > 0, "Elemental uptime did not generate Polyglot.");
    world.RequestAbility("player", "blm.xenoglossy");
    Require(world.Snapshot().Events.Any(item => item.Kind == "damage" && item.AbilityId == "blm.xenoglossy"), "Polyglot never produced damage.");
});

Check("boss_telegraph_and_player_movement_resolve_spatially", () =>
{
    var encounter = Dummy(attacks: [new EnemyAttackDefinition("ground-circle", TelegraphSeconds: 1, Radius: 2.5,
        Damage: 100, PresentationId: "ground-pulse")]);
    var world = new CombatWorld(catalog, encounter);
    world.AddActor("player", Run(), new CombatPoint(0, 0));
    world.SetAutoCast("player", false);
    world.Advance(91);
    var footprint = world.Snapshot().Enemies[0].Telegraph;
    Require(footprint is not null, "Missing readable warning.");
    world.SetMoveInput("player", 1, 0);
    world.Advance(70);
    Require(world.Snapshot().Actors[0].Health == 1000, "Moving out did not evade spatial attack.");
    var events = world.Snapshot().Events.Where(item => item.Kind is "enemy-telegraph" or "enemy-attack-resolved").ToArray();
    Require(events.Length == 2 && events.All(item => item.AttackFootprint == footprint && item.PresentationId == "ground-pulse"),
        "Warning and release did not preserve the same authoritative footprint and presentation ID.");
});
Check("monster_percentage_damage_uses_actual_hp_once_and_fixed_damage_keeps_scaling", () =>
{
    int Hit(int hp, int reference, double percent)
    {
        var attack = new EnemyAttackDefinition("test-auto","single",0.01,12,Damage:percent>0?0:100,
            RecoverySeconds:3,TargetsPlayerPosition:false,ActionId:870,IsAuto:true,DamagePercent:percent);
        var world = new CombatWorld(catalog, Dummy(attacks:[attack]));
        world.AddActor("player", Run(), new CombatPoint(0,0));
        world.SetAutoCast("player",false);
        Require(world.SetRealMaxHealth("player",hp,reference),"HP fixture");
        world.Advance(180);
        return world.Snapshot().Events.First(e=>e.Kind=="enemy-hit" && e.SourceActionId==870).Amount;
    }
    var scale=CombatWorld.MobDamageScale;
    try
    {
        CombatWorld.MobDamageScale=1;
        foreach(var hp in new[]{250,1000,2000})
        {
            int amount=Hit(hp,hp,20);
            Require(amount==hp/5,$"20 percent of {hp} yielded {amount}");
        }
        Require(Hit(1000,250,20)==200,"reference HP changed a percent hit");
        Require(Hit(1000,250,0)*4==Hit(1000,1000,0),"fixed hit lost reference scaling");
        CombatWorld.MobDamageScale=0.5;
        Require(Hit(1000,250,20)==100,"mob scale applied incorrectly");
    }
    finally { CombatWorld.MobDamageScale=scale; }
});
Check("e25_monster_kit_cooldown_cast_dodge_percent_damage_and_status", () =>
{
    // E25 original-front-monster-skills-v1: auto fallback, a cast cone with a TC action id and a cooldown, % of max HP, stun status
    var auto = new EnemyAttackDefinition("auto", "single", 0.01, 3, RecoverySeconds: 3, TargetsPlayerPosition: false, ActionId: 870, IsAuto: true, DamagePercent: 5);
    var cone = new EnemyAttackDefinition("cone", "cone", 2, 9, AngleDegrees: 90, RecoverySeconds: 2, TargetsPlayerPosition: false, ActionId: 556,
        CooldownSeconds: 30, FirstUseSeconds: 4, DamagePercent: 20, Afflictions: [new AfflictionDefinition(2, "眩暈", 3)]);
    var world = new CombatWorld(catalog, Dummy(attacks: [auto, cone]));
    world.AddActor("player", Run(), new CombatPoint(0, 0));
    world.SetAutoCast("player", false);
    world.Advance(60 * 3);
    var ev = world.Snapshot().Events;
    Require(ev.Any(e => e.Kind == "enemy-hit" && e.SourceActionId == 870 && e.Amount > 0), "Auto-attack with action 870 missing.");
    Require(!ev.Any(e => e.Kind == "enemy-telegraph" && e.SourceActionId == 556), "Cone started before its first-use time.");
    world.Advance(60 * 9);
    ev = world.Snapshot().Events;
    var tel = ev.FirstOrDefault(e => e.Kind == "enemy-telegraph" && e.SourceActionId == 556);
    Require(tel is not null && tel.ResolvesAt - tel.Tick == 120, "Cone cast with action id 556 and 2 s cast missing.");
    var hit = ev.FirstOrDefault(e => e.Kind == "enemy-hit" && e.SourceActionId == 556);
    var maxHp = world.Snapshot().Actors[0].MaxHealth;
    Require(hit is not null && Math.Abs(hit.Amount - maxHp * 0.2) <= maxHp * 0.06, $"Cone damage {hit?.Amount} is not about 20 % of {maxHp} (telegraph tick {tel?.Tick}, now {world.Snapshot().Tick}).");
    Require(ev.Any(e => e.Kind == "status-inflicted" && e.TargetId == "player" && e.Detail.EndsWith(" 2")), "Stun was not inflicted.");
    Require(ev.Any(e => e.Kind == "enemy-attack-resolved" && e.SourceActionId == 556 && e.Detail == "hit:player"), "Resolve detail lists the hit actor.");
    var count = ev.Count(e => e.Kind == "enemy-telegraph" && e.SourceActionId == 556);
    world.Advance(60 * 10);
    Require(world.Snapshot().Events.Count(e => e.Kind == "enemy-telegraph" && e.SourceActionId == 556) == count, "Cone repeated inside its 30 s cooldown.");
});
// Synthetic field kit. Tag the fallback with a deliberately excessive range to
// prove that only the skill can bypass melee pursuit.
{
    var spell = new EnemyAttackDefinition("field-cast", "circle", .5, 2, Damage:37, RecoverySeconds:1,
        ActionId:501, FirstUseSeconds:.1, CooldownSeconds:30, Afflictions:[new(7,"silence",2)]) { FieldStartRange=12 };
    var swipe = new EnemyAttackDefinition("swipe", "single", .1, 3, Damage:5, RecoverySeconds:10,
        ActionId:870, IsAuto:true, TargetsPlayerPosition:false) { FieldStartRange=60 };
    var mob = new EnemyDefinition("mob","mob",new(0,0),10000,Attacks:[spell],PursuitSpeed:2,MeleeReach:1);
    CombatWorld Fight(EnemyDefinition enemy, CombatPoint player, ICombatGeometry? geometry = null)
    {
        var world = new CombatWorld(catalog,new("field-range","field-range",[enemy]),geometry);
        world.AddActor("player",Run(),player);
        world.SetAutoCast("player",false);
        return world;
    }

    Check("field_cast_requires_planar_range_and_absolute_height_at_start", () =>
    {
        var longest = Fight(mob with {Attacks=[spell with {FieldStartRange=60}]},new(0,60));
        longest.Advance(120);
        Require(longest.Snapshot().Events.Any(e=>e.Kind=="enemy-hit"),"Rejected the 60 m upper bound.");
        foreach (var sign in new[] { -1, 1 })
        {
            var world = Fight(mob,new(-12.01,0));
            world.Advance(120);
            Require(!world.Snapshot().Events.Any(e=>e.Kind=="enemy-telegraph"),"Started outside range.");
            world.PlaceActor("player",new(-12,0,sign*6.01));
            world.Advance();
            Require(world.Snapshot().Enemies.Single().Telegraph==null,"Started across floors.");
            var edge = new CombatPoint(-12,0,sign*6);
            world.PlaceActor("player",edge);
            world.Advance();
            var warning = world.Snapshot().Enemies.Single().Telegraph;
            Require(warning is {AttackId:"field-cast",Radius:2} && warning.Origin==edge,
                "Legal boundary denied or start range replaced the effect radius.");
            world.Advance(30);
            Require(world.Snapshot().Events.Any(e=>e.Kind=="enemy-hit" && e.TargetId=="player" && e.Amount==37),
                "Visible player at the height boundary was not hit.");
        }
    });

    Check("field_single_target_requires_sight_at_start_and_rechecks_wall_and_height_on_impact", () =>
    {
        foreach (var block in new[] {"wall","height","clear"})
        {
            var door = new HealerDoorway {Closed=true};
            var world = Fight(mob with {Attacks=[spell with {Shape="single"}]},new(-10,0),door);
            world.Advance(120);
            Require(!world.Snapshot().Events.Any(e=>e.Kind=="enemy-telegraph"),"Started through the closed door.");
            door.Closed=false;
            world.Advance();
            var cast = world.Snapshot().Enemies.Single().Telegraph;
            Require(cast is {Shape:"single"},"Opening the door failed to release a ready cast.");
            door.Closed=block=="wall";
            if (block=="height") world.PlaceActor("player",new(-10,0,-6.01));
            world.Advance(30);
            var result = world.Snapshot();
            var resolved = result.Events.Single(e=>e.Kind=="enemy-attack-resolved");
            bool hit = block=="clear";
            Require(resolved.InstanceId==cast!.InstanceId && resolved.Detail==(hit?"hit:player":"hit:") &&
                result.Events.Count(e=>e.Kind=="enemy-hit")== (hit?1:0) &&
                result.Events.Any(e=>e.Kind=="status-inflicted")==hit &&
                result.Actors.Single().Health==(hit?963:1000),"Incorrect single-target impact for "+block);
        }
    });

    Check("field_circle_filters_each_recipient_by_sight_height_and_effect_radius", () =>
    {
        var door = new HealerDoorway();
        var world = Fight(mob,new(-3,0),door);
        world.Advance(100);
        Require(world.Snapshot().Enemies.Single().Telegraph?.Origin==new CombatPoint(-3,0),"Missing locked circle.");
        // The door at X=-2 now hides the original target. The visible edge is
        // exactly 2 m from the centre. Everyone else fails a different check.
        foreach (var (id,position) in new[] { ("edge",new CombatPoint(-1,0)),
            ("outside",new CombatPoint(-.99,0)), ("upstairs",new CombatPoint(-1.5,0,6.01)) })
        {
            world.AddActor(id,Run(),position);
            world.SetAutoCast(id,false);
        }
        door.Closed=true;
        world.Advance(30);
        var result = world.Snapshot();
        Require(result.Events.Single(e=>e.Kind=="enemy-attack-resolved").Detail=="hit:edge" &&
            result.Events.Single(e=>e.Kind=="enemy-hit").TargetId=="edge" &&
            result.Events.Single(e=>e.Kind=="status-inflicted").TargetId=="edge" &&
            result.Actors.Where(a=>a.Id!="edge").All(a=>a.Health==a.MaxHealth),
            "An occluded or out-of-area actor was affected, or a visible bystander was skipped.");
    });

    Check("field_cast_preserves_recovery_pursuit_and_never_extends_the_auto_attack", () =>
    {
        var world = Fight(mob with {Attacks=[spell,swipe]},new(-10,0));
        world.Advance(89);
        var before = world.Snapshot().Enemies.Single();
        Require(before.Position.X<0 && before.Telegraph==null,"Bad pursuit before the first attack.");
        world.Advance(31);
        var first = world.Snapshot();
        Require(first.Enemies.Single().Position==before.Position &&
            first.Events.Single(e=>e.Kind=="enemy-hit").AbilityId=="field-cast","Ranged cast required melee or moved during windup.");
        world.Advance(60);
        var chasing = world.Snapshot();
        Require(chasing.Enemies.Single().Position.X<before.Position.X &&
            !chasing.Events.Any(e=>e.AbilityId=="swipe"),"Auto attacked at range or stopped pursuit during recovery.");
        world.Advance(180);
        var close = world.Snapshot();
        Require(close.Enemies.Single().Position.Distance(close.Actors.Single().Position)<=mob.MeleeReach+.001 &&
            close.Events.Count(e=>e.Kind=="enemy-hit" && e.AbilityId=="swipe")==1 &&
            close.Events.Count(e=>e.Kind=="enemy-telegraph" && e.AbilityId=="field-cast")==1,
            "Melee fallback lost its reach or ranged cooldown was ignored.");
    });

    Check("field_range_disabled_invalid_or_ineligible_preserves_legacy_attacks", () =>
    {
        foreach (var (label,skill) in new[] { ("off",spell with {FieldStartRange=0}),
            ("negative",spell with {FieldStartRange=-1}), ("excess",spell with {FieldStartRange=60.01}),
            ("nonfinite",spell with {FieldStartRange=double.PositiveInfinity}), ("nan",spell with {FieldStartRange=double.NaN}),
            ("random",spell with {RandomTarget=true}), ("no-action",spell with {ActionId=0}), ("boss",spell) })
        {
            var world = Fight(mob with {IsBoss=label=="boss",Attacks=[skill,swipe]},new(-10,0));
            world.Advance(180);
            var chase = world.Snapshot();
            Require(chase.Enemies.Single().Position.X<0 && !chase.Events.Any(e=>e.Kind=="enemy-telegraph"),
                "Unexpected ranged start for "+label);
            world.Advance(180);
            Require(world.Snapshot().Events.Any(e=>e.Kind=="enemy-hit" && e.AbilityId=="field-cast"),
                "Legacy melee cast failed for "+label);
        }
        var stationary = Fight(mob with {PursuitSpeed=0},new(-18,0),new HealerDoorway {Closed=true});
        stationary.Advance(180);
        Require(stationary.Snapshot().Events.Any(e=>e.Kind=="enemy-hit" && e.AbilityId=="field-cast"),
            "Stationary encounter inherited field targeting restrictions.");
    });

    Check("field_single_target_rechecks_current_range_even_after_a_phase_change", () =>
    {
        foreach (var switchPhase in new[] {false,true})
        foreach (var movement in new[] {"wall","height","outside","edge"})
        {
            var door = new HealerDoorway();
            var phase = new EnemyPhaseDefinition("replacement",.99999,[],[swipe]);
            var world = Fight(mob with {
                Attacks=[spell with {Shape="single",TelegraphSeconds=2}],
                Phases=switchPhase ? [phase] : []
            },new(-10,0),door);
            if (switchPhase)
                Require(world.RequestAbility("player","thm.blizzard","mob").Accepted,"Could not schedule a phase change.");
            world.Advance(100);
            var cast = world.Snapshot().Enemies.Single().Telegraph;
            Require(cast is {Shape:"single"} && !world.Snapshot().Events.Any(e=>e.Kind=="enemy-phase"),
                "The phase must change during the pending attack.");
            world.Advance(30);
            var mid = world.Snapshot();
            Require(mid.Enemies.Single().Telegraph?.InstanceId==cast!.InstanceId &&
                mid.Events.Any(e=>e.Kind=="enemy-phase" && e.AbilityId=="replacement")==switchPhase,
                "Phase change did not preserve the pending attack.");
            door.Closed = movement=="wall";
            world.PlaceActor("player",movement switch
            {
                "height"=>new(-10,0,6.01),
                "outside"=>new(-12.01,0),
                "edge"=>new(-12,0,6),
                _=>new(-10,0)
            });
            world.Advance(80);
            var result = world.Snapshot();
            bool hit = movement=="edge";
            var resolved = result.Events.Single(e=>e.Kind=="enemy-attack-resolved");
            Require(resolved.InstanceId==cast!.InstanceId && resolved.Detail==(hit?"hit:player":"hit:") &&
                result.Events.Count(e=>e.Kind=="enemy-hit")== (hit?1:0) &&
                result.Events.Any(e=>e.Kind=="status-inflicted")==hit &&
                result.Actors.Single().Health==(hit?963:1000),$"Bad impact {movement}, phase={switchPhase}.");
        }
    });

    Check("field_phase_change_keeps_ground_footprint_and_individual_visibility", () =>
    {
        foreach (var close in new[] {true,false})
        {
            var door = new HealerDoorway();
            var phase = new EnemyPhaseDefinition("replacement",.99999,[],[swipe]);
            var world = Fight(mob with {
                Attacks=[spell with {TelegraphSeconds=2,FieldStartRange=3}],Phases=[phase]
            },new(-3,0),door);
            Require(world.RequestAbility("player","thm.blizzard","mob").Accepted,"Could not schedule a phase change.");
            world.Advance(130);
            var mid = world.Snapshot();
            var cast = mid.Enemies.Single().Telegraph;
            Require(cast is {Shape:"circle"} && cast.Origin==new CombatPoint(-3,0) &&
                mid.Events.Any(e=>e.Kind=="enemy-phase" && e.Tick>cast.StartedAt),"Missing phase during the locked circle.");
            // Moving the original target cannot move the marker. Both edges
            // are in the area, even though the far edge exceeds start range.
            world.PlaceActor("player",new(-6,0));
            foreach (var (id,position) in new[] {("near",new CombatPoint(-1,0)),
                ("far",new CombatPoint(-5,0)),("high",new CombatPoint(-1,0,6.01))})
            {
                world.AddActor(id,Run(),position);
                world.SetAutoCast(id,false);
            }
            door.Closed=close;
            world.Advance(80);
            var result = world.Snapshot();
            var hits = result.Events.Where(e=>e.Kind=="enemy-hit").ToList();
            Require(hits.Count==(close?1:2) && hits.All(e=>e.InstanceId==cast!.InstanceId) &&
                hits.Any(e=>e.TargetId=="near") && hits.Any(e=>e.TargetId=="far")==!close &&
                result.Actors.Single(a=>a.Id=="player").Health==1000 && result.Actors.Single(a=>a.Id=="high").Health==1000 &&
                result.Events.Count(e=>e.Kind=="status-inflicted")==hits.Count,
                $"A ground effect drifted or ignored a wall or height after changing phase (closed={close}).");
        }
    });

    Check("field_interruption_does_not_reuse_a_cancelled_range_on_the_next_attack", () =>
    {
        var enemy = mob with {MeleeReach=3,Attacks=[spell with {Shape="single",FieldStartRange=1,Interruptible=true},swipe]};
        var world = new CombatWorld(catalog,new("field-cancel","field-cancel",[enemy]));
        world.AddActor("tank",Run("MRD",30,"mrd.foundation","tank.interject"),new(-1,0));
        world.SetAutoCast("tank",false);
        world.Advance(100);
        var interrupted = world.Snapshot().Enemies.Single().Telegraph;
        Require(interrupted?.AttackId=="field-cast" && world.RequestAbility("tank","tank.interject","mob").Accepted &&
            world.Snapshot().Enemies.Single().Telegraph==null,"Could not cancel the first cast.");
        world.PlaceActor("tank",new(-2.5,0));
        world.Advance(200);
        var result = world.Snapshot();
        var impact = result.Events.Single(e=>e.Kind=="enemy-hit");
        Require(impact.AbilityId=="swipe" && impact.InstanceId!=interrupted!.InstanceId &&
            !result.Events.Any(e=>e.Kind=="status-inflicted") &&
            !result.Events.Any(e=>e.Kind=="enemy-attack-resolved" && e.InstanceId==interrupted!.InstanceId),
            "Interrupted effect survived or its shorter range was applied to the melee fallback.");
    });

    Check("field_range_does_not_override_a_scripted_phase_replacement", () =>
    {
        var phase = new EnemyPhaseDefinition("replacement",.99999,[],[spell,swipe]);
        var world = Fight(mob with {Attacks=[swipe],Phases=[phase],PursuitSpeed=1},new(-10,0));
        Require(world.RequestAbility("player","thm.blizzard","mob").Accepted,"Could not trigger the phase.");
        world.Advance(300);
        var state = world.Snapshot();
        Require(state.Events.Any(e=>e.Kind=="enemy-phase" && e.AbilityId=="replacement") &&
            !state.Events.Any(e=>e.Kind=="enemy-telegraph"),"Phase did not activate or cast outside melee.");
        world.Advance(480);
        Require(world.Snapshot().Events.Any(e=>e.Kind=="enemy-hit" && e.AbilityId=="field-cast"),
            "Replacement skill failed to fire in melee.");
    });
}

Check("trial_only_receives_damaging_or_disruptive_dodgeable_ground_hits", () =>
{
    foreach (var (attack,counts) in new[] {
        (new EnemyAttackDefinition("circle",Damage:75),true),
        (new EnemyAttackDefinition("percent",Damage:0,DamagePercent:20),true),
        (new EnemyAttackDefinition("stun",Damage:0,Afflictions:[new(2,"stun",2)]),true),
        (new EnemyAttackDefinition("silence",Damage:0,Afflictions:[new(7,"silence",4)]),true),
        (new EnemyAttackDefinition("poison",Damage:0,Poison:new("dot",5)),true),
        (new EnemyAttackDefinition("burn-area",Damage:0,PersistentArea:new("burn",DamagePerTick:5)),true),
        (new EnemyAttackDefinition("slow-area",Damage:0,PersistentArea:new("slow",SlowMultiplier:0.5)),true),
        (new EnemyAttackDefinition("poison-area",Damage:0,PersistentArea:new("pool",Poison:new("toxin",5))),true),
        (new EnemyAttackDefinition("bind",Damage:0,BindSeconds:2,SourceBindStatusId:13),true),
        (new EnemyAttackDefinition("interrupt",Damage:0,InterruptsCast:true),true),
        (new EnemyAttackDefinition("empty-effects",Damage:0,Afflictions:[],Poison:new("zero",0),
            PersistentArea:new("marker",Poison:new("empty",0))),false),
        (new EnemyAttackDefinition("single-percent","single",Damage:0,DamagePercent:20),false),
        (new EnemyAttackDefinition("single-stun","single",Damage:0,Afflictions:[new(2,"stun",2)]),false),
        (new EnemyAttackDefinition("auto",Damage:75,IsAuto:true),false),
        (new EnemyAttackDefinition("global",Damage:0,DamagePercent:20,AvoidableGroundWarning:false),false),
        (new EnemyAttackDefinition("disrupt",Damage:0,KnockbackMeters:1),true),
        (new EnemyAttackDefinition("spawn-marker",Damage:0),false),
        (new EnemyAttackDefinition("raidwide",Damage:75,AvoidableGroundWarning:false),false)})
    {
        var world = new CombatWorld(catalog,Dummy(attacks:[attack]));
        world.AddActor("player",Run(),new CombatPoint(0,0));
        world.SetAutoCast("player",false);
        world.Advance(200);
        var hit = world.Snapshot().Events.First(e => e.Kind=="enemy-hit" && e.AbilityId==attack.Id);
        Require((hit.Detail=="avoidable-ground")==counts && hit.AttackFootprint?.AttackId==attack.Id,
            "Trial qualification incorrectly tagged "+attack.Id);
    }
});

Check("independent_party_drafting_does_not_pause_other_actor", () =>
{
    var world = World(Run());
    var other = Run(); other.Id = "run-2"; other.CharacterId = "character-2";
    world.AddActor("other", other, new CombatPoint(1, 0), true);
    world.Advance(130);
    var selection = Run(selected: ["thm.blizzard", "thm.frost_prism"]);
    world.SyncLoadout("player", selection);
    world.Advance(200);
    Require(world.Snapshot().Events.Count(item => item.Kind == "damage" && item.ActorId == "other") >= 2,
        "One player's selection paused the companion.");
});

Check("circle_cone_donut_and_line_use_distinct_spatial_regions", () =>
{
    foreach (var (shape, witness, anchorHit, witnessHit) in new[]
    {
        ("circle", new CombatPoint(0, 13), true, false),
        ("cone", new CombatPoint(0, 10), true, false),
        ("donut", new CombatPoint(0, 11), false, true),
        ("line", new CombatPoint(2, 7), true, false)
    })
    {
        var attack = new EnemyAttackDefinition("region", shape, 1, Radius: 4,
            InnerRadius: shape == "donut" ? 2 : 0, TargetsPlayerPosition: false);
        var world = new CombatWorld(catalog, Dummy(attacks: [attack]));
        world.AddActor("anchor", Run(), new CombatPoint(0, 7));
        var other = Run(); other.Id = "witness-run";
        world.AddActor("witness", other, witness);
        world.SetAutoCast("anchor", false); world.SetAutoCast("witness", false);
        world.Advance(151);
        var state = world.Snapshot();
        Require((state.Actors.Single(actor => actor.Id == "anchor").Health < 1000) == anchorHit,
            shape + " anchor geometry mismatch.");
        Require((state.Actors.Single(actor => actor.Id == "witness").Health < 1000) == witnessHit,
            shape + " witness geometry mismatch.");
    }
});

Check("enemy_defeat_emits_one_authoritative_reward_event", () =>
{
    var world = new CombatWorld(catalog, Dummy(health: 100));
    world.AddActor("player", Run(), new CombatPoint(0, 0));
    world.Advance(1000);
    var state = world.Snapshot();
    Require(state.EncounterComplete && state.Events.Count(item => item.Kind == "enemy-defeated") == 1,
        "Duplicate or missing defeat reward event.");
});

Check("ice_shatter_and_excess_heart_shelter_change_damage_and_barrier", () =>
{
    var world = World(Run("BLM", 100, "blm.umbral_tempest", "thm.blizzard", "blm.blizzard_iv", "blm.ice_shatter", "blm.umbral_shelter"));
    world.SetAutoCast("player", false);
    for (var index = 0; index < 3; index++) { world.RequestAbility("player", "thm.blizzard"); world.Advance(150); }
    world.RequestAbility("player", "blm.blizzard_iv"); world.Advance(150);
    world.RequestAbility("player", "blm.blizzard_iv"); world.Advance(150);
    var state = world.Snapshot();
    Require(state.Events.Any(item => item.AbilityId == "blm.ice_shatter" && item.Detail == "shatter"), "Brittle never changed a heavy hit.");
    var hits = state.Events.Where(item => item.Kind == "damage" && item.AbilityId == "blm.blizzard_iv").ToArray();
    Require(hits[0].Amount > hits[1].Amount, "Shatter added no actual damage.");
    Require(state.Actors[0].Barrier == 150 && state.Actors[0].UmbralHearts == 3, "Excess hearts did not become a bounded barrier.");
});

Check("storm_conduction_hits_other_dotted_targets_without_recursion", () =>
{
    var world = World(Run("BLM", 100, "blm.thunder_weaver", "blm.high_thunder_ii", "thm.blizzard", "blm.storm_conduction"), 4);
    world.Advance(1000);
    var hits = world.Snapshot().Events.Where(item => item.Kind == "damage" && item.AbilityId == "blm.storm_conduction").ToArray();
    Require(hits.Length > 0 && hits.All(item => item.Amount > 0), "Conduction did not deal damage.");
    Require(hits.GroupBy(item => item.InstanceId).All(group => group.Count() <= 2), "Conduction exceeded secondary target cap or recursed.");
});

Check("heart_economy_changes_real_consumption_with_repeatable_seed", () =>
{
    CombatSnapshot Simulate()
    {
        var world = World(Run("BLM", 100, "blm.astral_artillery", "blm.fire_iv", "blm.blizzard_iv", "blm.heart_economy"));
        world.Advance(15000); return world.Snapshot();
    }
    var first = Simulate(); var second = Simulate();
    var triggers = first.Events.Where(item => item.Detail == "heart-preserved").ToArray();
    Require(triggers.Length > 0, "Heart preservation never affected consumption.");
    Require(triggers.Select(item => item.Tick).SequenceEqual(second.Events.Where(item => item.Detail == "heart-preserved").Select(item => item.Tick)),
        "Identical actor/run seeds produced different resource outcomes.");
    Require(first.Actors[0].UmbralHearts is >= 0 and <= 3, "Preservation manufactured hearts.");
});

Check("mobile_weave_allows_a_real_moving_cast_then_expires", () =>
{
    var world = World(Run("BLM", 100, "blm.thunder_weaver", "thm.scathe", "thm.fire", "blm.mobile_weave"));
    world.SetAutoCast("player", false);
    world.RequestAbility("player", "thm.scathe"); world.Advance(150);
    world.SetMoveInput("player", 1, 0);
    Require(world.RequestAbility("player", "thm.fire").Accepted, "Movement grace did not permit casting.");
    world.Advance(130);
    Require(world.Snapshot().Events.Any(item => item.Kind == "damage" && item.AbilityId == "thm.fire"), "Moving grace cast never resolved.");
    world.Advance(30);
    Require(world.RequestAbility("player", "thm.fire").Accepted && world.Snapshot().Actors[0].MovementMultiplier == 0.45,
        "Expired full-speed grace did not return to ordinary slowed casting.");
});

Check("umbral_soul_prepares_between_encounters_but_cannot_be_spammed_in_combat", () =>
{
    var encounter = new EncounterDefinition("preparation", "Preparation", [new EnemyDefinition("target", "Target", new(0, 8), 100, Attacks: [])]);
    var world = new CombatWorld(catalog, encounter);
    world.AddActor("player", Run("BLM", 100, "blm.umbral_tempest", "thm.blizzard"), new(0, 0));
    world.SetAutoCast("player", false);
    Require(!world.RequestAbility("player", "blm.umbral_soul").Accepted, "Umbral Soul bypassed combat restriction.");
    world.RequestAbility("player", "thm.blizzard"); world.Advance(150);
    Require(world.RequestAbility("player", "blm.umbral_soul").Accepted, "Out-of-combat preparation was unavailable.");
    Require(!world.RequestAbility("player", "blm.umbral_soul").Accepted, "Preparation bypassed shared cadence.");
    world.SetAutoCast("player", true); world.Advance(500);
    Require(world.Snapshot().Actors[0].UmbralHearts == 3 && world.Snapshot().Actors[0].UmbralIce == 3, "Automatic preparation never reached legal resources.");
});

Check("role_mana_instant_mitigation_control_and_knockback_protection_have_effects", () =>
{
    var run = Run("BLM", 100, "blm.thunder_weaver", "thm.fire", "thm.blizzard", "thm.transpose", "caster.swiftcast", "caster.lucid_dreaming", "caster.addle", "caster.surecast", "caster.sleep");
    var world = World(run); world.SetAutoCast("player", false);
    world.RequestAbility("player", "caster.swiftcast");
    world.RequestAbility("player", "thm.fire");
    Require(world.Snapshot().Actors[0].Cast is null, "Swiftcast did not make a spell instant.");
    world.RequestAbility("player", "caster.lucid_dreaming"); world.Advance(180);
    Require(world.Snapshot().Actors[0].Mana == 9200, "Lucid regenerated inside Astral Fire.");
    world.RequestAbility("player", "thm.transpose"); world.Advance(180);
    Require(world.Snapshot().Actors[0].Mana == 9750, "Lucid did not regenerate outside Astral Fire.");
    var attack = new EnemyAttackDefinition("force", TelegraphSeconds: 1, Radius: 30, Damage: 100,
        DamageKind: "magical", KnockbackMeters: 3, InterruptsCast: true);
    var protectedWorld = new CombatWorld(catalog, Dummy(attacks: [attack]));
    protectedWorld.AddActor("player", run, new(0, 0)); protectedWorld.SetAutoCast("player", false);
    protectedWorld.RequestAbility("player", "caster.addle"); protectedWorld.RequestAbility("player", "caster.surecast");
    protectedWorld.Advance(140); protectedWorld.RequestAbility("player", "thm.blizzard"); protectedWorld.Advance(11);
    var actor = protectedWorld.Snapshot().Actors[0];
    Require(actor.Health == 910 && actor.Position == new CombatPoint(0, 0) && actor.Cast is not null, "Addle/Surecast did not mitigate or prevent forced movement/interruption.");
    var sleeping = new CombatWorld(catalog, new EncounterDefinition("sleep", "Sleep", [new EnemyDefinition("sleep-target", "Target", new(0, 8), 10000, Attacks: [attack])]));
    sleeping.AddActor("player", run, new(0, 0)); sleeping.SetAutoCast("player", false);
    // E10 role-sleep-cast-v1: Sleep is a 2.5 s cast (TC Action 25880); it lands when the cast resolves
    Require(sleeping.RequestAbility("player", "caster.sleep").Accepted, "Sleep rejected a nonboss."); sleeping.Advance(160);
    Require(sleeping.Snapshot().Events.Any(e => e.Kind == "cast-completed" && e.AbilityId == "caster.sleep"), "Sleep cast did not resolve.");
    // A warning the enemy started during the 2.5 s cast is held by Sleep (UpdateEnemy returns while asleep), so the test checks
    // that no hit lands while asleep and that damage wakes the enemy so the held attack resolves.
    var hpAsleep = sleeping.Snapshot().Actors[0].Health; sleeping.Advance(300);
    Require(sleeping.Snapshot().Actors[0].Health == hpAsleep, "Sleeping enemy still attacked.");
    sleeping.RequestAbility("player", "thm.blizzard"); sleeping.Advance(300);
    Require(sleeping.Snapshot().Actors[0].Health < hpAsleep, "Damage did not break Sleep.");
});

Check("auto_casters_protect_the_warned_ally_without_wasting_both_role_cooldowns", () =>
{
    var attack = new EnemyAttackDefinition("push", Shape: "single", TelegraphSeconds: 8,
        Damage: 100, DamageKind: "magical", KnockbackMeters: 4);
    var world = new CombatWorld(catalog, Dummy(attacks: [attack]));
    var run = Run("BLM", 86, "blm.astral_artillery", "thm.blizzard", "caster.surecast", "caster.addle");
    world.AddActor("near", run, new(0, 7));
    world.AddActor("far", run, new(0, 0));
    world.SetAutoCast("near", false);
    world.SetAutoCast("far", false);
    world.Advance(100);
    var impact = world.Snapshot().Enemies.Single().Telegraph!.ResolvesAt;
    world.SetAutoCast("near", true);
    world.SetAutoCast("far", true);
    world.Advance((int)(impact - world.Tick - 121));
    Require(!world.Snapshot().Events.Any(e => e.Kind == "utility-used"), "Spent protection before the impact window.");
    world.Advance(122);
    var result = world.Snapshot();
    var protectedPlayer = result.Actors.Single(a => a.Id == "near");
    Require(protectedPlayer.Position == new CombatPoint(0, 7) && protectedPlayer.Health == 910,
        "Incoming magical knockback was not mitigated at impact.");
    Require(result.Events.Count(e => e.Kind == "utility-used" && e.AbilityId == "caster.addle") == 1 &&
        result.Events.Single(e => e.Kind == "utility-used" && e.AbilityId == "caster.surecast").ActorId == "near",
        "A second caster spent a redundant party or personal cooldown.");
});

Check("untargetable_hazard_can_trigger_surecast_during_a_real_cast", () =>
{
    var hazard = new EnemyDefinition("hazard", "Interrupting hazard", new(0, 1), 1000,
        Targetable: false, Attacks: [new("interrupt", TelegraphSeconds: .25, Radius: 3, InterruptsCast: true)]);
    var focus = new EnemyDefinition("focus", "Spell target", new(0, 8), 10000, Attacks: []);
    var world = new CombatWorld(catalog, new("interrupt-test", "Interrupt test", [hazard,focus]));
    var run = Run("BLM", 86, "blm.astral_artillery", "thm.blizzard", "caster.addle", "caster.surecast");
    world.AddActor("caster", run, new(0,0));
    Require(world.RequestAbility("caster", "thm.blizzard", "focus").Accepted, "Failed to start Blizzard.");
    world.SetAutoCast("caster", true);
    world.Advance(125);
    var events = world.Snapshot().Events;
    var cast = events.First(e => e.AbilityId == "thm.blizzard" && e.Kind == "cast-completed");
    var protectedAt = events.Single(e => e.Kind == "utility-used" && e.AbilityId == "caster.surecast").Tick;
    Require(cast.CastStartedAt < protectedAt && protectedAt < cast.ResolvesAt && cast.TargetId == "focus",
        "Surecast failed to preserve the caster's ongoing spell and selected target.");
    Require(!events.Any(e => e.Kind == "utility-used" && e.AbilityId == "caster.addle"),
        "Untargetable hazard consumed Addle.");
});

Check("runtime_filter_retains_all_functional_drafts_and_excludes_unimplemented_party_limits", () =>
{
    var supported = CombatCapabilities.SupportedAbilityIds(catalog);
    Require(catalog.Abilities.Where(ability => ability.IsPoolAbility).All(CombatCapabilities.Supports), "A draft ability remains a no-effect choice.");
    var unsupported = catalog.Abilities.Select(ability => ability.Id).Where(id => !supported.Contains(id)).ToHashSet();
    Require(unsupported.SetEquals(["blm.meteor", "caster.skyshard", "caster.starstorm"]),
        "Runtime capabilities advertised an unimplemented party gauge.");
});

Check("health_thresholds_spawn_once_and_parent_defeat_cleans_dependants_without_extra_rewards", () =>
{
    EnemyDefinition Add(string id) => new(id, "Threshold add", new(2, 8), 100, ExperienceReward: 0,
        Attacks: [], ParentEnemyId: "phase-boss", DespawnWithParent: true);
    var boss = new EnemyDefinition("phase-boss", "Threshold boss", new(0, 8), 1000, true, 100, Attacks: [],
        Phases: [new("eighty", 0.8, [Add("add-80-a"), Add("add-80-b")]),
            new("thirty", 0.3, [Add("add-30-a"), Add("add-30-b")])]);
    var world = new CombatWorld(catalog, new("phases", "Phases", [boss]));
    world.AddActor("player", Run(), new(0, 0)); world.SetTarget("player", "phase-boss"); world.Advance(750);
    var state = world.Snapshot();
    Require(state.Enemies.Count == 5 && state.Events.Count(item => item.Kind == "enemy-phase") == 2,
        "Health thresholds skipped, repeated, or duplicated adds.");
    world.Advance(200); state = world.Snapshot();
    Require(state.EncounterComplete && state.Events.Count(item => item.Kind == "enemy-defeated") == 1 &&
        state.Events.Count(item => item.Kind == "enemy-despawned") == 4, "Parent cleanup manufactured extra defeat rewards.");
});

Check("targetable_tail_break_stuns_boss_and_vulnerability_expires", () =>
{
    var tail = new EnemyDefinition("tail", "Targetable tail", new(0, 7), 100, ExperienceReward: 0, Attacks: [],
        OnDefeat: new("tail-boss", StunSeconds: 3, VulnerabilitySeconds: 60, DamageTakenMultiplier: 2),
        ParentEnemyId: "tail-boss", DespawnWithParent: true, TargetPriority: 100);
    var boss = new EnemyDefinition("tail-boss", "Tail boss", new(0, 8), 1000, true, Attacks: [],
        Phases: [new("tail-at-half", 0.5, [tail])]);
    var world = new CombatWorld(catalog, new("tail-encounter", "Tail", [boss]));
    world.AddActor("player", Run(), new(0, 0)); world.SetAutoCast("player", false);
    for (var index = 0; index < 3; index++) { world.RequestAbility("player", "thm.blizzard", "tail-boss"); world.Advance(150); }
    Require(world.SetTarget("player", "tail").Accepted, "Spawned tail could not be selected.");
    world.RequestAbility("player", "thm.blizzard"); world.Advance(150);
    var state = world.Snapshot(); var target = state.Enemies.Single(enemy => enemy.Id == "tail-boss");
    Require(target.StunnedUntil > state.Tick && target.VulnerableUntil - 570 == 3600 && target.DamageTakenMultiplier == 2,
        "Tail defeat did not apply configured stun and sixty-second vulnerability.");
    Require(!world.SetTarget("player", "tail").Accepted, "Dead tail remained selectable.");
    world.RequestAbility("player", "thm.blizzard", "tail-boss"); world.Advance(150);
    Require(world.Snapshot().Events.Last(item => item.Kind == "damage").Amount == 360, "Vulnerability did not increase real damage.");
    world.Advance(3600);
    Require(world.Snapshot().Enemies.Single(enemy => enemy.Id == "tail-boss").DamageTakenMultiplier == 1, "Vulnerability never expired.");
    world.RequestAbility("player", "thm.blizzard", "tail-boss"); world.Advance(150);
    Require(world.Snapshot().Events.Last(item => item.Kind == "damage").Amount == 180, "Expired vulnerability still increased damage.");
});

Check("poison_status_ticks_five_times_over_fifteen_seconds_and_expires", () =>
{
    var attack = new EnemyAttackDefinition("poison-aoe", TelegraphSeconds: 1, Radius: 30, Damage: 0,
        RecoverySeconds: 1000, Poison: new("poison", 30, 15, 3));
    var world = new CombatWorld(catalog, Dummy(attacks: [attack]));
    world.AddActor("player", Run(), new(0, 0)); world.SetAutoCast("player", false); world.Advance(1051);
    var state = world.Snapshot();
    Require(state.Actors[0].Health == 850 && state.Actors[0].Statuses!.Count == 0 &&
        state.Events.Count(item => item.Kind == "status-hit") == 5, "Poison duration, cadence, amount or expiry was incorrect.");
    world.Advance(300); Require(world.Snapshot().Actors[0].Health == 850, "Expired poison continued ticking.");
});

Check("persistent_heavy_area_changes_authoritative_speed_and_expires", () =>
{
    var attack = new EnemyAttackDefinition("heavy-ground", TelegraphSeconds: 1, Radius: 30, Damage: 0,
        RecoverySeconds: 1000, PersistentArea: new("heavy", 15, Radius: 20, SlowMultiplier: 0.5));
    var world = new CombatWorld(catalog, Dummy(attacks: [attack]));
    world.AddActor("player", Run(), new(0, 0)); world.SetAutoCast("player", false); world.Advance(151);
    Require(world.Snapshot().Areas!.Count == 1 && world.Snapshot().Actors[0].MovementMultiplier == 0.5, "Heavy area not exposed/applied.");
    world.SetMoveInput("player", 1, 0); world.Advance(60);
    Require(Math.Abs(world.Snapshot().Actors[0].Position.X - 2.25) < 0.001, "Heavy did not halve authoritative movement.");
    world.SetMoveInput("player", 0, 0); world.Advance(850);
    Require(world.Snapshot().Areas!.Count == 0 && world.Snapshot().Actors[0].MovementMultiplier == 1, "Expired Heavy left a permanent slow.");
});

Check("current_totorak_sticky_web_drops_untargetable_pod_and_allows_measured_blast_escape", () =>
{
    using var data=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project,"config/dungeons/totorak-study.json")));
    var finale=data.RootElement.GetProperty("stages").EnumerateArray().Last().Deserialize<EncounterDefinition>(
        new JsonSerializerOptions {PropertyNameCaseInsensitive=true})!;
    var boss=finale.Enemies.Single();
    var world=new CombatWorld(catalog,finale);
    var kit=Run("THM",50,"thm.foundation","thm.blizzard_ii");
    foreach(var id in new[]{"a","b"}) { world.AddActor(id,kit,boss.Position); world.SetAutoCast(id,false); }
    CombatSnapshot Until(Func<CombatSnapshot,bool> done)
    {
        for(var i=0;i<1000;i++){var s=world.Snapshot();if(done(s)) return s;world.Advance();}
        throw new InvalidOperationException("Timed out waiting for Graffias mechanic.");
    }
    var caster=Until(s=>s.Enemies[0].Telegraph?.AttackId=="sticky-web-pod").Enemies[0];
    var web=caster.Telegraph!;
    Require(web.Shape=="single" && web.ResolvesAt-web.StartedAt==90,"Web should target one actor for 1.5 s.");
    var marked=caster.AttackTargetId!;
    world.SetMoveInput(marked,1,0);world.Advance(18);world.SetMoveInput(marked,0,0);
    var spawned=Until(s=>s.Enemies.Any(e=>e.ParentEnemyId==boss.Id && !e.Targetable));
    var pod=spawned.Enemies.Single(e=>!e.Targetable);
    Require(pod.Name=="小食腐獸苞" && pod.Position==spawned.Actors.Single(a=>a.Id==marked).Position &&
        pod.Position.Distance(web.Origin)>.5 && pod.Position.Distance(boss.Position)<5,"Pod placement failed to follow the web target until impact.");
    Require(!world.SetTarget("a",pod.Id).Accepted && !world.RequestAbility("a","thm.blizzard_ii",pod.Id).Accepted,
        "Untargetable pod accepted a target or direct cast.");
    var runner=marked=="a"?"b":"a";
    Require(world.RequestAbility(marked,"thm.blizzard_ii",boss.Id).Accepted,"Nearby boss did not accept the AoE.");
    world.SetMoveInput(runner,-1,0);
    var arm=Until(s=>s.Enemies.Any(e=>e.Id==pod.Id && e.Telegraph!=null));
    var warning=arm.Enemies.Single(e=>e.Id==pod.Id).Telegraph!;
    Require(warning.Radius==7.05 && warning.ResolvesAt-warning.StartedAt==180 && warning.Origin==pod.Position,"Wrong pod warning.");
    world.Advance((int)(warning.ResolvesAt-world.Tick)-1);
    var before=world.Snapshot();
    Require(before.Enemies.Single(e=>e.Id==pod.Id).Health==pod.MaxHealth &&
        before.Events.Any(e=>e.Kind=="damage" && e.AbilityId=="thm.blizzard_ii" && e.TargetId==boss.Id),
        "AoE either failed or damaged the untargetable pod.");
    var escaping=before.Actors.Single(a=>a.Id==runner);
    Require(escaping.Position.Distance(pod.Position)>7.05,"Runner remained inside blast.");
    world.SetMoveInput(runner,0,0);world.Advance();
    var blast=world.Snapshot();
    var hits=blast.Events.Where(e=>e.Kind=="enemy-hit" && e.ActorId==pod.Id).ToArray();
    Require(hits.Length==1 && hits[0].TargetId==marked && blast.Actors.Single(a=>a.Id==marked).Statuses!.Any(s=>s.Id=="poison") &&
        !blast.Actors.Single(a=>a.Id==runner).Statuses!.Any(s=>s.SourceId==pod.Id) && blast.Enemies.Single(e=>e.Id==pod.Id).Health==0 &&
        !blast.Areas!.Any(a=>a.EffectId=="web-heavy"),"Detonation did not separate the marked player, runner and ground effects.");
});

Check("random_target_webpod_spawns_at_captured_position_and_detonates_once", () =>
{
    var pod = new EnemyDefinition("webpod", "Web pod", new(0, 0), 50, ExperienceReward: 0,
        Attacks: [new("pod-burst", TelegraphSeconds: 0.1, Radius: 3, Damage: 0, TargetsPlayerPosition: false,
            PersistentArea: new("pod-poison", 15, 3, Poison: new("pod-status", 10, 15, 3)), DespawnOnResolve: true)],
        DespawnWithParent: true);
    var attack = new EnemyAttackDefinition("sow-pod", TelegraphSeconds: 0.1, Radius: 1, Damage: 0,
        RecoverySeconds: 1000, SpawnOnResolve: pod, SpawnAtTarget: true, RandomTarget: true);
    var world = new CombatWorld(catalog, Dummy(attacks: [attack]));
    world.AddActor("player", Run(), new(0, 0)); world.SetAutoCast("player", false);
    var other = Run(); other.Id = "other-run"; world.AddActor("other", other, new(5, 0)); world.SetAutoCast("other", false);
    world.Advance(91); var origin = world.Snapshot().Enemies[0].Telegraph!.Origin;
    world.SetMoveInput("player", 1, 0); world.SetMoveInput("other", 1, 0); world.Advance(10);
    var spawned = world.Snapshot().Enemies.Single(enemy => enemy.Id.StartsWith("webpod:"));
    Require(spawned.Position == origin && spawned.ParentEnemyId == "enemy-0", "Pod followed a moving target or lost owner identity.");
    world.SetMoveInput("player", 0, 0); world.SetMoveInput("other", 0, 0); world.Advance(200);
    var state = world.Snapshot();
    Require(state.Enemies.Single(enemy => enemy.Id == spawned.Id).Health == 0 &&
        state.Areas!.Count == 1 && state.Events.Count(item => item.Kind == "enemy-despawned" && item.TargetId == spawned.Id) == 1,
        "One-shot pod detonation did not create exactly one poison area and despawn.");
});

Check("human_target_selection_overrides_priority_while_ai_uses_part_priority", () =>
{
    var encounter = new EncounterDefinition("targets", "Targets", [new("body", "Body", new(0, 8), 10000, Attacks: []),
        new("part", "Part", new(0, 9), 10000, Attacks: [], TargetPriority: 100)]);
    var world = new CombatWorld(catalog, encounter);
    world.AddActor("player", Run(), new(0, 0)); var ai = Run(); ai.Id = "ai-run";
    world.AddActor("ai", ai, new(1, 0), true); world.SetTarget("player", "body"); world.Advance();
    var casts = world.Snapshot().Events.Where(item => item.Kind == "cast-started").ToArray();
    Require(casts.Single(item => item.ActorId == "player").TargetId == "body" &&
        casts.Single(item => item.ActorId == "ai").TargetId == "part", "Human target retention or AI part priority failed.");
    Require(!world.SetTarget("player", "missing").Accepted, "Nonexistent target accepted.");
});

Check("invalid_recursive_phase_or_area_config_is_rejected_before_replacing_encounter", () =>
{
    var world = new CombatWorld(catalog, Dummy());
    try
    {
        world.SpawnEncounter(new("bad", "Bad", [new("bad-boss", "Boss", new(0, 8), Phases:
            [new("bad-phase", 0.5, [new("bad-add", "Add", new(0, 8), Attacks:
                [new("invalid", PersistentArea: new("invalid", SlowMultiplier: double.NaN))])])])]));
        Require(false, "Invalid nested data was accepted.");
    }
    catch (ArgumentException) { }
    Require(world.Snapshot().EncounterId == "test-encounter" && world.Snapshot().Enemies.Count == 1, "Validation partially replaced live encounter.");
});

Check("moving_cast_policy_composes_with_heavy_and_is_tunable_per_spell", () =>
{
    var attack = new EnemyAttackDefinition("heavy", TelegraphSeconds: 1, Radius: 30, Damage: 0, RecoverySeconds: 1000,
        PersistentArea: new("slow", 15, 20, SlowMultiplier: 0.5));
    var world = new CombatWorld(catalog, Dummy(attacks: [attack]));
    world.AddActor("player", Run(), new(0, 0)); world.SetAutoCast("player", false); world.Advance(151);
    world.SetMoveInput("player", 1, 0); world.RequestAbility("player", "thm.blizzard"); world.Advance(60);
    Require(Math.Abs(world.Snapshot().Actors[0].Position.X - 1.0125) < 0.001 &&
        world.Snapshot().Actors[0].MovementMultiplier == 0.225, "Casting slow and Heavy failed to compose.");
    var node = System.Text.Json.Nodes.JsonNode.Parse(JsonSerializer.Serialize(catalog))!;
    var spell = node["Abilities"]!.AsArray().Single(ability => ability!["Id"]!.GetValue<string>() == "thm.blizzard")!;
    spell["Gameplay"]!["castingMovementMultiplier"] = 0.7;
    var tuned = node.Deserialize<SkillCatalog>()!;
    var tunedWorld = new CombatWorld(tuned, Dummy()); tunedWorld.AddActor("player", Run(), new(0, 0));
    tunedWorld.SetAutoCast("player", false); tunedWorld.SetMoveInput("player", 1, 0);
    Require(tunedWorld.RequestAbility("player", "thm.blizzard").Accepted, "Moving spell could not start."); tunedWorld.Advance(60);
    Require(Math.Abs(tunedWorld.Snapshot().Actors[0].Position.X - 3.15) < 0.001, "Per-spell movement tuning was ignored.");
    var legacy = new CombatWorld(catalog, Dummy(), rules: new(MovementInterruptsHardcasts: true));
    legacy.AddActor("player", Run(), new(0, 0)); legacy.SetAutoCast("player", false);
    legacy.RequestAbility("player", "thm.blizzard"); legacy.SetMoveInput("player", 1, 0); legacy.Advance(130);
    Require(legacy.Snapshot().Events.Any(item => item.Kind == "cast-cancelled") && legacy.Snapshot().Actors[0].Mana == 10000,
        "Explicit stationary-only policy spent mana on an interrupted cast.");
});

LinkChecks.Run(catalog, Check);

Check("one_shots_require_completed_prerequisite_and_reset_each_pull", () =>
{
    var first = new EnemyAttackDefinition("first", "circle", .5, 10, Damage:1,
        RecoverySeconds:.3, FirstUseSeconds:2, TargetsPlayerPosition:false, ActionId:201) { Once=true };
    var second = first with { Id="second", ActionId=202, AfterResolved="first", FirstUseSeconds=.1 };
    var repeat = first with { Id="loop", ActionId=203, AfterResolved="second", FirstUseSeconds=.1, Once=false, CooldownSeconds=1 };
    for (int i=0; i<2; i++)
    {
        var w=new CombatWorld(catalog,Dummy(attacks:[first,second,repeat]));
        w.AddActor("ally",Run(),new(0,0));
        w.SetAutoCast("ally",false);
        w.Advance(180);
        Require(!w.Snapshot().Events.Any(e=>e.Kind=="enemy-telegraph"),"dependency advanced too early");
        w.Advance(480);
        var done=w.Snapshot().Events.Where(e=>e.Kind=="enemy-attack-resolved").Select(e=>e.AbilityId).ToArray();
        Require(done.Length>=4 && done[0]=="first" && done[1]=="second" && done.Skip(2).All(id=>id=="loop"),
            "wrong order or duplicate one-shot "+string.Join(",",done));
    }
    foreach(var attacks in new EnemyAttackDefinition[][] {
        [second,first], [first,first], [first with {Once=false},second],
        [first with {Cover=[new CombatCover(new(0,1),double.NaN)]}],
        [first with {Cover=[new CombatCover(new(0,1),1,0)]}]
    })
    {
        try { _=new CombatWorld(catalog,Dummy(attacks:attacks)); }
        catch(ArgumentException) { continue; }
        throw new InvalidOperationException("bad phase or cover was accepted");
    }
});

Check("formation_shelters_from_a_blast_only_when_cover_blocks_the_ray", () =>
{
    var pillar=new CombatCover(new CombatPoint(0,4),1);
    foreach (var (label,cover,startX,evade,seconds,radius,hit,move) in new[]
    {
        ("none",(CombatCover?)null,4d,true,2d,30d,true,false),
        ("beside",pillar,4d,false,2d,30d,true,false),
        ("behind",pillar,0d,true,2d,30d,false,false),
        ("below",new CombatCover(new CombatPoint(0,4,-10),1,1),4d,true,2d,30d,true,false),
        ("wall",new CombatCover(new CombatPoint(-3,4),1),4d,true,2d,30d,true,false),
        ("too late",pillar,4d,true,.2d,30d,true,false),
        ("shelter",pillar,4d,true,2d,30d,false,true),
        ("prefer shelter to near edge",pillar,4d,true,2d,9.5d,false,true)
    })
    {
        var blast=new EnemyAttackDefinition("blast", TelegraphSeconds:seconds, Radius:radius,
            DamagePercent:20, RecoverySeconds:30, FirstUseSeconds:.1, ActionId:101,
            TargetsPlayerPosition:false, AvoidableGroundWarning:true)
            { Cover=cover is null ? null : [cover] };
        var w=new CombatWorld(catalog,Dummy(attacks:[blast]),new FormationWall());
        var start=new CombatPoint(startX,0);
        w.AddActor("ally",Run(),start);
        w.SetAutoCast("ally",false);
        var initial=w.Snapshot().Actors.Single().Health;
        for (int i=0;i<255;i++)
        {
            if (!evade || !w.TryAvoidGround("ally",start)) w.SetMoveInput("ally",0,0);
            w.Advance();
        }
        var snapshot=w.Snapshot();
        var ally=snapshot.Actors.Single();
        Require(snapshot.Events.Any(e=>e.Kind=="enemy-attack-resolved"),"blast did not resolve: "+label);
        Require((ally.Health<initial)==hit && ally.Position.X>=0 &&
            (move ? ally.Position.X<2.5 : ally.Position.Distance(start)<.001),
            $"cover={label} at={ally.Position} hp={ally.Health}/{initial}");
    }
});

Check("formation_detours_around_a_persistent_pool_between_clear_endpoints", () =>
{
    foreach (bool evade in new[] { false, true })
    {
        var pool = new EnemyAttackDefinition("pool", TelegraphSeconds:.25, Radius:2, Damage:0,
            FirstUseSeconds:.1, RecoverySeconds:30, TargetsPlayerPosition:false, ActionId:100,
            PersistentArea:new("burn", DurationSeconds:15, Radius:2, DamagePerTick:2, TickSeconds:.1));
        var w = new CombatWorld(catalog,Dummy(attacks:[pool]),new FormationWall());
        var home = new CombatPoint(0,4);
        var goal = new CombatPoint(0,12);
        w.AddActor("ally",Run(),home);
        w.SetAutoCast("ally",false);
        // Spawn readiness (90 ticks) is independent of the skill's first-use timer.
        w.Advance(150);
        var start = w.Snapshot();
        Require(start.Areas?.Count == 1, "pool failed to resolve before walking");
        var center = start.Areas!.Single().Origin;
        Require(center.Distance(new(0,8)) < .001,"expected the pool on the direct path");
        double nearest=home.Distance(center);
        for (int i=0;i<240;i++)
        {
            var at=w.Snapshot().Actors.Single().Position;
            double gap=at.Distance(goal);
            if (gap<=.6) break;
            if (!evade || !w.TryAvoidGround("ally",goal))
                w.SetMoveInput("ally",(goal.X-at.X)/gap,(goal.Z-at.Z)/gap,noDrop:true);
            w.Advance();
            var next=w.Snapshot().Actors.Single().Position;
            Require(next.X>=0,"detour crossed the wall");
            nearest=Math.Min(nearest,next.Distance(center));
        }
        var end=w.Snapshot().Actors.Single();
        Require(end.Position.Distance(goal)<=.6 && (nearest>2)==evade &&
            (end.Health<start.Actors.Single().Health)==!evade,
            $"evade={evade} nearest={nearest} end={end.Position} health={end.Health}");
    }
});

Check("formation_companion_steps_out_of_real_ground_attacks_and_respects_walls", () =>
{
    foreach (var (shape, evade, hit) in new[]
    {
        ("circle",true,false), ("circle",false,true), ("line",true,false),
        ("cone",true,false), ("donut",true,false), ("single",true,true),
        ("unmarked",true,true), ("global",true,true), ("auto",true,true)
    })
    {
        bool circle = shape is "circle" or "unmarked" or "global" or "auto";
        var attack = new EnemyAttackDefinition("warning", circle?"circle":shape, 2, circle?2:10,
            InnerRadius:shape=="donut"?6:1, AngleDegrees:60, Damage:0,
            RecoverySeconds:20, TargetsPlayerPosition:circle, AvoidableGroundWarning:shape!="global",
            ActionId:shape=="unmarked"?0:100, IsAuto:shape=="auto", DamagePercent:20, FirstUseSeconds:.1);
        var w = new CombatWorld(catalog,Dummy(attacks:[attack]),new FormationWall());
        var home = new CombatPoint(0,0);
        w.AddActor("ally",Run(),home);
        w.SetAutoCast("ally",false);
        bool moved = false;
        for(int i=0;i<240;i++)
        {
            if (!evade || !w.TryAvoidGround("ally",home)) w.SetMoveInput("ally",0,0);
            w.Advance();
            moved |= w.Snapshot().Actors.Single().Position.Distance(home) > .001;
        }
        var snap = w.Snapshot();
        Require(snap.Events.Any(e=>e.Kind=="enemy-attack-resolved"),"warning never resolved "+shape);
        Require(snap.Events.Any(e=>e.Kind=="enemy-hit" && e.Amount>0)==hit &&
            moved==!hit && snap.Actors.Single().Position.X>=0, $"unexpected hazard response {shape}/{evade} moved={moved}");
    }
});

Check("blocked_formation_step_allows_cast_without_clearing_player_input", () =>
{
    foreach(var (formation, direction, expected) in new[] { (true,-1,true), (false,-1,false), (true,1,false) })
    {
        var w = new CombatWorld(catalog, Dummy(), new FormationWall(), rules: new(MovementInterruptsHardcasts: true));
        w.AddActor("player", Run(), new(0,0));
        w.SetAutoCast("player", false);
        w.SetMoveInput("player",direction,0,noDrop:formation);
        w.Advance(1);
        var cast = w.RequestAbility("player", "thm.blizzard");
        Require(cast.Accepted==expected, $"formation={formation} direction={direction} expected={expected} actual={cast}");
        if (!expected) continue;
        for (int tick=0; tick<180; tick++)
        {
            w.SetMoveInput("player",direction,0,noDrop:true);
            w.Advance(1);
        }
        Require(w.Snapshot().Events.Any(e=>e.Kind=="damage" && e.ActorId=="player" && e.AbilityId=="thm.blizzard"),
            "repeatedly refused formation steps prevented completion");
    }
});

Check("hud_snapshot_exposes_authoritative_resource_progress_charges_and_ready_at_ticks", () =>
{
    var world = World(Run("BLM", 100, "blm.thunder_weaver", "blm.triplecast", "blm.ley_lines", "blm.mobile_weave", "thm.scathe"));
    world.SetAutoCast("player", false); world.RequestAbility("player", "blm.fire_shift"); world.Advance(210);
    world.RequestAbility("player", "blm.triplecast"); world.RequestAbility("player", "blm.ley_lines"); world.Advance(60);
    var actor = world.Snapshot().Actors[0];
    Require(actor.PolyglotProgressTicks == 60 && actor.PolyglotMaximum == 3 && actor.InstantCharges == 3 &&
        actor.InstantUntil == 1110 && actor.LeyLinesUntil == 1410 && actor.AbilityCooldowns!["blm.ley_lines"] == 7410,
        "HUD resource/buff/cooldown fields disagree with authoritative ticks.");
    world.RequestAbility("player", "thm.scathe");
    actor = world.Snapshot().Actors[0];
    Require(actor.MovementGraceUntil == 570 && actor.InstantCharges == 3,
        "HUD grace/charges manufactured a timer or consumed a natural instant charge.");
    var cooldowns = actor.SkillRecasts!;
    Require(cooldowns["thm.scathe"] == new RecastSnapshot(270, actor.NextCastAt, true) &&
        cooldowns["blm.ley_lines"] == new RecastSnapshot(210, 7410, false) &&
        !cooldowns.ContainsKey("blm.mobile_weave"), "Hotbar personal and shared clock intervals are wrong.");
    world.Advance(1141);
    Require(world.Snapshot().Actors[0].InstantCharges == 0 && world.Snapshot().Actors[0].LeyLinesUntil < world.Tick,
        "Expired buff state remained active in HUD snapshot.");
});

Check("official_tc_resource_unlock_and_capacity_boundaries_follow_permanent_job_level", () =>
{
    foreach (var level in new[] { 1, 19, 20, 29, 30, 34, 35, 55, 56, 57, 58, 69, 70, 79, 80, 89, 90, 97, 98, 99, 100 })
    {
        var job = level < 30 ? "THM" : "BLM";
        var world = World(Run(job, level, job == "THM" ? "thm.foundation" : "blm.astral_artillery", "thm.blizzard"));
        var before = world.Snapshot().Actors[0];
        var max = level >= 35 ? 3 : level >= 20 ? 2 : 1;
        Require(before.ElementalMaximum == max && before.EnochianEligible == (level >= 56) && !before.EnochianActive &&
            before.UmbralHeartsMaximum == (level >= 58 ? 3 : 0) && before.ParadoxEligible == (level >= 90) &&
            before.AstralSoulMaximum == (level >= 100 ? 6 : 0) &&
            before.PolyglotMaximum == (level >= 98 ? 3 : level >= 80 ? 2 : level >= 70 ? 1 : 0),
            "Incorrect resource eligibility/capacity at permanent level " + level);
        world.Advance(1000); var after = world.Snapshot().Actors[0];
        Require(after.AstralFire <= max && after.UmbralIce <= max && (after.AstralFire > 0 || after.UmbralIce > 0) &&
            after.EnochianActive == (level >= 56), "Resource cap/Enochian activation failed at level " + level);
    }
});

Check("polyglot_stays_locked_before_seventy_and_stops_at_verified_level_capacity", () =>
{
    foreach (var (level, maximum) in new[] { (69, 0), (70, 1), (79, 1), (80, 2), (97, 2), (98, 3) })
    {
        var world = World(Run("BLM", level, "blm.umbral_tempest", "thm.blizzard")); world.Advance(6000);
        var actor = world.Snapshot().Actors[0];
        Require(actor.Polyglot == maximum && actor.PolyglotMaximum == maximum,
            "Polyglot generated early or exceeded capacity at level " + level);
    }
});

Check("manafont_and_enochian_use_verified_permanent_trait_thresholds", () =>
{
    foreach (var level in new[] { 30, 57, 58, 83, 84, 89, 90 })
    {
        var world = World(Run("BLM", level, "blm.astral_artillery", "thm.fire", "blm.manafont"));
        world.SetAutoCast("player", false);
        Require(!world.RequestAbility("player", "blm.manafont").Accepted &&
            !world.Snapshot().Actors[0].AbilityCooldowns!.ContainsKey("blm.manafont"), "Rejected Manafont started cooldown.");
        world.RequestAbility("player", "thm.fire"); world.Advance(150);
        Require(world.RequestAbility("player", "blm.manafont").Accepted, "Manafont rejected at level " + level);
        var actor = world.Snapshot().Actors[0];
        Require(actor.SkillRecasts!["blm.manafont"] == new RecastSnapshot(150, 150 + 60 * (level >= 84 ? 100 : 120), false),
            "Manafont recast ignored level " + level);
        Require(actor.AstralFire == actor.ElementalMaximum && actor.UmbralHearts == (level >= 58 ? 3 : 0) &&
            actor.Paradox == (level >= 90), "Manafont bypassed permanent resource unlocks at level " + level);
    }
    foreach (var (level, bonus) in new[] { (56, .05), (70, .10), (78, .15), (86, .22), (96, .27) })
    {
        var world = World(Run("BLM", level, "blm.umbral_tempest", "thm.blizzard")); world.SetAutoCast("player", false);
        world.RequestAbility("player", "thm.blizzard"); world.Advance(150);
        world.RequestAbility("player", "thm.blizzard"); world.Advance(150);
        Require(world.Snapshot().Events.Last(item => item.Kind == "damage").Amount == (int)Math.Round(180 * (1 + bonus) * 1.3),
            "Enochian source trait scaling was wrong at level " + level);
    }
});

Check("hardcast_and_instant_presentation_events_keep_instance_positions_and_native_source", () =>
{
    var world = World(Run(level: 6, selected: ["thm.blizzard", "thm.thunder"])); world.SetAutoCast("player", false);
    world.RequestAbility("player", "thm.blizzard"); world.Advance(150);
    world.RequestAbility("player", "thm.thunder");
    var state = world.Snapshot();
    foreach (var id in new[] { "thm.blizzard", "thm.thunder" })
    {
        var chain = state.Events.Where(item => item.AbilityId == id && item.Kind is "cast-started" or "damage" or "cast-completed").ToArray();
        Require(chain.Length == 3 && chain.Select(item => item.InstanceId).Distinct().Count() == 1 && chain[0].InstanceId is not null &&
            chain.All(item => item.Origin == new CombatPoint(0, 0) && item.TargetPosition == new CombatPoint(0, 8) &&
                item.SourceActionId == catalog.Ability(id).SourceActionIds[0] && item.CastStartedAt == chain[0].CastStartedAt &&
                item.ResolvesAt == chain[0].ResolvesAt), "Incomplete presentation event chain for " + id);
        Require(id == "thm.thunder" ? chain.All(item => item.Tick == 150 && item.CastStartedAt == item.ResolvesAt) :
            chain[0].CastStartedAt == 0 && chain[0].ResolvesAt == 120, "Incorrect hardcast/instant presentation timing.");
    }
    Require(state.Events.Zip(state.Events.Skip(1)).All(pair => pair.First.Sequence < pair.Second.Sequence), "Presentation event sequence cannot be deduplicated.");
});

Check("solo_cure_heals_self_manually_and_automatically_without_losing_the_enemy_target", () =>
{
    foreach (var automatic in new[]{false,true})
    {
        var wound = new EnemyAttackDefinition("wound","circle",1,Radius:2,Damage:420,RecoverySeconds:60,TargetsPlayerPosition:false);
        var world = new CombatWorld(catalog,Dummy(attacks:[wound]));
        world.AddActor("solo",Run("CNJ",2,"cnj.foundation","cnj.stone","cnj.cure"),new CombatPoint(0,8));
        world.SetAutoCast("solo",false);
        Require(world.SetTarget("solo","enemy-0").Accepted,"No enemy lock.");
        for (var i=0;i<400 && world.Snapshot().Actors.Single().Health==1000;i++) world.Advance(1);
        var before=world.Snapshot().Actors.Single();
        Require(before.Health==580,"Solo test did not sustain the source attack.");
        if(automatic) world.SetAutoCast("solo",true);
        else Require(world.RequestAbility("solo","cnj.cure").Accepted,"Manual Cure failed with an enemy locked.");
        world.Advance(100);
        var state=world.Snapshot();
        var heal=state.Events.Single(e=>e.Kind=="healed" && e.AbilityId=="cnj.cure");
        Require(heal.TargetId=="solo" && heal.ActorId=="solo" && heal.Amount==420 && heal.SourceActionId==120 &&
            state.Actors.Single().Health==1000 && state.Actors.Single().TargetId=="enemy-0","Solo Cure failed.");
        Require(state.Events.Single(e=>e.Kind=="cast-completed" && e.InstanceId==heal.InstanceId).Amount==400,
            "Solo Cure must spend exactly its normal MP cost.");
    }
});
Check("conjurer_heals_a_wounded_ally_then_returns_to_earth_damage", () =>
{
    var attack = new EnemyAttackDefinition("wound", "circle", 1, Radius: 2, Damage: 420,
        RecoverySeconds: 60, TargetsPlayerPosition: false);
    var world = new CombatWorld(catalog, Dummy(attacks: [attack]));
    world.AddActor("ally", Run(), new CombatPoint(0, 8));
    world.SetAutoCast("ally", false);
    // Skills open by level: Cure (Action 120) unlocks at CNJ Lv2.
    world.AddActor("healer", Run("CNJ", 2, "cnj.foundation", "cnj.stone", "cnj.cure"), new CombatPoint(0, 0));
    Require(!world.RequestAbility("healer", "cnj.cure", "enemy-0").Accepted, "Healing accepted a hostile target.");
    world.Advance(460);
    var state = world.Snapshot();
    var cure = state.Events.Single(item => item.Kind == "healed" && item.TargetId == "ally");
    Require(cure.Amount == 420 && cure.SourceActionId == 120 && cure.ResolvesAt - cure.CastStartedAt == 90 &&
        state.Actors.Single(actor => actor.Id == "ally").Health == 1000, "Cure target, cap or timing was incorrect.");
    Require(state.Events.Any(item => item.Kind == "damage" && item.SourceActionId == 119 && item.Tick > cure.Tick),
        "The healer failed to resume Stone.");
    Require(state.Events.Single(item => item.Kind == "cast-completed" && item.InstanceId == cure.InstanceId).Amount == 400,
        "Cure spent the wrong amount of mana.");
    Require(state.Actors.Single(actor => actor.Id == "healer").ElementalMaximum == 0, "CNJ acquired THM resources.");
});
Check("white_mage_chooses_the_cheapest_sufficient_heal_or_a_stronger_lifesaving_cure", () =>
{
    foreach(var (damage,expected) in new[]{(420,120),(900,135)})
    {
        var wound=new EnemyAttackDefinition("wound","circle",1,Radius:2,Damage:damage,RecoverySeconds:60,TargetsPlayerPosition:false);
        var world=new CombatWorld(catalog,Dummy(attacks:[wound]));
        world.AddActor("white",Run("WHM",30,"whm.foundation","cnj.stone","cnj.cure","whm.cure2"),new(0,8));
        world.SetAutoCast("white",false);
        for(int i=0;i<400 && world.Snapshot().Actors[0].Health==1000;i++) world.Advance(1);
        world.SetAutoCast("white",true);
        world.Advance(132);
        var healed=world.Snapshot().Events.Single(e=>e.Kind=="healed");
        // TC values at WHM Lv30: Cure 450, Cure II 700 (500/800 only from the Lv85 trait), x1.1 from TC Trait 23 技能效果提高 (Lv20) that
        // the real kit applies (data/jobs/curated/cnj.kit.json): 495 / 770.
        Require(healed.SourceActionId==expected && healed.Amount==Math.Min(damage,expected==120?495:770),
            $"Expected {expected} for missing {damage}, got {healed.SourceActionId} amount {healed.Amount}.");
    }
});
Check("partial_cure_shares_enmity_between_active_enemies_and_preserves_locked_cast", () =>
{
    var wound = new EnemyAttackDefinition("wound", TelegraphSeconds: 0.2, Radius: 1, Damage: 201, RecoverySeconds: 60);
    var aimed = new EnemyAttackDefinition("aimed", TelegraphSeconds: 6, Radius: 1, Damage: 50, RecoverySeconds: 0.3);
    var world = new CombatWorld(catalog, new EncounterDefinition("healing-enmity", "healing-enmity", [
        new EnemyDefinition("aiming", "aiming", new(0, 8), Attacks: [aimed]),
        new EnemyDefinition("wounding", "wounding", new(1, 8), Attacks: [wound]),
        new EnemyDefinition("dummy", "dummy", new(2, 8), Attacks: []),
        new EnemyDefinition("defeated", "defeated", new(2, 7), MaxHealth: 1, Attacks: [wound])
    ]));
    world.AddActor("patient", Run("MRD", 15, "mrd.foundation", "mrd.tomahawk"), new(0, 8)); // Tomahawk unlocks at MRD Lv15
    world.AddActor("healer", Run("CNJ", 2, "cnj.foundation", "cnj.cure"), new(0, 0));
    world.SetAutoCast("patient", false);
    world.SetAutoCast("healer", false);
    Require(world.RequestAbility("patient", "mrd.tomahawk", "defeated").Accepted, "Could not remove the inactive enemy.");
    for (var i = 0; i < 400 && world.Snapshot().Actors.Single(a => a.Id == "patient").Health == 1000; i++)
        world.Advance();
    var before = world.Snapshot();
    var cast = before.Enemies.Single(e => e.Id == "aiming");
    Require(before.Enemies.Single(e => e.Id == "defeated").Health == 0 &&
        before.Actors.Single(a => a.Id == "patient").Health == 799 && cast.AttackTargetId == "patient" && cast.Telegraph != null,
        "Expected a 201-HP wound and a separate attack already locked onto the patient.");
    var lockedCast = cast.Telegraph!;
    Require(world.RequestAbility("healer", "cnj.cure", "patient").Accepted, "Could not start Cure.");
    world.Advance(100);
    var after = world.Snapshot();
    Require(after.Events.Single(e => e.Kind == "healed").Amount == 201, "Only the missing HP should have been restored.");
    foreach (var enemy in after.Enemies.Where(e => e.Id is "wounding" or "aiming"))
    {
        Require(enemy.EnmityByActor?.GetValueOrDefault("healer") == 50.25 &&
            enemy.EnmityByActor.GetValueOrDefault("patient") == 0 && enemy.EnmityTargetId == "healer",
            $"Effective Cure should contribute 201 × 0.5 / 2 = 50.25 to the healer on {enemy.Id}.");
    }
    Require(after.Enemies.Where(e => e.Id is "dummy" or "defeated").All(e => e.EnmityTargetId == null && e.EnmityByActor == null),
        "An inert or defeated target acquired a threat list.");
    var during = after.Enemies.Single(e => e.Id == "aiming");
    Require(during.Telegraph?.InstanceId == lockedCast.InstanceId && during.AttackTargetId == "patient",
        "A change in healing enmity retargeted a locked cast.");
    world.Advance((int)(lockedCast.ResolvesAt - after.Tick) + 30);
    var resolved = world.Snapshot();
    var hit = resolved.Events.Single(e => e.Kind == "enemy-hit" && e.InstanceId == lockedCast.InstanceId);
    Require(hit.TargetId == "patient" && hit.Amount == 50 && resolved.Enemies.Single(e => e.Id == "aiming").AttackTargetId == "healer",
        "The locked attack should hit the patient and the next attack should target the healer.");
});

Check("full_overheal_adds_zero_enmity", () =>
{
    var attack = new EnemyAttackDefinition("mark", TelegraphSeconds: 8, Damage: 50);
    var world = new CombatWorld(catalog, Dummy(attacks: [attack]));
    world.AddActor("patient", Run(), new(0, 8));
    world.AddActor("healer", Run("CNJ", 2, "cnj.foundation", "cnj.cure"), new(0, 0));
    world.SetAutoCast("patient", false);
    world.SetAutoCast("healer", false);
    Require(world.RequestAbility("healer", "cnj.cure", "patient").Accepted, "Could not cast Cure on a healthy ally.");
    world.Advance(100);
    var result = world.Snapshot();
    var enemy = result.Enemies.Single();
    Require(result.Events.Single(e => e.Kind == "healed").Amount == 0 &&
        enemy.EnmityByActor?.GetValueOrDefault("healer") == 0 && enemy.EnmityTargetId == "patient",
        "An overheal with no HP restored generated threat or changed the enemy's target.");
});

Check("two_healers_reserve_enough_healing_and_keep_the_remaining_caster_attacking", () =>
{
    foreach (var (damage, requiredCasts) in new[] { (420, 1), (900, 2) })
    {
        var wound = new EnemyAttackDefinition("wound", "circle", 1, Radius: 2, Damage: damage,
            RecoverySeconds: 60, TargetsPlayerPosition: false);
        var world = new CombatWorld(catalog, Dummy(attacks: [wound]));
        world.AddActor("patient", Run(), new(0, 8));
        world.SetAutoCast("patient", false);
        string[] healers = ["healer-a", "healer-b"];
        foreach (var id in healers)
        {
            world.AddActor(id, Run("CNJ", 2, "cnj.foundation", "cnj.stone", "cnj.cure"), new(0, 0));
            world.SetAutoCast(id, false);
        }
        for (int i = 0; i < 400 && world.Snapshot().Actors.Single(a => a.Id == "patient").Health == 1000; i++)
            world.Advance(1);
        foreach (var id in healers) world.SetAutoCast(id, true);
        world.Advance(100);
        var log = world.Snapshot().Events;
        Require(log.Count(e => e.Kind == "cast-started" && e.SourceActionId == 120) == requiredCasts &&
            log.Where(e => e.Kind == "healed").Sum(e => e.Amount) == damage,
            $"The two healers did not coordinate the {requiredCasts} Cure casts needed for {damage} damage.");
        if (requiredCasts == 1) Require(log.Any(e => e.Kind == "damage" && e.SourceActionId == 119),
            "The other healer failed to continue attacking.");
    }
});
Check("healer_anticipates_a_landed_telegraph_but_keeps_attacking_when_the_target_moves_clear", () =>
{
    foreach(var evades in new[]{false,true})
    {
        var wound=new EnemyAttackDefinition("incoming","circle",1,Radius:2,Damage:680,RecoverySeconds:60,TargetsPlayerPosition:false);
        var world=new CombatWorld(catalog,Dummy(attacks:[wound]));
        world.AddActor("patient",Run(),new(0,8));
        world.SetAutoCast("patient",false);
        world.AddActor("healer",Run("CNJ",2,"cnj.foundation","cnj.stone","cnj.cure"),new(0,0));
        world.SetAutoCast("healer",false);
        while(world.Snapshot().Enemies[0].Telegraph==null) world.Advance(1);
        world.SetAutoCast("healer",true);
        if(evades) world.SetMoveInput("patient",1,0);
        world.Advance(120);
        var log=world.Snapshot().Events;
        if(evades) Require(!log.Any(e=>e.SourceActionId==120) && log.Any(e=>e.Kind=="damage" && e.SourceActionId==119),
            "A moving player already leaving the hazard drew an unnecessary heal.");
        else
        {
            var started=log.Single(e=>e.Kind=="cast-started" && e.SourceActionId==120);
            var hit=log.Single(e=>e.Kind=="enemy-hit" && e.TargetId=="patient");
            var healed=log.Single(e=>e.Kind=="healed");
            Require(started.Tick<hit.Tick && hit.Tick<healed.Tick && healed.Amount==450,"Cure did not land just after the predicted hit.");
        }
    }
});
Check("healer_prioritizes_a_survivable_lethal_hit_over_a_lower_health_ally_in_safety", () =>
{
    var low=new EnemyAttackDefinition("safe-wound","circle",.4,Radius:1,Damage:600,RecoverySeconds:60,TargetsPlayerPosition:false);
    var nick=low with { Id="nick", Damage=200, RecoverySeconds=.15 };
    var heavy=nick with { Id="heavy", Damage=900, TelegraphSeconds=2.2, RecoverySeconds=60 };
    var world=new CombatWorld(catalog,new EncounterDefinition("triage","triage",[
        new EnemyDefinition("first","first",new(0,8),Attacks:[low]),
        new EnemyDefinition("second","second",new(8,8),Attacks:[nick,heavy])]));
    world.AddActor("safe",Run(),new(0,8));world.SetAutoCast("safe",false);
    world.AddActor("at-risk",Run(),new(8,8));world.SetAutoCast("at-risk",false);
    world.AddActor("healer",Run("CNJ",2,"cnj.foundation","cnj.cure","cnj.stone"),new(0,0));
    world.SetAutoCast("healer",false);
    for(int i=0;i<450 && !world.Snapshot().Events.Any(e=>e.Kind=="enemy-telegraph" && e.AbilityId=="heavy");i++) world.Advance(1);
    var before=world.Snapshot();
    Require(before.Actors.Single(a=>a.Id=="safe").Health==400 && before.Actors.Single(a=>a.Id=="at-risk").Health==800,
        "The test did not create distinct risks.");
    world.SetAutoCast("healer",true);world.Advance(140);
    var first=world.Snapshot().Events.First(e=>e.Kind=="healed");
    Require(first.TargetId=="at-risk" && first.Amount==200 && world.Snapshot().Actors.Single(a=>a.Id=="at-risk").Health==100,
        "The healer did not save the player who would have died first.");
});
Check("healer_accounts_for_whether_a_barrier_will_still_cover_the_hit", () =>
{
    foreach (var wardStart in new[] { 1, 500 })
    {
        var attack = new EnemyAttackDefinition("heavy", "circle", 19, Radius: 2, Damage: 600,
            RecoverySeconds: 60, TargetsPlayerPosition: false);
        var world = new CombatWorld(catalog, Dummy(attacks: [attack]));
        world.AddActor("warded", Run("THM", 30, "thm.foundation", "thm.manaward"), new(0, 8));
        world.AddActor("healer", Run("CNJ", 2, "cnj.foundation", "cnj.cure", "cnj.stone"), new(0, 0));
        world.SetAutoCast("warded", false);
        world.SetAutoCast("healer", false);
        world.Advance(wardStart);
        Require(world.RequestAbility("warded", "thm.manaward").Accepted, "The timed barrier was unavailable.");
        world.Advance(1120 - wardStart);
        world.SetAutoCast("healer", true);
        world.Advance(220);
        var log = world.Snapshot().Events;
        var hit = log.Single(e => e.Kind == "enemy-hit" && e.TargetId == "warded");
        if (wardStart == 1)
        {
            var cast = log.Single(e => e.Kind == "cast-started" && e.SourceActionId == 120);
            Require(hit.Amount == 600 && cast.Tick < hit.Tick && log.Any(e => e.Kind == "healed" && e.Amount == 450),
                "The healer relied on a barrier that expired before the hit.");
        }
        else Require(hit.Amount == 300 && !log.Any(e => e.Kind == "healed"),
            "The healer ignored a barrier that absorbed the hit.");
    }
});
Check("auto_healing_leaves_light_scratches_alone_and_accounts_for_known_poison_ticks", () =>
{
    foreach(var poisoned in new[]{false,true})
    {
        var attack=new EnemyAttackDefinition("nick","circle",.5,Radius:1,Damage:100,RecoverySeconds:60,TargetsPlayerPosition:false,
            Poison:poisoned?new PoisonEffectDefinition("test-poison",175,3.1,1):null);
        var world=new CombatWorld(catalog,Dummy(attacks:[attack]));
        world.AddActor("solo",Run("CNJ",2,"cnj.foundation","cnj.stone","cnj.cure"),new(0,8));
        world.SetAutoCast("solo",false);
        for(int i=0;i<300 && world.Snapshot().Actors[0].Health==1000;i++) world.Advance(1);
        Require(world.Snapshot().Actors[0].Health==900,"Expected a small wound.");
        world.SetAutoCast("solo",true);
        world.Advance(132);
        var log=world.Snapshot().Events;
        if(poisoned)
        {
            var started=log.First(e=>e.Kind=="cast-started" && e.SourceActionId==120);
            var poison=log.First(e=>e.Kind=="status-hit");
            Require(started.Tick<poison.Tick && log.Any(e=>e.Kind=="healed" && e.Amount==275),"The known poison ticks didn't change the decision.");
        }
        else Require(!log.Any(e=>e.SourceActionId==120) && log.Any(e=>e.Kind=="damage" && e.SourceActionId==119),
            "A harmless scratch caused MP to be spent on Cure.");
    }
});
Check("conjurer_wind_dot_refresh_and_heal_range", () =>
{
    var world = World(Run("CNJ", 4, "cnj.foundation", "cnj.stone", "cnj.cure", "cnj.aero"));
    world.AddActor("distant", Run(), new CombatPoint(0, 31));
    world.SetAutoCast("distant", false);
    Require(!world.RequestAbility("player", "cnj.cure", "distant").Accepted, "Cure exceeded its 30m range.");
    world.Advance(750);
    var events = world.Snapshot().Events;
    Require(events.Count(item => item.Kind == "cast-started" && item.SourceActionId == 121) == 1 &&
        events.Any(item => item.Kind == "damage" && item.SourceActionId == 121 && item.Amount == 30) &&
        events.Any(item => item.Kind == "damage" && item.SourceActionId == 119), "Aero displaced its filler or tick.");
});

Check("marauder_selects_legal_range_and_successive_combo_strikes", () =>
{
    // Skills open by level: Tomahawk Lv15, Defiance Lv10, Rampart Lv8 (TC Action.ClassJobLevel).
    var kit = Run("MRD", 15, "mrd.foundation", "mrd.heavy_swing", "mrd.maim", "mrd.tomahawk", "mrd.defiance", "tank.rampart");
    var world = new CombatWorld(catalog, Dummy());
    world.AddActor("tank", kit, new(0, 0));
    Require(!world.RequestAbility("tank", "mrd.heavy_swing", "enemy-0").Accepted, "Heavy Swing hit from eight meters.");
    world.Advance(1);
    Require(world.Snapshot().Events.Any(item => item.Kind == "damage" && item.SourceActionId == 46 && item.Amount == 150),
        "The tank did not pull with Tomahawk from eight meters.");
    world.SetMoveInput("tank", 0, 1);
    world.Advance(100);
    world.SetMoveInput("tank", 0, 0);
    world.Advance(510);
    var strikes = world.Snapshot().Events.Where(item => item.Kind == "damage" && item.ActorId == "tank")
        .Select(item => (item.SourceActionId, item.Amount)).ToArray();
    // TC potencies: Heavy Swing 150, Maim 100 / combo 250 (the catalog previously held 240/190/340).
    Require(strikes.Take(5).SequenceEqual([(46,150),(31,150),(37,250),(31,150),(37,250)]),
        "The in-range cycle did not alternate Heavy Swing and combo Maim: " + string.Join(", ", strikes));
    var raw = new CombatWorld(catalog, Dummy());
    raw.AddActor("tank", kit, new(0, 8));
    raw.SetAutoCast("tank", false);
    Require(raw.RequestAbility("tank", "mrd.maim").Accepted &&
        raw.Snapshot().Events.Single(item => item.Kind == "damage").Amount == 100, "Unprimed Maim gained its combo bonus.");
    var outside = new CombatWorld(catalog, Dummy());
    outside.AddActor("tank", kit, new(0, -13));
    Require(!outside.RequestAbility("tank", "mrd.tomahawk").Accepted, "Tomahawk hit from twenty-one meters.");
});
Check("foot_jump_retains_planar_boss_hits_and_native_bind_prevents_a_second_takeoff", () =>
{
    var strike=new EnemyAttackDefinition("jump-hit",Radius:3,Damage:75,TelegraphSeconds:.25,RecoverySeconds:60,
        TargetsPlayerPosition:false,BindSeconds:5,SourceBindStatusId:13);
    var world=new CombatWorld(catalog,new("jump-check","jump-check",[new EnemyDefinition("boss","boss",new(0,0),Attacks:[strike])]));
    world.AddActor("player",Run(),new(0,0));
    world.SetAutoCast("player",false);
    world.Advance(75);
    var hp=world.Snapshot().Actors.Single().Health;
    Require(world.Jump("player").Accepted && world.Jump("player").Reason=="already-airborne","An airborne player could restart the jump.");
    world.Advance(30);
    var airborne=world.Snapshot().Actors.Single();
    Require(airborne.Jump is {Height:>1,Phase:"jump_loop"} && airborne.Health<hp && airborne.Position==new CombatPoint(0,0),
        "Jumping in a warning must retain its hit, ground position and physical height.");
    Require(world.Jump("player").Reason=="bound","Bound actor could take off.");
    world.Advance(34);
    Require(world.Snapshot().Actors.Single().Jump is {Height:0,Phase:"jump_land"},"Jump did not return to the floor.");
    world.Advance(28);
    Require(world.Snapshot().Actors.Single().Jump==null,"Landing did not hand back locomotion.");
    world.Advance(300);
    Require(world.Jump("player").Accepted,"Actor could not jump again after Bind expired.");
});

Check("bind_stops_walking_and_teleports_but_allows_casting_and_retrace_until_exact_expiry", () =>
{
    var hold = new EnemyAttackDefinition("bind-test", TelegraphSeconds: 0.25, Radius: 3, Damage: 0,
        RecoverySeconds: 60, TargetsPlayerPosition: false, BindSeconds: 5, SourceBindStatusId: 13);
    var encounter = new EncounterDefinition("bind-check", "bind-check",
        [new EnemyDefinition("binder", "binder", new(0,0), Attacks: [hold])]);
    var world = new CombatWorld(catalog, encounter, rules: new CombatRules(MovementInterruptsHardcasts: true));
    var kit = Run("BLM", 100, "blm.astral_artillery", "thm.blizzard", "blm.ley_lines", "blm.between_lines",
        "thm.aetherial_manipulation", "blm.retrace");
    world.AddActor("player", kit, new(0,0));
    world.AddActor("ally", Run(), new(10,0));
    world.SetAutoCast("player", false);
    world.SetAutoCast("ally", false);
    ActorSnapshot Player() => world.Snapshot().Actors.Single(a => a.Id == "player");
    Require(world.RequestAbility("player", "blm.ley_lines").Accepted, "Could not place Ley Lines before Bind.");
    var linesUntil = Player().LeyLinesUntil;
    world.SetMoveInput("player", 1, 0);
    world.Advance(30);
    world.SetMoveInput("player", 0, 0);
    var standing = Player().Position;
    world.Advance(75);
    var status = Player().Statuses!.Single();
    Require(status.Id == "bind" && status.SourceId == "binder" && status.SourceStatusId == 13 &&
        status.StartedAt == world.Tick && status.ExpiresAt == world.Tick + 300 && Player().MovementMultiplier == 0,
        "The landed Bind did not expose the native row, source, exact duration and zero movement speed.");
    Require(world.Snapshot().Actors.Single(a => a.Id == "ally").Statuses!.Count == 0 &&
        world.Snapshot().Events.Any(e => e.Kind == "enemy-hit" && e.TargetId == "player" && e.Detail == "avoidable-ground"),
        "A missed actor was bound or a binding-only hit was not recorded as an avoidable ground effect.");

    world.SetMoveInput("player", 1, 0);
    Require(world.RequestAbility("player", "thm.blizzard", "binder").Accepted, "Input during Bind prevented starting a cast.");
    var spell = Player().Cast!;
    foreach (var action in new[] {"thm.aetherial_manipulation", "blm.between_lines"})
    {
        var rejected = world.RequestAbility("player", action, "ally");
        Require(!rejected.Accepted && rejected.Reason == "bound" && !Player().AbilityCooldowns!.ContainsKey(action) &&
            Player().Cast?.InstanceId == spell.InstanceId && Player().Position == standing,
            $"Bind must reject {action} without moving, cancelling the cast or charging recast.");
    }
    world.Advance((int)(spell.CompletesAt - world.Tick));
    Require(world.Snapshot().Events.Any(e => e.Kind == "damage" && e.InstanceId == spell.InstanceId) &&
        Player().Position == standing, "A held movement key interrupted a stationary spell during Bind.");
    Require(world.RequestAbility("player", "blm.retrace").Accepted && Player().Position == standing &&
        Player().LeyLinesUntil == linesUntil, "Retrace should relocate the circle while bound and preserve its expiry.");
    world.Advance((int)(status.ExpiresAt - world.Tick - 1));
    Require(Player().Position == standing && Player().Statuses!.Count == 1, "Bind ended before its final tick.");
    world.Advance();
    Require(Player().Position.X > standing.X && Player().Statuses!.Count == 0 && Player().MovementMultiplier == 1,
        "Walking and the status snapshot did not recover on the expiry tick.");
    Require(world.RequestAbility("player", "thm.aetherial_manipulation", "ally").Accepted && Player().Position == new CombatPoint(10,0) &&
        world.RequestAbility("player", "blm.between_lines").Accepted && Player().Position == standing,
        "Both teleports should be ready after Bind; Between the Lines must return to the relocated circle.");
});

Check("binding_attacks_require_a_positive_duration_and_source_status_together", () =>
{
    var hold = new EnemyAttackDefinition("hold");
    foreach (var invalid in new[] {hold with {BindSeconds = -1}, hold with {BindSeconds = double.NaN, SourceBindStatusId = 13},
        hold with {BindSeconds = 4}, hold with {SourceBindStatusId = 13}, hold with {BindSeconds = 4, SourceBindStatusId = -1}})
    {
        try { _ = new CombatWorld(catalog, Dummy(attacks: [invalid])); }
        catch (ArgumentException) { continue; }
        throw new InvalidOperationException("Accepted invalid bind duration/status metadata.");
    }
});

Check("between_the_lines_uses_25m_range_and_three_second_recast", () =>
{
    var world = World(Run("BLM", 62, "blm.astral_artillery", "blm.ley_lines", "blm.between_lines", "thm.aetherial_manipulation"));
    world.AddActor("ally", Run(), new(25, 0));
    world.SetAutoCast("player", false);
    Require(world.RequestAbility("player", "blm.ley_lines").Accepted &&
        world.RequestAbility("player", "thm.aetherial_manipulation", "ally").Accepted, "Could not place field and move to teammate.");
    world.SetMoveInput("player", 1, 0);
    world.Advance();
    Require(!world.RequestAbility("player", "blm.between_lines").Accepted, "Returned farther than 25m.");
    world.SetMoveInput("player", -1, 0);
    world.Advance();
    world.SetMoveInput("player", 0, 0);
    Require(world.RequestAbility("player", "blm.between_lines").Accepted &&
        world.Snapshot().Actors.Single(a => a.Id=="player").Position == new CombatPoint(0,0), "Did not return at 25m.");
    world.Advance(179);
    Require(!world.RequestAbility("player", "blm.between_lines").Accepted, "Recast ended early.");
    world.Advance();
    Require(world.RequestAbility("player", "blm.between_lines").Accepted, "Recast exceeded 3 seconds.");
});
Check("warrior_finishes_ready_healing_combo_at_low_hp_then_returns_to_pack_attacks", () =>
{
    foreach (var damage in new[] { 50, 560 })
    {
        var hit = new EnemyAttackDefinition("wound",Shape:"single",TelegraphSeconds:.2,Damage:damage,RecoverySeconds:60);
        var enemies = new[] { new EnemyDefinition("a","a",new(0,1),9000,Attacks:[hit]),
            new EnemyDefinition("b","b",new(1,1),9000,Attacks:[]) };
        var world = new CombatWorld(catalog,new("pack-combo","Pack combo",enemies));
        world.AddActor("tank",Run("WAR",30,"mrd.foundation","mrd.heavy_swing","mrd.maim","war.storm_path","mrd.overpower"),new(0,0));
        world.SetAutoCast("tank",false);
        foreach (var id in new[]{"mrd.heavy_swing","mrd.maim"})
        {
            Require(world.RequestAbility("tank",id,"a").Accepted,"Could not prepare combo.");
            world.Advance(150);
        }
        world.SetAutoCast("tank",true);
        world.Advance(151);
        var events=world.Snapshot().Events;
        var attacks=events.Where(e=>e.Kind=="cast-completed" && e.Tick>300).Select(e=>e.AbilityId).ToArray();
        // Migrated tank rotation (tank-v1, 2026-12-06): a ready combo finisher is used whether or not HP is low; the heal follows
        // the missing HP. Two targets are below the WAR Lv26+ area breakpoint of 3 (design 3.9.2, BMR VeynWAR aoeTargets >= 3;
        // legacy area-sweep used 2), so the single combo restarts instead of Overpower.
        Require(attacks.SequenceEqual(new[]{"war.storm_path","mrd.heavy_swing"}),
            $"Incorrect low-health combo or return to area combat (damage {damage}): {string.Join(",",attacks)}.");
        var stormHeal=events.Where(e=>e.Kind=="healed" && e.AbilityId=="war.storm_path").Sum(e=>e.Amount);
        Require(damage==560 ? stormHeal==250 : stormHeal<=damage,$"Recovery combo restored {stormHeal} HP after {damage} damage.");
    }
});

Check("warrior_combo_heal_adds_stance_enmity_to_the_other_enemy", () =>
{
    var wound = new EnemyAttackDefinition("wound", TelegraphSeconds: 0.2, Radius: 2, Damage: 240, RecoverySeconds: 60, TargetsPlayerPosition: false);
    var world = new CombatWorld(catalog, new EncounterDefinition("combo-heal", "combo-heal", [
        new EnemyDefinition("target", "target", new(0, 1), MaxHealth: 9000, Attacks: [wound]),
        new EnemyDefinition("other", "other", new(0, 8), Attacks: [wound])
    ]));
    world.AddActor("tank", Run("WAR", 30, "mrd.foundation", "mrd.defiance", "mrd.heavy_swing", "mrd.maim", "war.storm_path"), new(0, 0));
    world.SetAutoCast("tank", false);
    foreach (var action in new[] { "mrd.heavy_swing", "mrd.maim", "war.storm_path" })
    {
        Require(world.RequestAbility("tank", action, "target").Accepted, "Warrior combo rejected " + action);
        world.Advance(151);
    }
    var result = world.Snapshot();
    var heal = result.Events.Single(e => e.Kind == "healed" && e.AbilityId == "war.storm_path");
    var damage = result.Events.Where(e => e.Kind == "damage" && e.TargetId == "target").Sum(e => e.Amount);
    var tanksThreat = result.Enemies.ToDictionary(e => e.Id, e => e.EnmityByActor!["tank"]);
    Require(heal.Amount == 240 && tanksThreat["other"] == 600 && tanksThreat["target"] == 10 * damage + 600,
        $"Unexpected Warrior threat from {damage} damage and {heal.Amount} healing: target {tanksThreat["target"]}, other {tanksThreat["other"]}.");
});
Check("marauder_stance_changes_enmity_without_overriding_random_mechanics", () =>
{
    foreach (var stanceOn in new[] { true, false })
    {
        var attacks = new[] {
            new EnemyAttackDefinition("threat", TelegraphSeconds: 0.2, Radius: 0.5, Damage: 0, RecoverySeconds: 0.3),
            new EnemyAttackDefinition("mark", TelegraphSeconds: 0.2, Radius: 0.5, Damage: 0, RecoverySeconds: 0.3, RandomTarget: true)
        };
        var world = new CombatWorld(catalog, Dummy(attacks: attacks));
        world.AddActor("tank", Run("MRD", 10, "mrd.foundation", "mrd.heavy_swing", "mrd.defiance"), new(0, 6)); // Defiance Lv10
        world.AddActor("dps", Run(), new(0, 7.5));
        world.SetAutoCast("tank", false);
        world.SetAutoCast("dps", false);
        if (!stanceOn)
        {
            Require(world.RequestAbility("tank", "mrd.defiance").Accepted, "Could not toggle the initial stance.");
            // Real kits: the toggle's oGCD animation lock must end before the weaponskill (lock is sub-second).
            world.Advance((int)Math.Max(0, world.Snapshot().Actors.Single(a => a.Id == "tank").AnimationLockUntil - world.Tick));
        }
        var swing = world.RequestAbility("tank", "mrd.heavy_swing");
        var blizzard = world.RequestAbility("dps", "thm.blizzard");
        Require(swing.Accepted && blizzard.Accepted,
            $"The first threat-generating hits failed (stance {stanceOn}): {swing.Reason} / {blizzard.Reason}.");
        world.Advance(151);
        Require(world.RequestAbility("dps", "thm.blizzard").Accepted, "The second damage cast failed.");
        world.Advance(450);
        for(int i=0;i<65;i++)
        {
            world.Advance(10);
            var snapshot=world.Snapshot();
            var enemy=snapshot.Enemies.Single();
            Require(enemy.EnmityTargetId==(stanceOn?"tank":"dps"),"The enmity line disagreed with the current threat leader.");
            if(enemy.Telegraph is {} warning)
                Require(enemy.AttackTargetId==snapshot.Events.Last(e=>e.Kind=="enemy-telegraph" && e.InstanceId==warning.InstanceId).TargetId,
                    "The HUD showed a different attack target from the telegraph.");
            else Require(enemy.AttackTargetId==null,"An expired telegraph kept its attack target.");
        }
        var events = world.Snapshot().Events.Where(item => item.Kind == "enemy-telegraph" && item.Tick > 300).ToArray();
        var direct = events.Where(item => item.AbilityId == "threat").ToList();
        Require(direct.Count > 5 && direct.All(item => item.TargetId == (stanceOn ? "tank" : "dps")),
            "Normal aggro ignored the stance multiplier and accumulated relative damage.");
        Require(events.Any(item => item.AbilityId == "mark" && item.TargetId == "dps") &&
            events.Any(item => item.AbilityId == "mark" && item.TargetId == "tank"), "Random mechanics became a forced tank buster.");
    }
});
Check("rampart_reduces_incoming_hits_expires_and_rejects_reuse", () =>
{
    var attack = new EnemyAttackDefinition("buster", TelegraphSeconds: 0.5, Radius: 4, Damage: 100, RecoverySeconds: 8);
    var world = new CombatWorld(catalog, Dummy(attacks: [attack]));
    world.AddActor("tank", Run("MRD", 8, "mrd.foundation", "tank.rampart", "mrd.heavy_swing"), new(0, 8)); // Rampart Lv8
    world.SetAutoCast("tank", false);
    Require(world.RequestAbility("tank", "tank.rampart").Accepted && !world.RequestAbility("tank", "tank.rampart").Accepted,
        "Rampart could not activate just once.");
    world.Advance(1800);
    var hits = world.Snapshot().Events.Where(item => item.Kind == "enemy-hit" && item.TargetId == "tank").ToList();
    Require(hits.Any(item => item.Tick < 1200 && item.Amount == 80) && hits.Any(item => item.Tick > 1200 && item.Amount == 100),
        "Rampart did not reduce real hits by 20% only inside its twenty-second window.");
    Require(!world.RequestAbility("tank", "tank.rampart").Accepted, "Rampart ignored its recovery after the buff expired.");
});

PartyMechanicChecks.Register(catalog,Check);
TerritoryChecks.Register(catalog,project,Check);
LimitBreakChecks.Register(catalog,Check);
AutoRotationChecks.Register(catalog,Check);
EngineEffectChecks.Register(catalog,Check);
ClientTimedChecks.Register(catalog,Check);
FormationRangeChecks.Register(catalog, () => Run(), Check);

var report = new { schemaVersion = 1, runtime = Environment.Version.ToString(),
    executedAtUtc = DateTimeOffset.UtcNow, passed = checks.Count - failed, failed, checks,
    territoryMeasurements = TerritoryChecks.Measurements,
    runtimeCatalog = new { total = catalog.Abilities.Count, supported = catalog.Abilities.Count(CombatCapabilities.Supports),
        unsupportedIds = catalog.Abilities.Where(ability => !CombatCapabilities.Supports(ability)).Select(ability => ability.Id).ToArray() },
    scope = "Headless authoritative V3.1 acquired-loadout/resource/planner checks. No visual or human-play acceptance." };
Directory.CreateDirectory(Path.Combine(reportRoot, "evidence"));
File.WriteAllText(Path.Combine(reportRoot, "evidence/combat-checks-v31.json"),
    JsonSerializer.Serialize(report, new JsonSerializerOptions { WriteIndented = true }));
Console.WriteLine(JsonSerializer.Serialize(report));
return failed == 0 ? 0 : 1;

sealed class OccludedSpellTarget : ICombatGeometry
{
    public bool CanStand(CombatPoint position) => true;
    public bool HasLineOfSight(CombatPoint from, CombatPoint to) => Math.Abs(to.Z - from.Z) < 1;
}

sealed class FormationWall : ICombatGeometry
{
    public bool CanStand(CombatPoint p) => p.X >= 0;
    public bool HasLineOfSight(CombatPoint from,CombatPoint to) => true;
}

sealed class HealerDoorway : ICombatGeometry
{
    public bool Closed { get; set; }
    public bool CanStand(CombatPoint position) => true;
    public bool HasLineOfSight(CombatPoint from,CombatPoint to) => !Closed || (from.X < -2) == (to.X < -2);
}
