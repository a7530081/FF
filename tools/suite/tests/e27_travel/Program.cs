using Reimagined.OriginalFront.E27;
using Reimagined.Runs;

// This process only loads static tables. Never start the front or touch a run.
var root = Path.GetFullPath(args.Single());
var cat = TravelCatalog.Load(Path.Combine(root, "data/original-client/travel"));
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
