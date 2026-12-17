using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>Evidence of the currents for one expansion territory. Never a permission to fly.</summary>
public sealed record FlightProgressView(
    int Territory, int SetRow, int RequiredQuests, int VerifiedQuests,
    int RequiredField, int? VerifiedField, int[] MissingQuests, int[] MainQuests,
    string[] Gaps, bool EvidenceComplete, int VerifiedMainQuests,
    int[] RequiredQuestIds, int[] VerifiedQuestIds, int[] RequiredFieldIds, int[] VerifiedFieldIds);

public sealed partial class RunService
{
    private sealed record CurrentRequirements(int SetRow, int[] Quests, int[] Main, int[] Field);
    private volatile Dictionary<int, CurrentRequirements>? flightRequirements;

    /// <summary>Load a complete, audited pair or detach the old data. No partial index is published.</summary>
    public bool AttachFlightProgress(string project, Action<string>? report = null)
    {
        try
        {
            if (string.IsNullOrWhiteSpace(project)) throw new InvalidDataException();
            flightRequirements = FlightRequirementsFrom(project);
            return true;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException
            or JsonException or KeyNotFoundException or ArgumentException or InvalidOperationException
            or FormatException or NotSupportedException or System.Security.SecurityException)
        {
            flightRequirements = null;
            report?.Invoke("flight-progress unavailable: " + e.GetType().Name);
            return false;
        }
    }

    /// <summary>Uses only this character's paid completions and exact ground-current records.
    /// No quest log, receipt, flags, milestone, mount or travel state is created or changed.</summary>
    public FlightProgressView? ReadFlightProgress(string ownerId, string characterId, int territory)
    {
        if (flightRequirements is not { } data || !data.TryGetValue(territory, out var zone)) return null;
        return store.Read(state =>
        {
            var actor = Own(state, ownerId, characterId);
            bool Completed(int q) => actor.ClientQuests?.Completed?.Contains(q) == true;
            bool Paid(int q) => actor.RewardedQuestIds?.Contains(q) == true;
            bool Verified(int q) => Completed(q) && Paid(q);
            var paid = zone.Quests.Where(Verified).ToArray();
            var missing = zone.Quests.Except(paid).ToArray();
            // ClientQuests.Attuned is for aetherytes. FlightZones holds coarse grants, not field evidence.
            var ground = zone.Field.Where(id => actor.AttunedAetherCurrentIds?.Contains(id) == true).ToArray();
            var gaps = new List<string>();
            if (missing.Any(q => !Completed(q))) gaps.Add("quest-incomplete");
            if (missing.Any(Completed)) gaps.Add("reward-unverified");
            if (ground.Length != zone.Field.Length)
                gaps.Add(ground.Length == 0 ? "field-unverified" : "field-incomplete");
            int? fieldCount = zone.Field.Length > 0 && ground.Length == 0 ? null : ground.Length;
            return new FlightProgressView(territory, zone.SetRow, zone.Quests.Length, paid.Length,
                zone.Field.Length, fieldCount, missing, zone.Main.ToArray(), gaps.ToArray(), gaps.Count == 0,
                zone.Main.Count(Verified), zone.Quests.ToArray(), paid, zone.Field.ToArray(), ground);
        });
    }

    // work/codex/integration/flight-progress/verify.py joins the full MSQ roster, reward column,
    // native current groups and ground identities. Changing any source requires regenerating the
    // audited index and reviewing its pinned digest. Permit Git LF / CRLF conversions only.
    private const string FlightIndexSha256 = "0a944a515fc4c8f641eebe3c0f63b6237b57f88d6f0e39fb10eeb869ff6e63e3";

    private static JsonDocument FlightDocument(string path, string? digest)
    {
        using var file = File.OpenRead(path);
        if (file.Length is <= 0 or > 131072) throw new InvalidDataException();
        var bytes = new byte[(int)file.Length];
        file.ReadExactly(bytes);
        var text = new UTF8Encoding(false, true).GetString(bytes).Replace("\r\n", "\n");
        var hash = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text)));
        if (!hash.Equals(digest, StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException();
        return JsonDocument.Parse(text);
    }

    private static Dictionary<int, CurrentRequirements> FlightRequirementsFrom(string project)
    {
        using var index = FlightDocument(Path.Combine(project, "work/codex/integration/flight-progress/main.json"),
            FlightIndexSha256);
        var root = index.RootElement;
        if (root.GetProperty("schema").GetString() != "flight-progress/1") throw new InvalidDataException();
        using var sheet = FlightDocument(Path.Combine(project, "data/original-client/travel/flight.json"),
            root.GetProperty("sourceSha256").GetString());
        var main = root.GetProperty("routes").EnumerateArray().ToDictionary(r => r.GetProperty("quest").GetInt32());
        var result = new Dictionary<int, CurrentRequirements>();
        foreach (var group in sheet.RootElement.GetProperty("compFlgSets").EnumerateArray())
        {
            var expansion = group.GetProperty("exVersion").GetInt32();
            if (expansion == 0) continue; // ARR has its own shared entitlement.
            var set = group.GetProperty("compFlgSetRow").GetInt32();
            var territory = group.GetProperty("territory").GetInt32();
            var quests = new List<int>();
            var fields = new List<int>();
            var story = new List<int>();
            foreach (var current in group.GetProperty("currents").EnumerateArray())
            {
                var id = current.GetProperty("aetherCurrentRow").GetInt32();
                var q = current.GetProperty("quest").GetInt32();
                if (q == 0) { fields.Add(id); continue; }
                quests.Add(q);
                if (!main.Remove(q, out var route)) continue;
                if (route.GetProperty("exVersion").GetInt32() != expansion ||
                    route.GetProperty("compFlgSetRow").GetInt32() != set ||
                    route.GetProperty("territory").GetInt32() != territory ||
                    route.GetProperty("aetherCurrentRow").GetInt32() != id)
                    throw new InvalidDataException();
                story.Add(q);
            }
            if (story.Count == 0) throw new InvalidDataException();
            result.Add(territory, new(set, quests.Order().ToArray(), story.Order().ToArray(), fields.Order().ToArray()));
        }
        if (main.Count != 0 || result.Count == 0) throw new InvalidDataException();
        return result;
    }
}
