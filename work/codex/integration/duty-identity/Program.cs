// Synthetic host only. No socket, save argument, direct rewards or front-end executable.
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

try { return Identity.Run(args.Single()); }
catch (Exception e) { Console.Error.WriteLine(e); return 1; }

internal static class Identity
{
    static readonly string Root = Directory.GetCurrentDirectory();
    static readonly string Out = Path.Combine(Root, "work/e27/suite/duty-identity");
    const BindingFlags Private = BindingFlags.Instance | BindingFlags.NonPublic;
    static T Field<T>(object owner,string name) =>
        (T)(owner.GetType().GetField(name,Private)?.GetValue(owner) ?? throw new InvalidOperationException(name));
    static int checks;
    static int unsafeResults;
    static int serial;
    static readonly TextWriter Report = Console.Out;
    // Independent expectations from the already reviewed encounter placements.
    record Target(int Name,long Site,int Base);
    static readonly Dictionary<int,Target[]> Expected = new()
    {
        [1] = [new(444,3446839,259)],
        [2] = [new(73,1332316,76)],
        [3] = [new(101,2790304,112)],
        [4] = [new(1206,3978771,417)],
        [56] = [new(1185,4126276,207)],
        [15] = [new(557,4248226,1882),new(2116,4248840,1883),new(2118,4302710,1438)],
        [16] = [new(2134,4304853,1972),new(2135,4305469,1437),new(2136,4305650,1441)],
        [830] = [new(2137,4305689,1974),new(2137,4305719,1975)]
    };
    static void Need(bool ok, string reason)
    {
        ++checks;
        if (!ok) throw new InvalidDataException(reason);
    }
    static void Guard(bool ok,string failure)
    {
        ++checks;
        if (!ok) { ++unsafeResults; Report.WriteLine("FAIL " + failure); }
    }
    static void Flags(string profile)
    {
        foreach (var key in Environment.GetEnvironmentVariables().Keys.OfType<string>()
            .Where(n => n.StartsWith("OF_", StringComparison.OrdinalIgnoreCase)))
            Environment.SetEnvironmentVariable(key, null);
        Environment.SetEnvironmentVariable("OF_PARALLEL_WALK_GRAPH","1");
        if (profile == "systems")
        {
            Environment.SetEnvironmentVariable("OF_LOCAL_SERVICES",profile);
            var type = typeof(Bridge).Assembly.GetType("Reimagined.OriginalFront.LocalServiceProfile",true)!;
            Need(type.GetMethod("Apply",BindingFlags.Static | BindingFlags.NonPublic)!.Invoke(null,null) is true, "service selector");
            return;
        }
        Environment.SetEnvironmentVariable("OF_DUTY","1");
        if (profile == "base") return;
        Need(profile == "bound", "unknown profile");
        foreach (var key in new[]{"SCENES_NEW","QUEST_VARS","QUEST_EOBJ","QUEST_EOBJ_SPAWN","QUEST_ALLOW_HANDOVER",
            "QUEST_REPORT_TRADE","COPPERBELL_ARENA","QB44","QB45","QB5061","QB_PROMPT","ROOM_WARP","DUTY_COMBAT",
            "DUTY_TOTO_TRIAL","DUTY_CASTRUM_TRIAL","DUTY_PRAETORIUM_TRIAL","DUTY_ULTIMA_TRIAL"})
            Environment.SetEnvironmentVariable("OF_"+key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_BATTLE","instance");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65781,66213,66196,65879,66050,69409,70058");
    }

    // Only the brand-new test role owns this in-memory log. Quest locks are tested separately.
    static void Stage(Bridge h,int quest)
    {
        var store = Field<object>(Field<RunService>(h,"runs"),"store");
        var op = new Operation($"identity-{++serial}",Bridge.Owner,h.CharacterId);
        Func<object,bool> setup = state =>
        {
            var careers = (SortedDictionary<string,Career>)state.GetType().GetProperty("Careers")!.GetValue(state)!;
            var career = careers[h.CharacterId];
            Need(career.OwnerId == Bridge.Owner,"synthetic character ownership");
            var log = career.ClientQuests = new ClientQuestLog();
            log.Completed.Add(quest);
            return true;
        };
        var method = store.GetType().GetMethod("Mutate")!.MakeGenericMethod(typeof(bool));
        Need(method.Invoke(store,[op,new {quest},setup]) is true,"fixture setup");
    }
    static JsonObject Send(Bridge h,int id,string op,JsonObject? request = null)
    {
        long ctx = ++serial;
        request ??= new();
        request["type"]="duty-op"; request["op"]=op; request["ctx"]=ctx; request["cfc"]=id;
        h.Handle(JsonNode.Parse(request.ToJsonString())!.AsObject());
        return h.Drain().Select(s=>JsonNode.Parse(s)!.AsObject()).Single(m=>(long?)m["ctx"]==ctx);
    }
    static bool Accepted(object? row) => row is JsonObject r && (bool?)r["accepted"]==true;
    static void Start(Bridge h,int id)
    {
        var reg = Send(h,id,"register");
        Need(Accepted(reg),$"{id} register {reg["reason"]}");
        var entry = Send(h,id,"commence");
        Need(Accepted(entry) && h.InDutyWorld,$"{id} enter {entry["reason"]}");
    }
    static void Equip(Bridge h)
    {
        var service=Field<RunService>(h,"runs");
        Operation Op()=>new($"gear-{++serial}",Bridge.Owner,h.CharacterId);
        // Synthetic THM set at the exact item level gate, supplied by the availability fixture.
        (int slot,int item)[] set=[(0,2130),(2,2702),(3,3108),(4,3691),(6,3413),(7,3860),
            (8,4248),(9,4360),(10,4148),(11,4486),(12,4486)];
        foreach (var (slot,item) in set)
        {
            Need(service.GrantItem(Op(),item,1).Result.Accepted,$"synthetic item {item}");
            var bag=service.GetInventorySnapshot(Op()).Slots;
            var src=bag.Single(p=>p.ItemId==item && p.Quantity==1 && p.Container!=InvContainers.Equipped && InvContainers.Movable(p.Container));
            var prev=bag.SingleOrDefault(p=>p.Container==InvContainers.Equipped && p.Slot==slot && p.Quantity>0);
            var req=new InventoryRequest(prev==null?"move":"exchange",src.Container,src.Slot,SrcItem:item,
                DstContainer:InvContainers.Equipped,DstSlot:slot,DstItem:prev?.ItemId??0);
            Need(service.InventoryOperate(Op(),req).Result.Accepted,$"synthetic slot {slot}");
        }
        Need(service.GetInventorySnapshot(Op()).ItemLevel==42,"synthetic equipment below gate");
    }
    static void Check(Bridge h,string profile,int id)
    {
        var host = Field<DutyHost>(h,"dutyHost");
        var fields = Field<FieldWorlds>(h,"fields");
        var def = host.Catalog.Duties[id];
        var expected = Expected[id];
        var last = expected[^1];
        var spawns = fields.Territories[def.Territory].Spawns;
        Need(host.CanEnterField(def) && def.Bosses.Count(b=>b.Role=="final" && b.BNpcNameId==last.Name)==1,$"{id} final identity");
        foreach (var actor in expected)
            Need(spawns.Count(x=>x.InstanceId==actor.Site && x.BNpcBaseId==actor.Base && x.BNpcNameId==actor.Name)==1,$"{id} missing field placement");
        if (id==15) Equip(h);
        Stage(h,def.UnlockQuest);
        Start(h,id);
        var active = fields.DirectorMobs(h.CharacterId).Where(m=>!m.Dead && !m.Held).Select(m=>m.InstanceId).ToHashSet();
        var same = spawns.Where(s=>s.BNpcNameId==last.Name).ToArray();
        var extras = same.Where(x=>!expected.Any(y=>x.InstanceId==y.Site && x.BNpcBaseId==y.Base)).ToArray();
        var bound = def.Bosses.Any(b=>b.Role=="final" && b.RequiredSpawn==(last.Site,last.Base));
        Need(bound && def.FieldFinalOnly==(profile!="bound"),$"{id} trial leakage");
        Report.WriteLine($"{profile} cfc={id} finalBound={bound} sameName={same.Length} extra={extras.Length} liveExtra={extras.Count(x=>active.Contains(x.InstanceId))} actors=" +
            string.Join(",",same.Select(s=>$"{s.InstanceId}/{s.BNpcBaseId}/{s.Template.MaxHealth}/"+(active.Contains(s.InstanceId)?"live":"held"))));
        if (id==56)
        {
            Need(extras.Length==1 && extras[0].InstanceId==4126284 && extras[0].BNpcBaseId==401, "unexpected alternate");
            Guard(!active.Contains(4126284), $"{profile} CFC 56 alternate present on arrival");
            Need(active.Contains(last.Site),"no ranked actor");
            if (profile=="systems") Need(same.Single(x=>x.InstanceId==last.Site).Template.MaxHealth==12800 &&
                extras[0].Template.MaxHealth==420,"reference HP changed");
        }
        if (id==830) Need(active.Contains(expected[0].Site) && !active.Contains(last.Site),"both phases active");
        // A routine release from the CFC 4 director must not expose held same-name
        // alternates in another duty. Exercise this separately from the award rules.
        var release = id switch
        {
            56 => new long[]{4126284,4126281},
            15 => [4249676],
            16 => [4329501,4312515],
            830 => [4305719],
            4 => [3978771],
            _ => []
        };
        if (release.Length>0)
        {
            var held = fields.DirectorMobs(h.CharacterId).Where(m=>m.Held).Select(m=>m.InstanceId).ToHashSet();
            if (id!=56) Need(release.All(held.Contains),$"unexpected initial actor set {id}");
            h.Handle(new JsonObject {["type"]="duty-director",["op"]="release",["layouts"]=JsonSerializer.SerializeToNode(release)});
            _=h.Drain().ToArray();
            var after = fields.DirectorMobs(h.CharacterId).Where(m=>m.Held).Select(m=>m.InstanceId).ToHashSet();
            if (id==4) Need(!after.Contains(last.Site),"legitimate release of held final");
            else Guard(release.All(after.Contains),$"{profile} cfc={id} unexpected director release");
        }
        var session = host.Active!;
        Need(session.TotoBound==(id==1 && profile=="bound"), $"{id} optional receipt leakage");
        var raw = Send(h,id,"event",new(){["kind"]="boss-down",["bnpcName"]=last.Name});
        Need(!Accepted(raw) && session.Phase==DutyPhase.Entered,$"{id} client name-only event");
        object? Death(Target e,bool retreat=false,int? zone=null) =>
            host.OnInstanceDefeat(zone ?? def.Territory,e.Name,retreat,30,e.Site,e.Base);
        Need(!Accepted(Death(last,true)) && !Accepted(Death(last,false,def.Territory+1)) &&
            !Accepted(Death(last with {Name=-1})) && session.Phase==DutyPhase.Entered,$"{id} retreat/territory/name mismatch");
        // These events model the server observer, never messages sent to the client or a network service.
        var bad = extras.Select(x=>new Target(x.BNpcNameId,x.InstanceId,x.BNpcBaseId)).ToList();
        bad.AddRange([last with {Base=last.Base+9999},last with {Site=last.Site+999999},last with {Site=0,Base=0}]);
        if (id==830) bad.Add(last);
        foreach (var bogus in bad)
        {
            var answer = Death(bogus);
            var blocked = !Accepted(answer) && session.Phase==DutyPhase.Entered && session.BossesDown.Count==0 &&
                !session.UltimaSecondPhase && !host.Cleared.Contains(id);
            Guard(blocked,$"{profile} cfc={id} target={bogus.Site}/{bogus.Base} accepted={Accepted(answer)} phase={session.Phase}");
            if (!blocked) break;
        }
        if (session.Phase==DutyPhase.Entered)
        {
            for (int index=0;index<expected.Length;index++)
            {
                var target=expected[index];
                var answer=Death(target);
                bool final=index==expected.Length-1;
                Need(Accepted(answer) && session.Phase==(final?DutyPhase.Cleared:DutyPhase.Entered) &&
                    host.Cleared.Contains(id)==final,$"{id} canonical {target.Site}/{target.Base}");
                Need(!Accepted(Death(target)),$"{id} duplicate {target.Site}");
            }
        }
        string op = session.Phase == DutyPhase.Cleared ? "leave" : "abandon";
        var exit = Send(h,id,op);
        Need(Accepted(exit) && host.Active==null && !h.InDutyWorld,$"{id} exit {exit["reason"]}");
    }
    // Simulate absent source files without changing or copying the project data.
    // Feed the actual unbound result back into this probe's private catalogue.
    static void MissingRows(Bridge h,string scratch)
    {
        var d=Field<DutyHost>(h,"dutyHost");
        var source=DutyCatalog.Load(Path.Combine(Root,"data/original-client/duties"));
        var miss=Path.Combine(scratch,"missing/duties");
        Need(!Directory.Exists(Path.Combine(scratch,"missing")),"unexpected fixture files");
        var diagnostics=new List<string>();
        var recoverable=source.BindFieldFinals(miss,diagnostics.Add);
        Need(diagnostics.Count==5 && diagnostics.All(x=>!x.Contains(scratch)),"missing bindings diagnostics");
        var table=(Dictionary<int,DutyDef>)d.Catalog.Duties;
        foreach (int id in new[]{1,2,3,4,56})
        {
            var original=table[id];
            var missing=recoverable.Duties[id];
            Need(original.FieldFinalOnly && !missing.FieldFinalOnly && missing.Bosses.Single(b=>b.Role=="final").RequiredSpawn==null &&
                diagnostics.Any(x=>x.Contains($"CFC {id}:",StringComparison.Ordinal)), $"unbound row {id}");
            Need(d.CanEnterField(original) && !d.CanEnterField(missing), $"availability after loss {id}");
            Stage(h,original.UnlockQuest);
            try
            {
                table[id]=missing;
                var answer=Send(h,id,"register");
                Need(!Accepted(answer) && (string?)answer["reason"]==DutyHost.FieldRefusal &&
                    d.Active==null && !h.InDutyWorld && !d.Cleared.Contains(id),$"unbound registration {id}");
            }
            finally { table[id]=original; }
            Need(d.CanEnterField(original), $"registration did not recover {id}");
        }
        Report.WriteLine("absent encounter input: five unbound registrations rejected; verified rows restored");
    }
    public static int Run(string profile)
    {
        Flags(profile);
        var scratch=Path.Combine(Out,"of-selftest-"+Guid.NewGuid().ToString("N"));
        Need(!Directory.Exists(scratch),"fixture directory reused");
        Directory.CreateDirectory(scratch);
        using var trace = new StreamWriter(Path.Combine(scratch,"probe.log")) {AutoFlush=true};
        Console.SetOut(trace);
        try
        {
            var cfg = new Reimagined.OriginalFront.Args(Root,scratch,0,130,false,0,true,"Identity",false,TestCareerLevel:52,NativeMove:false);
            using var h = new Bridge(cfg){QuestTrialIds=QuestTrial.FromEnvironment(), StationSwitches=StationTrial.FromEnvironment()};
            h.Load();
            h.Handle(new JsonObject {["type"]="hello"});
            Need(h.Drain().Select(s=>JsonNode.Parse(s)!).Any(x=>(string?)x["type"]=="entered" && (int?)x["territory"]==130),"synthetic arrival");
            if (profile=="base") MissingRows(h,scratch);
            foreach (int id in profile=="bound" ? new[]{56,1,2,3,4,15,16,830} : new[]{56,1,2,3,4}) Check(h,profile,id);
            Report.WriteLine($"profile={profile} checks={checks} failures={unsafeResults}");
            return unsafeResults==0 ? 0 : 1;
        }
        finally { Console.SetOut(Report); }
    }
}
