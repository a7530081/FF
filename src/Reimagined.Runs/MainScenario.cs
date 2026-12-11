using System.Text.Json;

namespace Reimagined.Runs;

public sealed class CampaignProgress
{
    public int? ActiveQuestId { get; set; }
    public SortedSet<int> CompletedQuestIds { get; set; } = [];
    public int RouteClearsAtAcceptance { get; set; }
    public string? RewardJobId { get; set; }
}

public sealed record ScenarioStatus(IReadOnlyList<int> AvailableQuestIds, int? ActiveQuestId,
    IReadOnlyCollection<int> CompletedQuestIds, bool CanComplete, string? RequiredRouteId, string ObjectiveText,
    long RewardCareerExperience = 0);

public sealed class Campaign
{
    private sealed record Step(int Id, string? CityId, int? Issuer, int? Target, string? Route, string Objective, int SourceLevel);
    private readonly List<Step> steps = [];
    private readonly Dictionary<int, Step> byId = [];
    public JsonElement Document { get; }

    public Campaign(JsonElement document)
    {
        Document = document.Clone();
        foreach (var chapter in Document.GetProperty("chapters").EnumerateArray())
        foreach (var row in chapter.GetProperty("quests").EnumerateArray())
        {
            var step = new Step(row.GetProperty("id").GetInt32(), Text(row,"cityId"), Npc(row,"issuer"),
                Npc(row,"target"), Text(row,"requiredRouteId"), Text(row,"objectiveText") ?? "",
                row.TryGetProperty("requiredLevel",out var level) ? Math.Clamp(level.GetInt32(),1,100) : 1);
            if (step.Id <= 0 || string.IsNullOrWhiteSpace(Text(row,"title")) || !byId.TryAdd(step.Id,step))
                throw new InvalidDataException($"Invalid or duplicate main scenario quest {step.Id}");
            steps.Add(step);
        }
        if (steps.Count == 0) throw new InvalidDataException("Main scenario contains no quests.");
    }

    private static string? Text(JsonElement obj,string key) =>
        obj.TryGetProperty(key,out var value) && value.ValueKind == JsonValueKind.String &&
        !string.IsNullOrWhiteSpace(value.GetString()) ? value.GetString() : null;

    private static int? Npc(JsonElement row,string key) =>
        row.TryGetProperty(key,out var contact) && contact.ValueKind == JsonValueKind.Object &&
        contact.TryGetProperty("baseId",out var value) && value.ValueKind == JsonValueKind.Number &&
        value.TryGetInt32(out var id) && id > 0 ? id : null;

    private Step? Next(Career career) => steps.FirstOrDefault(step =>
        (step.CityId is null || step.CityId == (career.OriginTownId ?? "uldah")) &&
        !career.MainScenario.CompletedQuestIds.Contains(step.Id));

    public bool CanEnterStoryBattle(Career career, string route) => steps.Any(step =>
        step.Route == route && (career.MainScenario.ActiveQuestId == step.Id ||
            career.MainScenario.CompletedQuestIds.Contains(step.Id)));

    public ScenarioStatus Status(Career career)
    {
        var progress = career.MainScenario;
        var step = progress.ActiveQuestId is { } active ? byId.GetValueOrDefault(active) : Next(career);
        bool ready = step != null && progress.ActiveQuestId == step.Id && career.ActiveRunId is null &&
            (step.Route is null || career.DungeonClears.GetValueOrDefault(step.Route) > progress.RouteClearsAtAcceptance);
        return new(progress.ActiveQuestId is null && step != null ? [step.Id] : [], progress.ActiveQuestId,
            progress.CompletedQuestIds,ready,step?.Route,step?.Objective ?? "",step == null ? 0 : Reward(career,step));
    }

    private long Reward(Career career,Step step)
    {
        var previous = steps.TakeWhile(q=>q.Id!=step.Id)
            .Where(q=>q.CityId is null || q.CityId==(career.OriginTownId ?? "uldah"))
            .Select(q=>q.SourceLevel).DefaultIfEmpty(1).Max();
        static long Threshold(int level) => 50L*level*(level-1);
        return 100 + Math.Max(0,Threshold(step.SourceLevel)-Threshold(previous));
    }

    internal void Accept(Career career,int questId,int? npcId)
    {
        var step = Next(career);
        if (step is null || step.Id != questId || career.MainScenario.ActiveQuestId.HasValue)
            throw new RuleException("msq-not-available","此主線任務目前無法接取。");
        if (step.Issuer.HasValue && step.Issuer != npcId)
            throw new RuleException("msq-wrong-issuer","請與這項主線的委託人會面。");
        career.MainScenario.ActiveQuestId = step.Id;
        career.MainScenario.RewardJobId = career.SelectedJobId;
        career.MainScenario.RouteClearsAtAcceptance = step.Route is null ? 0 : career.DungeonClears.GetValueOrDefault(step.Route);
    }

    internal void Complete(Career career,int questId,int? npcId)
    {
        if (career.MainScenario.ActiveQuestId != questId || !Status(career).CanComplete)
            throw new RuleException("msq-objective-incomplete","請先完成目前的主線目標。");
        var step = byId[questId];
        if (step.Target.HasValue && step.Target != npcId)
            throw new RuleException("msq-wrong-contact","請向指定的對象回報。");
        career.MainScenario.CompletedQuestIds.Add(questId);
        career.UnlockFlags.Add("msq." + questId);
        career.MainScenario.ActiveQuestId = null;
        career.MainScenario.RouteClearsAtAcceptance = 0;
    }
}

public sealed partial class RunService
{
    public CharacterView UpdateStoryQuest(Operation operation, Campaign campaign, int questId, int? npcId, bool accept) =>
        store.Mutate(operation,new { kind = accept ? "msq-accept" : "msq-complete", operation.CharacterId, questId, npcId },state =>
        {
            var career = Own(state,operation);
            RequireOutsideRunOrField(state,career);
            if (accept) campaign.Accept(career,questId,npcId);
            else
            {
                var reward = campaign.Status(career).RewardCareerExperience;
                var job = career.MainScenario.RewardJobId ?? career.SelectedJobId;
                campaign.Complete(career,questId,npcId);
                GrantQuestReward(career,questId);
                AddCareerExperience(career,job,reward);
                career.MainScenario.RewardJobId = null;
            }
            return View(state,career);
        });
}
