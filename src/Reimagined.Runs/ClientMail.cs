namespace Reimagined.Runs;

/// <summary>
/// 莫古利信箱 (Moogle mail) adapted for the single-player route (lane adapt-mail, 改編; new file). No player-to-player mail: letters come from the
/// system and from NPC-side sources only (store purchases, quest / duty deliveries, companions after a clear, market proceeds when a market lane
/// defines them). ENGINEERING ONLY: nothing here ran in the client, and the client's own mail list is not fed (its server packets are OPEN).
///
/// Sources (TC sheets, MEASURED by row): capacities Addon 437 (system letters, at most 10), Addon 438 (gift / store letters, at most 20);
/// 80 % warning Addon 1867 / LogMessage 3903; full LogMessage 3902; category names Addon 1808 (特典與商城道具郵件) and 1809 (遊戲管理員郵件);
/// take lines LogMessage 27 (item, qty) / 28 (gil); delete LogMessage 26, refusals 377 (items left) / 378 (gil left) / 678 (unique owned);
/// request undelivered items Addon 1810 / 1811 (client opcode 352, MEASURED-static work/lane-store-re/findings.md Q6).
/// implementation_choice (no local source): 5 item attachments per letter (INFERRED from the REF 48-byte attachment block of the Sapphire 5.x
/// letter entry = 5 x (item u32, qty u32) + gil u64), partial take per attachment (the existing store claim), bag-full row LogMessage 1473,
/// undelivered letters wait in Pending without limit (Addon 1811 "請求配發未配送的道具").
/// </summary>
public enum MailCategory { Friend = 0, Reward = 1, System = 2 }

public sealed class MailAttachment
{
    public int ItemId { get; set; }
    public int Quantity { get; set; } = 1;
    public bool Hq { get; set; }
    public bool Taken { get; set; }
}

/// <summary>A TC text reference (sheet + row + column). Only references are stored; no prose is written by this lane.</summary>
public sealed record MailTextRef(string Sheet, int Row, string Column, string Text);

public sealed class MailLetter
{
    public long Id { get; set; }
    public MailCategory Category { get; set; } = MailCategory.Reward;
    /// <summary>store | quest | duty | companion | market | system</summary>
    public string Source { get; set; } = "system";
    public string SourceKey { get; set; } = "";
    /// <summary>Sender text verbatim from a TC row (SenderRef names it). Empty = the category header only (Addon 1808 / 1809).</summary>
    public string SenderName { get; set; } = "";
    public MailTextRef? SenderRef { get; set; }
    /// <summary>Subject: a TC name row (quest name, duty name, item name) or null. Never new prose.</summary>
    public MailTextRef? Subject { get; set; }
    /// <summary>Body rows from TC text only. Empty when no suitable row exists (gap recorded in DESIGN.md).</summary>
    public List<MailTextRef> Body { get; set; } = [];
    public List<MailAttachment> Items { get; set; } = [];
    public long Gil { get; set; }
    public bool GilTaken { get; set; }
    public bool Read { get; set; }
    public long CreatedUnix { get; set; }

    public bool HasItemsLeft => Items.Any(a => !a.Taken);
    public bool HasGilLeft => Gil > 0 && !GilTaken;
}

/// <summary>Per character mailbox (Career.ClientMail, HOOK in State.cs). Persisted with the save.</summary>
public sealed class ClientMailState
{
    public long NextId { get; set; } = 1;
    public List<MailLetter> Letters { get; set; } = [];
    /// <summary>Undelivered letters (category full, or store items waiting for the Addon 1810 request).</summary>
    public List<MailLetter> Pending { get; set; } = [];
    /// <summary>Source keys already accepted (bounded, newest kept) so one event never mails twice.</summary>
    public List<string> Keys { get; set; } = [];
}

/// <summary>One delivery request. Items over the per-letter limit are split into several letters with the same header.</summary>
public sealed record MailDelivery(string Source, string Key, MailCategory Category, IReadOnlyList<(int ItemId, int Quantity, bool Hq)> Items, long Gil,
    string SenderName = "", MailTextRef? SenderRef = null, MailTextRef? Subject = null, IReadOnlyList<MailTextRef>? Body = null, bool WaitForRequest = false);

public sealed record MailLog(int Row, int[] Params);
public sealed record MailTaken(long LetterId, int ItemId, int Quantity, bool Hq);
public sealed record MailStatus(int Unread, int Reward, int System, int Friend, int Pending, int RewardMax, int SystemMax);
public sealed record MailOutcome(bool Accepted, string? Reason, List<MailLog> Logs, List<MailTaken> Taken, long GilTaken, List<SlotChange> Changed,
    MailStatus Status, List<long> Letters);

public static class MailRules
{
    public const int RewardMax = 20;          // Addon 438
    public const int SystemMax = 10;          // Addon 437
    public const int ItemsPerLetter = 5;      // INFERRED (REF layout), implementation_choice
    public const int KeyMemory = 1024;
    public const int LogDeleted = 26, LogTookItem = 27, LogTookGil = 28, LogCannotView = 482, LogCannotDelete = 376, LogItemsLeft = 377,
        LogGilLeft = 378, LogUniqueOwned = 678, LogFull = 3902, LogNearlyFull = 3903, LogBagFull = 1473, LogCannotOperate = 370;

    public static int Max(MailCategory c) => c switch { MailCategory.Reward => RewardMax, MailCategory.System => SystemMax, _ => 0 };

    public static MailStatus Status(ClientMailState st) => new(st.Letters.Count(l => !l.Read), Count(st, MailCategory.Reward), Count(st, MailCategory.System),
        Count(st, MailCategory.Friend), st.Pending.Count, RewardMax, SystemMax);

    private static int Count(ClientMailState st, MailCategory c) => st.Letters.Count(l => l.Category == c);

    private static void Remember(ClientMailState st, string key)
    {
        st.Keys.Add(key);
        if (st.Keys.Count > KeyMemory) st.Keys.RemoveRange(0, st.Keys.Count - KeyMemory);
    }

    /// <summary>Accept a delivery into Pending (split by ItemsPerLetter), then flow what fits unless WaitForRequest. A known key is refused.</summary>
    public static (string? Reason, List<MailLog> Logs, List<long> Ids) Deliver(ClientMailState st, MailDelivery d, long now)
    {
        var logs = new List<MailLog>();
        if (string.IsNullOrEmpty(d.Key)) return ("no-key", logs, []);
        if (st.Keys.Contains(d.Key)) return ("duplicate", logs, []);
        if (d.Category == MailCategory.Friend) return ("friend-mail-not-supported", logs, []);
        if (d.Items.Any(i => i.ItemId <= 0 || i.Quantity <= 0) || d.Gil < 0) return ("bad-attachment", logs, []);
        if (d.Items.Count == 0 && d.Gil == 0) return ("empty-letter", logs, []);
        var chunks = d.Items.Chunk(ItemsPerLetter).Select(c => c.ToList()).ToList();
        if (chunks.Count == 0) chunks.Add([]);
        var ids = new List<long>();
        for (var i = 0; i < chunks.Count; i++)
        {
            var l = new MailLetter
            {
                Id = st.NextId++, Category = d.Category, Source = d.Source, SourceKey = chunks.Count == 1 ? d.Key : $"{d.Key}#{i + 1}",
                SenderName = d.SenderName, SenderRef = d.SenderRef, Subject = d.Subject, Body = (d.Body ?? []).ToList(),
                Items = chunks[i].Select(x => new MailAttachment { ItemId = x.ItemId, Quantity = x.Quantity, Hq = x.Hq }).ToList(),
                Gil = i == 0 ? d.Gil : 0, CreatedUnix = now
            };
            st.Pending.Add(l); ids.Add(l.Id);
        }
        Remember(st, d.Key);
        if (!d.WaitForRequest) logs.AddRange(Flow(st, d.Category, int.MaxValue).Logs);
        return (null, logs, ids);
    }

    /// <summary>Move pending letters of a category (oldest first) into the mailbox while it has room. Logs 3902 when some stay, 3903 at 80 %.</summary>
    public static (int Moved, List<MailLog> Logs) Flow(ClientMailState st, MailCategory c, int limit)
    {
        var logs = new List<MailLog>(); var moved = 0;
        foreach (var l in st.Pending.Where(p => p.Category == c).OrderBy(p => p.Id).ToList())
        {
            if (moved >= limit || Count(st, c) >= Max(c)) break;
            st.Pending.Remove(l); st.Letters.Add(l); moved++;
        }
        if (st.Pending.Any(p => p.Category == c)) logs.Add(new(LogFull, []));
        else if (moved > 0 && Count(st, c) * 5 >= Max(c) * 4) logs.Add(new(LogNearlyFull, []));
        return (moved, logs);
    }

    /// <summary>Addon 1810 request (client 352): flow every category.</summary>
    public static (int Moved, List<MailLog> Logs) Request(ClientMailState st)
    {
        var a = Flow(st, MailCategory.Reward, int.MaxValue); var b = Flow(st, MailCategory.System, int.MaxValue);
        return (a.Moved + b.Moved, a.Logs.Concat(b.Logs).Distinct().ToList());
    }

    public static string? View(ClientMailState st, long id)
    {
        if (st.Letters.FirstOrDefault(l => l.Id == id) is not { } l) return "no-letter";
        l.Read = true; return null;
    }

    /// <summary>Take attachments of one letter (id) or of every letter (id 0, Addon 430 領取全部), oldest first, one attachment at a time
    /// (partial; like the store Claim every attachment is tried, so a later one that still stacks is taken). Taking also marks the letter read.
    /// Unique items already owned stay (678 per item); items that do not fit stay (1473 once: bag-full / stack-full); any other refusal (and a
    /// gil-cap) stays with 370 once. Gil does not need a bag slot (Addon 1856).</summary>
    public static (List<MailTaken> Taken, long Gil, List<MailLog> Logs, string? Reason) Take(InventoryRules rules, ClientInventory inv, ClientMailState st, long id)
    {
        var letters = id == 0 ? st.Letters.OrderBy(l => l.Id).ToList() : st.Letters.Where(l => l.Id == id).ToList();
        var logs = new List<MailLog>(); var taken = new List<MailTaken>(); long gil = 0;
        if (letters.Count == 0) return (taken, 0, [new(id == 0 ? LogCannotOperate : LogCannotView, [])], id == 0 ? "mailbox-empty" : "no-letter");
        var noRoom = false; var other = false; var unique = false;
        foreach (var l in letters)
        {
            if (l.HasItemsLeft || l.HasGilLeft) l.Read = true;
            foreach (var a in l.Items.Where(a => !a.Taken))
            {
                var r = rules.Add(inv, a.ItemId, a.Quantity, a.Hq);
                if (r.Accepted) { a.Taken = true; taken.Add(new(l.Id, a.ItemId, a.Quantity, a.Hq)); logs.Add(new(LogTookItem, [a.ItemId, a.Quantity])); continue; }
                if (r.Reason == "unique-already-owned") { unique = true; logs.Add(new(LogUniqueOwned, [])); continue; }
                if (r.Reason is "bag-full" or "stack-full") { if (!noRoom) logs.Add(new(LogBagFull, [])); noRoom = true; continue; }
                if (!other) logs.Add(new(LogCannotOperate, [])); other = true;
            }
            if (l.HasGilLeft)
            {
                var g = rules.ChangeGil(inv, l.Gil);
                if (g.Accepted) { l.GilTaken = true; gil += l.Gil; logs.Add(new(LogTookGil, [(int)Math.Min(l.Gil, int.MaxValue)])); }
                else { if (!other) logs.Add(new(LogCannotOperate, [])); other = true; }
            }
        }
        var reason = taken.Count == 0 && gil == 0 ? (noRoom ? "bag-full" : unique ? "unique-already-owned" : other ? "refused" : "nothing-to-take") : null;
        return (taken, gil, logs, reason);
    }

    /// <summary>Delete one letter (id) or every read letter without attachments left (id 0). Letters with items / gil left are refused (377 / 378).</summary>
    public static (int Deleted, List<MailLog> Logs, string? Reason) Delete(ClientMailState st, long id)
    {
        if (id == 0)
        {
            var gone = st.Letters.RemoveAll(l => l.Read && !l.HasItemsLeft && !l.HasGilLeft);
            return gone > 0 ? (gone, [new(LogDeleted, [])], null) : (0, [new(LogCannotDelete, [])], "nothing-to-delete");
        }
        if (st.Letters.FirstOrDefault(l => l.Id == id) is not { } l) return (0, [new(LogCannotDelete, [])], "no-letter");
        if (l.HasItemsLeft) return (0, [new(LogItemsLeft, [])], "items-left");
        if (l.HasGilLeft) return (0, [new(LogGilLeft, [])], "gil-left");
        st.Letters.Remove(l);
        return (1, [new(LogDeleted, [])], null);
    }
}
