using System.Reflection;
using System.Text.Json;
using Reimagined.Runs;
using R=Reimagined.Runs.RunService;
var root="data/original-client/quests/complete.json";
var catalog=QuestCatalog.Load(Path.GetFullPath(root));
using var book=JsonDocument.Parse(File.ReadAllBytes(root));
var keys=book.RootElement.GetProperty("quests").EnumerateArray().Select(q=>q.GetProperty("questId").GetInt32()).ToArray();
if(keys.Distinct().Count()!=keys.Length || keys.Any(id=>catalog.Find(id)==null))
    throw new InvalidDataException("catalog mismatch");
var methods=typeof(R).GetMethods(BindingFlags.Public|BindingFlags.Instance|BindingFlags.DeclaredOnly);
var switches=methods.SelectMany(m=>m.GetParameters().Where(p=>p.Name=="enabled" && p.ParameterType==typeof(bool)).Select(p=>(m,p))).ToArray();
var bad=switches.Where(x=>x.p.HasDefaultValue && x.p.DefaultValue is not false).Select(x=>x.m.Name).ToArray();
if(bad.Length>0)throw new InvalidDataException("unexpected enabled defaults "+string.Join(",",bad));
foreach(var type in new[]{"RouteKey","SceneActor","SceneVisit","WalkOffer","LunarPairPath","FortProofRoutePath"})
    if(typeof(R).GetNestedType(type,BindingFlags.Public|BindingFlags.NonPublic)==null)throw new InvalidDataException("missing "+type);
var plans=JsonSerializer.Deserialize<BattleTransition.Plan[]>(File.ReadAllBytes("plans.json"))!;
var byId=plans.ToDictionary(p=>p.Quest);
int matched=0;
foreach(var id in keys){
    var actual=BattleTransition.Find(id);
    if(actual!=byId.GetValueOrDefault(id))throw new InvalidDataException($"plan {id}");
    if(actual!=null)matched++;
}
Console.WriteLine(JsonSerializer.Serialize(new{matched,quests=keys.Length,gates=switches.Length,explicitOnly=switches.Count(x=>!x.p.HasDefaultValue),unsafeDefaults=bad.Length,methods=methods.Length}));
