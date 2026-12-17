using Reimagined.OriginalFront;
if (args.Length != 2) return 2;
int count = 0, failures = 0;
BlueBookActivity.SelfTest(args[0], args[1], (ok, name) =>
{
    count++;
    if (!ok)
    {
        failures++;
        Console.WriteLine("FAIL " + name);
    }
});
Console.WriteLine($"Blue book {count - failures}/{count} checks");
return count == 0 || failures != 0 ? 1 : 0;
