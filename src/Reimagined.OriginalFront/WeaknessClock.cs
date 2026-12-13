namespace Reimagined.OriginalFront;

// Only personal death penalties survive a change of combat world on this clock.
public readonly record struct WeaknessClock(bool Enabled)
{
    public long Now(bool player, int status, long world, long bridge) =>
        Enabled && player && status is 43 or 44 ? bridge : world;

    public static int Next(long now, long weakUntil, long brinkUntil) =>
        weakUntil > now || brinkUntil > now ? 44 : 43;
}
