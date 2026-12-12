using System.Text.Json;
using static Reimagined.Runs.StationObjectives;
using static Reimagined.Runs.StationObjectives.ActionKind;

int checks = 0, denied = 0, routes = 0;
void Must(bool v) { checks++; if (!v) throw new Exception($"Projection check {checks}"); }
void Deny(Stage s, params Proof[] log) { Must(Project(s, log, true) == default); denied++; }

Stage a = new(71, 9, 65711, 1, 148), b = new(71, 9, 69391, 1, 148),
    c = new(71, 9, 66002, 2, 134), d = c with { Sequence = 4 }, e = new(71, 9, 65843, 1, 141);
Proof[] tools = [new(a, 1, true, Search, 0, 2000141, 2538891),
    new(a, 2, true, Search, 1, 2000147, 2648853), new(a, 3, true, Search, 2, 2000148, 2648854),
    new(a, 4, true, Search, 3, 2000149, 2648855)];
Proof[] eggs = [new(b, 1, true, CollectEgg, 0, 2000010, 1450121, Item: 2003026),
    new(b, 2, true, Defeat, 1, 142, 1133042, 120, Life: 95),
    new(b, 3, true, Defeat, 1, 142, 1133044, 120, Life: 96),
    new(b, 4, true, Defeat, 1, 142, 1133047, 120, Life: 97)];
Proof[] rescue = [new(c, 1, true, Rescue, 3, 1002641, 3929261),
    new(c, 2, true, Rescue, 4, 1002642, 3929262), new(c, 3, true, Rescue, 5, 1002643, 3929263)];
Proof[] recover = [new(d, 1, true, Recover, 15, 2001279, 3929264)];
Proof[] ore = [new(e, 1, true, PlaceOre, 1, 2000268, 3505674, Item: 2000212),
    new(e, 2, true, Defeat, 2, 187, 3785130, 575, Life: 98),
    new(e, 3, true, Defeat, 3, 187, 3785131, 575, Life: 99),
    new(e, 4, true, Defeat, 4, 187, 3785134, 575, Life: 100)];
void Replay(Stage s, Proof[] receipts, Projection expected, int fixedStart = 0)
{
    Must(Project(s, receipts) == default);
    Must(Project(s, null, true) == default);
    Deny(s);
    foreach (var p in receipts)
    {
        Proof[] prior = receipts[..(p.Ordinal - 1)];
        foreach (var wrong in new[] { p with { Context = s with { Owner = 1 } },
            p with { Context = s with { Attempt = 2 } }, p with { Context = s with { Zone = s.Zone + 1 } },
            p with { Context = s with { Quest = 1 } }, p with { Context = s with { Sequence = 5 } },
            p with { Confirmed = false }, p with { Ordinal = 0 }, p with { Kind = (ActionKind)255 },
            p with { Slot = 90 }, p with { Target = 0 }, p with { Instance = 0 }, p with { Name = 901 },
            p with { Item = 3456 }, p with { Life = p.Life == 0 ? 1 : 0 } })
            Deny(s, [..prior, wrong]);
        Deny(s, [..prior, p, p with { Ordinal = p.Ordinal + 1 }]);
    }
    void Permute(int at)
    {
        if (at == receipts.Length)
        {
            var ordered = receipts.Select((x, i) => x with { Ordinal = i + 1 }).ToArray();
            for (int i = 1; i < ordered.Length; i++)
                Must(Project(s, ordered[..i], true) is { Supported: true, ThresholdReached: false });
            Must(Project(s, ordered, true) == expected);
            routes++;
            return;
        }
        for (int j = at; j < receipts.Length; j++)
        {
            (receipts[j], receipts[at]) = (receipts[at], receipts[j]);
            Permute(at + 1);
            (receipts[j], receipts[at]) = (receipts[at], receipts[j]);
        }
    }
    Permute(fixedStart);
}
Replay(a, tools, new(true, true, 1, 2, 1, 15, false));
Replay(b, eggs, new(true, true, 1, 3, 0, 1, false));
Replay(c, rescue, new(true, true, 3, 0, 0, 7, false));
Replay(d, recover, new(true, true, 1, 0, 0, 1, false));
Replay(e, ore, new(true, true, 3, 0, 0, 15, true), 1);
Must(Project(a, [tools[1] with { Ordinal = 1 }, tools[2] with { Ordinal = 2 }], true) ==
    new Projection(true, false, 0, 2, 0, 6, false));
Must(Project(e, [ore[0]], true) is { AL: 0, PlacedOre: true, ThresholdReached: false });
Deny(e, ore[1] with { Ordinal = 1 });
Deny(e, ore[0], ore[1], ore[1] with { Ordinal = 3, Life = 1999 });
Deny(e, ore[0], ore[1] with { Name = 901, Instance = 3952090 });
Deny(b, eggs[0], eggs[1], eggs[2] with { Life = 95 });
Deny(b, eggs[1] with { Ordinal = 1 }, eggs[2] with { Ordinal = 2 },
    eggs[3] with { Ordinal = 3 }, eggs[3] with { Life = 123, Ordinal = 4 });
Must(Project(b, [eggs[0], eggs[1], eggs[2] with { Instance = 1133042 }, eggs[3]], true).ThresholdReached);
Deny(c, new Proof(c, 1, true, Defeat, 8, 52, 3931777, 283, Life: 12));
Deny(c, recover[0] with { Context = c, Slot = 11 });
Deny(d, new Proof(d, 1, true, Recover, 16, 2000449, 4219537));
Stage conflict = new(71, 9, 66039, 1, 140), field = new(71, 9, 65938, 1, 134),
    baron = new(71, 9, 69389, 1, 141);
Deny(conflict, new Proof(conflict, 1, true, Defeat, 1, 187, 3952090, 901, Life: 112));
Deny(field, new Proof(field, 1, true, Search, 0, 2001255, 3927161));
Deny(baron, new Proof(baron, 1, true, Search, 2, 2001740, 4164999));
Console.WriteLine(JsonSerializer.Serialize(new { checks, denied, routes, live = false }));
