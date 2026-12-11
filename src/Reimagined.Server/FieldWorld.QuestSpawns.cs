using System.Numerics;
using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Geometry;

namespace Reimagined.Server;

/// <summary>
/// Quest-layer enemies ("quest-spawn-v1", docs/server-v31.md): monsters a quest step places at its ENEMY# layout positions
/// while the step is current (StoryBook.QuestSpawns). Same monster rules as ambient placements (FieldMonsterRules stats from
/// the placement level, hearing aggro so they come at the player), but they never respawn: a killed one stays dead until the
/// step no longer wants it. Kills go through the normal kill path, so the story kill listener counts them.
/// </summary>
public sealed partial class FieldWorlds
{
    public const string QuestSpawnRule = "quest-spawn-v1";
    /// <summary>Project rule: quest enemies notice the player by hearing within this range (they were placed to fight).</summary>
    public const double QuestSpawnHearing = 15;

    /// <summary>Make the session's quest monsters match <paramref name="desired"/> (spawns of this territory only).</summary>
    private long eventEnemyInstance;
    public void SetQuestSpawns(string characterId, IReadOnlyList<StoryQuestSpawn> desired, bool originalClientEventEnemies = false)
    {
        if (!sessions.TryGetValue(characterId, out var s) || s.Battle is not null) return;
        var territory = s.Territory.Map.TerritoryId;
        var wanted = desired.Where(d => d.TerritoryId == territory).GroupBy(d => d.Key).ToDictionary(g => g.Key, g => g.First(), StringComparer.Ordinal);
        foreach (var (key, m) in s.QuestMonsters.ToArray())
        {
            if (wanted.ContainsKey(key) || (!originalClientEventEnemies && m.State == MonsterState.Engaged)) continue;
            if (originalClientEventEnemies && m.State == MonsterState.Engaged) Disengage(s, m, s.LastSeen, "quest-step-ended");
            s.QuestMonsters.Remove(key);
            s.ById.Remove(m.Spawn.Id);
        }
        foreach (var (key, spawn) in wanted)
        {
            if (s.QuestMonsters.ContainsKey(key)) continue;
            var home = FieldTerritory.Stand(s.Territory.Map.Collision, new Vector3((float)spawn.X, (float)spawn.Y, (float)spawn.Z), 1.5f, 6f);
            if (home is null) { QuestSpawnIssues.Add($"{key} {spawn.BNpcNameId} {spawn.Name}: no standable floor near ({spawn.X:F1},{spawn.Y:F1},{spawn.Z:F1})"); continue; }
            // Model: the binding's model path, else an ambient placement of the same BNpcName (or BNpcBase) in a loaded field.
            var loaded = fields.Values.Where(f => f.IsValueCreated).SelectMany(f => f.Value.Spawns).ToArray();
            var look = loaded.FirstOrDefault(a => a.BNpcNameId == spawn.BNpcNameId) ?? loaded.FirstOrDefault(a => a.BNpcBaseId == spawn.BNpcBaseId);
            var id = "q" + spawn.Key + (originalClientEventEnemies ? "." + System.Threading.Interlocked.Increment(ref eventEnemyInstance) : "");
            var v3 = monsterHpV3;      // E26 review fix: event enemies use the same HP/strike rules as every other monster on this route;      // E20: the original-client route (dataset spawns) only
            var template = new EnemyDefinition(id, spawn.Name, new CombatPoint(home.Value.X, home.Value.Z, home.Value.Y),
                v3 is not null ? v3.Health(spawn.Level) : FieldMonsterRules.FieldHealth(monsterHp, spawn.Level), false,
                FieldMonsterRules.RunExperience, spawn.ModelPath ?? look?.ModelPath ?? "",
                [v3 is not null ? FieldMonsterRules.OriginalFrontStrikeV2(spawn.Level) : FieldMonsterRules.Strike(spawn.Level)],
                $"Quest {spawn.QuestId} ToDo {spawn.TodoIndex} layout {spawn.LayoutInstanceId}; {spawn.Label}; stats {FieldMonsterRules.Rule}; max HP {(v3 is not null ? FieldMonsterHpV3.Rule : FieldMonsterRules.HealthRule(monsterHp))}.",
                NativeMaterialVariant: look?.Variant ?? 1, PursuitSpeed: FieldMonsterRules.ChaseSpeed, MeleeReach: FieldMonsterRules.MeleeReach,
                Level: v3 is not null ? spawn.Level : 0);
            var field = new FieldSpawn(id, spawn.LayoutInstanceId, "quest." + spawn.QuestId, spawn.BNpcNameId, spawn.Name, spawn.BNpcBaseId, spawn.Level,
                home.Value, spawn.Yaw, "hearing", 0, QuestSpawnHearing, 40, int.MaxValue / 120, 0, spawn.ModelPath ?? look?.ModelPath,
                look?.Variant ?? 1, look?.ModelScale ?? 1, template, QuestSpawnRule + " (" + FieldMonsterRules.Rule + ")");
            var monster = new Monster { Spawn = field, Position = home.Value, Facing = spawn.Yaw, Health = template.MaxHealth, State = MonsterState.Idle, QuestKey = key };
            s.QuestMonsters[key] = monster;
            s.ById[id] = monster;
        }
    }

    /// <summary>Quest monsters of a session (checks).</summary>
    public IReadOnlyList<(string Id, int BNpcNameId, string State)> QuestMonsters(string characterId) =>
        sessions.TryGetValue(characterId, out var s) ? s.QuestMonsters.Values.Select(m => (m.Spawn.Id, m.Spawn.BNpcNameId, m.State.ToString())).ToArray() : [];

    public List<string> QuestSpawnIssues { get; } = [];

    /// <summary>One tick of the quest monsters (after the ambient grid pass): the same idle/return/engage rules; dead ones stay dead.</summary>
    private void UpdateQuestMonsters(Session s, CharacterMover mover, long tick, List<Monster> visible)
    {
        foreach (var m in s.QuestMonsters.Values)
        {
            if (m.State == MonsterState.Dead) continue;
            var distance = Planar(m.Position, s.Feet);
            if (m.State == MonsterState.Engaged) { if (distance <= InterestRadius) visible.Add(m); continue; }
            if (distance > ActivationRadius) { if (distance <= InterestRadius) visible.Add(m); continue; }
            m.Active = true;
            if (m.State == MonsterState.Returning)
            {
                if (Walk(mover, m, m.Spawn.Home, FieldMonsterRules.ChaseSpeed) || Planar(m.Position, m.Spawn.Home) < 0.3)
                { m.State = MonsterState.Idle; m.Health = m.Spawn.Template.MaxHealth; m.RoamTo = null; }
            }
            else if (Notices(s, m, tick)) Engage(s, m, s.Id, tick);
            visible.Add(m);
        }
    }
}
