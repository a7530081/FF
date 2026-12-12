using System.Numerics;
using Reimagined.Runs;

namespace Reimagined.Server;

/// <summary>
/// E27 quest-battle (OF_QUEST_BATTLE=instance on the original-client host, default off; work/e26/specs/wp-quest-battle.md section 4.5): the solo
/// instanced quest battle runs on the existing quest-battle machinery of FieldWorld.QuestBattle.cs (battle map of Kind "quest-battle" over the
/// host field's collision, waves, force-engaged enemies, KO = lost, win = the last wave down, stalemate guard). What this partial adds:
/// a start with an explicit companion choice (solo by default: CFC ContentMemberType 1), a zero-enemy battle that never wins by itself
/// (stage-1 entry / exit measurement), the current outcome for the host, and an end decided by the host (time limit, the client's leave,
/// test aids). Nothing here is used by the story server or by the default original-client path.
/// </summary>
public sealed partial class FieldWorlds
{
    /// <summary>Start an instanced quest battle. The caller has already left the launch field (its saved location = <paramref name="launch"/>).</summary>
    public void StartQuestBattleInstance(Career career, StoryQuestBattle def, TerritoryMap host, TownLocation launch, long tick, bool companions)
    {
        if (sessions.ContainsKey(career.CharacterId)) throw new RuleException("quest-battle-busy", "請先離開目前的區域。");
        var field = BattleField(def, host);
        var feet = FieldTerritory.Stand(field.Map.Collision, new Vector3((float)def.StartX, (float)def.StartY, (float)def.StartZ))
            ?? throw new RuleException("quest-battle-no-floor", $"QuestBattle {def.QuestBattleId}: no standable floor at the start point.");
        PrepareBattleRoutes(field, def, feet);
        var battle = new QuestBattleRun { Def = def, TodoIndex = 0, Launch = launch, StartedAt = tick, Instance = true };
        Start(career, field, feet, def.StartYaw, tick, null, null, companions: companions, battle: battle);
    }

    /// <summary>The outcome of the character's quest battle (won / lost / stalemate / timeout / abandoned), or null while it runs or when none.</summary>
    public string? QuestBattleOutcome(string characterId) => sessions.TryGetValue(characterId, out var s) && s.Battle is { } b ? b.Outcome : null;

    /// <summary>End the running quest battle with an outcome the host decided (time limit, leave, test aid). Abandon returns at once; the other
    /// outcomes keep the result delay (QuestBattleReturnSeconds). Nothing happens when no battle runs or its result is in.</summary>
    public bool EndQuestBattle(string characterId, string outcome, long tick)
    {
        if (!sessions.TryGetValue(characterId, out var s) || s.Battle is not { Outcome: null } b) return false;
        Finish(s, b, outcome, tick);
        if (outcome == "abandoned") b.EndsAt = tick;
        return true;
    }

    /// <summary>Living enemies of the character's quest battle (checks and logs).</summary>
    public int QuestBattleEnemiesAlive(string characterId) =>
        sessions.TryGetValue(characterId, out var s) && s.Battle is not null ? s.QuestMonsters.Values.Count(m => m.State != MonsterState.Dead) : 0;
}
