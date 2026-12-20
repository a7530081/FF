using System.Reflection;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;

// A new private store per call. No save image or completed encounter is imported.
public static class CrownFixture
{
    static void Require(bool ok,string reason) { if(!ok)throw new InvalidDataException("crown fixture: "+reason); }

    public static Bridge Open(string root,string fixture)
    {
        var dir=new DirectoryInfo(fixture);
        const string prefix="of-selftest-";
        var relative=Path.GetRelativePath(root,dir.FullName).Replace('\\','/');
        Require(dir.Exists && !dir.EnumerateFileSystemInfos().Any() && dir.Name.StartsWith(prefix,StringComparison.Ordinal) &&
            Guid.TryParseExact(dir.Name[prefix.Length..],"N",out _) &&
            (relative.StartsWith("work/codex/cache/",StringComparison.Ordinal) ||
             relative.StartsWith("work/e27/suite/results/",StringComparison.Ordinal)),"need an empty private GUID directory");
        for(var d=dir;d!=null;d=d.Parent)Require(!d.Attributes.HasFlag(FileAttributes.ReparsePoint),"linked directory");
        const string actor="local-tester";
        int serial=0;
        Operation Op()=>new("crown-setup-"+ ++serial,Bridge.Owner,actor);
        var skills=JobData.LoadManifest(Path.Combine(root,"data/jobs"));
        string file=Path.Combine(dir.FullName,"careers.json");
        using(var setup=new RunService(skills,file,CombatCapabilities.Supports,saveMode:SaveMode.Deferred){OriginalKitRuns=true})
        {
            setup.CreateCharacter(Op(),"THM","Crown Check");
            setup.GrantCareerExperience(Op(),"THM",Enumerable.Range(1,49).Sum(RunService.CareerExperienceToNext));
            setup.AttachItems(ItemCatalog.Load(Path.Combine(root,"data/original-client/items/items.json")),StarterData.Load(root));
            var initial=setup.GetInventorySnapshot(Op());
            Require(initial.Job=="THM" && initial.Level==50,"level or job");
            int[] slots=[0,2,3,4,6,7,8,9,10,11,12];
            int[] gear=[10640,10922,10929,10936,10950,10957,11072,11060,11066,11078,11078];
            foreach(var (slot,item) in slots.Zip(gear))
            {
                Require(setup.GrantItem(Op(),item,1).Result.Accepted,"kit item "+item);
                var bag=setup.GetInventorySnapshot(Op()).Slots;
                var piece=bag.Single(x=>x.ItemId==item && x.Quantity==1 && x.Container!=InvContainers.Equipped &&
                    InvContainers.Movable(x.Container));
                var old=bag.SingleOrDefault(x=>x.Container==InvContainers.Equipped && x.Slot==slot && x.Quantity>0);
                var request=new InventoryRequest(old==null?"move":"exchange",piece.Container,piece.Slot,SrcItem:item,
                    DstContainer:InvContainers.Equipped,DstSlot:slot,DstItem:old?.ItemId??0);
                Require(setup.InventoryOperate(Op(),request).Result.Accepted,"equip "+item);
            }
            Require(setup.GetInventorySnapshot(Op()).ItemLevel==115,"gear level");

            // Only the starting journal is a fixture. Let the store perform the write and validation.
            var store=typeof(RunService).GetField("store",BindingFlags.Instance|BindingFlags.NonPublic)!.GetValue(setup)!;
            Func<object,bool> seed=state=>
            {
                var careers=(SortedDictionary<string,Career>)state.GetType().GetProperty("Careers")!.GetValue(state)!;
                var c=careers.Single().Value;
                Require(c.CharacterId==actor && c.OwnerId==Bridge.Owner && c.RewardedQuestIds.Count==0 &&
                    (c.ClientQuests?.Completed.Count??0)==0 && (c.ClientQuests?.Active.Count??0)==0 &&
                    (c.FirstDutyClears?.Count??0)==0,"unexpected progress");
                c.ClientQuests=new ClientQuestLog{Completed=[66725]};
                c.ClientQuests.Active.Add(66726,new QuestProgress{Slot=0,AcceptJob=7,Seq=7,MoogleRoute=true});
                return true;
            };
            Require(store.GetType().GetMethod("UpdateUntracked")!.Invoke(store,[actor,seed]) is true,"seed refused");
            setup.Flush();
        }

        var settings=new Args(root,dir.FullName,0,152,true,0,true,"Crown Check",false,
            TestCareerLevel:0,ClientTimed:false,NativeMove:false){ExplicitTerritory=true};
        var host=new Bridge(settings){QuestTrialIds=QuestTrial.FromEnvironment(),StationSwitches=StationTrial.FromEnvironment()};
        try
        {
            host.Load();
            host.Handle(new JsonObject{["type"]="hello"});
            host.Handle(new JsonObject{["type"]="ready"});
            host.Handle(new JsonObject{["type"]="command",["name"]="auto off"});
            host.Drain();
            Require(host.CharacterId==actor && !host.Auto && !host.InDuty,"startup");
            return host;
        }
        catch { host.Dispose(); throw; }
    }
}
