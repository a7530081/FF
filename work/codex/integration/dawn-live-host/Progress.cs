using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Server;
using Reimagined.OriginalFront;
using Reimagined.Runs;

public static partial class DawnProbe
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
             !fields.InQuestBattle(actor) && Equipped()==gear && Step(q)==expected,
             $"unexpected live state at {label}");
        if (expected<0) Must(current.ClientQuests!.Completed.Contains(q) && current.RewardedQuestIds.Contains(q),
             "not awarded "+label);
        runs.Flush();
        var snapshot=Path.Combine(State,$"dawn-verify-{label}.json");
        File.Copy(Path.Combine(State,"careers.json"),snapshot);
        using var check=new RunService(runs.Catalog,snapshot);
        var copy=check.GetCharacter(Bridge.Owner,actor).Career;
        Must(Snapshot(copy)==Snapshot(current), "disk snapshot "+label);
        Proof.Add(new {checkpoint=label,quest=q,seq=expected<0 ? (int?)null : expected,zone=Zone,
            rewards=current.RewardedQuestIds.ToArray(),reopened=true});
        Status.WriteLine($"PASS {label} / {Zone} / {q} / {expected} / persisted");
    }
    // Boot a second host on a copy of this run's own checkpoint. No live save
    // path or pre-existing player state can be passed to this function.
    static void Reboot(string checkpoint,int quest,int sequence)
    {
        var folder=Path.Combine(Output,"of-selftest-"+Guid.NewGuid().ToString("N"));
        Must(!Directory.Exists(folder),"collision rebuilding marker");
        Directory.CreateDirectory(folder);
        var source=Path.Combine(State,$"dawn-verify-{checkpoint}.json");
        Must(!new DirectoryInfo(folder).Attributes.HasFlag(FileAttributes.ReparsePoint) &&
            !new FileInfo(source).Attributes.HasFlag(FileAttributes.ReparsePoint),"linked reboot source");
        File.Copy(source,Path.Combine(folder,"careers.json"));
        var settings=Get<Reimagined.OriginalFront.Args>(host,"a") with {
            StateDir=folder,Territory=Zone,ExplicitTerritory=true,AutoEngage=false,TestCareerLevel=0
        };
        using var restored=new Bridge(settings) {
            QuestTrialIds=QuestTrial.FromEnvironment(),StationSwitches=StationTrial.FromEnvironment()
        };
        restored.Load();
        foreach(var action in new[]{"hello","ready","quest-sync"}) restored.Handle(new JsonObject {["type"]=action});
        var sync=restored.Drain().Select(x=>JsonNode.Parse(x)!.AsObject())
            .Last(x=>(string?)x["type"]=="quest-state");
        var live=sync["active"]!.AsArray().Single(x=>(int?)x?["quest"]==quest)!;
        var c=Get<RunService>(restored,"runs").GetCharacter(Bridge.Owner,restored.CharacterId).Career;
        var original=Read();
        Must(restored.CharacterId==actor && Get<int>(restored,"territory")==Zone && !restored.InDuty &&
            (int?)live["seq"]==sequence && c.Gil==original.Gil && original.RewardedQuestIds.SequenceEqual(c.RewardedQuestIds)
            && !c.RewardedQuestIds.Contains(quest),"restored character or step mismatch");
        if(quest==69410)
        {
            var mobs=Get<FieldWorlds>(restored,"fields").QuestMonsters(actor);
            Must((int?)live["counters"]?["chaseStarted"]==1 && mobs.Count==1 && mobs.Single().BNpcNameId==687,
                "chase trigger did not restore exactly one enemy");
            Proof.Add(new {reboot=quest,sequence,zone=Zone,enemies=mobs.Count});
        }
        else
        {
            var marker=(int?)live["reportTradeConfirmed"];
            Must(c.ClientQuests!.Active[69412].ReportTradeConfirmed==1006530,"saved delivery missing");
            if(strict) Must(marker==1006530,"delivery not visible after boot");
            Proof.Add(new {reboot=quest,sequence,zone=Zone,reportTradeConfirmed=marker});
            if(strict) RejectGrantWhenDisabled(restored,c);
        }
        Status.WriteLine($"PASS {checkpoint} reloaded through a second Bridge");
    }
    // Exercise the forbidden test-aid path on the disposable copy only.
    static void RejectGrantWhenDisabled(Bridge copy,Career saved)
    {
        var enabled=Environment.GetEnvironmentVariable("OF_DAWN");
        var aid=Environment.GetEnvironmentVariable("OF_QUEST_TEST_AID");
        var before=Snapshot(saved);
        try
        {
            Environment.SetEnvironmentVariable("OF_DAWN","0");
            Environment.SetEnvironmentVariable("OF_QUEST_TEST_AID","1");
            copy.Handle(new JsonObject {["type"]="quest-grant",["quests"]=new JsonArray(69412)});
            var state=copy.Drain().Select(x=>JsonNode.Parse(x)!.AsObject()).Single(x=>(string?)x["type"]=="quest-state");
            var target=state["active"]!.AsArray().Single(x=>(int?)x?["quest"]==69412)!;
            var after=Get<RunService>(copy,"runs").GetCharacter(Bridge.Owner,actor).Career;
            Must((int?)target["seq"]==255 && Snapshot(after)==before,"disabled route cleaned by grant");
            Proof.Add(new {denied="grant while Dawn disabled",isolatedCopy=true,quest=69412});
        }
        finally
        {
            Environment.SetEnvironmentVariable("OF_QUEST_TEST_AID",aid);
            Environment.SetEnvironmentVariable("OF_DAWN",enabled);
        }
    }
    static void ReconnectTrade(Func<Bridge,Bridge> reconnect)
    {
        var old=host;
        var prior=Read();
        var paid=prior.RewardedQuestIds.ToArray();
        int zone=Zone;
        runs.Flush();
        var replacement=reconnect(old);
        var settings=Get<Reimagined.OriginalFront.Args>(replacement,"a");
        Must(!ReferenceEquals(old,replacement) && settings.SelfTest && settings.Port==0 && settings.TestCareerLevel==0 &&
            Path.GetFullPath(settings.StateDir)==State && !new DirectoryInfo(State).Attributes.HasFlag(FileAttributes.ReparsePoint) &&
            replacement.CharacterId==actor && !replacement.InDuty && !replacement.InDutyWorld,
            "reconnect must reopen the same isolated character");
        Bind(replacement);
        // Auto defaults to true even when automatic engagement is disabled.
        Drive(false);
        var sync=Act(new JsonObject{["type"]="quest-sync"}).Single(x=>(string?)x["type"]=="quest-state");
        var entry=sync["active"]!.AsArray().Single(x=>(int?)x?["quest"]==69412)!;
        var after=Read();
        Must(Zone==zone && zone==156 && Equipped()==gear && after.Gil==prior.Gil &&
            paid.SequenceEqual(after.RewardedQuestIds) && !paid.Contains(69412) && Step(69412)==255 &&
            (int?)entry["seq"]==255 && (int?)entry["reportTradeConfirmed"]==1006530 &&
            after.ClientQuests!.Active[69412].ReportTradeConfirmed==1006530,"lost handover on reconnect");
        Proof.Add(new {reconnect=69412,sequence=255,zone,characterId=actor,sameDirectory=true,reportTradeConfirmed=1006530});
        Status.WriteLine("PASS 69412 same-directory reconnect before reward");
    }
    static long Earned(Career c)
    {
        var progress=c.Progress[runs.Catalog.ProgressionTrack(c.SelectedJobId)];
        return progress.Experience + Enumerable.Range(1,progress.Level-1).Sum(RunService.CareerExperienceToNext);
    }
    static void Report(int q,Site person)
    {
        Stand(person);
        var definition=quests.Find(q)!;
        Must(Step(q)==255 && !Read().RewardedQuestIds.Contains(q) && definition.ReceiverNpc==person.Npc, "turn-in point "+q);
        var choice=definition.Rewards.OptionalItems.Count>0 ? (reverse?definition.Rewards.OptionalItems.Count-1:0) : -1;
        var before=Read();
        if (strict||q==69410)
            Deny("wrong recipient placement "+q,"complete",q,255,person with{ Layout=1 },choice);
        if (choice>=0)
            Must(!Ok(Quest("complete",q,255,person)) && Snapshot(Read())==Snapshot(before),"missing reward choice "+q);
        var level=runs.PermanentLevel(before,before.SelectedJobId);
        var exp=quests.QuestExp!.Career(definition.Rewards.ExpFactor,definition.Level,level,RunService.CareerExperienceToNext(level));
        var reply=Quest("complete",q,255,person,choice);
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
        Must(!Ok(Quest("complete",q,255,person,choice)) && Snapshot(after)==Snapshot(Read()), "duplicate reward "+q);
        Proof.Add(new {payment=q,choice,exp,gil=after.Gil-before.Gil,items=awards.Select(a=>new {a.ItemId,a.Count}).ToArray()});
        Checkpoint($"paid-{q}",q,-1);
    }
}
