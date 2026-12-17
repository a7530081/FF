using System.Numerics;
using Reimagined.OriginalFront;
using Reimagined.Server;

// Exercise the real static collision in-process only, no save, listener or game.
internal static class CheckGathering
{
    static int Main(string[] args)
    {
        try
        {
            var maps = TerritoryCatalog.Load(args[0], eager:false);
            int found = 0;
            foreach (var site in GatheringFieldTrial.Sites)
            {
                var map = maps.Map(site.Zone) ?? throw new InvalidDataException("Missing static map");
                var feet = Scenarios.FindFeet(map, site);
                if (feet != null) found++;
                Console.WriteLine($"{site.Point} {site.Location} near {feet?.ToString() ?? "OPEN"}");
                if (GatheringFieldTrial.Reachable(map, site, site.Location + Vector3.UnitX * 8f) ||
                    GatheringFieldTrial.Reachable(map, site, site.Location + Vector3.UnitY * 3f) ||
                    GatheringFieldTrial.Reachable(map, site, new(float.NaN, 0, 0)) ||
                    GatheringFieldTrial.Reachable(maps.Map(site.Zone == 148 ? 154 : 148), site, site.Location))
                    throw new InvalidDataException("Unsafe position");
            }
            if (GatheringFieldTrial.Sites.Select(x => x.Key).Distinct().Count() != 4)
                throw new InvalidDataException("Shared durable keys");
            Console.WriteLine($"Static reachability {found}/12. Transaction and live outcomes OPEN.");
            return found == 12 && args[2] == "geometry" ? 0 : 1;
        }
        catch (Exception ex)
        {
            Console.WriteLine(ex);
            return 1;
        }
    }
}
