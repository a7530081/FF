using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

namespace Reimagined.Server;

public sealed record SessionRequest(string? ResumeToken = null);
public sealed record SessionReply(string OwnerId, string Token);
public sealed record CreateCharacterRequest(string RequestId, string Name, string JobId = "THM", JsonElement Appearance = default);
public sealed record ClientCommand(string RequestId, string CharacterId, string Kind, JsonElement Args);
public sealed record CommandReply(bool Accepted, string Reason, ServerState State, object? Result = null);
public sealed record MemberView(string ActorId, string Name, bool IsAi, string JobId,
    IReadOnlyDictionary<string,string>? Equipment=null,IReadOnlyDictionary<string,string>? WornAppearances=null,
    CharacterAppearance? Appearance=null);
public sealed record ServerState(CharacterView Character, string Location, string? PartyId,
    CombatSnapshot? Combat, IReadOnlyList<MemberView> Members, Settlement? LastSettlement,
    long ServerTick, string DesignVersion = "3.1", ScenarioStatus? MainScenario = null, FieldView? Field = null,JumpSnapshot? TownJump = null,
    TerritoryView? Territory = null, FieldWorldView? World = null, Reimagined.Runs.StoryStateView? Quests = null,
    Reimagined.Runs.JobQuestStateView? JobQuests = null)
{
    /// <summary>The contract's state.mode: "field" in the field world, otherwise the location ("town", "dungeon", ...).</summary>
    public string Mode => Location;
}

internal static class Arguments
{
    internal static CharacterAppearance? ReadAppearance(this JsonElement json)
    {
        if (json.ValueKind is JsonValueKind.Null or JsonValueKind.Undefined) return null;
        var look=json.Deserialize<CharacterAppearance>(Program.JsonOptions) ?? throw new RuleException("invalid-appearance","Missing appearance.");
        var fields=json.EnumerateObject().Select(p=>p.Name).ToHashSet(StringComparer.OrdinalIgnoreCase);
        var identityCount=new[]{"raceId","tribeId","gender"}.Count(fields.Contains);
        if (identityCount!=3 && (identityCount!=0 || look.ModelRaceCode!="c0101"))
            throw new RuleException("appearance-identity-incomplete","請一併指定種族、部族與性別。");
        return look;
    }
    internal static int? OptionalId(this JsonElement args,string name) =>
        args.ValueKind == JsonValueKind.Object && args.TryGetProperty(name,out var value) &&
        value.ValueKind == JsonValueKind.Number && value.TryGetInt32(out var id) && id > 0 ? id : null;
    internal static string RequiredString(this JsonElement args, string name) =>
        args.ValueKind == JsonValueKind.Object && args.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String &&
        !string.IsNullOrWhiteSpace(value.GetString()) ? value.GetString()! : throw new RuleException("missing-argument", name);
    internal static string? OptionalString(this JsonElement args, string name) =>
        args.ValueKind == JsonValueKind.Object && args.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String ? value.GetString() : null;
    internal static double Number(this JsonElement args, string name, double fallback = 0) =>
        args.ValueKind == JsonValueKind.Object && args.TryGetProperty(name, out var value) && value.TryGetDouble(out var number) && double.IsFinite(number) ? number : fallback;
    internal static bool Boolean(this JsonElement args, string name, bool fallback = false) =>
        args.ValueKind == JsonValueKind.Object && args.TryGetProperty(name, out var value) && value.ValueKind is JsonValueKind.True or JsonValueKind.False ? value.GetBoolean() : fallback;
}
