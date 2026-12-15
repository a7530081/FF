using static Reimagined.Runs.StationObjectives;

namespace Reimagined.Runs;

public sealed partial class RunService
{
    public static bool FourthEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        QuestRangeTable.SwitchOn && Environment.GetEnvironmentVariable("OF_QUEST_RANGE_FALLBACK")=="1" &&
        Environment.GetEnvironmentVariable("OF_FOURTH")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES")=="1" && QuestBattlePrompt.TrialSelected("65589");

    internal static bool FourthReady(QuestDef q) => q.Id==65589 && q.IsTrial && FourthEnabled &&
        q.Previous.SequenceEqual([65588]) && q.IssuerNpc==1009961 && q.ReceiverNpc==1010078 && q.Trade==null &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,4,5,255]) &&
        q.Step(1) is {Type:"talk",TargetNpcs:[1010078]} && q.Step(2) is {Type:"talk",TargetNpcs:[1009962]} &&
        q.Step(3) is {Type:"station-proof",Kills:[],TargetNpcs:[1009966]} &&
        q.Step(4) is {Type:"station-proof",Kills:[],Qty:3,TodoCounter:"UI8AH"} &&
        q.Step(5) is {Type:"talk",TargetNpcs:[1009112]} && q.Step(255) is {Type:"report",TargetNpcs:[1010078]} &&
        q.Rewards is {Gil:2000,Items:[],OptionalItems:[{ItemId:7322,Count:1},{ItemId:7332,Count:1},
            {ItemId:7342,Count:1},{ItemId:5825,Count:2}]};

    private static StoryQuestSpawn Soldier(int seq,int row,int baseId,int name,double x,double y,double z,double yaw) =>
        new(65589,seq,row,name,name switch
        {
            1809=>"\u7b2c\u4e94\u5927\u968a\u528d\u9b25\u58eb",
            1810=>"\u7b2c\u4e94\u5927\u968a\u7e69\u9b25\u58eb",
            1811=>"\u7b2c\u4e94\u5927\u968a\u9a0e\u58eb",
            1812=>"\u7b2c\u4e94\u5927\u968a\u62f3\u9b25\u58eb",
            1813=>"\u7b2c\u4e94\u5927\u968a\u65d7\u624b",
            3179=>"\u7b2c\u516d\u5927\u968a\u9b54\u5c0e\u5148\u92d2",
            _=>throw new ArgumentOutOfRangeException(nameof(name))
        },baseId,50,156,x,y,z,yaw,null,"QST_GaiUse402 Level; candidate name");

    // Use e27EnemyRows for the three camps. The raw kill list reuses the first
    // matching base and would credit the same placement at several locations.
    private static readonly Dictionary<int,(int Bit,StoryQuestSpawn[] Enemies)> FourthGroups=new()
    {
        [5045803]=(0,[
            Soldier(3,5045805,61,1810,-443.218,-3.909,-295.072,-1.88845),
            Soldier(3,5045806,62,1811,-451.12,-4.148,-310.387,-.255159),
            Soldier(3,5045807,63,1812,-465.585,-4.008,-297.647,1.99352)]),
        [5045922]=(1,[
            Soldier(4,5045957,3566,3179,-472.328,-3.217,-241.401,.542659),
            Soldier(4,5045960,64,1813,-466.545,-3.433,-242.873,.278345),
            Soldier(4,5045961,63,1812,-468.135,-3.217,-239.57,.491385)]),
        [5046024]=(2,[
            Soldier(4,5046029,3566,3179,-528.63,-2.345,-287.698,-1.55828),
            Soldier(4,5046030,3566,3179,-552.99,-1.92,-304.173,.971194),
            Soldier(4,5046031,55,1809,-541.623,-1.92,-302.568,-.0121876)]),
        [5046034]=(4,[
            Soldier(4,5046037,61,1810,-593.52,-3.217,-391.507,-2.37388),
            Soldier(4,5046039,62,1811,-594.459,-3.146,-387.491,-2.68702),
            Soldier(4,5046040,55,1809,-589.934,-3.217,-385.761,-2.43647),
            Soldier(4,5046042,64,1813,-581.52,-3.768,-385.018,-2.26265),
            Soldier(4,5046043,64,1813,-594.63,-3.768,-379.002,-3.03467)])
    };

    private sealed class FourthProgress
    {
        public int Seq=3, Range, Kills, Mask;
        public readonly List<StoryQuestSpawn> Remaining=[];

        public Proof? Record(int ordinal,ActionKind kind,int row,int name,long life)
        {
            var stage=new Stage(1,1,65589,Seq,156);
            if (Seq>4) return null;
            if (kind==ActionKind.EnterRange)
            {
                if (Range!=0 || name!=0 || life!=0 || !FourthGroups.TryGetValue(row,out var group) ||
                    group.Enemies[0].TodoIndex!=Seq || (Mask & group.Bit)!=0) return null;
                Range=row;
                Remaining.AddRange(group.Enemies);
                return new Proof(stage,ordinal,true,kind,0,5000000,row);
            }
            if (kind==ActionKind.Talk)
            {
                if (Seq!=3 || Kills!=3 || row!=5045552 || name!=0 || life!=0) return null;
                Seq=4;
                Range=Kills=0;
                return new Proof(stage,ordinal,true,kind,0,1009966,row);
            }
            if (kind!=ActionKind.Defeat || life<=0 ||
                Remaining.FirstOrDefault(e=>e.LayoutInstanceId==row && e.BNpcNameId==name) is not {} enemy) return null;
            Remaining.Remove(enemy);
            Kills++;
            if (Seq==4 && Remaining.Count==0)
            {
                Mask|=FourthGroups[Range].Bit;
                Range=Kills=0;
                if (Mask==7) Seq=5;
            }
            return new Proof(stage,ordinal,true,kind,1,enemy.BNpcBaseId,row,name,Life:life);
        }
    }

    private static FourthProgress? RestoreFourth(QuestProgress p)
    {
        if (p.Station is not {History:{} history}) return null;
        var progress=new FourthProgress();
        for (int i=0;i<history.Length;i++)
        {
            var h=history[i];
            if (progress.Record(i+1,h.Kind,h.Instance,h.Name,h.Life)!=h) return null;
        }
        return progress.Seq==(p.Seq==255 ? 5 : p.Seq) ? progress : null;
    }

    internal static bool FourthComplete(QuestProgress p) => RestoreFourth(p) is {Seq:5,Mask:7};

    internal static void FourthCounters(QuestProgress p,IDictionary<string,int> counters)
    {
        if (RestoreFourth(p) is not {} current) return;
        counters["fourthRange"]=current.Range;
        counters["fourthKills"]=current.Kills;
        counters["fourthMask"]=current.Mask;
    }

    internal static bool FourthRescue(QuestProgress p)
    {
        if (p.Station is not {} journal || RestoreFourth(p) is not {Seq:3} current ||
            current.Record(journal.History.Length+1,ActionKind.Talk,5045552,0,0) is not {} talk) return false;
        p.Station=journal with {History=[..journal.History,talk]};
        return true;
    }

    public QuestOutcome Fourth(Operation op,string kind,int row,int name=0,long life=0) =>
        store.Mutate(op,new {kind="fourth",op.CharacterId,action=kind,row,name,life},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QRules().Catalog.Find(65589) is not {} q || !FourthReady(q) || log.Completed.Contains(65589) ||
                !log.Active.TryGetValue(65589,out var p) || p.Seq is not (3 or 4) || p.Station is not {} journal ||
                kind is not ("range" or "event-enemy-kill") || RestoreFourth(p) is not {} current ||
                current.Record(journal.History.Length+1,kind=="range" ? ActionKind.EnterRange : ActionKind.Defeat,
                    row,name,life) is not {} proof) return Refuse(kind,65589,"invalid-fourth-evidence");
            p.Station=journal with {History=[..journal.History,proof]};
            if (current.Seq!=p.Seq)
            {
                QuestRules.Advance(q,p);
                p.Counters.Clear();
            }
            else if (p.Seq==3) p.Counters["UI8AL"]=current.Kills;
            else p.Counters["UI8AH"]=System.Numerics.BitOperations.PopCount((uint)current.Mask);
            return new QuestOutcome(kind,65589,true,null,QuestRules.View(q.Id,p),false,false,null,[],p.Slot);
        });
}
