using System.Numerics;
using Reimagined.Combat;
using Reimagined.Runs;

namespace Reimagined.Server;

/// <summary>
/// E24 duty combat world (rule duty-instance-map-v1, implementation_choice; OF_DUTY=1 original-client host only). A duty instance is a field
/// map of Kind "instance" (TerritoryCatalog.RegisterInstance) holding the duty's own BNpcName-bound placements (encounter dataset); kills never
/// respawn, the location is never saved, the limit gauge is on and the final boss (InstanceFinalBosses) gives the light party its 2nd bar.
/// A party wipe (every member down while engaged) is recorded in <see cref="DutyWipes"/>; the host answers with the duty wipe and
/// <see cref="RestartDutyParty"/> (everyone stands up at the entrance; the monsters already returned home at full health: field rule).
/// </summary>
public sealed partial class FieldWorlds
{
    /// <summary>Consume the defeat of this party once. A party cannot wipe again until it has revived.</summary>
    public bool TryTakeDutyWipe(string characterId)
    {
        if (!sessions.TryGetValue(characterId, out var s) || s.Revival != DutyRevival.Pending) return false;
        s.Revival = DutyRevival.Restarting;
        return true;
    }

    /// <summary>Bounded diagnostic history, newest last. Event delivery belongs to the field session.</summary>
    public List<(string CharacterId, long Tick)> DutyWipes { get; } = [];

    public bool InInstance(string characterId) => sessions.TryGetValue(characterId, out var s) && s.Territory.Map.Kind == "instance";

    /// <summary>Wipe restart: stand the whole party up (full HP/MP) and move it to <paramref name="feet"/> (grounded); brief aggro immunity.</summary>
    public bool RestartDutyParty(string characterId, Vector3 feet, double facing, long tick)
    {
        if (!sessions.TryGetValue(characterId, out var s) || s.Territory.Map.Kind != "instance") return false;
        var floor = FieldTerritory.Stand(s.Territory.Map.Collision, feet) ?? feet;
        foreach (var id in s.Companions.Select(c => c.Id).Prepend(s.Id)) s.World.RestoreActor(id);
        s.Revival = DutyRevival.None;
        s.DownSince = -1; s.AggroImmuneUntil = tick + AggroImmunityTicks;
        Relocate(characterId, floor, facing, tick);
        return true;
    }

    /// <summary>Living placements of the character's map (duty progress test aid and diagnostics).</summary>
    public IReadOnlyList<(long InstanceId, int BNpcNameId, string Name, Vector3 Home, bool Engaged)> LivingMonsters(string characterId) =>
        sessions.TryGetValue(characterId, out var s)
            ? s.Monsters.Where(m => m.State is not (MonsterState.Dead or MonsterState.StaticCover)).Select(m => (m.Spawn.InstanceId, m.Spawn.BNpcNameId, m.Spawn.Name, m.Spawn.Home, m.State == MonsterState.Engaged)).ToArray()
            : [];

    /// <summary>E25 duty director watch: every placement with its layout id, held/dead/engaged state, HP percent and position.</summary>
    public IReadOnlyList<(long InstanceId, bool Held, bool Dead, bool Engaged, double Percent, Vector3 Position)> DirectorMobs(string characterId) =>
        sessions.TryGetValue(characterId, out var s)
            ? s.Monsters.Select(m => (m.Spawn.InstanceId, m.Held, m.State == MonsterState.Dead, m.State == MonsterState.Engaged,
                m.Spawn.Template.MaxHealth > 0 ? 100.0 * m.Health / m.Spawn.Template.MaxHealth : 0, m.Position)).ToArray()
            : [];

    public bool InCombatNow(string characterId) => sessions.TryGetValue(characterId, out var s) && s.Engaged.Count > 0;

    /// <summary>Living party members / all members (diagnostics and the duty wipe check).</summary>
    public (int Alive, int Members) PartyAlive(string characterId)
    {
        if (!sessions.TryGetValue(characterId, out var s)) return (0, 0);
        var party = s.Companions.Select(c => c.Id).Prepend(s.Id).ToArray();
        return (party.Count(id => s.World.TryGetActor(id, out _, out var h, out _) && h > 0), party.Length);
    }
}
