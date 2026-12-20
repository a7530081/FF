using System.Diagnostics;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;
using Reimagined.Combat;

public static partial class TidalProbe
{
    const string profile="tidal-check";
    static object? applied;
    static string release = "source";
    sealed record ModuleProof(string name,string sha256);
    static ModuleProof[] Modules() => new[] {typeof(Bridge),typeof(RunService),typeof(FieldWorlds),
            typeof(CombatWorld),typeof(Reimagined.Geometry.CharacterMover)}
        .Select(t=>new ModuleProof(t.Assembly.GetName().Name!,Convert.ToHexString(
            SHA256.HashData(File.ReadAllBytes(t.Assembly.Location))).ToLowerInvariant())).ToArray();
    static void VerifyLoadedPackage(string stage)
    {
        Must(System.Text.RegularExpressions.Regex.IsMatch(stage,@"\Av2-[a-z0-9_-]{6,40}\z"), "unexpected package");
        var manifest=Path.Combine(Root,"work/e27/suite",stage,"package","manifest.json");
        using var json=JsonDocument.Parse(File.ReadAllBytes(manifest));
        var hashes=json.RootElement.GetProperty("sha256");
        foreach (var module in Modules())
            Must(string.Equals(hashes.GetProperty(module.name+".dll").GetString(),module.sha256,
                 StringComparison.OrdinalIgnoreCase),"loaded DLL differs from release: "+module.name);
        release=json.RootElement.GetProperty("release").GetString()!;
        Must(System.Text.RegularExpressions.Regex.IsMatch(release,@"\Av2-[a-f0-9]{16}\z"), "unexpected release");
    }
    static void ConfigureProfile()
    {
        const string selector=profile;
        Environment.SetEnvironmentVariable("OF_ARR_PROFILE",selector);
        Environment.SetEnvironmentVariable("OF_LOCAL_SERVICES","systems");
        var run=new ProcessStartInfo(Path.Combine(Root,"work/original-client-study/venv/Scripts/python.exe"))
        {
            UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,WorkingDirectory=Root
        };
        foreach (var arg in new[] {"-I","-S","-B","-X","utf8",Path.Combine(Root,"work/original-client-run/content_profiles.py")})
            run.ArgumentList.Add(arg);
        using var process=Process.Start(run) ?? throw new InvalidOperationException("profile resolver");
        var line=process.StandardOutput.ReadToEnd();
        process.WaitForExit();
        Must(process.ExitCode==0, "profile resolver refused "+profile);
        var flags=JsonSerializer.Deserialize<Dictionary<string,string>>(line) ?? throw new InvalidDataException("profile data");
        foreach (var (key,value) in flags)
        {
            Must(key.StartsWith("OF_",StringComparison.Ordinal) && key is not ("OF_LOCAL_SERVICES" or "OF_ARR_PROFILE") &&
                 !key.Contains("_TEST_") && !key.Contains("_REPLAY") && !key.Contains("_GRANT") && value.Length<=4096,
                 "unapproved option "+key);
            Environment.SetEnvironmentVariable(key,value);
        }
        // OriginalFront.Program.Main applies this before Bridge.Load in a live
        // launch. Invoke the same internal method here, never Bridge.Serve.
        var local=typeof(Bridge).Assembly.GetType("Reimagined.OriginalFront.LocalServiceProfile",true)!;
        Must((bool)local.GetMethod("Apply",BindingFlags.Static|BindingFlags.NonPublic)!.Invoke(null,null)!,
             "system selector refused");
        var selected=(string[])local.GetProperty("Selected")!.GetValue(null)!;
        foreach (var key in new[] {"QUEST_VARS","SCENES_NEW","DUTY","DUTY_LEVIATHAN_TRIAL","DUTY_COMBAT",
            "EXPANSION_TERRAIN","ROOM_WARP"})
            Must(Environment.GetEnvironmentVariable("OF_"+key)=="1","disabled "+key);
        Must(flags["OF_QUEST_TRIAL"]=="66897" && QuestRules.LeviathanTrial &&
            Environment.GetEnvironmentVariable("OF_MSQ_BATCH")==null,"not an isolated trial");
        Must(Environment.GetEnvironmentVariable("OF_DUTY_WIRE")=="spawnid,acs-late,finder,finder-929","finder wiring");
        var fingerprint=Convert.ToHexString(SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(line))).ToLowerInvariant();
        applied=new {selector,service="systems",systems=selected.Length,overlaySha256=fingerprint,
            trialCount=flags["OF_QUEST_TRIAL"].Split(',').Length};
        Status.WriteLine($"Resolved {selector} + systems ({selected.Length} options), {fingerprint[..12]}");
        Environment.SetEnvironmentVariable("OF_PARALLEL_WALK_GRAPH","1");
    }
}
