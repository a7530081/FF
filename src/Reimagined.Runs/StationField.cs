using System.Text.Json;
namespace Reimagined.Runs;

public sealed partial class RunService
{
    // Host-owned records. Rotate Attempt on every acceptance. Retain the actor binding until death processing ends.
    public sealed record FieldStation(string Owner,string Character,int Quest,long Attempt,int Stage,int Territory);
    public sealed record FieldTrigger(FieldStation Session,int Object,int Level,int Slot,bool? Interacted,
        bool? Dispatched,bool? PriorFlag,bool? Activated);
    public sealed record FieldDeath(FieldStation Session,int Level,int Base,int Name,string Actor,
        bool? Owned,bool? Defeated,bool? Credited,int? ReceivedItem,int? Count);
    public sealed record FieldCage(FieldStation Session,int Object,int Level,int Item,int BH,
        bool? Dispatched,bool? Used,bool? Placed,bool? Cancelled);
    public sealed record FieldTrade(FieldStation Session,int Npc,int Level,int Slot,int Scene,int Item,int Count,
        int BL,bool? PriorFlag,bool? EventInventory,int? Result,bool? Cancelled,bool? Confirmed);
    private sealed record FieldPoint(int Quest,int Stage,int Area,int Level,int Base,int Name,string Label,
        int Spawn,int Despawn,double X,double Y,double Z,double Yaw);
    private sealed record FieldSource(FieldPoint[] Points,Func<string,string,int,FieldStation?> Current,
        Func<FieldStation,FieldTrigger?> Trigger,Func<FieldStation,int,string?> Actor);
    private FieldSource? stationField;

    // Opt in once at host setup. Never infer object use from quest acceptance or an area load.
    public void AttachStationField(string path,Func<string,string,int,FieldStation?> current,
        Func<FieldStation,FieldTrigger?> trigger,Func<FieldStation,int,string?> actor,bool enabled=false)
    {
        if(!enabled)return;
        ArgumentNullException.ThrowIfNull(current);
        ArgumentNullException.ThrowIfNull(trigger);
        ArgumentNullException.ThrowIfNull(actor);
        if(stationField!=null)throw new InvalidOperationException("already attached");
        FieldPoint[] approved=[
        new(65917,1,148,3838969,12,590,"北方兀鷲",1,0,104.967,-16.465,194.324,-2.0146),
        new(65917,1,148,3838970,12,590,"北方兀鷲",1,0,97.98,-16.865,198.716,2.7101),
        new(65939,3,138,3929855,17,963,"炬光炸彈",3,2,606.111,31.202,355.559,-0.549),
        ];
        using var rows=JsonDocument.Parse(File.ReadAllBytes(path));
        var points=new List<FieldPoint>();
        foreach(var g in rows.RootElement.GetProperty("groups").EnumerateArray())
        {
            int quest=g.GetProperty("questId").GetInt32();
            if(quest is not (65917 or 65939))continue;
            if(g.GetProperty("kind").GetString()!="quest-placed kill")throw new InvalidDataException("field kind");
            foreach(var p in g.GetProperty("placements").EnumerateArray())
            {
                var a=p.GetProperty("position");
                if(a.GetArrayLength()!=3)throw new InvalidDataException("position");
                points.Add(new(quest,g.GetProperty("seq").GetInt32(),g.GetProperty("territoryId").GetInt32(),
                    p.GetProperty("levelRow").GetInt32(),p.GetProperty("bnpcBaseId").GetInt32(),
                    g.GetProperty("bnpcNameId").GetInt32(),g.GetProperty("tcName").GetString()!,
                    p.GetProperty("spawnAtSeq").EnumerateArray().Single().GetInt32(),
                    p.GetProperty("despawnAtSeq").EnumerateArray().Single().GetInt32(),
                    a[0].GetDouble(),a[1].GetDouble(),a[2].GetDouble(),p.GetProperty("yaw").GetDouble()));
            }
        }
        if(!points.OrderBy(p=>p.Level).SequenceEqual(approved))throw new InvalidDataException("station placements");
        stationField=new(points.ToArray(),current,trigger,actor);
    }

    private bool CurrentField(Operation op,FieldStation? s,int quest,int stage,int territory)=>
        stationField!=null && s is {Attempt:>0} && s.Owner==op.OwnerId && s.Character==op.CharacterId &&
        s.Quest==quest && s.Stage==stage && s.Territory==territory && stationField.Current(s.Owner,s.Character,quest)==s;

    private IEnumerable<FieldPoint> PendingField(Operation op,QuestDef q,QuestProgress progress)
    {
        if(stationField is not { } source || q.Id is not (65917 or 65939))yield break;
        bool egg=q.Id==65917;
        int stage=egg?1:3,area=egg?148:138,required=egg?2:1,name=egg?590:963;
        if(progress.Seq!=stage || q.Step(stage) is not {Type:"kill",TodoCounter:"UI8AL"} step ||
           q.NextSeq(stage)!=(egg?255:4) || step.Qty!=required || step.Kills.Count!=required ||
           step.Kills.Any(x=>x.IsEventEnemy || x.Counter!="UI8AL" || x.Qty!=required || x.BNpcNameId!=name) ||
           !progress.Counters.TryGetValue("UI8AL",out var count) || count<0 || count>=required ||
           progress.Counters.GetValueOrDefault("UI8BH")!=0 || (progress.Credited?.Count??0)!=count)yield break;
        var s=source.Current(op.OwnerId,op.CharacterId,q.Id);
        if(!CurrentField(op,s,q.Id,stage,area) || source.Trigger(s!)!=new FieldTrigger(s!,
           egg?2001006:2001261,egg?3838947:3929797,egg?0:3,true,true,false,true))yield break;
        var group=source.Points.Where(p=>p.Quest==q.Id && p.Stage==stage && p.Area==area &&
            p.Spawn==progress.Seq && p.Despawn!=progress.Seq).ToArray();
        if(group.Length!=required || progress.Credited?.Any(row=>!group.Any(p=>p.Level==row))==true)yield break;
        foreach(var p in group)
            if(progress.Credited?.Contains(p.Level)!=true)yield return p;
    }

    private void AddStationField(Operation op,ClientQuestLog log,List<StoryQuestSpawn> result)
    {
        if(stationField==null)return;
        foreach(var (id,progress) in log.Active)
            if(QRules().Catalog.Find(id) is { } q)
                foreach(var p in PendingField(op,q,progress))
                    result.Add(new(p.Quest,p.Stage,p.Level,p.Name,p.Label,p.Base,q.Level,p.Area,p.X,p.Y,p.Z,p.Yaw,
                        null,"TC quest placement, legacy name binding, quest-level stats inferred"));
    }

    // Name-only kills still work normally for all unrelated quests. Use the original per-counter logic.
    private List<QuestEntry> AmbientFieldKill(ClientQuestLog log,int name,bool mushroomDeath=false,string? fieldDeath=null)
    {
        bool skipForest=log.Active.ContainsKey(69394) && QRules().Catalog.Find(69394)?.IsTrial==true &&
            (!mushroomDeath || !QuestRules.MushroomsEnabled);
        if(stationField!=null || skipForest)
        {
            var ambient=new ClientQuestLog();
            foreach(var (id,progress) in log.Active)
                if((stationField==null || id is not (65917 or 65939)) && (!skipForest || id!=69394))
                    ambient.Active.Add(id,progress);
            log=ambient;
        }
        return QRules().Kill(log,name,fieldDeath).Select(k=>k.Entry).ToList();
    }

    // Only QuestHost can match the actor, territory and generation to the field death log.
    public List<QuestEntry> AntelopeFieldDefeat(Operation op,string killKey) =>
        store.Mutate(op,new {kind="antelope-death",op.CharacterId,killKey},state =>
            AmbientFieldKill(LogOf(Own(state,op)),4,fieldDeath:killKey));

    public List<QuestEntry> WineFieldDefeat(Operation op,string killKey) =>
        store.Mutate(op,new {kind="wine-death",op.CharacterId,killKey},state =>
            AmbientFieldKill(LogOf(Own(state,op)),28,fieldDeath:killKey));

    public List<QuestEntry> MushroomFieldDefeat(Operation op,int name,string killKey) =>
        store.Mutate(op,new {kind="mushroom-death",op.CharacterId,name,killKey},state =>
            AmbientFieldKill(LogOf(Own(state,op)),name,true));

    public QuestOutcome StationFieldKill(Operation op,FieldDeath? d)
    {
        if(stationField is not { } source || d is not {Session:{ } s,Owned:true,Defeated:true,Credited:true} ||
           s.Quest is not (65917 or 65939) || !CurrentField(op,s,s.Quest,s.Quest==65917?1:3,s.Quest==65917?148:138) ||
           string.IsNullOrWhiteSpace(d.Actor) || source.Actor(s,d.Level)!=d.Actor ||
           !d.Actor.StartsWith($"qq{s.Quest}.{s.Stage}.{d.Level}.",StringComparison.Ordinal) ||
           !long.TryParse(d.Actor.Split('.')[^1],out var instance) || instance<=0 ||
           d.Actor!=$"qq{s.Quest}.{s.Stage}.{d.Level}.{instance}" ||
           (s.Quest==65939 ? d.ReceivedItem!=2000344 || d.Count!=1 : d.ReceivedItem!=null || d.Count!=null))
            return Refuse("kill",d?.Session?.Quest??0,"missing-placement");
        return store.Mutate(op,new {kind="station-field-kill",op.CharacterId,d},state=>
        {
            var rules=QRules();
            var log=LogOf(Own(state,op));
            if(!log.Active.TryGetValue(s.Quest,out var prog) || log.Completed.Contains(s.Quest) ||
               rules.Catalog.Find(s.Quest) is not { } q ||
               !PendingField(op,q,prog).Any(p=>p.Level==d.Level && p.Name==d.Name && p.Base==d.Base))
                return Refuse("kill",s.Quest,"not-pending");
            // Use the exact same ordinary-kill path on this log entry only. Advance clears Credited.
            var one=new ClientQuestLog();
            one.Active.Add(s.Quest,prog);
            var updated=rules.Kill(one,d.Name);
            if(updated.Count!=1)throw new InvalidOperationException("unexpected station kill");
            if(!updated[0].Advanced)(prog.Credited??=[]).Add(d.Level);
            if(s.Quest==65939)
            {
                if(q.IsTrial) prog.Counters.Remove("UI8BH"); // The cage has already been placed.
                prog.Counters["UI8BL"]=1;
            }
            return new QuestOutcome("kill",s.Quest,true,null,QuestRules.View(s.Quest,prog),false,false,null,[],prog.Slot);
        });
    }

    // Two listener rows, one physical target. Neither scene alone proves successful use of the event item.
    public QuestOutcome StationPlaceCage(Operation op,FieldCage? e)
    {
        if(e is not {Session:{ } s,Object:2001260,Level:3929792,Item:2000343,BH:1,Dispatched:true,
                     Used:true,Placed:true,Cancelled:false} || !CurrentField(op,s,65939,2,138))
            return Refuse("interact",65939,"missing-placement-confirmation");
        return store.Mutate(op,new {kind="station-cage",op.CharacterId,e},state=>
        {
            var c=Own(state,op);
            RequireOutsideRunOrField(state,c);
            var rules=QRules();
            var log=LogOf(c);
            if(!log.Active.TryGetValue(65939,out var prog) || prog.Seq!=2 ||
               rules.Catalog.Find(65939) is not { } q || q.NextSeq(2)!=3 ||
               q.Step(2) is not {Type:"interact-eobj",Qty:1} st ||
               (q.IsTrial && prog.Counters.GetValueOrDefault("UI8BH")!=1) ||
               !st.TargetEobjPlacements.SetEquals([(e.Object,e.Level)]))
                return Refuse("interact",65939,"wrong-placement");
            var (ok,why,entry)=rules.Interact(log,q,e.Object,e.Level);
            if(ok && q.IsTrial)
            {
                // The generic seed table infers that scene 2 collected ITEM0. It actually consumed it.
                prog.Counters.Remove("UI8BH");
                prog.Counters.Remove("UI8BL");
                entry=QuestRules.View(65939,prog);
            }
            return ok?new QuestOutcome("interact",65939,true,null,entry,false,false,null,[],entry!.Slot)
                     :Refuse("interact",65939,why??"not-completed");
        });
    }

    public QuestOutcome StationTradeItem(Operation op,FieldTrade? e)
    {
        if(e is not {Session:{ } s,Npc:1003246,Level:3921240,Slot:5,Scene:11,Item:2000344,Count:1,
                     BL:1,PriorFlag:false,EventInventory:true,Result:1,Cancelled:false,Confirmed:true} ||
           !CurrentField(op,s,65939,4,138))return Refuse("hand-over",65939,"unconfirmed-trade");
        return store.Mutate(op,new {kind="station-trade",op.CharacterId,e},state=>
        {
            var c=Own(state,op);
            RequireOutsideRunOrField(state,c);
            var rules=QRules();
            var log=LogOf(c);
            if(!log.Active.TryGetValue(65939,out var prog) || prog.Seq!=4 || prog.Counters.GetValueOrDefault("UI8AL")!=0 ||
               prog.Counters.GetValueOrDefault("UI8BL")!=1 || rules.Catalog.Find(65939) is not { } q ||
               q.NextSeq(4)!=5 || q.Step(4)?.Type!="deliver-item")return Refuse("hand-over",65939,"no-event-item");
            var (ok,why,entry)=rules.HandOver(log,q,e.Npc);
            if(ok && q.IsTrial)
            {
                // The confirmed trade spends ITEM1 even when the optional keep-counters mode is on.
                prog.Counters.Remove("UI8BL");
                entry=QuestRules.View(65939,prog);
            }
            return ok?new QuestOutcome("hand-over",65939,true,null,entry,false,false,null,[],entry!.Slot)
                     :Refuse("hand-over",65939,why??"not-delivered");
        });
    }
}
