using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>Optional, query-only expansion checks. Never opens a session or emits a duty action.</summary>
internal sealed class ExpansionDutyHost(ExpansionDutyCatalog catalog, Func<ExpansionDutyKey,bool>? terrain = null)
{
    internal ExpansionDutyCatalog Index => catalog;

    public static ExpansionDutyHost? Attach(string project, DutyCatalog main, Action<string> log, Func<ExpansionDutyKey,bool>? terrain = null)
    {
        if (Environment.GetEnvironmentVariable("OF_EXPANSION_DUTIES") != "1") return null;
        var index = new ExpansionDutyCatalog(project, main);
        log($"Expansion duty checks: {index.Entries.Count()} keys, {index.Entries.Count(e => e.Source == "registered-inert")} inactive references. Registration remains with DutyHost.");
        return new(index, terrain);
    }

    public object? Handle(JsonObject m, RunService runs, string owner, string character, bool active) =>
        Route(m, key => runs.ReadExpansionDutyProfile(owner, character, key), active);

    private static string? Text(JsonNode? v) => v is JsonValue j && j.TryGetValue<string>(out var s) ? s : null;

    private static long Number(JsonNode? v)
    {
        if (v is not JsonValue j) return 0;
        if (j.TryGetValue<long>(out var n)) return n;
        return j.TryGetValue<int>(out var i) ? i : 0;
    }

    private static object Summary(ExpansionDutyEntry e) => new
    {
        tag = e.Key.Tag, cfc = e.Key.Cfc, territory = e.Key.Territory, instanceContent = e.Key.Instance,
        partySize = e.Key.Players, levelRequired = e.Key.Level, levelSync = e.Key.Sync, timeLimitMin = e.Key.Minutes,
        itemLevelRequired = e.ItemLevelRequired, itemLevelSync = e.ItemLevelSync,
        quest = e.Key.Quest, sequence = e.Key.Sequence,
        source = e.Source, delegated = e.MainOwned
    };

    private object? Route(JsonObject m, Func<ExpansionDutyKey, ExpansionDutyProfile> read, bool active)
    {
        if (Text(m["type"]) != "duty-op") return null;
        var op = Text(m["op"]);
        if (op is not ("expansion-list" or "expansion-check" or "register")) return null;
        var ctx = Number(m["ctx"]);
        if (op == "expansion-list")
            return new { type = "duty-result", ctx, op, accepted = true, action = "none", reason = (string?)null,
                availability = catalog.Entries.OrderBy(e => e.Key.Cfc).Select(Summary).ToArray() };

        var number = Number(m["cfc"]);
        var cfc = number is > 0 and <= int.MaxValue ? (int)number : 0;
        var entry = catalog.Find(cfc);
        if (op == "register" && (entry is null || entry.MainOwned)) return null;
        bool? groundChecked = null;
        object Reject(string reason, IReadOnlyList<string> blockers) => new
        {
            type = "duty-result", ctx, op, cfc, accepted = false, action = "none", reason,
            eligible = false, availability = entry is null ? null : Summary(entry), blockers, groundChecked
        };
        if (entry is null) return Reject("unknown-expansion-duty", ["unknown-expansion-duty"]);
        if (entry.MainOwned) return Reject("handled-by-duty-catalog", ["handled-by-duty-catalog"]);
        try
        {
            var blockers = entry.Blockers(read(entry.Key), active);
            // Only an explicit, individual query can materialize a checked private
            // collision pack. A list, registration or unknown duty never does.
            if (op=="expansion-check" && entry.Source=="registered-inert" && !active)
                groundChecked = terrain?.Invoke(entry.Key);
            return Reject(blockers[0], blockers);
        }
        catch (RuleException)
        {
            return Reject("duty-profile-unavailable", ["duty-profile-unavailable"]);
        }
    }

    public static void SelfTest(string project, Action<bool, string> check)
    {
        var main = DutyCatalog.Load(Path.Combine(project, "data", "original-client", "duties"));
        var index = new ExpansionDutyCatalog(project, main);
        var host = new ExpansionDutyHost(index);
        var all = index.Entries.ToArray();
        var independent = all.Where(e => !e.MainOwned).ToArray();
        check(all.Length == 72 && all.Count(e => e.Key.Players == 4) == 48 &&
              all.Count(e => e.Key.Players == 8) == 24 &&
              all.Select(e => (e.Key.Quest, e.Key.Sequence)).Distinct().Count() == all.Length,
              "expansion duties: 72 unique duty and quest-stage pairs, 48 four-player, 24 eight-player");
        check(index.Find(59) == null && index.Find(60) == null && all.All(e => e.MainOwned == main.Duties.ContainsKey(e.Key.Cfc)),
              "expansion duties: 2.x overlap and catalog delegation");
        check(independent.Count(e => e.Source == "registered-inert") == 55 &&
              independent.Count(e => e.Source == "candidate-held") == 13 &&
              independent.Count(e => e.Source == "candidate-open") == 4 &&
              independent.All(e => e.ItemLevelRequired.HasValue && e.ItemLevelSync.HasValue),
              "expansion duties: 55 inactive, 13 held, 4 open and 72 checked item level requirements");
        check(index.Find(242)?.Key is { Quest: 68080, Sequence: 6 } && index.Find(243)?.Key is { Quest: 68025, Sequence: 2 },
              "expansion duties: reject unrelated contracts for the same quest");

        static JsonObject Request(string op, int cfc) => new()
        {
            ["type"] = "duty-op", ["op"] = op, ["ctx"] = 21L, ["cfc"] = cfc
        };
        static ExpansionDutyProfile Ready(ExpansionDutyKey k) => new(k.Level, 999, k.Sequence, false, true, false);
        static ExpansionDutyProfile Never(ExpansionDutyKey _) => throw new InvalidOperationException("unexpected character lookup");
        static JsonNode? Reply(object? value) => JsonSerializer.SerializeToNode(value);
        bool Delegated(int id) => host.Route(Request("register", id), Never, false) is null;
        check(Delegated(59) && Delegated(60) && main.Duties.Keys.All(Delegated) &&
              host.Route(Request("list", 0), Never, false) is null &&
              host.Route(new JsonObject { ["type"] = "duty-sync" }, Never, false) is null &&
              host.Route(Request("commence", 0), Never, false) is null &&
              (string?)Reply(host.Route(Request("expansion-check", 59), Never, false))?["reason"] == "unknown-expansion-duty",
              "expansion duties: no interception of main registration, sync, list or commence");
        var list = Reply(host.Route(Request("expansion-list", 0), Never, false));
        check((bool?)list?["accepted"] == true && list?["availability"]?.AsArray().Count == 72,
              "expansion duties: numeric listing reads no character");
        bool Refused(ExpansionDutyEntry e, string op)
        {
            var response = Reply(host.Route(Request(op, e.Key.Cfc), Ready, false));
            return (bool?)response?["accepted"] == false && (long?)response?["ctx"] == 21 &&
                (string?)response?["action"] == "none" && (bool?)response?["eligible"] == false &&
                response?["blockers"]?.AsArray().Any(v => (string?)v == "duty-unregistered") == true;
        }
        check(independent.All(e => Refused(e, "register") && Refused(e, "expansion-check")),
              "expansion duties: all candidate checks and registrations fail closed, no enter action");
        if (index.Find(1028) is not { ItemLevelRequired: 720 } item)
        {
            check(false, "expansion duties: representative level and equipment data missing");
            return;
        }
        var ready = Ready(item.Key) with { ItemLevel = 720 };
        bool Has(ExpansionDutyProfile p, string reason) => item.Blockers(p, false).Contains(reason);
        check(!Has(ready, "item-level-too-low") && !Has(ready, "level-too-low") &&
              Has(ready with { Level = 99 }, "level-too-low") && Has(ready with { ItemLevel = 719 }, "item-level-too-low") &&
              Has(ready with { ItemLevel = null }, "item-level-unavailable") &&
              Has(ready with { QuestSequence = 4 }, "quest-sequence-mismatch") &&
              Has(ready with { QuestSequence = null }, "quest-not-active") &&
              !Has(ready with { Completed = true, QuestSequence = null }, "quest-not-active") &&
              Has(ready with { StepBound = false }, "quest-step-unbound") &&
              Has(ready with { Busy = true }, "duty-in-progress") && item.Blockers(ready, true)[0] == "duty-in-progress",
              "expansion duties: level, item level, exact quest step, replay and active duty guards");
        var client = Path.Combine(project, "data", "original-client");
        var folder = Path.Combine(client, "duties", "e27-dt");
        using var sheet = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(client, "catalogue", "duties.json")));
        var row = sheet.RootElement.GetProperty("duties").EnumerateArray().Single(r => r.GetProperty("id").GetInt32() == item.Key.Cfc);
        var manifest = JsonNode.Parse(File.ReadAllBytes(Path.Combine(folder, "register.json")))!;
        string Probe(ExpansionDutyKey k) => ExpansionDutyCatalog.Validate(k, row, JsonSerializer.SerializeToElement(manifest), folder).Source;
        check(Probe(item.Key with { Territory = 0 }) == "catalog-mismatch" &&
              Probe(item.Key with { Sequence = 4 }) == "register-mismatch",
              "expansion duties: mismatched territory and wrong stage rejected");
        manifest["enabled"] = true;
        check(Probe(item.Key) == "candidate-registration-conflict",
              "expansion duties: a candidate registration bit cannot override the duty catalog");
    }
}

// Internal controller boundary. Never deserialize a director result from duty-op.
// The capability is the registered session itself, not a CFC or a saved first clear.
public sealed partial class Bridge
{
    public bool RegisterExpansionEncounter(DutySession session,ExpansionDutyEntrance entry)
    {
        lock(gate)
        {
            if(expansionDuties==null || dutyHost==null || dutyHost.Active!=null ||
                territory!=entry.Zone || deathReturning || qbInstance?.Current!=null ||
                fields.InQuestBattle(CharacterId) || fields.InCombat(CharacterId) ||
                fields.InCombatNow(CharacterId) || territories.Map(territory)?.Kind=="instance")
                return false;
            return runs.BindExpansionDuty(Op("expansion-register"),expansionDuties.Index,session,entry);
        }
    }

    public QuestOutcome CreditExpansionEncounter(DutySession session,int instance,int zone)
    {
        lock(gate) return runs.ConfirmExpansionDuty(Op("expansion-result"),session,instance,zone);
    }

    public QuestOutcome ReturnExpansionEncounter(DutySession session,ExpansionDutyReturn arrival)
    {
        lock(gate) return runs.ArriveExpansionDuty(Op("expansion-return"),session,
            territory==arrival.Zone ? arrival : arrival with {Zone=0});
    }
}
