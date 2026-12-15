using static Reimagined.Runs.StationObjectives;

namespace Reimagined.Runs;

// Only present on a host-configured station step. Its short prefix is replayed on each update.
public sealed record StationJournal(string Acceptance, Proof[] History);

public sealed partial class RunService
{
    public sealed record StationReceipt(string Owner, string Character, string Acceptance, Proof Evidence);
    private Func<Operation, int, StationReceipt?>? stationRead;

    // The trusted host maps the operation to its own confirmed receipt. No client-supplied proof.
    public void AttachStationReceipts(Func<Operation, int, StationReceipt?> read, bool enabled = false)
    {
        if (!enabled) return;
        if (stationRead != null) throw new InvalidOperationException("station receipts already attached");
        stationRead = read ?? throw new ArgumentNullException(nameof(read));
    }

    internal static (int Seq,int Zone,int Max)? ReceiptRoute(int id) => id switch
    {
        65843 => (1,141,4),
        66039 => (1,140,9),
        66154 => (1,145,3),
        66157 => (2,145,4),
        66246 => (2,152,3),
        66292 => (1,145,3),
        66255 => (3,152,6),
        69395 => (1,153,1),
        66274 => (1,153,8),
        69398 => (2,153,2),
        69410 => (5,137,2),
        66311 => (3,153,2),
        66314 => (1,146,3),
        66318 => (1,146,5),
        66322 => (1,154,2),
        66323 => (1,154,1),
        66335 => (1,154,3),
        66050 => (3,153,1),
        66337 => (3,148,1),
        66280 => (1,152,1),
        66282 => (2,212,2),
        _ => null
    };

    private static bool IsReceiptStation(QuestDef q)
    {
        if (ReceiptRoute(q.Id) is not { } route || q.NextSeq(0) != 1 || q.NextSeq(route.Seq) != (q.Id switch {69410=>6,69398=>3,66311 or 66337=>4,66314 or 66318 or 66323=>2,_=>255}) ||
            q.Step(route.Seq) is not { Type:"station-proof", Kills.Count:0 } step) return false;
        for(int i=1;i<route.Seq;i++)
            if(q.NextSeq(i)!=i+1 || q.Step(i)?.Type!=((q.Id,i) switch
                {
                    (66337,1) => "interact-eobj",
                    (66050 or 66337,2) => "instance-entry",
                    _ => "talk"
                })) return false;
        return q.Id switch
        {
            69410 => q.IssuerNpc==1006693 && q.ReceiverNpc==1007752 && q.Previous.SequenceEqual([66711]) &&
                q.Step(1)!.TargetNpcs.SequenceEqual([1007722]) && q.Step(2)!.TargetNpcs.SequenceEqual([1006273]) &&
                q.Step(3) is {Qty:2,TodoCounter:"UI8AL",TargetNpcs:[1006309,1006306]} && q.Step(4)!.TargetNpcs.SequenceEqual([1006305]) &&
                step.TargetEobjPlacements.SetEquals([(2002841,4500970)]) && q.NextSeq(6)==255 &&
                q.Step(6) is {Type:"talk",TargetNpcs:[1007738]} && q.Step(255) is {Type:"report",TargetNpcs:[1007752]},
            66280 => q.IssuerNpc==1000580 && q.ReceiverNpc==1000168 && q.Previous.SequenceEqual([66279]) &&
                QuestRules.ReportTrades && q.Step(255)?.ReportTradeNpc==1000168 && step.EmoteIds.SequenceEqual([22]) && step.TargetEobjPlacements.SetEquals([(2001957,4269047)]),
            66282 => q.IssuerNpc==1000168 && q.ReceiverNpc==1006688 && q.Previous.SequenceEqual([66280]) &&
                q.Step(1)!.TargetNpcs.SequenceEqual([1003785]),
            66337 => q.IssuerNpc==1006263 && q.ReceiverNpc==1006688 && q.Previous.SequenceEqual([66336]) &&
                q.Step(1)!.TargetEobjPlacements.SetEquals([(2001999,4273865)]) && q.InstanceCfcIds.SequenceEqual([6]) &&
                q.Step(2)!.DutyClearCfcId==6 && step.DutyClearCfcId==0 && q.NextSeq(4)==255 &&
                q.Step(4) is {Type:"talk"} manor && manor.TargetNpcs.SequenceEqual([1006263]),
            66050 => q.IssuerNpc==1000590 && q.ReceiverNpc==1000590 && q.Previous.SequenceEqual([69398]) &&
                q.Step(1)!.TargetNpcs.SequenceEqual([1000393]) && q.InstanceCfcIds.SequenceEqual([1]) &&
                q.Step(2)!.DutyClearCfcId==1 && step.DutyClearCfcId==0,
            66311 => q.IssuerNpc==1000332 && q.ReceiverNpc==1000332 && q.Previous.SequenceEqual([66310]) &&
                q.Step(1)!.TargetNpcs.SequenceEqual([1006219]) && q.Step(2)!.TargetNpcs.SequenceEqual([1000332]) &&
                step.TargetNpcs.SequenceEqual([1006679]) && q.NextSeq(4)==255 &&
                q.Step(4) is {Type:"talk"} rescued && rescued.TargetNpcs.SequenceEqual([1006679]),
            66322 => q.IssuerNpc==1006242 && q.ReceiverNpc==1006242 && q.Previous.SequenceEqual([69400]) &&
                step.TargetEobjPlacements.SetEquals([(2001982,4273283)]),
            66323 => q.IssuerNpc==1006241 && q.ReceiverNpc==1006241 && q.Previous.SequenceEqual([69400]) &&
                step.TargetEobjPlacements.SetEquals([(2001983,4273290)]) && q.NextSeq(2)==255 &&
                q.Step(2) is {Type:"interact-eobj",Qty:5,TodoCounter:"UI8AH"} rocks &&
                rocks.TargetEobjs.Count==5 && rocks.TargetEobjPlacements.SetEquals([(2001984,4273291),(2001985,4273292),
                    (2001986,4273293),(2001987,4273294),(2001988,4273296)]) &&
                QuestVars.Rule8(q,2) is { } sites && rocks.TargetEobjs.All(id=>sites.Target(id)!=null) &&
                QuestRules.ReportTrades && q.Step(255)?.ReportTradeNpc==1006241,
            66335 => q.IssuerNpc==1006240 && q.ReceiverNpc==1002780 && q.PreviousJoin=="all" &&
                q.Previous.Order().SequenceEqual([66322,66323]) && step.TargetNpcs.SequenceEqual([1007541]) &&
                QuestRules.ReportTrades && q.Step(255)?.ReportTradeNpc==1002780,
            66318 => q.IssuerNpc==1006215 && q.ReceiverNpc==1006215 && q.Previous.SequenceEqual([66314]) &&
                step.Qty==5 && step.TodoCounter=="UI8AH" && step.TargetNpcs.Order().SequenceEqual([1006225,1007616,1007617]) &&
                step.TargetEobjPlacements.SetEquals([(2001980,4272326),(2001981,4272327)]) &&
                q.NextSeq(2)==3 && q.Step(2) is {Type:"deliver-item"} trade && trade.TargetNpcs.SequenceEqual([1006215]) &&
                q.NextSeq(3)==255 && q.Step(3) is {Type:"quest-battle",QuestBattleId:58} encounter &&
                encounter.TargetNpcs.SequenceEqual([1006230]),
            66314 => q.IssuerNpc==1006226 && q.ReceiverNpc==1006215 && q.Previous.SequenceEqual([66313]) &&
                step.TargetNpcs.SequenceEqual([1006228]) && q.NextSeq(2)==255 &&
                q.Step(2) is {Type:"talk"} wilred && wilred.TargetNpcs.SequenceEqual([1006228]),
            69398 => q.IssuerNpc==1000590 && q.ReceiverNpc==1000590 && q.Previous.SequenceEqual([66274]) &&
                q.Step(1)!.TargetNpcs.SequenceEqual([1006199]) && step.TargetNpcs.SequenceEqual([1006201]) &&
                q.NextSeq(3)==4 && q.Step(3) is {Type:"talk"} chase && chase.TargetNpcs.SequenceEqual([1006201]) &&
                q.NextSeq(4)==255 && q.Step(4) is {Type:"quest-battle",QuestBattleId:13} qb && qb.TargetNpcs.SequenceEqual([1006203]),
            66274 => q.IssuerNpc==1000590 && q.ReceiverNpc==1000590 && q.Previous.SequenceEqual([66273]) &&
                step.Qty==5 && step.TodoCounter=="UI8AH" && step.TargetEobjPlacements.SetEquals(
                    [(2001949,4268899),(2001950,4268900),(2001951,4268901),(2001952,4268902),(2001953,4268903)]),
            69395 => q.IssuerNpc==1000590 && q.ReceiverNpc==1000590 && q.Previous.SequenceEqual([66261]) &&
                step.TargetNpcs.SequenceEqual([1002934]) && step.Qty==1 && step.TodoCounter=="UI8AL",
            66255 => q.IssuerNpc==1000580 && q.ReceiverNpc==1000580 && q.Previous.SequenceEqual([69394]) &&
                q.Step(1)!.TargetNpcs.Order().SequenceEqual([1000277,1000545,1000553,1000585]) &&
                QuestVars.Rule8(q,1) is {Kind:"shared", Targets.Count:4} interview &&
                interview.Targets.All(x=>x.Var=="UI8AL" && x.Threshold==4) &&
                q.Step(2)!.TargetNpcs.SequenceEqual([1000580]) && step.TargetEobjs.Order().SequenceEqual([2001918,2002280]),
            66292 => q.IssuerNpc==1006196 && q.ReceiverNpc==1006196 && q.Previous.SequenceEqual([66284]) &&
                QuestRules.ReportTrades && q.Step(255)?.ReportTradeNpc==1006196 &&
                step.TargetEobjPlacements.SetEquals([(2001965,4269998)]),
            66246 => q.IssuerNpc==1000540 && q.ReceiverNpc==1000540 && q.Previous.SequenceEqual([66245]) &&
                q.Step(1)!.TargetNpcs.SequenceEqual([1000766]) && step.TargetEobjPlacements.SetEquals([(2001902,4268415)]),
            66157 => q.IssuerNpc==1003929 && q.ReceiverNpc==1003929 && q.Previous.SequenceEqual([66156]) &&
                q.Step(1)!.TargetNpcs.SequenceEqual([1003976]) && step.TargetNpcs.SequenceEqual([1003975]),
            65843 => step.TargetEobjPlacements.SetEquals([(2000268,3505674)]),
            66039 => q.IssuerNpc == 1002061 && q.ReceiverNpc == 1002061 && q.Previous.SequenceEqual([65864]) &&
                step.TargetEobjPlacements.SetEquals([(2001368,3951891),(2001369,3951893),(2001735,4161181)]),
            66154 => q.IssuerNpc == 1003929 && q.ReceiverNpc == 1003929 && q.Previous.SequenceEqual([66046]) &&
                step.Qty == 3 && step.TodoCounter == "UI8AH" && step.TargetNpcs.Order().SequenceEqual([1003942,1003943,1003944]),
            _ => false
        };
    }

    internal static readonly Proof TavernProof=new(new Stage(1,1,69395,1,153),1,true,
        ActionKind.UseOnNpc,0,1002934,3767183,Item:2003006);

    public QuestOutcome TavernUse(Operation op,int npc,int instance,int item) =>
        store.Mutate(op,new {kind="tavern-use",op.CharacterId,npc,instance,item},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if ((npc,instance,item)!=(TavernProof.Target,TavernProof.Instance,TavernProof.Item) ||
                QRules().Catalog.Find(69395) is not {} q || !QuestRules.TavernReady(q) ||
                !log.Active.TryGetValue(69395,out var p) || p.Seq!=1 || log.Completed.Contains(69395) ||
                p.Station is not {History.Length:0} journal || p.Counters.GetValueOrDefault("UI8BH")!=1)
                return Refuse("interact",69395,"invalid-tavern-use");
            var result=ApplyStationProof(q,p,journal,TavernProof,"interact");
            // Retain this acceptance's proof across reloads until the report.
            if (result.Accepted) p.Station=journal with {History=[TavernProof]};
            return result;
        });

    public static bool SylphLetterEnabled
    {
        get
        {
            if (!QuestRules.ReportTrades || !QuestVars.On || !QuestVars.SeedOn ||
                Environment.GetEnvironmentVariable("OF_SYLPH_LETTER")!="1" ||
                Environment.GetEnvironmentVariable("OF_QUEST_EMOTE")!="1") return false;
            var ids=(Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")??"").Split(',',StringSplitOptions.TrimEntries);
            return ids.Contains("66280") && ids.Contains("66282");
        }
    }

    internal static bool SylphLetterReady(QuestDef q) => SylphLetterEnabled && q.IsTrial && IsReceiptStation(q) &&
        q.Trade==null && q.Rewards is {Gil:1201,OptionalItems.Count:0} && q.Id switch
        {
            66280=>q.Step(255) is {Type:"report",TargetNpcs:[1000168],ReportTradeNpc:1000168} &&
                q.Vars?.At(255)?.Items is [{EventItemId:2000596,Var:"UI8BH",Seed:1}] && q.Rewards.Items.Count==0,
            66282=>q.Step(2)?.ArrivalTerritory==212 && q.Step(255) is {Type:"report",TargetNpcs:[1006688],ReportTradeNpc:0} &&
                q.Rewards.Items is [{ItemId:30362,Count:33}],
            _=>false
        };

    internal static readonly Proof SylphLook=new(new Stage(1,10,66280,1,152),1,true,
        ActionKind.EmoteInRange,22,5010000,4323294);
    internal static readonly Proof SandsEnter=new(new Stage(1,11,66282,2,212),1,true,
        ActionKind.EnterTerritory,0,5020000,212);
    internal static readonly Proof SandsScene=new(SandsEnter.Context,2,true,ActionKind.SceneFinished,3,5020000,96);

    // These actions are dispatched by the host from an in-range emote, the
    // authoritative zone change/login, and the end of the Sands scene.
    public QuestOutcome SylphObjective(Operation op,string kind) =>
        store.Mutate(op,new {kind="sylph-objective",op.CharacterId,action=kind},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            int id=kind=="lookout" ? 66280 : 66282;
            if (QRules().Catalog.Find(id) is not {} q || !SylphLetterReady(q) ||
                !log.Active.TryGetValue(id,out var p) || p.Seq!=(id==66280 ? 1 : 2) ||
                p.Station is not {} journal || log.Completed.Contains(id))
                return Refuse(kind,id,"sylph-not-current");
            Proof? evidence=(kind,journal.History.Length) switch
            {
                ("lookout",0)=>SylphLook,
                ("arrival",0)=>SandsEnter,
                ("scene-finished",1) when journal.History[0]==SandsEnter=>SandsScene,
                _=>null
            };
            if (evidence is not {} proof) return Refuse(kind,id,"wrong-sylph-stage");
            var result=ApplyStationProof(q,p,journal,proof,kind);
            if (!result.Accepted || p.Seq!=255) return result;
            p.Station=journal with {History=[..journal.History,proof]};
            if (id==66280)
            {
                p.Counters.Remove("UI8AL");
                p.Counters["UI8BH"]=1;
            }
            return result with {Entry=QuestRules.View(id,p)};
        });

    public static bool ChaseEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        QuestRangeTable.SwitchOn && Environment.GetEnvironmentVariable("OF_QUEST_RANGE_FALLBACK")!="0" &&
        new[]{"OF_CHASE","OF_SCENES_NEW","OF_QUEST_EVENT_ENEMIES"}.All(k=>Environment.GetEnvironmentVariable(k)=="1") &&
        QuestBattlePrompt.ParseWire(Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")).Contains("69410");

    internal static bool ChaseReady(QuestDef q) => q.Id==69410 && q.IsTrial && ChaseEnabled && IsReceiptStation(q) &&
        q.Trade==null && q.Rewards is {Gil:2642,OptionalItems:[{ItemId:4521,Count:1},{ItemId:4522,Count:1},
            {ItemId:4525,Count:1},{ItemId:5824,Count:3}]};

    private static readonly Proof ChaseRange=new(new Stage(1,33,69410,5,137),1,true,ActionKind.EnterRange,0,5000000,8308399);
    internal static bool ChaseCleared(QuestProgress p) => p.Station is {History.Length:2} journal &&
        Project(ChaseRange.Context,journal.History,true) is {Supported:true,ThresholdReached:true};

    public QuestOutcome Chase(Operation op,string kind,int row,long life=0) =>
        store.Mutate(op,new {kind="chase",op.CharacterId,action=kind,row,life},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QRules().Catalog.Find(69410) is not {} q || !ChaseReady(q) ||
                !log.Active.TryGetValue(69410,out var p) || p.Seq!=5 || log.Completed.Contains(69410) ||
                p.Station is not {} journal)
                return Refuse(kind,69410,"chase-not-current");
            Proof? proof=(kind,row,journal.History.Length) switch
            {
                ("range",8308399,0) when life==0=>ChaseRange,
                ("event-enemy-kill",4500980,1) when life>0 && journal.History[0]==ChaseRange=>
                    new Proof(ChaseRange.Context,2,true,ActionKind.Defeat,1,320,4500980,687,Life:life),
                _=>null
            };
            return proof is {} action ? ApplyStationProof(q,p,journal,action,kind) : Refuse(kind,69410,"invalid-chase-proof");
        });

    public static bool JoinEnabled => FloatingEnabled && Environment.GetEnvironmentVariable("OF_QUEST_RANGE_FALLBACK")=="1" &&
        QuestBattlePrompt.ParseWire(Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")).Contains("66335");

    internal static bool JoinReady(QuestDef q) => q.Id==66335 && q.IsTrial && JoinEnabled && IsReceiptStation(q) &&
        q.Step(1)?.TargetEobjs.Count==0 && q.Trade==null && q.Vars?.At(255)?.Items is [{EventItemId:2000861,Var:"UI8BH",Seed:1}];

    private static readonly Proof JoinRange=new(new Stage(1,32,66335,1,154),1,true,ActionKind.EnterRange,0,5000000,4299594);
    internal static bool JoinRecovered(QuestProgress p) => p.Station is {History.Length:3} journal &&
        Project(JoinRange.Context,journal.History,true) is {Supported:true,ThresholdReached:true};

    // ACTOR1 is the recovery target. The scenery object has an explicit IsTargetingPossible=false.
    public QuestOutcome JoinEvidence(Operation op,string kind,int row,long life=0) =>
        store.Mutate(op,new {kind="join-evidence",op.CharacterId,action=kind,row,life},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QRules().Catalog.Find(66335) is not {} q || !JoinReady(q) ||
                !log.Active.TryGetValue(66335,out var p) || p.Seq!=1 || log.Completed.Contains(66335) ||
                p.Station is not {} journal || p.Counters.GetValueOrDefault("UI8BH")!=0)
                return Refuse(kind,66335,"join-not-current");
            Proof? proof=(kind,row,journal.History.Length) switch
            {
                ("range",4299594,0) when life==0=>JoinRange,
                ("event-enemy-kill",4299601,1) when life>0=>
                    new Proof(JoinRange.Context,2,true,ActionKind.Defeat,1,182,row,207,Life:life),
                ("talk",4300021,2) when life==0 && p.Counters.GetValueOrDefault("UI8AL")==1=>
                    new Proof(JoinRange.Context,3,true,ActionKind.Recover,2,1007541,row,Item:2000861,Life:journal.History[1].Life),
                _=>null
            };
            return proof is {} action ? ApplyStationProof(q,p,journal,action,kind) : Refuse(kind,66335,"invalid-join-proof");
        });

    public static bool ManorEnabled => QuestRules.ReportTrades && QuestVars.On && QuestVars.SeedOn &&
        new[]{"OF_DUTY_MANOR_TRIAL","OF_DUTY","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN"}
            .All(k=>Environment.GetEnvironmentVariable(k)=="1") && Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")!="0" &&
        QuestBattlePrompt.ParseWire(Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")).IsSupersetOf(["66336","66337"]);

    internal static bool ManorReady(QuestDef q) => q.Id==66337 && q.IsTrial && ManorEnabled && IsReceiptStation(q) &&
        q.Step(3)?.ArrivalTerritory==148 && q.Step(255) is {Type:"report",TargetNpcs:[1006688],ReportTradeNpc:0} &&
        q.Trade==null && q.Rewards is {Gil:0,OptionalItems.Count:0};

    // Local instance numbers restart at one. The unique operation id ties each
    // registration to the active journal even on a withdraw/requeue or reaccept.
    public void RegisterManor(Operation op,DutySession s)
    {
        if (!s.ManorBound || s.Phase!=DutyPhase.Registered || s.Instance<=0) return;
        bool bound=store.Mutate(op,new {kind="manor-registration",op.CharacterId,s.Instance},state =>
        {
            var log=LogOf(Own(state,op));
            if (QRules().Catalog.Find(66337) is not {} q || !ManorReady(q) ||
                log.Active.GetValueOrDefault(66337) is not {Seq:2,Station.History.Length:0} p) return false;
            p.ManorRun=op.Id;
            return true;
        });
        if (bound) s.ManorRegistration=op.Id;
    }

    private static bool ManorClear(QuestProgress p,DutySession? session) =>
        session is {ManorBound:true,Phase:DutyPhase.Cleared,Instance:>0,ManorRegistration:not null} &&
        session.BossesDown.Contains(422) && p.ManorRun==session.ManorRegistration && p.Station is {History.Length:0};

    public bool ManorReturn(Operation op,DutySession s) =>
        store.Mutate(op,new {kind="manor-return",op.CharacterId,s.Instance,s.ManorRegistration},state =>
        {
            var log=LogOf(Own(state,op));
            if (log.Active.GetValueOrDefault(66337) is not {Seq:3,ManorCleared:true,ManorReturned:false} p || !ManorClear(p,s))
                return false;
            return p.ManorReturned=true;
        });

    internal static readonly Proof ManorProof=new(new Stage(1,9,66337,3,148),1,true,
        ActionKind.SceneFinished,4,5020000,1040);

    public QuestOutcome ManorScene(Operation op,string? clearedAtLogin) =>
        store.Mutate(op,new {kind="manor-scene",op.CharacterId,clearedAtLogin},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QRules().Catalog.Find(66337) is not {} q || !ManorReady(q) || log.Completed.Contains(66337) ||
                log.Active.GetValueOrDefault(66337) is not {Seq:3,ManorCleared:true,ManorRun:not null,Station:{History.Length:0} journal} p ||
                (!p.ManorReturned && p.ManorRun!=clearedAtLogin))
                return Refuse("scene-finished",66337,"manor-return-required");
            var result=ApplyStationProof(q,p,journal,ManorProof,"scene-finished");
            if (result.Accepted)
            {
                p.ManorReturned=true;
                p.Station=journal with {History=[ManorProof]};
            }
            return result;
        });

    public static bool TotoEnabled => Environment.GetEnvironmentVariable("OF_DUTY_TOTO_TRIAL")=="1" &&
        Environment.GetEnvironmentVariable("OF_DUTY")=="1" && Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")!="0" &&
        Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        (Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")??"").Split(',',StringSplitOptions.TrimEntries).Contains("66050");

    internal static bool TotoReady(QuestDef q) => q.Id==66050 && q.IsTrial && TotoEnabled && IsReceiptStation(q) &&
        q.Step(3)?.ArrivalTerritory==153 && q.Step(255) is {Type:"report",TargetNpcs:[1000590],ReportTradeNpc:0} &&
        q.Trade==null && q.Rewards is {Gil:3032,OptionalItems:[{ItemId:3057,Count:1},{ItemId:3060,Count:1},
            {ItemId:3062,Count:1},{ItemId:5825,Count:1}]};

    // Local instance numbers restart at one. The unique operation id ties each
    // registration to the active journal even on a withdraw/requeue or reaccept.
    public void RegisterToto(Operation op,DutySession s)
    {
        if (!s.TotoBound || s.Phase!=DutyPhase.Registered || s.Instance<=0) return;
        bool bound=store.Mutate(op,new {kind="toto-registration",op.CharacterId,s.Instance},state =>
        {
            var log=LogOf(Own(state,op));
            if (QRules().Catalog.Find(66050) is not {} q || !TotoReady(q) ||
                log.Active.GetValueOrDefault(66050) is not {Seq:2,Station.History.Length:0} p) return false;
            p.TotoRun=op.Id;
            return true;
        });
        if (bound) s.TotoRegistration=op.Id;
    }

    private static bool TotoClear(QuestProgress p,DutySession? session) =>
        session is {TotoBound:true,Phase:DutyPhase.Cleared,Instance:>0,TotoRegistration:not null} &&
        session.BossesDown.Contains(444) && p.TotoRun==session.TotoRegistration && p.Station is {History.Length:0};

    public bool TotoReturn(Operation op,DutySession s) =>
        store.Mutate(op,new {kind="toto-return",op.CharacterId,s.Instance,s.TotoRegistration},state =>
        {
            var log=LogOf(Own(state,op));
            if (log.Active.GetValueOrDefault(66050) is not {Seq:3,TotoCleared:true,TotoReturned:false} p || !TotoClear(p,s))
                return false;
            return p.TotoReturned=true;
        });

    internal static readonly Proof TotoProof=new(new Stage(1,9,66050,3,153),1,true,
        ActionKind.SceneFinished,4,5020000,1039);

    public QuestOutcome TotoScene(Operation op,string? clearedAtLogin) =>
        store.Mutate(op,new {kind="toto-scene",op.CharacterId,clearedAtLogin},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QRules().Catalog.Find(66050) is not {} q || !TotoReady(q) || log.Completed.Contains(66050) ||
                log.Active.GetValueOrDefault(66050) is not {Seq:3,TotoCleared:true,TotoRun:not null,Station:{History.Length:0} journal} p ||
                (!p.TotoReturned && p.TotoRun!=clearedAtLogin))
                return Refuse("scene-finished",66050,"toto-return-required");
            var result=ApplyStationProof(q,p,journal,TotoProof,"scene-finished");
            if (result.Accepted)
            {
                p.TotoReturned=true;
                p.Station=journal with {History=[TotoProof]};
            }
            return result;
        });

    public static bool FloatingEnabled => QuestRules.ReportTrades && QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        new[]{"OF_FLOATING","OF_QUEST_EVENT_ENEMIES","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN"}
            .All(k=>Environment.GetEnvironmentVariable(k)=="1") &&
        QuestBattlePrompt.ParseWire(Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")).IsSupersetOf(["66322","66323"]);

    internal static bool FloatingReady(QuestDef q) => FloatingEnabled && q.IsTrial && q.Id is 66322 or 66323 &&
        IsReceiptStation(q) && q.Trade==null && q.Rewards is {Gil:1320,OptionalItems.Count:0} &&
        (q.Id==66322 || q.Vars?.At(1)?.Items is [{EventItemId:2000616,Var:"UI8BH",Seed:1}] &&
            q.Vars?.At(2)?.Items is [{EventItemId:2000616,Var:"UI8DH",Seed:0},{EventItemId:2000617,Var:"UI8DL",Seed:0,PerCredit:1}] &&
            q.Vars?.At(255)?.Items is [{EventItemId:2000616,Var:"UI8BH",Seed:0},{EventItemId:2000617,Var:"UI8BL",Seed:5}]);

    private static readonly Proof FloatingSearch=new(new Stage(1,31,66322,1,154),1,true,ActionKind.Search,0,2001982,4273283);
    internal static readonly Proof FloatingRock=new(new Stage(1,31,66323,1,154),1,true,ActionKind.UseOnObject,0,2001983,4273290,Item:2000616);
    internal static bool FloatingCleared(int id,QuestProgress p) => p.Station is {} journal &&
        Project(id==66322 ? FloatingSearch.Context : FloatingRock.Context,journal.History,true) is {Supported:true,ThresholdReached:true};

    public QuestOutcome Floating(Operation op,int id,string kind,int row,int item=0,long life=0) =>
        store.Mutate(op,new {kind="floating",op.CharacterId,id,action=kind,row,item,life},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QRules().Catalog.Find(id) is not {} q || !FloatingReady(q) ||
                !log.Active.TryGetValue(id,out var p) || p.Seq!=1 || log.Completed.Contains(id) || p.Station is not {} journal)
                return Refuse(kind,id,"floating-not-current");
            Proof? proof=(id,kind,row,item,journal.History.Length) switch
            {
                (66322,"interact",4273283,0,0) when life==0=>FloatingSearch,
                (66323,"interact",4273290,2000616,0) when life==0 && p.Counters.GetValueOrDefault("UI8BH")==1=>FloatingRock,
                (66322,"event-enemy-kill",4285321,0,1) when life>0 && journal.History[0]==FloatingSearch=>
                    new Proof(FloatingSearch.Context,2,true,ActionKind.Defeat,1,1899,4285321,1985,Life:life),
                _=>null
            };
            return proof is {} action ? ApplyStationProof(q,p,journal,action,kind) : Refuse(kind,id,"invalid-floating-proof");
        });

    internal static bool WilredReady(QuestDef q) => q.Id==66318 && q.IsTrial && QuestBattlePrompt.WilredTrial &&
        IsReceiptStation(q) && q.Trade==null && q.NextSeq(3)==255 && q.Step(255) is {Type:"report",TargetNpcs:[1006215]} &&
        q.Rewards.OptionalItems.Count==4;

    private static readonly Stage WilredStage=new(1,15,66318,1,146);
    internal static bool WilredClues(QuestProgress p) => p.Station is {History.Length:5} journal &&
        Project(WilredStage,journal.History,true) is {Supported:true,ThresholdReached:true,Seen:31};

    public QuestOutcome WilredClue(Operation op,string kind,int slot,int target,int row) =>
        store.Mutate(op,new {kind="wilred-clue",op.CharacterId,action=kind,slot,target,row},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QRules().Catalog.Find(66318) is not {} q || !WilredReady(q) ||
                !log.Active.TryGetValue(66318,out var p) || p.Seq!=1 || log.Completed.Contains(66318) ||
                p.Station is not {History.Length:<5} journal || (kind,slot) is not (("talk",0 or 1 or 2) or ("interact",3 or 4)))
                return Refuse(kind,66318,"wilred-not-current");
            return ApplyStationProof(q,p,journal,new(WilredStage,journal.History.Length+1,true,
                slot<3?ActionKind.Talk:ActionKind.Recover,slot,target,row,Item:slot switch {3=>2000974,4=>2000973,_=>0}),kind);
        });

    public static bool AmbushEnabled => QuestRules.ReportTrades && QuestVars.On && QuestVars.SeedOn &&
        Environment.GetEnvironmentVariable("OF_QUEST_VARS_COMPLETE")!="first" &&
        Environment.GetEnvironmentVariable("OF_AMBUSH")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES")=="1" &&
        (Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")??"").Split(',',StringSplitOptions.TrimEntries) is var ids &&
        ids.Contains("66311") && ids.Contains("66314");

    internal static bool AmbushReady(QuestDef q) => q.IsTrial && AmbushEnabled && IsReceiptStation(q) &&
        q.Trade==null && q.Step(255) is {Type:"report",ReportTradeNpc:0} && q.Id switch
        {
            66311=>q.Rewards.OptionalItems.Count==3,
            66314=>q.Rewards.OptionalItems.Count==4,
            _=>false
        };

    private static Stage AmbushStage(int id)=>id==66311 ? new(1,13,66311,3,153) : new(1,14,66314,1,146);

    internal static bool AmbushCleared(int id,StationJournal? journal) => journal!=null &&
        Project(AmbushStage(id),journal.History,true) is {Supported:true,ThresholdReached:true};

    private static int AmbushRemaining(int id,StationJournal? journal)
    {
        if (journal==null || Project(AmbushStage(id),journal.History,true) is not {Supported:true,ThresholdReached:false})
            return 0;
        return (id==66311 ? 1 : 3) & ~AmbushMask(journal);
    }

    internal static int AmbushMask(StationJournal journal) =>
        journal.History.Where(h=>h.Kind==ActionKind.Defeat).Aggregate(0,(mask,h)=>mask|h.Slot);

    public QuestOutcome Ambush(Operation op,int id,string kind,int row,int name=0,long life=0) =>
        store.Mutate(op,new {kind="ambush",op.CharacterId,id,action=kind,row,name,life},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            var stage=AmbushStage(id);
            if (QRules().Catalog.Find(id) is not {} q || !AmbushReady(q) || !log.Active.TryGetValue(id,out var p) ||
                p.Seq!=stage.Sequence || log.Completed.Contains(id) || p.Station is not {} journal)
                return Refuse(kind,id,"ambush-not-current");
            if (kind=="talk" && journal.History.Length==0 && life==0 && name==0)
                return ApplyStationProof(q,p,journal,new(stage,1,true,ActionKind.Talk,0,id==66311?1006679:1006228,row),kind);
            var slot=row==4279874 ? 2 : 1;
            if (kind!="event-enemy-kill" || life<=0 || life>long.MaxValue/2 || (AmbushRemaining(id,journal)&slot)==0)
                return Refuse(kind,id,"invalid-ambush-proof");
            // FieldWorld restarts its suffix counter at login. Encode the placement
            // slot as well so the survivor's first life cannot alias its sibling.
            var identity=(life-1)*2+slot;
            return ApplyStationProof(q,p,journal,new(stage,journal.History.Length+1,true,ActionKind.Defeat,
                slot,id==66311?1909:2256+slot,row,name,Life:identity),kind);
        });

    internal static bool PursuitReady(QuestDef q) => q.Id==69398 && q.IsTrial &&
        QuestBattlePrompt.PursuitTrial && IsReceiptStation(q) && q.Trade==null &&
        q.Step(255) is {Type:"report",TargetNpcs:[1000590],ReportTradeNpc:0} &&
        q.Rewards is {Gil:238,OptionalItems.Count:0};

    internal static bool PursuitGuard(StationJournal? journal) => journal is {History.Length:2} &&
        Project(new Stage(1,9,69398,2,153),journal.History,true) is {Supported:true,ThresholdReached:true};

    public QuestOutcome Pursuit(Operation op,string kind,int row,int name=0,long life=0) =>
        store.Mutate(op,new {kind="pursuit",op.CharacterId,action=kind,row,name,life},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QRules().Catalog.Find(69398) is not {} q || !PursuitReady(q) ||
                !log.Active.TryGetValue(69398,out var p) || p.Seq!=2 || log.Completed.Contains(69398) ||
                p.Station is not {History.Length:<2} journal)
                return Refuse(kind,69398,"pursuit-not-current");
            var stage=new Stage(1,9,69398,2,153);
            Proof? proof=(kind,journal.History.Length,row,name) switch
            {
                ("talk",0,4250811,0) when life==0 => new Proof(stage,1,true,ActionKind.Talk,0,1006201,row),
                ("event-enemy-kill",1,4293402,59) when life>0 => new Proof(stage,2,true,ActionKind.Defeat,1,62,row,name,Life:life),
                _=>null
            };
            return proof is {} accepted ? ApplyStationProof(q,p,journal,accepted,kind)
                : Refuse(kind,69398,"invalid-pursuit-proof");
        });

    public static bool SurveyEnabled => QuestVars.On && QuestVars.SeedOn &&
        new[]{"OF_SURVEY","OF_SCENES_NEW","OF_QUEST_EVENT_ENEMIES","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN"}
            .All(k=>Environment.GetEnvironmentVariable(k)=="1");

    internal static bool SurveyReady(QuestDef q) => SurveyEnabled && q.IsTrial && q.Id==66274 &&
        IsReceiptStation(q) && q.Step(255) is {Type:"report",TargetNpcs:[1000590],ReportTradeNpc:0} &&
        q.Trade==null && q.Rewards.OptionalItems is
            [{ItemId:3347,Count:1},{ItemId:3345,Count:1},{ItemId:3343,Count:1},{ItemId:5825,Count:1}];

    // The first search is paired with the nearest lone enemy, the second
    // with the pair. The timing is a trial assumption, not a sheet field.
    private static readonly (int Row,int Base,int Name,string Label,int Level,double X,double Y,double Z,double Yaw)[] SurveyGroup=[
        (4278548,55,57,"\u7b2c\u4e09\u5927\u968a\u5341\u592b\u9577",23,-142.897,12.557,-135.642,0),
        (4278551,61,58,"\u7b2c\u4e09\u5927\u968a\u7e69\u9b25\u58eb",22,59.03,13.049,-30.984,1.9666),
        (4278555,64,61,"\u7b2c\u4e09\u5927\u968a\u65d7\u624b",21,64.878,13.533,-24.776,2.9386)];

    public QuestOutcome Survey(Operation op,string kind,int row,int name=0,long life=0) =>
        store.Mutate(op,new {kind="survey",op.CharacterId,action=kind,row,name,life},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QRules().Catalog.Find(66274) is not {} q || !SurveyReady(q) ||
                !log.Active.TryGetValue(66274,out var p) || p.Seq!=1 || log.Completed.Contains(66274) ||
                p.Station is not {History.Length:<8} journal)
                return Refuse(kind,66274,"survey-not-current");
            var stage=new Stage(1,1,66274,1,153);
            int n=journal.History.Length+1;
            int slot=Array.FindIndex(SurveyGroup,x=>x.Row==row);
            Proof? proof=kind switch
            {
                "interact" when row is >=4268899 and <=4268903 && name==0 && life==0 =>
                    new Proof(stage,n,true,ActionKind.Search,row-4268899,2001949+(row-4268899),row),
                "event-enemy-kill" when slot>=0 && name==SurveyGroup[slot].Name && life is >0 and <=uint.MaxValue =>
                    new Proof(stage,n,true,ActionKind.Defeat,slot,SurveyGroup[slot].Base,row,name,Life:((long)row<<32)|life),
                _=>null
            };
            return proof is {} accepted ? ApplyStationProof(q,p,journal,accepted,kind)
                : Refuse(kind,66274,"invalid-survey-proof");
        });

    internal static bool SurveyComplete(StationJournal? station) =>
        station is {History.Length:8} && Project(new Stage(1,1,66274,1,153),station.History,true) is
            {Supported:true,ThresholdReached:true};

    public static bool SupplyEnabled => QuestRules.ReportTrades && QuestVars.On && QuestVars.SeedOn &&
        QuestVars.CompleteAll && QuestRangeTable.SwitchOn &&
        new[]{"OF_SUPPLY","OF_QUEST_EVENT_ENEMIES","OF_QUEST_RANGE_FALLBACK","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN"}
            .All(k=>Environment.GetEnvironmentVariable(k)=="1");

    private static bool SupplyReady(QuestDef q) => SupplyEnabled && q.IsTrial && q.Id==66255 &&
        IsReceiptStation(q) && q.Step(255)?.ReportTradeNpc==1000580 && q.Trade==null &&
        q.Vars?.At(255)?.Items is [{EventItemId:2000578,Var:"UI8BH",Seed:1}] &&
        q.Rewards.OptionalItems is [{ItemId:4552,Count:3},{ItemId:4555,Count:3}];

    // TC Level placements and the four legacyQuest levels at the forest clearing.
    private static readonly (int Row,string Name,int Level,double X,double Y,double Z,double Yaw)[] SupplyGroup=[
        (4278151,"第三大隊繩鬥士",22,-103.159,-8.253,261.121,-2.518),
        (4278153,"第三大隊騎士",21,-103.18,-8.041,257.142,-2.8806),
        (4278162,"第三大隊拳鬥士",21,-94.085,-8.205,257.881,-1.8452),
        (4278167,"第三大隊旗手",21,-107.848,-8.352,265.225,-2.6733)];

    public QuestOutcome Supply(Operation op,string kind,int row,int name=0,long life=0) =>
        store.Mutate(op,new {kind="supply",op.CharacterId,action=kind,row,name,life},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QRules().Catalog.Find(66255) is not {} q || !SupplyReady(q) ||
                !log.Active.TryGetValue(66255,out var p) || p.Seq!=3 || log.Completed.Contains(66255) ||
                p.Station is not {History.Length:<6} journal)
                return Refuse(kind,66255,"supply-not-current");
            var stage=new Stage(1,1,66255,3,152);
            int n=journal.History.Length+1;
            int slot=Array.FindIndex(SupplyGroup,x=>x.Row==row);
            Proof? proof=(kind,n,row) switch
            {
                ("range",1,4289786)=>new Proof(stage,1,true,ActionKind.EnterRange,0,0,row),
                // Field sessions can restart their local spawn serial. Namespace by placement.
                ("event-enemy-kill",>=2 and <=5,_) when slot>=0 && name==58+slot && life is >0 and <=uint.MaxValue =>
                    new Proof(stage,n,true,ActionKind.Defeat,slot,1895+slot,row,name,Life:((long)row<<32)|life),
                ("interact",6,4268643) when p.Counters.GetValueOrDefault("UI8AL")==4 =>
                    new Proof(stage,6,true,ActionKind.Recover,0,2001918,row,Item:2000578),
                _=>null
            };
            return proof is {} accepted ? ApplyStationProof(q,p,journal,accepted,kind)
                : Refuse(kind,66255,"invalid-supply-proof");
        });

    public static bool BeaconEnabled => QuestRules.ReportTrades && QuestVars.On && QuestVars.SeedOn &&
        new[]{"OF_BEACON","OF_QUEST_EVENT_ENEMIES","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN"}
            .All(k=>Environment.GetEnvironmentVariable(k)=="1") &&
        (Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")??"").Split(',',StringSplitOptions.TrimEntries).Contains("66292");

    internal static bool BeaconReady(QuestDef q) => BeaconEnabled && q.IsTrial && q.Id==66292 &&
        IsReceiptStation(q) && q.Step(255) is {Type:"report",ReportTradeNpc:1006196} &&
        q.Trade==null && q.Rewards is {Gil:1516,OptionalItems.Count:0} &&
        q.Vars?.At(1)?.Items is [{EventItemId:2000604,Var:"UI8BH"},{EventItemId:2000935,Var:"UI8BL"}] &&
        q.Vars?.At(255)?.Items is [{EventItemId:2000935,Var:"UI8BH",Seed:1}];

    internal static readonly Proof IgniteBeacon=new(new Stage(1,12,66292,1,145),1,true,
        ActionKind.Ignite,0,2001965,4269998,Item:2000604);

    internal static bool BeaconRecovered(QuestProgress p) => p.Station is {History.Length:3} journal &&
        Project(IgniteBeacon.Context,journal.History,true) is {Supported:true,ThresholdReached:true};

    // The trial auto-loots the amulet. Keep death and recovery atomic and
    // replay the same placement and life at handover, even after a restart.
    public QuestOutcome Beacon(Operation op,string kind,int row,long life=0) =>
        store.Mutate(op,new {kind="beacon",op.CharacterId,action=kind,row,life},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QRules().Catalog.Find(66292) is not {} q || !BeaconReady(q) ||
                !log.Active.TryGetValue(66292,out var p) || p.Seq!=1 || log.Completed.Contains(66292) ||
                p.Station is not {} journal || p.Counters.GetValueOrDefault("UI8BL")!=0)
                return Refuse(kind,66292,"beacon-not-current");
            if (kind=="interact" && row==IgniteBeacon.Instance && life==0 && journal.History.Length==0 &&
                p.Counters.GetValueOrDefault("UI8BH")==1)
                return ApplyStationProof(q,p,journal,IgniteBeacon,kind);
            if (kind!="event-enemy-kill" || row!=4279981 || life<=0 || journal.History is not [var ignition] ||
                ignition!=IgniteBeacon || p.Counters.GetValueOrDefault("UI8BH")!=0)
                return Refuse(kind,66292,"invalid-beacon-proof");
            var kill=new Proof(IgniteBeacon.Context,2,true,ActionKind.Defeat,1,363,row,1997,Life:life);
            return ApplyStationProof(q,p,journal with {History=[ignition,kill]},
                kill with {Ordinal=3,Kind=ActionKind.Recover,Item=2000935},kind);
        });

    public static bool MilkrootEnabled => QuestRules.ReportTrades && QuestVars.On && QuestVars.SeedOn &&
        new[]{"OF_MILKROOT","OF_QUEST_EVENT_ENEMIES","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN"}
            .All(k=>Environment.GetEnvironmentVariable(k)=="1");

    private static bool MilkrootReady(QuestDef q) => MilkrootEnabled && q.IsTrial && q.Id==66246 &&
        IsReceiptStation(q) && q.Step(255)?.ReportTradeNpc==1000540 &&
        q.Vars?.At(2)?.Items is [{EventItemId:2000571,Var:"UI8BH",Seed:1},{EventItemId:2000831,Var:"UI8BL",Seed:0}] &&
        q.Vars?.At(255)?.Items is [{EventItemId:2000571,Var:"UI8BH",Seed:0},{EventItemId:2000831,Var:"UI8BL",Seed:1}];

    // Only the field's death callback can supply a life. Record defeat and the
    // inferred automatic recovery atomically, never leave an uncollectable corpse.
    public QuestOutcome Milkroot(Operation op,string kind,int row,long life=0) =>
        store.Mutate(op,new {kind="milkroot",op.CharacterId,action=kind,row,life},state =>
        {
            var log=LogOf(Own(state,op));
            if (QRules().Catalog.Find(66246) is not {} q || !MilkrootReady(q) ||
                !log.Active.TryGetValue(66246,out var p) || p.Seq!=2 || log.Completed.Contains(66246) ||
                p.Station is not {} journal || p.Counters.GetValueOrDefault("UI8BL")!=0)
                return Refuse(kind,66246,"milkroot-not-current");
            var stage=new Stage(1,1,66246,2,152);
            if(kind=="interact" && row==4268415 && life==0 && journal.History.Length==0 &&
                p.Counters.GetValueOrDefault("UI8BH")==1)
                return ApplyStationProof(q,p,journal,new Proof(stage,1,true,ActionKind.ApplyLiquid,0,2001902,row,Item:2000571),kind);
            if(kind!="event-enemy-kill" || row!=4277224 || life<=0 || journal.History.Length!=1 ||
                p.Counters.GetValueOrDefault("UI8BH")!=0)
                return Refuse(kind,66246,"invalid-milkroot-proof");
            var kill=new Proof(stage,2,true,ActionKind.Defeat,1,33,row,33,Life:life);
            return ApplyStationProof(q,p,journal with {History=[..journal.History,kill]},
                kill with {Ordinal=3,Kind=ActionKind.Recover,Item=2000831},kind);
        });

    private static bool CampReady => Environment.GetEnvironmentVariable("OF_QUEST_RANGE")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES")=="1" &&
        Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1";

    public QuestOutcome CampRescue(Operation op,string kind,int row,int name=0) =>
        store.Mutate(op,new {kind,op.CharacterId,row,name},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (!CampReady || QRules().Catalog.Find(66157) is not {IsTrial:true} q || !IsReceiptStation(q) ||
                !log.Active.TryGetValue(66157,out var p) || p.Seq!=2 || log.Completed.Contains(66157) ||
                p.Station is not {History.Length:<4} journal) return Refuse(kind,66157,"camp-not-ready");
            var context=new Stage(1,1,66157,2,145);
            int n=journal.History.Length+1;
            Proof? proof=(kind,row,name) switch
            {
                ("range",4102016,0)=>new Proof(context,n,true,ActionKind.EnterRange,0,0,row),
                ("event-enemy-kill",4102012,1218) or ("event-enemy-kill",4102013,1219)=>
                    new Proof(context,n,true,ActionKind.Defeat,1+row-4102012,18+row-4102012,row,name,Life:row),
                ("talk",4102002,0)=>new Proof(context,n,true,ActionKind.Rescue,3,1003975,row),
                _=>null
            };
            return proof is {} accepted ? ApplyStationProof(q,p,journal,accepted,kind)
                : Refuse(kind,66157,"invalid-camp-proof");
        });

    // Actor inspection, not a kill or an area marker, is the sole source of recovery
    // credit. Build each proof against the current acceptance inside the transaction.
    public QuestOutcome RecoverSite(Operation op,int npc,int instance) =>
        store.Mutate(op,new {kind="recover-site",op.CharacterId,npc,instance},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QRules().Catalog.Find(66154) is not {IsTrial:true} q || !IsReceiptStation(q) ||
                !QuestRules.ReportTrades || !log.Active.TryGetValue(66154,out var p) || p.Seq!=1 ||
                p.Station is not {History.Length:<3} journal || log.Completed.Contains(66154))
                return Refuse("talk",66154,"recovery-not-current");
            var context=new Stage(1,1,66154,1,145);
            var proof=new Proof(context,journal.History.Length+1,true,ActionKind.Recover,
                npc-1003942,npc,instance,Item:2000399);
            return ApplyStationProof(q,p,journal,proof,"talk");
        });

    // The two Level placements belong to the ambush, not the three-body objective.
    // Retain the exact defeat rows across reconnects until the step ends.
    public QuestOutcome RecoveryDefeat(Operation op,int row,int name) =>
        store.Mutate(op,new {kind="recovery-defeat",op.CharacterId,row,name},state =>
        {
            var log=LogOf(Own(state,op));
            if (QRules().Catalog.Find(66154) is not {IsTrial:true} q || !IsReceiptStation(q) ||
                !log.Active.TryGetValue(66154,out var p) || p.Seq!=1 || p.Station==null ||
                name!=1177 || row is not (4100865 or 4100866) || !(p.Credited??=[]).Add(row))
                return Refuse("event-enemy-kill",66154,"wrong-recovery-actor");
            return new QuestOutcome("event-enemy-kill",66154,true,null,QuestRules.View(66154,p),false,false,null,[],p.Slot);
        });

    public QuestOutcome QuestStationReceipt(Operation op, int questId)
    {
        const string kind = "station-receipt";
        if (questId is 66050 or 66246 or 66255 or 66274 or 66280 or 66282 or 66292 or 66311 or 66314 or 66318 or 66322 or 66323 or 66335 or 66337 or 69398 or 69410 && QRules().Catalog.Find(questId)?.IsTrial==true)
            return Refuse(kind,questId,"field-result-required");
        if (ReceiptRoute(questId) is not { } route || stationRead?.Invoke(op,questId) is not { } receipt ||
            receipt.Owner != op.OwnerId || receipt.Character != op.CharacterId ||
            receipt.Evidence.Context.Quest != questId || receipt.Evidence.Context.Sequence != route.Seq ||
            receipt.Evidence.Context.Zone != route.Zone)
            return Refuse(kind,questId,"missing-station-receipt");

        return store.Mutate(op,new {kind,op.CharacterId,questId,receipt},state =>
        {
            var career = Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log = LogOf(career);
            if (!log.Active.TryGetValue(questId,out var p) || p.Seq != receipt.Evidence.Context.Sequence ||
                p.Station is not { History: not null } journal || journal.History.Length >= route.Max ||
                journal.Acceptance != receipt.Acceptance || log.Completed.Contains(questId) ||
                QRules().Catalog.Find(questId) is not { } q || !IsReceiptStation(q))
                return Refuse(kind,questId,"station-not-current");

            return ApplyStationProof(q,p,journal,receipt.Evidence,kind);
        });
    }

    private static QuestOutcome ApplyStationProof(QuestDef q,QuestProgress p,StationJournal journal,Proof evidence,string kind)
    {
        int questId=q.Id;
        Proof[] history = [..journal.History, evidence];
        var result = Project(evidence.Context,history,true);
        if (!result.Supported || (questId == 65843 && !result.PlacedOre))
            return Refuse(kind,questId,"invalid-station-proof");

        // No item deduction or spawn inferred. Only confirmed recoveries count toward the trade.
        p.Station = journal with { History = history };
        if (questId is not (66157 or 66255 or 69398 or 66050 or 66337 or 66282 or 66311 or 66314)) p.Counters["UI8AL"] = result.AL;
        if (questId is 66274 or 66318)
        {
            p.Counters["UI8BH"] = result.BH;
            p.Counters["UI8BL"] = result.BL;
            p.Counters["UI8AH"] = System.Numerics.BitOperations.PopCount((uint)result.Seen);
        }
        if (questId == 66318)
        {
            p.Counters["UI8CH"] = (result.Seen>>3)&1;
            p.Counters["UI8CL"] = (result.Seen>>4)&1;
            if(q.IsTrial)
            {
                p.Counters["UI8DH"]=p.Counters["UI8CL"]; // dagger
                p.Counters["UI8DL"]=p.Counters["UI8CH"]; // map
            }
        }
        if (questId == 66246) p.Counters["UI8BH"] = result.BH;
        if (questId==66292 && q.IsTrial) p.Counters["UI8BH"]=0;
        // Scene 8 checks UI8AL < 4. The four interviews in stage 1 used the same nibble.
        if (questId==66255 && q.IsTrial) p.Counters["UI8AL"]=history.Count(h=>h.Kind==ActionKind.Defeat);
        if (questId==66157 && q.IsTrial) p.Counters["UI8BL"]=history.Count(h=>h.Kind==ActionKind.Defeat);
        if (questId is 66039 or 66154)
        {
            p.Counters["UI8BH"] = result.BH;
            p.Counters["UI8BL"] = result.BL;
            p.Counters["UI8AH"] = p.Counters["UI8CH"] = result.AL + result.BH + result.BL;
        }
        if (result.ThresholdReached)
        {
            QuestRules.Advance(q,p);
            if(q.IsTrial && q.Id==66318)
            {
                p.Counters.Clear();
                p.Counters["UI8BH"]=p.Counters["UI8BL"]=1;
            }
            if(q.IsTrial && q.Id==66292)
            {
                p.Station=journal with {History=history};
                // The recovered amulet moves from BL to BH at the report.
                p.Counters["UI8BH"]=1;
                p.Counters["UI8BL"]=0;
            }
            if(q.IsTrial && q.Id==66274)
            {
                p.Station=journal with {History=history};
                foreach(var key in new[]{"UI8AL","UI8AH","UI8BH","UI8BL"}) p.Counters.Remove(key);
            }
            if(q.IsTrial && q.Id==66154) p.Counters["UI8BH"]=3;
            // Advance clears completed stations. Keep this recovery proof until the item is traded.
            if(q.IsTrial && q.Id==66246) p.Station=journal with { History=history };
        }
        return new QuestOutcome(kind,questId,true,null,QuestRules.View(questId,p),false,false,null,[],p.Slot);
    }
}
