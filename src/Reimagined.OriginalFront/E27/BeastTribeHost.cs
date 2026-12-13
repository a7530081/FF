using System.Text.Json;
using System.Text.Json.Nodes;

namespace Reimagined.OriginalFront.E27;

/// <summary>
/// E27 c5-sys-beast-tribes, host side (友好部族). Switch OF_TRIBE=1, default off (work/e27/lanes/c5-sys-beast-tribes/FINAL/HOOKS.md).
/// ENGINEERING MODEL ONLY: nothing here was seen or accepted by the client.
///
/// Data: data/original-client/e27-sys-beast-tribes/beast-tribes.json (built from the TC sheets BeastTribe, BeastReputationRank, Quest,
/// HowToPage by build_beast_tribes.py next to it). Rules (labels as in that file):
///   - 12 tribe-quest accepts per day, all tribes together            MEASURED text HowToPage 1441
///   - an unfinished tribe quest from an earlier day blocks new accepts MEASURED text HowToPage 1441 (scope: all tribes, literal reading)
///   - a repeatable needs the tribe unlocked (rank above 0) and rank >= the quest's BeastReputationRank       INFERRED from the sheet
///   - a rank quest (non-repeatable, BeastReputationValue 65535) needs rank == its rank and a full bar         INFERRED
///   - completing a repeatable adds ReputationReward, capped at RequiredReputation of the current rank        INFERRED (cap)
///   - completing the rank quest moves to the next rank of the tribe's rank-quest ladder (or MaxRank), bar 0  INFERRED
///   - one credit per (accept day, quest); credit only for an accept this ledger recorded
///   - optional per-tribe daily cap OF_TRIBE_PER_TRIBE_DAILY (unset = none; the value is not in local data, OPEN)
///   - day = floor((utc - resetHour) / 24 h), resetHour from OF_TRIBE_RESET_UTC_HOUR, default 15 (INFERRED; HowToPage 1792 holds the
///     time only as SeString macro 0x06, OPEN)
/// Not served (OPEN): the reputation display (角色 → 評價, HowToPage 1442), the client's daily-quest state, tribe shops and the tribal
/// currency rewards; the state is memory-only (persistence is an owner decision).
///
/// Messages: the ledger never reads client packets. The Bridge asks <see cref="BeforeAccept"/> before a quest-op accept reaches the
/// quest host (a refusal is a normal quest-result accepted=false), and calls <see cref="AfterQuest"/> with the quest host's answer;
/// that returns {"type":"tribe-result",...} for the front's log, or null for a quest that is not a tribe quest.
/// </summary>
public sealed class BeastTribeHost
{
    public const string Switch = "OF_TRIBE";
    public const string ResultType = "tribe-result";
    public const string DataPath = "data/original-client/e27-sys-beast-tribes/beast-tribes.json";

    public static bool SwitchOn => Environment.GetEnvironmentVariable(Switch) == "1";

    public sealed record Tribe(int Id, string Name, int MaxRank, int[] Ladder);
    public sealed record TribeQuest(int Quest, string Name, int Tribe, int Rank, int Reputation, bool Repeatable, bool RankQuest);

    public IReadOnlyDictionary<int, Tribe> Tribes { get; }
    public IReadOnlyDictionary<int, TribeQuest> Quests { get; }
    public int[] Required { get; }
    public int AllowancePerDay { get; }
    public int? PerTribeDaily { get; init; }
    public int ResetUtcHour { get; init; } = 15;

    private readonly Dictionary<int, (int Rank, int Rep)> standing = [];
    private readonly Dictionary<int, int> open = [];                // quest -> accept day
    private readonly HashSet<(int Day, int Quest)> credited = [];
    private readonly Dictionary<int, int> acceptsByDay = [];
    private readonly Dictionary<(int Day, int Tribe), int> acceptsByTribe = [];

    public BeastTribeHost(JsonNode doc)
    {
        Required = doc["ranks"]!.AsArray().OrderBy(r => (int)r!["rank"]!).Select(r => (int)r!["requiredReputation"]!).ToArray();
        AllowancePerDay = (int)doc["allowancePerDay"]!;
        Tribes = doc["tribes"]!.AsArray().Select(t => new Tribe((int)t!["tribe"]!, (string)t["name"]!, (int)t["maxRank"]!,
            t["rankQuestLadder"]!.AsArray().Select(x => (int)x!).ToArray())).ToDictionary(t => t.Id);
        Quests = doc["quests"]!.AsArray().Select(q => new TribeQuest((int)q!["quest"]!, (string)q["name"]!, (int)q["tribe"]!, (int)q["rank"]!,
            (int)q["reputation"]!, (bool)q["repeatable"]!, (bool)q["rankQuest"]!)).ToDictionary(q => q.Quest);
    }

    /// <summary>Null unless OF_TRIBE=1 and the table loads. Reads the optional switches once.</summary>
    public static BeastTribeHost? Attach(string projectRoot, Action<string>? say = null)
    {
        if (!SwitchOn) return null;
        var path = Path.Combine(projectRoot, DataPath);
        try
        {
            var host = new BeastTribeHost(JsonNode.Parse(File.ReadAllText(path))!)
            {
                PerTribeDaily = int.TryParse(Environment.GetEnvironmentVariable("OF_TRIBE_PER_TRIBE_DAILY"), out var p) && p > 0 ? p : null,
                ResetUtcHour = int.TryParse(Environment.GetEnvironmentVariable("OF_TRIBE_RESET_UTC_HOUR"), out var h) && h is >= 0 and < 24 ? h : 15,
            };
            say?.Invoke($"beast tribes (OF_TRIBE=1): {host.Tribes.Count} tribes, {host.Quests.Count} quests, {host.AllowancePerDay}/day");
            return host;
        }
        catch (Exception ex) when (ex is IOException or JsonException or InvalidOperationException or NullReferenceException or UnauthorizedAccessException)
        {
            say?.Invoke("beast tribes: table not loaded (" + ex.GetType().Name + "): switch ignored");
            return null;
        }
    }

    public int Day(DateTimeOffset utc) => (int)Math.Floor((utc.ToUnixTimeSeconds() - ResetUtcHour * 3600L) / 86400.0);

    public (int Rank, int Rep) Standing(int tribe) => standing.TryGetValue(tribe, out var s) ? s : (0, 0);
    public int AllowancesLeft(int day) => AllowancePerDay - acceptsByDay.GetValueOrDefault(day);

    /// <summary>Null = no objection (not a tribe quest, or allowed). Otherwise the refusal reason.</summary>
    public string? CanAccept(int quest, int day)
    {
        if (!Quests.TryGetValue(quest, out var q)) return null;
        if (open.ContainsKey(quest)) return "tribe-quest-already-accepted";
        var (rank, rep) = Standing(q.Tribe);
        if (q.RankQuest)
        {
            if (rank != q.Rank) return "tribe-rank-mismatch";
            if (rep < Required[rank]) return "tribe-reputation-not-full";
            return null;   // rank quests are story quests: no daily allowance is taken (INFERRED)
        }
        if (!q.Repeatable) return rank == 0 ? "tribe-locked" : null;   // other one-time tribe quests (e.g. branch choices): rank gate only
        if (rank == 0) return "tribe-locked";
        if (rank < q.Rank) return "tribe-rank-too-low";
        if (credited.Contains((day, quest))) return "tribe-quest-done-today";
        if (open.Any(o => o.Value < day && Quests[o.Key].Repeatable)) return "tribe-previous-day-unfinished";
        if (AllowancesLeft(day) <= 0) return "tribe-allowances-spent";
        if (PerTribeDaily is { } cap && acceptsByTribe.GetValueOrDefault((day, q.Tribe)) >= cap) return "tribe-daily-spent";
        return null;
    }

    public void RecordAccept(int quest, int day)
    {
        if (!Quests.TryGetValue(quest, out var q)) return;
        open[quest] = day;
        if (!q.Repeatable) return;
        acceptsByDay[day] = acceptsByDay.GetValueOrDefault(day) + 1;
        acceptsByTribe[(day, q.Tribe)] = acceptsByTribe.GetValueOrDefault((day, q.Tribe)) + 1;
    }

    /// <summary>Abandon: the quest leaves the open set; the allowance is not given back (INFERRED, OPEN).</summary>
    public void RecordAbandon(int quest) => open.Remove(quest);

    public sealed record Credit(int Quest, int Tribe, bool Credited, string? Reason, int Gained, int RankBefore, int RankAfter, int Rep, int Cap);

    public Credit? RecordComplete(int quest)
    {
        if (!Quests.TryGetValue(quest, out var q)) return null;
        var (rank, rep) = Standing(q.Tribe);
        if (!open.Remove(quest, out var day)) return new(quest, q.Tribe, false, "tribe-accept-not-recorded", 0, rank, rank, rep, Required[rank]);
        if (q.RankQuest)
        {
            var tribe = Tribes[q.Tribe];
            var next = tribe.Ladder.Where(r => r > q.Rank).DefaultIfEmpty(tribe.MaxRank).Min();
            standing[q.Tribe] = (next, 0);
            return new(quest, q.Tribe, true, null, 0, rank, next, 0, Required[next]);
        }
        if (!q.Repeatable) return new(quest, q.Tribe, false, "tribe-no-reputation", 0, rank, rank, rep, Required[rank]);
        if (!credited.Add((day, quest))) return new(quest, q.Tribe, false, "tribe-already-credited", 0, rank, rank, rep, Required[rank]);
        var after = Math.Min(rep + q.Reputation, Required[rank]);
        standing[q.Tribe] = (rank, after);
        return new(quest, q.Tribe, true, null, after - rep, rank, rank, after, Required[rank]);
    }

    /// <summary>Bridge hook before quest-op accept. Null = pass on to the quest host; otherwise the refusal to emit.</summary>
    public JsonObject? BeforeAccept(JsonObject m, DateTimeOffset now)
    {
        if ((string?)m["type"] != "quest-op" || (string?)m["op"] != "accept") return null;
        var quest = (int?)m["questId"] ?? 0;
        if (CanAccept(quest, Day(now)) is not { } reason) return null;
        return new JsonObject { ["type"] = "quest-result", ["ctx"] = (long?)m["ctx"] ?? 0, ["op"] = "accept", ["questId"] = quest, ["accepted"] = false, ["reason"] = reason };
    }

    /// <summary>Bridge hook after the quest host answered a quest-op. Returns the tribe-result for the front's log, or null.</summary>
    public JsonObject? AfterQuest(JsonObject m, object? answer, DateTimeOffset now)
    {
        if ((string?)m["type"] != "quest-op") return null;
        var op = (string?)m["op"] ?? "";
        var quest = (int?)m["questId"] ?? 0;
        if (!Quests.TryGetValue(quest, out var q)) return null;
        var node = answer is null ? null : answer as JsonNode ?? JsonSerializer.SerializeToNode(answer);
        if ((bool?)node?["accepted"] != true) return null;
        var day = Day(now);
        switch (op)
        {
            case "accept":
                RecordAccept(quest, day);
                return Result("accept", q, day, null);
            case "abandon":
                RecordAbandon(quest);
                return Result("abandon", q, day, null);
            case "complete":
                return Result("complete", q, day, RecordComplete(quest));
            default:
                return null;
        }
    }

    private JsonObject Result(string op, TribeQuest q, int day, Credit? c)
    {
        var (rank, rep) = Standing(q.Tribe);
        var o = new JsonObject
        {
            ["type"] = ResultType, ["op"] = op, ["questId"] = q.Quest, ["quest"] = q.Name, ["tribe"] = q.Tribe, ["tribeName"] = Tribes[q.Tribe].Name,
            ["day"] = day, ["rank"] = rank, ["reputation"] = rep, ["cap"] = Required[rank], ["allowancesLeft"] = AllowancesLeft(day),
            ["shown"] = false,   // no client packet: the reputation display wire is not documented (OPEN)
        };
        if (c is not null)
        {
            o["credited"] = c.Credited; o["gained"] = c.Gained; o["rankBefore"] = c.RankBefore;
            if (c.Reason is not null) o["reason"] = c.Reason;
        }
        return o;
    }
}

/// <summary>Self-test: replays work/original-client-run/e27_beast_tribes_replay.json against the table. Sets and restores OF_TRIBE.</summary>
public static class BeastTribeChecks
{
    public static void Run(string projectRoot, Action<bool, string> check)
    {
        var before = Environment.GetEnvironmentVariable(BeastTribeHost.Switch);
        try
        {
            Environment.SetEnvironmentVariable(BeastTribeHost.Switch, null);
            check(BeastTribeHost.Attach(projectRoot) is null, "E27-tribe switch unset: no host");
            Environment.SetEnvironmentVariable(BeastTribeHost.Switch, "1");
            var host = BeastTribeHost.Attach(projectRoot);
            check(host is not null, "E27-tribe switch on: table loads");
            if (host is null) return;
            var fixture = JsonNode.Parse(File.ReadAllText(Path.Combine(projectRoot, "work", "original-client-run", "e27_beast_tribes_replay.json")))!;
            foreach (var c in fixture["hostCases"]!.AsArray()) RunCase(projectRoot, c!, check);
        }
        catch (Exception ex) { check(false, "E27-tribe self-test threw " + ex.GetType().Name + ": " + ex.Message); }
        finally { Environment.SetEnvironmentVariable(BeastTribeHost.Switch, before); }
    }

    private static void RunCase(string projectRoot, JsonNode c, Action<bool, string> check)
    {
        var host = new BeastTribeHost(JsonNode.Parse(File.ReadAllText(Path.Combine(projectRoot, BeastTribeHost.DataPath)))!)
        { PerTribeDaily = (int?)c["perTribeDaily"] };
        var name = (string)c["name"]!;
        var i = 0;
        foreach (var s in c["steps"]!.AsArray())
        {
            i++;
            var now = DateTimeOffset.FromUnixTimeSeconds(15 * 3600L + 86400L * (int)s!["day"]! + 60);
            var m = new JsonObject { ["type"] = "quest-op", ["ctx"] = (long)i, ["op"] = (string)s["op"]!, ["questId"] = (int)s["questId"]! };
            JsonObject? got;
            if ((string)s["op"]! == "accept" && host.BeforeAccept(m, now) is { } refused) got = refused;
            else got = host.AfterQuest(m, new JsonObject { ["type"] = "quest-result", ["accepted"] = (bool?)s["questHostAccepts"] ?? true }, now);
            var ok = s["expect"] is JsonObject want ? got is not null && want.All(kv => JsonNode.DeepEquals(got[kv.Key], kv.Value)) : got is null;
            check(ok, $"E27-tribe {name} step {i} {s["op"]} {s["questId"]} -> {got?.ToJsonString() ?? "null"}");
        }
    }
}
