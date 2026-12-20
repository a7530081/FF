using System.Text.Json.Nodes;
using Reimagined.Runs;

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
    // Trial 70058 cannot recover from an unavailable second duty after the first return.
    public static bool FinaleFiles(Func<string,bool> exists) =>
        new[] {
            "duties/index.json",
            "duties/cfc-16.json",
            "duties/cfc-830.json",
            "spawns/encounters/1044.json",
            "spawns/encounters/1048.json",
            "quest-battles/instance-bindings.json",
            "quest-battles/instance-qb5061.json",
            "npcs/1053.json",
            "travel/zone-lines.json",
            "quests/scenes/70058.json"
        }.All(exists) && !exists("spawns/1044.json") && !exists("spawns/1048.json");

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
                if (r is not JsonObject o || (string?)o["op"] != (id==66055 ? "accept" : "talk") || (int)o["nextSeq"]! != seqNow || o["warp"] is not JsonObject w || w["position"] is not JsonArray { Count: 3 } p) continue;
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
    /// be added the original path is returned.
    /// E27-eobj (per-file load isolation, WP-B B-5.1): each readable trial file is first loaded by <see cref="QuestCatalog.Load"/> as
    /// playable.json + that quest alone (a scratch file under &lt;stateDir&gt;/quest-trial/isolation-probe, deleted afterwards). A file that makes the
    /// loader throw (a kill without counter, a null BNpcName ...) is rejected with one line and the other trial quests still load; before this a
    /// single bad file threw inside the host's catalog load and disabled every trial quest. With only good files the merged file and the lines
    /// said are exactly the ones of the version before.</summary>
    public static string Resolve(string playablePath, string projectRoot, string stateDir, IReadOnlyList<int> ids, Action<string> say)
    {
        if (ids.Count == 0 || !File.Exists(playablePath)) return playablePath;
        var original = File.ReadAllBytes(playablePath);
        var root = JsonNode.Parse(original)!.AsObject();
        var dir = Path.Combine(stateDir, StateFolder);
        var dirExisted = Directory.Exists(dir);
        string? probeDir = null;
        string? LoadProblem(JsonObject quest)      // E27-eobj: null = playable.json + this quest loads
        {
            probeDir ??= Path.Combine(dir, "isolation-probe");
            Directory.CreateDirectory(probeDir);
            var probe = JsonNode.Parse(original)!.AsObject();
            probe["quests"]!.AsArray().Add(quest.DeepClone());
            var file = Path.Combine(probeDir, "playable.json");
            File.WriteAllText(file, probe.ToJsonString());
            try { QuestCatalog.LoadTrial(file, playablePath); return null; }
            catch (Exception e) when (e is not OutOfMemoryException) { return $"{e.GetType().Name}: {e.Message}"; }
        }
        var list = root["quests"]!.AsArray();
        var listed = list.Select(q => (int)q!["questId"]!).ToHashSet();
        var added = new List<int>();
        foreach (var id in ids.OrderBy(id => id == 65645))
        {
            if (id==65843 && (new[]{"OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_EVENT_ENEMIES"}
                .Any(k=>Environment.GetEnvironmentVariable(k)!="1") || !Reimagined.Runs.QuestVars.SeedOn ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65843.json"))))
            {
                say("QUEST TRIAL: 65843 requires the ore, fissure and field ambush");
                continue;
            }
            bool shipParts=id==65951 && Environment.GetEnvironmentVariable("OF_QUEST_SHIP_PARTS")=="1";
            if (shipParts && (new[]{"OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_EVENT_ENEMIES","OF_QUEST_ALLOW_HANDOVER"}
                    .Any(key=>Environment.GetEnvironmentVariable(key)!="1") ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/scenes/65951.json"))))
            {
                say("QUEST TRIAL: 65951 needs all ship part gates and scenes");
                continue;
            }
            if (id==65939 && (new[]{"OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_EVENT_ENEMIES","OF_QUEST_ALLOW_HANDOVER"}
                    .Any(key=>Environment.GetEnvironmentVariable(key)!="1") ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65939.json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/spawn-groups-e25d.json"))))
            {
                say("QUEST TRIAL: 65939 requires cage placement, dedicated spawn, variables and handover");
                continue;
            }
            if (id==66002 && (new[]{"OF_SCENES_NEW","OF_QUEST_EMOTE","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_REPORT_TRADE","OF_QUEST_VARS"}
                    .Any(key=>Environment.GetEnvironmentVariable(key)!="1") ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66002.json"))))
            {
                say("QUEST TRIAL: 66002 requires rescue scenes, emote, variables, bag placement and both trades");
                continue;
            }
            if (id==66538 && (Environment.GetEnvironmentVariable("OF_QUEST_RANGE")!="1" ||
                Environment.GetEnvironmentVariable("OF_QUEST_RANGE_FALLBACK")=="0" ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/range-triggers.json"))))
            {
                say("QUEST TRIAL: 66538 needs the waiting range");
                continue;
            }
            if (id is 66422 or 66425 or 66475 && (new[]{"OF_SCENES_NEW","OF_QUEST_RANGE","OF_QUEST_EVENT_ENEMIES"}.Any(k=>Environment.GetEnvironmentVariable(k)!="1")
                || Environment.GetEnvironmentVariable("OF_QUEST_RANGE_FALLBACK")=="0"
                || !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes",$"{id}.json"))
                || !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/range-triggers.json"))))
            {
                say($"QUEST TRIAL: {id} needs range positions, event enemies and ambush scenes");
                continue;
            }
            if (id is 66518 or 66522 && new[]{"OF_QUEST_EOBJ","OF_QUEST_EVENT_ENEMIES","OF_SCENES_NEW"}
                .Any(k=>Environment.GetEnvironmentVariable(k)!="1"))
            {
                say($"QUEST TRIAL: {id} requires search objects, event enemies and scenes");
                continue;
            }
            if (id==66517 && (Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")!="1" ||
                Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1"))
            {
                say("QUEST TRIAL: 66517 requires footprint objects and scenes");
                continue;
            }
            if (id==69409 && (Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1" ||
                Environment.GetEnvironmentVariable("OF_DUTY_CASTRUM_TRIAL")!="1" || Environment.GetEnvironmentVariable("OF_DUTY")!="1" ||
                Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")=="0" ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/scenes/69409.json"))))
            {
                say("QUEST TRIAL: 69409 needs Castrum combat and scenes");
                continue;
            }
            if (id==66897 && (!QuestRules.LeviathanTrial || Environment.GetEnvironmentVariable("OF_ROOM_WARP")!="1" ||
                Environment.GetEnvironmentVariable("OF_NO_TRAVEL")=="1" ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66897.json"))))
            {
                say("QUEST TRIAL: 66897 needs its field trial, scenes, travel and admiral's room");
                continue;
            }
            if (id is 70057 or 69421 && (Environment.GetEnvironmentVariable("OF_NO_TRAVEL")=="1" ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/trial/scenes",id+".json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/bnpc-models-trials.json")) ||
                (id==69421 && !QuestRules.ThunderTrial) ||
                (id==70057 && (!QuestBattlePrompt.ArchonTrial ||
                    !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id)))))
            {
                say($"QUEST TRIAL: {id} requires its dedicated combat profile, travel, actors and scenes");
                continue;
            }
            if (id==70058 && (Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1" ||
                Environment.GetEnvironmentVariable("OF_DUTY_PRAETORIUM_TRIAL")!="1" ||
                Environment.GetEnvironmentVariable("OF_DUTY_ULTIMA_TRIAL")!="1" ||
                Environment.GetEnvironmentVariable("OF_DUTY")!="1" ||
                Environment.GetEnvironmentVariable("OF_QB5061")!="1" || Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")=="0" ||
                Environment.GetEnvironmentVariable("OF_NO_TRAVEL")=="1" || QuestBattlePrompt.StrictBind ||
                !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id) ||
                QuestBattlePrompt.ParseWire(Environment.GetEnvironmentVariable("OF_QB_WIRE")).Contains("noenemies") ||
                !FinaleFiles(path=>File.Exists(Path.Combine(projectRoot,"data/original-client",path)))))
            {
                say("QUEST TRIAL: 70058 requires both duty trials, finale scenes, duty combat, travel and the adapted 5061 binding");
                continue;
            }
            if (id==66058 && (Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1" ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66058.json"))))
            {
                say("QUEST TRIAL: 66058 requires council scenes");
                continue;
            }
            if (id==66057 && (new[]{"OF_SCENES_NEW","OF_QB65","OF_QUEST_EOBJ","OF_QUEST_EMOTE","OF_QUEST_VARS",
                    "OF_ROOM_WARP","OF_WORKSHOP_TRIAL","OF_QUEST_ALLOW_HANDOVER"}
                .Any(k=>Environment.GetEnvironmentVariable(k)!="1") || Environment.GetEnvironmentVariable("OF_QUEST_VARS_SEED")=="off" ||
                Environment.GetEnvironmentVariable("OF_NO_TRAVEL")=="1" ||
                QuestBattlePrompt.StrictBind || !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66057.json"))))
            {
                say("QUEST TRIAL: 66057 needs workshop travel, key trade, tower and QB65");
                continue;
            }
            if (id==66541 && (new[]{"OF_SCENES_NEW","OF_QB64","OF_QUEST_RANGE","OF_QUEST_EMOTE","OF_QUEST_VARS",
                    "OF_ROOM_WARP","OF_WORKSHOP_TRIAL","OF_QUEST_ALLOW_HANDOVER"}
                .Any(k=>Environment.GetEnvironmentVariable(k)!="1") || Environment.GetEnvironmentVariable("OF_QUEST_VARS_SEED")=="off" ||
                Environment.GetEnvironmentVariable("OF_QUEST_RANGE_FALLBACK")=="0" || Environment.GetEnvironmentVariable("OF_NO_TRAVEL")=="1" ||
                QuestBattlePrompt.StrictBind || !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66541.json"))))
            {
                say("QUEST TRIAL: 66541 needs workshop travel, core trade, ride ranges and QB64");
                continue;
            }
            if (id==66540 && (new[]{"OF_SCENES_NEW","OF_QB63","OF_QUEST_EOBJ","OF_QUEST_EMOTE","OF_QUEST_VARS"}
                .Any(k=>Environment.GetEnvironmentVariable(k)!="1") || Environment.GetEnvironmentVariable("OF_QUEST_VARS_SEED")=="off" ||
                QuestBattlePrompt.StrictBind || !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66540.json"))))
            {
                say("QUEST TRIAL: 66540 needs QB63 patrol, targeted emote and seeded item");
                continue;
            }
            if (id==65697 && (new[]{"OF_QB14","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_ALLOW_HANDOVER"}
                .Any(k=>Environment.GetEnvironmentVariable(k)!="1") || Environment.GetEnvironmentVariable("OF_QUEST_VARS_SEED")=="off" || QuestBattlePrompt.StrictBind ||
                QuestBattlePrompt.ParseWire(Environment.GetEnvironmentVariable("OF_QB_WIRE")).Overlaps(["noenemies","seq=early"]) ||
                !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/e27-gap-order-4/scenes/65697.json"))))
            {
                say("QUEST TRIAL: 65697 needs QB14, seeded handover and relic scenes");
                continue;
            }
            if (id==66081 && (Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1" ||
                Environment.GetEnvironmentVariable("OF_ROOM_WARP")!="1" || !Reimagined.Runs.QuestVars.On ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66081.json"))))
            {
                say("QUEST TRIAL: 66081 needs dinner scenes, variables and the Admiral's Bridge");
                continue;
            }
            if (id==66087 && (!QuestBattlePrompt.ShadowTrial ||
                !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66087.json"))))
            {
                say("QUEST TRIAL: 66087 needs the guarded room, letter, waiting point and QB38");
                continue;
            }
            if (id==66080)
            {
                var battles=QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath));
                if (Environment.GetEnvironmentVariable("OF_QB36")!="1" ||
                    Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1" ||
                    Environment.GetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER")!="1" ||
                    !Reimagined.Runs.QuestVars.On || !Reimagined.Runs.QuestVars.SeedOn || QuestBattlePrompt.StrictBind ||
                    QuestBattlePrompt.ParseWire(Environment.GetEnvironmentVariable("OF_QB_WIRE")).Overlaps(["noenemies","seq=early"]) ||
                    !battles.Served(id) || battles.ByQuest[id] is not {QuestBattleId:36, AllBound:true} ||
                    !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66080.json")))
                {
                    say("QUEST TRIAL: 66080 requires QB36, scenes, seeded letter and victory-only credit");
                    continue;
                }
            }
            if (id==65950)
            {
                var battles=QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath));
                if (Environment.GetEnvironmentVariable("OF_QB24")!="1" ||
                    Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1" ||
                    Environment.GetEnvironmentVariable("OF_QUEST_VARS")!="1" || QuestBattlePrompt.StrictBind ||
                    QuestBattlePrompt.ParseWire(Environment.GetEnvironmentVariable("OF_QB_WIRE")).Overlaps(["noenemies","seq=early"]) ||
                    !battles.Served(id) || battles.ByQuest[id] is not {QuestBattleId:24, AllBound:true} ||
                    !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65950.json")))
                {
                    say("QUEST TRIAL: 65950 requires QB24, scenes, guards and victory-only credit");
                    continue;
                }
            }
            if (id==66005)
            {
                var battles=QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath));
                if (Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1" ||
                    Environment.GetEnvironmentVariable("OF_QUEST_VARS")!="1" || QuestBattlePrompt.StrictBind ||
                    QuestBattlePrompt.ParseWire(Environment.GetEnvironmentVariable("OF_QB_WIRE")).Overlaps(["noenemies","seq=early"]) ||
                    !battles.Served(id) || battles.ByQuest[id] is not {QuestBattleId:29, AllBound:true} ||
                    !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66005.json")))
                {
                    say("QUEST TRIAL: 66005 requires bound QB29, scenes, counters and victory-only credit");
                    continue;
                }
            }
            if (id==65665 && (Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1" ||
                Environment.GetEnvironmentVariable("OF_QUEST_VARS")!="1" || QuestBattlePrompt.StrictBind ||
                QuestBattlePrompt.ParseWire(Environment.GetEnvironmentVariable("OF_QB_WIRE")).Overlaps(["noenemies","seq=early"]) ||
                !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/e27-gap-order-4/scenes/65665.json"))))
            {
                say("QUEST TRIAL: 65665 needs the five rescue scenes and a bound QB15 instance with credit on victory");
                continue;
            }
            if (id is 65711 or 69391 && (new[]{"OF_SCENES_NEW","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_VARS","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_REPORT_TRADE"}
                .Any(k=>Environment.GetEnvironmentVariable(k)!="1") ||
                !File.Exists(Path.Combine(projectRoot,id==65711 ? TrialDirectory : "data/original-client/quests","scenes",id+".json"))))
            {
                say($"QUEST TRIAL: {id} needs forest placements, counters and report trade");
                continue;
            }
            if (id==65981 && (!QuestBattlePrompt.ForestObjects ||
                new[]{"OF_SCENES_NEW","OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_VARS"}
                .Any(k=>Environment.GetEnvironmentVariable(k)!="1") || Environment.GetEnvironmentVariable("OF_QUEST_VARS_SEED")=="off" ||
                !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/scenes/65981.json"))))
            {
                say("QUEST TRIAL: 65981 needs QB11, staged objects, scenes and seeded handover");
                continue;
            }
            if (id==66503 && (new[]{"OF_SCENES_NEW","OF_QB86","OF_QUEST_EOBJ","OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_VARS"}
                .Any(k=>Environment.GetEnvironmentVariable(k)!="1") || Environment.GetEnvironmentVariable("OF_QUEST_VARS_SEED")=="off" ||
                QuestBattlePrompt.StrictBind || !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66503.json"))))
            {
                say("QUEST TRIAL: 66503 needs QB86 campfire, scenes and seeded handover");
                continue;
            }
            if (id==66519 && (Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1"
                || Environment.GetEnvironmentVariable("OF_QB62")!="1" || QuestBattlePrompt.StrictBind
                || !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id)
                || !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66519.json"))))
            {
                say("QUEST TRIAL: 66519 needs QB62 instance, data bindings and rescue scene 3");
                continue;
            }
            if (id==66477 && (Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1"
                || Environment.GetEnvironmentVariable("OF_QB61")!="1" || QuestBattlePrompt.StrictBind
                || !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id)
                || !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66477.json"))))
            {
                say("QUEST TRIAL: 66477 needs QB61 instance, data bindings and rider scene 2");
                continue;
            }
            if (id==66448 && (Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1"
                || Environment.GetEnvironmentVariable("OF_QB60")!="1" || QuestBattlePrompt.StrictBind
                || !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id)
                || !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66448.json"))))
            {
                say("QUEST TRIAL: 66448 needs QB60 instance, data bindings and corrected scene 4");
                continue;
            }
            if (id==66447 && (Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")!="1"
                || Environment.GetEnvironmentVariable("OF_QUEST_VARS_COMPLETE")=="first"
                || !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66447.json"))))
            {
                say("QUEST TRIAL: 66447 needs three crates and the trial scene map");
                continue;
            }
            if (id==66446 && (new[]{"OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EVENT_ENEMIES"}.Any(k=>Environment.GetEnvironmentVariable(k)!="1")
                || Environment.GetEnvironmentVariable("OF_QUEST_VARS_COMPLETE")=="first"
                || !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/scenes/66446.json"))))
            {
                say("QUEST TRIAL: 66446 needs the event enemy, rescue scenes and all three credits");
                continue;
            }
            if (id==66426 && (Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1"
                || Environment.GetEnvironmentVariable("OF_QUEST_VARS")!="1" || Environment.GetEnvironmentVariable("OF_QUEST_VARS_SEED")=="off"
                || !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66426.json"))))
            {
                say("QUEST TRIAL: 66426 needs password scenes and seeded letter");
                continue;
            }
            if (id==66412 && (new[]{"OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_ALLOW_HANDOVER"}.Any(k=>Environment.GetEnvironmentVariable(k)!="1")
                || Environment.GetEnvironmentVariable("OF_QUEST_VARS_COMPLETE")=="first" || Environment.GetEnvironmentVariable("OF_QUEST_VARS_SEED")=="off"
                || !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66412.json"))))
            {
                say("QUEST TRIAL: 66412 needs all eight targets and handovers");
                continue;
            }
            if (id is 66391 or 66392 && (new[]{"OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EOBJ"}.Any(k=>Environment.GetEnvironmentVariable(k)!="1")
                || Environment.GetEnvironmentVariable("OF_QUEST_VARS_COMPLETE")=="first" || Environment.GetEnvironmentVariable("OF_QUEST_VARS_SEED")=="off"
                || (id==66391 && !File.Exists(Path.Combine(projectRoot,"data/original-client/npcs-additions/137.json")))
                || !File.Exists(Path.Combine(projectRoot,TrialDirectory,id==66391?"scenes/66391.json":"../scenes/66392.json"))))
            {
                say($"QUEST TRIAL: {id} needs separate target credit and scene map");
                continue;
            }
            if (id==66492 && (Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")!="1" ||
                Environment.GetEnvironmentVariable("OF_QUEST_VARS_COMPLETE")=="first" ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66492.json"))))
            {
                say("QUEST TRIAL: 66492 needs crystal objects and the trial map");
                continue;
            }
            if (id is 66384 or 66425 or 66475 or 66476 && (Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")!="1" ||
                Environment.GetEnvironmentVariable("OF_QUEST_VARS_COMPLETE")=="first"))
            {
                say("QUEST TRIAL: cargo needs three separate object credits");
                continue;
            }
            if (id==66393 && (new[]{"OF_DUTY","OF_DUTY_TITAN_TRIAL","OF_QUEST_EOBJ","OF_SCENES_NEW"}
                .Any(k=>Environment.GetEnvironmentVariable(k)!="1") || Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")=="0" ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/scenes/66393.json"))))
            {
                say("QUEST TRIAL: 66393 needs Titan duty combat and object scenes");
                continue;
            }
            if (id==66110 && (!Reimagined.Runs.QuestVars.On || !Reimagined.Runs.QuestVars.CompleteAll ||
                Environment.GetEnvironmentVariable("OF_ROOM_WARP")!="1" || Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1" ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66110.json"))))
            {
                say("QUEST TRIAL: 66110 requires room access, scenes and distinct villager counters");
                continue;
            }
            if (id is 66280 or 66282 && (!RunService.SylphLetterEnabled ||
                new[]{66280,66282}.Any(qid=>!File.Exists(Path.Combine(projectRoot,TrialDirectory,qid+".json")) ||
                    !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes",qid+".json")))))
            {
                say($"QUEST TRIAL: {id} requires both sylph letter trials, emotes, variables, scenes and trade");
                continue;
            }
            if (id==66050 && (!RunService.TotoEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66050.json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/duties/cfc-1.json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/spawns/encounters/1039.json"))))
            {
                say("QUEST TRIAL: 66050 requires CFC 1, combat, encounter and return scene");
                continue;
            }
            if (id==69398 && (!QuestBattlePrompt.PursuitTrial ||
                !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","69398.json"))))
            {
                say("QUEST TRIAL: 69398 requires a field guard, QB13, scenes and bound enemies");
                continue;
            }
            if (id==69415 && (Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1" ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","69415.json"))))
            {
                say("QUEST TRIAL: 69415 requires the mission dialogue map");
                continue;
            }
            if (id==66883 && (!RunService.InquiryEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66883.json")) ||
                !File.Exists(Path.Combine(projectRoot,QuestRangeTable.RelativePath))))
            {
                say("QUEST TRIAL: 66883 requires inquiry, scenes, ranges, seeds and both deliveries");
                continue;
            }
            if (id==65618 && (!QuestRules.ScholarEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65618.json"))))
            {
                say("QUEST TRIAL: 65618 requires scholar scenes, event objects and seeded quest variables");
                continue;
            }
            if (id==65605 && (!QuestRules.TraitorEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65605.json"))))
            {
                say("QUEST TRIAL: 65605 requires traitor scenes, event objects and seeded quest variables");
                continue;
            }
            if (id is >=65957 and <=65960 && (!QuestRules.ForkEnabled(id) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes",id+".json"))))
            {
                say($"QUEST TRIAL: {id} requires fork scenes, object checks and quest variables");
                continue;
            }
            if (id is >=67116 and <=67119 && (!QuestRules.HwGatewayEnabled(id) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes",id+".json"))))
            {
                say($"QUEST TRIAL: {id} requires offline HW gateway scenes and quest variables");
                continue;
            }
            if (id is 65962 or 65963 && (!QuestRules.BanquetEnabled(id) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes",id+".json"))))
            {
                say($"QUEST TRIAL: {id} requires banquet scenes, object and trade checks and quest variables");
                continue;
            }
            if (id==65956 && (!QuestRules.Search65956Enabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65956.json"))))
            {
                say("QUEST TRIAL: 65956 requires search65956 scenes, object and seeded quest variables");
                continue;
            }
            if (id==65965 && (!QuestRules.OathEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65965.json"))))
            {
                say("QUEST TRIAL: 65965 requires oath scenes, object and seeded quest variables");
                continue;
            }
            if (id==65901 && (!QuestRules.CrateEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65901.json"))))
            {
                say("QUEST TRIAL: 65901 requires crate, single-item handover, object, scenes and seeds");
                continue;
            }
            if (id==65954 && (!RunService.CrossroadsEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65954.json"))))
            {
                say("QUEST TRIAL: 65954 requires crossroads scenes, ranges and event enemies");
                continue;
            }
            if (id==65904 && (!RunService.InterceptEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65904.json"))))
            {
                say("QUEST TRIAL: 65904 requires intercept scenes, ranges and event enemies");
                continue;
            }
            if (id==65900 && (!RunService.MarketEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65900.json"))))
            {
                say("QUEST TRIAL: 65900 requires market scenes, enemies and wait object");
                continue;
            }
            if (id==65899 && (!QuestRules.PillarsEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65899.json"))))
            {
                say("QUEST TRIAL: 65899 requires pillars scenes and seeded quest variables");
                continue;
            }
            if (id==65624 && (!QuestRules.MarshalEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65624.json"))))
            {
                say("QUEST TRIAL: 65624 requires marshal scenes and seeded quest variables");
                continue;
            }
            if (id==65620 && (!QuestRules.IceEnabled ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/duties/cfc-79.json")) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65620.json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/duties/result-contracts/79.json"))))
            {
                say("QUEST TRIAL: 65620 requires offline ice scenes and CFC 79 result contract");
                continue;
            }
            if (id==70127 && (!QuestRules.BridgeEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","70127.json"))))
            {
                say("QUEST TRIAL: 70127 requires offline bridge scenes and seeded quest variables");
                continue;
            }
            if (id==65905 && (!QuestRules.RiftEnabled ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/duties/cfc-84.json")) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65905.json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/duties/result-contracts/84.json"))))
            {
                say("QUEST TRIAL: 65905 requires offline rift scenes and CFC 84 result contract");
                continue;
            }
            if (id==65902 && (!QuestRules.TowerEnabled ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/duties/cfc-32.json")) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65902.json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/duties/result-contracts/32.json"))))
            {
                say("QUEST TRIAL: 65902 requires offline tower scenes and CFC 32 result contract");
                continue;
            }
            if (id==65611 && (!QuestRules.SnowEnabled ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/duties/cfc-27.json")) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65611.json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/duties/result-contracts/27.json"))))
            {
                say("QUEST TRIAL: 65611 requires offline snow scenes and CFC 27 result contract");
                continue;
            }
            if (id==65614 && (!QuestRules.CouncilEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65614.json"))))
            {
                say("QUEST TRIAL: 65614 requires council scenes and seeded quest variables");
                continue;
            }
            if (id==65588 && (!QuestRules.ScribeEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65588.json"))))
            {
                say("QUEST TRIAL: 65588 requires scribe scenes and seeded quest variables");
                continue;
            }
            if (id==66996 && (!QuestRules.UniformsEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66996.json"))))
            {
                say("QUEST TRIAL: 66996 requires uniforms scenes, seeded quest variables and handovers");
                continue;
            }
            if (id==66993 && (!QuestRules.RecruitmentEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66993.json"))))
            {
                say("QUEST TRIAL: 66993 requires recruitment scenes and seeded quest variables");
                continue;
            }
            if (id==66979 && (!QuestRules.UnrestEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66979.json"))))
            {
                say("QUEST TRIAL: 66979 requires unrest scenes, targeted emotes and seeded quest variables");
                continue;
            }
            if (id==66895 && (!RunService.GatesEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66895.json")) ||
                !File.Exists(Path.Combine(projectRoot,QuestRangeTable.RelativePath))))
            {
                say("QUEST TRIAL: 66895 requires gate scenes, ranges and event enemies");
                continue;
            }
            if (id==66894 && (!RunService.ScoutsEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66894.json")) ||
                !File.Exists(Path.Combine(projectRoot,QuestRangeTable.RelativePath))))
            {
                say("QUEST TRIAL: 66894 requires scout scenes, ranges, event enemies and report trade");
                continue;
            }
            if (id==65610 && (!RunService.StrikeEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65610.json")) ||
                !File.Exists(Path.Combine(projectRoot,QuestRangeTable.RelativePath))))
            {
                say("QUEST TRIAL: 65610 requires strike scenes, ranges, enemies, investigation and trade");
                continue;
            }
            if (id==65613 && (!RunService.HarriersEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65613.json")) ||
                !File.Exists(Path.Combine(projectRoot,QuestRangeTable.RelativePath))))
            {
                say("QUEST TRIAL: 65613 requires harriers scenes, ranges, enemies, and footprints");
                continue;
            }
            if (id==65589 && (!RunService.FourthEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65589.json")) ||
                !File.Exists(Path.Combine(projectRoot,QuestRangeTable.RelativePath))))
            {
                say("QUEST TRIAL: 65589 requires fourth scenes, ranges and event enemies");
                continue;
            }
            if (id==66995 && (!RunService.FrostEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66995.json")) ||
                !File.Exists(Path.Combine(projectRoot,QuestRangeTable.RelativePath))))
            {
                say("QUEST TRIAL: 66995 requires frost scenes, range and event enemies");
                continue;
            }
            if (id==69419 && (!RunService.UprisingEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","69419.json"))))
            {
                say("QUEST TRIAL: 69419 requires uprising scenes, seeded quest variables and event enemies");
                continue;
            }
            if (id==66888 && (!RunService.CaravanEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66888.json"))))
            {
                say("QUEST TRIAL: 66888 requires the caravan trial, scenes, event objects and enemies");
                continue;
            }
            if (id==66882 && (!RunService.CrystalTheftEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66882.json"))))
            {
                say("QUEST TRIAL: 66882 requires the crystal theft trial, scenes, event objects and enemies");
                continue;
            }
            if (id==66728 && (!RunService.WhiteTrailEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66728.json")) ||
                !File.Exists(Path.Combine(projectRoot,QuestRangeTable.RelativePath))))
            {
                say("QUEST TRIAL: 66728 requires the white trail trial, scenes, ranges and event enemies");
                continue;
            }
            if (id==66726 && (!QuestRules.MoogleEnabled || !ids.Contains(69410) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66726.json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/range-triggers.json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/npcs/152.json"))))
            {
                say("QUEST TRIAL: 66726 requires the dedicated escort, previous route, area and placement tables");
                continue;
            }
            if (id==69410 && (!RunService.ChaseEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","69410.json")) ||
                !File.Exists(Path.Combine(projectRoot,QuestRangeTable.RelativePath))))
            {
                say("QUEST TRIAL: 69410 requires the chase trial, NPC scenes, range and event enemy");
                continue;
            }
            if (id==66335 && (!RunService.JoinEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66335.json"))))
            {
                say("QUEST TRIAL: 66335 needs the floating pair, scenes and the Level range fallback");
                continue;
            }
            if (id==66337 && (!RunService.ManorEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66337.json")) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"66336.json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/scenes/66336.json"))))
            {
                say("QUEST TRIAL: 66337 needs the four button trades, manor director and scenes");
                continue;
            }
            if (id is 66322 or 66323 && (!RunService.FloatingEnabled || new[]{"66322.json","66323.json"}.Any(file=>
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,file)) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes",file)))))
            {
                say($"QUEST TRIAL: {id} requires both Floating Village quests, search, item and trade switches");
                continue;
            }
            if (id==66318 && (!QuestBattlePrompt.WilredTrial ||
                !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66318.json"))))
            {
                say("QUEST TRIAL: 66318 requires QB58, scenes and OF_QB58_NAMES=candidate (4252790 remains OPEN)");
                continue;
            }
            if (id==66260 && (!QuestBattlePrompt.ClaxioTrial ||
                !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66260.json"))))
            {
                say("QUEST TRIAL: 66260 requires QB57, scenes and OF_QB57_NAMES=candidate (4261155 remains OPEN)");
                continue;
            }
            if (id==66274 && (!RunService.SurveyEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66274.json"))))
            {
                say("QUEST TRIAL: 66274 requires forest survey, event enemies and search placements");
                continue;
            }
            if (id==66255 && (!RunService.SupplyEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66255.json")) ||
                !File.Exists(Path.Combine(projectRoot,QuestRangeTable.RelativePath))))
            {
                say("QUEST TRIAL: 66255 requires four interviews, forest ambush, crate and trade");
                continue;
            }
            if (id==69394 && (!QuestRules.MushroomsEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","69394.json"))))
            {
                say("QUEST TRIAL: 69394 requires forest enemy credit, mushroom placements, variables and trade");
                continue;
            }
            if (id==66251 && (!QuestRules.ContactEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66251.json"))))
            {
                say("QUEST TRIAL: 66251 requires First Contact, emote, item and report switches");
                continue;
            }
            if (id is 66311 or 66314 && (!RunService.AmbushEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66311.json")) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66314.json"))))
            {
                say($"QUEST TRIAL: {id} needs both ambush quests, enemy, scene, variable and report switches");
                continue;
            }
            if (id==66292 && (!RunService.BeaconEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66292.json"))))
            {
                say("QUEST TRIAL: 66292 requires the beacon, enemy, item, scene and report switches");
                continue;
            }
            if (id==66246 && (!RunService.MilkrootEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66246.json"))))
            {
                say("QUEST TRIAL: 66246 requires the milkroot trial, enemy, item, scene and report switches");
                continue;
            }
            if (id is 66157 or 66158 &&
                (Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1" ||
                 !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes",id+".json")) ||
                 (id==66157 ? new[]{"OF_QUEST_RANGE","OF_QUEST_RANGE_FALLBACK","OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS"}
                             : new[]{"OF_QUEST_VARS","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_TRADE_MULTI"})
                    .Any(k=>Environment.GetEnvironmentVariable(k)!="1") ||
                 !Reimagined.Runs.QuestVars.SeedOn))
            {
                say($"QUEST TRIAL: {id} requires camp scenes and corresponding range/enemy or object/trade switches");
                continue;
            }
            if (id==66156 && (new[]{"OF_SCENES_NEW","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_VARS"}
                .Any(k=>Environment.GetEnvironmentVariable(k)!="1") || !Reimagined.Runs.QuestVars.SeedOn ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66156.json"))))
            {
                say("QUEST TRIAL: 66156 requires burial scenes, both object placements and item counters");
                continue;
            }
            if (id==66154 && (new[]{"OF_QUEST_EVENT_ENEMIES","OF_SCENES_NEW","OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER"}
                .Any(k=>Environment.GetEnvironmentVariable(k)!="1") ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66154.json"))))
            {
                say("QUEST TRIAL: 66154 requires recovery actors, event enemies and report trade");
                continue;
            }
            if (CompanyRescue.For(id) is {} rescue && (!rescue.Enabled ||
                !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes",id+".json")) ||
                !File.Exists(Path.Combine(projectRoot,QuestRangeTable.RelativePath))))
            {
                say($"QUEST TRIAL: {id} requires matching company battle, crash range and scenes");
                continue;
            }
            if (id==66047 && (!QuestRules.SpeechEnabled ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66047.json"))))
            {
                say("QUEST TRIAL: 66047 requires all three speech counters, scenes, object interactions and room access");
                continue;
            }
            if (id==65879 && (!QuestBattlePrompt.IfritTrial ||
                !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65879.json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/duties/cfc-56.json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/spawns/encounters/1045.json")) ||
                File.Exists(Path.Combine(projectRoot,"data/original-client/spawns/1045.json"))))
            {
                say("QUEST TRIAL: 65879 requires QB45, object prompt, scenes and CFC 56 combat");
                continue;
            }
            if (id==66196 && (Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")=="0" ||
                Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1" || Environment.GetEnvironmentVariable("OF_QB44")!="1" ||
                QuestBattlePrompt.StrictBind || !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id) ||
                QuestBattlePrompt.ParseWire(Environment.GetEnvironmentVariable("OF_QB_WIRE")).Overlaps(["noenemies","seq=early"]) ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66196.json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/duties/cfc-3.json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/spawns/encounters/1038.json")) ||
                File.Exists(Path.Combine(projectRoot,"data/original-client/spawns/1038.json"))))
            {
                say("QUEST TRIAL: 66196 requires Copperbell combat, scenes and QB44 with a late prompt");
                continue;
            }
            if (id==66213 && (Environment.GetEnvironmentVariable("OF_DUTY")!="1" ||
                Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")=="0" ||
                Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1" ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66213.json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/duties/cfc-2.json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/spawns/encounters/1037.json")) ||
                File.Exists(Path.Combine(projectRoot,"data/original-client/spawns/1037.json"))))
            {
                say("QUEST TRIAL: 66213 requires Tam-Tara combat, scenes and a single encounter source");
                continue;
            }
            if (id==65781 && (Environment.GetEnvironmentVariable("OF_DUTY")!="1" ||
                Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")=="0" ||
                Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1" ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","65781.json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/duties/cfc-4.json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/spawns/encounters/1036.json")) ||
                File.Exists(Path.Combine(projectRoot,"data/original-client/spawns/1036.json"))))
            {
                say("QUEST TRIAL: 65781 requires Sastasha combat, scenes and a single encounter source");
                continue;
            }
            if (id==66055 && (Environment.GetEnvironmentVariable("OF_DUTY")!="1" ||
                Environment.GetEnvironmentVariable("OF_DUTY_GARUDA_TRIAL")!="1" || Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")=="0" ||
                Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1" ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66055.json"))))
            {
                say("QUEST TRIAL: 66055 requires the Garuda combat trial and arrival scenes");
                continue;
            }
            if (id==66488 && (Environment.GetEnvironmentVariable("OF_DUTY")!="1" ||
                Environment.GetEnvironmentVariable("OF_DUTY_VIGIL_TRIAL")!="1" || Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")=="0" ||
                Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1" ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66488.json"))))
            {
                say("QUEST TRIAL: 66488 requires the Vigil combat trial and arrival scenes");
                continue;
            }
            if (id==66368 && (Environment.GetEnvironmentVariable("OF_DUTY")!="1" ||
                Environment.GetEnvironmentVariable("OF_DUTY_BRAY_TRIAL")!="1" || Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")=="0"))
            {
                say("QUEST TRIAL: 66368 needs the Brayflox duty trial and combat");
                continue;
            }
            if (id==69406 && !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","69406.json")))
            {
                say("QUEST TRIAL: missing 69406 trial scene map");
                continue;
            }
            if (id==69401 && (new[]{"OF_QUEST_EOBJ_SPAWN","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_VARS"}
                .Any(k=>Environment.GetEnvironmentVariable(k)!="1") || Environment.GetEnvironmentVariable("OF_QUEST_VARS_SEED")=="off"))
            {
                say("QUEST TRIAL: 69401 needs spawned objects, handovers and seeded quest variables");
                continue;
            }
            if (id==66463 && Environment.GetEnvironmentVariable("OF_QUEST_VARS_COMPLETE")=="first")
            {
                say("QUEST TRIAL: 66463 needs three distinct deliveries");
                continue;
            }
            if (id==66054 && !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66054.json")))
            {
                say("QUEST TRIAL: 66054 needs concluding scene 7");
                continue;
            }
            if (id is 66054 or 66345 or 66346 or 66348 or 66357 or 66358 or 66386 or 66463 or 66537 or 66538 or 69401 or 69406 && (new[]{"OF_SCENES_NEW","OF_QUEST_EOBJ","OF_QUEST_EVENT_ENEMIES"}
                .Any(k=>Environment.GetEnvironmentVariable(k)!="1") ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/scenes",id+".json"))))
            {
                say($"QUEST TRIAL: {id} needs search objects, event enemies and new scenes");
                continue;
            }
            if (id is 66054 or 66336 or 66348 or 66357 or 66358 or 66368 or 66384 or 66386 or 66425 or 66447 or 66463 or 66475 or 66476 or 66492 or 66537 or 69406 or 69407 && (new[]{"OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER","OF_SCENES_NEW","OF_QUEST_VARS"}
                .Any(k=>Environment.GetEnvironmentVariable(k)!="1") || Environment.GetEnvironmentVariable("OF_QUEST_VARS_SEED")=="off" ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/scenes",id+".json"))))
            {
                say($"QUEST TRIAL: {id} requires report trades, handovers, new scenes and seeded quest variables");
                continue;
            }
            if (id is 69399 or 66476 or 69408 && (Environment.GetEnvironmentVariable("OF_QUEST_EMOTE")!="1" ||
                Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1" ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes",id+".json"))))
            {
                say($"QUEST TRIAL: {id} needs its trial scene map, OF_QUEST_EMOTE=1 and OF_SCENES_NEW=1");
                continue;
            }
            if (id == 65645 && (!listed.Contains(65643) || !IntroTourTable.SwitchOn ||
                Environment.GetEnvironmentVariable("OF_SCENES_NEW") != "1" || Environment.GetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER") != "1" ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/scenes/65645.json")) ||
                IntroTourTable.Load(projectRoot, acnTrial: true).Find(id) == null))
            {
                say("QUEST TRIAL: 65645 requires 65643, intro, handover, new scenes and the Arcanist tour");
                continue;
            }
            if (id==65917 && (new[]{"OF_SCENES_NEW","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_EVENT_ENEMIES"}
                .Any(key=>Environment.GetEnvironmentVariable(key)!="1") ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/spawn-groups-e25d.json")) ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/scenes/65917.json"))))
            {
                say("QUEST TRIAL: 65917 needs egg interaction and field enemy placements");
                continue;
            }
            if (id==65923 && (new[]{"OF_SCENES_NEW","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_EVENT_ENEMIES",
                    "OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_VARS"}.Any(key=>Environment.GetEnvironmentVariable(key)!="1") ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/scenes/65923.json"))))
            {
                say("QUEST TRIAL: 65923 needs two cargo sites, event enemy and report trade");
                continue;
            }
            if (id is 66043 or 66064 or 66082 && (new[]{"OF_ROOM_WARP","OF_SCENES_NEW","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_REPORT_TRADE",
                "OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_VARS"}.Any(k=>Environment.GetEnvironmentVariable(k)!="1") ||
                Environment.GetEnvironmentVariable("OF_QUEST_VARS_SEED")=="off" ||
                !File.Exists(Path.Combine(projectRoot,TrialDirectory,$"scenes/{id}.json"))))
            {
                say($"QUEST TRIAL: {id} needs boarding sites, scene overlay, letters and room guide");
                continue;
            }
            if (id==65985 && (Environment.GetEnvironmentVariable("OF_ROOM_WARP")!="1" ||
                Environment.GetEnvironmentVariable("OF_SCENES_NEW")!="1" ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/scenes/65985.json"))))
            {
                say("QUEST TRIAL: 65985 needs festival scenes and Lotus Stand guide");
                continue;
            }
            if (id==65983 && Environment.GetEnvironmentVariable("OF_QB12")=="1" &&
                (Environment.GetEnvironmentVariable("OF_QUEST_VARS_SEED")=="off" || Environment.GetEnvironmentVariable("OF_QUEST_VARS")!="1" || QuestBattlePrompt.StrictBind ||
                QuestBattlePrompt.ParseWire(Environment.GetEnvironmentVariable("OF_QB_WIRE")).Overlaps(["noenemies","seq=early"]) ||
                !QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(playablePath)).Served(id)))
            {
                say("QUEST TRIAL: 65983 needs bound QB12, counters and victory-only progress");
                continue;
            }
            if (id==65983 && (new[]{"OF_ROOM_WARP","OF_SCENES_NEW","OF_QUEST_ALLOW_HANDOVER"}.Any(k=>Environment.GetEnvironmentVariable(k)!="1") ||
                !File.Exists(Path.Combine(projectRoot,"data/original-client/quests/scenes/65983.json"))))
            {
                say("QUEST TRIAL: 65983 needs guide, scenes and trade");
                continue;
            }
            var file = shipParts ? Path.Combine(projectRoot,TrialDirectory,"ship-parts","65951.json")
                : id == 65923 ? Path.Combine(projectRoot,"data/original-client/quests/e27-gap-cap-3/65923.json")
                : id==65983 && Environment.GetEnvironmentVariable("OF_QB12")=="1" ? Path.Combine(projectRoot,"data/original-client/quest-battles/instance-qb12.json")
                : id is 65917 or 65983 ? Path.Combine(projectRoot,$"data/original-client/quests/e27-gap-cap-2/{id}.json")
                : id == 65665 ? Path.Combine(projectRoot,"data/original-client/quests/e27-gap-order-4/65665.json")
                : id == 65697 ? Path.Combine(projectRoot,"data/original-client/quest-battles/instance-qb14.json")
                : id == 65981 ? Path.Combine(projectRoot,"data/original-client/quest-battles/instance-qb11.json")
                : id == 65645 ? Path.Combine(projectRoot, IntroTourTable.ArcanistPath)
                : Path.Combine(projectRoot, TrialDirectory, id + ".json");
            if (listed.Contains(id)) { say($"QUEST TRIAL: {id} is already in playable.json; trial file not used"); continue; }
            if (!File.Exists(file)) { say($"QUEST TRIAL: {id} has no trial file {TrialDirectory}/{id}.json; not added"); continue; }
            try
            {
                var q = JsonNode.Parse(File.ReadAllBytes(file))!.AsObject();
                if (id==70127 && (q["steps"]?[1]?["interactions"] is not JsonArray {Count:1} prompt70127 ||
                    (bool?)prompt70127[0]?["completesStep"]!=false || (int?)prompt70127[0]?["headScene"]!=2 ||
                    (int?)prompt70127[0]?["startsQuestBattle"]?["questBattleId"]!=BridgeDefense.InstanceContent ||
                    (int?)prompt70127[0]?["startsQuestBattle"]?["battleTerritoryTypeId"]!=BridgeDefense.Territory))
                {
                    say("QUEST TRIAL: 70127 prompt cannot complete the battle");
                    continue;
                }
                // Qty in QuestStepDef only counts HUD-backed objectives. Validate the raw group here.
                if (id==65954 && !new[]{4,5}.All(i=>q["steps"]?[i]?["todos"] is JsonArray {Count:1} group65954 &&
                    (int?)group65954[0]?["qty"]==6 && group65954[0]?["counter"]==null))
                {
                    say("QUEST TRIAL: 65954 expects two groups of six without HUD counters");
                    continue;
                }
                if (id==65904 && !new[]{3,4}.All(i=>q["steps"]?[i]?["todos"] is JsonArray {Count:1} objective &&
                    (int?)objective[0]?["qty"]==3 && objective[0]?["counter"]==null))
                {
                    say("QUEST TRIAL: 65904 expects two groups of three without HUD counters");
                    continue;
                }
                if (id==65900 && (q["steps"]?[2]?["todos"] is not JsonArray {Count:1} market ||
                    (int?)market[0]?["qty"]!=4 || market[0]?["counter"]!=null))
                {
                    say("QUEST TRIAL: 65900 expects four enemies without a HUD counter");
                    continue;
                }
                if (id==65613 && (q["steps"]?[5]?["todos"] is not JsonArray {Count:1} group ||
                    (int?)group[0]?["qty"]!=2 || group[0]?["counter"]!=null))
                {
                    say("QUEST TRIAL: 65613 expects two enemies without a HUD counter");
                    continue;
                }
                if (id == 65923)
                {
                    q=q["definition"]!.AsObject();
                    q["trial"]=new JsonObject { ["status"]="INFERRED cargo search and toad timing" };
                }
                if (id==65983 && Environment.GetEnvironmentVariable("OF_QB12")=="1") q=q["questTrial"]!.AsObject();
                else if (id == 65983) q["trial"] = new JsonObject { ["status"]="INFERRED guide, QB12 OPEN" };
                if (id == 65917) q["trial"] = new JsonObject { ["status"]="INFERRED nest trigger" };
                if (id == 65665) q["trial"] = new JsonObject { ["status"]="INFERRED rescue scenes" };
                if (id is 65981 or 65697) q = q["questTrial"]!.AsObject();
                if (id == 65645)
                {
                    q = q["definition"]!.AsObject();
                    if ((int)q["requirements"]!["startClassJobId"]! != 26 || q["requirements"]!["previous"]?.ToJsonString() != "[65643]")
                        throw new InvalidDataException("unexpected Arcanist requirements");
                    q["trial"] = new JsonObject { ["status"] = "INFERRED intro tour" };
                }
                if ((int)q["questId"]! != id || q["trial"] is not JsonObject) throw new InvalidDataException("not a trial quest object for this id");
                if (LoadProblem(q) is { } problem)
                {
                    say($"QUEST TRIAL: {id} rejected: {problem}; not added, the other trial quests still load (E27-eobj load isolation)");
                    continue;
                }
                if (id==66039 && ((int?)q["trial"]?["stoneItem"]!=2000369 ||
                    new[]{"OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_EVENT_ENEMIES",
                        "OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER"}.Any(k=>Environment.GetEnvironmentVariable(k)!="1") ||
                    !Reimagined.Runs.QuestVars.SeedOn || !File.Exists(Path.Combine(projectRoot,TrialDirectory,"scenes","66039.json"))))
                {
                    say("QUEST TRIAL: 66039 requires three malachite sites, event enemies and a report trade");
                    continue;
                }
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
        if (probeDir is not null && Directory.Exists(probeDir)) Directory.Delete(probeDir, recursive: true);
        if (added.Count == 0)
        {
            if (!dirExisted && Directory.Exists(dir) && !Directory.EnumerateFileSystemEntries(dir).Any()) Directory.Delete(dir);
            return playablePath;
        }
        Directory.CreateDirectory(dir);
        var merged = Path.Combine(dir, "playable.json");
        File.WriteAllText(merged, root.ToJsonString());      // rewritten on every start, so it can never be stale against playable.json
        var exp = Path.Combine(Path.GetDirectoryName(playablePath) ?? ".", "quest-exp.json");
        var expCopy = Path.Combine(dir, "quest-exp.json");
        if (File.Exists(exp)) File.Copy(exp, expCopy, overwrite: true);
        else if (File.Exists(expCopy)) File.Delete(expCopy);
        try { QuestCatalog.LoadTrial(merged, playablePath); }        // E27-eobj: each file loaded alone; the combination is checked once more
        catch (Exception e) when (e is not OutOfMemoryException)
        {
            say($"QUEST TRIAL: the merged trial catalog does not load ({e.GetType().Name}: {e.Message}); rules load playable.json without trial quests");
            return playablePath;
        }
        say($"QUEST TRIAL: rules load {merged} ({list.Count} quests = playable.json + {string.Join(",", added)}); playable.json itself is unchanged");
        return merged;
    }
}
