using Reimagined.OriginalFront;

if (args.Length != 1) return 2;
var failures = 0;
ExpansionDutyHost.SelfTest(Path.GetFullPath(args[0]), (ok, label) =>
{
    if (!ok) failures++;
    Console.WriteLine($"{(ok ? "PASS" : "FAIL")} {label}");
});
return failures == 0 ? 0 : 1;
