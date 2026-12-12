// wire-mounts-minions harness: runs E27MountsMinionsChecks outside the Bridge. args: <projectRoot> <saveDir>
using Reimagined.OriginalFront;
int total = 0, fails = 0;
var dir = args[1]; Directory.CreateDirectory(dir);
E27MountsMinionsChecks.Run(args[0], dir, (ok, what) => { total++; if (!ok) fails++; Console.WriteLine((ok ? "PASS " : "FAIL ") + what); });
Console.WriteLine($"E27-MM {total - fails}/{total}");
return fails == 0 && total > 0 ? 0 : 1;
