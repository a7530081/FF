using System.Text.Json.Nodes;

namespace Reimagined.OriginalFront;

/// <summary>
/// E27 wire-gold-saucer, host side (switch OF_SAUCER=1, default off; work/e27/lanes/wire-gold-saucer/HOOKS.md). 金碟遊樂園 (TC PlaceName 1484, TerritoryType 144 w1eb) entry point of the
/// rules host. ENGINEERING MODEL ONLY: never run in the client. Message contract with the Python front (e27_gold_saucer_front.py):
///
///   front -> host {"type":"saucer-op","op":"triad-talk","ctx":n,"handler":h,"row":r,"target":t,"territory":z,"enpcBaseId":b|null,"npc":name|null}
///                 -> {"type":"saucer-result","ctx":n,"op":"triad-talk","accepted":false,"reason":...,"handler":h,"row":r,...}
///                    reasons: not-a-triad-handler (type byte != 0x23), not-a-triad-row (outside the TripleTriad sheet), row-mismatch,
///                    unknown-npc (no TripleTriad NPC of that territory has the handler), triad-window-open (a known challenge: recorded,
///                    but the Triple Triad window wire is not documented locally, so no match is served and the client answer stays the
///                    existing start + finish of the front).
///   front -> host {"type":"saucer-op","op":"mgp-sync","ctx":n} -> accepted, item 29 (金碟幣), balance, persisted=false.
///   weekly.matches compares four-digit suffixes only. mini.reveal reads one cell of a rules-issued ticket.
///   anything else -> accepted=false, reason unknown-op.
///
/// MGP credits never come from the wire: <see cref="TryApply"/> is for rules callers only (mini settlement, payout tables OPEN). Each
/// operation id applies once (for this host instance) and an overdraft is refused. The balance is memory-only (persistence OPEN).
/// MEASURED constants: TripleTriad sheet page TripleTriad_2293760.exd holds rows 0x230000..0x23008D (142 rows); Item row 29 = 金碟幣.
/// </summary>
public sealed class GoldSaucerHost
{
    public const string Switch = "OF_SAUCER";
    public const string MessageType = "saucer-op";
    public const string ResultType = "saucer-result";
    public const int TriadType = 0x23;
    public const long TriadFirstRow = 0x230000, TriadLastRow = 0x23008D;
    public const int MgpItem = 29;

    /// <summary>The switch as the environment has it now. Read once per host instance (Bridge field), never cached in a static.</summary>
    public static bool SwitchOn => Environment.GetEnvironmentVariable(Switch) == "1";

    private readonly Dictionary<string, long> applied = new(StringComparer.Ordinal);
    private readonly List<(long Handler, long EnpcBaseId, long Target)> challenges = [];
    public long Balance { get; private set; }
    public IReadOnlyList<(long Handler, long EnpcBaseId, long Target)> Challenges => challenges;

    /// <summary>Rules-side MGP change with a one-time operation id. False (balance unchanged) for an empty id or an overdraft.</summary>
    public bool TryApply(string opId, long delta, out long balance)
    {
        balance = Balance;
        if (!SwitchOn || string.IsNullOrEmpty(opId)) return false;
        if (applied.TryGetValue(opId, out var done)) { balance = done; return true; }
        if (delta < -Balance || delta > long.MaxValue - Balance) return false;
        Balance += delta;
        applied[opId] = balance = Balance;
        return true;
    }

    // tools/gold_saucer/saucer.py: weekly_matches and MiniTicket. Issuance, permitted
    // lines and payouts are rules inputs only. Never take any of them from a player.
    private sealed record Ticket(int[] Numbers, HashSet<int> Revealed);
    private readonly Dictionary<string, Ticket> tickets = new(StringComparer.Ordinal);

    public bool TryOpenTicket(string id, IReadOnlyList<int> numbers, int initial)
    {
        if (!SwitchOn || string.IsNullOrWhiteSpace(id) || initial is < 0 or > 8 || numbers.Count != 9 ||
            tickets.ContainsKey(id) || applied.ContainsKey("mini:" + id)) return false;
        var cells = numbers.ToArray();
        if (!cells.Order().SequenceEqual(Enumerable.Range(1, 9))) return false;
        tickets.Add(id, new Ticket(cells, new HashSet<int> { initial }));
        return true;
    }

    public bool TrySettleTicket(string id, (int A, int B, int C) line,
        IReadOnlySet<(int, int, int)> permitted, IReadOnlyDictionary<int, long> payouts, out long balance)
    {
        balance = Balance;
        if (!SwitchOn || string.IsNullOrWhiteSpace(id) || !tickets.TryGetValue(id, out var ticket) ||
            ticket.Revealed.Count != 4 || !permitted.Contains(line)) return false;
        int[] cells = [line.A, line.B, line.C];
        if (cells.Any(i => i is < 0 or > 8) || cells.Distinct().Count() != 3) return false;
        var total = cells.Sum(i => ticket.Numbers[i]);
        if (!payouts.TryGetValue(total, out var prize) || prize < 0 || applied.ContainsKey("mini:" + id) ||
            !TryApply("mini:" + id, prize, out balance)) return false;
        tickets.Remove(id);
        return true;
    }

    private JsonObject Reveal(JsonObject m)
    {
        var id = Text(m["id"]);
        var cell = Context(m["cell"]);
        if (id == null || cell is not (>= 0 and <= 8) || !tickets.TryGetValue(id, out var ticket) ||
            ticket.Revealed.Count >= 4 || !ticket.Revealed.Add((int)cell.Value))
            return Result(m, false, "invalid-reveal");
        var r = Result(m, true, null);
        r["value"] = ticket.Numbers[(int)cell.Value];
        return r;
    }

    private static JsonObject Weekly(JsonObject m)
    {
        var ticket = Text(m["ticket"]);
        var draw = Text(m["draw"]);
        if (ticket is not { Length: 4 } || draw is not { Length: 4 } ||
            !ticket.All(char.IsAsciiDigit) || !draw.All(char.IsAsciiDigit))
            return Result(m, false, "invalid-digits");
        int matches = 0;
        while (matches < 4 && ticket[3 - matches] == draw[3 - matches]) matches++;
        var r = Result(m, true, null);
        r["matches"] = matches;
        return r;
    }

    /// <summary>The answer when the Bridge has no host (switch off) but a saucer-op still arrived.</summary>
    public static JsonObject Disabled(JsonObject m) => Result(m, false, "saucer-disabled");

    private static long? Context(JsonNode? node)
    {
        if (node is not JsonValue value) return null;
        if (value.TryGetValue<long>(out var id)) return id;
        return value.TryGetValue<int>(out var small) ? small : null;
    }

    private static string? Text(JsonNode? node) =>
        node is JsonValue value && value.TryGetValue<string>(out var text) ? text : null;

    private static JsonObject Result(JsonObject m, bool accepted, string? reason) => new()
    {
        ["type"] = ResultType, ["ctx"] = Context(m["ctx"]) ?? 0, ["op"] = Text(m["op"]) ?? "", ["accepted"] = accepted, ["reason"] = reason
    };

    /// <summary>One saucer-op. Refusals are results, never exceptions.</summary>
    public JsonObject Handle(JsonObject m)
    {
        try
        {
            if (!SwitchOn) return Disabled(m);
            if ((m["ctx"] != null && Context(m["ctx"]) == null) || (m["op"] != null && Text(m["op"]) == null))
                return Result(m, false, "bad-message");
            switch (Text(m["op"]))
            {
                case "triad-talk": return Talk(m);
                case "weekly.matches": return Weekly(m);
                case "mini.reveal": return Reveal(m);
                case "mgp-sync":
                {
                    var r = Result(m, true, null);
                    r["item"] = MgpItem; r["balance"] = Balance; r["persisted"] = false;
                    return r;
                }
                default: return Result(m, false, "unknown-op");
            }
        }
        catch (Exception e) when (e is InvalidOperationException or FormatException or OverflowException)
        {
            return Result(m, false, "bad-message");
        }
    }

    private JsonObject Talk(JsonObject m)
    {
        var handler = (long?)m["handler"] ?? -1;
        var row = (long?)m["row"] ?? -1;
        long? baseId = (long?)m["enpcBaseId"];
        var r = Result(m, false, null);
        r["handler"] = handler; r["row"] = row;
        string reason;
        if (handler >> 16 != TriadType) reason = "not-a-triad-handler";
        else if (handler < TriadFirstRow || handler > TriadLastRow) reason = "not-a-triad-row";
        else if (row != (handler & 0xFFFF)) reason = "row-mismatch";
        else if (baseId is null) reason = "unknown-npc";
        else
        {
            if (m["npc"] != null && Text(m["npc"]) == null) return Result(m, false, "bad-message");
            challenges.Add((handler, baseId.Value, (long?)m["target"] ?? 0));
            reason = "triad-window-open";
            r["enpcBaseId"] = baseId.Value; r["npc"] = Text(m["npc"]); r["challenges"] = challenges.Count;
        }
        r["reason"] = reason;
        return r;
    }
}

/// <summary>
/// E27 wire-gold-saucer self-test block (engineering check only): replays work/original-client-run/e27_gold_saucer_replay.json (the same
/// fixture the front test drives with Talk 766 payloads) through one <see cref="GoldSaucerHost"/> and compares every reply with the
/// recorded one; then the ledger and the disabled answer. Sets and restores its own switch.
/// </summary>
public static class GoldSaucerChecks
{
    public const string Fixture = "work/original-client-run/e27_gold_saucer_replay.json";

    public static void Run(string projectRoot, Action<bool, string> check)
    {
        var before = Environment.GetEnvironmentVariable(GoldSaucerHost.Switch);
        try
        {
            Environment.SetEnvironmentVariable(GoldSaucerHost.Switch, null);
            check(!GoldSaucerHost.SwitchOn, "E27-saucer switch: OF_SAUCER unset is off");
            Environment.SetEnvironmentVariable(GoldSaucerHost.Switch, "1");
            check(GoldSaucerHost.SwitchOn, "E27-saucer switch: OF_SAUCER=1 is on");

            var path = Path.Combine(projectRoot, Fixture);
            var doc = JsonNode.Parse(File.ReadAllText(path))!.AsObject();
            var host = new GoldSaucerHost();
            int replayed = 0, same = 0;
            foreach (var c in doc["cases"]!.AsArray())
            {
                if (c!["toHost"] is not JsonObject to) continue;
                replayed++;
                var got = host.Handle((JsonObject)to.DeepClone());
                var ok = JsonNode.DeepEquals(got, c["fromHost"]);
                if (ok) same++;
                check(ok, $"E27-saucer replay {(string?)c["name"]}: {got.ToJsonString()} == {c["fromHost"]?.ToJsonString()}");
            }
            check(replayed > 0 && same == replayed && host.Challenges.Count == 1 && host.Balance == 0,
                $"E27-saucer replay: {same}/{replayed} host replies equal the fixture; {host.Challenges.Count} challenge recorded; no MGP moved");

            foreach (var key in new[] { "ctx", "op", "npc" })
            {
                var bad = JsonNode.Parse("""{"op":"triad-talk","ctx":1,"handler":2293760,"row":0,"enpcBaseId":1}""")!.AsObject();
                bad[key] = new JsonObject();
                var reply = host.Handle(bad);
                check((string?)reply["reason"] == "bad-message" && (bool?)reply["accepted"] == false &&
                      (string?)GoldSaucerHost.Disabled(bad)["reason"] == "saucer-disabled" &&
                      host.Challenges.Count == 1 && host.Balance == 0, $"E27-saucer malformed {key} leaves ledger intact");
            }
            var sync = host.Handle(JsonNode.Parse("""{"op":"mgp-sync","ctx":7}""")!.AsObject());
            check((bool?)sync["accepted"] == true && (long?)sync["ctx"] == 7, "E27-saucer sync after refusals");
            var tickets = new GoldSaucerHost();
            JsonObject Request(string op) => new() { ["op"] = op, ["ctx"] = 3 };
            int Matches(string digits)
            {
                var m = Request("weekly.matches");
                m["ticket"] = "0123"; m["draw"] = digits;
                var reply = tickets.Handle(m);
                return (bool?)reply["accepted"] == true ? (int)reply["matches"]! : -1;
            }
            check(new[] { "1234", "9993", "9923", "9123", "0123", "123", "\uFF10123" }.Select(Matches)
                .SequenceEqual(new[] { 0, 1, 2, 3, 4, -1, -1 }) && tickets.Balance == 0,
                "E27-saucer weekly suffix only, ASCII and leading zeros");
            int RevealCell(int cell)
            {
                var m = Request("mini.reveal");
                m["id"] = "t"; m["cell"] = cell;
                var reply = tickets.Handle(m);
                return (bool?)reply["accepted"] == true ? (int)reply["value"]! : -1;
            }
            var grid = Enumerable.Range(1, 9).ToArray();
            var allowed = new HashSet<(int,int,int)> { (0,1,2) };
            var fake = new Dictionary<int,long> { [6] = 8 }; // Fixture only, no production payout table.
            check(!tickets.TryOpenTicket("t", new int[9], 0) && tickets.TryOpenTicket("t", grid, 0) &&
                !tickets.TryOpenTicket("t", grid, 1), "E27-saucer only unique validated tickets");
            grid[1] = 8;
            check(RevealCell(0) == -1 && RevealCell(1) == 2 && RevealCell(1) == -1 &&
                RevealCell(9) == -1 && RevealCell(2) == 3 &&
                !tickets.TrySettleTicket("t", (0,1,2), allowed, fake, out _) &&
                RevealCell(3) == 4 && RevealCell(4) == -1, "E27-saucer three extra reveals, no early settlement");
            check(new[] { "mini.open", "mini.settle" }.All(op => (bool?)tickets.Handle(Request(op))["accepted"] == false) &&
                !tickets.TrySettleTicket("t", (3,4,5), allowed, fake, out _) &&
                !tickets.TrySettleTicket("t", (0,1,2), allowed, new Dictionary<int,long>(), out _) &&
                tickets.Balance == 0, "E27-saucer no wire issuance or prize; missing schedule remains unsettled");
            check(tickets.TrySettleTicket("t", (0,1,2), allowed, fake, out var paid) && paid == 8 &&
                !tickets.TrySettleTicket("t", (0,1,2), allowed, fake, out _) &&
                !tickets.TryOpenTicket("t", Enumerable.Range(1,9).ToArray(), 0) &&
                !tickets.TryApply("overflow", long.MaxValue, out _) &&
                (long?)tickets.Handle(Request("mgp-sync"))["balance"] == 8,
                "E27-saucer fixture paid once and synced without overflow");
            var l = new GoldSaucerHost();
            var a1 = l.TryApply("a", 5, out var b1);
            var a2 = l.TryApply("a", 5, out var b2);
            var a3 = l.TryApply("b", -6, out var b3);
            var a4 = l.TryApply("", 1, out _);
            var a5 = l.TryApply("c", -5, out var b5);
            check(a1 && b1 == 5 && a2 && b2 == 5 && !a3 && b3 == 5 && !a4 && a5 && b5 == 0 && l.Balance == 0,
                "E27-saucer ledger: one-time operation ids, overdraft and empty id refused");
            Environment.SetEnvironmentVariable(GoldSaucerHost.Switch, null);
            var d = host.Handle(new JsonObject { ["type"] = "saucer-op", ["op"] = "mgp-sync", ["ctx"] = 9L });
            check(!host.TryApply("off", 1, out _) && host.Balance == 0 && (string?)d["reason"] == "saucer-disabled" && (bool?)d["accepted"] == false && (long?)d["ctx"] == 9,
                "E27-saucer disabled answer: " + d.ToJsonString());
        }
        catch (Exception ex) { check(false, "E27-saucer self-test threw " + ex.GetType().Name + ": " + ex.Message); }
        finally { Environment.SetEnvironmentVariable(GoldSaucerHost.Switch, before); }
    }
}
