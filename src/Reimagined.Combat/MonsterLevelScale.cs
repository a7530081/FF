// E20 rule original-front-monster-hp-v3 (implementation_choice; shape observation_cluster), work/lane-batch2-prep/out/hp-v3.md.
// Damage an actor deals to an enemy whose definition carries a Level (> 0: the original-client route's dataset field placements)
// is multiplied by g(actor level) = base(L) / base(1), where base is the observed ordinary-monster max HP per level. The enemy's max HP
// is c x base(monster level) x kit x rank, so at level the two factors cancel (10-20 s kills at every level) and a higher-level
// attacker kills lower monsters quickly, as in the original. Level 0 (default: dungeons, quest battles, trials, every older server
// path) is unscaled, so no other rule changes.
namespace Reimagined.Combat;

public static class MonsterLevelScale
{
    /// <summary>g by level (index level - 1), set once by the server that loads data/original-client/monster-hp-v3.json; null = 1.0.</summary>
    public static double[]? Growth { get; set; }

    public static double G(int level) => Growth is { Length: > 0 } g ? g[Math.Clamp(level, 1, g.Length) - 1] : 1.0;

    public static int Scale(int damage, int enemyLevel, int actorLevel) =>
        enemyLevel <= 0 || damage <= 0 ? damage : (int)Math.Min(int.MaxValue, Math.Round(damage * G(actorLevel)));
}
