namespace Reimagined.Runs;

public sealed record ItemGrant(string ItemKey,int Quantity);
public sealed record QuestReward(int QuestId,int Gil,IReadOnlyList<ItemGrant> Fixed,IReadOnlyList<ItemGrant> Options);
public sealed record NativeItem(string Id,int SourceItemId,string Name,string? Slot,int RequiredLevel,
    int ItemLevel,int IconId,IReadOnlyList<string> AllowedJobs,int BonusHealth,int WeaponPower,
    bool Collectible,string ModelMain,string ModelSub,int Stain,bool Hq,IReadOnlyList<string> OccupiedSlots,
    int Defense=0,int PhysicalDefense=0,int MagicalDefense=0)
{
    public EquipmentDefinition AsEquipment() => new(Id,Name,Slot ?? throw new InvalidDataException("Inventory-only item."),
        RequiredLevel,BonusHealth,AllowedJobs,WeaponPower,Collectible,OccupiedSlots,SourceItemId,Defense,PhysicalDefense,MagicalDefense);
}

public sealed partial class RunService
{
    public int[] MissingQuestRewards(Career career) => career.MainScenario.CompletedQuestIds
        .Concat(career.JobQuests.Where(entry=>entry.Value.Status=="completed").Select(entry=>entry.Key))
        .Where(id=>!career.RewardedQuestIds.Contains(id) && catalog.QuestRewards.Any(reward=>reward.QuestId==id))
        .Distinct().Order().ToArray();

    public CharacterView RestoreQuestRewards(Operation op) => store.Mutate(op,
        new {kind="restore-completed-quest-rewards",op.CharacterId},state=>
        {
            var career=Own(state,op);
            foreach (var id in MissingQuestRewards(career)) GrantQuestReward(career,id);
            return View(state,career);
        });

    private void GrantQuestReward(Career career,int questId)
    {
        var reward = catalog.QuestRewards.FirstOrDefault(r => r.QuestId == questId);
        if (reward == null || !career.RewardedQuestIds.Add(questId)) return;
        career.Gil = checked(career.Gil + reward.Gil);
        foreach (var grant in reward.Fixed) ReceiveItem(career,grant);
        if (reward.Options.Count > 0) career.PendingRewardChoices.Add(questId);
    }

    private void ReceiveItem(Career career,ItemGrant grant)
    {
        var item = catalog.NativeItems.Single(i => i.Id == grant.ItemKey);
        career.Inventory[item.Id] = checked(career.Inventory.GetValueOrDefault(item.Id) + grant.Quantity);
        if (item.Slot != null) career.OwnedEquipment.Add(item.Id);
        if (item.Collectible) career.Wardrobe.Add(item.Id);
    }

    public CharacterView ClaimQuestOption(Operation op,int questId,string itemId) => store.Mutate(op,
        new {kind="quest-reward-choose",op.CharacterId,questId,itemId},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            if (!career.PendingRewardChoices.Contains(questId)) throw Error("quest-reward-unavailable");
            var option=catalog.QuestRewards.Single(x=>x.QuestId==questId).Options.FirstOrDefault(x=>x.ItemKey==itemId)
                ?? throw Error("invalid-quest-reward");
            ReceiveItem(career,option);
            career.PendingRewardChoices.Remove(questId);
            return View(state,career);
        });

    public CharacterView ApplyAppearance(Operation op,string slot,string? itemId) => store.Mutate(op,
        new {kind="wardrobe",op.CharacterId,slot,itemId},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            if (itemId == null) career.WornAppearances.Remove(slot);
            else
            {
                var item=catalog.NativeItems.FirstOrDefault(i=>i.Id==itemId);
                if (item==null || item.Slot!=slot || !career.Wardrobe.Contains(item.Id) || !item.AllowedJobs.Contains(career.SelectedJobId))
                    throw Error("appearance-unavailable");
                if (Level(career,career.SelectedJobId)<item.RequiredLevel) throw Error("equipment-level-required");
                career.WornAppearances[slot]=item.Id;
            }
            return View(state,career);
        });

    private void SelectJobEquipment(Career career,string current,bool verifiedEntry=false)
    {
        if (!verifiedEntry && (GuardedEntryJob(career.SelectedJobId) || GuardedEntryJob(current)))
            throw Error("hw-entry-mainhand-only");
        if (career.Equipment.TryGetValue("weapon",out var previous) && career.OwnedEquipment.Contains(previous))
            career.PreferredWeapons[catalog.ProgressionTrack(career.SelectedJobId)]=previous;
        career.SelectedJobId=current;
        var level=Level(career,current);
        foreach (var slot in career.Equipment.Keys.ToArray())
        {
            var known=catalog.NativeItems.FirstOrDefault(i=>i.Id==career.Equipment[slot]);
            if (known!=null && (known.RequiredLevel>level || slot!="weapon" && !known.AllowedJobs.Contains(current)))
                career.Equipment.Remove(slot);
        }
        foreach (var slot in career.WornAppearances.Keys.ToArray())
            if (!catalog.NativeItems.Any(i=>i.Id==career.WornAppearances[slot] && i.RequiredLevel<=level && i.AllowedJobs.Contains(current)))
                career.WornAppearances.Remove(slot);
        var track=catalog.ProgressionTrack(current);
        var starter=catalog.Job(track).StarterEquipmentId;
        var equipped=career.Equipment.GetValueOrDefault("weapon");
        var wanted=career.PreferredWeapons.GetValueOrDefault(track);
        var knownWeapon=catalog.NativeItems.FirstOrDefault(i=>i.Id==wanted);
        if (wanted!=null && career.OwnedEquipment.Contains(wanted) && (knownWeapon==null || knownWeapon.Slot=="weapon" && knownWeapon.RequiredLevel<=level))
            career.Equipment["weapon"]=wanted;
        else if (starter!=null && career.OwnedEquipment.Contains(starter) && (equipped==null ||
            catalog.Jobs.Any(j=>j.Id!=track && j.StarterEquipmentId==equipped) ||
            catalog.NativeItems.Any(i=>i.Id==equipped && !i.AllowedJobs.Contains(current))))
            career.Equipment["weapon"]=starter;
        var weapon=catalog.NativeItems.FirstOrDefault(i=>i.Id==career.Equipment.GetValueOrDefault("weapon"));
        if (weapon!=null)
            foreach (var slot in weapon.OccupiedSlots) career.Equipment.Remove(slot);
        var advanced=catalog.JobQuestIndex.FirstOrDefault(j=>j.JobId==current);
        if (advanced!=null)
        {
            var crystal="soul."+advanced.SoulCrystalItemId;
            career.OwnedEquipment.Add(crystal);
            career.Equipment["soul"]=crystal;
        }
        else career.Equipment.Remove("soul");
    }
}
