using System.Collections;
using System.Numerics;
using System.Reflection;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Server;

try
{
    RunChecks(args);
}
catch (Exception error)
{
    Console.Error.WriteLine($"FAIL {error.GetType().Name}: {error.Message}");
    Environment.ExitCode=1;
}

static void RunChecks(string[] args)
{
string root=args[0], scratch=args[1];
const string flag="OF_SASTASHA_PRESENCE";
var ids=new long[]{3982023,3982024,4125433,4125434,4106638,4106641};
var catalog=TerritoryCatalog.Load(root,false);
void Need(bool ok,string message){if(!ok)throw new InvalidDataException(message);}
Need(catalog.RegisterInstance(1036,"s1d1","Sastasha"),"map");
var map=catalog.FieldMaps[1036];
var file=Path.Combine(root,"data/original-client/spawns/encounters/1036.json");
List<FieldSpawn> Read(string? value,string? path=null)
{
    Environment.SetEnvironmentVariable(flag,value);
    return FieldTerritory.ReadDatasetSpawns(map,path??file,new Dictionary<int,EnemyDefinition>(),[]);
}
var off=Read(null);
var on=Read("1");
var patrol=typeof(FieldTerritory).GetMethod("PatrolOf",BindingFlags.NonPublic|BindingFlags.Static)!;
bool Linked(FieldSpawn spawn) => patrol.Invoke(null,[spawn]) is not null;
var joined=on.Where(Linked).Select(m=>m.InstanceId).ToHashSet();
Console.WriteLine("local patrol eligibility "+joined.Count);
Need(!off.Any(Linked) && !on.Where(Linked).Any(f=>Linked(f with {})),"ungated patrol capability");
Need(joined.Count == 35 && !joined.Contains(4106638),"reviewed patrol roster");
foreach (var defect in new[]{"linkGroup","linkRange","linkCountLimit","linkOverride","linkParent","linkFamily","linkReply",
    "layerGroupId","position","nonpopRaw","activeType","membership","overlap","missing","wrongName","rank","badType","absent"})
{
    var data=JsonNode.Parse(File.ReadAllBytes(file))!;
    var group=data["ambient"]!.AsArray().Single(g=>(string?)g!["groupKey"]=="1036.ambient.342.983")!;
    var points=group["points"]!.AsArray();
    var row=points.Single(p=>(int)p!["instanceId"]! == 3981883)!;
    switch(defect)
    {
        case "layerGroupId":row[defect]=82747;break;
        case "position":row["position"]![0]=-97.46;break;
        case "nonpopRaw":row[defect]=1;break;
        case "activeType":row["aggroRaw"]![defect]=1;break;
        case "membership":row["instanceId"]=3900000;break;
        case "overlap":points.Single(p=>(int)p!["instanceId"]! == 3981843)!["linkRaw"]!["linkGroup"]=162;break;
        case "missing":points.Remove(row);break;
        case "wrongName":group["bnpcName"]!["id"]!["value"]=344;break;
        case "rank":group["x_arr"]!["bnpcBaseSheet"]!["value"]!["rank"]=1;break;
        case "badType":row["linkRaw"]!["linkRange"]="50";break;
        case "absent":row.AsObject().Remove("linkRaw");break;
        case "linkGroup":row["linkRaw"]![defect]=161;break;
        case "linkCountLimit":row["linkRaw"]![defect]=2;break;
        default:row["linkRaw"]![defect]=9;break;
    }
    var altered=Path.Combine(scratch,"patrol.json");
    File.WriteAllText(altered,data.ToJsonString());
    var gated=Read("1",altered).Where(Linked).Select(s=>s.InstanceId).ToHashSet();
    Need(!gated.Overlaps([3981883,3981886]) && gated.IsSupersetOf([4056170,4056171]),"patrol mutation "+defect);
}
Console.WriteLine("PASS 18 malformed patrols fail closed, independent unaffected group retained");
var chosen=on.Where(m=>m.Aggro=="presence").ToArray();
Console.WriteLine("selected "+string.Join(",",chosen.Select(m=>m.InstanceId)));
Need(chosen.Select(m=>m.InstanceId).Order().SequenceEqual(ids.Order()),"expected six placements");
string Signature(IEnumerable<FieldSpawn> set)=>string.Join("|",set.Select(m=>$"{m.Id}:{m.Aggro}:{m.SightRange}:{m.HearingRange}:{m.StatSource}"));
Need(Signature(off.Where(m=>!ids.Contains(m.InstanceId)))==Signature(on.Where(m=>!ids.Contains(m.InstanceId))),"other actors changed");
Need(off.Where(m=>ids.Contains(m.InstanceId)).All(m=>m.Aggro=="passive"),"default");
Need(Signature(Read("true"))==Signature(off),"unknown switch");
foreach(string mutation in new[]{"nonpopRaw","activeType","rank","level","sense","senseRange","missing","base","name","pos","layer"})
{
    var data=JsonNode.Parse(File.ReadAllBytes(file))!;
    var group=data["ambient"]!.AsArray().Single(g=>(string?)g!["groupKey"]=="1036.ambient.1205.1065")!;
    var point=group["points"]![0]!;
    switch(mutation)
    {
        case "missing":group["points"]!.AsArray().RemoveAt(0);break;
        case "layer":point["layer"]="other";break;
        case "pos":point["position"]![0]=6.8;break;
        case "base":group["bnpcBase"]!["value"]=1066;break;
        case "name":group["bnpcName"]!["id"]!["value"]=1206;break;
        case "rank":group["x_arr"]!["bnpcBaseSheet"]!["value"]!["rank"]=1;break;
        case "sense":point["aggroRaw"]![mutation]![1]=3;break;
        case "senseRange":point["aggroRaw"]![mutation]![0]=16;break;
        case "activeType":point["aggroRaw"]![mutation]=1;break;
        default:point[mutation]=1;break;
    }
    var changed=Path.Combine(scratch,"mutation.json");
    File.WriteAllText(changed,data.ToJsonString());
    Need(Signature(Read("1",changed))==Signature(Read(null,changed)),"not atomic "+mutation);
}
Environment.SetEnvironmentVariable(flag,"1");
foreach(var (zone,kind,bg) in new[]{(1037,"instance","s1d1"),(1036,"field","s1d1"),(1036,"instance","other")})
{
    var other=new TerritoryMap{TerritoryId=zone,Kind=kind,BgName=bg,BgPath=map.BgPath,
        Exits=map.Exits,Pops=map.Pops,Collision=map.Collision};
    var copy=JsonNode.Parse(File.ReadAllBytes(file))!;
    copy["territory"]!["territoryType"]=zone;
    copy["territory"]!["bg"]=bg;
    var test=Path.Combine(scratch,"other.json");
    File.WriteAllText(test,copy.ToJsonString());
    Need(!FieldTerritory.ReadDatasetSpawns(other,test,new Dictionary<int,EnemyDefinition>(),[])
        .Any(m=>m.Aggro=="presence"),"other context");
}
Console.WriteLine("PASS default, unchanged bystanders, eleven fail-closed mutations, three other contexts");
Environment.SetEnvironmentVariable(flag,"1");
var skills=JobData.LoadManifest(Path.Combine(root,"data/jobs"));
using var runs=new RunService(skills,Path.Combine(scratch,"fixture.json"),CombatCapabilities.Supports);
var career=runs.CreateCharacter(new Operation("fixture","owner","test"),"THM","測試").Career;
var travel=new FieldTravel([],new RideBook([],0),"",[],FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
int visit = 0;
var turnSeeds = new Queue<string>();
var world=new FieldWorlds(catalog,runs,skills,travel,new Dictionary<string,EquipmentDefinition>(),[],id=>id==1036?file:null)
{
    ClientLoadingHold = false,
    EngageSameGround = true,
    NonceSource = () => turnSeeds.TryDequeue(out var seed) ? seed : (++visit).ToString("x12")
};
world.LevelSync[1036]=18;
world.EnterAt(career,1036,chosen[0].Home,0,1);
var flags=BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.Public;
object Get(object o,string key)=>o.GetType().GetField(key,flags)!.GetValue(o)!;
void Put(object o,string key,object value)=>o.GetType().GetField(key,flags)!.SetValue(o,value);
var s=((IDictionary)Get(world,"sessions"))[career.CharacterId]!;
SlideHeading.Check(world,career.CharacterId);
var notices=typeof(FieldWorlds).GetMethod("Notices",flags)!;
int behind=0,wall=0,vertical=0,inside=0,outside=0;
foreach(var spawn in chosen)
{
    var mob=((IDictionary)Get(s,"ById"))[spawn.Id]!;
    var original=(FieldSpawn)Get(mob,"Spawn");
    bool Detect(Vector3 feet,int level=21,int sync=18)
    {
        Put(s,"Feet",feet);
        Put(s,"Level",level);
        Put(s,"LevelReadAt",Get(s,"Ticks"));
        world.LevelSync[1036]=sync;
        return (bool)notices.Invoke(world,[s,mob,1200L])!;
    }
    Vector3 from=spawn.Home;
    Need(Detect(from),"origin "+spawn.Id);
    Need(Detect(from+Vector3.UnitX*10.5f) || !map.Collision.World.HasLineOfSight(
        from+Vector3.UnitY*1.4f,from+Vector3.UnitX*10.5f+Vector3.UnitY*1.4f),"inclusive limit");
    Put(mob,"Spawn",original with {Aggro="presence"});
    Need(!Detect(from),"forged presence");
    Put(mob,"Spawn",original);
    Need(!Detect(from+Vector3.UnitY*6.01f),"height");
    Need(!Detect(from,25,0),"ten-level gap");
    Need(Detect(from,100),"sync");
    int tests=0;
    foreach(var distance in new[]{2f,4f,6.5f,8f,10.45f,10.55f,14.9f,15.1f})
    for(int i=0;i<72;i++)
    {
        var angle=spawn.Facing+Math.Tau*i/72;
        var p=from+new Vector3((float)Math.Sin(angle),0,(float)Math.Cos(angle))*distance;
        var ground=FieldTerritory.Stand(map.Collision,p,15,15);
        if(ground is not {} to || Math.Abs(to.X-p.X)>.01 || Math.Abs(to.Z-p.Z)>.01) continue;
        bool height=Math.Abs(to.Y-from.Y)<=6;
        bool sight=map.Collision.World.HasLineOfSight(from+Vector3.UnitY*1.4f,to+Vector3.UnitY*1.4f);
        bool detected=Detect(to);
        Need(detected==(distance<=10.5 && height && sight),"range or terrain "+spawn.Id);
        Need(Detect(to,15)==(distance<=15 && height && sight),"same level");
        Need(Detect(to,21,0)==(distance<=6 && height && sight),"no sync");
        if(distance<10.5 && height && !sight) wall++;
        if(distance<10.5 && !height) vertical++;
        if(detected && i==36) behind++;
        if(distance==10.45f && detected) inside++;
        if(distance==10.55f && height && sight && !detected) outside++;
        tests++;
    }
    Need(tests>0,"no samples");
    Console.WriteLine($"PASS {spawn.InstanceId} grounded probes={tests}");
}
Console.WriteLine($"behind={behind} blocked={wall} terrainHeight={vertical} inside10.45={inside} outside10.55={outside}");
Need(behind>0 && wall>0 && vertical>0 && inside>0 && outside>0,"missing coverage");
// Use the last positions sent to the client. Static spawn points differ
// after wandering. This probes visibility at those positions, not a replay
// of unobserved server movement or current target selection.
void CheckObservation(long id, Vector3 lastMove, double facing, Vector3 player,
    bool expectedBefore, bool expectedAfter)
{
    var candidate=on.Single(x=>x.InstanceId==id);
    var monster=((IDictionary)Get(s,"ById"))[candidate.Id]!;
    var original=(FieldSpawn)Get(monster,"Spawn");
    var originalPosition=Get(monster,"Position");
    var originalFacing=Get(monster,"Facing");
    bool Test(FieldSpawn row)
    {
        Put(monster,"Spawn",row);
        Put(monster,"Position",lastMove);
        Put(monster,"Facing",facing);
        Put(s,"Feet",player);
        Put(s,"Level",18);
        Put(s,"LevelReadAt",Get(s,"Ticks"));
        world.LevelSync[1036]=18;
        return (bool)notices.Invoke(world,[s,monster,1200L])!;
    }
    try
    {
        bool before=Test(off.Single(x=>x.InstanceId==id)), after=Test(original);
        var d = player - lastMove;
        var range = new Vector2(d.X, d.Z).Length();
        var angleOffset = Math.Abs(Math.IEEERemainder(Math.Atan2(d.X, d.Z) - facing, Math.Tau)) * 180 / Math.PI;
        var radius = (original.Aggro == "vision" ? original.SightRange : original.HearingRange) *
                     FieldWorlds.DetectionScale(18, original.Level, 18);
        Console.WriteLine($"isolation {id} {original.Aggro} planar={range:F3} radius={radius:F2} offset={angleOffset:F2}deg default={before} probe={after}");
        Need(before==expectedBefore && after==expectedAfter,"unexpected sample "+id);
    }
    finally
    {
        Put(monster,"Spawn",original);
        Put(monster,"Position",originalPosition);
        Put(monster,"Facing",originalFacing);
    }
}
CheckObservation(3982023,new(2.350f,24.537f,.305f),-2.6451,new(3.978f,23.907f,4.582f),false,true);
CheckObservation(4056170,new(-158.757f,19.562f,133.976f),-1.6390,new(-159.130f,19.580f,127.811f),false,false);
CheckObservation(4191895,new(103.488f,27.345f,-64.852f),.9119,new(102.683f,26.111f,-60.278f),false,false);
Put(s,"Feet",chosen[0].Home);
Put(s,"Level",21);
Put(s,"LevelReadAt",Get(s,"Ticks"));
world.LevelSync[1036]=18;
world.Tick(2);
var first=((IDictionary)Get(s,"ById"))[chosen[0].Id]!;
Need(Get(first,"State").ToString()=="Engaged","idle monster did not initiate combat");
Console.WriteLine("PASS offline-only Sastasha presence and unprompted engagement");
Reinforcements.Check(root, file, runs, career, world, on, turnSeeds.Enqueue);
Need(turnSeeds.Count == 0, "unused patrol seed");
}
