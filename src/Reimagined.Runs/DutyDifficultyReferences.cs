using System.Collections.Frozen;
using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>Catalogue-only projections. A row must round-trip to the exact InstanceContent
/// and agree with the independent sync table. Alternate variants are useful for comparison,
/// never as a fallback when an encounter binding is absent.</summary>
internal static class DutyDifficultyReferences
{
    private static readonly FrozenDictionary<int,string> Classification = BuildClasses();
    private static FrozenDictionary<int,string> BuildClasses()
    {
        var classes = new Dictionary<int,string>();
        void Add(string kind, params int[] ids)
        {
            foreach (int id in ids) classes.Add(id, kind);
        }
        Add("standard", 5,7,9,10,12,13,14,17,22,23);
        Add("hard_variant", 18,19,20,21,24,25,26,28,29,30);
        Add("standard", 112,113,114,115,136,137,138,139,186,187,188,189,252,253,254,255,286,287,288,289,
            587,588,589,590,653,682,684,689,715,719,726,728,747,749,751,758,800,806,808,810,872,876,
            880,883,936,938,940,942,985,987,989,991,1019,1021,1023,1025);
        Add("standard", 120,168,220,281,550,636,700,736,779,866,911,962,1015,1058);
        Add("savage", 116,117,118,119,147,148,149,150,190,191,192,193,256,257,258,259,292,293,294,295,
            591,592,593,594,654,683,685,690,716,720,727,729,748,750,752,759,801,807,809,811,873,877,
            881,884,937,939,941,943,986,988,990,992,1020,1022,1024,1026);
        Add("extreme", 87,89,135,170,184,224,244,264,278,291,475,538,597,638,658,667,693,718,725,739,
            763,782,791,803,833,871,924,950,965,996,1017,1031,1062);
        Add("alternate", 91,846);
        Add("ultimate", 280,539,694,788,908,1006);
        Add("unreal", 1042);
        Add("chaotic", 1010);
        Add("criterion", 878,946,979);
        Add("criterion_savage", 879,947,980);
        return classes.ToFrozenDictionary();
    }

    // 761 points to PublicContent 31. It does not have an InstanceContent identity.
    internal static bool IsReadOnly(int cfc) => cfc == 761 || Classification.ContainsKey(cfc);

    private static int I(JsonElement d, string field) => d.GetProperty(field).GetInt32();
    private static string S(JsonElement d, string field) => d.GetProperty(field).GetString()
        ?? throw new InvalidDataException($"Null duty field {field}");
    private static void Require(bool passed, int cfc, string reason)
    {
        if (!passed) throw new InvalidDataException($"CFC {cfc} failed {reason}");
    }

    internal static void Extend(string dir, Dictionary<int,JsonElement> levels, List<DutyDifficultyDefinition> entries)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir, "..", "catalogue", "duties.json")));
        var root = doc.RootElement;
        var rows = root.GetProperty("duties").EnumerateArray().ToDictionary(d => I(d,"id"));
        Require(I(root,"count") == rows.Count, 0, "catalogue count");
        var existing = entries.ToDictionary(d => d.Key.Cfc);
        var used = new HashSet<int>();
        foreach (var id in existing.Keys.Concat(Classification.Keys))
        {
            var raw = rows[id];
            var sync = levels[id];
            var link = raw.GetProperty("contentLink");
            var instance = raw.GetProperty("instanceContent");
            var key = new DutyDifficultyKey(id, I(raw,"territoryType"), I(instance,"id"));
            var stage = I(raw,"expansion") switch
            {
                0 => "arr", 1 => "hw", 2 => "sb", 3 => "shb", 4 => "ew", 5 => "dt",
                _ => throw new InvalidDataException($"CFC {id} unsupported expansion")
            };
            int type = I(raw,"contentType"), minutes = I(raw,"timeLimitMin");
            int level = I(raw,"classJobLevelRequired"), cap = I(raw,"levelSync");
            int ilvl = I(raw,"itemLevelRequired"), icap = I(raw,"itemLevelSync");
            string name = S(raw,"name");
            Require(key.Territory > 0 && key.InstanceContentRow > 0 && used.Add(key.InstanceContentRow) &&
                I(link,"type") == 1 && I(link,"content") == key.InstanceContentRow && instance.GetProperty("roundTripToCfc").GetBoolean() &&
                !raw.GetProperty("isPvP").GetBoolean() && !string.IsNullOrWhiteSpace(name) &&
                S(sync,"name") == name && S(sync,"stage") == stage && I(sync,"contentType") == type &&
                I(sync,"levelRequired") == level && I(sync,"levelSync") == cap && level > 0 && cap >= level &&
                I(sync,"itemLevelRequired") == ilvl && I(sync,"itemLevelSync") == icap && ilvl >= 0 && (icap == 0 || icap >= ilvl) &&
                minutes > 0 && minutes == I(instance,"timeLimitMin"), id, "sheet identity/sync");
            var members = raw.GetProperty("members");
            var roles = members.GetProperty("rolesPerParty");
            int size = I(members,"totalPlayers"), parties = I(members,"parties");
            int tank = I(roles,"tank"), healer = I(roles,"healer"), melee = I(roles,"melee"), ranged = I(roles,"ranged");
            Require((I(members,"contentMemberTypeId"),size,parties,tank,healer,melee,ranged) is
                (2 or 31,4,1,1,1,1,1) or (3,8,1,2,2,2,2) or (4,24,3,1,2,3,2) or (33,24,3,2,2,2,2) &&
                I(members,"playersPerParty") * parties == size, id, "role counts");
            var rewards = raw.GetProperty("questsUnlockingViaReward").EnumerateArray().Select(q => I(q,"quest")).ToArray();
            if (existing.TryGetValue(id, out var prior))
            {
                Require(prior.Key == key && prior.Name == name && prior.TotalPlayers == size && prior.Parties == parties &&
                    prior.Tanks == tank && prior.Healers == healer && prior.Damage == melee + ranged &&
                    prior.TimeLimitMin == minutes && stage == "arr" &&
                    (!prior.Candidate || (prior.UnlockKind == "quest-reward" ? rewards.SequenceEqual([prior.UnlockQuest]) : rewards.Length == 0)),
                    id, "main/candidate cross-check");
                continue;
            }
            string difficulty = Classification[id];
            Require(!raw.GetProperty("msqRequired").GetBoolean() && rewards.Length <= 1 && rewards.All(q => q > 0) &&
                (difficulty switch
                {
                    "hard_variant" => type == 2 && stage == "arr" && size == 4,
                    "standard" => stage == "arr" ? type == 2 && size == 4 : type == 5 && size is 8 or 24 && !name.Contains("零式"),
                    "extreme" => type == 4 && size == (id == 475 ? 4 : 8) && name.StartsWith("極 ", StringComparison.Ordinal),
                    "alternate" => type == 4 && size == 8 && S(raw,"shortCode").EndsWith("_2", StringComparison.Ordinal),
                    "savage" => type == 5 && size == 8 && name.Contains("零式"),
                    "ultimate" => type == 28 && size == 8 && S(raw,"dutyClass") == "ultimate",
                    "unreal" => type == 4 && size == 8 && name.StartsWith("幻 ", StringComparison.Ordinal),
                    "chaotic" => type == 37 && size == 24,
                    "criterion" or "criterion_savage" => type == 30 && size == 4 && name.Contains("零式") == (difficulty == "criterion_savage"),
                    _ => false
                }), id, "difficulty");
            string kind = type switch { 2 or 30 => "dungeon", 4 => "trial", 28 => "ultimate", _ => "raid" };
            var entry = new DutyDifficultyDefinition(key, name, kind, difficulty, true, size, parties, tank, healer, melee + ranged,
                level, cap, ilvl, icap, minutes, rewards.Length == 1 ? "quest-reward" : "OPEN", rewards.SingleOrDefault(), [])
                { Stage = stage, Source = "catalogue" };
            if (id is >= 17 and <= 26 or >= 28 and <= 30) entry = SideDungeon(dir, entry);
            entries.Add(entry);
        }

        // The name or place alone is not sufficient. Some raids reuse a place across floors.
        for (int i = 0; i < entries.Count; i++)
        {
            var d = entries[i];
            var cfc = d.Key.Cfc;
            var current = rows[cfc];
            var basic = cfc switch
            {
                18 => 3, 19 => 6, 20 => 8, 21 => 7, 24 => 2, 25 => 11, 26 => 9, 28 => 4, 29 => 14, 30 => 10,
                59 or 63 => 56, 60 or 64 => 57, 61 or 65 => 58, 67 => 66, 68 => 830, 73 => 72, 78 => 77, 80 => 79,
                _ => 0
            };
            if (d.Difficulty is "savage" or "criterion_savage")
            {
                string code = S(current,"shortCode");
                Require(code.EndsWith("_2", StringComparison.Ordinal), cfc, "paired short code");
                basic = entries.Single(x => x.Stage == d.Stage && x.Kind == d.Kind &&
                    x.Difficulty is "standard" or "legacy_coil" or "criterion" &&
                    S(rows[x.Key.Cfc],"shortCode") == code[..^2]).Key.Cfc;
            }
            if (basic == 0) continue;
            var other = entries.Single(x => x.Key.Cfc == basic);
            Require(S(current,"placeName") == S(rows[basic],"placeName") && other.Kind == d.Kind && other.Stage == d.Stage &&
                d.Key.Territory != other.Key.Territory && d.Key.InstanceContentRow != other.Key.InstanceContentRow, cfc, "distinct variant");
            entries[i] = d with { BaseCfc = basic };
        }
    }

    private static DutyDifficultyDefinition SideDungeon(string dir, DutyDifficultyDefinition d)
    {
        int cfc = d.Key.Cfc;
        bool early = cfc <= 25;
        string lane = early ? "e27-2x-a" : "e27-2x-b";
        using var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir, lane, early ? $"duty-{cfc}.json" : $"{cfc}.json")));
        var root = doc.RootElement;
        var row = early ? root : root.GetProperty("duty");
        var completion = root.GetProperty("completion");
        Require(I(root,"schemaVersion") == 1 && I(root,"cfc") == cfc && S(row,"tcName") == d.Name &&
            S(row,"dutyClass") == "dungeon" && I(row,"territoryType") == d.Key.Territory &&
            I(row,"levelRequired") == d.LevelRequired && I(row,"levelSync") == d.LevelSync &&
            I(row,early ? "itemLevelRequired" : "ilvlRequired") == d.ItemLevelRequired &&
            I(row,early ? "itemLevelSync" : "ilvlSync") == d.ItemLevelSync && I(row,"timeLimitMin") == d.TimeLimitMin &&
            completion.GetProperty("finalDeathBinding").ValueKind == JsonValueKind.Null, cfc, "side dungeon identity");
        if (early)
        {
            var register = row.GetProperty("registration");
            var entry = row.GetProperty("entry");
            Require(!register.GetProperty("enabled").GetBoolean() && !register.GetProperty("registered").GetBoolean() &&
                !completion.GetProperty("enabled").GetBoolean() && I(row.GetProperty("party"),"total") == d.TotalPlayers,
                cfc, "inert registration");
            if (d.UnlockQuest != 0)
            {
                Require(I(entry.GetProperty("unlockQuest"),"id") == d.UnlockQuest, cfc, "side unlock");
                return d with { Source = lane };
            }
            int entryQuest = I(entry.GetProperty("entryQuest"),"id");
            Require(entryQuest > 0, cfc, "side entry");
            return d with { Source = lane, UnlockKind = "quest-listed", RelatedQuest = entryQuest };
        }
        var quest = root.GetProperty("entryRequirements").GetProperty("unlockQuest");
        Require(I(row,"instanceContentRow") == d.Key.InstanceContentRow && I(row.GetProperty("party"),"totalPlayers") == d.TotalPlayers &&
            !root.GetProperty("registered").GetBoolean() && !completion.GetProperty("registrable").GetBoolean() &&
            S(completion,"status") == "OPEN" && I(quest,"id") > 0 && quest.GetProperty("instancesParam").EnumerateArray().Count(
                p => I(p,"instanceContentId") == d.Key.InstanceContentRow && S(p,"name") == d.Name) == 1, cfc, "side quest link");
        return d with { Source = lane, UnlockKind = "quest-listed", RelatedQuest = I(quest,"id") };
    }
}
