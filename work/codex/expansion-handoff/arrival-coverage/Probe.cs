using System.Text.Json;
using System.Reflection;
using System.Text.Json.Nodes;
using R=Reimagined.Runs.RunService;

var paths=JsonNode.Parse(File.ReadAllText("routes.json"))!.AsObject();
int matched=0,rejected=0;
var ids=JsonSerializer.Deserialize<int[]>(File.ReadAllText("ids.json"))!;
foreach(var (name,plans) in paths){
    var factory=typeof(R).GetMethod(name,BindingFlags.Static | BindingFlags.NonPublic)!;
    var visit=typeof(R).GetMethod(name+"Visit") ?? (name.EndsWith("Path")?typeof(R).GetMethod(name[..^4]+"Visit"):null) ?? throw new Exception(name);
    var gate=visit.GetParameters().Single(x=>x.Name=="enabled");
    if(gate.DefaultValue is not false)throw new Exception(name+" enabled");
    var expected=plans!.AsArray().ToDictionary(x=>x!["Id"]!.GetValue<int>());
    foreach(int id in ids.Append(-1)){
        var actual=factory.Invoke(null,[id]);
        if(!expected.TryGetValue(id,out var plan)){
            if(actual!=null)throw new Exception($"cross route {name}/{id}");
            rejected++;continue;
        }
        if(actual==null || !JsonNode.DeepEquals(plan,JsonSerializer.SerializeToNode(actual)))
            throw new Exception($"compiled plan mismatch {name}/{id}");
        matched++;
    }
}
var combat=JsonNode.Parse(File.ReadAllText("battles.json"))!.AsArray().ToDictionary(x=>x!["Quest"]!.GetValue<int>());
foreach(int id in ids.Append(-1)){
    var actual=Reimagined.Runs.BattleTransition.Find(id);
    combat.TryGetValue(id,out var expected);
    if(!JsonNode.DeepEquals(expected,JsonSerializer.SerializeToNode(actual)) ||
        actual!=null && paths.Any(pair=>pair.Value!.AsArray().Any(x=>x!["Id"]!.GetValue<int>()==id)))
        throw new Exception("battle overlap "+id);
}
Console.WriteLine(JsonSerializer.Serialize(new {matched,rejected,suites=paths.Count}));
