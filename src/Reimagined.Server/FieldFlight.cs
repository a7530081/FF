using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Server;

public sealed record FlightTerritory(int Id,string Name);
public sealed record AetherCurrent(int Id,int QuestId,int EObjId,int LevelId,double[]? Position);
public sealed record FlightGroup(int Id,FlightTerritory[] Territories,AetherCurrent[] Currents);
public sealed record FlightProgress(int GroupId,int Attuned,int Required)
{
    public bool Unlocked => Required>0 && Attuned==Required;
}

public sealed class FieldFlight
{
    private readonly Dictionary<int,FlightGroup> byTerritory = [];

    public static FieldFlight Load(string path)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
        return new FieldFlight(doc.RootElement.GetProperty("groups").Deserialize<FlightGroup[]>(Program.JsonOptions)
            ?? throw new InvalidDataException("Missing flight groups."));
    }

    private FieldFlight(FlightGroup[] groups)
    {
        foreach(var group in groups)
        {
            if(group.Currents.Length==0 || group.Currents.Any(c=>c.QuestId==0 &&
                (c.EObjId==0 || c.LevelId==0 || c.Position is not {Length:3})))
                throw new InvalidDataException($"Invalid wind current data for group {group.Id}.");
            foreach(var territory in group.Territories) byTerritory.Add(territory.Id,group);
        }
    }

    public FlightProgress Progress(Career career,int zone)
    {
        if(!byTerritory.TryGetValue(zone,out var group)) return new(0,0,0);
        var attuned=group.Currents.Count(c=>c.QuestId==0 ? career.AttunedAetherCurrentIds.Contains(c.Id) :
            career.MainScenario.CompletedQuestIds.Contains(c.QuestId) || career.JobQuests.GetValueOrDefault(c.QuestId)?.Status=="completed");
        return new(group.Id,attuned,group.Currents.Length);
    }

    public AetherCurrent? GroundCurrent(int zone,int id) =>
        byTerritory.GetValueOrDefault(zone)?.Currents.FirstOrDefault(c=>c.Id==id && c.QuestId==0);
}
