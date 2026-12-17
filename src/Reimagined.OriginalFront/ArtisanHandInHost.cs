using System.Diagnostics;
using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Server;

namespace Reimagined.OriginalFront;

public sealed partial class ArtisanRouteGate
{
    private const string HandInPlanHash = "E113D852C0E9E9867CA942EF19659BE11A695D00DBA6D2516E2DB66DF821A326";
    private readonly Dictionary<int, ArtisanHandInHost.Plan> deliveries = [];

    private void AttachHandIns(ArtisanCatalog data, string project, TerritoryCatalog territories, Action<string> say)
    {
        var ids = ArtisanCatalog.RequestedHandIns();
        if (ids.Length == 0) return;
        try
        {
            var source = File.ReadAllText(Path.Combine(project, "work/codex/integration/artisan-front/handin-plans.json"))
                .ReplaceLineEndings("\n");
            if (Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(source))) != HandInPlanHash)
                throw new InvalidDataException("Unreviewed artisan exchange plan.");
            using var plan = JsonDocument.Parse(source);
            if (plan.RootElement.GetProperty("schema").GetInt32() != 1) throw new InvalidDataException();
            var rows = plan.RootElement.GetProperty("quests").EnumerateArray().ToDictionary(q => q.GetProperty("questId").GetInt32());
            foreach (var id in ids)
            {
                var row = rows[id];
                var hand = data.HandIns.Single(h => h.Quest.Id == id);
                var kind = row.GetProperty("tradeKind").GetString();
                if (row.GetProperty("kind").GetString() != "item-hand-over" || !hand.SupportsSingleExchange ||
                    row.GetProperty("class").GetString() != hand.Class.Job.Id ||
                    kind is not ("direct" or "slots-1" or "slots-3") || (kind == "slots-3") != (hand.SelectionSlots == 3))
                    throw new InvalidDataException();
                var steps = row.GetProperty("steps").EnumerateArray().ToArray();
                if (steps.Length != 2) throw new InvalidDataException();
                ArtisanHandInHost.Stop Parse(JsonElement step, int seq, int npc)
                {
                    int I(string key) => step.GetProperty(key).GetInt32();
                    var zone = I("territory"); var instance = I("instance");
                    var pos = step.GetProperty("position").EnumerateArray().Select(x => x.GetSingle()).ToArray();
                    var scenes = step.GetProperty("scenes").EnumerateArray().Select(x => x.GetInt32()).ToArray();
                    if (I("seq") != seq || I("npc") != npc || !territories.Maps.ContainsKey(zone) ||
                        step.GetProperty("op").GetString() != (seq == 0 ? "artisan-offer" : "artisan-select") ||
                        instance <= 0 || territories.Npcs.Find(zone, npc, instance) is not { } actor ||
                        pos.Length != 3 || !(Vector3.DistanceSquared(new(pos[0], pos[1], pos[2]), actor.Position) <= .0001f) ||
                        (seq == 0 ? scenes.Length is < 1 or > 2 : scenes.Length != 2)) throw new InvalidDataException();
                    return new(npc, instance, zone, actor.Position, scenes);
                }
                deliveries.Add(id, new(hand, Parse(steps[0], 0, hand.Quest.IssuerNpc), Parse(steps[1], 255, hand.Quest.ReceiverNpc)));
            }
            Catalog = data.WithHandIns(Catalog, ids);
            protectedIds.UnionWith(ids);
        }
        catch (Exception e) when (e is IOException or InvalidDataException or JsonException or InvalidOperationException
            or ArgumentException or UnauthorizedAccessException or KeyNotFoundException or FormatException)
        {
            deliveries.Clear();
            say("Artisan hand-ins unavailable: " + e.GetType().Name);
        }
    }

    public ArtisanHandInHost? CreateHandIns(RunService runs, Func<string> character, Func<int> zone,
        Func<Vector3?> feet, Func<long> tick, Func<float?>? facing = null) =>
        deliveries.Count == 0 ? null : new(runs, deliveries, character, zone, feet, tick, facing);
}

/// <summary>One ephemeral selection per host. Only the matching confirmation can exchange inventory.
/// All normal quest operations and unverified messages are excluded from these registered routes.</summary>
public sealed class ArtisanHandInHost : IQuestDelivery
{
    internal sealed record Stop(int Npc, int Instance, int Zone, Vector3 Position, int[] Scenes);
    internal sealed record Plan(ArtisanHandIn Hand, Stop Offer, Stop Report);
    private sealed record Pending(string Owner, string Character, int Quest, long Context, long Tick, long Started,
        Vector3 Position, float? Facing, ArtisanSelection[] Selection, string Proof);

    private readonly RunService runs;
    private readonly IReadOnlyDictionary<int, Plan> registered;
    private readonly Func<string> character;
    private readonly Func<int> zone;
    private readonly Func<Vector3?> feet;
    private readonly Func<long> tick;
    private readonly Func<float?>? facing;
    private readonly object sync = new();
    private readonly int[] configured;
    private Pending? pending;
    private long lastSelectionContext;

    internal ArtisanHandInHost(RunService runs, IReadOnlyDictionary<int, Plan> registered,
        Func<string> character, Func<int> zone, Func<Vector3?> feet, Func<long> tick, Func<float?>? facing)
    {
        this.runs = runs;
        this.registered = registered;
        this.character = character;
        this.zone = zone;
        this.feet = feet;
        this.tick = tick;
        this.facing = facing;
        configured = registered.Keys.Order().ToArray();
    }

    public void Invalidate()
    {
        lock (sync) pending = null;
    }

    /// <summary>A fresh trusted front starts its own request counter. An ordinary interruption
    /// clears only the pending selection and must retain the in-session replay check.</summary>
    public void ResetSession()
    {
        lock (sync)
        {
            pending = null;
            lastSelectionContext = 0;
        }
    }

    public bool BlocksGrant(int id) => registered.ContainsKey(id);

    public bool Handles(int id, string op)
    {
        if (op is not ("artisan-confirm" or "artisan-cancel")) Invalidate();
        return op.StartsWith("artisan-", StringComparison.Ordinal) || (op != "abandon" && registered.ContainsKey(id));
    }

    private static bool Number(JsonNode? node, int value) => node is JsonValue v && v.TryGetValue<int>(out var n) && n == value;
    private static bool Context(JsonNode? node, out long id)
    {
        id = 0;
        if (node is not JsonValue v) return false;
        if (v.TryGetValue<int>(out var small)) id = small;
        else if (!v.TryGetValue<long>(out id)) return false;
        return id > 0;
    }

    private static bool Selection(JsonNode? field, int count, out ArtisanSelection[] stacks)
    {
        stacks = [];
        if (field is not JsonArray list || list.Count != count) return false;
        var result = new List<ArtisanSelection>(count);
        foreach (var node in list)
        {
            if (node is not JsonObject { Count: 6 } slot || slot["hq"] is not JsonValue flag ||
                !flag.TryGetValue<bool>(out var hq)) return false;
            static bool Field(JsonObject s, string name, out int n)
            {
                n = -1;
                return s[name] is JsonValue v && v.TryGetValue<int>(out n) && n >= 0;
            }
            if (!Field(slot, "container", out var c) || !Field(slot, "slot", out var pos) ||
                !Field(slot, "itemId", out var item) || !Field(slot, "beforeCount", out var before) ||
                !Field(slot, "quantity", out var quantity)) return false;
            result.Add(new(c, pos, item, before, quantity, hq));
        }
        stacks = result.ToArray();
        return true;
    }

    public QuestOutcome Handle(Func<string, Operation> next, int id, string op, JsonObject m)
    {
        lock (sync)
        {
            var saved = pending;
            pending = null; // Each confirm, cancellation or malformed attempt consumes its pending context.
            QuestOutcome Reply(string? reason = null) => new(op, id, reason == null, reason, null, false, false, null, []);
            var offer = op == "artisan-offer"; var select = op == "artisan-select"; var cancel = op == "artisan-cancel";
            if ((!offer && !select && !cancel && op != "artisan-confirm") || !registered.TryGetValue(id, out var plan) ||
                !configured.SequenceEqual(ArtisanCatalog.RequestedHandIns())) return Reply("artisan-hand-in-disabled");
            var stop = offer ? plan.Offer : plan.Report;
            var scenes = select || cancel ? stop.Scenes[..1] : stop.Scenes;
            if (m.Count != (offer ? 10 : select || cancel ? 11 : 12) ||
                !Context(m["ctx"], out var ctx) || !Number(m["questId"], id) || !Number(m["seq"], offer ? 0 : 255) ||
                !Number(m["npc"], stop.Npc) || !Number(m["instance"], stop.Instance) ||
                !Number(m["result"], cancel ? 0 : 1) || !Number(m["scene"], scenes[^1]) ||
                m["scenes"] is not JsonArray history || history.Count != scenes.Length ||
                scenes.Where((s, i) => !Number(history[i], s)).Any() || zone() != stop.Zone ||
                feet() is not { } position || !(Vector3.DistanceSquared(stop.Position, position) <= 36f))
                return Reply("invalid-artisan-exchange-site");
            var operation = next(op);
            var now = tick();
            var direction = facing?.Invoke();
            if (operation.CharacterId != character() || now < 0 || facing != null && !(direction is float f && float.IsFinite(f)))
                return Reply("artisan-interaction-unavailable");
            if (offer) return runs.QuestAccept(operation, id, stop.Npc) with { Op = op };
            if (select)
            {
                if (ctx <= lastSelectionContext || !Selection(m["selection"], plan.Hand.SelectionSlots, out var stacks) ||
                    runs.ArtisanSelectionProof(operation, id, stop.Npc, stacks) is not { } proof)
                    return Reply("artisan-selection-required");
                lastSelectionContext = ctx;
                pending = new(operation.OwnerId, operation.CharacterId, id, ctx, now, Stopwatch.GetTimestamp(),
                    position, direction, stacks, proof);
                return Reply();
            }
            if (saved == null || !Context(m["selectionCtx"], out var token) || saved.Context != token || ctx <= token ||
                saved.Owner != operation.OwnerId || saved.Character != operation.CharacterId || saved.Quest != id ||
                now < saved.Tick || now - saved.Tick > 60 * CombatWorld.TicksPerSecond ||
                Stopwatch.GetElapsedTime(saved.Started) > TimeSpan.FromMinutes(1) ||
                !(Vector3.DistanceSquared(saved.Position, position) <= .0625f) ||
                saved.Facing is float angle && (direction is not float current ||
                    !(Math.Abs(Math.IEEERemainder(current - angle, Math.Tau)) <= .1)))
                return Reply("artisan-selection-expired");
            if (cancel) return Reply();
            var optional = plan.Hand.Quest.Rewards.OptionalItems;
            if (m["choice"] is not JsonValue choiceField || !choiceField.TryGetValue<int>(out var choice) ||
                (optional.Count == 0 ? choice != -1 : !((choice >= 0 && choice < optional.Count) || optional.Any(x => x.ItemId == choice))))
                return Reply("bad-reward-choice");
            if (runs.ArtisanSelectionProof(operation, id, stop.Npc, saved.Selection) != saved.Proof)
                return Reply("artisan-selection-stale");
            return runs.QuestArtisanHandIn(operation, id, stop.Npc, choice, saved.Selection) with { Op = op };
        }
    }
}
