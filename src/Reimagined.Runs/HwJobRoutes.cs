using System.Collections.Frozen;
using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Reimagined.Runs;

// Only numeric references to the existing TC contacts. Scene-to-listener
// selection is inferred from the quest hooks and scripted actor order.
public sealed record HwJobSite(int Actor, int Instance, int Territory, Vector3 Position,
    IReadOnlyList<int> Scenes, IReadOnlyList<int> Clips);
public sealed record HwJobStep(int Seq, string Op, IReadOnlyList<HwJobSite> Sites);
public sealed record HwJobRoute(QuestDef Definition, bool Lead, string Job, IReadOnlyList<HwJobStep> Steps);

public sealed class HwJobRoutes
{
    public const string Hash = "ebc3b1b8a3742e6c31c430e19381009c8098708abde43fc348b0c299ce00e08d";
    private sealed record Data(int Schema, Row[] Quests);
    private sealed record Row(int QuestId, int Level, int[] Previous, Step[] Steps);
    private sealed record Step(int Seq, string Op, Site[] Sites);
    private sealed record Site(string Kind, int Actor, int Instance, int Territory, float[] Position, int[] Scenes, int[] Clips);
    private static readonly (string Job, int Lead, int Qualification)[] Pairs =
        [("MCH",67645,67232), ("DRK",67646,67589), ("AST",67659,67548)];
    public static bool Owns(int id) => id is 67645 or 67232 or 67646 or 67589 or 67659 or 67548;
    public static bool Protected(int id) => Owns(id) || id is 65964 or 67116;
    private static bool On(string name) => Environment.GetEnvironmentVariable(name) == "1";
    public static bool Enabled => On("OF_HW_QUESTS") && HeavenswardJobs.Configured &&
        On("OF_SCENES_NEW") && On("OF_QUEST_VARS") && On("OF_EXPANSION_TERRAIN") && On("OF_E27_EXPANSION_NPCS");

    public QuestCatalog Catalog { get; }
    public IReadOnlyDictionary<int, HwJobRoute> Routes { get; }
    internal SkillCatalog Skills { get; }
    private HwJobRoutes(QuestCatalog original, SkillCatalog skills, List<HwJobRoute> routes)
    {
        Skills = skills;
        Catalog = original.WithIsolatedTrials(routes.Select(r => r.Definition).ToArray());
        Routes = routes.ToFrozenDictionary(r => r.Definition.Id);
    }

    public static HwJobRoutes? Attach(QuestCatalog original, string project, HeavenswardJobs? profile,
        Func<int, bool> served, Action<string> say)
    {
        if (!On("OF_HW_QUESTS")) return null;
        if (!Enabled || profile == null || original.QuestExp?.Original(200,50) != 23400)
            throw new InvalidDataException("OF_HW_QUESTS requires the verified job profile, quest EXP, maps, NPCs and event flow.");
        var source = Path.Combine(project,"data/original-client/quests/hw-job-sites.json");
        var raw = File.ReadAllText(source).TrimEnd('\r','\n') + "\n";
        if (!Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(raw))).Equals(Hash,StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("HW job sites do not match the reviewed index.");
        var data = JsonSerializer.Deserialize<Data>(raw,Json.Options);
        if (data is not {Schema:1, Quests.Length:6}) throw new InvalidDataException("HW job index.");
        var skills = profile.Catalog;
        var routes = new List<HwJobRoute>();
        foreach (var (job,lead,id) in Pairs)
        {
            var rows = data.Quests.Where(q => q.QuestId==lead || q.QuestId==id).ToArray();
            if (rows.Length!=2 || rows.Any(q => original.Find(q.QuestId)!=null))
                throw new InvalidDataException($"Duplicate HW route {job}.");
            if (rows.SelectMany(q => q.Steps).SelectMany(s => s.Sites).Any(site => !served(site.Territory)))
            {
                say($"HW job {job} held until all required maps are served.");
                continue;
            }
            foreach (var row in rows)
            {
                var first = row.QuestId == lead;
                var quest = skills.JobQuests.Single(q => q.QuestId==row.QuestId);
                var award = skills.QuestRewards.Single(q => q.QuestId==row.QuestId);
                if (row.Level!=50 || quest.RequiredLevel!=50 || quest.TargetJobId!=job ||
                    quest.Kind!=(first?"recruitment":"promotion") || !row.Previous.SequenceEqual([first ? 65964 : lead]) ||
                    !quest.SourcePreviousQuestIds.SequenceEqual(row.Previous) || award.Gil!=0 || award.Options.Count!=0 ||
                    award.Fixed.Count!=(first ? 0 : 4) ||
                    (first ? quest.RequiredMsqId!=65964 : quest.RequiredClassQuestId!=lead || !quest.QualificationOnly))
                    throw new InvalidDataException($"Invalid HW source {row.QuestId}.");
                var stages = row.Steps.Select(s=>new HwJobStep(s.Seq,s.Op,Array.AsReadOnly(s.Sites.Select(n=>
                    new HwJobSite(n.Actor,n.Instance,n.Territory,new(n.Position[0],n.Position[1],n.Position[2]),
                        Array.AsReadOnly(n.Scenes),Array.AsReadOnly(n.Clips))).ToArray()))).ToArray();
                static bool Same(HwJobSite site,QuestNpc n) =>
                    (site.Actor,site.Instance,site.Territory)==(n.Id,n.LevelRow,n.TerritoryId);
                if (!Same(stages[0].Sites.Single(),quest.Issuer) || !Same(stages[^1].Sites.Single(),quest.Receiver))
                    throw new InvalidDataException($"Wrong HW endpoint {row.QuestId}.");
                var steps = stages.Select(s=>new QuestStepDef(s.Seq,first?"guild-join-dialogue":
                    s.Seq==0?"accept":s.Seq==255?"report":"hw-contact",s.Sites.Select(n=>n.Actor).ToArray(),[])
                    {Qty=s.Sites.Count,TodoCounter=s.Sites.Count==3?"UI8AL":null}).ToArray();
                var items = award.Fixed.Select(a=>new QuestRewardItemDef(
                    skills.NativeItems.Single(n=>n.Id==a.ItemKey).SourceItemId,a.Quantity)).ToArray();
                // OptionalQualification already enforces the narrower unrestricted
                // combat set. Do not extend the class selection on a sheet name alone.
                var def = new QuestDef(row.QuestId,quest.Name,50,MsqBatchCatalog.Category142,0,
                    row.Previous,"all",quest.Issuer.Id,quest.Receiver.Id,steps,new(0,first ? 0 : 200,items,[]))
                    { IsTrial=true, HwJobRoute=true, ClassJobUnlock=first ? 0 : HeavenswardJobs.Ids[job],
                      IssuerTerritory=quest.Issuer.TerritoryId, ReceiverTerritory=quest.Receiver.TerritoryId };
                routes.Add(new(def,first,job,Array.AsReadOnly(stages)));
            }
        }
        say($"HW job routes {routes.Count}/6. The host validates each interaction.");
        return routes.Count==0 ? null : new(original,skills,routes);
    }
}
