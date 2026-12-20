// Exercise the supplied host in process. Never start the host listener or take a caller's save path.
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

try { return Survey.Run(args); }
catch (Exception e) { Console.Error.WriteLine(e); return 1; }

internal static partial class Survey
{
    static readonly string Root = Directory.GetCurrentDirectory();
    static readonly string Work = OutputDirectory();
    static string OutputDirectory()
    {
        // Resolve from this build, never from a caller-supplied save path.
        var dir = new DirectoryInfo(Path.GetFullPath(Path.Combine(AppContext.BaseDirectory,"../../..")));
        const string prefix = "finale-live-host-";
        if (dir.FullName != Path.GetFullPath(Path.Combine(Root,"work/codex/integration/duty-availability/_out")) &&
            !(dir.Name.StartsWith(prefix,StringComparison.Ordinal) && Guid.TryParseExact(dir.Name[prefix.Length..],"N",out _) &&
              dir.Parent?.FullName == Path.GetFullPath(Path.Combine(Root,"work/e27/suite/results"))))
            throw new InvalidDataException("Run duty-availability/check.ps1 from the project");
        for (var part=dir; part!=null && part.FullName.Length>=Root.Length; part=part.Parent)
            if (part.Attributes.HasFlag(FileAttributes.ReparsePoint)) throw new InvalidDataException("Unexpected output link");
        return dir.FullName;
    }
    static readonly int[] Base = [1,2,3,4,56,66];
    // Independently reviewed result sequences. The last two belong to the same quest.
    static readonly (int Cfc,int Quest,int Step)[] Results =
    [
        (4,65781,4), (2,66213,2), (3,66196,3), (56,65879,4),
        (1,66050,2), (6,66337,2), (8,66368,3), (57,66393,2),
        (11,66488,3), (58,66055,2), (15,69409,2), (16,70058,2), (830,70058,4)
    ];
    static readonly int[] Missing = [27,32,59,60,61,66,72,77,79,84];
    static readonly int[] Selected = Results.Select(d=>d.Quest).Append(66336).Distinct().ToArray();
    const BindingFlags Private = BindingFlags.Instance | BindingFlags.NonPublic;
    static T Field<T>(object target,string name) => (T)(target.GetType().GetField(name,Private)?.GetValue(target)
        ?? throw new InvalidOperationException("Missing field " + name));
    static int checks;
    static long serial;
    static readonly List<object> Report = [];
    static readonly List<object> Refusals = [];
    static readonly List<object> BaseFields = [];
    static void Need(bool ok,string description)
    {
        ++checks;
        if (!ok) throw new InvalidOperationException(description);
    }
    static void Flags(bool trials)
    {
        foreach (var variable in Environment.GetEnvironmentVariables().Keys.OfType<string>()
            .Where(n=>n.StartsWith("OF_",StringComparison.OrdinalIgnoreCase)))
            Environment.SetEnvironmentVariable(variable,null);
        Environment.SetEnvironmentVariable("OF_DUTY","1");
        Environment.SetEnvironmentVariable("OF_DUTY_DIFFICULTY","1");
        Environment.SetEnvironmentVariable("OF_PARALLEL_WALK_GRAPH","1");
        if (!trials) return;
        string[] flags = ["SCENES_NEW","QUEST_VARS","QUEST_EOBJ","QUEST_EOBJ_SPAWN","QUEST_ALLOW_HANDOVER",
            "QUEST_REPORT_TRADE","COPPERBELL_ARENA","QB44","QB45","QB5061","QB_PROMPT","ROOM_WARP","DUTY_COMBAT",
            "DUTY_TOTO_TRIAL","DUTY_MANOR_TRIAL","DUTY_BRAY_TRIAL","DUTY_TITAN_TRIAL","DUTY_VIGIL_TRIAL",
            "DUTY_GARUDA_TRIAL","DUTY_CASTRUM_TRIAL","DUTY_PRAETORIUM_TRIAL","DUTY_ULTIMA_TRIAL"];
        foreach (var flag in flags) Environment.SetEnvironmentVariable("OF_"+flag,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_BATTLE","instance");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",string.Join(',',Selected));
    }

    // Seed only the quest immediately before registration, on the new fixture's in-memory
    // state. No player-provided path, reload, progress grant, clearance or skipUnlock parameter.
    static void Stage(Bridge host,int quest,int step)
    {
        var store=Field<object>(Field<RunService>(host,"runs"),"store");
        var op=new Operation($"probe-{++serial}",Bridge.Owner,host.CharacterId);
        Func<object,bool> setup=state=>
        {
            var careers=(SortedDictionary<string,Career>)state.GetType().GetProperty("Careers")!.GetValue(state)!;
            Need(careers.TryGetValue(host.CharacterId,out var current) && current.OwnerId==Bridge.Owner,"unknown fixture");
            var career=careers[host.CharacterId];
            var log=career.ClientQuests=new ClientQuestLog();
            if (step<0) log.Completed.Add(quest);
            else log.Active[quest]=new QuestProgress {Seq=step,Slot=0,Station=quest is 66050 or 66337 ? new StationJournal(op.Id,[]) : null};
            return true;
        };
        var method=store.GetType().GetMethod("Mutate")!.MakeGenericMethod(typeof(bool));
        Need((bool)method.Invoke(store,[op,new {quest,step},setup])!,"could not stage synthetic quest");
    }

    static JsonObject Send(Bridge h,int cfc,string op,JsonObject? m=null)
    {
        var id=++serial;
        m??=new();
        m["type"]="duty-op"; m["op"]=op; m["ctx"]=id; m["cfc"]=cfc;
        h.Handle(JsonNode.Parse(m.ToJsonString())!.AsObject());
        return h.Drain().Select(s=>JsonNode.Parse(s)!.AsObject()).Single(row=>(long?)row["ctx"]==id);
    }
    static bool Ok(JsonObject row) => (bool?)row["accepted"]==true;
    static void Refused(JsonObject row,string reason)
    {
        Need(!Ok(row) && (string?)row["reason"]==reason,$"expected {reason}, got {row["reason"]}");
    }
    static int Step(Bridge host,int quest)=>
        Field<RunService>(host,"runs").GetCharacter(Bridge.Owner,host.CharacterId).Career.ClientQuests!.Active[quest].Seq;

    static JsonObject Inspect(Bridge host,int id)
    {
        var ctx=++serial;
        host.Handle(new JsonObject{["type"]="duty-difficulty",["op"]="check",["ctx"]=ctx,["cfc"]=id});
        var row=host.Drain().Select(x=>JsonNode.Parse(x)!.AsObject()).Single(x=>(long?)x["ctx"]==ctx);
        Need(Ok(row),$"preflight unavailable {id}");
        return row["result"]!.AsObject();
    }

    static string Binding(JsonObject result)=>(string)result["duty"]!["binding"]!;

    // The 23 reviewed entries include later ARR patch duties. Keep the unregistered
    // roster and the native result rows distinct from the six-item base catalogue.
    static void SourceGaps()
    {
        string data=Path.Combine(Root,"data/original-client");
        string duty=Path.Combine(data,"duties");
        var files=Directory.EnumerateFiles(duty,"cfc-*.json").Select(p=>int.Parse(Path.GetFileNameWithoutExtension(p)[4..])).Order();
        Need(files.SequenceEqual(Results.Select(r=>r.Cfc).Concat(Missing).Order()),"review changed duty roster");
        (int cfc,int zone,int quest,int seq)[] rows=[
            (27,1062,65611,4),(32,1063,65902,3),(59,292,65899,0),(60,293,65899,0),
            (61,294,65899,0),(66,1067,66726,7),(72,281,66897,1),(77,374,69421,5),
            (79,377,65620,4),(84,426,65905,3)];
        Need(rows.Select(r=>r.cfc).SequenceEqual(Missing),"unclassified missing entry");
        foreach(var (id,zone,quest,seq) in rows)
        {
            var sheet=JsonNode.Parse(File.ReadAllBytes(Path.Combine(duty,$"cfc-{id}.json")))!["duty"]!;
            var contract=JsonNode.Parse(File.ReadAllBytes(Path.Combine(duty,"result-contracts",$"{id}.json")))!;
            int size=id is 27 or 32 ? 4 : 8;
            Need((int?)sheet["cfc"]==id && (int?)sheet["totalPlayers"]==size && (int?)sheet["territoryType"]==zone &&
                (int?)sheet["unlock"]?["msqQuest"]?["id"]==quest,$"identity {id}");
            Need((int?)contract["cfc"]==id && (int?)contract["quest"]==quest && (int?)contract["territory"]==zone &&
                (int?)contract["partySize"]==size && (bool?)contract["registered"]==false &&
                contract.AsObject().ContainsKey("finalDeathBinding") && contract["finalDeathBinding"]==null,$"unverified final {id}");
            var clear=contract["clearSequence"]!.AsArray().Select(n=>(int)n!).ToArray();
            Need(seq==0?clear.Length==0:clear.Length==1 && clear[0]==seq,$"result row {id}");
            Need(!File.Exists(Path.Combine(data,"spawns","encounters",$"{zone}.json")),$"new field {id}, review evidence");
        }
    }

    static void GroupCheck(int id,JsonObject info)
    {
        var duty=info["duty"]!;
        var size=(int)duty["totalPlayers"]!;
        Need(size==(id==1010?24:id is 27 or 32?4:8),$"group size {id}");
        if (size==24)
        {
            Need(info["proposedSlots"]==null && info["blockers"]!.AsArray().Any(n=>(string?)n=="party-size-unsupported"),
                "unverified alliance downsized");
            return;
        }
        var slots=info["proposedSlots"]!.AsArray();
        Need(slots.Count==size && slots.Count(s=>(bool?)s!["player"]==true)==1 &&
            slots.Count(s=>(string?)s!["role"]=="tank")==size/4 &&
            slots.Count(s=>(string?)s!["role"]=="healer")==size/4 &&
            slots.Count(s=>(string?)s!["role"]=="damage")==size/2,$"checked party composition {id}");
    }

    enum ArrivalFault { Preflight, AfterPreflight, FieldStart }

    // Disturb only the fresh in-memory test host. The array reference, instance, role
    // assignments and every map identity remain intact.
    static void BadLanding(Bridge h,DutyHost d,FieldWorlds fields,int launch,ArrivalFault fault)
    {
        const int id=4;
        Stage(h,65781,4);
        var service=Field<RunService>(h,"runs");
        string Resources()
        {
            var c=service.GetCharacter(Bridge.Owner,h.CharacterId).Career;
            return JsonSerializer.Serialize(new {c.Gil,c.ClientInventory,c.Progress,c.RewardedQuestIds,c.ClientQuests,
                c.ClientMail,c.ClientStore,c.QuestItems});
        }
        Need(Ok(Send(h,id,"register")),"register for bad landing");
        var session=d.Active!;
        var signature=DutyDifficultyRegistration.Capture(session)!;
        var key=new DutyDifficultyKey(id,session.Duty.Territory,session.Duty.InstanceContentRow);
        var entrance=session.Duty.Entrance!;
        var copy=entrance.ToArray();
        var check=d.FieldAvailable!;
        bool passed=check(session.Duty);
        Need(passed,"registered landing already invalid");
        var before=Resources();
        int? origin=fields.TerritoryOf(h.CharacterId);
        var feet=h.StudyPlayerFeet();
        bool onMap=fields.Present(h.CharacterId);
        var ctx=++serial;
        bool afterPreflight=fault!=ArrivalFault.Preflight;
        int calls=0;
        var map=session.Duty.Territory;
        int? sync=fields.LevelSync.TryGetValue(map,out var oldSync)?oldSync:null;
        var held=fields.HeldPlacements.GetValueOrDefault(map);
        var source=fields.NonceSource;
        var startHook=typeof(FieldWorlds).GetProperty(nameof(FieldWorlds.NonceSource))!;
        string FailFirstStart()
        {
            if (++calls==1) throw new InvalidOperationException("simulated first field start failure");
            return source?.Invoke() ?? Guid.NewGuid().ToString("N")[..12];
        }
        try
        {
            if (fault==ArrivalFault.FieldStart)
            {
                // Inject a single failure *after* leaving the launch field. The ordinary
                // restoration path must re-create the original field on the next call.
                startHook.SetValue(fields,(Func<string>)FailFirstStart);
            }
            else
            {
                Array.Fill(entrance,90000.0);
                Need(signature.Matches(session,key,session.Instance) && !check(session.Duty),"bad coordinates must keep identity and fail landing");
                // Keep one stale preflight answer to simulate an invalidation before arrival.
                if (afterPreflight) d.FieldAvailable=def=>ReferenceEquals(def,session.Duty) ? passed : check(def);
            }
            h.Handle(new JsonObject {["type"]="duty-op",["op"]="commence",["ctx"]=ctx,["answer"]="accept",
                ["instance"]=session.Instance,["cfc"]=id});
        }
        finally
        {
            copy.CopyTo(entrance,0);
            d.FieldAvailable=check;
            if (fault==ArrivalFault.FieldStart) startHook.SetValue(fields,source);
        }
        if (fault==ArrivalFault.FieldStart) Need(calls==(onMap?2:1),"unexpected field restore attempts");
        Need((fields.LevelSync.TryGetValue(map,out var now)?(int?)now:null)==sync &&
            ReferenceEquals(fields.HeldPlacements.GetValueOrDefault(map),held),"failed arrival changed field configuration");
        var messages=h.Drain().Select(line=>JsonNode.Parse(line)!.AsObject()).ToArray();
        var denial=messages.Single(m=>(string?)m["type"]=="duty-result" && (long?)m["ctx"]==ctx);
        Refused(denial,afterPreflight ? "duty-arrival-unavailable" : DutyHost.FieldRefusal);
        Need(d.Active==(afterPreflight ? null : session),"wrong registration state after rejection");
        Need(messages.All(m=>(string?)m["action"] is not ("enter" or "award") &&
            (string?)m["type"] is not ("quest-update" or "inv-loot")),"premature success emitted");
        Need(!h.InDuty && !h.InDutyWorld && !d.Cleared.Contains(id) && Resources()==before,"state or rewards changed");
        Need(fields.Present(h.CharacterId)==onMap && fields.TerritoryOf(h.CharacterId)==origin &&
            h.StudyPlayerFeet()==feet,"launch area changed");
        if (d.Active is not null)
        {
            Need(d.Active==session && session.Phase==DutyPhase.Registered,"invalid queue after rejected landing");
            Need(Ok(Send(h,id,"commence",new(){["answer"]="withdraw"})),"cannot cancel after rejected landing");
        }
        Need(d.Active==null && Ok(Send(h,id,"register")) && d.Active?.Instance!=session.Instance,"retry blocked after rejected landing");
        Need(Ok(Send(h,id,"commence",new(){["answer"]="withdraw"})) && d.Active==null && Resources()==before,
            "retry cancellation changed state");
        Refusals.Add(new {cfc=id,launch,onMap,fault=fault.ToString(),reason=(string?)denial["reason"],calls,retryable=true});
        Console.WriteLine($"PASS bad landing origin={launch} fault={fault} field={onMap} reason={denial["reason"]} retryable=True");
    }

    static void CheckToto(Bridge h,DutySession session,bool trial)
    {
        var state=Field<RunService>(h,"runs").GetCharacter(Bridge.Owner,h.CharacterId).Career.ClientQuests!.Active[66050];
        var token=(string?)typeof(DutySession).GetProperty("TotoRegistration",Private)!.GetValue(session);
        Need(session.Duty.Cfc==1 && session.Duty.FieldFinalOnly==!trial && session.TotoBound==trial &&
            state.Seq==2 && token==state.TotoRun && (token!=null)==trial && !state.TotoReturned && !state.TotoCleared,
            $"CFC 1 final binding confused with quest registration trial={trial}");
    }

    static void FieldGuards(Bridge h,DutyHost d)
    {
        var available=d.FieldAvailable!;
        Need(available!=null,"no combat field guard");
        Stage(h,66726,-1);
        Need(!d.CanEnterField(d.Catalog.Duties[66]) && !d.Unlocked().Contains(66),"unavailable duty listed");
        var check=Inspect(h,66);
        GroupCheck(66,check);
        Need(Binding(check)==DutyHost.FieldRefusal && (bool?)check["readyForFieldCheck"]==false &&
            check["blockers"]!.AsArray().Any(x=>(string?)x==DutyHost.FieldRefusal),"field mismatch not reported");
        var missing=Send(h,66,"register");
        Refused(missing,DutyHost.FieldRefusal);
        Need(!h.InDuty && !h.InDutyWorld && d.Active==null && !d.Cleared.Contains(66),"empty world entered");
        Refused((JsonObject)d.Handle(new JsonObject{["type"]="duty-op",["op"]="register",["cfc"]=66},1,skipUnlock:true)!,
            DutyHost.FieldRefusal);
        var list=Send(h,66,"list");
        Need(Ok(list) && list["unlocked"]!.AsArray().All(x=>(int?)x?["cfc"]!=66),"empty world listed");
        h.Handle(new JsonObject{["type"]="duty-sync"});
        var sync=h.Drain().Select(s=>JsonNode.Parse(s)!).Single(x=>(string?)x["type"]=="duty-state");
        Need(sync["unlocked"]!.AsArray().All(x=>(int?)x!=66),"empty world synced");
        Report.Add(new {cfc=66,loaded=true,register=false,reason=(string?)missing["reason"],world=h.InDutyWorld});
        // Every previously unbound entry must still recruit, enter and leave.
        foreach(var id in Base.Where(x=>x!=66))
        {
            var def=d.Catalog.Duties[id];
            Stage(h,def.UnlockQuest,id==1?2:-1);
            Need(d.CanEnterField(def) && d.Unlocked().Contains(id),$"missing base {id}");
            var binding=Binding(Inspect(h,id));
            Need(binding==(def.Bosses.All(b=>b.RequiredSpawn!=null)?"field-placement":"legacy-names"),$"unexpected legacy binding {id}");
            if (id==3) Need(Field<FieldWorlds>(h,"fields").Territories[1038].Spawns.All(s=>s.BNpcNameId!=548),
                "unadapted Copperbell actor changed, review the ground record");
            Need(def.FieldFinalOnly && def.Bosses.Single(b=>b.Role=="final").RequiredSpawn!=null,$"unbound final {id}");
            Need(Ok(Send(h,id,"register")),$"base registration {id}");
            if (id==1) CheckToto(h,d.Active!,false);
            Need(Ok(Send(h,id,"commence")) && h.InDutyWorld,$"base field {id}");
            var target=def.Bosses.Single(b=>b.Role=="final").BNpcNameId;
            Refused(Send(h,id,"event",new(){["kind"]="boss-down",["bnpcName"]=target}),"duty-field-event-required");
            Refused(Send(h,id,"commence",new(){["answer"]="withdraw"}),"not-registered");
            Need(d.Active?.Phase==DutyPhase.Entered && h.InDutyWorld && !d.Cleared.Contains(id),$"stranded base {id}");
            var active=d.Active!;
            Need(Ok(Send(h,id,"abandon")) && d.Active==null && !h.InDutyWorld && !h.InDuty,$"abandon base {id}");
            if (id==1) CheckToto(h,active,false);
            BaseFields.Add(new {cfc=id,binding,fieldFinalOnly=def.FieldFinalOnly,totoBound=active.TotoBound,entered=true,abandoned=true});
        }
        Stage(h,65781,-1);
        Need(Ok(Send(h,4,"register")),"register before field change");
        d.FieldAvailable=_=>false;
        Refused(Send(h,4,"commence"),DutyHost.FieldRefusal);
        Need(d.Active?.Phase==DutyPhase.Registered && !h.InDuty,"unavailable field in queue");
        Need(Ok(Send(h,4,"commence",new(){["answer"]="withdraw"})) && d.Active==null,"withdraw after field change");
        d.FieldAvailable=available;
        Need(Ok(Send(h,4,"register")) && Ok(Send(h,4,"commence")) && h.InDutyWorld,"retry after recovery");
        d.FieldAvailable=_=>false;
        Need(Ok(Send(h,4,"wipe")) && d.Active?.Wipes==1,"wipe must still work");
        Need(d.Active!.TimedOut(long.MaxValue,60),"expiry check");
        Need(Ok(Send(h,4,"abandon",new(){["mode"]="timeout"})) && !h.InDuty && !h.InDutyWorld,"expiry cleanup");
        d.FieldAvailable=available;
    }

    // The legacy explicitly selected hold path is a separate engineering mode.
    static void RulesOnly()
    {
        Flags(false);
        Environment.SetEnvironmentVariable("OF_DUTY_COMBAT","0");
        var scratch=Path.Combine(Work,"of-selftest-"+Guid.NewGuid().ToString("N"));
        Need(!Directory.Exists(scratch),"scratch exists");
        Directory.CreateDirectory(scratch);
        var saved=Console.Out;
        using var log=new StreamWriter(Path.Combine(Work,"rules.log"));
        Console.SetOut(log);
        try
        {
            using var h=new Bridge(new Reimagined.OriginalFront.Args(Root,scratch,0,130,false,0,true,"RulesOnly",false,
                TestCareerLevel:52,NativeMove:false));
            h.Load();
            h.Handle(new JsonObject{["type"]="hello"});
            _=h.Drain().ToArray();
            var d=Field<DutyHost>(h,"dutyHost");
            Need(!Bridge.DutyCombat && d.FieldAvailable==null,"independent replay changed");
            Need(Binding(Inspect(h,4))=="rules-only","rules-only preflight");
            Stage(h,65781,-1);
            Need(Ok(Send(h,4,"register")) && Ok(Send(h,4,"commence")) && h.InDuty && !h.InDutyWorld,"hold path");
            var award=Send(h,4,"event",new(){["kind"]="boss-down",["bnpcName"]=1206});
            Need(Ok(award) && d.Active?.Phase==DutyPhase.Cleared,"legacy rules-only receipt");
            Need(Ok(Send(h,4,"leave")) && !h.InDuty,"legacy leave");
        }
        finally { Console.SetOut(saved); }
    }

    // Existing receiver, actor and scene rows only. Start the fresh synthetic host in this territory
    // so the launch/return is exercised without adding shortcuts or teleporting a test actor.
    static readonly Dictionary<int,(int Zone,int Npc,int Actor,int Scene)> TurnIns=new()
    {
        [65781]=(128,1000972,1673081,21), [66213]=(132,1000100,1140490,14),
        [66393]=(139,1006343,4260022,6), [69409]=(147,1006657,4270118,13)
    };
    // Career EXP is the project curve. The raw clear receipt carries original units.
    static long Earned(RunService service,Career career)
    {
        var track=service.Catalog.ProgressionTrack(career.SelectedJobId);
        var progress=career.Progress[track];
        return progress.Experience+Enumerable.Range(1,progress.Level-1).Sum(RunService.CareerExperienceToNext);
    }

    static readonly List<object> Receipts=[];
    static readonly List<object> FaultResults=[];
    // Reproduce a position report at the supplied contact after returning from a duty.
    // This is a test positioning aid. It does not exercise client navigation.
    static void StandAtFinaleContact(Bridge h, int zone, int npc, int instance)
    {
        if (Field<int>(h, "territory") != zone) throw new InvalidDataException("Wrong finale area");
        using var table = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(Root,"data/original-client/npcs",$"{zone}.json")));
        var point = table.RootElement.GetProperty("npcs").EnumerateArray().Single(row =>
            row.GetProperty("enpcBaseId").GetInt32()==npc && row.GetProperty("instanceId").GetInt32()==instance)
            .GetProperty("position");
        h.Handle(new JsonObject {["type"]="pos",["x"]=point[0].GetDouble(),["y"]=point[1].GetDouble(),
            ["z"]=point[2].GetDouble(),["rot"]=0.0});
    }
    static bool Finish(Bridge h,QuestDef q,int step,int destination)
    {
        var id=q.Id;
        var (zone,npc,actor,scene)=id switch
        {
            66488 => (132,1006491,4265777,8),
            66055 => (130,1006730,4277023,8),
            70058 => (212,1006692,4259227,36),
            _ => TurnIns.GetValueOrDefault(id)
        };
        var choice=q.Rewards.OptionalItems.Count>0?0:-1;
        var service=Field<RunService>(h,"runs");
        Career Current()=>service.GetCharacter(Bridge.Owner,h.CharacterId).Career;
        JsonObject Submit(int contact,int selected)
        {
            var ctx=++serial;
            h.Handle(new JsonObject{["type"]="quest-op",["ctx"]=ctx,["op"]="complete",["questId"]=id,
                ["seq"]=255,["npc"]=contact,["instance"]=actor,["scene"]=scene,["choice"]=selected});
            return h.Drain().Select(x=>JsonNode.Parse(x)!.AsObject())
                .Single(x=>(long?)x["ctx"]==ctx && (string?)x["type"]=="quest-result");
        }
        bool Rewarded()=>Current().RewardedQuestIds.Contains(id);
        Need(!Rewarded(),$"premature quest award {id}");
        var before=Current();
        long gil=before.Gil,earned=Earned(service,before);
        var prior=FundsAndQuests(h);
        var priorBag=JsonSerializer.Serialize(before.ClientInventory);
        bool NoPay()=>FundsAndQuests(h)==prior && JsonSerializer.Serialize(Current().ClientInventory)==priorBag;
        if (step!=255)
        {
            Need(!Ok(Submit(q.ReceiverNpc,choice)) && !Rewarded() && Step(h,id)==step && NoPay(),$"early turn-in {id}");
            return false;
        }
        Need(npc==q.ReceiverNpc && zone==destination && q.Step(255) is {Type:"report"},$"unexpected report {id}");
        if (id is 69409 or 70058) StandAtFinaleContact(h, zone, npc, actor);
        var path=Path.Combine(Root,"data/original-client");
        using var rows=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(path,"npcs",$"{zone}.json")));
        Need(rows.RootElement.GetProperty("npcs").EnumerateArray().Count(x=>
            x.GetProperty("enpcBaseId").GetInt32()==npc && x.GetProperty("instanceId").GetInt32()==actor)==1,$"receiver {id}");
        using var scenes=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(path,"quests/scenes",$"{id}.json")));
        Need(scenes.RootElement.GetProperty("interactions").EnumerateArray().Count(x=>
            x.GetProperty("sequence").GetInt32()==255 && x.GetProperty("actor").GetProperty("id").GetInt32()==npc &&
            x.GetProperty("headScene").GetInt32()==scene)==1,$"report scene {id}");
        Need(!Ok(Submit(npc+1,choice)) && !Rewarded() && Step(h,id)==255,$"wrong recipient {id}");
        if (choice!=-1) Need(!Ok(Submit(npc,-1)) && !Rewarded() && Step(h,id)==255,$"missing item choice {id}");
        Need(NoPay(),$"rejected quest changed balance {id}");
        int lvl=service.PermanentLevel(before,before.SelectedJobId);
        var expTable=Field<QuestCatalog>(h,"quests").QuestExp!;
        var expectedExp=expTable.Career(q.Rewards.ExpFactor,q.Level,lvl,RunService.CareerExperienceToNext(lvl));
        var expected=q.Rewards.Items.Concat(choice<0?[]:[q.Rewards.OptionalItems[choice]]).ToArray();
        var counts=expected.GroupBy(i=>i.ItemId).ToDictionary(g=>g.Key,g=>(before.ClientInventory?.Count(g.Key)??0)+g.Sum(i=>i.Count));
        var answer=Submit(npc,choice);
        Need(Ok(answer) && Rewarded() && Current().ClientQuests!.Completed.Contains(id) &&
            !Current().ClientQuests!.Active.ContainsKey(id),$"turn-in {id} failed {answer["reason"]}");
        var career=Current();
        var receipt=answer["reward"]!;
        Need((long?)receipt["gil"]==q.Rewards.Gil && (long?)receipt["loot"]?["gil"]==career.Gil &&
            career.Gil==gil+q.Rewards.Gil && (long?)receipt["exp"]==expectedExp && Earned(service,career)==earned+expectedExp,
            $"quest currency or career exp {id}");
        Need(receipt["items"]!.AsArray().Select(x=>((int)x!["item"]!,(int)x!["qty"]!))
            .SequenceEqual(expected.Select(i=>(i.ItemId,i.Count))) &&
            counts.All(p=>career.ClientInventory!.Count(p.Key)==p.Value),$"quest item receipt {id}");
        Receipts.Add(new {quest=id,gil=q.Rewards.Gil,careerExperience=expectedExp,
            items=expected.Select(i=>new {item=i.ItemId,count=i.Count}).ToArray()});
        var keys=career.RewardedQuestIds.ToArray();
        var progress=JsonSerializer.Serialize(career.Progress);
        var inventory=JsonSerializer.Serialize(career.ClientInventory);
        Need(!Ok(Submit(npc,choice)) && Current().RewardedQuestIds.SequenceEqual(keys) &&
            career.Gil==Current().Gil && progress==JsonSerializer.Serialize(Current().Progress) &&
            inventory==JsonSerializer.Serialize(Current().ClientInventory),$"duplicate award {id}");
        return true;
    }

    static void Test(bool trials,int origin=130)
    {
        Flags(trials);
        var scratch=Path.Combine(Work,"of-selftest-"+Guid.NewGuid().ToString("N"));
        Need(!Directory.Exists(scratch),"scratch exists");
        Directory.CreateDirectory(scratch);
        using var log=new StreamWriter(Path.Combine(Work,trials?$"trials-{origin}.log":"base.log")) { AutoFlush=true };
        var saved=Console.Out;
        Console.SetOut(log);
        try
        {
            var launch=new Reimagined.OriginalFront.Args(Root,scratch,0,origin,false,0,true,"Availability",false,TestCareerLevel:52,NativeMove:false);
            using var h=new Bridge(launch) {QuestTrialIds=QuestTrial.FromEnvironment(), StationSwitches=StationTrial.FromEnvironment()};
            h.Load();
            h.Handle(new JsonObject{["type"]="hello"});
            Need(h.Drain().Select(s=>JsonNode.Parse(s)!).Any(m=>(string?)m["type"]=="entered" && (int?)m["territory"]==origin),"entry");
            var d=Field<DutyHost>(h,"dutyHost");
            var q=Field<QuestCatalog>(h,"quests");
            var f=Field<FieldWorlds>(h,"fields");
            var expected=(trials?Results.Select(x=>x.Cfc).Append(66):Base).Order().ToArray();
            var loaded=d.Catalog.Duties.Keys.Order().ToArray();
            saved.WriteLine($"trials {trials} loaded {string.Join(',',loaded)}");
            Need(expected.SequenceEqual(loaded),"host duty set changed");
            foreach(var id in Missing.Where(id=>id!=66).Concat([65,539,1010,1026,1062]))
            {
                var info=Inspect(h,id);
                GroupCheck(id,info);
                Need((bool?)info["duty"]!["loaded"]==false && (bool?)info["readyForFieldCheck"]==false &&
                    Binding(info) is "candidate-open" or "reference-only" or "not-loaded",$"unavailable preflight {id}");
                Refused(Send(h,id,"register"),"unknown-duty");
                Need(!h.InDuty && !h.InDutyWorld && d.Active==null,$"unexpected field {id}");
            }
            foreach(var id in loaded)
            {
                var def=d.Catalog.Duties[id];
                Refused(Send(h,id,"register"),"duty-locked");
                Need(f.IsField(def.Territory)==(id!=66),$"unexpected field {id}");
            }
            if (!trials || origin==139)
            {
                foreach(var fault in Enum.GetValues<ArrivalFault>()) BadLanding(h,d,f,origin,fault);
            }
            if (!trials)
            {
                FieldGuards(h,d);
                return;
            }
            foreach(var (id,quest,step) in Results.Where(row=>
                (TurnIns.TryGetValue(row.Quest,out var report)?report.Zone:130)==origin))
            {
                var def=d.Catalog.Duties[id];
                var questDef=q.Find(quest);
                Need(questDef is {IsTrial:true} && def.UnlockQuest==quest && questDef.Step(step)?.Type=="instance-entry" &&
                    questDef.InstanceCfcIds.Contains(id),$"trial binding missing {id} quest {quest} stage {step}");
                Stage(h,quest,step-1);
                Refused(Send(h,id,"register"),"duty-locked");
                Stage(h,quest,step);
                if (id is 15 or 16 or 830) Equip(h,42);
                var preview=Inspect(h,id);
                if (id is 15 or 16 or 830) Need((bool?)preview["readyForFieldCheck"]==true,"legal equipment failed preflight");
                var binding=Binding(preview);
                var blockers=preview["blockers"]!.AsArray().Select(x=>(string)x!).ToArray();
                Need((bool?)preview["duty"]!["loaded"]==true && binding is "field-placement" or "legacy-names" &&
                    (bool?)preview["readyForFieldCheck"]==(blockers.Length==0),$"field preflight {id}");
                Refused(Send(h,id,"register",new(){["territory"]=def.Territory+1}),"duty-registration-mismatch");
                Need(Ok(Send(h,id,"register")),$"registration {id}");
                var discarded=d.Active!.Instance;
                Need(Ok(Send(h,id,"commence",new(){["answer"]="withdraw"})) && d.Active==null &&
                    Step(h,quest)==step,$"withdraw {id}");
                Need(Ok(Send(h,id,"register")),$"re-registration {id}");
                var session=d.Active!;
                if (id==1) CheckToto(h,session,true);
                Refused(Send(h,id,"commence",new(){["instance"]=discarded}),"duty-registration-mismatch");
                var enter=Send(h,id,"commence",new(){["answer"]="accept"});
                Need(Ok(enter) && h.InDutyWorld && session.Phase==DutyPhase.Entered,$"field {id}");
                if (id==3) Need(f.Territories[1038].Spawns.Count(s=>s.InstanceId==2790179 && s.BNpcBaseId==107 &&
                    s.BNpcNameId==548)==1,"Copperbell existing ground reference");
                var (world,members,living,_)=h.DutyWorldSummary();
                saved.WriteLine($"CFC {id} field {world} members {members} living {living}");
                Need(world && members==def.TotalPlayers && living>0,$"roster {id}");
                var targets=def.Bosses.Where(b=>b.RequiredSpawn!=null).ToArray();
                Need(targets.Length==(id is 15 or 16 ? 3 : id==830 ? 2 : 1),$"expected targets for {id}");
                Need(!Ok(Send(h,id,"event",new(){["kind"]="boss-down",["bnpcName"]=targets[^1].BNpcNameId})) &&
                    session.Phase==DutyPhase.Entered && Step(h,quest)==step,$"accepted name-only event {id}");
                int updates=0;
                var service=Field<RunService>(h,"runs");
                Career Current()=>service.GetCharacter(Bridge.Owner,h.CharacterId).Career;
                var initial=Current();
                long startingGil=initial.Gil,startingExp=Earned(service,initial);
                int level=service.PermanentLevel(initial,initial.SelectedJobId);
                var expTable=q.QuestExp!;
                long original=d.ClearExp.GetValueOrDefault(id);
                long converted=(long)Math.Round(original*(double)RunService.CareerExperienceToNext(level)/
                    expTable.ExpToNext[Math.Clamp(level,1,expTable.ExpToNext.Length)-1]);
                var before=f.LivingMonsters(h.CharacterId);
                foreach(var boss in targets)
                {
                    var (place,basis)=boss.RequiredSpawn!.Value;
                    Need(f.Territories[def.Territory].Spawns.Count(x=>x.InstanceId==place && x.BNpcBaseId==basis && x.BNpcNameId==boss.BNpcNameId)==1,
                        $"no loaded placement in {id}");
                    object? Death(int territory,bool retreat,int row) => d.OnInstanceDefeat(territory,boss.BNpcNameId,retreat,10,place,row);
                    bool Failed(object? answer) => answer is null || answer is JsonObject j && !Ok(j);
                    Need(Failed(Death(def.Territory+1,false,basis)) && Failed(Death(def.Territory,true,basis)) &&
                        Failed(Death(def.Territory,false,basis+1)) && session.Phase==DutyPhase.Entered && Step(h,quest)==step,
                        $"unverified result {id}");
                    Need(Current().Gil==startingGil && Earned(service,Current())==startingExp,$"premature balance {id}");
                    var award=Death(def.Territory,false,basis);
                    Need(award is JsonObject j && Ok(j),$"projected encounter receipt {id}");
                    if (boss==targets[^1])
                    {
                        var receipt=(JsonObject)award!;
                        Need((string?)receipt["action"]=="award" && (bool?)receipt["firstClear"]==true &&
                            (long?)receipt["gil"]==def.ClearGil && (long?)receipt["exp"]==original,$"clear receipt {id}");
                    }
                    // Feed the server-side event through the real reward consumer. There was no combat in this probe.
                    typeof(Bridge).GetMethod("DutyAnswer",Private)!.Invoke(h,[award]);
                    updates+=h.Drain().Count(s=>(string?)JsonNode.Parse(s)!["type"]=="quest-update");
                    if (boss!=targets[^1]) Need(session.Phase==DutyPhase.Entered && Step(h,quest)==step && updates==0,$"premature receipt {id}");
                    Need(Failed(Death(def.Territory,false,basis)),$"duplicate receipt {id}");
                }
                Need(Current().Gil==startingGil+def.ClearGil && Earned(service,Current())==startingExp+converted,
                    $"clear changed funds unexpectedly {id}");
                var next=Step(h,quest);
                Need(session.Phase==DutyPhase.Cleared && d.Cleared.Contains(id),$"no duty award {id}");
                saved.WriteLine($"CFC {id} quest {quest} {step}->{next} updates {updates}");
                Need(updates==1 && next==questDef!.NextSeq(step),$"quest did not advance exactly once for {id}");
                Refused(Send(h,id,"commence",new(){["answer"]="withdraw"}),"not-registered");
                Need(h.InDutyWorld && d.Active==session,$"late withdrawal {id}");
                var exit=Send(h,id,"leave");
                Need(Ok(exit) && (string?)exit["action"]=="return" && !h.InDutyWorld && !h.InDuty && d.Active==null,$"exit {id}");
                Refused(Send(h,id,"leave"),"not-in-duty");
                var arrived=Step(h,quest);
                if (id==1) Need(Current().ClientQuests!.Active[quest] is {TotoReturned:true,TotoCleared:true,Seq:3}, "Toto trial return");
                var report=Finish(h,questDef!,arrived,(int)exit["returnTerritory"]!);
                saved.WriteLine($"CFC {id} turn-in {report} onward {arrived}");
                Report.Add(new {cfc=id,quest,step,territory=def.Territory,loaded=true,world,members,living,binding,blockers,
                    targets=targets.Length,visibleAtStart=targets.Count(b=>before.Any(m=>m.InstanceId==b.RequiredSpawn!.Value.Instance)),
                    gil=def.ClearGil,originalExp=original,careerExp=converted,
                    serverEventAdvancesTo=next,updates,returnTerritory=(int?)exit["returnTerritory"],afterReturn=arrived,report});
            }
        }
        finally { Console.SetOut(saved); }
    }
    // Test inventory only. All items are supplied catalogue rows, including a one-point
    // body swap taking a two-handed THM build from 503/12 to 504/12.
    static void Equip(Bridge h,int target,bool rewardWeapon=false)
    {
        var runs=Field<RunService>(h,"runs");
        Operation Op()=>new($"gear-{++serial}",Bridge.Owner,h.CharacterId);
        int[] slots=[0,2,3,4,6,7,8,9,10,11,12];
        int[] items=target switch
        {
            // Vigil level 43 THM. Two-handed weapon counts twice, 488/12 yields item level 40.
            43=>[rewardWeapon ? 2128 : 2125,2814,3160,3691,3413,3860,4248,4353,4148,4486,4486],
            41 or 42=>[2130,2702,target==42 ? 3108 : 27675,3691,3413,3860,4248,4360,4148,4486,4486],
            115=>[10640,10922,10929,10936,10950,10957,11072,11060,11066,11078,11078],
            _=>throw new ArgumentOutOfRangeException(nameof(target))
        };
        var before=runs.GetInventorySnapshot(Op());
        Need(before.Job=="THM" && before.Level>=(target==43?43:50),"combat profile");
        Need(items.Sum(item=>runs.FindItem(item)!.ItemLevel)+runs.FindItem(items[0])!.ItemLevel==
            (target==43?(rewardWeapon ? 496 : 488):target==41?503:target*12) && runs.FindItem(items[0])!.TwoHanded,"item boundary changed");
        foreach (var (slot,id) in slots.Zip(items))
        {
            var bag=runs.GetInventorySnapshot(Op()).Slots;
            var old=bag.SingleOrDefault(x=>x.Container==InvContainers.Equipped && x.Slot==slot && x.Quantity>0);
            if (old?.ItemId==id) continue;
            bool InBag(SlotChange piece)=>piece.ItemId==id && piece.Quantity==1 && piece.Container!=InvContainers.Equipped &&
                InvContainers.Movable(piece.Container);
            if (!bag.Any(InBag))
            {
                Need(runs.GrantItem(Op(),id,1).Result.Accepted,$"item {id}");
                bag=runs.GetInventorySnapshot(Op()).Slots;
            }
            var piece=bag.Single(InBag);
            var request=new InventoryRequest(old==null?"move":"exchange",piece.Container,piece.Slot,
                SrcItem:id,DstContainer:InvContainers.Equipped,DstSlot:slot,DstItem:old?.ItemId??0);
            Need(runs.InventoryOperate(Op(),request).Result.Accepted,$"equip {id} slot {slot}");
        }
        var after=runs.GetInventorySnapshot(Op());
        Need(after.Job=="THM" && after.ItemLevel==(target==43 ? (rewardWeapon ? 41 : 40) : target) && after.Gil==before.Gil,"equipped profile");
    }

    static string FundsAndQuests(Bridge h)
    {
        var c=Field<RunService>(h,"runs").GetCharacter(Bridge.Owner,h.CharacterId).Career;
        return JsonSerializer.Serialize(new {c.Gil,c.Progress,c.RewardedQuestIds,c.ClientQuests,c.ClientMail,c.ClientStore,c.QuestItems});
    }

    // Verify registration and acceptance with and without the optional read-only preview.
    static void Equipment(int id,bool previewEnabled)
    {
        var (_,quest,step)=Results.Single(e=>e.Cfc==id);
        int launch=id==830?1053:147;
        Flags(true);
        if (!previewEnabled) Environment.SetEnvironmentVariable("OF_DUTY_DIFFICULTY",null);
        var scratch=Path.Combine(Work,"of-selftest-"+Guid.NewGuid().ToString("N"));
        Need(!Directory.Exists(scratch),"scratch exists");
        Directory.CreateDirectory(scratch);
        using var log=new StreamWriter(Path.Combine(Work,$"equipment-{id}-{previewEnabled}.log")) {AutoFlush=true};
        var saved=Console.Out;
        Console.SetOut(log);
        try
        {
            var start=new Reimagined.OriginalFront.Args(Root,scratch,0,launch,false,0,true,"GearProbe",false,
                TestCareerLevel:50,NativeMove:false);
            using var h=new Bridge(start) {QuestTrialIds=QuestTrial.FromEnvironment(),StationSwitches=StationTrial.FromEnvironment()};
            h.Load();
            h.Handle(new JsonObject{["type"]="hello"});
            _=h.Drain().ToArray();
            var runs=Field<RunService>(h,"runs");
            var host=Field<DutyHost>(h,"dutyHost");
            Stage(h,quest,step);
            int? Level()=>runs.ReadDutyDifficulty(Bridge.Owner,h.CharacterId).ItemLevel;
            string Bag()=>JsonSerializer.Serialize(runs.GetCharacter(Bridge.Owner,h.CharacterId).Career.ClientInventory);
            var samples=new List<object>();
            void Probe(string tag,int? expected,bool swapAfter=false)
            {
                var level=Level();
                var funds=FundsAndQuests(h);
                var bag=Bag();
                Need(level==expected,$"unexpected equipment level {level} in {tag}");
                var reason=level switch {null=>"item-level-unknown",<42=>"item-level",_=>null};
                string[]? blockers=null;
                if (previewEnabled)
                {
                    var preview=Inspect(h,id);
                    Need((int?)preview["duty"]!["itemLevelRequired"]==42 && (int?)preview["duty"]!["itemLevelSync"]==60,
                        $"equipment gate {id}");
                    blockers=preview["blockers"]!.AsArray().Select(x=>(string)x!).ToArray();
                    Need(reason==null ? blockers.Length==0 : blockers.SequenceEqual([reason]),$"wrong blockers {id}: {string.Join(',',blockers)}");
                    Need((bool?)preview["readyForFieldCheck"]==(reason==null) && Binding(preview)=="field-placement","preview");
                }
                var entry=Send(h,id,"register");
                bool registered=Ok(entry);
                bool? entered=null;
                string? refused=(string?)entry["reason"];
                Need(Bag()==bag && FundsAndQuests(h)==funds,"read or registration changed profile");
                if (reason!=null)
                {
                    Refused(entry,reason);
                    Need(host.Active==null,"refused registration retained");
                }
                else
                {
                    Need(registered,"eligible registration refused");
                    if (swapAfter) Equip(h,41);
                    Need(Level()==(swapAfter?41:42),"unexpected item level on acceptance");
                    bag=Bag();
                    var decision=Send(h,id,"commence");
                    refused=(string?)decision["reason"];
                    entered=Ok(decision);
                    if (swapAfter)
                    {
                        Refused(decision,"item-level");
                        Need(!h.InDuty && !h.InDutyWorld && host.Active?.Phase==DutyPhase.Registered &&
                            Ok(Send(h,id,"commence",new(){["answer"]="withdraw"})),"withdraw refused");
                        Need(Bag()==bag,"gear changed after rejection");
                    }
                    else Need(entered==true && h.InDutyWorld && Ok(Send(h,id,"abandon")),"valid entry or abandon failed");
                }
                Need(!h.InDuty && !h.InDutyWorld && host.Active==null && !host.Cleared.Contains(id) &&
                    Step(h,quest)==step && FundsAndQuests(h)==funds,"reward or queue left");
                samples.Add(new {tag,level,blockers,registered,atCommence=swapAfter?41:entered.HasValue?level:null,entered,refused});
                saved.WriteLine($"CFC {id} {tag} preview={previewEnabled} ilvl={level} register={registered} entered={entered} refused={refused}");
            }
            Probe("initial",null);
            h.Handle(new JsonObject{["type"]="inv-sync"});
            var inventory=h.Drain().Select(x=>JsonNode.Parse(x)!).Single(m=>(string?)m["type"]=="inv");
            Need((string?)inventory["job"]=="THM" && (int?)inventory["level"]==50 && (int?)inventory["itemLevel"]==1,"starter");
            Probe("starter",1);
            Equip(h,41);
            Probe("below",41);
            Equip(h,42);
            Probe("lower-after-register",42,true);
            Equip(h,42);
            Probe("meets",42);
            Report.Add(new {cfc=id,quest,step,launch,previewEnabled,required=42,sync=60,samples});
            if (id==15 && !previewEnabled) AdmissionFaults(h,host,runs,scratch);
        }
        finally { Console.SetOut(saved); }
    }

    // These records never replace project files. Rebind only the synthetic host's admission reader
    // to two supplied rows copied into its disposable test directory.
    static void AdmissionFaults(Bridge h,DutyHost host,RunService runs,string scratch)
    {
        var source=Path.Combine(Root,"data/original-client");
        var dir=Directory.CreateDirectory(Path.Combine(scratch,"duties")).FullName;
        var table=Path.Combine(Directory.CreateDirectory(Path.Combine(scratch,"e27-level-cap")).FullName,"duty-sync.json");
        JsonObject Duty(int cfc)
        {
            var row=JsonNode.Parse(File.ReadAllBytes(Path.Combine(source,"duties",$"cfc-{cfc}.json")))!;
            return new JsonObject {["schemaVersion"]=1,["duty"]=row["duty"]!.DeepClone()};
        }
        var sync=JsonNode.Parse(File.ReadAllBytes(Path.Combine(source,"e27-level-cap","duty-sync.json")))!;
        JsonNode Level(int cfc)=>sync["duties"]!.AsArray().Single(d=>(int?)d!["cfc"]==cfc)!.DeepClone();
        File.WriteAllText(Path.Combine(dir,"cfc-16.json"),Duty(16).ToJsonString());
        void Rebind(string condition)
        {
            var row=Duty(15);
            var level=Level(15);
            if (condition=="wrong-instance") row["duty"]!["instanceContentRow"]=86;
            if (condition=="wrong-territory") row["duty"]!["territoryType"]=1044;
            if (condition=="other-name") level["name"]=(string?)Level(16)["name"];
            if (condition=="no-minimum") level.AsObject().Remove("itemLevelRequired");
            if (condition=="bad-range") level["itemLevelSync"]=41;
            var list=new JsonArray(Level(16));
            if (condition!="missing") list.Add(level);
            if (condition=="duplicate") list.Add(level.DeepClone());
            var root=new JsonObject{["schema"]="e27-level-cap-duty-sync/1",["duties"]=list};
            File.WriteAllText(Path.Combine(dir,"cfc-15.json"),row.ToJsonString());
            File.WriteAllText(table,root.ToJsonString());
            Need(DutyDifficultyHost.Attach(dir,host,runs,Bridge.Owner,()=>h.CharacterId,Console.WriteLine)==null,
                "optional preview should be disabled");
        }
        void Valid(int id)
        {
            Need(Ok(Send(h,id,"register")) && Ok(Send(h,id,"commence",new(){["answer"]="withdraw"})) &&
                host.Active==null && !h.InDuty && !h.InDutyWorld,$"valid sibling blocked {id}");
        }
        const string reason="duty-eligibility-unavailable";
        foreach(var condition in new[]{"missing","duplicate","wrong-instance","wrong-territory","other-name","no-minimum","bad-range"})
        {
            Stage(h,69409,2);
            var before=FundsAndQuests(h);
            Rebind(condition);
            Refused(Send(h,15,"register"),reason);
            Need(host.Active==null && !h.InDuty && !h.InDutyWorld && FundsAndQuests(h)==before,"bad admission changed progress");
            Stage(h,70058,2);
            Valid(16);
            FaultResults.Add(new {condition,op="register",reason,sibling=16});
        }
        Stage(h,69409,2);
        Rebind("valid");
        Need(Ok(Send(h,15,"register")),"valid admission");
        var funds=FundsAndQuests(h);
        Rebind("missing");
        Refused(Send(h,15,"commence"),reason);
        Need(!h.InDuty && !h.InDutyWorld && host.Active?.Phase==DutyPhase.Registered &&
            Ok(Send(h,15,"commence",new(){["answer"]="withdraw"})) && FundsAndQuests(h)==funds,
            "invalid admission cannot withdraw");
        Rebind("valid");
        Valid(15);
        FaultResults.Add(new {condition="missing",op="commence",reason,retryable=true});
    }

    // Optional slow pass. It uses the host's test-only party relocation command between
    // pulls, not a route, map traversal or an award command. All damage, deaths and
    // receipts must come from normal world ticks.
    static bool Combat(int id,bool adjusted,SyncAudit? sync=null,bool rewardWeapon=false)
    {
        var (_,quest,step)=Results.Single(e=>e.Cfc==id);
        var zone=id==58?132:id==11?155:id==57?139:id==830?1053:147;
        Flags(true);
        if (sync!=null) Environment.SetEnvironmentVariable("OF_DUTY_ITEM_SYNC","1");
        if (adjusted)
        {
            foreach(var flag in new[]{"HP_REFERENCE","HP_ESTIMATES","HP_HISTORICAL","CAST_TRIAL","COMPANION_DODGE"})
                Environment.SetEnvironmentVariable("OF_DUTY_"+flag,"1");
        }
        var scratch=Path.Combine(Work,"of-selftest-"+Guid.NewGuid().ToString("N"));
        Need(!Directory.Exists(scratch),"scratch exists");
        Directory.CreateDirectory(scratch);
        var saved=Console.Out;
        using var log=new StreamWriter(Path.Combine(Work,id==11?(rewardWeapon?"vigil-reward.log":"vigil-probe.log"):sync!=null?$"combat-synced-{id}.log":$"combat-{id}-{adjusted}.log")) {AutoFlush=true};
        Console.SetOut(log);
        try
        {
            if (id is 57 or 11 or 58 && adjusted)
                foreach (var flag in new[]{"OF_DUTY_ITEM_SYNC","OF_MOB_SKILLS","OF_FIELD_ACTION_RANGE"}) Environment.SetEnvironmentVariable(flag,"1");
            var launch=new Reimagined.OriginalFront.Args(Root,scratch,0,zone,true,0,true,"BattleProbe",false,
                TestCareerLevel:id==58 ? 44 : id==11 ? 43 : id==57 ? 34 : adjusted || sync!=null ? 50 : 52,ClientTimed:false,NativeMove:false);
            using var h=new Bridge(launch) { QuestTrialIds=QuestTrial.FromEnvironment(),StationSwitches=StationTrial.FromEnvironment() };
            h.Load();
            h.Handle(new JsonObject{["type"]="hello"});
            h.Handle(new JsonObject{["type"]="ready"});
            if (id!=57) Equip(h,id is 11 or 58 ? 43 : adjusted || sync!=null ? 115 : 42,rewardWeapon);
            Stage(h,quest,step);
            return PlayLoadedCombat(h,id,zone,adjusted,sync,rewardWeapon,saved);
        }
        finally { Console.SetOut(saved); }
    }

    // Shared by the single-duty probes and the continuous relay. Never reseed here.
    static bool PlayLoadedCombat(Bridge h,int id,int zone,bool adjusted,SyncAudit? sync,bool rewardWeapon,TextWriter saved)
    {
            var (_,quest,step)=Results.Single(e=>e.Cfc==id);
            var d=Field<DutyHost>(h,"dutyHost");
            var q=Field<QuestCatalog>(h,"quests").Find(quest)!;
            var fields=Field<FieldWorlds>(h,"fields");
            var actor=h.CharacterId;
            var initialGear=sync!=null ? UnmodifiedGear(h) : null;
            Need(Ok(Send(h,id,"register")) && Ok(Send(h,id,"commence")) && h.InDutyWorld,$"combat start {id}");
            h.Handle(new JsonObject{["type"]="ready"});
            var session=d.Active!;
            var targets=session.Duty.Bosses.Select(b=>b.RequiredSpawn!.Value.Instance).ToArray();
            if (id==11) Need(session.Duty.Territory==1042 && targets.SequenceEqual(new long[]{4001014}), "Vigil target");
            if (id==58) Need(session.Duty.Territory==1047 && targets.SequenceEqual(new long[]{4246177}) && session.Duty.Bosses.Single().RequiredSpawn==(4246177L,239),"Wind target");
            if (id==57) Need(session.Duty.Territory==1046 && targets.Length==1 && session.Duty.Bosses.Single().BNpcNameId==1801, "Titan target");
            var hp=targets.Select(site=>fields.Territories[session.Duty.Territory].Spawns
                .Single(s=>s.InstanceId==site).Template.MaxHealth).ToArray();
            if (adjusted)
            {
                int[] expected=id switch {58=>[47300],11=>[47684],57=>[26070],15=>[66977,77022,108500],16=>[62291,75000,94000],830=>[262421,244634],_=>[]};
                Need(hp.SequenceEqual(expected),$"adjusted HP missing {id} got {string.Join(',',hp)}");
            }
            saved.WriteLine($"CFC {id} mode={adjusted} target HP {string.Join(',',hp)}");
            var seen=new HashSet<long>();
            var defeats=new HashSet<long>();
            int awards=0,updates=0,warps=0,ticks=0,pulls=0;
            double lowestBossHp=100;
            bool fought=false,observedSync=false;
            int tps=Reimagined.Combat.CombatWorld.TicksPerSecond;
            for(; ticks<(id==58?300:720)*tps && h.InDutyWorld && session.Wipes==0 && session.Phase!=DutyPhase.Cleared;ticks++)
            {
                // Simulate walking from the verified landing at z=24 toward the
                // rank-two candidate at z=-16. Stop at z=-6 or on combat.
                if (id==57 && !fought && !h.DutyInCombat && ticks%6==0 && ticks<6*tps)
                    h.Handle(new JsonObject{["type"]="pos",["x"]=0.0,["y"]=0.0,
                        ["z"]=24.0-(ticks+6)*5.0/tps,["rot"]=Math.PI});
                if (id!=57 && sync==null && ticks%(10*tps)==0 && !h.DutyInCombat)
                {
                    h.Handle(new JsonObject{["type"]="command",["name"]="duty next bosses"});
                    pulls++;
                }
                h.Tick();
                if (id==11 && ticks+1 is 30 or 240) DiagnoseVigil(h,ticks+1);
                if (sync!=null && ticks==tps-1)
                {
                    sync.Observe(h,true);
                    Need(h.DutyInCombat && UnmodifiedGear(h)==initialGear,"no synced actors fighting with original equipment");
                    observedSync=true;
                }
                foreach(var line in h.Drain())
                {
                    if (!line.Contains("duty-result") && !line.Contains("quest-update") && !line.Contains("ultima phase two")) continue;
                    var m=JsonNode.Parse(line)!;
                    if ((string?)m["type"]=="duty-result" && (string?)m["action"]=="award")
                    {
                        Need((int?)m["cfc"]==id && (bool?)m["firstClear"]==true && (long?)m["gil"]==session.Duty.ClearGil &&
                            (long?)m["exp"]==d.ClearExp.GetValueOrDefault(id),$"combat receipt {id}");
                        awards++;
                    }
                    if ((string?)m["type"]=="quest-update") updates++;
                    if ((string?)m["reason"]=="ultima phase two") warps++;
                }
                if (ticks%30==0 || session.Phase==DutyPhase.Cleared)
                {
                    fought|=h.DutyInCombat;
                    var targetsNow=fields.DirectorMobs(actor).Where(m=>targets.Contains(m.InstanceId)).ToArray();
                    if (id is 11 or 58)
                    {
                        Need(targetsNow.Length==1,$"CFC {id} missing target");
                        lowestBossHp=Math.Min(lowestBossHp,targetsNow[0].Percent);
                        if (ticks>=120*tps && fought && lowestBossHp==100)
                        {
                            saved.WriteLine($"OPEN CFC {id} stayed at 100% after 120s in combat");
                            break;
                        }
                    }
                    foreach(var m in targetsNow.Where(m=>!m.Held && !m.Dead && m.Percent>0)) seen.Add(m.InstanceId);
                    foreach(var m in targetsNow.Where(m=>!m.Held && m.Dead && seen.Contains(m.InstanceId))) defeats.Add(m.InstanceId);
                    if (ticks%(60*tps)==0) saved.WriteLine($"CFC {id} seconds={ticks/tps} inCombat={h.DutyInCombat} target HP " +
                        string.Join(",",targetsNow.Select(m=>$"{m.InstanceId}={m.Percent:F1}")));
                }
            }
            var advanced=Step(h,quest);
            var cleared=session.Phase==DutyPhase.Cleared;
            var ok=cleared && fought && awards==1 && updates==1 && advanced==q.NextSeq(step) &&
                session.Wipes==0 && seen.SetEquals(targets) && defeats.SetEquals(targets) && warps==(id==830?1:0);
            if (!cleared) Need(awards==0 && updates==0 && advanced==step,"unearned progression");
            if (sync!=null) Need(observedSync && pulls==0 && SyncAudit.Limit(h)==EndgameCap,"synced encounter altered");
            var exit=Send(h,id,cleared?"leave":"abandon");
            Need(Ok(exit) && !h.InDuty && !h.InDutyWorld,"battle exit");
            if (sync!=null) Need(SyncAudit.Limit(h)==null && UnmodifiedGear(h)==initialGear,
                "combat return retained sync or altered gear");
            if (ok && id is 11 or 58)
            {
                // Simulate the scene 7 completion separately from the actual world defeat.
                var destination=id==58 ? 130 : 132;
                Need((int)exit["returnTerritory"]! ==destination && advanced==(id==58?3:4) && pulls==1,$"flight {id}");
                Need(!Finish(h,q,advanced,destination),$"early report {id}");
                JsonObject Arrival()
                {
                    var ctx=++serial;
                    h.Handle(new JsonObject { ["type"]="quest-op", ["ctx"]=ctx, ["op"]="room-arrival",
                        ["questId"]=quest, ["seq"]=advanced, ["scene"]=7 });
                    return h.Drain().Select(line=>JsonNode.Parse(line)!.AsObject())
                        .Single(m=>(long?)m["ctx"]==ctx && (string?)m["type"]=="quest-result");
                }
                Need(Ok(Arrival()) && Step(h,quest)==255 && !Ok(Arrival()),$"arrival credit once {id}");
            }
            var report=ok && Finish(h,q,Step(h,quest),(int)exit["returnTerritory"]!);
            if (ok && id is 11 or 58) Need(report,$"report {id}");
            saved.WriteLine($"CFC {id} cleared={cleared} OK={ok} deaths={defeats.Count}/{targets.Length} ticks={ticks} " +
                $"wipes={session.Wipes} awards={awards} updates={updates} stage={advanced} report={report}");
            if (id==58) Report.Add(new {cfc=id,quest,step,zone,adjusted,hp,awards,updates,warps,ticks,pulls,fought,lowestHp=lowestBossHp,weaponId=2125,returnTerritory=(int?)exit["returnTerritory"],
                defeats=defeats.Order().ToArray(),targets,session.Wipes,cleared,advanced,report,ok});
            else if (id==11) Report.Add(new {cfc=id,quest,step,zone,adjusted,hp,awards,updates,warps,ticks,pulls,fought,lowestVigilHp=lowestBossHp,weaponId=rewardWeapon ? 2128 : 2125,returnTerritory=(int?)exit["returnTerritory"],
                defeats=defeats.Order().ToArray(),targets,session.Wipes,cleared,advanced,report,ok});
            else Report.Add(new {cfc=id,quest,step,zone,adjusted,hp,awards,updates,warps,ticks,pulls,fought,
                defeats=defeats.Order().ToArray(),targets,session.Wipes,cleared,advanced,report,ok});
            return ok && (id!=57 || (report && pulls==0 && (int)exit["returnTerritory"]! ==139));
    }

    public static int Run(string[] args)
    {
        Need(File.Exists(Path.Combine(Work,"bin/DutyAvailability.Checks/release/DutyAvailability.Checks.dll")),"run check.ps1 from this project");
        if (args is ["--titan"] or ["--titan-systems"])
        {
            bool systems=args[0]=="--titan-systems";
            var passed=Combat(57,systems);
            File.WriteAllText(Path.Combine(Work,systems?"titan-systems.json":"titan.json"),JsonSerializer.Serialize(
                new {checks,kind=systems?"offline-titan-thm34-starter-systems-combat":"offline-titan-thm34-starter",missions=Report,questReceipts=Receipts},
                new JsonSerializerOptions{WriteIndented=true})+"\n");
            return passed ? 0 : 1;
        }
        if (args is ["--vigil-systems"] or ["--vigil-reward"])
        {
            bool reward=args[0]=="--vigil-reward";
            var passed=Combat(11,true,rewardWeapon:reward);
            File.WriteAllText(Path.Combine(Work,reward?"vigil-reward.json":"vigil-probe.json"),JsonSerializer.Serialize(
                new {checks,kind="offline-vigil-thm43-systems-boss-positioning-aid",missions=Report,questReceipts=Receipts},
                new JsonSerializerOptions{WriteIndented=true})+"\n");
            return passed ? 0 : 1;
        }
        if (args is ["--wind-systems"])
        {
            var passed=Combat(58,true);
            File.WriteAllText(Path.Combine(Work,"wind-systems.json"),JsonSerializer.Serialize(
                new {checks,kind="offline-wind-thm44-systems-boss-positioning-aid",missions=Report,questReceipts=Receipts},
                new JsonSerializerOptions{WriteIndented=true})+"\n");
            return passed ? 0 : 1;
        }
        if (args is ["--finale-relay"]) return CheckFinaleRelay();
        if (args is ["--leviathan"]) return CheckLeviathan();
        if (args is ["--synced"]) return CheckItemSync();
        if (args is ["--equipment"])
        {
            foreach(var preview in new[]{true,false}) foreach(var id in new[]{15,16,830}) Equipment(id,preview);
            File.WriteAllText(Path.Combine(Work,"equipment.json"),JsonSerializer.Serialize(
                new {checks,kind="offline-inventory-and-duty-thresholds",missions=Report,admission=FaultResults},
                new JsonSerializerOptions{WriteIndented=true})+"\n");
            Console.WriteLine($"EQUIPMENT {checks} assertions. Register, recheck, withdrawal and minimum valid equipment.");
            return 0;
        }
        if (args is ["--combat"] or ["--adjusted"])
        {
            bool adjusted=args[0]=="--adjusted";
            var passed=new[]{15,16,830}.Select(id=>Combat(id,adjusted)).Count(x=>x);
            File.WriteAllText(Path.Combine(Work,adjusted?"adjusted.json":"combat.json"),JsonSerializer.Serialize(
                new {checks,kind="offline-host-combat-party-positioning-aid",missions=Report,questReceipts=Receipts},
                new JsonSerializerOptions{WriteIndented=true})+"\n");
            Console.WriteLine($"FIELD {passed}/3. Synthetic entry, party relocation, world combat.");
            return passed==3 ? 0 : 1;
        }
        Need(args.Length==0,"unexpected arguments");
        SourceGaps();
        RulesOnly();
        Test(false);
        Test(true);
        foreach(var value in TurnIns.Values) Test(true,value.Zone);
        Need(Report.Count==Results.Length+1 && Refusals.Count==6,"incomplete runtime coverage");
        File.WriteAllText(Path.Combine(Work,"results.json"),JsonSerializer.Serialize(
            new {checks,kind="offline-staged-quest-and-synthetic-death-receipts",baseFields=BaseFields,missions=Report,landings=Refusals,questReceipts=Receipts},
            new JsonSerializerOptions{WriteIndented=true})+"\n");
        Console.WriteLine($"PASS {checks} assertions. No client or listener. Synthetic death receipts only.");
        return 0;
    }
}
