using Reimagined.Runs;
using Reimagined.Server;
using System.Text.Json;

internal static class Probe
{
    private static int checks, failures;
    private static void Check(bool ok, string what)
    {
        checks++;
        if (!ok) { failures++; Console.Error.WriteLine($"FAIL {what}"); }
    }

    private static bool Equivalent(PlayerStatsResult left, PlayerStatsResult right) =>
        (left with { Key = "", Values = right.Values }) == (right with { Key = "" }) &&
        left.Values.OrderBy(k => k.Key).SequenceEqual(right.Values.OrderBy(k => k.Key));

    private static int Main()
    {
        try
        {
            Run();
            Console.WriteLine($"Item sync checks {checks-failures}/{checks}");
            return failures == 0 ? 0 : 1;
        }
        catch (Exception error)
        {
            Console.Error.WriteLine($"Item sync probe error {error.GetType().Name}: {error.Message}");
            return 2;
        }
    }

    private static void Run()
    {
        var root = Directory.GetCurrentDirectory();
        var items = ItemCatalog.Load(Path.Combine(root,"data/original-client/items/items.json"));
        var rules = new InventoryRules(items);
        var pipeline = PlayerStatPipeline.Load(root) ?? throw new InvalidDataException("No stat data");
        var sets = RecommendedGear.Load(root) ?? throw new InvalidDataException("No gear data");
        var sync = ItemLevelSync.Create(items, 60) ?? throw new InvalidDataException("No sync");
        Check(sync.Limit == 60 && ItemLevelSync.Create(items, 0) == null && ItemLevelSync.Create(items, -1) == null, "positive limits only");
        ItemRow Row(int id) => items.Find(id) ?? throw new InvalidDataException($"Missing item {id}");
        const string job = "THM";
        PlayerStatsResult One(ItemRow row, bool hq, ItemLevelSync? cap) =>
            pipeline.Compute(job, 50, 0, [(row,hq)], null, cap);
        var naked = pipeline.Compute(job, 50, 0, []);
        var raw = One(Row(10640), true, null);
        var down = One(Row(10640), true, sync);
        Check(raw.WeaponDamage == 64 && down.WeaponDamage == 58, "weapon base plus HQ reduced once");
        Check(down.Values["INT"] - naked.Values["INT"] == 18 && down.Values["VIT"] - naked.Values["VIT"] == 20, "two-handed main attributes");
        Check(down.Values["CriticalHit"] - naked.Values["CriticalHit"] == 26, "secondary cap");
        Check(down.Key != raw.Key && raw.Key == One(Row(10640),true,null).Key, "keys on transition");
        Check(One(Row(10922), true, sync).Values["Defense"] == 50 && One(Row(10922),true,sync).Values["MagicDefense"] == 87, "HQ defense reduced");
        Check(One(Row(10922), false, sync).Values["MagicDefense"] == 86, "NQ defense not raised");
        Check(One(Row(10929), true, sync).Values["Defense"] == 67 && One(Row(10929),true,sync).Values["MagicDefense"] == 117, "body ceilings");
        foreach (int id in new[] { 2055, 2130, 14891, 1671, 2824, 3108, 6315, 27675 })
            Check(Row(id).ItemLevel <= 60 && Equivalent(One(Row(id),false,sync),One(Row(id),false,null)), $"unchanged low or exact {id}");
        var sparse = Row(10640) with { Params = [(4,2),(3,1)], Mag=12 };
        var mixed = pipeline.Compute(job,50,0,[(sparse,false),(Row(10929),false)],null,sync);
        Check(mixed.WeaponDamage == 12 && mixed.Values["INT"]-naked.Values["INT"] == 19, "no increase or pooled budget");
        var split = Row(10640) with { Params = [(4,13),(4,14)], HqParams = [(4,7),(4,6),(13,15)] };
        Check(One(split,true,sync).Values["INT"]-naked.Values["INT"] == 18 && One(split,true,sync).WeaponDamage == 58, "duplicate parameter cannot bypass");
        var wrongSlot = Row(10640) with { SlotCat = 999 };
        Check(Equivalent(One(wrongSlot,true,null),One(wrongSlot,true,sync)), "missing slot no fabricated stats");
        var unsupported = ItemLevelSync.Create(items, 9999);
        Check(Equivalent(raw, One(Row(10640),true,unsupported)), "unsupported limit unchanged");
        var noAnchor = new ItemCatalog([Row(10640)],new Dictionary<int,string[]>(),new Dictionary<string,int>());
        var unbound = One(Row(10640),true,ItemLevelSync.Create(noAnchor,60));
        Check(unbound.WeaponDamage == raw.WeaponDamage && unbound.Values["INT"] == down.Values["INT"],"missing WD source does not cancel known cap");
        var conflict = new ItemCatalog([Row(10640),Row(14891),Row(14891) with { Id = 900000, Mag = 57 }],
            new Dictionary<int,string[]>(),new Dictionary<string,int>());
        Check(One(Row(10640),true,ItemLevelSync.Create(conflict,60)).WeaponDamage == raw.WeaponDamage, "conflicting WD references");
        var other = new ItemCatalog([Row(10640),Row(14891) with { Cjc=59 }],
            new Dictionary<int,string[]> { [55]=["THM","BLM"], [59]=["GLA","MRD"] },
            new Dictionary<string,int> { ["THM"]=0, ["BLM"]=0, ["GLA"]=0, ["MRD"]=0 });
        Check(One(Row(10640),true,ItemLevelSync.Create(other,60)).WeaponDamage == raw.WeaponDamage, "no unrelated category");
        // Reuse the same slots as the offline duty availability controls. A stat
        // calculation receives neither an inventory writer nor a real character.
        int[] slots = [0,2,3,4,6,7,8,9,10,11,12];
        int[] level115 = [10640,10922,10929,10936,10950,10957,11072,11060,11066,11078,11078];
        int[] level42 = [2130,2702,3108,3691,3413,3860,4248,4360,4148,4486,4486];
        var bag = new ClientInventory();
        void Wear(int[] ids)
        {
            for (int i=0; i<ids.Length; i++) bag.Set(InvContainers.Equipped,slots[i],new ItemStack { ItemId = ids[i] });
        }
        PlayerStatsResult Read(ItemLevelSync? cap, IReadOnlyList<FoodBonus>? food = null) =>
            pipeline.Compute(job,50,0,bag.All().Where(x => x.Container == InvContainers.Equipped && x.Stack.Condition > 0)
                .Select(x => (Row(x.Stack.ItemId),x.Stack.Hq)), food, cap);
        Wear(level42);
        Check(rules.ItemLevel(bag)==42 && Equivalent(Read(null),Read(sync)), "legitimate average 42 baseline");
        Wear(level115);
        string before = JsonSerializer.Serialize(bag);
        Check(rules.ItemLevel(bag)==115, "raw average 115");
        var stored = Read(null);
        var active = Read(sync);
        Check(active.Values["INT"] == naked.Values["INT"] + 125 && active.Values["VIT"] == naked.Values["VIT"] + 144, "actual eleven-piece stat sum");
        Check(active.MaxHp < stored.MaxHp && active.ReferenceHp == stored.ReferenceHp && active.DamagePerPotency < stored.DamagePerPotency, "naked HP reference stable");
        Check(active.Values["Defense"] == 284 && active.Values["MagicDefense"] == 490, "defense ceilings do not increase low stats");
        Check(Equivalent(active,Read(sync)) && Equivalent(stored,Read(null)) && active.Key == Read(sync).Key, "repeat and exit");
        Check(before == JsonSerializer.Serialize(bag) && rules.ItemLevel(bag) == 115, "inventory untouched");
        var food = Read(sync,[new FoodBonus(3,10,12,true),new FoodBonus(4,3,0,false)]);
        Check(food.Values["VIT"] == active.Values["VIT"] + 12 && food.Values["INT"] == active.Values["INT"] + 3 &&
              food.Key != active.Key && food.MaxHp > active.MaxHp, "relative and flat food applied after sync");
        var weapon = bag.Get(InvContainers.Equipped,0)!;
        weapon.Condition=0;
        var broken=Read(sync);
        Check(broken.WeaponDamage == 0 && active.Values["INT"]-broken.Values["INT"] == 18 && broken.Key != active.Key, "broken main hand omitted by host filter");
        weapon.Condition=30000;
        Check(Equivalent(active,Read(sync)) && before == JsonSerializer.Serialize(bag), "repaired item usable");
        Console.WriteLine($"THM i115 -> i60 HP {stored.MaxHp}->{active.MaxHp}, k {stored.DamagePerPotency}->{active.DamagePerPotency}, average={rules.ItemLevel(bag)}");
        int jobs = 0, placements = 0;
        foreach (var (name, track) in RecommendedGear.TrackOf)
        {
            jobs++;
            var rows = sets.Rows(name,50,items.Find);
            var baseline = sets.Stats(pipeline,name,50,items.Find)!;
            var ally = sets.Stats(pipeline,name,50,items.Find,sync)!;
            var projected = pipeline.Compute(name,50,0,rows,null,sync);
            Check(Equivalent(projected,ally) && ally.Key == projected.Key, $"{name} companion path");
            Check(ally.WeaponDamage == 58 && baseline.WeaponDamage > ally.WeaponDamage, $"{name} weapon reference");
            Check(rows.All(e => e.Row.ItemLevel > 60), $"{name} all over ceiling");
            Check(ally.MaxHp < baseline.MaxHp && ally.DamagePerPotency < baseline.DamagePerPotency &&
                ally.ReferenceHp == baseline.ReferenceHp && ally.Key != baseline.Key, $"{name} scale only once");
            Check(Equivalent(baseline,sets.Stats(pipeline,name,50,items.Find,null)!), $"{name} exit");
            foreach (var key in new[] { "STR","DEX","VIT","INT","MND","PIE","Defense","MagicDefense",
                "CriticalHit","DirectHit","SkillSpeed","SpellSpeed","Determination","Tenacity" })
                Check(ally.Values[key] <= baseline.Values[key], $"{name} nonincreasing {key}");
            var (smallP,smallM,bigP,bigM) = track switch
            {
                "MRD" or "GLA" => (124,124,167,167),
                "LNC" => (87,68,117,92),
                "PGL" or "ARC" or "ROG" => (68,68,92,92),
                "THM" or "ACN" or "CNJ" => (50,87,67,117),
                _ => throw new InvalidDataException("Unknown recommended gear track")
            };
            foreach(var row in rows.Select(pair => pair.Row).Where(r => r.SlotCat is 3 or 4 or 5 or 7 or 8))
            {
                bool big=row.SlotCat is 4 or 7;
                var equipped=pipeline.Compute(name,50,0,[(row,false)],null,sync);
                Check(equipped.Values["Defense"] == Math.Min(row.DefPhys,big?bigP:smallP) &&
                      equipped.Values["MagicDefense"] == Math.Min(row.DefMag,big?bigM:smallM),
                      $"{name} slot {row.SlotCat} category {row.Cjc}");
            }
            if (name == track) placements += rows.Count;
        }
        Check(jobs == 19 && placements == 100, "current jobs and distinct recommended track positions");
        Console.WriteLine($"Jobs={jobs} tracks={RecommendedGear.TrackOf.Values.Distinct().Count()} placements={placements}");
    }
}
