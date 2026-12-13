// E27 replay-real-host lane (work/e26/plan/replay-real-host.md; STATUS: work/e27/lanes/replay-real-host/STATUS.md).
// The REAL rules host of the original-client route (Reimagined.OriginalFront.Bridge, the same object Program.Main serves on its socket) run
// in-process and driven over newline-delimited JSON on stdin/stdout, so an offline replay needs no socket, no listener and no port.
//
//   stdin  (harness -> host): every line is one front message, passed to Bridge.Handle exactly as Bridge.Serve does, plus two shim messages:
//            {"type":"replay-tick","n":N}   run Bridge.Tick() N times (0 <= N <= 6000); ticks happen ONLY here, so a replay is deterministic
//            {"type":"bye"}                 end (as Serve: "bye" closes the session)
//   stdout (host -> harness): the Drain() lines of that input, then exactly one {"type":"replay-done","seq":k,"ticks":t} line (k counts inputs).
//            A Handle exception is printed like Serve ("HANDLE ERROR ...") and also reported as {"type":"replay-error",...} before replay-done.
//   stderr: everything the bridge prints with Console.WriteLine (Console.Out is redirected), i.e. the lines of a live *-rules.log.
//
// Differences from the live process (Program.Main + Bridge.Serve), stated so nobody reads more into a replay than it shows:
//   * no TcpListener / FRONT connected / FRONT closed lines; ticks are driven by the harness, not by the 60 Hz wall clock;
//   * Main's start sequence is copied (QuestSwitches line, QuestTrialIds, OpeningNoExit, StationSwitches, Load), same environment reads.
// Refusals (exit 2): no --state, or a --state inside <project-root>/state (the owner's saves). Engineering check only; never client behaviour.
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

namespace Reimagined.ReplayHost;

public static class ReplayProgram
{
    public const int MaxTicksPerMessage = 6000;

    public static int Main(string[] argv)
    {
        var proto = new StreamWriter(Console.OpenStandardOutput(), new UTF8Encoding(false)) { AutoFlush = true, NewLine = "\n" };
        var diag = new StreamWriter(Console.OpenStandardError(), new UTF8Encoding(false)) { AutoFlush = true, NewLine = "\n" };
        Console.SetOut(diag);          // every bridge diagnostic goes to stderr; stdout carries protocol lines only
        if (Array.IndexOf(argv, "--state") < 0) { diag.WriteLine("REPLAY refused: --state is required (the default is the owner's save)"); return 2; }
        var a = Args.Parse(argv);
        var ownState = Path.GetFullPath(Path.Combine(a.ProjectRoot, "state")) + Path.DirectorySeparatorChar;
        if ((Path.GetFullPath(a.StateDir) + Path.DirectorySeparatorChar).StartsWith(ownState, StringComparison.OrdinalIgnoreCase))
        { diag.WriteLine("REPLAY refused: --state lies under <project-root>/state: " + a.StateDir); return 2; }

        // the start sequence of Program.Main (src/Reimagined.OriginalFront/Program.cs Main), same environment reads, no Serve()
        Console.WriteLine(QuestSwitches.Line());
        using var bridge = new Bridge(a) { QuestTrialIds = QuestTrial.FromEnvironment() };
        bridge.OpeningNoExit = Environment.GetEnvironmentVariable(Bridge.OpeningNoExitSwitch) == "1";
        bridge.StationSwitches = StationTrial.FromEnvironment();
        bridge.Load();
        Console.WriteLine($"READY replay stdio (no socket) state={a.StateDir}");
        proto.WriteLine(JsonSerializer.Serialize(new { type = "replay-ready", pid = Environment.ProcessId }));

        long seq = 0, ticks = 0;
        var stdin = new StreamReader(Console.OpenStandardInput(), new UTF8Encoding(false));
        string? line;
        while ((line = stdin.ReadLine()) is not null)
        {
            if (line.Trim().Length == 0) continue;
            seq++;
            JsonObject m;
            try { m = JsonNode.Parse(line)!.AsObject(); }
            catch (Exception e) { Done(proto, seq, ticks, "parse: " + e.Message, line); continue; }
            var type = (string?)m["type"] ?? "";
            if (type == "bye") { Console.WriteLine("REPLAY bye"); break; }
            string? error = null;
            try
            {
                if (type == "replay-tick")
                {
                    var n = Math.Clamp((int?)m["n"] ?? 1, 0, MaxTicksPerMessage);
                    for (var i = 0; i < n; i++) { bridge.Tick(); ticks++; }
                }
                else bridge.Handle(m);
            }
            catch (Exception e)
            {
                Console.WriteLine("HANDLE ERROR " + e.Message + " in " + line);   // same text as Bridge.Serve
                error = e.GetType().Name + ": " + e.Message;
            }
            foreach (var outLine in bridge.Drain()) proto.WriteLine(outLine);
            Done(proto, seq, ticks, error, error is null ? null : line);
        }
        return 0;
    }

    private static void Done(StreamWriter proto, long seq, long ticks, string? error, string? line)
    {
        if (error is not null) proto.WriteLine(JsonSerializer.Serialize(new { type = "replay-error", seq, error, line }));
        proto.WriteLine(JsonSerializer.Serialize(new { type = "replay-done", seq, ticks }));
    }
}
