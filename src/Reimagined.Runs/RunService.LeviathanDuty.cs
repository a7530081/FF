using System.Numerics;
using System.Text.Json;

namespace Reimagined.Runs;

public sealed partial class DutyCatalog
{
    // The two local keys identify this encounter only. The samples in cfc-72
    // are observations, not retail spawn anchors. In particular, the second
    // same-name base (2695) and the tail cannot independently prove victory.
    private static DutyDef LeviathanTargets(string dir,JsonElement row,DutyDef duty)
    {
        var source=row.GetProperty("duty");
        var roles=source.GetProperty("rolesPerPartySheet");
        var exit=row.GetProperty("eventObjects").EnumerateArray().Single(e=>e.GetProperty("instanceId").GetInt32()==4600461);
        if (duty is not {Cfc:72,Territory:281,InstanceContentRow:20017,UnlockQuest:66897,
                LevelRequired:50,LevelSync:50,TimeLimitMin:60,TotalPlayers:8,Bosses:[],Coffers:[],
                Entrance:[2.5598,.0257,16.6058],Exit:[0,.026,-15]} ||
            source.GetProperty("bg").GetString()!="o1fa" || source.GetProperty("parties").GetInt32()!=1 ||
            source.GetProperty("contentMemberTypeId").GetInt32()!=3 ||
            new[]{"tank","healer","melee","ranged"}.Any(k=>roles.GetProperty(k).GetInt32()!=2) ||
            row.GetProperty("entrance").GetProperty("marker").GetProperty("instanceId").GetInt32()!=4600249 ||
            exit.GetProperty("eobjBase").GetInt32()!=2000139 ||
            !exit.GetProperty("position").EnumerateArray().Select(v=>v.GetDouble()).SequenceEqual([0,.0257,-15]))
            throw new InvalidDataException("CFC 72 duty or entrance changed");

        using var mapping=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir,"blk-duty-bosses","boss-72.json")));
        var binding=mapping.RootElement;
        var boss=binding.GetProperty("bosses").EnumerateArray().Single();
        var heads=boss.GetProperty("creditBases").EnumerateArray().Where(b=>
            b.GetProperty("modelChara").GetInt32()==305 && b.GetProperty("rank").GetInt32()==2 &&
            b.GetProperty("observedInTerritory").GetBoolean()).Select(b=>b.GetProperty("bnpcBase").GetInt32());
        if (binding.GetProperty("cfc").GetInt32()!=72 || binding.GetProperty("territoryType").GetInt32()!=281 ||
            binding.GetProperty("instanceContentRow").GetInt32()!=20017 ||
            binding.GetProperty("clear").GetProperty("finalDeathBinding").ValueKind!=JsonValueKind.Null ||
            boss.GetProperty("role").GetString()!="final" || boss.GetProperty("bnpcNameId").GetInt32()!=2550 ||
            !heads.Order().SequenceEqual([2663,2695])) throw new InvalidDataException("CFC 72 target evidence changed");

        DutyTargetObservation Target(long local,int id,int name,float x,float y,float z)
        {
            var observed=row.GetProperty("observedOnlyNames").EnumerateArray().Single(t=>t.GetProperty("bnpcBase").GetInt32()==id);
            if (observed.GetProperty("bnpcNameId").GetInt32()!=name || observed.GetProperty("rows").GetInt32()!=9 ||
                observed.GetProperty("tier").GetString()!="observation_cluster" ||
                observed.GetProperty("samples").EnumerateArray().Count(p=>
                    p.EnumerateArray().Select(v=>v.GetSingle()).SequenceEqual([x,y,z]))!=2)
                throw new InvalidDataException("CFC 72 observation changed");
            return new(local,id,name,x,y,z);
        }
        return duty with { FieldFinalOnly=true,
            LeviathanCombat=Target(907202663,2663,2550,.03f,.03f,-19.64f),
            LeviathanTail=Target(907202694,2694,2551,-14.42f,.01f,-13f) };
    }
}

public sealed partial class DutySession
{
    internal string? LeviathanRegistration { get; private set; }
    private DutyDifficultyRegistration? leviathanParty;
    public bool LeviathanFieldCleared { get; private set; }

    internal bool LeviathanCandidate => QuestRules.LeviathanTrial && Launch.Territory==135 && Instance>0 &&
        Duty is {Cfc:72,Territory:281,InstanceContentRow:20017,UnlockQuest:66897,TotalPlayers:8,
            LevelRequired:50,LevelSync:50,TimeLimitMin:60,Bosses:[],Coffers:[],FieldFinalOnly:true,
            LeviathanCombat:{Placement:907202663,BaseId:2663,NameId:2550,X:.03f,Y:.03f,Z:-19.64f},
            LeviathanTail:{Placement:907202694,BaseId:2694,NameId:2551,X:-14.42f,Y:.01f,Z:-13f}} && HasFullParty();

    internal bool LeviathanPartyCurrent => LeviathanCandidate && !string.IsNullOrEmpty(LeviathanRegistration) &&
        leviathanParty?.Matches(this,new(72,281,20017),Instance)==true;

    internal void BindLeviathanParty(DutyDifficultyRegistration party,string token) =>
        (leviathanParty,LeviathanRegistration)=(party,token);

    // Called by the field authority after checking this encounter's shared
    // health, final head death, timer and living human. No public result input.
    internal bool CompleteLeviathanField(int territory,int nameId,long site,int baseId,bool playerAlive)
    {
        if (!playerAlive || Phase!=DutyPhase.Entered || !LeviathanPartyCurrent || LeviathanFieldCleared ||
            territory!=281 || Duty.LeviathanCombat is not {} target ||
            (site,baseId,nameId)!=(target.Placement,target.BaseId,target.NameId)) return false;
        LeviathanFieldCleared=true;
        BossesDown.Add(nameId);
        Phase=DutyPhase.Cleared;
        return true;
    }
}

public sealed partial class QuestRules
{
    public static bool LeviathanTrial => Environment.GetEnvironmentVariable("OF_DUTY_LEVIATHAN_TRIAL")=="1" &&
        Environment.GetEnvironmentVariable("OF_EXPANSION_TERRAIN")=="1" &&
        Environment.GetEnvironmentVariable("OF_DUTY")=="1" && Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")=="1" &&
        Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" && Environment.GetEnvironmentVariable("OF_MSQ_BATCH")!="1" &&
        QuestBattlePrompt.TrialSelected("66897");

    internal static bool LeviathanMetadata(JsonElement quest,JsonElement trial)
    {
        static bool Number(JsonElement row,string key,int n) => row.ValueKind==JsonValueKind.Object &&
            row.TryGetProperty(key,out var v) && v.ValueKind==JsonValueKind.Number && v.TryGetInt32(out var value) && n==value;
        static JsonElement ArrayOf(JsonElement row,string key,int size) => row.ValueKind==JsonValueKind.Object &&
            row.TryGetProperty(key,out var a) && a.ValueKind==JsonValueKind.Array && a.GetArrayLength()==size ? a : default;
        static JsonElement One(JsonElement row,string key) =>
            ArrayOf(row,key,1) is {ValueKind:JsonValueKind.Array} a ? a[0] : default;
        static bool Npc(JsonElement target,int npc,int id,int area) =>
            Number(target,"enpcBaseId",npc) && Number(target,"levelRow",id) && Number(target,"territoryId",area);
        if (trial.ValueKind!=JsonValueKind.Object || !trial.TryGetProperty("switch",out var gate) ||
            gate.ValueKind!=JsonValueKind.String || gate.GetString()!="OF_DUTY_LEVIATHAN_TRIAL" ||
            !Number(quest.GetProperty("requirements"),"categoryId",142) ||
            ArrayOf(quest,"steps",3) is not {ValueKind:JsonValueKind.Array} steps) return false;
        var offer=One(steps[0],"interactions");
        // The admiral's door and the reward NPC share stage 255. The former
        // only opens a route to the office. It cannot count as a hand-in.
        if (ArrayOf(steps[2],"interactions",2) is not {ValueKind:JsonValueKind.Array} end) return false;
        var report=end.EnumerateArray().FirstOrDefault(i=>Number(i,"actorId",1002694));
        var door=end.EnumerateArray().FirstOrDefault(i=>Number(i,"actorId",1001029));
        var instance=One(quest,"instances");
        return Npc(One(steps[0],"targetEnpc"),1008693,4629181,135) &&
            Npc(One(steps[2],"targetEnpc"),1002694,4087076,198) &&
            Number(offer,"actorId",1008693) && Number(offer,"headScene",0) &&
            ArrayOf(offer,"playPlan",2) is {ValueKind:JsonValueKind.Array} plan &&
            Number(plan[0],"scene",0) && Number(plan[1],"scene",1) && Number(plan[1],"playAfter",0) &&
            plan[1].TryGetProperty("when",out var answer) && Number(answer,"returnIndex",0) && Number(answer,"value",1) &&
            answer.TryGetProperty("op",out var cmp) && cmp.ValueKind==JsonValueKind.String && cmp.GetString()=="==" &&
            Number(instance,"cfcId",72) && Number(instance,"territoryId",281) && Number(instance,"instanceContentRow",20017) &&
            Number(steps[1],"listener",5010000) && Number(steps[1],"territoryId",281) &&
            Number(steps[1],"instanceContentRow",20017) && ArrayOf(steps[1],"scenes",0).ValueKind==JsonValueKind.Array &&
            ArrayOf(steps[1],"interactions",0).ValueKind==JsonValueKind.Array &&
            Number(door,"headScene",17) && Number(One(door,"playPlan"),"scene",17) &&
            door.TryGetProperty("completesStep",out var doorDone) && doorDone.ValueKind==JsonValueKind.False &&
            Number(report,"headScene",15) && Number(One(report,"playPlan"),"scene",15) &&
            report.TryGetProperty("completesStep",out var done) && done.ValueKind==JsonValueKind.True;
    }

    public static bool LeviathanDutyReady(QuestDef q) => LeviathanTrial &&
        q is {Id:66897,IsTrial:true,BatchRoute:false,OfflineLeviathan:false,LeviathanHasDuty:true,
            Level:50,Previous:[66896],PreviousJoin:"all",IssuerNpc:1008693,IssuerTerritory:135,ReceiverNpc:1002694,ReceiverTerritory:198,
            Trade:null,QuestBattleIds:[],InstanceCfcIds:[72],Capabilities:["instance-duty"],
            Steps:[{Seq:0,Type:"accept",TargetNpcs:[1008693]},
                {Seq:1,Type:"instance-entry",TargetNpcs:[],DutyClearCfcId:null,ArrivalTerritory:0},
                {Seq:255,Type:"report",TargetNpcs:[1002694]}],
            Rewards:{Gil:2908,ExpFactor:20,Items:[{ItemId:7060,Count:5,Hq:false}],OptionalItems:[]}} &&
        q.Steps.All(s=>s.Kills.Count==0 && s.QuestBattleId==0 && s.TargetEobjs.Count==0);

    public static bool LeviathanWon(QuestProgress? p) =>
        p is {Seq:255,LeviathanRoute:true,LeviathanCleared:true,LeviathanInstance:>0,PendingDutyReturn:null} &&
        Guid.TryParseExact(p.LeviathanRegistration,"N",out var token) && token!=Guid.Empty;
}

public sealed partial class RunService
{
    private DutyQuestResults? leviathanResults;
    public void AttachLeviathanResults(DutyQuestResults results) => leviathanResults=results;

    public bool LeviathanRouteReady => leviathanResults?.HasLeviathanRoute==true &&
        questRules?.Catalog.Find(66897) is {} q && QuestRules.LeviathanDutyReady(q) && items?.Find(7060)!=null;

    // Zone, position and scene completion are observed by the host. No client
    // coordinates, combat flags or victory values are used by these methods.
    public readonly record struct LeviathanSite(string Action,int Seq,int Scene,int Zone,int Npc,int Instance,Vector3 Feet)
    {
        public bool Valid => (Action,Seq,Scene,Zone,Npc,Instance) switch
        {
            ("accept",0,1,135,1008693,4629181) => Vector3.DistanceSquared(Feet,new(155.5018f,8.9736f,584.1318f))<=36,
            ("complete",255,15,198,1002694,4087076) => Vector3.DistanceSquared(Feet,new(-.042f,1.6001f,-6.9798f))<=36,
            _ => false
        };
    }

    public QuestOutcome LeviathanAccept(Operation op,LeviathanSite site) =>
        site is {Action:"accept",Valid:true} ? QuestAcceptCore(op,66897,site.Npc,true)
            : Refuse("accept",66897,"invalid-leviathan-offer");

    // One immutable role assignment and one server token for each registration.
    // A reused numeric instance cannot authorize an older party or another character.
    private QuestProgress? LeviathanAdmission(SaveState state,Operation op,DutySession session)
    {
        if (!LeviathanRouteReady || !session.LeviathanCandidate ||
            !state.Careers.TryGetValue(op.CharacterId,out var c) || c.OwnerId!=op.OwnerId ||
            c.ActiveRunId!=null && !InFieldRun(state,c) || c.SelectedJobId=="BLU" || Level(c,c.SelectedJobId)<50 ||
            c.ClientInventory is not {} inv || ItemRules().ItemLevel(inv)<60 ||
            c.ClientQuests is not {} log || !log.Completed.Contains(66896) || log.Completed.Contains(66897) ||
            log.Active.GetValueOrDefault(66897) is not {Seq:1,LeviathanRoute:true,LeviathanCleared:false,
                LeviathanReturned:false,PendingDutyReturn:null} p) return null;
        var role=catalog.Job(c.SelectedJobId).PartyRole;
        return session.Party.Single(slot=>slot.Player).Role==(role is "healer" or "tank" ? role : "damage") ? p : null;
    }

    public bool RegisterLeviathan(Operation op,DutySession session)
    {
        lock(session)
        {
            if (session.Phase!=DutyPhase.Registered || !session.LeviathanCandidate ||
                DutyDifficultyRegistration.Capture(session) is not {} party) return false;
            if (session.LeviathanRegistration!=null) return LeviathanRegistered(op,session);
            var token=Guid.NewGuid().ToString("N");
            if (!store.UpdateUntracked(op.CharacterId,state=>
            {
                if (LeviathanAdmission(state,op,session) is not {} p) return false;
                (p.LeviathanRegistration,p.LeviathanInstance)=(token,session.Instance);
                return true;
            })) return false;
            session.BindLeviathanParty(party,token);
            return true;
        }
    }

    public bool LeviathanRegistered(Operation op,DutySession session) =>
        session.Phase is DutyPhase.Registered or DutyPhase.Entered && session.LeviathanPartyCurrent &&
        store.Read(state=>LeviathanAdmission(state,op,session) is {} p && p.LeviathanInstance==session.Instance &&
            p.LeviathanRegistration==session.LeviathanRegistration);

    public QuestOutcome LeviathanClear(Operation op,DutySession session,int zone,int instance) =>
        store.Mutate(op,new {kind="leviathan-clear",op.CharacterId,session.Instance,session.LeviathanRegistration,
            observedTerritory=zone,observedInstance=instance},state=>
        {
            if (zone!=281 || session.Instance!=instance || session.Phase!=DutyPhase.Cleared ||
                !session.LeviathanPartyCurrent || !session.LeviathanFieldCleared ||
                LeviathanAdmission(state,op,session) is not {} p || p.LeviathanInstance!=instance ||
                p.LeviathanRegistration!=session.LeviathanRegistration || leviathanResults is not {} results)
                return Refuse("duty-cleared",66897,"leviathan-field-required");
            var isolated=new ClientQuestLog { Active={ [66897]=p } };
            var moved=results.Apply(QRules().Catalog,isolated,session,zone,instance);
            if (moved.Count!=1) return Refuse("duty-cleared",66897,"leviathan-result-required");
            p.LeviathanCleared=true;
            var entry=moved[0].Entry;
            return new QuestOutcome("duty-cleared",66897,true,null,entry,false,false,null,[entry]);
        });

    // 5010000 advances directly to 255. There is no 5020000 scene. The host
    // observes the actual non-instance launch field, including a resumed visit.
    public QuestOutcome LeviathanReturn(Operation op,int zone) =>
        store.Mutate(op,new {kind="leviathan-return",op.CharacterId,zone},state=>
        {
            var c=Own(state,op);
            RequireOutsideRunOrField(state,c);
            if (zone!=135 || !LeviathanRouteReady || c.ClientQuests is not {} log ||
                !log.Completed.Contains(66896) || log.Completed.Contains(66897) ||
                log.Active.GetValueOrDefault(66897) is not {LeviathanReturned:false} p || !QuestRules.LeviathanWon(p))
                return Refuse("return",66897,"leviathan-return-required");
            p.LeviathanReturned=true;
            return new QuestOutcome("return",66897,true,null,QuestRules.View(66897,p),false,false,null,[]);
        });

    public QuestOutcome LeviathanReport(Operation op,LeviathanSite site,int choice) =>
        site is {Action:"complete",Valid:true} && choice==-1
            ? QuestCompleteCore(op,66897,site.Npc,choice,false,leviathanReport:true)
            : Refuse("complete",66897,"invalid-leviathan-report");
}
