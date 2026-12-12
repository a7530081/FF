using System.Text.Json.Nodes;

namespace Reimagined.OriginalFront;

/// <summary>
/// E26-testplay (switch OF_QUEST_TRIAL=&lt;quest id&gt;[,&lt;quest id&gt;...], default off): quests offered ONLY as a labelled trial. Their scene order is
/// INFERRED (reference tier) and was never played in the client, so they are not in data/original-client/quests/playable.json. With the
/// switch set the live host loads a merged copy of playable.json (written under its own state directory on every start) that has the
/// quest objects of data/original-client/quests/trial/&lt;id&gt;.json appended; no project data file is changed. The front needs the same
/// switch (work/original-client-run/quest_trial.py). Without ids <see cref="Resolve"/> returns its input path and writes nothing.
/// The switch is read by Program.Main only (never by a Bridge itself), so self-test bridges are not affected by the launching shell.
/// </summary>
public static class QuestTrial
{
    public const string Switch = "OF_QUEST_TRIAL";
    public const string TrialDirectory = "data/original-client/quests/trial";
    public const string StateFolder = "quest-trial";
    /// <summary>E26-fix: prefix of the front's command "trial move &lt;quest id&gt;" (work/original-client-run/quest_trial.py after_rules).</summary>
    public const string LiftCommand = "trial move ";

    /// <summary>One afterStep move of a trial file: inside <see cref="Territory"/>, to a PopRange position (MEASURED-static point, INFERRED mechanism).</summary>
    public sealed record Move(int Quest, int Seq, int NextSeq, int Territory, long PopRange, double X, double Y, double Z);

    /// <summary>E26-fix: the move of trial quest <paramref name="id"/> whose afterStep row ends at sequence <paramref name="seqNow"/> (op "talk"),
    /// read from the trial file on every call; null when there is none or the file is missing / unreadable. Never reads the environment.</summary>
    public static Move? AfterStepMove(string projectRoot, int id, int seqNow)
    {
        var file = Path.Combine(projectRoot, TrialDirectory, id + ".json");
        if (!File.Exists(file)) return null;
        try
        {
            var q = JsonNode.Parse(File.ReadAllBytes(file))!.AsObject();
            if ((int)q["questId"]! != id || q["trial"] is not JsonObject t || t["afterStep"] is not JsonArray rows) return null;
            foreach (var r in rows)
            {
                if (r is not JsonObject o || (string?)o["op"] != "talk" || (int)o["nextSeq"]! != seqNow || o["warp"] is not JsonObject w || w["position"] is not JsonArray { Count: 3 } p) continue;
                return new Move(id, (int)o["seq"]!, seqNow, (int)w["territory"]!, (long)w["popRange"]!, (double)p[0]!, (double)p[1]!, (double)p[2]!);
            }
            return null;
        }
        catch (Exception e) when (e is System.Text.Json.JsonException or InvalidOperationException or NullReferenceException or FormatException) { return null; }
    }

    /// <summary>The ids named by the environment right now (read on every call, never cached).</summary>
    public static IReadOnlyList<int> FromEnvironment() => Parse(Environment.GetEnvironmentVariable(Switch));

    public static IReadOnlyList<int> Parse(string? value) => (value ?? "").Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)
        .Where(x => x.Length > 0 && x.All(char.IsAsciiDigit) && int.TryParse(x, out _)).Select(int.Parse).Distinct().ToArray();

    /// <summary>The playable.json path the host should load. No ids: <paramref name="playablePath"/> itself, nothing written, nothing said.
    /// Otherwise &lt;stateDir&gt;/quest-trial/playable.json = the original plus every trial quest that has a readable trial file and is not
    /// already listed (quest-exp.json is copied beside it because QuestCatalog.Load reads it from the same directory). When nothing could
    /// be added the original path is returned.</summary>
    public static string Resolve(string playablePath, string projectRoot, string stateDir, IReadOnlyList<int> ids, Action<string> say)
    {
        if (ids.Count == 0 || !File.Exists(playablePath)) return playablePath;
        var root = JsonNode.Parse(File.ReadAllBytes(playablePath))!.AsObject();
        var list = root["quests"]!.AsArray();
        var listed = list.Select(q => (int)q!["questId"]!).ToHashSet();
        var added = new List<int>();
        foreach (var id in ids)
        {
            var file = Path.Combine(projectRoot, TrialDirectory, id + ".json");
            if (listed.Contains(id)) { say($"QUEST TRIAL: {id} is already in playable.json; trial file not used"); continue; }
            if (!File.Exists(file)) { say($"QUEST TRIAL: {id} has no trial file {TrialDirectory}/{id}.json; not added"); continue; }
            try
            {
                var q = JsonNode.Parse(File.ReadAllBytes(file))!.AsObject();
                if ((int)q["questId"]! != id || q["trial"] is not JsonObject) throw new InvalidDataException("not a trial quest object for this id");
                list.Add(q.DeepClone());
                listed.Add(id);
                added.Add(id);
                say($"QUEST TRIAL: {id} {(string?)q["name"]} added (INFERRED scene order, {Switch}); never played in the client");
            }
            catch (Exception e) when (e is System.Text.Json.JsonException or InvalidDataException or InvalidOperationException or NullReferenceException or FormatException)
            {
                say($"QUEST TRIAL: {id} trial file unreadable ({e.GetType().Name}: {e.Message}); not added");
            }
        }
        if (added.Count == 0) return playablePath;
        var dir = Path.Combine(stateDir, StateFolder);
        Directory.CreateDirectory(dir);
        var merged = Path.Combine(dir, "playable.json");
        File.WriteAllText(merged, root.ToJsonString());      // rewritten on every start, so it can never be stale against playable.json
        var exp = Path.Combine(Path.GetDirectoryName(playablePath) ?? ".", "quest-exp.json");
        var expCopy = Path.Combine(dir, "quest-exp.json");
        if (File.Exists(exp)) File.Copy(exp, expCopy, overwrite: true);
        else if (File.Exists(expCopy)) File.Delete(expCopy);
        say($"QUEST TRIAL: rules load {merged} ({list.Count} quests = playable.json + {string.Join(",", added)}); playable.json itself is unchanged");
        return merged;
    }
}
