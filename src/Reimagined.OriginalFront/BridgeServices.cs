using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

public sealed partial class Bridge
{
    private readonly ActivityRouter activities = new();
    private SaucerCounters? saucerCounters;
    private SkillCatalog? optionalSkillCatalog;
    private object[] ReviewJobs()
    {
        var review = optionalSkillCatalog;
        if (review is null) return [];
        return review.Jobs.OrderBy(job => job.Id, StringComparer.Ordinal).Select(job =>
        {
            var source = OptionalJobCatalog.Source(review, job.Id)
                ?? throw new InvalidDataException("Missing reviewed job source");
            return (object)new { job = job.Id, classJobId = source.ClassJobId, questId = source.QuestId,
                startingLevel = source.StartingLevel, requiredLevel = source.RequiredLevel,
                soulCrystalItemId = source.SoulCrystalItemId, reviewOnly = !catalog.Jobs.Any(x => x.Id == job.Id) };
        }).ToArray();
    }

    // Register only after the host has established the character and location.
    private void AttachActivities(string project)
    {
        var ctx = new ActivityContext(project, runs, Op, Career, RoomWarpNow, () => DateTimeOffset.UtcNow, Say);
        activities.Register(CompanyActivity.Attach(ctx));
        activities.Register(LeveActivity.Attach(ctx));
        activities.Register(HuntActivity.Attach(ctx));
        activities.Register(CollectionActivity.Attach(ctx));
        activities.Register(AchievementActivity.Attach(ctx));
        activities.Register(CosmeticsActivity.Attach(ctx));
        activities.Register(RetainerActivity.Attach(ctx));
        activities.Register(WeatherActivity.Attach(ctx));
        activities.Register(FishingActivity.Attach(ctx));
        activities.Register(CardsActivity.Attach(ctx));
        if (saucer != null) saucerCounters = SaucerCounters.Load(project, Say);
        activities.Register(SaucerGamesActivity.Attach(ctx));
        activities.Register(SaucerArcadePracticeActivity.Attach(ctx));
        activities.Register(FateActivity.Attach(ctx));
        activities.Register(BlueBookActivity.Attach(ctx));
        activities.Register(AppearanceActivity.Attach(ctx));
        activities.Register(FlightActivity.Attach(ctx));
        activities.Register(ChapterActivity.Attach(ctx, quests, id => territories.Map(id) != null, id =>
            dutyHost is { FieldAvailable: { } verified } host &&
            host.Catalog.Duties.TryGetValue(id, out var duty) && verified(duty)));
    }

    // Do not echo arbitrary payloads on disabled or malformed requests.
    private static long ContextId(JsonObject m)
    {
        if (m["ctx"] is not JsonValue id) return 0;
        if (id.TryGetValue<long>(out var wide)) return wide;
        return id.TryGetValue<int>(out var small) ? small : 0;
    }

    private static string OperationName(JsonObject m) =>
        m["op"] is JsonValue op && op.TryGetValue<string>(out var name) && name.Length <= 64 ? name : "";

    private static object DisabledResult(string type, string reason, JsonObject message)
    {
        var op = OperationName(message);
        if (type == "saucer-practice-result" && op is not ("status" or "start" or "hit" or "leave")) op = "";
        if (type == "service-result" && op is not ("status" or "progress")) op = "";
        if (type == "flight-result" && op is not ("status" or "inspect")) op = "";
        if (type == "chapters-result" && op is not ("status" or "check")) op = "";
        if (type == "appearance-result" && op is not ("status" or "npc" or "hairstyle")) op = "";
        return new { type, ctx = ContextId(message), op, accepted = false, reason };
    }

    private object SaucerResult(JsonObject m)
    {
        if (saucer is null)
            return DisabledResult(GoldSaucerHost.ResultType, "saucer-disabled", m);
        if (OperationName(m) is "mgp.exchange" or "mini.open" or "mini.reveal" or "mini.settle")
        {
            var state = RoomWarpNow();
            if (state.InCombat || state.InDuty || state.DeathReturning || state.Mounted || state.ZonePending)
                return DisabledResult(GoldSaucerHost.ResultType, "saucer-unavailable", m);
            if (saucerCounters?.Near(OperationName(m), state.Territory, state.Feet) != true)
                return DisabledResult(GoldSaucerHost.ResultType, "saucer-counter-required", m);
        }
        return SaucerServiceHost.Handle(saucer, runs, Op, territory, m);
    }

    private bool HandleActivity(string type, JsonObject message)
    {
        if (type is "hello" or "select" or "event-abort" or "bye" or "zonejump")
        {
            activities.ResetSession();
            return false;
        }
        if (type == "artisan-op")
        {
            if (catalog.Artisans is null)
                Emit(DisabledResult("artisan-result", "artisan-disabled", message));
            else if (OperationName(message) != "actions" || message.Any(p => p.Key is not ("type" or "ctx" or "op")))
                Emit(DisabledResult("artisan-result", "artisan-invalid-query", message));
            else
                Emit(new { type = "artisan-result", ctx = ContextId(message), op = "actions", accepted = true,
                    actions = runs.ArtisanActions(Op("artisan-actions")) });
            return true;
        }
        if (type == "service-index")
        {
            if (Environment.GetEnvironmentVariable("OF_SERVICE_INDEX") != "1")
                Emit(DisabledResult("service-result", "service-index-disabled", message));
            else if (OperationName(message) is not ("status" or "progress") ||
                     message.Any(p => p.Key is not ("type" or "op" or "ctx")))
                Emit(DisabledResult("service-result", "service-invalid-query", message));
            else if (OperationName(message) == "progress")
            {
                try
                {
                    var summary = runs.ReadServiceProgress(Owner, CharacterId, activities.Routes.ToHashSet(StringComparer.Ordinal));
                    var reviewedEntries = runs.ReadOptionalJobEntries(Owner, CharacterId, optionalSkillCatalog);
                    Emit(new { type = "service-result", ctx = ContextId(message), op = "progress", accepted = true, progress = summary, reviewedEntries });
                }
                catch (RuleException)
                {
                    Emit(DisabledResult("service-result", "service-progress-unavailable", message));
                }
            }
            else
                Emit(new { type = "service-result", ctx = ContextId(message), op = "status", accepted = true, attached = Attached() });
            return true;
        }
        if (!type.EndsWith("-op", StringComparison.Ordinal)) return false;
        if (activities.TryHandle(type, message, Emit)) return true;
        if (type is "hunts-op" or "company-op" or "leves-op" or "achievement-op" or "collection-op"
            or "cosmetics-op" or "retainer-op" or "weather-op" or "fishing-op" or "cards-op" or "saucer-games-op" or "saucer-practice-op"
            or "fates-op" or "blue-book-op" or "appearance-op" or "chapters-op" or "flight-op")
        {
            var name = type[..^3];
            Emit(DisabledResult(name + "-result", name + "-disabled", message));
            return true;
        }
        return false;
    }

    // A mounted rules host is not evidence of UI, unlocks, rewards or a playable end-to-end route.
    // Keep this index independent of the save and never return the player or local machine identity.
    internal object Attached() => new
    {
        quests = questHost != null,
        questDefinitions = quests?.Quests.Count ?? 0,
        trialIds = quests?.Quests.Values.Where(q => q.IsTrial).Select(q => q.Id).Order().ToArray() ?? [],
        duty = dutyHost != null,
        dutyDefinitions = dutyHost?.Catalog.Duties.Count ?? 0,
        difficultyChecks = difficultyHost != null,
        expansionDutyChecks = expansionDuties != null,
        inventory = inventory != null,
        classChange = inventory?.ClassChange != null,
        soulChange = inventory?.SoulChange != null,
        artisanClasses = catalog.Artisans?.Classes.Count ?? 0,
        artisanDelivery = questHost?.ArtisanHandIns != null,
        reviewedJobs = ReviewJobs(),
        registeredJobs = catalog.Jobs.Select(j => j.Id).Order(StringComparer.Ordinal).ToArray(),
        travel = travelHost != null,
        housing = housingHost != null,
        estate = estateHost != null,
        saucer = saucer != null,
        crafting = craftHost != null,
        gathering = gatherHost != null,
        repair = e27Repair != null,
        mail = mailHost != null,
        store = storeHost != null,
        market = marketHost != null,
        tribes = e27Tribes != null,
        treasure = treasureHunt != null,
        companion = e27Chocobo != null,
        activities = activities.Routes.ToArray()
    };
}
