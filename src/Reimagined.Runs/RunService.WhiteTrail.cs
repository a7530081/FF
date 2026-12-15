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

    private static Proof TrailRange(int seq,int ordinal) =>
        new(new Stage(1,1,66728,seq,140),ordinal,true,ActionKind.EnterRange,0,5000000,
            seq==2 ? 4502916 : 4502915+seq);

    // A complete prefix must reconstruct exactly the stored sequence. A new
    // field process can reuse a numeric life suffix for a different placement.
    private static bool TrailProgress(Proof[] history,int seq,out bool started,out HashSet<int> kills)
    {
        started=false;
        kills=[];
        int stage=2;
        for (int i=0;i<history.Length;i++)
        {
            if (stage>6) return false;
            var proof=history[i];
            var range=TrailRange(stage,i+1);
            if (!started)
            {
                if (proof!=range) return false;
                if (stage==2) stage++;
                else started=true;
                continue;
            }
            var enemy=TrailEnemies.FirstOrDefault(e=>e.TodoIndex==stage && e.LayoutInstanceId==proof.Instance);
            if (enemy==null || proof.Life<=0 || !kills.Add(proof.Instance) ||
                proof!=new Proof(range.Context,i+1,true,ActionKind.Defeat,1,enemy.BNpcBaseId,proof.Instance,enemy.BNpcNameId,Life:proof.Life))
                return false;
            if (kills.Count==TrailEnemies.Count(e=>e.TodoIndex==stage))
            {
                stage++;
                started=false;
                kills.Clear();
            }
        }
        return stage==seq;
    }

    internal static bool TrailComplete(QuestProgress p) =>
        p.Station is {History:{} log} && TrailProgress(log,7,out _,out _);

    private static void AddTrailEnemies(QuestProgress p,List<StoryQuestSpawn> result)
    {
        if (p.Station is {History:{} log} && TrailProgress(log,p.Seq,out bool started,out var kills) && started)
            result.AddRange(TrailEnemies.Where(e=>e.TodoIndex==p.Seq && !kills.Contains((int)e.LayoutInstanceId)));
    }

    public QuestOutcome WhiteTrail(Operation op,string kind,int row,int name=0,long life=0) =>
        store.Mutate(op,new {kind="white-trail",op.CharacterId,action=kind,row,name,life},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QRules().Catalog.Find(66728) is not {} q || !WhiteTrailReady(q) ||
                !log.Active.TryGetValue(66728,out var p) || p.Seq is <2 or >6 || log.Completed.Contains(66728) ||
                p.Station is not {History:{} history} journal ||
                !TrailProgress(history,p.Seq,out var started,out var kills))
                return Refuse(kind,66728,"trail-not-current");
            var proof=TrailRange(p.Seq,history.Length+1);
            if (!started)
            {
                if (kind!="range" || row!=proof.Instance || name!=0 || life!=0)
                    return Refuse(kind,66728,"invalid-trail-range");
            }
            else
            {
                if (kind!="event-enemy-kill" || life<=0 || kills.Contains(row) ||
                    TrailEnemies.FirstOrDefault(e=>e.TodoIndex==p.Seq && e.LayoutInstanceId==row && e.BNpcNameId==name) is not {} enemy)
                    return Refuse(kind,66728,"invalid-trail-kill");
                proof=new Proof(proof.Context,proof.Ordinal,true,ActionKind.Defeat,1,enemy.BNpcBaseId,row,name,Life:life);
                kills.Add(row);
            }
            p.Station=journal with {History=[..history,proof]};
            if (kills.Count==TrailEnemies.Count(e=>e.TodoIndex==p.Seq))
            {
                QuestRules.Advance(q,p);
                p.Counters.Clear();
            }
            else p.Counters["UI8AL"]=kills.Count;
            return new QuestOutcome(kind,66728,true,null,QuestRules.View(66728,p),false,false,null,[],p.Slot);
        });
}
