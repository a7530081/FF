namespace Reimagined.Runs;

public static class ArrCurrentFlight
{
    // Independently generated from every native TerritoryType row whose set is 19.
    private static readonly int[] Fields=[134,135,137,138,139,140,141,145,146,147,148,152,153,154,155,156,180];

    public static TravelCatalog WithArrCurrent(this TravelCatalog catalog,bool enabled=false)
    {
        if(!enabled)return catalog;
        var f=catalog.Flight ?? throw new InvalidDataException("flight catalogue not attached");
        var reverse=catalog.Territories.Values.Where(t=>t.AetherCurrentSet==19).OrderBy(t=>t.Id).ToArray();
        if(!f.Sets.TryGetValue(19,out var group) || group.Owner!=156 || !group.Currents.SequenceEqual([2818308]) ||
            !group.Territories.Order().SequenceEqual(Fields) || !reverse.Select(t=>t.Id).SequenceEqual(Fields) ||
            reverse.Any(t=>!t.MountAllowed))
            throw new InvalidDataException("set 19 does not match the verified native reverse map");
        var milestones=f.Milestones.ToDictionary(k=>k.Key,v=>v.Value);
        milestones[19]=70058;
        return catalog.WithFlight(new FlightData {Sets=f.Sets,Mounts=f.Mounts,Milestones=milestones,NativeArrCurrent=true});
    }

    public static List<int> ReportMountQuests(TravelCatalog catalog,ClientQuestLog? log)
    {
        var candidates=FlightUnlock.FlyQuests(catalog);
        if(catalog.Flight?.NativeArrCurrent==true)
            candidates.RemoveAll(q=>q==66060 && log?.Completed.Contains(q)!=true);
        return candidates;
    }
}
