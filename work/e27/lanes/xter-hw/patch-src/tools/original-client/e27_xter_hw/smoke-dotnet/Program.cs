using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Server;
// E27 lane xter-hw rules probe (engineering output only, not client behaviour).
//   spawns <repo root> <spawns dir> [territory ...]   the real FieldTerritory.ReadDatasetSpawns over the lane spawn files and the real baked collision
//   travel <travel dir>                               the real TravelCatalog.Load over a (merged) data/original-client/travel directory
if (args[0] == "travel")
{
    var cat = TravelCatalog.Load(args[1]);
    Console.WriteLine($"aetherytes={cat.Aetherytes.Count} zoneLines={cat.ZoneLines.Count} territories={cat.Territories.Count} telepo={cat.Telepo.Count}");
    foreach (var id in new[] { 70, 71, 75, 78 })
        Console.WriteLine($"  aetheryte {id}: {(cat.Aetherytes.TryGetValue(id, out var a) ? $"{a.Name} territory={a.Territory} listed={a.TeleportListed} group={a.Group} arrival={(a.Arrival is { } p ? string.Join(',', p) : "none")}" : "MISSING")}");
    Console.WriteLine($"  network(70) = {string.Join(",", cat.Network(70).Select(x => x.Id))}; network(75) = {string.Join(",", cat.Network(75).Select(x => x.Id))}");
    foreach (var t in new[] { 397, 400, 478 })
        Console.WriteLine($"  territory {t}: {(cat.Territories.TryGetValue(t, out var r) ? $"{r.Name} mount={r.MountAllowed} compFlgSet={r.AetherCurrentSet}" : "MISSING")}");
    Console.WriteLine($"  zone lines from 397: {cat.ZoneLines.Count(z => z.Territory == 397)}, into 419: {cat.ZoneLines.Count(z => z.Dest == 419)}; fee 418->397 = {cat.Fee(418, 397)}, 133->397 = {cat.Fee(133, 397)}");
    return;
}
var root = args[1]; var dir = args[2];
var ids = args.Skip(3).Select(int.Parse).ToArray();
if (ids.Length == 0) ids = [397, 398, 399, 400, 401, 402];
var bgOf = new Dictionary<int, string> { [397] = "r2f1", [398] = "d2f1", [399] = "d2f2", [400] = "d2f3", [401] = "a2f1", [402] = "a2f2" };
var hp = FieldMonsterHpTable.For(root); var hp3 = FieldMonsterHpV3.For(root); var skills = MonsterSkillTable.For(root);
foreach (var id in ids)
{
    var bg = bgOf[id];
    var collision = TerritoryCollision.Load(Path.Combine(root, "state/conversion-cache/territories", bg, "collision/collision.rcol"), bg);
    var map = new TerritoryMap { TerritoryId = id, BgPath = bg, BgName = bg, Collision = collision, Exits = [], Pops = new Dictionary<long, TerritoryPop>(), Kind = "field" };
    var issues = new List<string>();
    var spawns = FieldTerritory.ReadDatasetSpawns(map, Path.Combine(dir, id + ".json"), new Dictionary<int, EnemyDefinition>(), issues, hp, hp3, skills);
    var skipped = issues.Count(i => i.Contains("no standable floor"));
    Console.WriteLine($"{id} {bg}: spawned={spawns.Count} skipped(no floor)={skipped} otherIssues={issues.Count - skipped} distinctNames={spawns.Select(s => s.Name).Distinct().Count()} levels={spawns.Min(s => s.Level)}-{spawns.Max(s => s.Level)} maxInstanceId={spawns.Max(s => s.InstanceId)} firstId={spawns.First().Id}");
    foreach (var i in issues.Where(i => !i.Contains("no standable floor")).Take(3)) Console.WriteLine("   " + i);
}
