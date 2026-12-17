// Included only in the local headless estate runner. No real character or account is read.
#if ESTATE_FAULT_TESTS
using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;

namespace Reimagined.Runs;

public sealed partial class RunService
{
    internal static void EstatePersonalChecks(string project, string scratch, Action<bool, string> check)
    {
        var expected = Path.Combine(project, "work", "e27", "suite", "estate-transaction");
        if (!string.Equals(Path.GetFullPath(scratch), Path.GetFullPath(expected), StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("Unexpected synthetic root");
        var skills = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        var items = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
        var starters = StarterData.Load(project);
        var data = EstateCatalog.Load(Path.Combine(project, EstateHost.CatalogPath));
        const int mist = 4387737, shirogane = 6791259, empyreum = 8713015;
        const string main = "fixture-main", alt = "fixture-alt", other = "fixture-other";
        bool gc = CompanyActivityRules.Enabled;
        foreach (var mode in new[] { SaveMode.WriteThrough, SaveMode.Deferred })
        {
            var path = Path.Combine(scratch, "eligibility-" + Guid.NewGuid().ToString("N"), "synthetic.json");
            using var service = new RunService(skills, path, saveMode:mode);
            service.AttachItems(items, starters);
            string owner = "fixture-owner", selected = main;
            int serial = 0;
            Operation Actor(string kind) => new($"preview-{kind}-{++serial}", owner, selected);
            service.CreateCharacter(Actor("first"), "THM");
            service.CreateCharacter(Actor("second") with { CharacterId = alt }, "THM");
            service.CreateCharacter(Actor("third") with { OwnerId = "fixture-not-owner", CharacterId = other }, "THM");

            // A scene hint is deliberately ahead of the true log. Inspect must not use it.
            var location = new RoomWarpState(339, Vector3.Zero, false, false, false, false, false, new HashSet<int> {68005, 67783});
            var host = new EstateHost(service, data, Actor, () => location,
                (_,_,_) => throw new InvalidOperationException("inspect requested a transaction"),
                _ => throw new InvalidOperationException("inspect requested a rank override"));
            void State(Action<Career> alter, string id = main)
            {
                service.store.UpdateUntracked(id, save => { alter(save.Careers[id]); return true; });
                service.Flush();
            }
            string Snapshot() => service.store.Read(save => JsonSerializer.Serialize(save, Json.Options));
            void Expect(bool ok, string note) => check(ok, $"estate personal {mode} {note}");
            JsonObject Query(int board) => new() { ["type"]="estate-op", ["op"]="inspect", ["placard"]=board, ["ctx"]=19 };
            EstateReply Probe(JsonObject input)
            {
                var before = Snapshot();
                var reply = host.Handle(input);
                if (before != Snapshot() || reply.Changed.Count != 0)
                    throw new InvalidOperationException("Inspect mutated synthetic state");
                return reply;
            }
            EstateInspection Inspect(int board = mist)
            {
                location = location with { Territory = data.Plot(board)!.District };
                var reply = Probe(Query(board));
                return reply is { Accepted:true, Op:"inspect", Ctx:19, Plot:{} info } ? info :
                    throw new InvalidOperationException($"Inspection refused: {reply.Reason}");
            }
            var first = Inspect();
            Expect(first is { LevelReady:false, RankVerified:false, RankReady:false, QuestSatisfied:true,
                    Personal: { Status:"blocked", LocalOwnerHasPlot:false, Scope:"local-world-personal-purchase" } } &&
                first.Personal.Blockers.SequenceEqual(["level"]) && first.Personal.Unverified.Contains("grand-company-rank"),
                "unverified rank differs from failed level");
            string[] saleUnknown = ["ward","placard-distance","personal-sale-availability","sale-method",
                "current-price","sufficient-funds","lottery-or-direct-entitlement"];
            Expect(saleUnknown.All(first.Personal.Unverified.Contains), "no quote, availability, entitlement or funds inferred");
            Expect(Inspect(shirogane) is { QuestSatisfied:false } missing &&
                missing.Personal.Unverified.Contains("district-quest"), "absent log is not a completed quest");

            State(c => {
                c.Progress["THM"].Level=49;
                c.Progress["CNJ"]=new JobProgress {Level=50};
                c.Progress["UNKNOWN"]=new JobProgress {Level=100};
                c.UnlockedJobs.Add("UNKNOWN");
            });
            Expect(!Inspect().LevelReady, "unknown job and locked track do not qualify");
            State(c => c.UnlockedJobs.Add("CNJ"));
            Expect(Inspect().LevelReady, "an unlocked non-selected job at level fifty qualifies");
            State(c => { c.Progress["CNJ"].Level=101; c.UnlockedJobs.Add("CUL"); c.Progress["CUL"]=new JobProgress { Level=49 }; });
            Expect(!Inspect().LevelReady, "out-of-range levels do not qualify");
            State(c => c.Progress["CUL"].Level=50);
            Expect(Inspect().LevelReady, "saved crafter counts with optional service off");
            State(c => { c.Progress["CUL"].Level=1; c.Progress["THM"].Level=50; });
            Expect(Inspect().LevelReady, "selected job at fifty");

            void Company(int number, int rank, int[] pair) => State(c => {
                c.ClientCompany = new ClientCompanyAccount(number, rank, 0, 0);
                c.ClientQuests = new ClientQuestLog { Completed = new SortedSet<int>(pair) };
                c.RewardedQuestIds = new SortedSet<int>(pair);
            });
            foreach (var (company,pair) in new (int,int[])[] {(1,[66217,66220]), (2,[66216,66219]), (3,[66218,66221])})
            {
                Company(company, 8, pair);
                var low = Inspect();
                Expect(low.RankVerified == gc && !low.RankReady &&
                    low.Personal.Blockers.Contains("grand-company-rank") == gc &&
                    low.Personal.Unverified.Contains("grand-company-rank") == !gc, $"company {company} rank eight");
                Company(company, 9, pair);
                var rank = Inspect();
                Expect(rank.RankReady == gc && rank.RankVerified == gc && rank.Personal is
                    { Status:"unverified", Blockers.Length:0 } && saleUnknown.All(rank.Personal.Unverified.Contains) &&
                    rank.Personal.Unverified.Contains("grand-company-rank") == !gc,
                    $"company {company} rank nine never implies a sale");
            }
            Company(1, 9, [66216,66219]);
            Expect(!Inspect().RankVerified, "rank from a different company is not evidence");
            Company(1, 9, [66217,66220]);
            State(c => c.RewardedQuestIds.Clear());
            Expect(!Inspect().RankVerified, "unpaid recruitment flags do not authorize rank");
            Company(1, 9, [66217,66220]);
            Expect(Inspect(shirogane) is { QuestSatisfied:false } s && s.Personal.Blockers.Contains("district-quest") &&
                Inspect(empyreum) is { QuestSatisfied:false } e && e.Personal.Blockers.Contains("district-quest"),
                "none of the district quests is granted by a scene hint");
            State(c => c.ClientQuests!.Completed.Add(68005));
            Expect(Inspect(shirogane).QuestSatisfied && !Inspect(empyreum).QuestSatisfied,
                "the Shirogane condition cannot release Empyreum");
            State(c => { c.ClientQuests!.Completed.Remove(68005); c.ClientQuests.Completed.Add(67783); });
            Expect(!Inspect(shirogane).QuestSatisfied && Inspect(empyreum).QuestSatisfied,
                "the Empyreum condition cannot release Shirogane");

            var personal = new ClientEstateState(1, mist, 1, 0, []);
            State(c => c.ClientEstate=personal, other);
            Expect(!Inspect().Personal.LocalOwnerHasPlot, "different owner is unrelated to own limit");
            State(c => c.ClientEstate=personal with { Ward=2 }, alt);
            var limited = Probe(Query(mist));
            var output = JsonSerializer.Serialize(limited, Json.Options);
            Expect(limited is { Accepted:true, Estate:null, Storage:null, Plot.Personal.LocalOwnerHasPlot:true } &&
                limited.Plot.Personal.Blockers.Contains("already-owned") &&
                !output.Contains(alt) && !output.Contains(other) && !output.Contains(owner),
                "another character blocks a new purchase without disclosing their identity or estate");
            selected = alt;
            Expect(Probe(Query(mist)) is { Estate.Ward:2, Plot.Personal.LocalOwnerHasPlot:true },
                "owner character gets own plot back");
            selected = other;
            Expect(Probe(Query(mist)) is { Accepted:false, Reason:"character-owner-mismatch", Plot:null, Estate:null, Gil:null },
                "cannot inspect under another owner");
            selected = main;
            State(c => c.ClientEstate=personal with { Ward=3 });
            Expect(Probe(Query(mist)).Reason == "estate-ownership-conflict", "duplicate local ownership rejects preview");
            State(c => c.ClientEstate=null);
            State(c => c.ClientEstate=null, alt);
            Expect(!Inspect().Personal.LocalOwnerHasPlot, "ownership is re-evaluated every time");

            foreach (string name in new[] {"owner","characterId","ownerId","price","currentPrice","rank","approved",
                "approval","ward","world","company","lottery","eligible","revision","CompletedQuests"})
            {
                var forged = Query(mist);
                forged[name] = 1;
                Expect(Probe(forged) is { Accepted:false, Reason:"estate-unexpected-field", Plot:null, Estate:null, Gil:null },
                    "refuses additional " + name);
            }
            Expect(Probe(Query(1)).Reason == "estate-unknown-plot" &&
                Probe(Query(empyreum)).Reason == "estate-wrong-territory", "strict district directory");
            var closed = new EstateHost(service, data, Actor, () => location);
            var clear = Snapshot();
            var rejected = closed.Handle(new JsonObject { ["op"]="buy", ["placard"]=mist, ["revision"]=0 });
            Expect(rejected.Reason == "estate-approval-required" && Snapshot() == clear,
                "a successful lookup never authorizes or reserves a purchase");
        }
    }
}
#endif
