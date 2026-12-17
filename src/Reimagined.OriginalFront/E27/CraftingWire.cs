using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront.E27;

/// <summary>
/// E27 wire-crafting (製作), host entry point. Lane folder work/e27/lanes/wire-crafting (HOOKS.md, STATUS.md). Default off: the Bridge only
/// builds this host when the host process has OF_CRAFT=1 (the same switch name as the sys-crafting rules pack); otherwise every craft message
/// is answered by <see cref="Disabled"/>. The switch is never read from client data.
///
///   front -> rules  {"type":"craft-sync"}                                       -> {"type":"craft-state", enabled, attached, attempt, recipeId, phase}
///   front -> rules  {"type":"craft-op","ctx","op":"start","recipeId"}           -> {"type":"craft-result","ctx","op","accepted","reason","attempt","recipeId","phase","item","qty","hq","changed":[]}
///   front -> rules  {"type":"craft-op","ctx","op":"complete|cancel","attempt"}  -> same craft-result shape; complete carries the changed slots
///
/// The front sends craft-op only from a labelled TEST AID control-file command (e27_crafting_flow.py). No client crafting packet is decoded in
/// our docs (Synthesis window, craft actions, CraftingLog 109 layout: OPEN), so "complete" is a host-simulated normal-quality completion and
/// never a client success claim. Job, level, materials and the result come from the server-side port only; any client field such as
/// "success", "item", "qty", "craftType" or "level" is ignored.
///
/// OF_CRAFT_MANUAL=1 additionally selects the NQ TEST AID port. OF_DOH=1 adds the supplied stage-1 rows. Settlement is a single SaveStore mutation.
/// Begin/cancel reserve nothing. In-flight attempts are deliberately not resumed after host restart.
/// Attempt state lives in this host only (lost on restart: persistence OPEN). Slot objects use the inventory host's {c, s, item, qty, hq, cond, primary}.
/// </summary>
public interface ICraftingWirePort
{
    /// <summary>Validates recipe, current job/level and materials against the server's own state; changes nothing.</summary>
    CraftingWireBegin Begin(Operation operation, int recipeId);
    /// <summary>All or nothing: re-checks recipe, job, level and materials, then takes the materials and grants the result in one mutation.
    /// The same attemptKey twice never credits twice. The host has already checked that the operation is the character that started it.</summary>
    CraftingWireSettle Settle(Operation operation, int recipeId, string attemptKey);
    /// <summary>Ends a working attempt. Whether the original consumes anything on cancel is OPEN; null = cancelled.</summary>
    string? Cancel(Operation operation, int recipeId, string attemptKey);
}

public sealed record CraftingWireBegin(string? Reason, int Item, int Quantity);
public sealed record CraftingWireSettle(string? Reason, int Item, int Quantity, bool Hq, IReadOnlyList<SlotChange> Changed);

public sealed class CraftingWireHost(bool enabled, ICraftingWirePort? port, Func<string, Operation> op, Action<string> say)
{
    public const string Switch = "OF_CRAFT";
    private readonly string session = Guid.NewGuid().ToString("N");   // attempt keys never repeat across host restarts
    private long lastContext;
    private int nextAttempt;
    private int attempt, recipe, item, qty;
    private string phase = "idle";
    private string owner = "", character = "";   // the attempt belongs to the character that started it (one Bridge serves careers in turn)

    public bool Enabled => enabled;
    public bool Attached => port is not null;
    public string AttemptKey(int id) => $"craft/{session}/{id}";

    private static object Slot(SlotChange c) => new { c = c.Container, s = c.Slot, item = c.ItemId, qty = c.Quantity, hq = c.Hq, cond = c.Condition, primary = c.Primary };

    /// <summary>The answer when no host is attached (switch off): a refusal, so the front never waits.</summary>
    public static object Disabled(JsonObject m)
    {
        long ctx = 0; var name = "";
        try { ctx = (long?)m["ctx"] ?? 0; name = (string?)m["op"] ?? ""; } catch (Exception) { }
        return m["type"] is JsonValue tv && tv.TryGetValue<string>(out var t) && t == "craft-sync"
            ? new { type = "craft-state", enabled = false, attached = false, attempt = 0, recipeId = 0, phase = "idle", error = "crafting-disabled" }
            : Result(ctx, name, false, "crafting-disabled", 0, 0, "idle", 0, 0, false, []);
    }

    private static object Result(long ctx, string name, bool accepted, string? reason, int attempt, int recipeId, string phase, int item, int qty, bool hq,
        IReadOnlyList<SlotChange> changed) => new
    {
        type = "craft-result", ctx, op = name, accepted, reason, attempt, recipeId, phase, item, qty, hq, changed = changed.Select(Slot).ToArray()
    };

    private object State() => new { type = "craft-state", enabled, attached = Attached, attempt = phase == "working" ? attempt : 0, recipeId = phase == "working" ? recipe : 0, phase };

    /// <summary>craft-sync / craft-op. Returns null for any other type. Never throws.</summary>
    public object? Handle(JsonObject m)
    {
        var type = m["type"] is JsonValue tv && tv.TryGetValue<string>(out var t) ? t : null;
        if (type is not ("craft-sync" or "craft-op")) return null;
        if (!enabled) return Disabled(m);
        if (type == "craft-sync") return State();
        long ctx = 0; var name = "";
        try
        {
            ctx = (long?)m["ctx"] ?? 0; name = (string?)m["op"] ?? "";
            int I(string k) => (int?)m[k] ?? 0;
            object Refuse(string reason, int id = 0, int rid = 0)
            {
                say($"crafting: {name} refused: {reason}");
                return Result(ctx, name, false, reason, id, rid, phase, 0, 0, false, []);
            }
            // Gather/Craft front counters are per bridge. Legacy in-process tests without a bridge omit ctx entirely.
            if (m.ContainsKey("ctx") || lastContext > 0)
            {
                if (ctx <= lastContext) return Refuse("stale-context");
                lastContext = ctx;
            }
            if (name is not ("start" or "complete" or "cancel")) return Refuse("unknown-op");
            if (port is null) return Refuse("crafting-rules-not-attached");
            if (name == "start")
            {
                var rid = I("recipeId");
                if (nextAttempt == int.MaxValue) return Refuse("attempt-limit");
                if (rid <= 0) return Refuse("unknown-recipe", 0, rid);
                if (phase == "working") return Refuse("attempt-in-progress", attempt, recipe);
                var bop = op("craft-begin");
                var b = port.Begin(bop, rid);
                if (b.Reason is not null) return Refuse(b.Reason, 0, rid);
                attempt = ++nextAttempt; recipe = rid; item = b.Item; qty = b.Quantity; phase = "working"; owner = bop.OwnerId; character = bop.CharacterId;
                say($"crafting: attempt {attempt} started recipe {rid}");
                return Result(ctx, name, true, null, attempt, rid, phase, item, qty, false, []);
            }
            var id = I("attempt");
            var cop = op(name == "cancel" ? "craft-cancel" : "craft-settle");
            if (id <= 0 || id != attempt || cop.OwnerId != owner || cop.CharacterId != character) return Refuse("unknown-attempt", id);
            if (phase != "working") return Refuse("not-working", id, recipe);
            if (name == "cancel")
            {
                if (port.Cancel(cop, recipe, AttemptKey(id)) is { } why) return Refuse(why, id, recipe);
                phase = "cancelled";
                say($"crafting: attempt {id} cancelled");
                return Result(ctx, name, true, null, id, recipe, phase, item, qty, false, []);
            }
            var s = port.Settle(cop, recipe, AttemptKey(id));
            if (s.Reason is not null) return Refuse(s.Reason, id, recipe);     // the attempt stays working: nothing changed (port contract)
            phase = "completed";
            say($"crafting: attempt {id} completed recipe {recipe}: {s.Item} x{s.Quantity}{(s.Hq ? " HQ" : "")}");
            return Result(ctx, name, true, null, id, recipe, phase, s.Item, s.Quantity, s.Hq, s.Changed);
        }
        catch (Exception e)    // rules exception or a bad field type: always an answer
        {
            var code = e is RuleException r ? r.Code : "internal-error";
            say($"crafting: {name} failed: {code}");
            return Result(ctx, name, false, code, 0, 0, phase, 0, 0, false, []);
        }
    }
}
