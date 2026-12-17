using System.Text.Json;
using System.Text.Json.Nodes;

namespace Reimagined.OriginalFront;

// This path returns before Serve(), even when an assertion or extension fails. The caller cannot
// supply a character, state, port, game input or arbitrary message. Only synthetic roles are used.
internal static class LocalIntegrationCheck
{
    public static int Run(string root)
    {
        try
        {
            var dir = Path.Combine(root, "work", "e27", "suite", "results", "of-selftest-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(dir);
            var args = new Args(root, dir, 0, 130, false, 0, true, "Integration", false, TestCareerLevel: 24, NativeMove: false);
            using var host = new Bridge(args)
            {
                QuestTrialIds = QuestTrial.FromEnvironment(),
                StationSwitches = StationTrial.FromEnvironment(),
                OpeningNoExit = Environment.GetEnvironmentVariable(Bridge.OpeningNoExitSwitch) == "1"
            };
            host.Load();
            host.Handle(new JsonObject { ["type"] = "hello" });
            var entered = host.Drain().Select(s => JsonNode.Parse(s)!).Single(m => (string?)m["type"] == "entered");
            if ((int?)entered["territory"] != 130) throw new InvalidDataException("Synthetic arrival failed.");
            var snapshot = JsonSerializer.SerializeToNode(host.Attached())!.AsObject();
            var evidence = new JsonObject();
            long serial = (1L << 52) + 0x20000000;
            JsonObject Query(string name, string type, string op, JsonObject? input = null)
            {
                var request = input ?? new JsonObject();
                request["type"] = type;
                request["op"] = op;
                request["ctx"] = ++serial;
                host.Handle(JsonNode.Parse(request.ToJsonString())!.AsObject());
                var answers = host.Drain().Select(s => JsonNode.Parse(s)!.AsObject())
                    .Where(m => (long?)m["ctx"] == serial).ToArray();
                if (answers.Length != 1) throw new InvalidDataException($"Unexpected reply count for {name}: {answers.Length}");
                var answer = answers.Single();
                evidence[name] = new JsonObject
                {
                    ["type"] = (string?)answer["type"], ["accepted"] = (bool?)answer["accepted"],
                    ["reason"] = (string?)answer["reason"], ["op"] = (string?)answer["op"],
                    ["total"] = answer["total"]?.DeepClone()
                };
                return answer;
            }
            var index = Query("index", "service-index", "status");
            if ((bool?)index["accepted"] == true && !JsonNode.DeepEquals(snapshot, index["attached"]))
                throw new InvalidDataException("Index did not reflect the mounted services.");
            Query("invalid", "service-index", "status", new JsonObject { ["owner"] = "untrusted" });
            Query("estate", "estate-op", "status");
            Query("estate-refuse", "estate-op", "buy", new JsonObject { ["price"] = 0 });
            var first = Query("saucer", "saucer-op", "mgp-sync");
            Query("payment", "saucer-op", "mgp.exchange", new JsonObject { ["quantity"] = 1, ["revision"] = 0 });
            var next = Query("saucer-after", "saucer-op", "mgp-sync");
            foreach (var key in new[] { "balance", "gil", "revision" })
                if (!JsonNode.DeepEquals(first[key], next[key])) throw new InvalidDataException("Unexpected wallet change.");
            Query("actions", "artisan-op", "actions");
            Query("company", "company-op", "status");
            Query("weather-before-ready", "weather-op", "status");
            host.Handle(new JsonObject { ["type"] = "ready" });
            host.Drain().ToArray();
            Query("weather", "weather-op", "status");
            Query("retainer", "retainer-op", "status");
            Query("fishing", "fishing-op", "sync");
            Query("fates", "fates-op", "status");
            Query("blue-book", "blue-book-op", "status");
            Query("appearance", "appearance-op", "status");
            foreach (var group in new[] { "extreme", "savage", "ultimate" })
                Query(group, "duty-difficulty", "list", new JsonObject { ["limit"] = 1, ["difficulty"] = group });
            var difficulty = Query("difficulty", "duty-difficulty", "list", new JsonObject { ["limit"] = 1 });
            Query("unknown-duty", "duty-difficulty", "check", new JsonObject { ["cfc"] = int.MaxValue });
            var noField = Query("missing-field", "duty-difficulty", "check", new JsonObject { ["cfc"] = 66 });
            var hasField = Query("known-field", "duty-difficulty", "check", new JsonObject { ["cfc"] = 4 });
            if ((bool?)noField["accepted"] == true &&
                ((string?)noField["result"]?["duty"]?["binding"] != DutyHost.FieldRefusal ||
                 (bool?)noField["result"]?["readyForFieldCheck"] != false ||
                 (string?)hasField["result"]?["duty"]?["binding"] is not ("legacy-names" or "field-placement")))
                throw new InvalidDataException("Incorrect field availability for the control duties.");
            var expansions = Query("expansions", "duty-op", "expansion-list");
            Query("entry", "duty-op", "expansion-check", new JsonObject { ["cfc"] = 86 });
            Query("register", "duty-op", "register", new JsonObject { ["cfc"] = 86 });
            var routes = snapshot["activities"]!.AsArray().Select(n => n!.GetValue<string>()).ToArray();
            foreach (var route in routes)
                Query(route, route, "invalid-action");
            if (!JsonNode.DeepEquals(snapshot, JsonSerializer.SerializeToNode(host.Attached())))
                throw new InvalidDataException("Service registration changed during the probe.");
            Console.WriteLine("SERVICE_REPORT " + JsonSerializer.Serialize(new
            {
                attached = snapshot, requested = host.QuestTrialIds, checks = evidence,
                serviceProfile = LocalServiceProfile.Selected, battlefields = host.IntegrationFields(),
                difficultyRows = (int?)difficulty["total"] ?? 0, expansionRows = (expansions["availability"] as JsonArray)?.Count ?? 0
            }));
            return 0;
        }
        catch (Exception e)
        {
            Console.Error.WriteLine($"Service check failed: {e.GetType().Name} {e.Message}");
            Console.Error.WriteLine(e.StackTrace);
            return 1;
        }
    }
}

public sealed partial class Bridge
{
    // Only used by the synthetic host probe. Test actual field templates rather
    // than inferring their presence from process flags or catalogue counts.
    internal object[] IntegrationFields()
    {
        if (dutyHost == null) return [];
        var rows = new List<object>();
        foreach (var d in dutyHost.Catalog.Duties.Values.OrderBy(d => d.Cfc))
        {
            if (!fields.Territories.TryGetValue(d.Territory, out var field)) continue;
            var seen = field.Spawns;
            rows.Add(new
            {
                cfc = d.Cfc, territory = d.Territory, placements = seen.Count,
                hpOverrides = seen.Count(s => s.StatSource.Contains("duty-hp-reference-v1", StringComparison.Ordinal)),
                castKits = seen.Count(s => s.StatSource.Contains("duty-cast-trial-v1", StringComparison.Ordinal)),
                adjustedFloor = d.Cfc == 3 && seen.Any(s => s.InstanceId == 2790179 && s.BNpcBaseId == 107),
                finals = seen.Where(s => d.Bosses.Any(b => b.Role == "final" && b.BNpcNameId == s.BNpcNameId &&
                        (b.RequiredSpawn == null || b.RequiredSpawn == (s.InstanceId, s.BNpcBaseId))))
                    .OrderBy(s => s.InstanceId).Select(s => new { site = s.InstanceId, hp = s.Template.MaxHealth }).ToArray()
            });
        }
        return rows.ToArray();
    }
}
