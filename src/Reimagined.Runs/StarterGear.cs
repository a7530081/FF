using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>
/// Starter data read from the project's data files (all TC sheet data, not verified in the client):
/// - weapon: ClassJob.ItemStartingWeapon through items.json classJobs (THM 2055, CNJ 1995, MRD 1749 ...; ROG has none: gap);
/// - race clothes: data/original-client/charamake-tc.json races[race].starterClothes[male|female] Body/Hands/Legs/Feet (Race RSEM/RSEF rows);
/// - test kit: starter-and-progression.json classes[abbr].recommended["1"] (implementation_choice rule IC-GEAR-1: placeholder level-1 gear).
/// Not available anywhere: the four opening rings (a choice in the opening, gap), any first-quest gear, starting gil.
/// </summary>
public sealed class StarterData
{
    private readonly Dictionary<(int Race, int Gender), int[]> clothes = [];
    private readonly Dictionary<string, int[]> kit = new(StringComparer.Ordinal);

    public IReadOnlyList<int> RaceClothes(int raceId, int gender) => clothes.GetValueOrDefault((raceId, gender)) ?? [];
    public IReadOnlyList<int> Level1Kit(string classAbbr) => kit.GetValueOrDefault(classAbbr) ?? [];

    public static StarterData Load(string projectRoot)
    {
        var d = new StarterData();
        using (var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(projectRoot, "data/original-client/charamake-tc.json"))))
            foreach (var race in doc.RootElement.GetProperty("races").EnumerateObject())
                foreach (var (name, gender) in new[] { ("male", 0), ("female", 1) })
                {
                    var set = race.Value.GetProperty("starterClothes").GetProperty(name);
                    d.clothes[(int.Parse(race.Name), gender)] = new[] { "Body", "Hands", "Legs", "Feet" }
                        .Where(s => set.TryGetProperty(s, out _)).Select(s => set.GetProperty(s).GetProperty("itemRow").GetInt32()).ToArray();
                }
        using (var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(projectRoot, "data/original-client/items/starter-and-progression.json"))))
            foreach (var cls in doc.RootElement.GetProperty("classes").EnumerateObject())
            {
                if (!cls.Value.GetProperty("recommended").TryGetProperty("1", out var l1)) continue;
                d.kit[cls.Name] = l1.GetProperty("slots").EnumerateObject().Where(s => s.Name != "MainHand")
                    .Select(s => s.Value.GetProperty("item").GetInt32()).ToArray();
            }
        return d;
    }
}

public static class StarterGear
{
    /// <summary>
    /// Fill a new inventory: the class starter weapon and the race starter clothes equipped; with <paramref name="testKit"/> (implementation_choice,
    /// a test aid, off by default) the level-1 recommended pieces of IC-GEAR-1 go to the armoury so equip/unequip can be tried. Returns notes for gaps.
    /// </summary>
    public static List<string> Seed(ClientInventory inv, InventoryRules rules, StarterData data, string classAbbr, int raceId, int gender, bool testKit)
    {
        var notes = new List<string>();
        void Wear(int itemId, string what)
        {
            if (rules.Items.Find(itemId) is not { Slots.Count: > 0 } row) { notes.Add($"{what}: item {itemId} not in items.json"); return; }
            if (!rules.Items.UsableBy(row, classAbbr)) { notes.Add($"{what}: item {itemId} {row.Name} not usable by {classAbbr}"); return; }
            inv.Set(InvContainers.Equipped, row.Slots[0], new ItemStack { ItemId = itemId });
        }
        if (rules.Items.StartingWeapons.GetValueOrDefault(classAbbr) is var w and > 0) Wear(w, "starter weapon");
        else notes.Add($"gap: ClassJob.ItemStartingWeapon is 0 for {classAbbr}: no starter weapon");
        var set = data.RaceClothes(raceId, gender);
        if (set.Count == 0) notes.Add($"gap: no starter clothes for race {raceId} gender {gender}");
        foreach (var c in set) Wear(c, "race clothes");
        if (testKit)
            foreach (var id in data.Level1Kit(classAbbr))
                if (rules.Items.Find(id) is { } row && rules.Items.UsableBy(row, classAbbr) && !rules.Add(inv, id, 1).Accepted)
                    notes.Add($"test kit: item {id} did not fit");
        return notes;
    }
}

/// <summary>Rules item keys (Career.Equipment/OwnedEquipment/Inventory, NativeItem.Id) and TC item ids.</summary>
public static class LegacyItemIds
{
    /// <summary>The synthetic starter ids that have a real TC row (docs/original-client-charamake.md; rules-equipment-comparison.json).</summary>
    public static readonly IReadOnlyDictionary<string, int> Synthetic = new Dictionary<string, int>(StringComparer.Ordinal)
    { ["starter.cnj.cane"] = 1995, ["starter.mrd.axe"] = 1749, ["starter.thm.staff"] = 2055 };

    public static readonly string[] RulesSlot = ["weapon", "offhand", "head", "body", "hands", "waist", "legs", "boots", "ears", "neck", "wrists", "ring", "ring", "soul"];

    public static int? ToTcId(string key, IEnumerable<NativeItem> natives)
    {
        if (Synthetic.TryGetValue(key, out var s)) return s;
        if (key.StartsWith("item.", StringComparison.Ordinal))
        {
            var digits = new string(key.AsSpan(5).ToArray().TakeWhile(char.IsDigit).ToArray());
            if (int.TryParse(digits, out var n) && n > 0) return n;
        }
        return natives.FirstOrDefault(i => i.Id == key) is { SourceItemId: > 0 } nat ? nat.SourceItemId : null;
    }

    /// <summary>A rules key for a TC item: a key the career already owns for it first, then the plain native item, else null (rules do not know it).</summary>
    public static string? ToRulesId(int tcId, IReadOnlyList<NativeItem> natives, IEnumerable<string> owned)
    {
        var hint = owned.FirstOrDefault(k => ToTcId(k, natives) == tcId);
        if (hint is not null) return hint;
        return (natives.FirstOrDefault(i => i.SourceItemId == tcId && !i.Hq && i.Id == "item." + tcId) ??
                natives.FirstOrDefault(i => i.SourceItemId == tcId && !i.Hq))?.Id;
    }
}

/// <summary>One drop line of an enemy kill.</summary>
public sealed record LootDrop(int ItemId, int Quantity);

/// <summary>
/// BNpcName -> item relations of loot.json (LuminaSupplemental MobDrop, community Global data, not TC-verified: relations only, no
/// probability) with the per-kill chances of rule IC-DROP-1 (implementation_choice: no source gives drop rates). A BNpcName without a
/// relation yields nothing; no drop is ever invented. The roll is deterministic from the seed the caller gives (kill key).
/// </summary>
public sealed class LootTable
{
    private readonly Dictionary<int, int[]> byName = [];
    private readonly Dictionary<string, double> chance = new(StringComparer.Ordinal);
    private readonly Dictionary<int, string> uiClass = [];
    private readonly ItemCatalog items;
    private LootTable(ItemCatalog items) => this.items = items;

    public int NameCount => byName.Count;
    public bool HasTable(int bnpcNameId) => byName.ContainsKey(bnpcNameId);
    public IReadOnlyList<int> Candidates(int bnpcNameId) => byName.GetValueOrDefault(bnpcNameId) ?? [];

    public static LootTable Load(string lootJsonPath, ItemCatalog items)
    {
        var t = new LootTable(items);
        using var doc = JsonDocument.Parse(File.ReadAllBytes(lootJsonPath));
        var root = doc.RootElement;
        foreach (var g in root.GetProperty("mobDropRelations").EnumerateArray().GroupBy(r => r.GetProperty("bnpcName").GetInt32()))
            t.byName[g.Key] = g.Select(r => r.GetProperty("item").GetInt32()).Distinct().Order().ToArray();
        var rule = root.GetProperty("defaultDropChance");
        foreach (var c in rule.GetProperty("perKillDropChance").EnumerateObject()) t.chance[c.Name] = c.Value.GetDouble();
        foreach (var cls in rule.GetProperty("classification").EnumerateObject())
        {
            if (cls.Value.ValueKind != JsonValueKind.Object) continue;
            foreach (var ui in cls.Value.EnumerateObject()) t.uiClass[int.Parse(ui.Name)] = cls.Name;
        }
        return t;
    }

    public double ChanceOf(ItemRow row) =>
        row.SlotCat != 0 ? chance[row.Rarity == 1 ? "equipmentWhite" : "equipmentOther"] : chance[uiClass.GetValueOrDefault(row.Ui, "otherMisc")];

    /// <summary>IC-DROP-1: each listed (BNpcName, item) relation rolls once with its class chance; at most 1 equipment and 2 drops per kill; quantity 1.</summary>
    public List<LootDrop> Roll(int bnpcNameId, ulong seed)
    {
        var drops = new List<LootDrop>();
        var equipment = 0;
        foreach (var id in Candidates(bnpcNameId))
        {
            if (drops.Count >= 2) break;
            if (items.Find(id) is not { } row) continue;
            if (row.SlotCat != 0 && equipment >= 1) continue;
            var roll = (Mix(seed ^ ((ulong)id * 0x9E3779B97F4A7C15UL)) >> 11) / (double)(1UL << 53);
            if (roll >= ChanceOf(row)) continue;
            if (row.SlotCat != 0) equipment++;
            drops.Add(new LootDrop(id, 1));
        }
        return drops;
    }

    private static ulong Mix(ulong z)
    {
        z += 0x9E3779B97F4A7C15UL;
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9UL;
        z = (z ^ (z >> 27)) * 0x94D049BB133111EBUL;
        return z ^ (z >> 31);
    }

    /// <summary>FNV-1a 64 of the text: a stable seed from a kill key.</summary>
    public static ulong StableSeed(string text)
    {
        var h = 14695981039346656037UL;
        foreach (var b in System.Text.Encoding.UTF8.GetBytes(text)) { h ^= b; h *= 1099511628211UL; }
        return h;
    }
}
