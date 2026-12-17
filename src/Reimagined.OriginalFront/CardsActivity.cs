using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

// The E27 "triad-talk" record says only that a window was requested.
// The independent cards-op route never treats it as a result, award or identity.
internal sealed partial class CardsActivity(ActivityContext context, CardsActivityRules? rules) : ILocalActivity
{
    public const string Switch = "OF_SAUCER_CARDS";
    public string MessageType => "cards-op";
    private static bool Enabled => GoldSaucerHost.SwitchOn && Environment.GetEnvironmentVariable(Switch) == "1";
    private readonly byte[] sessionKey = RandomNumberGenerator.GetBytes(32);
    private sealed record Reply(string type, long ctx, string op, bool accepted, string? reason,
        string? key = null, CardsActivityView? data = null);

    public static CardsActivity? Attach(ActivityContext context)
    {
        if (!Enabled) return null;
        try
        {
            return new(context, new CardsActivityRules(context.Project));
        }
        catch (Exception e) when (e is IOException or InvalidDataException or UnauthorizedAccessException or JsonException
            or KeyNotFoundException or FormatException or InvalidOperationException or OverflowException or ArgumentException)
        {
            context.Log("cards evidence unavailable: " + e.GetType().Name);
            return new(context, null);
        }
    }

    // A late request from a previous character must not change the current
    // character's first draft, even if both have the same numeric revision.
    private string Binding(Operation op, long revision) =>
        Convert.ToHexString(HMACSHA256.HashData(sessionKey, JsonSerializer.SerializeToUtf8Bytes(new
            { op.OwnerId, op.CharacterId, revision })));

    private static string? Text(JsonNode? node) =>
        node is JsonValue v && v.TryGetValue<string>(out var s) ? s : null;
    private static long? Number(JsonNode? node)
    {
        if (node is not JsonValue v) return null;
        if (v.TryGetValue<long>(out var n)) return n;
        return v.TryGetValue<int>(out var m) ? m : null;
    }

    public object Handle(JsonObject message)
    {
        long ctx = 0;
        string command = "";
        Reply No(string why) => new("cards-result", ctx, command, false, why);
        try
        {
            if (message is null || message.Count > 9) return No("bad-message");
            ctx = Number(message["ctx"]) ?? 0;
            command = Text(message["op"]) is { Length: > 0 and <= 20 } s ? s : "";
            if (!Enabled) return No("cards-disabled");
            if (rules == null) return No("cards-data-unavailable");
            if (Text(message["type"]) != MessageType || command == "" ||
                (message.ContainsKey("ctx") && Number(message["ctx"]) == null)) return No("bad-message");

            string[]? keys = command switch
            {
                "sync" => [],
                "inspect" => ["card"],
                "save" => ["revision", "key", "order", "confirm"],
                "practice" => ["revision", "key", "order", "target", "handler"],
                "play" => ["revision", "key", "id", "slot", "cell"],
                "retire" => ["revision", "key", "id"],
                "register" or "start" => [],
                _ => null
            };
            if (keys == null) return No("cards-unknown-operation");
            if (message.Any(p => p.Key is not ("type" or "ctx" or "op") && !keys.Contains(p.Key))) return No("bad-message");
            if (command is "register" or "start") return No("cards-collection-open");
            var op = context.Op("cards-" + command);
            var current = context.Current();
            if (current == null || current.OwnerId != op.OwnerId || current.CharacterId != op.CharacterId)
                return No("cards-character-changed");
            var here = context.Location();
            if (here == null || here.Territory <= 0 || here.InCombat || here.InDuty || here.ZonePending ||
                here.DeathReturning || here.Mounted) return No("cards-unavailable");
            CardsActivityView view;
            if (command is "sync" or "inspect")
            {
                var card = Number(message["card"]);
                if (command == "inspect" && card is not (> 0 and <= int.MaxValue)) return No("bad-message");
                view = context.Runs.CardsSync(op, rules, here.Territory, here.Feet, (int?)card);
            }
            else
            {
                if (Number(message["revision"]) is not long revision || revision < 0 ||
                    Text(message["key"]) is not { Length: 64 } key) return No("bad-message");
                if (key != Binding(op, revision)) return No("cards-stale-key");
                int[]? order = null;
                if (message.ContainsKey("order"))
                {
                    if (message["order"] is not JsonArray { Count: <= 5 } cards ||
                        cards.Any(x => Number(x) is not (> 0 and <= int.MaxValue))) return No("bad-message");
                    order = cards.Select(x => (int)Number(x)!.Value).ToArray();
                }
                bool confirm = false;
                if (command == "save" && (order == null || (message.ContainsKey("confirm") &&
                    (message["confirm"] is not JsonValue flag || !flag.TryGetValue(out confirm))))) return No("bad-message");
                long? target = Number(message["target"]), handler = Number(message["handler"]);
                if (command == "practice" && (target is not (> 0 and <= int.MaxValue) ||
                    handler is not (>= GoldSaucerHost.TriadFirstRow and <= GoldSaucerHost.TriadLastRow) ||
                    (handler >> 16) != GoldSaucerHost.TriadType)) return No("cards-instructor");
                string? id = Text(message["id"]);
                if (command is "play" or "retire" && !Guid.TryParseExact(id, "N", out _)) return No("bad-message");
                long? slot = Number(message["slot"]), cell = Number(message["cell"]);
                if (command == "play" && (slot is not (>= 0 and < 5) || cell is not (>= 0 and < 9))) return No("bad-message");
                view = context.Runs.CardsChange(op, rules, here.Territory, here.Feet, revision, command, order,
                    confirm, id, (int)(slot ?? -1), (int)(cell ?? -1), (int)(handler ?? 0), (int)(target ?? 0));
                context.Runs.Flush();
            }
            return new Reply("cards-result", ctx, command, true, null, Binding(op, view.Revision), view);
        }
        catch (RuleException e) { return No(e.Code); }
        catch (Exception e) when (e is JsonException or InvalidOperationException or FormatException or ArgumentException
            or OverflowException or KeyNotFoundException or IOException or InvalidDataException or UnauthorizedAccessException)
        {
            context.Log("cards operation refused: " + e.GetType().Name);
            return No("cards-unavailable");
        }
    }
}
