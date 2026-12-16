namespace Reimagined.Runs;

// Server-only offline observations. The client quest entry never carries the token.
public sealed record HwTransfer(int QuestId, string Token, bool Dispatched, bool Arrived);

public sealed partial class QuestRules
{
    public static bool HwGatewayEnabled(int id) => id is >=67116 and <=67119 &&
        Environment.GetEnvironmentVariable("OF_HW_GATEWAY")=="1" &&
        Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        QuestBattlePrompt.TrialSelected(id.ToString());

    internal sealed record HwRoute(int Seq,int Npc,int Placement,int Source,int Destination,int Listener);
    internal static HwRoute? GatewayRoute(int id) => id switch
    {
        67116 => new(2,1012309,5851901,155,418,6),
        67119 => new(1,1012331,5857233,418,397,2),
        _ => null
    };

    public static bool HwGatewayReady(QuestDef q)
    {
        if (!HwGatewayEnabled(q.Id) || q is not {IsTrial:true,Level:50,Trade:null,InstanceCfcIds:[],QuestBattleIds:[],
                Rewards:{ExpFactor:400,Items:[]}} || !q.Capabilities.Contains("cutscene")) return false;
        var route=GatewayRoute(q.Id);
        if (route!=null && (!q.Capabilities.Contains("scene-zone-move") ||
            q.Step(route.Seq+1) is not {Type:"instance-entry",TargetNpcs:[],DutyClearCfcId:null} arrival ||
            arrival.ArrivalTerritory!=route.Destination)) return false;
        bool Chain(int previous,int issuer,int receiver,params int[] targets) =>
            q.Previous.SequenceEqual([previous]) && q.IssuerNpc==issuer && q.ReceiverNpc==receiver &&
            q.Steps.Count==targets.Length+2 && q.Steps[0] is {Seq:0,Type:"accept",TargetNpcs:[var start]} && start==issuer &&
            q.Steps[^1] is {Seq:255,Type:"report",TargetNpcs:[var end]} && end==receiver &&
            targets.Select((npc,i)=>q.Steps[i+1].Seq==i+1 && (npc==0 ||
                q.Steps[i+1] is {Type:"talk",TargetNpcs:[var talk]} && talk==npc)).All(valid=>valid);
        bool Choices(params int[] ids) => q.Rewards.OptionalItems.SequenceEqual(
            ids.Select(id=>new QuestRewardItemDef(id,1){Hq=true}).Append(new QuestRewardItemDef(5825,5)));
        return q.Rewards.Gil==(q.Id==67116 ? 799 : 517) && q.Id switch
        {
            67116 => Chain(65964,1010925,1012313,1012308,1012309,0,1012310) && q.Rewards.OptionalItems.Count==0,
            67117 => Chain(67116,1013036,1012323,1012316,1012317,1012180) && Choices(10670,10712,10754,10838),
            67118 => Chain(67117,1012323,1013036,1011192,1013033) && Choices(10796,10880,10922),
            67119 => Chain(67118,1012328,1011231,1012331,0,1012333) && q.Rewards.OptionalItems.Count==0,
            _ => false
        };
    }

    private static bool HwProgress(QuestDef q,QuestProgress p)
    {
        if (!HwGatewayReady(q) || p.PendingDutyReturn!=null) return false;
        var route=GatewayRoute(q.Id);
        if (route==null || p.Seq<route.Seq) return p.GatewayTransfer==null;
        // Neither the departure nor the arrival step accepts a generic talk.
        return p.Seq>route.Seq+1 && p.GatewayTransfer is {Dispatched:true,Arrived:true} receipt &&
            receipt.QuestId==q.Id && Guid.TryParseExact(receipt.Token,"N",out _);
    }
}

public sealed partial class RunService
{
    public string? HwJourney(Operation op,int id) => store.Read(state =>
        Own(state,op).ClientQuests?.Active.GetValueOrDefault(id) is {GatewayTransfer:{Arrived:false} t} p &&
        t.QuestId==id && QuestRules.GatewayRoute(id) is {} route && p.Seq==route.Seq+1 &&
        QRules().Catalog.Find(id) is {} q && QuestRules.HwGatewayReady(q) ? t.Token : null);

    public QuestOutcome HwDepart(Operation op,int id,int npc,int instance,int source) =>
        store.Mutate(op,new {kind="hw-depart",op.CharacterId,id,npc,instance,source},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QuestRules.GatewayRoute(id) is not {} route ||
                (npc,instance,source)!=(route.Npc,route.Placement,route.Source) ||
                QRules().Catalog.Find(id) is not {} q || !QuestRules.HwGatewayReady(q) ||
                log.Completed.Contains(id) || log.Active.GetValueOrDefault(id) is not
                    {GatewayTransfer:null,PendingDutyReturn:null} p || p.Seq!=route.Seq)
                return Refuse("hw-depart",id,"invalid-hw-departure");
            p.GatewayTransfer=new(id,Guid.NewGuid().ToString("N"),false,false);
            QuestRules.Advance(q,p);
            return new QuestOutcome("hw-depart",id,true,null,QuestRules.View(id,p),false,false,null,[],p.Slot);
        });

    public QuestOutcome HwDispatch(Operation op,int id,string? token,int source,int destination,int listenerRow) =>
        HwTransferStep(op,id,token,source,destination,listenerRow,false);

    public QuestOutcome HwArrive(Operation op,int id,string? token,int destination) =>
        HwTransferStep(op,id,token,0,destination,0,true);

    private QuestOutcome HwTransferStep(Operation op,int id,string? token,int source,int destination,int listenerRow,bool arrival)
    {
        var kind=arrival ? "hw-arrive" : "hw-dispatch";
        return store.Mutate(op,new {kind,op.CharacterId,id,token,source,destination,listenerRow},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QuestRules.GatewayRoute(id) is not {} route || destination!=route.Destination ||
                (!arrival && (source,listenerRow)!=(route.Source,route.Listener)) ||
                QRules().Catalog.Find(id) is not {} q || !QuestRules.HwGatewayReady(q) ||
                log.Completed.Contains(id) || log.Active.GetValueOrDefault(id) is not
                    {GatewayTransfer:{Arrived:false} t,PendingDutyReturn:null} p || p.Seq!=route.Seq+1 ||
                t.Dispatched!=arrival || t.QuestId!=id || !Guid.TryParseExact(token,"N",out _) || token!=t.Token)
                return Refuse(kind,id,"invalid-hw-transfer");
            p.GatewayTransfer=t with {Dispatched=true,Arrived=arrival};
            if (arrival) QuestRules.Advance(q,p);
            return new QuestOutcome(kind,id,true,null,QuestRules.View(id,p),false,false,null,[],p.Slot);
        });
    }
}
