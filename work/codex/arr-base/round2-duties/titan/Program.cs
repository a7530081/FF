using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;
using Reimagined.Server;

var root=Path.GetFullPath(args[0]);
if (!File.Exists(Path.Combine(root,"fixture-native.json")) || !Directory.Exists(Path.Combine(root,".git"))) throw new ArgumentException("isolated verification checkout required");
var marks=Path.Combine(root,"state/conversion-cache/territories/s1fa/scene/markers.json");
var original=File.ReadAllBytes(marks);
var marker=JsonNode.Parse(original)!.AsObject();
if(marker["markers"]!.AsObject().ContainsKey("popRanges")) throw new InvalidOperationException("source changed");
var before=TerritoryCatalog.Load(root,false);
if(before.RegisterInstance(1046,"s1fa","泰坦討伐戰")) throw new Exception("baseline changed");
try
{
    marker["markers"]!["popRanges"]=new JsonArray();
    File.WriteAllText(marks,marker.ToJsonString());
    var cat=TerritoryCatalog.Load(root,false);
    if(!cat.RegisterInstance(1046,"s1fa","泰坦討伐戰")) throw new Exception("register failed");
    var field=FieldTerritory.Load(cat.FieldMaps[1046],root,[],datasetPath:Path.Combine(root,"data/original-client/spawns/encounters/1046.json"));
    var main=field.Spawns.Single(s=>s.BNpcNameId==1801 && s.BNpcBaseId==246);
    var helper=field.Spawns.Single(s=>s.BNpcNameId==1801 && s.BNpcBaseId==434);
    if(main.InstanceId!=4039257 || helper.InstanceId!=4145900 || field.Spawns.Count!=3) throw new Exception("placements changed");
    var trial=new DutyDef(57,"fixture",1046,4,34,36,60,66393,[new DutyBoss("final",1801,"泰坦")],[],null,null,0);
    var session=new DutySession(trial,1,[],(1,2,3,4,5));
    session.Enter(0);
    session.BossDown(helper.BNpcNameId);
    if(session.Phase!=DutyPhase.Cleared) throw new Exception("re-evaluate admission; name-only callback changed");
    Console.WriteLine(JsonSerializer.Serialize(new{terrainSpawns=field.Spawns.Count,main=main.InstanceId,helper=helper.InstanceId,clearAfterHelperDeath=true,registerError=before.Issues.Last()}));
}
finally { File.WriteAllBytes(marks,original); }
