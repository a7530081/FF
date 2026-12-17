using Reimagined.Runs;

namespace Reimagined.Server;

/// <summary>
/// Local item-level ceilings for combat calculations only. The host provides the
/// validated per-duty cap. Neither admission item level nor item storage changes.
/// </summary>
public sealed class ItemLevelSync
{
    public int Limit { get; }

    // These four stats have no slot percentages in stat-caps.json. Resolve them
    // only from a consistent set of same-tier items. Do not interpolate by level.
    internal readonly record struct Ceiling(int Physical, int Magical, int Defense, int MagicDefense);
    private readonly Dictionary<(int Ui, int Slot, int Category), Ceiling> limits = [];

    public static ItemLevelSync? Create(ItemCatalog items, int limit) =>
        limit > 0 ? new ItemLevelSync(items, limit) : null;

    private ItemLevelSync(ItemCatalog items, int limit)
    {
        Limit = limit;
        var references = items.Rows.Values.Where(r => r.IsEquipment && r.ItemLevel == limit && r.SlotCat > 0)
            .ToLookup(r => (r.Ui, r.SlotCat));
        var allowed = new Dictionary<int, HashSet<string>>();
        HashSet<string> Jobs(int category)
        {
            if (!allowed.TryGetValue(category, out var jobs))
            {
                jobs = items.StartingWeapons.Keys.Where(job => items.CategoryAllows(category, job))
                    .ToHashSet(StringComparer.Ordinal);
                allowed.Add(category, jobs);
            }
            return jobs;
        }

        foreach (var (ui, slot, category) in items.Rows.Values
            .Where(r => r.IsEquipment && r.ItemLevel > limit && r.SlotCat > 0)
            .Select(r => (r.Ui, r.SlotCat, r.Cjc)).Distinct())
        {
            var tier = references[(ui, slot)];
            var candidates = tier.Where(r => r.Cjc == category).ToArray();
            if (candidates.Length == 0 && Jobs(category).Count != 0)
            {
                // Only a category covering every job of this item can substitute.
                // Reject conflicting alternatives rather than picking a stronger
                // shared armour row when a more specific class group exists.
                var compatible = tier.Where(r => Jobs(category).IsSubsetOf(Jobs(r.Cjc))).ToArray();
                candidates = compatible.Where(r => !compatible.Any(other =>
                    Jobs(other.Cjc).IsProperSubsetOf(Jobs(r.Cjc)))).ToArray();
            }
            if (candidates.Length == 0) continue;
            int Agreed(int param, Func<ItemRow, int> read)
            {
                int ceiling = read(candidates[0]);
                return ceiling > 0 && candidates.All(r => read(r) == ceiling &&
                    !r.Params.Any(p => p.Param == param && p.Value != 0) &&
                    !(r.CanHq && r.HqParams.Any(p => p.Param == param && p.Value != 0))) ? ceiling : 0;
            }
            limits[(ui, slot, category)] = new Ceiling(Agreed(12, r => r.Phys), Agreed(13, r => r.Mag),
                Agreed(21, r => r.DefPhys), Agreed(24, r => r.DefMag));
        }
    }

    internal Ceiling For(ItemRow item) => limits.GetValueOrDefault((item.Ui, item.SlotCat, item.Cjc));
}

public sealed partial class PlayerStatPipeline
{
    // This branch is entered only for pieces exceeding the duty cap. Collapse
    // NQ + eligible HQ on *this piece*, apply its own original ceiling first,
    // then apply the lower duty ceiling. Food is added by Compute afterwards.
    private int ApplySyncedItem(ItemLevelSync sync, ItemRow row, bool hq, bool magical, Dictionary<string, int> values)
    {
        // BaseParam IDs used by the pipeline are 1..46. No combat values are
        // inferred for unhandled IDs (crafting, gathering, other special bonuses).
        Span<int> totals = stackalloc int[47];
        totals.Clear();
        foreach (var (p, value) in row.Params)
            if (ParamName.ContainsKey(p)) totals[p] += value;
        totals[21] += row.DefPhys;
        totals[24] += row.DefMag;
        totals[12] = row.Phys;
        totals[13] = row.Mag;
        if (hq)
        {
            foreach (var (p, value) in row.HqParams)
            {
                if (p is not (12 or 13) && !ParamName.ContainsKey(p)) continue;
                int original = StatCap(row.ItemLevel, p, row.SlotCat);
                totals[p] += original > 0 ? Math.Min(value, Math.Max(0, original - totals[p])) : value;
            }
        }
        var cap = sync.For(row);
        static int Reduce(int value, int ceiling) => ceiling > 0 ? Math.Min(value, ceiling) : value;
        foreach (var (p, name) in ParamName)
        {
            if (totals[p] == 0) continue;
            int ceiling = p switch
            {
                21 => cap.Defense,
                24 => cap.MagicDefense,
                _ => StatCap(sync.Limit, p, row.SlotCat)
            };
            values[name] += Reduce(totals[p], ceiling);
        }
        if (!row.Slots.Contains(0)) return 0;
        return magical ? Reduce(totals[13], cap.Magical) : Reduce(totals[12], cap.Physical);
    }
}
