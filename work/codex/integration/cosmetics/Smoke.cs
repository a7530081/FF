using System.Numerics;
using Reimagined.OriginalFront;

int total = 0, failed = 0;
var snapshots = new System.Text.Json.Nodes.JsonObject();
CosmeticsActivity.Replay(args[0], args[1], (ok, description) =>
{
    ++total;
    if (ok) return;
    Console.Error.WriteLine("FAIL " + description);
    ++failed;
}, (name, snapshot) => snapshots[name] = snapshot);
if (failed == 0)
{
    string target = Path.Combine(AppContext.BaseDirectory, "synthetic-views.json");
    File.WriteAllText(target, snapshots.ToJsonString());
}
Console.WriteLine($"Cosmetics {total - failed}/{total}");
return total > 0 && failed == 0 ? 0 : 1;

namespace Reimagined.OriginalFront
{
    // The self-test needs a world snapshot only, no world, game, host or listener.
    public sealed record RoomWarpState(int Territory, Vector3 Feet, bool InCombat, bool InDuty, bool DeathReturning,
        bool Mounted, bool ZonePending, IReadOnlySet<int> CompletedQuests);
}
