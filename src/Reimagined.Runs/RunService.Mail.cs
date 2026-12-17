namespace Reimagined.Runs;

/// <summary>A read-only mailbox view with the store reservations at the same revision.</summary>
public sealed record MailListing(List<MailLetter> Letters, int[] Mailbox, int[] InDelivery);

/// <summary>
/// 莫古利信箱 operations (lane adapt-mail, 改編; new file). Persistence: Career.ClientMail (HOOK: one property in State.cs). Every operation is a
/// receipted store.Mutate like the inventory and store operations; refusals are results, never exceptions. The bag is Career.ClientInventory.
/// </summary>
public sealed partial class RunService
{
    /// <summary>Addon 1808 (MEASURED, Addon_0_tc.exd): the category header used as the sender of system-side reward letters.</summary>
    public static readonly MailTextRef MailRewardHeader = new("Addon", 1808, "Column0", "特典與商城道具郵件");
    /// <summary>Addon 1809 (MEASURED): the system / administrator category header.</summary>
    public static readonly MailTextRef MailSystemHeader = new("Addon", 1809, "Column0", "遊戲管理員郵件");

    private static ClientMailState MailOf(Career c) => c.ClientMail ??= new ClientMailState();

    private MailOutcome MailResult(ClientMailState st, bool ok, string? reason, List<MailLog> logs, List<MailTaken>? taken = null, long gil = 0,
        List<SlotChange>? changed = null) =>
        new(ok, reason, logs, taken ?? [], gil, changed ?? [], MailRules.Status(st), st.Letters.Select(l => l.Id).ToList());

    private static List<SlotChange> MailDiff(Dictionary<(int, int), ItemStack> a, Dictionary<(int, int), ItemStack> b)
    {
        var res = new List<SlotChange>();
        foreach (var key in a.Keys.Union(b.Keys).OrderBy(k => k.Item1).ThenBy(k => k.Item2))
        {
            a.TryGetValue(key, out var x); b.TryGetValue(key, out var y);
            if (x is not null && y is not null && x.Same(y)) continue;
            res.Add(y is null ? new SlotChange(key.Item1, key.Item2, 0, 0, false, 0, true) : new SlotChange(key.Item1, key.Item2, y.ItemId, y.Quantity, y.Hq, y.Condition, true));
        }
        return res;
    }

    /// <summary>Store mailbox (ClientStoreState.Mailbox, E21) into undelivered reward letters (sender = Addon 1808 header). They wait for the
    /// Addon 1810 request as in the original (Addon 1811). Called by the request when the host enables it; the store list is emptied.
    /// StoreBuy checks unclaimed store attachments in both pending and delivered letters.</summary>
    private static List<MailLog> AbsorbStoreMail(Career career, ClientMailState st, long now)
    {
        var sm = career.ClientStore?.Mailbox;
        if (sm is null || sm.Count == 0) return [];
        var items = sm.Select(i => (i, 1, false)).ToList();
        var key = $"store/absorb/{st.NextId}";
        var (reason, logs, _) = MailRules.Deliver(st, new MailDelivery("store", key, MailCategory.Reward, items, 0, "", MailRewardHeader, null, null, WaitForRequest: true), now);
        if (reason is null) sm.Clear();
        return logs;
    }

    public MailOutcome MailSync(Operation operation, bool absorbStore, long now) => store.Mutate(operation,
        new { kind = "mail-sync", operation.CharacterId, absorbStore }, state =>
        {
            var career = Own(state, operation); var st = MailOf(career);
            var logs = absorbStore ? AbsorbStoreMail(career, st, now) : [];
            return MailResult(st, true, null, logs);
        });

    public MailOutcome MailDeliver(Operation operation, MailDelivery d, long now) => store.Mutate(operation,
        new { kind = "mail-deliver", operation.CharacterId, d.Source, d.Key }, state =>
        {
            var career = Own(state, operation); var st = MailOf(career);
            if (items is not null && d.Items.Any(i => items.Find(i.ItemId) is null)) return MailResult(st, false, "unknown-item", [new(MailRules.LogCannotOperate, [])]);
            var (reason, logs, _) = MailRules.Deliver(st, d, now);
            return MailResult(st, reason is null, reason, logs);
        });

    /// <summary>Client 352 (Addon 1810). take = also take every attachment that fits (interim while the letter list packets are OPEN).</summary>
    public MailOutcome MailRequest(Operation operation, bool absorbStore, bool take, long now) => store.Mutate(operation,
        new { kind = "mail-request", operation.CharacterId, absorbStore, take }, state =>
        {
            var career = Own(state, operation); var st = MailOf(career);
            var logs = absorbStore ? AbsorbStoreMail(career, st, now) : [];
            var (moved, flowLogs) = MailRules.Request(st);
            logs.AddRange(flowLogs);
            if (!take) return MailResult(st, true, moved > 0 ? null : "nothing-pending", logs);
            return TakeIn(career, st, 0, logs);
        });

    public MailOutcome MailView(Operation operation, long id) => store.Mutate(operation, new { kind = "mail-view", operation.CharacterId, id }, state =>
    {
        var st = MailOf(Own(state, operation));
        var why = MailRules.View(st, id);
        return MailResult(st, why is null, why, why is null ? [] : [new(MailRules.LogCannotView, [])]);
    });

    public MailOutcome MailTake(Operation operation, long id) => store.Mutate(operation, new { kind = "mail-take", operation.CharacterId, id }, state =>
    {
        var career = Own(state, operation);
        return TakeIn(career, MailOf(career), id, []);
    });

    private MailOutcome TakeIn(Career career, ClientMailState st, long id, List<MailLog> logs)
    {
        var rules = ItemRules();
        var inv = InventoryOf(career, rules, []);
        var before = inv.Flatten();
        var (taken, gil, tlogs, reason) = MailRules.Take(rules, inv, st, id);
        logs.AddRange(tlogs);
        career.Gil = inv.Gil;
        var changed = MailDiff(before, inv.Flatten());
        return MailResult(st, reason is null, reason, logs, taken, gil, changed);
    }

    public MailOutcome MailDelete(Operation operation, long id) => store.Mutate(operation, new { kind = "mail-delete", operation.CharacterId, id }, state =>
    {
        var st = MailOf(Own(state, operation));
        var (_, logs, reason) = MailRules.Delete(st, id);
        return MailResult(st, reason is null, reason, logs);
    });

    /// <summary>The host uses one read for both displayed letters and ownership changes after absorption or a partial claim.</summary>
    public MailListing MailList(Operation operation) => store.Read(state =>
    {
        var c = Own(state, operation);
        return new MailListing(c.ClientMail?.Letters.ToList() ?? [], c.ClientStore?.Mailbox.ToArray() ?? [], StoreInDelivery(c).Order().ToArray());
    });

    /// <summary>Read-only view of the mailbox (host log / chat list; the client list packets are OPEN).</summary>
    public List<MailLetter> MailLetters(Operation operation) => store.Read(state =>
        Own(state, operation).ClientMail?.Letters.ToList() ?? []);

    /// <summary>Undelivered letters (Pending), read-only.</summary>
    public List<MailLetter> MailPending(Operation operation) => store.Read(state =>
        Own(state, operation).ClientMail?.Pending.ToList() ?? []);
}
