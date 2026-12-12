using System.Text.Json;
using System.Reflection;
using System.Text.Json.Nodes;
using R=Reimagined.Runs.RunService;

var paths=JsonNode.Parse(File.ReadAllText("routes.json"))!.AsObject();
int matched=0,rejected=0;
var ids=paths.SelectMany(x=>x.Value!.AsArray()).Select(x=>x!["Id"]!.GetValue<int>()).ToHashSet();
foreach(var (name,plans) in paths){
    var factory=typeof(R).GetMethod(name,BindingFlags.Static | BindingFlags.NonPublic)!;
    var visit=typeof(R).GetMethod(name=="MineProofPath"?"MineProofVisit":name=="Repeat70207Path"?"Repeat70207Visit":name+"Visit")!;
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
var key=new R.RouteKey("offline","10",69544,9);
var actor=new R.SceneActor(2011330,8537810,402,6);
var stamp=new R.FieldStamp(key,3,actor,"receipt",77);
var prior=stamp with {Key=key with {Attempt=8}};
var facts=new object[]{new R.Storm69544Kill(8537813,12661,7,0,1,true,true,true),
    new R.Storm69544Kill(8537814,12661,8,1,2,true,true,true)};
R.FieldTrail Make(R.FieldStamp s)=>new(s,facts.Select((x,i)=>new R.FieldPart(s,i,R.FieldDigest(x))).ToArray());
var a=Make(stamp);
var b=Make(stamp);
var old=Make(prior);
if(!R.FieldTrailMatches(stamp,a,b,facts,null,null,null))throw new Exception("valid trail");
foreach(var invalid in new R.FieldTrail?[]{null,old,b with {Parts=[b.Parts[0],old.Parts[1]]},
    b with {Parts=[b.Parts[0]]},b with {Parts=[b.Parts[0],b.Parts[0]]},b with {Stamp=stamp with {Event=76}},
    b with {Stamp=stamp with {Trigger=actor with {Level=1}}},b with {Stamp=stamp with {Op="older"}}})
    if(R.FieldTrailMatches(stamp,a,invalid,facts,null,null,null))throw new Exception("stale detail");
if(R.FieldTrailMatches(stamp,a,b,facts.Reverse().ToArray(),null,null,null) ||
   R.FieldTrailMatches(stamp,old,old,facts,null,null,null))throw new Exception("mixed receipt");
stamp=stamp with {Stage=255};
var trade=Make(stamp) with {Item=2003056,Quantity=1,Before=2,After=1,Committed=true};
if(!R.FieldTrailMatches(stamp,trade,trade,facts,77,2003056,1) ||
   R.FieldTrailMatches(stamp,trade,trade,facts,76,2003056,1))throw new Exception("transaction");
foreach(var invalid in new[]{trade with {Committed=false},trade with {Quantity=2},trade with {After=2},trade with {Item=0}})
    if(R.FieldTrailMatches(stamp,invalid,invalid,facts,77,2003056,1))throw new Exception("invalid debit");
stamp=stamp with {Key=key with {Quest=69308},Stage=3};
foreach(var (held,branch) in new[]{(6,"loss"),(7,"draw"),(8,"win"),(9,"win")}){
    var tooth=Make(stamp) with {Committed=true,Item=2003002,Held=held,BH=held,Before=held,After=0,Quantity=held,Branch=branch};
    if(!R.FieldTrailMatches(stamp,tooth,tooth,facts,77,2003002,null))throw new Exception("tooth count");
    foreach(var invalid in new[]{tooth with {BH=3},tooth with {Held=null},tooth with {Branch="wrong"}})
        if(R.FieldTrailMatches(stamp,invalid,invalid,facts,77,2003002,null))throw new Exception("false count");
}
Console.WriteLine(JsonSerializer.Serialize(new {matched,rejected,suites=paths.Count}));
