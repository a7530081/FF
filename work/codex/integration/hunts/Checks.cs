using Reimagined.OriginalFront;

if (args.Length != 2) throw new ArgumentException("Expected project and synthetic directory.");
int count = 0;
HuntActivity.SelfTest(args[0], args[1], (ok, label) =>
{
    if (!ok) throw new InvalidOperationException(label);
    count++;
});
Console.WriteLine($"PASS {count} hunt activity checks");
