namespace Reimagined.Runs;

// Optional quest definition projection and evidence checks. No inventory mutation here.
public static class StationTurnIn
{
    public sealed record Trade(int Quest,int Stage,int Scene,int Actor,long Attempt,int[] Items,int[] Amounts,
        int? Result,bool? Dispatched,bool? InventoryEvent,bool? Received,bool? Debited,bool? Cancelled);
    public static bool Report65948(int actor,int stage,int scene,bool? finished,bool? accepted,bool enabled=false)
        => enabled && actor==1002274 && stage==255 && scene==100 && finished==true && accepted==true;

    public static bool LimsaTools => Environment.GetEnvironmentVariable("OF_LIMSA_TOOLS")=="1";
    public static QuestDef Project66004(QuestDef q,bool enabled=false)
    {
        if(!enabled || q.Id!=66004)return q;
        var st=q.Step(1);
        if(st is not {Type:"kill"} || !st.Kills.Select(k=>k.BNpcNameId).Order().SequenceEqual([418,421]) ||
           st.Kills.Any(k=>k.Counter!="UI8AL" || k.Qty!=2 || k.IsEventEnemy) ||
           q.Step(2) is not {Type:"deliver-item"} trade || !trade.TargetNpcs.SequenceEqual([1002631]))
            throw new InvalidDataException("66004 station data changed");
        var first=st with {Qty=3,Kills=st.Kills.Select(k=>k with {Qty=3}).ToArray()};
        return q with {Steps=q.Steps.Select(s=>s.Seq==1?first:s).ToArray()};
    }

    public static bool AllowsTrade(int quest,int stage,long attempt,Trade? evidence,bool enabled=false)
    {
        if(!enabled || attempt<=0 || evidence is not {Items:not null,Amounts:not null,Result:1,
           Dispatched:true,InventoryEvent:true,Received:true,Debited:true,Cancelled:false} t ||
           (quest,stage,attempt)!=(t.Quest,t.Stage,t.Attempt))return false;
        return (quest,stage,t.Scene,t.Actor) switch {
            (66004,2,1,1002631)=>t.Items.SequenceEqual([2000348]) && t.Amounts.SequenceEqual([3]),
            (65951,3,21,1002456)=>t.Items.SequenceEqual([2000222,2000223,2000224]) && t.Amounts.SequenceEqual([1,1,1]),
            (66079,255,5,1002626)=>t.Items.SequenceEqual([2000522]) && t.Amounts.SequenceEqual([1]),
            (65915,255,5,1000748)=>t.Items.SequenceEqual([2000191]) && t.Amounts.SequenceEqual([1]),
            (66003,255,5,1002631)=>t.Items.SequenceEqual([2000347]) && t.Amounts.SequenceEqual([3]),
            // 65938: confirmed trade command but no proven dispatch to actor 1003244.
            // 65913: no NpcTrade or EventItem in the registered script.
            _=>false
        };
    }
}
