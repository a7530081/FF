using System.Text.Json;
using Reimagined.Server;

var root = Path.GetFullPath(args[0]);
var results = new List<object>();
var catalog = TerritoryCatalog.Load(root, false);
foreach (var cfc in new[]{6,8,57,11,58,15,16,830,27,32,72,77,79,59,60,61,84}) {
    using var doc=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,$"data/original-client/duties/cfc-{cfc}.json")));
    var duty=doc.RootElement.GetProperty("duty");
    var territory=duty.GetProperty("territoryType").GetInt32();
    var bg=duty.GetProperty("bg").GetString()!;
    var file=Path.Combine(root,$"data/original-client/spawns/encounters/{territory}.json");
    bool exists=File.Exists(file);
    bool registered=catalog.RegisterInstance(territory,bg,duty.GetProperty("tcName").GetString()!);
    if (!registered || !exists) {
        results.Add(new {cfc,territory,bg,registered,encounter=exists});
        continue;
    }
    var field=FieldTerritory.Load(catalog.FieldMaps[territory],root,[],datasetPath:file);
    var finalNames=doc.RootElement.GetProperty("bosses").EnumerateArray()
        .Where(b=>b.TryGetProperty("role",out var role)&&role.GetString()=="final"&&b.TryGetProperty("bnpcNameId",out _))
        .Select(b=>b.GetProperty("bnpcNameId").GetInt32()).ToHashSet();
    var finals=field.Spawns.Where(s=>finalNames.Contains(s.BNpcNameId))
        .Select(s=>new {s.InstanceId,s.BNpcNameId,s.BNpcBaseId});
    results.Add(new {cfc,territory,bg,registered,encounter=exists,total=field.Spawns.Count,finals});
}
Console.WriteLine(JsonSerializer.Serialize(results));
