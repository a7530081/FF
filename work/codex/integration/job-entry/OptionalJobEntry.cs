using System.Text.Json.Serialization;
namespace Reimagined.Runs;

public sealed partial class Career
{
    // Server-only provenance. No migration, command input, grant, or implicit repair.
    // This is an association check, not authentication of untrusted save files.
    public sealed record EntryReceipt(string Binding, int Quest, int Weapon, int Stone);

    [JsonIgnore(Condition=JsonIgnoreCondition.WhenWritingNull)]
    public SortedDictionary<string,EntryReceipt>? OptionalEntryReceipts { get; set; }
}

public sealed partial class RunService
{
    internal const string EntryFlag = "OF_HW_ENTRY";
    internal SkillCatalog? EntryReviewed { get; init; }
    // The host owns the verified estimates. Runs must not reference Server.
    internal Func<string,int,int,bool>? EntryHasStats { get; init; }
    internal static bool EntryJob(string job) => job is "MCH" or "DRK" or "AST";
    private static bool EntryEnabled => Environment.GetEnvironmentVariable(EntryFlag) == "1"
        && Environment.GetEnvironmentVariable("OF_HW_QUALIFICATION") == "1";

    // Explicit opt-in for a private service. Build before attaching artisan indices.
    // Preserve object identity of the reviewed records and never mutate the base lists.
    internal static SkillCatalog EntryProjection(SkillCatalog baseline, SkillCatalog reviewed)
    {
        if (!EntryEnabled || baseline.Artisans != null || baseline.Jobs.Any(j=>EntryJob(j.Id)) ||
            reviewed.Jobs.Count!=3 || !reviewed.Jobs.All(j=>EntryJob(j.Id) &&
                OptionalJobCatalog.Source(reviewed,j.Id) is {StartingLevel:30,RequiredLevel:50} source &&
                source.ClassJobId==j.SourceClassJobId && source.Selection==j.Id &&
                j.BaseJobId is null && j.PromotionLevel==30))
            throw Error("hw-entry-catalogue");
        var merged = new SkillCatalog
        {
            SchemaVersion=baseline.SchemaVersion, RoleActionsLoaded=baseline.RoleActionsLoaded,
            Jobs=[..baseline.Jobs,..reviewed.Jobs], Builds=[..baseline.Builds,..reviewed.Builds],
            Abilities=[..baseline.Abilities,..reviewed.Abilities],
            JobQuestIndex=[..baseline.JobQuestIndex], JobQuests=[..baseline.JobQuests],
            NativeItems=[..baseline.NativeItems], QuestRewards=[..baseline.QuestRewards]
        };
        foreach (var source in new[]{baseline, reviewed})
        {
            foreach (var p in source.Kits) merged.Kits.Add(p.Key,p.Value);
            foreach (var p in source.LevelValueTables) merged.LevelValueTables.Add(p.Key,p.Value);
        }
        merged.Validate();
        return merged;
    }

    private static string EntryBinding(Career c, string job, int quest, int weapon, int stone) =>
        Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(
            System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new {c.OwnerId,c.CharacterId,job,quest,weapon,stone})));

    // Hook strictly AFTER CommitOptionalQualification within the same store.Mutate.
    private void RecordOptionalEntry(Operation op, OptionalQualification paid)
    {
        if (!EntryEnabled) return;
        var c=paid.Actor;
        var id=paid.Quest.QuestId;
        var job=paid.Quest.TargetJobId;
        var stone=paid.Rewards[0].SourceItemId;
        var weapon=paid.Rewards[1].SourceItemId;
        var receipt=new Career.EntryReceipt(EntryBinding(c,job,id,weapon,stone),id,weapon,stone);
        if (c.OwnerId!=op.OwnerId || c.CharacterId!=op.CharacterId || !EntryJob(job) ||
            !(c.OptionalEntryReceipts ??= new(StringComparer.Ordinal)).TryAdd(job,receipt) ||
            !ValidEntry(c,job,out _)) throw Error("hw-entry-settlement");
    }

    private static bool EntryPaid(Career c,int id) => c.ClientQuests is { } log && log.Completed.Contains(id) &&
        !log.Active.ContainsKey(id) && c.RewardedQuestIds.Contains(id) && !c.PendingRewardChoices.Contains(id);

    private bool ValidEntry(Career c,string job,out int level)
    {
        level=0;
        if (!EntryEnabled || !OriginalSoulCrystals || !OriginalKitRuns || QuestLockInterim || !mirrorRules ||
            IsCompanion(c) || !EntryJob(job) || EntryReviewed is null ||
            OptionalJobCatalog.Source(EntryReviewed,job) is not {StartingLevel:30,RequiredLevel:50} src ||
            src.Selection!=job || !ReferenceEquals(catalog.Job(job),EntryReviewed.Job(job)) ||
            c.OptionalEntryReceipts?.GetValueOrDefault(job) is not { } stamp ||
            stamp.Quest!=src.QuestId || stamp.Stone!=src.SoulCrystalItemId ||
            stamp.Binding!=EntryBinding(c,job,stamp.Quest,stamp.Weapon,stamp.Stone) ||
            !c.QualifiedJobs.Contains(job) || !c.UnlockedJobs.Contains(job) ||
            !c.UnlockFlags.Contains($"jobquest.{src.QuestId}") ||
            c.JobQuests.GetValueOrDefault(src.QuestId)?.Status!="completed" ||
            !EntryPaid(c,65964) || !EntryPaid(c,src.QuestId) ||
            catalog.JobQuestIndex.Single(i=>i.JobId==job).SourcePreviousQuestIds is not [var lead] ||
            !EntryPaid(c,lead) || c.Progress.GetValueOrDefault(job) is not {Level:>=30 and <=50} p ||
            EntryHasStats?.Invoke(job,src.ClassJobId,p.Level)!=true) return false;
        level=p.Level;
        return true;
    }

    private bool WearingEntry(Career c,ClientInventory inv,string job,int level)
    {
        const int eq=InvContainers.Equipped;
        if (c.OptionalEntryReceipts?.GetValueOrDefault(job) is not { } stamp ||
            inv.Get(eq,0) is not {Quantity:1,Condition:>0} weapon || weapon.ItemId!=stamp.Weapon ||
            inv.Get(eq,13) is not {Quantity:1,Hq:false} stone || stone.ItemId!=stamp.Stone ||
            inv.All().Count(s=>s.Stack.ItemId==stone.ItemId)!=1) return false;
        var rows=ItemRules().Items;
        return inv.All().Where(x=>x.Container==eq).All(s=>
            rows.Find(s.Stack.ItemId) is { } row && row.Slots.Contains(s.Slot) &&
            s.Stack.Quantity==1 && (!s.Stack.Hq || row.CanHq) && row.LevelEquip<=level &&
            rows.UsableBy(row,job) && rows.CanWear(row,c.Appearance.RaceId,c.Appearance.Gender) &&
            (row.GrandCompany==0 || row.GrandCompany==QuestRules.InitialCompany(c.ClientQuests?.Completed)) &&
            row.Blocked.All(slot=>inv.Get(eq,slot)==null));
    }

    private void GuardEntryField(Career c,int cap)
    {
        var job=c.SelectedJobId;
        if (!EntryJob(job)) return;
        if (!ValidEntry(c,job,out var level) || c.ClientInventory is not { } inv ||
            !WearingEntry(c,inv,job,level) || cap<0 || cap is >0 and <30 ||
            cap>0 && EntryHasStats?.Invoke(job,catalog.Job(job).SourceClassJobId,Math.Min(cap,level))!=true)
            throw Error("hw-entry-field-locked");
    }

    // No direct class name or proof is accepted. The caller supplies a server-side state check.
    internal InventoryOutcome PreviewEntry(Operation op,InventoryRequest r,bool allowed) => store.Read(s=>
    {
        var c=Own(s,op);
        return ApplyEntry(c,r,allowed && (c.ActiveRunId==null || InFieldRun(s,c)),preview:true);
    });

    internal InventoryOutcome ChangeEntry(Operation op,InventoryRequest r,bool allowed) =>
        store.Mutate(op,new { kind="hw-entry", op.CharacterId, r, allowed },s=>
        {
            var c=Own(s,op);
            return ApplyEntry(c,r,allowed && c.ActiveRunId==null,preview:false);
        });

    private InventoryOutcome ApplyEntry(Career c,InventoryRequest r,bool allowed,bool preview)
    {
        const int eq=InvContainers.Equipped;
        var inv=c.ClientInventory ?? throw Error("inventory-not-loaded");
        var rules=ItemRules();
        InventoryOutcome No(string reason)=>Outcome(c,inv,rules,rules.Refuse(inv,reason,
            (r.SrcContainer,r.SrcSlot),(r.DstContainer,r.DstSlot)),[]);
        if (!allowed || !EntryEnabled || IsCompanion(c)) return No("hw-entry-blocked");
        if (MainHandSource(r) is not { } from || from.Container==eq || from.Slot<0 ||
            from.Slot>=InvContainers.Capacity(from.Container) || from.Item<=0 ||
            inv.Get(from.Container,from.Slot) is not {Quantity:1,Condition:>0} stack ||
            stack.ItemId!=from.Item%1_000_000 || rules.Items.Find(stack.ItemId) is not { } row ||
            !rules.CanHold(from.Container,row) || !row.Slots.SequenceEqual([0]) ||
            stack.Hq && !row.CanHq) return No("hw-entry-weapon");

        var current=c.SelectedJobId;
        var leaving=EntryJob(current);
        if (leaving ? !ValidEntry(c,current,out var oldLevel) || !WearingEntry(c,inv,current,oldLevel)
                    : inv.Get(eq,13)!=null || !c.UnlockedJobs.Contains(current) ||
                        catalog.Job(current).BaseJobId!=null || ArtisanCatalog.IsClass(current))
            return No("hw-entry-current");
        string target;
        int level;
        InventoryRequest? crystal=null;
        if (leaving && c.StartingJobId is { } origin && !EntryJob(origin) &&
            rules.Items.StartingWeapons.GetValueOrDefault(origin)==stack.ItemId &&
            c.UnlockedJobs.Contains(origin) && c.Progress.GetValueOrDefault(origin) is {Level:>0} home)
        {
            target=origin;
            level=home.Level;
        }
        else
        {
            if (c.OptionalEntryReceipts?.Where(p=>p.Value.Weapon==stack.ItemId).ToArray() is not [var pair] ||
                pair.Key==current || !ValidEntry(c,pair.Key,out level)) return No("hw-entry-proof");
            target=pair.Key;
            var id=pair.Value.Stone;
            if (inv.All().Where(s=>s.Stack.ItemId==id).ToArray() is not [var stone] ||
                stone.Stack is not {Quantity:1,Hq:false} || rules.Items.Find(id) is not { } stoneRow ||
                !rules.CanHold(stone.Container,stoneRow) || stone.Slot<0 || stone.Slot>=InvContainers.Capacity(stone.Container))
                return No("hw-entry-stone");
            crystal=new(leaving?"exchange":"move",stone.Container,stone.Slot,1,id,eq,13,
                leaving?1:0,inv.Get(eq,13)?.ItemId??0);
        }
        var ctx=new EquipContext(target,level,c.Appearance.RaceId,c.Appearance.Gender,QuestRules.InitialCompany(c.ClientQuests?.Completed));
        var next=inv.Clone();
        next.Gil=c.Gil;
        var result=rules.Apply(next,r,ctx);
        if (!result.Accepted || next.Get(eq,0)?.ItemId!=stack.ItemId) return No(result.Reason??"hw-entry-mainhand");
        var changes=result.Changed.ToDictionary(s=>(s.Container,s.Slot));
        bool Additional(InventoryRequest move)
        {
            var moved=rules.Apply(next,move,ctx);
            if (!moved.Accepted) return false;
            foreach (var s in moved.Changed) changes[(s.Container,s.Slot)]=s with { Primary=false };
            return true;
        }
        if (crystal!=null && !Additional(crystal)) return No("hw-entry-stone");
        foreach (var (_,slot,item) in next.All().Where(s=>s.Container==eq && s.Slot!=0).ToArray())
        {
            if (rules.Items.Find(item.ItemId) is not { } piece) return No("hw-entry-gear");
            if ((slot!=13 || crystal!=null) && piece.LevelEquip<=level && rules.Items.UsableBy(piece,target)) continue;
            var to=new[]{InvContainers.ArmouryForSlot(slot)}.Concat(InvContainers.Bags)
                .Where(place=>rules.CanHold(place,piece))
                .SelectMany(place=>Enumerable.Range(0,InvContainers.Capacity(place)).Select(i=>(place,i)))
                .FirstOrDefault(p=>next.Get(p.Item1,p.Item2)==null,(-1,-1));
            if (to.Item1<0 || !Additional(new("move",eq,slot,1,item.ItemId,to.Item1,to.Item2)))
                return No("no-room-for-displaced");
        }
        if (crystal!=null ? !WearingEntry(c,next,target,level) : next.Get(eq,13)!=null)
            return No("hw-entry-gear");
        result=result with { Changed=changes.Values.ToList(), ItemLevel=rules.ItemLevel(next) };
        if (preview) return new InventoryOutcome(result,EquippedModels(next,rules,c,target),target,level,c.Gil,Notes:[]);
        c.ClientInventory=next;
        SelectJobEquipment(c,target,verifiedEntry:true);
        return Outcome(c,next,rules,result,[]);
    }
}
