using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>
/// 莫古利信箱 (改編, lane adapt-mail; new file). Rules-side adapter between the Python front (adapt_mail.py) and RunService.Mail.cs. It only builds
/// JSON-line messages; the Bridge emits them. Switches are read by the caller (Program.cs HOOK): OF_ADAPT_MAIL (every message below),
/// OF_ADAPT_MAIL_STORE (store mailbox -> letters), OF_ADAPT_MAIL_COMPANION (duty coffer overflow -> companion letter).
///
///   front -> rules {"type":"mail-op","ctx":n,"op":"sync"}                       -> mail-result (status + letters)
///   front -> rules {"type":"mail-op","ctx":n,"op":"request","take":bool}        client 352 / Addon 1810: pending -> mailbox (+ take all)
///   front -> rules {"type":"mail-op","ctx":n,"op":"view","id":n}
///   front -> rules {"type":"mail-op","ctx":n,"op":"take","id":n}                id 0 = 領取全部 (Addon 430)
///   front -> rules {"type":"mail-op","ctx":n,"op":"delete","id":n}              id 0 = every read letter without attachments
///   rules -> front {"type":"mail-result","ctx","op","accepted","reason","logs":[{row,params}],"changed":[slot],"taken":[..],"gil","status",
///                   "letters":[..]}
/// Slot objects are the InventoryHost shape {c, s, item, qty, hq, cond, primary}. Refusals are results, never exceptions.
/// </summary>
public sealed class MailHost(RunService runs, Func<string, Operation> op, Action<string> say, bool absorbStore = false, Func<long>? clock = null)
{
    private long Now() => (clock ?? (() => DateTimeOffset.UtcNow.ToUnixTimeSeconds()))();

    private static object Slot(SlotChange c) => new { c = c.Container, s = c.Slot, item = c.ItemId, qty = c.Quantity, hq = c.Hq, cond = c.Condition, primary = c.Primary };

    private static object Ref(MailTextRef? r) => r is null ? null! : new { sheet = r.Sheet, row = r.Row, column = r.Column, text = r.Text };

    private static object Letter(MailLetter l) => new
    {
        id = l.Id, category = l.Category.ToString().ToLowerInvariant(), source = l.Source, key = l.SourceKey, sender = l.SenderName, senderRef = Ref(l.SenderRef),
        subject = Ref(l.Subject), body = l.Body.Select(Ref).ToArray(), read = l.Read, created = l.CreatedUnix, gil = l.Gil, gilTaken = l.GilTaken,
        items = l.Items.Select(a => new { item = a.ItemId, qty = a.Quantity, hq = a.Hq, taken = a.Taken }).ToArray()
    };

    private object Result(long ctx, string name, MailOutcome r, bool letters = false)
    {
        var listing = letters ? runs.MailList(op("mail-list")) : null;
        return new
        {
            type = "mail-result", ctx, op = name, accepted = r.Accepted, reason = r.Reason,
            logs = r.Logs.Select(x => new { row = x.Row, @params = x.Params }).ToArray(),
            changed = r.Changed.Select(Slot).ToArray(),
            taken = r.Taken.Select(t => new { letter = t.LetterId, item = t.ItemId, qty = t.Quantity, hq = t.Hq }).ToArray(),
            gil = r.GilTaken,
            status = new { unread = r.Status.Unread, reward = r.Status.Reward, system = r.Status.System, pending = r.Status.Pending,
                rewardMax = r.Status.RewardMax, systemMax = r.Status.SystemMax },
            letters = listing?.Letters.Select(Letter).ToArray(),
            storeDelivery = listing is null ? null : new { mailbox = listing.Mailbox, inDelivery = listing.InDelivery }
        };
    }

    /// <summary>A refused sync (a passive client 351 request) prints nothing; other refusals print LogMessage 370.</summary>
    private static object Refused(long ctx, string name, string reason) => new
    {
        type = "mail-result", ctx, op = name, accepted = false, reason,
        logs = new[] { new { row = MailRules.LogCannotOperate, @params = Array.Empty<int>() } }.Take(name == "sync" ? 0 : 1).ToArray(),
        changed = Array.Empty<object>(), taken = Array.Empty<object>(), gil = 0L, status = (object?)null, letters = (object?)null
    };

    // Parsed wire numbers are JsonElements. Direct callers can also supply an Int32 JsonValue.
    private static bool ReadNumber(JsonNode? node, out long number)
    {
        number = 0;
        if (node is not JsonValue value) return false;
        if (value.TryGetValue(out number)) return true;
        if (!value.TryGetValue<int>(out var small)) return false;
        number = small;
        return true;
    }

    public object Handle(JsonObject m)
    {
        var ctx = 0L;
        var name = m["op"] is JsonValue code && code.TryGetValue<string>(out var word) ? word : "";
        if (m.TryGetPropertyValue("ctx", out var context) && !ReadNumber(context, out ctx))
            return Refused(0, name, "bad-context");
        // Only an explicit integer 0 requests a bulk action. Missing or malformed IDs must never mean "all".
        var id = 0L;
        if (name is "view" or "take" or "delete" && (!ReadNumber(m["id"], out id) || id < 0 || (name == "view" && id == 0)))
            return Refused(ctx, name, "bad-letter-id");
        try
        {
            switch (name)
            {
                // Passive sync leaves the queue in place. An explicit request moves the purchases into reward letters,
                // whose unclaimed attachments still block a duplicate order.
                case "sync": return Result(ctx, name, runs.MailSync(op("mail-sync"), false, Now()), letters: true);
                case "request":
                {
                    var take = false;
                    if (m.TryGetPropertyValue("take", out var flag) && (flag is not JsonValue b || !b.TryGetValue(out take)))
                        return Refused(ctx, name, "bad-take");
                    var r = runs.MailRequest(op("mail-request"), absorbStore, take, Now());
                    say($"mail: request -> {r.Taken.Count} item(s), {r.GilTaken} gil, pending {r.Status.Pending}");
                    return Result(ctx, name, r, letters: true);
                }
                case "view": return Result(ctx, name, runs.MailView(op("mail-view"), id), letters: true);
                case "take":
                {
                    var r = runs.MailTake(op("mail-take"), id);
                    say($"mail: take {id} -> {r.Taken.Count} item(s), {r.GilTaken} gil{(r.Reason is null ? "" : ", " + r.Reason)}");
                    return Result(ctx, name, r, letters: true);
                }
                case "delete": return Result(ctx, name, runs.MailDelete(op("mail-delete"), id), letters: true);
                default: return Refused(ctx, name, "unknown-op");
            }
        }
        catch (RuleException e) { say("mail: " + name + " failed: " + e.Code); return Refused(ctx, name, e.Code); }
    }

    /// <summary>Rules-side delivery (quest / duty / companion / market / system sources). Returns the mail-result to emit (op "deliver").</summary>
    public object Deliver(MailDelivery d)
    {
        try
        {
            var r = runs.MailDeliver(op("mail-deliver"), d, Now());
            say($"mail: deliver {d.Source} {d.Key} -> {(r.Accepted ? "accepted" : r.Reason)} (pending {r.Status.Pending})");
            return Result(0, "deliver", r);
        }
        catch (RuleException e) { say("mail: deliver failed: " + e.Code); return Refused(0, "deliver", e.Code); }
    }

    /// <summary>改編 companion letter: a duty coffer item that did not fit the bag, forwarded by the recruited party after the clear. No TC letter
    /// text exists for this (DESIGN.md gap G3), so the letter carries the Addon 1808 header and the duty name (ContentFinderCondition, TC verbatim)
    /// as subject only. OF_ADAPT_MAIL_COMPANION=1 at the caller.</summary>
    public object CofferOverflow(int cfc, string dutyName, string key, int itemId, int qty = 1) =>
        Deliver(new MailDelivery("companion", "companion/" + key, MailCategory.Reward, [(itemId, qty, false)], 0, "", RunService.MailRewardHeader,
            new MailTextRef("ContentFinderCondition", cfc, "Name", dutyName)));
}
