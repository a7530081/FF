using Reimagined.OriginalFront;

var passed = 0;
var failed = 0;
void Check(bool ok, string message)
{
    if (ok) passed++;
    else { failed++; Console.Error.WriteLine("FAIL: " + message); }
}
if (args.Length != 2) throw new ArgumentException("Expected project root and isolated output directory");
GoldSaucerChecks.Run(args[0], Check);
SaucerServiceChecks.Run(args[0], args[1], Check);
Console.WriteLine($"Saucer: {passed} passed, {failed} failed");
return failed == 0 ? 0 : 1;
