using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>Inspect the actual registered table and the reviewed candidate data independently.
/// No registration, kill, director, inventory or grant operations are accepted here.</summary>
public sealed class DutyDifficultyHost
{
    private readonly DutyDifficultyCatalog catalog;
    private readonly DutyCatalog loaded;
    private readonly Func<DutyDifficultyPlayer?> observe;
    private readonly Func<bool> inOpening;
    private readonly Func<bool> active;
    private Func<DutyDef, bool?>? FieldStatus { get; init; }

    private DutyDifficultyHost(DutyDifficultyCatalog catalog, DutyCatalog loaded, Func<DutyDifficultyPlayer?> observe,
        Func<bool> inOpening, Func<bool> active)
    {
        this.catalog = catalog;
        this.loaded = loaded;
        this.observe = observe;
        this.inOpening = inOpening;
        this.active = active;
    }

    public static DutyDifficultyHost? Attach(string dutyDir, DutyHost host, RunService runs,
        string owner, Func<string> characterId, Action<string> say)
    {
        DutyDifficultyPlayer? Read()
        {
            var id = characterId();
            return string.IsNullOrWhiteSpace(id) ? null : runs.ReadDutyDifficulty(owner, id);
        }
        host.EquipmentRefusal = _ => "duty-eligibility-unavailable";
        host.EquipmentSyncLimit = null;
        try
        {
            var allowed = DutyDifficultyCatalog.Admission(dutyDir, host.Catalog).Duties;
            host.EquipmentRefusal = duty =>
            {
                if (!allowed.TryGetValue(duty.Cfc, out var definition) || !definition.Matches(duty))
                    return "duty-eligibility-unavailable";
                if (definition.ItemLevelRequired == 0) return null;
                return definition.EquipmentRefusal(Read()?.ItemLevel);
            };
            // The rules host only validates the tier. Creating and applying its stat
            // ceilings belongs to the combat world and must not affect admission.
            if (Environment.GetEnvironmentVariable("OF_DUTY_ITEM_SYNC") == "1")
                host.EquipmentSyncLimit = duty =>
                    allowed.TryGetValue(duty.Cfc, out var d) && d.Matches(duty) ? d.ItemLevelSync : 0;
            if (allowed.Count != host.Catalog.Duties.Count)
                say($"Duty admission: {allowed.Count}/{host.Catalog.Duties.Count} definitions validated");
        }
        catch (Exception e) when (CatalogError(e))
        {
            say($"Duty admission unavailable: {e.GetType().Name}");
        }
        if (Environment.GetEnvironmentVariable("OF_DUTY_DIFFICULTY") != "1") return null;
        try
        {
            var catalog = DutyDifficultyCatalog.Load(dutyDir);
            return new(catalog, host.Catalog, Read, () => host.InOpening?.Invoke() == true, () => host.Active != null)
            {
                // Field availability is established only after the map loader returns.
                FieldStatus = duty => host.FieldAvailable?.Invoke(duty)
            };
        }
        catch (Exception e) when (CatalogError(e))
        {
            // A broken optional catalogue cannot disable the existing duty host.
            say($"Duty difficulty query disabled: {e.GetType().Name}");
            return null;
        }
    }

    private static bool CatalogError(Exception e) => e is IOException or InvalidDataException or JsonException or
        InvalidOperationException or KeyNotFoundException or ArgumentException or FormatException or UnauthorizedAccessException or OverflowException;

    private string Binding(DutyDifficultyDefinition d)
    {
        if (d.Source == "catalogue") return "reference-only";
        if (d.Candidate) return "candidate-open";
        if (!loaded.Duties.TryGetValue(d.Key.Cfc, out var live)) return "not-loaded";
        if (!d.Matches(live)) return "identity-mismatch";
        if (FieldStatus is not null)
        {
            var status = FieldStatus(live);
            if (status is null) return "rules-only";
            if (status == false) return DutyHost.FieldRefusal;
        }
        if (live.Bosses.Count == 0) return "director-required";
        return live.Bosses.All(b => b.RequiredSpawn != null) ? "field-placement" : "legacy-names";
    }

    private object Describe(DutyDifficultyDefinition d) => new
    {
        cfc = d.Key.Cfc, territory = d.Key.Territory, instanceContentRow = d.Key.InstanceContentRow,
        name = d.Name, kind = d.Kind, difficulty = d.Difficulty, candidate = d.Candidate,
        stage = d.Stage, source = d.Source, baseCfc = d.BaseCfc, relatedQuest = d.RelatedQuest,
        totalPlayers = d.TotalPlayers, parties = d.Parties,
        rolesPerParty = new { tank = d.Tanks, healer = d.Healers, damage = d.Damage },
        levelRequired = d.LevelRequired, levelSync = d.LevelSync,
        itemLevelRequired = d.ItemLevelRequired, itemLevelSync = d.ItemLevelSync, timeLimitMin = d.TimeLimitMin,
        unlockKind = d.UnlockKind, unlockQuest = d.UnlockQuest,
        objectives = d.Objectives.Select(o => new { quest = o.Quest, sequence = o.Sequence }).ToArray(),
        loaded = loaded.Duties.ContainsKey(d.Key.Cfc), binding = Binding(d)
    };

    // Report evidence separately from eligibility. A linked objective never proves
    // an unlock, and a prepared role plan never proves a party actually entered.
    private object Inspect(DutyDifficultyDefinition d, DutyDifficultyPlayer player)
    {
        var q = player.Quests;
        var blockers = new List<string>();
        if (inOpening()) blockers.Add(DutyHost.OpeningRefusal);
        if (active()) blockers.Add("duty-in-progress");
        if (q.Level < d.LevelRequired) blockers.Add("level");
        if (d.EquipmentRefusal(player.ItemLevel) is { } equipment) blockers.Add(equipment);
        bool? unlocked = d.UnlockKind switch
        {
            "msq" => DutyHost.UnlockQuests(q).Contains(d.UnlockQuest) && (d.Key.Cfc != 830 || DutyHost.UltimaUnlocked(q)),
            "quest-reward" => q.Completed.Contains(d.UnlockQuest),
            _ => null
        };
        if (unlocked != true) blockers.Add(unlocked.HasValue ? "quest-locked" : "unlock-open");
        var linked = d.Objectives.Where(o => q.Active.Any(a => a.Quest == o.Quest && a.Seq == o.Sequence))
            .Select(o => o.Quest).ToArray();
        var slots = DutyParty.Plan(d.TotalPlayers, player.Role);
        if (slots is null || !DutyParty.HasFullParty(slots, d.TotalPlayers)) blockers.Add("party-size-unsupported");
        if (player.Role is not ("tank" or "healer" or "damage")) blockers.Add("unsupported-role");
        string binding = Binding(d);
        if (binding != "field-placement") blockers.Add(binding);
        return new
        {
            duty = Describe(d), unlocked, linkedObjectives = linked,
            player = new { level = q.Level, itemLevel = player.ItemLevel, role = player.Role },
            proposedSlots = slots?.Select(s => new { party = s.Party, slot = s.Slot, role = s.Role, player = s.Player }).ToArray(),
            readyForFieldCheck = blockers.Count == 0, blockers
        };
    }

    public static object Handle(DutyDifficultyHost? host, JsonObject message)
    {
        const string type = "duty-difficulty-result";
        long ctx = 0;
        string op = "";
        object Refuse(string reason) => new { type, ctx, op, accepted = false, reason };
        try
        {
            ctx = (long?)message["ctx"] ?? 0;
            op = (string?)message["op"] ?? "";
            if (host is null) return Refuse("duty-difficulty-disabled");
            if ((string?)message["type"] != "duty-difficulty" || op is not ("list" or "check"))
                return Refuse("unknown-op");
            if (message.Any(k => k.Key is not ("type" or "ctx" or "op" or "difficulty" or "kind" or "stage" or "cfc" or "offset" or "limit")))
                return Refuse("unsupported-field");
            if (message.Any(k => k.Value is null)) return Refuse("invalid-request");
            var difficulty = (string?)message["difficulty"];
            var kind = (string?)message["kind"];
            var stage = (string?)message["stage"];
            bool Matches(DutyDifficultyDefinition d) =>
                (difficulty is null || difficulty == d.Difficulty) && (kind is null || kind == d.Kind) &&
                (stage is null || stage == d.Stage);
            if (op == "list")
            {
                if (message.ContainsKey("cfc")) return Refuse("unexpected-cfc");
                int offset = (int?)message["offset"] ?? 0, limit = (int?)message["limit"] ?? 32;
                if (offset < 0 || limit is < 1 or > 64) return Refuse("invalid-page");
                var matching = host.catalog.Duties.Values.Where(Matches).OrderBy(d => d.Key.Cfc).ToArray();
                if (matching.Length == 0) return Refuse("unknown-filter");
                if (offset >= matching.Length) return Refuse("invalid-page");
                var duties = matching.Skip(offset).Take(limit).Select(host.Describe).ToArray();
                int? next = offset + duties.Length < matching.Length ? offset + duties.Length : null;
                return new { type, ctx, op, accepted = true, total = matching.Length, offset, next, duties };
            }
            if (message.ContainsKey("limit") || message.ContainsKey("offset")) return Refuse("unexpected-page");
            if ((int?)message["cfc"] == 761) return Refuse("public-content-unsupported");
            if (!host.catalog.Duties.TryGetValue((int?)message["cfc"] ?? 0, out var entry))
                return Refuse("unknown-duty");
            if (!Matches(entry)) return Refuse("difficulty-mismatch");
            if (host.observe() is not { } player) return Refuse("character-unavailable");
            return new { type, ctx, op, accepted = true, result = host.Inspect(entry, player) };
        }
        catch (Exception e) when (e is RuleException or IOException or InvalidDataException or JsonException or UnauthorizedAccessException)
        {
            return Refuse("character-unavailable");
        }
        catch (Exception e) when (e is InvalidOperationException or FormatException or OverflowException or InvalidCastException)
        {
            return Refuse("invalid-request");
        }
    }

    public static void SelfTest(string project, Action<bool, string> check)
    {
        try { CheckCatalog(project, check); }
        catch (Exception e) when (CatalogError(e))
        {
            check(false, $"duty-difficulty: invalid or missing local data ({e.GetType().Name})");
        }
    }

    private static void CheckCatalog(string project, Action<bool, string> check)
    {
        string dir = Path.Combine(project, "data", "original-client", "duties");
        var catalog = DutyDifficultyCatalog.Load(dir);
        var table = catalog.Duties;
        var live = DutyCatalog.Load(dir);
        var admission = DutyDifficultyCatalog.Admission(dir, live).Duties;
        check(admission.Count == live.Duties.Count && live.Duties.Values.All(d => admission[d.Cfc].Matches(d) &&
            admission[d.Cfc].ItemLevelRequired == table[d.Cfc].ItemLevelRequired),
            "duty-difficulty: core admission and inspection agree without optional references");
        check(new[] { 15, 16, 830 }.All(id => table[id].ItemLevelRequired == 42 &&
            table[id].EquipmentRefusal(null) == "item-level-unknown" &&
            table[id].EquipmentRefusal(41) == "item-level" && table[id].EquipmentRefusal(42) == null) &&
            new[] { 1, 2, 3, 4, 56 }.All(id => admission[id].EquipmentRefusal(null) == null),
            "duty-difficulty: unknown or below 42 blocked; zero minimum unchanged");
        int reads = 0;
        var q = new QuestSnapshot([new(0, 66731, 2, 0, 0, [], new())], [], [], 50, "THM", 7);
        var player = new DutyDifficultyPlayer(q, "damage", 64);
        var probe = new DutyDifficultyHost(catalog, live, () => { reads++; return player; }, () => false, () => false);
        JsonNode Request(string s) => JsonSerializer.SerializeToNode(Handle(probe, JsonNode.Parse(s)!.AsObject()))!;
        JsonNode Inspect(int cfc) => JsonSerializer.SerializeToNode(probe.Inspect(table[cfc], player))!;
        static bool Blocked(JsonNode n, string why) => n["blockers"]!.AsArray().Any(x => (string?)x == why);
        check(table.Count == 252 && table.Values.Count(d => !d.Candidate) == 23 &&
            table.Values.Count(d => d.Source == "e27-2x-c") == 34 &&
            live.Duties.Values.All(d => table[d.Cfc].Matches(d)) &&
            table.Values.Where(d => d.Candidate).All(d => !live.Duties.ContainsKey(d.Key.Cfc)),
            "duty-difficulty: 23 core, 47 inert definitions, 182 catalogue references, separate registration");
        check(Request("""{"type":"duty-difficulty","op":"list","stage":"arr","difficulty":"extreme"}""")["duties"]!.AsArray().Count == 8 &&
            Request("""{"type":"duty-difficulty","op":"list","stage":"arr","difficulty":"savage"}""")["duties"]!.AsArray().Count == 4 &&
            reads == 0, "duty-difficulty: list extreme/savage without reading a character");
        check((string?)Request("""{"type":"duty-difficulty","op":"check","cfc":58,"difficulty":"extreme"}""")["reason"] == "difficulty-mismatch" &&
            (string?)Request("""{"type":"duty-difficulty","op":"check","cfc":65,"itemLevel":999}""")["reason"] == "unsupported-field" &&
            (string?)Request("""{"type":"duty-difficulty","op":"clear","cfc":65}""")["reason"] == "unknown-op" && reads == 0,
            "duty-difficulty: reject difficulty substitution, profile override, and clear commands");
        check(Request("""{"type":"duty-difficulty","op":"list","difficulty":"ultimate"}""")["duties"]!.AsArray().Count == 6 &&
            (int?)Request("""{"type":"duty-difficulty","op":"list","difficulty":"savage"}""")["total"] == 60 &&
            table.Values.Where(d => d.Difficulty == "savage").All(d => d.BaseCfc != null) &&
            (table[28].BaseCfc, table[65].BaseCfc, table[1026].BaseCfc) == (4, 58, 1025) &&
            table[475].TotalPlayers == 4 && table[1010].TotalPlayers == 24 && reads == 0,
            "duty-difficulty: separate raid floors, hard variants, 4-player exception and 24-player alliance");
        check((int?)Request("""{"type":"duty-difficulty","op":"list","limit":10}""")["next"] == 10 &&
            (string?)Request("""{"type":"duty-difficulty","op":"list","limit":65}""")["reason"] == "invalid-page" &&
            (string?)Request("""{"type":"duty-difficulty","op":"check","cfc":761}""")["reason"] == "public-content-unsupported",
            "duty-difficulty: bounded pages, public content kept separate");
        var ex = Request("""{"type":"duty-difficulty","op":"check","cfc":65}""")["result"]!;
        check(Blocked(ex, "item-level") && Blocked(ex, "unlock-open") && Blocked(ex, "candidate-open") &&
            ex["proposedSlots"]!.AsArray().Count == 8 && (int?)ex["linkedObjectives"]![0] == 66731 && reads == 1,
            "duty-difficulty: conditionally linked step remains unconfirmed, full party required");
        player = player with { ItemLevel = 105, Quests = q with { Completed = [67095] } };
        var savage = Inspect(103);
        check(!Blocked(savage, "item-level") && (bool?)savage["unlocked"] == true &&
            Blocked(savage, "candidate-open") && (bool?)savage["readyForFieldCheck"] == false &&
            table.Values.Where(d => d.TotalPlayers == 24).All(d => Blocked(Inspect(d.Key.Cfc), "party-size-unsupported")),
            "duty-difficulty: reward unlock is not a clear, no alliance downsizing");
        var normal = live.Duties[4];
        var party = DutyParty.Plan(4, "damage")!;
        var run = new DutySession(normal, 17, party, default);
        var stamp = DutyDifficultyRegistration.Capture(run)!;
        var copy = new DutySession(normal, 17, [..party], default);
        check(run.Enter(1) == null && stamp.Matches(run, table[4].Key, 17) && !stamp.Matches(copy, table[4].Key, 17) &&
            !stamp.Matches(run, table[4].Key, 18) && !stamp.Matches(run, table[65].Key, 17),
            "duty-difficulty: exact duty key, registration, and instance");
        party.RemoveAt(0);
        check(!stamp.Matches(run, table[4].Key, 17), "duty-difficulty: roster cannot shrink after entry");
        var unbound = normal with { Cfc = 65, Territory = 297, InstanceContentRow = 20010, TotalPlayers = 8 };
        var other = new DutySession(unbound, 18, DutyParty.Plan(8,"tank")!, default);
        check(DutyDifficultyRegistration.Capture(other) == null && other.Enter(1) == "difficulty-binding-required" &&
            other.BossDown(unbound.Bosses.First(b => b.Role == "final").BNpcNameId) == "not-in-duty" &&
            other.Phase == DutyPhase.Registered && other.BossesDown.Count == 0,
            "duty-difficulty: copied ordinary boss cannot settle an extreme run");
    }
}
