using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

public sealed record EstateInspection(EstatePlot Plot, EstatePermit[] Permits, bool QuestSatisfied,
    bool LevelReady, bool RankVerified, bool RankReady, EstatePersonalCheck Personal);
public sealed record EstateReply(long Ctx, string Op, bool Accepted, string? Reason, ClientEstateState? Estate,
    EstateInspection? Plot, List<SlotChange> Changed, long? Gil)
{
    public string Type => "estate-result";
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public EstateStorage? Storage { get; init; }
}

/// <summary>
/// Optional local host commands. Inspect is a district directory, not confirmation that a plot is
/// available. No command carries a quote, ward identity, rank or authorization from the client.
/// </summary>
public sealed class EstateHost
{
    internal const string CatalogPath = "work/codex/integration/estate/catalog.json";
    private readonly RunService runs;
    private readonly EstateCatalog data;
    private readonly Func<string, Operation> operation;
    private readonly Func<RoomWarpState> now;
    private readonly Func<Operation, EstateRequest, RoomWarpState, EstateApproval?>? authorize;

    private readonly Func<Operation, EstateStanding?>? standing;

    internal EstateHost(RunService runs, EstateCatalog data, Func<string, Operation> operation,
        Func<RoomWarpState> now, Func<Operation, EstateRequest, RoomWarpState, EstateApproval?>? authorize = null,
        Func<Operation, EstateStanding?>? standing = null)
    {
        this.standing = standing;
        this.runs = runs;
        this.data = data;
        this.operation = operation;
        this.now = now;
        this.authorize = authorize;
    }

    public static EstateHost? Attach(RunService runs, string project, Func<string, Operation> operation,
        Func<RoomWarpState> now, Func<Operation, EstateRequest, RoomWarpState, EstateApproval?>? authorize = null)
    {
        if (Environment.GetEnvironmentVariable("OF_HOUSING") != "1" ||
            Environment.GetEnvironmentVariable("OF_ESTATE") != "1") return null;
        try
        {
            var catalog = EstateCatalog.Load(Path.Combine(project, CatalogPath));
            return catalog.MatchesItems(runs.FindItem) ? new EstateHost(runs, catalog, operation, now, authorize) : null;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException)
        {
            return null;
        }
    }

    public EstateReply Handle(JsonObject? message)
    {
        if (message is null) return new(0, "", false, "estate-invalid-request", null, null, [], null);
        string op = message["op"] is JsonValue value && value.TryGetValue<string>(out var name) &&
            name is "status" or "inspect" or "buy" or "build" or "place" or "store" or "retrieve" ? name : "";
        long ctx = message.ContainsKey("ctx") ? Integer(message["ctx"]) : 0;
        EstateReply Refuse(string reason) => new(Math.Max(ctx, 0), op, false, reason, null, null, [], null);
        if (ctx < 0 || message.ContainsKey("type") &&
            (message["type"] is not JsonValue tag || !tag.TryGetValue<string>(out var type) || type != "estate-op"))
            return Refuse("estate-invalid-request");
        if (op == "") return Refuse("estate-unknown-operation");
        if (message.Any(pair => !AllowedKey(pair.Key, op))) return Refuse("estate-unexpected-field");
        try
        {
            var actor = operation("estate-" + op);
            if (op == "status")
            {
                var current = runs.EstateStatus(actor);
                return new(ctx, op, true, null, current.Estate, null, [], current.Gil)
                    { Storage = data.Describe(current.Estate) };
            }

            var state = now();
            if (Unavailable(state))
                return Refuse("estate-unavailable");
            int placard = SmallInteger(message["placard"]);
            if (data.Plot(placard) is not { } plot) return Refuse("estate-unknown-plot");
            if (op == "inspect")
            {
                if (state.Territory != plot.District) return Refuse("estate-wrong-territory");
                // Read level, verified rank, quest and ownership from one authoritative snapshot.
                // Accepting an inspection never confers sale authority.
                var current = runs.InspectPersonalPlot(actor, data, placard);
                if (current.Personal is not { } personal) return Refuse("estate-unavailable");
                var info = new EstateInspection(plot, data.Compatible(plot), personal.QuestSatisfied,
                    current.LevelReady, current.RankVerified, current.RankReady, personal);
                return new(ctx, op, true, null, current.Estate, info, [], current.Gil)
                    { Storage = data.Describe(current.Estate) };
            }

            long revision = Integer(message["revision"]);
            if (revision is < 0 or long.MaxValue) return Refuse("estate-invalid-revision");
            var request = new EstateRequest(op, placard, revision);
            if (op is "build" or "place")
            {
                int item = SmallInteger(message["item"]);
                int container = SmallInteger(message["container"]);
                int slot = SmallInteger(message["slot"]);
                if (item <= 0 || !InvContainers.IsBag(container) || slot is < 0 or >= InvContainers.BagSize)
                    return Refuse("estate-invalid-source");
                request = request with { Item = item, Container = container, Slot = slot };
                if (op == "place")
                {
                    var position = new EstatePosition(Number(message["x"]), Number(message["y"]),
                        Number(message["z"]), Number(message["yaw"]));
                    if (!position.IsFinite()) return Refuse("estate-invalid-position");
                    request = request with { Position = position };
                }
            }
            if (op is "store" or "retrieve")
            {
                long token = Integer(message["token"]);
                if (token <= 0) return Refuse("estate-invalid-token");
                request = request with { Token = token };
            }

            var proof = authorize?.Invoke(actor, request, state);
            if (proof is null || proof.Territory != state.Territory) return Refuse("estate-approval-required");
            var rank = op == "buy" ? standing?.Invoke(actor) : null;
            var confirmed = now();
            if (Unavailable(confirmed) || state.Territory != confirmed.Territory || state.Feet != confirmed.Feet)
                return Refuse("estate-location-changed");
            var result = runs.ChangeEstate(actor, data, request, proof, rank);
            // A deferred save must be durable before acknowledging transfer of funds or items.
            runs.Flush();
            return new(ctx, op, true, null, result.Estate, null, result.Changed, result.Gil)
                { Storage = data.Describe(result.Estate) };
        }
        catch (RuleException e) { return Refuse(e.Code); }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException)
        {
            return Refuse("estate-reconciliation-required");
        }
    }

    private static bool Unavailable(RoomWarpState s) =>
        s.InCombat || s.InDuty || s.DeathReturning || s.Mounted || s.ZonePending ||
        !float.IsFinite(s.Feet.X) || !float.IsFinite(s.Feet.Y) || !float.IsFinite(s.Feet.Z);

    private static bool AllowedKey(string key, string op) => key switch
    {
        "type" or "ctx" or "op" => true,
        "placard" => op != "status",
        "revision" => op is not ("status" or "inspect"),
        "item" or "container" or "slot" => op is "build" or "place",
        "x" or "y" or "z" or "yaw" => op == "place",
        "token" => op is "store" or "retrieve",
        _ => false
    };

    private static long Integer(JsonNode? node, long fallback = -1) =>
        node is not JsonValue v ? fallback : v.TryGetValue<long>(out var n) ? n : v.TryGetValue<int>(out var i) ? i : fallback;
    private static int SmallInteger(JsonNode? node) =>
        Integer(node) is var n and >= 0 and <= int.MaxValue ? (int)n : -1;
    private static double Number(JsonNode? node) =>
        node is not JsonValue v ? double.NaN : v.TryGetValue<double>(out var d) ? d :
        v.TryGetValue<int>(out var i) ? i : v.TryGetValue<long>(out var n) ? n : double.NaN;
}
