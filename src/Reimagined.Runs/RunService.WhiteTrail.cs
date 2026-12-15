using static Reimagined.Runs.StationObjectives;

namespace Reimagined.Runs;

public sealed partial class RunService
{
    public static bool WhiteTrailEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        QuestRangeTable.SwitchOn && Environment.GetEnvironmentVariable("OF_QUEST_RANGE_FALLBACK")!="0" &&
        new[]{"OF_WHITE_TRAIL","OF_SCENES_NEW","OF_QUEST_EVENT_ENEMIES"}.All(k=>Environment.GetEnvironmentVariable(k)=="1") &&
        QuestBattlePrompt.ParseWire(Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")).Contains("66728");

    internal static bool WhiteTrailReady(QuestDef q) => q.Id==66728 && q.IsTrial && WhiteTrailEnabled &&
        q.Previous.SequenceEqual([66727]) && q.IssuerNpc==1006693 && q.ReceiverNpc==1006693 &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,4,5,6,7,255]) &&
        q.Step(1)?.TargetNpcs.Contains(1007478)==true && q.Step(7)?.TargetNpcs.Contains(1007751)==true &&
        q.Steps.Where(s=>s.Seq is >=2 and <=6).All(s=>s.Type=="station-proof" && s.Kills.Count==0) &&
        q.Trade==null && q.Rewards is {Gil:2642,Items:[{ItemId:6154,Count:2}],OptionalItems:[]};

    // QST_GaiUse118 in spawns/140.json. Legacy name bindings are candidates;
    // facing isn't supplied. The layout row identifies the objective across restarts.
    private static StoryQuestSpawn TrailPoint(int seq,int row,int baseId,int nameId,string name,double x,double y,double z) =>
        new(66728,seq,row,nameId,name,baseId,50,140,x,y,z,0,null,"QST_GaiUse118 legacyQuest candidate");
    private static readonly StoryQuestSpawn[] TrailEnemies =
    [
        TrailPoint(3,4502922,2477,692,"\u7c97\u91ce\u5c0f\u9811\u7ae5",-470.7009,23.0694,-447.2123),
        TrailPoint(3,4502923,2477,692,"\u7c97\u91ce\u5c0f\u9811\u7ae5",-474.2964,22.9349,-445.8385),
        TrailPoint(3,4502924,2477,692,"\u7c97\u91ce\u5c0f\u9811\u7ae5",-466.8193,23.1479,-445.4872),
        TrailPoint(4,4502925,2478,693,"\u9670\u68ee\u77f3\u50cf\u9b3c",-382.9593,24.3581,-520.5261),
        TrailPoint(5,4502927,2479,694,"\u626d\u66f2\u77f3\u50cf\u9b3c",-360.1805,15.1271,-645.7974),
        TrailPoint(5,4502928,2479,694,"\u626d\u66f2\u77f3\u50cf\u9b3c",-358.3992,15.3427,-634.8771),
        TrailPoint(6,4502929,2480,695,"\u7121\u5f71\u5e7b\u8853\u58eb",-320.4417,14.8204,-776.5021),
        TrailPoint(6,4502930,2480,695,"\u7121\u5f71\u5e7b\u8853\u58eb",-334.5641,15.2915,-785.2694),
        TrailPoint(6,4502931,2481,697,"\u7121\u5f71\u5492\u8853\u58eb",-328.9088,14.8953,-776.6572),
        TrailPoint(6,4502932,2481,697,"\u7121\u5f71\u5492\u8853\u58eb",-327.9777,14.8581,-790.8214)
    ];

    public static bool CaravanEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        new[]{"OF_CARAVAN","OF_SCENES_NEW","OF_QUEST_EVENT_ENEMIES","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN"}
            .All(k=>Environment.GetEnvironmentVariable(k)=="1") &&
        QuestBattlePrompt.ParseWire(Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")).Contains("66888");

    internal static bool CaravanReady(QuestDef q) => q.Id==66888 && q.IsTrial && CaravanEnabled &&
        q.Previous.SequenceEqual([69417]) && q.IssuerNpc==1008639 && q.ReceiverNpc==1008623 &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,255]) &&
        q.Step(1)?.TargetNpcs.Contains(1008632)==true && q.Step(3)?.TargetNpcs.Contains(1008640)==true &&
        q.Step(2) is {Type:"station-proof",Kills:[],TargetEobjs:[2003573]} watch &&
        watch.TargetEobjPlacements.Contains((2003573,4622363)) && q.Trade==null &&
        q.Rewards is {Gil:1220,Items:[],OptionalItems:[{ItemId:6242,Count:1},{ItemId:6243,Count:1},
            {ItemId:6244,Count:1},{ItemId:5825,Count:2}]};

    public static bool CrystalTheftEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        new[]{"OF_CRYSTAL_THEFT","OF_SCENES_NEW","OF_QUEST_EVENT_ENEMIES","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN"}
            .All(k=>Environment.GetEnvironmentVariable(k)=="1") &&
        QuestBattlePrompt.ParseWire(Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")).Contains("66882");

    internal static bool CrystalTheftReady(QuestDef q) => q.Id==66882 && q.IsTrial && CrystalTheftEnabled &&
        q.Previous.SequenceEqual([69415]) && q.IssuerNpc==1008597 && q.ReceiverNpc==1002058 &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,255]) &&
        q.Step(1)?.TargetNpcs.Contains(1002058)==true && q.Step(3)?.TargetNpcs.Contains(1008598)==true &&
        q.Step(2) is {Type:"station-proof",Kills:[],TargetEobjs:[2003561]} watch &&
        watch.TargetEobjPlacements.Contains((2003561,4620227)) && q.Trade==null &&
        q.Rewards is {Gil:939,Items:[],OptionalItems:[{ItemId:6240,Count:1},{ItemId:6241,Count:1},{ItemId:5825,Count:2}]};

    private static StoryQuestSpawn TheftPoint(int row,int baseId,double x,double y,double z) =>
        new(66882,2,row,2670,"\u4e0d\u660e\u8eab\u4efd\u7684\u63a0\u596a\u8005",baseId,50,140,x,y,z,0,null,"QST_GaiUse202 legacyQuest candidate");
    private static readonly StoryQuestSpawn[] TheftEnemies =
    [
        TheftPoint(4620255,2853,158.402,53.8708,-56.9123),
        TheftPoint(4620256,2853,149.7518,54.2852,-54.2997),
        TheftPoint(4620257,2877,141.707,54.3388,-54.1501),
        TheftPoint(4620258,2877,141.8428,56.2598,-58.8751)
    ];

    private sealed record FieldTrail(int Quest,int LastStage,StoryQuestSpawn[] Enemies,string Trigger,
        Func<QuestDef,bool> Ready,Func<int,int,Proof> Start);

    // Level 4622373 supplies the position (spawn-groups-e25d). The legacy
    // placement disagrees, so use that reference only for the candidate name.
    private static readonly FieldTrail CaravanRoute = new(66888,2,
        [new(66888,2,4622373,2672,"\u5f98\u5f8a\u4e4b\u773c",2848,50,140,194.879,52.368,18.414,-.758,null,
            "TC Level 4622373, QST_GaiUse208 candidate name")],
        "interact",CaravanReady,(seq,n)=>new(new Stage(1,1,66888,seq,140),n,true,ActionKind.Search,0,2003573,4622363));

    private static readonly FieldTrail WhiteRoute = new(66728,6,TrailEnemies,"range",WhiteTrailReady,
        (seq,n)=>new(new Stage(1,1,66728,seq,140),n,true,ActionKind.EnterRange,0,5000000,
            seq==2 ? 4502916 : 4502915+seq));
    private static readonly FieldTrail TheftRoute = new(66882,2,TheftEnemies,"interact",CrystalTheftReady,
        (seq,n)=>new(new Stage(1,1,66882,seq,140),n,true,ActionKind.Search,0,2003561,4620227));

    // A complete prefix must reconstruct exactly the stored sequence. A new
    // field process can reuse a numeric life suffix for a different placement.
    private static bool TrailProgress(FieldTrail route,Proof[] history,int seq,out bool started,out HashSet<int> kills)
    {
        started=false;
        kills=[];
        int stage=2;
        for (int i=0;i<history.Length;i++)
        {
            if (stage>route.LastStage) return false;
            var proof=history[i];
            var range=route.Start(stage,i+1);
            if (!started)
            {
                if (proof!=range) return false;
                if (!route.Enemies.Any(e=>e.TodoIndex==stage)) stage++;
                else started=true;
                continue;
            }
            var enemy=route.Enemies.FirstOrDefault(e=>e.TodoIndex==stage && e.LayoutInstanceId==proof.Instance);
            if (enemy==null || proof.Life<=0 || !kills.Add(proof.Instance) ||
                proof!=new Proof(range.Context,i+1,true,ActionKind.Defeat,1,enemy.BNpcBaseId,proof.Instance,enemy.BNpcNameId,Life:proof.Life))
                return false;
            if (kills.Count==route.Enemies.Count(e=>e.TodoIndex==stage))
            {
                stage++;
                started=false;
                kills.Clear();
            }
        }
        return stage==seq;
    }

    internal static bool TrailComplete(QuestProgress p) =>
        p.Station is {History:{} log} && TrailProgress(WhiteRoute,log,7,out _,out _);
    internal static bool CaravanComplete(QuestProgress p) =>
        p.Station is {History:{} log} && TrailProgress(CaravanRoute,log,3,out _,out _);
    internal static bool TheftComplete(QuestProgress p) =>
        p.Station is {History:{} log} && TrailProgress(TheftRoute,log,3,out _,out _);

    private static void AddTrailEnemies(FieldTrail route,QuestProgress p,List<StoryQuestSpawn> result)
    {
        if (p.Station is {History:{} log} && TrailProgress(route,log,p.Seq,out bool started,out var kills) && started)
            result.AddRange(route.Enemies.Where(e=>e.TodoIndex==p.Seq && !kills.Contains((int)e.LayoutInstanceId)));
    }

    public QuestOutcome WhiteTrail(Operation op,string kind,int row,int name=0,long life=0) =>
        FieldTrailEvent(WhiteRoute,op,kind,row,name,life);
    public QuestOutcome Caravan(Operation op,string kind,int row,int name=0,long life=0) =>
        FieldTrailEvent(CaravanRoute,op,kind,row,name,life);
    public QuestOutcome CrystalTheft(Operation op,string kind,int row,int name=0,long life=0) =>
        FieldTrailEvent(TheftRoute,op,kind,row,name,life);

    private QuestOutcome FieldTrailEvent(FieldTrail route,Operation op,string kind,int row,int name,long life) =>
        store.Mutate(op,new {kind="field-trail",route.Quest,op.CharacterId,action=kind,row,name,life},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QRules().Catalog.Find(route.Quest) is not {} q || !route.Ready(q) ||
                !log.Active.TryGetValue(route.Quest,out var p) || p.Seq<2 || p.Seq>route.LastStage || log.Completed.Contains(route.Quest) ||
                p.Station is not {History:{} history} journal ||
                !TrailProgress(route,history,p.Seq,out var started,out var kills))
                return Refuse(kind,route.Quest,"trail-not-current");
            var proof=route.Start(p.Seq,history.Length+1);
            if (!started)
            {
                if (kind!=route.Trigger || row!=proof.Instance || name!=0 || life!=0)
                    return Refuse(kind,route.Quest,"invalid-trail-trigger");
            }
            else
            {
                if (kind!="event-enemy-kill" || life<=0 || kills.Contains(row) ||
                    route.Enemies.FirstOrDefault(e=>e.TodoIndex==p.Seq && e.LayoutInstanceId==row && e.BNpcNameId==name) is not {} enemy)
                    return Refuse(kind,route.Quest,"invalid-trail-kill");
                proof=new Proof(proof.Context,proof.Ordinal,true,ActionKind.Defeat,1,enemy.BNpcBaseId,row,name,Life:life);
                kills.Add(row);
            }
            p.Station=journal with {History=[..history,proof]};
            if (kills.Count==route.Enemies.Count(e=>e.TodoIndex==p.Seq))
            {
                QuestRules.Advance(q,p);
                p.Counters.Clear();
            }
            // 66882 todo index 1 returns [0,0]. Keep its kill count in the journal only.
            else if (route==WhiteRoute) p.Counters["UI8AL"]=kills.Count;
            return new QuestOutcome(kind,route.Quest,true,null,QuestRules.View(route.Quest,p),false,false,null,[],p.Slot);
        });
}
