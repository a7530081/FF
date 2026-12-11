using Reimagined.Runs;

namespace Reimagined.Server;

public sealed record RouteReference(string Name, int EntryLevel, int SyncLevel, string SourceUrl);
public sealed record DropRule(string EnemyId, EnemyLoot Loot, int ChancePerThousand = 1000,
    bool OnlyForCurrentJob=false,string? SourceUrl=null);
public sealed record FieldMaterial(string Id,int SourceItemId,string Name,int IconId,string Source);
public sealed record AdventureContent(string RouteName, RouteReference? Reference, IReadOnlyList<EquipmentDefinition> Equipment,
    IReadOnlyList<DropRule> Drops, FieldQuest? Quest, string Description = "", IReadOnlyList<FieldMaterial>? Materials = null,
    IReadOnlyList<int>? NativeEquipment=null)
{
    internal void Validate(IReadOnlySet<string> enemyIds)
    {
        if (string.IsNullOrWhiteSpace(RouteName) || Reference is { } reference &&
            (reference.EntryLevel is < 1 or > 100 || reference.SyncLevel < reference.EntryLevel ||
             !Uri.TryCreate(reference.SourceUrl, UriKind.Absolute, out var source) || source.Scheme != Uri.UriSchemeHttps))
            throw new InvalidDataException("Adventure reference, level or route name is invalid.");
        var itemIds = Equipment.Select(item => item.Id).ToHashSet(StringComparer.Ordinal);
        if (itemIds.Count != Equipment.Count || Equipment.Any(item => string.IsNullOrWhiteSpace(item.Id) ||
            string.IsNullOrWhiteSpace(item.Name) || item.Slot is not ("weapon" or "body" or "boots" or "accessory") ||
            item.RequiredLevel is < 1 or > 100 || item.BonusHealth is < 0 or > 500))
            throw new InvalidDataException("Equipment requires a unique ID, supported slot and bounded stats.");
        foreach (var id in NativeEquipment ?? [])
            if (id<=0 || !itemIds.Add("item."+id)) throw new InvalidDataException("Invalid native dungeon equipment.");
        if (Quest is { } quest && (quest.Quantity is < 1 or > 50 || quest.RequiredLevel is < 1 or > 100 ||
            string.IsNullOrWhiteSpace(quest.Id) || string.IsNullOrWhiteSpace(quest.ItemId) ||
            !itemIds.Contains(quest.RewardEquipmentId) || itemIds.Contains(quest.ItemId)))
            throw new InvalidDataException("Field quest has invalid item requirements or rewards.");
        var materials = (Materials ?? []).Select(material => material.Id).ToHashSet(StringComparer.Ordinal);
        if ((Materials ?? []).Any(m => m.SourceItemId<=0 || m.Id!="item."+m.SourceItemId || string.IsNullOrWhiteSpace(m.Name)) ||
            Drops.Select(drop => (drop.EnemyId, drop.Loot.ItemId)).Distinct().Count() != Drops.Count ||
            Drops.Any(drop => !enemyIds.Contains(drop.EnemyId) || drop.ChancePerThousand is < 1 or > 1000 ||
                drop.Loot.Quantity is < 1 or > 50 || (drop.Loot.Equipment
                    ? drop.Loot.Quantity != 1 || !itemIds.Contains(drop.Loot.ItemId)
                    : drop.Loot.ItemId != Quest?.ItemId && !materials.Contains(drop.Loot.ItemId))))
            throw new InvalidDataException("Drops must refer to configured enemies and known items.");
    }
}
