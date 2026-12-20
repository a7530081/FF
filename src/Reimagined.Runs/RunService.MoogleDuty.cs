using System.Text.Json;

namespace Reimagined.Runs;

public sealed partial class DutyCatalog
{
    // The 1067 data contains a cluster, not a confirmed layout ID. 906614627 is
    // a local actor key only. Use the two matching centre samples, never a
    // same-name legacy base or a moving centroid as the combat identity.
    private static DutyTargetObservation MoogleTarget(JsonElement row,DutyDef duty)
    {
        var source=row.GetProperty("duty");
        var roles=source.GetProperty("rolesPerPartySheet");
        var encounter=row.GetProperty("bosses").EnumerateArray().Single();
        if (duty is not { Cfc:66,Territory:1067,InstanceContentRow:20011,UnlockQuest:66726,LevelRequired:50,
                LevelSync:50,TimeLimitMin:60,TotalPlayers:8,Bosses:[],Coffers:[{TreasureRow:228}],
                Entrance:[-5.2697,0.4673,14.2576],Exit:[0.014,0,-17.786] } ||
            source.GetProperty("bg").GetString()!="f1fa" || source.GetProperty("parties").GetInt32()!=1 ||
            source.GetProperty("contentMemberTypeId").GetInt32()!=3 ||
            new[]{"tank","healer","melee","ranged"}.Any(k=>roles.GetProperty(k).GetInt32()!=2) ||
            row.GetProperty("entrance").GetProperty("marker").GetProperty("instanceId").GetInt32()!=4377979 ||
            row.GetProperty("exit").GetProperty("observedExitObjects")[0].GetProperty("eobjBase").GetInt32()!=2000139 ||
            encounter.GetProperty("role").GetString()!="final+adds")
            throw new InvalidDataException("CFC 66 duty or entrance changed");
        foreach (var sourceRows in new[]{row.GetProperty("observedOnlyNames"),encounter.GetProperty("observedNames")})
        {
            var ranked=sourceRows.EnumerateArray().Where(r=>r.GetProperty("bnpcBase").GetInt32() is >=14620 and <=14627)
                .OrderBy(r=>r.GetProperty("bnpcBase").GetInt32()).ToArray();
            if (ranked.Length!=8 || ranked.Where((r,i)=>r.GetProperty("bnpcBase").GetInt32()!=14620+i ||
                r.GetProperty("bnpcNameId").GetInt32()!=718+i || r.GetProperty("rows").GetInt32()<=0).Any())
                throw new InvalidDataException("CFC 66 court identity changed");
            var king=ranked[^1];
            if (king.GetProperty("tier").GetString()!="observation_cluster" || king.GetProperty("rows").GetInt32()!=9 ||
                !king.GetProperty("centroid").EnumerateArray().Select(x=>x.GetSingle()).SequenceEqual([.795f,0,-3.024f]) ||
                king.GetProperty("samples").EnumerateArray().Count(p=>p.GetArrayLength()==3 &&
                    p.EnumerateArray().All(n=>n.GetDouble()==0))!=2)
                throw new InvalidDataException("CFC 66 king observation changed");
        }
        return new(906614627,14627,725,0,0,0);
    }
}

public sealed partial class DutySession
{
    internal string? MoogleRegistration { get; private set; }
    private DutyDifficultyRegistration? moogleParty;
    public bool MoogleFieldCleared { get; private set; }

    internal bool MoogleCandidate => QuestRules.MoogleTrial && Launch.Territory==152 && Instance>0 &&
        Duty is {Cfc:66,Territory:1067,InstanceContentRow:20011,UnlockQuest:66726,TotalPlayers:8,
            LevelRequired:50,LevelSync:50,TimeLimitMin:60,Bosses:[],FieldFinalOnly:true,
            MoogleCombat:{Placement:906614627,BaseId:14627,NameId:725,X:0,Y:0,Z:0}} && HasFullParty();

    internal bool MooglePartyCurrent => MoogleCandidate && !string.IsNullOrEmpty(MoogleRegistration) &&
        moogleParty?.Matches(this,new(66,1067,20011),Instance)==true;

    internal void BindMoogleParty(DutyDifficultyRegistration party,string token) =>
        (moogleParty,MoogleRegistration)=(party,token);

    // Only the field assembly observes death and verifies the actor belongs
    // to this live session. No client boss-down packet or CFC notification.
    internal bool CompleteMoogleField(int territory,int nameId,long site,int baseId)
    {
        if (Phase!=DutyPhase.Entered || !MooglePartyCurrent || MoogleFieldCleared || territory!=1067 ||
            Duty.MoogleCombat is not {} target ||
            (site,baseId,nameId)!=(target.Placement,target.BaseId,target.NameId)) return false;
        MoogleFieldCleared=true;
        BossesDown.Add(nameId);
        Phase=DutyPhase.Cleared;
        return true;
    }
}

public sealed partial class QuestRules
{
    public static bool MoogleTrial => MoogleEnabled && QuestRangeTable.SwitchOn &&
        Environment.GetEnvironmentVariable("OF_DUTY_MOOGLE_TRIAL")=="1" &&
        Environment.GetEnvironmentVariable("OF_DUTY")=="1" &&
        Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")=="1" &&
        Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1";

    // The escort-only file remains usable up to step 7. Only the explicit
    // continuation may register a duty, consume the return or offer a reward.
    internal static bool MoogleDutyMetadata(JsonElement quest,JsonElement trial)
    {
        static bool Number(JsonElement row,string key,int n) => row.ValueKind==JsonValueKind.Object &&
            row.TryGetProperty(key,out var v) && v.ValueKind==JsonValueKind.Number && v.TryGetInt32(out var value) && n==value;
        static bool Scene(JsonElement row,int actor,int scene,bool end) =>
            row.TryGetProperty("scenes",out var scenes) && scenes.ValueKind==JsonValueKind.Array &&
            scenes.GetArrayLength()==1 && Number(scenes[0],"scene",scene) &&
            row.TryGetProperty("interactions",out var interactions) && interactions.ValueKind==JsonValueKind.Array &&
            interactions.GetArrayLength()==1 && Number(interactions[0],"actorId",actor) &&
            Number(interactions[0],"headScene",scene) && interactions[0].TryGetProperty("completesStep",out var final) &&
            final.ValueKind==(end ? JsonValueKind.True : JsonValueKind.False);
        if (trial.ValueKind!=JsonValueKind.Object || !trial.TryGetProperty("continuation",out var continuation) ||
            !Number(continuation,"fromSequence",7) || !Number(continuation,"cfcId",66) ||
            !Number(continuation,"territoryId",1067) || !Number(continuation,"arrivalTerritory",152) ||
            !Number(continuation,"reportSequence",255) || !continuation.TryGetProperty("switch",out var gate) ||
            gate.ValueKind!=JsonValueKind.String || gate.GetString()!="OF_DUTY_MOOGLE_TRIAL") return false;
        var steps=quest.GetProperty("steps").EnumerateArray().ToArray();
        return steps.Any(s=>Number(s,"seq",7) && Number(s,"listener",5010000) &&
                Number(s,"territoryId",1067) && Number(s,"instanceContentRow",20011) &&
                s.TryGetProperty("scenes",out var scenes) && scenes.ValueKind==JsonValueKind.Array && scenes.GetArrayLength()==0) &&
            steps.Any(s=>Number(s,"seq",8) && Number(s,"listener",5020000) && Scene(s,5020000,32,false)) &&
            steps.Any(s=>Number(s,"seq",255) && Scene(s,1007862,35,true));
    }

    public static bool MoogleDutyReady(QuestDef q) => MoogleTrial && MoogleShape(q) && q.MoogleHasDuty &&
        q.Step(7) is {DutyClearCfcId:66} && q.Step(8) is {ArrivalTerritory:152,DutyClearCfcId:null} &&
        q.ReceiverTerritory==153 && q.Rewards is {Gil:2842,ExpFactor:20,Items:[],OptionalItems:[]};
}

public sealed partial class RunService
{
    private DutyQuestResults? moogleResults;
    public void AttachMoogleResults(DutyQuestResults results) => moogleResults=results;
    private static readonly OfflineRoute MoogleDuty=new(66726,"moogle",66,1067,8,7,QuestRules.MoogleDutyReady);

    // Query the already-equipped inventory; never seed equipment on admission.
    private QuestProgress? MoogleAdmission(SaveState state,Operation op,DutySession session)
    {
        if (!MoogleDuty.Configured(moogleResults) || !MoogleRouteReady || !session.MoogleCandidate ||
            questRules?.Catalog.Find(66726) is not {} q || !QuestRules.MoogleDutyReady(q) ||
            !state.Careers.TryGetValue(op.CharacterId,out var c) || c.OwnerId!=op.OwnerId ||
            c.ActiveRunId!=null && !InFieldRun(state,c) || c.SelectedJobId=="BLU" ||
            Level(c,c.SelectedJobId)<50 || c.ClientInventory is not {} inv || items==null ||
            ItemRules().ItemLevel(inv)<54 || c.ClientQuests is not {} log ||
            MoogleProgress(log,7) is not {MoogleReturned:false} p) return null;
        var role=catalog.Job(c.SelectedJobId).PartyRole;
        return session.Party.Single(slot=>slot.Player).Role==(role is "healer" or "tank" ? role : "damage") ? p : null;
    }

    // Use a fresh server generation even when a restarted host reuses a numeric
    // instance. A new registration supersedes the previous one on this quest.
    public bool RegisterMoogle(Operation op,DutySession session)
    {
        lock (session)
        {
            if (session.Phase!=DutyPhase.Registered || !session.MoogleCandidate ||
                DutyDifficultyRegistration.Capture(session) is not {} party) return false;
            if (session.MoogleRegistration!=null) return MoogleRegistered(op,session);
            var token=Guid.NewGuid().ToString("N");
            if (!store.UpdateUntracked(op.CharacterId,state=>
            {
                if (MoogleAdmission(state,op,session) is not {} p) return false;
                (p.MoogleRegistration,p.MoogleInstance)=(token,session.Instance);
                return true;
            })) return false;
            session.BindMoogleParty(party,token);
            return true;
        }
    }

    public bool MoogleRegistered(Operation op,DutySession session) =>
        session.Phase is DutyPhase.Registered or DutyPhase.Entered && session.MooglePartyCurrent &&
        store.Read(state=>MoogleAdmission(state,op,session) is {} p && p.MoogleInstance==session.Instance &&
            p.MoogleRegistration==session.MoogleRegistration);

    public QuestOutcome MoogleClear(Operation op,DutySession session,int zone,int instance) =>
        ClearOffline(op,session,zone,instance,MoogleDuty,moogleResults);

    // The zone authority calls this only after arrival in 152 and scene 32.
    // The existing return contract verifies the exact defeated session first.
    public QuestOutcome MoogleReturn(Operation op,int zone) => ReturnOffline(op,zone,MoogleDuty,moogleResults);

    public QuestOutcome MoogleReport(Operation op,MoogleSite site,int choice) =>
        site is {Action:"complete",Seq:255,Scene:35,Valid:true} && choice==-1
            ? QuestCompleteCore(op,66726,site.Npc,choice,false,moogleReport:true)
            : Refuse("complete",66726,"invalid-moogle-report");
}
