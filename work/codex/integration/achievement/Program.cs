using Reimagined.OriginalFront;

if (args.Length != 2) throw new ArgumentException("Expected project and private scratch folders.");
var passed = 0;
var failed = 0;
AchievementActivity.SelfTest(args[0], args[1], (ok, name) =>
{
    if (ok) ++passed;
    else { ++failed; Console.Error.WriteLine("FAIL " + name); }
});
Console.WriteLine($"AchievementActivity {passed} passed, {failed} failed.");
return failed == 0 && passed > 0 ? 0 : 1;
