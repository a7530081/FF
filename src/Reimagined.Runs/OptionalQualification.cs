namespace Reimagined.Runs;

/// <summary>
/// Private hooks for a reviewed, server-owned qualification transaction. No catalogue
/// registration, public command, client proof input or grant path is created here.
/// </summary>
public sealed partial class RunService
{
    // The two boundary scenes identify an acceptance, not the intervening objectives.
    // A future host must verify the route AND produce the final receipt for that acceptance.
    private sealed record QualificationRoute(string Job, int ClassId, int Lead, int Issuer, int From, int StartSite,
        int Receiver, int To, int EndSite, int Scene, int Soul, int Weapon, int Body, int Legs, byte Dye = 0);

    private sealed record OptionalQualification(Career Actor, JobQuestDefinition Quest, string OriginalJob,
        ClientInventory Before, long Gil, long Experience, NativeItem[] Rewards);

    // Call inside QuestCompleteCore, after CompleteBlock and before any payment or XP.
    // Unrelated quests never consult this feature flag, kit catalogue or receipt provider.
    private OptionalQualification? PrepareOptionalQualification(Operation op, Career c, QuestDef q, int npc, int choice,
        SkillCatalog? reviewed)
    {
        QualificationRoute? route = q.Id switch
        {
            67232 => new("MCH",31,67645,1014577,418,5840378,1014736,180,5919714,21,8574,10462,3100,3367),
            67589 => new("DRK",32,67646,1014873,419,5922554,1014875,418,5922556,5,8839,10400,3102,3370,6),
            67548 => new("AST",33,67659,1012222,419,5841369,1014925,153,5924268,21,8840,10524,3090,3355),
            _ => null
        };
        if (route is null) return null;
        if (Environment.GetEnvironmentVariable("OF_HW_QUALIFICATION") != "1" || !OriginalSoulCrystals ||
            reviewed is null || stationRead is null) throw Error("hw-qualification-disabled");
        if (op.OwnerId != c.OwnerId || op.CharacterId != c.CharacterId || c.ClientQuests is not { } log ||
            !ReferenceEquals(QRules().Catalog.Find(q.Id), q) || npc != route.Receiver || choice != -1 ||
            q.Level != 50 || q.StartClassJobId != 0 || q.CategoryName != "戰鬥精英和魔法導師（除設限特職）" ||
            q.ClassJobUnlock != route.ClassId || q.PreviousJoin != "all" || !q.Previous.SequenceEqual([route.Lead]) ||
            q.IssuerNpc != route.Issuer || q.IssuerTerritory != route.From || q.ReceiverNpc != route.Receiver ||
            q.ReceiverTerritory != route.To || q.Step(255) is not {Type:"report",TargetNpcs:[var recipient]} ||
            recipient != npc || !log.Active.TryGetValue(q.Id, out var p) || p.Seq != 255)
            throw Error("hw-qualification-report");
        if (log.Completed.Contains(q.Id) || c.RewardedQuestIds.Contains(q.Id) || c.PendingRewardChoices.Contains(q.Id) ||
            c.JobQuests.ContainsKey(q.Id) || c.UnlockFlags.Contains($"jobquest.{q.Id}") ||
            c.QualifiedJobs.Contains(route.Job) || c.UnlockedJobs.Contains(route.Job) || c.Progress.ContainsKey(route.Job))
            throw Error("hw-qualification-existing");
        bool Paid(int id) => log.Completed.Contains(id) && c.RewardedQuestIds.Contains(id) && !log.Active.ContainsKey(id);
        if (!Paid(65964) || !Paid(route.Lead)) throw Error("hw-qualification-prerequisite");

        var current = c.SelectedJobId;
        if (!c.UnlockedJobs.Contains(current) || !QuestRules.ClassAllows(q, current, OriginalClassJobId(c)) ||
            !QuestCatalog.ClassJobIds.TryGetValue(current, out var id) || id <= 0 || p.AcceptJob != id ||
            !catalog.Jobs.Any(j => j.Id == current && j.SourceClassJobId == id) || Level(c,current) < 50)
            throw Error("hw-qualification-class");
        var level = Level(c,current);
        if (QRules().Catalog.QuestExp is not { } xp || Environment.GetEnvironmentVariable("OF_QUEST_EXP_V0") == "1" ||
            level > xp.ExpToNext.Length || xp.ExpToNext[level-1] <= 0 ||
            xp.ScaledQuestXp.Length < 50 || xp.QuestExpModifier.Length < 50 || xp.Original(200,50) != 23400)
            throw Error("hw-qualification-exp");
        if (c.ClientInventory is not { } before || before.Count(route.Soul) != 0)
            throw Error("hw-qualification-inventory");
        var stone = before.Get(InvContainers.Equipped, 13);
        if (PromotionForJob(current) is { } parent
            ? !c.QualifiedJobs.Contains(current) || !Paid(parent.QuestId) || !SoulRequirements(c,parent) ||
                stone?.ItemId != parent.SoulCrystalItemId
            : stone != null) throw Error("hw-qualification-current-soul");

        var source = OptionalJobCatalog.Source(reviewed,route.Job);
        if (source != new OptionalJobSource(route.ClassId,q.Id,50,30,route.Soul) { Selection = route.Job } ||
            reviewed.Jobs.Where(j => j.Id == route.Job).ToArray() is not [{BaseJobId:null, PromotionLevel:30} job] ||
            job.SourceClassJobId != route.ClassId || reviewed.ProgressionTrack(route.Job) != route.Job ||
            !job.RequiredUnlocks.SequenceEqual([$"jobquest.{q.Id}"]) ||
            catalog.JobQuestIndex.Where(j => j.QuestId == q.Id || j.JobId == route.Job || j.ClassJobId == route.ClassId)
                .ToArray() is not [{RequiredLevel:50, StartingLevel:30} index] ||
            index.QuestId != q.Id || index.JobId != route.Job || index.ClassJobId != route.ClassId ||
            index.ClassJobParent != route.ClassId || index.SoulCrystalItemId != route.Soul ||
            !index.SourcePreviousQuestIds.SequenceEqual([route.Lead]) ||
            catalog.JobQuests.Where(j => j.QuestId == q.Id).ToArray() is not
                [{Kind:"promotion", QualificationOnly:true, AnyCombatClass:true, RequiredLevel:50, BaseJobId:""} promotion] ||
            promotion.TargetJobId != route.Job || promotion.RequiredClassQuestId != route.Lead ||
            !promotion.SourcePreviousQuestIds.SequenceEqual([route.Lead]) || promotion.SoulCrystalItemId != route.Soul ||
            (promotion.Issuer.Id,promotion.Issuer.TerritoryId,promotion.Issuer.LevelRow) != (route.Issuer,route.From,route.StartSite) ||
            (promotion.Receiver.Id,promotion.Receiver.TerritoryId,promotion.Receiver.LevelRow) != (route.Receiver,route.To,route.EndSite))
            throw Error("hw-qualification-source");

        if (p.Station is not {History:[var offer, var accepted]} journal ||
            string.IsNullOrWhiteSpace(journal.Acceptance) || journal.Acceptance == op.Id ||
            offer.Context is not {Owner:>0, Attempt:>0, Sequence:0} start || start.Quest != q.Id || start.Zone != route.From ||
            offer != new StationObjectives.Proof(start,1,true,StationObjectives.ActionKind.SceneFinished,0,route.Issuer,route.StartSite) ||
            accepted != offer with { Ordinal=2, Slot=1 } ||
            stationRead(op,q.Id) != new StationReceipt(c.OwnerId,c.CharacterId,journal.Acceptance,
                new(start with {Sequence=255, Zone=route.To},3,true,StationObjectives.ActionKind.SceneFinished,
                    route.Scene,npc,route.EndSite)))
            throw Error("hw-qualification-receipt");

        if (catalog.QuestRewards.Where(r => r.QuestId == q.Id).ToArray() is not
                [{Gil:0, Fixed.Count:4, Options.Count:0} rewards] ||
            q.Rewards is not {Gil:0, ExpFactor:200, Items.Count:4, OptionalItems.Count:0})
            throw Error("hw-qualification-reward");
        var native = new NativeItem[4];
        (int Item, string Slot, int Index)[] expected =
            [(route.Soul,"soul",13),(route.Weapon,"weapon",0),(route.Body,"body",3),(route.Legs,"legs",6)];
        for (int i = 0; i < expected.Length; ++i)
        {
            var (item,slot,equipIndex) = expected[i];
            var dye = i > 1 ? route.Dye : 0;
            var key = (i == 0 ? "soul." : "item.") + item + (dye > 0 ? $".d{dye}" : "");
            if (rewards.Fixed[i] != new ItemGrant(key,1) || q.Rewards.Items[i] != new QuestRewardItemDef(item,1) ||
                catalog.NativeItems.Where(n => n.Id == key).ToArray() is not [var row] ||
                row.SourceItemId != item || row.Slot != slot || row.Stain != dye || row.Hq ||
                !row.AllowedJobs.Contains(route.Job) || i < 2 && row.AllowedJobs.Count != 1 ||
                items?.Find(item) is not { } tc || !tc.Slots.SequenceEqual([equipIndex]) ||
                tc.Name != row.Name || tc.LevelEquip != row.RequiredLevel || tc.ItemLevel != row.ItemLevel || tc.LevelEquip > 30 ||
                !items.UsableBy(tc,route.Job) || i == 1 && (!tc.TwoHanded || row.WeaponPower <= 0))
                throw Error("hw-qualification-item");
            native[i] = row;
        }
        return new(c,promotion,current,before,c.Gil,xp.Career(200,50,level,CareerExperienceToNext(level)),native);
    }

    // Replace the generic RecordOriginalJobQuest for these three only. Call after the
    // live log and paid marker have been staged, before publishing any result. Any error
    // MUST leave store.Mutate as an exception so inventory, XP and the log roll back too.
    private void CommitOptionalQualification(OptionalQualification pending, Career c, long exp,
        IReadOnlyList<QuestRewardItemDef> granted, Dictionary<(int,int), SlotChange> changes)
    {
        var quest = pending.Quest;
        var id = quest.QuestId;
        if (!ReferenceEquals(pending.Actor,c) || pending.OriginalJob != c.SelectedJobId || exp != pending.Experience ||
            c.ClientQuests is not { } log || !log.Completed.Contains(id) || log.Active.ContainsKey(id) ||
            !c.RewardedQuestIds.Contains(id) || c.JobQuests.ContainsKey(id) || c.UnlockFlags.Contains($"jobquest.{id}") ||
            c.QualifiedJobs.Contains(quest.TargetJobId) || c.UnlockedJobs.Contains(quest.TargetJobId) ||
            c.Progress.ContainsKey(quest.TargetJobId) || c.Gil != pending.Gil ||
            c.ClientInventory is not { } inv || inv.Gil != pending.Gil || ReferenceEquals(inv,pending.Before) ||
            changes.Count != 4 || granted.Count != 4 || inv.All().Count() != pending.Before.All().Count()+4 ||
            pending.Before.All().Any(s => inv.Get(s.Container,s.Slot) is not { } found || !s.Stack.Same(found)))
            throw Error("hw-qualification-settlement");

        var rules = ItemRules();
        for (int i = 0; i < pending.Rewards.Length; ++i)
        {
            var native = pending.Rewards[i];
            var item = native.SourceItemId;
            if (granted[i] != new QuestRewardItemDef(item,1) ||
                changes.Values.Where(s => s.ItemId == item).ToArray() is not
                    [{Quantity:1, Hq:false, Condition:30000, Look:null, Primary:true} add] ||
                !ReferenceEquals(changes.GetValueOrDefault((add.Container,add.Slot)),add) ||
                add.Slot < 0 || add.Slot >= InvContainers.Capacity(add.Container) ||
                rules.Items.Find(item) is not { } tc || !rules.CanHold(add.Container,tc) ||
                pending.Before.Get(add.Container,add.Slot) != null ||
                inv.Get(add.Container,add.Slot) is not {Quantity:1, Hq:false, Condition:30000, Look:null} actual ||
                actual.ItemId != item)
                throw Error("hw-qualification-item-delta");
            if (native.Stain == 0) continue;
            actual.Look = new ItemLook(0,checked((byte)native.Stain),0);
            changes[(add.Container,add.Slot)] = add with { Look = actual.Look };
        }

        RecordOriginalJobQuest(c,id,quest);
        c.Progress.Add(quest.TargetJobId,new JobProgress { Level=30 });
    }
}
