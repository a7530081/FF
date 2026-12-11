using System.Diagnostics;
using System.Runtime.InteropServices;

namespace Reimagined.Server;

/// <summary>
/// Sleeps until a Stopwatch timestamp without spinning. On Windows 10 1803+ a high-resolution waitable timer gives
/// sub-millisecond wake-ups without raising the system timer resolution; elsewhere Thread.Sleep is used.
/// (PeriodicTimer truncated the 16.67 ms period to 16 ms, which ran the world at 62.5 ticks/s.)
/// </summary>
internal sealed class TickClock : IDisposable
{
    private const uint HighResolution = 0x00000002;
    private const uint TimerAllAccess = 0x001F0003;
    private nint timer;

    public TickClock()
    {
        if (OperatingSystem.IsWindows()) timer = CreateWaitableTimerExW(0, 0, HighResolution, TimerAllAccess);
    }

    public bool HighResolutionTimer => timer != 0;

    public void SleepUntil(long dueTimestamp)
    {
        var remaining = dueTimestamp - Stopwatch.GetTimestamp();
        if (remaining <= 0) return;
        var hundredNanoseconds = (long)(remaining * (10_000_000.0 / Stopwatch.Frequency));
        if (hundredNanoseconds <= 0) return;
        if (timer != 0)
        {
            var relative = -hundredNanoseconds;
            if (SetWaitableTimer(timer, ref relative, 0, 0, 0, false) && WaitForSingleObject(timer, 0xFFFFFFFF) == 0) return;
        }
        Thread.Sleep(TimeSpan.FromTicks(hundredNanoseconds));
    }

    public void Dispose()
    {
        if (timer != 0) CloseHandle(timer);
        timer = 0;
    }

    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern nint CreateWaitableTimerExW(nint attributes, nint name, uint flags, uint access);

    [DllImport("kernel32.dll", SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool SetWaitableTimer(nint timer, ref long dueTime, int period, nint completion, nint argument,
        [MarshalAs(UnmanagedType.Bool)] bool resume);

    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern uint WaitForSingleObject(nint handle, uint milliseconds);

    [DllImport("kernel32.dll", SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool CloseHandle(nint handle);
}

/// <summary>
/// Tick health log so a stall seen from a client can be attributed from the server log alone: a late wake-up
/// (process not scheduled, GC pause), a long gate wait (a request held the gate) or a long tick (rule work).
/// Each warning carries GC pause time, collections and thread-pool state; a summary line is written every minute.
/// </summary>
internal sealed class TickDiagnostics(ILogger logger)
{
    private static readonly double Milliseconds = 1000.0 / Stopwatch.Frequency;
    private long windowStart = Stopwatch.GetTimestamp();
    private long ticks;
    private double maxLate, maxWait, maxWork;
    private long lastWarning;
    private TimeSpan pauseAtWindow = GC.GetTotalPauseDuration();
    private int gen2AtWindow = GC.CollectionCount(2);

    public void Stall(long late) =>
        Warn("Tick loop resumed {Late:F0} ms late; missed ticks were skipped, not replayed.", late * Milliseconds);

    public void Record(long woke, long late, long gateWait, long work, long town = 0, long parties = 0, long fields = 0, long story = 0)
    {
        ticks++;
        var lateMs = late * Milliseconds;
        var waitMs = gateWait * Milliseconds;
        var workMs = work * Milliseconds;
        maxLate = Math.Max(maxLate, lateMs);
        maxWait = Math.Max(maxWait, waitMs);
        maxWork = Math.Max(maxWork, workMs);
        if (lateMs > 250 || waitMs > 100 || workMs > 100)
            Warn("Slow tick: woke {Late:F1} ms late, waited {Wait:F1} ms for the gate, ran {Work:F1} ms " +
                "(E14 split: travel+town {Town:F1}, parties {Parties:F1}, fields {Fields:F1}, story {Story:F1}).",
                lateMs, waitMs, workMs, town * Milliseconds, parties * Milliseconds, fields * Milliseconds, story * Milliseconds);
        var elapsed = (woke - windowStart) * Milliseconds;
        if (elapsed < 60_000) return;
        var pause = GC.GetTotalPauseDuration();
        logger.LogInformation("Tick health: {Rate:F2} ticks/s over {Seconds:F0} s; max late {Late:F1} ms, max gate wait {Wait:F1} ms, " +
            "max tick {Work:F1} ms; GC pause {Pause:F0} ms, gen2 {Gen2}; heap {Heap} MB; pool threads {Threads}, queued {Queued}.",
            ticks * 1000.0 / elapsed, elapsed / 1000, maxLate, maxWait, maxWork, (pause - pauseAtWindow).TotalMilliseconds,
            GC.CollectionCount(2) - gen2AtWindow, GC.GetTotalMemory(false) >> 20, ThreadPool.ThreadCount, ThreadPool.PendingWorkItemCount);
        windowStart = woke;
        ticks = 0;
        maxLate = maxWait = maxWork = 0;
        pauseAtWindow = pause;
        gen2AtWindow = GC.CollectionCount(2);
    }

    private void Warn(string message, params object[] values)
    {
        var now = Stopwatch.GetTimestamp();
        if ((now - lastWarning) * Milliseconds < 1000) return;
        lastWarning = now;
        logger.LogWarning(message + " GC pause total {Pause:F0} ms, collections {Gen0}/{Gen1}/{Gen2}, pool threads {Threads}, queued {Queued}, " +
            "server GC {ServerGc}.", [.. values, GC.GetTotalPauseDuration().TotalMilliseconds, GC.CollectionCount(0), GC.CollectionCount(1),
            GC.CollectionCount(2), ThreadPool.ThreadCount, ThreadPool.PendingWorkItemCount, System.Runtime.GCSettings.IsServerGC]);
    }
}
