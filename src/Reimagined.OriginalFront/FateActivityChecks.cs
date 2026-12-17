using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront.E27;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed partial class FateActivity
{
    public static void SelfTest(string project, string dir, Action<bool, string> check)
    {
        var old = Environment.GetEnvironmentVariable(Switch);
        try
        {
            CheckService(project, dir, (ok, what) => check(ok, "FATE " + what));
        }
        catch (Exception ex)
        {
            check(false, "FATE unexpected exception " + ex.GetType().Name);
        }
        finally { Environment.SetEnvironmentVariable(Switch, old); }
    }

    private static void CheckService(string project, string dir, Action<bool, string> check)
    {
        var scratch = Path.Combine(dir, "fates-" + Guid.NewGuid().ToString("N"));
        var jobs = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        using var runs = new RunService(jobs, Path.Combine(scratch, "isolated.json"));
        var actor = new Career
        {
            CharacterId = "synthetic-id", OwnerId = "synthetic-owner", SelectedJobId = "THM",
            Progress = { ["THM"] = new JobProgress { Level = 8 } }, UnlockedJobs = { "THM" }
        };
        var who = new Operation("test-query", actor.OwnerId, actor.CharacterId);
        var here = new RoomWarpState(140, Vector3.Zero, false, false, false, false, false, new HashSet<int>());
        var ctx = new ActivityContext(project, runs, _ => who, () => actor, () => here,
            () => DateTimeOffset.UnixEpoch, _ => { });
        Environment.SetEnvironmentVariable(Switch, null);
        check(Attach(ctx) == null, "default off");
        Environment.SetEnvironmentVariable(Switch, "true");
        check(Attach(ctx) == null, "requires explicit one");
        Environment.SetEnvironmentVariable(Switch, "1");
        var host = Attach(ctx)!;
        var index = host.catalog ?? throw new InvalidDataException("FATE index");
        var router = new ActivityRouter();
        router.Register(host);
        const long context = (1L << 52) + 71;
        static JsonObject Message(string op, int? id = null)
        {
            var msg = new JsonObject { ["type"] = "fates-op", ["ctx"] = context, ["op"] = op };
            if (id.HasValue) msg["id"] = id.Value;
            return msg;
        }
        Reply Request(JsonObject msg)
        {
            var responses = new List<object>();
            if (!router.TryHandle("fates-op", msg, responses.Add)) throw new InvalidOperationException();
            return (Reply)responses.Single();
        }
        var options = new JsonSerializerOptions(JsonSerializerDefaults.Web);
        JsonNode Data(JsonObject msg)
        {
            var result = Request(JsonNode.Parse(msg.ToJsonString())!.AsObject());
            if (!result.Accepted || result.Ctx != context || result.Type != "fates-result" || result.Op != (string?)msg["op"])
                throw new InvalidOperationException("unexpected FATE response");
            return JsonSerializer.SerializeToNode(result.Data, options)!;
        }

        check(index.Rows.Count == 389 && index.Areas.Count == 17 &&
            index.Rows.Values.Select(r => (r.Territory, r.Range)).Distinct().Count() == 360,
            "207 + 182 static rows across 17 zones and 360 anchors");
        check(index.Rows.Values.Count(r => r.Excluded) == 5 && index.Rows.Values.Count(index.Shared) == 45,
            "exclude three unnamed and two seasonal entries, flag shared locations");
        check(index.Rows.Values.Count(r => r.ObservedPairs.HasValue) == 151 &&
            index.Rows.Values.Sum(r => r.ObservedPairs ?? 0) == 275, "observation overlap, no count for empty monster name");
        check(index.Rows.Values.All(r => FateSession.TryStart(r.Entry, 7, 0, out var why) == null &&
            why == "fate-closed" && r.Entry.Goal == null && r.Entry.DurationSeconds == null),
            "all rows closed with no invented time, target or occurrence");

        int visible = 0;
        foreach (var area in index.Areas)
        {
            here = here with { Territory = area.Key };
            var shown = new List<int>();
            int? offset = 0;
            do
            {
                var msg = Message("list");
                msg["limit"] = 7;
                msg["offset"] = offset;
                var page = Data(msg);
                var items = page["rows"]!.AsArray();
                if (items.Count is < 1 or > 7) throw new InvalidDataException("page size");
                shown.AddRange(items.Select(m => (int)m!["id"]!));
                offset = (int?)page["next"];
                if (offset is not null && offset != shown.Count) throw new InvalidDataException("cursor");
            } while (offset is not null);
            var status = Data(Message("status"));
            check((bool)status["covered"]! && (int)status["candidates"]! == shown.Count &&
                shown.Distinct().Count() == shown.Count &&
                shown.Order().SequenceEqual(area.Where(r => !r.Excluded).Select(r => r.Id).Order()) &&
                area.All(r => Request(Message("join", r.Id)).Accepted == false) &&
                area.All(r => Request(Message("inspect", r.Id)).Accepted != r.Excluded),
                $"territory {area.Key} pages, inspections and join blocks");
            visible += shown.Count;
        }
        check(visible == 384, "visible candidates across all pages");
        var row = index.Rows[342];
        here = here with { Territory = row.Territory, Feet = row.Centre };
        var at = Data(Message("inspect", row.Id));
        check((double)at["horizontalMetres"]! == 0 && (string?)at["levelBand"] == "within" &&
            (bool?)at["canJoin"] == false && Request(Message("join", row.Id)).Reason == "fate-closed",
            "exact position and level cannot start an event");
        actor.Progress["THM"].Level = row.Minimum - 1;
        check((string?)Data(Message("inspect", row.Id))["levelBand"] == "below", "level below range");
        actor.Progress["THM"].Level = row.Maximum + 1;
        check((string?)Data(Message("inspect", row.Id))["levelBand"] == "above", "over-level does not infer sync");
        actor.Progress["THM"].Level = 8;
        check(Request(Message("inspect", 121)).Reason == "fates-not-listed", "other territory");
        var prior = Data(Message("status"));
        var playerBefore = JsonSerializer.Serialize(actor);
        router.Observe(new(140, 287, "m140.10-1", null, "run"));
        router.Observe(new(140, 287, "m140.10-1", null, "run"));
        router.Observe(new(140, 287, "duty/1/m140.10-1", 1, "run"));
        router.Observe(new(148, 543, "m148.10-1", null, "other"));
        check(JsonNode.DeepEquals(prior, Data(Message("status"))) && (int)prior["active"]! == 0 &&
            !(bool)prior["participating"]! && !(bool)prior["canClaim"]!, "ordinary death, retry, instance and cross-zone never count");
        foreach (var op in new[] { "credit", "reward", "claim", "start", "deliver", "victory", "open" })
            check(Request(Message(op, row.Id)).Reason == "fates-invalid", "refuse self-reported " + op);
        foreach (var key in new[] { "owner", "territory", "occurrence", "amount", "progress", "goal", "duration", "receipt", "position", "clock" })
        {
            var forged = Message("join", row.Id);
            forged[key] = 1;
            check(Request(forged).Reason == "fates-invalid", "reject " + key);
        }
        check(JsonSerializer.Serialize(actor) == playerBefore, "no journal, wallet, XP, progress or inventory changes");
        var invalid = Message("list");
        invalid["limit"] = 25;
        check(Request(invalid).Reason == "fates-invalid-page", "bounded page");
        invalid["limit"] = 1;
        invalid["offset"] = -1;
        check(Request(invalid).Reason == "fates-invalid-page", "negative cursor");
        invalid["ctx"] = new JsonObject();
        check(Request(invalid) is { Accepted: false, Ctx: 0 }, "invalid context");
        check(!Request(JsonNode.Parse("""{"type":"fates-op","op":"list","op":"join"}""")!.AsObject()).Accepted,
            "duplicate keys");
        var malformed = Message("inspect", row.Id);
        malformed["id"] = "342";
        check(!Request(malformed).Accepted && !Request(Message("inspect")).Accepted, "missing and textual identifiers");
        here = here with { Territory = 130 };
        var unknown = Data(Message("status"));
        check(!(bool)unknown["covered"]! && (int)unknown["candidates"]! == 0 &&
            Data(Message("list"))["rows"]!.AsArray().Count == 0, "no false events in an uncatalogued town");
        here = here with { ZonePending = true };
        check(Request(Message("status")).Reason == "fates-zone-pending", "zone transition");
        here = here with { ZonePending = false, InDuty = true };
        check(Request(Message("list")).Reason == "fates-duty", "instance isolation");
        here = here with { InDuty = false, DeathReturning = true };
        check(Request(Message("list")).Reason == "fates-returning", "returning from death");
        here = here with { DeathReturning = false, Feet = new Vector3(float.NaN, 0, 0) };
        check(Request(Message("list")).Reason == "fates-location", "invalid position");
        here = here with { Feet = Vector3.Zero };
        who = who with { CharacterId = "second" };
        check(Request(Message("status")).Reason == "fates-character-changed", "changed character");
        var empty = Attach(ctx with { Project = scratch });
        check(empty?.Handle(Message("status")) is Reply { Accepted: false, Reason: "fates-data-unavailable" },
            "missing data");
        var mismatch = Path.Combine(scratch, "data", "original-client", "e27-fate-1");
        Directory.CreateDirectory(mismatch);
        File.WriteAllText(Path.Combine(mismatch, "register.json"),
            """{"enabled":true,"playable":[342],"switch":"OF_E27_FATE1"}""");
        var tampered = Attach(ctx with { Project = scratch });
        check(tampered?.Handle(Message("join", row.Id)) is Reply { Accepted: false, Reason: "fates-data-unavailable" },
            "altered register cannot open an event");
        who = who with { CharacterId = actor.CharacterId };
        var group = index.Rows.Values.Where(r => !r.Excluded).GroupBy(r => (r.Territory, r.Range)).First(g => g.Count() >= 2);
        here = here with { Territory = group.Key.Territory, Feet = group.First().Centre };
        check(group.All(r => (bool?)Data(Message("inspect", r.Id))["sharedRange"] == true &&
                         Request(Message("join", r.Id)).Reason == "fate-closed"),
            "shared anchor does not select a live event");
        var preview = Data(Message("list"));
        check(preview["rows"]!.AsArray().All(r => (bool?)r!["active"] == false && (bool?)r["canJoin"] == false) &&
            !preview.ToJsonString().Contains(actor.CharacterId, StringComparison.Ordinal) &&
            !preview.ToJsonString().Contains(actor.OwnerId, StringComparison.Ordinal), "no identity in preview");
        check(FateSession.SelfCheck().Count == 0, "existing synthetic contribution, retries, cap, expiry, settlement once");
        Environment.SetEnvironmentVariable(Switch, null);
        check(Request(Message("status")).Reason == "fates-disabled", "turn off after registration");
    }
}
