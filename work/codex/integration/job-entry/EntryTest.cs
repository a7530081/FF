using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Server;
using static Reimagined.Runs.StationObjectives;
namespace Reimagined.Runs;

// Synthetic state injection is confined to this executable.
public sealed partial class RunService
{
    internal void ResetSynthetic(string actor,string image) => store.UpdateUntracked(actor,s=>
    {
        var c=JsonSerializer.Deserialize<Career>(image,Json.Options)!;
        c.CharacterId=actor;
        s.Careers[actor]=c;
        return true;
    });
}

internal static class EntryTest
{
    private static int count, blocked, deniedActions;
    private const int Eq=InvContainers.Equipped;
    private const string Owner="entry-owner";
    private static readonly Checks.Plan[] Plans=[
        new("MCH",31,67645,67232,21),new("DRK",32,67646,67589,5),new("AST",33,67659,67548,21)];
    private static string Image<T>(T value) => JsonSerializer.Serialize(value,Json.Options);
    private static void Require(bool ok,string message)
    {
        if (!ok) throw new InvalidDataException(message);
        ++count;
    }
    private static void Reject(Action act,string code)
    {
        try { act(); throw new InvalidDataException("Missing refusal "+code); }
        catch (RuleException ex) when (ex.Code==code) { ++blocked; }
    }
    private static int Main(string[] args)
    {
        try
        {
            const string prefix="job-entry-";
            if (args.Length!=2 || !args[1].StartsWith(prefix,StringComparison.Ordinal) ||
                !Guid.TryParseExact(args[1][prefix.Length..],"N",out _)) throw new InvalidDataException("Use Run-Checks.ps1.");
            string root=Path.GetFullPath(args[0]);
            string scratch=Path.Combine(root,"work/e27/suite/results",args[1],"synthetic");
            if (Path.Exists(scratch)) throw new IOException("Refusing existing test directory.");
            Directory.CreateDirectory(scratch);
            foreach (var key in Environment.GetEnvironmentVariables().Keys.Cast<string>().Where(s=>s.StartsWith("OF_")).ToArray())
                Environment.SetEnvironmentVariable(key,null);
            var jobs=Path.Combine(root,"data/jobs");
            var baseline=JobData.LoadManifest(jobs);
            var original=Image(baseline);
            Require(baseline.Jobs.Count==19 && OptionalJobCatalog.Load(jobs)==null,"review the default catalogue");
            Environment.SetEnvironmentVariable(OptionalJobCatalog.Flag,"MCH,DRK,AST");
            var reviewed=OptionalJobCatalog.Load(jobs)!;
            var before=Image(reviewed);
            Reject(()=>RunService.EntryProjection(baseline,reviewed),"hw-entry-catalogue");
            Environment.SetEnvironmentVariable("OF_HW_QUALIFICATION","1");
            Reject(()=>RunService.EntryProjection(baseline,reviewed),"hw-entry-catalogue");
            Environment.SetEnvironmentVariable(RunService.EntryFlag,"1");
            var merged=RunService.EntryProjection(baseline,reviewed);
            Require(merged.Jobs.Count==22 && reviewed.Abilities.Count==128,"catalogue counts");
            var items=ItemCatalog.Load(Path.Combine(root,"data/original-client/items/items.json"));
            var starter=StarterData.Load(root);
            var quests=QuestCatalog.Load(Path.Combine(root,"data/original-client/quests/playable.json"));
            var stats=OptionalJobStats.Verify(root,File.ReadAllBytes(Path.Combine(root,"work/codex/integration/optional-stats/estimates.json")));
            Require(stats.CalibrationCount==950,"level calibration");
            InspectBaseline(Path.Combine(scratch,"current-host.json"),baseline,reviewed,quests);
            foreach (var plan in Plans)
            {
                var q=Checks.Source(root,baseline,plan);
                Require(quests.Find(q.Id)==null && quests.Find(plan.Lead)==null,"review newly active route "+plan.Job);
                foreach (var mode in new[]{SaveMode.WriteThrough,SaveMode.Deferred})
                    Replay(Path.Combine(scratch,$"{plan.Job}-{mode}.json"),mode,plan,q,merged,reviewed,items,starter,quests,stats);
            }
            AcrossJobs(root,Path.Combine(scratch,"all-jobs.json"),merged,reviewed,items,starter,quests,stats);
            Require(original==Image(baseline) && before==Image(reviewed) && Image(JobData.LoadManifest(jobs))==original,"source leakage");
            Console.WriteLine($"PASS checks={count} controlled-refusals={blocked} refused-actions={deniedActions} sources=19+3 unchanged.");
            return 0;
        }
        catch (Exception ex) { Console.Error.WriteLine(ex); return 1; }
    }

    private static void InspectBaseline(string save,SkillCatalog baseline,SkillCatalog reviewed,QuestCatalog quests)
    {
        const string actor="current-host";
        using var runs=new RunService(baseline,save);
        runs.AttachQuests(quests);
        runs.CreateCharacter(new("host",Owner,actor),"THM");
        var before=Image(runs.Inspect(actor));
        var revision=runs.StoredVersion;
        OptionalJobEntryStatus[] Read()=>runs.ReadOptionalJobEntries(Owner,actor,reviewed);
        Require(runs.ReadOptionalJobEntries(Owner,actor,null).Length==0 &&
            runs.ReadOptionalJobEntries(Owner,actor,baseline).Length==0,"no review requested");
        Reject(()=>runs.ReadOptionalJobEntries("foreign",actor,reviewed),"character-owner-mismatch");
        var rows=Read();
        Require(rows.Length==3 && rows.Select(r=>r.Job).SequenceEqual(["AST","DRK","MCH"]) &&
            rows.All(r=>r is {RequiredLevel:50,StartingLevel:30,ClassEligible:true,LevelEligible:false,
                MainScenarioPaid:false,LeadPaid:false,QuestPaid:false,Qualified:false,Equipped:false,
                HasWeapon:false,HasStone:false,RouteRegistered:false,BlockedBy:"main-scenario"}),"host review");
        Require(revision==runs.StoredVersion && before==Image(runs.Inspect(actor)),"review seeded the career");
        foreach (var plan in Plans)
            Require(rows.Single(r=>r.Job==plan.Job) is { } row && row.LeadQuest==plan.Lead && row.Quest==plan.Quest,
                plan.Job+" source mapping");
        runs.Fixture(actor,c=>{
            c.ClientQuests=new();
            c.ClientQuests.Completed.Add(65964);
            c.Progress["THM"].Level=50;
        });
        Require(Read().All(r=>!r.MainScenarioPaid && r.LevelEligible),"completed but unpaid");
        runs.Fixture(actor,c=>{c.RewardedQuestIds.Add(65964);c.PendingRewardChoices.Add(65964);});
        Require(Read().All(r=>!r.MainScenarioPaid),"outstanding choice");
        runs.Fixture(actor,c=>c.PendingRewardChoices.Clear());
        Require(Read().All(r=>r.MainScenarioPaid && r.BlockedBy=="route-unregistered"),"missing lead routes");
        runs.Fixture(actor,c=>{
            c.SelectedJobId="BLM";
            c.UnlockedJobs.Add("BLM");
            c.QualifiedJobs.Add("BLM");
        });
        Require(Read().All(r=>!r.ClassEligible && r.BlockedBy=="combat-class"),"virtual-only crystal");
    }

    private static void Replay(string save,SaveMode mode,Checks.Plan plan,QuestDef q,SkillCatalog merged,
        SkillCatalog reviewed,ItemCatalog items,StarterData starter,QuestCatalog standard,OptionalJobStats stats)
    {
        var job=plan.Job;
        string actor=job+"-"+mode;
        int n=0;
        Operation Op()=>new("entry-"+(++n),Owner,actor);
        var route=merged.JobQuests.Single(j=>j.QuestId==q.Id);
        var start=new Stage(4,12,q.Id,0,q.IssuerTerritory);
        var offer=new Proof(start,1,true,ActionKind.SceneFinished,0,route.Issuer.Id,route.Issuer.LevelRow);
        var end=new Proof(start with {Zone=q.ReceiverTerritory,Sequence=255},3,true,ActionKind.SceneFinished,
            plan.Scene,q.ReceiverNpc,route.Receiver.LevelRow);
        var accepted=Op();
        var proof=new RunService.StationReceipt(Owner,actor,accepted.Id,end);
        var book=standard.WithIsolatedTrial(q);
        bool rowsReady=true, routeReady=false;
        RunService Start()
        {
            var r=new RunService(merged,save,saveMode:mode) {
                OriginalSoulCrystals=true, OriginalKitRuns=true, QuestLockInterim=false, EntryReviewed=reviewed,
                EntryHasStats=(j,id,level)=>rowsReady && stats.Find(j,id,level)!=null };
            r.AttachItems(items,starter);
            r.AttachQuests(book);
            r.AttachStationReceipts((op,id)=>routeReady && op.CharacterId==actor && op.OwnerId==Owner && id==q.Id ? proof:null,true);
            return r;
        }
        using var runs=Start();
        Reject(()=>runs.CreateCharacter(Op(),job),"starting-job-locked");
        runs.CreateCharacter(Op(),"THM");
        runs.GetInventorySnapshot(Op());
        var home=items.StartingWeapons["THM"];
        var original=runs.Inspect(actor);
        Require(original.ClientInventory!.Get(Eq,0)?.ItemId==home,actor+" verified starting weapon");
        Reject(()=>runs.UnlockJob(Op(),job),"hw-entry-mainhand-only");
        runs.Fixture(actor,c=>
        {
            c.Gil=1234;
            c.Progress["THM"].Level=50;
            c.ClientQuests=new ClientQuestLog();
            c.ClientQuests.Completed.UnionWith([65964,plan.Lead]);
            c.RewardedQuestIds.UnionWith([65964,plan.Lead]);
        });
        var accept=runs.QuestAccept(accepted,q.Id,q.IssuerNpc);
        Require(accept.Accepted,actor+" accept "+accept.Reason);
        runs.Fixture(actor,c=>c.ClientQuests!.Active[q.Id].Station=
            new StationJournal(accepted.Id,[offer,offer with {Ordinal=2,Slot=1}]));
        var initial=Image(runs.Inspect(actor));
        Reject(()=>runs.QuestComplete(Op(),q.Id,q.ReceiverNpc,-1),"hw-qualification-receipt");
        routeReady=true;
        Environment.SetEnvironmentVariable(RunService.EntryFlag,"0");
        Reject(()=>runs.QuestComplete(Op(),q.Id,q.ReceiverNpc,-1),"hw-entry-blocked");
        Environment.SetEnvironmentVariable(RunService.EntryFlag,"1");
        Require(initial==Image(runs.Inspect(actor)),actor+" disabled entry paid");
        runs.AbortForTest=true;
        Reject(()=>runs.QuestComplete(Op(),q.Id,q.ReceiverNpc,-1),"synthetic-rollback");
        runs.AbortForTest=false;
        Require(initial==Image(runs.Inspect(actor)),actor+" no receipt after rollback");
        var settle=Op();
        var paid=runs.QuestComplete(settle,q.Id,q.ReceiverNpc,-1);
        Require(paid.Accepted && paid.Cleared && paid.Reward?.Items.Count==4,actor+" completion "+paid.Reason);
        var c=runs.Inspect(actor);
        var receipt=c.OptionalEntryReceipts![job];
        var weapon=receipt.Weapon;
        var stone=receipt.Stone;
        Require(receipt.Quest==q.Id && c.SelectedJobId=="THM" && c.Progress[job].Level==30 &&
            c.ClientInventory!.Get(Eq,13)==null && c.Gil==1234,actor+" unexpected selection after report");
        var snapshot=Image(c);
        Require(runs.ReadOptionalJobEntries(Owner,actor,reviewed).Single(r=>r.Job==job) is
            {MainScenarioPaid:true,LeadPaid:true,QuestPaid:true,Qualified:true,Equipped:false,
             HasWeapon:true,HasStone:true,BlockedBy:null},actor+" qualified but not selected");
        var initialItems=Contents(c);
        var enter=Exchange(c,weapon);
        var position=c.ClientInventory!.All().Single(s=>s.Stack.ItemId==stone);
        var manual=new InventoryRequest("move",position.Container,position.Slot,1,stone,Eq,13);
        Require(!runs.InventoryOperate(Op(),manual).Result.Accepted,actor+" bypass via manual crystal");
        Reject(()=>runs.SelectJob(Op(),job),"hw-entry-mainhand-only");
        Reject(()=>runs.PreviewEntry(Op() with {OwnerId="other"},enter,true),"character-owner-mismatch");
        runs.CreateCharacter(Op() with {CharacterId="other"},"THM");
        runs.ResetSynthetic("other",snapshot);
        Require(runs.ChangeEntry(Op() with {CharacterId="other"},enter,true).Result.Reason=="hw-entry-proof",actor+" transferred receipt");
        Require(snapshot==Image(runs.Inspect(actor)),actor+" mutation on bypass attempts");
        void Negative(string reason,Action<Career>? mutate=null,InventoryRequest? request=null,bool allowed=true)
        {
            if (mutate!=null) runs.Fixture(actor,mutate);
            var before=Image(runs.Inspect(actor));
            var r=request??enter;
            var preview=runs.PreviewEntry(Op(),r,allowed);
            var commit=runs.ChangeEntry(Op(),r,allowed);
            Require(!preview.Result.Accepted && preview.Result.Reason==reason && commit.Result.Reason==reason &&
                !commit.Result.Accepted && commit.Result.Changed.Count==0 && before==Image(runs.Inspect(actor)),
                actor+" expected "+reason+" got "+preview.Result.Reason+"/"+commit.Result.Reason);
            blocked+=2;
            if (mutate!=null) runs.ResetSynthetic(actor,snapshot);
        }
        Negative("hw-entry-blocked",allowed:false);
        Environment.SetEnvironmentVariable(RunService.EntryFlag,"0");
        Negative("hw-entry-blocked");
        Environment.SetEnvironmentVariable(RunService.EntryFlag,"1");
        Negative("hw-entry-weapon",request:enter with {SrcItem=0});
        Negative("hw-entry-weapon",request:enter with {SrcItem=stone});
        Negative("hw-entry-weapon",request:manual);
        Negative("hw-entry-weapon",x=>x.ClientInventory!.Get(enter.SrcContainer,enter.SrcSlot)!.Condition=0);
        Negative("hw-entry-stone",x=>x.ClientInventory!.Set(position.Container,position.Slot,null));
        Negative("hw-entry-stone",x=>x.ClientInventory!.Set(3,30,new(){ItemId=stone}));
        Negative("hw-entry-proof",x=>x.OptionalEntryReceipts=null);
        Negative("hw-entry-proof",x=>x.RewardedQuestIds.Remove(q.Id));
        Negative("hw-entry-proof",x=>x.RewardedQuestIds.Remove(plan.Lead));
        Negative("hw-entry-proof",x=>x.ClientQuests!.Completed.Remove(65964));
        Negative("hw-entry-proof",x=>x.QualifiedJobs.Remove(job));
        Negative("hw-entry-proof",x=>x.UnlockedJobs.Remove(job));
        Negative("hw-entry-proof",x=>x.UnlockFlags.Remove("jobquest."+q.Id));
        Negative("hw-entry-proof",x=>x.JobQuests.Remove(q.Id));
        Negative("hw-entry-proof",x=>x.Progress[job].Level=29);
        Negative("hw-entry-proof",x=>x.Progress[job].Level=51);
        Negative("hw-entry-proof",x=>x.PendingRewardChoices.Add(q.Id));
        runs.QuestLockInterim=true;
        Negative("hw-entry-proof");
        runs.QuestLockInterim=false;
        rowsReady=false;
        Negative("hw-entry-proof");
        rowsReady=true;
        var seen=runs.PreviewEntry(Op(),enter,true);
        Require(seen.Result.Accepted && seen.Job==job && seen.Level==30 && snapshot==Image(runs.Inspect(actor)),actor+" preview "+seen.Result.Reason);
        var apply=Op();
        var changed=runs.ChangeEntry(apply,enter,true);
        var selected=runs.Inspect(actor);
        var inventory=selected.ClientInventory!;
        Require(Image(seen)==Image(changed),actor+" preview differs from commit");
        Require(selected.SelectedJobId==job && inventory.Get(Eq,0)?.ItemId==weapon &&
            inventory.Get(Eq,13)?.ItemId==stone && selected.Gil==1234 && Contents(selected)==initialItems &&
            changed.Result.Changed.Count(s=>s.Primary)==2 && changed.Result.Changed.Any(s=>!s.Primary && s.Slot==13 && s.Container==Eq),
            actor+" atomic switch");
        var saved=Image(selected);
        Require(runs.ReadOptionalJobEntries(Owner,actor,reviewed).Single(r=>r.Job==job) is
            {Qualified:true,Equipped:true,HasWeapon:true,HasStone:true,BlockedBy:null},actor+" worn qualification");
        runs.Flush();
        runs.Dispose();
        using var next=Start();
        Require(Image(next.Inspect(actor))==saved && Image(next.ChangeEntry(apply,enter,true))==Image(changed) &&
            Image(next.Inspect(actor))==saved,actor+" stored receipt and replay");
        Reject(()=>next.ChangeEntry(apply,enter,false),"operation-conflict");
        var back=Exchange(next.Inspect(actor),home);
        var remove=new InventoryRequest("move",Eq,13,1,stone,position.Container,position.Slot);
        Require(!next.InventoryOperate(Op(),remove).Result.Accepted && !next.InventoryOperate(Op(),back).Result.Accepted &&
            saved==Image(next.Inspect(actor)),actor+" unguarded equipment path");
        var build=merged.Builds.Single(b=>b.JobIds.Contains(job)).Id;
        RunState Field(int cap=0)=>next.EnterFieldRun(Op(),"fixture",build,3UL,cap).Run!;
        Reject(()=>Field(29),"hw-entry-field-locked");
        next.Fixture(actor,x=>x.ClientInventory!.Get(Eq,0)!.Condition=0);
        Reject(()=>Field(),"hw-entry-field-locked");
        Require(next.PreviewEntry(Op(),back,true).Result.Accepted,actor+" leave with broken weapon");
        next.ResetSynthetic(actor,saved);
        next.Fixture(actor,x=>x.ClientInventory!.Set(Eq,13,null));
        Reject(()=>Field(),"hw-entry-field-locked");
        next.ResetSynthetic(actor,saved);
        next.Fixture(actor,x=>x.ClientInventory!.Set(Eq,0,null));
        Reject(()=>Field(),"hw-entry-field-locked");
        next.ResetSynthetic(actor,saved);
        rowsReady=false;
        Reject(()=>Field(),"hw-entry-field-locked");
        rowsReady=true;
        var locks=reviewed.Abilities.Where(a=>a.JobIds.Contains(job) && a.RequiredQuestId>0 && a.RequiredQuestId!=q.Id).ToList();
        Require(locks.Count>0,actor+" missing quest gates");
        next.Fixture(actor,x=>{foreach (var a in locks) x.UnlockFlags.Add("jobquest."+a.RequiredQuestId);});
        var run=Field();
        Require(run.OriginalKit && run.PermanentLevelAtEntry==30 && locks.All(a=>!run.Abilities.ContainsKey(a.Id) &&
            !run.AbilityQuestsAtEntry.Contains(a.RequiredQuestId)),actor+" flag-only grant");
        CheckRejections(merged,run,actor);
        Require(next.PreviewEntry(Op(),back,true).Result.Accepted && !next.ChangeEntry(Op(),back,true).Result.Accepted,
            actor+" active field switch");
        next.EndFieldRun(Op(),run.Id);
        var afterField=Image(next.Inspect(actor));
        next.Fixture(actor,x=>{
            var inv=x.ClientInventory!;
            foreach (var bag in InvContainers.Bags.Append(InvContainers.ArmouryForSlot(13)))
                for (int slot=0;slot<InvContainers.Capacity(bag);++slot)
                    if (inv.Get(bag,slot)==null) inv.Set(bag,slot,new(){ItemId=bag==InvContainers.ArmouryForSlot(13)?8820:5825});
        });
        var full=Image(next.Inspect(actor));
        Require(next.PreviewEntry(Op(),back,true).Result.Reason=="no-room-for-displaced" &&
            next.ChangeEntry(Op(),back,true).Result.Reason=="no-room-for-displaced" && full==Image(next.Inspect(actor)),
            actor+" full inventory must not partially switch");
        next.ResetSynthetic(actor,afterField);
        next.Fixture(actor,x=>x.Progress[job].Level=51);
        Reject(()=>Field(),"hw-entry-field-locked");
        rowsReady=false;
        Environment.SetEnvironmentVariable(RunService.EntryFlag,"0");
        next.Fixture(actor,x=>x.RewardedQuestIds.Remove(q.Id));
        Require(!next.PreviewEntry(Op(),back,true).Result.Accepted,actor+" recovery without payment");
        next.Fixture(actor,x=>x.RewardedQuestIds.Add(q.Id));
        Require(next.PreviewEntry(Op(),back,true).Result.Accepted,actor+" allow recovery after disabled");
        var returned=next.ChangeEntry(Op(),back,true);
        var result=next.Inspect(actor);
        Require(!next.PreviewEntry(Op(),Exchange(result,weapon),true).Result.Accepted &&
            result.Progress[job].Level==51,actor+" recovery reopened entry or changed level");
        Environment.SetEnvironmentVariable(RunService.EntryFlag,"1");
        Require(returned.Result.Accepted && result.SelectedJobId=="THM" && result.ClientInventory!.Get(Eq,0)?.ItemId==home &&
            result.ClientInventory.Get(Eq,13)==null && !result.Equipment.ContainsKey("soul") && Contents(result)==initialItems &&
            result.Gil==1234,actor+" return "+returned.Result.Reason);
        Console.WriteLine($"PASS {actor} report {q.Id} > weapon {weapon} + soul {stone} > 30 > field > THM, locked quests={locks.Count}");
    }

    // No direct job grant. Use three independent synthetic acceptance journals,
    // then every directed pair of main-hand changes under one character identity.
    private static void AcrossJobs(string root,string save,SkillCatalog merged,SkillCatalog reviewed,ItemCatalog items,
        StarterData starter,QuestCatalog quests,OptionalJobStats stats)
    {
        const string actor="all-jobs";
        int n=0;
        Operation Op()=>new("cross-"+(++n),Owner,actor);
        using var runs=new RunService(merged,save,saveMode:SaveMode.Deferred) {
            OriginalSoulCrystals=true, OriginalKitRuns=true, QuestLockInterim=false,
            EntryReviewed=reviewed, EntryHasStats=(job,id,level)=>stats.Find(job,id,level)!=null };
        runs.AttachItems(items,starter);
        var rows=Plans.Select(plan=>(plan,q:Checks.Source(root,merged,plan))).ToArray();
        foreach (var (_,q) in rows) quests=quests.WithIsolatedTrial(q);
        runs.AttachQuests(quests);
        RunService.StationReceipt? proof=null;
        runs.AttachStationReceipts((op,id)=>op.CharacterId==actor && op.OwnerId==Owner &&
            id==proof?.Evidence.Context.Quest ? proof:null,true);
        runs.CreateCharacter(Op(),"THM");
        runs.GetInventorySnapshot(Op());
        runs.Fixture(actor,c=>{
            c.Progress["THM"].Level=50;
            c.ClientQuests=new();
            c.ClientQuests.Completed.Add(65964);
            c.RewardedQuestIds.Add(65964);
        });
        foreach (var (plan,q) in rows)
        {
            var route=merged.JobQuests.Single(j=>j.QuestId==q.Id);
            runs.Fixture(actor,c=>{
                c.ClientQuests!.Completed.Add(plan.Lead);
                c.RewardedQuestIds.Add(plan.Lead);
            });
            var start=new Stage(4,12,q.Id,0,q.IssuerTerritory);
            var offer=new Proof(start,1,true,ActionKind.SceneFinished,0,route.Issuer.Id,route.Issuer.LevelRow);
            var accepted=Op();
            Require(runs.QuestAccept(accepted,q.Id,q.IssuerNpc).Accepted,plan.Job+" cross accept");
            runs.Fixture(actor,c=>c.ClientQuests!.Active[q.Id].Station=
                new StationJournal(accepted.Id,[offer,offer with {Ordinal=2,Slot=1}]));
            proof=new RunService.StationReceipt(Owner,actor,accepted.Id,
                new Proof(start with {Zone=q.ReceiverTerritory,Sequence=255},3,true,ActionKind.SceneFinished,
                    plan.Scene,q.ReceiverNpc,route.Receiver.LevelRow));
            Require(runs.QuestComplete(Op(),q.Id,q.ReceiverNpc,-1).Accepted,plan.Job+" cross complete");
        }
        var first=runs.Inspect(actor);
        var initialGil=first.Gil;
        var contents=Contents(first);
        var paths=new HashSet<(string,string)>();
        bool reverse=false;
        foreach (var target in new[]{"MCH","DRK","AST","MCH","AST","DRK","MCH","THM"})
        {
            var c=runs.Inspect(actor);
            var current=c.SelectedJobId;
            if (current!="THM" && target!="THM") paths.Add((current,target));
            var receipt=c.OptionalEntryReceipts!.GetValueOrDefault(target);
            var request=Exchange(c,receipt?.Weapon??items.StartingWeapons["THM"]);
            reverse=!reverse;
            if (reverse) request=new("exchange",Eq,0,1,request.DstItem,request.SrcContainer,request.SrcSlot,1,request.SrcItem);
            var before=Image(c);
            var peek=runs.PreviewEntry(Op(),request,true);
            Require(peek.Result.Accepted && peek.Job==target && Image(runs.Inspect(actor))==before,
                current+" cross preview "+target+" "+peek.Result.Reason);
            var changed=runs.ChangeEntry(Op(),request,true);
            var next=runs.Inspect(actor);
            Require(Image(changed)==Image(peek) && next.SelectedJobId==target && Contents(next)==contents &&
                next.ClientInventory!.Get(Eq,13)?.ItemId==receipt?.Stone && next.Gil==initialGil &&
                next.OptionalEntryReceipts?.Count==3,current+" cross change "+target);
        }
        Require(paths.Count==6,"incomplete pair coverage");
    }

    private static InventoryRequest Exchange(Career c,int id)
    {
        var own=c.ClientInventory!.All().Single(e=>e.Stack.ItemId==id);
        return new("exchange",own.Container,own.Slot,1,id,Eq,0,1,c.ClientInventory.Get(Eq,0)!.ItemId);
    }
    private static string Contents(Career c)=>Image(c.ClientInventory!.All().Select(e=>Image(e.Stack)).Order(StringComparer.Ordinal).ToArray());

    private static void CheckRejections(SkillCatalog catalog,RunState run,string label)
    {
        var job=catalog.Job(run.JobId);
        var world=new CombatWorld(catalog,rules:new CombatRules(MovementInterruptsHardcasts:true,SpecRotations:true));
        world.AddActor("self",run,new CombatPoint(0,0),jobWeaponReady:true);
        world.AddEnemy(new EnemyDefinition("dummy","dummy",new CombatPoint(0,2),50000000,false,0,"",[],"inert"){Level=30},"self");
        world.SetTarget("self","dummy");
        var invalid=catalog.Abilities.Where(a=>a.JobIds.Contains(job.Id) &&
            !RunService.PermanentlyEligible(job,30,run.AbilityQuestsAtEntry,a)).Append(catalog.Abilities.First(a=>!a.JobIds.Contains(job.Id)));
        foreach (var a in invalid)
        {
            Require(!run.Abilities.ContainsKey(a.Id),label+" invalid grant "+a.Id);
            run.Abilities.Add(a.Id,1);
            try { world.SyncLoadout("self",run); throw new InvalidDataException("loadout bypass "+a.Id); }
            catch(ArgumentException) { ++blocked; }
            finally { run.Abilities.Remove(a.Id); }
            Require(!world.RequestAbility("self",a.Id,"dummy").Accepted,label+" illegal action "+a.Id);
            ++deniedActions;
        }
    }
}
