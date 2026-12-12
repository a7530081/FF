using Reimagined.Runs;
using System.Text.Json;

Directory.SetCurrentDirectory(args.Single());
using var source=JsonDocument.Parse(File.ReadAllBytes("rows.json"));
var rows=source.RootElement.EnumerateArray().ToList();
var shipped=DutyCatalog.Load("data/original-client/duties");
var isolated=Directory.CreateDirectory("smoke/catalog").FullName;
var index=Path.Combine(isolated,"index.json");
void MakeIndex(IEnumerable<JsonElement> values)
{
    var duties=values.Select(r=>new{file=Path.GetFullPath(r.GetProperty("path").GetString()!)});
    File.WriteAllText(index,JsonSerializer.Serialize(new{duties}));
}
var log=new List<object>();
foreach(var r in rows)
{
    MakeIndex([r]);
    var actual=DutyCatalog.Load(isolated).Duties;
    int id=r.GetProperty("cfc").GetInt32();
    var src=r.GetProperty("duty");
    if(actual.Count!=1 || shipped.Duties.ContainsKey(id))throw new Exception("unexpected registration");
    var d=actual[id];
    if(d.Name!=src.GetProperty("tcName").GetString() || d.Territory!=src.GetProperty("territoryType").GetInt32()
        || d.TotalPlayers!=1 || d.LevelRequired!=src.GetProperty("levelRequired").GetInt32()
        || d.LevelSync!=src.GetProperty("levelSync").GetInt32() || d.TimeLimitMin!=src.GetProperty("timeLimitMin").GetInt32()
        || d.Coffers.Count!=0 || d.Bosses.Count!=0 || d.Entrance!=null || d.Exit!=null || d.ClearGil!=0 || d.UnlockQuest!=0)
        throw new InvalidDataException($"mismatch {id}");
    if(DutyParty.Plan(d.TotalPlayers,"damage")!=null)throw new Exception("solo party behavior changed; re-evaluate");
    log.Add(new{cfc=id,name=d.Name,zone=d.Territory,players=d.TotalPlayers,minutes=d.TimeLimitMin,soloPartyPlan="refused"});
}
MakeIndex(rows);
if(!DutyCatalog.Load(isolated).Duties.Keys.ToHashSet().SetEquals(rows.Select(r=>r.GetProperty("cfc").GetInt32())))
    throw new Exception("batch mismatch");
File.WriteAllText("loaded.json",JsonSerializer.Serialize(log));
