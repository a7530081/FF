using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed partial class AppearanceActivity
{
    public static void SelfTest(string project, string dir, Action<bool, string> check)
    {
        const string Store = "OF_STORE", Salon = "OF_STORE_SALON", Sentinel = "NeverEchoThisField";
        var saved = new[] { Switch, Store, Salon }.ToDictionary(key => key, Environment.GetEnvironmentVariable);
        void Verify(bool ok, string label) => check(ok, "appearance " + label);
        try
        {
            foreach (string key in saved.Keys) Environment.SetEnvironmentVariable(key, null);
            string path = Path.Combine(dir, "appearance-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(path);
            var jobs = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
            using var runs = new RunService(jobs, Path.Combine(path, "synthetic.json"), saveMode: SaveMode.Deferred);
            runs.AttachItems(ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json")), StarterData.Load(project));
            runs.AttachQuests(QuestCatalog.Load(Path.Combine(project, "data/original-client/quests/playable.json")));
            var store = StoreCatalog.Load(Path.Combine(project, "data/original-client/store/catalogue.json"));
            int serial = 0;
            string actor = "first", principal = "test", visible = "first";
            Operation Op(string action) => new($"appearance-{++serial}-{action}", principal, actor);
            runs.CreateCharacter(Op("new"), "THM");
            var area = new RoomWarpState(129, Vector3.Zero, false, false, false, false, false, new HashSet<int>());
            var logs = new List<string>();
            var ctx = new ActivityContext(project, runs, Op, () => runs.GetCharacter("test", visible).Career,
                () => area, () => DateTimeOffset.UnixEpoch, logs.Add);
            Verify(Attach(ctx) is null, "off by default");
            Environment.SetEnvironmentVariable(Switch, "1");
            var service = Attach(ctx)!;
            var router = new ActivityRouter();
            router.Register(service);
            var options = new JsonSerializerOptions(JsonSerializerDefaults.Web);
            JsonObject Json(object value) => JsonSerializer.SerializeToNode(value, options)!.AsObject();
            JsonObject Snapshot() => Json(runs.GetCharacter("test", visible).Career);
            static JsonObject Query(string op = "status") => new() { ["type"] = "appearance-op", ["ctx"] = 8L, ["op"] = op };
            static JsonObject Npc(int instance, int handler)
            {
                var m = Query("npc"); m["instance"] = instance; m["handler"] = handler; return m;
            }
            static JsonObject Style(int item)
            {
                var m = Query("hairstyle"); m["item"] = item; return m;
            }
            JsonObject Ask(JsonObject message)
            {
                object? answer = null;
                if (!router.TryHandle("appearance-op", message, result => answer = result) || answer is null)
                    throw new InvalidDataException("no appearance reply");
                return Json(answer);
            }
            static bool Rejected(JsonObject reply, string reason) => reply["accepted"]?.GetValue<bool>() == false &&
                reply["reason"]?.GetValue<string>() == reason && reply["data"] is null && reply["state"] is null &&
                !reply.ToJsonString().Contains(Sentinel, StringComparison.Ordinal);
            if (service.book is not { } book)
            {
                Verify(false, "reference load");
                return;
            }
            Verify(book.Styles.Count == 44 && book.Styles[13703] == 290 && !book.Styles.ContainsKey(12041) &&
                store.Items.Values.Count(p => p.Category == "hairstyle" && !p.OnSale) == 15, "style items and held listings");
            Verify(book.Routes.Count == 114 && book.Routes.Values.Count(r => r.Standing && r.Matched) == 68 &&
                book.Routes.Values.Count(r => r.ChocoboRename) == 3, "six city areas and stable links");
            long revision = runs.Revision;
            var before = Snapshot();
            var missing = Attach(ctx with { Project = path })!;
            Verify(Rejected(Json(missing.Handle(Query())), "appearance-data-unavailable") &&
                logs.Count == 1 && logs[0] == "Appearance references unavailable", "no fallback to guesses on missing references");
            bool conflicting = false;
            try { Book.Load(project, new StoreCatalog([], [], new Dictionary<int, StoreUnlockDef>())); }
            catch (InvalidDataException) { conflicting = true; }
            Verify(conflicting, "conflicting active store catalog refused");
            var initial = Ask(Query());
            var data = initial["data"]!;
            Verify(initial["type"]!.GetValue<string>() == "appearance-result" && initial["accepted"]!.GetValue<bool>() &&
                initial["ctx"]!.GetValue<long>() == 8 && initial["op"]!.GetValue<string>() == "status" &&
                !data["introduction"]!["levelMet"]!.GetValue<bool>() && !data["introduction"]!["prerequisiteMet"]!.GetValue<bool>()
                && data["fee"] is null && !data["canApply"]!.GetValue<bool>() && !data["canRenamePlayer"]!.GetValue<bool>(),
                "router read without store or salon enabled");
            Verify(Ask(Npc(4054927, 721030))["data"]?["chocoboRename"]?.GetValue<bool>() == true &&
                Ask(Npc(4054927, 721030))["data"]?["canRenamePlayer"]?.GetValue<bool>() == false &&
                Rejected(Ask(Npc(4054927, 721044)), "appearance-unknown-route"), "chocobo link grants no player or bell access");
            Verify(Rejected(Ask(Npc(7918226, 721506)), "appearance-quest-gated") &&
                Rejected(Ask(Npc(2453765, 720955)), "appearance-unknown-route"), "quest-gated or wrong territory");
            var unmatched = book.Routes.First(p => p.Key.Territory == 129 && p.Value.Standing && !p.Value.Matched).Key;
            Verify(Rejected(Ask(Npc(unmatched.Instance, unmatched.Handler)), "appearance-placement-unconfirmed"),
                "missing level row refused");
            area = area with { Territory = 130 };
            Verify(Ask(Npc(2453765, 720955))["data"]?["sceneVerified"]?.GetValue<bool>() == false &&
                Rejected(Ask(Npc(4054927, 721030)), "appearance-unknown-route"), "location refreshed without dispatch");
            area = area with { ZonePending = true };
            Verify(Rejected(Ask(Query()), "appearance-location-pending"), "zone transition");
            area = area with { ZonePending = false };
            Verify(Rejected(Ask(Style(12041)), "appearance-unknown-style") && Rejected(Ask(Style(-1)), "appearance-unknown-style"),
                "emotes and unknown items excluded");
            Verify(new[] { "level", "completed", "unlocked", "fee", "ticket", "character", "owner", "territory", "name", "customize" }
                .All(key => { var m = Query(); m[key] = Sentinel; return Rejected(Ask(m), "appearance-invalid-request"); }),
                "no self-reported fields or sensitive reply");
            Verify(new[] { "rename", "customize", "apply", "confirm", Sentinel }.All(op =>
                Rejected(Ask(Query(op)), "appearance-unknown-operation")), "write operations unavailable");
            var malformed = Query(); malformed["ctx"] = Sentinel;
            var huge = Query(); huge["ctx"] = 1L << 52;
            Verify(Rejected(Ask(malformed), "appearance-invalid-request") && Ask(huge)["ctx"]!.GetValue<long>() == 1L << 52,
                "strict context and large correlations");
            Verify(JsonNode.DeepEquals(before, Snapshot()) && runs.Revision == revision, "queries leave career and revision unchanged");
            runs.QuestGrant(Op("first-branch"), [66209]);
            runs.GrantCareerExperience(Op("level15"), "THM", 10500);
            data = Ask(Query())["data"]!;
            Verify(data["introduction"]!["levelMet"]!.GetValue<bool>() && data["introduction"]!["prerequisiteMet"]!.GetValue<bool>() &&
                !data["followUp"]!["prerequisiteMet"]!.GetValue<bool>(), "level 15 and first alternative prerequisite");
            runs.QuestGrant(Op("intro"), [66746]);
            runs.GrantCareerExperience(Op("level50"), "THM", 112000);
            data = Ask(Query())["data"]!;
            Verify(data["followUp"]!["levelMet"]!.GetValue<bool>() && data["followUp"]!["prerequisiteMet"]!.GetValue<bool>() &&
                data["introduction"]!["completed"]!.GetValue<bool>() && !data["introduction"]!["rewarded"]!.GetValue<bool>() &&
                data["tickets"]!.GetValue<int>() == 0 && !data["canApply"]!.GetValue<bool>(), "completion is distinct from reward or fee");
            Environment.SetEnvironmentVariable(Store, "1");
            Environment.SetEnvironmentVariable(Salon, "1");
            var detached = Json(new StoreHost(runs, Op, logs.Add).Handle(new JsonObject
            {
                ["type"] = "store-op", ["op"] = "customize", ["customize"] = JsonSerializer.SerializeToNode(new int[26])
            }));
            Verify(Rejected(detached, "salon-disabled"), "unattached store cannot accept salon requests");
            Environment.SetEnvironmentVariable(Store, null);
            Environment.SetEnvironmentVariable(Salon, null);
            runs.AttachStore(store);
            var style = runs.GrantItem(Op("style"), 13703, 1);
            Verify(style.Result.Accepted && Ask(Style(13703))["data"]?["unlocked"]?.GetValue<bool>() == false,
                "possession alone does not unlock");
            var used = runs.StoreUseItem(Op("use"), -1, -1, 13703);
            Verify(used.Accepted && used.Newly && Ask(Style(13703))["data"]?["unlocked"]?.GetValue<bool>() == true &&
                Ask(Query())["data"]?["unlockedStyles"]?.GetValue<int>() == 1, "authoritative unlock recorded");
            var ticket = runs.GrantItem(Op("ticket"), 7005, 1);
            before = Snapshot();
            data = Ask(Query())["data"]!;
            Verify(ticket.Result.Accepted && data["tickets"]!.GetValue<int>() == 1 && data["fee"] is null &&
                !data["canApply"]!.GetValue<bool>() && JsonNode.DeepEquals(before, Snapshot()), "no fee inference or ticket consumption");

            actor = "second";
            runs.CreateCharacter(Op("new"), "THM");
            Verify(Rejected(Ask(Query()), "appearance-character-changed"), "stale active character");
            visible = actor;
            runs.QuestGrant(Op("other-branch"), [66210]);
            Verify(Ask(Query())["data"]?["introduction"]?["prerequisiteMet"]?.GetValue<bool>() == true &&
                Ask(Style(13703))["data"]?["unlocked"]?.GetValue<bool>() == false, "other prerequisite and no unlock carryover");
            principal = "other";
            Verify(Rejected(Ask(Query()), "appearance-character-changed"), "wrong owner");
            principal = "test";
            Environment.SetEnvironmentVariable(Switch, "0");
            Verify(Rejected(Ask(Query()), "appearance-disabled"), "disable existing route");
            CheckStore(runs, Op, Snapshot, logs, Verify);
            runs.Flush();
            runs.Dispose();

            // Reopen the synthetic fixture through the other persistence mode.
            Environment.SetEnvironmentVariable(Switch, "1");
            using var reloaded = new RunService(jobs, Path.Combine(path, "synthetic.json"), saveMode: SaveMode.WriteThrough);
            reloaded.AttachStore(store);
            actor = visible = "first";
            var again = Attach(ctx with { Runs = reloaded, Current = () => reloaded.GetCharacter("test", visible).Career })!;
            revision = reloaded.Revision;
            Verify(Json(again.Handle(Style(13703)))["data"]?["unlocked"]?.GetValue<bool>() == true &&
                Json(again.Handle(Query()))["data"]?["tickets"]?.GetValue<int>() == 1 &&
                reloaded.StoreView(Op("first-read")).CustomizeOverride is null, "first synthetic character isolated after reload");
            actor = visible = "second";
            Verify(Json(again.Handle(Style(13703)))["data"]?["unlocked"]?.GetValue<bool>() == false &&
                reloaded.StoreView(Op("second-read")).CustomizeOverride is { Length: 26 } bytes && bytes[25] == 255 &&
                revision == reloaded.Revision, "second synthetic override persists with no writes during reads");
            var stale = Attach(ctx with { Runs = reloaded, Current = () => new Career { OwnerId = "other", CharacterId = actor } })!;
            principal = "other";
            Verify(Rejected(Json(stale.Handle(Query())), "appearance-state-unavailable"),
                "store rejects same claimed identifiers without ownership");
        }
        finally
        {
            foreach (var (key, value) in saved) Environment.SetEnvironmentVariable(key, value);
        }
    }

    private static void CheckStore(RunService runs, Func<string, Operation> op, Func<JsonObject> snapshot, List<string> logs,
        Action<bool, string> verify)
    {
        const string Store = "OF_STORE", Salon = "OF_STORE_SALON", Sentinel = "NeverEchoThisField";
        var host = new StoreHost(runs, op, logs.Add);
        static JsonObject Request(int count = 26) => new()
        {
            ["type"] = "store-op", ["ctx"] = 18, ["op"] = "customize",
            ["customize"] = new JsonArray(Enumerable.Range(0, count).Select(n => (JsonNode?)JsonValue.Create(n)).ToArray())
        };
        static JsonObject Answer(StoreHost h, JsonObject m) => JsonSerializer.SerializeToNode(h.Handle(m))!.AsObject();
        static bool No(JsonObject r, string reason) => r["accepted"]?.GetValue<bool>() == false &&
            r["reason"]?.GetValue<string>() == reason && r["state"] is null && r["changed"]?.AsArray().Count == 0 &&
            !r.ToJsonString().Contains(Sentinel, StringComparison.Ordinal);
        long revision = runs.Revision;
        var before = snapshot();
        verify(No(Answer(host, Request()), "salon-disabled"), "store defaults to no customization");
        Environment.SetEnvironmentVariable(Salon, "1");
        verify(No(Answer(host, Request()), "salon-disabled"), "missing store switch");
        Environment.SetEnvironmentVariable(Store, "1");
        foreach (var value in new[] { null, "0", "true", "01" })
        {
            Environment.SetEnvironmentVariable(Salon, value);
            verify(No(Answer(host, Request()), "salon-disabled"), "salon rejects non-explicit value " + (value ?? "unset"));
        }
        Environment.SetEnvironmentVariable(Salon, "1");
        verify(new[] { 0, 25, 27 }.All(n => No(Answer(host, Request(n)), "bad-customize")), "array length");
        var malformed = Request(); malformed["ctx"] = Sentinel;
        var negative = Request(); negative["ctx"] = -1;
        var objectValue = Request(); objectValue["customize"] = new JsonObject { ["secret"] = Sentinel };
        verify(No(Answer(host, malformed), "bad-context") && No(Answer(host, negative), "bad-customize") &&
            No(Answer(host, objectValue), "bad-customize"), "invalid context and non-array remain private");
        verify(new JsonNode?[] { -1, 256, Sentinel, false, 2.5, new JsonObject(), null }.All(value =>
        {
            var m = Request(); m["customize"]![1] = value;
            return No(Answer(host, m), "bad-customize");
        }), "strict byte values");
        var mixed = Request(); mixed["type"] = "store-sync";
        var claim = Request(); claim["op"] = "claim";
        verify(No(Answer(host, mixed), "bad-customize") && No(Answer(host, claim), "bad-customize"),
            "malformed salon request cannot invoke inventory sync or mail claim");
        var unknown = Request(); unknown.Remove("customize"); unknown["op"] = Sentinel;
        verify(No(Answer(host, unknown), "unknown-op") && new[] { "fee", "owner", "character", "name", "confirmed" }.All(key =>
        {
            var m = Request(); m[key] = Sentinel;
            return No(Answer(host, m), "bad-customize");
        }), "no forged authorization or echo");
        var forged = new StoreHost(runs, action => op(action) with { OwnerId = "other" }, logs.Add);
        verify(No(Answer(forged, Request()), "character-owner-mismatch") && JsonNode.DeepEquals(before, snapshot()) &&
            revision == runs.Revision,
            "legacy store ownership and unchanged character on refusal");
        var valid = Request(); valid["customize"]![25] = 255;
        verify(Answer(host, valid)["accepted"]?.GetValue<bool>() == true &&
            runs.StoreView(op("view")).CustomizeOverride is { Length: 26 } accepted && accepted[25] == 255,
            "explicit synthetic legacy format still accepted");
        before = snapshot();
        Environment.SetEnvironmentVariable(Salon, null);
        verify(No(Answer(host, Request()), "salon-disabled") && JsonNode.DeepEquals(before, snapshot()) &&
            !logs.Any(line => line.Contains(Sentinel, StringComparison.Ordinal)), "disable retains prior choice with no input logged");
    }
}
