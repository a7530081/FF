using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

internal static class Checks
{
    private const string Owner = "flight-synthetic", Character = "flight-test";
    private const string Sheet = "data/original-client/travel/flight.json";
    private const string Manifest = "work/codex/integration/flight-progress/main.json";
    private static int checks;
    private static void Check(bool condition, string name)
    {
        if (!condition) throw new InvalidDataException(name);
        checks++;
    }

    private static readonly SkillCatalog Skills = new()
    {
        Jobs = [new() { Id = "THM", AllowedSkillIds = ["sample"] }],
        Abilities = [new() { Id = "sample" }]
    };

    private static void Synthetic(string output, SaveMode mode, string name, Action<Career> seed,
        Action<RunService> test)
    {
        var career = new Career
        {
            OwnerId = Owner, CharacterId = Character, StartingJobId = "THM", SelectedJobId = "THM",
            Progress = { ["THM"] = new() { Level = 60 } }, UnlockedJobs = ["THM"]
        };
        seed(career);
        var state = new SaveState { Revision = 7, Careers = { [Character] = career } };
        var payload = JsonSerializer.Serialize(state, Json.Options);
        var envelope = new SaveEnvelope(1, Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(payload))), payload);
        var bytes = JsonSerializer.SerializeToUtf8Bytes(envelope, Json.Options);
        var path = Path.Combine(output, $"{mode}-{name}.json");
        using (var file = new FileStream(path, FileMode.CreateNew)) file.Write(bytes);
        using (var service = new RunService(Skills, path, saveMode: mode)) test(service);
        Check(File.ReadAllBytes(path).SequenceEqual(bytes), "byte-identical synthetic save " + name);
    }

    private static FlightProgressView Read(RunService r, int t)
        => r.ReadFlightProgress(Owner, Character, t) ?? throw new InvalidDataException("missing " + t);

    private static void Reject(string code, Action attempt)
    {
        try { attempt(); }
        catch (RuleException error) when (error.Code == code) { checks++; return; }
        throw new InvalidDataException("expected " + code);
    }

    private static void Progress(string root, string output, SaveMode mode)
    {
        using var sheet = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root, Sheet)));
        var groups = sheet.RootElement.GetProperty("compFlgSets").EnumerateArray()
            .Where(s => s.GetProperty("exVersion").GetInt32() > 0).Select(s => new
            {
                Territory = s.GetProperty("territory").GetInt32(), Set = s.GetProperty("compFlgSetRow").GetInt32(),
                Currents = s.GetProperty("currents").EnumerateArray().Select(c => new
                {
                    Id = c.GetProperty("aetherCurrentRow").GetInt32(),
                    Quest = c.GetProperty("quest").GetInt32()
                }).ToArray()
            }).ToArray();
        var quests = groups.SelectMany(g => g.Currents).Where(c => c.Quest > 0).Select(c => c.Quest).ToArray();
        var fields = groups.SelectMany(g => g.Currents).Where(c => c.Quest == 0).Select(c => c.Id).ToArray();
        Check(groups.Length == 30 && quests.Length == 150 && fields.Length == 152, "coverage");
        Synthetic(output, mode, "empty", _ => { }, service =>
        {
            Check(service.ReadFlightProgress(Owner, Character, 397) == null, "no catalog");
            Check(service.AttachFlightProgress(root), "attach");
            foreach (var id in new[] { 0, -1, 156, 134, 9999 })
                Check(service.ReadFlightProgress(Owner, Character, id) == null, "no expansion");
            Reject("character-owner-mismatch", () => service.ReadFlightProgress("other", Character, 397));
            Reject("unknown-character", () => service.ReadFlightProgress(Owner, "absent", 397));
            var main = new HashSet<int>();
            foreach (var g in groups)
            {
                var v = Read(service, g.Territory);
                Check(v.Territory == g.Territory && v.SetRow == g.Set && !v.EvidenceComplete, "territory");
                Check(v.RequiredQuests == 5 && v.RequiredQuestIds.SequenceEqual(
                    g.Currents.Where(c => c.Quest > 0).Select(c => c.Quest).Order()), "zone quests");
                Check(v.VerifiedQuests == 0 && v.VerifiedMainQuests == 0 && v.MissingQuests.SequenceEqual(v.RequiredQuestIds)
                    && v.Gaps.Contains("quest-incomplete"), "no implicit quest completion");
                Check(v.RequiredFieldIds.SequenceEqual(g.Currents.Where(c => c.Quest == 0).Select(c => c.Id).Order())
                    && v.RequiredField == v.RequiredFieldIds.Length, "required fields");
                Check(g.Territory == 402 ? v.VerifiedField == 0 && v.RequiredField == 0 :
                    v.VerifiedField == null && v.Gaps.Contains("field-unverified"), "unknown is not zero");
                Check(v.MainQuests.Length == (g.Territory == 402 ? 5 : 1)
                    && v.MainQuests.All(q => v.RequiredQuestIds.Contains(q) && main.Add(q)), "main subset");
            }
            Check(main.Count == 34 && Read(service, 1188).MainQuests.SequenceEqual([70424])
                && Read(service, 1187).MainQuests.SequenceEqual([70431]), "main identities");
            var first = Read(service, 397);
            first.MainQuests[0] = first.RequiredQuestIds[0] = first.RequiredFieldIds[0] = -1;
            var fresh = Read(service, 397);
            Check(fresh.MainQuests[0] == 67144 && fresh.RequiredQuestIds[0] == 67144
                && fresh.RequiredFieldIds[0] == 2818053, "caller cannot mutate catalogue");
        });
        Synthetic(output, mode, "mixed", c =>
        {
            c.ClientQuests = new() { Completed = [67144, 67280, 67295, 70424], Attuned = new(fields) };
            c.RewardedQuestIds = [67144, 67295, 67296, 70424];
            c.ClientTravel = new() { FlightZones = [397, 1188] };
            c.AttunedAetherCurrentIds = [2818048, 2818053, -1, 1234];
        }, service =>
        {
            Check(service.AttachFlightProgress(root), "attach mixed");
            var v = Read(service, 397);
            Check(v.VerifiedQuestIds.SequenceEqual([67144, 67295]) && v.VerifiedMainQuests == 1
                && v.MissingQuests.SequenceEqual([67280, 67296, 67647]) && v.VerifiedQuests == 2, "intersection");
            Check(v.VerifiedField == 1 && v.VerifiedFieldIds.SequenceEqual([2818053]) && !v.EvidenceComplete
                && v.Gaps.SequenceEqual(["quest-incomplete", "reward-unverified", "field-incomplete"]), "gaps");
            var dt = Read(service, 1188);
            Check(dt.RequiredField == 10 && dt.VerifiedField == null && dt.VerifiedQuests == 1
                && dt.VerifiedMainQuests == 1 && !dt.EvidenceComplete, "no cross-credit");
        });
        Synthetic(output, mode, "paid", c =>
        {
            c.ClientQuests = new() { Completed = new(quests), Attuned = new(fields) };
            c.RewardedQuestIds = new(quests);
            c.ClientTravel = new() { FlightZones = new(groups.Select(g => g.Territory)), Flying = true };
        }, service =>
        {
            Check(service.AttachFlightProgress(root), "attach paid");
            foreach (var g in groups)
            {
                var v = Read(service, g.Territory);
                Check(v.MissingQuests.Length == 0 && v.VerifiedQuests == 5 &&
                    v.VerifiedMainQuests == v.MainQuests.Length, "paid all");
                Check(g.Territory == 402 ? v.EvidenceComplete && v.Gaps.Length == 0 &&
                    v.MainQuests.SequenceEqual([67200, 67201, 67202, 67203, 67204]) :
                    !v.EvidenceComplete && v.VerifiedField == null && v.Gaps.SequenceEqual(["field-unverified"]),
                    "zone grants and aetherytes are not field evidence");
            }
        });
        Synthetic(output, mode, "recorded", c =>
        {
            c.ClientQuests = new() { Completed = new(quests) };
            c.RewardedQuestIds = new(quests);
            c.AttunedAetherCurrentIds = new(groups.Single(g => g.Territory == 397).Currents
                .Where(c => c.Quest == 0).Select(c => c.Id));
        }, service =>
        {
            Check(service.AttachFlightProgress(root), "attach recorded");
            var v = Read(service, 397);
            Check(v.EvidenceComplete && v.VerifiedField == 4 && v.Gaps.Length == 0, "exact field evidence");
            Check(!Read(service, 398).EvidenceComplete, "no spill to next zone");
        });
    }

    private static void Faults(string root, string output)
    {
        Synthetic(output, SaveMode.WriteThrough, "faults", _ => { }, service =>
        {
            var staged = Path.Combine(output, "fixture");
            var target = Path.Combine(staged, Sheet);
            var index = Path.Combine(staged, Manifest);
            Directory.CreateDirectory(Path.GetDirectoryName(index)!);
            Directory.CreateDirectory(Path.GetDirectoryName(target)!);
            var src = File.ReadAllText(Path.Combine(root, Sheet));
            var ids = File.ReadAllText(Path.Combine(root, Manifest));
            void Fail(string name)
            {
                Check(service.AttachFlightProgress(root), "preload");
                var errors = new List<string>();
                Check(!service.AttachFlightProgress(staged, errors.Add) && errors.Count == 1 &&
                    !errors[0].Contains(staged) && service.ReadFlightProgress(Owner, Character, 397) == null, name);
            }
            Fail("missing files");
            File.WriteAllText(target, src);
            Fail("missing index");
            File.WriteAllText(index, ids.ReplaceLineEndings("\r\n"));
            File.WriteAllText(target, src.ReplaceLineEndings("\r\n"));
            Check(service.AttachFlightProgress(staged) && Read(service, 397).VerifiedQuests == 0, "CRLF");
            var manifest = JsonNode.Parse(ids)!;
            var routes = manifest["routes"]!.AsArray();
            routes[1] = routes[0]!.DeepClone();
            File.WriteAllText(index, manifest.ToJsonString());
            Fail("duplicate route");
            File.WriteAllText(index, ids.Replace("70424", "70425"));
            Fail("valid-looking substitution");
            File.WriteAllText(index, ids);
            foreach (var bad in new[] { "", "{", "{}", src.Replace("2818053", "2818055"),
                src.Replace("2818053", "true"), new string(' ', 131073) })
            {
                File.WriteAllText(target, bad);
                Fail("invalid flight sheet");
            }
            File.WriteAllBytes(target, [0xff, 0xff, 0xff]);
            Fail("invalid UTF-8");
        });
    }

    public static int Main(string[] args)
    {
        try
        {
            var root = Path.GetFullPath(args[0]);
            var output = Path.GetFullPath(args[1]);
            if (Path.GetDirectoryName(output) != Path.Combine(root, "work", "e27", "suite", "results")
                || !Path.GetFileName(output).StartsWith("flight-", StringComparison.Ordinal))
                throw new InvalidOperationException("unexpected test location");
            foreach (var mode in new[] { SaveMode.WriteThrough, SaveMode.Deferred }) Progress(root, output, mode);
            Faults(root, output);
            Console.WriteLine($"PASS {checks} assertions, two save modes, 9 byte-identical synthetic saves.");
            return 0;
        }
        catch (Exception e)
        {
            Console.Error.WriteLine($"{e.GetType().Name}: {e.Message}");
            return 1;
        }
    }
}
