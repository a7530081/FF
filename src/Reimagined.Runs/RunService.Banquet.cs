namespace Reimagined.Runs;

public sealed partial class QuestRules
{
    public static bool BanquetEnabled(int id) => id is 65962 or 65963 && QuestVars.On && QuestVars.SeedOn &&
        QuestVars.CompleteAll && ReportTrades && QuestBattlePrompt.TrialSelected(id.ToString()) &&
        Environment.GetEnvironmentVariable("OF_BANQUET")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN")=="1";

    internal static bool BanquetReady(QuestDef q) => q.IsTrial && BanquetEnabled(q.Id) && q.Level==50 &&
        q.Trade==null && q.Rewards is {ExpFactor:20,Items:[],OptionalItems:[]} &&
        q switch
        {
            {Id:65962,Previous:[65961],IssuerNpc:1010992,ReceiverNpc:1001353,Rewards:{Gil:869},
                Steps:[{Seq:0,Type:"accept",TargetNpcs:[1010992]},
                    {Seq:1,Type:"talk",TargetNpcs:[1001353]},
                    {Seq:2,Type:"wait-at-location",TargetEobjs:[2005069]} first,
                    {Seq:3,Type:"wait-at-location",TargetEobjs:[2005070]} second,
                    {Seq:4,Type:"interact-eobj",TargetEobjs:[2005072]} bottle,
                    {Seq:255,Type:"report",TargetNpcs:[1001353],ReportTradeNpc:1001353}]} =>
                first.TargetEobjPlacements.SetEquals([(2005069,5608173)]) &&
                second.TargetEobjPlacements.SetEquals([(2005070,5608174)]) &&
                bottle.TargetEobjPlacements.SetEquals([(2005072,5572886)]),
            {Id:65963,Previous:[65962],IssuerNpc:1001353,ReceiverNpc:1006384,Rewards:{Gil:1502},
                Steps:[{Seq:0,Type:"accept",TargetNpcs:[1001353]},
                    {Seq:1,Type:"talk",TargetNpcs:[1010997]},
                    {Seq:2,Type:"talk",TargetNpcs:[1010998]},
                    {Seq:255,Type:"report",TargetNpcs:[1006384]}]} => true,
            _ => false
        };
}

public sealed partial class RunService
{
    // Two objects share the same coordinates. Keep distinct placements across reloads.
    public QuestOutcome BanquetScene(Operation op,int eobj,int instance,int eventAction,int scene) =>
        store.Mutate(op,new {kind="banquet-scene",op.CharacterId,eobj,instance,eventAction,scene},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QRules().Catalog.Find(65962) is not {} q || !QuestRules.BanquetReady(q) ||
                log.Completed.Contains(65962) || log.Active.GetValueOrDefault(65962) is not {} p ||
                p.BanquetObjects!=p.Seq-2 || p.Counters.GetValueOrDefault("UI8AL")!=0 ||
                (p.Seq,eobj,instance,eventAction,scene) is not
                    ((2,2005069,5608173,12,8) or (3,2005070,5608174,13,12) or (4,2005072,5572886,20,16)))
                return Refuse("interact",65962,"invalid-banquet-scene");
            p.BanquetObjects++;
            QuestRules.Advance(q,p);
            // getNpcTradeItemInfo specifies ITEM0 x1. The secondary prop is not a second bottle.
            p.Counters["UI8BH"]=p.Seq==255 ? 1 : 0;
            return new QuestOutcome("interact",65962,true,null,QuestRules.View(65962,p),false,false,null,[],p.Slot);
        });
}
