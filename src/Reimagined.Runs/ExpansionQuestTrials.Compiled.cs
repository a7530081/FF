using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>
/// A sealed, data-only conversation batch. All input paths are fixed inside the project.
/// Deployment may lack a zone; an unavailable route cannot enable itself or suppress a sibling.
/// </summary>
public sealed partial class ExpansionQuestTrials
{
    private const string CompiledDigest = "0ff0902f76b6546d6ff4359707a718ce404fae55e9d9d475670acb16ac4c0119";
    public static bool CompiledEnabled =>
        Environment.GetEnvironmentVariable("OF_EXPANSION_ROUTES") == "1" &&
        Environment.GetEnvironmentVariable("OF_EXPANSION_TERRAIN") == "1" &&
        Environment.GetEnvironmentVariable("OF_E27_EXPANSION_NPCS") == "1";

    // The manifest pins both the interaction order and its decoded local script.
    // Either a projected sequence or an unresolved final fade needs explicit opt-in.
    // This flag is permission to test the route, never evidence that the UI recovered.
    private static bool NeedsSceneReview(JsonElement plan) =>
        plan.GetProperty("terminalFadeSites").GetArrayLength() != 0 ||
        plan.GetProperty("requiresSceneProof").GetBoolean();

    private void AttachCompiled(string project, Func<int,bool> served, ItemCatalog items, Action<string> say, LoadSources sources)
    {
        var data = Path.Combine(project, "data");
        var client = Path.Combine(data, "original-client");
        try
        {
            var raw = Read(Path.Combine(client, "quests", "expansion-routes.json"));
            Verify(CompiledDigest, raw);
            using var manifest = JsonDocument.Parse(raw);
            var plans = manifest.RootElement.GetProperty("quests").EnumerateArray().ToArray();
            Require(manifest.RootElement.GetProperty("schema").GetInt32() == 1 && plans.Length > 0,
                "unsupported route index");
            var ids = plans.Select(p => p.GetProperty("questId").GetInt32()).ToArray();
            Require(ids.Distinct().Count() == ids.Length && !ids.Any(Reviewed.ContainsKey), "route collision");
            sources.Experience ??= ReadExperience(client, Catalog.QuestExp);
            var batch = new List<ExpansionQuestRoute>();
            foreach (var plan in plans)
            {
                var id = plan.GetProperty("questId").GetInt32();
                try
                {
                    Require(Catalog.Find(id) is null, "existing quest");
                    if (NeedsSceneReview(plan) && !SceneProofEnabled) continue;
                    var route = LoadRoute(plan, id, client, data, served, items, sources, compiled: true);
                    Require(route.Definition.Previous is [var prev] && prev != id, "invalid prerequisite");
                    batch.Add(route);
                }
                catch (Exception ex) when (DataError(ex))
                {
                    say($"EXPANSION ROUTE {id} held: {Reason(ex)}");
                }
            }
            if (batch.Count == 0) return;
            foreach (var route in batch) routes.Add(route.Definition.Id, route);
            say($"EXPANSION ROUTES loaded {batch.Count}/{plans.Length} checked conversations");
        }
        catch (Exception ex) when (DataError(ex))
        {
            say($"EXPANSION ROUTES disabled: {Reason(ex)}");
        }
    }
}
