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
            var revision = host.IntegrationRevision;
            var progress = Query("progress", "service-index", "progress");
            var repeat = Query("progress-again", "service-index", "progress");
            var injected = Query("progress-player", "service-index", "progress", new JsonObject { ["character"] = "untrusted" });
            if (revision != host.IntegrationRevision || (bool?)injected["accepted"] != false ||
                injected.ContainsKey("progress") || injected.ContainsKey("reviewedEntries") ||
                !JsonNode.DeepEquals(progress["progress"], repeat["progress"]) ||
                !JsonNode.DeepEquals(progress["reviewedEntries"], repeat["reviewedEntries"]) ||
                (bool?)progress["accepted"] != true && progress.ContainsKey("reviewedEntries"))
                throw new InvalidDataException("Progress must return stable counts with no writes.");
            if ((bool?)progress["accepted"] == true)
            {
                if (progress["reviewedEntries"] is not JsonArray entries ||
                    entries.Any(j => j?["job"] is not JsonValue || (int?)j["quest"] is not > 0 ||
                        (int?)j["requiredLevel"] != 50 || (int?)j["startingLevel"] != 30 ||
                        (bool?)j["qualified"] != false || (bool?)j["equipped"] != false ||
                        (string?)j["blockedBy"] != "main-scenario"))
                    throw new InvalidDataException("Unexpected entry on a fresh synthetic character.");
                evidence["progress"]!["entries"] = new JsonArray(entries.Select(j=>j!["job"]!.DeepClone()).ToArray());
                var counts = progress["progress"]!.AsObject();
                if (counts.Count != 10 || (int?)counts["jobs"] is not > 0 ||
                    counts.Any(p => p.Value != null && (p.Value is not JsonValue v || !v.TryGetValue<int>(out var n) || n < 0)))
                    throw new InvalidDataException("Unexpected progress shape.");
                evidence["progress"]!["keys"] = new JsonArray(counts.Select(p => (JsonNode)JsonValue.Create(p.Key)!).ToArray());
            }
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
            Query("remote-exchange", "saucer-op", "mgp.exchange", new JsonObject { ["quantity"] = 1, ["revision"] = 0 });
            Query("remote-ticket", "saucer-op", "mini.open", new JsonObject { ["revision"] = 0 });
            host.IntegrationCounters();
            Query("retainer", "retainer-op", "status");
            Query("fishing", "fishing-op", "sync");
            Query("fates", "fates-op", "status");
            Query("blue-book", "blue-book-op", "status");
            Query("appearance", "appearance-op", "status");
            var beforeFlight = host.IntegrationRevision;
            var flight = Query("flight", "flight-op", "status");
            var sky = Query("flight-quest-only", "flight-op", "inspect", new JsonObject { ["territory"] = 402 });
            var land = Query("flight-field", "flight-op", "inspect", new JsonObject { ["territory"] = 1188 });
            Query("flight-unknown", "flight-op", "inspect", new JsonObject { ["territory"] = int.MaxValue });
            Query("flight-invalid", "flight-op", "inspect", new JsonObject { ["territory"] = -1 });
            Query("flight-spoof", "flight-op", "status", new JsonObject { ["territory"] = 402 });
            Query("flight-player", "flight-op", "status", new JsonObject { ["owner"] = "untrusted" });
            Query("flight-grant", "flight-op", "inspect", new JsonObject { ["territory"] = 402, ["granted"] = true });
            Query("flight-type", "flight-op", "inspect", new JsonObject { ["territory"] = "402" });
            if (beforeFlight != host.IntegrationRevision)
                throw new InvalidDataException("Flight query changed progress.");
            if ((bool?)flight["accepted"] == true &&
                ((bool?)flight["applicable"] != false || (int?)flight["territory"] != 130 || flight.ContainsKey("requiredQuests") ||
                 (bool?)sky["applicable"] != true || (int?)sky["territory"] != 402 || (int?)sky["requiredQuests"] != 5 ||
                 (int?)sky["verifiedQuests"] != 0 || (int?)sky["requiredField"] != 0 || (int?)sky["verifiedField"] != 0 ||
                 (bool?)sky["evidenceComplete"] != false || (bool?)land["applicable"] != true || (int?)land["territory"] != 1188 ||
                 (int?)land["requiredField"] is not > 0 || land["verifiedField"] != null || (int?)land["verifiedQuests"] != 0 ||
                 (bool?)land["evidenceComplete"] != false))
                throw new InvalidDataException("Missing or over-credited flight evidence.");
            var story = Query("chapters", "chapters-op", "status");
            var end = Query("chapter-last", "chapters-op", "check", new JsonObject { ["quest"] = 70907 });
            Query("chapter-inject", "chapters-op", "check", new JsonObject { ["quest"] = 70907, ["completed"] = true });
            Query("chapter-unknown", "chapters-op", "check", new JsonObject { ["quest"] = int.MaxValue });
            Query("chapter-wrong-type", "chapters-op", "check", new JsonObject { ["quest"] = "70907" });
            Query("chapter-player", "chapters-op", "status", new JsonObject { ["owner"] = "untrusted" });
            if ((bool?)story["accepted"] == true)
            {
                var rows = (story["data"]?["chapters"] ?? story["data"]?["Chapters"])!.AsArray();
                var row = end["data"]!;
                if (rows.Count != 7 || (int?)story["total"] != 1035 ||
                    ((int?)row["quest"] ?? (int?)row["Quest"]) != 70907 ||
                    !JsonNode.DeepEquals(row["dutyReferences"] ?? row["DutyReferences"], new JsonArray(1028, 1061)) ||
                    (bool?)end["accepted"] != true ||
                    !JsonNode.DeepEquals(story["data"], Query("chapters-after", "chapters-op", "status")["data"]))
                    throw new InvalidDataException("Chapter summary changed or lost its duty references.");
            }
            foreach (var group in new[] { "extreme", "savage", "ultimate" })
                Query(group, "duty-difficulty", "list", new JsonObject { ["limit"] = 1, ["difficulty"] = group });
            var difficulty = Query("difficulty", "duty-difficulty", "list", new JsonObject { ["limit"] = 1 });
            Query("unknown-duty", "duty-difficulty", "check", new JsonObject { ["cfc"] = int.MaxValue });
            var noField = Query("missing-field", "duty-difficulty", "check", new JsonObject { ["cfc"] = 66 });
            var hasField = Query("known-field", "duty-difficulty", "check", new JsonObject { ["cfc"] = 4 });
            // CFC 66 has no ordinary boss trigger. Its isolated trial is owned by the director.
            var expected66 = Environment.GetEnvironmentVariable("OF_DUTY_MOOGLE_TRIAL") == "1"
                ? "director-required" : DutyHost.FieldRefusal;
            if ((bool?)noField["accepted"] == true)
            {
                var binding66 = (string?)noField["result"]?["duty"]?["binding"];
                var ready66 = (bool?)noField["result"]?["readyForFieldCheck"];
                var binding4 = (string?)hasField["result"]?["duty"]?["binding"];
                if (binding66 != expected66 || ready66 != false)
                    throw new InvalidDataException($"CFC 66 field check: expected {expected66}/False, received {binding66}/{ready66}.");
                if (binding4 is not ("legacy-names" or "field-placement"))
                    throw new InvalidDataException($"CFC 4 field check: expected legacy-names or field-placement, received {binding4}.");
            }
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
                chapterRegistered = (int?)story["registered"] ?? 0,
                terrain398 = host.IntegrationTerrain398, contest = host.IntegrationContest,
                archonBound = host.IntegrationArchon, archonReturn = host.IntegrationArchonReturn,
                dawnRoute = host.IntegrationDawnRoute(), moogleEscort = host.IntegrationMoogleEscort(),
                msqBatch = host.IntegrationMsqBatch, arrHandoff = host.IntegrationArrHandoff,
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
    internal long IntegrationRevision => runs.Revision;
    internal bool IntegrationTerrain398 => territories.Map(398) != null;
    internal bool IntegrationContest => runs.QuestContestReady;
    internal bool IntegrationArchon => runs.ArchonReady && quests?.Find(70057)?.IsTrial==true &&
        qbInstance is { ArchonDestination.Territory:140, TakeArchonReceipt:not null } && archonDestination==qbInstance.ArchonDestination;
    internal object? IntegrationArchonReturn => IntegrationArchon
        ? new { territory = archonDestination!.Territory, pop = ArchonReturnPop } : null;

    // These callbacks are installed only after the selected plans, terrain and encounters resolve.
    internal bool IntegrationArrHandoff =>
        questHost is { StationEventEnemies:true, TownPosition:not null, FieldPosition:not null,
            MarketTrial:true, CrateTrial:true, InterceptTrial:true, OathTrial:true, CrossroadsTrial:true,
            Search65956Trial:true, ForkTrial:true, BanquetTrial:true, MarketCorpses:not null,
            InterceptCorpses:not null, CrossroadsCorpses:not null, ForkCorpses:not null } &&
        quests != null && ArrHandoff.Complete(quests);

    internal object? IntegrationMsqBatch => questHost?.Batch?.Report();
    internal object? IntegrationMoogleEscort()
    {
        if (questHost?.MoogleEscortReady != true || IntegrationDawnRoute() == null) return null;
        var stopAt = 7;
        if (dutyHost != null && dutyHost.Catalog.Duties.TryGetValue(66, out var duty) && dutyHost.CanEnterField(duty))
        {
            if (questHost.MoogleDutyAt == null || !VerifyMoogleField(duty)) return null;
            stopAt = 255;
        }
        return new { quest = 66726, territory = 152, guard = 4515258, arrival = 4550125, ward = 4516242, stopAt };
    }

    internal int[]? IntegrationDawnRoute()
    {
        if (questHost is not {ChaseTrial:true,ChaseCorpses:not null} ||
            (!QuestHost.EventEnemiesEnabled && !questHost.StationEventEnemies)) return null;
        int[] route = [69410,69411,69412,69413,66725];
        int previous=66711;
        foreach (int id in route)
        {
            if (!runs.HasDawnStep(id,previous)) return null;
            previous=id;
        }
        return route;
    }

    internal void IntegrationCounters()
    {
        if (saucer == null)
        {
            if (saucerCounters != null) throw new InvalidDataException("Unexpected counters");
            return;
        }
        var desks = saucerCounters ?? throw new InvalidDataException("Missing counter placements");
        foreach (var op in new[] { "mgp.exchange", "mini.open", "mini.reveal", "mini.settle" })
        {
            var (at, other) = op == "mgp.exchange" ? (desks.Exchange, desks.Lottery) : (desks.Lottery, desks.Exchange);
            var y = System.Numerics.Vector3.UnitY;
            if (!desks.Near(op, 144, at) || !desks.Near(op, 144, at + 3.99f * y) ||
                desks.Near(op, 144, other) || desks.Near(op, 144, at + 4.01f * y) ||
                desks.Near(op, 130, at) || desks.Near(op, 144, float.NaN * y))
                throw new InvalidDataException("Counter distance or identity mismatch");
        }
    }

    // Test materialized field templates independently of process flags.
    internal object[] IntegrationFields()
    {
        if (dutyHost == null) return [];
        var rows = new List<object>();
        foreach (var d in dutyHost.Catalog.Duties.Values.OrderBy(d => d.Cfc))
        {
            if (!fields.Territories.TryGetValue(d.Territory, out var field)) continue;
            var seen = field.Spawns;
            var moogle = d.Cfc == 66 && VerifyMoogleField(d);
            var tidal = d.Cfc == 72 && dutyHost.CanEnterField(d) && VerifyLeviathanField(d) && HasDutyLanding(d) &&
                questHost?.LeviathanAt != null && RoomWarpHost.SwitchOn && roomWarps?.AdmiralRouteAvailable(territories) == true;
            var thunder = d.Cfc==77 && VerifyThunderField(d)
                ? seen.SingleOrDefault(s=>s is { InstanceId:4712010,BNpcBaseId:2987,BNpcNameId:2832 }) : null;
            rows.Add(new
            {
                cfc = d.Cfc, territory = d.Territory, placements = seen.Count,
                tidalBound = tidal,
                tidalRoster = tidal ? seen.Select(s => new { site = s.InstanceId, baseId = s.BNpcBaseId,
                    nameId = s.BNpcNameId, hp = s.Template.MaxHealth, boss = s.Template.IsBoss,
                    actions = s.Template.Attacks?.Select(a => a.ActionId).ToArray() }).ToArray() : null,
                moogleBound = moogle,
                moogleRoster = moogle ? seen.Select(s => new { site = s.InstanceId, baseId = s.BNpcBaseId,
                    nameId = s.BNpcNameId, hp = s.Template.MaxHealth,
                    actions = s.Template.Attacks?.Select(a => a.ActionId).ToArray() }).ToArray() : null,
                thunderPhases = d.Cfc==77 ? Reimagined.Server.FieldWorlds.ThunderPhaseManifest(field) : null,
                thunderBound = thunder!=null,
                thunderTarget = thunder==null ? null : new { site=thunder.InstanceId, hp=thunder.Template.MaxHealth,
                    actions=thunder.Template.Attacks?.Select(a=>a.ActionId).ToArray() },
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
