namespace Reimagined.Runs;

/// <summary>Offline candidate only. The two-wave win/KO model is the local adaptedProposal.
/// Never bind the old scene 3 actor or accept a generic battle-result notification.</summary>
public sealed class Duel89
{
    private readonly QuestBattleRun battle;
    private readonly QuestProgress progress;
    private double last;
    private Duel89(QuestBattleDef def, QuestProgress p, double now)
    {
        battle=new(def,now);
        progress=p;
        last=now;
    }

    internal static bool Ready(QuestDef q) =>
        q is {Id:66992,IsTrial:true,IssuerNpc:1008969,ReceiverNpc:1009021,QuestBattleIds:[89],Previous:[66989]} &&
        q.NextSeq(0)==1 && q.Step(1) is {Type:"talk",TargetNpcs:[1008980]} && q.NextSeq(1)==2 &&
        q.Step(2) is {Type:"talk",TargetNpcs:[1009282]} && q.NextSeq(2)==255 &&
        q.Step(255) is {Type:"report",TargetNpcs:[1009021]} &&
        q.Rewards.OptionalItems.Select(i=>i.ItemId).SequenceEqual([5677,5682,5717]);

    public static Duel89? Begin(ClientQuestLog log, QuestDef q, QuestBattleDef def, double now,
        int zone, int npc, int placement, int scene, bool accepted)
    {
        if (!accepted || (zone,npc,placement,scene)!=(156,1009282,4759661,4) ||
            !double.IsFinite(now) || !Ready(q) || !log.Active.TryGetValue(q.Id,out var p) ||
            p.Seq!=2 || p.Duel89Won || p.CurrentDuel!=null || !def.Complete ||
            def is not {Id:89,QuestId:66992,TerritoryTypeId:379,TimeLimitSeconds:1800,LevelSync:50,
                Waves:[[{Param:"INIT_POP_1ST_01",BNpcBaseId:3101,BNpcNameId:2872}],
                       [{Param:"INIT_POP_2ST_01",BNpcBaseId:3102,BNpcNameId:2873}]]}) return null;
        return p.CurrentDuel=new Duel89(def,p,now);
    }

    public QuestBattleStep Start()=>battle.Start();

    public QuestBattleStep? Observe(ClientQuestLog log, QuestDef q, int zone, double now,
        bool playerDown=false, string? defeated=null)
    {
        if (zone!=379 || !double.IsFinite(now) || now<last || !Ready(q) ||
            !log.Active.TryGetValue(q.Id,out var p) || p!=progress || p.CurrentDuel!=this || p.Seq!=2) return null;
        last=now;
        var step=battle.Tick(now);
        if (step.Phase=="running")
        {
            if (playerDown) step=battle.PlayerDown();
            else if (defeated!=null) step=battle.Defeated(defeated);
        }
        if (step.Phase!="running") p.CurrentDuel=null;
        if (step.Phase=="won")
        {
            QuestRules.Advance(q,p);
            p.Duel89Won=true;
        }
        return step;
    }
}

public sealed partial class RunService
{
    // Offline replay only. No client operation can submit an event stream.
    public sealed record DuelObservation(double Seconds, int Zone, bool Down, string? Defeated);
    public QuestOutcome ReplayDuel89(Operation op, QuestBattleDef def, int zone, int npc, int placement,
        int scene, bool accepted, IReadOnlyList<DuelObservation> observations) =>
        store.Mutate(op,new {kind="replay-duel89",op.CharacterId,def,zone,npc,placement,scene,accepted,observations},state=>
        {
            var log=LogOf(Own(state,op));
            if (QRules().Catalog.Find(66992) is not {} q ||
                Duel89.Begin(log,q,def,0,zone,npc,placement,scene,accepted) is not {} run)
                return Refuse("replay-duel89",66992,"wrong-prompt");
            try
            {
                run.Start();
                foreach(var e in observations)
                {
                    var step=run.Observe(log,q,e.Zone,e.Seconds,e.Down,e.Defeated);
                    if (step==null || step.Phase=="lost")
                        return Refuse("replay-duel89",66992,step?.Reason??"invalid-observation");
                    if (step.Phase=="won")
                    {
                        var entry=QuestRules.View(q.Id,log.Active[q.Id]);
                        return new QuestOutcome("replay-duel89",q.Id,true,null,entry,false,false,null,[],entry.Slot);
                    }
                }
                return Refuse("replay-duel89",66992,"unfinished");
            }
            finally { log.Active[q.Id].CurrentDuel=null; }
        });
}
