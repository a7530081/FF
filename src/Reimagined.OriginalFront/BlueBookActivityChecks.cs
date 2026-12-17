using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront.E27;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed partial class BlueBookActivity
{
    public static void SelfTest(string project, string dir, Action<bool, string> check)
    {
        var old = Environment.GetEnvironmentVariable(Switch);
        void Verify(bool ok, string what) => check(ok, "blue book " + what);
        try
        {
            Environment.SetEnvironmentVariable(Switch, null);
            var path = Path.Combine(dir, "bluebook-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(path);
            var jobs = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
            var file = Path.Combine(path, "synthetic.json");
            var serializer = new JsonSerializerOptions(JsonSerializerDefaults.Web);
            string actor = "one";
            int serial = 0;
            Operation Op(string name) => new($"blue-{++serial}-{name}", "synthetic", actor);
            var place = new RoomWarpState(129, Vector3.Zero, false, false, false, false, false, new HashSet<int>());
            var tests = new List<string>();
            ActivityContext Context(RunService runs) => new(project, runs, Op,
                () => runs.GetCharacter("synthetic", actor).Career, () => place, () => DateTimeOffset.UnixEpoch, tests.Add);
            static JsonObject Msg(string operation) => new()
            {
                ["type"] = "blue-book-op", ["ctx"] = (1L << 52) + 42, ["op"] = operation
            };
            static JsonObject With(string operation, string key, JsonNode? value)
            {
                var m = Msg(operation);
                m[key] = value;
                return m;
            }
            using (var runs = new RunService(jobs, file, saveMode: SaveMode.Deferred))
            {
                runs.CreateCharacter(Op("new"), "THM");
                actor = "two";
                runs.CreateCharacter(Op("new"), "MRD");
                actor = "one";
                long revision = runs.Revision;
                var ctx = Context(runs);
                Verify(Attach(ctx) == null, "off by default");
                Environment.SetEnvironmentVariable(Switch, "1");
                var host = Attach(ctx)!;
                var data = host.index ?? throw new InvalidDataException("missing catalogue");
                var router = new ActivityRouter();
                router.Register(host);
                Reply Send(JsonObject m)
                {
                    object? output = null;
                    if (!router.TryHandle("blue-book-op", m, o => output = o)) throw new InvalidOperationException();
                    return (Reply)output!;
                }
                JsonObject View(Reply reply) => JsonSerializer.SerializeToNode(reply.Data, serializer)!.AsObject();
                var status = Send(Msg("status"));
                string json = JsonSerializer.Serialize(status, serializer);
                Verify(status is { Accepted: true, Type: "blue-book-result" } && status.Ctx == (1L << 52) + 42 &&
                    !json.Contains("synthetic") && !json.Contains("characterId") && !json.Contains("ownerId"),
                    "route, 64-bit correlation and anonymous response");
                var state = View(status);
                Verify((int?)state["spells"] == 124 && (int?)state["relatedQuests"] == 16 &&
                    (int?)state["approvedPairs"] == 0 && (int?)state["activeLimit"] == 24, "124 entries, 16 links, no pairs, 24 slots");
                Verify((int?)state["promotion"]?["quest"] == Promotion && (int?)state["mainScenario"]?["quest"] == Story &&
                    (int?)state["requiredLevel"] == 50 && (int?)state["startingLevel"] == 1 &&
                    (int?)state["soulCrystalItemId"] == Soul && (bool?)state["combatClass"] == true &&
                    (bool?)state["levelMet"] == false && (bool?)state["limitedJobRegistered"] == false,
                    "promotion cost, initial level and actual registration stay distinct");
                Verify((bool?)state["learnedStateAvailable"] == false && (bool?)state["canCast"] == false &&
                    (bool?)state["canPromote"] == false && (bool?)state["canLearn"] == false,
                    "no grants from reading");
                var seen = new List<int>();
                int? offset = 0;
                for (var i = 0; i < 8 && offset.HasValue; i++)
                {
                    var page = With("list", "offset", offset.Value);
                    page["limit"] = 24;
                    var result = View(Send(page));
                    foreach (var item in result["spells"]!.AsArray()) seen.Add((int)item!["number"]!);
                    offset = (int?)result["next"];
                }
                Verify(offset == null && seen.SequenceEqual(Enumerable.Range(1, 124)), "bounded pages without gaps");
                Verify(Send(With("list", "offset", -1)).Reason == "blue-book-page" &&
                    Send(With("list", "offset", 124)).Reason == "blue-book-page" &&
                    Send(With("list", "limit", 25)).Reason == "blue-book-page" &&
                    Send(With("list", "limit", 0)).Reason == "blue-book-page", "negative, empty and oversized pages refused");
                bool consistent = true;
                foreach (var item in data.Sorted)
                {
                    var byAction = View(Send(With("inspect", "action", item.Action)));
                    var byNumber = View(Send(With("inspect", "number", item.Number)));
                    consistent &= JsonNode.DeepEquals(byAction, byNumber) && (int?)byAction["spell"]?["action"] == item.Action &&
                        (bool?)byAction["canLearn"] == false && (bool?)byAction["canCast"] == false;
                    if (item.ForQuest > 0)
                    {
                        var byQuest = View(Send(With("quest", "quest", item.ForQuest)));
                        consistent &= JsonNode.DeepEquals(byAction["spell"], byQuest["spell"]) &&
                            (int?)byQuest["previous"]?["quest"] == item.Previous &&
                            (int?)byQuest["requiredFor"]?["quest"] == item.ForQuest;
                    }
                }
                Verify(consistent, "all 124 actions and all 16 quest references agree");
                var duplicate = With("inspect", "number", 26);
                duplicate["action"] = 11384;
                Verify(Send(duplicate).Reason == "blue-book-selector" &&
                    Send(With("inspect", "action", 3130)).Reason == "blue-book-unknown-spell" &&
                    Send(With("inspect", "action", 23416)).Reason == "blue-book-unknown-spell" &&
                    Send(With("inspect", "action", 7562)).Reason == "blue-book-unknown-spell" &&
                    Send(With("inspect", "number", 11384)).Reason == "blue-book-unknown-spell" &&
                    Send(With("quest", "quest", Story)).Reason == "blue-book-unrelated-quest",
                    "ambiguous names, excluded actions, swapped identifiers and unrelated quests rejected");
                var ambiguous = View(Send(With("inspect", "number", 26)));
                Verify((int?)ambiguous["spell"]?["sameNameActions"] == 4 &&
                    (bool?)ambiguous["hasVerifiedEnemy"] == false, "same name never licenses a witness");
                Verify(Send(With("loadout-check", "actions", new JsonArray(11383,11384))).Reason == "blue-book-no-learned-evidence" &&
                    Send(With("loadout-check", "actions", new JsonArray(11383,11383))).Reason == "blue-book-duplicate-spell" &&
                    Send(With("loadout-check", "actions", new JsonArray(3130))).Reason == "blue-book-unknown-spell" &&
                    Send(With("loadout-check", "actions", new JsonArray())).Reason == "blue-book-slot-count",
                    "catalogue membership does not confer ownership");
                JsonNode? Actions(int count) => JsonSerializer.SerializeToNode(data.Sorted.Take(count).Select(e => e.Action));
                Verify(Send(With("loadout-check", "actions", Actions(24))).Reason == "blue-book-no-learned-evidence" &&
                    Send(With("loadout-check", "actions", Actions(25))).Reason == "blue-book-slot-count", "24-slot boundary");
                foreach (var operation in new[] { "unlock", "witness", "defeated", "restore", "learn", "equip", "cast", "grant" })
                    Verify(Send(Msg(operation)) is { Accepted: false, Op: "" }, "reject " + operation);
                Verify(new[] { "level", "owner", "character", "quest", "bnpc", "action", "territory", "job", "receipt", "unlockLink", "rewards" }
                    .All(k => !Send(With("status", k, 36)).Accepted), "reject all self-reported flags");
                Verify(Send(With("status", "ctx", new JsonObject())).Ctx == 0 &&
                    !Send(With("inspect", "number", true)).Accepted && !Send(With("inspect", "number", 1.5)).Accepted &&
                    !Send(With("inspect", "number", "26")).Accepted && !Send(With("inspect", "action", long.MaxValue)).Accepted &&
                    !Send(With("status", "type", "other")).Accepted && !Send(With("status", "op", new JsonArray())).Accepted,
                    "invalid values return a denial");
                place = place with { ZonePending = true };
                Verify(Send(Msg("status")).Reason == "blue-book-not-ready", "no stale zone report");
                place = place with { ZonePending = false };
                var projection = ctx.Current();
                projection.Progress["THM"].Level = 50;
                projection.UnlockFlags.Add("msq.70058");
                projection.QualifiedJobs.Add("BLU");
                projection.ClientQuests ??= new();
                projection.ClientQuests.Completed.Add(Story);
                var simulated = Attach(ctx with { Current = () => projection })!;
                JsonObject Simulate() => View((Reply)simulated.Handle(Msg("status")));
                var before = Simulate();
                Verify((bool?)before["levelMet"] == true && (bool?)before["legacyQualified"] == true &&
                    (bool?)before["prerequisitesRecorded"] == false, "missing main quest settlement stays incomplete");
                projection.RewardedQuestIds.Add(Story);
                var after = Simulate();
                Verify((bool?)after["prerequisitesRecorded"] == true && (bool?)after["canPromote"] == false &&
                    (bool?)after["canLearn"] == false, "even a paid prerequisite is not a grant");
                actor = "two";
                Verify(simulated.Handle(Msg("status")) is Reply { Reason: "blue-book-character-changed" } &&
                    (bool?)View(Send(Msg("status")))["legacyQualified"] == false, "switching identity discards stale observations");
                actor = "one";
                router.Observe(new ActivityDefeat(129, 3047, "synthetic", null));
                Verify(JsonNode.DeepEquals(View(Send(Msg("status"))), state),
                    "a death alone cannot teach");
                Verify(runs.Revision == revision && !ctx.Current().QualifiedJobs.Contains("BLU"), "all reads leave career and revision untouched");
                Environment.SetEnvironmentVariable(Switch, null);
                Verify(Send(Msg("status")).Reason == "blue-book-disabled", "live disable");
                Environment.SetEnvironmentVariable(Switch, "1");
                Verify(Attach(ctx with { Project = path })!.Handle(Msg("status")) is Reply { Reason: "blue-book-data-unavailable" } &&
                    tests.Count == 1 && !tests[0].Contains(path), "missing sources fail closed without a path in the reply");
            }
            using var again = new RunService(jobs, file);
            var reload = Attach(Context(again))!;
            Verify(reload.Handle(Msg("status")) is Reply { Accepted: true } &&
                !again.GetCharacter("synthetic", actor).Career.QualifiedJobs.Contains("BLU"), "write-through reload, no phantom progress");
            string root = Path.Combine(project, "data/original-client/e27-sys-blue-mage");
            var spells = JsonNode.Parse(File.ReadAllBytes(Path.Combine(root, "spells.json")))!;
            var pairs = JsonNode.Parse(File.ReadAllBytes(Path.Combine(root, "pairs.json")))!;
            var generated = JsonNode.Parse(File.ReadAllBytes(Path.Combine(project, "data/jobs/generated/blu/actions.json")))!;
            var rules = BlueMageBook.Load(root);
            bool Rejects(Action<JsonNode, JsonNode, JsonNode> edit)
            {
                var x = spells.DeepClone();
                var y = pairs.DeepClone();
                var z = generated.DeepClone();
                edit(x, y, z);
                try
                {
                    Inspect(JsonSerializer.SerializeToElement(x), JsonSerializer.SerializeToElement(y),
                        JsonSerializer.SerializeToElement(z), rules, CheckPromotion(jobs));
                    return false;
                }
                catch (Exception error) when (Invalid(error)) { return true; }
            }
            Verify(Rejects((x, _, _) => x["spells"]![0]!["number"] = 0), "reject renumbering");
            Verify(Rejects((_, y, _) => y["pairs"]!.AsArray().Add(new JsonObject())), "reject unreviewed pair");
            Verify(Rejects((_, _, z) => z["job"]!["soulCrystalItemId"] = 0), "reject changed job crystal");
            Verify(Rejects((_, _, z) => z["actions"]![0]!["owner"]!["classJobId"] = 35), "reject other owner");
            Verify(Rejects((_, _, z) => z["actions"]![0]!["sheet"]!["unlockLink"] = 1), "reject changed action link");
            Verify(Rejects((_, _, z) => z["actions"]![0]!["name"] = "unrelated"), "reject mismatched name");
            Verify(BlueMageBook.Replay(root).Count == 0,
                "existing learning and loadout replay with isolated synthetic evidence");
        }
        catch (Exception e)
        {
            Verify(false, "unexpected " + e.GetType().Name + " at " + e.StackTrace?.Split('\n').FirstOrDefault()?.Split(" in ")[0]);
        }
        finally { Environment.SetEnvironmentVariable(Switch, old); }
    }
}
