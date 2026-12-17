using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed record CosmeticReply(long Ctx, string Op, bool Accepted, string? Reason, CosmeticView? View = null,
    CosmeticPreview? Preview = null, string? Token = null, object[]? Changed = null, object? Equipped = null)
{
    public string Type => "cosmetics-result";
}

internal sealed partial class CosmeticsActivity(ActivityContext context, CosmeticsCatalog catalog) : ILocalActivity
{
    public string MessageType => "cosmetics-op";
    private readonly object gate = new();
    private CosmeticQuote? pending;

    public static CosmeticsActivity? Attach(ActivityContext context)
    {
        if (!CosmeticFields.Enabled) return null;
        try { return new(context, context.Runs.LoadCosmetics(context.Project)); }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException or JsonException
                                    or RuleException or InvalidOperationException or ArgumentException)
        {
            context.Log($"Cosmetics disabled: {e.GetType().Name}");
            return null;
        }
    }

    public object Handle(JsonObject message)
    {
        lock (gate)
        {
            try
            {
                if (message is null || message.Count > 9) return new CosmeticReply(0, "", false, "cosmetics-message");
                return Dispatch(message);
            }
            catch (RuleException e) { return Reject(message, e.Code); }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException or JsonException
                                        or InvalidOperationException or ArgumentException or OverflowException or FormatException)
            {
                // An object holding duplicate keys can fail even a second lookup for "ctx".
                return new CosmeticReply(0, "", false, "cosmetics-unavailable");
            }
        }
    }

    private static string Read(JsonObject m, string field, int max = 20) =>
        m[field] is JsonValue v && v.TryGetValue<string>(out var s) && s.Length <= max ? s : string.Empty;

    private static int Number(JsonObject m, string field) =>
        m[field] is JsonValue v && v.TryGetValue<int>(out var n) ? n : -1;

    private static long Id(JsonObject m)
    {
        if (!m.ContainsKey("ctx")) return 0;
        if (m["ctx"] is JsonValue v && v.TryGetValue<long>(out var value)) return value;
        return Number(m, "ctx");
    }

    private static CosmeticReply Reject(JsonObject m, string reason) =>
        new(Math.Max(0, Id(m)), Read(m, "op"), false, reason);

    private CosmeticReply Dispatch(JsonObject m)
    {
        bool Only(params string[] keys) => m.All(k => k.Key is "type" or "op" or "ctx" || keys.Contains(k.Key));
        if (!CosmeticFields.Enabled) { pending = null; return Reject(m, "cosmetics-disabled"); }
        if (Read(m, "type") != MessageType || Id(m) < 0) return Reject(m, "cosmetics-message");
        var op = Read(m, "op");
        var actor = context.Op("cosmetics");
        if (pending != null && !pending.IsFor(actor)) pending = null;
        var id = Id(m);
        if (op == "status" && Only("slot"))
            return new(id, op, true, null, context.Runs.InspectCosmetic(catalog, actor, Number(m, "slot")));
        var here = context.Location();
        if (here.Territory <= 0 || here.InCombat || here.InDuty || here.Mounted || here.DeathReturning || here.ZonePending)
        {
            pending = null;
            return Reject(m, "cosmetics-busy");
        }
        if (op == "confirm" && Only("token"))
        {
            if (pending is not { } quote || Read(m, "token", 32) != quote.Token)
                return Reject(m, "cosmetics-invalid-quote");
            pending = null;
            var receipt = context.Runs.ConfirmCosmetic(quote, actor, here.Territory);
            return new(id, op, true, null, Changed: receipt.Changed.Select(CosmeticFields.Slot).ToArray(),
                Equipped: CosmeticFields.Equipped(receipt.Model));
        }
        if (op == "cancel" && Only("token"))
        {
            if (pending == null || Read(m, "token", 32) != pending.Token) return Reject(m, "cosmetics-invalid-quote");
            pending = null;
            return new(id, op, true, null);
        }
        if (op != "preview") return Reject(m, "cosmetics-message");
        pending = null;
        int slot = Number(m, "slot"), item = Number(m, "base");
        var action = Read(m, "action");
        CosmeticRequest? request = action switch
        {
            "project" when Only("action", "slot", "base", "container", "sourceSlot", "sourceItem") =>
                new(action, slot, item, Number(m, "container"), Number(m, "sourceSlot"), Number(m, "sourceItem")),
            "dye" when Only("action", "slot", "base", "channel", "stain") =>
                new(action, slot, item, Channel: Number(m, "channel"), Stain: Number(m, "stain")),
            "dispel" when Only("action", "slot", "base") => new(action, slot, item),
            _ => null
        };
        if (request == null) return Reject(m, "cosmetics-message");
        var proposed = context.Runs.PreviewCosmetic(catalog, actor, here.Territory, request);
        if (proposed.Preview.Blocked is { } why) return new(id, op, false, why, Preview: proposed.Preview);
        pending = proposed;
        return new(id, op, true, null, Preview: proposed.Preview, Token: proposed.Token);
    }
}
