using System.Numerics;
using Reimagined.Runs;

namespace Reimagined.Server;

/// <summary>QB60 trial. TC QIB_TODO002 and the only type 45 in 301. Timing and reach inferred.</summary>
public sealed class InquestPickup
{
    public const int BaseId=2002279, Layout=4285063;
    public static readonly Vector3 Position=new(458.884f,304.806f,-279.591f);
    public bool Ready { get; private set; }
    private bool collected;
    public bool AfterWave(StoryQuestBattle def,int wave,Func<string,bool> dead)
    {
        if (!collected && def is {QuestBattleId:60,QuestId:66448,TerritoryTypeId:301,Waves.Count:4,Enemies.Count:10}
            && wave==def.Waves[^1].Wave && def.Waves[^1].Members is ["INIT_POP_ALDLEC"] && dead("INIT_POP_ALDLEC"))
            Ready=true;
        return Ready;
    }
    public bool Take(int obj,int layout,Vector3 feet)
    {
        if (!Ready || obj!=BaseId || layout!=Layout || !(Vector3.DistanceSquared(feet,Position)<=25f)) return false;
        collected=true;
        Ready=false;
        return true;
    }
}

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
        StartQuestBattleInstance(career, def, host, launch, tick, companions, null);
    }

    private void StartQuestBattleInstance(Career career, StoryQuestBattle def, TerritoryMap host, TownLocation launch, long tick,
        bool companions, ArchonRun? archon)
    {
        if ((def.QuestId == 70057 || def.QuestBattleId == 5060) && archon == null) throw ArchonRequired();
        if (sessions.ContainsKey(career.CharacterId)) throw new RuleException("quest-battle-busy", "請先離開目前的區域。");
        var field = BattleField(def, host);
        var feet = FieldTerritory.Stand(field.Map.Collision, new Vector3((float)def.StartX, (float)def.StartY, (float)def.StartZ))
            ?? throw new RuleException("quest-battle-no-floor", $"QuestBattle {def.QuestBattleId}: no standable floor at the start point.");
        PrepareBattleRoutes(field, def, feet);
        var battle = new QuestBattleRun { Def = def, TodoIndex = 0, Launch = launch, StartedAt = tick, Instance = true, Archon = archon };
        if (def is {QuestBattleId:60,QuestId:66448,TerritoryTypeId:301}) battle.Pickup=new InquestPickup();
        Start(career, field, feet, def.StartYaw, tick, null, null, companions: companions && def.Allies.Count==0, battle: battle);
        archon?.Attach(sessions[career.CharacterId]);
        foreach (var ally in def.Allies.Where(a=>a.Wave<=1)) AddBattleAlly(sessions[career.CharacterId],def,ally,tick);
    }

    /// <summary>The outcome of the character's quest battle (won / lost / stalemate / timeout / abandoned), or null while it runs or when none.</summary>
    public string? QuestBattleOutcome(string characterId) => sessions.TryGetValue(characterId, out var s) && s.Battle is { } b ? b.Outcome : null;

    /// <summary>End the running quest battle with an outcome the host decided (time limit, leave, test aid). Abandon returns at once; the other
    /// outcomes keep the result delay (QuestBattleReturnSeconds). Nothing happens when no battle runs or its result is in.</summary>
    public bool EndQuestBattle(string characterId, string outcome, long tick)
    {
        if (!sessions.TryGetValue(characterId, out var s) || s.Battle is not { Outcome: null } b) return false;
        // Only world ticks can award the contest or the solo finale.
        if ((b.Archon != null || b.Def.QuestBattleId == QuestContest.Battle || b.Def is {QuestId:70058,QuestBattleId:5061}) &&
            outcome is not ("lost" or "timeout" or "abandoned")) return false;
        Finish(s, b, outcome, tick);
        if (outcome == "abandoned") b.EndsAt = tick;
        return true;
    }

    public bool InquestReady(string characterId) =>
        sessions.TryGetValue(characterId,out var s) && s.Battle is {Instance:true,Outcome:null,Pickup.Ready:true};

    public bool TakeInquestPickup(string characterId,int obj,int layout,long tick)
    {
        if (!sessions.TryGetValue(characterId,out var s) ||
            s.Battle is not {Instance:true,Outcome:null,Pickup:{} pickup} b ||
            !s.World.TryGetActor(s.Id,out var at,out var hp,out _) || hp<=0 || !pickup.Take(obj,layout,ToWorld(at))) return false;
        Finish(s,b,"won",tick);
        return true;
    }

    /// <summary>Living enemies of the character's quest battle (checks and logs).</summary>
    public int QuestBattleEnemiesAlive(string characterId) =>
        sessions.TryGetValue(characterId, out var s) && s.Battle is not null ? s.QuestMonsters.Values.Count(m => m.State != MonsterState.Dead) : 0;
}
