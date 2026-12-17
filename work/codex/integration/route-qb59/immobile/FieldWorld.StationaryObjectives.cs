using Reimagined.Combat;
using Reimagined.Runs;

namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    // Optional, per-world registry. No placement is selected unless the host opts in.
    internal StationaryRoles? Stationary { get; init; }

    internal sealed class StationaryRoles
    {
        private readonly Dictionary<(int Quest,int Battle,int Territory,long Row),
            (StoryBattleEnemy Placement,bool Targetable)> slots = new();

        internal StationaryRoles(IEnumerable<(StoryQuestBattle Battle,StoryBattleEnemy Placement,bool Targetable)> roles)
        {
            foreach (var (battle, actor, targetable) in roles)
            {
                if (battle.QuestId <= 0 || battle.QuestBattleId <= 0 || battle.TerritoryTypeId <= 0 ||
                    actor.LevelId <= 0 || actor.BNpcBaseId <= 0 || actor.BNpcNameId <= 0 ||
                    string.IsNullOrWhiteSpace(actor.Param) || !double.IsFinite(actor.X) ||
                    !double.IsFinite(actor.Y) || !double.IsFinite(actor.Z) || !Unique(battle, actor) ||
                    (!targetable && Blocking(battle, actor)) ||
                    !slots.TryAdd((battle.QuestId,battle.QuestBattleId,battle.TerritoryTypeId,actor.LevelId),
                        (actor,targetable)))
                    throw new ArgumentException("Invalid or ambiguous stationary placement.", nameof(roles));
            }
        }

        private static bool Unique(StoryQuestBattle battle, StoryBattleEnemy actor) =>
            battle.Enemies.Contains(actor) &&
            battle.Enemies.Count(e => e.LevelId == actor.LevelId || e.Param == actor.Param) == 1 &&
            battle.Waves.Sum(w => w.Members.Count(p => p == actor.Param)) == 1 &&
            battle.Waves.Any(w => w.Wave == actor.Wave && w.Members.Contains(actor.Param));

        // A scenic slot cannot be killed. Never use it as a win requirement or block the next wave.
        private static bool Blocking(StoryQuestBattle battle, StoryBattleEnemy actor) =>
            battle.WinParams.Contains(actor.Param) || battle.Waves.Any(w => w.Wave > actor.Wave);

        internal EnemyDefinition Apply(bool instance, StoryQuestBattle battle, StoryBattleEnemy actor, EnemyDefinition template)
        {
            if (!instance || !slots.TryGetValue((battle.QuestId,battle.QuestBattleId,battle.TerritoryTypeId,actor.LevelId),
                    out var slot) || slot.Placement != actor || !Unique(battle,actor) ||
                (!slot.Targetable && Blocking(battle,actor))) return template;
            // null attacks enable the combat fallback strike. An explicit empty list never does.
            return template with { PursuitSpeed = 0, Attacks = Array.Empty<EnemyAttackDefinition>(),
                Phases = null, OnDefeat = null, ExperienceReward = 0, Targetable = slot.Targetable };
        }
    }
}
