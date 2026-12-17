using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed partial class FishingActivity
{
    public static void SelfTest(string project, string dir, Action<bool, string> check)
    {
        var saved = new[] { Switch, "OF_DOH", "OF_DOH_FIELD", WeatherActivity.Switch, "OF_WEATHER" }
            .ToDictionary(k => k, Environment.GetEnvironmentVariable);
        void Verify(bool ok, string label) => check(ok, "fishing " + label);
        try
        {
            Environment.SetEnvironmentVariable(Switch, null);
            Environment.SetEnvironmentVariable("OF_DOH", "1");
            Environment.SetEnvironmentVariable("OF_WEATHER", "1");
            Environment.SetEnvironmentVariable(WeatherActivity.Switch, "1");
            var path = Path.Combine(dir, "fishing-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(path);
            var items = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
            var starters = StarterData.Load(project);
            var jobs = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
            jobs.AttachArtisans(project, items);
            var fsh = jobs.Artisans!.Find("FSH")!;
            var quests = jobs.Artisans.WithIntroductions(QuestCatalog.Load(Path.Combine(project, "data/original-client/quests/playable.json")));
            RunService Open(SaveMode mode = SaveMode.WriteThrough)
            {
                var runs = new RunService(jobs, Path.Combine(path, "synthetic.json"), saveMode: mode);
                runs.AttachItems(items, starters);
                runs.AttachQuests(quests);
                return runs;
            }
            var serial = 0;
            string actor = "first", principal = "test";
            Operation Op(string action) => new($"fish-{serial++}-{action}", principal, actor);
            var now = DateTimeOffset.UnixEpoch;
            var state = new RoomWarpState(129, Vector3.Zero, false, false, false, false, false, new HashSet<int>());
            ActivityContext Context(RunService s) => new(project, s, Op,
                () => s.GetCharacter("test", actor).Career, () => state, () => now, _ => { });
            var options = new JsonSerializerOptions(JsonSerializerDefaults.Web);
            static JsonObject Message(string op) => new() { ["type"] = "fishing-op", ["op"] = op, ["ctx"] = 8L };
            static JsonObject Prepare(string op = "prepare") =>
                new() { ["type"] = "fishing-op", ["op"] = op, ["spot"] = 35, ["fish"] = 4870, ["bait"] = 2585, ["quest"] = 66644 };
            using (var s = Open())
            {
                s.CreateCharacter(Op("new"), "THM");
                var ctx = Context(s);
                Verify(Attach(ctx) is null, "disabled");
                Environment.SetEnvironmentVariable(Switch, "1");
                var host = Attach(ctx)!;
                var router = new ActivityRouter();
                router.Register(host);
                var data = host.book ?? throw new InvalidDataException("unavailable fishing references");
                Verify(data.Sites.Count == 329 && data.Sites.Values.Select(x => x.Territory).Distinct().Count() == 65 &&
                    data.Fish.Count == 1455 && data.Baits.Count == 232 && data.Actions.Count == 41, "catalogues");
                Verify(data.Guides.Count == 11 && data.Guides[66644].ListedSpots.Length == 9 &&
                    data.Guides[66644].JournalSpots.SequenceEqual([35, 36]) && data.Guides[66644].Count == 5,
                    "journal sites separate from candidate list");
                Verify(data.Guides[66649].Mooch.SequenceEqual([4927]) && data.Guides[66654].Mooch.SequenceEqual([4874, 4888]),
                    "single and double mooch are only hints");
                Reply Send(JsonObject request)
                {
                    Reply? reply = null;
                    if (!router.TryHandle("fishing-op", request, value => reply = (Reply)value) || reply is null)
                        throw new InvalidDataException("missing fishing reply");
                    return reply;
                }
                JsonObject View(JsonObject request)
                {
                    var answer = Send(request);
                    if (!answer.Accepted || answer.Data is null) throw new InvalidDataException("rejected " + answer.Reason);
                    return JsonSerializer.SerializeToNode(answer.Data, options)!.AsObject();
                }
                JsonObject Quest(int id) => View(new JsonObject { ["type"] = "fishing-op", ["op"] = "quest", ["quest"] = id });
                string? Window(int id) => (string?)Quest(id)["hintWindow"];
                Verify(Send(Message("sync")) is { Ctx: 8, Type: "fishing-result", Accepted: true } &&
                    Send(Prepare()).Reason == "fishing-fisher-required", "public reference and job check");
                Verify(s.GetCharacter("test", actor).Career.ClientInventory is null, "no bag created by queries");
                foreach (var key in new[] { "caught", "time", "territory", "item", "count", "weather", "owner", "unlock", "level", "baitCompatible" })
                {
                    var forged = Prepare();
                    forged[key] = 1;
                    Verify(Send(forged).Reason == "fishing-invalid-request", "reject forged " + key);
                }
                foreach (var raw in new[] { "null", "false", "[]", "{}", "-1", "2.5", "1e+100", "2147483648", "\"35\"" })
                {
                    var malformed = Prepare();
                    malformed["spot"] = JsonNode.Parse(raw);
                    Verify(Send(malformed).Reason == "fishing-unknown-spot", "reject invalid spot " + raw);
                }
                Verify(host.Handle(null!) is Reply { Reason: "fishing-invalid-request" }, "null request");
                Verify(Send(new JsonObject()).Reason == "fishing-invalid-request", "missing route");
                var invalidType = Message("quest");
                invalidType["type"] = new JsonArray();
                Verify(!Send(invalidType).Accepted, "invalid route token");
                var badCtx = Message("sync");
                badCtx["ctx"] = -1;
                Verify(!Send(badCtx).Accepted && !Send(Message("settle")).Accepted, "reject invalid context and settlement");
                var unavailable = Attach(ctx with { Project = path });
                Verify(unavailable?.Handle(Message("sync")) is Reply { Reason: "fishing-data-unavailable" }, "missing static source");
                var invalid = Path.Combine(path, "data/original-client/e27-sys-fishing");
                Directory.CreateDirectory(invalid);
                File.WriteAllText(Path.Combine(invalid, "spots.json"), "{}");
                Verify(Attach(ctx with { Project = path })?.Handle(Message("sync"))
                    is Reply { Reason: "fishing-data-unavailable" }, "altered reference disabled");
                principal = "other";
                Verify(Send(Message("sync")).Reason == "fishing-character-changed", "wrong owner");
                principal = "test";
                // Only the battle-class prerequisite is supplied. The fisher route pays for the tool and bait.
                s.GrantUnlockFlag(Op("armoury"), "armoury");
                Verify(s.QuestComplete(Op("guild"), fsh.GuildQuest, fsh.Issuer, -1).Accepted &&
                    s.QuestAccept(Op("start"), fsh.IntroQuest, fsh.Issuer).Accepted &&
                    s.QuestComplete(Op("intro"), fsh.IntroQuest, fsh.Receiver, -1).Accepted, "fisher enrollment");
                var slots = s.GetInventorySnapshot(Op("inventory")).Slots;
                var tool = slots.Single(t => t.ItemId == fsh.ToolItem);
                var old = slots.Single(t => t.Container == InvContainers.Equipped && t.Slot == 0);
                var swap = new InventoryRequest("exchange", tool.Container, tool.Slot, 1, tool.ItemId, old.Container, 0, 1, old.ItemId);
                Verify(s.ArtisanToolChange(Op("equip"), swap, true).Result.Accepted && s.ReadFisher(Op("view")).Blocked == null,
                    "actual main hand exchange");
                var boot = View(Message("sync"));
                Verify(boot["levelCandidates"]!.AsArray().Any(a => (int)a!["action"]! == 289) &&
                    boot["levelCandidates"]!.AsArray().All(a => (int)a!["level"]! == 1) &&
                    !(bool)boot["canCast"]! && !(bool)boot["catchLogVerified"]!, "level one display only");
                Verify((int)boot["nextJournalHint"]!["quest"]! == 66644 &&
                    (bool)boot["nextJournalHint"]!["registered"]! == (quests.Find(66644) != null),
                    "next step is a hint rather than an offer");
                var first = Quest(66644);
                Verify((bool)first["previousPaid"]! && (int)first["baitInBags"]! == 99 &&
                    (int)first["missing"]! == 5 && first["activeSequence"] == null, "actual rewarded bait and no synthetic acceptance");
                for (var id = 66644; id <= 66654; ++id)
                {
                    var q = Quest(id);
                    Verify((int)q["quest"]! == id && !(bool)q["canCast"]! && !(bool)q["canTurnIn"]!,
                        "journal inspection " + id);
                }
                var roundtrip = JsonNode.Parse(Prepare().ToJsonString())!.AsObject();
                Verify(Send(roundtrip).Accepted, "JSON numeric round trip");
                var before = s.ReadInventorySlots("test", actor);
                Verify(!(bool)View(Prepare())["canCast"]! && Send(Prepare("cast")).Reason == "fishing-cast-unverified" &&
                    Send(Message("hook")).Reason == "fishing-no-confirmed-bite", "preflight never catches");
                Verify(Send(Prepare("cast")).Reason == "fishing-cast-unverified" &&
                    before.Slots.SequenceEqual(s.ReadInventorySlots("test", actor).Slots), "replay cannot spend bait or grant fish");
                var noBait = Prepare();
                noBait["bait"] = 2587;
                Verify(Send(noBait).Reason == "fishing-no-bait", "known but absent bait");
                noBait["bait"] = 4870;
                Verify(Send(noBait).Reason == "fishing-unknown-bait", "fish cannot be substituted for proven bait");
                var wrong = Prepare();
                wrong["fish"] = 4917;
                Verify(Send(wrong).Reason == "fishing-unlisted-fish", "wrong candidate");
                wrong["fish"] = 4874;
                Verify(Send(wrong).Reason == "fishing-journal-mismatch", "different fish in the same spot");
                foreach (var blocked in new[] { state with { ZonePending = true }, state with { DeathReturning = true },
                    state with { InCombat = true }, state with { InDuty = true }, state with { Mounted = true },
                    state with { Feet = new Vector3(float.NaN, 0, 0) } })
                {
                    state = blocked;
                    Verify(!Send(Prepare()).Accepted, "invalid state");
                }
                state = new(140, Vector3.Zero, false, false, false, false, false, new HashSet<int>());
                Environment.SetEnvironmentVariable("OF_DOH_FIELD", null);
                Verify(!s.CanVisitArtisanField(ctx.Current(), state.Territory), "field entry requires separate opt in");
                Environment.SetEnvironmentVariable("OF_DOH_FIELD", "1");
                Verify(s.CanVisitArtisanField(ctx.Current(), state.Territory), "qualified fisher can request passive field");
                Verify(View(Message("sync"))["localSites"]!.AsArray().Count == 8 &&
                    Send(Prepare()).Reason == "fishing-wrong-territory", "fresh location only");
                var outOfGuide = Prepare();
                outOfGuide["spot"] = 69;
                Verify(Send(outOfGuide).Reason == "fishing-journal-mismatch", "no journal rule outside hinted sites");
                outOfGuide.Remove("quest");
                Verify(View(outOfGuide)["guide"] is null, "generic listed candidate without catch rule");
                var local = new JsonObject { ["type"] = "fishing-op", ["op"] = "spot", ["spot"] = 69 };
                Verify(View(local)["candidates"]!.AsArray().Any(f => (int)f!["item"]! == 4870), "territory match without catch claim");
                state = state with { Territory = 137 };
                foreach (var (seconds, expected) in new[] { (6*175 - 1, "matches"), (6*175, "outside-hours"),
                    (18*175 - 1, "outside-hours"), (18*175, "matches"), (24*175, "matches") })
                {
                    now = DateTimeOffset.FromUnixTimeSeconds(seconds);
                    Verify(Window(66650) == expected, "night hint boundary " + seconds);
                }
                state = state with { Territory = 132 };
                var observed = new HashSet<string?>();
                for (var period = 1; period <= 128 && observed.Count < 2; period++)
                {
                    now = DateTimeOffset.FromUnixTimeSeconds(period * 1400L);
                    observed.Add(Window(66652));
                }
                Verify(observed.SetEquals(["matches", "rain-required"]), "weather from current server period");
                state = state with { ZonePending = true };
                Verify(Window(66652) == "unavailable", "in transit cannot verify sky");
                state = state with { ZonePending = false };
                Environment.SetEnvironmentVariable(WeatherActivity.Switch, null);
                Verify(Window(66652) == "unavailable", "weather unknown is distinct from dry");
                Environment.SetEnvironmentVariable("OF_DOH", null);
                Verify((string?)View(Message("sync"))["blocked"] == "fishing-classes-disabled", "job flag off");
                Environment.SetEnvironmentVariable("OF_DOH", "1");
                Verify(s.GrantItem(Op("test-bags"), 4870, 5).Result.Accepted, "synthetic inventory fixture");
                var ready = Quest(66644);
                Verify((int)ready["missing"]! == 0 && !(bool)ready["canTurnIn"]! &&
                    !(bool)View(Message("sync"))["catchLogVerified"]!, "bag contents do not prove a catch");
                var bait = s.GetInventorySnapshot(Op("now")).Slots.Single(x => x.ItemId == 2585);
                Verify(s.InventoryOperate(Op("drop-test-bait"), new InventoryRequest("discard",
                    bait.Container, bait.Slot, bait.Quantity, bait.ItemId)).Result.Accepted, "remove test bait");
                state = state with { Territory = 129 };
                Verify(Send(Prepare()).Reason == "fishing-no-bait", "held bait is rechecked for each request");
                Verify(s.GrantItem(Op("restore-test-bait"), 2585, 99).Result.Accepted, "restore synthetic bait");
                actor = "second";
                s.CreateCharacter(Op("new"), "THM");
                Verify((int)Quest(66644)["inBags"]! == 0 && (int)Quest(66644)["baitInBags"]! == 0 &&
                    (int)View(Message("sync"))["level"]! == 0, "character switch isolates bags and levels");
                actor = "first";
                Environment.SetEnvironmentVariable(Switch, null);
                Verify(Send(Message("sync")).Reason == "fishing-disabled", "disable live query");
            }
            Environment.SetEnvironmentVariable(Switch, "1");
            using var restarted = Open(SaveMode.Deferred);
            var again = Attach(Context(restarted))!;
            var current = restarted.ReadFisher(Op("reload"));
            Verify(current.Blocked is null && current.Bags.GetValueOrDefault(2585) == 99 &&
                current.Bags.GetValueOrDefault(4870) == 5 && again.Handle(Message("sync")) is Reply { Accepted: true },
                "deferred reload derives reference state from saved role and bags");
            current.Paid.Clear();
            current.Registered.Add(int.MaxValue);
            var clean = restarted.ReadFisher(Op("after-detached-edit"));
            Verify(clean.Paid.Count > 0 && !clean.Registered.Contains(int.MaxValue),
                "deferred fishing view is detached from the journal");
        }
        catch (Exception error)
        {
            Verify(false, "unexpected " + error.GetType().Name + " " + error.Message);
        }
        finally
        {
            foreach (var (key, value) in saved) Environment.SetEnvironmentVariable(key, value);
        }
    }
}
