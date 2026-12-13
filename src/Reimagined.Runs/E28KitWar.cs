using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>
/// E28 lane kit-WAR: loader side of data/jobs/e28-kits/WAR. Inert unless the environment switch OF_E28_KIT_WAR=1 is set (default off).
/// With the switch on, JobData (HOOKS.md) loads for WAR the curated file, the kit file and the spec rotation of the overlay folder and, for MRD,
/// the Lv1-29 spec. Prepare adds the catalog fragment (the Lv54-100 abilities) and extends WAR's job lists, because job-promotions.json
/// is not edited by this lane.
/// </summary>
public static class E28KitWar
{
    public const string Switch = "OF_E28_KIT_WAR";
    public static bool Enabled => Environment.GetEnvironmentVariable(Switch) == "1";

    private static string Dir(string jobsDirectory) => Path.Combine(jobsDirectory, "e28-kits", "WAR");

    /// <summary>The overlay file for (job abbreviation, kind: curated | kit | spec), or <paramref name="current"/> when the switch is off or the job is not covered.</summary>
    public static string Override(string jobsDirectory, string abbr, string kind, string current)
    {
        if (!Enabled) return current;
        var path = (abbr, kind) switch
        {
            ("war", "curated") => Path.Combine(Dir(jobsDirectory), "curated", "war.json"),
            ("war", "kit") => Path.Combine(Dir(jobsDirectory), "curated", "war.kit.json"),
            ("war", "spec") => Path.Combine(Dir(jobsDirectory), "spec-rotations", "war.json"),
            ("mrd", "spec") => Path.Combine(Dir(jobsDirectory), "spec-rotations", "mrd.json"),
            _ => null
        };
        return path is not null && File.Exists(path) ? path : current;
    }

    /// <summary>Adds the catalog fragment and WAR's extra allowed / required-role ability ids; call between the catalog load and JobData.Apply.</summary>
    public static void Prepare(SkillCatalog catalog, string jobsDirectory)
    {
        if (!Enabled) return;
        var fragment = Path.Combine(Dir(jobsDirectory), "catalog.json");
        var overlayPath = Path.Combine(Dir(jobsDirectory), "overlay.json");
        foreach (var name in new[] { "catalog.json", "overlay.json", "curated/war.json", "curated/war.kit.json",
                                     "spec-rotations/war.json", "spec-rotations/mrd.json" })
            if (!File.Exists(Path.Combine(Dir(jobsDirectory), name)))
                throw new JobDataException(["E28-kit WAR: missing " + name]);
        var part = JsonSerializer.Deserialize<SkillCatalog>(File.ReadAllText(fragment), Json.Options) ?? throw new InvalidDataException("empty " + fragment);
        if (catalog.Abilities.All(a => a.Id != part.Abilities[0].Id)) catalog.Abilities.AddRange(part.Abilities);
        using var overlay = JsonDocument.Parse(File.ReadAllText(overlayPath));
        var job = catalog.Job(overlay.RootElement.GetProperty("job").GetString()!);
        foreach (var id in overlay.RootElement.GetProperty("allowedSkillIdsAdd").EnumerateArray().Select(e => e.GetString()!))
            if (!job.AllowedSkillIds.Contains(id)) job.AllowedSkillIds.Add(id);
        foreach (var id in overlay.RootElement.GetProperty("requiredRoleAbilityIdsAdd").EnumerateArray().Select(e => e.GetString()!))
            if (!job.RequiredRoleAbilityIds.Contains(id)) job.RequiredRoleAbilityIds.Add(id);
        catalog.Validate();
    }
}
