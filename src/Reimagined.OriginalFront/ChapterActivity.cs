using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>A read-only view of registered chapters. The active bridge selects the character.</summary>
internal sealed class ChapterActivity(ActivityContext context, ChapterReadiness source) : ILocalActivity
{
    public string MessageType => "chapters-op";
    private static bool Enabled => Environment.GetEnvironmentVariable("OF_CHAPTERS") == "1";

    public static ChapterActivity? Attach(ActivityContext context, QuestCatalog? quests,
        Func<int,bool> hasZone, Func<int,bool> hasDuty)
    {
        if (!Enabled || quests == null) return null;
        try
        {
            return new(context, ChapterReadiness.Load(context.Project, quests, hasZone, hasDuty));
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or JsonException or
            InvalidDataException or InvalidOperationException or ArgumentException or FormatException or
            KeyNotFoundException or OverflowException)
        {
            context.Log($"Chapter references unavailable ({e.GetType().Name})");
            return null;
        }
    }

    private static long Number(JsonNode? node)
    {
        if (node is not JsonValue n) return -1;
        if (n.TryGetValue<long>(out var value)) return value;
        return n.TryGetValue<int>(out var small) ? small : -1;
    }

    public object Handle(JsonObject m)
    {
        var ctx = Number(m["ctx"]);
        var op = m["op"] is JsonValue code && code.TryGetValue<string>(out var word)
            && word is "status" or "check" ? word : "";
        object Reject(string reason) => new { type = "chapters-result", ctx = Math.Max(0,ctx), op, accepted = false, reason };
        if (!Enabled) return Reject("chapters-disabled");
        if (m["type"] is not JsonValue tag || !tag.TryGetValue<string>(out var message) || message != MessageType ||
            ctx is < 1 or > 9007199254740991 || m.Any(p => p.Key is not ("type" or "op" or "ctx") &&
                !(op == "check" && p.Key == "quest")))
            return Reject("chapters-invalid");
        if (op.Length == 0) return Reject("chapters-operation");
        var quest = Number(m["quest"]);
        if (op == "check" && quest is not (> 0 and <= int.MaxValue)) return Reject("chapters-invalid");
        try
        {
            var call = context.Op("chapter-status");
            var (snapshot, originalClass) = context.Runs.ReadChapterProgress(call.OwnerId, call.CharacterId);
            if (op == "check")
            {
                var row = source.Explain(snapshot, originalClass, (int)quest);
                if (row is null) return Reject("chapters-unknown");
                return new {type = "chapters-result", ctx, op, accepted = true, data = row};
            }
            var report = source.Inspect(snapshot, originalClass);
            return new { type = "chapters-result", ctx, op, accepted = true,
                total = report.Total, registered = report.Registered, checkable = report.Checkable, data = report };
        }
        catch (Exception e) when (e is InvalidOperationException or KeyNotFoundException or InvalidDataException
            or ArgumentException or FormatException or OverflowException or IOException or UnauthorizedAccessException)
        {
            // Keep character data, full exception strings and local paths out of diagnostics.
            var where = new System.Diagnostics.StackTrace(e, false).GetFrame(0)?.GetMethod();
            Console.Error.WriteLine($"Chapter inspection unavailable ({e.GetType().Name}, {where?.DeclaringType?.Name}.{where?.Name})");
            return Reject("chapters-unavailable");
        }
    }
}
