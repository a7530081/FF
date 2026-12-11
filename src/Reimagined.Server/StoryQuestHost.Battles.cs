using System.Numerics;
using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Server;

/// <summary>Launch and return of adapted quest battles (qb-adapt-v1; docs/server-v31.md "Quest battles").</summary>
public sealed partial class StoryQuestHost
{
    public long BattlesStarted { get; private set; }
    public List<string> BattleLog { get; } = [];

    /// <summary>quest-battle-start {questId?}: the no-chore launch for clients that do not play the YesNo scene (same reach rule).</summary>
    private object StartBattleCommand(Operation operation, int? questId)
    {
        var career = runs.GetCharacter(operation.OwnerId, operation.CharacterId).Career;
        if (!TryPosition(career.CharacterId, out var territory, out var feet)) throw new RuleException("story-no-position", "請先進入城鎮或野外。");
        if (fields.InCombat(career.CharacterId)) throw new RuleException("in-combat", "戰鬥中無法開始副本戰鬥。");
        var found = Book.BattleAt(career, 0, territory, feet.X, feet.Y, feet.Z);
        if (found is not { } b || (questId is { } q && b.Quest.Id != q))
            throw new RuleException("quest-battle-not-here", "這裡無法開始副本戰鬥：請到發起戰鬥的人物身邊。");
        return StartBattle(operation.OwnerId, operation.CharacterId, b.Quest.Id, b.Step.TodoIndex);
    }

    /// <summary>Move the character from town or field into the battle; on any refusal it is put back where it stood.</summary>
    private object StartBattle(string owner, string characterId, int questId, int todoIndex)
    {
        var battle = Book.Battles.GetValueOrDefault(questId) ?? throw new RuleException("quest-battle-unknown", "沒有這場副本戰鬥。");
        var host = territories.AllMaps.FirstOrDefault(m => m.BgName == battle.HostBg)
            ?? throw new RuleException("quest-battle-not-served", $"副本戰鬥場地（{battle.HostBg}）尚未建置。");
        if (fields.InQuestBattle(characterId)) throw new RuleException("quest-battle-busy", "已在副本戰鬥中。");
        // Save the launch point first (field: Leave persists position and facing; town: Persist), then leave.
        if (fields.Present(characterId)) fields.Leave(characterId, "quest-battle", tick);
        else { town.Persist(characterId); town.Drop(characterId); }
        var career = runs.GetCharacter(owner, characterId).Career;
        var launch = career.TownLocation ?? throw new RuleException("quest-battle-no-launch", "沒有可返回的位置。");
        try { fields.StartQuestBattle(career, battle, todoIndex, host, launch, tick); }
        catch (Exception error) when (error is RuleException or ArgumentException or InvalidOperationException)
        {
            Return(owner, characterId, launch);
            throw new RuleException("quest-battle-start-failed", error.Message);
        }
        BattlesStarted++;
        BattleLog.Add($"{tick} start {characterId} {questId} QB{battle.QuestBattleId}");
        return new { questBattle = new { questId, todoIndex, battle.QuestBattleId, battle.TerritoryTypeId, rule = StoryQuestBattle.Rule, adapted = true, battle.Label,
            launch = new { launch.TerritoryId, launch.X, launch.Y, launch.Z } } };
    }

    /// <summary>Back at the launch point (field: a new visit there; town: placed), grounded near the saved point.</summary>
    private void Return(string owner, string characterId, TownLocation launch)
    {
        var career = runs.GetCharacter(owner, characterId).Career;
        var map = territories.Map(launch.TerritoryId);
        if (map is null) return; // not served any more: the next state request places it by its saved location
        var point = new Vector3((float)launch.X, (float)launch.Y, (float)launch.Z);
        var feet = FieldTerritory.Stand(map.Collision, point, 1f, 6f) ?? point;
        try
        {
            if (map.Kind == "field") fields.EnterAt(career, map.TerritoryId, feet, launch.Facing, tick);
            else town.Place(career, map, feet, launch.Facing, tick);
        }
        catch (Exception error) when (error is RuleException or ArgumentException or InvalidOperationException)
        {
            // Not placed now: the saved location is the launch point, so the next state request resumes the character there.
            BattleLog.Add($"{tick} return-failed {characterId}: {error.Message}");
        }
    }

    /// <summary>Each authority tick: finished battles complete their step (won) and return the player to the launch point.</summary>
    private void TickBattles()
    {
        foreach (var done in fields.TakeFinishedQuestBattles(tick))
        {
            BattleLog.Add($"{tick} {done.Outcome} {done.CharacterId} {done.QuestId}");
            if (done.Outcome == "won")
                try { runs.StoryBattleWon(Op(done.Owner, done.CharacterId, $"story-battle-{done.CharacterId}-{done.QuestId}-{done.TodoIndex}-{done.Nonce}"), Book, done.QuestId, done.TodoIndex); }
                catch (RuleException error) { BattleLog.Add($"{tick} won-not-applied {done.CharacterId}: {error.Code} {error.Message}"); }
            fields.Leave(done.CharacterId, "quest-battle-" + done.Outcome, tick, done.Launch);
            Return(done.Owner, done.CharacterId, done.Launch);
        }
    }

    private bool BattleCommand(Operation operation, string kind, JsonElement args, out object? result)
    {
        result = null;
        switch (kind)
        {
            case "quest-battle-start": result = StartBattleCommand(operation, args.OptionalId("questId")); return true;
            case "quest-battle-leave":
                fields.AbandonQuestBattle(operation.CharacterId, tick);
                result = new { questBattle = new { outcome = "abandoned", returnsInTicks = 0 } };
                return true;
            default: return false;
        }
    }
}
