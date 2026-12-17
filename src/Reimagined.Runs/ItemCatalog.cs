using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>
/// One TC Item row as written by work/item-data/build_all.py into data/original-client/items/items.json (TC sheet data, not verified
/// in the client). Names are the sheet's text verbatim. Slots are the equipped-slot indices of docs/original-client-inventory-packets.md
/// (0 MainHand, 1 OffHand, 2 Head, 3 Body, 4 Hands, 5 Waist, 6 Legs, 7 Feet, 8 Ears, 9 Neck, 10 Wrists, 11 RingRight, 12 RingLeft, 13 SoulCrystal);
/// Blocked are the slots this item empties (two-handed weapon: off hand).
/// </summary>
public sealed record ItemRow(int Id, string Name, int Ui, int SlotCat, IReadOnlyList<int> Slots, IReadOnlyList<int> Blocked,
    int Cjc, int LevelEquip, int ItemLevel, int Stack, ulong MainModel, ulong SubModel, int Rarity, int Restrict,
    bool Unique, bool Untradable, bool Indisposable)
{
    public bool IsEquipment => Slots.Count > 0;
    public bool TwoHanded => Slots.Contains(0) && Blocked.Contains(1);
    /// <summary>E21 stat pipeline (TC Item sheet via items.json, T1): weapon damage, defence, auto-attack delay, BaseParam bonuses
    /// [baseParam, value] and the HQ extra values (BaseParamSpecial, added on top of the NQ values for an HQ stack).</summary>
    public int IconId { get; init; }
    public int Phys { get; init; }
    public int Mag { get; init; }
    public int DefPhys { get; init; }
    public int DefMag { get; init; }
    public int DelayMs { get; init; }
    public IReadOnlyList<(int Param, int Value)> Params { get; init; } = [];
    public IReadOnlyList<(int Param, int Value)> HqParams { get; init; } = [];
    /// <summary>E24 gear audit: TC Item.CanBeHq (an item that cannot be HQ is never stored as HQ), Item.GrandCompany (0 none) and the
    /// ItemSpecialBonus kind of a non-HQ BaseParamSpecial list (2 set, 4 神應, 6 level-restricted set, 8 ...; rule not implemented: OPEN).</summary>
    public bool CanHq { get; init; }
    public int GrandCompany { get; init; }
    public int SpecialKind { get; init; }
    /// <summary>Base params of the non-HQ special bonus (set/神應...), never applied (OPEN).</summary>
    public IReadOnlyList<(int Param, int Value)> SpecialParams { get; init; } = [];
}

/// <summary>Read-only item lookup over items.json (rows, ClassJobCategory decode, ClassJob starting weapons).</summary>
public sealed class ItemCatalog
{
    private readonly Dictionary<int, ItemRow> rows;
    private readonly Dictionary<int, HashSet<string>> categoryJobs;
    public IReadOnlyDictionary<int, ItemRow> Rows => rows;
    /// <summary>ClassJob abbreviation -> ClassJob.ItemStartingWeapon item id (0 = none, for example ROG).</summary>
    public IReadOnlyDictionary<string, int> StartingWeapons { get; }

    public ItemCatalog(IEnumerable<ItemRow> items, IReadOnlyDictionary<int, string[]> categoryJobs, IReadOnlyDictionary<string, int> startingWeapons)
    {
        rows = items.ToDictionary(r => r.Id);
        this.categoryJobs = categoryJobs.ToDictionary(c => c.Key, c => new HashSet<string>(c.Value, StringComparer.Ordinal));
        StartingWeapons = startingWeapons;
    }

    public ItemRow? Find(int id) => rows.GetValueOrDefault(id);

    /// <summary>E24: EquipRaceCategory rows (SHEET: [race 1..8, male, female]), from items.json equipRaceCategory.</summary>
    public IReadOnlyDictionary<int, bool[]> EquipRace { get; init; } = new Dictionary<int, bool[]>();

    /// <summary>E24 (same test as ClientStore.CanEquip): Item.EquipRestriction against race 1..8 and gender 0 male / 1 female. Row 0/1, an
    /// unknown row, or an unknown race/gender (&lt; 0) is allowed.</summary>
    public bool CanWear(ItemRow item, int raceId, int gender)
    {
        if (item.Restrict <= 1 || !EquipRace.TryGetValue(item.Restrict, out var r) || r.Length < 10) return true;
        var raceOk = raceId is < 1 or > 8 || r[raceId - 1];
        return raceOk && (gender is not (0 or 1) || r[gender == 1 ? 9 : 8]);
    }

    /// <summary>ClassJobCategory test: does the item's category list this ClassJob abbreviation (THM, BLM, ...)?</summary>
    public bool UsableBy(ItemRow item, string jobAbbreviation) => CategoryAllows(item.Cjc, jobAbbreviation);

    public bool CategoryAllows(int category, string jobAbbreviation) =>
        categoryJobs.TryGetValue(category, out var jobs) && jobs.Contains(jobAbbreviation);

    public static ItemCatalog Load(string itemsJsonPath)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(itemsJsonPath));
        var root = doc.RootElement;
        var cats = new Dictionary<int, string[]>();
        foreach (var c in root.GetProperty("classJobCategories").EnumerateObject())
            cats[int.Parse(c.Name)] = c.Value.GetProperty("jobs").EnumerateArray().Select(j => j.GetString() ?? "").ToArray();
        var starting = new Dictionary<string, int>(StringComparer.Ordinal);
        foreach (var j in root.GetProperty("classJobs").EnumerateObject())
            starting[j.Value.GetProperty("abbr").GetString() ?? ""] = j.Value.TryGetProperty("startingWeapon", out var w) ? w.GetInt32() : 0;
        var list = new List<ItemRow>(root.GetProperty("rows").GetArrayLength());
        foreach (var r in root.GetProperty("rows").EnumerateArray())
        {
            int I(string n) => r.TryGetProperty(n, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetInt32() : 0;
            bool B(string n) => r.TryGetProperty(n, out var v) && v.ValueKind == JsonValueKind.True;
            int[] A(string n) => r.TryGetProperty(n, out var v) ? v.EnumerateArray().Select(x => x.GetInt32()).ToArray() : [];
            (int, int)[] P(string n) => r.TryGetProperty(n, out var v) && v.ValueKind == JsonValueKind.Array
                ? v.EnumerateArray().Where(x => x.ValueKind == JsonValueKind.Array && x.GetArrayLength() >= 2).Select(x => (x[0].GetInt32(), x[1].GetInt32())).ToArray() : [];
            ulong U(string n) => !r.TryGetProperty(n, out var v) ? 0 : v.ValueKind == JsonValueKind.String ? ulong.Parse(v.GetString()!) : v.GetUInt64();
            list.Add(new ItemRow(I("id"), r.GetProperty("name").GetString() ?? "", I("ui"), I("slotCat"), A("slots"), A("blocked"),
                I("cjc"), I("lvEquip"), I("ilvl"), Math.Max(1, I("stack")), U("mainModel"), U("subModel"), I("rarity"), I("restrict"),
                B("unique"), B("untradable"), B("indisposable"))
            {
                IconId = I("icon"), Phys = I("phys"), Mag = I("mag"), DefPhys = I("defPhys"), DefMag = I("defMag"), DelayMs = I("delayMs"), Params = P("params"), HqParams = P("hq"),
                CanHq = B("canHq"), GrandCompany = I("gc"),
                SpecialKind = r.TryGetProperty("special", out var sp) && sp.TryGetProperty("kind", out var sk) ? sk.GetInt32() : 0,
                SpecialParams = r.TryGetProperty("special", out var sp2) && sp2.TryGetProperty("values", out var sv)
                    ? sv.EnumerateArray().Where(x => x.GetArrayLength() >= 2).Select(x => (x[0].GetInt32(), x[1].GetInt32())).ToArray() : []
            });
        }
        var race = new Dictionary<int, bool[]>();
        if (root.TryGetProperty("equipRaceCategory", out var erc) && erc.ValueKind == JsonValueKind.Object)
            foreach (var e in erc.EnumerateObject()) race[int.Parse(e.Name)] = e.Value.EnumerateArray().Select(x => x.ValueKind == JsonValueKind.True).ToArray();
        return new ItemCatalog(list, cats, starting) { EquipRace = race };
    }
}
