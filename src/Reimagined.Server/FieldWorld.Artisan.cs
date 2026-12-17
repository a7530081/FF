using Reimagined.Runs;

namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    /// <summary>Check before leaving the previous session, paying to travel, or starting a duty.</summary>
    public bool CanVisitWithJob(Career career, int destination)
    {
        if (!ArtisanCatalog.IsClass(career.SelectedJobId)) return true;
        if (!territories.FieldMaps.TryGetValue(destination, out var field))
            return territories.Maps.TryGetValue(destination, out var town) && town.Kind is "town" or "indoor" or "mist-ferry";
        return field.Kind == "field" && runs.CanVisitArtisanField(career, destination);
    }

    private bool CheckArtisanVisit(Career career, FieldTerritory field, RunState? adopt, string? buildId, QuestBattleRun? battle)
    {
        if (!ArtisanCatalog.IsClass(career.SelectedJobId)) return false;
        if (field.Map.Kind != "field" || battle != null || buildId != null ||
            !runs.CanVisitArtisanField(career, field.Map.TerritoryId, resume: true) ||
            adopt != null && (!ArtisanField.IsVisit(adopt) || adopt.JobId != career.SelectedJobId ||
                              adopt.CharacterId != career.CharacterId || adopt.DungeonId != field.FieldId))
            throw new RuleException("artisan-field-unavailable", "Equip a combat weapon for this area.");
        return true;
    }
}
