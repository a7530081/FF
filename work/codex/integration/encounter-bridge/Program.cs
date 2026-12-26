using System.Numerics;
using System.Reflection;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Server;

// Exercise the actual opt-in loader against small copies of the existing
// layout identities. No services, sockets, processes, save directories or
// conversion cache are required.
static void Need(bool value, string message)
{
    if (!value) throw new InvalidOperationException(message);
}
if (args.Length != 1) throw new ArgumentException("pass the repository root");
string root = Path.GetFullPath(args[0]);
string data = Path.Combine(root,"data","original-client","spawns","encounters");
var apply = typeof(FieldSpawn).Assembly.GetType("Reimagined.Server.DutyCastTrial", true)!
    .GetMethod("Apply", BindingFlags.Static | BindingFlags.NonPublic)!;
FieldSpawn Exercise(int zone, int name, int body, long instance, int level, params int[] ids)
{
    var path = Path.Combine(data,$"{zone}.json");
    using var dataset = JsonDocument.Parse(File.ReadAllBytes(path));
    var doc = dataset.RootElement;
    var group = doc.GetProperty("ambient").EnumerateArray()
        .Single(g => g.GetProperty("groupKey").GetString() == $"{zone}.ambient.{name}.{body}");
    var point = group.GetProperty("points").EnumerateArray().Single();
    Need(point.GetProperty("level").GetInt32()==level && point.GetProperty("instanceId").GetInt64()==instance,
        "layout no longer matches");
    var xyz = point.GetProperty("position").EnumerateArray().Select(x => x.GetSingle()).ToArray();
    string text = group.GetProperty("bnpcName").GetProperty("tcName").GetProperty("value").GetString()!;
    string bg = doc.GetProperty("territory").GetProperty("bg").GetString()!;
    var map = new TerritoryMap { TerritoryId=zone, BgName=bg, BgPath=bg, Kind="instance",
        Exits=[], Pops=new Dictionary<long,TerritoryPop>() };
    var template = new EnemyDefinition("actor",text,new CombatPoint(xyz[0],xyz[2],xyz[1]),MaxHealth:10000,
        Attacks:[new EnemyAttackDefinition("field-strike")], Level:level);
    var spawn = new FieldSpawn("actor",instance,$"{zone}.ambient.{name}.{body}",name,text,body,level,
        new Vector3(xyz[0],xyz[1],xyz[2]),0,"passive",0,0,100,120,0,null,1,1,template,"trial-fixture");
    FieldSpawn Load(FieldSpawn candidate, bool error=false)
    {
        var spawns = new List<FieldSpawn> { candidate };
        var issues = new List<string>();
        apply.Invoke(null,[map,path,spawns,issues]);
        Need(issues.Any()==error && spawns.Count==1, $"zone {zone} {string.Join(" ",issues)}");
        return spawns[0];
    }
    Environment.SetEnvironmentVariable("OF_DUTY_CAST_TRIAL","0");
    Need(Load(spawn)==spawn,"disabled trial changed the actor");
    Environment.SetEnvironmentVariable("OF_DUTY_CAST_TRIAL","1");
    var wrong = spawn with { BNpcBaseId=401 };
    Need(Load(wrong,true)==wrong,"wrong base was accepted");
    var changed = spawn with { Template=template with { Attacks=[new EnemyAttackDefinition("existing")] } };
    Need(Load(changed)==changed,"overwrote an authored kit");
    var boss = Load(spawn);
    Need(boss.Template.IsBoss && boss.Template.Attacks!.Select(a=>a.ActionId).SequenceEqual(ids),
        $"missing or reordered casts in {zone}");
    Need(Load(boss)==boss,"double binding");
    return boss;
}

var catalog = JobData.LoadManifest(Path.Combine(root,"data","jobs"));
void Replay(FieldSpawn spawn)
{
    // Synthesize one throwaway actor and drive the bound production attack
    // definitions directly. No character editor or persistent run is opened.
    var game = new CombatWorld(catalog);
    var run = new RunState { Id="encounter-fixture", CharacterId="probe", JobId="THM",
        BuildId="thm.foundation", PermanentLevelAtEntry=spawn.Level };
    run.Abilities["thm.blizzard"]=1;
    var boss = spawn.Template;
    var start = boss.Position with { Z=boss.Position.Z+1 };
    game.AddActor("probe", run, start, bonusHealth:10000);
    game.SetAutoCast("probe",false);
    game.AddEnemy(boss,"probe");
    // Force only the fixture's HP boundaries. Production cooldown selection,
    // target acquisition, warnings, hit tests and resolutions run normally.
    var enemies = (System.Collections.IDictionary)typeof(CombatWorld)
        .GetField("enemies",BindingFlags.NonPublic|BindingFlags.Instance)!.GetValue(game)!;
    var actor = enemies[boss.Id]!;
    void SetHp(int percent) => actor.GetType().GetProperty("Health")!
        .SetValue(actor, boss.MaxHealth*percent/100);
    var events = new List<CombatEvent>();
    void Advance(int seconds)
    {
        var before=game.LastEventSequence;
        for (int i=0;i<seconds;i++) game.Advance(CombatWorld.TicksPerSecond);
        var batch=new List<CombatEvent>();
        game.EventsSince(before,batch);
        events.AddRange(batch);
    }
    int Resolved(int id) => events.Count(e=>e.Kind=="enemy-attack-resolved" && e.SourceActionId==id);
    bool Hit(int id) => events.Any(e=>e.Kind=="enemy-hit" && e.SourceActionId==id && e.Amount>0);
    Advance(15);
    if (spawn.BNpcNameId==1185)
    {
        Need(Hit(453) && Hit(454),"instant abilities did not hit");
        Need(game.TryGetActor("probe",out var end,out _,out _) && end.Distance(start)>3.9,"burst did not push");
        return;
    }
    Need(Hit(641) && Hit(642) && Resolved(651)==0 && Resolved(650)==0, "premature phase switch");
    SetHp(79);
    Advance(16);
    Need(Resolved(651)==1 && Hit(650),"first impact or landslide missing");
    var first = events.First(e=>e.Kind=="enemy-attack-resolved" && e.SourceActionId==651);
    var line = events.First(e=>e.Kind=="enemy-telegraph" && e.SourceActionId==650);
    var impact = events.First(e=>e.Kind=="enemy-attack-resolved" && e.SourceActionId==650);
    Need(line.Tick > first.Tick && impact.Tick - line.Tick == 3*CombatWorld.TicksPerSecond,
        "incorrect line warning");
    Need(game.TryGetActor("probe",out var after,out _,out _) && after.Distance(start)>7.9,"line did not push");
    SetHp(49);
    Advance(21);
    Need(Resolved(651)==2 && Resolved(650)>=2,"phase repeated or stopped attacks");
}

string? mob = Environment.GetEnvironmentVariable("OF_MOB_SKILLS");
string? trial = Environment.GetEnvironmentVariable("OF_DUTY_CAST_TRIAL");
string? scale = Environment.GetEnvironmentVariable("OF_MOB_DAMAGE_SCALE");
try
{
    Environment.SetEnvironmentVariable("OF_MOB_DAMAGE_SCALE","0.25");
    Environment.SetEnvironmentVariable("OF_MOB_SKILLS","1");
    var fire = Exercise(1045,1185,207,4126276,20,872,453,454);
    var earth = Exercise(1046,1801,246,4039257,34,872,651,651,650,641,642);
    var f = fire.Template.Attacks!;
    var e = earth.Template.Attacks!;
    foreach (var hit in new[] {f[1], f[2], e[4], e[5]})
        Need(hit.TelegraphSeconds==.01 && !hit.AvoidableGroundWarning &&
            hit.Interruptible is false && hit.DamagePercent>0 && !hit.TargetsPlayerPosition, "instant mismatch");
    Need(f[1] is { Shape:"cone", AngleDegrees:120, Radius:16 } &&
         f[2] is { Shape:"circle", Radius:16, KnockbackMeters:4 }, "fire geometry");
    Need(e[1] is { HealthBelow:.8, Once:true, TelegraphSeconds:4.5 } &&
         e[2] is { HealthBelow:.5, Once:true, TelegraphSeconds:4.5 } &&
         e[1].Id!=e[2].Id && e[2].AfterResolved==e[1].Id && e[3].AfterResolved==e[1].Id,
         "phase dependency");
    Need(e[3] is { Shape:"line", Radius:35, InnerRadius:3, TelegraphSeconds:3,
        KnockbackMeters:8, AvoidableGroundWarning:true } && !e[3].TargetsPlayerPosition,
        "landslide footprint");
    Replay(fire);
    Replay(earth);
    Console.WriteLine("PASS CFC 56/57 | 2 normal attacks, 4 instants, 2 one-shot transitions, 1 telegraphed line");
}
finally
{
    Environment.SetEnvironmentVariable("OF_MOB_DAMAGE_SCALE",scale);
    Environment.SetEnvironmentVariable("OF_MOB_SKILLS",mob);
    Environment.SetEnvironmentVariable("OF_DUTY_CAST_TRIAL",trial);
}
