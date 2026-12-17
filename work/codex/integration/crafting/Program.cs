using Reimagined.OriginalFront.E27;

var root = Directory.GetCurrentDirectory();
var checks = Path.Combine(root, "work/codex/integration/crafting/.checks/replays");
var count = 0;
var failed = 0;
void Check(bool success, string message)
{
    count++;
    if (success) return;
    failed++;
    Console.Error.WriteLine(message);
}

try
{
    CraftingWireChecks.Run(Check);
    // Process-local switch for this isolated test executable, never inherited by the host.
    Environment.SetEnvironmentVariable("OF_DOH", null, EnvironmentVariableTarget.Process);
    Environment.SetEnvironmentVariable("OF_DOH_FIELD", null, EnvironmentVariableTarget.Process);
    GatheringWireChecks.Run(root, checks, Check);
    Environment.SetEnvironmentVariable("OF_DOH", "1", EnvironmentVariableTarget.Process);
    GatheringWireChecks.Run(root, checks, Check);
    Environment.SetEnvironmentVariable("OF_DOH_FIELD", "1", EnvironmentVariableTarget.Process);
    GatheringWireChecks.Run(root, checks, Check);
    IntegrationCases.Run(root, checks, Check);
    Console.WriteLine($"Craft/gather integration checks: {count - failed}/{count} passed.");
    return failed == 0 ? 0 : 1;
}
catch (Exception error)
{
    Console.Error.WriteLine(error);
    return 2;
}
