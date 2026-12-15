using static Reimagined.Runs.StationObjectives;

namespace Reimagined.Runs;

public sealed partial class RunService
{
    public static bool GatesEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        QuestRangeTable.SwitchOn && Environment.GetEnvironmentVariable("OF_QUEST_RANGE_FALLBACK")=="1" &&
        Environment.GetEnvironmentVariable("OF_GATES")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES")=="1" &&
        QuestBattlePrompt.ParseWire(Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")).Contains("66895");

    internal static bool GatesReady(QuestDef q) => q.Id==66895 && q.IsTrial && GatesEnabled &&
        q.Previous.SequenceEqual([66894]) && q.IssuerNpc==1006614 && q.ReceiverNpc==1008803 &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,4,255]) &&
        q.Steps.Where(s=>s.Seq is >=1 and <=3).All(s=>s.Type=="station-proof" && s.Kills.Count==0) &&
        q.Step(4)?.TargetNpcs.Contains(1008706)==true && q.Trade==null &&
        q.Rewards is {Gil:2283,Items:[],OptionalItems:[{ItemId:6250,Count:1},{ItemId:6251,Count:1},{ItemId:5825,Count:2}]};

    // QST_GaiUse215 listener groups. The alternative branches repeat base IDs in
    // spawn-groups-e25d, so use the distinct legacy layout rows for those sites.
    private static StoryQuestSpawn GateEnemy(int seq,int row,int baseId,int nameId,double x,double y,double z,double? yaw=null) =>
        new(66895,seq,row,nameId,nameId switch
        {
            2678=>"\u7901\u9c57\u8b77\u885b",2679=>"\u7901\u722a\u8b77\u885b",2680=>"\u7901\u68d8\u8b77\u885b",2681=>"\u7901\u9f52\u8b77\u885b",2682=>"\u6d77\u86c7\u963b\u7919\u8005",
            _=>throw new ArgumentOutOfRangeException(nameof(nameId))
        },baseId,50,138,x,y,z,yaw??0,null,yaw.HasValue ? "TC Level, candidate name" : "QST_GaiUse215 legacyQuest candidate");

    private static readonly Dictionary<int,StoryQuestSpawn[]> GateWaves=new()
    {
        [4628666]=[
            GateEnemy(1,4628675,2890,2678,-239.619,-41.3,-240.368,.6198),
            GateEnemy(1,4628676,2891,2679,-240.013,-41.421,-244.949,.4179)],
        [4628667]=[
            GateEnemy(1,4628678,2890,2678,-200.1691,-42,-255.0322),
            GateEnemy(1,4628679,2891,2679,-201.2233,-41.7957,-259.4238)],
        [4628668]=[
            GateEnemy(2,4628680,2892,2680,-245.823,-42,-310.833,.6878),
            GateEnemy(2,4628681,2893,2678,-251.965,-42,-308.938,1.1992),
            GateEnemy(2,4628682,2894,2679,-249.602,-42,-311.559,.925),
            GateEnemy(2,4628683,2895,2681,-247.223,-42,-318.567,.2689)],
        [4628669]=[
            GateEnemy(2,4628684,2892,2680,-195.9482,-39.9655,-327.0266),
            GateEnemy(2,4628685,2893,2678,-193.1199,-39.7579,-330.5306),
            GateEnemy(2,4628687,2894,2679,-194.9524,-39.6944,-331.0909),
            GateEnemy(2,4628688,2895,2681,-197.9418,-39.3175,-333.8912)],
        [4628672]=[
            GateEnemy(3,4628692,2896,2680,-306.463,-40.472,-317.234,2.4182),
            GateEnemy(3,4628693,2897,2681,-313.268,-41.122,-324.11,1.799),
            GateEnemy(3,4628694,2898,2682,-306.776,-40.87,-320.946,2.1952)]
    };

    // The first valid range at each gate locks that branch. Rebuild the same
    // remaining set for both login and field spawning, independent of kill order.
    private sealed class GateProgress
    {
        public int Seq=1, Range, Kills;
        public readonly List<StoryQuestSpawn> Remaining=[];
        public Proof? Record(int ordinal,string kind,int row,int name,long life)
        {
            var stage=new Stage(1,1,66895,Seq,138);
            if (Range==0)
            {
                if (kind!="range" || name!=0 || life!=0 || !GateWaves.TryGetValue(row,out var wave) ||
                    wave[0].TodoIndex!=Seq) return null;
                Range=row;
                Remaining.AddRange(wave);
                return new Proof(stage,ordinal,true,ActionKind.EnterRange,0,5000000,row);
            }
            if (kind!="event-enemy-kill" || life<=0 ||
                Remaining.FirstOrDefault(e=>e.LayoutInstanceId==row && e.BNpcNameId==name) is not {} target) return null;
            Remaining.Remove(target);
            Kills++;
            if (Remaining.Count==0) { Seq++; Range=Kills=0; }
            return new Proof(stage,ordinal,true,ActionKind.Defeat,1,target.BNpcBaseId,row,name,Life:life);
        }
    }

    private static GateProgress? RestoreGates(QuestProgress p)
    {
        if (p.Station is not {History:{} history}) return null;
        var state=new GateProgress();
        for (int i=0;i<history.Length;i++)
        {
            var proof=history[i];
            string kind=proof.Kind==ActionKind.EnterRange ? "range" : "event-enemy-kill";
            if (state.Record(i+1,kind,proof.Instance,proof.Name,proof.Life)!=proof) return null;
        }
        return state.Seq==(p.Seq==255 ? 4 : p.Seq) ? state : null;
    }

    internal static bool GatesCleared(QuestProgress p) => RestoreGates(p) is {Seq:4};
    internal static void GateCounters(QuestProgress p,IDictionary<string,int> counters)
    {
        if (RestoreGates(p) is not {} state) return;
        counters["gateRange"]=state.Range;
        counters["gateKills"]=state.Kills;
    }

    public QuestOutcome Gates(Operation op,string kind,int row,int name=0,long life=0) =>
        store.Mutate(op,new {kind="gates",op.CharacterId,action=kind,row,name,life},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QRules().Catalog.Find(66895) is not {} q || !GatesReady(q) || log.Completed.Contains(66895) ||
                !log.Active.TryGetValue(66895,out var p) || p.Seq is <1 or >3 || p.Station is not {} journal ||
                RestoreGates(p) is not {} progress ||
                progress.Record(journal.History.Length+1,kind,row,name,life) is not {} proof)
                return Refuse(kind,66895,"invalid-gate-evidence");
            p.Station=journal with {History=[..journal.History,proof]};
            if (progress.Seq!=p.Seq)
            {
                QuestRules.Advance(q,p);
                p.Counters.Clear();
            }
            return new QuestOutcome(kind,66895,true,null,QuestRules.View(q.Id,p),false,false,null,[],p.Slot);
        });
}
