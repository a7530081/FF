using System.Numerics;
using Reimagined.OriginalFront;
using Reimagined.Server;

internal static class Scenarios
{
    internal static Vector3? FindFeet(TerritoryMap map, GatheringFieldTrial.Site site)
    {
        foreach (var radius in new[] { 2.25f, 3.2f, 1.4f })
        for (int i = 0; i < 16; i++)
        {
            float direction = MathF.PI * i / 8f;
            var candidate = site.Location + radius * new Vector3(MathF.Cos(direction), 0, MathF.Sin(direction));
            var floor = FieldTerritory.Stand(map.Collision, candidate, 1.5f, 2.5f);
            if (floor is { } feet && GatheringFieldTrial.Reachable(map, site, feet)) return feet;
        }
        return null;
    }
}
