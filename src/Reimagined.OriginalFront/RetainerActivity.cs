using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed partial class RetainerActivity : ILocalActivity
{
    private const string Switch = "OF_E27_RETAINERS";
    private sealed record Bell(int Territory, Vector3 Feet);
    private sealed record Reply(long Ctx, string Op, bool Accepted, string? Reason,
        RetainerStatus? Status = null, RetainerActivityCatalog.Venture? Venture = null,
        int[]? Offers = null, RetainerReceipt? Receipt = null, bool CanQuote = false, int CandidateCount = 0)
    {
        public string Type => "retainer-result";
    }

    public string MessageType => "retainer-op";
    private readonly ActivityContext context;
    private readonly RetainerActivityCatalog catalogue;
    private readonly Dictionary<int, Bell> bells;
    private readonly Func<Operation, RetainerOrder, RetainerTerms?>? quote;

    private RetainerActivity(ActivityContext context, RetainerActivityCatalog catalogue,
        Dictionary<int, Bell> bells, Func<Operation, RetainerOrder, RetainerTerms?>? quote)
    {
        this.context = context;
        this.catalogue = catalogue;
        this.bells = bells;
        this.quote = quote;
    }

    public static RetainerActivity? Attach(ActivityContext context) => Attach(context, null);

    internal static RetainerActivity? Attach(ActivityContext context, Func<Operation, RetainerOrder, RetainerTerms?>? trustedQuote)
    {
        if (Environment.GetEnvironmentVariable(Switch) != "1") return null;
        try
        {
            // The original bell does not yet establish a duration or yield tier. Never use an
            // estimated tier for payment. Already contracted dispatches can still be collected.
            return new(context, RetainerActivityCatalog.Load(context.Project), ReadBells(context.Project), trustedQuote);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException or
                                   JsonException or KeyNotFoundException or InvalidOperationException or FormatException or ArgumentException)
        {
            context.Log("Retainer activity unavailable (" + e.GetType().Name + ")");
            return null;
        }
    }

    private static Dictionary<int, Bell> ReadBells(string project)
    {
        var result = new Dictionary<int, Bell>();
        foreach (var zone in new[] {129, 131, 133, 144, 156, 419, 478, 628, 635, 759, 819, 820, 962, 963})
        {
            var path = Path.Combine(project, "data", "original-client", "npcs", zone + ".json");
            if (!File.Exists(path)) continue;
            using var file = JsonDocument.Parse(File.ReadAllBytes(path));
            var root = file.RootElement;
            if (root.GetProperty("schema").GetString() != "original-client-npcs/1" ||
                root.GetProperty("territory").GetInt32() != zone) throw new InvalidDataException("wrong bell map");
            foreach (var obj in root.GetProperty("eobjs").EnumerateArray())
            {
                if (!obj.TryGetProperty("eobjBaseId", out var id) || id.GetInt32() is not (2000401 or 2000441 or 2006565 or 2010284) ||
                    obj.GetProperty("name").GetString() != "傳喚鈴" || obj.GetProperty("layerClass").GetString() != "base")
                    continue;
                var evidence = obj.GetProperty("evidence");
                if (evidence.GetProperty("name").GetString() != "client-sheet" ||
                    evidence.GetProperty("position").GetString() != "client-layout") continue;
                var instance = obj.GetProperty("instanceId").GetInt32();
                var pos = obj.GetProperty("position");
                if (instance <= 0 || pos.GetArrayLength() != 3) throw new InvalidDataException("invalid bell");
                var feet = new Vector3(pos[0].GetSingle(), pos[1].GetSingle(), pos[2].GetSingle());
                if (!float.IsFinite(feet.LengthSquared())) throw new InvalidDataException("invalid bell coordinates");
                result.Add(instance, new Bell(zone, feet));
            }
        }
        if (result.Count == 0) throw new InvalidDataException("no bell placement");
        return result;
    }

    private bool AtBell(long instance, RoomWarpState location) =>
        instance is > 0 and <= int.MaxValue && bells.TryGetValue((int)instance, out var bell) &&
        location.Territory == bell.Territory && !location.ZonePending && !location.DeathReturning &&
        !location.InDuty && !location.InCombat && !location.Mounted &&
        Vector3.Distance(location.Feet, bell.Feet) <= RoomWarpHost.MaxDistance;

    private static string? Text(JsonNode? node) =>
        node is JsonValue v && v.TryGetValue<string>(out var s) && s is { Length: <= 64 } ? s : null;

    private static long Number(JsonNode? node)
    {
        if (node is not JsonValue value) return -1;
        if (value.TryGetValue<long>(out var n)) return n;
        return value.TryGetValue<int>(out var i) ? i : -1;
    }

    public object Handle(JsonObject message)
    {
        long ctx = message.ContainsKey("ctx") ? Number(message["ctx"]) : 0;
        var op = Text(message["op"]) ?? "";
        Reply No(string reason) => new(Math.Max(0, ctx), op, false, reason);
        if (ctx < 0 || Text(message["type"]) != MessageType ||
            op is not ("status" or "inspect" or "offers" or "send" or "collect"))
            return No("retainer-request");
        bool change = op is "send" or "collect";
        bool onSite = change || op == "offers";
        if (message.Any(pair => pair.Key switch
            {
                "ctx" or "type" or "op" => false,
                "bell" or "retainer" => !onSite,
                "revision" => !change,
                "task" => !change && op != "inspect",
                _ => true
            })) return No("retainer-unexpected-field");

        var task = Number(message["task"]);
        var revision = Number(message["revision"]);
        var id = Text(message["retainer"]) ?? "";
        if (((change || op == "inspect") && task is <= 0 or > int.MaxValue) ||
            (change && revision < 0) || (onSite && !Guid.TryParseExact(id, "N", out _)))
            return No("retainer-request");
        try
        {
            var actor = context.Op("retainer-" + op);
            var player = context.Current();
            if (actor.CharacterId != player.CharacterId || actor.OwnerId != player.OwnerId)
                return No("retainer-actor");
            var now = context.UtcNow().ToUnixTimeSeconds();
            if (now < 0) return No("retainer-time");
            if (op == "status")
                return new Reply(ctx, op, true, null, Status: context.Runs.RetainerSync(actor, now),
                    CanQuote: quote != null, CandidateCount: catalogue.Count);
            if (op == "inspect")
                return catalogue.Find((int)task) is { } row
                    ? new Reply(ctx, op, true, null, Venture: row) : No("retainer-closed");
            if (!AtBell(Number(message["bell"]), context.Location())) return No("retainer-bell");
            if (op == "offers")
                return new Reply(ctx, op, true, null, Offers: context.Runs.RetainerOffers(actor, catalogue, id),
                    CanQuote: quote != null);
            var order = new RetainerOrder(id, revision, (int)task);
            var terms = op == "send" ? quote?.Invoke(actor, order) : null;
            if (terms != null)
            {
                // A trusted provider can take time to evaluate a quote. It cannot authorize
                // another character or carry a transaction past a map transition.
                var current = context.Current();
                if (current.OwnerId != actor.OwnerId || current.CharacterId != actor.CharacterId)
                    return No("retainer-actor");
                if (!AtBell(Number(message["bell"]), context.Location())) return No("retainer-bell");
                now = context.UtcNow().ToUnixTimeSeconds();
            }
            var receipt = context.Runs.RetainerTransact(actor, catalogue, order, op == "collect", now, terms);
            context.Runs.Flush();
            return new Reply(ctx, op, true, null, Receipt: receipt);
        }
        catch (RuleException e) { return No(e.Code); }
        catch (Exception e) when (e is InvalidOperationException or IOException or UnauthorizedAccessException or OverflowException)
        {
            context.Log("Retainer operation unavailable (" + e.GetType().Name + ")");
            return No("retainer-unavailable");
        }
    }
}
