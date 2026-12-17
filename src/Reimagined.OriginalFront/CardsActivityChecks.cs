using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed partial class CardsActivity
{
    public static void SelfTest(string project, string dir, Action<bool, string> check)
    {
        string? saucer = Environment.GetEnvironmentVariable(GoldSaucerHost.Switch);
        string? enabled = Environment.GetEnvironmentVariable(Switch);
        try
        {
            Environment.SetEnvironmentVariable(GoldSaucerHost.Switch, "1");
            Environment.SetEnvironmentVariable(Switch, "1");
            ExerciseCards(project, dir, (ok, what) => check(ok, "cards " + what));
        }
        catch (Exception e) { check(false, "cards self-test " + (e is RuleException r ? r.Code : e.GetType().Name + " " + e.Message)); }
        finally
        {
            Environment.SetEnvironmentVariable(Switch, enabled);
            Environment.SetEnvironmentVariable(GoldSaucerHost.Switch, saucer);
        }
    }

    private static void ExerciseCards(string root, string folder, Action<bool, string> check)
    {
        var catalog = new CardsActivityRules(root);
        int[] starter = [1, 3, 6, 7, 10];
        check(catalog.Count == 449 && catalog.Face(1) == new CardsFace(1, 4, 3, 4, 2) &&
              catalog.Face(13) == new CardsFace(13, 3, 2, 1, 7), "catalog and opposing sides");
        var owned = starter.ToHashSet();
        string[] Errors(int[] cards, int[] stars) =>
            CardsActivityRules.DeckErrors(cards, owned, starter.Zip(stars).ToDictionary(z => z.First, z => z.Second));
        check(Errors(starter, [5,4,3,2,1]).Length == 0 && Errors(starter, [5,5,3,2,1]).Contains("rarity") &&
            Errors(starter, [4,4,4,3,2]).Contains("rarity") && Errors(starter, [0,3,2,1,1]).Contains("rarity-open") &&
            Errors([1,1,2], [1,1,1,1,1]).Contains("uncollected") && Errors([1,1,2], [1,1,1,1,1]).Contains("duplicate"),
            "synthetic rank, ownership and duplicate limits");
        // Two fixed transcripts, always slot zero and first empty square. The ninth
        // move leaves the opponent's 2 or the player's 10 as the tenth scoring card.
        foreach (int first in new[] { 0, 1 })
        {
            var game = new CardsPractice(Guid.NewGuid().ToString("N"), first, starter,
                first == 0 ? [0,2,4,6,8] : [1,3,5,7]);
            var b = catalog.Replay(game);
            check(b is { PlayerScore: 5, OpponentScore: 5, Finish: "draw" } &&
                (first == 0 ? b.Opponent is [2] && b.Hand.Length == 0 : b.Hand is [10] && b.Opponent.Length == 0) &&
                string.Concat(b.Cells.Select(x => x!.Owner)) == (first == 0 ? "100011100" : "011100011"),
                "nine-ply reference transcript first=" + first);
        }
        var win = catalog.Replay(new(Guid.NewGuid().ToString("N"), 0, starter, [0,2,4,8,7]));
        var loss = catalog.Replay(new(Guid.NewGuid().ToString("N"), 0, starter, [0,2,8,7,4]));
        check(win is { PlayerScore: 6, OpponentScore: 4, Finish: "win" } &&
            loss is { PlayerScore: 4, OpponentScore: 6, Finish: "loss" }, "server-scored win and loss transcripts");

        var ownDir = Directory.CreateDirectory(Path.Combine(folder, "cards-" + Guid.NewGuid().ToString("N"))).FullName;
        var path = Path.Combine(ownDir, "synthetic.json");
        var jobs = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
        var items = ItemCatalog.Load(Path.Combine(root, "data/original-client/items/items.json"));
        var starters = StarterData.Load(root);
        const string owner = "cards-test";
        var entrants = new Dictionary<string, object>();
        void Add(string character, bool paid = true, bool lastHeld = true, CardsActivityState? saved = null)
        {
            var bag = new ClientInventory();
            for (int i = 0; i < 5; i++)
                bag.Set(i == 4 && !lastHeld ? InvContainers.Equipped : 0, i, new() { ItemId = 9771 + starter[i] });
            if (character == "b")
            {
                int[] other = [9773, 9773, 9842, 39367, 41400];
                for (int i = 0; i < other.Length; ++i) bag.Set(1, i, new() { ItemId = other[i] });
            }
            int[] done = [65970,65973];
            entrants.Add(character, new
            {
                characterId = character, ownerId = owner, selectedJobId = "THM",
                progress = new { THM = new JobProgress() }, unlockedJobs = new[] { "THM" },
                clientQuests = new { completed = done }, rewardedQuestIds = paid ? done : [65970],
                clientInventory = bag, clientCards = saved
            });
        }
        Add("a"); Add("b"); Add("grant-only", false); Add("missing-item", lastHeld: false);
        Add("broken", saved: new(1, [], new("bad-id", 0, starter, [])));
        string payload = JsonSerializer.Serialize(new { schemaVersion = 1, careers = entrants });
        string sha256 = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(payload)));
        using (var f = new FileStream(path, FileMode.CreateNew)) JsonSerializer.Serialize(f, new { version = 1, payload, sha256 });
        string actor = "a", principal = owner;
        int seq = 0;
        Operation Op(string action) => new($"cards-{++seq}-{action}", principal, actor);
        var desk = new RoomWarpState(144, catalog.Desk, false, false, false, false, false, new HashSet<int>());
        var here = desk;
        RunService Open(SaveMode mode)
        {
            var service = new RunService(jobs, path, saveMode: mode);
            service.AttachItems(items, starters);
            return service;
        }
        ActivityContext Context(RunService service) => new(root, service, Op, () => service.GetCharacter(owner, actor).Career,
            () => here, () => DateTimeOffset.UnixEpoch, _ => { });
        var router = new ActivityRouter();
        JsonObject Make(string command, Reply? last = null)
        {
            var m = new JsonObject { ["type"] = "cards-op", ["ctx"] = 81L, ["op"] = command };
            if (last != null)
            {
                m["key"] = last.key;
                m["revision"] = last.data!.Revision;
            }
            if (command == "practice")
            {
                m["handler"] = 2293771;
                m["target"] = 5581206;
            }
            if (command is "play" or "retire") m["id"] = last!.data!.Practice!.Id;
            if (command == "play")
            {
                m["slot"] = 0;
                m["cell"] = Array.FindIndex(last!.data!.Practice!.Cells, x => x == null);
            }
            return m;
        }
        Reply Send(JsonObject m)
        {
            Reply? reply = null;
            router.TryHandle("cards-op", m, value => reply = (Reply)value);
            return reply ?? throw new InvalidOperationException("missing cards-op");
        }
        Reply Sync() => Send(Make("sync"));
        string active;
        JsonObject afterRestart;
        using (var service = Open(SaveMode.Deferred))
        {
            var ctx = Context(service);
            Environment.SetEnvironmentVariable(Switch, null);
            check(Attach(ctx) == null, "off by default");
            Environment.SetEnvironmentVariable(Switch, "1");
            Environment.SetEnvironmentVariable(GoldSaucerHost.Switch, null);
            check(Attach(ctx) == null, "parent switch also required");
            Environment.SetEnvironmentVariable(GoldSaucerHost.Switch, "1");
            check(Attach(ctx with { Project = ownDir })!.Handle(Make("sync")) is Reply { reason: "cards-data-unavailable" },
                "missing sources fail closed");
            router.Register(Attach(ctx));
            var first = Sync();
            check(first is { type: "cards-result", accepted: true, ctx: 81, data: { Revision: 0, CatalogCount: 449, IntroPaid: true } } &&
                first.data.HeldStarterCards.SequenceEqual(starter) && first.data.DeckErrors.Contains("collection-open") &&
                service.GetCharacter(owner, actor).Career.ClientCards == null, "read-only evidence and no automatic registration");
            var inspect = Make("inspect");
            inspect["card"] = 1;
            check(Send(JsonNode.Parse(inspect.ToJsonString())!.AsObject()).data?.Face == catalog.Face(1), "inspect through JSON");
            check(Send(Make("register")).reason == "cards-collection-open" && Send(Make("start")).reason == "cards-collection-open",
                "formal play and consumption blocked without collection");
            check(new[] { "score", "winner", "award", "mgp", "owner", "characterId", "territory", "stars", "first", "collection" }
                .All(k => { var bad = Make("practice", first); bad[k] = 1; return Send(bad).reason == "bad-message"; }) &&
                new[] { "true", "null", "{}", "[]", "1.5", "1e90", "\"1\"" }
                .All(v => { inspect["card"] = JsonNode.Parse(v); return Send(inspect).reason == "bad-message"; }),
                "unknown fields, forged authority and malformed scalars");
            principal = "other";
            check(Sync().reason == "cards-character-changed", "principal mismatch");
            principal = owner;
            actor = "grant-only";
            check(Send(Make("practice", Sync())).reason == "cards-intro-unverified", "completed without paid reward");
            actor = "missing-item";
            check(Send(Make("practice", Sync())).reason == "cards-starter-items", "bag evidence required");
            actor = "broken";
            check(Sync().reason == "cards-invalid-match", "invalid persisted state refused");
            actor = "b";
            var preview = Sync().data!;
            check(preview.PreviewCount == 446 && preview.HeldItemPreviews.Length == 6 &&
                preview.HeldItemPreviews.Contains(new CardsItemPreview(9773, 2)) &&
                preview.HeldItemPreviews.All(row => row.Item is not (9842 or 39367 or 41400)),
                "distinct bag items only, 446 exact TC previews, three unresolved excluded");
            check(Send(Make("practice", first)).reason == "cards-stale-key", "same revision, different character");
            actor = "a";
            here = desk with { ZonePending = true };
            check(Send(Make("practice", first)).reason == "cards-unavailable", "transition");
            here = desk with { Feet = new Vector3(float.NaN) };
            check(Send(Make("practice", first)).reason == "cards-instructor-range", "nonfinite position");
            here = desk;
            var save = Make("save", first);
            save["order"] = new JsonArray(1,1,2);
            check(Send(save).reason == "cards-confirm-draft", "unplayable draft requires explicit confirmation");
            save["confirm"] = true;
            var second = Send(save);
            check(second.data?.Draft is [1,1,2] && second.data.DeckErrors.Contains("duplicate") &&
                Send(save).reason == "cards-stale-revision", "draft is distinct from a legal practice deck, retry refused");
            var badOrder = Make("practice", second);
            badOrder["order"] = new JsonArray(1,3,6,7,7);
            check(Send(badOrder).reason == "cards-starter-order", "duplicate starter refused");
            var start = Make("practice", second);
            start["target"] = 5581330;
            check(Send(start).reason == "cards-instructor", "quest marker is not a challenge target");
            var match = Send(Make("practice", second));
            active = match.data!.Practice!.Id;
            check(match.accepted && Send(Make("practice", match)).reason == "cards-practice-active", "server-dealt practice");
            var move = Make("play", match);
            var advanced = Send(move);
            check(advanced.data?.Practice?.Hand.Length == 4 && Send(move).reason == "cards-stale-revision", "first move once");
            afterRestart = Make("play", advanced);
            var occupied = Make("play", advanced);
            occupied["cell"] = 0;
            var staleSlot = Make("play", advanced);
            staleSlot["slot"] = 4;
            check(Send(staleSlot).reason == "cards-invalid-move", "hand shrinks after a play");
            check(Send(occupied).reason == "cards-invalid-move" && Sync().data!.Revision == advanced.data!.Revision,
                "occupied cell refused atomically");
        }
        using (var service = Open(SaveMode.WriteThrough))
        {
            router = new ActivityRouter();
            router.Register(Attach(Context(service)));
            var last = Sync();
            check(last.data?.Practice?.Id == active && last.data.Draft is [1,1,2] &&
                Send(afterRestart).reason == "cards-stale-key", "reload exact hand and draft, old key expired");
            here = desk with { Territory = 145 };
            check(Send(Make("play", last)).reason == "cards-instructor-range", "range rechecked each move");
            here = desk;
            for (int i = 0; i < 4 && last.data!.Practice!.Finish == null; ++i) last = Send(Make("play", last));
            var end = last.data!.Practice!;
            check(end.Finish == "draw" && end.Cells.All(p => p != null) && end.PlayerScore + end.OpponentScore == 10 &&
                Send(Make("retire", last)).reason == "cards-no-such-practice", "complete match and closed final state");
            var next = Send(Make("practice", last));
            var old = Make("retire", next);
            old["id"] = active;
            check(Send(old).reason == "cards-no-such-practice" && Send(Make("retire", next)).data is { Practice: null },
                "fresh match and old id refused");
            here = desk with { Territory = 401, Feet = catalog.OrderedDesk };
            var second = Sync();
            check(second.data?.Table is { Handler: 2293801, Target: 5814139, Rule: 8 } &&
                Send(Make("practice", second)).reason == "cards-instructor", "one fixed handler per physical table");
            var ordered = Make("practice", second);
            ordered["handler"] = 2293801;
            ordered["target"] = 5814139;
            ordered["order"] = new JsonArray(10,7,6,3,1);
            var trial = Send(ordered);
            var orderedGame = trial.data!.Practice!;
            check(orderedGame.Rule == 8 && orderedGame.Hand[0] == 10 &&
                orderedGame.Opponent.Length == 5 - orderedGame.First && orderedGame.Opponent.All(x => x == null),
                "rule 8, own order and masked opposing hand");
            var skip = Make("play", trial);
            skip["slot"] = 1;
            check(Send(skip).reason == "cards-ordered", "no jumping the ordered hand");
            here = desk;
            check(Send(Make("play", trial)).reason == "cards-instructor-range", "no switching tables mid-match");
            here = desk with { Territory = 401, Feet = catalog.OrderedDesk };
            for (int i = 0; i < 5 && trial.data!.Practice!.Finish == null; ++i) trial = Send(Make("play", trial));
            var result = trial.data!.Practice!;
            check(result.Finish == "loss" && result.PlayerScore == (result.First == 0 ? 4 : 2) &&
                result.Cells.All(x => x != null) && result.Opponent.All(x => x == null),
                "ordered NPC obeys slot zero to move nine");
            var career = service.GetCharacter(owner, actor).Career;
            check(career.ClientSaucer == null && career.Gil == 0 && career.ClientInventory!.All().Sum(p => p.Stack.Quantity) == 5 &&
                service.GetCharacter(owner, "b").Career.ClientCards == null, "no currency, inventory or cross-character effects");
        }
    }
}
