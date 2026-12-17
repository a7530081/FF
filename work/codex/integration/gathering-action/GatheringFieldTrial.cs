using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront.E27;
using Reimagined.Runs;
using Reimagined.Server;

namespace Reimagined.OriginalFront;

/// <summary>
/// Local activity, independent of the native gather-op route. Only server-verified field
/// sessions can survey. A missing outcome authority gives a non-mutating practice run.
/// </summary>
internal sealed class GatheringFieldTrial : ILocalActivity
{
    internal const string Switch = "OF_GATHER_FIELD_TRIAL";
    internal const int Row = 137, Item = 5509, Tool = 2545, Uses = 4;
    internal sealed record Site(int Point, Vector3 Location)
    {
        public int Zone => Point is 30013 or 30015 ? 148 : 154;
        public int Base => Zone == 148 ? 11 : 12;
        public string Bg => Zone == 148 ? "f1f1" : "f1f4";
        // One durable key per logical point, shared across observed placements and visits.
        // Local namespace only. This is never advertised as a client entity identifier.
        public long Key => 0x4741544800000000L + Point;
    }
    internal static IReadOnlyList<Site> Sites { get; } = Array.AsReadOnly<Site>([
        new(30013, new(56.9143f, 8.17865f, -228.095f)),
        new(30013, new(44.65981f, 5.79203f, -205.6459f)),
        new(30013, new(72.73971f, 6.011835f, -189.0135f)),
        new(30015, new(107.5556f, 9.575678f, -207.7644f)),
        new(30015, new(117.2739f, 9.958114f, -204.7856f)),
        new(30015, new(112.1208f, 5.146654f, -194.1821f)),
        new(30017, new(443.0036f, -1.818904f, 251.6805f)),
        new(30017, new(459.7153f, -1.026285f, 263.6502f)),
        new(30017, new(468.4217f, -1.290563f, 262.4874f)),
        new(30081, new(406.1155f, -4.338434f, 271.2292f)),
        new(30081, new(394.464f, -3.775356f, 286.3456f)),
        new(30081, new(404.6927f, -3.737513f, 283.6237f))
    ]);

    // An authority, if supplied, must make the same decision for the same character,
    // logical point and attempt. Null is unknown. Never take a client-provided outcome.
    internal sealed record Attempt(string Character, int Level, int Point, int Number);
    sealed record Session(string Owner, string Character, string Run, int Level, Site Site);
    sealed record Ticket(Session Session, string Id, DateTimeOffset Until, int Attempt, bool Retry = false);
    readonly ActivityContext context;
    readonly Func<int, TerritoryMap?> map;
    readonly Func<Career, FieldWorldView?> field;
    readonly Func<Attempt, bool?>? resolve;
    readonly GatheringWireHost host;
    readonly object gate = new();
    long serial, lastContext;
    Ticket? ticket;
    public string MessageType => "gather-field-op";

    static bool Enabled => Environment.GetEnvironmentVariable(Switch) == "1" &&
        Environment.GetEnvironmentVariable("OF_GATHER") == "1" &&
        Environment.GetEnvironmentVariable("OF_DOH") == "1" &&
        Environment.GetEnvironmentVariable("OF_DOH_FIELD") == "1";

    static bool Matches(string root, string relative, string checksum)
    {
        var file = Path.Combine(root, relative);
        if (!File.Exists(file) || (File.GetAttributes(file) & FileAttributes.ReparsePoint) != 0)
            return false;
        var text = File.ReadAllText(file).Replace("\r\n", "\n");
        return Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text)))
            .Equals(checksum, StringComparison.OrdinalIgnoreCase);
    }

    internal static GatheringFieldTrial? Attach(ActivityContext context, Func<int, TerritoryMap?> map,
        Func<Career, FieldWorldView?> field, Func<Attempt, bool?>? resolve = null)
    {
        if (!Enabled) return null;
        try
        {
            if (!Matches(context.Project, GatheringWireHost.DataPath,
                    "9e1f546e03751d815e04e3b16fcbe2e12c175e29ede559a069d90c8dbc903a74") ||
                !Matches(context.Project, CraftingGatheringCatalog.RelativePath,
                    "db97e4fac61e3d7ce91a312e1eba2e2346948c3c777a8ab32bfcb9bbeae2575c"))
            {
                context.Log("Gathering field trial disabled: unreviewed tables.");
                return null;
            }
            var bridge = GatheringWireHost.TryAttach(context.Runs, context.Op, context.Log,
                () => context.Location().Territory, () => context.Current().SelectedJobId, context.Project);
            return bridge is null ? null : new(context, map, field, resolve, bridge);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            context.Log("Gathering field trial disabled: unavailable tables.");
            return null;
        }
    }

    GatheringFieldTrial(ActivityContext context, Func<int, TerritoryMap?> map, Func<Career, FieldWorldView?> field,
        Func<Attempt, bool?>? resolve, GatheringWireHost host)
    {
        this.context = context;
        this.map = map;
        this.field = field;
        this.resolve = resolve;
        this.host = host;
        // Only this private instance receives authority. Never expose it via gather-op.
        host.RemainingSource = node => Valid(node) ? Uses : null;
        host.WorldSource = (op, node, key) => Valid(node) && ticket is { Session: var session } &&
            key == session.Site.Key && op.OwnerId == session.Owner && op.CharacterId == session.Character &&
            Inspect(op, out var now) is null && now == session;
        host.YieldSource = (node, member, number) =>
        {
            if (!Valid(node) || !Selected(member) || ticket is not { Retry: false } t ||
                number != t.Attempt + 1 || number is < 1 or > Uses) return null;
            return resolve?.Invoke(new(t.Session.Character, t.Session.Level, node.Id, number)) is bool success
                ? new GatherYield(success ? 1 : 0, Uses - number) : null;
        };
    }

    static bool Selected(GatherMember m) => m is { Slot: 0, GatherRow: Row, Item: Item, Hidden: false };
    bool Valid(GatherPoint n) => ticket is { Session.Site: var s } && n.Id == s.Point &&
        n.Territory == s.Zone && n.Base == s.Base && n.Type == 2 && n.Subcategory == 0 &&
        n.Bonus.Count == 0 && n.Members.Count(Selected) == 1 && n.Members.Count(m => m.Slot == 0) == 1;

    internal static bool Reachable(TerritoryMap? map, Site s, Vector3 feet)
    {
        if (map is not { Kind: "field" } || map.TerritoryId != s.Zone || map.BgName != s.Bg ||
            !(Vector3.DistanceSquared(feet, s.Location) <= 16f) || Math.Abs(feet.Y - s.Location.Y) > 2f ||
            !map.Collision.Mover.CanStandAt(feet)) return false;
        var height = Vector3.UnitY * 1.25f;
        return map.Collision.World.HasLineOfSight(feet + height, s.Location + height);
    }

    string? Inspect(Operation op, out Session? session)
    {
        session = null;
        if (!Enabled) return "disabled";
        var current = context.Current();
        if (current.OwnerId != op.OwnerId || current.CharacterId != op.CharacterId) return "character-changed";
        var owned = context.Runs.GetCharacter(op.OwnerId, op.CharacterId);
        var career = owned.Career;
        var here = context.Location();
        if (here.Territory is not (148 or 154) || here.ZonePending || here.DeathReturning ||
            here.InDuty || here.InCombat || here.Mounted) return "field-unavailable";
        if (owned.Run is not { } run || !ArtisanField.IsVisit(run) || run.JobId != "BTN" ||
            run.CharacterId != career.CharacterId || run.Id != career.ActiveRunId ||
            run.Id != current.ActiveRunId || run.DungeonId != $"field.{here.Territory}") return "not-visiting";
        if (career.SelectedJobId != "BTN" || current.SelectedJobId != "BTN" ||
            !context.Runs.CanVisitArtisanField(career, here.Territory) ||
            career.Progress.GetValueOrDefault("BTN") is not { Level: >= 1 } progress ||
            career.ClientInventory?.Get(InvContainers.Equipped, 0) is not { ItemId: Tool, Quantity: 1, Condition: > 0 } ||
            !context.Runs.ArtisanActions(op).Any(a => a.Id == 210)) return "tool-or-job";
        var view = field(career);
        if (view == null || view.TerritoryId != here.Territory || view.InCombat || view.QuestBattle != null ||
            view.Self is not { JobId: "BTN", Moving: false, Down: false, Health: > 0, Loading: false,
                Movement: "foot", Jump: null, MountId: 0, MountCall: null, MountCallCompletesAt: null } me ||
            me.Id != career.CharacterId) return "not-stationary";
        var feet = new Vector3((float)me.X, (float)me.Y, (float)me.Z);
        if (!(Vector3.DistanceSquared(feet, here.Feet) <= 0.01f)) return "position-changed";
        var area = map(here.Territory);
        var matches = Sites.Where(s => s.Zone == here.Territory && s.Bg == view.BgName &&
            Reachable(area, s, here.Feet)).Take(2).ToArray();
        if (matches.Length != 1) return "no-single-point";
        session = new(op.OwnerId, op.CharacterId, run.Id, progress.Level, matches[0]);
        return null;
    }

    JsonObject Dispatch(string op, Site s, int attempt = 0)
    {
        var request = new JsonObject { ["type"] = "gather-op", ["ctx"] = ++serial, ["op"] = op };
        if (op == "open")
        {
            request["point"] = s.Point;
            request["handler"] = s.Point;
            request["target"] = s.Key;
        }
        else
        {
            request["instance"] = s.Key;
            if (op == "select") { request["slot"] = 0; request["gatherRow"] = Row; }
            if (op == "retry") request["attempt"] = attempt;
        }
        return JsonSerializer.SerializeToNode(host.Handle(request))!.AsObject();
    }

    void Forget()
    {
        if (ticket is { } t) Dispatch("close", t.Session.Site);
        ticket = null;
    }
    static string Text(JsonNode? n) => n is JsonValue v && v.TryGetValue<string>(out var s) ? s : "";
    public object Handle(JsonObject message)
    {
        lock (gate)
        {
            var op = Text(message["op"]);
            var id = message["ctx"] is JsonValue v && long.TryParse(v.ToJsonString(), out var x) ? x : 0;
            object Answer(bool accepted, string? reason = null, JsonObject? r = null, Ticket? active = null) =>
                new { type = "gather-field-result", ctx = id, op, accepted, reason, practice = resolve is null,
                    ticket = active?.Id, retry = active?.Retry ?? false, point = active?.Session.Site.Point ?? r?["point"]?.GetValue<int>(),
                    attempt = r?["attempt"], remaining = r?["remaining"], item = accepted && op != "close" ? Item : 0,
                    qty = r?["qty"]?.GetValue<int>() ?? 0, loot = r?["loot"] };
            if (!Enabled) return Answer(false, "disabled");
            if (Text(message["type"]) != MessageType || op is not ("survey" or "pick" or "close" or "retry") ||
                message.Count != (op == "survey" ? 3 : 4) || id <= 0 ||
                op != "survey" && Text(message["ticket"]).Length != 32) return Answer(false, "bad-request");
            if (id <= lastContext) return Answer(false, "stale-context");
            lastContext = id;
            try
            {
                if (ticket is { } prior && context.UtcNow() >= prior.Until)
                {
                    Forget();
                    if (op != "survey") return Answer(false, "expired");
                }
                if (op != "survey" && (ticket == null || Text(message["ticket"]) != ticket.Id))
                    return Answer(false, "stale-ticket");
                var actor = context.Op("field-gather-check");
                if (ticket is { Session: var bound } && (actor.OwnerId != bound.Owner || actor.CharacterId != bound.Character))
                {
                    if (op != "survey") return Answer(false, "character-changed");
                    Forget();
                }
                if (op == "close") { Forget(); return Answer(true); }
                var error = Inspect(actor, out var now);
                if (error != null || now == null) return Answer(false, error ?? "field-unavailable");
                if (op == "survey")
                {
                    if (ticket != null) return Answer(false, "ticket-active");
                    ticket = new(now, Guid.NewGuid().ToString("N"), context.UtcNow().AddSeconds(45), 0);
                    var opened = Dispatch("open", now.Site);
                    if (opened["accepted"]?.GetValue<bool>() != true)
                    {
                        Forget();
                        return Answer(false, Text(opened["reason"]));
                    }
                    var count = opened["attempt"]!.GetValue<int>();
                    if (count is < 0 or >= Uses || opened["remaining"]!.GetValue<int>() != Uses - count)
                    {
                        Forget();
                        return Answer(false, "node-conflict");
                    }
                    ticket = ticket with { Attempt = count };
                    return Answer(true, r: opened, active: ticket);
                }
                if (ticket is not { } t || t.Session != now) return Answer(false, "session-changed");
                if ((op == "retry") != t.Retry) return Answer(false, "wrong-phase");
                if (resolve is null)
                {
                    Forget();
                    return Answer(true, "practice-only");
                }
                var r = Dispatch(t.Retry ? "retry" : "select", now.Site, t.Attempt + 1);
                if (r["accepted"]?.GetValue<bool>() == true)
                {
                    Forget();
                    return Answer(true, r: r);
                }
                var reason = Text(r["reason"]);
                if (reason is "inventory-full" or "stack-full")
                {
                    ticket = t with { Retry = true };
                    return Answer(false, reason, r, ticket);
                }
                Forget();
                return Answer(false, reason);
            }
            catch (RuleException ex) { Forget(); return Answer(false, ex.Code); }
        }
    }
}
