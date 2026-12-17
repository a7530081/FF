using System.Text.Json.Serialization;
namespace Reimagined.Runs;

/// <summary>Read-only facts, not a token or an entitlement to select a job.</summary>
public sealed record OptionalJobEntryStatus(string Job, int LeadQuest, int Quest, int RequiredLevel,
    int StartingLevel, bool ClassEligible, bool LevelEligible, bool MainScenarioPaid, bool LeadPaid,
    bool QuestPaid, bool RouteRegistered, bool HasWeapon, bool HasStone, bool Qualified,
    bool Equipped, string? BlockedBy);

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
    internal SkillCatalog? EntryReviewed { get; set; }
    // The host owns the verified estimates. Runs must not reference Server.
    internal Func<string,int,int,bool>? EntryHasStats { get; init; }
    internal static bool EntryJob(string job) => job is "MCH" or "DRK" or "AST";
    private static bool EntryEnabled => Environment.GetEnvironmentVariable(EntryFlag) == "1"
        && Environment.GetEnvironmentVariable("OF_HW_QUALIFICATION") == "1";

    // These guards must still run if a configured service loses a flag mid-session.
    // Legacy simulations with only an isolated kit catalogue do not enter this path.
    private bool GuardedEntryJob(string id) => EntryJob(id) &&
        (EntryReviewed is not null || catalog.JobQuestIndex.Any(row => row.JobId == id) &&
            catalog.Jobs.Any(job => job.Id == id));

    // No implementation in the shipping assembly. The two synthetic suites can
    // inject a failure inside the transaction without patching production files.
    partial void InspectEntryPayment(Career actor, List<QuestRewardItemDef> granted,
        Dictionary<(int,int),SlotChange> changed, bool committed);

    /// <summary>Only the caller's actual character and reviewed jobs. No inventory
    /// seeding, journal construction, virtual equipment or mutation on inspection.</summary>
    public OptionalJobEntryStatus[] ReadOptionalJobEntries(string owner, string character, SkillCatalog? reviewed)
    {
        if (reviewed is null || !reviewed.Jobs.Any(j=>EntryJob(j.Id))) return [];
        return store.Read(state =>
        {
            var c=Own(state,owner,character);
            var current=c.SelectedJobId;
            var active=catalog.Jobs.FirstOrDefault(j=>j.Id==current);
            var combat=!IsCompanion(c) && active!=null && !active.IsArtisan && c.UnlockedJobs.Contains(current) &&
                QuestCatalog.ClassJobIds.TryGetValue(current,out var id) && id>0 && id==active.SourceClassJobId;
            var inv=c.ClientInventory;
            var worn=inv?.Get(InvContainers.Equipped,13);
            if (combat)
                combat=PromotionForJob(current) is { } parent
                    ? c.QualifiedJobs.Contains(current) && EntryPaid(c,parent.QuestId) &&
                        SoulRequirements(c,parent) && worn?.ItemId==parent.SoulCrystalItemId
                    : worn==null;
            var level=combat ? c.Progress.GetValueOrDefault(catalog.ProgressionTrack(current))?.Level ?? 0 : 0;
            var result=new List<OptionalJobEntryStatus>();
            foreach (var job in reviewed.Jobs.Where(j=>EntryJob(j.Id)).OrderBy(j=>j.Id,StringComparer.Ordinal))
            {
                if (OptionalJobCatalog.Source(reviewed,job.Id) is not {RequiredLevel:50,StartingLevel:30} source ||
                    source.Selection!=job.Id || source.ClassJobId!=job.SourceClassJobId ||
                    catalog.JobQuestIndex.Where(i=>i.JobId==job.Id).ToArray() is not [{SourcePreviousQuestIds:[var lead]} index] ||
                    index.QuestId!=source.QuestId || index.SoulCrystalItemId!=source.SoulCrystalItemId ||
                    index.ClassJobId!=source.ClassJobId || index.RequiredLevel!=source.RequiredLevel ||
                    index.StartingLevel!=source.StartingLevel ||
                    catalog.QuestRewards.Where(r=>r.QuestId==source.QuestId).ToArray() is not [{Fixed.Count:4} rewards] ||
                    catalog.NativeItems.Where(n=>n.Id==rewards.Fixed[1].ItemKey).ToArray() is not [{Slot:"weapon"} weapon])
                    continue;
                var main=EntryPaid(c,65964);
                var leadPaid=EntryPaid(c,lead);
                var paid=EntryPaid(c,source.QuestId);
                var registered=questRules?.Catalog.Find(lead)!=null && questRules.Catalog.Find(source.QuestId)!=null;
                var weaponReady=inv?.All().Any(s=>s.Stack.ItemId==weapon.SourceItemId &&
                    s.Stack is {Quantity:1,Condition:>0})==true;
                var stoneReady=inv?.All().Where(s=>s.Stack.ItemId==source.SoulCrystalItemId).ToArray()
                    is [{Stack:{Quantity:1,Hq:false}}];
                var qualified=ValidEntry(c,job.Id,out var ownLevel);
                var equipped=qualified && current==job.Id && inv!=null && WearingEntry(c,inv,job.Id,ownLevel);
                string? blocked=qualified ? (!weaponReady ? "weapon" : !stoneReady ? "stone" : null) :
                    !main ? "main-scenario" : !combat ? "combat-class" : level<source.RequiredLevel ? "level" :
                    !registered ? "route-unregistered" : !leadPaid ? "lead-quest" : !paid ? "qualification-quest" :
                    "entry-unverified";
                result.Add(new(job.Id,lead,source.QuestId,source.RequiredLevel,source.StartingLevel,combat,
                    level>=source.RequiredLevel,main,leadPaid,paid,registered,weaponReady,stoneReady,qualified,equipped,blocked));
            }
            return result.ToArray();
        });
    }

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
        // A qualification-only fixture has no projected jobs. A projected service
        // must never commit payment if it cannot also record its own receipt.
        if (!catalog.Jobs.Any(j=>j.Id==paid.Quest.TargetJobId)) return;
        if (!EntryEnabled) throw Error("hw-entry-blocked");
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

    private bool ValidEntry(Career c,string job,out int level,bool returningHome=false)
    {
        level=0;
        if (!returningHome && (!EntryEnabled || !OriginalSoulCrystals || !OriginalKitRuns || QuestLockInterim) ||
            !mirrorRules ||
            IsCompanion(c) || !EntryJob(job) || EntryReviewed is null ||
            OptionalJobCatalog.Source(EntryReviewed,job) is not {StartingLevel:30,RequiredLevel:50} src ||
            src.Selection!=job || catalog.Jobs.FirstOrDefault(j=>j.Id==job) is not { } current ||
            !ReferenceEquals(current,EntryReviewed.Jobs.FirstOrDefault(j=>j.Id==job)) ||
            c.OptionalEntryReceipts?.GetValueOrDefault(job) is not { } stamp ||
            stamp.Quest!=src.QuestId || stamp.Stone!=src.SoulCrystalItemId ||
            stamp.Binding!=EntryBinding(c,job,stamp.Quest,stamp.Weapon,stamp.Stone) ||
            !c.QualifiedJobs.Contains(job) || !c.UnlockedJobs.Contains(job) ||
            !c.UnlockFlags.Contains($"jobquest.{src.QuestId}") ||
            c.JobQuests.GetValueOrDefault(src.QuestId)?.Status!="completed" ||
            !EntryPaid(c,65964) || !EntryPaid(c,src.QuestId) ||
            catalog.JobQuestIndex.Where(i=>i.JobId==job).ToArray() is not [{SourcePreviousQuestIds:[var lead]} index] ||
            index.QuestId!=src.QuestId || index.SoulCrystalItemId!=src.SoulCrystalItemId ||
            !EntryPaid(c,lead) || c.Progress.GetValueOrDefault(job) is not {Level:>=30 and <=100} p ||
            !returningHome && (p.Level>50 || EntryHasStats?.Invoke(job,src.ClassJobId,p.Level)!=true)) return false;
        level=p.Level;
        return true;
    }

    private bool WearingEntry(Career c,ClientInventory inv,string job,int level,bool returningHome=false)
    {
        const int eq=InvContainers.Equipped;
        if (c.OptionalEntryReceipts?.GetValueOrDefault(job) is not { } stamp ||
            inv.Get(eq,0) is not {Quantity:1} weapon || weapon.ItemId!=stamp.Weapon ||
            !returningHome && weapon.Condition<=0 ||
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
        var current=c.SelectedJobId;
        var leaving=EntryJob(current);
        if (!allowed || !leaving && !EntryEnabled || IsCompanion(c)) return No("hw-entry-blocked");
        if (MainHandSource(r) is not { } from || from.Container==eq || from.Slot<0 ||
            from.Slot>=InvContainers.Capacity(from.Container) || from.Item<=0 ||
            inv.Get(from.Container,from.Slot) is not {Quantity:1,Condition:>0} stack ||
            stack.ItemId!=from.Item%1_000_000 || rules.Items.Find(stack.ItemId) is not { } row ||
            !rules.CanHold(from.Container,row) || !row.Slots.SequenceEqual([0]) ||
            stack.Hq && !row.CanHq) return No("hw-entry-weapon");

        string target;
        int level;
        InventoryRequest? crystal=null;
        if (leaving && c.StartingJobId is { } origin && !EntryJob(origin) &&
            rules.Items.StartingWeapons.GetValueOrDefault(origin)==stack.ItemId &&
            c.UnlockedJobs.Contains(origin) && c.Progress.GetValueOrDefault(origin) is {Level:>0} home)
        {
            // Never strand a paid character after a trial is disabled or a level
            // goes beyond the calibrated range. This exception can only leave.
            if (!ValidEntry(c,current,out var paidLevel,returningHome:true) ||
                !WearingEntry(c,inv,current,paidLevel,returningHome:true))
                return No("hw-entry-current");
            target=origin;
            level=home.Level;
        }
        else
        {
            if (leaving ? !ValidEntry(c,current,out var oldLevel) || !WearingEntry(c,inv,current,oldLevel)
                        : inv.Get(eq,13)!=null || !c.UnlockedJobs.Contains(current) ||
                            catalog.Job(current).BaseJobId!=null || ArtisanCatalog.IsClass(current))
                return No("hw-entry-current");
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
