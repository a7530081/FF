using System.Reflection;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

try
{
    // No sockets. Always work in a new directory, even when checking a supplied copy.
    var catalog = JobData.LoadManifest("data/jobs");
    var city = new TownLocation(130, -171.653, 13.994, -14.043, 1.5529);
    var last = new TownLocation(130, -173.961, 14, -9.970, -0.25);
    var id = args.Length == 0 ? "city-walk" : "local-tester";
    var root = Directory.CreateDirectory(Path.Combine(AppContext.BaseDirectory, Guid.NewGuid().ToString("N"))).FullName;
    var seed = Path.Combine(root, "seed.json");
    if (args.Length == 0)
    {
        using var setup = new RunService(catalog, seed);
        setup.CreateCharacter(new Operation("seed", Bridge.Owner, id), "THM");
        setup.SaveTownLocation(Bridge.Owner, id, city);
    }
    else File.Copy(args[0], seed);
    void Check(string file, TownLocation expected)
    {
        using var service = new RunService(catalog, file);
        var actual = service.GetCharacter(Bridge.Owner, id).Career.TownLocation;
        if (actual != expected) throw new InvalidDataException($"expected {expected}, got {actual}");
    }
    Check(seed, city);
    Console.WriteLine("PASS reload");
    foreach (var mode in new[] { "disconnect", "dispose", "before-ready", "logout", "reselect" })
    {
        var dir = Directory.CreateDirectory(Path.Combine(root, mode)).FullName;
        var file = Path.Combine(dir, "careers.json");
        File.Copy(seed, file);
        using (var bridge = new Bridge(Args.Parse(["--project-root", Environment.CurrentDirectory, "--state", dir])))
        {
            bridge.Load();
            bridge.Handle(new JsonObject { ["type"]="select", ["careerId"]=id });
            if (mode != "before-ready") bridge.Handle(new JsonObject { ["type"]="ready" });
            bridge.Handle(new JsonObject { ["type"]="pos", ["x"]=last.X, ["y"]=last.Y, ["z"]=last.Z, ["rot"]=last.Facing });
            if (mode is "logout" or "reselect")
            {
                bridge.Drain();
                if (mode == "logout")
                {
                    bridge.Handle(new JsonObject { ["type"]="city-logout" });
                    // A new hello clears ready. Saving only on select would miss this case.
                    bridge.Handle(new JsonObject { ["type"]="hello" });
                    bridge.Drain();
                }
                bridge.Handle(new JsonObject { ["type"]="select", ["careerId"]=id });
                var entry = bridge.Drain().Select(line => JsonNode.Parse(line)!)
                    .Single(m => (string?)m["type"] == "entered");
                foreach (var (key, value) in new[] { ("x",last.X), ("y",last.Y), ("z",last.Z), ("rot",last.Facing) })
                    if (Math.Abs((double)entry[key]! - value) > 0.001) throw new InvalidDataException("reselect " + key);
            }
            if (mode != "dispose")
                typeof(Bridge).GetMethod("CloseFrontSession", BindingFlags.Instance | BindingFlags.NonPublic)!.Invoke(bridge, null);
        }
        Check(file, mode == "before-ready" ? city : last);
        Console.WriteLine("PASS " + mode);
    }
}
catch (Exception error)
{
    Console.Error.WriteLine(error);
    Environment.ExitCode = 1;
}
