using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>Optional job routes share the authoritative death loop. No client command supplies a death.</summary>
public interface IJobEventRoute
{
    bool Handles(int id);
    bool BlocksGrant(int id);
    QuestOutcome Handle(Func<string, Operation> next, int id, string op, JsonObject message);
    IReadOnlyList<StoryQuestSpawn> Filter(IReadOnlyList<StoryQuestSpawn> source);
    QuestOutcome Defeat(Func<string, Operation> next, int id, int seq, int row, int name, string? actor, string receipt);
}

/// <summary>Optional inventory-backed deliveries. Quest-only hosts need no production module.</summary>
public interface IQuestDelivery
{
    bool Handles(int id, string op);
    bool BlocksGrant(int id);
    QuestOutcome Handle(Func<string, Operation> next, int id, string op, JsonObject message);
    void Invalidate();
    void ResetSession();
}

/// <summary>
/// Rules-side adapter between the Python protocol front (work/original-client-run/event_flow.py) and the quest log / shops of RunService.Quests.cs.
/// It only builds the JSON-line messages and never touches sockets. The contract is documented in work/lane-events/PATCH.md:
///
///   front -> rules  {"type":"quest-sync"}                                   -> {"type":"quest-state", active[], completed[], attuned[], level, jobId}
///   front -> rules  {"type":"quest-op","ctx","op":"accept|talk|complete","questId","npc","choice"}   -> {"type":"quest-result","ctx",...}
///   front -> rules  {"type":"shop-op","ctx","op":"buy","shopId","index","qty"}                       -> {"type":"shop-result","ctx",...}
///   front -> rules  {"type":"shop-op","ctx","op":"sell","shopId","container","slot"}  (E19: whole stack; result qty = units sold)
///   quest-op complete on a guild-join quest (65719) completes it directly without reward (E19, RunService.GuildJoin): completeFlag, no entry
///   front -> rules  {"type":"aetheryte-op","ctx","op":"attune","id"}                                -> {"type":"aetheryte-result","ctx",...}
///   front -> rules  {"type":"quest-grant","quests":[..]}  (test aid)                                 -> {"type":"quest-state", ...}
///   rules -> front  {"type":"quest-update","entry":{..}}  after an enemy-defeated that moved a counter
///   E25-B (work/e25b/for-A.md): quest-op "interact" {questId, eobj, instance?, action?}; "emote" {questId, npc, emote};
///   "battle-result" {questId, questBattleId, won}; "duty-cleared" {cfcId} (result.updated = every quest entry that advanced)
///
/// Entry = {slot, quest, seq, flags, acceptJob, vars:[6 bytes], counters:{UI8AL:n}}. Refusals are accepted:false results with a reason, never exceptions.
/// </summary>
public sealed class QuestHost(RunService runs, Func<string, Operation> op, Action<string> say, Action<IReadOnlyList<StoryQuestSpawn>>? setQuestSpawns = null)
{
    public const string EventEnemyCapability = "event-enemies"; // exact existing generator/data spelling (plural)
    public static bool EventEnemiesEnabled => QuestCatalog.FrontServedCapabilities.Contains(EventEnemyCapability);
    /// <summary>E26-stations (StationTrial.cs; both default off = every line below behaves as before; set by the live Bridge only, as plain
    /// members so this file needs no other type). EventEnemiesOn = the served capability OR the trial switch OF_QUEST_EVENT_ENEMIES=1 of this
    /// host instance. StationBattleEnter (questId, questBattleId, npc, eobj, instance, eventItem) answers the op "battle-enter" (OF_QUEST_BATTLE).</summary>
    public Func<System.Numerics.Vector3?>? FieldPosition { get; set; }
    public Func<int>? CurrentTerritory { get; set; }
    public bool StationEventEnemies { get; set; }
    internal bool LimsaRescueTrial { get; init; }
    internal bool OreTrial { get; init; }
    internal bool StoneTrial { get; init; }
    // A fresh field process reuses spawn ids and starts generation numbers over.
    private static readonly string FieldSession=Guid.NewGuid().ToString("N");
    internal Func<string,int,string,bool>? WineDeath { get; init; }

    // 66347. All three NPCs use field positions. Never accept a claim that
    // the prompt itself won, including on the scene-finish and retry paths.
    private bool ContestSite(string action, JsonObject m)
    {
        if (CurrentTerritory?.Invoke() is not {} zone || FieldPosition?.Invoke() is not {} feet ||
            m["seq"] == null || m["scene"] == null || (bool?)m["cancelled"] == true || m["won"] != null ||
            (int?)m["eobj"] is not (null or 0) || (int?)m["eventItem"] is not (null or 0)) return false;
        int I(string key) => (int?)m[key] ?? 0;
        return (action, zone, I("npc"), I("instance"), I("seq"), I("scene")) switch
        {
            ("accept", QuestContest.From, QuestContest.Issuer, 4259850, 0, 0) =>
                StationBattleEnter != null && StationBattleCheck != null && I("questBattleId") == 0 &&
                System.Numerics.Vector3.DistanceSquared(feet, new(710.914f, 66.027f, -277.649f)) <= 36,
            ("battle-check" or "battle-enter", QuestContest.From, QuestContest.Keeper, QuestContest.Marker, 1, 2) =>
                I("questBattleId") == QuestContest.Battle && I("kind") == 10 && QuestContest.AtKeeper(feet),
            ("complete", QuestContest.Destination, QuestContest.Reporter, 4258355, 255, 5) =>
                I("questBattleId") == 0 && (int?)m["choice"] == -1 &&
                System.Numerics.Vector3.DistanceSquared(feet, new(560.357f, 20.753f, 455.894f)) <= 36,
            _ => false
        };
    }

    private bool WineSite(int quest,string action,JsonObject m)
    {
        if (CurrentTerritory?.Invoke() is not {} zone || FieldPosition?.Invoke() is not {} feet ||
            (bool?)m["cancelled"]==true || m["seq"]==null || m["scene"]==null ||
            (int?)m["eobj"] is not (null or 0)) return false;
        int I(string key)=>(int?)m[key]??0;
        bool bottle=quest==66273 && action!="accept";
        var site=bottle ? new System.Numerics.Vector3(-165.911f,9.869f,-81.315f) : new(-334.035f,-.801f,148.943f);
        if ((zone,I("npc"),I("instance"))!=(bottle ? (153,1000590,1146551) : (139,1006193,4250526)) ||
            !(System.Numerics.Vector3.DistanceSquared(feet,site)<=36)) return false;
        if (action=="accept") return I("seq")==0 && I("scene")==0 && I("eventItem")==0;
        if (I("seq")!=255) return false;
        if (action=="complete") return I("scene")==3 && I("eventItem")==0 &&
            (bottle ? (int?)m["choice"] is >=0 and <=3 : (int?)m["choice"]==-1);
        return action=="hand-over" && I("scene")==2 && I("eventItem")== (bottle ? 2000594 : 2003009) &&
            I("result")==1 && m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1 &&
            m["items"] is JsonArray {Count:1} items && items[0] is JsonObject item &&
            (int?)item["count"]==(bottle ? 1 : 3) && (int?)item["eventItemId"]==I("eventItem");
    }

    // Towns and interiors have no field session; never accept a client position
    // from the quest operation as an alternative to server-owned town feet.
    internal Func<System.Numerics.Vector3?>? TownPosition { get; init; }
    internal Func<int,string,JsonObject,bool>? ExpansionGate { get; init; }
    internal bool ExpansionPatrol { get; init; }
    internal Func<int,string?,ExpansionQuestSite?>? ExpansionEmote { get; init; }
    public IQuestDelivery? ArtisanHandIns { get; init; }
    internal MsqBatchBridge? Batch { get; init; }
    internal HwJobBridge? HwJobs { get; init; }
    public IJobEventRoute? JobEvents { get; init; }
    private System.Numerics.Vector3? QuestFeet(int zone) => FieldPosition?.Invoke() ??
        (zone is 129 or 132 or 133 or 212 ? TownPosition?.Invoke() : null);

    // 66726 field contact. Only the field tick records arrival. Interaction
    // consumes that observation after rechecking this actor and both positions.
    internal Func<int,bool>? LeviathanAt { get; set; }

    private QuestOutcome LeviathanAction(string action,JsonObject m)
    {
        QuestOutcome Deny(string reason)=>new(action,66897,false,reason,null,false,false,null,[]);
        int? I(string key)=>m[key] is JsonValue v && v.TryGetValue<int>(out var n) ? n : null;
        if (action=="abandon") return runs.QuestAbandon(op("quest-abandon"),66897);
        if (action is not ("accept" or "complete") || LeviathanAt==null || !runs.LeviathanRouteReady)
            return Deny("leviathan-duty-unavailable");
        int zone=action=="accept" ? 135 : 198;
        if (CurrentTerritory?.Invoke()!=zone || !LeviathanAt(zone) ||
            (zone==135 ? FieldPosition?.Invoke() : TownPosition?.Invoke()) is not {} feet ||
            I("territory")!=zone || I("eobj")!=0 || I("choice")!=-1 || I("result")!=1 ||
            I("seq") is not {} seq || I("scene") is not {} scene || I("npc") is not {} npc ||
            I("instance") is not {} instance ||
            m.Any(pair=>pair.Key is "won" or "arrived" or "alive" or "approved" or "cleared" or "reward" or "registration" or
                "cancelled" or "dutyInstance" or "cfcId" or "listener" or "attempt" or "questBattleId"))
            return Deny("invalid-leviathan-site");
        var site=new RunService.LeviathanSite(action,seq,scene,zone,npc,instance,feet);
        return action=="accept" ? runs.LeviathanAccept(op("leviathan-accept"),site)
            : runs.LeviathanReport(op("leviathan-report"),site,-1);
    }

    internal Func<int,bool>? MoogleDutyAt { get; set; }
    private readonly MoogleEscort moogleEscort=new();
    private MoogleEscort.Attempt? moogleAttempt;
    private long moogleSerial;
    private bool moogleAtTarget;
    private Func<string,string?>? beginMoogle;
    private Func<string,string,(bool Alive,bool Arrived,System.Numerics.Vector3? Position)>? readMoogle;
    private Action<string,string?>? endMoogle;

    public void AttachMoogleEscort(Func<string,string?> begin,
        Func<string,string,(bool Alive,bool Arrived,System.Numerics.Vector3? Position)> status,
        Action<string,string?> end)
    {
        ArgumentNullException.ThrowIfNull(begin);
        ArgumentNullException.ThrowIfNull(status);
        ArgumentNullException.ThrowIfNull(end);
        if (beginMoogle!=null) throw new InvalidOperationException("Moogle already attached");
        (beginMoogle,readMoogle,endMoogle)=(begin,status,end);
    }

    public bool MoogleEscortReady => beginMoogle!=null && readMoogle!=null && endMoogle!=null &&
        FieldPosition!=null && CurrentTerritory!=null && runs.MoogleRouteReady;

    public void ResetMoogleEscort()
    {
        moogleAtTarget=false;
        if (moogleAttempt is not {} attempt) return;
        moogleAttempt=null;
        moogleEscort.Revoke(attempt);
        endMoogle?.Invoke(attempt.Station.Character,attempt.Actor);
    }

    private (bool Alive,bool Arrived,System.Numerics.Vector3? Position) CurrentMoogle(MoogleEscort.Attempt a)
    {
        if (readMoogle!=null && CurrentTerritory?.Invoke()==152)
        {
            var status=readMoogle(a.Station.Character,a.Actor);
            if (status is {Alive:true,Position:{} p} && float.IsFinite(p.X) && float.IsFinite(p.Y) && float.IsFinite(p.Z))
                return status;
        }
        ResetMoogleEscort();
        return default;
    }

    public void ObserveMoogleEscort()
    {
        if (moogleAttempt is not {} a) return;
        if (!QuestRules.MoogleEnabled) { ResetMoogleEscort(); return; }
        if (CurrentMoogle(a) is not {Alive:true,Arrived:true,Position:{} at}) { moogleAtTarget=false; return; }
        if (!moogleAtTarget)
            moogleAtTarget=runs.ObserveMoogleArrival(op("moogle-observe"),moogleEscort,a,at);
    }

    private QuestOutcome MoogleAction(string action,JsonObject m)
    {
        QuestOutcome Deny(string reason)=>new(action,66726,false,reason,null,false,false,null,[]);
        int I(string key)=>m[key] is JsonValue v && v.TryGetValue<int>(out var n) ? n : -1;
        if (action=="abandon")
        {
            var outcome=runs.QuestAbandon(op("quest-abandon"),66726);
            if (outcome.Accepted) ResetMoogleEscort();
            return outcome;
        }
        if (!MoogleEscortReady) return Deny("moogle-unavailable");
        if (action is "complete" or "scene-finished")
        {
            if (!QuestRules.MoogleTrial || MoogleDutyAt==null) return Deny("moogle-duty-unavailable");
            int here=action=="scene-finished" ? 152 : 153;
            if (CurrentTerritory?.Invoke()!=here || !MoogleDutyAt(here) || FieldPosition?.Invoke() is not {} at ||
                I("territory")!=here || I("result")!=1 || I("eobj")!=0 || (bool?)m["cancelled"]==true ||
                m.ContainsKey("choice") && (int?)m["choice"]!=-1 ||
                m.Any(pair=>pair.Key is "arrived" or "alive" or "won" or "actor" or "attempt" or "guard" or "approved" or
                    "cfcId" or "questBattleId" or "cleared" or "reward" or "dutyInstance" or "registration"))
                return Deny("invalid-moogle-site");
            if (action=="scene-finished")
                return (I("seq"),I("scene"),I("listener"),I("npc"),I("instance"))==(8,32,5020000,0,1067)
                    ? runs.MoogleReturn(op("moogle-return"),here) : Deny("invalid-moogle-return");
            if ((I("seq"),I("scene"),I("npc"),I("instance"))!=(255,35,1007862,4307834) ||
                !m.ContainsKey("choice")) return Deny("invalid-moogle-report");
            return runs.MoogleReport(op("moogle-report"),new(action,255,35,here,1007862,0,4307834,at),-1);
        }
        if (action is "duty-cleared" or "battle-result" or "battle-enter") return Deny("moogle-duty-unavailable");
        if (CurrentTerritory?.Invoke() is not {} zone || QuestFeet(zone) is not {} feet ||
            m["territory"]!=null && I("territory")!=zone || (bool?)m["cancelled"]==true || I("result")!=1 ||
            m.ContainsKey("choice") && (int?)m["choice"]!=-1 ||
            m.Any(pair=>pair.Key is "arrived" or "alive" or "won" or "actor" or "attempt" or "guard" or "approved" or "cfcId"))
            return Deny("invalid-moogle-site");
        var site=new RunService.MoogleSite(action,I("seq"),I("scene"),zone,I("npc"),I("eobj"),I("instance"),feet);
        if (!site.Valid) return Deny("invalid-moogle-site");
        if (action=="accept")
        {
            var accepted=runs.QuestAccept(op("quest-accept"),66726,site.Npc);
            if (accepted.Accepted) ResetMoogleEscort();
            return accepted;
        }
        if (action=="range")
        {
            if (I("listener")!=5000000 || I("levelRow")!=site.Instance) return Deny("invalid-escort-range");
            return runs.QuestRange(op("quest-range"),66726,site.Instance,zone,feet);
        }
        if (site.Seq is 1 or 5 or 6) return runs.MoogleObjective(op("moogle-step"),site);
        if (site.Seq==3 || action=="escort-retry")
        {
            var operation=op("moogle-bind");
            if (!runs.CanBindMoogle(operation,site)) return Deny("invalid-moogle-step");
            if (moogleAttempt is {} previous && CurrentMoogle(previous).Alive) return Deny("escort-active");
            var character=operation.CharacterId;
            if (beginMoogle!(character) is not {Length:>0} actor) return Deny("escort-unavailable");
            try
            {
                if (readMoogle!(character,actor) is not {Alive:true,Arrived:false,Position:{} at})
                    return Deny("escort-unavailable");
                var station=new RunService.FieldStation(operation.OwnerId,character,66726,++moogleSerial,4,152);
                var outcome=runs.BindEscort(operation,moogleEscort,station,site,actor,at,out var bound);
                if (outcome.Accepted) { moogleAttempt=bound; moogleAtTarget=false; }
                return outcome;
            }
            finally { if (moogleAttempt==null) endMoogle!(character,actor); }
        }
        if (moogleAttempt is not {} current || CurrentMoogle(current) is not {Alive:true,Position:{} position} live)
            return Deny("escort-lost");
        if (!live.Arrived || !moogleAtTarget) { moogleAtTarget=false; return Deny("escort-waiting"); }
        var result=runs.EscortContact(op("moogle-contact"),moogleEscort,current,site,position);
        if (result.Accepted || result.Reason=="escort-lost") ResetMoogleEscort();
        return result;
    }

    private string? ArchonError(string action,JsonObject m)
    {
        if (!runs.ArchonReady || StationBattleEnter==null || StationBattleCheck==null) return "archon-off";
        int I(string key)=>(int?)m[key]??0;
        if (m["seq"]==null || m["scene"]==null || (bool?)m["cancelled"]==true || m["won"]!=null ||
            I("eventItem")!=0 || I("action")!=0 || I("cfcId")!=0 ||
            (action is "battle-check" or "room-arrival" ? (int?)m["result"] is not (null or 1) : I("result")!=1))
            return "archon-context";
        if (CurrentTerritory?.Invoke() is not {} zone || m["territory"]!=null && I("territory")!=zone)
            return "archon-position";
        var battle=action is "battle-enter" or "battle-check";
        if (battle ? I("kind")!=11 || (int?)m["requestKind"] is not (null or 11) || I("questBattleId")!=5060 ||
                     I("eobj")!=2002252 || I("npc")!=0
                   : I("eobj")!=0 || I("questBattleId")!=0)
            return "archon-context";
        if (action=="room-arrival")
            return (zone,I("seq"),I("scene"),I("npc"),I("instance"))==(140,4,11,0,0) ? null : "archon-context";

        (int Zone,System.Numerics.Vector3 At)? site=(action,I("seq"),I("scene"),I("npc"),I("instance")) switch
        {
            ("accept",0,1,1006690,4259225) => (212,new(39.292f,1.205f,.809f)),
            ("talk",1,2,1006578,4265821) => (140,new(-467.254f,22.997f,-475.189f)),
            ("talk",2,3,1006633,4265831) => (140,new(-396.750f,27.874f,-739.284f)),
            ("battle-check" or "battle-enter",3,7,0,4301817) => (140,new(-662.24f,62.3475f,-805.4759f)),
            ("complete",255,12,1006578,4265821) when (int?)m["choice"] is >=0 and <=3 or 3183 or 3191 or 27677 or 5826
                => (140,new(-467.254f,22.997f,-475.189f)),
            _ => null
        };
        if (site is not {} target) return "archon-context";
        if (zone!=target.Zone || QuestFeet(zone) is not {} feet ||
            !(System.Numerics.Vector3.DistanceSquared(feet,target.At)<=36)) return "archon-position";
        return battle && !runs.ArchonEntryReady(op("archon-entry-check")) ? "archon-entry" : null;
    }

    private bool ThunderSite(string action,JsonObject m)
    {
        if (!QuestRules.ThunderTrial || !runs.RangeAttached || CurrentTerritory?.Invoke()!=152 ||
            m["seq"]==null || m["scene"]==null || (bool?)m["cancelled"]==true || m["won"]!=null ||
            (int?)m["territory"] is not (null or 152) || (int?)m["eobj"] is not (null or 0) ||
            (int?)m["questBattleId"] is not (null or 0)) return false;
        int I(string key)=>(int?)m[key]??0;
        if (action=="range")
            return (I("seq"),I("scene"),I("levelRow"),I("npc"))==(4,12,8361398,0) &&
                (int?)m["instance"] is null or 8361398 && (int?)m["listener"] is null or 5000000 &&
                (int?)m["result"] is null or 1;
        if (action=="scene-finished")
            return (I("seq"),I("scene"),I("territory"),I("npc"))==(6,18,152,0) &&
                (int?)m["instance"] is null or 374 && (int?)m["listener"] is null or 5020000 &&
                (int?)m["result"] is null or 1;
        if (I("result")!=1 || FieldPosition?.Invoke() is not {} feet) return false;
        System.Numerics.Vector3? site=(action,I("seq"),I("scene"),I("npc"),I("instance")) switch
        {
            ("accept",0,1,1009097,4841613) => new(22.887f,-3.774f,211.170f),
            ("talk",1,2,1009098,4867981) => new(262.721f,-8.996f,-77.906f),
            ("talk",2,4,1033555,8361396) => new(193.598f,-22.343f,-399.890f),
            ("talk",3,6,1009119,4841604) => new(106.883f,-27.519f,-366.368f),
            ("complete",255,20,1009097,4841613) when (int?)m["choice"]==-1 => new(22.887f,-3.774f,211.170f),
            _ => null
        };
        return site is {} at && System.Numerics.Vector3.DistanceSquared(feet,at)<=36;
    }

    // The finale crosses two fields and two interiors. A matching NPC ID or
    // scene is not enough: the character must have reached that placement.
    private bool FinaleSite(int quest,string action,JsonObject m)
    {
        int I(string key)=>(int?)m[key]??0;
        if (CurrentTerritory?.Invoke() is not {} zone || m["seq"]==null || m["scene"]==null ||
            m["territory"]!=null && I("territory")!=zone || (bool?)m["cancelled"]==true ||
            (int?)m["result"] is not (null or 1) || m["won"]!=null || I("eobj")!=0 ||
            I("eventItem")!=0 || I("action")!=0 || I("cfcId")!=0) return false;

        int seq=I("seq"), scene=I("scene"), npc=I("npc"), instance=I("instance");
        if (action=="room-arrival")
            return quest==70058 && npc==0 && instance==0 && I("questBattleId")==0 &&
                (zone,seq,scene) is (1053,3,10) or (1053,5,19) or (212,7,30);
        if (action is "battle-check" or "battle-enter")
        {
            if (I("questBattleId")!=5061 || I("kind")!=11 || (int?)m["requestKind"] is not (null or 11) ||
                action=="battle-enter" && I("result")!=1) return false;
        }
        else if (I("questBattleId")!=0) return false;
        if (action=="complete" && (m["choice"]==null ||
            (quest is 66573 or 70058 ? I("choice")!=-1 : I("choice")<0))) return false;

        System.Numerics.Vector3? target=(quest,action,zone,seq,npc,instance,scene) switch
        {
            (66573,"accept",140,0,1006578,4265821,0 or 1) => new(-467.254f,22.997f,-475.189f),
            (66573,"complete",147,255,1006638,4268906,2) or
            (69408,"accept",147,0,1006638,4268906,0 or 1) => new(38.009f,4.054f,420.279f),
            (69408,"talk",147,1,1006647,4269927,2) => new(-28.244f,46.922f,-17.655f),
            (69408,"complete",147,255,1006646,4269938,25) or
            (69409,"accept",147,0,1006646,4269938,0 or 1) => new(-29.937f,46.965f,32.560f),
            (69409,"talk",147,1,1006657,4270118,2) or
            (69409,"complete",147,255,1006657,4270118,13) or
            (70058,"accept",147,0,1006657,4270118,0 or 1) => new(-294.790f,88,-225.148f),
            (70058,"talk",147,1,1006668,4270160,2) => new(-115.185f,47.372f,28.674f),
            (70058,"battle-check" or "battle-enter",1053,6,1039201,9164247,24) => new(-704,-185.661f,480),
            (70058,"complete",212,255,1006692,4259227,36) => new(39.292f,1.205f,.809f),
            (66711,"accept",212,0,1006693,4497337,0 or 1) => new(39.315f,1.215f,.823f),
            (66711,"talk",212,1,1007533,4497361,2) => new(-.809f,-3,-47.776f),
            (66711,"talk",212,1,1007534,4497356,3) => new(1.487f,-3,-48.704f),
            (66711,"talk",212,1,1007531,4497357,4) => new(.185f,-3,-52.710f),
            (66711,"talk",212,1,1007530,4309304,5) => new(1.297f,-3.006f,-52.243f),
            (66711,"talk",212,1,1007478,4330030,6) => new(-2.823f,-3,-56.225f),
            (66711,"complete",212,255,1007722,4497327,8) => new(2.515f,0,4.593f),
            _ => null
        };
        var feet=QuestFeet(zone) ?? (zone==1053 ? TownPosition?.Invoke() : null);
        return target is {} at && feet is {} observed && System.Numerics.Vector3.DistanceSquared(observed,at)<=36;
    }

    private bool MoraleEmoteSite(int npc)
    {
        if (CurrentTerritory?.Invoke()!=147 || FieldPosition?.Invoke() is not {} feet) return false;
        System.Numerics.Vector3? site=npc switch
        {
            1006648 => new(-76.103f,49.987f,-59.495f),
            1006649 => new(-34.521f,47f,32.743f),
            1006650 => new(-85.173f,48f,-34.404f),
            _ => null
        };
        return site is {} at && System.Numerics.Vector3.DistanceSquared(feet,at)<=36;
    }

    private bool ProtectsDawnGrant(IReadOnlyList<int> ids)
    {
        if (!ids.Any(QuestRules.IsDawnQuest)) return false;
        if (QuestRules.DawnRequested) return true;
        // A reload with the profile off must not turn the diagnostic grant into a bypass.
        var request=op("dawn-grant-check");
        var log=runs.GetCharacter(request.OwnerId,request.CharacterId).Career.ClientQuests;
        return log?.Active.Any(pair=>QuestRules.IsDawnQuest(pair.Key) && pair.Value.DawnRoute)==true;
    }

    // Dawn uses the actual slot returned by the actor lookup, not the NPC's
    // other placements. The 69410 encounter still goes through ChaseSite and
    // the existing range and field-death receipts.
    private bool DawnSite(int quest,string action,JsonObject m)
    {
        int I(string key)=>(int?)m[key]??0;
        if (!QuestRules.DawnEnabled || CurrentTerritory?.Invoke() is not {} zone ||
            m["seq"]==null || m["scene"]==null || m["instance"]==null ||
            I("result")!=1 || (bool?)m["cancelled"]==true || m["won"]!=null ||
            m["territory"]!=null && I("territory")!=zone || I("questBattleId")!=0 || I("cfcId")!=0 ||
            I("eobj")!=0 || I("action")!=0) return false;
        if (quest==69410) return action is "accept" or "talk" or "range" or "complete";
        if (action=="hand-over")
        {
            if (I("eventItem")!=2002997 || m["raw"] is not JsonArray {Count:1} raw || (int?)raw[0]!=1 ||
                m["items"] is not JsonArray {Count:1} items || items[0] is not JsonObject item ||
                (int?)item["eventItemId"]!=2002997 || (int?)item["count"]!=1 ||
                (int?)m["quantity"] is not (null or 1) || m["slot"]!=null || m["container"]!=null ||
                m["slots"]!=null || m["inventory"]!=null) return false;
        }
        else if (I("eventItem")!=0 || m["items"]!=null) return false;
        // The service validates the reward against this quest's item list.
        if (action=="complete" && (m["choice"]==null || I("choice")<0)) return false;

        System.Numerics.Vector3? site=(quest,action,zone,I("seq"),I("npc"),I("instance"),I("scene")) switch
        {
            (69411,"accept",137,0,1007739,4497684,0) => new(-34.511f,70.347f,2.777f),
            (69411,"complete",212,255,1006693,4497337,4) or
            (69412,"accept",212,0,1006693,4497337,0) or
            (69412,"talk",212,1,1006693,4497337,3) or
            (69413,"talk",212,2,1006693,4497337,4) => new(39.315f,1.215f,.823f),
            (69412,"hand-over",156,255,1006530,4264514,4) or
            (69412,"complete",156,255,1006530,4264514,5) or
            (69413,"accept",156,0,1006530,4264514,0) => new(21.927f,20.747f,-682.063f),
            (69413,"talk",140,1,1003785,3985698,2) => new(-489.803f,21.489f,-381.96f),
            (69413,"complete",132,255,1000168,1141151,6) or
            (66725,"accept",132,0,1000168,1141151,0) => new(-75.481f,-.501f,-5.07f),
            (66725,"talk",205,1,1003027,3877984,2) => new(4.899f,-1.929f,-.17f),
            (66725,"complete",133,255,1000692,1170796,8) => new(-258.808f,-5.773f,-27.237f),
            _ => null
        };
        var feet=QuestFeet(zone) ?? (zone==205 ? TownPosition?.Invoke() : null);
        return site is {} target && feet is {} observed && System.Numerics.Vector3.DistanceSquared(observed,target)<=36;
    }

    private bool KeepsakeSite(string action,JsonObject m)
    {
        if (CurrentTerritory?.Invoke() is not {} zone || QuestFeet(zone) is not {} feet ||
            (bool?)m["cancelled"]==true || m["seq"]==null || m["scene"]==null ||
            (int?)m["eobj"] is not (null or 0)) return false;
        int I(string key)=>(int?)m[key]??0;
        System.Numerics.Vector3? site=(zone,action,I("seq"),I("npc"),I("instance"),I("scene"),I("eventItem")) switch
        {
            (153,"accept",0,1000590,1146551,0,0)=>new(-165.911f,9.869f,-81.315f),
            (129,"talk",1,1003272,4069594,2,0)=>new(-262.928f,16.159f,51.408f),
            (129,"hand-over",2,1001208,2073887,3,2003007)=>new(-228.168f,15.976f,50.645f),
            (129,"talk",3,1007721,4489524,5,0)=>new(-191.341f,1f,212.976f),
            (138,"talk",4,1003393,4147201,6,0)=>new(305.481f,-36.342f,351.786f),
            (139,"hand-over",255,1006193,4250526,8,2003008) or
            (139,"complete",255,1006193,4250526,9,0)=>new(-334.035f,-.801f,148.943f),
            _=>null
        };
        if (!site.HasValue || !(System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36)) return false;
        if (action=="complete") return (int?)m["choice"] is >=0 and <=3;
        if (action!="hand-over") return true;
        return I("result")==1 && m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1 &&
            m["items"] is JsonArray {Count:1} items && items[0] is JsonObject item &&
            (int?)item["count"]==1 && (int?)item["eventItemId"]==I("eventItem");
    }

    private bool TavernSite(string action,JsonObject m)
    {
        if (CurrentTerritory?.Invoke()!=153 || FieldPosition?.Invoke() is not {} feet ||
            (bool?)m["cancelled"]==true || m["seq"]==null || m["scene"]==null ||
            (int?)m["eobj"] is not (null or 0)) return false;
        int I(string key)=>(int?)m[key]??0;
        System.Numerics.Vector3? site=(action,I("seq"),I("npc"),I("instance"),I("scene"),I("eventItem")) switch
        {
            ("accept",0,1000590,1146551,0,0)=>new(-165.911f,9.869f,-81.315f),
            ("interact",1,1002934,3767183,3,2003006) when I("result")==1=>new(-164.393f,8.399f,-63.589f),
            ("complete",255,1000590,1146551,5,0) when (int?)m["choice"]==-1=>new(-165.911f,9.869f,-81.315f),
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36;
    }

    private bool ExchangeSite(string action,JsonObject m)
    {
        if (CurrentTerritory?.Invoke() is not {} zone || FieldPosition?.Invoke() is not {} feet ||
            (bool?)m["cancelled"]==true || m["seq"]==null || m["scene"]==null ||
            (int?)m["eobj"] is not (null or 0) || (int?)m["eventItem"] is not (null or 0)) return false;
        int I(string k)=>(int?)m[k]??0;
        int seq=I("seq");
        System.Numerics.Vector3? point=(zone,action,seq,I("npc"),I("instance"),I("scene")) switch
        {
            (212,"accept",0,1005116,4170055,0) or (212,"hand-over",255,1005116,4170055,3) or
            (212,"complete",255,1005116,4170055,4)=>new(39.315f,1.215f,.823f),
            (141,"hand-over",1,1001425,2465082,1)=>new(115.156f,31.9f,-392.182f),
            _=>null
        };
        if (point is not {} site || !(System.Numerics.Vector3.DistanceSquared(feet,site)<=36)) return false;
        if (action=="complete") return (int?)m["choice"]==-1;
        if (action=="accept") return true;
        return (int?)m["result"] is null or 1 && m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1 &&
            m["items"] is JsonArray {Count:1} items && items[0] is JsonObject item &&
            (int?)item["count"]==1 && (int?)item["eventItemId"]==(seq==1?2000461:2000462);
    }

    internal bool SylphLetterTrial { get; init; }

    internal bool OnSylphArrival()
    {
        if (!SylphLetterTrial || !RunService.SylphLetterEnabled || CurrentTerritory?.Invoke()!=212) return false;
        return runs.SylphObjective(op("sylph-arrival"),"arrival").Accepted;
    }

    private bool SylphSite(int quest,string action,JsonObject m)
    {
        if (!SylphLetterTrial || !RunService.SylphLetterEnabled || CurrentTerritory?.Invoke() is not {} zone ||
            (bool?)m["cancelled"]==true || m["seq"]==null || m["scene"]==null ||
            (int?)m["eobj"] is not (null or 0)) return false;
        int I(string key)=>(int?)m[key]??0;
        if (action=="scene-finished") return quest==66282 && zone==212 && I("seq")==2 && I("scene")==3 &&
            I("npc")==0 && I("listener")==5020000 && I("instance")==96 && I("result")==1 && I("eventItem")==0;
        if (QuestFeet(zone) is not {} feet || (action=="complete" && (int?)m["choice"]!=-1)) return false;
        System.Numerics.Vector3? site=(zone,quest,action,I("seq"),I("npc"),I("instance"),I("scene"),I("eventItem")) switch
        {
            (152,66280,"accept",0,1000580,1146516,0,0)=>ContactReceiver,
            (132,66280,"hand-over",255,1000168,1141151,7,2000596) or
            (132,66280,"complete",255,1000168,1141151,8,0) or
            (132,66282,"accept",0,1000168,1141151,0,0)=>new(-75.481f,-.501f,-5.07f),
            (140,66282,"talk",1,1003785,3985698,2,0)=>new(-489.803f,21.489f,-381.96f),
            (212,66282,"complete",255,1006688,4259223,4,0)=>new(39.315f,1.215f,.823f),
            _=>null
        };
        if (!site.HasValue || !(System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36)) return false;
        if (action!="hand-over") return true;
        return I("result")==1 && m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1 &&
            m["items"] is JsonArray {Count:1} items && items[0] is JsonObject item &&
            (int?)item["count"]==1 && (int?)item["eventItemId"]==2000596;
    }

    internal bool ManorTrial { get; init; }
    internal Func<bool>? ManorOutsideDuty { get; init; }
    private string? manorClearedAtLogin;

    // Called only after character selection. A normal quest sync, teleport or
    // area change cannot stand in for a login after an interrupted duty exit.
    internal void OnManorLogin(QuestProgress? saved)
    {
        manorClearedAtLogin = ManorTrial && ManorOutsideDuty?.Invoke()==true &&
            saved is {Seq:3,ManorCleared:true,ManorReturned:false,Station.History.Length:0} ? saved.ManorRun : null;
    }

    private bool MissionSite(string action, JsonObject m)
    {
        if (CurrentTerritory?.Invoke() is not {} zone || (bool?)m["cancelled"]==true ||
            (int?)m["result"]!=1 || m["seq"] is null || m["scene"] is null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (I("eobj")!=0 || I("eventItem")!=0 ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==69415 && e.Seq==seq)))
            return false;
        System.Numerics.Vector3? target=(action,zone,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",351,0,1007724,4498513,0)=>new(1.043f,-2,-45.766f),
            ("talk",140,1,1008595,4620020,2)=>new(79.611f,46.311f,-251.668f),
            ("talk",140,2,1002058,3629823,4)=>new(59.617f,45.145f,-215.9f),
            ("complete",140,255,1008597,4620221,7) when (int?)m["choice"] is >=0 and <4=>new(57.693f,44.999f,-220.918f),
            _=>null
        };
        var feet=zone==351 ? TownPosition?.Invoke() ?? FieldPosition?.Invoke() : FieldPosition?.Invoke();
        return target is {} site && feet is {} player && System.Numerics.Vector3.DistanceSquared(player,site)<=36;
    }

    internal bool InquiryTrial { get; init; }
    private System.Numerics.Vector3? InquiryFeet(int zone) =>
        zone is 130 or 131 ? TownPosition?.Invoke() ?? FieldPosition?.Invoke() : FieldPosition?.Invoke();

    private bool InquirySite(string action,JsonObject m)
    {
        if (!InquiryTrial || !RunService.InquiryEnabled || !runs.RangeAttached ||
            CurrentTerritory?.Invoke() is not {} zone || InquiryFeet(zone) is not {} feet ||
            (bool?)m["cancelled"]==true || (int?)m["result"]!=1 || m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (I("eobj")!=0 || (action!="hand-over" && I("eventItem")!=0) ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==66883 && e.Seq==seq)))
            return false;
        if (action=="range")
            return zone==131 && seq==2 && I("npc")==0 && I("scene")==4 && I("listener")==5000000 &&
                I("instance")==4663959 && I("levelRow")==4663959;
        if (action=="hand-over" && !(m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1 &&
            m["items"] is JsonArray {Count:1} items && (int?)items[0]?["eventItemId"]==I("eventItem") &&
            (int?)items[0]?["count"]==1)) return false;
        System.Numerics.Vector3? site=(action,zone,seq,I("npc"),I("instance"),I("scene"),I("eventItem")) switch
        {
            ("accept",140,0,1008597,4620221,0,0)=>new(57.6933f,44.9988f,-220.9181f),
            ("talk",140,1,1008600,4620866,2,0)=>new(-516.3212f,14.9335f,-370.4501f),
            ("talk",130,3,1008604,4620867,9,0)=>new(34.8034f,7.2f,-93.9127f),
            ("talk",130,4 or 8,1008608,4620898,13 or 31,0) when I("scene")== (seq==4 ? 13 : 31)=>new(33.2005f,7.187f,-95.3814f),
            ("talk",130,5 or 7,1001353,3146810,16 or 27,0) when I("scene")== (seq==5 ? 16 : 27)=>new(21.0726f,7.45f,-78.7823f),
            ("hand-over",131,6,1001966,3642870,20,2001202)=>new(126.7566f,3.9826f,-83.8484f),
            ("hand-over",131,6,1001968,3642872,22,2001203)=>new(136.0951f,3.9825f,-67.8569f),
            ("complete",131,255,1008616,4620632,37,0) when (int?)m["choice"] is >=0 and <4=>new(-18.2538f,36.0099f,57.9666f),
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36;
    }

    private bool UndergroundSite(string action, JsonObject m)
    {
        if (CurrentTerritory?.Invoke()!=129 || QuestFeet(129) is not {} feet ||
            (bool?)m["cancelled"]==true || (int?)m["result"]!=1) return false;
        System.Numerics.Vector3? site=(action,(int?)m["seq"],(int?)m["npc"],(int?)m["instance"],(int?)m["scene"]) switch
        {
            ("accept",0,1001029,4054953,0)=>new(9.193f,20.981f,-15.184f),
            ("hand-over",255,1008694,4629228,2) when (int?)m["eventItem"]==2001216 &&
                m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1 &&
                m["items"] is JsonArray {Count:1} items && items[0] is JsonObject item &&
                (int?)item["eventItemId"]==2001216 && (int?)item["count"]==1 => new(-117.259f,10,154.761f),
            ("complete",255,1008694,4629228,3) when (int?)m["choice"]==-1=>new(-117.259f,10,154.761f),
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=36;
    }

    internal bool GatesTrial { get; init; }
    internal Func<IEnumerable<string>>? GatesCorpses { get; init; }

    private bool GatesSite(string action,JsonObject m)
    {
        if (!GatesTrial || !RunService.GatesEnabled || !EventEnemiesOn || CurrentTerritory?.Invoke()!=138 ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true ||
            (int?)m["result"]!=1 || m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (I("eobj")!=0 || I("eventItem")!=0 ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==66895 && e.Seq==seq)))
            return false;
        if (action=="range")
        {
            if (I("listener")!=5000000 || I("npc")!=0 || I("instance")!=I("levelRow")) return false;
            bool Inside(double x,double y,double z,double r,double h)=>
                Math.Abs(feet.Y-y)<=h && Math.Pow(feet.X-x,2)+Math.Pow(feet.Z-z,2)<=r*r;
            return (seq,I("instance"),I("scene")) switch
            {
                (1,4628666,2)=>Inside(-235.4944,-41.72275,-234.4338,5.744725,2.104279),
                (1,4628667,5)=>Inside(-204.7227,-42,-248.4993,5.517593,1.998371),
                (2,4628668,15)=>Inside(-241.6027,-42,-305.3816,5.287415,1.957764),
                (2,4628669,20)=>Inside(-193.8726,-41.34049,-319.8939,5.910845,2.25534),
                (3,4628672,32)=>Inside(-296.6938,-41.71511,-329.5369,5.52229,1.972016),
                _=>false
            };
        }
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",0,1006614,4266613,0)=>new(65.9025f,-3.1251f,61.447f),
            ("talk",4,1008706,4628697,43)=>new(-404.8342f,-32.8102f,-297.2248f),
            ("complete",255,1008803,4629167,50) when (int?)m["choice"] is >=0 and <3=>new(-418.9051f,-35.7214f,-400.4998f),
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=36;
    }

    internal bool ScoutsTrial { get; init; }
    internal Func<IEnumerable<string>>? ScoutsCorpses { get; init; }

    private bool ScoutsSite(string action,JsonObject m)
    {
        if (!ScoutsTrial || !RunService.ScoutsEnabled || !EventEnemiesOn || CurrentTerritory?.Invoke()!=138 ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true ||
            (int?)m["result"]!=1 || m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (I("eobj")!=0 ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==66894 && e.Seq==seq)))
            return false;
        if (action=="range")
            return seq==2 && I("scene")==5 && I("listener")==5000000 && I("npc")==0 && I("eventItem")==0 &&
                I("levelRow")==4628585 && I("instance")==4628585 &&
                Math.Abs(feet.Y+41.90187)<=1.784049 && Math.Pow(feet.X+450.8527,2)+Math.Pow(feet.Z+238.7669,2)<=3.684802*3.684802;
        if (action=="hand-over" && !(m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1 &&
            m["items"] is JsonArray {Count:1} items && (int?)items[0]?["eventItemId"]==2001215 &&
            (int?)items[0]?["count"]==2)) return false;
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("instance"),I("scene"),I("eventItem")) switch
        {
            ("accept",0,1006614,4266613,0,0)=>new(65.9025f,-3.1251f,61.447f),
            ("interact",1,1008683,4628572,3,2001214)=>new(-208.4368f,-38.9905f,-113.2972f),
            ("talk",3,1008684,4628578,-1,0)=>new(-451.7528f,-41.9822f,-237.7178f),
            ("talk",3,1008685,4628579,-1,0)=>new(-450.3203f,-41.8309f,-240.1302f),
            ("hand-over",255,1006614,4266613,16,2001215)=>new(65.9025f,-3.1251f,61.447f),
            ("complete",255,1006614,4266613,17,0) when (int?)m["choice"] is >=0 and <4=>new(65.9025f,-3.1251f,61.447f),
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=36;
    }

    internal bool StrikeTrial { get; init; }
    internal Func<IEnumerable<string>>? StrikeCorpses { get; init; }

    private bool StrikeSite(string action,JsonObject m)
    {
        if (!StrikeTrial || !RunService.StrikeEnabled || !EventEnemiesOn || CurrentTerritory?.Invoke()!=155 ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true || (int?)m["result"]!=1 ||
            m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (I("action")!=0 || I("emote")!=0 || (action!="hand-over" && I("eventItem")!=0) ||
            (action!="interact" && (I("eventAction")!=0 || I("eobj")!=0)) ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==65610 && e.Seq==seq)))
            return false;
        if (action=="range")
            return seq==1 && I("listener")==5000000 && I("npc")==0 && I("instance")==5099943 &&
                I("levelRow")==5099943 && I("scene")==2 && Math.Abs(feet.Y-230.8272)<=5 &&
                Math.Pow(feet.X+382.3148,2)+Math.Pow(feet.Z-306.4164,2)<=25;
        System.Numerics.Vector3 issuer=new(-432.944f,233.448f,-199.634f);
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",0,1006444,4261568,0)=>issuer,
            ("interact",2,0,5391928,19) when I("eobj")==2005002 && I("eventAction")==1=>new(-381.763f,230.8259f,303.58f),
            ("hand-over",255,1006444,4261568,21) when I("eventItem")==2001470 &&
                m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1 && m["items"] is JsonArray {Count:1} items &&
                (int?)items[0]?["eventItemId"]==2001470 && (int?)items[0]?["count"]==1=>issuer,
            ("complete",255,1006444,4261568,22) when (int?)m["choice"]==-1=>issuer,
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=36;
    }

    private static int FlowerItem(JsonObject m)
    {
        int expected=((int?)m["seq"],(int?)m["npc"]) switch
        {
            (2,1001304)=>2001546,
            (3,1010929)=>2001547,
            _=>0
        };
        if (expected==0 || (bool?)m["cancelled"]==true || (m.ContainsKey("result") && (int?)m["result"]!=1) ||
            m["raw"] is not JsonArray {Count:1} raw || (int?)raw[0]!=1 ||
            m["items"] is not JsonArray {Count:1} items || items[0] is not JsonObject item ||
            (int?)item["eventItemId"]!=expected || (item.ContainsKey("count") && (int?)item["count"]!=1) ||
            (m.ContainsKey("count") && (int?)m["count"]!=1) || (m.ContainsKey("eventItem") && (int?)m["eventItem"]!=expected) ||
            ((int?)m["eobj"]??0)!=0 || ((int?)m["action"]??0)!=0 || ((int?)m["emote"]??0)!=0 ||
            ((int?)m["eventAction"]??0)!=0) return 0;
        return expected;
    }
    internal bool ForkTrial { get; init; }
    internal Func<IEnumerable<string>>? ForkCorpses { get; init; }

    private bool ForkSite(int q,string action,JsonObject m)
    {
        if (!ForkTrial || !QuestRules.ForkEnabled(q) || (q is 65958 or 65959 && !EventEnemiesOn) ||
            CurrentTerritory?.Invoke() is not {} zone ||
            (zone is 129 or 351 ? TownPosition?.Invoke() : FieldPosition?.Invoke()) is not {} feet ||
            (bool?)m["cancelled"]==true || (int?)m["result"]!=1 || m["seq"]==null || m["scene"]==null ||
            m["items"]!=null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq"), npc=I("npc"), row=I("instance"), scene=I("scene");
        if (I("action")!=0 || I("emote")!=0 || I("eventItem")!=0 ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==q && e.Seq==seq)))
            return false;
        bool empty=m["raw"] is null or JsonArray {Count:0};
        if (action=="interact")
        {
            if (npc!=0 || !empty || I("eventAction")!=(q==65957?41:56)) return false;
            // Candidate scene transitions. Warning scenes never authorize a spawn or a defeat.
            int previous=(int?)m["previousScene"]??-1;
            (System.Numerics.Vector3 Centre,float Radius)? marker=(q,seq,zone,I("eobj"),row,previous,scene) switch
            {
                (65957,3,134,2005073,5583562,5,6)=>(new(-1.0158f,29.5842f,172.9643f),1f),
                (65958,3,137,2005064,5584487,-1,-1)=>(new(603.0166f,8.9875f,577.6779f),.992f),
                (65959,4,153,2005065,5607524,-1,-1)=>(new(-225.2611f,13.1565f,56.9193f),.992f),
                (65959,7,153,2005066,5607529,-1,-1)=>(new(109.6946f,24.1667f,174.7848f),1f),
                (65959,10,153,2005067,5607536,-1,-1)=>(new(-338.4287f,-.0673f,453.4875f),1f),
                (65960,2,153,2005068,5607547,3,4)=>(new(604.6053f,24.0559f,105.1297f),1f),
                _=>null
            };
            return marker is {} spot && System.Numerics.Vector3.DistanceSquared(feet,spot.Centre)<=spot.Radius*spot.Radius;
        }
        if (I("eventAction")!=0 || I("eobj")!=0) return false;
        if (seq==0)
        {
            if (action!="accept" || (int?)m["previousScene"]!=0 || m["raw"] is not JsonArray {Count:1} offer ||
                (int?)offer[0]!=1) return false;
        }
        else if (seq==255)
        {
            if (action!="complete" || (int?)m["choice"] is not int choice ||
                (q==65960 ? choice is <0 or >2 : choice!=-1) ||
                m["raw"] is not JsonArray {Count:2} claim || (int?)claim[0]!=1 ||
                (int?)claim[1]!=Math.Max(choice,0)) return false;
        }
        else if (action!="talk" || !empty) return false;
        System.Numerics.Vector3? site=(q,seq,zone,npc,row,scene) switch
        {
            (65957 or 65959,0,351,1010897,5579058,1) or (65958,255,351,1010897,5579058,11) or
                (65960,255,351,1010897,5579058,6)=>new(.97f,-1.996f,-45.6f),
            (65957,1,129,1010980,5583441,2)=>new(-341.646f,-2.374f,10.709f),
            (65957,2,129,1000909,2470123,4) or (65957,255,129,1000909,2470123,10)=>new(-326.361f,12.894f,10.001f),
            (65957,4,134,1010981,5584030,8)=>new(124.748f,45.749f,135.769f),
            (65958,0,129,1011020,5583524,1)=>new(-329.061f,12.9f,12.043f),
            (65958,1,137,1010982,5584440,3)=>new(570.184f,20.672f,490.637f),
            (65958,2,137,1010983,5584457,4) or (65958,4,137,1010983,5584457,10)=>new(594.781f,8.987f,601.77f),
            (65959,1,351,1011615,5607560,2)=>new(-1.328f,0,-2.67f),
            (65959,2,153,1010984,5607522,4) or (65959,255,153,1010984,5607522,42) or
                (65960,0,153,1010984,5607522,1)=>new(-207.429f,20.869f,360.091f),
            (65959,3,153,1010985,5607523,5) or (65959,5,153,1010985,5607523,15)=>new(-223.684f,12.288f,48.017f),
            (65959,6,153,1010986,5607528,16) or (65959,8,153,1010986,5607528,26)=>new(122.954f,24.535f,169.744f),
            (65959,9,153,1010987,5607535,27) or (65959,11,153,1010987,5607535,41)=>new(-355.221f,.667f,459.374f),
            (65960,1,153,1010988,5607545,2)=>new(618.402f,22.507f,105.638f),
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=36;
    }

    // Offline only. Scene order and the two travel handoffs remain unverified in the client.
    internal bool HwGatewayTrial { get; init; }

    // Only a trusted arrival callback can supply the journey key. Never route this via Handle.
    internal bool HwGatewayArrival(int id,string token) =>
        HwGatewayTrial && id is 67116 or 67119 && QuestRules.HwGatewayEnabled(id) &&
        CurrentTerritory?.Invoke() is {} zone && zone==(id==67116 ? 418 : 397) &&
        !string.IsNullOrEmpty(token) && runs.HwArrive(op("hw-arrive"),id,token,zone).Accepted;

    private QuestOutcome HwGatewayOp(int q,string action,JsonObject m)
    {
        QuestOutcome Reject()=>new(action,q,false,"invalid-hw-gateway-site",null,false,false,null,[]);
        int I(string key)=>(int?)m[key]??0;
        if (!HwGatewayTrial || !QuestRules.HwGatewayEnabled(q) || CurrentTerritory?.Invoke() is not {} zone ||
            (zone is 155 or 397 ? FieldPosition?.Invoke() : TownPosition?.Invoke()) is not {} feet ||
            (bool?)m["cancelled"]==true || I("result")!=1 || m["seq"]==null || m["scene"]==null ||
            I("action")!=0 || I("emote")!=0 || I("eobj")!=0 || I("eventAction")!=0 ||
            I("eventItem")!=0 || m["items"]!=null || m["token"]!=null) return Reject();
        int seq=I("seq"),npc=I("npc"),row=I("instance"),scene=I("scene"),choice=I("choice");
        if (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==q && e.Seq==seq))
            return Reject();
        if (action=="accept")
        {
            if ((int?)m["previousScene"]!=(q==67117 ? 1 : 0) ||
                m["raw"] is not JsonArray {Count:1} offer || (int?)offer[0]!=1) return Reject();
        }
        else if (action=="complete")
        {
            if (m["choice"]==null || (q==67116 && (int?)m["previousScene"]!=15) ||
                !(q switch {67117=>choice is >=0 and <5,67118=>choice is >=0 and <4,_=>choice==-1}) ||
                m["raw"] is not JsonArray {Count:2} reward || (int?)reward[0]!=1 ||
                (int?)reward[1]!=Math.Max(choice,0)) return Reject();
        }
        else if (m["raw"] is not (null or JsonArray {Count:0})) return Reject();
        System.Numerics.Vector3? site=(q,action,zone,seq,npc,row,scene) switch
        {
            (67116,"accept",395,0,1010925,5579171,1)=>new(-1.408f,0.015f,-0.052f),
            (67116,"talk",395,1,1012308,5851848,2)=>new(-3.099f,0,2.832f),
            (67116,"talk",155,2,1012309,5851901,5)=>new(-163.878f,304.154f,-333.052f),
            (67116,"scene-finished",155,3,1012309,5851901,8) when I("listenerRow")==6=>new(-163.878f,304.154f,-333.052f),
            (67116,"talk",418,4,1012310,5851858,12)=>new(-10.266f,1.279f,83.425f),
            (67116,"complete",419,255,1012313,5851870,16)=>new(15.617f,16.007f,-6.487f),
            (67117,"accept",433,0,1013036,5852953,2)=>new(-0.212f,0,7.355f),
            (67117,"talk",419,1,1012316,5853005,7)=>new(12.156f,16.01f,-6.99f),
            (67117,"talk",419,2,1012317,5853030,13)=>new(-4.349f,27.754f,-148.272f),
            (67117,"talk",419,3,1012180,5840614,19)=>new(-174.169f,-12.556f,-21.556f),
            (67117,"complete",418,255,1012323,5853039,26)=>new(-50.19f,8.059f,15.481f),
            (67118,"accept",418,0,1012323,5853039,1)=>new(-50.19f,8.059f,15.481f),
            (67118,"talk",418,1,1011192,5581899,7)=>new(88.396f,15.091f,31.296f),
            (67118,"talk",433,2,1013033,5852947,14)=>new(0.004f,0.022f,3.727f),
            (67118,"complete",433,255,1013036,5852953,19)=>new(-0.212f,0,7.355f),
            (67119,"accept",433,0,1012328,5853072,1)=>new(1.755f,0.003f,-9.747f),
            (67119,"talk",418,1,1012331,5857233,2)=>new(-163.428f,2.171f,-5.488f),
            (67119,"scene-finished",418,2,1012331,5857233,4) when I("listenerRow")==2=>new(-163.428f,2.171f,-5.488f),
            (67119,"talk",397,3,1012333,5856573,7)=>new(481.431f,225.002f,793.149f),
            (67119,"complete",397,255,1011231,5787359,8)=>new(503.105f,217.945f,790.249f),
            _=>null
        };
        if (site is not {} pos || !(System.Numerics.Vector3.DistanceSquared(feet,pos)<=1)) return Reject();
        return action switch
        {
            "accept"=>runs.QuestAccept(op("quest-accept"),q,npc),
            "talk" when (q,seq) is (67116,2) or (67119,1)=>runs.HwDepart(op("hw-depart"),q,npc,row,zone),
            "talk"=>runs.QuestTalk(op("quest-talk"),q,npc),
            "scene-finished" when runs.HwJourney(op("hw-journey"),q) is {} token=>
                runs.HwDispatch(op("hw-dispatch"),q,token,zone,q==67116 ? 418 : 397,I("listenerRow")),
            "complete"=>runs.QuestComplete(op("quest-complete"),q,npc,choice),
            _=>Reject()
        };
    }

    internal bool BanquetTrial { get; init; }

    private bool BanquetSite(int q,string action,JsonObject m)
    {
        if (!BanquetTrial || !QuestRules.BanquetEnabled(q) || CurrentTerritory?.Invoke() is not {} zone ||
            (zone is 130 or 131 ? TownPosition?.Invoke() : FieldPosition?.Invoke()) is not {} feet ||
            (bool?)m["cancelled"]==true || (int?)m["result"]!=1 || m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq"),npc=I("npc"),row=I("instance"),scene=I("scene");
        if (I("action")!=0 || I("emote")!=0 || (action!="hand-over" && (m["items"]!=null || I("eventItem")!=0)) ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==q && e.Seq==seq)))
            return false;
        bool empty=m["raw"] is null or JsonArray {Count:0};
        if (action=="interact")
        {
            // Both waits have the same coordinates. Bind the stage to the distinct object and placement.
            if (q!=65962 || zone!=141 || npc!=0 || !empty) return false;
            System.Numerics.Vector3? point=(seq,I("eobj"),row,I("eventAction"),scene) switch
            {
                (2,2005069,5608173,12,8) or (3,2005070,5608174,13,12)=>new(-289.149f,22.817f,-56.655f),
                (4,2005072,5572886,20,16)=>new(-289.697f,22.835f,-56.298f),
                _=>null
            };
            return point is {} pos && System.Numerics.Vector3.DistanceSquared(feet,pos)<=1;
        }
        if (I("eobj")!=0 || I("eventAction")!=0) return false;
        bool offer=(int?)m["previousScene"]==0 && m["raw"] is JsonArray {Count:1} accept && (int?)accept[0]==1;
        bool reward=(int?)m["choice"]==-1 && m["raw"] is JsonArray {Count:2} values &&
            (int?)values[0]==1 && (int?)values[1]==0;
        System.Numerics.Vector3? site=(q,action,zone,seq,npc,row,scene) switch
        {
            (65962,"accept",131,0,1010992,5608162,1) when offer=>new(-6.136f,30f,19.162f),
            (65962,"talk",130,1,1001353,3146810,6) when empty=>new(21.073f,7.45f,-78.782f),
            (65962,"hand-over",130,255,1001353,3146810,19) when I("eventItem")==2001545 &&
                m["raw"] is JsonArray {Count:1} trade && (int?)trade[0]==1 &&
                m["items"] is JsonArray {Count:1} items && items[0] is JsonObject item &&
                (int?)item["eventItemId"]==2001545 && (int?)item["count"]==1 &&
                (!m.ContainsKey("count") || (int?)m["count"]==1)=>new(21.073f,7.45f,-78.782f),
            (65962,"complete",130,255,1001353,3146810,20) when reward && I("previousScene")==19=>new(21.073f,7.45f,-78.782f),
            (65963,"accept",130,0,1001353,3146810,2) when I("previousScene")==1 && m["raw"] is JsonArray {Count:1} consent && (int?)consent[0]==1=>new(21.073f,7.45f,-78.782f),
            (65963,"talk",131,1,1010997,5608170,4) when empty && I("previousScene")==3 && (bool?)m["confirmed"]==true=>new(-22.334f,38.01f,83.423f),
            (65963,"talk",141,2,1010998,5608517,8) when empty && I("previousScene")==7=>new(78.421f,-.636f,-166.331f),
            (65963,"complete",155,255,1006384,4261335,10) when reward=>new(263.6f,303.1f,-199.969f),
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=36;
    }

    internal bool Search65956Trial { get; init; }

    private bool Search65956Site(string action,JsonObject m)
    {
        if (!Search65956Trial || !QuestRules.Search65956Enabled || CurrentTerritory?.Invoke() is not {} zone ||
            (zone==156 ? FieldPosition?.Invoke() : TownPosition?.Invoke()) is not {} feet ||
            (bool?)m["cancelled"]==true || (int?)m["result"]!=1 || m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (I("action")!=0 || I("emote")!=0 || I("eventItem")!=0 || I("eventAction")!=(action=="interact"?41:0) || m["items"]!=null ||
            (action!="interact" && I("eobj")!=0) ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==65956 && e.Seq==seq)))
            return false;
        System.Numerics.Vector3? site=(action,zone,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",351,0,1010897,5579058,1) when (int?)m["previousScene"]==0 &&
                m["raw"] is JsonArray {Count:1} offer && (int?)offer[0]==1=>new(.97f,-1.996f,-45.6f),
            ("interact",351,1,0,5607483,3) when I("eobj")==2005060 &&
                m["raw"] is null or JsonArray {Count:0}=>new(-4.1204f,.018f,-9.618f),
            ("talk",351,2,1011612,5607515,5) when m["raw"] is null or JsonArray {Count:0}=>new(7.736f,-.015f,-8.408f),
            ("talk",156,3,1010979,5607484,6) when m["raw"] is null or JsonArray {Count:0}=>new(27.0432f,32.4125f,-697.3525f),
            ("complete",351,255,1008969,4725177,7) when (int?)m["choice"]==-1 &&
                m["raw"] is JsonArray {Count:2} reward && (int?)reward[0]==1 && (int?)reward[1]==0
                =>new(.992f,-1.996f,-45.701f),
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=(seq==1 ? 1f : 36f);
    }

    internal bool OathTrial { get; init; }

    private bool OathSite(string action,JsonObject m)
    {
        if (!OathTrial || !QuestRules.OathEnabled || CurrentTerritory?.Invoke() is not {} zone ||
            (zone==156 ? FieldPosition?.Invoke() : TownPosition?.Invoke()) is not {} feet ||
            (bool?)m["cancelled"]==true || (int?)m["result"]!=1 || m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (I("action")!=0 || I("emote")!=0 || I("eventItem")!=0 || I("eventAction")!=0 || m["items"]!=null ||
            (action!="interact" && I("eobj")!=0) ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==65965 && e.Seq==seq)))
            return false;
        System.Numerics.Vector3? site=(action,zone,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",351,0,1011000,5580856,1) when (int?)m["previousScene"]==0 &&
                m["raw"] is JsonArray {Count:1} offer && (int?)offer[0]==1=>new(-.046f,-1.999f,-42.252f),
            ("interact",156,1,0,5580959,7) when I("previousScene")==6 && I("eobj")==2005045 &&
                m["raw"] is null or JsonArray {Count:0}=>new(-146.4104f,43.656f,-188.6168f),
            ("complete",351,255,1010897,5579058,13) when (int?)m["choice"]==-1 &&
                m["raw"] is JsonArray {Count:2} reward && (int?)reward[0]==1 && (int?)reward[1]==0
                =>new(.97f,-1.996f,-45.6f),
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=(seq==1 ? .992f*.992f : 36f);
    }

    internal bool CrateTrial { get; init; }

    private bool CrateSite(string action,JsonObject m)
    {
        if (!CrateTrial || !QuestRules.CrateEnabled || CurrentTerritory?.Invoke() is not {} zone ||
            (zone==145 ? FieldPosition?.Invoke() : TownPosition?.Invoke()) is not {} feet ||
            (bool?)m["cancelled"]==true || (int?)m["result"]!=1 || m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (I("action")!=0 || I("emote")!=0 || (action!="hand-over" && (I("eventItem")!=0 || m["items"]!=null)) ||
            (action!="interact" && (I("eventAction")!=0 || I("eobj")!=0)) ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==65901 && e.Seq==seq)))
            return false;
        bool empty=m["raw"] is null or JsonArray {Count:0};
        bool confirmed=m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1;
        System.Numerics.Vector3? site=(action,zone,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",145,0,1010849,5580513,1) when (int?)m["previousScene"]==0 && confirmed
                =>new(192.4271f,-27.4823f,199.3513f),
            ("interact",145,1,0,5581649,5) when empty && I("eobj")==2005113 && I("eventAction")==2
                =>new(192.9044f,-26.6516f,203.6162f),
            ("hand-over",131,2,1010850,5578497,10) when confirmed && I("previousScene")==9 && I("eventItem")==2001498 &&
                m["items"] is JsonArray {Count:1} items && (int?)items[0]?["eventItemId"]==2001498 && (int?)items[0]?["count"]==1
                =>new(53.33f,9.995f,-10.208f),
            ("talk",131,3,1010853,5578355,15) when empty=>new(137.255f,4,-20.554f),
            ("complete",351,255,1010891,5579029,16) when (int?)m["choice"]==-1 &&
                m["raw"] is JsonArray {Count:2} reward && (int?)reward[0]==1 && (int?)reward[1]==0
                =>new(-3.666f,.015f,-7.018f),
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=36;
    }

    internal bool CrossroadsTrial { get; init; }
    internal Func<IEnumerable<string>>? CrossroadsCorpses { get; init; }

    private bool CrossroadsSite(string action,JsonObject m)
    {
        if (!CrossroadsTrial || !RunService.CrossroadsEnabled || !EventEnemiesOn || CurrentTerritory?.Invoke() is not {} zone ||
            (zone==131 ? TownPosition?.Invoke() : FieldPosition?.Invoke()) is not {} feet ||
            (bool?)m["cancelled"]==true || (int?)m["result"]!=1 || m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (I("action")!=0 || I("emote")!=0 || I("eventItem")!=0 || I("eventAction")!=0 || I("eobj")!=0 || m["items"]!=null ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==65954 && e.Seq==seq)))
            return false;
        bool empty=m["raw"] is null or JsonArray {Count:0};
        if (action=="range")
        {
            // QST_GaiUse606 EVENTRANGE0/1 cylinders from range-triggers.json.
            if (zone!=155 || !empty || I("listener")!=5000000 || I("npc")!=0 ||
                I("instance")!=I("levelRow") || I("scene")!=-1) return false;
            return (seq,I("instance")) switch
            {
                (4,5607357)=>Math.Abs(feet.Y-206.3655)<=6 &&
                    Math.Pow(feet.X+496.698,2)+Math.Pow(feet.Z+363.6956,2)<=36,
                (5,5607356)=>Math.Abs(feet.Y-374.197)<=6 &&
                    Math.Pow(feet.X-126.1464,2)+Math.Pow(feet.Z+652.6741,2)<=36,
                _=>false
            };
        }
        System.Numerics.Vector3? site=(action,zone,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",156,0,1010961,5607157,1) when (int?)m["previousScene"]==0 &&
                m["raw"] is JsonArray {Count:1} offer && (int?)offer[0]==1=>new(33.28f,20.493f,-655.177f),
            ("talk",131,1,1009057,4852225,2) or ("talk",131,2,1009057,4852225,6) when empty=>new(-25.488f,38.01f,83.374f),
            ("talk",155,3,1006454,4262396,8) when empty=>new(-168.823f,304.154f,-328.642f),
            ("complete",155,255,1006454,4262396,52) when (int?)m["choice"]==-1 &&
                m["raw"] is JsonArray {Count:2} reward && (int?)reward[0]==1 && (int?)reward[1]==0
                =>new(-168.823f,304.154f,-328.642f),
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=36;
    }

    internal bool InterceptTrial { get; init; }
    internal Func<IEnumerable<string>>? InterceptCorpses { get; init; }

    private bool InterceptSite(string action,JsonObject m)
    {
        if (!InterceptTrial || !RunService.InterceptEnabled || !EventEnemiesOn || CurrentTerritory?.Invoke()!=147 ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true || (int?)m["result"]!=1 ||
            m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (I("action")!=0 || I("emote")!=0 || I("eventItem")!=0 || I("eventAction")!=0 || I("eobj")!=0 ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==65904 && e.Seq==seq)))
            return false;
        bool empty=m["raw"] is null or JsonArray {Count:0};
        if (action=="range")
        {
            // QST_GaiUse506 EVENTRANGE0/1 cylinders. Scenes 21 and 27 only show warnings.
            if (!empty || I("listener")!=5000000 || I("npc")!=0 || I("instance")!=I("levelRow") || I("scene")!=-1)
                return false;
            return (seq,I("instance")) switch
            {
                (3,5584274)=>Math.Abs(feet.Y-61.71238)<=2.882741 &&
                    Math.Pow(feet.X+257.4197,2)+Math.Pow(feet.Z+65.80796,2)<=6.055543*6.055543,
                (4,5584276)=>Math.Abs(feet.Y-84.26826)<=3.470031 &&
                    Math.Pow(feet.X+265.6623,2)+Math.Pow(feet.Z+178.4906,2)<=6.141703*6.141703,
                _=>false
            };
        }
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",0,1006646,4269938,1) when (int?)m["previousScene"]==0 &&
                m["raw"] is JsonArray {Count:1} offer && (int?)offer[0]==1=>new(-29.937f,46.965f,32.56f),
            ("talk",1,1010924,5580234,9) when empty=>new(-72.124f,47,-8.849f),
            ("talk",2,1010867,5579277,17) when empty=>new(-133.928f,59.647f,-94.225f),
            ("talk",5,1010876,5580254,33) when empty=>new(-110.363f,64.86f,-127.259f),
            ("complete",255,1006646,4269938,37) when (int?)m["choice"]==-1 &&
                m["raw"] is JsonArray {Count:2} reward && (int?)reward[0]==1 && (int?)reward[1]==0
                =>new(-29.937f,46.965f,32.56f),
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=36;
    }

    internal bool MarketTrial { get; init; }
    internal Func<IEnumerable<string>>? MarketCorpses { get; init; }

    private bool MarketSite(string action,JsonObject m)
    {
        if (!MarketTrial || !RunService.MarketEnabled || !EventEnemiesOn || CurrentTerritory?.Invoke()!=145 ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true || (int?)m["result"]!=1 ||
            m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (I("action")!=0 || I("emote")!=0 || I("eventItem")!=0 ||
            (action!="interact" && (I("eventAction")!=0 || I("eobj")!=0)) ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==65900 && e.Seq==seq)))
            return false;
        bool empty=m["raw"] is null or JsonArray {Count:0};
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",0,1010845,5572612,1) when (int?)m["previousScene"]==0 &&
                m["raw"] is JsonArray {Count:1} offer && (int?)offer[0]==1=>new(-17.218f,-10.0151f,-18.4819f),
            ("talk",1,1010846,5580511,3) when empty=>new(349.11f,23.12f,103.83f),
            ("talk",2,1010847,5580512,4) when empty=>new(333.6079f,-11.1239f,141.5884f),
            ("interact",3,0,5581446,11) when empty && I("eobj")==2005112 && I("eventAction")==12
                =>new(199.7179f,-14.7115f,162.4899f),
            ("complete",255,1010849,5580513,12) when (int?)m["choice"]==-1 &&
                m["raw"] is JsonArray {Count:2} reward && (int?)reward[0]==1 && (int?)reward[1]==0
                =>new(192.4271f,-27.4823f,199.3513f),
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=36;
    }

    internal bool HarriersTrial { get; init; }
    internal Func<IEnumerable<string>>? HarriersCorpses { get; init; }

    private bool HarriersSite(string action,JsonObject m)
    {
        if (!HarriersTrial || !RunService.HarriersEnabled || !EventEnemiesOn || CurrentTerritory?.Invoke()!=155 ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true || (int?)m["result"]!=1 ||
            m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (I("action")!=0 || I("emote")!=0 || I("eventItem")!=0 ||
            (action!="interact" && (I("eventAction")!=0 || I("eobj")!=0)) ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==65613 && e.Seq==seq)))
            return false;
        if (action=="range")
            return seq==5 && I("listener")==5000000 && I("npc")==0 && I("instance")==5040702 &&
                I("levelRow")==5040702 && I("scene")==25 && Math.Abs(feet.Y-220.8322)<=6 &&
                Math.Pow(feet.X+190.0512,2)+Math.Pow(feet.Z-438.9562,2)<=36;
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",0,1009996,5036018,0)=>new(-902.586f,229.206f,-9.69f),
            ("talk",1,1009997,5036019,5)=>new(-897.185f,230.426f,-17.502f),
            ("talk",2,1010148,5040252,8)=>new(-427.115f,235.946f,-119.768f),
            ("interact",3,0,5040259,12) when I("eobj")==2004657 && I("eventAction")==1=>new(-395.285f,239.6124f,343.8315f),
            ("talk",4,1010149,5040285,19)=>new(-302.052f,233.102f,406.058f),
            ("talk",6,1010150,5040289,33)=>new(-190.11f,221.134f,438.86f),
            ("talk",7,1010151,5040290,36)=>new(158.74f,222.4f,302.998f),
            ("complete",255,1010191,5040743,41) when (int?)m["choice"]==-1=>new(229.48f,221.973f,347.31f),
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=36;
    }

    internal bool FourthTrial { get; init; }
    internal Func<IEnumerable<string>>? FourthCorpses { get; init; }

    private bool FourthSite(string action,JsonObject m)
    {
        if (!FourthTrial || !RunService.FourthEnabled || !EventEnemiesOn || CurrentTerritory?.Invoke() is not {} zone ||
            (bool?)m["cancelled"]==true || (int?)m["result"]!=1 || m["seq"]==null || m["scene"]==null)
            return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (I("eventItem")!=0 || I("eobj")!=0 ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==65589 && e.Seq==seq)))
            return false;
        var position=zone is 130 or 351 ? TownPosition?.Invoke() ?? FieldPosition?.Invoke() : FieldPosition?.Invoke();
        if (position is not {} feet) return false;
        if (action=="range")
        {
            if (zone!=156 || I("listener")!=5000000 || I("npc")!=0 || I("instance")!=I("levelRow")) return false;
            bool Inside(double x,double y,double z,double h)=>
                Math.Abs(feet.Y-y)<=h && Math.Pow(feet.X-x,2)+Math.Pow(feet.Z-z,2)<=36;
            return (seq,I("instance"),I("scene")) switch
            {
                (3,5045803,10)=>Inside(-455.7166,-4.109537,-302.5434,2.476573),
                (4,5045922,17)=>Inside(-464.6045,-3.216805,-231.8714,2.64673),
                (4,5046024,21)=>Inside(-541.6091,-1.737358,-294.1722,3.157499),
                (4,5046034,25)=>Inside(-600.2312,-3.216822,-397.5471,2.608119),
                _=>false
            };
        }
        System.Numerics.Vector3? site=(action,zone,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",130,0,1009961,5046210,0)=>new(-131.884f,4.1f,-109.636f),
            ("talk",351,1,1010078,5033980,2)=>new(31.547f,-1.022f,-.805f),
            ("talk",156,2,1009962,5045511,4)=>new(-354.604f,-15.981f,-477.409f),
            ("talk",156,3,1009966,5045552,12)=>new(-455.868f,-4.099f,-302.719f),
            ("talk",156,5,1009112,5404448,39)=>new(-355.446f,-16.03f,-477.025f),
            ("complete",351,255,1010078,5033980,40) when (int?)m["choice"] is >=0 and <=3=>new(31.547f,-1.022f,-.805f),
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=36;
    }

    internal bool FrostTrial { get; init; }
    internal Func<IEnumerable<string>>? FrostCorpses { get; init; }

    private bool FrostSite(string action,JsonObject m)
    {
        if (!FrostTrial || !RunService.FrostEnabled || !EventEnemiesOn || CurrentTerritory?.Invoke() is not {} zone ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true || (int?)m["result"]!=1 ||
            m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (zone!=(seq==255 ? 156 : 155) || I("eventItem")!=0 || I("eobj")!=0 ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==66995 && e.Seq==seq)))
            return false;
        // EVENTRANGE0 matrix, not the broad ToDo map circle (4867919).
        if (action=="range")
            return seq==3 && I("listener")==5000000 && I("npc")==0 && I("instance")==4867918 &&
                I("levelRow")==4867918 && I("scene")==6 && Math.Abs(feet.Y-224.2313)<=7.5 &&
                Math.Pow(feet.X+701.4115,2)+Math.Pow(feet.Z+31.6625,2)<=7.5*7.5;
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",0,1006384,4261335,0) or ("talk",7,1006384,4261335,49)=>new(263.6f,303.1f,-199.969f),
            ("talk",1,1006444,4261568,2) or ("talk",6,1006444,4261568,39)=>new(-432.944f,233.448f,-199.634f),
            ("talk",2,1009081,4867875,4)=>new(-413.903f,225f,-298.294f),
            ("talk",4,1009087,4867906,18) or ("talk",5,1009087,4867906,29)=>new(-868.126f,226.169f,8.141f),
            ("complete",255,1006530,4264514,51) when (int?)m["choice"] is >=0 and <=3=>new(21.927f,20.747f,-682.063f),
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36;
    }

    internal bool UprisingTrial { get; init; }
    internal Func<IEnumerable<string>>? UprisingCorpses { get; init; }

    private bool UprisingSite(string action,JsonObject m)
    {
        if (!UprisingTrial || !RunService.UprisingEnabled || !EventEnemiesOn || CurrentTerritory?.Invoke()!=141 ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true || (int?)m["result"]!=1 ||
            m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (I("eventItem")!=0 || I("eobj")!=0 ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==69419 && e.Seq==seq)))
            return false;
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",0,1009049,4841545,0)=>UnrestReceiver,
            ("talk",1,1009050,4841623,2) or ("talk",2,1009050,4841623,15)=>new(57.42f,-5.29f,-1.266f),
            ("complete",255,1009049,4841545,21) when (int?)m["choice"] is >=0 and <=2=>UnrestReceiver,
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36;
    }

    internal bool CaravanTrial { get; init; }
    internal Func<IEnumerable<string>>? CaravanCorpses { get; init; }

    private bool CaravanSite(string action,JsonObject m)
    {
        if (!CaravanTrial || !RunService.CaravanEnabled || !EventEnemiesOn || CurrentTerritory?.Invoke() is not {} zone ||
            (bool?)m["cancelled"]==true || (int?)m["result"]!=1 || m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (I("eventItem")!=0 ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==66888 && e.Seq==seq)))
            return false;
        System.Numerics.Vector3? site=(action,zone,seq,I("npc"),I("eobj"),I("instance"),I("scene")) switch
        {
            ("accept",140,0,1008639,0,4622302,0)=>new(-497.9428f,19.0513f,-354.7406f),
            ("talk",140,1,1008632,0,4622201,3)=>new(-388.6756f,22.9953f,-350.9306f),
            ("interact",140,2,0,2003573,4622363,10)=>new(184.6563f,52.1465f,29.0706f),
            ("talk",140,3,1008640,0,4622378,17)=>new(126.1986f,49.2655f,-173.212f),
            ("complete",130,255,1008623,0,4620907,26) when (int?)m["choice"] is >=0 and <4=>new(24.8945f,6.9733f,-80.0217f),
            _=>null
        };
        var feet=zone==130 ? TownPosition?.Invoke() ?? FieldPosition?.Invoke() : FieldPosition?.Invoke();
        return site is {} target && feet is {} player && System.Numerics.Vector3.DistanceSquared(player,target)<=36;
    }

    internal bool CrystalTheftTrial { get; init; }
    internal Func<IEnumerable<string>>? CrystalTheftCorpses { get; init; }

    private bool CrystalTheftSite(string action,JsonObject m)
    {
        if (!CrystalTheftTrial || !RunService.CrystalTheftEnabled || !EventEnemiesOn ||
            CurrentTerritory?.Invoke()!=140 || QuestFeet(140) is not {} feet ||
            (bool?)m["cancelled"]==true || m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (I("eventItem")!=0 || (action is "talk" or "interact" && I("result")!=1) ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==66882 && e.Seq==seq)))
            return false;
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("eobj"),I("instance"),I("scene")) switch
        {
            ("accept",0,1008597,0,4620221,0)=>new(57.6933f,44.9988f,-220.9181f),
            ("talk",1,1002058,0,3629823,3)=>new(59.617f,45.1453f,-215.8999f),
            ("interact",2,0,2003561,4620227,7)=>new(175.0793f,52.658f,-51.6441f),
            ("talk",3,1008598,0,4620226,11)=>new(140.4714f,55.3233f,-33.0435f),
            ("complete",255,1002058,0,3629823,14) when (int?)m["choice"] is >=0 and <3=>new(59.617f,45.1453f,-215.8999f),
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36;
    }

    internal bool WhiteTrailTrial { get; init; }
    internal Func<IEnumerable<string>>? WhiteTrailCorpses { get; init; }

    private bool WhiteTrailSite(string action,JsonObject m)
    {
        if (!WhiteTrailTrial || !RunService.WhiteTrailEnabled || !EventEnemiesOn || CurrentTerritory?.Invoke() is not {} zone ||
            QuestFeet(zone) is not {} feet || (bool?)m["cancelled"]==true || m["seq"]==null || m["scene"]==null)
            return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (zone!=(seq is 0 or 1 or 255 ? 212 : 140) || I("eobj")!=0 || I("eventItem")!=0 ||
            (action is "talk" or "range" && I("result")!=1) ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==66728 && e.Seq==seq)))
            return false;
        if (action=="range")
        {
            // QST_GaiUse118 cylinders, matrix centre and local scales from range-triggers.json.
            if (seq is <2 or >6 || I("npc")!=0 || I("listener")!=5000000 || I("scene")!=5*seq-6 ||
                I("instance")!=(seq==2 ? 4502916 : 4502915+seq) || I("levelRow")!=I("instance")) return false;
            var (x,y,z,r,h)=seq switch
            {
                2=>(-459.174,24.42996,-371.3672,5.0,1.6),
                3=>(-470.7306,22.7121,-439.5742,5.61535,1.767022),
                4=>(-386.7524,30.22298,-500.925,6.221641,7.744909),
                5=>(-367.2187,16.52062,-628.3917,7.833457,3.034928),
                _=>(-327.5277,14.76618,-782.975,5.453726,1.862674)
            };
            return Math.Abs(feet.Y-y)<=h && Math.Pow(feet.X-x,2)+Math.Pow(feet.Z-z,2)<=r*r;
        }
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",0,1006693,4497337,0)=>new(39.3147f,1.2148f,.823f),
            ("talk",1,1007478,4330030,2)=>new(-2.823f,-3,-56.2248f),
            ("talk",7,1007751,4504923,30)=>new(-325.185f,14.6943f,-784.3595f),
            ("complete",255,1006693,4497337,34) when (int?)m["choice"]==-1=>new(39.3147f,1.2148f,.823f),
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36;
    }

    internal bool ChaseTrial { get; init; }
    internal Func<IEnumerable<string>>? ChaseCorpses { get; init; }

    private bool ChaseSite(string action,JsonObject m)
    {
        if (!ChaseTrial || !RunService.ChaseEnabled || !EventEnemiesOn || CurrentTerritory?.Invoke() is not {} zone ||
            QuestFeet(zone) is not {} feet || (bool?)m["cancelled"]==true || m["seq"]==null || m["scene"]==null)
            return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (zone!=(seq<2?212:137) || I("eobj")!=0 || I("eventItem")!=0 || (action=="talk" && I("result")!=1))
            return false;
        // The 4500972 map marker is distinct from the encounter cylinder in range-triggers.json.
        if (action=="range")
            return seq==5 && I("npc")==0 && I("scene")==8 && I("listener")==5000000 && I("instance")==8308399 &&
                (int?)m["levelRow"] is null or 8308399 && I("result")==1 &&
                Math.Abs(feet.Y-54.1066)<=2 && Math.Pow(feet.X-26.9982,2)+Math.Pow(feet.Z-486.1799,2)<=7.5*7.5;
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",0,1006693,4497337,0)=>new(39.315f,1.215f,.823f),
            ("talk",1,1007722,4497327,2)=>new(2.515f,0,4.593f),
            ("talk",2,1006273,4258385,3)=>new(619.017f,23.885f,455.121f),
            ("talk",3,1006309,4258213,5)=>new(-116.561f,86.052f,-5.846f),
            ("talk",3,1006306,4258196,6)=>new(-25.841f,71.754f,-36.776f),
            ("talk",4,1006305,4258062,7)=>new(10.635f,71.478f,-16.595f),
            ("talk",6,1007738,4500963,13)=>new(29.142f,54.013f,484.966f),
            ("complete",255,1007752,4497680,14) when (int?)m["choice"] is >=0 and <4=>new(-35.09f,70.345f,4.057f),
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36 &&
            (action=="accept" || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==69410 && e.Seq==seq));
    }

    internal bool JoinTrial { get; init; }
    internal Func<IEnumerable<string>>? JoinCorpses { get; init; }

    private bool JoinSite(int quest,string action,JsonObject m)
    {
        if (quest==66335 ? !JoinTrial || !RunService.JoinEnabled || !EventEnemiesOn : !ManorTrial || !RunService.ManorEnabled)
            return false;
        if (CurrentTerritory?.Invoke() is not {} zone || (bool?)m["cancelled"]==true || m["seq"]==null || m["scene"]==null)
            return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (action=="scene-finished")
            return zone==148 && ManorOutsideDuty?.Invoke()==true && quest==66337 && seq==3 && I("scene")==4 &&
                I("listener")==5020000 && I("instance")==1040 && I("npc")==0 && I("eobj")==0 && I("eventItem")==0 && I("result")==1;
        if (QuestFeet(zone) is not {} feet || (action=="complete" && (int?)m["choice"]!=-1)) return false;
        if (action=="range")
            return quest==66335 && zone==154 && seq==1 && I("npc")==0 && I("eobj")==0 && I("eventItem")==0 &&
                I("scene")==2 && I("listener")==5000000 && I("instance")==4299594 && I("result")==1 &&
                (int?)m["levelRow"] is null or 4299594 &&
                System.Numerics.Vector3.DistanceSquared(feet,new(-302.319f,-51.323f,330.458f))<=3.783f*3.783f;
        if (action=="hand-over" && !(I("result")==1 && m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1 &&
            m["items"] is JsonArray {Count:1} items && (int?)items[0]?["eventItemId"]==I("eventItem") &&
            (int?)items[0]?["count"]==1)) return false;
        System.Numerics.Vector3? site=(zone,quest,action,seq,I("npc"),I("eobj"),I("instance"),I("scene"),I("eventItem")) switch
        {
            (154,66335,"accept",0,1006240,0,4256812,0,0)=>new(14.392f,-44.866f,262.683f),
            (154,66335,"talk",1,1007541,0,4300021,3,0) when I("result")==1=>new(-302.8289f,-51.7673f,331.2139f),
            (154,66335,"hand-over",255,1002780,0,3656535,7,2000861) or
            (154,66335,"complete",255,1002780,0,3656535,8,0) or
            (154,66336,"accept",0,1002780,0,3656535,0,0)=>new(-89.799f,-45.335f,195.88f),
            (132,66336,"hand-over",1,1000100,0,1140490,2,2000630)=>new(23.85f,-8,115.923f),
            (132,66336,"hand-over",2,1000146,0,1141124,4,2000630)=>new(49.805f,-1.466f,51.759f),
            (133,66336,"hand-over",3,1000248,0,1141267,6,2000630)=>new(143.081f,14.25f,-250.719f),
            (133,66336,"hand-over",255,1006263,0,4258824,8,2000630) or
            (133,66336,"complete",255,1006263,0,4258824,9,0) or
            (133,66337,"accept",0,1006263,0,4258824,0,0) or
            (133,66337,"talk",4,1006263,0,4258824,5,0)=>new(36.83f,16.352f,-334.585f),
            (148,66337,"interact",1,0,2001999,4273865,3,0) when I("result")==1=>new(-576.115f,68.156f,69.422f),
            (212,66337,"complete",255,1006688,0,4259223,6,0)=>new(39.315f,1.215f,.823f),
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36 &&
            (action=="accept" || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==quest && e.Seq==seq));
    }

    internal bool TotoTrial { get; init; }
    internal Func<bool>? TotoOutsideDuty { get; init; }
    private string? totoClearedAtLogin;

    // Called only after character selection. A normal quest sync, teleport or
    // area change cannot stand in for a login after an interrupted duty exit.
    internal void OnTotoLogin(QuestProgress? saved)
    {
        totoClearedAtLogin = TotoTrial && TotoOutsideDuty?.Invoke()==true &&
            saved is {Seq:3,TotoCleared:true,TotoReturned:false,Station.History.Length:0} ? saved.TotoRun : null;
    }

    private bool TotoSite(int quest,string action,JsonObject m)
    {
        if (!TotoTrial || !RunService.TotoEnabled || CurrentTerritory?.Invoke() is not {} zone ||
            (bool?)m["cancelled"]==true || m["seq"]==null || m["scene"]==null ||
            (int?)m["eobj"] is not (null or 0)) return false;
        int I(string key)=>(int?)m[key]??0;
        if (action=="scene-finished")
            return zone==153 && TotoOutsideDuty?.Invoke()!=false && quest==66050 && I("seq")==3 && I("scene")==4 && I("npc")==0 &&
                I("listener")==5020000 && I("instance")==1039 && I("eventItem")==0 && I("result")==1;
        if (FieldPosition?.Invoke() is not {} feet || (action=="complete" && (int?)m["choice"] is not (>=0 and <=3)))
            return false;
        System.Numerics.Vector3? site=(zone,quest,action,I("seq"),I("npc"),I("instance"),I("scene"),I("eventItem")) switch
        {
            (153,66050 or 66279,"accept",0,1000590,1146551,0,0) or
            (153,66050,"complete",255,1000590,1146551,5,0)=>new(-165.911f,9.869f,-81.315f),
            (153,66050,"talk",1,1000393,1506869,2,0)=>new(-89.464f,3.305f,-168.898f),
            (152,66279,"hand-over",255,1000576,1146512,2,2000595) or
            (152,66279,"complete",255,1000576,1146512,3,0)=>new(21.469f,-4.562f,221.79f),
            _=>null
        };
        if (!site.HasValue || !(System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36)) return false;
        if (action!="hand-over") return true;
        return I("result")==1 && m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1 &&
            m["items"] is JsonArray {Count:1} items && items[0] is JsonObject item &&
            (int?)item["count"]==1 && (int?)item["eventItemId"]==2000595;
    }

    internal bool AmbushTrial { get; init; }
    internal Func<IEnumerable<string>>? AmbushCorpses { get; init; }

    private bool AmbushSite(int id,string action,JsonObject m)
    {
        if (!AmbushTrial || !RunService.AmbushEnabled || !EventEnemiesOn ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true || m["seq"]==null ||
            m["scene"]==null || (int?)m["eobj"] is not (null or 0)) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (CurrentTerritory?.Invoke()!=(id==66311 || id==66312 && seq==0 ? 153 : 146)) return false;
        if (action!="hand-over" && I("eventItem")!=0) return false;
        System.Numerics.Vector3? site=(id,action,seq,I("npc"),I("instance"),I("scene")) switch
        {
            (66311 or 66312,"accept",0,1000332,2366523,0)=>new(207.782f,6.088f,-39.536f),
            (66311,"talk",1,1006219,4255714,1)=>new(193.542f,7.855f,-25.835f),
            (66311,"talk",2,1000332,2366523,2)=>new(207.782f,6.088f,-39.536f),
            (66311,"talk",3,1006679,4255747,3) when I("result")==1=>new(352.501f,-2.345f,51.59f),
            (66311,"talk",4,1006679,4255747,4)=>new(352.501f,-2.345f,51.59f),
            (66311,"complete",255,1000332,2366523,5) when (int?)m["choice"] is >=0 and <3=>new(207.782f,6.088f,-39.536f),
            (66312,"hand-over",255,1006215,4251866,2) when I("eventItem")==2000614 && I("result")==1 &&
                m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1 &&
                m["items"] is JsonArray {Count:1} items && (int?)items[0]?["eventItemId"]==2000614 && (int?)items[0]?["count"]==1
                =>new(-227.317f,26.168f,-352.97f),
            (66312,"complete",255,1006215,4251866,3) when (int?)m["choice"]==-1=>new(-227.317f,26.168f,-352.97f),
            (66314,"accept",0,1006226,4251868,0)=>new(-225.953f,26.139f,-355.041f),
            (66314,"talk",1,1006228,4253223,2) when I("result")==1=>new(-194.737f,19.02f,-557.829f),
            (66314,"talk",2,1006228,4253223,3)=>new(-194.737f,19.02f,-557.829f),
            (66314,"complete",255,1006215,4251866,4) when (int?)m["choice"] is >=0 and <4=>new(-227.317f,26.168f,-352.97f),
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36 &&
            (action=="accept" || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==id && e.Seq==seq));
    }

    internal bool PursuitTrial { get; init; }
    internal Func<IEnumerable<string>>? PursuitCorpses { get; init; }

    private bool PursuitSite(string action,JsonObject m)
    {
        if (!PursuitTrial || !QuestBattlePrompt.PursuitTrial || !EventEnemiesOn || CurrentTerritory?.Invoke()!=153 ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true || m["seq"]==null ||
            m["scene"]==null || (int?)m["eobj"] is not (null or 0) || (int?)m["eventItem"] is not (null or 0))
            return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",0,1000590,1146551,0)=>new(-165.911f,9.869f,-81.315f),
            ("talk",1,1006199,4250806,2)=>new(-141.7101f,6.568f,-23.1727f),
            ("talk",2,1006201,4250811,3) when I("result")==1=>new(-65.4647f,4.3281f,-27.2212f),
            ("talk",3,1006201,4250811,6)=>new(-65.4647f,4.3281f,-27.2212f),
            ("battle-check" or "battle-enter",4,1006203,4250774,8) when I("questBattleId")==13
                =>new(32.7084f,10.6927f,-12.983f),
            ("complete",255,1000590,1146551,11) when (int?)m["choice"]==-1=>new(-165.911f,9.869f,-81.315f),
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36 &&
            (action=="accept" || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==69398 && e.Seq==seq));
    }

    internal bool FloatingTrial { get; init; }
    internal Func<IEnumerable<string>>? FloatingCorpses { get; init; }
    private bool FloatingSite(int id,string action,JsonObject m)
    {
        if (!FloatingTrial || !RunService.FloatingEnabled || !EventEnemiesOn || CurrentTerritory?.Invoke()!=154 ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true || m["seq"]==null || m["scene"]==null)
            return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (action=="interact" && (I("result")!=1 || I("action")!=0)) return false;
        System.Numerics.Vector3? site=(id,action,seq,I("npc"),I("eobj"),I("instance"),I("scene"),I("eventItem")) switch
        {
            (66322,"accept",0,1006242,0,4256814,0,0)=>new(16.41f,-44.866f,264.572f),
            (66322,"interact",1,0,2001982,4273283,3,0)=>new(-260.087f,-56.362f,307.612f),
            (66322,"complete",255,1006242,0,4256814,4,0) when (int?)m["choice"]==-1=>new(16.41f,-44.866f,264.572f),
            (66323,"accept",0,1006241,0,4256813,0,0)=>new(17.369f,-44.866f,262.75f),
            (66323,"interact",1,0,2001983,4273290,2,2000616)=>new(-222.713f,-65.899f,396.869f),
            (66323,"interact",2,0,2001984,4273291,4,0)=>new(-230.325f,-66.797f,388.95f),
            (66323,"interact",2,0,2001985,4273292,5,0)=>new(-233.001f,-66.451f,378.973f),
            (66323,"interact",2,0,2001986,4273293,6,0)=>new(-219.715f,-65.904f,383.352f),
            (66323,"interact",2,0,2001987,4273294,12,0)=>new(-217.951f,-65.179f,376.332f),
            (66323,"interact",2,0,2001988,4273296,13,0)=>new(-217.956f,-66.062f,389.942f),
            (66323,"hand-over",255,1006241,0,4256813,14,2000617) when I("result")==1 &&
                m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1 &&
                m["items"] is JsonArray {Count:1} items && (int?)items[0]?["eventItemId"]==2000617 && (int?)items[0]?["count"]==5
                =>new(17.369f,-44.866f,262.75f),
            (66323,"complete",255,1006241,0,4256813,15,0) when (int?)m["choice"]==-1=>new(17.369f,-44.866f,262.75f),
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36 &&
            (action=="accept" || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==id && e.Seq==seq));
    }

    internal bool WilredTrial { get; init; }
    private bool WilredSite(string action,JsonObject m)
    {
        if (!WilredTrial || !QuestBattlePrompt.WilredTrial || CurrentTerritory?.Invoke()!=146 ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true ||
            m["seq"]==null || m["scene"]==null || (int?)m["eventItem"] is not (null or 0)) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (seq==1 && I("result")!=1) return false;
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("eobj"),I("instance"),I("scene")) switch
        {
            ("accept",0,1006215,0,4251866,0)=>new(-227.3166f,26.1684f,-352.9703f),
            ("talk",1,1006225,0,4253205,2)=>new(-83.8252f,39.4024f,-333.684f),
            ("talk",1,1007616,0,4322405,3)=>new(-98.7632f,26.161f,-341.3015f),
            ("talk",1,1007617,0,4322409,4)=>new(-114.7645f,39.4834f,-339.6938f),
            ("interact",1,0,2001980,4272326,5)=>new(-202.2278f,28.1428f,-318.5016f),
            ("interact",1,0,2001981,4272327,6)=>new(-78.9349f,26.476f,-350.0878f),
            ("hand-over",2,1006215,0,4251866,10) when I("result")==1 &&
                m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1 &&
                m["items"] is JsonArray {Count:2} items && items.All(x=>(int?)x?["count"]==1) &&
                items.Select(x=>(int?)x?["eventItemId"]??0).Order().SequenceEqual([2000973,2000974])
                =>new(-227.3166f,26.1684f,-352.9703f),
            ("battle-check" or "battle-enter",3,1006230,0,4253834,13) when I("questBattleId")==58=>new(34.9148f,3.397f,-343.6931f),
            ("complete",255,1006215,0,4251866,22) when (int?)m["choice"] is >=0 and <4=>new(-227.3166f,26.1684f,-352.9703f),
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36 &&
            (action=="accept" || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==66318 && e.Seq==seq));
    }

    internal bool ClaxioTrial { get; init; }
    private bool ClaxioSite(string action,JsonObject m)
    {
        if (!ClaxioTrial || !QuestBattlePrompt.ClaxioTrial || CurrentTerritory?.Invoke()!=152 ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true || m["seq"]==null ||
            m["scene"]==null || (int?)m["eobj"] is not (null or 0) || (int?)m["eventItem"] is not (null or 0))
            return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",0,1000580,1146516,0) or ("talk",2,1000580,1146516,3)=>ContactReceiver,
            ("talk",1,1002937,3775547,2)=>new(-72.22f,-2.546f,187.873f),
            ("battle-check" or "battle-enter",3,1002998,3853930,4) when I("questBattleId")==57
                =>new(-283.916f,12.378f,-39.365f),
            ("complete",255,1000580,1146516,11) when (int?)m["choice"]==-1=>ContactReceiver,
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36 &&
            (action=="accept" || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==66260 && e.Seq==seq));
    }

    internal bool SurveyTrial { get; init; }
    internal Func<IEnumerable<string>>? SurveyCorpses { get; init; }

    private bool SurveySite(string action,JsonObject m)
    {
        if (!SurveyTrial || !RunService.SurveyEnabled || !EventEnemiesOn || CurrentTerritory?.Invoke()!=153 ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true || m["seq"]==null ||
            m["scene"]==null || (int?)m["eventItem"] is not (null or 0)) return false;
        int I(string key)=>(int?)m[key]??0;
        if (action=="interact" && I("result")!=1) return false;
        if (action=="complete" && (int?)m["choice"] is not (>=0 and <=3)) return false;
        System.Numerics.Vector3? site=(action,I("seq"),I("npc"),I("eobj"),I("instance"),I("scene")) switch
        {
            ("accept",0,1000590,0,1146551,0) or ("complete",255,1000590,0,1146551,12)=>new(-165.911f,9.869f,-81.315f),
            ("interact",1,0,2001949,4268899,3)=>new(-142.779f,14.47f,-130.114f),
            ("interact",1,0,2001950,4268900,5)=>new(63.554f,13.489f,-32.334f),
            ("interact",1,0,2001951,4268901,6)=>new(-83.329f,7.133f,-21.561f),
            ("interact",1,0,2001952,4268902,10)=>new(18.723f,7.641f,-43.137f),
            ("interact",1,0,2001953,4268903,11)=>new(-116.411f,11.038f,-84.978f),
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36;
    }

    internal bool SupplyTrial { get; init; }
    internal Func<IEnumerable<string>>? SupplyCorpses { get; init; }

    private bool SupplySite(string action,JsonObject m)
    {
        if (!SupplyTrial || !RunService.SupplyEnabled || !EventEnemiesOn || CurrentTerritory?.Invoke()!=152 ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true || m["seq"]==null) return false;
        int I(string k)=>(int?)m[k]??0;
        int seq=I("seq");
        if (action=="range")
        {
            // QST_GaiUsa105 cylinder. The Y scale is a candidate half-height.
            return seq==3 && I("levelRow")==4289786 && I("eobj")==0 && I("npc")==0 &&
                Math.Abs(feet.Y+7.23574)<=1.3 && Math.Pow(feet.X+102.0448,2)+Math.Pow(feet.Z-259.8943,2)<=5.815668*5.815668;
        }
        if (m["scene"]==null) return false;
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("eobj"),I("instance"),I("scene"),I("eventItem")) switch
        {
            ("accept",0,1000580,0,1146516,0,0) or ("talk",2,1000580,0,1146516,6,0)=>ContactReceiver,
            ("talk",1,1000585,0,1146521,2,0)=>new(25.5883f,-5.7421f,241.6547f),
            ("talk",1,1000277,0,2360718,3,0)=>new(102.7834f,8.1334f,187.9526f),
            ("talk",1,1000553,0,1146486,4,0)=>new(-187.4572f,4.4403f,292.5001f),
            ("talk",1,1000545,0,2339532,5,0)=>new(-242.6948f,3.5598f,286.9403f),
            ("interact",3,0,2001918,4268643,8,0) when I("result")==1=>new(-100.9214f,-8.276f,261.4304f),
            ("hand-over",255,1000580,0,1146516,12,2000578) when I("result")==1 &&
                m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1 &&
                m["items"] is JsonArray {Count:1} items && (int?)items[0]?["eventItemId"]==2000578 &&
                (int?)items[0]?["count"]==1=>ContactReceiver,
            ("complete",255,1000580,0,1146516,13,0) when (int?)m["choice"] is 0 or 1=>ContactReceiver,
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36 &&
            (action=="accept" || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==66255 && e.Seq==seq));
    }

    internal bool MushroomTrial { get; init; }
    internal Func<string,int,string,bool>? MushroomDeath { get; init; }

    private bool MushroomSite(string action,JsonObject m)
    {
        if (!MushroomTrial || !QuestRules.MushroomsEnabled || CurrentTerritory?.Invoke()!=152 ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true || m["seq"]==null || m["scene"]==null)
            return false;
        int I(string k)=>(int?)m[k]??0;
        int seq=I("seq");
        if (action=="interact" && I("result")!=1) return false;
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("eobj"),I("instance"),I("scene"),I("eventItem")) switch
        {
            ("accept",0,1006675,0,4250368,0,0)=>new(23.13f,-3.713f,209.79f),
            ("talk",1,1000584,0,1146520,2,0)=>new(44.785f,-2.172f,231.861f),
            ("interact",2,0,2001913,4268626,3,0)=>new(29.3209f,.8728f,359.2683f),
            ("interact",2,0,2001914,4268627,4,0)=>new(-32.6142f,-3.773f,321.3343f),
            ("interact",2,0,2001915,4268628,8,0)=>new(-42.4265f,-8.5504f,281.2714f),
            ("hand-over",255,1000580,0,1146516,9,2003005) when I("result")==1 &&
                m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1 &&
                m["items"] is JsonArray {Count:1} items && (int?)items[0]?["eventItemId"]==2003005 &&
                (int?)items[0]?["count"]==3=>ContactReceiver,
            ("complete",255,1000580,0,1146516,10,0) when (int?)m["choice"]==-1=>ContactReceiver,
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36 &&
            (action=="accept" || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==69394 && e.Seq==seq));
    }

    internal bool ScholarTrial { get; init; }
    private bool ScholarSite(string action,JsonObject m)
    {
        if (!ScholarTrial || !QuestRules.ScholarEnabled || CurrentTerritory?.Invoke() is not {} zone ||
            (zone==351 ? TownPosition?.Invoke() ?? FieldPosition?.Invoke() : FieldPosition?.Invoke()) is not {} feet ||
            (bool?)m["cancelled"]==true || (int?)m["result"]!=1 || m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (I("eventItem")!=0 || I("action")!=0 || I("emote")!=0 ||
            (seq!=0 && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==65618 && e.Seq==seq))) return false;
        System.Numerics.Vector3? site=(action,zone,seq,I("npc"),I("eobj"),I("instance"),I("eventAction"),I("scene")) switch
        {
            ("accept",351,0,1010147,0,5034809,0,0)=>new(.8385f,-1.9957f,-45.6557f),
            ("interact",156,1,0,2004661,5035253,12,3)=>new(83.1757f,31.2094f,-741.1638f),
            ("talk",156,2,1010039,0,5035260,0,9)=>new(83.8274f,31.216f,-744.6278f),
            ("complete",351,255,1010147,0,5034809,0,16) when I("previousScene")==15 &&
                (int?)m["choice"]==-1=>new(.8385f,-1.9957f,-45.6557f),
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=36;
    }

    internal bool TraitorTrial { get; init; }
    private bool TraitorSite(string action,JsonObject m)
    {
        if (!TraitorTrial || !QuestRules.TraitorEnabled || CurrentTerritory?.Invoke()!=155 ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true || (int?)m["result"]!=1 ||
            m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (I("eventItem")!=0 || I("action")!=0 || I("emote")!=0 ||
            (seq!=0 && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==65605 && e.Seq==seq))) return false;
        // Scene 3 alone is insufficient. Only the final scene at each site can finish the step.
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("eobj"),I("instance"),I("eventAction"),I("scene")) switch
        {
            ("accept",0,1006444,0,4261568,0,0)=>new(-432.944f,233.448f,-199.634f),
            ("interact",1,0,2004652,5033626,12,4)=>new(-440.63f,211f,-263.625f),
            ("interact",2,0,2004653,5033627,12,12)=>new(-451.892f,221.661f,-149.273f),
            ("interact",3,0,2004654,5033628,12,17)=>new(-345.134f,254.43f,-95.375f),
            ("interact",4,0,2004655,5033631,41,22)=>new(-386.191f,270.476f,77.653f),
            ("complete",255,1006444,0,4261568,0,25) when (int?)m["choice"] is >=0 and <=3=>new(-432.944f,233.448f,-199.634f),
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=36;
    }

    internal bool PillarsTrial { get; init; }

    private bool PillarsSite(string action,JsonObject m)
    {
        if (!PillarsTrial || !QuestRules.PillarsEnabled || CurrentTerritory?.Invoke() is not {} zone ||
            (zone==351 ? TownPosition?.Invoke() : FieldPosition?.Invoke()) is not {} feet ||
            (bool?)m["cancelled"]==true || (int?)m["result"]!=1 ||
            (int?)m["eobj"] is not (null or 0) || (int?)m["eventItem"] is not (null or 0)) return false;
        int I(string key)=>(int?)m[key]??-1;
        System.Numerics.Vector3? site=(action,zone,I("seq"),I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",351,0,1008969,4725177,1) when I("previousScene")==0 && m["raw"] is JsonArray {Count:1} offer && (int?)offer[0]==1
                =>new(.992f,-1.996f,-45.701f),
            ("talk",351,1,1010844,5580789,3) when m["raw"] is null or JsonArray {Count:0}
                =>new(3.067f,.01f,-4.288f),
            ("complete",145,255,1010845,5572612,6) when I("choice")==-1 && m["raw"] is JsonArray {Count:2} reward &&
                (int?)reward[0]==1 && (int?)reward[1]==0 =>new(-17.218f,-10.015f,-18.482f),
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=36;
    }

    internal bool MarshalTrial { get; init; }

    private bool MarshalSite(string action,JsonObject m)
    {
        if (!MarshalTrial || !QuestRules.MarshalEnabled || CurrentTerritory?.Invoke() is not {} zone ||
            (zone==351 ? TownPosition?.Invoke() ?? FieldPosition?.Invoke() : FieldPosition?.Invoke()) is not {} feet ||
            (bool?)m["cancelled"]==true || (int?)m["result"]!=1 || m["seq"]==null || m["scene"]==null ||
            (int?)m["eobj"] is not (null or 0) || (int?)m["eventItem"] is not (null or 0)) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        System.Numerics.Vector3? site=(action,zone,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",351,0,1008969,4725177,0)=>new(.992f,-1.996f,-45.701f),
            ("talk",351,1,1010045,5041832,2)=>new(-1.997f,0f,-7.116f),
            ("talk",147,2,1010533,5110417,5)=>new(47.301f,4f,453.974f),
            ("battle-check",147,3,1010046,5041818,6) when I("questBattleId")==101 &&
                m["raw"] is JsonArray {Count:1} yes && (int?)yes[0]==1=>new(-140.095f,58.325f,-82.053f),
            ("complete",147,255,1010063,5041822,12) when I("previousScene")==11 && (int?)m["choice"]==-1 &&
                m["raw"] is JsonArray {Count:2} reward && (int?)reward[0]==1 && (int?)reward[1]==0=>new(-207.556f,71.613f,-132.501f),
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=36 &&
            (seq==0 || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==65624 && e.Seq==seq));
    }

    internal bool IceTrial { get; init; }
    internal Func<bool>? IceOutsideDuty { get; init; }

    private bool IceSite(string action,JsonObject m)
    {
        if (!IceTrial || !QuestRules.IceEnabled || CurrentTerritory?.Invoke() is not {} zone ||
            IceOutsideDuty?.Invoke()!=true || (bool?)m["cancelled"]==true || (int?)m["result"]!=1 ||
            m["seq"]==null || m["scene"]==null || (int?)m["eobj"] is not (null or 0) ||
            (int?)m["eventItem"] is not (null or 0)) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (action=="scene-finished")
            return zone==155 && seq==5 && I("scene")==12 && I("listener")==5020000 && I("instance")==377 && I("npc")==0;
        System.Numerics.Vector3? site=(action,zone,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",351,0,1008969,4725177,0)=>new(.992f,-1.996f,-45.701f),
            ("talk",155,1,1009996,5036018,3) when I("previousScene")==2=>new(-902.586f,229.206f,-9.69f),
            ("talk",155,2,1009996,5036018,5)=>new(-902.586f,229.206f,-9.69f),
            ("talk",155,3,1010054,5041719,7)=>new(-916.655f,229.328f,-6.394f),
            ("complete",155,255,1010042,5036060,13) when (int?)m["choice"]==-1=>new(-905.73f,229.267f,-10.147f),
            _=>null
        };
        return site is {} target && (zone==351 ? TownPosition?.Invoke() ?? FieldPosition?.Invoke() : FieldPosition?.Invoke()) is {} feet &&
            System.Numerics.Vector3.DistanceSquared(feet,target)<=36 &&
            (seq==0 || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==65620 && e.Seq==seq));
    }

    internal bool BridgeTrial { get; init; }
    internal Func<bool>? BridgeOutsideDuty { get; init; }

    private bool BridgeSite(string action,JsonObject m)
    {
        if (!BridgeTrial || !QuestRules.BridgeEnabled || BridgeOutsideDuty?.Invoke()!=true ||
            CurrentTerritory?.Invoke() is not {} zone || (bool?)m["cancelled"]==true || (int?)m["result"]!=1 ||
            m["seq"]==null || m["scene"]==null || m["items"]!=null || m["won"]!=null || m["runId"]!=null)
            return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (I("action")!=0 || I("emote")!=0 || I("eventAction")!=0 || I("eobj")!=0 || I("eventItem")!=0 ||
            (action!="accept" && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==70127 && e.Seq==seq)))
            return false;
        bool empty=m["raw"] is null or JsonArray {Count:0};
        if (action=="scene-finished")
            return zone==155 && seq==2 && I("scene")==-1 && I("listener")==5020000 && I("npc")==0 &&
                I("instance")==BridgeDefense.Territory && empty && (bool?)m["flag1"]==false;
        System.Numerics.Vector3? site=(action,zone,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",155,0,1006454,4262396,1) when (int?)m["previousScene"]==0 &&
                m["raw"] is JsonArray {Count:1} offer && (int?)offer[0]==1=>new(-168.823f,304.154f,-328.642f),
            // Scene 2 returns no payload. The offline prompt supplies the explicit decision.
            ("talk",155,1,1006454,4262396,2) when empty && (bool?)m["confirmed"]==true=>new(-168.823f,304.154f,-328.642f),
            ("talk",155,3,1010978,5607325,10) when empty=>new(-157.559f,304.154f,-314.532f),
            ("complete",351,255,1010897,5579058,23) when (int?)m["choice"] is int choice && choice is 0 or 1 &&
                m["raw"] is JsonArray {Count:2} reward && (int?)reward[0]==1 && (int?)reward[1]==choice
                =>new(.97f,-1.996f,-45.6f),
            _=>null
        };
        return site is {} target && (zone==351 ? TownPosition?.Invoke() : FieldPosition?.Invoke()) is {} feet &&
            System.Numerics.Vector3.DistanceSquared(feet,target)<=36;
    }

    internal bool RiftTrial { get; init; }
    internal Func<bool>? RiftOutsideDuty { get; init; }

    private bool RiftSite(string action,JsonObject m)
    {
        if (!RiftTrial || !QuestRules.RiftEnabled || RiftOutsideDuty?.Invoke()!=true ||
            CurrentTerritory?.Invoke() is not {} zone || (bool?)m["cancelled"]==true || (int?)m["result"]!=1 ||
            m["seq"]==null || m["scene"]==null || (int?)m["eobj"] is not (null or 0) ||
            (int?)m["eventItem"] is not (null or 0)) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        bool empty=m["raw"] is null or JsonArray {Count:0};
        // Both arrivals have the same native listener. Neither the unlock scene
        // nor the earlier visit to 351 is a receipt for the duty return.
        if (action=="scene-finished")
            return zone==351 && empty && I("scene")==-1 && I("listener")==5020000 && I("npc")==0 &&
                (seq,I("instance")) is (2,351) or (4,426);
        System.Numerics.Vector3? site=(action,zone,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",147,0,1006646,4269938,1) when (int?)m["previousScene"]==0 &&
                m["raw"] is JsonArray {Count:1} offer && (int?)offer[0]==1=>new(-29.937f,46.965f,32.56f),
            ("talk",147,1,1010879,5579267,2) when empty=>new(136.37f,31.995f,16.098f),
            ("complete",351,255,1011000,5580856,18) when (int?)m["choice"] is int choice && choice is >=0 and <=2 &&
                m["raw"] is JsonArray {Count:2} reward && (int?)reward[0]==1 && (int?)reward[1]==choice
                =>new(-.046f,-1.999f,-42.252f),
            _=>null
        };
        return site is {} target && (zone==351 ? TownPosition?.Invoke() : FieldPosition?.Invoke()) is {} feet &&
            System.Numerics.Vector3.DistanceSquared(feet,target)<=36 &&
            (seq==0 || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==65905 && e.Seq==seq));
    }

    internal bool TowerTrial { get; init; }
    internal Func<bool>? TowerOutsideDuty { get; init; }

    private bool TowerSite(string action,JsonObject m)
    {
        if (!TowerTrial || !QuestRules.TowerEnabled || TowerOutsideDuty?.Invoke()!=true ||
            CurrentTerritory?.Invoke() is not {} zone || (bool?)m["cancelled"]==true || (int?)m["result"]!=1 ||
            m["seq"]==null || m["scene"]==null || (int?)m["eobj"] is not (null or 0) ||
            (int?)m["eventItem"] is not (null or 0)) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        bool empty=m["raw"] is null or JsonArray {Count:0};
        if (action=="scene-finished")
            return zone==156 && seq==4 && empty && I("scene")==20 && I("listener")==5020000 &&
                I("instance")==1063 && I("npc")==0;
        System.Numerics.Vector3? site=(action,zone,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",351,0,1010891,5579029,1) when (int?)m["previousScene"]==0 &&
                m["raw"] is JsonArray {Count:1} offer && (int?)offer[0]==1=>new(-3.666f,.015f,-7.018f),
            ("talk",351,1,1008969,4725177,6) when empty=>new(.992f,-1.996f,-45.701f),
            ("talk",156,2,1010881,5572581,11) or ("talk",156,5,1010881,5572581,21) when empty
                =>new(336.376f,-27.809f,-369.724f),
            ("talk",351,6,1010857,5578855,25) when empty=>new(2.571f,-1.999f,-41.99f),
            ("complete",351,255,1010858,5578527,32) when (int?)m["choice"]==-1 &&
                m["raw"] is JsonArray {Count:2} reward && (int?)reward[0]==1 && (int?)reward[1]==0
                =>new(-1.907f,0,-3.098f),
            _=>null
        };
        return site is {} target && (zone==351 ? TownPosition?.Invoke() : FieldPosition?.Invoke()) is {} feet &&
            System.Numerics.Vector3.DistanceSquared(feet,target)<=36 &&
            (seq==0 || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==65902 && e.Seq==seq));
    }

    internal bool SnowTrial { get; init; }
    internal Func<bool>? SnowOutsideDuty { get; init; }

    private bool SnowSite(string action,JsonObject m)
    {
        if (!SnowTrial || !QuestRules.SnowEnabled || CurrentTerritory?.Invoke()!=155 ||
            SnowOutsideDuty?.Invoke()!=true || (bool?)m["cancelled"]==true || (int?)m["result"]!=1 ||
            m["seq"]==null || m["scene"]==null || (int?)m["eobj"] is not (null or 0) ||
            (int?)m["eventItem"] is not (null or 0)) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (action=="scene-finished")
            return seq==5 && I("scene")==26 && I("listener")==5020000 && I("instance")==1062 && I("npc")==0;
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",0,1006444,4261568,0)=>new(-432.944f,233.448f,-199.634f),
            ("talk",1,1010001,5036005,2)=>new(-915.221f,229.357f,-3.159f),
            ("talk",2,1009996,5036018,8)=>new(-902.586f,229.206f,-9.69f),
            ("talk",3,1010054,5041719,14)=>new(-916.655f,229.328f,-6.394f),
            ("complete",255,1009996,5036018,27) when (int?)m["choice"]==-1=>new(-902.586f,229.206f,-9.69f),
            _=>null
        };
        return site is {} target && FieldPosition?.Invoke() is {} feet &&
            System.Numerics.Vector3.DistanceSquared(feet,target)<=36 &&
            (seq==0 || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==65611 && e.Seq==seq));
    }

    internal bool CouncilTrial { get; init; }

    private bool CouncilSite(string action,JsonObject m)
    {
        if (!CouncilTrial || !QuestRules.CouncilEnabled || CurrentTerritory?.Invoke() is not {} zone ||
            (zone==155 ? FieldPosition?.Invoke() : TownPosition?.Invoke() ?? FieldPosition?.Invoke()) is not {} feet ||
            (bool?)m["cancelled"]==true || (int?)m["result"]!=1 || m["seq"]==null || m["scene"]==null ||
            (int?)m["eobj"] is not (null or 0) || (int?)m["eventItem"] is not (null or 0)) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        System.Numerics.Vector3? site=(action,zone,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",155,0,1010191,5040743,0) or ("talk",155,1,1010191,5040743,2)=>new(229.48f,221.973f,347.31f),
            ("talk",133,2,1009130,4867572,4) or ("talk",133,4,1009130,4867572,10)=>new(-156.981f,4f,-20.171f),
            ("talk",133,3,1000460,3854439,7) when I("previousScene")==6 &&
                m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1=>new(-159.387f,4.03f,-4.094f),
            ("complete",132,255,1010010,5054069,11) when (int?)m["choice"] is >=0 and <=3=>new(-50.95f,-3.464f,20.584f),
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=36 &&
            (seq==0 || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==65614 && e.Seq==seq));
    }

    internal bool ScribeTrial { get; init; }

    private bool ScribeSite(string action,JsonObject m)
    {
        if (!ScribeTrial || !QuestRules.ScribeEnabled || CurrentTerritory?.Invoke() is not {} zone ||
            (TownPosition?.Invoke() ?? FieldPosition?.Invoke()) is not {} feet ||
            (bool?)m["cancelled"]==true || (int?)m["result"]!=1 || m["seq"]==null || m["scene"]==null ||
            (int?)m["eobj"] is not (null or 0) || (int?)m["eventItem"] is not (null or 0)) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        System.Numerics.Vector3? site=(action,zone,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",351,0,1008969,4725177,0)=>new(.992f,-1.996f,-45.701f),
            ("talk",351,1,1010078,5033980,2)=>new(31.547f,-1.022f,-.805f),
            ("talk",351,2,1009959,5041518,6)=>new(3.525f,-.015f,-4.427f),
            ("complete",130,255,1008700,4620906,9) when (int?)m["choice"] is >=0 and <=3=>new(-132.516f,4.074f,-111.922f),
            _=>null
        };
        return site is {} target && System.Numerics.Vector3.DistanceSquared(feet,target)<=36 &&
            (seq==0 || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==65588 && e.Seq==seq));
    }

    internal bool UniformsTrial { get; init; }
    private static readonly System.Numerics.Vector3[] UniformSites =
    [
        new(22.184f,32.412f,-711.421f), new(22.396f,29.024f,-735.445f),
        new(86.809f,28.348f,-625.935f), new(20.63f,28.621f,-688.358f),
        new(55.85f,25.575f,-703.65f), new(47.817f,31.164f,-744.968f),
        new(41.159f,20.495f,-650.439f), new(71.12f,33.067f,-698.332f)
    ];

    private bool UniformsSite(string action,JsonObject m)
    {
        if (!UniformsTrial || !QuestRules.UniformsEnabled || CurrentTerritory?.Invoke() is not {} zone ||
            (bool?)m["cancelled"]==true || (int?)m["result"]!=1 || m["seq"]==null || m["scene"]==null ||
            (int?)m["eobj"] is not (null or 0)) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq"), index=I("npc")-1009141;
        if (zone!=(seq is 0 or 2 ? 156 : 351) || (seq!=2 && I("eventItem")!=0) ||
            (seq!=0 && !runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==66996 && e.Seq==seq)))
            return false;
        var feet=zone==351 ? TownPosition?.Invoke() ?? FieldPosition?.Invoke() : FieldPosition?.Invoke();
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",0,1006530,4264514,0)=>new(21.927f,20.747f,-682.063f),
            ("talk",1,1008997,4725669,2)=>new(-5.844f,.503f,-9.608f),
            ("hand-over",2,_,var row,var scene) when index is >=0 and <8 && row==4867622+index && scene==4+3*index &&
                I("eventItem")==2001315 && m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1 &&
                m["items"] is JsonArray {Count:1} items && (int?)items[0]?["eventItemId"]==2001315 &&
                (int?)items[0]?["count"]==1=>UniformSites[index],
            ("talk",3,1009021,4853161,29)=>new(2.918f,-1.999f,-42.13f),
            ("complete",255,1008969,4725177,40) when (int?)m["choice"] is >=0 and <=3=>new(.992f,-1.996f,-45.701f),
            _=>null
        };
        return feet is {} player && site is {} target && System.Numerics.Vector3.DistanceSquared(player,target)<=36;
    }

    internal bool RecruitmentTrial { get; init; }
    private bool RecruitmentSite(string action,JsonObject m)
    {
        if (!RecruitmentTrial || CurrentTerritory?.Invoke() is not {} zone ||
            (TownPosition?.Invoke() ?? FieldPosition?.Invoke()) is not {} feet ||
            (bool?)m["cancelled"]==true || (int?)m["result"]!=1 || m["seq"]==null || m["scene"]==null ||
            (int?)m["eventItem"] is not (null or 0) || (int?)m["eobj"] is not (null or 0)) return false;
        int I(string k)=>(int?)m[k]??0;
        int seq=I("seq");
        if (action!=(seq switch {0=>"accept",255=>"complete",_=>"talk"}) ||
            (seq==255 && (int?)m["choice"]!=-1)) return false;
        return QuestRules.RecruitmentSite(seq,I("npc"),I("instance"),zone,I("scene"),feet) &&
            (seq==0 || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==66993 && e.Seq==seq));
    }

    internal bool UnrestTrial { get; init; }
    private static readonly System.Numerics.Vector3 UnrestReceiver=new(187.569f,-1f,-302.911f);
    private bool UnrestNear(int zone,System.Numerics.Vector3 site) => UnrestTrial && QuestRules.UnrestEnabled &&
        CurrentTerritory?.Invoke()==zone && InquiryFeet(zone) is {} feet &&
        System.Numerics.Vector3.DistanceSquared(feet,site)<=36;

    private bool UnrestSite(string action,JsonObject m)
    {
        if ((bool?)m["cancelled"]==true || (int?)m["result"]!=1 || m["seq"]==null || m["scene"]==null ||
            (int?)m["eventItem"] is not (null or 0) || (int?)m["eobj"] is not (null or 0)) return false;
        int I(string k)=>(int?)m[k]??0;
        int seq=I("seq");
        // Speaker identities in the scene script disambiguate the first visits from repeat hints.
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",0,1008623,4620907,0)=>new(24.895f,6.973f,-80.022f),
            ("talk",1,1008700,4620906,2)=>new(-132.516f,4.074f,-111.922f),
            ("talk",2,1004576,4101490,3)=>new(-141.637f,4.1f,-114.663f),
            ("talk",3,1001484,2464927,4)=>new(93.248f,.341f,-272.572f),
            ("talk",3,1001605,3955852,6)=>new(94.488f,.32f,-272.576f),
            ("talk",4,1006359,4264496,9)=>new(177.219f,-1f,-317.835f),
            ("talk",5,1009049,4841545,13)=>UnrestReceiver,
            ("complete",255,1009049,4841545,16) when (int?)m["choice"] is >=0 and <=3=>UnrestReceiver,
            _=>null
        };
        return site.HasValue && UnrestNear(seq<=2 ? 130 : 141,site.Value) && (action=="accept" ||
            runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==66979 && e.Seq==seq));
    }

    internal bool ContactTrial { get; init; }
    private bool ContactNear(System.Numerics.Vector3 site) => ContactTrial && QuestRules.ContactEnabled &&
        CurrentTerritory?.Invoke()==152 && FieldPosition?.Invoke() is {} feet &&
        System.Numerics.Vector3.DistanceSquared(feet,site)<=36;
    private static readonly System.Numerics.Vector3 ContactReceiver=new(25.66f,-3.682f,209.979f);

    private bool ContactSite(string action,JsonObject m)
    {
        if ((bool?)m["cancelled"]==true || m["seq"]==null || m["scene"]==null ||
            (int?)m["eventItem"] is not (null or 0) || (int?)m["eobj"] is not (null or 0)) return false;
        int I(string k)=>(int?)m[k]??0;
        int seq=I("seq");
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("instance"),I("scene")) switch
        {
            ("accept",0,1000540,2339530,0)=>new(-238.149f,3.544f,283.739f),
            ("talk",1,1006188,4249560,2)=>new(-236.907f,3.544f,283.513f),
            ("talk",2,1000580,1146516,3)=>ContactReceiver,
            ("hand-over",255,1000580,1146516,7) when I("result")==1 &&
                m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1 &&
                m["items"] is JsonArray {Count:2} pair &&
                (int?)pair[0]?["eventItemId"]==2000573 && (int?)pair[0]?["count"]==1 &&
                (int?)pair[1]?["eventItemId"]==2000574 && (int?)pair[1]?["count"]==1=>ContactReceiver,
            ("complete",255,1000580,1146516,9) when (int?)m["choice"] is 0 or 1 or 2=>ContactReceiver,
            _=>null
        };
        return site.HasValue && ContactNear(site.Value) && (action=="accept" ||
            runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==66251 && e.Seq==seq));
    }

    internal bool BeaconTrial { get; init; }
    internal Func<IEnumerable<string>>? BeaconCorpses { get; init; }
    internal Func<string,int,string,bool>? AntelopeDeath { get; init; }

    private bool BeaconSite(int quest,string action,JsonObject m)
    {
        if (!BeaconTrial || !RunService.BeaconEnabled || (quest==66292 && !EventEnemiesOn) ||
            CurrentTerritory?.Invoke()!=(quest==66292 ? 145 : 153) || FieldPosition?.Invoke() is not {} feet ||
            (bool?)m["cancelled"]==true || m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        if (action=="hand-over" && !(I("result")==1 && m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1 &&
            m["items"] is JsonArray {Count:1} items && (int?)items[0]?["eventItemId"]==I("eventItem") &&
            (int?)items[0]?["count"]==(I("eventItem")==2000612 ? 4 : 1))) return false;
        System.Numerics.Vector3? site=(quest,action,seq,I("npc"),I("eobj"),I("instance"),I("scene"),I("eventItem")) switch
        {
            (66292,"accept",0,1006196,0,4250571,0,0)=>new(-63.951f,-20.296f,-5.112f),
            (66292,"interact",1,0,2001965,4269998,2,2000604) when I("result")==1=>new(313.479f,23.193f,-253.566f),
            (66292,"hand-over",255,1006196,0,4250571,4,2000935)=>new(-63.951f,-20.296f,-5.112f),
            (66292,"complete",255,1006196,0,4250571,5,0) when (int?)m["choice"]==-1=>new(-63.951f,-20.296f,-5.112f),
            (66310,"accept",0,1000332,0,2366523,0,0)=>new(207.782f,6.088f,-39.536f),
            (66310,"hand-over",2,1000332,0,2366523,2,2000612)=>new(207.782f,6.088f,-39.536f),
            (66310,"hand-over",3,1000590,0,1146551,4,2000612)=>new(-165.911f,9.869f,-81.315f),
            (66310,"hand-over",255,1006680,0,4255738,6,2000613)=>new(209.308f,6.104f,-39.911f),
            (66310,"complete",255,1006680,0,4255738,7,0) when (int?)m["choice"] is >=0 and <4=>new(209.308f,6.104f,-39.911f),
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36 &&
            (action=="accept" || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==quest && e.Seq==seq));
    }

    internal bool MilkrootTrial { get; init; }
    internal Func<IEnumerable<string>>? MilkrootCorpses { get; init; }

    private bool MilkrootSite(string action,JsonObject m)
    {
        if (!MilkrootTrial || !RunService.MilkrootEnabled || !EventEnemiesOn ||
            CurrentTerritory?.Invoke()!=152 || FieldPosition?.Invoke() is not {} feet ||
            (bool?)m["cancelled"]==true || m["seq"]==null || m["scene"]==null) return false;
        int I(string key)=>(int?)m[key]??0;
        int seq=I("seq");
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("eobj"),I("instance"),I("scene"),I("eventItem")) switch
        {
            ("accept",0,1000540,0,2339530,0,0)=>new(-238.149f,3.544f,283.739f),
            ("talk",1,1000766,0,2332547,2,0)=>new(-485.694f,9.161f,177.203f),
            ("interact",2,0,2001902,4268415,3,2000571) when I("result")==1=>new(-386.648f,-.008f,192.462f),
            ("hand-over",255,1000540,0,2339530,5,2000831) when I("result")==1 &&
                m["raw"] is JsonArray {Count:1} raw && (int?)raw[0]==1 &&
                m["items"] is JsonArray {Count:1} items && (int?)items[0]?["eventItemId"]==2000831 && (int?)items[0]?["count"]==1
                =>new(-238.149f,3.544f,283.739f),
            ("complete",255,1000540,0,2339530,6,0) when (int?)m["choice"]==-1=>new(-238.149f,3.544f,283.739f),
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36 &&
            (action=="accept" || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==66246 && e.Seq==seq));
    }

    internal bool CompanyTrial { get; init; }

    private bool CompanySite(CompanyRescue route,string action,JsonObject m)
    {
        if (!CompanyTrial || !route.Enabled || CurrentTerritory?.Invoke() is not {} zone ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true || m["seq"]==null ||
            (int?)m["eventItem"] is not (null or 0) || (int?)m["eobj"] is not (null or 0)) return false;
        int I(string k)=>(int?)m[k]??0;
        int seq=I("seq");
        if (action=="range") return seq==2 && I("levelRow")==route.Range && zone==route.Zone;
        if (m["scene"]==null || action=="complete" && (int?)m["choice"]!=-1) return false;
        int npc=I("npc"), site=I("instance"), scene=I("scene");
        System.Numerics.Vector3? point=(route.Quest,zone,action,seq,npc,site,scene) switch
        {
            (66216,212,"accept",0,1004884,4148860,0)=>new(38.91f,1.2f,3.489f),
            (66217,212,"accept",0,1004885,4148862,0)=>new(36.463f,1.2f,4.693f),
            (66218,212,"accept",0,1004883,4148861,0)=>new(37.891f,1.2f,4.165f),
            (66216,132,"talk",1,1002394,3975025,1) or (66216,132,"complete",255,1002394,3975025,19)
                =>new(-69.523f,-.501f,-9.976f),
            (66217,128,"talk",1,1002388,4058244,1) or (66217,128,"complete",255,1002388,4058244,20)
                =>new(95.701f,40.25f,74.561f),
            (66218,130,"talk",1,1002391,3643460,1) or (66218,130,"complete",255,1002391,3643460,18)
                =>new(-144.382f,4.1f,-107.22f),
            (_,_, "battle-check" or "battle-enter",2,_,_,_) when (zone,npc,site,scene,I("questBattleId"))==
                (route.Zone,route.Crew,route.Site,route.Prompt,route.Battle)=>route.Quest switch
                {
                    66216=>new(30.329f,8.42f,475.322f),
                    66217=>new(389.242f,78.355f,-349.05f),
                    _=>new(160.79f,54.854f,-45.59f)
                },
            _=>null
        };
        return point.HasValue && System.Numerics.Vector3.DistanceSquared(feet,point.Value)<=36 &&
            (action=="accept" || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==route.Quest && e.Seq==seq));
    }

    internal bool SpeechTrial { get; init; }

    private bool SpeechSite(string action,JsonObject m)
    {
        if (!SpeechTrial || !QuestRules.SpeechEnabled || CurrentTerritory?.Invoke() is not {} zone ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true || m["seq"]==null || m["scene"]==null ||
            (int?)m["eventItem"] is not (null or 0) || action=="complete" && (int?)m["choice"]!=-1) return false;
        int I(string k)=>(int?)m[k]??0;
        int seq=I("seq");
        if (seq==2 && I("result")!=1) return false;
        System.Numerics.Vector3? point=(zone,action,seq,I("npc"),I("eobj"),I("instance"),I("scene")) switch
        {
            (212,"accept",0,1005116,0,4170055,0) or (212,"complete",255,1005122,0,4170056,33)
                =>new(39.315f,1.215f,.823f),
            (140,"talk",1,1003785,0,3985698,2)=>new(-489.803f,21.489f,-381.96f),
            (133,"interact",2,0,2001690,4106969,7)=>new(-49.755f,7.021f,-114.816f),
            (131,"interact",2,0,2001691,4106943,9)=>new(-5.29f,30f,20.681f),
            (129,"talk",2,1001029,0,4054953,10)=>new(9.193f,20.981f,-15.184f),
            _=>null
        };
        // All orders share the same sequence. Credit checks the persistent target set.
        return point.HasValue && System.Numerics.Vector3.DistanceSquared(feet,point.Value)<=36 &&
            (action=="accept" || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==66047 && e.Seq==seq));
    }

    internal bool IfritTrial { get; init; }
    private bool IfritSite(string action,JsonObject m)
    {
        if (!IfritTrial || !QuestBattlePrompt.IfritTrial || CurrentTerritory?.Invoke() is not {} zone ||
            FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true || m["seq"]==null ||
            m["scene"]==null || (int?)m["eventItem"] is not (null or 0) ||
            action=="complete" && (int?)m["choice"]!=-1) return false;
        int I(string k)=>(int?)m[k]??0;
        int seq=I("seq");
        System.Numerics.Vector3? point=(zone,action,seq,I("npc"),I("eobj"),I("instance"),I("scene")) switch
        {
            (212,"accept",0,1005116,0,4170055,0)=>new(39.315f,1.215f,.823f),
            (145,"talk",1,1004584,0,4163974,2)=>new(-360.83f,-55.375f,145.495f),
            (145,"battle-check" or "battle-enter",2,0,2001592,4092602,8) when I("questBattleId")==45=>
                new(-356.685f,-10.397f,-242.506f),
            (146,"talk",3,1005017,0,4154609,14)=>new(-63.15f,-25.228f,-554.62f),
            (145,"talk",5,1005156,0,4184530,40)=>new(-372.724f,-57.08f,151.057f),
            (212,"complete",255,1005012,0,4147225,51)=>new(22.519f,1f,-2.004f),
            _=>null
        };
        return point.HasValue && System.Numerics.Vector3.DistanceSquared(feet,point.Value)<=36 &&
            (action=="accept" || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==65879 && e.Seq==seq));
    }

    internal bool DisguiseTrial { get; init; }

    // The trial uses the first scene in each inferred conversation. Only the current
    // placement in reach can grant credit. RunService checks both equipped slots.
    private bool DisguiseSite(string action,JsonObject m)
    {
        if (!DisguiseTrial || FieldPosition?.Invoke() is not {} feet || CurrentTerritory?.Invoke() is not {} zone ||
            (bool?)m["cancelled"]==true || m["seq"]==null || m["scene"]==null ||
            (int?)m["eobj"] is >0 || (int?)m["eventItem"] is >0 ||
            (action=="complete" && (int?)m["choice"]!=-1)) return false;
        int I(string k)=>(int?)m[k]??0;
        int seq=I("seq");
        System.Numerics.Vector3? point=(zone,action,seq,I("npc"),I("instance"),I("scene")) switch
        {
            (145,"accept",0,1003929,3967311,0)=>new(-378.653f,-55.772f,106.798f),
            (145,"talk",1,1003947,3994670,2)=>new(-369.192f,-57.08f,140.07f),
            (145,"talk",1,1004325,4102245,5)=>new(-402.457f,-57.084f,131.823f),
            (145,"talk",1,1004327,4102248,8)=>new(-412.026f,-48.173f,102.626f),
            (145,"talk",1,1004506,4091628,11)=>new(-416.624f,-54.154f,96.434f),
            (145,"talk",1,1004556,4092796,14)=>new(-394.858f,-57.3f,173.327f),
            (145,"talk",2,1004324,4102241,19)=>new(-377.648f,-55.754f,108.197f),
            (145,"talk",3,1004330,4102255,20)=>new(-221.451f,-30.073f,200.164f),
            (212,"complete",255,1005116,4170055,24)=>new(39.315f,1.215f,.823f),
            _=>null
        };
        return point.HasValue && System.Numerics.Vector3.DistanceSquared(feet,point.Value)<=36 &&
            (action=="accept" || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==66110 && e.Seq==seq));
    }

    internal bool CampRescueTrial { get; init; }
    internal bool LeafletTrial { get; init; }
    private bool CampSite(int q,string action,JsonObject m)
    {
        if (CurrentTerritory?.Invoke()!=145 || FieldPosition?.Invoke() is not {} feet || (bool?)m["cancelled"]==true ||
            (q==66157 ? !CampRescueTrial || !EventEnemiesOn : !LeafletTrial)) return false;
        int I(string k)=>(int?)m[k]??0;
        if (q==66157 && action=="range")
        {
            var offset=feet-new System.Numerics.Vector3(-420.4101f,-.3441f,-278.0606f);
            return I("levelRow")==4102016 && (m["seq"]==null || I("seq")==2) &&
                offset.X*offset.X+offset.Z*offset.Z<=36 && Math.Abs(offset.Y)<=6;
        }
        if (m["scene"]==null || m["seq"]==null || I("eventItem")!=0 ||
            action=="complete" && (m["choice"]==null || I("choice") is <0 or >2) || action=="interact" && I("result")!=1) return false;
        if (action=="hand-over" && (m["raw"] is not JsonArray {Count:1} raw || (int?)raw[0]!=1 ||
            m["items"] is not JsonArray {Count:1} items || items[0] is not JsonObject paper ||
            (int?)paper["eventItemId"]!=2000390 || (int?)paper["count"]!=1)) return false;
        int seq=I("seq");
        System.Numerics.Vector3? position=(q,action,seq,I("npc"),I("eobj"),I("instance"),I("scene")) switch
        {
            (_, "accept",0,1003929,0,3967311,0) or (_, "complete",255,1003929,0,3967311,17)=>new(-378.6526f,-55.7717f,106.7979f),
            (66157,"talk",1,1003976,0,4102003,2)=>new(-549.0232f,4.7876f,-266.7442f),
            (66157,"talk",2,1003975,0,4102002,9)=>new(-418.5407f,-.1878f,-280.3795f),
            (66158,"talk",1,1003977,0,4102113,1) or (66158,"hand-over",3,1003977,0,4102113,6)=>new(-200.2518f,-28.3487f,324.7853f),
            (66158,"interact",2,0,2001410,3975264,2)=>new(-95.1524f,-27.0087f,274.0132f),
            (66158,"hand-over",4,1004323,0,4102116,8)=>new(-444.7088f,-55.5476f,92.0969f),
            (66158,"talk",5,1003978,0,4102115,13)=>new(-442.6743f,-55.7107f,90.9444f),
            _=>null
        };
        return position.HasValue && System.Numerics.Vector3.DistanceSquared(feet,position.Value)<=36 &&
            (action=="accept" || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(e=>e.Quest==q && e.Seq==seq));
    }

    internal bool BurialTrial { get; init; }
    // Two objects occupy the same patch of ground. The keeper also speaks twice.
    // Bind the requested scene to the active stage as well as the actor and position.
    private bool BurialSite(string action,JsonObject m)
    {
        if (!BurialTrial || CurrentTerritory?.Invoke()!=145 || FieldPosition?.Invoke() is not {} feet ||
            (bool?)m["cancelled"]==true || m["seq"]==null || m["scene"]==null) return false;
        int I(string k)=>(int?)m[k]??0;
        int seq=I("seq");
        if (action=="interact" && I("result")!=1 || action=="complete" && m["choice"]==null) return false;
        System.Numerics.Vector3? site=(action,seq,I("npc"),I("eobj"),I("instance"),I("scene"),I("eventItem")) switch
        {
            ("accept",0,1003929,0,3967311,0,0) or ("complete",255,1003929,0,3967311,16,0)=>new(-378.653f,-55.772f,106.798f),
            ("talk",1,1005136,0,4175947,1,0) or ("talk",4,1005136,0,4175947,9,0)=>new(-522.209f,-17.075f,18.997f),
            ("interact",2,0,2001657,4101645,2,2000517)=>new(-541.161f,-5.257f,46.112f),
            ("interact",3,0,2001658,4101646,5,0)=>new(-541.174f,-5.154f,46.063f),
            ("talk",5,1003969,0,4101683,12,0)=>new(-504.936f,-16.22f,-3.689f),
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36 &&
            (action=="accept" || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(x=>x.Quest==66156 && x.Seq==seq));
    }

    internal bool RecoveryTrial { get; init; }
    private bool RecoverySite(string action,int seq,int npc,int instance,int scene)
    {
        if (!RecoveryTrial || !EventEnemiesOn || CurrentTerritory?.Invoke()!=145 || FieldPosition?.Invoke() is not {} feet)
            return false;
        System.Numerics.Vector3? site=(action,seq,npc,instance,scene) switch
        {
            ("accept",0,1003929,3967311,0) or ("hand-over",255,1003929,3967311,19) or
                ("complete",255,1003929,3967311,20)=>new(-378.653f,-55.772f,106.798f),
            ("talk",1,1003942,3975199,0)=>new(-341.8008f,-37.6058f,243.4504f),
            ("talk",1,1003943,3975200,0)=>new(-335.1472f,-37.2144f,242.2197f),
            ("talk",1,1003944,3975201,0)=>new(-335.7137f,-37.3806f,245.3222f),
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36;
    }
    private bool StoneSite(int obj,int instance,int scene)
    {
        if (FieldPosition?.Invoke() is not {} feet) return false;
        System.Numerics.Vector3? site=(obj,instance,scene) switch
        {
            (2001368,3951891,2)=>new(297.566f,62.547f,-194.049f),
            (2001369,3951893,5)=>new(293.019f,63.493f,-236.133f),
            (2001735,4161181,8)=>new(318.346f,63.545f,-200.930f),
            _=>null
        };
        return site.HasValue && System.Numerics.Vector3.DistanceSquared(feet,site.Value)<=36;
    }
    internal Func<IEnumerable<string>>? OreActors { get; init; }
    internal bool ShipPartsTrial { get; init; }
    internal Func<IEnumerable<string>>? ShipPartActors { get; init; }
    internal bool LimsaBetrayalTrial { get; init; }
    // The entire rescue chain stays in Middle La Noscea. Never trust a zone supplied by the request.
    private static bool FarmToolTrade(JsonObject m,int npc)
    {
        static bool Is(JsonNode? node,int expected) =>
            node is JsonValue value && value.TryGetValue<int>(out var n) && n==expected;
        return npc==1002631 && Is(m["seq"],2) &&
            m["items"] is JsonArray {Count:1} items && items[0] is JsonObject row &&
            Is(row["eventItemId"],2000348) && (row["count"] is null || Is(row["count"],3)) &&
            m["raw"] is JsonArray {Count:3 or 4} raw && Is(raw[0],1) && Is(raw[1],2000348) && Is(raw[2],3)
            && (raw.Count==3 || Is(raw[3],0)) &&
            (m["cancelled"] is null || m["cancelled"] is JsonValue flag && flag.TryGetValue<bool>(out var cancelled) && !cancelled);
    }

    private static bool RescueTrade(JsonObject m,int npc)
    {
        static int Int(JsonNode? node) => node is JsonValue v && v.TryGetValue<int>(out var n) ? n : -1;
        int item=(Int(m["seq"]),npc) switch { (5,1002630)=>2000356, (255,1002626)=>2000357, _=>0 };
        if (item==0 || m["items"] is not JsonArray {Count:1} items || items[0] is not JsonObject row ||
            Int(row["eventItemId"])!=item || Int(row["count"])!=1 ||
            m["raw"] is not JsonArray raw || raw.Count is not (1 or 3 or 4) || Int(raw[0])!=1 ||
            (m["cancelled"] is not null && (m["cancelled"] is not JsonValue flag || !flag.TryGetValue<bool>(out var cancelled) || cancelled))) return false;
        // A short confirmation has no item echo. If present, the echo must match the trade.
        return raw.Count==1 || (Int(raw[1])==item && Int(raw[2])==1 && (raw.Count==3 || Int(raw[3])==0));
    }

    internal static bool OutsideRescueZone(bool trial, int quest, string operation, Func<int>? territory) =>
        trial && quest == 66002 && operation is "accept" or "emote" or "talk" or "interact" or "hand-over" or "complete"
        && territory?.Invoke() != 134;
    public Func<int, int, int, int, int, int, QuestOutcome>? StationBattleEnter { get; set; }
    /// <summary>E28 qb-entry-ct9003: quest-op "battle-check" (questId, questBattleId, npc, eobj, instance), side-effect free (StationTrial.BattleCheck);
    /// set together with StationBattleEnter. Without it the op stays "unknown-op".</summary>
    public Func<int, int, int, int, int, QuestOutcome>? StationBattleCheck { get; set; }
    private bool EventEnemiesOn => EventEnemiesEnabled || StationEventEnemies;
    private RunService.FieldStation? nest;
    private long nestAttempt;
    private Func<IEnumerable<string>>? nestActors;
    private bool lighthouseTrial;
    private RunService.FieldStation? lighthouseStation;
    private RunService.FieldTrigger? ignition;
    private long lightAttempt;
    public void AttachNest(string project,Func<IEnumerable<string>> actors,bool lighthouse=false)
    {
        RunService.FieldStation? Current(string owner,string character,int id)
        {
            var s=id switch {65917=>nest,65939 when lighthouse=>lighthouseStation,_=>null};
            return s!=null && s.Owner==owner && s.Character==character && CurrentTerritory?.Invoke()==s.Territory ? s : null;
        }
        runs.AttachStationField(Path.Combine(project,"data/original-client/quests/spawn-groups-e25d.json"),
            Current,
            s=>s==nest ? new(s,2001006,3838947,0,true,true,false,true) : s==lighthouseStation ? ignition : null,
            (s,row)=>s==Current(s.Owner,s.Character,s.Quest)
                ? actors().SingleOrDefault(id=>id.StartsWith($"qq{s.Quest}.{s.Stage}.{row}.",StringComparison.Ordinal)) : null,true);
        nestActors=actors;
        lighthouseTrial=lighthouse;
    }

    private QuestOutcome ShipAction(JsonObject m,string name)
    {
        QuestOutcome Deny()=>new(name,65951,false,"invalid-ship-receipt",null,false,false,null,[]);
        int I(string key)=>(int?)m[key]??0;
        if (!EventEnemiesOn || FieldPosition?.Invoke() is not { } feet || (bool?)m["cancelled"]==true)
            return Deny();
        bool Near(System.Numerics.Vector3 site)=>System.Numerics.Vector3.DistanceSquared(feet,site)<=36;
        if (name=="interact" && I("seq")==2 && I("npc")==0 && I("action")==0 && I("eventItem")==0 &&
            ((I("eobj"),I("instance")) switch {
                (2000769,3781818)=>Near(new(-145.0947f,1.072f,709.1324f)),
                (2000770,3781824)=>Near(new(-185.6821f,-.1174f,694.6738f)),
                (2000771,3781825)=>Near(new(-168.8411f,1.9741f,659.327f)),
                _=>false }))
            return runs.QuestInteract(op("ship-click"),65951,I("eobj"),I("instance"),0,0);
        if (name=="hand-over" && I("seq")==3 && I("npc")==1002456 && I("instance")==3781814 &&
            Near(new(-94.865f,2.371f,734.303f)) && m["items"] is JsonArray { Count:3 } items)
            return runs.QuestShipPartsTurnIn(op("ship-turn-in"),I("npc"),I("scene"),I("result"),
                items.Select(x=>(int?)x?["eventItemId"]??0).ToArray(),items.Select(x=>(int?)x?["count"]??0).ToArray(),false);
        return Deny();
    }

    // SubSea106. The cage and fuse overlap; only their distinct placements and the stage identify the action.
    private QuestOutcome LighthouseAction(JsonObject m,string name)
    {
        QuestOutcome Deny(string reason)=>new(name,65939,false,reason,null,false,false,null,[]);
        int I(string k)=>(int?)m[k]??0;
        int stage=I("seq");
        if (!EventEnemiesOn || CurrentTerritory?.Invoke()!=138 || FieldPosition?.Invoke() is not { } feet ||
            I("result")!=1 || (bool?)m["cancelled"]==true) return Deny("lighthouse-unconfirmed");
        var request=op("quest-lighthouse");
        var entry=runs.GetQuestSnapshot(request).Active.SingleOrDefault(e=>e.Quest==65939);
        if(entry==null || stage!=entry.Seq) return Deny("wrong-lighthouse-stage");
        bool Near(System.Numerics.Vector3 site)=>System.Numerics.Vector3.DistanceSquared(feet,site)<=36;
        RunService.FieldStation Next()=>new(request.OwnerId,request.CharacterId,65939,++lightAttempt,stage,138);
        if (name=="interact" && stage==2 && I("scene")==2 && I("eobj")==2001260 && I("instance")==3929792 &&
            I("eventItem")==2000343 && I("npc")==0 && Near(new(602.5024f,28.9768f,361.0436f)) &&
            entry.Counters.GetValueOrDefault("UI8BH")==1)
        {
            lighthouseStation=Next();
            ignition=null;
            return runs.StationPlaceCage(op("quest-cage"),new(lighthouseStation,2001260,3929792,2000343,1,true,true,true,false));
        }
        if (name=="interact" && stage==3 && I("scene")==9 && I("eobj")==2001261 && I("instance")==3929797 &&
            I("eventItem")==0 && I("npc")==0 && Near(new(602.5206f,28.997f,361.0662f)) &&
            entry.Counters.GetValueOrDefault("UI8AL")==0 && entry.Counters.GetValueOrDefault("UI8BH")==0 &&
            entry.Counters.GetValueOrDefault("UI8BL")==0)
        {
            if (ignition!=null) return Deny("fuse-already-lit");
            lighthouseStation=Next();
            ignition=new(lighthouseStation,2001261,3929797,3,true,true,false,true);
            return new(name,65939,true,null,entry,false,false,null,[],entry.Slot);
        }
        if (name=="hand-over" && stage==4 && I("scene")==11 && I("npc")==1003246 && I("instance")==3921240 &&
            I("eobj")==0 && Near(new(443.2539f,14.6452f,452.8686f)) &&
            Environment.GetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER")=="1" &&
            m["items"] is JsonArray {Count:1} items && items[0] is JsonObject item &&
            (int?)item["eventItemId"]==2000344 && (int?)item["count"]==1 &&
            entry.Counters.GetValueOrDefault("UI8BL")==1)
        {
            lighthouseStation=Next();
            return runs.StationTradeItem(op("quest-lighthouse-trade"),
                new(lighthouseStation,1003246,3921240,5,11,2000344,1,1,false,true,1,false,true));
        }
        return Deny("wrong-lighthouse-action");
    }

    private QuestOutcome InspectNest(int obj,int site)
    {
        QuestOutcome Deny(string reason)=>new("interact",65917,false,reason,null,false,false,null,[]);
        if (!EventEnemiesOn || nestActors==null || CurrentTerritory?.Invoke()!=148 ||
            (obj,site)!=(2001006,3838947) || FieldPosition?.Invoke() is not { } feet ||
            !(System.Numerics.Vector3.DistanceSquared(feet,new(99.678f,-15.718f,193.019f))<=36))
            return Deny("wrong-nest-site");
        var request=op("quest-nest");
        var entry=runs.GetQuestSnapshot(request).Active.SingleOrDefault(e=>e.Quest==65917);
        if(entry is not {Seq:1}) return Deny("nest-inactive");
        nest??=new(request.OwnerId,request.CharacterId,65917,++nestAttempt,1,148);
        return new("interact",65917,true,null,entry,false,false,null,[],entry.Slot);
    }

    public void RefreshSpawns()
    {
        if ((!EventEnemiesOn && !ExpansionPatrol && Batch==null) || setQuestSpawns is null) return;
        try
        {
            var rows = runs.QuestFieldSpawns(op("quest-field-spawns"));
            if (!EventEnemiesOn) rows.RemoveAll(row=>row.QuestId!=67128 &&
                !(row.TriggerPosition.HasValue && Batch?.Contains(row.QuestId)==true));
            setQuestSpawns(JobEvents?.Filter(rows) ?? rows);
        }
        catch (Exception e) { say("quests: spawn sync failed: " + Code(e)); }
    }
    public static bool TryEventIdentity(string? id, out int quest, out int seq, out int level)
    {
        quest = seq = level = 0;
        if (id is null || !id.StartsWith("qq", StringComparison.Ordinal)) return false;
        var parts = id[2..].Split('.');
        return parts.Length == 4 && int.TryParse(parts[0], out quest) && quest > 0 && int.TryParse(parts[1], out seq) && seq is >= 0 and <= 255
            && int.TryParse(parts[2], out level) && level > 0 && long.TryParse(parts[3], out var instance) && instance > 0;
    }
    private readonly HashSet<string> killKeys = new(StringComparer.Ordinal);

    private static object Slot(SlotChange c) => CosmeticFields.Slot(c);
    private static object Entry(QuestEntry e) => e.BatchSeen is { Length: >0 }
        ? new { slot=e.Slot, quest=e.Quest, seq=e.Seq, flags=e.Flags, acceptJob=e.AcceptJob, vars=e.Vars,
            counters=e.Counters, reportEmoteConfirmed=e.ReportEmoteConfirmed, batchSeen=e.BatchSeen }
        : e.Quest==67128
        ? new { slot=e.Slot, quest=e.Quest, seq=e.Seq, flags=e.Flags, acceptJob=e.AcceptJob, vars=e.Vars,
            counters=e.Counters, reportEmoteConfirmed=e.ReportEmoteConfirmed, patrolMask=e.PatrolMask }
        : e.Quest==69412 && QuestRules.DawnEnabled ||
        e.ReportTradeConfirmed==1000972 && e.Quest is 66225 or 66226 ||
        (e.Quest is 66003 or 65938) && TradeMulti.On ||
        e.Quest==65610 && RunService.StrikeEnabled ||
        e.Quest==66894 && RunService.ScoutsEnabled ||
        e.Quest==66335 && RunService.JoinEnabled ||
        e.Quest==66336 && RunService.ManorEnabled || e.Quest==66323 && RunService.FloatingEnabled ||
        e.Quest==66898 && QuestRules.UndergroundOn ||
        e.Quest==65962 && QuestRules.BanquetEnabled(e.Quest) ||
        e.Quest==66312 && RunService.AmbushEnabled ||
        e.Quest is 66292 or 66310 && RunService.BeaconEnabled ||
        e.Quest==66280 && RunService.SylphLetterEnabled || e.Quest==66279 && RunService.TotoEnabled || e.Quest is 69397 or 66273 && QuestRules.WineOn ||
        e.Quest==69396 && QuestRules.KeepsakeOn || e.Quest==65808 && QuestRules.ExchangeOn || e.Quest==66246 && RunService.MilkrootEnabled ||
        e.Quest==66251 && QuestRules.ContactEnabled || e.Quest==69394 && QuestRules.MushroomsEnabled ||
        e.Quest==66255 && RunService.SupplyEnabled
        ? new { slot=e.Slot, quest=e.Quest, seq=e.Seq, flags=e.Flags, acceptJob=e.AcceptJob, vars=e.Vars,
            counters=e.Counters, reportEmoteConfirmed=e.ReportEmoteConfirmed, reportTradeConfirmed=e.ReportTradeConfirmed }
        : new { slot = e.Slot, quest = e.Quest, seq = e.Seq, flags = e.Flags, acceptJob = e.AcceptJob, vars = e.Vars, counters = e.Counters, reportEmoteConfirmed = e.ReportEmoteConfirmed };

    private object State(QuestSnapshot s)
    {
        var active = s.Active.Select(Entry).ToArray();
        var classBlocked = runs.QuestClassBlocks(op("quest-offer-classes"), s);
        if (Batch != null)
            return new { type = "quest-state", active, completed = s.Completed, attuned = s.Attuned, level = s.Level,
                job = s.Job, jobId = s.JobId, classBlocked, dutyClears = runs.DutyClearSnapshot(op("batch-clears")).ToArray(),
                artisanEligible = runs.Catalog.Artisans != null && Environment.GetEnvironmentVariable("OF_DOH_INTRO") == "1"
                    ? runs.ArtisanEligible(op("artisan-eligibility")) : null };
        if (runs.Catalog.Artisans != null && Environment.GetEnvironmentVariable("OF_DOH_INTRO") == "1")
            return new { type = "quest-state", active, completed = s.Completed, attuned = s.Attuned, level = s.Level,
                job = s.Job, jobId = s.JobId, classBlocked, artisanEligible = runs.ArtisanEligible(op("artisan-eligibility")) };
        return new { type = "quest-state", active, completed = s.Completed, attuned = s.Attuned, level = s.Level, job = s.Job, jobId = s.JobId, classBlocked };
    }

    public object Sync()
    {
        try { RefreshSpawns(); return State(runs.GetQuestSnapshot(op("quest-sync"))); }
        catch (Exception e) { var code = Code(e); say("quests: sync failed: " + code); return EmptyState(code); }
    }

    private static string Code(Exception e) => e is RuleException r ? r.Code : "internal-error";

    /// <summary>The answer when the rules host has no quest data attached (data files not copied, OF_NO_QUESTS=1): an empty log, so the front still builds its NPC flow.</summary>
    public static object EmptyState(string? error = null) => error is null
        ? new { type = "quest-state", active = Array.Empty<object>(), completed = Array.Empty<int>(), attuned = Array.Empty<int>(), level = 1, job = "", jobId = 0 }
        : new { type = "quest-state", active = Array.Empty<object>(), completed = Array.Empty<int>(), attuned = Array.Empty<int>(), level = 1, job = "", jobId = 0, error };

    /// <summary>The refusal for quest-op / shop-op / aetheryte-op when no quest data is attached, so the client never waits inside an open event.</summary>
    public static object? NotAttached(JsonObject m)
    {
        var ctx = (long?)m["ctx"] ?? 0;
        return (string?)m["type"] switch
        {
            "quest-op" => new { type = "quest-result", ctx, op = (string?)m["op"] ?? "", questId = (int?)m["questId"] ?? 0, accepted = false, reason = "quests-not-attached" },
            "shop-op" => new { type = "shop-result", ctx, op = (string?)m["op"] ?? "", accepted = false, reason = "quests-not-attached", shopId = (int?)m["shopId"] ?? 0, item = 0, qty = (int?)m["qty"] ?? 0, total = 0L, changed = Array.Empty<object>(), gil = 0L },
            "aetheryte-op" => new { type = "aetheryte-result", ctx, accepted = false, reason = "quests-not-attached", newlyAttuned = false, id = (int?)m["id"] ?? 0 },
            _ => null
        };
    }

    /// <summary>Handles quest-op, shop-op, aetheryte-op and quest-grant. Returns the answer message, or null for an unknown type.</summary>
    public object? Handle(JsonObject m) => HandleCore(m,null);

    // One event item only. Scene metadata describes candidates, not the selected item.
    // This report trades three units of a single event item before selection of a reward.
    // Never extend the one-item receipt shape, or accept inventory indices in its place.
    internal static QuestRules.EventItemReceipt? ReadSupplyParcel(JsonObject m)
    {
        static bool Is(JsonNode? n, int value) => n is JsonValue v && v.TryGetValue<int>(out var i) && i==value;
        if (!Is(m["questId"],67121) || !Is(m["seq"],255) || !Is(m["result"],1) || !Is(m["scene"],6) ||
            m["scenes"] is not JsonArray {Count:2} scenes || !Is(scenes[0],5) || !Is(scenes[1],6) ||
            m["raw"] is not JsonArray {Count:4} a || !Is(a[0],1) || !Is(a[1],2001572) || !Is(a[2],3) || !Is(a[3],0) ||
            m["items"] is not JsonArray {Count:1} items || items[0] is not JsonObject {Count:2} item ||
            !Is(item["eventItemId"],2001572) || !Is(item["count"],3) || m["cancelled"]!=null ||
            m["slot"]!=null || m["slots"]!=null || m["container"]!=null || m["inventory"]!=null ||
            m["eventItem"]!=null || m["quantity"]!=null) return null;
        return new(255,2001572,3);
    }

    // Work/e28/live3.md, F34478: six values before the two-value quest tail is removed.
    internal static QuestRules.EventItemReceipt? ReadEventItem(JsonObject m)
    {
        static int Read(JsonNode? n) => n is JsonValue v && v.TryGetValue<int>(out var i) ? i : -1;
        if (m["raw"] is not JsonArray {Count:4} a || Read(a[0])!=1 || Read(a[3])!=0 ||
            m["cancelled"]!=null || m["slot"]!=null || m["container"]!=null ||
            m["slots"]!=null || m["inventory"]!=null || m["quantity"]!=null && Read(m["quantity"])!=1 ||
            m["result"]!=null && Read(m["result"])!=1 || m["eventItem"]!=null && Read(m["eventItem"])!=Read(a[1]))
            return null;
        var id=Read(a[1]);
        if (Read(a[2])!=1 || m["items"] is not JsonArray descriptors ||
            descriptors.Count is <1 or >2 || descriptors.Any(x=>x is not JsonObject || x["count"]!=null && Read(x["count"])!=1))
            return null;
        var ids=descriptors.Select(x=>Read(x!["eventItemId"])).ToArray();
        // Both copies of the same descriptor refer to a single event item in these two scenes.
        // Never add their quantities or accept that shape for any other task.
        bool matches = Read(m["questId"]) switch
        {
            65839 => ids.SequenceEqual([2000199,2000238]),
            65864 => id==2000368 && ids.SequenceEqual([id,id]),
            66225 => id==2000520 && ids.SequenceEqual([id,id]),
            _ => ids.SequenceEqual([id])
        };
        if (!matches) return null;
        return new(Read(m["seq"]),id,1);
    }

    internal object? OnDutyAward(int cfc,DutySession? session) => HandleCore(new JsonObject
        {["type"]="quest-op",["ctx"]=0L,["op"]="duty-cleared",["cfcId"]=cfc},session);

    private object? HandleCore(JsonObject m,DutySession? session)
    {
        var type = (string?)m["type"] ?? "";
        long ctx = 0; var name = "";
        int I(string k) => (int?)m[k] ?? 0;
        try
        {
            ctx = (long?)m["ctx"] ?? 0; name = (string?)m["op"] ?? "";
            switch (type)
            {
                case "quest-op":
                {
                    var q = I("questId"); var npc = I("npc");
                    if (name=="wait-begin")
                        return Batch?.BeginWait(runs,op,ctx,q,m) ?? new {type="quest-result",ctx,op=name,questId=q,accepted=false,reason="batch-unavailable"};
                    if (name=="hw-begin")
                        return HwJobs?.Begin(ctx,q,m) ?? new {type="quest-result",ctx,op=name,questId=q,accepted=false,reason="hw-disabled"};
                    var o = name switch
                    {
                        _ when HwJobs is {} hw && HwJobRoutes.Owns(q) => hw.Dispatch(q,name,m),
                        _ when Batch is {} batch && batch.Contains(q) => batch.Dispatch(runs,op,q,name,m),
                        _ when q==66897 => LeviathanAction(name,m),
                        "duty-cleared" when I("cfcId")==72 && runs.LeviathanRouteReady && LeviathanAt!=null &&
                            CurrentTerritory?.Invoke()==281 && session is {Phase:DutyPhase.Cleared,LeviathanFieldCleared:true,
                                Duty:{Cfc:72,Territory:281,InstanceContentRow:20017,TotalPlayers:8}} =>
                            runs.LeviathanClear(op("leviathan-clear"),session,281,session.Instance),
                        "duty-cleared" when I("cfcId")==72 =>
                            new QuestOutcome(name,q,false,"leviathan-duty-unavailable",null,false,false,null,[]),
                        _ when q==66726 => MoogleAction(name,m),
                        "duty-cleared" when I("cfcId")==66 && QuestRules.MoogleTrial && MoogleEscortReady &&
                            CurrentTerritory?.Invoke()==1067 && session is {Phase:DutyPhase.Cleared,
                                Duty:{Cfc:66,Territory:1067,InstanceContentRow:20011,TotalPlayers:8},MoogleFieldCleared:true} =>
                            runs.MoogleClear(op("moogle-clear"),session,1067,session.Instance),
                        "duty-cleared" when I("cfcId")==66 =>
                            new QuestOutcome(name,q,false,"moogle-duty-unavailable",null,false,false,null,[]),
                        _ when QuestRules.IsDawnQuest(q) && QuestRules.DawnRequested && name!="abandon" && !DawnSite(q,name,m) =>
                            new QuestOutcome(name,q,false,"invalid-dawn-site",null,false,false,null,[]),
                        "hand-over" when q==69412 && QuestRules.DawnRequested =>
                            runs.QuestHandOver(op("quest-hand-over"),q,npc,new QuestRules.EventItemReceipt(I("seq"),I("eventItem"),1)),
                        "talk" when q is 69412 or 69413 or 66725 && QuestRules.DawnRequested =>
                            runs.QuestTalk(op("quest-talk"),q,npc,I("seq")),
                        // Check both the client interaction and the host's own position before routing the op.
                        _ when q==70057 && name is not ("abandon" or "battle-result") && ArchonError(name,m) is {} archonError =>
                            new QuestOutcome(name,q,false,archonError,null,false,false,null,[]),
                        "duty-cleared" when I("cfcId")==77 && QuestRules.ThunderTrial && CurrentTerritory?.Invoke()==374 &&
                            session is {Phase:DutyPhase.Cleared,Duty.Cfc:77,Duty.Territory:374,ThunderFieldCleared:true} =>
                            runs.ThunderClear(op("thunder-clear"),session,374,session.Instance),
                        "duty-cleared" when I("cfcId")==77 =>
                            new QuestOutcome(name,q,false,"director-result-required",null,false,false,null,[]),
                        _ when q==69421 && name!="abandon" && !ThunderSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-thunder-site",null,false,false,null,[]),
                        "range" when q==69421 =>
                            runs.QuestRange(op("quest-range"),q,I("levelRow"),CurrentTerritory?.Invoke()??0,FieldPosition?.Invoke()),
                        "scene-finished" when q==69421 => runs.ThunderReturn(op("thunder-return"),152),
                        _ when q is 66573 or 69408 or 69409 or 70058 or 66711 &&
                            name!="abandon" && !(q==70058 && name=="battle-result") && !FinaleSite(q,name,m) =>
                            new QuestOutcome(name,q,false,"invalid-finale-site",null,false,false,null,[]),
                        "talk" when q is 70057 or 69421 or 69408 or 69409 or 70058 or 66711 =>
                            runs.QuestTalk(op("quest-talk"),q,npc,I("seq")),
                        // QB59 uses a contest. A talk or a client result cannot prove its outcome.
                        _ when q == QuestContest.Quest && name != "abandon" && !runs.QuestContestReady =>
                            new QuestOutcome(name,q,false,"qb59-outcome-unavailable",null,false,false,null,[]),
                        _ when q == QuestContest.Quest && name != "abandon" && !ContestSite(name,m) =>
                            new QuestOutcome(name,q,false,"qb59-invalid-site",null,false,false,null,[]),
                        _ when JobEvents is { } jobs && jobs.Handles(q) => jobs.Handle(op, q, name, m),
                        _ when ArtisanHandIns is { } deliveries && deliveries.Handles(q, name) =>
                            deliveries.Handle(op, q, name, m),
                        _ when name!="abandon" && ExpansionGate?.Invoke(q,name,m)==false =>
                            new QuestOutcome(name,q,false,"invalid-expansion-site",null,false,false,null,[]),
                        _ when name!="abandon" && ExpansionGate==null && (q is 67121 or 67128 or 69546 or 69550 || runs.IsCompiledRoute(q)) =>
                            new QuestOutcome(name,q,false,"missing-expansion-gate",null,false,false,null,[]),
                        "interact" when q==67128 && (EventEnemiesOn || ExpansionPatrol) =>
                            runs.ExpansionPatrolSite(op("patrol-site"),I("eobj"),I("instance")),
                        "complete" when q==67121 && ReadSupplyParcel(m) is {} parcel =>
                            runs.ExpansionSupplyReport(op("supply-report"),npc,I("choice"),parcel),
                        _ when q is 69397 or 66273 && QuestRules.WineOn && name!="abandon" && !WineSite(q,name,m) =>
                            new QuestOutcome(name,q,false,"invalid-wine-site",null,false,false,null,[]),
                        _ when q==69396 && QuestRules.KeepsakeOn && name!="abandon" && !KeepsakeSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-keepsake-site",null,false,false,null,[]),
                        _ when q==69395 && QuestRules.TavernOn && name!="abandon" && !TavernSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-tavern-site",null,false,false,null,[]),
                        "interact" when q==69395 && QuestRules.TavernOn =>
                            runs.TavernUse(op("tavern-use"),npc,I("instance"),I("eventItem")),
                        _ when q is 66280 or 66282 && name!="abandon" && !SylphSite(q,name,m) =>
                            new QuestOutcome(name,q,false,"invalid-sylph-site",null,false,false,null,[]),
                        "scene-finished" when q==66282 => runs.SylphObjective(op("sylph-scene"),name),
                        _ when q==69415 && name!="abandon" && !MissionSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-mission-site",null,false,false,null,[]),
                        _ when q==66883 && name!="abandon" && !InquirySite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-inquiry-site",null,false,false,null,[]),
                        "range" when q==66883 => runs.QuestRange(op("inquiry-range"),q,I("levelRow"),
                            CurrentTerritory?.Invoke() ?? 0,InquiryFeet(131)),
                        "hand-over" when q==66883 => runs.QuestHandOver(op("inquiry-trade"),q,npc,I("eventItem")),
                        _ when q==66898 && QuestRules.UndergroundOn && name!="abandon" && !UndergroundSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-underground-site",null,false,false,null,[]),
                        "hand-over" when q==66898 && QuestRules.UndergroundOn =>
                            runs.QuestHandOver(op("underground-trade"),q,npc,I("eventItem")),
                        _ when q==65618 && name!="abandon" && !ScholarSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-scholar-site",null,false,false,null,[]),
                        "interact" when q==65618 => runs.QuestInteract(op("scholar-wait"),q,I("eobj"),I("instance"),I("eventAction")),
                        "complete" when q==65618 => runs.ScholarReport(op("scholar-report"),npc,I("previousScene"),I("scene"),I("choice")),
                        _ when q==65605 && name!="abandon" && !TraitorSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-traitor-site",null,false,false,null,[]),
                        "interact" when q==65605 => runs.QuestInteract(op("traitor-site"),q,I("eobj"),I("instance"),I("eventAction")),
                        _ when q==65899 && name!="abandon" && !PillarsSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-pillars-site",null,false,false,null,[]),
                        _ when q==65624 && name!="abandon" && !MarshalSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-marshal-site",null,false,false,null,[]),
                        "battle-check" when q==65624 => runs.MarshalCheck(op("marshal-check"),npc,I("instance"),
                            I("scene"),I("questBattleId"),(int)m["raw"]![0]!),
                        "complete" when q==65624 => runs.MarshalReport(op("marshal-report"),npc,I("previousScene"),
                            I("scene"),I("choice"),[(int)m["raw"]![0]!, (int)m["raw"]![1]!]),
                        _ when q==65620 && name!="abandon" && !IceSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-ice-site",null,false,false,null,[]),
                        "talk" when q==65620 && I("seq")==1 => runs.IceTalk(op("ice-talk"),npc,I("previousScene"),I("scene")),
                        "scene-finished" when q==65620 => runs.IceScene(op("ice-scene"),155),
                        _ when q==70127 && name!="abandon" && !BridgeSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-bridge-site",null,false,false,null,[]),
                        "talk" when q==70127 && I("seq")==1 => runs.BridgeStart(op("bridge-start"),npc,true),
                        "scene-finished" when q==70127 => runs.BridgeReturn(op("bridge-return"),155,I("instance"),false),
                        _ when q==65905 && name!="abandon" && !RiftSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-rift-site",null,false,false,null,[]),
                        "scene-finished" when q==65905 && I("seq")==2 => runs.RiftArrival(op("rift-arrival"),351),
                        "scene-finished" when q==65905 => runs.RiftScene(op("rift-return"),351),
                        _ when q==65902 && name!="abandon" && !TowerSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-tower-site",null,false,false,null,[]),
                        "scene-finished" when q==65902 => runs.TowerScene(op("tower-scene"),156),
                        _ when q==65611 && name!="abandon" && !SnowSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-snow-site",null,false,false,null,[]),
                        "scene-finished" when q==65611 => runs.SnowScene(op("snow-scene"),155),
                        _ when q==65614 && name!="abandon" && !CouncilSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-council-site",null,false,false,null,[]),
                        "talk" when q==65614 && I("seq")==3 => runs.CouncilScene(op("council-scene"),npc,
                            I("previousScene"),(int)m["raw"]![0]!,I("scene")),
                        _ when q==65588 && name!="abandon" && !ScribeSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-scribe-site",null,false,false,null,[]),
                        _ when q==66996 && name!="abandon" && !UniformsSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-uniforms-site",null,false,false,null,[]),
                        "hand-over" when q==66996 => runs.QuestHandOver(op("uniform-trade"),q,npc,I("eventItem")),
                        _ when q==66993 && name!="abandon" && !RecruitmentSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-recruitment-site",null,false,false,null,[]),
                        _ when q==66979 && name!="abandon" && !UnrestSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-unrest-site",null,false,false,null,[]),
                        _ when q==66895 && name!="abandon" && !GatesSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-gate-site",null,false,false,null,[]),
                        "range" when q==66895 => runs.Gates(op("gate-range"),name,I("instance")),
                        _ when q==66894 && name!="abandon" && !ScoutsSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-scouts-site",null,false,false,null,[]),
                        "range" when q==66894 => runs.Scouts(op("scouts-range"),name,I("instance")),
                        "talk" or "interact" or "hand-over" when q==66894 =>
                            runs.ScoutAction(op("scout-action"),name,npc,I("instance"),I("eventItem")),
                        _ when q==65610 && name!="abandon" && !StrikeSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-strike-site",null,false,false,null,[]),
                        "range" when q==65610 => runs.Strike(op("strike-range"),name,I("instance")),
                        "interact" when q==65610 => runs.QuestInteract(op("strike-search"),q,I("eobj"),I("instance"),I("eventAction")),
                        "hand-over" when q==65610 => runs.QuestHandOver(op("strike-trade"),q,npc,I("eventItem")),
                        "hand-over" when q==65906 && QuestRules.FlowersOn =>
                            QuestRules.FlowersEnabled && FlowerItem(m) is >0 and var flower
                                ? runs.QuestHandOver(op("flowers-delivery"),q,npc,flower)
                                : new QuestOutcome(name,q,false,"invalid-flowers-delivery",null,false,false,null,[]),
                        _ when q is >=65957 and <=65960 && name!="abandon" && !ForkSite(q,name,m) =>
                            new QuestOutcome(name,q,false,"invalid-fork-site",null,false,false,null,[]),
                        "interact" when q is >=65957 and <=65960 => runs.ForkScene(op("fork-scene"),q,I("eobj"),
                            I("instance"),I("eventAction"),(int?)m["previousScene"]??-1,I("scene")),
                        _ when q is >=67116 and <=67119 && name!="abandon" => HwGatewayOp(q,name,m),
                        _ when q is 65962 or 65963 && name!="abandon" && !BanquetSite(q,name,m) =>
                            new QuestOutcome(name,q,false,"invalid-banquet-site",null,false,false,null,[]),
                        "interact" when q==65962 => runs.BanquetScene(op("banquet-scene"),I("eobj"),I("instance"),
                            I("eventAction"),I("scene")),
                        "hand-over" when q==65962 => runs.QuestHandOver(op("banquet-trade"),q,npc,I("eventItem")),
                        _ when q==65956 && name!="abandon" && !Search65956Site(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-search65956-site",null,false,false,null,[]),
                        "interact" when q==65956 => runs.Search65956Scene(op("search65956-scene"),I("eobj"),I("instance"),
                            I("eventAction"),I("scene")),
                        _ when q==65965 && name!="abandon" && !OathSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-oath-site",null,false,false,null,[]),
                        "interact" when q==65965 => runs.OathScene(op("oath-scene"),I("eobj"),I("instance"),
                            I("previousScene"),I("scene")),
                        _ when q==65901 && name!="abandon" && !CrateSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-crate-site",null,false,false,null,[]),
                        "interact" when q==65901 => runs.QuestInteract(op("crate-search"),q,I("eobj"),I("instance"),I("eventAction")),
                        "hand-over" when q==65901 => runs.CrateTrade(op("crate-delivery"),npc,I("eventItem"),
                            (int)m["items"]![0]!["count"]!,I("previousScene"),I("scene"),(int)m["raw"]![0]!),
                        _ when q==65954 && name!="abandon" && !CrossroadsSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-crossroads-site",null,false,false,null,[]),
                        "range" when q==65954 => runs.Crossroads(op("crossroads-range"),name,I("instance")),
                        _ when q==65904 && name!="abandon" && !InterceptSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-intercept-site",null,false,false,null,[]),
                        "range" when q==65904 => runs.Intercept(op("intercept-range"),name,I("instance")),
                        _ when q==65900 && name!="abandon" && !MarketSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-market-site",null,false,false,null,[]),
                        "talk" when q==65900 && I("seq")==2 => runs.Market(op("market-trigger"),name,I("instance")),
                        "interact" when q==65900 => runs.QuestInteract(op("market-wait"),q,I("eobj"),I("instance"),I("eventAction")),
                        _ when q==65613 && name!="abandon" && !HarriersSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-harriers-site",null,false,false,null,[]),
                        "range" when q==65613 => runs.Harriers(op("harriers-range"),name,I("instance")),
                        "interact" when q==65613 => runs.QuestInteract(op("harriers-search"),q,I("eobj"),I("instance"),I("eventAction")),
                        _ when q==65589 && name!="abandon" && !FourthSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-fourth-site",null,false,false,null,[]),
                        "range" when q==65589 => runs.Fourth(op("fourth-range"),name,I("instance")),
                        _ when q==66995 && name!="abandon" && !FrostSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-frost-site",null,false,false,null,[]),
                        "range" when q==66995 => runs.Frost(op("frost-range"),name,I("instance")),
                        _ when q==69419 && name!="abandon" && !UprisingSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-uprising-site",null,false,false,null,[]),
                        "talk" when q==69419 && I("seq")==1 => runs.Uprising(op("uprising-start"),name,I("instance")),
                        _ when q==66888 && name!="abandon" && !CaravanSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-caravan-site",null,false,false,null,[]),
                        "interact" when q==66888 => runs.Caravan(op("caravan-interact"),name,I("instance")),
                        _ when q==66882 && name!="abandon" && !CrystalTheftSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-theft-site",null,false,false,null,[]),
                        "interact" when q==66882 => runs.CrystalTheft(op("theft-interact"),name,I("instance")),
                        _ when q==66728 && name!="abandon" && !WhiteTrailSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-trail-site",null,false,false,null,[]),
                        "range" when q==66728 => runs.WhiteTrail(op("trail-range"),name,I("instance")),
                        _ when q==69410 && name!="abandon" && !ChaseSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-chase-site",null,false,false,null,[]),
                        "range" when q==69410 => runs.Chase(op("chase-range"),name,I("instance")),
                        _ when (q is 66335 or 66337 || q==66336 && ManorTrial) && name!="abandon" && !JoinSite(q,name,m) =>
                            new QuestOutcome(name,q,false,"invalid-join-site",null,false,false,null,[]),
                        "talk" or "range" when q==66335 => runs.JoinEvidence(op("join-evidence"),name,I("instance")),
                        "scene-finished" when q==66337 => runs.ManorScene(op("manor-scene"),manorClearedAtLogin),
                        _ when (q==66050 || q==66279 && TotoTrial) && name!="abandon" && !TotoSite(q,name,m) =>
                            new QuestOutcome(name,q,false,"invalid-toto-site",null,false,false,null,[]),
                        "scene-finished" when q==66050 => runs.TotoScene(op("toto-scene"),TotoOutsideDuty?.Invoke()==true ? totoClearedAtLogin : null),
                        _ when (q is 66311 or 66314 || q==66312 && AmbushTrial) && name!="abandon" && !AmbushSite(q,name,m) =>
                            new QuestOutcome(name,q,false,"invalid-ambush-site",null,false,false,null,[]),
                        "talk" when (q,I("seq")) is (66311,3) or (66314,1) => runs.Ambush(op("ambush-talk"),q,name,I("instance")),
                        _ when q==69398 && name!="abandon" && !PursuitSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-pursuit-site",null,false,false,null,[]),
                        "talk" when q==69398 && I("seq")==2 => runs.Pursuit(op("pursuit-guard"),name,I("instance")),
                        _ when q is 66322 or 66323 && name!="abandon" && !FloatingSite(q,name,m) =>
                            new QuestOutcome(name,q,false,"invalid-floating-site",null,false,false,null,[]),
                        "interact" when q is 66322 or 66323 && I("seq")==1 =>
                            runs.Floating(op("floating-search"),q,name,I("instance"),I("eventItem")),
                        _ when q==66318 && name!="abandon" && !WilredSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-wilred-site",null,false,false,null,[]),
                        "talk" or "interact" when q==66318 => runs.WilredClue(op("wilred-clue"),name,I("scene")-2,
                            npc==0 ? I("eobj") : npc,I("instance")),
                        _ when q==66260 && name!="abandon" && !ClaxioSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-claxio-site",null,false,false,null,[]),
                        _ when q==66274 && name!="abandon" && !SurveySite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-survey-site",null,false,false,null,[]),
                        "interact" when q==66274 => runs.Survey(op("survey-search"),name,I("instance")),
                        _ when q==66255 && name!="abandon" && !SupplySite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-supply-site",null,false,false,null,[]),
                        "range" when q==66255 => runs.Supply(op("supply-range"),name,I("levelRow")),
                        "interact" when q==66255 => runs.Supply(op("supply-list"),name,I("instance")),
                        _ when q==69394 && name!="abandon" && !MushroomSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-mushroom-site",null,false,false,null,[]),
                        _ when q==66251 && name!="abandon" && !ContactSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-contact-site",null,false,false,null,[]),
                        _ when (q==66292 || q==66310 && BeaconTrial) && name!="abandon" && !BeaconSite(q,name,m) =>
                            new QuestOutcome(name,q,false,"invalid-beacon-site",null,false,false,null,[]),
                        "interact" when q==66292 => runs.Beacon(op("beacon-use"),name,I("instance")),
                        _ when q==66246 && name!="abandon" && !MilkrootSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-milkroot-site",null,false,false,null,[]),
                        "interact" when q==66246 => runs.Milkroot(op("milkroot-use"),name,I("instance")),
                        _ when q==66087 && name is "accept" or "complete" or "hand-over" &&
                            (!QuestBattlePrompt.ShadowTrial || CurrentTerritory?.Invoke()!=(name=="accept"?130:210) ||
                             (bool?)m["cancelled"]==true) =>
                            new QuestOutcome(name,q,false,"shadow-route-unavailable",null,false,false,null,[]),
                        "hand-over" when q==66087 && (I("seq")!=1 || npc!=1004002 || I("instance")!=4094165 ||
                            I("scene")!=4 || m["raw"] is not JsonArray {Count:>0} response38 || (int?)response38[0]!=1 ||
                            m["items"] is not JsonArray {Count:1} letters || letters[0] is not JsonObject letter38 ||
                            (int?)letter38["eventItemId"]!=2000398 || (int?)letter38["count"]!=1) =>
                            new QuestOutcome(name,q,false,"invalid-shadow-letter",null,false,false,null,[]),
                        _ when q==65856 && name is "accept" or "talk" or "hand-over" or "complete" &&
                            (!QuestBattlePrompt.CookieTrial || CurrentTerritory?.Invoke()!=(name=="complete"?130:141)) =>
                            new QuestOutcome(name,q,false,"cookie-route-unavailable",null,false,false,null,[]),
                        "hand-over" when q==65856 && (I("seq")!=2 || (bool?)m["cancelled"]==true ||
                            m["raw"] is not JsonArray {Count:>0} confirm || (int?)confirm[0]!=1 ||
                            m["items"] is not JsonArray {Count:1} cookies || cookies[0] is not JsonObject cookie ||
                            (int?)cookie["eventItemId"]!=2000239 || ((int?)cookie["count"]??1)!=1) =>
                            new QuestOutcome(name,q,false,"invalid-cookie-delivery",null,false,false,null,[]),
                        "hand-over" when q is 65866 or 65868 or 66164 && Reimagined.Runs.QuestVars.On && Reimagined.Runs.QuestVars.SeedOn &&
                            Environment.GetEnvironmentVariable("OF_QUEST_REPORT_TRADE")=="1" &&
                            Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
                            (I("seq")!=255 || (bool?)m["cancelled"]==true ||
                            m["raw"] is not JsonArray {Count:>0} ack || (int?)ack[0]!=1 ||
                            m["items"] is not JsonArray {Count:1} delivery || delivery[0] is not JsonObject parcel ||
                            (int?)parcel["count"]!=1 ||
                            (q,CurrentTerritory?.Invoke(),npc,I("instance"),I("scene"),(int?)parcel["eventItemId"]) is not
                                ((65866,141,1001605,3955852,3,2000377) or (65868,140,1002058,3629823,1,2000381) or
                                 (66164,130,1001353,3146810,1,2000396))) =>
                            new QuestOutcome(name,q,false,"invalid-courier-item",null,false,false,null,[]),
                        _ when q==65808 && QuestRules.ExchangeOn && name!="abandon" && !ExchangeSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-exchange-site-or-item",null,false,false,null,[]),
                        _ when CompanyRescue.For(q) is {} company && name!="abandon" && !CompanySite(company,name,m) =>
                            new QuestOutcome(name,q,false,"invalid-company-site",null,false,false,null,[]),
                        "range" when q is 66216 or 66217 or 66218 =>
                            runs.QuestRange(op("quest-range"),q,I("levelRow"),CurrentTerritory?.Invoke() ?? 0,FieldPosition?.Invoke()),
                        _ when q==66047 && name!="abandon" && !SpeechSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-speech-site",null,false,false,null,[]),
                        _ when q==65879 && name!="abandon" && !IfritSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-ifrit-site",null,false,false,null,[]),
                        _ when q==66110 && name!="abandon" && !DisguiseSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-disguise-site",null,false,false,null,[]),
                        _ when q is 66157 or 66158 && name is "accept" or "talk" or "interact" or "hand-over" or "complete" or "range" &&
                            !CampSite(q,name,m) => new QuestOutcome(name,q,false,"invalid-camp-site",null,false,false,null,[]),
                        "range" when q==66157 => runs.CampRescue(op("camp-range"),name,I("levelRow")),
                        "talk" when q==66157 && npc==1003975 => runs.CampRescue(op("camp-rescue"),name,I("instance")),
                        _ when q==66156 && name is "accept" or "talk" or "complete" or "interact" or "hand-over" &&
                            !BurialSite(name,m) =>
                            new QuestOutcome(name,q,false,"invalid-burial-site",null,false,false,null,[]),
                        _ when q==66154 && name is "accept" or "talk" or "complete" or "interact" or "hand-over" &&
                            ((bool?)m["cancelled"]==true || I("eobj")!=0 ||
                                !RecoverySite(name,I("seq"),npc,I("instance"),I("scene"))) =>
                            new QuestOutcome(name,q,false,"invalid-recovery-site",null,false,false,null,[]),
                        "talk" when q==66154 => runs.RecoverSite(op("recover-site"),npc,I("instance")),
                        "hand-over" when q==66154 && (m["raw"] is not JsonArray {Count:>0} receipt54 ||
                            (int?)receipt54[0]!=1 || m["items"] is not JsonArray {Count:1} items54 ||
                            items54[0] is not JsonObject body54 || (int?)body54["eventItemId"]!=2000399 ||
                            (int?)body54["count"]!=3) =>
                            new QuestOutcome(name,q,false,"invalid-recovery-trade",null,false,false,null,[]),
                        _ when q==66039 && name is "accept" or "complete" or "interact" or "hand-over" &&
                            (!StoneTrial || !EventEnemiesOn || CurrentTerritory?.Invoke()!=140 || (bool?)m["cancelled"]==true) =>
                            new QuestOutcome(name,q,false,"stone-route-unavailable",null,false,false,null,[]),
                        "interact" when q==66039 && (npc!=0 || I("seq")!=1 || !StoneSite(I("eobj"),I("instance"),I("scene"))) =>
                            new QuestOutcome(name,q,false,"invalid-stone-site",null,false,false,null,[]),
                        "hand-over" when q==66039 && (I("seq")!=255 || npc!=1002061 || I("instance")!=3629834 ||
                            I("scene")!=10 || m["raw"] is not JsonArray {Count:>0} receipt || (int?)receipt[0]!=1 ||
                            m["items"] is not JsonArray {Count:1} stones || stones[0] is not JsonObject stone ||
                            (int?)stone["eventItemId"]!=2000369 || (int?)stone["count"]!=3) =>
                            new QuestOutcome(name,q,false,"invalid-stone-trade",null,false,false,null,[]),
                        _ when q==65843 && OreTrial && name is "accept" or "complete" or "interact" &&
                            CurrentTerritory?.Invoke()!=141 =>
                            new QuestOutcome(name,q,false,"wrong-ore-zone",null,false,false,null,[]),
                        "interact" when q==65843 && OreTrial && (!EventEnemiesOn || npc!=0 || I("seq")!=1 ||
                            I("scene")!=1 || I("result")!=1 || (bool?)m["cancelled"]==true ||
                            FieldPosition?.Invoke() is not { } feetOre ||
                            !(System.Numerics.Vector3.DistanceSquared(feetOre,new(25.6908f,13.1063f,47.829f))<=36)) =>
                            new QuestOutcome(name,q,false,"invalid-ore-placement",null,false,false,null,[]),
                        _ when q==65951 && ShipPartsTrial && name is "accept" or "talk" or "complete" or "interact" or "hand-over" &&
                            CurrentTerritory?.Invoke()!=135 =>
                            new QuestOutcome(name,q,false,"wrong-ship-zone",null,false,false,null,[]),
                        "interact" or "hand-over" when q==65951 && ShipPartsTrial => ShipAction(m,name),
                        _ when q==65939 && lighthouseTrial && name is "accept" or "talk" or "complete" &&
                            CurrentTerritory?.Invoke()!=(name=="complete" ? 128 : 138) =>
                            new QuestOutcome(name,q,false,"wrong-lighthouse-zone",null,false,false,null,[]),
                        "complete" when (q is 65949 or 66210 or 66045 or 66155 || q==65939 && lighthouseTrial) &&
                            (m["choice"] is not JsonValue selected || !selected.TryGetValue<int>(out _)) =>
                            new QuestOutcome(name,q,false,q switch {
                                66210=>"missing-sea-work-choice",65949=>"missing-shipyard-choice",
                                65939=>"missing-lighthouse-choice",_=>"missing-camp-choice"},null,false,false,null,[]),
                        "interact" or "hand-over" when q==65939 && lighthouseTrial => LighthouseAction(m,name),
                        _ when q==66196 && name is "accept" or "talk" or "complete" &&
                            ((bool?)m["cancelled"]==true || (name,I("seq"),CurrentTerritory?.Invoke(),npc,I("instance"),I("scene")) is not
                             (("accept",0,130,1001353,3146810,0) or ("talk",1,130,1004621,4088929,2) or
                              ("talk",2,140,1002285,3921235,3) or ("complete",255,130,1001353,3146810,13))) =>
                            new QuestOutcome(name,q,false,"wrong-copperbell-route",null,false,false,null,[]),
                        _ when q==66213 && name is "accept" or "talk" or "complete" &&
                            ((bool?)m["cancelled"]==true || (name,I("seq"),CurrentTerritory?.Invoke(),npc,I("instance"),I("scene")) is not
                             (("accept",0,132,1000100,1140490,0) or ("talk",1,148,1004612,4084697,2) or
                              ("complete",255,132,1000100,1140490,14))) =>
                            new QuestOutcome(name,q,false,"wrong-tam-tara-route",null,false,false,null,[]),
                        _ when q==65781 && name is "accept" or "talk" or "complete" &&
                            ((bool?)m["cancelled"]==true || (name,I("seq"),CurrentTerritory?.Invoke(),npc,I("instance"),I("scene")) is not
                             (("accept",0,128,1000972,1673081,0) or ("talk",1,129,1003621,4203677,2) or
                              ("talk",2,138,1017075,6238941,3) or ("talk",3,138,1004472,4082815,5) or
                              ("complete",255,128,1000972,1673081,21))) =>
                            new QuestOutcome(name,q,false,"wrong-sastasha-route",null,false,false,null,[]),
                        _ when q==66064 && name is "accept" or "talk" or "hand-over" or "complete" &&
                            ((bool?)m["cancelled"]==true || CurrentTerritory?.Invoke()!=(npc switch {
                                1004004 or 1001353 or 1004433=>130,1002693 or 1002695=>128,1001029=>129,
                                1002830=>132,1000460=>133,_=>-1})) =>
                            new QuestOutcome(name,q,false,"wrong-envoy-zone-or-cancelled",null,false,false,null,[]),
                        "hand-over" when q==66064 && (m["raw"] is not JsonArray {Count:1} raw64 || (int?)raw64[0]!=1 ||
                            m["items"] is not JsonArray {Count:1} letters64 || letters64[0] is not JsonObject letter64 ||
                            (int?)letter64["count"]!=1 ||
                            (I("seq"),npc,I("instance"),I("scene"),(int?)letter64["eventItemId"]) is not
                                ((5,1001029,4054953,16,2000445) or (255,1000460,3854439,42,2000446))) =>
                            new QuestOutcome(name,q,false,"wrong-envoy-letter",null,false,false,null,[]),
                        _ when q==66082 && name is "accept" or "talk" or "hand-over" or "complete" &&
                            CurrentTerritory?.Invoke()!=(npc switch {
                                1002694=>198,1000972 or 1002695=>128,1002830 or 1000106=>132,1000460=>133,
                                1004336=>130,1001821=>131,_=>-1}) =>
                            new QuestOutcome(name,q,false,"wrong-envoy-zone",null,false,false,null,[]),
                        "hand-over" when q==66082 && (m["raw"] is not JsonArray {Count:1} raw || (int?)raw[0]!=1 ||
                            (bool?)m["cancelled"]==true || m["items"] is not JsonArray {Count:1} letters82 ||
                            letters82[0] is not JsonObject letter82 || ((int?)letter82["count"]??1)!=1 ||
                            (I("seq"),npc,(int?)letter82["eventItemId"]) is not ((5,1000460,2000458) or (255,1001821,2000459))) =>
                            new QuestOutcome(name,q,false,"wrong-envoy-letter",null,false,false,null,[]),
                        _ when q==66081 && name is "accept" or "talk" or "complete" &&
                            CurrentTerritory?.Invoke()!=(name switch {"accept"=>128,"talk"=>129,_=>198}) =>
                            new QuestOutcome(name,q,false,"wrong-dinner-zone",null,false,false,null,[]),
                        _ when q==66080 && name is "accept" or "hand-over" or "complete" or "battle-check" or "battle-enter" &&
                            CurrentTerritory?.Invoke()!=(name is "battle-check" or "battle-enter" ? 138 : 128) =>
                            new QuestOutcome(name,q,false,"wrong-swiftperch-zone",null,false,false,null,[]),
                        "hand-over" when q==66080 && (I("seq")!=1 || I("npc")!=1003282 || I("instance")!=4102426 ||
                            I("eobj")!=0 || I("scene")!=2 || I("result")!=1 || (bool?)m["cancelled"]==true ||
                            m["items"] is not JsonArray {Count:1} letters || letters[0] is not JsonObject letter ||
                            (int?)letter["eventItemId"]!=2000519 || (int?)letter["count"]!=1) =>
                            new QuestOutcome(name,q,false,"invalid-swiftperch-letter",null,false,false,null,[]),
                        _ when q==65950 && name is "accept" or "talk" or "battle-enter" or "battle-check" or "complete"
                            && CurrentTerritory?.Invoke()!=135 =>
                            new QuestOutcome(name,q,false,"wrong-shipyard-zone",null,false,false,null,[]),
                        _ when LimsaBetrayalTrial && q==66005 && name is "accept" or "talk" or "battle-enter" or "battle-check" or "complete"
                            && CurrentTerritory?.Invoke() != (name=="complete" ? 128 : 134) =>
                            new QuestOutcome(name,q,false,"wrong-betrayal-zone",null,false,false,null,[]),
                        _ when OutsideRescueZone(LimsaRescueTrial, q, name, CurrentTerritory) =>
                            new QuestOutcome(name, q, false, "wrong-rescue-zone", null, false, false, null, []),
                        "hand-over" when q==66004 && StationTurnIn.LimsaTools &&
                            (CurrentTerritory?.Invoke()!=134 || !FarmToolTrade(m,npc)) =>
                            new QuestOutcome(name,q,false,"invalid-farm-tools",null,false,false,null,[]),
                        "hand-over" when q==66002 && LimsaRescueTrial && !RescueTrade(m,npc) =>
                            new QuestOutcome(name,q,false,"invalid-rescue-trade",null,false,false,null,[]),
                        "abandon" when EventEnemiesOn || (q is 67121 or 67128 or 69546 or 69550 || runs.IsCompiledRoute(q)) && ExpansionGate!=null => runs.QuestAbandon(op("quest-abandon"), q),
                        // E26-stations (OF_QUEST_BATTLE=prompt|aid-win on this host; without it the op stays "unknown-op" as before)
                        "battle-enter" when StationBattleEnter is not null => StationBattleEnter(q, I("questBattleId"), npc, I("eobj"), I("instance"), I("eventItem")),
                        // E28 qb-entry-ct9003: asked by the front at the client's CT 9003, before it answers the prompt; never changes the quest
                        "battle-check" when StationBattleCheck is not null => StationBattleCheck(q, I("questBattleId"), npc, I("eobj"), I("instance")),
                        // E26-intro (host switch OF_QUEST_INTRO=1 attaches the table; without it IntroHandles is false and the arms below answer as before)
                        "accept" when runs.IntroHandles(q) => runs.QuestIntroAccept(op("quest-intro-accept"), q, npc),
                        "intro-todo" when runs.IntroHandles(q) => runs.QuestIntroTodo(op("quest-intro-todo"), q, (string?)m["kind"] ?? "", npc, I("aetheryte")),
                        "talk" when runs.IntroHandles(q) => new QuestOutcome(name, q, false, "intro-uses-todo-op", null, false, false, null, []),
                        "accept" => runs.QuestAccept(op("quest-accept"), q, npc),
                        "talk" when q==66080 || (q==65950 && npc==1002237) || (q==66005 && npc==1002647) || (q==65665 && npc==1000740) || (q==65983 && npc==1000456) =>
                            new QuestOutcome(name,q,false,"instance-result-required",null,false,false,null,[]),
                        "talk" when q==66005 && LimsaBetrayalTrial => runs.QuestTalk(op("quest-talk"),q,npc,I("seq")),
                        "talk" => runs.QuestTalk(op("quest-talk"), q, npc),
                        // E26-ranges (host switch OF_QUEST_RANGE=1 attaches the table; without it RangeAttached is false and the op stays "unknown-op" as before)
                        "room-arrival" when q is 66053 or 66488 or 66055 or 66057 or 70057 or 70058 && CurrentTerritory!=null =>
                            runs.QuestRoomArrival(op("quest-room-arrival"),q,CurrentTerritory(),I("seq"),I("scene")),
                        "range" when q==66541 && runs.RangeAttached =>
                            runs.QuestRange(op("quest-range"),q,I("levelRow"),CurrentTerritory?.Invoke() ?? 0,FieldPosition?.Invoke()),
                        "range" when q is 66422 or 66425 or 66475 or 66538 && runs.RangeAttached && EventEnemiesOn =>
                            runs.QuestRange(op("quest-range"),q,I("levelRow"),CurrentTerritory?.Invoke() ?? 0,FieldPosition?.Invoke()),
                        "range" when runs.RangeAttached => runs.QuestRange(op("quest-range"), q, I("levelRow")),
                        "interact" when q==65917 => InspectNest(I("eobj"),I("instance")),
                        "interact" when q is 65711 or 65915 or 65923 or 69391 && CurrentTerritory?.Invoke()!=148 =>
                            new QuestOutcome(name,q,false,"wrong-survey-zone",null,false,false,null,[]),
                        "interact" when q==65981 && (CurrentTerritory?.Invoke()!=148 || I("eobj")!=2001194 || I("instance")!=4202446) =>
                            new QuestOutcome(name,q,false,"wrong-qb11-phase",null,false,false,null,[]),
                        "interact" => runs.QuestInteract(op("quest-interact"), q, I("eobj"), I("instance"), I("action"), I("eventItem")),   // E24: EObj / location objectives (front routing: OPEN); E25-B instance/action
                        "emote" => runs.QuestEmote(op("quest-emote"), q, npc, I("emote")),                                  // E25-B use-emote (front routing: work/e25b/for-A.md)
                        "battle-result" when q is 66196 or 66087 or 65856 or 65872 or 66080 or 65950 or 66005 or 65983 or 65665 or 65697 or 65981 or 70057 or 70058 =>
                            new QuestOutcome(name,q,false,"instance-result-required",null,false,false,null,[]),
                        "battle-result" => runs.QuestBattleResult(op("quest-battle-result"), q, I("questBattleId"), (bool?)m["won"] ?? false),   // E25-B
                        "duty-cleared" when I("cfcId") is 16 or 830 &&
                            (session is not {Phase:DutyPhase.Cleared,Duty.UnlockQuest:70058} || session.Duty.Cfc!=I("cfcId"))
                            => new QuestOutcome(name,q,false,"director-result-required",null,false,false,null,[]),
                        "duty-cleared" when I("cfcId")==6 && ManorTrial &&
                            (CurrentTerritory?.Invoke()!=1040 || session is not {ManorBound:true,Phase:DutyPhase.Cleared})
                            => new QuestOutcome(name,q,false,"manor-clear-required",null,false,false,null,[]),
                        "duty-cleared" when I("cfcId")==1 && TotoTrial &&
                            (CurrentTerritory?.Invoke()!=1039 || session is not {TotoBound:true,Phase:DutyPhase.Cleared})
                            => new QuestOutcome(name,q,false,"toto-clear-required",null,false,false,null,[]),
                        "duty-cleared" when I("cfcId") is 2 or 3 or 4 &&
                            RunService.OpeningClearError(I("cfcId"),session) is { } openingError
                            => new QuestOutcome(name,q,false,openingError,null,false,false,null,[]),
                        "duty-cleared" when I("cfcId")==15 &&
                            session is not {Phase:DutyPhase.Cleared,Duty.Cfc:15,Duty.Territory:1043,Duty.UnlockQuest:69409}
                            => new QuestOutcome(name,q,false,"castrum-result-required",null,false,false,null,[]),
                        "duty-cleared" when I("cfcId")==58 &&
                            (session is not { Phase:DutyPhase.Cleared,Duty.Cfc:58,Duty.Territory:1047,Duty.Bosses:[{RequiredSpawn:(4246177,239)}] }
                             || !session.BossesDown.Contains(1644))
                            => new QuestOutcome(name,q,false,"garuda-clear-required",null,false,false,null,[]),
                        "duty-cleared" when I("cfcId")==57 &&
                            (session is not { Phase:DutyPhase.Cleared,Duty.Cfc:57,Duty.Territory:1046,Duty.Bosses:[{RequiredSpawn:not null}] }
                             || !session.BossesDown.Contains(1801))
                            => new QuestOutcome(name,q,false,"titan-clear-required",null,false,false,null,[]),
                        "duty-cleared" when I("cfcId")==11 &&
                            (session is not { Phase:DutyPhase.Cleared,Duty.Cfc:11,Duty.Territory:1042 } || !session.BossesDown.Contains(1680))
                            => new QuestOutcome(name,q,false,"vigil-clear-required",null,false,false,null,[]),
                        "duty-cleared" when I("cfcId")==8 &&
                            (session is not { Phase:DutyPhase.Cleared,Duty.Cfc:8,Duty.Territory:1041 } || !session.BossesDown.Contains(1279))
                            => new QuestOutcome(name,q,false,"bray-clear-required",null,false,false,null,[]),
                        "duty-cleared" => runs.QuestDutyCleared(op("quest-duty-cleared"), I("cfcId"),session),                     // E25-B instance-entry steps
                        "complete" => runs.QuestComplete(op("quest-complete"), q, npc, I("choice")),
                        // E27-handover: a per-npc trade quest (trade-multi.json) is never served by the legacy hand-over, whatever the accept path
                        "hand-over" when runs.TradeMultiHandles(q) && !TradeMulti.On => new QuestOutcome(name, q, false, "trade-multi-off", null, false, false, null, []),
                        // E16: opt-in like the front's offer gate (the NpcTrade answer carrier is unmeasured, M2)
                        "hand-over" when Environment.GetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER") == "1" =>
                            runs.QuestHandOver(op("quest-hand-over"), q, npc,
                                QuestRules.RequiresEventItem(q) ? ReadEventItem(m) : null),
                        "hand-over" => new QuestOutcome(name, q, false, "hand-over-disabled", null, false, false, null, []),
                        _ => new QuestOutcome(name, q, false, "unknown-op", null, false, false, null, [])
                    };
                    if (!o.Accepted) say($"quests: {name} {q} refused: {o.Reason}");
                    if (o.Accepted && q==65917 && name is "accept" or "abandon" or "complete") nest=null;
                    if (o.Accepted && q==65939 && name is "accept" or "abandon" or "complete")
                    {
                        lighthouseStation=null;
                        ignition=null;
                    }
                    if (o.Accepted && name != "battle-check") RefreshSpawns();
                    return QuestResult(ctx, o);
                }
                case "shop-op":
                {
                    // E19: sell names (container, slot) as the client's shop window sends it ([2, container, slot], MEASURED); the whole stack is sold
                    // Null or malformed is different from an old request without an item.
                    int? expectedItem = null;
                    if (name == "buy" && m.TryGetPropertyValue("item", out var displayed))
                        expectedItem = displayed is JsonValue value && value.TryGetValue<int>(out var item) &&
                            m["index"] is not null ? item : 0;
                    var o = name == "buy" ? runs.ShopBuy(op("shop-buy"), I("shopId"), I("index"), I("qty"), expectedItem) : name == "sell" ? runs.ShopSell(op("shop-sell"), I("shopId"), I("container"), I("slot"))
                        : name == "buyback" ? runs.ShopBuyback(op("shop-buyback"), I("shopId"), I("index"), validateShop: Environment.GetEnvironmentVariable("OF_SHOP_BUYBACK_VALIDATE") == "1")
                        : name == "list" ? new ShopOutcome("list", true, null, I("shopId"), 0, 0, 0, [], 0, [])
                        : new ShopOutcome(name, false, "unknown-op", I("shopId"), 0, I("qty"), 0, [], 0, []);
                    foreach (var n in o.Notes) say("shops: " + n);
                    if (!o.Accepted) say($"shops: {name} refused: {o.Reason}");
                    // E20: every shop answer carries the buy-back list (the window's params after the mode pair)
                    var bb = runs.Buyback(op("shop-buyback-list").CharacterId).Select(CosmeticFields.Buyback).ToArray();
                    return new { type = "shop-result", ctx, op = o.Op, accepted = o.Accepted, reason = o.Reason, shopId = o.ShopId, item = o.Item, qty = o.Qty, total = o.Total, changed = o.Changed.Select(Slot).ToArray(), gil = o.GilAfter, buyback = bb };
                }
                case "aetheryte-op":
                {
                    var o = runs.AetheryteAttune(op("aetheryte"), I("id"));
                    return new { type = "aetheryte-result", ctx, accepted = o.Accepted, reason = o.Reason, newlyAttuned = o.NewlyAttuned, id = o.Id };
                }
                case "quest-grant":
                {
                    var ids = (m["quests"] as JsonArray)?.Select(x => (int)x!).ToList() ?? [];
                    ArtisanHandIns?.Invalidate();
                    if (ids.Contains(66726) || ProtectsDawnGrant(ids) ||
                        ids.Any(id=>id is 70057 or 66573 or 69408 or 69409 or 70058 or 66711) ||
                        runs.ArchonReady && ids.Any(id=>id is 66058 or 66236 or 66237 or 66238) ||
                        QuestRules.ThunderTrial && ids.Any(id=>id is 69421 or 66984) ||
                        QuestRules.LeviathanTrial && ids.Any(id=>id is 66896 or 66897) ||
                        ids.Contains(QuestContest.Quest) ||
                        ids.Contains(QuestContest.Prerequisite) && runs.QuestContestReady ||
                        Batch is { } batch && ids.Any(batch.Protects) ||
                        HwJobs!=null && ids.Any(HwJobRoutes.Protected) ||
                        JobEvents is { } events && ids.Any(events.BlocksGrant) ||
                        ArtisanHandIns is { } handIns && ids.Any(handIns.BlocksGrant) ||
                        ids.Any(runs.ProtectsCompiledGrant) ||
                        ExpansionGate is {} gate && ids.Any(id=>!gate(id,"grant",m)))
                    {
                        say("quests: rejected TEST AID grant for a protected route");
                        return State(runs.GetQuestSnapshot(op("quest-sync")));
                    }
                    say($"quests: TEST AID grant {string.Join(",", ids)}");
                    return State(runs.QuestGrant(op("quest-grant"), ids));
                }
            }
        }
        catch (Exception e)    // a rules exception or anything else (bad field type): always an answer, so the client never waits inside an open event
        {
            if (type == "quest-op") ArtisanHandIns?.Invalidate();
            var code = Code(e);
            say($"quests: {type}/{name} failed: {code}");
            int Safe(string k) { try { return (int?)m[k] ?? 0; } catch (Exception) { return 0; } }
            return type switch
            {
                "quest-op" => new { type = "quest-result", ctx, op = name, questId = Safe("questId"), accepted = false, reason = code },
                "shop-op" => new { type = "shop-result", ctx, op = name, accepted = false, reason = code, shopId = Safe("shopId"), item = 0, qty = Safe("qty"), total = 0L, changed = Array.Empty<object>(), gil = 0L },
                "aetheryte-op" => new { type = "aetheryte-result", ctx, accepted = false, reason = code, newlyAttuned = false, id = Safe("id") },
                _ => (object)new { type = "quest-state", error = code }
            };
        }
        return null;
    }

    /// <summary>E27 quest-battle: the quest-result envelope of an outcome the host produced itself (a won instanced quest battle, ctx 0).</summary>
    public static object ResultMessage(long ctx, QuestOutcome o) => QuestResult(ctx, o);

    private static object QuestResult(long ctx, QuestOutcome o)
    {
        object? reward = null;
        if (o.Reward is { } r)
        {
            var drops = r.Items.Select(i => new { item = i.ItemId, qty = i.Count }).ToArray();
            var loot = new { type = "inv-loot", source = "quest", bnpcName = 0, accepted = true, reason = (string?)null, drops, changed = r.Changed.Select(Slot).ToArray(), itemLevel = 0, gil = r.GilAfter };
            reward = r.Mount is {} grant
                ? (object)new { exp = r.Exp, gil = r.Gil, items = drops, loot, mount = new { row = grant.Row, order = grant.Order } }
                : new { exp = r.Exp, gil = r.Gil, items = drops, loot };
        }
        if (o.TradeDone is { } done)     // E27-handover (OF_QUEST_TRADE_MULTI=1 only); otherwise the answer below is unchanged, without the key
            return new
            {
                type = "quest-result", ctx, op = o.Op, questId = o.QuestId, accepted = o.Accepted, reason = o.Reason, slot = o.Slot,
                entry = o.Entry is { } e1 ? Entry(e1) : null, cleared = o.Cleared, completeFlag = o.CompleteFlag, reward,
                updated = o.Updated.Select(Entry).ToArray(), tradeDone = done
            };
        return new
        {
            type = "quest-result", ctx, op = o.Op, questId = o.QuestId, accepted = o.Accepted, reason = o.Reason, slot = o.Slot,
            entry = o.Entry is { } e ? Entry(e) : null, cleared = o.Cleared, completeFlag = o.CompleteFlag, reward,
            updated = o.Updated.Select(Entry).ToArray()   // E25-B: duty-cleared lists every quest entry that advanced
        };
    }

    /// <summary>An enemy was defeated: credit the counters of every active quest that lists its BNpcName. At most once per kill key. One quest-update per changed quest.</summary>
    /// <summary>E19: the human performed an emote (client CT 500, MEASURED sender 0x18505e1) at a target. Quest steps that need an emote
    /// (QuestHost has none in data/original-client/quests/playable.json today: gap) would advance here; the last emote is kept so a step
    /// added later can read it. Returns a quest update or null.</summary>
    public (int Emote, string? Target)? LastEmote { get; private set; }
    public object? OnEmote(int emote, string? target)
    {
        LastEmote = (emote, target);
        if (SylphLetterTrial && emote==22 && RunService.SylphLetterEnabled &&
            CurrentTerritory?.Invoke()==152 && FieldPosition?.Invoke() is {} feet &&
            System.Numerics.Vector3.DistanceSquared(feet,new(190.58f,9.379f,187.755f))<=1)
        {
            var result=runs.SylphObjective(op("sylph-lookout"),"lookout");
            if (result.Accepted && result.Entry is {} looked)
                return new {type="quest-update",entry=Entry(looked)};
        }
        // E25-B: when the front passes the target's ENpcBase id (numeric target; work/e25b/for-A.md R4), every active quest whose current step
        // is a use-emote step for that NPC gets the emote (QuestRules.Emote refuses every other quest; refusals are not logged here)
        try
        {
            if (target?.StartsWith("placed:",StringComparison.Ordinal)==true)
            {
                if (ExpansionEmote?.Invoke(emote,target) is not { } site) return null;
                var observed = runs.QuestPlacedEmote(op("expansion-emote"),site,emote);
                if (!observed.Accepted || observed.Entry is not { } credited) return null;
                RefreshSpawns();
                return new { type="quest-update", entry=Entry(credited) };
            }
            if (!int.TryParse(target, out var npc) || npc <= 0) return null;
            foreach (var a in runs.GetQuestSnapshot(op("quest-sync")).Active)
            {
                // No quest-op shortcut: only an observed, targeted emote at the receiver.
                if (a.Quest==69408 && (a.Seq!=2 || emote!=30 || !MoraleEmoteSite(npc))) continue;
                if (a.Quest==66979 && (a.Seq!=255 || npc!=1009049 || emote!=35 || !UnrestNear(141,UnrestReceiver))) continue;
                if (a.Quest==66251 && (a.Seq!=3 || npc!=1000580 || emote!=11 || !ContactNear(ContactReceiver))) continue;
                if (OutsideRescueZone(LimsaRescueTrial, a.Quest, "emote", CurrentTerritory)) continue;
                var o = runs.QuestEmote(op("quest-emote"), a.Quest, npc, emote);
                if (o.Accepted && o.Entry is { } e) { RefreshSpawns(); say($"quests: emote {emote} at {npc} -> quest {a.Quest} seq {e.Seq}"); return new { type = "quest-update", entry = Entry(e) }; }
            }
        }
        catch (Exception e) { say($"quests: emote credit failed: {Code(e)}"); }
        return null;
    }

    internal object? OnWildDefeat(string characterId, Reimagined.Server.FieldWorlds.FieldDeath death)
    {
        var (kill,spawn)=death;
        if (Batch?.WatchesWild(kill.TerritoryId,spawn.BNpcBaseId,kill.BNpcNameId,kill.Level)!=true ||
            CurrentTerritory?.Invoke()!=kill.TerritoryId) return null;
        try
        {
            var operation=op("batch-wild");
            if (operation.CharacterId!=characterId) return null;
            var observed=Reimagined.Server.FieldWorlds.TakeWildDefeat(runs,operation,death);
            if (observed is not {Accepted:true,Entry:{} e})
            {
                if (observed!=null) say($"quests: field receipt {spawn.Id} refused ({observed.Reason})");
                return null;
            }
            RefreshSpawns();
            if(FieldCollection.Find(kill.TerritoryId,spawn.BNpcBaseId,kill.BNpcNameId,kill.Level,0)!=null)
                return new {type="quest-update",collection=0,entry=Entry(e)};
            return new { type="quest-update", hunt=spawn.InstanceId,
                wild=new[]{spawn.BNpcBaseId,kill.BNpcNameId,kill.Level},entry=Entry(e) };
        }
        catch (Exception ex) { say("quests: field receipt failed: "+Code(ex)); return null; }
    }

    internal static object SubdueDenied() =>
        new { type="quest-subdue-result", accepted=false, reason="batch-subdue-denied" };

    internal object OnBatchSubdue(Reimagined.Server.FieldWorlds fields,string characterId,JsonObject m)
    {
        static int Number(JsonNode? value) =>
            value is JsonValue v && v.TryGetValue<int>(out var n) ? n : -1;
        if(Batch!=null && m.Count==3 && m["target"] is JsonValue v &&
            v.TryGetValue<string>(out var wild) && wild is {Length:>0 and <=96} &&
            Number(m["subdueItem"]) is 2002572 or 2003232)
        {
            var capture=op("wild-capture");
            int tool=Number(m["subdueItem"]);
            if(capture.CharacterId!=characterId || fields.CaptureWild(runs,capture,wild,tool)
                is not {Accepted:true,Entry:{} entry}) return SubdueDenied();
            RefreshSpawns();
            return new {type="quest-update",collection=tool,entry=Entry(entry)};
        }
        if (Batch==null || m.Count!=6 || m["target"] is not JsonValue raw ||
            !raw.TryGetValue<string>(out var target) || target is not { Length: >0 and <=96 } ||
            !TryEventIdentity(target,out int id,out int seq,out int row) ||
            Number(m["questId"])!=id || Number(m["seq"])!=seq || Number(m["instance"])!=row)
            return SubdueDenied();
        int item=Number(m["subdueItem"]);
        if (item<=0 || Batch.SubdueItem(id,seq,row)!=item) return SubdueDenied();
        try
        {
            var operation=op("batch-subdue");
            if (operation.CharacterId!=characterId ||
                fields.TakeBatchSubdue(runs,operation,id,seq,row,target,item) is not {Accepted:true,Entry:{} e})
                return SubdueDenied();
            RefreshSpawns();
            return new { type="quest-update", hunt=row, subdueItem=item, target, entry=Entry(e) };
        }
        catch (Exception ex) { say("quests: batch subdue failed: " + Code(ex)); return SubdueDenied(); }
    }

    internal object? OnBatchDefeat(string characterId, Reimagined.Server.FieldWorlds.FieldDeath death)
    {
        if (Batch==null || CurrentTerritory?.Invoke()!=death.Kill.TerritoryId ||
            !TryEventIdentity(death.Spawn.Id,out int id,out int seq,out int row) || !Batch.Contains(id)) return null;
        try
        {
            var operation=op("batch-defeat");
            if (operation.CharacterId!=characterId ||
                Reimagined.Server.FieldWorlds.TakeBatchDefeat(runs,operation,death,id,seq,row)
                    is not {Accepted:true,Entry:{} e}) return null;
            RefreshSpawns();
            return new { type="quest-update", hunt=row, entry=Entry(e) };
        }
        catch (Exception ex) { say("quests: batch defeat failed: " + Code(ex)); return null; }
    }

    internal object? OnExpansionDefeat(string characterId,int zone,long row,int basis,int name,Func<string?> take)
    {
        if (CurrentTerritory?.Invoke()!=zone || ExpansionGate==null ||
            zone==401 && !EventEnemiesOn && !ExpansionPatrol) return null;
        try
        {
            var operation = op("expansion-defeat");
            if (operation.CharacterId!=characterId || take() is not {} receipt) return null;
            var result = runs.ExpansionDefeat(operation,zone,row,basis,name,receipt);
            if (!result.Accepted || result.Entry is not {} e) return null;
            if (zone==401) RefreshSpawns();
            return new { type="quest-update", entry=Entry(e) };
        }
        catch (Exception ex) { say("quests: expansion defeat failed: " + Code(ex)); return null; }
    }

    public List<object> OnEnemyDefeated(int bnpcNameId, string killKey, string? monsterId = null)
    {
        var res = new List<object>();
        if (!killKeys.Add(killKey)) return res;
        try
        {
            bool forest=MushroomTrial && QuestRules.MushroomsEnabled && bnpcNameId is 223 or 2157 &&
                CurrentTerritory?.Invoke()==152 && !string.IsNullOrEmpty(monsterId) &&
                !monsterId.StartsWith("qq",StringComparison.Ordinal) && MushroomDeath?.Invoke(monsterId,bnpcNameId,killKey)==true;
            bool wine=QuestRules.WineOn && bnpcNameId==28 && CurrentTerritory?.Invoke()==139 &&
                !string.IsNullOrEmpty(monsterId) && !monsterId.StartsWith("qq",StringComparison.Ordinal) &&
                WineDeath?.Invoke(monsterId,bnpcNameId,killKey)==true;
            bool antelope=BeaconTrial && RunService.BeaconEnabled && bnpcNameId==4 && CurrentTerritory?.Invoke()==153 &&
                !string.IsNullOrEmpty(monsterId) && !monsterId.StartsWith("qq",StringComparison.Ordinal) &&
                AntelopeDeath?.Invoke(monsterId,bnpcNameId,killKey)==true;
            var entries=antelope ? runs.AntelopeFieldDefeat(op("antelope-death"),FieldSession+":"+killKey)
                : wine ? runs.WineFieldDefeat(op("wine-death"),FieldSession+":"+killKey)
                : forest ? runs.MushroomFieldDefeat(op("mushroom-death"),bnpcNameId,killKey)
                : runs.QuestKill(op("quest-kill"),bnpcNameId);
            foreach (var e in entries) res.Add(new { type = "quest-update", entry = Entry(e) });
        }
        catch (Exception e) { say($"quests: kill credit failed: {Code(e)}"); }
        if (EventEnemiesOn && TryEventIdentity(monsterId, out var quest, out var seq, out var row) && quest!=67128 && Batch?.Contains(quest)!=true)
        {
            try
            {
                var active = runs.GetQuestSnapshot(op("quest-sync")).Active.FirstOrDefault(e => e.Quest == quest);
                if (active is not null && active.Seq == seq)
                {
                    if (quest==66039 && (!StoneTrial || CurrentTerritory?.Invoke()!=140 ||
                        monsterId==null || OreActors?.Invoke().Contains(monsterId)!=true)) return res;
                    if (quest==65843 && OreTrial && (CurrentTerritory?.Invoke()!=141 ||
                        monsterId==null || OreActors?.Invoke().Contains(monsterId)!=true)) return res;
                    if (quest==65951 && ShipPartsTrial && (CurrentTerritory?.Invoke()!=135 ||
                        monsterId==null || ShipPartActors?.Invoke().Contains(monsterId)!=true)) return res;
                    if (quest==66157 && (!CampRescueTrial || CurrentTerritory?.Invoke()!=145 ||
                        monsterId==null || OreActors?.Invoke().Contains(monsterId)!=true)) return res;
                    if (quest==66154 && (!RecoveryTrial || CurrentTerritory?.Invoke()!=145 ||
                        monsterId==null || OreActors?.Invoke().Contains(monsterId)!=true)) return res;
                    long life=0;
                    if (quest==66292 && (!BeaconTrial || CurrentTerritory?.Invoke()!=145 || seq!=1 || row!=4279981 ||
                        bnpcNameId!=1997 || monsterId==null || BeaconCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0)) return res;
                    if (quest==66246 && (!MilkrootTrial || CurrentTerritory?.Invoke()!=152 || seq!=2 || row!=4277224 ||
                        bnpcNameId!=33 || monsterId==null || MilkrootCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0)) return res;
                    if (quest==66255 && (!SupplyTrial || CurrentTerritory?.Invoke()!=152 || seq!=3 ||
                        monsterId==null || SupplyCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0)) return res;
                    if (quest==66274 && (!SurveyTrial || CurrentTerritory?.Invoke()!=153 || seq!=1 ||
                        monsterId==null || SurveyCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0)) return res;
                    if (quest==66895 && (!GatesTrial || CurrentTerritory?.Invoke()!=138 || seq is <1 or >3 ||
                        monsterId==null || GatesCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0 ||
                        monsterId!=$"qq66895.{seq}.{row}.{life}")) return res;
                    if (quest==66894 && (!ScoutsTrial || CurrentTerritory?.Invoke()!=138 || seq!=2 ||
                        monsterId==null || ScoutsCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0 ||
                        monsterId!=$"qq66894.{seq}.{row}.{life}")) return res;
                    if (quest==65610 && (!StrikeTrial || CurrentTerritory?.Invoke()!=155 || seq!=1 ||
                        monsterId==null || StrikeCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0 ||
                        monsterId!=$"qq65610.{seq}.{row}.{life}")) return res;
                    if (quest is 65958 or 65959 && (!ForkTrial || !QuestRules.ForkEnabled(quest) ||
                        (quest==65958 ? CurrentTerritory?.Invoke()!=137 || seq!=3 :
                            CurrentTerritory?.Invoke()!=153 || seq is not (4 or 7 or 10)) ||
                        monsterId==null || ForkCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0 ||
                        monsterId!=$"qq{quest}.{seq}.{row}.{life}")) return res;
                    if (quest==65954 && (!CrossroadsTrial || CurrentTerritory?.Invoke()!=155 || seq is not (4 or 5) ||
                        monsterId==null || CrossroadsCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0 ||
                        monsterId!=$"qq65954.{seq}.{row}.{life}")) return res;
                    if (quest==65904 && (!InterceptTrial || CurrentTerritory?.Invoke()!=147 || seq is not (3 or 4) ||
                        monsterId==null || InterceptCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0 ||
                        monsterId!=$"qq65904.{seq}.{row}.{life}")) return res;
                    if (quest==65900 && (!MarketTrial || CurrentTerritory?.Invoke()!=145 || seq!=2 ||
                        monsterId==null || MarketCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0 ||
                        monsterId!=$"qq65900.{seq}.{row}.{life}")) return res;
                    if (quest==65613 && (!HarriersTrial || CurrentTerritory?.Invoke()!=155 || seq!=5 ||
                        monsterId==null || HarriersCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0 ||
                        monsterId!=$"qq65613.{seq}.{row}.{life}")) return res;
                    if (quest==65589 && (!FourthTrial || CurrentTerritory?.Invoke()!=156 || seq is not (3 or 4) ||
                        monsterId==null || FourthCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0 ||
                        monsterId!=$"qq65589.{seq}.{row}.{life}")) return res;
                    if (quest==66995 && (!FrostTrial || CurrentTerritory?.Invoke()!=155 || seq!=3 ||
                        monsterId==null || FrostCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0 ||
                        monsterId!=$"qq66995.{seq}.{row}.{life}")) return res;
                    if (quest==69419 && (!UprisingTrial || CurrentTerritory?.Invoke()!=141 || seq!=1 ||
                        monsterId==null || UprisingCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0 ||
                        monsterId!=$"qq69419.{seq}.{row}.{life}")) return res;
                    if (quest==66888 && (!CaravanTrial || CurrentTerritory?.Invoke()!=140 || seq!=2 ||
                        monsterId==null || CaravanCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0 ||
                        monsterId!=$"qq66888.{seq}.{row}.{life}")) return res;
                    if (quest==66882 && (!CrystalTheftTrial || CurrentTerritory?.Invoke()!=140 || seq!=2 ||
                        monsterId==null || CrystalTheftCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0 ||
                        monsterId!=$"qq66882.{seq}.{row}.{life}")) return res;
                    if (quest==66728 && (!WhiteTrailTrial || CurrentTerritory?.Invoke()!=140 || seq is <3 or >6 ||
                        monsterId==null || WhiteTrailCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0 ||
                        monsterId!=$"qq66728.{seq}.{row}.{life}")) return res;
                    if (quest==69410 && (!ChaseTrial || CurrentTerritory?.Invoke()!=137 || seq!=5 || row!=4500980 ||
                        bnpcNameId!=687 || monsterId==null || ChaseCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0)) return res;
                    if (quest==66335 && (!JoinTrial || CurrentTerritory?.Invoke()!=154 || seq!=1 || row!=4299601 ||
                        bnpcNameId!=207 || monsterId==null || JoinCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0)) return res;
                    if (quest==66322 && (!FloatingTrial || CurrentTerritory?.Invoke()!=154 || seq!=1 || row!=4285321 ||
                        bnpcNameId!=1985 || monsterId==null || FloatingCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0)) return res;
                    if (quest is 66311 or 66314 && (!AmbushTrial ||
                        (quest,seq,row,bnpcNameId,CurrentTerritory?.Invoke()) is not
                            ((66311,3,4278416,2001,153) or (66314,1,4279871 or 4279874,1984,146)) ||
                        monsterId==null || AmbushCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0)) return res;
                    if (quest==69398 && (!PursuitTrial || CurrentTerritory?.Invoke()!=153 || seq!=2 || row!=4293402 ||
                        bnpcNameId!=59 || monsterId==null || PursuitCorpses?.Invoke().Contains(monsterId)!=true ||
                        !long.TryParse(monsterId.AsSpan(monsterId.LastIndexOf('.')+1),out life) || life<=0)) return res;
                    var outcome = JobEvents is { } jobs && jobs.Handles(quest)
                        ? jobs.Defeat(op, quest, seq, row, bnpcNameId, monsterId, killKey)
                        : quest==66895 ? runs.Gates(op("gates-kill"),"event-enemy-kill",row,bnpcNameId,life)
                        : quest==66894 ? runs.Scouts(op("scouts-kill"),"event-enemy-kill",row,bnpcNameId,life)
                        : quest==65610 ? runs.Strike(op("strike-kill"),"event-enemy-kill",row,bnpcNameId,life)
                        : quest is 65958 or 65959 ? runs.ForkKill(op("fork-kill"),quest,row,bnpcNameId,life)
                        : quest==65954 ? runs.Crossroads(op("crossroads-kill"),"event-enemy-kill",row,bnpcNameId,life)
                        : quest==65904 ? runs.Intercept(op("intercept-kill"),"event-enemy-kill",row,bnpcNameId,life)
                        : quest==65900 ? runs.Market(op("market-kill"),"event-enemy-kill",row,bnpcNameId,life)
                        : quest==65613 ? runs.Harriers(op("harriers-kill"),"event-enemy-kill",row,bnpcNameId,life)
                        : quest==65589 ? runs.Fourth(op("fourth-kill"),"event-enemy-kill",row,bnpcNameId,life)
                        : quest==66995 ? runs.Frost(op("frost-kill"),"event-enemy-kill",row,bnpcNameId,life)
                        : quest==69419 ? runs.Uprising(op("uprising-kill"),"event-enemy-kill",row,bnpcNameId,life)
                        : quest==66888 ? runs.Caravan(op("caravan-kill"),"event-enemy-kill",row,bnpcNameId,life)
                        : quest==66882 ? runs.CrystalTheft(op("theft-kill"),"event-enemy-kill",row,bnpcNameId,life)
                        : quest==66728 ? runs.WhiteTrail(op("trail-kill"),"event-enemy-kill",row,bnpcNameId,life)
                        : quest==69410 ? runs.Chase(op("chase-kill"),"event-enemy-kill",row,life)
                        : quest==66335 ? runs.JoinEvidence(op("join-kill"),"event-enemy-kill",row,life)
                        : quest==66322 ? runs.Floating(op("floating-kill"),quest,"event-enemy-kill",row,life:life)
                        : quest is 66311 or 66314 ? runs.Ambush(op("ambush-kill"),quest,"event-enemy-kill",row,bnpcNameId,life)
                        : quest==69398 ? runs.Pursuit(op("pursuit-kill"),"event-enemy-kill",row,bnpcNameId,life)
                        : quest==66274 ? runs.Survey(op("survey-kill"),"event-enemy-kill",row,bnpcNameId,life)
                        : quest==66255 ? runs.Supply(op("supply-kill"),"event-enemy-kill",row,bnpcNameId,life)
                        : quest==66292 ? runs.Beacon(op("beacon-kill"),"event-enemy-kill",row,life)
                        : quest==66246 ? runs.Milkroot(op("milkroot-kill"),"event-enemy-kill",row,life)
                        : quest==66157 ? runs.CampRescue(op("camp-defeat"),"event-enemy-kill",row,bnpcNameId)
                        : quest==66154 ? runs.RecoveryDefeat(op("recovery-defeat"),row,bnpcNameId)
                        : quest==65917 && nest is { } session && monsterId!=null
                        ? runs.StationFieldKill(op("quest-nest-kill"),new(session,row,12,bnpcNameId,monsterId,true,true,true,null,null))
                        : quest==65939 && lighthouseTrial && ignition is { } fuse && monsterId!=null
                        ? runs.StationFieldKill(op("quest-lighthouse-kill"),new(fuse.Session,row,17,bnpcNameId,monsterId,true,true,true,2000344,1))
                        : runs.QuestEventEnemyKill(op("quest-event-enemy-kill"), quest, row, bnpcNameId);
                    if (outcome.Accepted && outcome.Entry is { } entry) res.Add(new { type = "quest-update", entry = Entry(entry) });
                }
            }
            catch (Exception e) { say("quests: event enemy credit failed: " + Code(e)); }
        }
        if (EventEnemiesOn && res.Count > 0) RefreshSpawns();
        return res;
    }
}
