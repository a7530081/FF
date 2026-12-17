using System.Text.Json;

namespace Reimagined.OriginalFront.E27;

/// <summary>
/// E27 c5-sys-hunts lane (work/e27/lanes/c5-sys-hunts/STATUS.md): Grand Company hunt bills (怪物通緝令 / 危險標的怪物通緝令), A Realm Reborn
/// board only (order types 0 daily and 4 weekly, the two the ComDefMobHuntBoard_00202 script opens in territories 128/130/132).
/// Default OFF: <see cref="Attach"/> returns null unless OF_E27_HUNTS=1. HuntActivity gates local operations and confirmed deaths.
/// No packet is built or read here (the board/bill/progress packets are OPEN).
///
/// Data: data/original-client/e27-sys-hunts/hunts-table.json (arrLines, rewards), generated from the TC sheets MobHuntOrderType,
/// MobHuntOrder (subrows), MobHuntTarget, MobHuntReward by build_hunts_table.py. MobHuntTarget's column labelled TerritoryType holds a
/// Map row; the table already resolved it to the territory (Map.TerritoryType) and the builder checked TerritoryType.Map points back.
///
/// Rules (labels as in STATUS.md):
/// - MEASURED: a bill is one MobHuntOrder row in [OrderStart, OrderStart+OrderAmount) of its order type; each subrow is one mark with
///   BNpcName, territory, optional FATE, NeededKills and a MobHuntReward row.
/// - INFERRED (conservative): one held bill per order type per character; a kill counts once (unique kill key) toward every held line
///   whose BNpcName and territory match, up to NeededKills; a line with a FATE only counts when the host passes that FATE id (the field
///   kill view has none today, so such lines never count); a bill from another period than the host's current one does not count and
///   cannot be claimed; a completed line yields its reward row once.
/// - OPEN, not done here: applying gil / exp / CurrencyReward (currency id unknown), level cap MobHuntRewardCap, unlock state
///   (quests 67099-67101: Lv50, Grand Company rank 9), period boundaries, persistence, the client windows and packets.
/// </summary>
public sealed class HuntBills
{
    public const string Switch = "OF_E27_HUNTS";
    public static readonly IReadOnlySet<int> ArrOrderTypes = new HashSet<int> { 0, 4 };

    public sealed record Line(int OrderType, int Order, int Sub, int Target, int BNpcNameId, int TerritoryId, int FateId, int NeededKills, int Reward);
    public sealed record Reward(int Id, int Exp, int Gil, int Currency);
    public sealed record Progress(int Order, int Sub, int Kills, int Needed, bool Claimed);

    private sealed class Held
    {
        public required int OrderType;
        public required int Order;
        public required string Period;
        public readonly Dictionary<int, int> Kills = [];
        public readonly HashSet<int> Claimed = [];
    }

    private readonly Dictionary<int, (int Start, int Amount)> ranges = [];
    private readonly Dictionary<int, List<Line>> lines = [];
    private readonly Dictionary<int, Reward> rewards = [];
    private readonly HashSet<int> fieldTargets = [];
    private readonly Dictionary<string, Dictionary<int, Held>> held = [];
    private readonly HashSet<(string Character, string Receipt)> seenKills = [];

    public int Counted { get; private set; }
    public int FateUnknown { get; private set; }
    /// <summary>Reset key of the daily board (order type 0). Any change expires every held daily bill.</summary>
    public string Period { get; set; } = "";
    /// <summary>Reset key of the weekly elite board (order type 4), independent of <see cref="Period"/>: a daily reset must not expire a weekly bill.
    /// The real reset boundaries are OPEN (STATUS O5); the host supplies both keys.</summary>
    public string WeeklyPeriod { get; set; } = "";

    private string PeriodOf(int orderType) => orderType == 4 ? WeeklyPeriod : Period;

    private static bool Enabled(string? value) => value == "1";
    public static bool On => Enabled(Environment.GetEnvironmentVariable(Switch));

    /// <summary>Null unless OF_E27_HUNTS=1. <paramref name="log"/> gets one start-up line.</summary>
    public static HuntBills? Attach(string projectRoot, Action<string>? log = null)
    {
        if (!On) return null;
        var bills = Load(Path.Combine(projectRoot, "data/original-client/e27-sys-hunts/hunts-table.json"));
        log?.Invoke($"E27 hunts: {bills.lines.Count} ARR bills loaded. Native board packets remain unverified.");
        return bills;
    }

    public static HuntBills Load(string tablePath)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(tablePath));
        return Parse(doc.RootElement);
    }

    internal static HuntBills Parse(JsonElement root)
    {
        if (root.GetProperty("schema").GetString() != "e27-sys-hunts/1") throw new InvalidDataException("hunts table schema");
        var b = new HuntBills();
        foreach (var t in root.GetProperty("orderTypes").EnumerateArray())
        {
            var id = t.GetProperty("id").GetInt32();
            if (ArrOrderTypes.Contains(id) && !b.ranges.TryAdd(id, (t.GetProperty("orderStart").GetInt32(), t.GetProperty("orderAmount").GetInt32())))
                throw new InvalidDataException("duplicate hunt order type");
        }
        foreach (var l in root.GetProperty("arrLines").EnumerateArray())
        {
            var line = new Line(l.GetProperty("orderType").GetInt32(), l.GetProperty("order").GetInt32(), l.GetProperty("sub").GetInt32(),
                l.GetProperty("target").GetInt32(), l.GetProperty("bnpcNameId").GetInt32(), l.GetProperty("territoryId").GetInt32(),
                l.GetProperty("fateId").GetInt32(), l.GetProperty("neededKills").GetInt32(), l.GetProperty("reward").GetInt32());
            if (!b.lines.TryGetValue(line.Order, out var list)) b.lines[line.Order] = list = [];
            list.Add(line);
        }
        foreach (var r in root.GetProperty("rewards").EnumerateArray())
        {
            var id = r.GetProperty("id").GetInt32();
            if (!b.rewards.TryAdd(id, new Reward(id, r.GetProperty("ExpReward").GetInt32(), r.GetProperty("GilReward").GetInt32(), r.GetProperty("CurrencyReward").GetInt32())))
                throw new InvalidDataException("duplicate hunt reward");
        }
        b.Validate(root);
        return b;
    }

    // Cross-check the denormalized ARR rows with the source orders and targets in this same table.
    private void Validate(JsonElement root)
    {
        static int I(JsonElement row, string key) => row.GetProperty(key).GetInt32();
        var board = root.GetProperty("boardScript");
        var types = board.GetProperty("arrOrderTypes");
        var objects = board.GetProperty("boardEObj");
        if (I(board, "customTalk") != 721098 || I(types, "daily") != 0 || I(types, "weekly") != 4 ||
            I(objects, "128") != 2004438 || I(objects, "132") != 2004439 || I(objects, "130") != 2004440 ||
            !root.GetProperty("arrUnlockQuests").EnumerateArray().Select(q => I(q, "id")).Order().SequenceEqual([67099, 67100, 67101]))
            throw new InvalidDataException("hunt board mapping");
        if (ranges.GetValueOrDefault(0) != (1, 50) || ranges.GetValueOrDefault(4) != (51, 17) || lines.Count != 67)
            throw new InvalidDataException("hunt ranges");
        var orders = root.GetProperty("orders").EnumerateArray().ToDictionary(x => I(x, "id"));
        var targets = root.GetProperty("targets").EnumerateArray().ToDictionary(x => I(x, "id"));
        foreach (var (type, range) in ranges)
        foreach (var order in Enumerable.Range(range.Start, range.Amount))
        {
            int count = type == 0 ? 5 : 1;
            if (!lines.TryGetValue(order, out var rows) || rows.Count != count || !orders.TryGetValue(order, out var source))
                throw new InvalidDataException("hunt bill missing");
            var sourceRows = source.GetProperty("lines").EnumerateArray().ToDictionary(x => I(x, "sub"));
            if (sourceRows.Count != count) throw new InvalidDataException("hunt subrow count");
            rows.Sort((a, b) => a.Sub.CompareTo(b.Sub));
            for (int sub = 0; sub < count; sub++)
            {
                var line = rows[sub];
                if (line.OrderType != type || line.Sub != sub || line.Target <= 0 || line.TerritoryId <= 0 ||
                    line.BNpcNameId <= 0 || line.FateId < 0 || line.NeededKills <= 0 ||
                    !sourceRows.TryGetValue(sub, out var src) || !targets.TryGetValue(line.Target, out var target) ||
                    I(src, "target") != line.Target || I(src, "reward") != line.Reward || I(src, "neededKills") != line.NeededKills ||
                    I(src, "type") != (type == 4 ? 3 : sub < 3 ? 1 : 2) ||
                    (line.FateId > 0) != (type == 0 && sub >= 3) ||
                    (type == 0 && sub < 3 && !target.GetProperty("inSpawns").GetBoolean()) ||
                    I(target, "territoryId") != line.TerritoryId || I(target, "bnpcNameId") != line.BNpcNameId ||
                    I(target, "fateId") != line.FateId || I(target, "mapId") != I(target, "territoryMapBack") ||
                    !rewards.TryGetValue(line.Reward, out var reward) || reward is { Exp: < 0 } or { Gil: < 0 } or { Currency: < 0 })
                    throw new InvalidDataException("hunt line mismatch");
                if (target.GetProperty("inSpawns").GetBoolean()) fieldTargets.Add(line.Target);
            }
        }
    }

    internal IReadOnlyList<Line> Describe(int orderType, int order) =>
        lines.TryGetValue(order, out var list) && list[0].OrderType == orderType ? list.AsReadOnly() : [];

    /// <summary>Returns null on success, else a refusal reason. <paramref name="unlocked"/> is the host's answer for the order type
    /// after checking the character's verified company rank, unlock quest, placement and posting.</summary>
    public string? Accept(string characterId, int orderType, int order, bool unlocked)
    {
        if (!unlocked || string.IsNullOrWhiteSpace(characterId)) return "hunts-locked";
        if (!ranges.TryGetValue(orderType, out var r)) return "order-type-not-served";
        if (order < r.Start || order >= r.Start + r.Amount || !lines.ContainsKey(order)) return "wrong-bill";
        if (string.IsNullOrWhiteSpace(PeriodOf(orderType))) return "hunts-no-posting";
        if (!held.TryGetValue(characterId, out var mine)) held[characterId] = mine = [];
        if (mine.TryGetValue(orderType, out var h) && h.Period == PeriodOf(orderType)) return "bill-held";
        mine[orderType] = new Held { OrderType = orderType, Order = order, Period = PeriodOf(orderType) };
        return null;
    }

    /// <summary>One field kill. <paramref name="fateId"/> null = the host does not know (today always). Returns the number of lines advanced.</summary>
    public int OnKill(string characterId, string killKey, int territoryId, int bnpcNameId, int? fateId,
        bool requireFieldPlacement = false)
    {
        if (string.IsNullOrWhiteSpace(killKey) || !held.TryGetValue(characterId, out var mine) ||
            seenKills.Contains((characterId, killKey))) return 0;
        var advanced = 0;
        foreach (var h in mine.Values)
        {
            if (h.Period != PeriodOf(h.OrderType)) continue;
            foreach (var line in lines[h.Order])
            {
                if (line.BNpcNameId != bnpcNameId || line.TerritoryId != territoryId) continue;
                if (line.FateId != 0 && fateId != line.FateId) { if (fateId is null) FateUnknown++; continue; }
                if (requireFieldPlacement && !fieldTargets.Contains(line.Target)) continue;
                var k = h.Kills.GetValueOrDefault(line.Sub);
                if (k >= line.NeededKills) continue;
                h.Kills[line.Sub] = k + 1;
                advanced++;
            }
        }
        if (advanced > 0) seenKills.Add((characterId, killKey));
        Counted += advanced;
        return advanced;
    }

    /// <summary>The reward row of a completed, unclaimed line, once; null otherwise. Nothing is paid here (OPEN).</summary>
    public Reward? Claim(string characterId, int orderType, int sub)
    {
        if (!held.TryGetValue(characterId, out var mine) || !mine.TryGetValue(orderType, out var h) || h.Period != PeriodOf(orderType)) return null;
        var line = lines[h.Order].FirstOrDefault(l => l.Sub == sub);
        if (line is null || h.Kills.GetValueOrDefault(sub) < line.NeededKills || !h.Claimed.Add(sub)) return null;
        return rewards[line.Reward];
    }

    public IReadOnlyList<Progress> View(string characterId, int orderType) =>
        held.TryGetValue(characterId, out var mine) && mine.TryGetValue(orderType, out var h) && h.Period == PeriodOf(orderType)
            ? lines[h.Order].Select(l => new Progress(h.Order, l.Sub, h.Kills.GetValueOrDefault(l.Sub), l.NeededKills, h.Claimed.Contains(l.Sub))).ToList()
            : [];

    /// <summary>Offline replay of the ARR bill rules against the generated table (no client, no packets). Throws on the first failure.</summary>
    public static string SelfCheck(string tablePath)
    {
        var n = 0;
        void Ok(bool c, string what) { if (!c) throw new InvalidOperationException("hunts self-check: " + what); n++; }
        Ok(!Enabled(null) && !Enabled("true") && !Enabled("0") && !Enabled(" 1") && Enabled("1"), "only the literal 1 can enable hunt bills");
        var b = Load(tablePath);
        b.Period = "day-1";
        b.WeeklyPeriod = "week-1";
        const string me = "c1";
        Ok(b.Accept(me, 0, 1, unlocked: false) == "hunts-locked", "locked board refuses");
        Ok(b.Accept(me, 0, 51, true) == "wrong-bill", "order 51 is not a daily bill");
        Ok(b.Accept(me, 1, 68, true) == "order-type-not-served", "Ishgard order type not served");
        Ok(b.Accept(me, 0, 1, true) is null, "daily bill 1 accepted");
        Ok(b.Accept(me, 0, 2, true) == "bill-held", "second daily bill in the same period refused");
        var bill = b.View(me, 0);
        Ok(bill.Count == 5 && bill.All(p => p.Kills == 0), "bill 1 has five lines");
        // Line 1/0: target 1 = BNpcName 785 伐木巨人, Map 53 -> territory 155, 3 kills, reward row 1.
        Ok(b.OnKill(me, "k1", 53, 785, null) == 0, "Map id 53 used as territory does not count");
        Ok(b.OnKill(me, "k2", 155, 786, null) == 0, "other BNpcName does not count");
        Ok(b.OnKill(me, "k3", 155, 785, null) == 1, "first eligible kill");
        Ok(b.OnKill(me, "k3", 155, 785, null) == 0, "same kill key not counted twice");
        Ok(b.Claim(me, 0, 0) is null, "incomplete line not claimable");
        Ok(b.OnKill(me, "k4", 155, 785, null) == 1 && b.OnKill(me, "k5", 155, 785, null) == 1, "kills two and three");
        Ok(b.OnKill(me, "k6", 155, 785, null) == 0, "kill above NeededKills not counted");
        var r = b.Claim(me, 0, 0);
        Ok(r is { Exp: 0, Gil: 1000, Currency: 8 }, "reward row 1 = 0 exp, 1000 gil, currency 8");
        Ok(b.Claim(me, 0, 0) is null, "reward once");
        // Line 1/3: target 4 = BNpcName 869 長腿老爹 in territory 140, FATE 366, 1 kill.
        Ok(b.OnKill(me, "k7", 140, 869, null) == 0 && b.FateUnknown == 1, "FATE mark without FATE id does not count");
        Ok(b.OnKill(me, "k8", 140, 869, 999) == 0, "wrong FATE does not count");
        Ok(b.OnKill(me, "k9", 140, 869, 366) == 1, "FATE mark inside FATE 366 counts");
        Ok(b.Claim(me, 0, 3) is { Gil: 2000, Currency: 20 }, "reward row 2");
        Ok(b.OnKill("c2", "k10", 155, 785, null) == 0, "a character without a bill gets nothing");
        b.Period = "day-2";
        // Line 1/1: target 2 = BNpcName 1809 第五大隊劍鬥士, Map 25 -> territory 156; would count in day-1.
        Ok(b.OnKill(me, "k11", 156, 1809, null) == 0, "bill from the previous period does not count (conservative)");
        Ok(b.Claim(me, 0, 3) is null, "previous-period line not claimable");
        Ok(b.Accept(me, 0, 2, true) is null, "new period allows a new bill");
        Ok(b.Accept(me, 4, 51, true) is null, "weekly elite bill 51 accepted");
        Ok(b.View(me, 4) is [{ Needed: 1 }], "weekly bill 51 has one line of one kill");
        b.Period = "day-3";
        Ok(b.Accept(me, 4, 52, true) == "bill-held", "a daily reset does not expire the weekly bill");
        Ok(b.Accept(me, 0, 3, true) is null, "the daily bill is replaced after the daily reset");
        b.WeeklyPeriod = "week-2";
        Ok(b.Accept(me, 4, 52, true) is null, "a weekly reset allows a new weekly bill");
        return $"PASS {n} hunt-bill replay checks";
    }
}
