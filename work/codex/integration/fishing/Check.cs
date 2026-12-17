using Reimagined.OriginalFront;

int count = 0, failed = 0;
FishingActivity.SelfTest(args[0], args[1], (ok, what) =>
{
    count++;
    Console.WriteLine($"{(ok ? "PASS" : "FAIL")} {what}");
    if (!ok) failed++;
});
Console.WriteLine($"Fishing {count - failed}/{count}");
return count > 0 && failed == 0 ? 0 : 1;
