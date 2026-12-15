using System.Text.Json;

namespace Reimagined.Runs;

// Instanced quest battles as labelled adaptations (rule qb-adapt-v1, data/story/msq/quest-battle-adaptations.json,
// tools/story/build_quest_battle_adaptations.py; docs/server-v31.md "Quest battles (qb-adapt-v1)"). The step machine only
// knows that a ToDo is a battle launched from an NPC; the field world runs the duty and reports won/lost.

public sealed record StoryBattleEnemy(string Param, long LevelId, int BNpcBaseId, int BNpcNameId, string DisplayName, string NameStatus,
    string NameBasis, int Wave, bool Boss, double X, double Y, double Z, double Yaw, int ModelChara, double Scale);
/// <summary>A party NPC placement. Wave = the wave of the duty at which it joins (1 = at the start; later phases join with their first wave).</summary>
public sealed record StoryBattleAlly(string Param, long LevelId, int BNpcBaseId, string DisplayName, string NameBasis, double X, double Y, double Z,
    double Yaw, string Role, string Kit, string Rules, int Wave = 1, int BNpcNameId = 0, string NameStatus = "");
public sealed record StoryBattleTalk(string Key, string Text, string? Speaker, string Trigger);
public sealed record StoryBattleWave(int Wave, string Trigger, IReadOnlyList<string> Members, string Basis);
public sealed record StoryBattleCutscene(string Define, int CutsceneId, string Path, string Play, string Basis);
public sealed record StoryQuestBattle(int QuestId, string QuestName, int QuestBattleId, int TerritoryTypeId, string TerritoryTypeName, string HostBg,
    int LaunchTodoIndex, int ResultTodoIndex, int YesNoScene, string? YesNoTitle, int Level, string LevelBasis, string Label,
    double StartX, double StartY, double StartZ, double StartYaw, string StartBasis, IReadOnlyList<StoryBattleWave> Waves,
    IReadOnlyList<StoryBattleEnemy> Enemies, IReadOnlyList<string> WinParams, string WinText, string WinBasis, string LoseRule,
    string TimeLimitNote, IReadOnlyList<StoryBattleAlly> Allies, IReadOnlyList<StoryBattleTalk> Talk, IReadOnlyList<StoryBattleCutscene> Cutscenes,
    IReadOnlyList<string> NotUsed, IReadOnlyList<string> Sources, string LaunchKind = "npc")
{
    public const string Rule = "qb-adapt-v1";
    [System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public int ProtectedAllyLevelRow { get; init; }
    /// <summary>The first party NPC (the single ally of the earlier battles); null when the duty has none.</summary>
    public StoryBattleAlly? Ally => Allies.Count > 0 ? Allies[0] : null;
}

public sealed partial class StoryBook
{
    private readonly Dictionary<int, StoryQuestBattle> battles = [];
    /// <summary>Adapted quest battles by quest id.</summary>
    public IReadOnlyDictionary<int, StoryQuestBattle> Battles => battles;

    /// <summary>Read data/story/msq/quest-battle-adaptations.json. Missing or unreadable: no battles (the steps stay blocked).</summary>
    public static IReadOnlyDictionary<int, StoryQuestBattle> LoadBattles(string path)
    {
        var result = new Dictionary<int, StoryQuestBattle>();
        if (!File.Exists(path)) return result;
        try
        {
            using var document = JsonDocument.Parse(File.ReadAllBytes(path));
            foreach (var b in document.RootElement.GetProperty("battles").EnumerateArray())
            {
                static double[] Xyz(JsonElement e) => e.EnumerateArray().Select(v => v.GetDouble()).ToArray();
                static string? S(JsonElement e, string k) => e.TryGetProperty(k, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() : null;
                var start = b.GetProperty("start");
                var sp = Xyz(start.GetProperty("position"));
                var enemies = b.GetProperty("enemies").EnumerateArray().Select(e =>
                {
                    var p = Xyz(e.GetProperty("position"));
                    return new StoryBattleEnemy(S(e, "param")!, e.GetProperty("levelId").GetInt64(), e.GetProperty("bNpcBaseId").GetInt32(),
                        e.GetProperty("bNpcNameId").GetInt32(), S(e, "displayName") ?? "", S(e, "nameStatus") ?? "", S(e, "nameBasis") ?? "",
                        e.GetProperty("wave").GetInt32(), e.GetProperty("boss").GetBoolean(), p[0], p[1], p[2], e.GetProperty("yaw").GetDouble(),
                        e.GetProperty("modelChara").GetInt32(), e.GetProperty("scale").GetDouble());
                }).ToArray();
                static StoryBattleAlly ReadAlly(JsonElement a)
                {
                    var p = Xyz(a.GetProperty("position"));
                    return new(S(a, "param")!, a.GetProperty("levelId").GetInt64(), a.GetProperty("bNpcBaseId").GetInt32(), S(a, "displayName") ?? "",
                        S(a, "nameBasis") ?? "", p[0], p[1], p[2], a.GetProperty("yaw").GetDouble(), S(a, "role") ?? "damage", S(a, "kit") ?? "", S(a, "rules") ?? "",
                        a.TryGetProperty("wave", out var w) && w.ValueKind == JsonValueKind.Number ? w.GetInt32() : 1,
                        a.TryGetProperty("bNpcNameId", out var n) && n.ValueKind == JsonValueKind.Number ? n.GetInt32() : 0, S(a, "nameStatus") ?? "");
                }
                var allies = b.TryGetProperty("allies", out var list) && list.ValueKind == JsonValueKind.Array
                    ? list.EnumerateArray().Select(ReadAlly).ToArray()
                    : b.GetProperty("ally") is { ValueKind: JsonValueKind.Object } single ? [ReadAlly(single)] : Array.Empty<StoryBattleAlly>();
                var win = b.GetProperty("win");
                var battle = new StoryQuestBattle(b.GetProperty("questId").GetInt32(), S(b, "questName") ?? "", b.GetProperty("questBattleId").GetInt32(),
                    b.GetProperty("territoryTypeId").GetInt32(), S(b, "territoryTypeName") ?? "", S(b, "hostBg") ?? "",
                    b.GetProperty("launchTodoIndex").GetInt32(), b.GetProperty("resultTodoIndex").GetInt32(), b.GetProperty("yesNoScene").GetInt32(),
                    S(b, "yesNoTitle"), b.GetProperty("level").GetInt32(), S(b, "levelBasis") ?? "", S(b, "label") ?? "",
                    sp[0], sp[1], sp[2], start.GetProperty("yaw").GetDouble(), S(start, "basis") ?? "",
                    b.GetProperty("waves").EnumerateArray().Select(w => new StoryBattleWave(w.GetProperty("wave").GetInt32(), S(w, "trigger") ?? "",
                        w.GetProperty("members").EnumerateArray().Select(m => m.GetString()!).ToArray(), S(w, "basis") ?? "")).ToArray(),
                    enemies, win.GetProperty("params").EnumerateArray().Select(m => m.GetString()!).ToArray(), S(win, "text") ?? "", S(win, "basis") ?? "",
                    (S(b.GetProperty("lose"), "kind") ?? "player-ko") + "; retry: " + S(b.GetProperty("lose"), "retry"), S(b, "timeLimitNote") ?? "", allies,
                    b.GetProperty("talk").EnumerateArray().Select(t => new StoryBattleTalk(S(t, "key")!, S(t, "text") ?? "", S(t, "speaker"), S(t, "trigger") ?? "")).ToArray(),
                    b.GetProperty("cutscenes").EnumerateArray().Select(c => new StoryBattleCutscene(S(c, "define")!, c.GetProperty("cutsceneId").GetInt32(),
                        S(c, "path") ?? "", S(c, "play") ?? "", S(c, "basis") ?? "")).ToArray(),
                    b.GetProperty("notUsed").EnumerateArray().Select(n => n.GetString() ?? "").ToArray(),
                    b.GetProperty("sources").EnumerateArray().Select(n => n.GetString() ?? "").ToArray(), S(b, "launchKind") ?? "npc");
                result[battle.QuestId] = battle;
            }
        }
        catch (Exception error) when (error is JsonException or KeyNotFoundException or InvalidOperationException or IndexOutOfRangeException)
        {
            result.Clear();
        }
        return result;
    }

    /// <summary>The current, unfinished battle step of an active quest launched by this NPC within reach of (x, y, z); else null.</summary>
    public (StoryQuest Quest, StoryStep Step, StoryQuestBattle Battle)? BattleAt(Career career, int npcId, int territory, double x, double y, double z)
    {
        foreach (var (questId, state) in career.Story.Active)
        {
            if (!quests.TryGetValue(questId, out var quest) || !battles.TryGetValue(questId, out var battle)) continue;
            var seq = CurrentSeq(quest, state);
            var step = quest.Steps.FirstOrDefault(s => s.Seq == seq && s.Type == "battle" && !StepDone(s, state));
            if (step is null) continue;
            var launch = step.Targets.FirstOrDefault();
            if (launch is null || (npcId != 0 && launch.Id != npcId) || !Reach(launch.Where, territory, x, y, z, ReachRange)) continue;
            return (quest, step, battle);
        }
        return null;
    }
}

public sealed partial class RunService
{
    /// <summary>A won quest battle completes its battle ToDo (idempotent per operation; the step must still be current).</summary>
    public CharacterView StoryBattleWon(Operation operation, StoryBook book, int questId, int todoIndex) =>
        store.Mutate(operation, new { kind = "story-battle-won", operation.CharacterId, questId, todoIndex }, state =>
        {
            var career = Own(state, operation);
            var quest = book.Quests.GetValueOrDefault(questId) ?? throw new RuleException("story-unknown-quest", "Unknown quest.");
            if (!career.Story.Active.TryGetValue(questId, out var progress)) throw new RuleException("story-not-active", "任務未進行中。");
            var step = quest.Steps.FirstOrDefault(s => s.TodoIndex == todoIndex && s.Type == "battle")
                ?? throw new RuleException("story-not-a-battle", "這個步驟不是副本戰鬥。");
            if (StoryBook.StepDone(step, progress)) return View(state, career);
            if (StoryBook.CurrentSeq(quest, progress) != step.Seq) throw new RuleException("story-out-of-order", "還不能進行這個步驟。");
            progress.Done.Add("t" + todoIndex);
            foreach (var t in step.Targets) progress.Done.Add($"t{todoIndex}:{t.Id}");
            RecordStory(career, "battle-won", quest, step, []);
            if (StoryBook.CurrentSeq(quest, progress) == -1) TurnInStory(book, career, quest);
            return View(state, career);
        });
}
