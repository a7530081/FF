using Reimagined.Combat;
using Reimagined.Runs;

namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    /// <summary>Bind server-selected roles to just this private battle, before the first tick spawns its actors.
    /// Ordinary field and story spawns never consult these roles. This method does not supply any win condition.</summary>
    internal void StartQuestBattleWithStationaryObjectives(Career career, StoryQuestBattle def, TerritoryMap host,
        TownLocation launch, long tick, bool companions, StationaryRoles roles)
    {
        ArgumentNullException.ThrowIfNull(roles);
        // IReadOnlyList can still wrap a mutable source. Freeze the validated placement and outcome
        // inputs for this session, including waves that will only spawn many ticks from now.
        def = def with
        {
            Enemies = def.Enemies.ToArray(),
            Waves = def.Waves.Select(w => w with { Members = w.Members.ToArray() }).ToArray(),
            WinParams = def.WinParams.ToArray()
        };
        roles.Validate(def);
        StartQuestBattleInstance(career, def, host, launch, tick, companions);
        sessions[career.CharacterId].Battle!.Stationary = roles;
    }

    internal sealed class StationaryRoles
    {
        private readonly Dictionary<(int Quest, int Battle, int Territory, long Row),
            (StoryBattleEnemy Placement, bool Targetable)> slots = new();

        internal StationaryRoles(IEnumerable<(StoryQuestBattle Battle, StoryBattleEnemy Placement, bool Targetable)> roles)
        {
            ArgumentNullException.ThrowIfNull(roles);
            foreach (var (battle, actor, targetable) in roles)
            {
                if (battle.QuestId <= 0 || battle.QuestBattleId <= 0 || battle.TerritoryTypeId <= 0 ||
                    actor.LevelId <= 0 || actor.BNpcBaseId <= 0 || actor.BNpcNameId <= 0 ||
                    string.IsNullOrWhiteSpace(actor.Param) || !double.IsFinite(actor.X) ||
                    !double.IsFinite(actor.Y) || !double.IsFinite(actor.Z) || !double.IsFinite(actor.Yaw) ||
                    !double.IsFinite(actor.Scale) || actor.Scale <= 0 || !Compatible(battle, actor, targetable) ||
                    !slots.TryAdd(Key(battle, actor), (actor, targetable)))
                    throw new ArgumentException("Invalid or ambiguous stationary placement.", nameof(roles));
            }
            if (slots.Count == 0) throw new ArgumentException("No stationary placements.", nameof(roles));
        }

        private static (int, int, int, long) Key(StoryQuestBattle battle, StoryBattleEnemy actor) =>
            (battle.QuestId, battle.QuestBattleId, battle.TerritoryTypeId, actor.LevelId);

        // Never fall back to an ordinary hostile spawn on a stale or mixed registration.
        internal void Validate(StoryQuestBattle battle)
        {
            foreach (var (key, slot) in slots)
                if (Key(battle, slot.Placement) != key || !Compatible(battle, slot.Placement, slot.Targetable))
                    throw new ArgumentException("Stationary placement does not match this battle.", nameof(battle));
        }

        // An empty win list is vacuously true. A scene-only actor may not gate a win or another wave.
        private static bool Compatible(StoryQuestBattle battle, StoryBattleEnemy actor, bool targetable) =>
            battle.WinParams.Count > 0 && actor.Wave > 0 &&
            battle.Enemies.Contains(actor) &&
            battle.Enemies.Count(e => e.LevelId == actor.LevelId || e.Param == actor.Param) == 1 &&
            battle.Waves.Count(w => w.Wave == actor.Wave) == 1 &&
            battle.Waves.Sum(w => w.Members.Count(p => p == actor.Param)) == 1 &&
            battle.Waves.Any(w => w.Wave == actor.Wave && w.Members.Contains(actor.Param)) &&
            (targetable || (!battle.WinParams.Contains(actor.Param) && !battle.Waves.Any(w => w.Wave > actor.Wave)));

        internal EnemyDefinition Apply(bool instance, StoryQuestBattle battle, StoryBattleEnemy actor, EnemyDefinition template)
        {
            if (!instance || !slots.TryGetValue(Key(battle, actor), out var slot) ||
                slot.Placement != actor || !Compatible(battle, actor, slot.Targetable)) return template;
            // null attacks enable the combat fallback strike. An explicit empty list never does.
            return template with { PursuitSpeed = 0, Attacks = Array.Empty<EnemyAttackDefinition>(),
                Phases = null, OnDefeat = null, ExperienceReward = 0, Targetable = slot.Targetable };
        }
    }
}
