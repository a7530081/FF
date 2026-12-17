using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed partial class CollectionActivity
{
    public static void SelfTest(string project, string dir, Action<bool, string> check)
    {
        string[] switches = [Collections, Emotes, "OF_STORE", WeatherActivity.Switch];
        var previous = switches.ToDictionary(key => key, Environment.GetEnvironmentVariable);
        var scratch = Path.Combine(dir, "collection-" + Guid.NewGuid().ToString("N"));
        try
        {
            if (Path.Exists(scratch)) throw new IOException("Collection tests need a new directory");
            Directory.CreateDirectory(scratch);
            Exercise(project, scratch, check);
        }
        catch (Exception ex)
        {
            check(false, "Collection replay aborted: " + ex.GetType().Name + " " + ex.Message);
        }
        finally
        {
            foreach (var (key, value) in previous) Environment.SetEnvironmentVariable(key, value);
        }
    }

    private static void Exercise(string project, string scratch, Action<bool, string> check)
    {
        var path = Path.Combine(scratch, "synthetic.json");
        var jobs = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        var items = ItemCatalog.Load(Path.Combine(project, Root, "items/items.json"));
        var starters = StarterData.Load(project);
        var store = StoreCatalog.Load(Path.Combine(project, Root, "store/catalogue.json"));
        const string owner = "collection-check";
        const string first = "collection-a", second = "collection-b";
        var character = first;
        int counter = 0;
        Operation Op(string label) => new($"collections-{label}-{++counter}", owner, character);
        RunService Open()
        {
            var service = new RunService(jobs, path);
            service.AttachItems(items, starters);
            service.AttachStore(store);
            return service;
        }
        var location = new RoomWarpState(129, new(-209.079f, 24.498f, 194.536f), false, false, false, false, false, new HashSet<int>());
        var place = location;
        var now = DateTimeOffset.FromUnixTimeSeconds(3150); // ET 18:00
        var runs = Open();
        ActivityContext Context() => new(project, runs, Op, () => runs.GetCharacter(owner, character).Career,
            () => location, () => now, _ => { });
        void Set(string key, bool on) => Environment.SetEnvironmentVariable(key, on ? "1" : null);
        var router = new ActivityRouter();
        var service = default(CollectionActivity);
        void Register()
        {
            router = new ActivityRouter();
            service = Attach(Context());
            router.Register(service);
        }
        Response Request(object body)
        {
            var message = JsonSerializer.SerializeToNode(body)!.AsObject();
            message["ctx"] = 73;
            message["type"] = "collection-op";
            Response? response = null;
            if (!router.TryHandle("collection-op", message, result => response = (Response)result) ||
                response is not { Type: "collection-result", Ctx: 73 })
                throw new InvalidDataException("Collection command did not return its context");
            return response;
        }
        JsonObject Sync()
        {
            var reply = Request(new { op = "sync" });
            if (!reply.Accepted || reply.Data == null) throw new InvalidDataException("Sync failed: " + reply.Reason);
            return JsonSerializer.SerializeToNode(reply.Data)!.AsObject();
        }
        string Ticket() => Sync()["ticket"]!.GetValue<string>();
        Response Pose(int row, string ticket, string op = "perform") => Request(new { op, row, ticket });
        Response Song() => Request(new { op = "song-check", row = 502 });
        Response Sight(int emote = 22) => Request(new { op = "sight-check", row = 2162689, emote });
        static bool Has(JsonObject message, string field, int id) => message[field]!.AsArray().Any(n => n!.GetValue<int>() == id);
        int Count(int id) => runs.ReadInventorySlots(owner, character).Slots
            .Where(s => s.Container is >= 0 and <= 3 && s.ItemId == id).Sum(s => s.Quantity);

        try
        {
            Set(Emotes, false); Set(Collections, false); Set("OF_STORE", true); Set(WeatherActivity.Switch, false);
            check(Attach(Context()) is null, "Collections default off");
            foreach (var who in new[] { second, first })
            {
                character = who;
                runs.CreateCharacter(Op("create"), "THM");
                runs.GetInventorySnapshot(Op("seed"));
            }

            Set(Emotes, true);
            Register();
            check(Attach(Context() with { Project = scratch }) == null, "Collections fail closed without local tables");
            check(Song().Reason == "collections-disabled" && Has(Sync(), "emoteRows", 22), "Emotes are independent of songs");
            Set(Emotes, false); Set(Collections, true);
            Register();
            check(Pose(22, "unused").Reason == "emotes-disabled" && !Has(Sync(), "emoteRows", 22), "Sights do not enable poses");
            Set(Emotes, true);
            Register();
            check(service is not null && service.gestures.Count == 278 && service.sights.Count == 340 &&
                service.songs.Count == 772, "Collection sources match the three reviewed tables");
            check(Has(Sync(), "sightRows", 2162689) && !Has(Sync(), "songRows", 502), "Local sights without unearned songs");
            check(Pose(50, "stale").Reason == "emote-resync", "Unknown pose token");
            var token = Ticket();
            check(Pose(109, token).Reason == "emote-locked" && !Has(Sync(), "emoteRows", 109),
                "Emote 109 requires the actual store unlock link");
            check(Pose(90, token).Reason == "emote-timeline-unverified", "Unresolved pose timeline stays unavailable");
            check(Pose(50, token).Accepted && Sync()["activePose"]!.GetValue<int>() == 50, "Begin verified cancellable gesture");
            check(Pose(50, token).Reason == "emote-resync", "Duplicate pose does not restart it");
            check(Pose(52, Ticket(), "cancel").Reason == "pose-not-active", "Cannot cancel another pose");
            token = Ticket();
            check(Pose(50, token, "cancel").Accepted && Sync()["activePose"] == null &&
                Pose(50, token, "cancel").Reason == "emote-resync", "Cancel once and invalidate old requests");
            check(Pose(22, Ticket()).Accepted && Pose(22, Ticket(), "cancel").Reason == "pose-not-active", "One-shot not cancellable");
            check(Song().Reason == "song-locked" && Request(new { op = "song-check", row = 9999999 }).Reason == "song-unknown",
                "Song lookup distinguishes a lock from an unknown row");

            check(runs.GrantItem(Op("fixture"), 36374, 2).Result.Accepted && runs.GrantItem(Op("fixture"), 12040, 1).Result.Accepted,
                "Synthetic roll and emote item were placed in inventory");
            check(Song().Reason == "song-locked" && Pose(109, Ticket()).Reason == "emote-locked",
                "Holding an item is not learning it");
            check(runs.StoreUseItem(Op("use"), -1, 0, 36374).Newly && runs.StoreUseItem(Op("use"), -1, 0, 12040).Newly,
                "Normal item-use path learns song and gesture");
            check(Song().Accepted && Has(Sync(), "songRows", 502) && Pose(109, Ticket()).Accepted && Has(Sync(), "emoteRows", 109),
                "Live ledger reflected without reattaching");
            check(runs.StoreUseItem(Op("duplicate"), -1, 0, 36374).Reason == "already-unlocked" &&
                Count(36374) == 1 && Count(12040) == 0, "Unlock consumes exactly one, duplicate does not consume");
            Set("OF_STORE", false);
            check(Song().Reason == "song-catalog-disabled" && !Has(Sync(), "songRows", 502), "Store switch is respected");
            Set("OF_STORE", true);

            check(Pose(50, Ticket()).Accepted, "Prepare cross-character replay");
            token = Ticket();
            character = second;
            check(Song().Reason == "song-locked" && Pose(50, token, "cancel").Reason == "emote-resync" &&
                !Has(Sync(), "emoteRows", 109) && Sync()["activePose"] == null, "Pose and collections isolated by character");
            character = first;
            runs.Dispose();
            runs = Open();
            Register();
            check(Pose(50, token, "cancel").Reason == "emote-resync" && Song().Accepted &&
                Has(Sync(), "emoteRows", 109) && Count(36374) == 1 && Sync()["activePose"] == null,
                "Relog preserves collection and inventory but not transient poses");

            // Only the reward ledger is under test here. The dialogue fixture is not the 66538 battle.
            var settle = new QuestDef(66538, "Synthetic reward fixture", 1, "", 0, [], "all", 1, 2,
                [new(0, "accept", [1], []), new(1, "talk", [2], []), new(255, "report", [2], [])],
                new QuestRewardDef(0, 0, [], [])) { IsTrial = true };
            var trial = new QuestCatalog([settle], new Dictionary<int, HashSet<int>>());
            runs.AttachQuests(trial);
            check(runs.QuestAccept(Op("accept"), 66538, 1).Accepted &&
                runs.QuestTalk(Op("talk"), 66538, 2).Accepted && !Has(Sync(), "emoteRows", 59),
                "Pending trial report never unlocks salute");
            check(runs.QuestComplete(Op("report"), 66538, 2, -1).Accepted && Has(Sync(), "emoteRows", 59) &&
                Pose(59, Ticket()).Accepted, "Trial payout and completion together qualify salute");
            runs.AttachQuests(new QuestCatalog([], new Dictionary<int, HashSet<int>>()));
            check(!Has(Sync(), "emoteRows", 59), "Salute unavailable without its trial");
            runs.AttachQuests(trial);
            character = second;
            runs.QuestGrant(Op("synthetic-completion"), [66538]);
            check(!Has(Sync(), "emoteRows", 59), "A completion-only test grant cannot qualify salute");
            character = first;
            var shared = settle with { Id = 66846, IsTrial = false };
            runs.AttachQuests(new QuestCatalog([shared], new Dictionary<int, HashSet<int>>()));
            check(runs.QuestAccept(Op("accept"), 66846, 1).Accepted && runs.QuestTalk(Op("talk"), 66846, 2).Accepted &&
                runs.QuestComplete(Op("report"), 66846, 2, -1).Accepted && Has(Sync(), "emoteRows", 85) &&
                !Has(Sync(), "emoteRows", 86) && !Has(Sync(), "emoteRows", 87), "Shared link 24 only qualifies rewarded emote 85");
            runs.Dispose();
            runs = Open();
            runs.AttachQuests(trial);
            Register();
            check(Has(Sync(), "emoteRows", 59) && !Has(Sync(), "emoteRows", 85) &&
                !runs.ReadCollection(Op("sync")).UnlockLinks.Contains(23), "Relog projects currently registered quest rewards without writing store links");

            token = Ticket();
            location = place with { ZonePending = true };
            check(Pose(50, token).Reason == "collection-transition", "Pending transition refuses pose");
            location = place;
            check(Pose(50, token).Reason == "emote-resync", "Response from the previous zone is stale");
            foreach (var blocked in new[] { place with { InCombat = true }, place with { InDuty = true }, place with { Mounted = true } })
            {
                location = blocked;
                check(Pose(50, token).Reason == "collection-busy", "Blocked character cannot select pose");
            }
            location = place with { Territory = 128 };
            check(Sight().Reason == "sight-territory", "Sight requires server territory");
            location = place with { Feet = Vector3.Zero };
            check(Sight().Reason == "sight-position", "Sight requires actual position");
            location = place with { Feet = new(float.NaN, 0, 0) };
            check(Sight().Reason == "sight-position", "Non-finite positions refused");
            location = place;
            check(Sight(12).Reason == "sight-emote", "Wrong emote for sightseeing");
            foreach (var (unix, reason) in new[] { (3149, "sight-time"), (3150, "sight-weather-unverified"),
                (4200, "sight-weather-unverified"), (5074, "sight-weather-unverified"), (5075, "sight-time") })
            {
                now = DateTimeOffset.FromUnixTimeSeconds(unix);
                check(Sight().Reason == reason, "Snapshot ET overnight window and missing weather evidence " + unix);
            }
            now = DateTimeOffset.FromUnixTimeSeconds(3150);
            var observed = JsonSerializer.SerializeToNode(Sight().Data)!.AsObject();
            check(observed["et"]!.GetValue<int>() == 1800 && observed["observedWeather"] is null &&
                !observed["logged"]!.GetValue<bool>(), "Disabled weather cannot confirm a sight");
            Set(WeatherActivity.Switch, true);
            var report = Sight();
            observed = JsonSerializer.SerializeToNode(report.Data)!.AsObject();
            check(!report.Accepted && observed["et"]!.GetValue<int>() == 1800 && !observed["logged"]!.GetValue<bool>(),
                "Even known current weather is not evidence of a sight requirement");
            Set(WeatherActivity.Switch, false);
            check(Request(new { op = "sight-check", row = 2162689, emote = 22, weather = true }).Reason == "bad-message" &&
                Request(new { op = "perform", row = 109, ticket = Ticket(), ownerId = owner }).Reason == "bad-message" &&
                Request(new { op = "unlock", row = 109 }).Reason == "bad-message", "Client cannot provide conditions or grant achievements");
            check(Request(new { op = new[] { 1 } }).Reason == "unknown-operation" &&
                Request(new { op = "perform", row = 2.5 }).Reason == "bad-row" &&
                Request(new { op = "perform", row = long.MaxValue }).Reason == "bad-row" &&
                Request(new { op = "cancel", row = 50, ticket = true }).Reason == "emote-resync", "Malformed requests are explicit refusals");
            var alternate = Attach(Context() with { Op = _ => new Operation("mismatch", owner, second) })!;
            var wrong = alternate.Handle(new JsonObject { ["type"] = "collection-op", ["ctx"] = 1L, ["op"] = "sync" });
            check(wrong is Response { Accepted: false, Reason: "collection-character-changed" }, "Reject stale character binding");
            Set(Emotes, false); Set(Collections, false);
            check(Request(new { op = "sync" }).Reason == "collections-disabled", "Disabled runtime cannot return a stale pose");
        }
        finally { runs.Dispose(); }
    }
}
