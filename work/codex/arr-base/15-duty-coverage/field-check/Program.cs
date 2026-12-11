using System.Text.Json;
using Reimagined.Server;

var root = Path.GetFullPath(args[0]);
var catalog = TerritoryCatalog.Load(root, false);
var encounter = Path.Combine(root, "data/original-client/spawns/encounters/1039.json");
if (!catalog.RegisterInstance(1039, "f1r1", "托托・拉克千獄"))
    throw new InvalidOperationException("missing instance map");
var map = catalog.FieldMaps[1039];
var field = FieldTerritory.Load(map, root, [], datasetPath: encounter);
var boss = field.Spawns.Single(s => s.BNpcNameId == 444 && s.BNpcBaseId == 259);
Console.WriteLine(JsonSerializer.Serialize(new { territory = map.TerritoryId, kind = map.Kind,
    total = field.Spawns.Count, finalName = boss.BNpcNameId, finalBase = boss.BNpcBaseId,
    finalInstance = boss.InstanceId, issues = field.Issues }));
