using Reimagined.Combat;

namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    internal readonly record struct FieldDeath(FieldKillView Kill, FieldSpawn Spawn);

    // The view is capped for clients. The bridge consumes all placements from the last
    // two ticks, even if a quest update removes their actors before the next diff.
    internal sealed class DefeatWindow(string character, CombatWorld world)
    {
        private readonly List<FieldKillView> recent = [];
        private readonly List<FieldDeath> pending = [];
        internal IReadOnlyList<FieldKillView> Recent => recent;

        internal void Expire(long now)
        {
            if (pending.Count != 0 && pending[0].Kill.Tick < now - 1)
                pending.RemoveAll(d => d.Kill.Tick < now - 1);
        }

        internal FieldKillView? Record(FieldSpawn spawn, long tick, int territory, int generation, string reason)
        {
            if (reason == "retreat") return null;
            Expire(tick);
            var kill = new FieldKillView(tick, spawn.Id, spawn.BNpcNameId, spawn.Name, spawn.Level, territory, generation);
            recent.Add(kill);
            if (recent.Count > MaxRecentKills) recent.RemoveAt(0);
            pending.Add(new(kill, spawn));
            return kill;
        }

        internal FieldDeath[] Take(string id, CombatWorld expected, long tick)
        {
            if (id != character || !ReferenceEquals(expected, world) || pending.Count == 0) return [];
            Expire(tick);
            if (pending.Count == 0 || pending[^1].Kill.Tick > tick) return [];
            var snapshot = pending.ToArray();
            pending.Clear();
            return snapshot;
        }
    }

    internal FieldDeath[] TakeDefeats(string character, CombatWorld expected, long tick) =>
        sessions.TryGetValue(character, out var s) && ReferenceEquals(s.World, expected)
            ? s.Defeats.Take(character, expected, tick) : [];
}
