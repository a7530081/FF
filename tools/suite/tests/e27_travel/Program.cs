using Reimagined.OriginalFront.E27;
using Reimagined.Runs;

// This process only loads static tables. Never start the front or touch a run.
var root = Path.GetFullPath(args.Single());
var bookErrors = BlueMageBook.Replay(Path.Combine(root, "data/original-client/e27-sys-blue-mage"));
if (bookErrors.Count > 0) throw new InvalidOperationException(string.Join(Environment.NewLine, bookErrors));
Console.WriteLine(HuntBills.SelfCheck(Path.Combine(root, "data/original-client/e27-sys-hunts/hunts-table.json")));
var checks = 0;
void Check(bool ok, string why)
{
    if (!ok) throw new InvalidOperationException(why);
    checks++;
}
Reimagined.OriginalFront.TreasureHuntChecks.Run(root, Check);
BeastTribeChecks.Run(root, Check);
foreach (var error in RepairMateriaChecks.Run()) Check(false, error);
Console.WriteLine($"Passed {checks} treasure and tribe checks plus repair replay");
var tmp = Path.Combine(Path.GetTempPath(), "e27-offline-" + Guid.NewGuid().ToString("N"));
Directory.CreateDirectory(tmp);
checks = 0;
GatheringWireChecks.Run(root, tmp, Check);
CraftingWireChecks.Run(Check);
Reimagined.OriginalFront.GoldSaucerChecks.Run(root, Check);
HousingChecks.Run(Check);
Reimagined.OriginalFront.E27MountsMinionsChecks.Run(root, tmp, Check);
Reimagined.OriginalFront.E27ShopsChecks.Run(root, Check);
Console.WriteLine($"Passed {checks} gathering, crafting, saucer, housing, mount and shop checks");
var cat = TravelCatalog.Load(Path.Combine(root, "data/original-client/travel"));
const string placements = "OF_E27_EXPANSION_NPCS";
Environment.SetEnvironmentVariable(placements, null);
var before = Reimagined.Server.TerritoryNpcs.Load(root);
foreach (var value in new[] { "0", "true", "1" })
{
    Environment.SetEnvironmentVariable(placements, value);
    var after = Reimagined.Server.TerritoryNpcs.Load(root);
    var delta = after.Placements.Keys.Except(before.Placements.Keys).Count();
    if (delta != (value == "1" ? 32 : 0) || !before.Issues.SequenceEqual(after.Issues) ||
        before.Placements.Any(row => !after.Placements.ContainsKey(row.Key) || after.Placements[row.Key].Length != row.Value.Length))
        throw new InvalidOperationException($"Unexpected placements for {value}, delta {delta}, issues {string.Join(", ", after.Issues)}");
}
Environment.SetEnvironmentVariable(placements, null);
foreach (var value in new string?[] { null, "0", "true", "1" })
{
    Environment.SetEnvironmentVariable(TeleportWire.Switch, value);
    Environment.SetEnvironmentVariable(ChocoboCompanion.Switch, value);
    var wire = TeleportWire.Attach(cat);
    var bird = ChocoboCompanion.Attach(root);
    if ((wire != null) != (value == "1") || (bird != null) != (value == "1"))
        throw new InvalidOperationException($"Unexpected attach state for '{value}'");
    if (bird == null) continue;
    if (ChocoboCompanion.SpawnWired || ChocoboCompanion.Attach(Path.Combine(root, "missing-data")) != null)
        throw new InvalidOperationException("Companion availability changed");
    var failures = TeleportWire.SelfCheck(cat);
    failures.AddRange(ChocoboCompanion.SelfCheck(bird.R));
    if (failures.Count != 0) throw new InvalidOperationException(string.Join(Environment.NewLine, failures));
    Console.WriteLine($"Checked {cat.Aetherytes.Count} aetherytes and {bird.R.Commands.Count} companion commands");
}
