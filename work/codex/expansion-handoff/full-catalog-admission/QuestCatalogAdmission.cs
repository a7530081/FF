using System.Collections.Frozen;
using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>Host-owned admission, built at startup from the installed playable catalog.</summary>
public sealed class QuestCatalogAdmission
{
    public QuestCatalog HostCatalog { get; }
    private readonly FrozenSet<int> approved;

    private QuestCatalogAdmission(QuestCatalog published)
    {
        HostCatalog = published;
        approved = published.Quests.Keys.ToFrozenSet();
    }

    public bool Allows(int id) => approved.Contains(id);

    public static QuestCatalogAdmission Compare(string installedPath, string offlineCandidatePath)
    {
        var published = QuestCatalog.Load(installedPath);
        var candidate = QuestCatalog.Load(offlineCandidatePath);
        foreach (var (id, definition) in published.Quests)
        {
            if (JsonSerializer.Serialize(candidate.Find(id)) != JsonSerializer.Serialize(definition))
                throw new InvalidDataException($"Candidate lacks the approved definition {id}");
        }
        if (candidate.Aliases.Count != published.Aliases.Count ||
            published.Aliases.Any(pair => !candidate.Aliases.TryGetValue(pair.Key, out var other) || !pair.Value.SetEquals(other)) ||
            published.QuestExp is null || JsonSerializer.Serialize(candidate.QuestExp) != JsonSerializer.Serialize(published.QuestExp))
            throw new InvalidDataException("Candidate differs from the installed alias or EXP data");
        return new QuestCatalogAdmission(published);
    }
}
