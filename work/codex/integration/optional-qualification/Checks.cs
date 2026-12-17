using System.Text.Json;
using System.Text.Json.Nodes;
using static Reimagined.Runs.StationObjectives;

namespace Reimagined.Runs;

// Compiled only into the isolated executable. Neither these controls nor its
// synthetic QuestDef rows are part of Reimagined.Runs.
public sealed partial class RunService
{
    internal Action<Career,List<QuestRewardItemDef>,Dictionary<(int,int),SlotChange>>? FaultForTest { get; set; }
    internal bool AbortForTest { get; set; }
    partial void InspectEntryPayment(Career actor, List<QuestRewardItemDef> granted,
        Dictionary<(int,int),SlotChange> changed, bool committed)
    {
        if (!committed) FaultForTest?.Invoke(actor,granted,changed);
        else if (AbortForTest) throw Error("synthetic-rollback");
    }
    internal void Fixture(string actor, Action<Career> change) => store.UpdateUntracked(actor, s =>
    {
        change(s.Careers[actor]);
        return true;
    });
    // WriteThrough loads a detached state per operation. Read the version from that same store.
    internal long StoredVersion => store.Read(s => s.Revision);
    internal Career Inspect(string actor) => store.Read(s => s.Careers[actor]);
}

internal static class Checks
{
    private static int checks, rejects, settlements, roleChecks;
    private const string Owner = "synthetic-qualification";
    private const string Switch = "OF_HW_QUALIFICATION";
    private const string Category = "戰鬥精英和魔法導師（除設限特職）";
    internal sealed record Plan(string Job,int ClassId,int Lead,int Quest,int Scene);
    private static readonly Plan[] Routes = [new("MCH",31,67645,67232,21), new("DRK",32,67646,67589,5), new("AST",33,67659,67548,21)];
    private static void Need(bool ok,string label)
    {
        if (!ok) throw new InvalidDataException(label);
        ++checks;
    }
    private static string Image<T>(T value) => JsonSerializer.Serialize(value, Json.Options);

    private static int Main(string[] args)
    {
        try
        {
            const string prefix = "optional-qualification-";
            if (args.Length != 2 || !args[1].StartsWith(prefix,StringComparison.Ordinal) ||
                !Guid.TryParseExact(args[1][prefix.Length..],"N",out _)) throw new InvalidDataException("Use Run-Checks.ps1.");
            string root = Path.GetFullPath(args[0]);
            string scratch = Path.Combine(root,"work/e27/suite/results",args[1],"synthetic");
            if (Path.Exists(scratch)) throw new IOException("Refusing an existing test directory.");
            Directory.CreateDirectory(scratch);
            foreach (var name in Environment.GetEnvironmentVariables().Keys.Cast<string>().Where(k => k.StartsWith("OF_")).ToArray())
                Environment.SetEnvironmentVariable(name,null);
            var jobs = Path.Combine(root,"data/jobs");
            var baseline = JobData.LoadManifest(jobs);
            var fingerprint = Image(baseline);
            Need(baseline.Jobs.Count==19 && OptionalJobCatalog.Load(jobs)==null,"initial job catalogue");
            Environment.SetEnvironmentVariable(OptionalJobCatalog.Flag,"MCH,DRK,AST");
            var reviewed = OptionalJobCatalog.Load(jobs) ?? throw new InvalidDataException("Missing optional catalogue.");
            var items = ItemCatalog.Load(Path.Combine(root,"data/original-client/items/items.json"));
            var starter = StarterData.Load(root);
            var standard = QuestCatalog.Load(Path.Combine(root,"data/original-client/quests/playable.json"));
            foreach (var row in Routes)
            {
                var q = Source(root,baseline,row);
                Need(standard.Find(row.Quest)==null && standard.Find(row.Lead)==null, "Review newly active route " + row.Job);
                foreach (var mode in new[] {SaveMode.WriteThrough, SaveMode.Deferred})
                    Replay(Path.Combine(scratch,$"{row.Job}-{mode}.json"),mode,row,q,baseline,reviewed,items,starter,standard);
                Console.WriteLine($"PASS {row.Job} {row.Lead} > {row.Quest} two save modes.");
            }
            Need(Image(baseline)==fingerprint && Image(JobData.LoadManifest(jobs))==fingerprint, "catalogue mutated");
            Need(roleChecks == 19*3*2,"current-job coverage");
            Console.WriteLine($"PASS {checks} checks including {rejects} controlled refusals, {roleChecks} role checks, {settlements} verified synthetic grants, no live registration.");
            return 0;
        }
        catch (Exception e)
        {
            Console.Error.WriteLine(e);
            return 1;
        }
    }

    // Read candidate data as evidence only. The isolated projection contains
    // two endpoints. It does not mark any intermediate stage as implemented.
    internal static QuestDef Source(string root, SkillCatalog skills, Plan row)
    {
        JsonObject Read(string path) => JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,path)))!.AsObject();
        var job = Read("data/original-client/e27-level-cap/classjob.json")["jobs"]!.AsArray()
            .Single(e => (int)e!["id"]! == row.ClassId)!;
        Need((string)job["abbr"]! == row.Job && (int)job["parentId"]! == row.ClassId &&
            (int)job["startingLevel"]! == 30 && !(bool)job["isLimitedJob"]! && (int)job["unlockQuest"]! == row.Quest,
            row.Job+" class and level");
        var promotion = skills.JobQuests.Single(x => x.QuestId==row.Quest);
        var index = skills.JobQuestIndex.Single(x => x.QuestId==row.Quest);
        Need(index.JobId == row.Job && index.ClassJobId == row.ClassId && !index.Playable &&
            index.RequiredLevel == 50 && index.StartingLevel == 30 && index.SoulCrystalItemId == promotion.SoulCrystalItemId,
            row.Job+" catalogue index");
        JsonObject Evidence(int quest,int previous)
        {
            var x = Read($"data/original-client/quests/e27-hw-jobs/{quest}.json");
            Need((int)x["questId"]! == quest && (int)x["level"]! == 50 && !(bool)x["enabled"]! &&
                !(bool)x["registered"]! && x["sheet"]!["PreviousQuest"]!.AsArray().Select(n => (int)n!).SequenceEqual([previous]),
                $"{row.Job} previous {previous}");
            return x;
        }
        Evidence(row.Lead,65964);
        var data = Evidence(row.Quest,row.Lead);
        foreach (var (site,name) in new[] {(promotion.Issuer,"issuer"),(promotion.Receiver,"target")})
        {
            Need((int)data[name]!["id"]! == site.Id, row.Job+" endpoint "+name);
            var npc = Read($"data/original-client/npcs/{site.TerritoryId}.json")["npcs"]!.AsArray()
                .Single(x => (int)x!["enpcBaseId"]! == site.Id && (int)x["instanceId"]! == site.LevelRow)!;
            Need((int)npc["levelRow"]!["territory"]! == site.TerritoryId && (int)npc["levelRow"]!["row"]! == site.LevelRow,
                row.Job+" site "+name);
        }
        var scenes = Read($"data/story/scenes/{row.Quest}.json")["scenes"]!.AsArray();
        foreach (var (number,method) in new[] {(0,"QuestOffer"),(1,"QuestAccepted"),(row.Scene,"QuestReward"),(row.Scene,"QuestCompleted")})
        {
            var result = scenes.Where(s => s!["steps"]!.AsArray().Any(step => (string?)step!["method"]==method)).Single();
            Need((int)result!["scene"]! == number,row.Job+" scene "+method);
        }
        var rewards = data["reward"]!;
        var pieces = rewards["items"]!.AsArray();
        var grants = skills.QuestRewards.Single(r => r.QuestId==row.Quest);
        Need(pieces.Count == 4 && (int)rewards["gil"]! == 0 && (int)rewards["expFactor"]! == 200 &&
            rewards["optionalItems"]!.AsArray().Count==0 && (string)data["unlocks"]!["job"]! == row.Job &&
            (int)data["unlocks"]!["soulCrystal"]!["itemId"]! == index.SoulCrystalItemId,row.Job+" rewards");
        for (int i=0;i<4;i++)
        {
            var native = skills.NativeItems.Single(x => x.Id == grants.Fixed[i].ItemKey);
            Need(native.SourceItemId == (int)pieces[i]!["itemId"]! && native.Stain == (int)pieces[i]!["stain"]! &&
                grants.Fixed[i].Quantity == (int)pieces[i]!["count"]!, $"{row.Job} native {i}");
        }
        return new QuestDef(row.Quest,promotion.Name,50,Category,0,[row.Lead],"all",promotion.Issuer.Id,promotion.Receiver.Id,
            [new(0,"accept",[promotion.Issuer.Id],[]),new(255,"report",[promotion.Receiver.Id],[])],
            new(0,200,pieces.Select(i => new QuestRewardItemDef((int)i!["itemId"]!,1)).ToArray(),[]))
            { IssuerTerritory=promotion.Issuer.TerritoryId, ReceiverTerritory=promotion.Receiver.TerritoryId,
              ClassJobUnlock=row.ClassId, IsTrial=true };
    }

    private static void Replay(string save, SaveMode mode, Plan plan, QuestDef q, SkillCatalog baseline,
        SkillCatalog reviewed, ItemCatalog items, StarterData starter, QuestCatalog standard)
    {
        string actor = plan.Job+"-"+mode;
        int n=0;
        Operation Op() => new("test-"+(++n),Owner,actor);
        var route = baseline.JobQuests.Single(j => j.QuestId == q.Id);
        var start = new Stage(4,12,q.Id,0,q.IssuerTerritory);
        var offer = new Proof(start,1,true,ActionKind.SceneFinished,0,route.Issuer.Id,route.Issuer.LevelRow);
        var end = new Proof(start with {Zone=q.ReceiverTerritory, Sequence=255},3,true,ActionKind.SceneFinished,
            plan.Scene,q.ReceiverNpc,route.Receiver.LevelRow);
        var accepted = Op();
        var proof = new RunService.StationReceipt(Owner,actor,accepted.Id,end);
        RunService.StationReceipt? observed = proof;
        var questBook = standard.WithIsolatedTrial(q);
        Need(questBook.QuestExp?.Original(200,50)==23400,actor+" original XP");
        long earned=questBook.QuestExp!.Career(200,50,50,RunService.CareerExperienceToNext(50));
        Need(earned==278,actor+" career XP");
        RunService Start()
        {
            var r = new RunService(baseline,save,saveMode:mode) { OriginalSoulCrystals=true, EntryReviewed=reviewed };
            r.AttachItems(items,starter);
            r.AttachQuests(questBook);
            r.AttachStationReceipts((op,id) => op.CharacterId==actor && op.OwnerId==Owner && id==q.Id ? observed : null,true);
            return r;
        }

        using var runs = Start();
        runs.CreateCharacter(Op(),"THM");
        runs.Fixture(actor,c =>
        {
            c.Progress["THM"].Level=50;
            c.ClientInventory = new ClientInventory();
            c.ClientQuests = new ClientQuestLog();
            c.ClientQuests.Completed.UnionWith([65964,plan.Lead]);
            c.RewardedQuestIds.UnionWith([65964,plan.Lead]);
        });
        var accept = runs.QuestAccept(accepted,q.Id,q.IssuerNpc);
        Need(accept.Accepted,actor+" synthetic accept "+accept.Reason);
        runs.Fixture(actor,c => c.ClientQuests!.Active[q.Id].Station =
            new StationJournal(accepted.Id,[offer, offer with { Ordinal=2, Slot=1 }]));

        void Reject(string reason, int? npc=null, int choice=-1)
        {
            ++rejects;
            var before = Image(runs.Inspect(actor));
            long revision = runs.StoredVersion;
            string? actual;
            bool exceptional=false;
            try
            {
                var result = runs.QuestComplete(Op(),q.Id,npc??q.ReceiverNpc,choice);
                actual = result.Accepted ? "accepted" : result.Reason;
            }
            catch (RuleException ex) { actual=ex.Code; exceptional=true; }
            Need(actual==reason,$"{actor} expected {reason}, got {actual}");
            Need(before==Image(runs.Inspect(actor)),actor+" refused but changed "+reason);
            if (exceptional) Need(revision==runs.StoredVersion,actor+" exceptional revision "+reason);
        }
        var initial = Image(runs.Inspect(actor));
        void Negative(Action<Career> mutate,string reason)
        {
            runs.Fixture(actor,mutate);
            Reject(reason);
            var source = JsonSerializer.Deserialize<Career>(initial,Json.Options)!;
            runs.Fixture(actor,c =>
            {
                c.SelectedJobId=source.SelectedJobId;
                c.Progress=source.Progress;
                c.UnlockedJobs=source.UnlockedJobs;
                c.QualifiedJobs=source.QualifiedJobs;
                c.ClientQuests=source.ClientQuests;
                c.ClientInventory=source.ClientInventory;
                c.RewardedQuestIds=source.RewardedQuestIds;
                c.JobQuests=source.JobQuests;
                c.UnlockFlags=source.UnlockFlags;
            });
            Need(Image(runs.Inspect(actor))==initial,actor+" failed to restore isolated fixture");
        }
        const string Disabled="hw-qualification-disabled", ProofError="hw-qualification-receipt",
            Existing="hw-qualification-existing", Prereq="hw-qualification-prerequisite",
            CareerError="hw-qualification-class", Delta="hw-qualification-item-delta",
            Settlement="hw-qualification-settlement";
        Environment.SetEnvironmentVariable(Switch,null);
        Reject(Disabled);
        Environment.SetEnvironmentVariable(Switch,"1");
        runs.OriginalSoulCrystals=false;
        Reject(Disabled);
        runs.OriginalSoulCrystals=true;
        runs.EntryReviewed=null;
        Reject(Disabled);
        runs.EntryReviewed=baseline;
        Reject("hw-qualification-source");
        runs.EntryReviewed=reviewed;
        Environment.SetEnvironmentVariable("OF_QUEST_EXP_V0","1");
        Reject("hw-qualification-exp");
        Environment.SetEnvironmentVariable("OF_QUEST_EXP_V0",null);
        runs.AttachQuests(new QuestCatalog([q],new Dictionary<int,HashSet<int>>()));
        Reject("hw-qualification-exp");
        runs.AttachQuests(questBook);
        foreach (var wrong in new[] { q with {ClassJobUnlock=0}, q with {Level=1}, q with {IssuerNpc=q.ReceiverNpc},
            q with {ReceiverTerritory=0}, q with {CategoryName="unrestricted"}, q with {Previous=[65964]} })
        {
            runs.AttachQuests(standard.WithIsolatedTrial(wrong));
            Reject("hw-qualification-report");
        }
        foreach (var wrong in new[] {q.Rewards with {Gil=1}, q.Rewards with {ExpFactor=0},
            q.Rewards with {Items=q.Rewards.Items.Skip(1).ToList()}, q.Rewards with {OptionalItems=[new(1,1)]}})
        {
            runs.AttachQuests(standard.WithIsolatedTrial(q with {Rewards=wrong}));
            Reject("hw-qualification-reward");
        }
        runs.AttachQuests(questBook);
        var sourceIndex=baseline.JobQuestIndex.FindIndex(j=>j.QuestId==q.Id);
        var originalIndex=baseline.JobQuestIndex[sourceIndex];
        try
        {
            baseline.JobQuestIndex[sourceIndex]=originalIndex with {ClassJobParent=7};
            Reject("hw-qualification-source");
        }
        finally {baseline.JobQuestIndex[sourceIndex]=originalIndex;}
        foreach(var gear in baseline.QuestRewards.Single(g=>g.QuestId==q.Id).Fixed)
        {
            var ix=baseline.NativeItems.FindIndex(i=>i.Id==gear.ItemKey);
            var native=baseline.NativeItems[ix];
            try
            {
                baseline.NativeItems[ix]=native with {Stain=native.Stain+1};
                Reject("hw-qualification-item");
                baseline.NativeItems[ix]=native with {AllowedJobs=["THM"]};
                Reject("hw-qualification-item");
            }
            finally {baseline.NativeItems[ix]=native;}
        }
        Reject("wrong-npc",q.IssuerNpc);
        Reject("hw-qualification-report",choice:0);
        Negative(c=>c.Progress["THM"].Level=49,CareerError);
        Negative(c=>c.Progress["THM"].Level=questBook.QuestExp!.ExpToNext.Length+1,"hw-qualification-exp");
        Negative(c=>c.UnlockedJobs.Remove("THM"),CareerError);
        Negative(c=>c.ClientQuests!.Active[q.Id].AcceptJob=5,CareerError);
        Negative(c=>{c.SelectedJobId="CRP";c.Progress["CRP"]=new(){Level=100};c.UnlockedJobs.Add("CRP");},CareerError);
        Negative(c=>{c.SelectedJobId="BLU";c.Progress["BLU"]=new(){Level=100};c.UnlockedJobs.Add("BLU");},CareerError);
        Negative(c=>c.ClientInventory!.Set(InvContainers.Equipped,13,new ItemStack{ ItemId=8820 }),"hw-qualification-current-soul");
        foreach(var previous in new[] {65964,plan.Lead})
        {
            Negative(c=>c.ClientQuests!.Completed.Remove(previous),Prereq);
            Negative(c=>c.RewardedQuestIds.Remove(previous),Prereq);
            Negative(c=>c.ClientQuests!.Active[previous]=new QuestProgress(),Prereq);
        }
        Negative(c=>c.ClientQuests!.Active[q.Id].Seq=1,"not-ready");
        Negative(c=>c.ClientQuests!.Active[q.Id].Station=null,ProofError);
        Negative(c=>c.ClientQuests!.Active[q.Id].Station!.History[1]=offer,ProofError);
        Negative(c=>c.ClientQuests!.Active[q.Id].Station!.History[0]=offer with {Instance=10},ProofError);
        Negative(c=>c.ClientInventory!.Set(0,0,new ItemStack{ItemId=route.SoulCrystalItemId}),"hw-qualification-inventory");
        Negative(c=>c.RewardedQuestIds.Add(q.Id),Existing);
        Negative(c=>c.JobQuests[q.Id]=new JobQuestProgress{Status="completed"},Existing);
        Negative(c=>c.QualifiedJobs.Add(plan.Job),Existing);
        Negative(c=>c.UnlockFlags.Add("jobquest."+q.Id),Existing);
        Negative(c=>c.UnlockedJobs.Add(plan.Job),Existing);
        Negative(c=>c.Progress[plan.Job]=new JobProgress{Level=94,Experience=327},Existing);
        foreach(var mismatch in new RunService.StationReceipt?[] {
            null, proof with {Owner="another"},proof with {Character="another"},proof with {Acceptance="stale"},
            proof with { Evidence=end with { Context=end.Context with {Attempt=15} } },
            proof with { Evidence=end with { Context=end.Context with {Zone=q.IssuerTerritory} } },
            proof with { Evidence=end with { Context=end.Context with {Quest=plan.Lead} } },
            proof with { Evidence=end with { Context=end.Context with {Sequence=2} } },
            proof with { Evidence=end with {Confirmed=false} }, proof with { Evidence=end with {Kind=ActionKind.Talk} },
            proof with { Evidence=end with {Slot=plan.Scene-1} }, proof with { Evidence=end with {Instance=route.Issuer.LevelRow} },
            proof with { Evidence=end with {Target=q.IssuerNpc} },proof with { Evidence=end with {Ordinal=4} } })
        {
            observed=mismatch;
            Reject(ProofError);
        }
        observed=proof;
        var weapon = q.Rewards.Items[1].ItemId;
        Negative(c=>
        {
            // First three go to their own armoury containers. No free leg or fallback bag slot.
            foreach(var bag in InvContainers.Bags)
                for(int slot=0; slot<InvContainers.Capacity(bag);++slot)
                    c.ClientInventory!.Set(bag,slot,new ItemStack{ ItemId=5825 });
            int legs=InvContainers.ArmouryForSlot(6);
            for(int slot=0; slot<InvContainers.Capacity(legs);++slot)
                c.ClientInventory!.Set(legs,slot,new ItemStack{ ItemId=plan.Job=="AST" ? 3367 : 3355 });
        },"reward-bag-full");

        runs.FaultForTest=(c,g,d)=>c.RewardedQuestIds.Remove(q.Id);
        Reject(Settlement);
        runs.FaultForTest=(c,g,d)=>c.ClientQuests!.Completed.Remove(q.Id);
        Reject(Settlement);
        runs.FaultForTest=(c,g,d)=>g.RemoveAt(3);
        Reject(Settlement);
        runs.FaultForTest=(c,g,d)=>d.Remove(d.First().Key);
        Reject(Settlement);
        for(int i=0;i<4;++i)
        {
            var item=q.Rewards.Items[i].ItemId;
            runs.FaultForTest=(c,g,d)=>c.ClientInventory!.All().Single(s=>s.Stack.ItemId==item).Stack.ItemId=77;
            Reject(Delta);
            runs.FaultForTest=(c,g,d)=>c.ClientInventory!.All().Single(s=>s.Stack.ItemId==item).Stack.Hq=true;
            Reject(Delta);
            runs.FaultForTest=(c,g,d)=>c.ClientInventory!.All().Single(s=>s.Stack.ItemId==item).Stack.Look=new(1,3,0);
            Reject(Delta);
        }
        runs.FaultForTest=null;
        runs.AbortForTest=true;
        Reject("synthetic-rollback");
        // All 19 registered jobs can meet the same gate. A current job with a base class
        // must own and physically wear its own stone, plus the matching paid promotion.
        // Force a rollback after validation to reuse the same isolated acceptance boundary.
        foreach (var job in baseline.Jobs)
        {
            var parent = baseline.JobQuests.SingleOrDefault(j => j.Kind=="promotion" && j.TargetJobId==job.Id);
            void Current(Career c,bool includeStone)
            {
                c.SelectedJobId=job.Id;
                c.UnlockedJobs.Add(job.Id);
                c.Progress[baseline.ProgressionTrack(job.Id)] = new JobProgress{Level=50};
                c.ClientQuests!.Active[q.Id].AcceptJob=job.SourceClassJobId;
                if (parent==null) return;
                c.UnlockedJobs.Add(parent.BaseJobId);
                c.QualifiedJobs.Add(job.Id);
                c.JobQuests[parent.QuestId]=new(){Status="completed"};
                c.UnlockFlags.Add("jobquest."+parent.QuestId);
                foreach(int paid in new[]{parent.QuestId,parent.RequiredClassQuestId,parent.RequiredMsqId}.Where(x=>x>0))
                {
                    c.ClientQuests.Completed.Add(paid);
                    c.RewardedQuestIds.Add(paid);
                }
                if (includeStone) c.ClientInventory!.Set(InvContainers.Equipped,13,new ItemStack{ItemId=parent.SoulCrystalItemId});
            }
            if (parent!=null) Negative(c=>Current(c,false),"hw-qualification-current-soul");
            Negative(c=>Current(c,true),"synthetic-rollback");
            ++roleChecks;
        }
        runs.AbortForTest=false;

        // An older identical weapon is not evidence of this reward. Keep its own appearance.
        runs.Fixture(actor,c=>c.ClientInventory!.Set(0,0,new ItemStack{ItemId=weapon,Look=new(0,2,0)}));
        var settle=Op();
        long beforeSettle=runs.StoredVersion;
        var attempts=Enumerable.Range(0,4).Select(_=>Task.Run(()=>runs.QuestComplete(settle,q.Id,q.ReceiverNpc,-1))).ToArray();
        Task.WaitAll(attempts);
        var result=attempts[0].Result;
        Need(attempts.All(t=>Image(t.Result)==Image(result)) && runs.StoredVersion==beforeSettle+1,
            actor+" concurrent same-request settlement");
        try
        {
            runs.QuestComplete(settle,q.Id,q.IssuerNpc,-1);
            throw new InvalidDataException("Conflicting request was accepted.");
        }
        catch(RuleException e) {Need(e.Code=="operation-conflict",actor+" conflicting request");}
        Need(result.Accepted && result.Cleared && result.CompleteFlag && result.Reward is { Items.Count:4, Changed.Count:4, Gil:0 } &&
            result.Reward.Notes.Count==0 && result.Reward.Exp==earned,actor+" settlement "+result.Reason);
        var career=runs.GetCharacter(Owner,actor).Career;
        Need(career.SelectedJobId=="THM" && career.Progress["THM"].Level==50 &&
            career.Progress["THM"].Experience==earned && career.Progress[plan.Job] is {Level:30,Experience:0} &&
            career.QualifiedJobs.Contains(plan.Job) && career.UnlockedJobs.Contains(plan.Job) &&
            career.JobQuests[q.Id].Status=="completed" && career.UnlockFlags.Contains("jobquest."+q.Id) &&
            career.ClientQuests!.Completed.Contains(q.Id) && !career.ClientQuests.Active.ContainsKey(q.Id) &&
            career.RewardedQuestIds.Contains(q.Id),actor+" flags");
        Need(!career.Equipment.ContainsKey("soul") && career.ClientInventory!.Get(InvContainers.Equipped,13)==null &&
            career.ClientInventory.Get(0,0)?.Look == new ItemLook(0,2,0), actor+" unsolicited equip or old gear changed");
        var grants=baseline.QuestRewards.Single(r=>r.QuestId==q.Id);
        foreach(var grant in grants.Fixed)
        {
            var expected=baseline.NativeItems.Single(i=>i.Id==grant.ItemKey);
            var slot=result.Reward!.Changed.Single(s=>s.ItemId==expected.SourceItemId);
            var actual=career.ClientInventory!.Get(slot.Container,slot.Slot)!;
            Need(slot.Quantity==1 && actual.ItemId==expected.SourceItemId && actual.Quantity==1 &&
                slot.Look==actual.Look && (actual.Look?.Stain1??0)==expected.Stain &&
                career.ClientInventory.Count(expected.SourceItemId)==(slot.ItemId==weapon ? 2 : 1),
                actor+" staged "+expected.Id);
        }
        ++settlements;
        long revision=runs.StoredVersion;
        Need(Image(runs.QuestComplete(settle,q.Id,q.ReceiverNpc,-1))==Image(result) &&
            runs.StoredVersion==revision,actor+" same request replay");
        Reject("not-active");
        runs.Fixture(actor,c=>c.Progress[plan.Job]=new(){Level=78,Experience=321});
        runs.Flush();
        runs.Dispose();
        using var reopened=Start();
        var stored=Image(reopened.Inspect(actor));
        Need(reopened.Inspect(actor).Progress[plan.Job] is {Level:78, Experience:321} &&
            reopened.Inspect(actor).ClientInventory!.Count(route.SoulCrystalItemId)==1,actor+" persisted");
        Need(Image(reopened.QuestComplete(settle,q.Id,q.ReceiverNpc,-1))==Image(result) &&
            Image(reopened.Inspect(actor))==stored,actor+" no downgrade on reload");
        Need(!reopened.QuestComplete(Op(),q.Id,q.ReceiverNpc,-1).Accepted && Image(reopened.Inspect(actor))==stored,
            actor+" no double payment after reload");
    }
}
