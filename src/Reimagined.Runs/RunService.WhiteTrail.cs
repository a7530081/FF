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

    public static bool ScoutsEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        QuestRules.ReportTrades && QuestRangeTable.SwitchOn &&
        Environment.GetEnvironmentVariable("OF_QUEST_RANGE_FALLBACK")=="1" &&
        Environment.GetEnvironmentVariable("OF_SCOUTS")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES")=="1" &&
        QuestBattlePrompt.ParseWire(Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")).Contains("66894");

    internal static bool ScoutsReady(QuestDef q) => q.Id==66894 && q.IsTrial && ScoutsEnabled &&
        q.Previous.SequenceEqual([66892]) && q.IssuerNpc==1006614 && q.ReceiverNpc==1006614 &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,255]) &&
        q.Steps.Where(s=>s.Seq is >=1 and <=3).All(s=>s.Type=="station-proof" && s.Kills.Count==0) &&
        q.Step(1)?.TargetNpcs.Contains(1008683)==true && q.Step(3) is {} recovery &&
        recovery.TargetNpcs.Order().SequenceEqual([1008684,1008685]) &&
        q.Step(255) is {Type:"report",ReportTradeNpc:1006614} && q.Trade==null &&
        q.Vars?.At(255)?.Items is [{EventItemId:2001215,Var:"UI8BH",Seed:2}] &&
        q.Rewards is {Gil:1502,Items:[{ItemId:7059,Count:5}],OptionalItems:[{ItemId:6247,Count:1},
            {ItemId:6248,Count:1},{ItemId:6249,Count:1},{ItemId:5825,Count:2}]};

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
        Func<QuestDef,bool> Ready,Func<int,int,Proof> Start,int FirstStage=2,int StageStride=1);

    public static bool StrikeEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        QuestRules.ReportTrades && QuestRangeTable.SwitchOn && Environment.GetEnvironmentVariable("OF_QUEST_RANGE_FALLBACK")=="1" &&
        Environment.GetEnvironmentVariable("OF_STRIKE")=="1" && Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN")=="1" && Environment.GetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES")=="1" &&
        QuestBattlePrompt.TrialSelected("65610");

    internal static bool StrikeReady(QuestDef q) => q.Id==65610 && q.IsTrial && StrikeEnabled &&
        q.Previous.SequenceEqual([65605]) && q.IssuerNpc==1006444 && q.ReceiverNpc==1006444 && q.Trade==null &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,255]) &&
        q.Step(1) is {Type:"station-proof",Kills:[]} &&
        q.Step(2) is {Type:"interact-eobj",TargetEobjs:[2005002]} search &&
        search.TargetEobjPlacements.SetEquals([(2005002,5391928)]) &&
        q.Step(255) is {Type:"report",ReportTradeNpc:1006444} &&
        q.Vars?.At(255)?.Items is [{EventItemId:2001470,Var:"UI8BH",Seed:1}] &&
        q.Rewards is {Gil:658,Items:[],OptionalItems:[]};

    private static StoryQuestSpawn StrikeEnemy(int row,int baseId,double x,double y,double z,double yaw) =>
        new(65610,1,row,3182,"\u618e\u6068\u7570\u7aef\u8005",baseId,50,155,x,y,z,yaw,null,"QST_GaiUse407 Level; observed candidate name");
    private static readonly FieldTrail StrikeRoute = new(65610,1,
        [
            StrikeEnemy(5034793,724,-375.662,230.091,302.358,-1.65783),
            StrikeEnemy(5034794,726,-376.059,231.25,310.078,-1.28784),
            StrikeEnemy(5034795,725,-380.179,229.938,299.061,-1.06311),
            StrikeEnemy(5034803,724,-377.228,229.531,299.51,-1.2951),
            StrikeEnemy(5034804,725,-387.93,231.739,310.414,1.50845)
        ],"range",StrikeReady,(seq,n)=>new(new Stage(1,1,65610,seq,155),n,true,ActionKind.EnterRange,0,5000000,5099943),FirstStage:1);

    // ENEMY0 and ENEMY3 each have a spawn balloon. The 3+2 trigger is an adaptation.
    // Spawn, live credit and replay must all agree on which wave may currently die.
    private static bool TrailWave(FieldTrail route,long row,int kills) =>
        route!=StrikeRoute || (kills<3 ? row is 5034793 or 5034794 or 5034795 : row is 5034803 or 5034804);

    public QuestOutcome Strike(Operation op,string kind,int row,int name=0,long life=0) =>
        FieldTrailEvent(StrikeRoute,op,kind,row,name,life);

    internal static void StrikeCounters(QuestProgress p,IDictionary<string,int> counters)
    {
        if (p.Station is not {History:{} history} || !TrailProgress(StrikeRoute,history,1,out bool started,out var kills)) return;
        counters["strikeStarted"]=started ? 1 : 0;
        counters["strikeWave"]=!started ? 0 : kills.Count<3 ? 1 : 2;
        counters["strikeKills"]=kills.Count;
    }

    private static readonly Proof StrikeSearch = new(new Stage(1,1,65610,2,155),7,true,ActionKind.Search,0,2005002,5391928,Item:2001470);

    internal static bool SearchStrike(QuestProgress p)
    {
        if (p.Station is not {History:{} history} journal || !TrailProgress(StrikeRoute,history,2,out _,out _)) return false;
        p.Station=journal with {History=[..history,StrikeSearch]};
        return true;
    }

    internal static bool StrikeRecovered(QuestProgress p) => p.Station is {History:{Length:7} history} &&
        history[^1]==StrikeSearch && TrailProgress(StrikeRoute,history[..6],2,out _,out _);

    public static bool CrossroadsEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        QuestRangeTable.SwitchOn && Environment.GetEnvironmentVariable("OF_QUEST_RANGE_FALLBACK")=="1" &&
        Environment.GetEnvironmentVariable("OF_CROSSROADS")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES")=="1" && QuestBattlePrompt.TrialSelected("65954");

    internal static bool CrossroadsReady(QuestDef q) => CrossroadsEnabled &&
        q is {Id:65954,IsTrial:true,Level:50,Previous:[65927],IssuerNpc:1010961,ReceiverNpc:1006454,Trade:null,
            Steps:[{Seq:0,Type:"accept",TargetNpcs:[1010961]}, {Seq:1,Type:"talk",TargetNpcs:[1009057]},
                {Seq:2,Type:"talk",TargetNpcs:[1009057]}, {Seq:3,Type:"talk",TargetNpcs:[1006454]},
                {Seq:4,Type:"station-proof",Kills:[],Qty:0,TodoCounter:null},
                {Seq:5,Type:"station-proof",Kills:[],Qty:0,TodoCounter:null},
                {Seq:255,Type:"report",TargetNpcs:[1006454]}],
            Rewards:{Gil:2000,ExpFactor:20,Items:[],OptionalItems:[]}};

    // ENEMY0..11 identify distinct Level rows in spawns/155. Names are candidates by base.
    private static readonly FieldTrail CrossroadsRoute = new(65954,5,
        [
            new(65954,4,5607264,637,"蜻蜓飛蜥",387,50,155,-505.104,203.515,-378.876,0.21198,null,"QST_GaiUse606 candidate"),
            new(65954,4,5607265,637,"蜻蜓飛蜥",387,50,155,-492.272,203.067,-379.607,-0.145586,null,"QST_GaiUse606 candidate"),
            new(65954,4,5607266,637,"蜻蜓飛蜥",387,50,155,-487.072,204.365,-376.597,-0.48464,null,"QST_GaiUse606 candidate"),
            new(65954,4,5607269,3339,"突擊雙足飛龍",3659,50,155,-497.066,204.1,-376.355,0.103695,null,"QST_GaiUse606 candidate"),
            new(65954,4,5607271,3339,"突擊雙足飛龍",3659,50,155,-503.502,202.167,-382.467,0.165683,null,"QST_GaiUse606 candidate"),
            new(65954,4,5607272,3339,"突擊雙足飛龍",3659,50,155,-490.471,202.014,-384.329,-0.193323,null,"QST_GaiUse606 candidate"),
            new(65954,5,5607212,1849,"丘崗龍鳥",398,50,155,116.515,374.381,-648.592,1.84934,null,"QST_GaiUse606 candidate"),
            new(65954,5,5607213,1849,"丘崗龍鳥",398,50,155,132.151,375.061,-663.44,-0.480819,null,"QST_GaiUse606 candidate"),
            new(65954,5,5607214,1849,"丘崗龍鳥",398,50,155,119.121,375.005,-662.336,0.667164,null,"QST_GaiUse606 candidate"),
            new(65954,5,5607215,1849,"丘崗龍鳥",398,50,155,108.41,374.223,-665.009,0.975762,null,"QST_GaiUse606 candidate"),
            new(65954,5,5607216,1849,"丘崗龍鳥",398,50,155,120.151,376.259,-671.753,0.404649,null,"QST_GaiUse606 candidate"),
            new(65954,5,5607217,3337,"部落之首",3658,50,155,104.462,373.617,-678.131,0.72965,null,"QST_GaiUse606 candidate")
        ],"range",CrossroadsReady,(seq,n)=>new(new Stage(1,1,65954,seq,155),n,true,ActionKind.EnterRange,0,5000000,
            seq==4 ? 5607357 : 5607356),FirstStage:4);

    public QuestOutcome Crossroads(Operation op,string kind,int row,int name=0,long life=0) =>
        FieldTrailEvent(CrossroadsRoute,op,kind,row,name,life);

    internal static bool CrossroadsComplete(QuestProgress p) =>
        p.Station is {History:{} history} && TrailProgress(CrossroadsRoute,history,6,out _,out _);

    internal static void CrossroadsCounters(QuestProgress p,SortedDictionary<string,int> counters)
    {
        if (p.Station is not {History:{} log} || !TrailProgress(CrossroadsRoute,log,p.Seq,out var started,out var kills)) return;
        counters["crossroadsStarted"]=started?1:0;
        counters["crossroadsKills"]=kills.Count;
    }

    public static bool InterceptEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        QuestRangeTable.SwitchOn && Environment.GetEnvironmentVariable("OF_QUEST_RANGE_FALLBACK")=="1" &&
        Environment.GetEnvironmentVariable("OF_INTERCEPT")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES")=="1" && QuestBattlePrompt.TrialSelected("65904");

    internal static bool InterceptReady(QuestDef q) => InterceptEnabled &&
        q is {Id:65904,IsTrial:true,Level:50,Previous:[69424],IssuerNpc:1006646,ReceiverNpc:1006646,Trade:null,
            Steps:[{Seq:0,Type:"accept",TargetNpcs:[1006646]}, {Seq:1,Type:"talk",TargetNpcs:[1010924]},
                {Seq:2,Type:"talk",TargetNpcs:[1010867]},
                {Seq:3,Type:"station-proof",Kills:[],Qty:0,TodoCounter:null},
                {Seq:4,Type:"station-proof",Kills:[],Qty:0,TodoCounter:null},
                {Seq:5,Type:"talk",TargetNpcs:[1010876]}, {Seq:255,Type:"report",TargetNpcs:[1006646]}],
            Rewards:{Gil:758,ExpFactor:20,Items:[],OptionalItems:[]}};

    // ENEMY1 and ENEMY4 share base 3566. The two listeners use distinct Level rows.
    private static readonly FieldTrail InterceptRoute = new(65904,4,
        [
            new(65904,3,5589314,53,"第三大隊劍鬥士",55,50,147,-255.662,60.3265,-63.7458,1.43625,null,"QST_GaiUse506 candidate"),
            new(65904,3,5589315,3118,"第七大隊魔導先鋒",3566,50,147,-258.106,60.3189,-65.6291,1.64551,null,"QST_GaiUse506 inferred name"),
            new(65904,3,5589318,61,"第三大隊旗手",64,50,147,-255.682,60.228,-67.0479,1.28121,null,"QST_GaiUse506 candidate"),
            new(65904,4,5589325,59,"第三大隊騎士",62,50,147,-270.1,82.4444,-176.745,.721934,null,"QST_GaiUse506 candidate"),
            new(65904,4,5589332,3118,"第七大隊魔導先鋒",3566,50,147,-265.858,82.2918,-178.668,1.22246,null,"QST_GaiUse506 inferred name"),
            new(65904,4,5654263,3335,"第七大隊魔導死神",3657,50,147,-266.957,82.9632,-182.94,.336051,null,"QST_GaiUse506 candidate")
        ],"range",InterceptReady,(seq,n)=>new(new Stage(1,1,65904,seq,147),n,true,ActionKind.EnterRange,0,5000000,
            seq==3 ? 5584274 : 5584276),FirstStage:3);

    public QuestOutcome Intercept(Operation op,string kind,int row,int name=0,long life=0) =>
        FieldTrailEvent(InterceptRoute,op,kind,row,name,life);

    internal static bool InterceptComplete(QuestProgress p) =>
        p.Station is {History:{} history} && TrailProgress(InterceptRoute,history,5,out _,out _);

    internal static void InterceptCounters(QuestProgress p,SortedDictionary<string,int> counters)
    {
        if (p.Station is not {History:{} log} || !TrailProgress(InterceptRoute,log,p.Seq,out var started,out var kills)) return;
        counters["interceptStarted"]=started?1:0;
        counters["interceptKills"]=kills.Count;
    }

    public static bool MarketEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_MARKET")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")=="1" && Environment.GetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES")=="1" && QuestBattlePrompt.TrialSelected("65900");

    internal static bool MarketReady(QuestDef q) => MarketEnabled &&
        q is {Id:65900,IsTrial:true,Level:50,Previous:[65899],IssuerNpc:1010845,ReceiverNpc:1010849,Trade:null,
            Steps:[{Seq:0,Type:"accept",TargetNpcs:[1010845]}, {Seq:1,Type:"talk",TargetNpcs:[1010846]},
                {Seq:2,Type:"station-proof",TargetNpcs:[1010847],Kills:[],Qty:0,TodoCounter:null},
                {Seq:3,Type:"wait-at-location",TargetEobjs:[2005112]}, {Seq:255,Type:"report",TargetNpcs:[1010849]}],
            Rewards:{Gil:958,ExpFactor:20,Items:[],OptionalItems:[]}} &&
        q.Steps[3].TargetEobjPlacements.SetEquals([(2005112,5581446)]);

    // Level rows and facing from spawns/145. Names from gap-data-5 are inferred.
    // The scene-4 trigger is a candidate. Track each distinct placement, not just the shared name.
    private static StoryQuestSpawn MarketEnemy(int row,int baseId,double x,double y,double z,double yaw) =>
        new(65900,2,row,baseId==2844?3333:3332,
            baseId==2844?"\u9ed1\u5e02\u5546\u4eba\u7684\u8b77\u885b\u968a\u9577":"\u9ed1\u5e02\u5546\u4eba\u7684\u8b77\u885b",
            baseId,50,145,x,y,z,yaw,null,"QST_GaiUse502 inferred name");

    private static readonly FieldTrail MarketRoute = new(65900,2,
        [
            MarketEnemy(5589283,363,330.713,-11.7594,141.57,1.6954),
            MarketEnemy(5589284,372,333.669,-11.111,141.588,2.30182),
            MarketEnemy(5589285,364,332.35,-11.4602,143.972,2.56623),
            MarketEnemy(5589286,2844,328.676,-12.2333,145.021,2.05826)
        ],"talk",MarketReady,(seq,n)=>new(new Stage(1,1,65900,seq,145),n,true,ActionKind.Talk,0,1010847,5580512));

    public QuestOutcome Market(Operation op,string kind,int row,int name=0,long life=0) =>
        FieldTrailEvent(MarketRoute,op,kind,row,name,life);

    private static readonly Proof MarketWait = new(new Stage(1,1,65900,3,145),6,true,ActionKind.Search,0,2005112,5581446);

    internal static bool WaitForMarket(QuestProgress p)
    {
        if (p.Station is not {History:{} history} journal || !TrailProgress(MarketRoute,history,3,out _,out _)) return false;
        p.Station=journal with {History=[..history,MarketWait]};
        return true;
    }

    internal static bool MarketComplete(QuestProgress p) => p.Station is {History:{Length:6} history} &&
        history[^1]==MarketWait && TrailProgress(MarketRoute,history[..5],3,out _,out _);

    public static bool HarriersEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        QuestRangeTable.SwitchOn && Environment.GetEnvironmentVariable("OF_QUEST_RANGE_FALLBACK")=="1" &&
        Environment.GetEnvironmentVariable("OF_HARRIERS")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")=="1" && Environment.GetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES")=="1" && QuestBattlePrompt.TrialSelected("65613");

    internal static bool HarriersReady(QuestDef q) => q.Id==65613 && q.IsTrial && HarriersEnabled &&
        q.Previous.SequenceEqual([65611]) && q.IssuerNpc==1009996 && q.ReceiverNpc==1010191 && q.Trade==null &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,4,5,6,7,255]) &&
        q.Step(1) is {Type:"talk",TargetNpcs:[1009997]} && q.Step(2) is {Type:"talk",TargetNpcs:[1010148]} &&
        q.Step(3) is {Type:"interact-eobj"} prints && prints.TargetEobjPlacements.SetEquals([(2004657,5040259)]) &&
        q.Step(4) is {Type:"talk",TargetNpcs:[1010149]} && q.Step(5) is {Type:"station-proof",Kills:[],Qty:0,TodoCounter:null} &&
        q.Step(6) is {Type:"talk",TargetNpcs:[1010150]} && q.Step(7) is {Type:"talk",TargetNpcs:[1010151]} &&
        q.Step(255) is {Type:"report",TargetNpcs:[1010191]} && q.Rewards is {Gil:799,Items:[],OptionalItems:[]};

    // Inferred single encounter, both distinct placements required. No visible UI8AL counter.
    private static readonly FieldTrail HarriersRoute = new(65613,5,
        [
            new(65613,5,5040708,3182,"\u618e\u6068\u7570\u7aef\u8005",726,50,155,-181.645,219.796,446.459,-2.2458,null,"QST_GaiUse409 candidate"),
            new(65613,5,5040710,3182,"\u618e\u6068\u7570\u7aef\u8005",3122,50,155,-186.781,221.089,432.439,-.9421,null,"QST_GaiUse409 candidate")
        ],"range",HarriersReady,(seq,n)=>new(new Stage(1,1,65613,seq,155),n,true,ActionKind.EnterRange,0,5000000,5040702),FirstStage:5);

    internal static bool HarriersComplete(QuestProgress p) =>
        p.Station is {History:{} log} && TrailProgress(HarriersRoute,log,6,out _,out _);

    public QuestOutcome Harriers(Operation op,string kind,int row,int name=0,long life=0) =>
        FieldTrailEvent(HarriersRoute,op,kind,row,name,life);

    public static bool FrostEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        QuestRangeTable.SwitchOn && Environment.GetEnvironmentVariable("OF_QUEST_RANGE_FALLBACK")=="1" &&
        Environment.GetEnvironmentVariable("OF_FROST")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES")=="1" && QuestBattlePrompt.TrialSelected("66995");

    internal static bool FrostReady(QuestDef q) => q.Id==66995 && q.IsTrial && FrostEnabled &&
        q.Previous.SequenceEqual([66994]) && q.IssuerNpc==1006384 && q.ReceiverNpc==1006530 && q.Trade==null &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,4,5,6,7,255]) &&
        q.Step(1) is {Type:"talk",TargetNpcs:[1006444]} && q.Step(2) is {Type:"talk",TargetNpcs:[1009081]} &&
        q.Step(3) is {Type:"station-proof",Kills:[],Qty:2,TodoCounter:"UI8AL"} &&
        q.Step(4) is {Type:"talk",TargetNpcs:[1009087]} && q.Step(5) is {Type:"talk",TargetNpcs:[1009087]} &&
        q.Step(6) is {Type:"talk",TargetNpcs:[1006444]} && q.Step(7) is {Type:"talk",TargetNpcs:[1006384]} &&
        q.Step(255) is {Type:"report",TargetNpcs:[1006530]} &&
        q.Rewards is {Gil:827,Items:[],OptionalItems:[{ItemId:7294,Count:1},{ItemId:7304,Count:1},
            {ItemId:7310,Count:1},{ItemId:5825,Count:2}]};

    private static readonly FieldTrail FrostRoute = new(66995,3,
        [
            new(66995,3,4867904,2875,"\u8001\u7df4\u7684\u7570\u7aef\u8005",3119,50,155,-715.8541,225.6986,-20.3888,2.0356,null,"QST_GaiUse318 candidate"),
            new(66995,3,4867905,2875,"\u8001\u7df4\u7684\u7570\u7aef\u8005",3120,50,155,-708.1117,225.1727,-21.9868,2.2316,null,"QST_GaiUse318 candidate")
        ],"range",FrostReady,(seq,n)=>new(new Stage(1,1,66995,seq,155),n,true,ActionKind.EnterRange,0,5000000,4867918),FirstStage:3);

    internal static bool FrostComplete(QuestProgress p) =>
        p.Station is {History:{} log} && TrailProgress(FrostRoute,log,4,out _,out _);

    public QuestOutcome Frost(Operation op,string kind,int row,int name=0,long life=0) =>
        FieldTrailEvent(FrostRoute,op,kind,row,name,life);

    public static bool UprisingEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_UPRISING")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES")=="1" &&
        QuestBattlePrompt.TrialSelected("69419");

    internal static bool UprisingReady(QuestDef q) => q.Id==69419 && q.IsTrial && UprisingEnabled &&
        q.Previous.SequenceEqual([66979]) && q.IssuerNpc==1009049 && q.ReceiverNpc==1009049 &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,255]) &&
        q.Step(1) is {Type:"station-proof",Kills:[],TargetNpcs:[1009050]} &&
        q.Step(2) is {Type:"talk",TargetNpcs:[1009050]} && q.Step(255) is {Type:"report",TargetNpcs:[1009049]} &&
        q.Trade==null && q.Rewards is {Gil:1200,Items:[],OptionalItems:[{ItemId:7339,Count:1},{ItemId:7349,Count:1},{ItemId:5825,Count:2}]};

    // Distinct layout rows from the quest targets; two repeated bases have no separate Level yaw.
    private static StoryQuestSpawn UprisingPoint(int row,int baseId,int name,double x,double y,double z,double yaw) =>
        new(69419,1,row,name,name switch
        {
            2868=>"\u6b66\u88dd\u96e3\u6c11",
            2869=>"\u767c\u52d5\u653b\u52e2\u7684\u528d\u8853\u58eb",
            2870=>"\u7dad\u6301\u5b88\u52e2\u7684\u528d\u8853\u58eb",
            _=>throw new ArgumentOutOfRangeException(nameof(name))
        },baseId,50,141,x,y,z,yaw,null,"QST_GaiUse303 legacyQuest candidate");

    private static readonly FieldTrail UprisingRoute = new(69419,1,
        [
            UprisingPoint(4841637,2852,2868,59.8174,-4.3942,-15.1216,-.2343),
            UprisingPoint(4841638,2852,2868,68.512,-4.9144,-6.4689,0),
            UprisingPoint(4841640,3114,2868,60.4551,-5.5022,3.1268,3),
            UprisingPoint(4841641,3115,2868,63.8697,-4.1788,-18.1448,-.1372),
            UprisingPoint(4841642,3115,2868,74.1119,-5.0473,-4.298,0),
            UprisingPoint(4841643,3116,2869,64.4311,-3.8632,-22.9813,-.2061),
            UprisingPoint(4841644,3117,2870,69.1269,-3.9429,-21.1673,-.3009)
        ],"talk",UprisingReady,(seq,n)=>new(new Stage(1,1,69419,seq,141),n,true,ActionKind.Talk,0,1009050,4841623),FirstStage:1);

    internal static bool UprisingComplete(QuestProgress p) =>
        p.Station is {History:{} log} && TrailProgress(UprisingRoute,log,2,out _,out _);

    public QuestOutcome Uprising(Operation op,string kind,int row,int name=0,long life=0) =>
        FieldTrailEvent(UprisingRoute,op,kind,row,name,life);

    // Level 4622373 supplies the position (spawn-groups-e25d). The legacy
    // placement disagrees, so use that reference only for the candidate name.
    private static readonly FieldTrail CaravanRoute = new(66888,2,
        [new(66888,2,4622373,2672,"\u5f98\u5f8a\u4e4b\u773c",2848,50,140,194.879,52.368,18.414,-.758,null,
            "TC Level 4622373, QST_GaiUse208 candidate name")],
        "interact",CaravanReady,(seq,n)=>new(new Stage(1,1,66888,seq,140),n,true,ActionKind.Search,0,2003573,4622363));

    private static StoryQuestSpawn ScoutPoint(int row,int baseId,double x,double y,double z,double yaw) =>
        new(66894,2,row,2677,"\u6d77\u86c7\u63a0\u596a\u8005",baseId,50,138,x,y,z,yaw,null,"TC Level, QST_GaiUse214 candidate name");
    private static readonly FieldTrail ScoutRoute = new(66894,2,
        [
            ScoutPoint(4628586,2861,-443.122,-40.829,-239.459,-1.3856),
            ScoutPoint(4628587,2862,-440.833,-40.951,-236.402,-2.0706),
            ScoutPoint(4628588,2863,-439.019,-40.425,-242.432,-1.4398)
        ],"range",ScoutsReady,(seq,n)=>new(new Stage(1,1,66894,seq,138),n,true,ActionKind.EnterRange,0,5000000,4628585));
    private static readonly Proof ScoutMedicine =
        new(new Stage(1,1,66894,1,138),1,true,ActionKind.UseOnNpc,0,1008683,4628572,Item:2001214);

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
        int stage=route.FirstStage;
        int first=0;
        if (route==ScoutRoute)
        {
            if (history.Length==0 || history[0]!=ScoutMedicine) return false;
            first=1;
        }
        for (int i=first;i<history.Length;i++)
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
            if (enemy==null || proof.Life<=0 || !TrailWave(route,proof.Instance,kills.Count) || !kills.Add(proof.Instance) ||
                proof!=new Proof(range.Context,i+1,true,ActionKind.Defeat,1,enemy.BNpcBaseId,proof.Instance,enemy.BNpcNameId,Life:proof.Life))
                return false;
            if (kills.Count==route.Enemies.Count(e=>e.TodoIndex==stage))
            {
                stage+=route.StageStride;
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
            result.AddRange(route.Enemies.Where(e=>e.TodoIndex==p.Seq && TrailWave(route,e.LayoutInstanceId,kills.Count) && !kills.Contains((int)e.LayoutInstanceId)));
    }

    public QuestOutcome Scouts(Operation op,string kind,int row,int name=0,long life=0) =>
        FieldTrailEvent(ScoutRoute,op,kind,row,name,life);

    // Keep the full range/kill prefix and append each distinct recovery. Neither
    // a projected UI count nor the report seed alone authorizes the trade.
    private static Proof ScoutRecovery(int npc,int ordinal) =>
        new(new Stage(1,1,66894,3,138),ordinal,true,ActionKind.Recover,npc-1008684,npc,
            npc==1008684 ? 4628578 : 4628579,Item:2001215);

    internal static int ScoutMask(Proof[] history)
    {
        if (history.Length is <5 or >7 || !TrailProgress(ScoutRoute,history[..5],3,out _,out _)) return -1;
        int mask=0;
        for (int i=5;i<history.Length;i++)
        {
            int npc=history[i].Target;
            if (npc is not (1008684 or 1008685) || history[i]!=ScoutRecovery(npc,i+1)) return -1;
            int bit=1<<(npc-1008684);
            if ((mask & bit)!=0) return -1;
            mask|=bit;
        }
        return mask;
    }

    public QuestOutcome ScoutAction(Operation op,string kind,int npc,int instance,int eventItem) =>
        store.Mutate(op,new {kind="scout-action",op.CharacterId,action=kind,npc,instance,eventItem},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QRules().Catalog.Find(66894) is not {} q || !ScoutsReady(q) ||
                !log.Active.TryGetValue(66894,out var p) || log.Completed.Contains(66894) ||
                p.Station is not {History:{} history} journal || p.ReportTradeConfirmed!=0)
                return Refuse(kind,66894,"scouts-not-current");
            int held=p.Counters.GetValueOrDefault("UI8BH");
            switch (p.Seq,kind,npc,instance,eventItem)
            {
                case (1,"interact",1008683,4628572,2001214) when held==1 && history.Length==0:
                    p.Station=journal with {History=[ScoutMedicine]};
                    QuestRules.Advance(q,p);
                    p.Counters.Clear();
                    break;
                case (3,"talk",1008684,4628578,0):
                case (3,"talk",1008685,4628579,0):
                    int mask=ScoutMask(history);
                    if (mask is <0 or >2 || (mask & (1<<(npc-1008684)))!=0 ||
                        held!=history.Length-5 || p.Counters.GetValueOrDefault("UI8AL")!=held)
                        return Refuse(kind,66894,"invalid-scout-recovery");
                    p.Station=journal with {History=[..history,ScoutRecovery(npc,history.Length+1)]};
                    if (held==1) QuestRules.Advance(q,p);
                    else p.Counters["UI8AL"]=p.Counters["UI8BH"]=1;
                    break;
                case (255,"hand-over",1006614,4266613,2001215) when held==2 && ScoutMask(history)==3:
                    p.Counters["UI8BH"]=0;
                    p.ReportTradeConfirmed=npc;
                    break;
                default: return Refuse(kind,66894,"invalid-scout-action");
            }
            return new QuestOutcome(kind,66894,true,null,QuestRules.View(66894,p),false,false,null,[],p.Slot);
        });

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
                !log.Active.TryGetValue(route.Quest,out var p) || p.Seq<route.FirstStage || p.Seq>route.LastStage || log.Completed.Contains(route.Quest) ||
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
                if (kind!="event-enemy-kill" || life<=0 || kills.Contains(row) || !TrailWave(route,row,kills.Count) ||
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
            else if (route==WhiteRoute || route==FrostRoute) p.Counters["UI8AL"]=kills.Count;
            return new QuestOutcome(kind,route.Quest,true,null,QuestRules.View(route.Quest,p),false,false,null,[],p.Slot);
        });
}
