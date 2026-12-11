using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>
/// Rules-side adapter between the Python protocol front (work/original-client-run/event_flow.py) and the quest log / shops of RunService.Quests.cs.
/// It only builds the JSON-line messages and never touches sockets. The contract is documented in work/lane-events/PATCH.md:
///
///   front -> rules  {"type":"quest-sync"}                                   -> {"type":"quest-state", active[], completed[], attuned[], level, jobId}
///   front -> rules  {"type":"quest-op","ctx","op":"accept|talk|complete","questId","npc","choice"}   -> {"type":"quest-result","ctx",...}
///   front -> rules  {"type":"shop-op","ctx","op":"buy|sell","shopId","index","qty"}                  -> {"type":"shop-result","ctx",...}
///   front -> rules  {"type":"aetheryte-op","ctx","op":"attune","id"}                                -> {"type":"aetheryte-result","ctx",...}
///   front -> rules  {"type":"quest-grant","quests":[..]}  (test aid)                                 -> {"type":"quest-state", ...}
///   rules -> front  {"type":"quest-update","entry":{..}}  after an enemy-defeated that moved a counter
///
/// Entry = {slot, quest, seq, flags, acceptJob, vars:[6 bytes], counters:{UI8AL:n}}. Refusals are accepted:false results with a reason, never exceptions.
/// </summary>
public sealed class QuestHost(RunService runs, Func<string, Operation> op, Action<string> say)
{
    private readonly HashSet<string> killKeys = new(StringComparer.Ordinal);

    private static object Slot(SlotChange c) => new { c = c.Container, s = c.Slot, item = c.ItemId, qty = c.Quantity, hq = c.Hq, cond = c.Condition, primary = c.Primary };
    private static object Entry(QuestEntry e) => new { slot = e.Slot, quest = e.Quest, seq = e.Seq, flags = e.Flags, acceptJob = e.AcceptJob, vars = e.Vars, counters = e.Counters };

    private static object State(QuestSnapshot s) => new
    {
        type = "quest-state", active = s.Active.Select(Entry).ToArray(), completed = s.Completed, attuned = s.Attuned, level = s.Level, job = s.Job, jobId = s.JobId
    };

    public object Sync()
    {
        try { return State(runs.GetQuestSnapshot(op("quest-sync"))); }
        catch (Exception e) { var code = Code(e); say("quests: sync failed: " + code); return EmptyState(code); }
    }

    private static string Code(Exception e) => e is RuleException r ? r.Code : "internal-error";

    /// <summary>The answer when the rules host has no quest data attached (data files not copied, OF_NO_QUESTS=1): an empty log, so the front still builds its NPC flow.</summary>
    public static object EmptyState(string? error = null) => error is null
        ? new { type = "quest-state", active = Array.Empty<object>(), completed = Array.Empty<int>(), attuned = Array.Empty<int>(), level = 1, job = "", jobId = 0 }
        : new { type = "quest-state", active = Array.Empty<object>(), completed = Array.Empty<int>(), attuned = Array.Empty<int>(), level = 1, job = "", jobId = 0, error };

    /// <summary>The refusal for quest-op / shop-op / aetheryte-op when no quest data is attached, so the client never waits inside an open event.</summary>
    public static object? NotAttached(JsonObject m)
    {
        var ctx = (long?)m["ctx"] ?? 0;
        return (string?)m["type"] switch
        {
            "quest-op" => new { type = "quest-result", ctx, op = (string?)m["op"] ?? "", questId = (int?)m["questId"] ?? 0, accepted = false, reason = "quests-not-attached" },
            "shop-op" => new { type = "shop-result", ctx, op = (string?)m["op"] ?? "", accepted = false, reason = "quests-not-attached", shopId = (int?)m["shopId"] ?? 0, item = 0, qty = (int?)m["qty"] ?? 0, total = 0L, changed = Array.Empty<object>(), gil = 0L },
            "aetheryte-op" => new { type = "aetheryte-result", ctx, accepted = false, reason = "quests-not-attached", newlyAttuned = false, id = (int?)m["id"] ?? 0 },
            _ => null
        };
    }

    /// <summary>Handles quest-op, shop-op, aetheryte-op and quest-grant. Returns the answer message, or null for an unknown type.</summary>
    public object? Handle(JsonObject m)
    {
        var type = (string?)m["type"] ?? "";
        long ctx = 0; var name = "";
        int I(string k) => (int?)m[k] ?? 0;
        try
        {
            ctx = (long?)m["ctx"] ?? 0; name = (string?)m["op"] ?? "";
            switch (type)
            {
                case "quest-op":
                {
                    var q = I("questId"); var npc = I("npc");
                    var o = name switch
                    {
                        "accept" => runs.QuestAccept(op("quest-accept"), q, npc),
                        "talk" => runs.QuestTalk(op("quest-talk"), q, npc),
                        "complete" => runs.QuestComplete(op("quest-complete"), q, npc, I("choice")),
                        _ => new QuestOutcome(name, q, false, "unknown-op", null, false, false, null, [])
                    };
                    if (!o.Accepted) say($"quests: {name} {q} refused: {o.Reason}");
                    return QuestResult(ctx, o);
                }
                case "shop-op":
                {
                    var o = name == "buy" ? runs.ShopBuy(op("shop-buy"), I("shopId"), I("index"), I("qty")) : name == "sell" ? runs.ShopSell(op("shop-sell"), I("shopId"), I("index"), I("qty"))
                        : new ShopOutcome(name, false, "unknown-op", I("shopId"), 0, I("qty"), 0, [], 0, []);
                    foreach (var n in o.Notes) say("shops: " + n);
                    if (!o.Accepted) say($"shops: {name} refused: {o.Reason}");
                    return new { type = "shop-result", ctx, op = o.Op, accepted = o.Accepted, reason = o.Reason, shopId = o.ShopId, item = o.Item, qty = o.Qty, total = o.Total, changed = o.Changed.Select(Slot).ToArray(), gil = o.GilAfter };
                }
                case "aetheryte-op":
                {
                    var o = runs.AetheryteAttune(op("aetheryte"), I("id"));
                    return new { type = "aetheryte-result", ctx, accepted = o.Accepted, reason = o.Reason, newlyAttuned = o.NewlyAttuned, id = o.Id };
                }
                case "quest-grant":
                {
                    var ids = (m["quests"] as JsonArray)?.Select(x => (int)x!).ToList() ?? [];
                    say($"quests: TEST AID grant {string.Join(",", ids)}");
                    return State(runs.QuestGrant(op("quest-grant"), ids));
                }
            }
        }
        catch (Exception e)    // a rules exception or anything else (bad field type): always an answer, so the client never waits inside an open event
        {
            var code = Code(e);
            say($"quests: {type}/{name} failed: {code}");
            int Safe(string k) { try { return (int?)m[k] ?? 0; } catch (Exception) { return 0; } }
            return type switch
            {
                "quest-op" => new { type = "quest-result", ctx, op = name, questId = Safe("questId"), accepted = false, reason = code },
                "shop-op" => new { type = "shop-result", ctx, op = name, accepted = false, reason = code, shopId = Safe("shopId"), item = 0, qty = Safe("qty"), total = 0L, changed = Array.Empty<object>(), gil = 0L },
                "aetheryte-op" => new { type = "aetheryte-result", ctx, accepted = false, reason = code, newlyAttuned = false, id = Safe("id") },
                _ => (object)new { type = "quest-state", error = code }
            };
        }
        return null;
    }

    private static object QuestResult(long ctx, QuestOutcome o)
    {
        object? reward = null;
        if (o.Reward is { } r)
        {
            var drops = r.Items.Select(i => new { item = i.ItemId, qty = i.Count }).ToArray();
            reward = new
            {
                exp = r.Exp, gil = r.Gil, items = drops,
                loot = new { type = "inv-loot", source = "quest", bnpcName = 0, accepted = true, reason = (string?)null, drops, changed = r.Changed.Select(Slot).ToArray(), itemLevel = 0, gil = r.GilAfter }
            };
        }
        return new
        {
            type = "quest-result", ctx, op = o.Op, questId = o.QuestId, accepted = o.Accepted, reason = o.Reason, slot = o.Slot,
            entry = o.Entry is { } e ? Entry(e) : null, cleared = o.Cleared, completeFlag = o.CompleteFlag, reward
        };
    }

    /// <summary>An enemy was defeated: credit the counters of every active quest that lists its BNpcName. At most once per kill key. One quest-update per changed quest.</summary>
    public List<object> OnEnemyDefeated(int bnpcNameId, string killKey)
    {
        var res = new List<object>();
        if (!killKeys.Add(killKey)) return res;
        try { foreach (var e in runs.QuestKill(op("quest-kill"), bnpcNameId)) res.Add(new { type = "quest-update", entry = Entry(e) }); }
        catch (Exception e) { say($"quests: kill credit failed: {Code(e)}"); }
        return res;
    }
}
