using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>Read-only fishing notebook and preparation checks. No catch or time can be supplied by the client.</summary>
internal sealed partial class FishingActivity : ILocalActivity
{
    internal const string Switch = "OF_E27_FISHING";
    private static bool Enabled => Environment.GetEnvironmentVariable(Switch) == "1";
    private readonly ActivityContext context;
    private readonly FishingBook? book;
    public string MessageType => "fishing-op";

    private sealed record Reply(long Ctx, string Op, bool Accepted, string? Reason, object? Data = null)
    {
        public string Type => "fishing-result";
    }

    public static FishingActivity? Attach(ActivityContext context) => Enabled ? new(context) : null;

    private FishingActivity(ActivityContext context)
    {
        this.context = context;
        try { book = context.Runs.LoadFishingBook(context.Project); }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidDataException or
            RuleException or System.Text.Json.JsonException or InvalidOperationException or KeyNotFoundException or
            ArgumentException or OverflowException or FormatException)
        {
            context.Log("Fishing notebook unavailable (" + ex.GetType().Name + ")");
        }
    }

    private static string? Text(JsonNode? value) =>
        value is JsonValue v && v.TryGetValue<string>(out var s) && s.Length <= 32 ? s : null;

    private static long Number(JsonNode? value)
    {
        if (value is not JsonValue v) return -1;
        if (v.TryGetValue<long>(out var n)) return n;
        return v.TryGetValue<int>(out var i) ? i : -1;
    }

    private static int Id(JsonNode? node) => Number(node) is > 0 and <= int.MaxValue and var n ? (int)n : 0;

    private static bool Field(string key, string op) =>
        key is "ctx" or "type" or "op" ||
        key == "spot" && op is "spot" or "prepare" or "cast" ||
        key == "quest" && op is "quest" or "prepare" or "cast" ||
        key is "fish" or "bait" && op is "prepare" or "cast";

    private static string? Unavailable(RoomWarpState state, FisherView player) =>
        state.InDuty || state.InCombat || state.Mounted || state.DeathReturning || state.ZonePending ||
        state.Territory <= 0 || !float.IsFinite(state.Feet.X) || !float.IsFinite(state.Feet.Y) || !float.IsFinite(state.Feet.Z)
            ? "fishing-unavailable" : player.Blocked;

    // Only applies to the journal's named site. Other sites in the sheet have no verified conditions.
    private static string HintWindow(int quest, WeatherReading? weather)
    {
        if (quest is not (66650 or 66652)) return "unlisted";
        if (weather == null) return "unavailable";
        return quest switch
        {
            66650 => weather.Hour is >= 18 or < 6 ? "matches" : "outside-hours",
            66652 => weather.WeatherId == 7 && weather.Name == "小雨" ? "matches" : "rain-required",
            _ => "unlisted"
        };
    }

    public object Handle(JsonObject message)
    {
        if (message is null) return new Reply(0, "", false, "fishing-invalid-request");
        var ctx = message.ContainsKey("ctx") ? Number(message["ctx"]) : 0;
        var op = Text(message["op"]) ?? "";
        Reply Reject(string reason) => new(Math.Max(ctx, 0), op, false, reason);
        Reply Show(object data) => new(ctx, op, true, null, data);
        if (!Enabled) return Reject("fishing-disabled");
        if (Text(message["type"]) != MessageType || ctx < 0 || message.Any(p => !Field(p.Key, op)))
            return Reject("fishing-invalid-request");
        if (op is not ("sync" or "spot" or "quest" or "prepare" or "cast" or "hook"))
            return Reject("fishing-unknown-operation");
        if (book is null) return Reject("fishing-data-unavailable");
        try
        {
            var request = context.Op("fishing-notebook");
            var owner = context.Current();
            if (request.CharacterId != owner.CharacterId || request.OwnerId != owner.OwnerId)
                return Reject("fishing-character-changed");
            var view = context.Runs.ReadFisher(request);
            var location = context.Location();
            var territory = location.Territory;
            int Count(int item) => view.Bags.GetValueOrDefault(item);
            object Site(FishingSite s) => new { s.Spot, s.Territory, s.Name };
            object Guide(FishingRequestGuide q)
            {
                bool here = q.JournalSpots.Any(s => book.Sites[s].Territory == territory);
                var weather = here && q.Quest is 66650 or 66652 ? WeatherActivity.At(context, location, context.UtcNow()) : null;
                return new
                {
                    q.Quest, q.Previous, previousPaid = view.Paid.Contains(q.Previous),
                    registered = view.Registered.Contains(q.Quest),
                    completedAndPaid = view.Paid.Contains(q.Quest),
                    activeSequence = view.Active.TryGetValue(q.Quest, out var seq) ? (int?)seq : null,
                    tradeSequence = q.Sequence, q.Level, levelMet = view.Level >= q.Level,
                    q.Fish, name = book.Fish[q.Fish], needed = q.Count, inBags = Count(q.Fish),
                    missing = Math.Max(0, q.Count - Count(q.Fish)),
                    q.Bait, baitName = book.Baits[q.Bait], baitInBags = Count(q.Bait),
                    q.Mooch, needsLargeFirstFish = q.Quest == 66649, traitCheckOpen = q.Quest == 66647,
                    journalSites = q.JournalSpots.Select(s => Site(book.Sites[s])).ToArray(),
                    q.ListedSpots, hintWindow = !here ? "away" : HintWindow(q.Quest, weather),
                    canCast = false, canTurnIn = false
                };
            }
            if (op == "sync")
            {
                var actions = book.Actions.Where(a => view.Blocked == null && a.Level <= view.Level).ToArray();
                var next = book.Guides.Values.OrderBy(g => g.Quest).FirstOrDefault(g =>
                    view.Paid.Contains(g.Previous) && !view.Paid.Contains(g.Quest));
                return Show(new
                {
                    territory, view.Level, blocked = Unavailable(location, view),
                    localSites = book.Sites.Values.Where(s => s.Territory == territory).Select(Site).ToArray(),
                    heldBait = book.Baits.Where(b => Count(b.Key) > 0)
                        .Select(b => new { item = b.Key, name = b.Value, quantity = Count(b.Key) }).ToArray(),
                    levelCandidates = actions, questHints = book.Guides.Keys.Order().ToArray(),
                    nextJournalHint = next == null ? null : Guide(next),
                    catchLogVerified = false, canCast = false
                });
            }
            if (op == "quest")
                return book.Guides.TryGetValue(Id(message["quest"]), out var guide)
                    ? Show(Guide(guide)) : Reject("fishing-unknown-quest");
            if (op == "hook") return Reject("fishing-no-confirmed-bite");
            if (!book.Sites.TryGetValue(Id(message["spot"]), out var site)) return Reject("fishing-unknown-spot");
            if (location.ZonePending || site.Territory != territory) return Reject("fishing-wrong-territory");
            if (op == "spot")
                return Show(new
                {
                    site = Site(site), candidates = site.Candidates.Select(i =>
                        new { item = i, name = book.Fish[i], inBags = Count(i) }).ToArray(),
                    canCast = false
                });
            if (Unavailable(location, view) is { } blocked) return Reject(blocked);
            var bait = Id(message["bait"]);
            var target = Id(message["fish"]);
            if (!site.Candidates.Contains(target)) return Reject("fishing-unlisted-fish");
            if (!book.Baits.ContainsKey(bait)) return Reject("fishing-unknown-bait");
            if (Count(bait) <= 0) return Reject("fishing-no-bait");
            FishingRequestGuide? hint = null;
            if (message.ContainsKey("quest"))
            {
                if (!book.Guides.TryGetValue(Id(message["quest"]), out hint)) return Reject("fishing-unknown-quest");
                if (hint.Fish != target || hint.Bait != bait || !hint.JournalSpots.Contains(site.Spot))
                    return Reject("fishing-journal-mismatch");
            }
            // Even a matching hint gives neither the exact shore, the current bite nor catch-log proof.
            if (op == "cast") return Reject("fishing-cast-unverified");
            return Show(new
            {
                site = Site(site), fish = target, bait, quantity = Count(bait),
                guide = hint == null ? null : Guide(hint),
                canCast = false, blockers = new[] { "shore", "catch-conditions", "bite" }
            });
        }
        catch (Exception ex) when (ex is RuleException or InvalidOperationException or FormatException or
            KeyNotFoundException or ArgumentException or OverflowException or IOException)
        {
            return Reject("fishing-observation-unavailable");
        }
    }
}
