using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>Summarise the active character's own evidence. Never authorises travel or awards a current.</summary>
internal sealed class FlightActivity(ActivityContext context) : ILocalActivity
{
    public string MessageType => "flight-op";
    private static bool Enabled => Environment.GetEnvironmentVariable("OF_FLIGHT_PROGRESS") == "1";

    public static FlightActivity? Attach(ActivityContext context) =>
        Enabled && context.Runs.AttachFlightProgress(context.Project, context.Log) ? new(context) : null;

    private static long Number(JsonNode? node)
    {
        if (node is not JsonValue n) return -1;
        if (n.TryGetValue<long>(out var value)) return value;
        return n.TryGetValue<int>(out var small) ? small : -1;
    }

    public object Handle(JsonObject m)
    {
        var raw = Number(m["ctx"]);
        var ctx = raw is >= 1 and <= 9007199254740991 ? raw : 0;
        var op = m["op"] is JsonValue code && code.TryGetValue<string>(out var word)
            && word is "status" or "inspect" ? word : "";
        object Reject(string reason) => new { type = "flight-result", ctx, op, accepted = false, reason };
        if (!Enabled) return Reject("flight-disabled");
        if (ctx == 0 || m["type"] is not JsonValue tag || !tag.TryGetValue<string>(out var message) ||
            message != MessageType || m.Any(p => p.Key is not ("type" or "ctx" or "op") &&
                !(op == "inspect" && p.Key == "territory"))) return Reject("flight-invalid");
        if (op.Length == 0) return Reject("flight-operation");
        var requested = Number(m["territory"]);
        if (op == "inspect" && requested is not (> 0 and <= int.MaxValue)) return Reject("flight-invalid");
        try
        {
            var here = context.Location();
            if (here.ZonePending || here.DeathReturning || here.Territory <= 0) return Reject("flight-not-ready");
            var territory = op == "inspect" ? (int)requested : here.Territory;
            var call = context.Op("flight-progress");
            var progress = context.Runs.ReadFlightProgress(call.OwnerId, call.CharacterId, territory);
            if (progress is null)
            {
                if (op == "inspect") return Reject("flight-unknown");
                return new { type = "flight-result", ctx, op, accepted = true, applicable = false, territory };
            }
            return new { type = "flight-result", ctx, op, accepted = true, applicable = true, territory,
                requiredQuests = progress.RequiredQuests, verifiedQuests = progress.VerifiedQuests,
                requiredField = progress.RequiredField, verifiedField = progress.VerifiedField,
                evidenceComplete = progress.EvidenceComplete };
        }
        catch (Exception e) when (e is RuleException or InvalidDataException or InvalidOperationException
            or ArgumentException or KeyNotFoundException or IOException or UnauthorizedAccessException)
        {
            context.Log($"Flight progress unavailable ({e.GetType().Name})");
            return Reject("flight-unavailable");
        }
    }
}
