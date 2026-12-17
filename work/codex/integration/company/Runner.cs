using Reimagined.OriginalFront;
using System.Numerics;

int passed = 0, total = 0;
CompanyActivity.SelfTest(args[0], args[1], (ok, what) => {
    total++;
    if (ok) passed++;
    Console.WriteLine((ok ? "PASS " : "FAIL ") + what);
});
Console.WriteLine($"Company {passed}/{total}");
return passed == total && total > 0 ? 0 : 1;

namespace Reimagined.OriginalFront
{
    // Same shape as the production room context. This runner has no listener or host process.
    public sealed record RoomWarpState(int Territory, Vector3 Feet, bool InCombat, bool InDuty, bool DeathReturning,
        bool Mounted, bool ZonePending, IReadOnlySet<int> CompletedQuests);
}
