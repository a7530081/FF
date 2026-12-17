using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Server;

internal static class Program
{
    private static int checks, refused;
    private static void Need(bool ok, string detail)
    {
        if (!ok) throw new InvalidDataException(detail);
        checks++;
    }

    private static void Reject(Action action, string reason)
    {
        try { action(); }
        catch (InvalidDataException) { refused++; return; }
        throw new InvalidDataException("Not rejected: " + reason);
    }

    private static JsonElement Edited(JsonElement source, Action<JsonObject> change)
    {
        var obj = JsonNode.Parse(source.GetRawText())!.AsObject();
        change(obj);
        return JsonSerializer.SerializeToElement(obj);
    }

    private static JsonObject Job(JsonObject t, string id) => t["jobs"]!.AsArray()
        .Single(j => (string?)j!["abbr"] == id)!.AsObject();

    public static int Main(string[] args)
    {
        try
        {
            const string prefix = "optional-stats-";
            if (args.Length != 2 || !args[1].StartsWith(prefix, StringComparison.Ordinal) ||
                !Guid.TryParseExact(args[1][prefix.Length..], "N", out _))
                throw new InvalidDataException("Use Run-Checks.ps1 with a new result directory.");
            var root = Path.GetFullPath(args[0]);
            var file = Path.Combine(root, "work/e27/suite/results", args[1], "estimates.json");
            if (File.Exists(file)) throw new IOException("Refusing to overwrite a previous estimate.");
            var src = OptionalJobStats.Sources.Read(root);
            var proposal = OptionalJobStats.Estimate(src);
            var bytes = proposal.Export();
            var stats = OptionalJobStats.Verify(root, bytes);
            Need(stats.CalibrationCount == 950, "19 x 50 calibration");
            Console.WriteLine("Calibrated 950 job levels: HP, reference K and weapon damage.");
            var data = JsonNode.Parse(bytes)!.AsObject();
            Need((bool)data["enabled"]! == false && (string?)data["model"] == "local-estimate", "opt-in boundary");
            var before = PlayerStatPipeline.Load(root)!;
            foreach (var (job, id, main, tank, w30, hp30, k30, hp50, k50) in new[]
            {
                ("MCH", 31, "DEX", false, 10481, 544, 0.5568, 1470, 1.1659),
                ("DRK", 32, "STR", true, 10419, 777, 0.5076, 2270, 1.0266),
                ("AST", 33, "MND", false, 10543, 544, 0.5568, 1470, 1.1659)
            })
            {
                Need(!before.Knows(job, 30) && before.ReferenceK(job, 30) == 0, "default pipeline changed");
                var health = data["levelHealth"]!;
                var dpp = health["originalDamagePerPotency"]!;
                var series = new[] { health["maxHp"]![job]!, dpp["k"]![job]!, dpp["weaponDamage"]![job]!,
                    data["referenceWeaponIds"]![job]! };
                Need(series.All(s => s.AsArray().Count == 50 && s.AsArray().Take(29).All(v => v == null)), "extrapolation in export");
                foreach (int level in new[] { int.MinValue, -1, 0, 1, 18, 29, 51, 60, 90, 100, int.MaxValue })
                    Need(stats.Find(job, id, level) == null, "level accepted outside range");
                Need(stats.Find(job, id == 31 ? 32 : 31, 30) == null && stats.Find("WAR", id, 30) == null,
                    "cross-job lookup");
                double last = 0;
                for (int level = 30; level <= 50; level++)
                {
                    var r = stats.Find(job, id, level) ?? throw new InvalidDataException("required row missing");
                    Need(r.Job == job && r.Level == level && r.MainAttribute == main && r.Tank == tank &&
                        r.ReferenceK >= last && r.ReferenceHp > 0, job + " invalid curve");
                    var weapon = src.Items.Find(r.ReferenceWeaponId)!;
                    Need(weapon.LevelEquip <= level && src.Items.UsableBy(weapon, job) &&
                        r.WeaponDamage == (job == "AST" ? weapon.Mag : weapon.Phys), job + " weapon");
                    Need((int)series[0][level-1]! == r.ReferenceHp && (double)series[1][level-1]! == r.ReferenceK &&
                        (int)series[2][level-1]! == r.WeaponDamage && (int)series[3][level-1]! == r.ReferenceWeaponId,
                        "indexing error");
                    last = r.ReferenceK;
                }
                var first = stats.Find(job, id, 30)!;
                var end = stats.Find(job, id, 50)!;
                Need(first.ClassJobModifiers.Count == 8 && first.ClassJobModifiers[main] == (tank ? 105 : 115) &&
                    first.ClassJobModifiers["HP"] == (tank ? 140 : 105), job + " wrong class modifiers");
                Need(first.ReferenceHp == hp30 && first.ReferenceK == k30 && first.ReferenceWeaponId == w30 &&
                    end.ReferenceHp == hp50 && end.ReferenceK == k50, job + " endpoint drift");
                Console.WriteLine($"{job} L30 HP/K {hp30}/{k30}, L50 {hp50}/{k50}");
            }

            void InvalidSource(OptionalJobStats.Sources s, string label) => Reject(() => OptionalJobStats.Estimate(s), label);
            void BadClass(Action<JsonObject> edit, string label) =>
                InvalidSource(src with { ClassJobs = Edited(src.ClassJobs, edit) }, label);
            BadClass(t => Job(t, "DRK")["modifiers"]!.AsObject().Remove("HP"), "missing HP");
            BadClass(t => Job(t, "MCH")["role"] = "tank", "wrong role");
            BadClass(t => Job(t, "AST")["classJobCategory"] = 30, "mismatched class category");
            BadClass(t => Job(t, "MCH")["expArrayIndex"] = 21, "mismatched progression track");
            BadClass(t => Job(t, "DRK")["modifiers"]!["VIT"] = null, "null attribute");
            BadClass(t => Job(t, "MCH")["modifiers"]!["DEX"] = 0, "missing main modifier");
            BadClass(t => Job(t, "MCH")["unlockQuest"] = 67589, "wrong quest");
            BadClass(t => Job(t, "AST")["parentId"] = 31, "foreign track");
            BadClass(t => Job(t, "AST")["startingLevel"] = 1, "wrong starting level");
            BadClass(t => Job(t, "AST")["id"] = 32, "duplicate ID");
            BadClass(t => Job(t, "GLA")["modifiers"]!["VIT"] = 99, "baseline drift");
            InvalidSource(src with { LevelMods = Edited(src.LevelMods, t => t["levels"]![29]!.AsObject().Remove("main")) },
                "missing MAIN");
            InvalidSource(src with { LevelMods = Edited(src.LevelMods, t => t["levels"]![49]!["atkSlopeTank"] = 75) },
                "wrong slope");
            InvalidSource(src with { Health = Edited(src.Health, t => t["maxHp"]!["GLA"]![0] = 999) }, "bad HP calibration");
            InvalidSource(src with { Health = Edited(src.Health, t => t["originalDamagePerPotency"]!["k"]!["PLD"]![49] = 0) },
                "bad K calibration");
            InvalidSource(src with { Health = Edited(src.Health, t =>
                t["originalDamagePerPotency"]!["weaponDamage"]!["SCH"]![29] = 0) }, "bad weapon calibration");
            InvalidSource(src with { QuestRewards = Edited(src.QuestRewards, t =>
                t["questRewards"]!.AsArray().Single(r => (int)r!["questId"]! == 67548)!["fixed"]![1]!["itemKey"] =
                    "item.10400") }, "wrong reward weapon");
            void BadFile(Action<JsonObject> edit, string label)
            {
                var changed = data.DeepClone().AsObject();
                edit(changed);
                Reject(() => stats.CheckProposal(JsonSerializer.SerializeToUtf8Bytes(changed)), label);
            }
            BadFile(t => t["enabled"] = true, "activation");
            BadFile(t => t["minLevel"] = 29, "different bounds");
            BadFile(t => t["levelHealth"]!["maxHp"]!["DRK"]![28] = 999, "extrapolated HP");
            BadFile(t => t["levelHealth"]!["originalDamagePerPotency"]!["k"]!["MCH"]![29] = 1, "altered K");
            BadFile(t => t["referenceWeaponIds"]!["AST"]![29] = 10419, "mixed weapon");
            BadFile(t => t["levelHealth"]!["tanks"]!.AsArray().Add("MCH"), "mixed tank");
            BadFile(t => t["thmProgression"]!["classJobs"]!["31"]!.AsObject().Remove("expArrayIndex"), "missing class metadata");
            var duplicate = Encoding.UTF8.GetBytes("{\"enabled\":false," + Encoding.UTF8.GetString(bytes)[1..]);
            Reject(() => stats.CheckProposal(duplicate), "duplicate key");
            var copy = stats.Export();
            copy[0] = 0;
            Need(stats.Export().SequenceEqual(bytes), "mutable proposal");
            var checkedIn = Path.Combine(root, "work/codex/integration/optional-stats/estimates.json");
            if (File.Exists(checkedIn)) stats.CheckProposal(File.ReadAllBytes(checkedIn));
            File.WriteAllBytes(file, bytes);
            Console.WriteLine($"PASS {checks} checks, {refused} rejected inputs, 63 estimates in separate output.");
            return 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine(ex);
            return 1;
        }
    }
}
