using System.Collections.Frozen;
using System.Text.Json;

namespace Reimagined.Runs;

public sealed record DutyDifficultyObjective(int Quest, int Sequence);

/// <summary>Sheet metadata for inspection and matching. It confers no registration or clear rights.</summary>
public sealed record DutyDifficultyDefinition(
    DutyDifficultyKey Key, string Name, string Kind, string Difficulty, bool Candidate,
    int TotalPlayers, int Parties, int Tanks, int Healers, int Damage, int LevelRequired,
    int LevelSync, int ItemLevelRequired, int ItemLevelSync, int TimeLimitMin,
    string UnlockKind, int UnlockQuest, IReadOnlyList<DutyDifficultyObjective> Objectives)
{
    public string Stage { get; init; } = "arr";
    public string Source { get; init; } = Candidate ? "e27-2x-c" : "main";
    public int? BaseCfc { get; init; }
    public int? RelatedQuest { get; init; }

    // Shared by read-only inspection and both transitions of the field queue.
    public string? EquipmentRefusal(int? equipped) =>
        ItemLevelRequired <= 0 ? null : !equipped.HasValue ? "item-level-unknown" :
            equipped.Value < ItemLevelRequired ? "item-level" : null;

    public bool Matches(DutyDef d) => !Candidate &&
        Key == new DutyDifficultyKey(d.Cfc, d.Territory, d.InstanceContentRow) &&
        TotalPlayers == d.TotalPlayers && LevelRequired == d.LevelRequired && LevelSync == d.LevelSync &&
        UnlockQuest == d.UnlockQuest && TimeLimitMin == d.TimeLimitMin;
}

public sealed class DutyDifficultyCatalog
{
    // Audited keys from the 23 root definitions and the inert e27-2x-c manifest.
    // Pin the triple independently of display names and reject silently relabelled rows.
    private static readonly DutyDifficultyKey[] Main =
    [
        new(1,1039,1), new(2,1037,2), new(3,1038,3), new(4,1036,4),
        new(6,1040,6), new(8,1041,8), new(11,1042,11), new(15,1043,15),
        new(16,1044,86), new(27,1062,27), new(32,1063,32), new(56,1045,20001),
        new(57,1046,20002), new(58,1047,20003), new(59,292,20004), new(60,293,20005),
        new(61,294,20006), new(66,1067,20011), new(72,281,20017), new(77,374,20022),
        new(79,377,20024), new(84,426,20029), new(830,1048,20082)
    ];
    private static readonly DutyDifficultyKey[] Trials =
    [
        new(63,295,20008), new(64,296,20009), new(65,297,20010), new(67,364,20012),
        new(68,348,20013), new(73,359,20018), new(74,368,20019), new(75,369,20020),
        new(76,366,20021), new(78,375,20023), new(80,378,20025), new(81,142,20026),
        new(82,394,20027), new(85,396,20030)
    ];
    private static readonly DutyDifficultyKey[] Raids =
    [
        new(92,174,30001), new(93,241,30002), new(94,242,30003), new(95,243,30004),
        new(96,244,30005), new(97,245,30006), new(98,355,30007), new(99,356,30008),
        new(100,357,30009), new(101,358,30010), new(102,372,30011), new(103,380,30012),
        new(104,381,30013), new(105,382,30014), new(106,383,30015), new(107,193,30016),
        new(108,194,30017), new(109,195,30018), new(110,196,30019), new(111,151,30020)
    ];

    private static readonly FrozenDictionary<int,DutyDifficultyKey> Known =
        Main.Concat(Trials).Concat(Raids).ToFrozenDictionary(x => x.Cfc);
    private static readonly FrozenSet<int> Candidates =
        Trials.Concat(Raids).Select(x => x.Cfc).ToFrozenSet();
    public static bool IsCandidate(int cfc) => Candidates.Contains(cfc) || DutyDifficultyReferences.IsReadOnly(cfc);

    private static int Size(int cfc) => cfc switch
    {
        92 or 102 or 111 => 24,
        59 or 60 or 61 or 66 or 72 or 77 or 79 or 84 => 8,
        _ => IsCandidate(cfc) ? 8 : 4
    };

    // Other expansions retain their own catalogue and binding policy.
    internal static bool CanRegister(DutyDifficultyKey key, int size) =>
        key.Cfc > 0 && key.Territory > 0 && !IsCandidate(key.Cfc) &&
        (!Known.TryGetValue(key.Cfc, out var known) || known == key && size == Size(key.Cfc));

    public static string? RegisteredDifficulty(int cfc) =>
        Known.ContainsKey(cfc) && !IsCandidate(cfc) ? Difficulty(cfc) : null;

    private static string Difficulty(int cfc) => cfc switch
    {
        59 or 60 or 61 or 72 or 77 or 79 or 85 => "hard_named",
        63 or 64 or 65 or 67 or 68 or 73 or 78 or 80 => "extreme",
        >= 103 and <= 106 => "savage",
        >= 93 and <= 101 or >= 107 and <= 110 => "legacy_coil",
        _ => "standard"
    };

    public IReadOnlyDictionary<int,DutyDifficultyDefinition> Duties { get; }
    private DutyDifficultyCatalog(IEnumerable<DutyDifficultyDefinition> rows) =>
        Duties = rows.ToFrozenDictionary(d => d.Key.Cfc);

    private static int I(JsonElement row, string field) => row.GetProperty(field).GetInt32();
    private static string S(JsonElement row, string field) => row.GetProperty(field).GetString()
        ?? throw new InvalidDataException($"Missing duty field {field}");
    private static void Require(bool value, string what)
    {
        if (!value) throw new InvalidDataException($"Duty difficulty mismatch: {what}");
    }

    // Main admission never depends on the optional preview, expansion tables or
    // candidate files. Reject a missing/mismatched row for the affected duty.
    public static DutyDifficultyCatalog Admission(string dir, DutyCatalog live)
    {
        using var syncDoc = JsonDocument.Parse(File.ReadAllBytes(
            Path.Combine(dir, "..", "e27-level-cap", "duty-sync.json")));
        var sync = syncDoc.RootElement;
        Require(S(sync, "schema") == "e27-level-cap-duty-sync/1", "sync schema");
        var levels = sync.GetProperty("duties").EnumerateArray().ToLookup(r => I(r, "cfc"));
        var rows = new List<DutyDifficultyDefinition>();
        foreach (var key in Main)
        {
            if (!live.Duties.TryGetValue(key.Cfc, out var duty)) continue;
            if (levels[key.Cfc].Count() != 1) continue;
            try
            {
                using var source = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir, $"cfc-{key.Cfc}.json")));
                var d = Definition(key, source.RootElement, levels[key.Cfc].Single());
                if (d.Matches(duty)) rows.Add(d);
            }
            catch (Exception e) when (e is JsonException or IOException or InvalidDataException or
                UnauthorizedAccessException or InvalidOperationException or KeyNotFoundException or
                FormatException or ArgumentException or OverflowException)
            {
                // Absent rows are explicitly ineligible; other verified duties are unaffected.
            }
        }
        return new DutyDifficultyCatalog(rows);
    }

    public static DutyDifficultyCatalog Load(string dir)
    {
        var candidateDir = Path.Combine(dir, "e27-2x-c");
        static JsonDocument Read(string root, string file) =>
            JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root, file)));
        static void ValidateInert(JsonElement root)
        {
            Require(I(root, "schemaVersion") == 1 && S(root, "lane") == "e27/duty2x-c" &&
                !root.GetProperty("registered").GetBoolean() && !root.GetProperty("enabled").GetBoolean(),
                "e27-2x-c registration");
        }
        using var syncDoc = Read(Path.Combine(dir, "..", "e27-level-cap"), "duty-sync.json");
        var sync = syncDoc.RootElement;
        Require(S(sync, "schema") == "e27-level-cap-duty-sync/1", "sync schema");
        var levels = sync.GetProperty("duties").EnumerateArray().ToDictionary(r => I(r, "cfc"));
        Require(Known.Keys.All(levels.ContainsKey), "missing sync rows");
        using var registerDoc = Read(candidateDir, "register.json");
        var index = registerDoc.RootElement;
        ValidateInert(index);
        static bool Manifest(JsonElement ids, DutyDifficultyKey[] expected) =>
            ids.EnumerateArray().Select(x => x.GetInt32()).Order().SequenceEqual(expected.Select(k => k.Cfc));
        Require(Manifest(index.GetProperty("trialCfc"), Trials) && Manifest(index.GetProperty("raidCfc"), Raids) &&
            Manifest(index.GetProperty("excludedAlreadyDefined").GetProperty("existingCfcFiles"), Main) &&
            index.GetProperty("files").EnumerateArray().Select(x => x.GetString()).Order(StringComparer.Ordinal)
                .SequenceEqual(Trials.Select(x => $"cfc-{x.Cfc}.json").Append("raid-entries.json").Order(StringComparer.Ordinal)),
            "manifest coverage");

        // No file names from the request or manifest are used to open a path.
        var definitions = new List<DutyDifficultyDefinition>();
        foreach (var key in Main.Concat(Trials))
        {
            bool trial = IsCandidate(key.Cfc);
            using var doc = Read(trial ? candidateDir : dir, $"cfc-{key.Cfc}.json");
            if (trial) ValidateInert(doc.RootElement);
            definitions.Add(Definition(key, doc.RootElement, levels[key.Cfc]));
        }
        using var raidDoc = Read(candidateDir, "raid-entries.json");
        ValidateInert(raidDoc.RootElement);
        var entries = raidDoc.RootElement.GetProperty("entries").EnumerateArray().ToDictionary(e => I(e.GetProperty("duty"), "cfc"));
        Require(entries.Count == Raids.Length && Raids.All(k => entries.ContainsKey(k.Cfc)), "raid coverage");
        foreach (var k in Raids) definitions.Add(Definition(k, entries[k.Cfc], levels[k.Cfc]));
        DutyDifficultyReferences.Extend(dir, levels, definitions);
        return new DutyDifficultyCatalog(definitions);
    }

    private static DutyDifficultyDefinition Definition(DutyDifficultyKey key, JsonElement row, JsonElement sync)
    {
        var d = row.GetProperty("duty");
        var cfc = key.Cfc;
        bool candidate = IsCandidate(cfc);
        string name = S(d, "tcName"), kind = S(d, "dutyClass"), difficulty = Difficulty(cfc);
        int size = Size(cfc), parties = size == 24 ? 3 : 1, each = size / parties;
        int type = key.InstanceContentRow switch { >= 30000 => 5, >= 20000 => 4, _ => 2 };
        int level = I(d, "levelRequired"), cap = I(d, "levelSync"), minutes = I(d, "timeLimitMin");
        int itemLevel = I(sync, "itemLevelRequired"), itemCap = I(sync, "itemLevelSync");
        Require(key == new DutyDifficultyKey(I(d, "cfc"), I(d, "territoryType"), I(d, "instanceContentRow")) &&
            kind == (type == 5 ? "raid" : type == 4 ? "trial" : "dungeon") && !string.IsNullOrWhiteSpace(name) &&
            S(sync, "name") == name && S(sync, "stage") == "arr" && I(sync, "contentType") == type &&
            I(sync, "levelRequired") == level && I(sync, "levelSync") == cap && level > 0 && cap >= level &&
            minutes > 0 && itemLevel >= 0 && (itemCap == 0 || itemCap >= itemLevel), $"CFC {cfc} identity or sync");
        var roles = d.GetProperty("rolesPerPartySheet");
        int tanks = I(roles, candidate ? "col8" : "tank"), healers = I(roles, candidate ? "col9" : "healer");
        int melee = I(roles, candidate ? "col10" : "melee"), ranged = I(roles, candidate ? "col11" : "ranged");
        Require(I(d, "totalPlayers") == size && I(d, "parties") == parties &&
            I(d, "contentMemberTypeId") == (size == 24 ? 4 : size == 8 ? 3 : 2) &&
            (tanks, healers, melee, ranged) == (size == 24 ? (1,2,3,2) : size == 8 ? (2,2,2,2) : (1,1,1,1)),
            $"CFC {cfc} party");
        string unlock = "msq";
        int quest;
        var objectives = new List<DutyDifficultyObjective>();
        if (candidate)
        {
            var clear = row.GetProperty("clear");
            Require(S(d, "difficulty") == difficulty && I(d, "membersPerParty") == each &&
                I(d, "itemLevelRequired") == itemLevel && I(d, "itemLevelSync") == itemCap &&
                S(clear, "trigger") == "OPEN" && clear.GetProperty("finalDeathBinding").ValueKind == JsonValueKind.Null,
                $"CFC {cfc} candidate");
            var entry = row.GetProperty("entry");
            var links = entry.GetProperty("questLinks").EnumerateArray().ToArray();
            var reward = entry.GetProperty("unlockByQuestReward");
            Require(reward.GetArrayLength() <= 1, $"CFC {cfc} ambiguous unlock reward");
            quest = reward.GetArrayLength() == 0 ? 0 : I(reward[0], "quest");
            unlock = S(entry, "entryUnlock").Split(' ')[0];
            foreach (var todo in clear.GetProperty("questAdvance").EnumerateArray())
            {
                var objective = new DutyDifficultyObjective(I(todo,"quest"), I(todo,"completesSeq"));
                Require(objective is { Quest: > 0, Sequence: > 0 and < 255 } && !objectives.Contains(objective) &&
                    links.Where(q => I(q,"quest") == objective.Quest)
                        .SelectMany(q => q.GetProperty("contentResultTodosInDutyTerritory").EnumerateArray())
                        .Count(t => I(t,"resultListener") == 5010000 && I(t,"completesSeq") == objective.Sequence) == 1,
                    $"CFC {cfc} objective");
                objectives.Add(objective);
            }
            Require(unlock switch
            {
                "quest-reward" => quest > 0 && links.Any(q => I(q, "quest") == quest && S(q, "instruction") == "rewards.instanceContentUnlock"),
                "quest-objective" => quest == 0 && objectives.Count > 0,
                "quest-listed" or "OPEN" => quest == 0 && objectives.Count == 0,
                _ => false
            }, $"CFC {cfc} unlock");
        }
        else
        {
            quest = I(d.GetProperty("unlock").GetProperty("msqQuest"), "id");
            Require(I(row, "schemaVersion") == 1 && quest > 0, $"CFC {cfc} quest");
        }
        return new(key, name, kind, difficulty, candidate, size, parties, tanks, healers, melee + ranged,
            level, cap, itemLevel, itemCap, minutes, unlock, quest, objectives.AsReadOnly());
    }
}

/// <summary>The duty finder, territory, and instance-content keys have independent namespaces.
/// They are not interchangeable even when the current sheet gives two of them the same value.</summary>
public readonly record struct DutyDifficultyKey(int Cfc, int Territory, int InstanceContentRow);

/// <summary>Capture the exact registration including its original role assignment. This object
/// only authenticates a session, never an encounter outcome or a quest/reward grant.</summary>
public sealed class DutyDifficultyRegistration
{
    private readonly DutySession source;
    private readonly DutySlot[] roster;
    public DutyDifficultyKey Key { get; }
    public int Instance => source.Instance;

    private DutyDifficultyRegistration(DutySession session, DutyDifficultyKey key)
    {
        source = session;
        Key = key;
        roster = session.Party.OrderBy(p => p.Slot).ToArray();
    }

    public static DutyDifficultyRegistration? Capture(DutySession session)
    {
        var d = session.Duty;
        var key = new DutyDifficultyKey(d.Cfc, d.Territory, d.InstanceContentRow);
        if (session.Phase != DutyPhase.Registered || session.Instance <= 0 ||
            !session.HasFullParty() || !DutyDifficultyCatalog.CanRegister(key, d.TotalPlayers)) return null;
        return new DutyDifficultyRegistration(session, key);
    }

    public bool Matches(DutySession active, DutyDifficultyKey key, int instance) =>
        ReferenceEquals(source, active) && Key == key && Instance == instance &&
        active.Phase is DutyPhase.Registered or DutyPhase.Entered or DutyPhase.Cleared &&
        active.HasFullParty() && roster.SequenceEqual(active.Party.OrderBy(p => p.Slot));
}

public sealed record DutyDifficultyPlayer(QuestSnapshot Quests, string Role, int? ItemLevel);

public sealed partial class RunService
{
    // No operation receipt, seed inventory, or journal creation on an eligibility query.
    public DutyDifficultyPlayer ReadDutyDifficulty(string ownerId, string characterId) => store.Read(state =>
    {
        var career = Own(state, ownerId, characterId);
        string job = career.SelectedJobId;
        var snapshot = career.ClientQuests is null
            ? new QuestSnapshot([], [], [], Level(career, job), job, QuestCatalog.ClassJobIds.GetValueOrDefault(job, 0))
            : Snap(career);
        int? itemLevel = items is not null && career.ClientInventory is { } inventory
            ? ItemRules().ItemLevel(inventory) : null;
        return new DutyDifficultyPlayer(snapshot, catalog.Job(job).PartyRole, itemLevel);
    });
}
