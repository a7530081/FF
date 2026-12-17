using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>Maps the existing saucer-op channel to the character ledger, without exposing credit or issuance inputs.</summary>
internal static class SaucerServiceHost
{
    private static string? Text(JsonNode? node) =>
        node is JsonValue v && v.TryGetValue<string>(out var text) ? text : null;

    private static long? Number(JsonNode? node)
    {
        if (node is not JsonValue v) return null;
        if (v.TryGetValue<long>(out var n)) return n;
        return v.TryGetValue<int>(out var i) ? i : null;
    }

    public static JsonObject Handle(GoldSaucerHost? host, RunService runs, Func<string, Operation> next,
        int territory, JsonObject m)
    {
        if (host is null || !GoldSaucerHost.SwitchOn) return GoldSaucerHost.Disabled(m);
        var op = Text(m["op"]);
        var ctx = Number(m["ctx"]);
        JsonObject Reply(string? reason) => new()
        {
            ["type"] = GoldSaucerHost.ResultType, ["ctx"] = ctx ?? 0L, ["op"] = op ?? "",
            ["accepted"] = reason == null, ["reason"] = reason
        };
        if (Text(m["type"]) != GoldSaucerHost.MessageType || (m["ctx"] != null && ctx == null) || op == null)
            return Reply("bad-message");
        if (op is not ("mgp-sync" or "mgp.exchange" or "mini.open" or "mini.reveal" or "mini.settle"))
            return host.Handle(m); // Existing triad-talk and weekly.matches are display-only.

        var arg = op switch
        {
            "mgp.exchange" => "quantity",
            "mini.reveal" => "cell",
            "mini.settle" => "line",
            _ => null
        };
        var ticket = op is "mini.reveal" or "mini.settle";
        foreach (var (key, _) in m)
            if (key is not ("type" or "ctx" or "op") && key != arg &&
                !(ticket && key == "id") && !(op != "mgp-sync" && key == "revision"))
                return Reply("bad-message");
        var revision = Number(m["revision"]);
        var id = Text(m["id"]);
        var n = arg == null ? 0L : Number(m[arg]);
        if (op != "mgp-sync" && revision is null or < 0 || n is null or < int.MinValue or > int.MaxValue ||
            (ticket && (id?.Length != 32 || !Guid.TryParseExact(id, "N", out _))))
            return Reply("bad-message");

        try
        {
            var operation = next("saucer-" + op);
            var view = op == "mgp-sync"
                ? runs.SaucerSync(operation)
                : runs.SaucerOperate(operation, territory, op, revision!.Value, (int)n.Value, id);
            if (op != "mgp-sync") runs.Flush();
            var r = Reply(null);
            r["item"] = GoldSaucerHost.MgpItem;
            r["balance"] = (long)view.Balance;
            r["gil"] = view.Gil;
            r["revision"] = view.Revision;
            // A balance read sees the live ledger even if a previous flush failed.
            // Only a modifying call which returned from Flush certifies durability.
            r["persisted"] = op != "mgp-sync";
            r["usedToday"] = view.UsedToday;
            r["unlocked"] = view.Unlocked;
            r["miniUnlocked"] = view.MiniUnlocked;
            if (view.Arcade != null) r["activeMachine"] = view.Arcade.Machine;
            r["id"] = view.TicketId;
            var cells = new JsonArray();
            foreach (var v in view.Cells) cells.Add(v);
            r["cells"] = cells;
            if (op == "mini.settle")
            {
                r["total"] = view.Total;
                r["payout"] = view.Payout;
            }
            return r;
        }
        catch (RuleException ex) { return Reply(ex.Code); }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        { return Reply("saucer-persistence-unconfirmed"); }
    }
}
