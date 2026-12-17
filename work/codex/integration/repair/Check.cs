using Reimagined.OriginalFront.E27;

if (args.Length != 2) throw new ArgumentException("Expected root and scratch directories.");
int passed = 0;
void Check(bool ok, string name)
{
    if (!ok)
    {
        Console.Error.WriteLine("FAIL " + name);
        Environment.ExitCode = 1;
    }
    else passed++;
}
var errors = RepairMateriaChecks.Run();
Check(errors.Count == 0, string.Join(", ", errors));
RepairMateriaTransactionChecks.Run(args[0], args[1], Check);
Console.WriteLine($"Repair checks passed: {passed}, exit {Environment.ExitCode}");
