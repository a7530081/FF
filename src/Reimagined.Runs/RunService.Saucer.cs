using System.Security.Cryptography;

namespace Reimagined.Runs;

/// <summary>Per-character MGP wallet. Never put the ticket or Item 29 in a saleable bag.</summary>
public sealed class ClientSaucerState
{
    public int Balance { get; set; }
    public long Revision { get; set; }
    public int Day { get; set; }
    public int Used { get; set; }
    public string? TicketId { get; set; }
    public int[] Numbers { get; set; } = [];
    public SaucerArcadeVisit? Arcade { get; set; }
}

// Only masked cells leave the server until settlement, including in operation receipts.
public sealed record SaucerView(int Balance, long Gil, long Revision, int UsedToday,
    bool Unlocked, bool MiniUnlocked, string? TicketId, int[] Cells, int Total, int Payout, SaucerArcadeVisit? Arcade);

public sealed partial class RunService
{
    private const int SaucerLimit = 9_999_999; // TC Item 29 stack
    private const int SaucerExchangeLimit = 500;
    private const int SaucerMiniPrice = 10;
    private const int SaucerTicketsPerDay = 3;

    // Base awards indexed by total minus 6. Provenance and TC verification gaps:
    // work/codex/integration/saucer/README.md. No bonus or variable weekly award.
    private static ReadOnlySpan<int> SaucerMiniAwards =>
        [10_000, 36, 720, 360, 80, 252, 108, 72, 54, 180, 72, 180, 119, 36, 306, 1080, 144, 1800, 3600];

    private static int SaucerLineTotal(int[] n, int line) => line switch
    {
        0 or 1 or 2 => n[3 * line] + n[3 * line + 1] + n[3 * line + 2],
        3 or 4 or 5 => n[line - 3] + n[line] + n[line + 3],
        6 => n[0] + n[4] + n[8],
        7 => n[2] + n[4] + n[6],
        _ => throw Error("invalid-line")
    };

    private int SaucerDay() => DateOnly.FromDateTime(clock.GetUtcNow().UtcDateTime.AddHours(-15)).DayNumber;

    // Draw without replacement only when a cell is opened. A uniform permutation
    // has this same conditional distribution. Even a whole-career JSON listing
    // cannot disclose the values of covered cells because they do not yet exist.
    private static int SaucerDraw(int[] cells)
    {
        Span<int> remaining = stackalloc int[9];
        var count = 0;
        for (int i = 1; i <= 9; ++i)
            if (!cells.Contains(i)) remaining[count++] = i;
        return remaining[RandomNumberGenerator.GetInt32(count)];
    }

    private static void ValidateSaucer(ClientSaucerState s)
    {
        if (s.Balance is < 0 or > SaucerLimit || s.Revision < 0 || s.Day < 0 ||
            s.Used is < 0 or > SaucerTicketsPerDay || s.Numbers is null ||
            (s.Arcade is { } a && (s.TicketId != null || !Guid.TryParseExact(a.Id, "N", out _) ||
                !SaucerMachine(a.Machine, a.ObjectId, a.Placement) || a.Fee is <= 0 or > SaucerLimit)) ||
            (s.TicketId is null
                ? s.Numbers.Length != 0
                : s.Used == 0 || !Guid.TryParseExact(s.TicketId, "N", out _) || s.Numbers.Length != 9 ||
                  s.Numbers.Any(n => n is < 0 or > 9) || s.Numbers.Count(n => n > 0) is < 1 or > 4 ||
                  s.Numbers.Distinct().Count() != 1 + s.Numbers.Count(n => n > 0)))
            throw Error("invalid-saucer-state");
    }

    private static ClientSaucerState SaucerForChange(SaveState state, Career c, int territory, long revision)
    {
        RequireOutsideRunOrField(state, c);
        if (territory != 144) throw Error("outside-saucer");
        if (!SaucerUnlocked(c)) throw Error("saucer-locked");
        var s = c.ClientSaucer ?? new ClientSaucerState();
        ValidateSaucer(s);
        if (revision != s.Revision || revision == long.MaxValue) throw Error("stale-saucer-revision");
        return s;
    }

    // Synthetic completion flags alone do not attest a paid quest. These two
    // quests use the normal settlement path, which records both facts together.
    private static bool SettledSaucerQuest(Career c, int quest) =>
        c.ClientQuests?.Completed.Contains(quest) == true && c.RewardedQuestIds.Contains(quest);

    private static bool SaucerUnlocked(Career c) => SettledSaucerQuest(c, 65970);
    private static bool MiniUnlocked(Career c) => SaucerUnlocked(c) && SettledSaucerQuest(c, 66024);

    private static SaucerView SaucerSnapshot(Career c, ClientSaucerState s, int day,
        string? settled = null, int[]? finished = null, int total = 0, int payout = 0) =>
        new(s.Balance, c.Gil, s.Revision, day > s.Day ? 0 : s.Used, SaucerUnlocked(c), MiniUnlocked(c),
            settled ?? s.TicketId, finished ?? s.Numbers.ToArray(),
            total, payout, s.Arcade);

    public SaucerView SaucerSync(Operation op) => store.Read(state =>
    {
        var c = Own(state, op);
        var s = c.ClientSaucer ?? new ClientSaucerState();
        ValidateSaucer(s);
        return SaucerSnapshot(c, s, SaucerDay());
    });

    /// <summary>
    /// Owner, character and territory come from the authenticated bridge. The receipt
    /// protects retries of a service call. Revision also protects duplicate wire input
    /// that acquires a fresh operation id. All checks precede a committed debit or prize.
    /// </summary>
    public SaucerView SaucerOperate(Operation op, int territory, string command, long revision,
        int value = 0, string? ticketId = null) =>
        store.Mutate(op, new { kind = "saucer", op.CharacterId, territory, command, revision, value, ticketId }, state =>
        {
            var c = Own(state, op);
            var s = SaucerForChange(state, c, territory, revision);
            if (s.Arcade != null) throw Error("saucer-busy");

            var day = SaucerDay();
            int[]? finished = null;
            int total = 0, payout = 0;
            switch (command)
            {
                case "mgp.exchange":
                    if (ticketId != null || value is <= 0 or > SaucerExchangeLimit ||
                        s.Balance > SaucerExchangeLimit - value) throw Error("exchange-limit");
                    var cost = 10L * value;
                    if (c.Gil < cost) throw Error("insufficient-gil");
                    c.Gil -= cost;
                    if (c.ClientInventory != null) c.ClientInventory.Gil = c.Gil;
                    s.Balance += value;
                    break;
                case "mini.open":
                    if (!MiniUnlocked(c)) throw Error("mini-locked");
                    if (ticketId != null || value != 0) throw Error("invalid-ticket");
                    if (s.TicketId != null) throw Error("ticket-active");
                    if (day < s.Day || (day == s.Day && s.Used >= SaucerTicketsPerDay)) throw Error("daily-limit");
                    if (s.Balance < SaucerMiniPrice) throw Error("insufficient-mgp");
                    // Do not sell a ticket that could be impossible to settle at the wallet ceiling.
                    if (s.Balance - SaucerMiniPrice > SaucerLimit - 10_000) throw Error("mgp-overflow");
                    s.Numbers = new int[9];
                    s.Numbers[RandomNumberGenerator.GetInt32(9)] = SaucerDraw(s.Numbers);
                    s.TicketId = Guid.NewGuid().ToString("N");
                    s.Used = day == s.Day ? s.Used + 1 : 1;
                    s.Day = day;
                    s.Balance -= SaucerMiniPrice;
                    break;
                case "mini.reveal":
                case "mini.settle":
                    if (!MiniUnlocked(c)) throw Error("mini-locked");
                    if (ticketId == null || ticketId != s.TicketId) throw Error("unknown-ticket");
                    var count = s.Numbers.Count(n => n != 0);
                    if (command == "mini.reveal")
                    {
                        if (value is < 0 or > 8) throw Error("invalid-cell");
                        if (s.Numbers[value] != 0) throw Error("already-revealed");
                        if (count >= 4) throw Error("reveal-limit");
                        s.Numbers[value] = SaucerDraw(s.Numbers);
                        break;
                    }
                    if (count != 4) throw Error("reveal-incomplete");
                    if (value is < 0 or > 7) throw Error("invalid-line");
                    finished = s.Numbers.ToArray();
                    for (int i = 0; i < finished.Length; ++i)
                        if (finished[i] == 0) finished[i] = SaucerDraw(finished);
                    total = SaucerLineTotal(finished, value);
                    payout = SaucerMiniAwards[total - 6];
                    if (s.Balance > SaucerLimit - payout) throw Error("mgp-overflow");
                    s.Balance += payout;
                    s.TicketId = null;
                    s.Numbers = [];
                    break;
                default: throw Error("unknown-op");
            }
            s.Revision++;
            c.ClientSaucer = s;
            return SaucerSnapshot(c, s, day, finished == null ? null : ticketId, finished, total, payout);
        });
}
