using Reimagined.OriginalFront;
if (args.Length != 2) throw new ArgumentException("Pass the project and isolated scratch directories.");
int okCount = 0, failed = 0;
FateActivity.SelfTest(args[0], args[1], (ok, label) =>
{
    if (ok) ++okCount;
    else { ++failed; Console.Error.WriteLine("FAIL " + label); }
});
Console.WriteLine($"FATE {okCount} passed, {failed} failed");
return failed == 0 && okCount >= 50 ? 0 : 1;
