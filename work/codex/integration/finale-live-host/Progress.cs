using System.Text.Json;
using Reimagined.OriginalFront;
using Reimagined.Runs;

internal static partial class Finale
{
    static string Equipped()
    {
        var inventory=runs.GetInventorySnapshot(Op());
        Must(inventory.Job=="THM" && inventory.Level>=50 && inventory.ItemLevel==115, "fixture kit");
        return JsonSerializer.Serialize(inventory.Slots.Where(x=>x.Container==InvContainers.Equipped && x.Quantity>0)
            .OrderBy(x=>x.Slot).Select(x=>new {x.Slot,x.ItemId}));
    }
    static void Outfit()
    {
        // Same synthetic setup as DutyAvailability's adjusted THM probe. No shop or quest claims.
        int[] slots=[0,2,3,4,6,7,8,9,10,11,12];
        int[] kit=[10640,10922,10929,10936,10950,10957,11072,11060,11066,11078,11078];
        var initial=runs.GetInventorySnapshot(Op());
        Must(initial.Job=="THM" && initial.Level==50, "initial level or class");
        foreach (var (slot,id) in slots.Zip(kit))
        {
            Must(runs.GrantItem(Op(),id,1).Result.Accepted,$"fixture item {id}");
            var bag=runs.GetInventorySnapshot(Op()).Slots;
            var piece=bag.Single(x=>x.ItemId==id && x.Quantity==1 && x.Container!=InvContainers.Equipped &&
                InvContainers.Movable(x.Container));
            var old=bag.SingleOrDefault(x=>x.Container==InvContainers.Equipped && x.Slot==slot && x.Quantity>0);
            var request=new InventoryRequest(old==null?"move":"exchange",piece.Container,piece.Slot,
                SrcItem:id,DstContainer:InvContainers.Equipped,DstSlot:slot,DstItem:old?.ItemId??0);
            Must(runs.InventoryOperate(Op(),request).Result.Accepted,$"equip {id}");
        }
        gear=Equipped();
        Must(initial.Gil==Read().Gil, "starting gil");
    }
    static string Snapshot(Career c) => JsonSerializer.Serialize(new {c.CharacterId,c.TownLocation,c.Gil,
        c.Progress,c.RewardedQuestIds,c.ClientQuests,c.ClientInventory,c.QuestItems,c.ClientMail});
    static void Checkpoint(string label,int q,int expected)
    {
        var current=Read();
        Must(actor==host.CharacterId && current.CharacterId==actor && !host.InDuty && !host.InDutyWorld &&
             duty.Active==null && !fields.InQuestBattle(actor) && Equipped()==gear && Step(q)==expected,
             $"unexpected live state at {label}");
        if (expected<0) Must(current.ClientQuests!.Completed.Contains(q) && current.RewardedQuestIds.Contains(q),
             "not awarded "+label);
        runs.Flush();
        var snapshot=Path.Combine(State,$"verify-{label}.json");
        File.Copy(Path.Combine(State,"careers.json"),snapshot);
        using var check=new RunService(runs.Catalog,snapshot);
        var copy=check.GetCharacter(Bridge.Owner,actor).Career;
        Must(Snapshot(copy)==Snapshot(current), "disk snapshot "+label);
        Proof.Add(new {checkpoint=label,quest=q,seq=expected<0 ? (int?)null : expected,zone=Zone,
            rewards=current.RewardedQuestIds.ToArray(),reopened=true});
        Status.WriteLine($"PASS {label} / {Zone} / {q} / {expected} / persisted");
    }
    static long Earned(Career c)
    {
        var progress=c.Progress[runs.Catalog.ProgressionTrack(c.SelectedJobId)];
        return progress.Experience + Enumerable.Range(1,progress.Level-1).Sum(RunService.CareerExperienceToNext);
    }
    static void Report(int q,int npc,int scene)
    {
        Stand(npc);
        var definition=quests.Find(q)!;
        Must(Step(q)==255 && !Read().RewardedQuestIds.Contains(q) && definition.ReceiverNpc==npc, "turn-in point "+q);
        var choice=definition.Rewards.OptionalItems.Count>0 ? 0 : -1;
        var before=Read();
        Denied(Quest("complete",q,255,npc,scene,choice,placement:1),Snapshot(before),"wrong recipient placement "+q);
        if (choice>=0)
            Must(!Ok(Quest("complete",q,255,npc,scene)) && Snapshot(Read())==Snapshot(before),"missing reward choice "+q);
        var level=runs.PermanentLevel(before,before.SelectedJobId);
        var exp=quests.QuestExp!.Career(definition.Rewards.ExpFactor,definition.Level,level,RunService.CareerExperienceToNext(level));
        var reply=Quest("complete",q,255,npc,scene,choice);
        var after=Read();
        Must(Ok(reply) && Step(q)<0 && after.ClientQuests!.Completed.Contains(q) && after.RewardedQuestIds.Contains(q) &&
             after.Gil==before.Gil+definition.Rewards.Gil && (long?)reply["reward"]?["gil"]==definition.Rewards.Gil,
             $"finish {q}: {reply["reason"]}");
        var awards=definition.Rewards.Items.Concat(choice<0?[]:[definition.Rewards.OptionalItems[choice]]).ToArray();
        var receipt=reply["reward"]!;
        Must((long?)receipt["exp"]==exp && Earned(after)-Earned(before)==exp && (long?)receipt["loot"]?["gil"]==after.Gil &&
             receipt["items"]!.AsArray().Select(x=>((int)x!["item"]!,(int)x!["qty"]!))
                 .SequenceEqual(awards.Select(x=>(x.ItemId,x.Count))), "incorrect reward receipt "+q);
        foreach (var item in definition.Rewards.OptionalItems.Where(x=>!awards.Any(i=>i.ItemId==x.ItemId)))
            Must((after.ClientInventory?.Count(item.ItemId)??0)==(before.ClientInventory?.Count(item.ItemId)??0),
                 "unselected reward received "+q);
        foreach (var group in awards.GroupBy(i=>i.ItemId))
            Must((after.ClientInventory?.Count(group.Key)??0)==(before.ClientInventory?.Count(group.Key)??0)+group.Sum(i=>i.Count),
                 "reward quantity "+q);
        Must(!Ok(Quest("complete",q,255,npc,scene,choice)) && Snapshot(after)==Snapshot(Read()), "duplicate reward "+q);
        Proof.Add(new {payment=q,choice,exp,gil=after.Gil-before.Gil,items=awards.Select(a=>new {a.ItemId,a.Count}).ToArray()});
        Checkpoint($"paid-{q}",q,-1);
    }
}
