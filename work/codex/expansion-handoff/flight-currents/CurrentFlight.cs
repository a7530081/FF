using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Reimagined.Runs;

public sealed record CurrentContact(string Character,int Territory,int EObj,int Level,bool InDuty,bool InRange);
public sealed record CurrentProgress(int Attuned,int Required)
{
    public bool Complete => Required>0 && Attuned==Required;
}

public sealed class CurrentFlight
{
    private sealed record Current(int Id,int Quest,int EObj,int Level);
    private readonly Dictionary<int,Current[]> requirements=[];
    private readonly bool enabled;

    // The area seal is derived from independent native sheets. The working catalogue
    // remains the existing config/travel/flight.json used by the field implementation.
    public CurrentFlight(string config,string seals,TravelCatalog travel,bool enabled=false)
    {
        this.enabled=enabled;
        if(!enabled)return;
        using var checks=JsonDocument.Parse(File.ReadAllBytes(seals));
        using var doc=JsonDocument.Parse(File.ReadAllBytes(config));
        var groups=doc.RootElement.GetProperty("groups").EnumerateArray().ToDictionary(g=>g.GetProperty("id").GetInt32());
        var areasToCheck=checks.RootElement.EnumerateArray().ToArray();
        if(areasToCheck.Length!=30 || !Enumerable.Range(1,5).All(v=>areasToCheck.Count(a=>a.GetProperty("exVersion").GetInt32()==v)==6))
            throw new InvalidDataException("incomplete expansion field coverage");
        foreach(var entry in areasToCheck)
        {
            int zone=entry.GetProperty("zone").GetInt32(),id=entry.GetProperty("group").GetInt32();
            if(requirements.ContainsKey(zone))throw new InvalidDataException("duplicate native territory");
            if(!travel.Territories.TryGetValue(zone,out var t) || !t.MountAllowed || t.AetherCurrentSet!=id ||
                !groups.TryGetValue(id,out var g))throw new InvalidDataException($"wrong travel group for {zone}");
            var areas=g.GetProperty("territories").EnumerateArray().ToArray();
            if(areas.Length!=1 || areas[0].GetProperty("id").GetInt32()!=zone ||
                areas[0].GetProperty("exVersion").GetInt32()!=entry.GetProperty("exVersion").GetInt32())
                throw new InvalidDataException("incorrect scope");
            int Column(JsonElement row,string name)=>row.TryGetProperty(name,out var n)?n.GetInt32():0;
            var rows=g.GetProperty("currents").EnumerateArray().Select(r=>new Current(Column(r,"id"),Column(r,"questId"),Column(r,"eObjId"),Column(r,"levelId")))
                .OrderBy(r=>r.Id).ToArray();
            string normalized=string.Join("\n",rows.Select(r=>FormattableString.Invariant($"{r.Id},{r.Quest},{r.EObj},{r.Level}")));
            string hash=Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(normalized)));
            if(rows.Length==0 || !hash.Equals(entry.GetProperty("sha256").GetString(),StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException($"native current membership mismatch {zone}");
            requirements.Add(zone,rows);
        }
    }

    // Caller serializes on the authoritative character and obtains the interaction
    // target, coordinates/range and instance state from its own game state.
    public bool Attune(Career career,CurrentContact contact)
    {
        if(!enabled || string.IsNullOrEmpty(contact.Character) || contact.Character!=career.CharacterId ||
            contact.InDuty || !contact.InRange || contact.EObj<=0 || contact.Level<=0 ||
            !requirements.TryGetValue(contact.Territory,out var rows)) return false;
        var match=Array.Find(rows,r=>r.Quest==0 && r.EObj==contact.EObj && r.Level==contact.Level);
        return match!=null && career.AttunedAetherCurrentIds.Add(match.Id);
    }

    public CurrentProgress? Progress(Career career,int zone)
    {
        if(!enabled || !requirements.TryGetValue(zone,out var rows))return null;
        var quests=career.ClientQuests?.Completed;
        int done=rows.Count(r=>r.Quest>0 ? quests?.Contains(r.Quest)==true : career.AttunedAetherCurrentIds.Contains(r.Id));
        return new CurrentProgress(done,rows.Length);
    }

    // null delegates non-scope territories or a disabled proposal to normal host routing.
    // The host still applies mount and movement requirements; this checks only zone access.
    public bool? AreaAllowsFlight(Career career,int zone,bool inDuty)
    {
        var progress=Progress(career,zone);
        return progress is null ? null : !inDuty && progress.Complete;
    }

    public bool GrantZone(Career career,int zone,bool inDuty)
    {
        if(AreaAllowsFlight(career,zone,inDuty)!=true) return false;
        return (career.ClientTravel??=new ClientTravelState()).FlightZones.Add(zone);
    }
}

public sealed partial class TravelCatalog
{
    // The shipped territory list lacks these expansion fields. Only this opt-in copy
    // gets native territory metadata; existing travel catalogue instances are immutable.
    public TravelCatalog WithNativeCurrentTerritories(string seals,bool enabled=false)
    {
        if(!enabled)return this;
        var territoryRows=Territories.ToDictionary(p=>p.Key,p=>p.Value);
        using var doc=JsonDocument.Parse(File.ReadAllBytes(seals));
        foreach(var r in doc.RootElement.EnumerateArray())
        {
            var row=new TravelTerritory(r.GetProperty("zone").GetInt32(),r.GetProperty("name").GetString()!,
                r.GetProperty("mount").GetBoolean(),r.GetProperty("pillion").GetBoolean(),r.GetProperty("canReturn").GetBoolean(),
                r.GetProperty("group").GetInt32());
            if(territoryRows.TryGetValue(row.Id,out var existing) && existing!=row)
                throw new InvalidDataException($"conflicting current area {row.Id}");
            territoryRows[row.Id]=row;
        }
        return new TravelCatalog{Aetherytes=Aetherytes,ZoneLines=ZoneLines,Mounts=Mounts,Territories=territoryRows,Telepo=Telepo,Flight=Flight};
    }
}