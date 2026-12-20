using System.Numerics;
using System.Text.Json;

namespace Reimagined.Runs;

public sealed partial class QuestRules
{
    public static bool MoogleEnabled => DawnEnabled && QuestBattlePrompt.TrialSelected("66726") &&
        Environment.GetEnvironmentVariable("OF_MOOGLE_ESCORT")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN")=="1";

    internal static readonly int[] MoogleWarnings=[4500863,4500869,4500872,4500873,4500875,4500877];

    // Check the placements discarded by the generic catalog reader. A warning
    // range and a coincident object are not substitutes for the target.
    internal static bool MoogleMetadata(JsonElement quest,JsonElement trial)
    {
        static int Number(JsonElement obj,string key) =>
            obj.ValueKind==JsonValueKind.Object && obj.TryGetProperty(key,out var v) &&
            v.ValueKind==JsonValueKind.Number && v.TryGetInt32(out var n) ? n : -1;
        if (Number(trial,"stopAt")!=7 || !trial.TryGetProperty("escort",out var e) ||
            Number(e,"territoryId")!=152 || Number(e,"guardLevelRow")!=4515258 ||
            Number(e,"arrivalLevelRow")!=4550125 || Number(e,"wardLevelRow")!=4516242 ||
            !e.TryGetProperty("rangeProgress",out var effects) || effects.ValueKind!=JsonValueKind.False ||
            !e.TryGetProperty("rangeLevelRows",out var rows) || rows.ValueKind!=JsonValueKind.Array ||
            !rows.EnumerateArray().Select(x=>x.ValueKind==JsonValueKind.Number && x.TryGetInt32(out var r)?r:-1)
                .SequenceEqual(MoogleWarnings)) return false;
        foreach (var step in quest.GetProperty("steps").EnumerateArray())
        {
            var targets=step.GetProperty("targetEnpc");
            var expected=Number(step,"seq") switch
            {
                0=>(133,1170796), 1=>(133,4491746), 3 or 4=>(152,4491855),
                5=>(152,4491865), 255=>(153,4307834), _=>(0,0)
            };
            if (expected.Item1==0 ? targets.GetArrayLength()!=0 :
                targets.GetArrayLength()!=1 || (Number(targets[0],"territoryId"),Number(targets[0],"levelRow"))!=expected)
                return false;
        }
        return true;
    }

    internal static bool MoogleShape(QuestDef q) => MoogleEnabled &&
        q is {Id:66726,IsTrial:true,OfflineMoogle:false,MoogleStopAtDuty:true,Level:50,Previous:[66725],
            PreviousJoin:"all",IssuerNpc:1000692,ReceiverNpc:1007862,Trade:null,QuestBattleIds:[],InstanceCfcIds:[66],
            Steps:[
                {Seq:0,Type:"accept",TargetNpcs:[1000692]}, {Seq:1,Type:"talk",TargetNpcs:[1008275]},
                {Seq:2,Type:"enter-area"}, {Seq:3,Type:"talk",TargetNpcs:[1008276]},
                {Seq:4,Type:"escort",TargetNpcs:[1008276],TargetEobjs:[2003347]},
                {Seq:5,Type:"talk",TargetNpcs:[1008277]}, {Seq:6,Type:"interact-eobj",TargetEobjs:[2003046]},
                {Seq:7,Type:"instance-entry",DutyClearCfcId:null or 66}, {Seq:8,Type:"instance-entry",DutyClearCfcId:null},
                {Seq:255,Type:"report",TargetNpcs:[1007862]}]} &&
        q.Steps.All(s=>s.Kills.Count==0 && s.QuestBattleId==0 &&
            (s.Seq is 4 or 6 || s.TargetEobjs.Count==0)) &&
        q.Step(4)!.TargetEobjPlacements.SetEquals([(2003347,4550125)]) &&
        q.Step(6)!.TargetEobjPlacements.SetEquals([(2003046,4516242)]);

    internal bool MoogleReady(QuestDef q) =>
        MoogleShape(q) && Catalog.Find(66725) is {} dawn && DawnReady(dawn);
}

public sealed partial class RunService
{
    public bool MoogleRouteReady => questRules?.Catalog.Find(66726) is {} q && questRules.MoogleReady(q) &&
        questRanges is {} t && t.Find(66726,4500856).ToArray() is
            [{Seq:2,EventType:10,Territory:152,Counter:"UI8AL",Threshold:1,ServerEffect:"set-counter"}] &&
        QuestRules.MoogleWarnings.All(level=>t.Find(66726,level).ToArray() is
            [{Seq:4,Territory:152,EventType:10,Counter:null,ServerEffect:"none"}]);

    // NPC and EObj placements in npcs/{133,152}.json. The 6m interaction
    // radius is the same engineering limit used on the preceding route.
    private static readonly Vector3 MoogleStart=new(-542.9019f,11.4248f,62.269f);
    private static readonly Vector3 MoogleEnd=new(-318.6156f,12.2549f,-35.033f);
    internal static bool AtMoogleDestination(Vector3 pos) => Vector3.DistanceSquared(pos,MoogleEnd)<=36f;

    public readonly record struct MoogleSite(string Action,int Seq,int Scene,int Zone,int Npc,int Eobj,int Instance,Vector3 Feet)
    {
        public bool Valid => (Action,Seq,Scene,Zone,Npc,Eobj,Instance) switch
        {
            ("accept",0,0,133,1000692,0,1170796) => Vector3.DistanceSquared(Feet,new(-258.8083f,-5.7735f,-27.2374f))<=36,
            ("talk",1,2,133,1008275,0,4491746) => Vector3.DistanceSquared(Feet,new(180.0334f,-2.2673f,-245.4838f))<=36,
            ("range",2,3,152,0,0,4500856) => true, // QuestRange checks EVENTRANGE0's full box.
            ("talk",3,8,152,1008276,0,4491855) or ("escort-retry",4,17,152,1008276,0,4491855) =>
                Vector3.DistanceSquared(Feet,MoogleStart)<=36,
            ("interact",4,0,152,0,2003347,4550125) => AtMoogleDestination(Feet),
            ("talk",5,20,152,1008277,0,4491865) => Vector3.DistanceSquared(Feet,new(-317.6576f,12.2303f,-37.3028f))<=36,
            ("interact",6,25,152,0,2003046,4516242) => Vector3.DistanceSquared(Feet,new(-318.6237f,12.2529f,-35.05f))<=36,
            ("complete",255,35,153,1007862,0,4307834) => Vector3.DistanceSquared(Feet,new(-140.032f,8.6655f,280.8728f))<=36,
            _ => false
        };
    }

    private static QuestProgress? MoogleProgress(ClientQuestLog log,int seq) =>
        log.Completed.Contains(66725) && !log.Completed.Contains(66726) &&
        log.Active.GetValueOrDefault(66726) is {MoogleRoute:true,PendingDutyReturn:null} p &&
        p.Seq==seq && p.Counters.GetValueOrDefault("UI8AL")==0 ? p : null;

    private static QuestOutcome MoogleEntry(string name,QuestProgress p) =>
        new(name,66726,true,null,QuestRules.View(66726,p),false,false,null,[],p.Slot);

    public QuestOutcome MoogleObjective(Operation op,MoogleSite site) =>
        store.Mutate(op,new {kind="moogle-objective",op.CharacterId,site.Action,site.Seq,site.Instance},state=>
        {
            var c=Own(state,op);
            RequireOutsideRunOrField(state,c);
            if (!MoogleRouteReady || site.Seq is not (1 or 5 or 6) || !site.Valid ||
                MoogleProgress(LogOf(c),site.Seq) is not {} p)
                return Refuse(site.Action,66726,"invalid-moogle-step");
            QuestRules.Advance(QRules().Catalog.Find(66726)!,p);
            return MoogleEntry(site.Action,p);
        });

    public bool CanBindMoogle(Operation op,MoogleSite site) =>
        site.Valid && site.Action is "talk" or "escort-retry" && site.Seq is 3 or 4 &&
        MoogleRouteReady && store.Read(state=>Own(state,op).ClientQuests is {} log && MoogleProgress(log,site.Seq)!=null);

    // Spawn first, then commit the conversation and actor together. A failed
    // spawn leaves step 3 intact. A retry never advances the quest.
    public QuestOutcome BindEscort(Operation op,MoogleEscort escort,FieldStation station,MoogleSite site,
        string actor,Vector3 position,out MoogleEscort.Attempt? bound)
    {
        bound=null;
        if (station.Owner!=op.OwnerId || station.Character!=op.CharacterId ||
            !(Vector3.DistanceSquared(position,MoogleStart)<=36) || !CanBindMoogle(op,site))
            return Refuse(site.Action,66726,"invalid-escort-start");
        MoogleEscort.Attempt? current=null;
        try
        {
            var result=store.Mutate(op,new {kind="moogle-bind",op.CharacterId,site.Seq,station.Attempt,actor},state=>
            {
                var c=Own(state,op);
                RequireOutsideRunOrField(state,c);
                var log=LogOf(c);
                if (MoogleProgress(log,site.Seq) is not {} p ||
                    escort.Begin(station,log,site.Npc,site.Instance,4515258,actor,true,site.Seq) is not {} attempt)
                    return Refuse(site.Action,66726,"invalid-escort-start");
                current=attempt;
                if (site.Seq==3) QuestRules.Advance(QRules().Catalog.Find(66726)!,p);
                p.EscortAttempt=attempt.Id;
                return MoogleEntry(site.Action,p);
            });
            if (result.Accepted && current is null) return Refuse(site.Action,66726,"stale-escort-bind");
            if (result.Accepted) bound=current;
            return result;
        }
        finally { if (bound==null && current!=null) escort.Revoke(current); }
    }

    private static bool BoundMoogle(Operation op,MoogleEscort escort,MoogleEscort.Attempt attempt,ClientQuestLog log) =>
        attempt.Station.Owner==op.OwnerId && attempt.Station.Character==op.CharacterId &&
        MoogleProgress(log,4)?.EscortAttempt==attempt.Id && escort.Owns(attempt,attempt.Station,log);

    // Called exclusively by the field tick. A client event never supplies this observation.
    public bool ObserveMoogleArrival(Operation op,MoogleEscort escort,MoogleEscort.Attempt attempt,Vector3 position) =>
        MoogleRouteReady && store.Read(state=>Own(state,op).ClientQuests is {} log &&
            BoundMoogle(op,escort,attempt,log) && AtMoogleDestination(position) &&
            (escort.FieldArrival || escort.ObserveField(attempt,log,position)));

    public QuestOutcome EscortContact(Operation op,MoogleEscort escort,MoogleEscort.Attempt attempt,
        MoogleSite site,Vector3 position) =>
        store.Mutate(op,new {kind="moogle-contact",op.CharacterId,attempt.Id,site.Instance},state=>
        {
            var c=Own(state,op);
            RequireOutsideRunOrField(state,c);
            var log=LogOf(c);
            if (!MoogleRouteReady || !site.Valid || site.Action!="interact" || site.Seq!=4 ||
                !BoundMoogle(op,escort,attempt,log)) return Refuse("interact",66726,"escort-lost");
            if (!escort.FieldArrival || !AtMoogleDestination(position) ||
                escort.Inspect(attempt.Station,log,site.Eobj,site.Instance,attempt,true)!=MoogleEscort.Contact.ArrivalCandidate)
                return Refuse("interact",66726,"escort-waiting");
            var p=log.Active[66726];
            p.EscortAttempt=null;
            QuestRules.Advance(QRules().Catalog.Find(66726)!,p);
            return MoogleEntry("interact",p);
        });
}
