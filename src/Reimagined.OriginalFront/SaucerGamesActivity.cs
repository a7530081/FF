using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed partial class SaucerGamesActivity : IPracticeActivity
{
    internal const string Switch = "OF_SAUCER_GAMES";
    private const string SaucerSwitch = "OF_SAUCER";
    public string MessageType => "saucer-games-op";
    private readonly ActivityContext context;
    private readonly Dictionary<int, Station> stations;
    private readonly object gate = new();
    private readonly Func<int[]> drawOrder;
    private Visit? visit;
    public bool InProgress { get { lock (gate) return visit != null; } }
    public void Moved(int territory, Vector3 feet)
    {
        lock (gate)
            if (visit != null && !visit.Table.Near(territory, feet)) visit = null;
    }
    public void ResetSession() { lock (gate) visit = null; }
    private readonly Action<string, int, int>? trace;

    private sealed record Reply(long ctx, string op, bool accepted, string? reason, object? data = null)
    {
        public string type => "saucer-games-result";
    }

    private sealed record Visit(string Owner, string Actor, Station Table, string Ticket, DateTimeOffset Last, Hand? Game);
    private static bool Enabled => Environment.GetEnvironmentVariable(SaucerSwitch) == "1" &&
                                   Environment.GetEnvironmentVariable(Switch) == "1";

    private SaucerGamesActivity(ActivityContext ctx, Dictionary<int, Station> stations, Func<int[]> drawOrder, Action<string, int, int>? trace = null)
    {
        context = ctx;
        this.stations = stations;
        this.drawOrder = drawOrder;
        this.trace = trace;
    }

    public static SaucerGamesActivity? Attach(ActivityContext context)
    {
        if (!Enabled) return null;
        try { return new(context, ReadStations(context.Project), Hand.Shuffle); }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException or
            JsonException or InvalidOperationException or KeyNotFoundException or FormatException or
            ArgumentException or OverflowException or IndexOutOfRangeException)
        {
            context.Log("saucer-games: station sources rejected (" + e.GetType().Name + ")");
            return null;
        }
    }

    private static long Number(JsonNode? node)
    {
        if (node is JsonValue v)
        {
            if (v.TryGetValue<long>(out var l)) return l;
            if (v.TryGetValue<int>(out var i)) return i;
        }
        return -1;
    }

    private static string Text(JsonNode? node) =>
        node is JsonValue v && v.TryGetValue<string>(out var s) && s is { Length: <= 32 } ? s : "";

    private static bool Allowed(string key, string op) => key switch
    {
        "type" or "op" or "ctx" => true,
        "placement" => op is "table.prepare" or "challenge.inspect",
        "ticket" => op is "table.start" or "table.discard" or "table.tsumo" or "table.leave",
        "tile" => op == "table.discard",
        "difficulty" => op == "challenge.inspect",
        "pool" => op == "gate.inspect",
        "rank" => op == "race.inspect",
        _ => false
    };

    public object Handle(JsonObject message)
    {
        lock (gate)
        {
            long ctx = 0;
            string op = "";
            try
            {
                if (message == null) return new Reply(ctx, op, false, "bad-message");
                long supplied = Number(message["ctx"]);
                ctx = Math.Max(0, supplied);
                op = Text(message["op"]);
                if (!Enabled) { visit = null; return new Reply(ctx, op, false, "saucer-games-disabled"); }
                if (supplied < 0 || op == "" || Text(message["type"]) != MessageType ||
                    message.Count > 5 || message.Any(pair => !Allowed(pair.Key, op)))
                    return new Reply(ctx, op, false, "bad-message");
                return Act(ctx, op, message);
            }
            catch (Exception ex) when (ex is not OutOfMemoryException)
            {
                // No paid state is owned here. A broken view or malformed event cancels only this practice.
                visit = null;
                context.Log("saucer-games: unavailable (" + ex.GetType().Name + ")");
                return new Reply(ctx, op, false, "saucer-games-unavailable");
            }
        }
    }

    private Reply Act(long ctx, string op, JsonObject msg)
    {
        Reply No(string reason) => new(ctx, op, false, reason);
        Reply Stop(string reason) { visit = null; return No(reason); }
        Reply Ok(object data) => new(ctx, op, true, null, data);

        if (op is not ("status" or "table.prepare" or "table.start" or "table.discard" or "table.tsumo" or
            "table.leave" or "challenge.inspect" or "fashion.inspect" or "minions.inspect" or "race.inspect" or "gate.inspect"))
            return No("unknown-operation");

        var actor = context.Current();
        var here = context.Location();
        var id = context.Op("saucer-games");
        if (string.IsNullOrWhiteSpace(id.OwnerId) || string.IsNullOrWhiteSpace(id.CharacterId) ||
            actor.OwnerId != id.OwnerId || actor.CharacterId != id.CharacterId)
            return Stop("character-changed");
        if (visit != null && (visit.Owner != actor.OwnerId || visit.Actor != actor.CharacterId))
            return Stop("character-changed");
        bool Completed(int quest) => here.CompletedQuests.Contains(quest) &&
            actor.ClientQuests?.Completed.Contains(quest) == true && actor.RewardedQuestIds.Contains(quest);
        if (!Completed(65970)) return Stop("saucer-locked");
        if (here.ZonePending || here.Mounted || here.InCombat || here.InDuty || here.DeathReturning ||
            actor.ActiveRunId != null || actor.ClientSaucer is { Arcade: not null } or { TicketId: not null })
            return Stop("saucer-busy");
        if (here.Territory is not (144 or 388) || !float.IsFinite(here.Feet.LengthSquared()))
            return Stop("wrong-location");

        var now = context.UtcNow();
        if (visit != null)
        {
            if (!Completed(68737)) return Stop("table-locked");
            if (!visit.Table.Near(here)) return Stop("left-table");
            if (now < visit.Last || now - visit.Last >= TimeSpan.FromMinutes(5)) return Stop("ticket-expired");
        }

        if (op == "status")
            return Ok(new
            {
                territory = here.Territory,
                tableUnlocked = Completed(68737),
                nearby = stations.Values.Where(s => s.Near(here)).Select(s => s.Describe()).ToArray(),
                practice = visit == null ? null : Snapshot(visit)
            });

        if (op.EndsWith(".inspect", StringComparison.Ordinal))
            return Inspect(ctx, op, actor, here, Completed(68617), msg);

        if (!Completed(68737)) return No("table-locked");
        if (op == "table.prepare")
        {
            if (visit != null) return No("already-seated");
            var table = FindStation(msg, here);
            if (table?.Table == null) return No("wrong-table");
            visit = new(actor.OwnerId, actor.CharacterId, table, Guid.NewGuid().ToString("N"), now, null);
            return Ok(Snapshot(visit));
        }

        var current = visit;
        if (current == null || Text(msg["ticket"]) != current.Ticket) return No("stale-ticket");
        if (op == "table.leave")
        {
            visit = null;
            return Ok(new { left = true });
        }

        var game = current.Game;
        if (op == "table.start")
        {
            if (game != null) return No("already-started");
            game = new Hand(drawOrder(), trace);
        }
        else
        {
            if (game == null) return No("not-started");
            if (game.Outcome != null) return No("hand-ended");
            if (op == "table.tsumo")
            {
                if (!game.Tsumo()) return No("no-self-draw");
            }
            else
            {
                long tile = Number(msg["tile"]);
                if (tile is < 0 or > 135 || !game.Discard((int)tile)) return No("illegal-discard");
            }
        }
        visit = current with { Game = game, Ticket = Guid.NewGuid().ToString("N"), Last = now };
        return Ok(Snapshot(visit));
    }

    private static object Snapshot(Visit current) => new
    {
        placement = current.Table.Placement,
        table = current.Table.Table,
        ticket = current.Ticket,
        phase = current.Game == null ? "confirm" : current.Game.Outcome == null ? "discard" : "ended",
        hand = current.Game?.View()
    };
}
