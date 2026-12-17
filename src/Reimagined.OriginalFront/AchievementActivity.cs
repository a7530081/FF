using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>Internal activity messages only. The bridge owns combat observations and career settlement.</summary>
internal sealed partial class AchievementActivity : ILocalActivity
{
    private readonly ActivityContext context;
    public string MessageType => "achievement-op";
    private static readonly JsonSerializerOptions Web = new(JsonSerializerDefaults.Web);
    private AchievementActivity(ActivityContext context) => this.context = context;

    public static AchievementActivity? Attach(ActivityContext context)
    {
        try { return context.Runs.AttachAchievementActivity(context.Project) ? new(context) : null; }
        catch (Exception ex) when (ex is IOException or InvalidDataException or UnauthorizedAccessException or JsonException)
        {
            context.Log("Achievements unavailable: verify the local E27 table.");
            return null;
        }
    }

    // Receipt ids are local to a single field/duty bridge; placements and instance numbers restart on login.
    // Keep the E27 window in this bridge. Only the durable count and thresholds belong to the career.
    private const int Window = 4096;
    private readonly record struct DeathKey(string Owner, string Character, string FieldRun, int Territory, int? Instance, string Receipt);
    private readonly HashSet<DeathKey> seen = [];
    private readonly Queue<DeathKey> recent = new();

    public void Observe(ActivityDefeat defeat)
    {
        if (string.IsNullOrWhiteSpace(defeat.FieldRun) || defeat.Territory <= 0 || defeat.BNpcNameId <= 0 || defeat.DutyInstance is <= 0 ||
            string.IsNullOrWhiteSpace(defeat.Receipt) || defeat.Receipt.Length > 256) return;
        try
        {
            var op = context.Op("achievement-defeat");
            var key = new DeathKey(op.OwnerId, op.CharacterId, defeat.FieldRun, defeat.Territory, defeat.DutyInstance, defeat.Receipt);
            lock (seen)
            {
                if (seen.Contains(key)) return;
                var here = context.Location();
                if (here.Territory != defeat.Territory || here.InDuty != defeat.DutyInstance.HasValue || here.ZonePending) return;
                if (!context.Runs.RecordAchievementDefeat(op, defeat.FieldRun)) return;
                seen.Add(key);
                recent.Enqueue(key);
                if (recent.Count > Window) seen.Remove(recent.Dequeue());
            }
        }
        catch (Exception ex) when (ex is RuleException or IOException or InvalidDataException or UnauthorizedAccessException)
        {
            context.Log("Achievement defeat unavailable: check the current character ledger.");
        }
    }

    private static string? Text(JsonNode? n) =>
        n is JsonValue v && v.TryGetValue<string>(out var value) ? value : null;

    private static long? Number(JsonNode? n)
    {
        if (n is not JsonValue v) return null;
        if (v.TryGetValue<long>(out var number)) return number;
        return v.TryGetValue<int>(out var integer) ? integer : null;
    }

    public object Handle(JsonObject message)
    {
        long? ctx = null;
        string? op = null;
        JsonObject Reply(string? reason, AchievementView? view = null)
        {
            var response = view == null ? new JsonObject() : JsonSerializer.SerializeToNode(view, Web)!.AsObject();
            response["type"] = "achievement-result";
            response["ctx"] = ctx ?? 0L;
            response["accepted"] = reason == null;
            response["reason"] = reason;
            response["op"] = op is "sync" or "equip" ? op : null;
            return response;
        }

        try
        {
            if (message == null) return Reply("bad-message");
            ctx = Number(message["ctx"]);
            op = Text(message["op"]);
            if (Text(message["type"]) != MessageType || (message.ContainsKey("ctx") && ctx is null or < 0))
                return Reply("bad-message");
            if (op is not ("sync" or "equip")) return Reply("unsupported-operation");
            foreach (var (key, _) in message)
                if (key is not ("type" or "ctx" or "op") && !(op == "equip" && key is "titleId" or "revision"))
                    return Reply("bad-message");
            var runs = context.Runs;
            AchievementView view;
            if (op == "sync") view = runs.AchievementSnapshot(context.Op("achievement-sync"));
            else
            {
                var title = Number(message["titleId"]);
                var revision = Text(message["revision"]);
                if (title is null or < 0 or > int.MaxValue || revision?.Length != 32 || !Guid.TryParseExact(revision, "N", out _))
                    return Reply("bad-message");
                view = runs.EquipAchievementTitle(context.Op("achievement-title"), (int)title.Value, revision);
            }
            runs.Flush();
            return Reply(null, view);
        }
        catch (RuleException e) { return Reply(e.Code); }
        catch (Exception ex) when (ex is JsonException or ArgumentException or FormatException or InvalidOperationException)
        { return Reply("bad-message"); }
        catch (Exception ex) when (ex is IOException or InvalidDataException or UnauthorizedAccessException)
        { return Reply("achievement-persistence-unconfirmed"); }
    }
}
