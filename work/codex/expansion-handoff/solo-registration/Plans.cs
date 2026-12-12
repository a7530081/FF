using System.Text.Json;
using Reimagined.Runs;

var files=Directory.GetFiles(args.Single(),"cfc-*.json",SearchOption.AllDirectories);
var output = new List<object>();
foreach(var file in files)
{
    var raw = File.ReadAllBytes(file);
    using var doc=JsonDocument.Parse(raw);
    var duty=doc.RootElement.GetProperty("duty");
    int id=duty.GetProperty("cfc").GetInt32(), minimum=duty.GetProperty("levelRequired").GetInt32();
    foreach(var job in new[]{19,36,8})
    foreach(var level in new[]{minimum,minimum-1})
    {
        var slots=NativeSoloRegistration.Plan(id,raw,job,level,true);
        output.Add(new {cfc=id,job,level,minimum,admitted=slots is [{Party:0,Slot:0,Player:true}]});
    }
}
Console.WriteLine(JsonSerializer.Serialize(output));
