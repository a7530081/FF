using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

try
{
    const string Owner = "synthetic-party", Actor = "leader";
    var root = Path.GetFullPath(args.Single());
    string Local(string path) => Path.Combine(root, path);
    var output = new DirectoryInfo(Environment.CurrentDirectory);
    if (output.Parent?.FullName != Local(Path.Combine("work","e27","suite","results")) ||
        !output.Name.StartsWith("duty-party-", StringComparison.Ordinal) ||
        !Guid.TryParseExact(output.Name["duty-party-".Length..],"N",out _) ||
        output.Attributes.HasFlag(FileAttributes.ReparsePoint)) throw new InvalidDataException("Use check.ps1");
    var skills = JobData.LoadManifest(Local("data/jobs"));
    int checks = 0, serial = 0;
    void Check(bool ok, string step)
    {
        if (!ok) throw new InvalidDataException(step);
        ++checks;
    }
    foreach (var job in skills.Jobs.Where(job => !job.IsArtisan))
    foreach (int size in new[]{4, 8})
    {
        var plan = DutyParty.Plan(size, job.PartyRole)!;
        var members = DutyHost.FillParty(plan, job.Id, skills, 50);
        Check(members.Count == size && members.Select(p => p.Job).Distinct().Count() == size, $"{size} unique {job.Id}");
        Check(members.Single(p => p.Slot.Player).Job == job.Id && members.All(p => skills.Job(p.Job).PartyRole == p.Slot.Role),
            $"{size} roles {job.Id}");
        Check(members.Where(p => !p.Slot.Player).All(p => skills.Builds.Any(b => b.JobIds.Contains(p.Job))), $"builds {job.Id}");
    }
    Check(DutyHost.FillParty(DutyParty.Plan(8,"damage")!, "THM", skills, 18).Count == 0, "no second healer at 18");
    Check(DutyHost.FillParty(DutyParty.Plan(8,"damage")!, "GLA", skills, 50).Count == 0, "changed role");
    Check(DutyHost.FillParty(DutyParty.Plan(8,"damage")!, "none", skills, 50).Count == 0, "unknown player");

    // Synthetic party-only registration on real terrain. No production catalogue change,
    // enemies, combat result or reward. The field fixture shares the floor for a negative control.
    const string pack = "state/conversion-cache/territories/w1fa/";
    var collision = TerritoryCollision.Load(Local(pack + "collision/collision.rcol"),"w1fa");
    var parsed = TerritoryCatalog.ReadMap(292,null,Local(pack + "scene/markers.json"),collision);
    var maps = new TerritoryCatalog();
    foreach (var (id,kind) in new[]{(292,"instance"),(90292,"field")})
        ((IDictionary<int,TerritoryMap>)maps.FieldMaps).Add(id, new TerritoryMap
        {
            TerritoryId=id, Kind=kind, BgPath=parsed.BgPath, BgName=parsed.BgName, Collision=collision,
            Exits=[], Pops=parsed.Pops, CityId=null
        });
    var settings = new JsonSerializerOptions(JsonSerializerDefaults.Web);
    settings.Converters.Add(new System.Text.Json.Serialization.JsonStringEnumConverter(JsonNamingPolicy.CamelCase));
    var standard = JsonSerializer.Deserialize<EncounterSet>(File.ReadAllBytes(Local("config/dungeons/totorak-study.json")),settings)!;
    var equipment = new EncounterSettings([standard],questEquipment:skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment())).Equipment;
    var travel = new FieldTravel([],new RideBook([],0),output.FullName,[],FieldFlight.Load(Local("config/travel/flight.json")));
    var duties = DutyCatalog.Load(Local("data/original-client/duties"));
    const int cfc = 59;
    var duty = new DutyDef(cfc, "party-only",292,8,50,50,60,0,[],[],[-16,0,0],null,0) { InstanceContentRow=20004 };
    ((IDictionary<int,DutyDef>)duties.Duties).Add(cfc,duty);
    var feet = new Vector3(-16,0,0);
    long tick = 0;
    foreach (var leader in new[]{"THM","ACN","GLA","CNJ","ARC"})
    {
        Operation Op() => new("duty-party-"+ ++serial, Owner,Actor);
        var path = Path.Combine(output.FullName,"synthetic-"+leader+".json");
        Check(!File.Exists(path),"new fixture");
        using var runs = new RunService(skills,path,CombatCapabilities.Supports,saveMode:SaveMode.Deferred){OriginalKitRuns=true};
        runs.CreateCharacter(Op(), leader);
        runs.GrantCareerExperience(Op(),leader,Enumerable.Range(1,51).Sum(RunService.CareerExperienceToNext));
        var fields = new FieldWorlds(maps,runs,skills,travel,equipment,[]){ClientLoadingHold=false,NonceSource=()=>"party-"+ ++serial};
        fields.LevelSync[292]=50;
        var role = skills.Job(leader).PartyRole;
        var host = new DutyHost(duties,runs,_=>Op(),_=>{},()=> (leader,role,52,Array.Empty<int>(),(90292,-16,0,0,0)));
        host.FieldAvailable = d => d == duty;
        JsonObject Send(string op) => JsonSerializer.SerializeToNode(host.Handle(new JsonObject
            { ["type"]="duty-op",["op"]=op,["cfc"]=cfc },tick))!.AsObject();
        Career Career() => runs.GetCharacter(Owner,Actor).Career;
        void Set(bool enabled, string? jobs=null) =>
            fields.Command(Career(),Op(),"territory-companions",JsonSerializer.SerializeToElement(new { enabled,jobs }),tick,out _);
        void Reject(Action action, string expected)
        {
            try { action(); }
            catch (RuleException e) when (e.Code == expected) { ++checks; return; }
            throw new InvalidDataException("Expected "+expected);
        }
        void NoRecruits() => Check(runs.ListCharacters("companions-"+Owner).All(c => c.ActiveRunId == null),"stale AI run");
        runs.SetFieldCompanions(Op(),false);
        Check(fields.ArriveByClient(Career(),90292,feet,0,++tick,true),"ordinary field");
        Reject(()=>Set(true,"GLA,MRD,CNJ,SCH,ARC,LNC,PGL"),"party-size-unsupported");
        Check(!Career().FieldCompanions && fields.PartyAlive(Actor)==(1,1),"forgery changed preferences");
        Set(true);
        Check(fields.PartyAlive(Actor)==(4,4),"ordinary roster");
        Set(false);
        NoRecruits();
        for (int cycle=0; cycle<2; ++cycle)
        {
            ++tick;
            Check((bool?)Send("register")["accepted"] == true,"register");
            var answer=Send("commence");
            Check((bool?)answer["accepted"] == true,"commence "+answer);
            var active=host.Active!;
            var jobs=answer["party"]!.AsArray().Where(m => !(bool)m!["player"]!).Select(m=>(string)m!["jobId"]!).ToArray();
            Check(jobs.Length==7,"party reply");
            bool Join(IReadOnlyList<string> ids) => fields.TryRecruitDutyParty(Actor,active,ids,tick);
            Check(!Join(jobs),"admit from field");
            Check(fields.ArriveByClient(Career(),292,feet,0,tick,true),"arrival");
            Check(!fields.TryRecruitDutyParty(Actor,active,jobs,tick+1),"outdated arrival");
            Check(!Join(jobs[..6]) && !Join(jobs.Reverse().ToArray()) && !Join(Enumerable.Repeat("GLA",7).ToArray()),"forged party");
            var slot = active.Party[1];
            active.Party[1]=active.Party[0];
            Check(!Join(jobs),"duplicate slot");
            active.Party[1]=slot;
            Check(fields.PartyAlive(Actor)==(1,1) && !Career().FieldCompanions,"invalid roster side effects");
            NoRecruits();
            if (leader == "ARC")
            {
                // Force the last slot to fail after six successful recruits.
                // This isolated fixture reserves the id under a different synthetic owner.
                var slotId = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(
                    System.Text.Encoding.UTF8.GetBytes(Actor + ":damage:2")))[..24].ToLowerInvariant();
                var occupied = "companion-" + slotId;
                runs.CreateCharacter(new Operation("collision", "other", occupied), "GLA");
                Reject(() => Join(jobs), "character-exists");
                Check(fields.PartyAlive(Actor) == (1,1) && !Career().FieldCompanions, "partial rollback");
                Check(runs.GetCharacter("other", occupied).Run == null, "wrong owner affected");
                NoRecruits();
                Check((bool?)Send("abandon")["accepted"]==true, "recover failed admission");
                break;
            }
            Check(Join(jobs) && !Join(jobs),"recruit once");
            Reject(()=>Set(false),"duty-party-locked");
            Reject(()=>Set(true,"GLA"),"duty-party-locked");
            Set(true);
            Check(!Career().FieldCompanions,"duty changed field preferences");
            var view = fields.View(Career(),tick)!;
            Check(fields.PartyAlive(Actor)==(8,8) && view.Self.Companions && view.Companions.Count==7,"live group");
            Check(view.Companions.Select(c=>c.JobId).SequenceEqual(jobs) && view.Companions.Select(c=>c.Id).Distinct().Count()==7,"slot identity");
            Check(view.Companions.Select(c=>(c.X,c.Z)).Distinct().Count()==7,"stacked followers");
            foreach(var c in view.Companions)
                Check(runs.GetCharacter("companions-"+Owner,c.Id).Run is { PermanentLevelAtEntry:50 } run && run.JobId==c.JobId,"sync");
            Check(fields.RestartDutyParty(Actor,feet,0,++tick) && fields.PartyAlive(Actor)==(8,8),"party restart");
            Check((bool?)Send("abandon")["accepted"]==true && active.Phase==DutyPhase.Left,"abandon");
            if(cycle==0)
            {
                Set(false);
                Check(fields.PartyAlive(Actor)==(1,1),"clear roster");
            }
            Check(fields.ArriveByClient(Career(),90292,feet,0,++tick),"field return");
            Check(fields.PartyAlive(Actor)==(1,1) && !Join(jobs) && !Career().FieldCompanions,"clean field");
            NoRecruits();
        }
        fields.Leave(Actor,"test-complete",++tick);
        Check(fields.PartyAlive(Actor)==(0,0),"left");
        Console.WriteLine(leader == "ARC" ? "PASS ARC: interrupted seventh recruit rolled back"
            : $"PASS {leader}: two entries, restart, dismissal and return");
    }
    Console.WriteLine($"PASS {checks} checks; synthetic roster only, no duty clearance");
    return 0;
}
catch (Exception e)
{
    Console.Error.WriteLine(e);
    return 1;
}
