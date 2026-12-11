namespace Reimagined.Runs;

public sealed record JumpSnapshot(long StartTick,long ElapsedTicks,int StartTicks,int AirTicks,int LandingTicks,double Peak,
    double Height,string Phase);

public static class FootJump
{
    // The native c0101 start, airborne and landing PAPs take 3, 29 and 14 frames at 30 Hz.
    public const double Peak=1.1;
    private static (int Start,int Air,int Land) Timing(int mountId) => mountId switch
    {
        15 => (6,64,32), 222 => (6,64,30), 247 => (10,60,38), 318 => (10,68,30), _ => (6,64,28)
    };
    public static bool Airborne(long? start,long tick,int mountId=0) =>
        start.HasValue && tick>=start && tick-start<Timing(mountId).Air;

    public static JumpSnapshot? At(long? start,long tick,int mountId=0)
    {
        var timing=Timing(mountId);
        if(start is not {} began || tick<began || tick-began>=timing.Air+timing.Land) return null;
        var elapsed=tick-began;
        var t=Math.Min(1,(double)elapsed/timing.Air);
        return new(began,elapsed,timing.Start,timing.Air,timing.Land,Peak,4*Peak*t*(1-t),
            elapsed<timing.Start?"jump_start":elapsed<timing.Air?"jump_loop":"jump_land");
    }
}
