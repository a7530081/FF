using System.Text.Json;
namespace Reimagined.Runs;

// Three independent masks indexed by EOBJECT0..2. A defeat is never an item receipt.
// The marker is present only on the alternate route and survives reloads.
public sealed record ShipPartsProgress(long Attempt,int Triggered=0,int Defeated=0,int Collected=0,bool Delivered=false);

internal static class ShipPartsRoute
{
    private sealed record Site(int Base,int Level,int Guard,int Item,string Todo,string Inventory);
    private static readonly Site[] Sites=[
        new(2000769,3781818,3781826,2000223,"UI8AL","UI8CH"),
        new(2000770,3781824,3781831,2000224,"UI8BH","UI8CL"),
        new(2000771,3781825,3781834,2000222,"UI8BL","UI8BL")
    ];

    internal static bool Read(JsonElement q,List<QuestStepDef> steps)
    {
        if(!q.TryGetProperty("trial",out var trial) || trial.ValueKind!=JsonValueKind.Object ||
           !trial.TryGetProperty("shipParts",out var parts)) return false;
        var st=steps.SingleOrDefault(x=>x.Seq==2);
        if(q.GetProperty("questId").GetInt32()!=65951 || parts.ValueKind!=JsonValueKind.Array ||
           parts.GetArrayLength()!=3 || st is not {Type:"kill",Kills.Count:3,TargetNpcs.Count:0} ||
           !steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,255]) ||
           steps[3].Type!="deliver-item" || !steps[3].TargetNpcs.SequenceEqual([1002456]) ||
           !st.TargetEobjPlacements.SetEquals(Sites.Select(s=>(s.Base,s.Level))))
            throw new InvalidDataException("ship part route mismatch");
        for(int i=0;i<Sites.Length;i++)
        {
            var site=Sites[i];
            if(parts[i].ValueKind!=JsonValueKind.Array ||
               !parts[i].EnumerateArray().Select(x=>x.GetInt32()).SequenceEqual([site.Base,site.Level,site.Guard,site.Item]) ||
               !st.Kills.Any(k=>k.EventLevelRow==site.Guard && k is {BNpcNameId:570,Placement:{TerritoryId:135,BNpcBaseId:170}}))
                throw new InvalidDataException("ship part placement mismatch");
        }
        return true;
    }

    internal static bool Pending(ShipPartsProgress? p,int row)
    {
        int i=Array.FindIndex(Sites,s=>s.Guard==row);
        return i>=0 && p is {Delivered:false} && (p.Triggered & ~p.Defeated & (1<<i))!=0;
    }

    internal static (bool,string?,QuestEntry?) Defeat(QuestProgress p,int row,int name)
    {
        if(p.Seq!=2 || p.ShipParts is not { } parts || !Pending(parts,row) || name!=570)
            return (false,"wrong-ship-guard",null);
        int i=Array.FindIndex(Sites,s=>s.Guard==row);
        p.ShipParts=parts with {Defeated=parts.Defeated | (1<<i)};
        return (true,null,QuestRules.View(65951,p));
    }

    internal static (bool,string?,QuestEntry?) Inspect(QuestDef q,QuestProgress p,int obj,int instance)
    {
        int i=Array.FindIndex(Sites,s=>s.Base==obj && s.Level==instance);
        if(i<0 || p.Seq!=2 || p.ShipParts is not {Delivered:false} parts)
            return (false,"wrong-ship-site",null);
        int bit=1<<i;
        if((parts.Triggered & bit)==0)
            p.ShipParts=parts with {Triggered=parts.Triggered | bit};
        else
        {
            if((parts.Defeated & bit)==0) return (false,"ship-guard-alive",null);
            if((parts.Collected & bit)!=0) return (false,"already-collected",null);
            var site=Sites[i];
            p.Counters[site.Todo]=p.Counters[site.Inventory]=1;
            p.ShipParts=parts with {Collected=parts.Collected | bit};
            if(p.ShipParts.Collected==7)
            {
                QuestRules.Advance(q,p);
                // GetEventItems uses a different layout after collecting the final part.
                p.Counters.Clear();
                p.Counters["UI8BH"]=p.Counters["UI8BL"]=p.Counters["UI8CH"]=1;
            }
        }
        return (true,null,QuestRules.View(q.Id,p));
    }
}

public sealed partial class RunService
{
    public QuestOutcome QuestShipPartsTurnIn(Operation op,int npc,int scene,int result,int[] items,int[] amounts,bool cancelled)
        => store.Mutate(op,new {kind="quest-ship-parts",op.CharacterId,npc,scene,result,items,amounts,cancelled},state=>
    {
        var career=Own(state,op);
        RequireOutsideRunOrField(state,career);
        var log=LogOf(career);
        if(QRules().Catalog.Find(65951) is not {ShipParts:true} q ||
           !log.Active.TryGetValue(q.Id,out var p) || p.Seq!=3 ||
           p.ShipParts is not {Triggered:7,Defeated:7,Collected:7,Delivered:false} parts ||
           p.Counters.GetValueOrDefault("UI8BH")!=1 || p.Counters.GetValueOrDefault("UI8BL")!=1 ||
           p.Counters.GetValueOrDefault("UI8CH")!=1 ||
           Environment.GetEnvironmentVariable(TradeMulti.HandOverSwitch)!="1")
            return Refuse("hand-over",65951,"ship-parts-required");
        // The quest counters *are* the event inventory. Stage a debit on this transaction only;
        // apply it to the log once the actor, scene, ordered triple and confirmation all match.
        var debit=new Dictionary<string,int>(p.Counters);
        bool debited=debit.Remove("UI8BH") && debit.Remove("UI8BL") && debit.Remove("UI8CH");
        var trade=new StationTurnIn.Trade(q.Id,p.Seq,scene,npc,parts.Attempt,items,amounts,result,
            Dispatched:npc==1002456 && scene==21, InventoryEvent:result==1 && !cancelled,
            Received:parts.Collected==7, Debited:debited, Cancelled:cancelled);
        if(!StationTurnIn.AllowsTrade(q.Id,p.Seq,parts.Attempt,trade,true))
            return Refuse("hand-over",q.Id,"wrong-ship-delivery");
        p.Counters=new(debit,StringComparer.Ordinal);
        QuestRules.Advance(q,p);
        p.Counters.Clear();
        p.ShipParts=parts with {Delivered=true};
        return new QuestOutcome("hand-over",q.Id,true,null,QuestRules.View(q.Id,p),false,false,null,[],p.Slot);
    });
}
