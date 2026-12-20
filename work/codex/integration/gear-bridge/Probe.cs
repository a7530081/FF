using System.Diagnostics;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

internal sealed class FrontProbe : IDisposable
{
    private readonly Process child;
    private readonly Task<string> errors;

    public FrontProbe(string root)
    {
        var python = Path.Combine(root, "work/original-client-study/venv/Scripts/python.exe");
        var script = Path.Combine(root, "work/codex/integration/gear-bridge/front_probe.py");
        foreach (var file in new[] {python,script})
        {
            for (string? path = Path.GetFullPath(file); path != root; path = Path.GetDirectoryName(path))
                if (path == null || File.GetAttributes(path).HasFlag(FileAttributes.ReparsePoint))
                    throw new InvalidDataException("Unexpected front path");
        }
        // No networking. Only the supplied frontend modules handle the two
        // event types. The parent invokes Bridge.Handle on the resulting JSON.
        var cfg = new ProcessStartInfo(python) {
            UseShellExecute = false, CreateNoWindow = true, RedirectStandardInput = true,
            RedirectStandardOutput = true, RedirectStandardError = true,
            StandardInputEncoding = new UTF8Encoding(false), StandardOutputEncoding = Encoding.UTF8,
            StandardErrorEncoding = Encoding.UTF8,
            ArgumentList = { "-I", "-B", "-S", "-X", "utf8", "-u", script }
        };
        child = Process.Start(cfg) ?? throw new InvalidOperationException("front check failed to start");
        errors = child.StandardError.ReadToEndAsync();
    }

    public JsonObject Ask(string op, object body)
    {
        child.StandardInput.WriteLine(JsonSerializer.Serialize(new {op,body}));
        child.StandardInput.Flush();
        var line = child.StandardOutput.ReadLineAsync().WaitAsync(TimeSpan.FromSeconds(30)).GetAwaiter().GetResult();
        if (line is null) throw new InvalidDataException("front terminated on " + op + ": " + errors.GetAwaiter().GetResult());
        return JsonNode.Parse(line)!.AsObject();
    }

    public void Dispose()
    {
        try
        {
            child.StandardInput.Close();
            if (!child.WaitForExit(5000)) child.Kill(true);
        }
        finally { child.Dispose(); }
    }
}
