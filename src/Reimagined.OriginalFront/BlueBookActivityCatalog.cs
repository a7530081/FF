using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Reimagined.OriginalFront.E27;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>A checked, immutable projection. Never share mutable learning state between characters.</summary>
internal sealed partial class BlueBookActivity
{
    private const int Promotion = 68728;
    private const int Story = 70058;
    private const int Soul = 22747;
    private sealed record Entry(int Number, int Action, string Name, int Rank, int ForQuest, int Previous,
        int SameNameActions);
    private sealed record Index(Entry[] Sorted, Dictionary<int, Entry> ByAction,
        Dictionary<int, Entry> ByQuest, JobQuestSource Source, int PairCount);

    private static JsonDocument Checked(string path, string expected)
    {
        string raw = File.ReadAllText(path, new UTF8Encoding(false, true)).Replace("\r\n", "\n");
        if (!string.Equals(Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(raw))), expected,
            StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException("Unreviewed blue book input.");
        return JsonDocument.Parse(raw);
    }

    private static JobQuestSource CheckPromotion(SkillCatalog jobs)
    {
        var row = jobs.JobQuestIndex.Single(q => q.JobId == "BLU");
        var offer = jobs.JobQuests.Single(q => q.QuestId == Promotion);
        if (row is not { ClassJobId: BlueMageBook.BlueMageJob, QuestId: Promotion, Playable: false,
                RequiredLevel: 50, StartingLevel: 1, SourcePreviousQuestIds: [Story], SoulCrystalItemId: Soul }
            || offer is not { TargetJobId: "BLU", Kind: "promotion", AnyCombatClass: true,
                QualificationOnly: true, RequiredClassQuestId: 0, RequiredMsqId: Story, RequiredLevel: 50,
                SourcePreviousQuestIds: [Story], SoulCrystalItemId: Soul }
            || row.Issuer.Id != offer.Issuer.Id || row.Receiver.Id != offer.Receiver.Id
            || row.Issuer.TerritoryId != offer.Issuer.TerritoryId || row.Receiver.TerritoryId != offer.Receiver.TerritoryId)
            throw new InvalidDataException("Blue mage promotion source changed.");
        return row;
    }

    private static Index Load(string project, SkillCatalog jobs)
    {
        string dir = Path.Combine(project, "data/original-client/e27-sys-blue-mage");
        using var catalogue = Checked(Path.Combine(dir, "spells.json"),
            "fc9807fa50b4e5a4ee1c5dd1d51a084e02af5e0acabc7e82e4d6ef8750c9ff6d");
        using var pairs = Checked(Path.Combine(dir, "pairs.json"),
            "2c331b199e8378a495ba901ead1499367511792e783f822ea06b8e25dfe11f3b");
        using var abilities = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, "data/jobs/generated/blu/actions.json")));
        var book = BlueMageBook.Load(dir);
        return Inspect(catalogue.RootElement, pairs.RootElement, abilities.RootElement, book, CheckPromotion(jobs));
    }

    private static Index Inspect(JsonElement catalogue, JsonElement pairs, JsonElement abilities,
        BlueMageBook book, JobQuestSource source)
    {
        static int Num(JsonElement row, string key) => row.GetProperty(key).GetInt32();
        var job = catalogue.GetProperty("classJob");
        var generated = abilities.GetProperty("job");
        if (Num(job, "row") != BlueMageBook.BlueMageJob || job.GetProperty("abbreviation").GetString() != "BLU" ||
            !job.GetProperty("isLimitedJob").GetBoolean() || Num(catalogue, "activeLimit") != BlueMageBook.ActiveLimit ||
            generated.GetProperty("abbr").GetString() != "BLU" || Num(generated, "id") != source.ClassJobId ||
            Num(generated, "startingLevel") != source.StartingLevel || Num(generated, "unlockQuestId") != source.QuestId ||
            Num(generated, "soulCrystalItemId") != source.SoulCrystalItemId || book.SpellCount != 124 ||
            pairs.GetProperty("pairs").GetArrayLength() != 0 || book.PairCount != 0)
            throw new InvalidDataException("Unverified limited-job policy.");

        var actions = abilities.GetProperty("actions").EnumerateArray().ToDictionary(a => Num(a, "id"));
        var byAction = new Dictionary<int, Entry>();
        var byQuest = new Dictionary<int, Entry>();
        var links = new HashSet<int>();
        foreach (var raw in catalogue.GetProperty("spells").EnumerateArray())
        {
            var entry = new Entry(Num(raw, "number"), Num(raw, "action"), raw.GetProperty("name").GetString() ?? "",
                Num(raw, "rank"), Num(raw, "requiredForQuest"), Num(raw, "previousQuest"),
                raw.GetProperty("sameNameOtherActions").GetArrayLength());
            var action = actions[entry.Action];
            var owner = action.GetProperty("owner");
            var flags = action.GetProperty("flags");
            var sheet = action.GetProperty("sheet");
            int link = Num(raw, "unlockLink");
            if (entry.Action <= 0 || string.IsNullOrWhiteSpace(entry.Name) || entry.Name != action.GetProperty("name").GetString()
                || entry.Rank is < 1 or > 5 || Num(owner, "classJobId") != BlueMageBook.BlueMageJob
                || owner.GetProperty("abbr").GetString() != "BLU" || !owner.GetProperty("ownedByThisJob").GetBoolean()
                || !flags.GetProperty("isPlayerAction").GetBoolean() || !flags.GetProperty("limitedJob").GetBoolean()
                || flags.GetProperty("roleAction").GetBoolean() || Num(sheet, "unlockLink") != link
                || link is <= 0 or >= BlueMageBook.UnlockBits || !links.Add(link) || !byAction.TryAdd(entry.Action, entry)
                || entry.ForQuest < 0 || entry.Previous < 0 || (entry.ForQuest == 0) != (entry.Previous == 0)
                || (entry.ForQuest != 0 && !byQuest.TryAdd(entry.ForQuest, entry)))
                throw new InvalidDataException("Unverified blue spell mapping.");
        }
        var sorted = byAction.Values.OrderBy(row => row.Number).ToArray();
        if (!sorted.Select(row => row.Number).SequenceEqual(Enumerable.Range(1, book.SpellCount)) ||
            byQuest.Count != 16 || sorted.Count(row => row.SameNameActions > 0) != 114)
            throw new InvalidDataException("Incomplete blue spell index.");
        return new(sorted, byAction, byQuest, source, book.PairCount);
    }
}
