using System.Text.Json;
using System.Text.Json.Nodes;

// E28 kit-PLD: builds the jobs directory the integrator wants from data/jobs plus data/jobs/e28-kits/PLD (the same steps HOOKS.md lists).
// Materialize(projectRoot, outJobsDir) copies data/jobs and applies the overlay; Apply(projectRoot) does it in place (integrator, never the test).
static class KitOverlay
{
    static readonly JsonSerializerOptions Write = new() { WriteIndented = true, TypeInfoResolver = new System.Text.Json.Serialization.Metadata.DefaultJsonTypeInfoResolver(), Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping };

    public static void Materialize(string projectRoot, string outJobs)
    {
        var src = Path.Combine(projectRoot, "data/jobs");
        CopyDir(src, outJobs);
        ApplyTo(outJobs, Path.Combine(src, "e28-kits/PLD"));
    }

    public static void ApplyInPlace(string projectRoot)
    {
        var jobs = Path.Combine(projectRoot, "data/jobs");
        ApplyTo(jobs, Path.Combine(jobs, "e28-kits/PLD"));
    }

    static void CopyDir(string from, string to)
    {
        Directory.CreateDirectory(to);
        foreach (var f in Directory.GetFiles(from)) File.Copy(f, Path.Combine(to, Path.GetFileName(f)), true);
        foreach (var d in Directory.GetDirectories(from)) CopyDir(d, Path.Combine(to, Path.GetFileName(d)));
    }

    static JsonNode Read(string path) => JsonNode.Parse(File.ReadAllText(path))!;
    static void Save(string path, JsonNode node) => File.WriteAllText(path, node.ToJsonString(Write) + "\n");

    static void ApplyTo(string jobs, string data)
    {
        var overlay = Read(Path.Combine(data, "kit-overlay.json"));
        // 1. manifest
        var manifestPath = Path.Combine(jobs, "catalog-manifest.json");
        var manifest = Read(manifestPath);
        var files = manifest["files"]!.AsArray();
        var entry = overlay["manifestFile"]!.GetValue<string>();
        if (!files.Any(f => f!.GetValue<string>() == entry)) files.Add(entry);
        Save(manifestPath, manifest);
        // 2. PLD job definition and patches to the abilities that already exist
        var gla = Path.Combine(jobs, "gladiator-starter.json");
        var catalog = Read(gla);
        var pld = catalog["jobs"]!.AsArray().Single(j => j!["id"]!.GetValue<string>() == "PLD")!;
        Merge(pld["allowedSkillIds"]!.AsArray(), overlay["allowedSkillIds"]!.AsArray());
        Merge(pld["requiredRoleAbilityIds"]!.AsArray(), overlay["requiredRoleAbilityIds"]!.AsArray());
        foreach (var (k, v) in overlay["jobPatch"]!.AsObject()) pld[k] = v!.DeepClone();
        var abilities = catalog["abilities"]!.AsArray();
        foreach (var (id, patch) in overlay["abilityPatches"]!.AsObject())
        {
            var ability = abilities.Single(a => a!["id"]!.GetValue<string>() == id)!;
            foreach (var (key, value) in patch!.AsObject())
            {
                if (key == "e28") ability["e28"] = value!.DeepClone();
                else if (key == "gameplay.applyStatus.append")
                {
                    var g = ability["gameplay"]!;
                    var current = g["applyStatus"]!;
                    var list = current is JsonArray a ? a : new JsonArray(current.DeepClone());
                    if (current is not JsonArray) g["applyStatus"] = list;
                    var sid = value!["id"]?.GetValue<string>() ?? value["statusId"]?.GetValue<string>() ?? value.ToJsonString();
                    if (!list.Any(x => (x!["id"]?.GetValue<string>() ?? x["statusId"]?.GetValue<string>() ?? x.ToJsonString()) == sid)) list.Add(value.DeepClone());
                }
                else if (key.StartsWith("gameplay.", StringComparison.Ordinal)) ability["gameplay"]![key["gameplay.".Length..]] = value!.DeepClone();
            }
        }
        Save(gla, catalog);
        // 3. kit: project abilities (not pool), level bindings and traits
        var kitPath = Path.Combine(jobs, "curated/pld.kit.json");
        var kit = Read(kitPath);
        var project = kit["projectAbilities"]!.AsArray();
        foreach (var id in overlay["projectAbilitiesNotPool"]!.AsArray())
            if (!project.Any(p => p!["abilityId"]!.GetValue<string>() == id!.GetValue<string>()))
                project.Add(new JsonObject { ["abilityId"] = id!.GetValue<string>(), ["pool"] = false,
                    ["reason"] = "E28 kit-PLD: original-kit ability (the Roguelike draft is cancelled); declared so the loader accepts it, never offered" });
        var bindings = kit["levelBindings"]!.AsArray();
        foreach (var b in overlay["levelBindings"]!.AsArray())
            if (!bindings.Any(x => x!["abilityId"]!.GetValue<string>() == b!["abilityId"]!.GetValue<string>())) bindings.Add(b!.DeepClone());
        var traits = kit["traits"]!.AsArray();
        foreach (var t in overlay["traits"]!.AsArray())
            if (!traits.Any(x => x!["traitId"]!.GetValue<int>() == t!["traitId"]!.GetValue<int>())) traits.Add(t!.DeepClone());
        Save(kitPath, kit);
        // 4. spec rotation (replaces the generated spec of PLD)
        File.Copy(Path.Combine(data, "spec-rotations.json"), Path.Combine(jobs, "spec-rotations/pld.json"), true);
    }

    static void Merge(JsonArray target, JsonArray add)
    {
        foreach (var x in add)
            if (!target.Any(t => t!.GetValue<string>() == x!.GetValue<string>())) target.Add(x!.GetValue<string>());
    }
}
