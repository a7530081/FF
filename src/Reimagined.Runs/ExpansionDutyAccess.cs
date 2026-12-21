using System.Text.Json;

namespace Reimagined.Runs;

public sealed record ExpansionDutyProfile(int Level, int? ItemLevel, int? QuestSequence,
    bool Completed, bool StepBound, bool Busy);

public sealed partial class RunService
{
    private static bool BusyForExpansion(SaveState state,Career c) =>
        c.ActiveRunId is {} run && (!InFieldRun(state,c) || state.Runs[run].CharacterId!=c.CharacterId);

    // A readiness query may not initialize inventory, accept a quest, issue a receipt or recruit a party.
    public ExpansionDutyProfile ReadExpansionDutyProfile(string owner, string character, ExpansionDutyKey key) =>
        store.Read(state =>
        {
            var c = Own(state, owner, character);
            var log = c.ClientQuests;
            var current = log?.Active.GetValueOrDefault(key.Quest);
            var quest = questRules?.Catalog.Find(key.Quest);
            bool bound = quest?.Step(key.Sequence) is { Type: "instance-entry", DutyClearCfcId: int id } &&
                id == key.Cfc && quest.InstanceCfcIds.Contains(id) &&
                (!quest.BatchRoute || ExpansionDutySteps.Enabled &&
                 ExpansionDutySteps.ForQuest(key.Quest) is {} route && route.Matches(key) && route.IsBound(quest));
            // Open-world movement owns a Field run, including when waiting at
            // the entrance. Treat only the current character's active visit as
            // idle here. The host separately checks combat and private sessions.
            bool occupied=BusyForExpansion(state,c);
            return new ExpansionDutyProfile(Level(c, c.SelectedJobId),
                c.ClientInventory is null || items is null ? null : ItemRules().ItemLevel(c.ClientInventory),
                current?.Seq, log?.Completed.Contains(key.Quest) == true, bound,
                occupied || current?.PendingDutyReturn is not null || current?.GatewayTransfer is { Arrived: false });
        });
}

/// <summary>
/// Read-only comparison against the host's actual duty catalog. No stored candidate is
/// a verified entrance, encounter plan, reward, or result binding.
/// </summary>
public sealed record ExpansionDutyEntry(ExpansionDutyKey Key, bool MainOwned, string Source,
    int? ItemLevelRequired = null, int? ItemLevelSync = null)
{
    public IReadOnlyList<string> Blockers(ExpansionDutyProfile player, bool dutyActive)
    {
        if (MainOwned) return ["handled-by-duty-catalog"];
        var reasons = new List<string>();
        if (dutyActive || player.Busy) reasons.Add("duty-in-progress");
        if (player.Level < Key.Level) reasons.Add("level-too-low");
        if (ItemLevelRequired is null) reasons.Add("item-level-requirement-unknown");
        else if (ItemLevelRequired > 0)
        {
            if (player.ItemLevel is null) reasons.Add("item-level-unavailable");
            else if (player.ItemLevel < ItemLevelRequired) reasons.Add("item-level-too-low");
        }
        if (!player.Completed)
        {
            if (!player.QuestSequence.HasValue) reasons.Add("quest-not-active");
            else if (player.QuestSequence != Key.Sequence) reasons.Add("quest-sequence-mismatch");
            if (!player.StepBound) reasons.Add("quest-step-unbound");
        }
        if (Source != "registered-inert") reasons.Add(Source);
        reasons.Add("return-route-unbound");
        reasons.Add("entrance-unverified");
        reasons.Add("encounter-unbound");
        reasons.Add("result-unbound");
        reasons.Add("duty-unregistered");
        return reasons;
    }
}

public sealed class ExpansionDutyCatalog
{
    private readonly Dictionary<int, ExpansionDutyEntry> entries;
    public IEnumerable<ExpansionDutyEntry> Entries => entries.Values;
    public ExpansionDutyEntry? Find(int cfc) => entries.GetValueOrDefault(cfc);

    public ExpansionDutyCatalog(string project, DutyCatalog main)
    {
        var client = Path.Combine(project, "data", "original-client");
        var dir = Path.Combine(client, "duties");
        entries = ExpansionDutyIndex.Keys.ToDictionary(k => k.Cfc, k => main.Duties.ContainsKey(k.Cfc)
            ? new ExpansionDutyEntry(k, true, "duty-catalog")
            : new ExpansionDutyEntry(k, false, "catalog-unavailable"));
        using var catalog = Read(Path.Combine(client, "catalogue", "duties.json"));
        if (catalog is null) return;
        var rows = new Dictionary<int, JsonElement>();
        try
        {
            foreach (var item in catalog.RootElement.GetProperty("duties").EnumerateArray())
            {
                var id = item.GetProperty("id").GetInt32();
                if (entries.ContainsKey(id) && !rows.TryAdd(id, item)) rows[id] = default;
            }
        }
        catch (Exception ex) when (Invalid(ex)) { return; }

        foreach (var group in ExpansionDutyIndex.Keys.GroupBy(k => k.Tag))
        {
            // Never resolve an input or manifest-supplied path. Only allowlisted integers and tags.
            var folder = Path.Combine(dir, $"e27-{group.Key}");
            using var register = Read(Path.Combine(folder, "register.json"));
            foreach (var k in group)
            {
                if (entries[k.Cfc].MainOwned) continue;
                if (register is null || !rows.TryGetValue(k.Cfc, out var row)) continue;
                try { entries[k.Cfc] = Validate(k, row, register.RootElement, folder); }
                catch (Exception ex) when (Invalid(ex)) { entries[k.Cfc] = new(k, false, "candidate-invalid"); }
            }
        }
    }

    private static JsonDocument? Read(string file)
    {
        try
        {
            using var stream = File.OpenRead(file);
            return JsonDocument.Parse(stream);
        }
        catch (Exception ex) when (Invalid(ex)) { return null; }
    }

    private static bool Invalid(Exception ex) =>
        ex is IOException or UnauthorizedAccessException or JsonException or InvalidOperationException or
            FormatException or KeyNotFoundException or OverflowException;

    private static bool Party(JsonElement data, int size)
    {
        var roles = data.GetProperty("rolesPerParty");
        return data.GetProperty("parties").GetInt32() == 1 && roles.EnumerateObject().Count() == 4 &&
            new[] { "tank", "healer", "melee", "ranged" }.All(r => roles.GetProperty(r).GetInt32() == size / 4);
    }

    public static ExpansionDutyEntry Validate(ExpansionDutyKey k, JsonElement row, JsonElement register, string folder)
    {
        var expectedExpansion = k.Tag switch { "hw" => 1, "sb" => 2, "shb" => 3, "ew" => 4, "dt" => 5, _ => -1 };
        var members = row.GetProperty("members");
        var instance = row.GetProperty("instanceContent");
        var itemLevel = row.GetProperty("itemLevelRequired").GetInt32();
        var itemSync = row.GetProperty("itemLevelSync").GetInt32();
        if (row.GetProperty("id").GetInt32() != k.Cfc ||
            row.GetProperty("territoryType").GetInt32() != k.Territory ||
            row.GetProperty("expansion").GetInt32() != expectedExpansion ||
            row.GetProperty("classJobLevelRequired").GetInt32() != k.Level ||
            row.GetProperty("levelSync").GetInt32() != k.Sync ||
            row.GetProperty("timeLimitMin").GetInt32() != k.Minutes ||
            row.GetProperty("dutyClass").GetString() != (k.Players == 4 ? "dungeon" : "trial") ||
            members.GetProperty("totalPlayers").GetInt32() != k.Players ||
            members.GetProperty("playersPerParty").GetInt32() != k.Players || !Party(members, k.Players) ||
            instance.GetProperty("id").GetInt32() != k.Instance || !instance.GetProperty("roundTripToCfc").GetBoolean() ||
            instance.GetProperty("timeLimitMin").GetInt32() != k.Minutes ||
            itemLevel < 0 || (itemSync != 0 && itemSync < itemLevel) ||
            !row.GetProperty("msqRequiredDirect").GetBoolean() ||
            !row.GetProperty("msqRequiredBy").EnumerateArray().Any(q => q.GetProperty("quest").GetInt32() == k.Quest))
            return new(k, false, "catalog-mismatch");
        if (register.GetProperty("enabled").GetBoolean() || register.GetProperty("registered").GetBoolean())
            return new(k, false, "candidate-registration-conflict");

        JsonElement[] Section(string key) => register.GetProperty(key).EnumerateArray()
            .Where(r => r.GetProperty("cfc").GetInt32() == k.Cfc).ToArray();
        var definitions = Section("duties");
        var held = Section("heldOrOpen");
        if (definitions.Length + held.Length != 1) return new(k, false, "register-mismatch");
        var link = held.Length == 1 ? held[0] : definitions[0];
        var clear = link.GetProperty("clearSequence");
        if (!link.GetProperty("quests").EnumerateArray().Any(q => q.GetInt32() == k.Quest) ||
            clear.GetArrayLength() != 1 || clear[0].GetArrayLength() != 2 ||
            clear[0][0].GetInt32() != k.Quest || clear[0][1].GetInt32() != k.Sequence)
            return new(k, false, "register-mismatch");

        var status = link.GetProperty("state").GetString();
        if (held.Length == 1)
        {
            if (status is not ("held" or "open") ||
                link.GetProperty("territoryType").GetInt32() != k.Territory ||
                link.GetProperty("party").GetInt32() != k.Players ||
                link.GetProperty("levelSync").GetInt32() != k.Sync ||
                link.GetProperty("itemLevelSync").GetInt32() != itemSync)
                return new(k, false, "register-mismatch");
            return new(k, false, $"candidate-{status}", itemLevel, itemSync);
        }

        var file = $"cfc-{k.Cfc}.json";
        if (status != "registered-inert" || link.GetProperty("file").GetString() != file)
            return new(k, false, "register-mismatch");
        using var candidate = Read(Path.Combine(folder, file));
        if (candidate is null) return new(k, false, "candidate-unavailable");
        var data = candidate.RootElement;
        var registration = data.GetProperty("registration");
        if (registration.GetProperty("state").GetString() != "registered-inert" ||
            registration.GetProperty("enabled").GetBoolean() || registration.GetProperty("registered").GetBoolean())
            return new(k, false, "candidate-registration-conflict");

        var party = data.GetProperty("party");
        var body = data.GetProperty("boss").GetProperty("finalBody");
        if (data.GetProperty("cfc").GetInt32() != k.Cfc ||
            data.GetProperty("territoryType").GetInt32() != k.Territory ||
            data.GetProperty("instanceContent").GetInt32() != k.Instance ||
            data.GetProperty("dutyClass").GetString() != row.GetProperty("dutyClass").GetString() ||
            data.GetProperty("levelRequired").GetInt32() != k.Level ||
            data.GetProperty("levelSync").GetInt32() != k.Sync ||
            data.GetProperty("timeLimitMin").GetInt32() != k.Minutes ||
            party.GetProperty("total").GetInt32() != k.Players || !Party(party, k.Players) ||
            data.GetProperty("entry").GetProperty("msqQuests").EnumerateArray().Count(q => q.GetProperty("id").GetInt32() == k.Quest) != 1 ||
            data.GetProperty("itemLevelRequired").GetInt32() != itemLevel || data.GetProperty("itemLevelSync").GetInt32() != itemSync ||
            body.GetProperty("kind").GetString() != "finalBody" ||
            body.GetProperty("bnpcNameId").GetInt32() <= 0 || body.GetProperty("bnpcBase").GetInt32() <= 0 ||
            body.GetProperty("bnpcNameId").GetInt32() != link.GetProperty("bnpcNameId").GetInt32() ||
            body.GetProperty("bnpcBase").GetInt32() != link.GetProperty("bnpcBase").GetInt32())
            return new(k, false, "candidate-mismatch");
        return new(k, false, "registered-inert", itemLevel, itemSync);
    }
}
