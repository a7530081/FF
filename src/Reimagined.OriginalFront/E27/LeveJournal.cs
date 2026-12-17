using System.Text.Json.Nodes;

namespace Reimagined.OriginalFront.E27;

/// <summary>
/// E27 c5-sys-leves lane (work/e27/lanes/c5-sys-leves/STATUS.md): the ONE rule set for the battle-leve journal (accept, start, abandon, fail,
/// retry, succeed, claim). It replaces the Codex proposal work/codex/systems/solo-round1/leves/leves.py (Python, caller-supplied "eligible"
/// flag, no 16 cap, raw ExpReward as reward). OF_E27_LEVES=1 opts in to LeveActivity's local accept and abandon operations.
/// Window fill, journal triggers, the leve director and reward flow are still open. Start through claim remain offline rule checks only.
///
/// Data: data/original-client/e27-sys-leves/leve-journal.json (built from the installed TC sheets; MEASURED values):
///   cap 16 = HowToPage 501 text; sequence values = LeveSystemDefine rows 0-3 (GL_SEQ_ACCEPTED 1, GL_SEQ_RETRY 3, GL_SEQ_FINISH 255);
///   gate quests = GuildleveAssignment.Quest[0..1] of the levemete's handler; class jobs = ClassJobCategory row of the leve.
/// INFERRED (kept conservative, owner decisions in STATUS.md): level below ClassJobLevel refused; only one leve running at a time; abandon
/// refunds nothing; retry costs AllowanceCost; both gate quests required; EXP is not granted when ExpReward is 0 (all 191 battle rows).
/// The allowance stock is a required constructor input (no default, no regeneration here). Nothing here was run in the client.
/// </summary>
public sealed class LeveJournal
{
    public const string Switch = "OF_E27_LEVES";
    public static bool SwitchOn() => Environment.GetEnvironmentVariable(Switch) == "1";

    public sealed record Row(int Id, string Name, int ClassJobLevel, int ClassJobCategory, int AllowanceCost, bool CanCancel,
        int TimeLimitMinutes, int MaxDifficulty, int ExpReward, int GilReward, int? Handler, int Levemete = 0, int LevelLevemete = 0);

    public sealed record Result(bool Ok, string Code, string? ClientText);

    /// <summary>Gil from the sheet; Exp null = not decided (ExpReward 0 rows: formula OPEN); items/difficulty bonus OPEN.</summary>
    public sealed record Reward(int LeveId, int Gil, int? Exp, bool ExpOpen);

    public sealed class Entry
    {
        public int LeveId { get; init; }
        public int Sequence { get; set; }
        public bool Running { get; set; }
    }

    public sealed class Catalog
    {
        public Dictionary<int, Row> Rows { get; } = new();
        public Dictionary<int, HashSet<string>> ClassJobs { get; } = new();
        public Dictionary<int, int[]> GateQuests { get; } = new();
        public Dictionary<string, string?> Texts { get; } = new();
        public int AcceptedCap { get; private set; }
        public int SeqAccepted { get; private set; } = -1;
        public int SeqRetry { get; private set; } = -1;
        public int SeqFinish { get; private set; } = -1;

        public static Catalog Load(string path) => Parse(JsonNode.Parse(File.ReadAllText(path))!);

        public static Catalog Parse(JsonNode doc)
        {
            var c = new Catalog();
            c.AcceptedCap = (int?)doc["limits"]?["acceptedCap"] ?? throw new InvalidDataException("limits.acceptedCap missing");
            var seq = doc["sequence"]!.AsObject();
            c.SeqAccepted = (int)seq["GL_SEQ_ACCEPTED"]!;
            c.SeqRetry = (int)seq["GL_SEQ_RETRY"]!;
            c.SeqFinish = (int)seq["GL_SEQ_FINISH"]!;
            foreach (var (k, v) in doc["classJobCategory"]!.AsObject())
                c.ClassJobs[int.Parse(k)] = v!["classJobs"]!.AsArray().Select(x => (string)x!).ToHashSet();
            foreach (var (k, v) in doc["assignments"]!.AsObject())
                c.GateQuests[int.Parse(k)] = v!["gateQuests"]!.AsArray().Select(x => (int)x!).ToArray();
            foreach (var (k, v) in doc["texts"]!.AsObject()) c.Texts[k] = (string?)v;
            foreach (var n in doc["leves"]!.AsArray())
            {
                var r = new Row((int)n!["id"]!, (string)n["name"]!, (int)n["classJobLevel"]!, (int)n["classJobCategory"]!, (int)n["allowanceCost"]!,
                    (bool)n["canCancel"]!, (int)n["timeLimitMinutes"]!, (int)n["maxDifficulty"]!, (int)n["expReward"]!, (int)n["gilReward"]!,
                    (int?)n["handler"], (int?)n["levemete"] ?? 0, (int?)n["levelLevemete"] ?? 0);
                if (!c.Rows.TryAdd(r.Id, r)) throw new InvalidDataException("duplicate leve");
            }
            return c;
        }

        public string? Text(string key) => Texts.TryGetValue(key, out var t) ? t : null;
    }

    readonly Catalog cat;
    readonly List<Entry> accepted = new();
    readonly HashSet<int> completed = new();

    public LeveJournal(Catalog catalog, int allowances)
    {
        if (allowances < 0) throw new ArgumentOutOfRangeException(nameof(allowances));
        cat = catalog;
        Allowances = allowances;
    }

    public int Allowances { get; private set; }
    public IReadOnlyList<Entry> Accepted => accepted;
    public IReadOnlySet<int> Completed => completed;

    // Only the accepted sequence is persisted. Restoring a journal never pays a second allowance or grants completion.
    public static LeveJournal RestoreAccepted(Catalog catalog, int allowances, int[] ids)
    {
        if (ids is null || ids.Length > catalog.AcceptedCap || allowances < 0)
            throw new InvalidDataException("invalid leve journal");
        var journal = new LeveJournal(catalog, allowances);
        foreach (var id in ids)
        {
            if (!catalog.Rows.ContainsKey(id) || journal.Find(id) is not null)
                throw new InvalidDataException("invalid accepted leve");
            journal.accepted.Add(new Entry { LeveId = id, Sequence = catalog.SeqAccepted });
        }
        return journal;
    }

    Result No(string code, string? textKey = null) => new(false, code, textKey is null ? null : cat.Text(textKey));
    Result Yes(string code = "ok", string? textKey = null) => new(true, code, textKey is null ? null : cat.Text(textKey));
    Entry? Find(int id) => accepted.FirstOrDefault(e => e.LeveId == id);

    /// <summary>Accept from the levemete. classJob = sheet column abbreviation (e.g. "THM"); questCompleted answers from the save.</summary>
    public Result Accept(int leveId, string classJob, int level, Func<int, bool> questCompleted)
    {
        if (!cat.Rows.TryGetValue(leveId, out var r)) return No("unknown-leve");
        if (r.Handler is not int h || !cat.GateQuests.TryGetValue(h, out var gates)) return No("no-levemete");
        if (gates.Length == 0 || !gates.All(questCompleted)) return No("gate-closed");
        if (!cat.ClassJobs.TryGetValue(r.ClassJobCategory, out var jobs) || !jobs.Contains(classJob)) return No("classjob");
        if (level < r.ClassJobLevel) return No("level-below");
        if (Find(leveId) is not null) return No("already-accepted");
        if (accepted.Count >= cat.AcceptedCap) return No("cap", "Addon:588");
        if (Allowances < r.AllowanceCost) return No("no-allowance", "LogMessage:1432");
        Allowances -= r.AllowanceCost;
        accepted.Add(new Entry { LeveId = leveId, Sequence = cat.SeqAccepted });
        return Yes();
    }

    public Result Start(int leveId)
    {
        var e = Find(leveId);
        if (e is null) return No("not-accepted");
        if (e.Sequence != cat.SeqAccepted || e.Running) return No("not-startable");
        if (accepted.Any(x => x.Running)) return No("another-running");
        e.Running = true;
        return Yes();
    }

    public Result Abandon(int leveId)
    {
        var e = Find(leveId);
        if (e is null) return No("not-accepted", "LogMessage:1374");
        if (e.Running) return No("running", "LogMessage:1375");
        if (!cat.Rows[leveId].CanCancel) return No("cannot-cancel", "LogMessage:1374");
        accepted.Remove(e);
        return Yes("ok", "LogMessage:1373");
    }

    /// <summary>Timer out, defeat or 中止 (Addon 607): the leve waits for 重新挑戰 (GL_SEQ_RETRY).</summary>
    public Result Fail(int leveId, bool aborted = false)
    {
        var e = Find(leveId);
        if (e is null || !e.Running) return No("not-running");
        e.Running = false;
        e.Sequence = cat.SeqRetry;
        return Yes(aborted ? "aborted" : "failed", aborted ? "LogMessage:1431" : null);
    }

    public Result Retry(int leveId)
    {
        var e = Find(leveId);
        if (e is null || e.Sequence != cat.SeqRetry) return No("not-retryable");
        var cost = cat.Rows[leveId].AllowanceCost;
        if (Allowances < cost) return No("no-allowance", "LogMessage:1432");
        Allowances -= cost;
        e.Sequence = cat.SeqAccepted;
        return Yes("ok", "LogMessage:1372");
    }

    public Result Succeed(int leveId)
    {
        var e = Find(leveId);
        if (e is null || !e.Running) return No("not-running");
        e.Running = false;
        e.Sequence = cat.SeqFinish;
        return Yes();
    }

    /// <summary>Report to the levemete after success. Returns null unless the leve is finished.</summary>
    public Reward? Claim(int leveId)
    {
        var e = Find(leveId);
        if (e is null || e.Sequence != cat.SeqFinish) return null;
        accepted.Remove(e);
        completed.Add(leveId);
        var r = cat.Rows[leveId];
        return r.ExpReward > 0 ? new Reward(leveId, r.GilReward, r.ExpReward, false) : new Reward(leveId, r.GilReward, null, true);
    }

    /// <summary>Offline replay of the journal rules against the shipped catalog; returns the failures (empty = all checks held).</summary>
    public static List<string> SelfCheck(Catalog c)
    {
        var bad = new List<string>();
        void Is(bool ok, string what) { if (!ok) bad.Add(what); }
        Is(c.AcceptedCap == 16, "cap 16 (HowToPage 501)");
        Is(c.SeqAccepted == 1 && c.SeqRetry == 3 && c.SeqFinish == 255, "LeveSystemDefine sequence values");
        Is(c.Rows.Count == 191, "191 battle leves");
        Is(c.Rows.Values.All(r => r.ExpReward == 0), "battle ExpReward all 0");
        var done = new HashSet<int>();
        Func<int, bool> q = done.Contains;
        // 546 追擊任務：驅趕離群的安樂蜥, levemete 蒂爾尼 handler 393217, gate 65756 挑戰理符任務, Lv10, cost 1
        var j = new LeveJournal(c, 2);
        Is(j.Accept(546, "THM", 10, q).Code == "gate-closed", "gate closed before 65756");
        done.Add(65756);
        Is(j.Accept(546, "CRP", 10, q).Code == "classjob", "category 34 refuses CRP");
        Is(j.Accept(546, "THM", 9, q).Code == "level-below", "level below 10 refused");
        Is(j.Accept(546, "THM", 10, q).Ok && j.Allowances == 1, "accept costs 1");
        Is(j.Accept(546, "THM", 10, q).Code == "already-accepted", "no duplicate");
        Is(j.Start(546).Ok && j.Abandon(546).Code == "running", "running leve cannot be abandoned (LogMessage 1375)");
        Is(j.Fail(546).Ok && j.Accepted[0].Sequence == 3, "fail -> GL_SEQ_RETRY");
        Is(j.Start(546).Code == "not-startable", "retry state must be paid first");
        Is(j.Retry(546).Ok && j.Allowances == 0, "retry costs 1");
        Is(j.Start(546).Ok && j.Succeed(546).Ok && j.Accepted[0].Sequence == 255, "success -> GL_SEQ_FINISH");
        var rw = j.Claim(546);
        Is(rw is { Exp: null, ExpOpen: true, Gil: 0 }, "claim: EXP open, gil 0 from sheet");
        Is(j.Claim(546) is null && j.Accepted.Count == 0 && j.Completed.Contains(546), "claim once");
        Is(j.Accept(546, "THM", 10, q).Code == "no-allowance", "no allowance left (LogMessage 1432)");
        // cap: 17 accepts with enough allowance, all gates open
        foreach (var g in c.GateQuests.Values) foreach (var x in g) done.Add(x);
        var k = new LeveJournal(c, 1000);
        var ok = c.Rows.Values.Where(r => r.Handler is not null && r.ClassJobLevel <= 50).OrderBy(r => r.Id).Take(17).ToList();
        var codes = ok.Select(r => k.Accept(r.Id, "THM", 50, q).Code).ToList();
        Is(ok.Count == 17 && codes.Take(16).All(x => x == "ok") && codes[16] == "cap", "17th accept refused at cap 16 (Addon 588)");
        Is(k.Abandon(ok[0].Id).Ok && k.Allowances == 1000 - 16, "abandon refunds nothing");
        return bad;
    }
}
