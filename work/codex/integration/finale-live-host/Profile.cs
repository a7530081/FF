using System.Diagnostics;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;
using Reimagined.Combat;

internal static partial class Finale
{
    static string profile = "manual";
    static bool throughDawn => profile.EndsWith("-dawn",StringComparison.Ordinal);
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
        // Resolve exactly as the launcher does. Do not silently fall back to the
        // short manual list when a named city or an input is not available.
        Environment.SetEnvironmentVariable("OF_ARR_PROFILE",profile);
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
        foreach (var key in new[] {"DUTY","DUTY_COMBAT","DUTY_DIFFICULTY","DUTY_ITEM_SYNC","SCENES_NEW",
            "QUEST_EMOTE","QUEST_VARS","QUEST_EOBJ","QUEST_EOBJ_SPAWN","QB_PROMPT","QB5060","QB5061","DUTY_CASTRUM_TRIAL","DUTY_PRAETORIUM_TRIAL",
            "DUTY_ULTIMA_TRIAL","DUTY_HP_ESTIMATES","DUTY_HP_REFERENCE","DUTY_HP_HISTORICAL","DUTY_CAST_TRIAL"})
            Must(Environment.GetEnvironmentVariable("OF_"+key)=="1", "disabled "+key);
        const string tail=",70057,69408,69409,70058";
        if (throughDawn)
        {
            foreach (var key in new[] {"DAWN","CHASE","QUEST_EVENT_ENEMIES","QUEST_RANGE","QUEST_RANGE_FALLBACK",
                         "QUEST_VARS_SEED","QUEST_REPORT_TRADE","QUEST_ALLOW_HANDOVER"})
                Must(Environment.GetEnvironmentVariable("OF_"+key)=="1","disabled "+key);
            Must(string.IsNullOrEmpty(Environment.GetEnvironmentVariable("OF_QUEST_VARS_COMPLETE")),"synthetic completion switch");
        }
        Must(flags["OF_QUEST_TRIAL"].EndsWith(throughDawn ? tail+",69410" : tail,StringComparison.Ordinal) &&
             flags["OF_QUEST_LOCK_INTERIM"]=="0" && flags["OF_QUEST_BATTLE"]=="instance", "terminal set");
        var fingerprint=Convert.ToHexString(SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(line))).ToLowerInvariant();
        applied=new {selector=profile,service="systems",systems=selected.Length,overlaySha256=fingerprint,
            trialCount=flags["OF_QUEST_TRIAL"].Split(',').Length};
        Status.WriteLine($"Resolved {profile} + systems ({selected.Length} options), {fingerprint[..12]}");
        Environment.SetEnvironmentVariable("OF_PARALLEL_WALK_GRAPH","1");
    }
}
