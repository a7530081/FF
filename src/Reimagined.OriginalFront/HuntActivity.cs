using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront.E27;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

// The log is reference-only. It is separate from the board's explicitly issued daily and weekly bills.
internal sealed partial class HuntActivity : ILocalActivity
{
    private sealed record Board(int Company, int Quest, int Instance, Vector3 Feet);
    private sealed record Posting(int Order, DateTimeOffset Starts, DateTimeOffset Ends);
    private sealed record Offer(string Owner, string Job, int Instance, int Kind, Posting Posting, string Id);
    private sealed record Mark(int Id, int NameId, string Name, int[] Areas);
    private sealed record Note(int Row, string Name, Mark[] Targets);
    private sealed record Reply(long ctx, bool accepted, string? reason, object? data = null)
    {
        public string type => "hunts-result";
    }

    private readonly ActivityContext context;
    private readonly HuntBills? bills;
    private readonly Dictionary<int, Board> boards = [];
    private readonly Dictionary<int, Note> notes = [];
    private readonly Dictionary<int, int[]> quests = [];
    private readonly Dictionary<int, Posting> postings = [];
    private readonly HashSet<string> credited = new(StringComparer.Ordinal);
    private DateTimeOffset latestTime;
    private Offer? offer;

    public string MessageType => "hunts-op";
    public static HuntActivity? Attach(ActivityContext context) => HuntBills.On ? new(context) : null;

    private HuntActivity(ActivityContext context)
    {
        this.context = context;
        // A missing or invalid reference table must not disable the other system.
        try
        {
            LoadNotes(Path.Combine(context.Project, "data/original-client/e27-open-hunting-log/hunting-log.json"));
        }
        catch (Exception e) when (BadData(e))
        {
            notes.Clear();
            quests.Clear();
            context.Log($"Hunting log unavailable ({e.GetType().Name})");
        }
        try
        {
            LoadBoard(128, 2004438, 4889754, 1, 67100);
            LoadBoard(132, 2004439, 4889750, 2, 67099);
            LoadBoard(130, 2004440, 4889667, 3, 67101);
            bills = HuntBills.Attach(context.Project, context.Log);
        }
        catch (Exception e) when (BadData(e))
        {
            boards.Clear();
            context.Log($"Hunt boards unavailable ({e.GetType().Name})");
        }
    }

    private static bool BadData(Exception e) => e is IOException or UnauthorizedAccessException or InvalidDataException
        or JsonException or FormatException or InvalidOperationException or KeyNotFoundException or ArgumentException
        or OverflowException or RuleException;

    private static int I(JsonElement element, string field) => element.GetProperty(field).GetInt32();
    private static string Text(JsonElement element, string field) =>
        element.GetProperty(field).GetString() is { } s && !string.IsNullOrWhiteSpace(s) ? s : throw new InvalidDataException(field);

    private void LoadBoard(int area, int eobj, int instance, int company, int quest)
    {
        using var file = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(context.Project, $"data/original-client/npcs/{area}.json")));
        var root = file.RootElement;
        var board = root.GetProperty("eobjs").EnumerateArray().Single(x => I(x, "eobjBaseId") == eobj);
        var xyz = board.GetProperty("position").EnumerateArray().Select(x => x.GetSingle()).ToArray();
        if (Text(root, "schema") != "original-client-npcs/1" || I(root, "territory") != area ||
            I(board, "instanceId") != instance || Text(board, "layerClass") != "base" ||
            xyz.Length != 3 || !xyz.All(float.IsFinite)) throw new InvalidDataException("hunt board placement");
        boards.Add(area, new(company, quest, instance, new(xyz[0], xyz[1], xyz[2])));
    }

    private void LoadNotes(string path)
    {
        using var file = JsonDocument.Parse(File.ReadAllBytes(path));
        var root = file.RootElement;
        var policy = root.GetProperty("consumerPolicy");
        if (I(root, "schemaVersion") != 1 || new[] { "enabled", "creditKills", "unlock", "awardExp" }
            .Any(flag => policy.GetProperty(flag).ValueKind != JsonValueKind.False))
            throw new InvalidDataException("hunting log policy");

        var targets = new Dictionary<int, Mark>();
        foreach (var target in root.GetProperty("targets").EnumerateArray())
        {
            int id = I(target, "monsterNoteTargetId"), name = I(target, "bnpcNameId");
            var areas = target.GetProperty("spawnTerritories").EnumerateObject().Select(x =>
                int.TryParse(x.Name, out var area) && area > 0 && I(x.Value, "count") > 0 ? area
                    : throw new InvalidDataException("hunting log area")).ToArray();
            if (name <= 0 || id <= 0) throw new InvalidDataException("hunting log target");
            targets.Add(id, new(id, name, Text(target, "bnpcNameTc"), areas));
        }
        var unlocks = root.GetProperty("unlockQuests").EnumerateArray().ToLookup(x => Text(x, "classAbbrFromNativeId"), x => I(x, "questId"));
        foreach (var group in root.GetProperty("groups").EnumerateArray())
        {
            int first = I(group, "rowBase");
            bool company = group.TryGetProperty("grandCompanyIdInferred", out var inferred);
            if (company)
            {
                if (inferred.GetInt32() is < 1 or > 3 || inferred.GetInt32() * 1_000_000 != first)
                    throw new InvalidDataException("hunting log company");
            }
            else
            {
                string job = Text(group, "abbr");
                int id = I(group, "classJobId");
                int[] ids = unlocks[job].ToArray();
                if (id <= 0 || QuestCatalog.ClassJobIds.GetValueOrDefault(job) != id || first != id * 10_000 ||
                    ids.Length == 0 || ids.Any(x => x <= 0)) throw new InvalidDataException("hunting log class");
                quests.Add(first, ids);
            }
            var pages = group.GetProperty("pages");
            if (pages.GetArrayLength() != 50) throw new InvalidDataException("hunting log pages");
            foreach (var page in pages.EnumerateArray())
            {
                int index = I(page, "page"), row = I(page, "rowId");
                var marks = page.GetProperty("targets").EnumerateArray().Select(x =>
                {
                    var match = targets[I(x, "monsterNoteTargetId")];
                    return match.NameId == I(x, "bnpcNameId") && match.Name == Text(x, "bnpcNameTc")
                        ? match : throw new InvalidDataException("hunting log join");
                }).ToArray();
                if (index is < 1 or > 50 || row != first + index || (marks.Length == 0) != (company && index > 30))
                    throw new InvalidDataException("hunting log page");
                if (marks.Length > 0) notes.Add(row, new(row, Text(page, "name"), marks));
            }
        }
        if (notes.Count != 540 || quests.Count != 9 || quests.Values.Sum(x => x.Length) != 17)
            throw new InvalidDataException("hunting log coverage");
    }

    // Only a trusted board scheduler can call this. Neither a UI request nor the clock chooses the bill.
    // No default reset hour, elite spawn, or schedule is inferred from row order.
    internal bool Post(int kind, int order, DateTimeOffset starts, DateTimeOffset ends)
    {
        var now = Now();
        if (!HuntBills.On || bills is null || bills.Describe(kind, order).Count == 0 ||
            starts > now || now >= ends || (postings.TryGetValue(kind, out var old) && starts < old.Ends)) return false;
        postings[kind] = new(order, starts, ends);
        if (offer?.Kind == kind) offer = null;
        Refresh(now);
        return true;
    }

    // A clock correction cannot revive an expired posting.
    private DateTimeOffset Now()
    {
        var current = context.UtcNow();
        if (current > latestTime) latestTime = current;
        return latestTime;
    }

    private void Refresh(DateTimeOffset now)
    {
        string Period(int kind)
        {
            if (!postings.TryGetValue(kind, out var p) || now < p.Starts || now >= p.Ends) return "";
            return $"{p.Order}/{p.Starts.UtcTicks}/{p.Ends.UtcTicks}";
        }
        bills!.Period = Period(0);
        bills.WeeklyPeriod = Period(4);
    }

    private static long Number(JsonNode? node) =>
        node is JsonValue value && value.TryGetValue<long>(out var a) ? a :
        node is JsonValue n && n.TryGetValue<int>(out var b) ? b : -1;

    private static string? String(JsonNode? node) =>
        node is JsonValue value && value.TryGetValue<string>(out var s) ? s : null;

    private static string Identity(Career c) => $"{c.OwnerId.Length}/{c.OwnerId}/{c.CharacterId}";

    private bool IsCurrent(Career c)
    {
        if (string.IsNullOrWhiteSpace(c.CharacterId) || string.IsNullOrWhiteSpace(c.OwnerId) ||
            string.IsNullOrWhiteSpace(c.SelectedJobId) || c.UnlockedJobs?.Contains(c.SelectedJobId) != true ||
            c.Progress is null || !c.Progress.ContainsKey(context.Runs.Catalog.ProgressionTrack(c.SelectedJobId))) return false;
        var actor = context.Op("hunts-actor");
        return actor.OwnerId == c.OwnerId && actor.CharacterId == c.CharacterId;
    }

    private string? Authority(Career c, RoomWarpState location, out int company)
    {
        company = 0;
        if (CompanyActivityRules.VerifiedRank(c) is not { } rank || rank.Rank < 9) return "hunts-rank";
        company = rank.Company;
        int quest = boards.Values.Single(b => b.Company == rank.Company).Quest;
        if (c.ClientQuests?.Completed is not { } done || !done.Contains(quest) || !c.RewardedQuestIds.Contains(quest) ||
            !location.CompletedQuests.Contains(quest) ||
            boards.Values.Any(b => b.Quest != quest && (done.Contains(b.Quest) || c.RewardedQuestIds.Contains(b.Quest))))
            return "hunts-unlock-quest";
        return context.Runs.PermanentLevel(c, c.SelectedJobId) is >= 50 and <= 100 ? null : "hunts-level";
    }

    private Reply Log(long ctx, Career c, RoomWarpState s, bool company, long page)
    {
        if (notes.Count == 0) return new(ctx, false, "hunts-log-unavailable");
        if (page is < 1 or > 50) return new(ctx, false, "hunts-page");
        var selected = context.Runs.Catalog.Job(c.SelectedJobId);
        int first = company ? CompanyActivityRules.PaidCompany(c) * 1_000_000 :
            QuestCatalog.ClassJobIds.GetValueOrDefault(selected.BaseJobId ?? selected.Id) * 10_000;
        if (!notes.TryGetValue(first + (int)page, out var note)) return new(ctx, false, "hunts-page-unavailable");
        var completed = quests.GetValueOrDefault(first, []).Where(q => c.ClientQuests?.Completed.Contains(q) == true
            && c.RewardedQuestIds.Contains(q) && s.CompletedQuests.Contains(q)).ToArray();
        return new(ctx, true, null, new
        {
            referenceOnly = true, inferredCompany = company, completedSourceQuests = completed, row = note.Row, name = note.Name,
            targets = note.Targets.Select(m => new { target = m.Id, bnpcNameId = m.NameId, name = m.Name,
                candidateHere = m.Areas.Contains(s.Territory), candidateAreas = m.Areas }).ToArray()
        });
    }

    public object Handle(JsonObject message)
    {
        long ctx = 0;
        Reply Reject(string reason) => new(ctx, false, reason);
        try
        {
            if (message is null || (message.ContainsKey("ctx") && Number(message["ctx"]) < 0)) return Reject("hunts-invalid-context");
            if (message.ContainsKey("ctx")) ctx = Number(message["ctx"]);
            if (!HuntBills.On) return Reject("hunts-disabled");
            string? op = String(message["op"]);
            if (op is not ("board" or "accept" or "status" or "log" or "company-log")) return Reject("hunts-operation");
            bool log = op is "log" or "company-log";
            if ((message.ContainsKey("type") && String(message["type"]) != MessageType) || message.Any(k => k.Key switch
                {
                    "type" or "op" or "ctx" => false,
                    "page" => !log,
                    "orderType" => log,
                    "instance" => op is not ("board" or "accept"),
                    "offer" => op != "accept",
                    _ => true
                })) return Reject("hunts-fields");

            var actor = context.Current();
            if (!IsCurrent(actor)) return Reject("hunts-actor");
            var here = context.Location();
            var key = Identity(actor);
            if (offer is { } old && (old.Owner != key || old.Job != actor.SelectedJobId)) offer = null;
            if (here.ZonePending || here.DeathReturning || here.InDuty || here.Territory <= 0) return Reject("hunts-location");
            if (log) return Log(ctx, actor, here, op == "company-log", Number(message["page"]));
            if (bills is null) return Reject("hunts-unavailable");
            if (Number(message["orderType"]) is not (0 or 4)) return Reject("hunts-order-type");
            int type = (int)Number(message["orderType"]);
            if (Authority(actor, here, out int gc) is { } error) return Reject(error);
            var now = Now();
            Refresh(now);
            var held = bills.View(key, type);
            if (op == "status") return new Reply(ctx, true, null, new { orderType = type, progress = held, payouts = false });
            if (here.InCombat || here.Mounted || !boards.TryGetValue(here.Territory, out var board) || board.Company != gc ||
                Number(message["instance"]) != board.Instance) return Reject("hunts-board");
            float distance = Vector3.Distance(board.Feet, here.Feet);
            if (!float.IsFinite(distance) || distance > 8f) return Reject("hunts-distance");
            if (!postings.TryGetValue(type, out var post) || now < post.Starts || now >= post.Ends) return Reject("hunts-no-posting");
            if (held.Count != 0) return Reject("bill-held");
            if (op == "board")
            {
                offer = new(key, actor.SelectedJobId, board.Instance, type, post, Guid.NewGuid().ToString("N"));
                return new Reply(ctx, true, null, new { orderType = type, order = post.Order, offer = offer.Id,
                    expires = post.Ends, lines = bills.Describe(type, post.Order), payouts = false });
            }
            if (offer is not { } quote || quote.Owner != key || quote.Instance != board.Instance || quote.Kind != type ||
                quote.Posting != post || quote.Job != actor.SelectedJobId || quote.Id != String(message["offer"]))
                return Reject("hunts-stale-offer");
            offer = null;
            if (bills.Accept(key, type, post.Order, unlocked: true) is { } reason) return Reject(reason);
            return new Reply(ctx, true, null, new { orderType = type, progress = bills.View(key, type), payouts = false });
        }
        catch (Exception e) when (BadData(e)) { return Reject("hunts-invalid"); }
    }

    public void Observe(ActivityDefeat defeat)
    {
        if (!HuntBills.On || bills is null || postings.Count == 0 || defeat.DutyInstance.HasValue ||
            defeat.Territory <= 0 || defeat.BNpcNameId <= 0 || string.IsNullOrWhiteSpace(defeat.Receipt) ||
            defeat.Receipt.StartsWith("duty/", StringComparison.Ordinal)) return;
        try
        {
            var c = context.Current();
            var here = context.Location();
            if (here.Territory != defeat.Territory || here.InDuty || here.ZonePending || here.DeathReturning ||
                !IsCurrent(c) || Authority(c, here, out _) is not null) return;
            if (credited.Contains(defeat.Receipt)) return;
            Refresh(Now());
            // No FATE or participation evidence is present in ActivityDefeat. No handbook counting or payout here.
            if (bills.OnKill(Identity(c), defeat.Receipt, defeat.Territory, defeat.BNpcNameId,
                fateId: null, requireFieldPlacement: true) > 0)
                credited.Add(defeat.Receipt);
        }
        catch (Exception e) when (BadData(e)) { context.Log("Hunt observation refused: state unavailable"); }
    }
}
