using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront.E27;
using Reimagined.Runs;
using Candidate = Reimagined.OriginalFront.FateActivityCatalog.Candidate;

namespace Reimagined.OriginalFront;

/// <summary>Current-zone evidence and eligibility. No observed activity can create an occurrence.</summary>
internal sealed partial class FateActivity : ILocalActivity
{
    public const string Switch = FateSession.Switch;
    public string MessageType => "fates-op";
    private readonly ActivityContext context;
    private readonly FateActivityCatalog? catalog;

    private sealed record Reply(long Ctx, string Op, bool Accepted, string? Reason, object? Data = null)
    {
        public string Type => "fates-result";
    }

    public static FateActivity? Attach(ActivityContext context) => FateSession.On ? new(context) : null;

    private FateActivity(ActivityContext context)
    {
        this.context = context;
        try { catalog = FateActivityCatalog.Load(context.Project); }
        catch (Exception ex) when (Unavailable(ex))
        {
            context.Log("FATE catalogue unavailable (" + ex.GetType().Name + ")");
        }
    }

    private static bool Unavailable(Exception ex) => ex is IOException or InvalidDataException or UnauthorizedAccessException
        or JsonException or ArgumentException or FormatException or InvalidOperationException or KeyNotFoundException
        or OverflowException or RuleException;

    private static long Number(JsonNode? node)
    {
        if (node is not JsonValue raw) return -1;
        if (raw.TryGetValue<int>(out var small)) return small;
        return raw.TryGetValue<long>(out var wide) ? wide : -1;
    }

    private static string? Text(JsonNode? node) =>
        node is JsonValue raw && raw.TryGetValue<string>(out var s) ? s : null;

    public object Handle(JsonObject message)
    {
        long ctx = 0;
        string op = "";
        Reply No(string reason) => new(ctx, op, false, reason);
        Reply Ok(object data) => new(ctx, op, true, null, data);
        try
        {
            if (message == null) return No("fates-invalid");
            var supplied = message.ContainsKey("ctx") ? Number(message["ctx"]) : 0;
            if (supplied < 0) return No("fates-invalid");
            ctx = supplied;
            if (!FateSession.On) return No("fates-disabled");
            var requested = Text(message["op"]);
            if (Text(message["type"]) != MessageType || requested is not ("status" or "list" or "inspect" or "join"))
                return No("fates-invalid");
            op = requested;
            if (message.Any(field => field.Key switch
            {
                "type" or "op" or "ctx" => false,
                "id" => op is not ("inspect" or "join"),
                "offset" or "limit" => op != "list",
                _ => true
            })) return No("fates-invalid");
            if (catalog == null) return No("fates-data-unavailable");

            var request = context.Op("fates-query");
            var player = context.Current();
            var location = context.Location();
            if (string.IsNullOrEmpty(player.CharacterId) || string.IsNullOrEmpty(player.OwnerId) ||
                request.OwnerId != player.OwnerId || request.CharacterId != player.CharacterId)
                return No("fates-character-changed");
            if (location.ZonePending) return No("fates-zone-pending");
            if (location.InDuty) return No("fates-duty");
            if (location.DeathReturning) return No("fates-returning");
            var feet = location.Feet;
            if (location.Territory <= 0 || !float.IsFinite(feet.X) || !float.IsFinite(feet.Y) || !float.IsFinite(feet.Z))
                return No("fates-location");
            int? level = null;
            if (player.UnlockedJobs.Contains(player.SelectedJobId) &&
                player.Progress.TryGetValue(context.Runs.Catalog.ProgressionTrack(player.SelectedJobId), out var progress) &&
                progress.Level is >= 1 and <= 100)
                level = progress.Level;

            // Only show distances to known static centres. The scale column has no verified radius.
            double Distance(Candidate row)
            {
                var x = (double)row.Centre.X - feet.X;
                var z = (double)row.Centre.Z - feet.Z;
                return Math.Sqrt(x * x + z * z);
            }
            object Detail(Candidate row) => new
            {
                id = row.Id, name = row.Entry.Name, range = row.Range, sharedRange = catalog.Shared(row),
                horizontalMetres = Math.Round(Distance(row), 2),
                min = row.Minimum, max = row.Maximum,
                levelBand = !level.HasValue ? "unknown" : level < row.Minimum ? "below" :
                    level > row.Maximum ? "above" : "within",
                observedPairs = row.ObservedPairs, active = false, canJoin = false,
                goal = row.Entry.Goal, duration = row.Entry.DurationSeconds,
                blocked = "fate-closed"
            };

            var territory = location.Territory;
            if (op is "inspect" or "join")
            {
                var id = Number(message["id"]);
                if (id <= 0 || id > int.MaxValue) return No("fates-invalid-id");
                if (!catalog.Rows.TryGetValue((int)id, out var row) || row.Territory != territory || row.Excluded)
                    return No("fates-not-listed");
                // Neither being inside a level band nor standing at a shared anchor establishes a live session.
                if (op == "join") return No("fate-closed");
                return Ok(Detail(row));
            }
            var area = catalog.Areas[territory];
            var visible = area.Where(r => !r.Excluded).ToArray();
            if (op == "status")
                return Ok(new
                {
                    territory, covered = catalog.Areas.Contains(territory), level, candidates = visible.Length,
                    excluded = area.Count() - visible.Length, observed = visible.Count(r => r.ObservedPairs.HasValue),
                    active = 0, participating = false, canJoin = false, canClaim = false
                });
            long offset = message.ContainsKey("offset") ? Number(message["offset"]) : 0;
            long limit = message.ContainsKey("limit") ? Number(message["limit"]) : 12;
            if (offset < 0 || offset > visible.Length || limit is < 1 or > 24)
                return No("fates-invalid-page");
            var rows = visible.OrderBy(Distance).ThenBy(r => r.Id).Skip((int)offset).Take((int)limit).Select(Detail).ToArray();
            return Ok(new
            {
                territory, covered = catalog.Areas.Contains(territory), total = visible.Length, rows,
                next = offset + rows.Length < visible.Length ? offset + rows.Length : (long?)null
            });
        }
        catch (Exception ex) when (Unavailable(ex)) { return No("fates-observation-unavailable"); }
    }

    // Intentionally use ILocalActivity's no-op Observe. ActivityDefeat proves a field death, but carries
    // neither a FATE occurrence nor the player's participation. A same-name kill must never advance one.
}
