using System.Numerics;
using System.Text.Json;
using Reimagined.Runs;
using static Reimagined.Runs.QuestBattle59Adjudicator;

internal static class Checks
{
    private static int count;
    private static void Check(bool ok, string test)
    {
        if (!ok) throw new InvalidOperationException(test);
        count++;
    }

    // Independent fixture. Read only the already supplied static placement file.
    private static Roster FromProject(string project)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project,
            "data/original-client/quest-battles/59.json")));
        var qb = doc.RootElement;
        Check(qb.GetProperty("questBattleId").GetInt32() == 59 &&
            qb.GetProperty("quest").GetProperty("id").GetInt32() == 66347, "binding");
        Check(qb.GetProperty("entry").GetProperty("questSequence").GetInt32() == 1 &&
            qb.GetProperty("entry").GetProperty("actor").GetProperty("id").GetInt32() == 1006265, "entry");
        var actors = qb.GetProperty("enemies").GetProperty("layout");
        Check(actors.GetArrayLength() == 4, "spawn count");
        Site Read(string key, ulong synthetic, int wave)
        {
            var node = actors.EnumerateArray().Single(e => e.GetProperty("param").GetString() == key);
            Check(node.GetProperty("territoryTypeId").GetInt32() == 307 &&
                node.GetProperty("wave").GetInt32() == wave && node.GetProperty("levelType").GetInt32() == 9, key);
            var p = node.GetProperty("position");
            return new Site(new Actor(synthetic, 1), node.GetProperty("levelRow").GetInt32(),
                node.GetProperty("bnpcBaseId").GetInt32(),
                node.GetProperty("nameCandidate").GetProperty("bnpcNameId").GetInt32(),
                new(p[0].GetSingle(), p[1].GetSingle(), p[2].GetSingle()));
        }
        var r = new Roster(new Actor(100, 1), Read("INIT_POP_1_KAI_01", 101, 1),
            Read("INIT_POP_1_ROC_01", 102, 1), Read("INIT_POP_1_ROC_02", 103, 1),
            Read("INIT_POP_2_BOM_01", 104, 2));
        Check(r.Valid(), "reviewed layout");
        Check(Math.Abs(Vector3.Distance(r.Bomb.Origin, r.Small.Origin) - 1.67671f) < .0001f &&
            Math.Abs(Vector3.Distance(r.Bomb.Origin, r.Large.Origin) - 7.52798f) < .0001f, "distances");
        return r;
    }

    private sealed class Fixture(Roster roster)
    {
        internal Frame? Current;
        internal bool ReadError;
        internal Frame Start(long tick = 100, Roster? replace = null)
        {
            var r = replace ?? roster;
            var ticket = new Ticket("synthetic-owner", "synthetic-actor", tick, r);
            return Current = new Frame(ticket, ticket.Owner, ticket.Character, 66347, 1, 59,
                135, 1006265, 4259892, 307, r, Phase.Active, true, tick, 1, 50, 40, 30, default);
        }
        internal Frame? Read() => ReadError ? throw new InvalidDataException("simulated read failure") : Current;
    }

    static void Main(string[] args)
    {
        var r = FromProject(args.Single());
        var sim = new Fixture(r);
        var judge = new QuestBattle59Adjudicator(sim.Read);
        void Is(Result result, Outcome outcome, string reason)
            => Check(result == new Result(outcome, reason), $"{reason} expected {outcome}, observed {result}");
        void Begin() => Is(judge.Begin(), Outcome.Running, "started");
        Result Send(Frame? f) { sim.Current = f; return judge.Observe(); }
        void Shut() => Is(judge.Observe(), Outcome.Rejected, "not-running");
        Frame Break(Frame f) => f with { LargeHp = 0, LargeBreaker = r.Player };

        Shut();
        Is(judge.Begin(), Outcome.Rejected, "invalid-start");
        var template = sim.Start();
        foreach (var bad in new Func<Frame, Frame>[] {
            a => a with { Quest = 0 }, a => a with { Sequence = 2 }, a => a with { Battle = 30 },
            a => a with { Arena = 135 }, a => a with { From = 307 }, a => a with { EntryNpc = 1006266 },
            a => a with { EntryPlacement = 4295469 }, a => a with { Phase = Phase.Left },
            a => a with { Phase = Phase.None }, a => a with { Sealed = false }, a => a with { Session = null! },
            a => a with { Roster = null! }, a => a with { Character = "another" }, a => a with { Owner = "another" },
            a => a with { Roster = r with { Player = new(100, 2) } },
            a => a with { Roster = r with { Large = r.Large with { Actor = new(102, 2) } } },
            a => a with { Roster = r with { Small = r.Small with { Actor = new(103, 2) } } },
            a => a with { Roster = r with { Bomb = r.Bomb with { Actor = new(104, 2) } } },
            a => a with { Roster = r with { Rival = r.Rival with { Actor = new(101, 2) } } },
            a => a with { PlayerHp = -1 }, a => a with { RivalHp = -1 }, a => a with { LargeHp = -1 },
            a => a with { SmallHp = -1 } })
        {
            sim.Current = bad(template);
            Is(judge.Begin(), Outcome.Rejected, "invalid-start");
            var a = sim.Start();
            Begin();
            Is(Send(bad(Break(a with { Tick = 101 }))), Outcome.Rejected, "invalid-session");
            Shut();
        }
        foreach (var wrong in new[] {
            r with { Player = default }, r with { Rival = r.Rival with { Actor = new(100, 2) } },
            r with { Large = r.Small, Small = r.Large }, r with { Bomb = r.Bomb with { Actor = default } },
            r with { Small = r.Small with { Placement = 4295470 } },
            r with { Large = r.Large with { BaseId = 1771 } },
            r with { Rival = r.Rival with { NameId = 2074 } },
            r with { Bomb = r.Bomb with { Origin = r.Small.Origin } },
            r with { Large = r.Large with { Origin = r.Large.Origin + new Vector3(0, .002f, 0) } },
            r with { Small = r.Small with { Origin = new(float.NaN, 0, 0) } } })
        {
            sim.Start(replace: wrong);
            Is(judge.Begin(), Outcome.Rejected, "invalid-start");
        }
        foreach (var bad in new[] {
            template with { Tick = 101 }, template with { PlayerHp = 0 }, template with { RivalHp = 0 },
            template with { LargeHp = 0 }, template with { SmallHp = 0 }, template with { RivalHit = true },
            template with { Bomb = new(BombPhase.Armed, 200) }, template with { LargeBreaker = r.Player },
            sim.Start(-1), sim.Start(long.MaxValue) })
        {
            sim.Current = bad;
            Is(judge.Begin(), Outcome.Rejected, "invalid-start");
        }

        var entry = sim.Start(0);
        Begin();
        Is(judge.Begin(), Outcome.Rejected, "already-running");
        Is(judge.Observe(), Outcome.Running, "duplicate");
        var second = new QuestBattle59Adjudicator(sim.Read);
        Is(second.Begin(), Outcome.Rejected, "spent-ticket");
        Is(judge.Close(), Outcome.Rejected, "closed");
        Is(judge.Begin(), Outcome.Rejected, "spent-ticket");
        Is(Send(Break(entry with { Tick = 1 })), Outcome.Rejected, "not-running");

        // Revocation also invalidates a queued but not yet adjudicated winning tick.
        var revoked = sim.Start();
        revoked.Session.Revoke();
        Is(judge.Begin(), Outcome.Rejected, "spent-ticket");
        revoked = sim.Start();
        Begin();
        revoked.Session.Revoke();
        Is(Send(Break(revoked with { Tick = 101 })), Outcome.Rejected, "revoked");
        Shut();

        // A single authority cannot seed two independent scorekeepers.
        sim.Start();
        var readers = Enumerable.Range(0, 12).Select(_ => new QuestBattle59Adjudicator(sim.Read)).ToArray();
        var concurrent = new Result[readers.Length];
        Parallel.For(0, readers.Length, i => concurrent[i] = readers[i].Begin());
        Check(concurrent.Count(x => x == new Result(Outcome.Running, "started")) == 1 &&
            concurrent.Count(x => x == new Result(Outcome.Rejected, "spent-ticket")) == 11, "single claim");
        foreach (var contender in readers) contender.Close();

        // Exhaust all combinations of the five terminal signs, with and without
        // nonlethal rival contact. No event ordering is assumed.
        for (int mask = 0; mask < 64; mask++)
        {
            if ((mask & 48) == 48) continue; // contact and KO on one actor count as KO
            var initial = sim.Start();
            Begin();
            var frame = initial with { Tick = 101 };
            if ((mask & 4) != 0)
            {
                Is(Send(frame with { Bomb = new(BombPhase.Armed, 102) }), Outcome.Running, "observed");
                frame = initial with { Tick = 102, Bomb = new(BombPhase.Detonated, 102) };
            }
            if ((mask & 1) != 0) frame = Break(frame);
            if ((mask & 2) != 0) frame = frame with { SmallHp = 0 };
            if ((mask & 8) != 0) frame = frame with { PlayerHp = 0 };
            if ((mask & 16) != 0) frame = frame with { RivalHp = 0 };
            if ((mask & 32) != 0) frame = frame with { RivalHit = true };
            var answer = Send(frame);
            switch (mask)
            {
                case 0: Is(answer, Outcome.Running, "observed"); judge.Close(); break;
                case 1: Is(answer, Outcome.Won, "large-first"); break;
                case 2: Is(answer, Outcome.Lost, "small-first"); break;
                case 4: Is(answer, Outcome.Lost, "exploded"); break;
                case 8: Is(answer, Outcome.Lost, "player-down"); break;
                case 16: Is(answer, Outcome.Lost, "rival-down"); break;
                case 32: Is(answer, Outcome.Contested, "rival-hit"); break;
                default: Is(answer, Outcome.Contested, "simultaneous"); break;
            }
            Shut();
            Is(Send(Break(frame with { Tick = frame.Tick + 1 })), Outcome.Rejected, "not-running");
        }

        // Every rejection closes the active attempt. A new ticket can run normally.
        var t = sim.Start();
        Begin();
        Is(Send(null), Outcome.Rejected, "invalid-session");
        Shut();
        sim.Start();
        Begin();
        var other = sim.Start();
        Is(Send(Break(other with { Tick = 101 })), Outcome.Rejected, "invalid-session");
        Shut();
        sim.Start();
        Begin();
        sim.ReadError = true;
        try { judge.Observe(); throw new InvalidOperationException("source failure swallowed"); }
        catch (InvalidDataException) { count++; }
        sim.ReadError = false;
        Shut();
        foreach (var now in new long[] { 99, 100, 102, long.MaxValue })
        {
            t = sim.Start();
            Begin();
            Is(Send(Break(t with { Tick = now })), Outcome.Contested, "tick-gap-or-conflict");
            Shut();
        }

        foreach (var edit in new Func<Frame, Frame>[] {
            a => a with { LargeHp = 0 }, a => a with { LargeHp = 0, LargeBreaker = r.Rival.Actor },
            a => a with { LargeHp = 0, LargeBreaker = new Actor(r.Player.Entity, 7) },
            a => a with { LargeBreaker = r.Player } })
        {
            t = sim.Start();
            Begin();
            Is(Send(edit(t with { Tick = 101 })), Outcome.Contested, "large-breaker-unconfirmed");
            Shut();
        }
        t = sim.Start();
        Begin();
        Is(Send(t with { Tick = 101, LargeHp = 41 }), Outcome.Contested, "unexpected-health-reset");
        t = sim.Start();
        Begin();
        Is(Send(t with { Tick = 101, RivalHp = 49 }), Outcome.Contested, "rival-hit");
        Is(Send(Break(t with { Tick = 102 })), Outcome.Rejected, "not-running");

        foreach (var invalid in new Countdown[] {
            new(BombPhase.Absent, 150), new(BombPhase.Armed, 101), new(BombPhase.Armed),
            new(BombPhase.Detonated, 101), new(BombPhase.Defused, 102), new((BombPhase)99) })
        {
            t = sim.Start();
            Begin();
            Is(Send(Break(t with { Tick = 101, Bomb = invalid })), Outcome.Contested, "countdown-unconfirmed");
        }
        foreach (var invalid in new Countdown[] {
            default, new(BombPhase.Armed, 103), new(BombPhase.Defused, 102),
            new(BombPhase.Detonated, 102), new(BombPhase.Armed), new(BombPhase.Detonated, 103) })
        {
            t = sim.Start();
            Begin();
            Is(Send(t with { Tick = 101, Bomb = new(BombPhase.Armed, 103) }), Outcome.Running, "observed");
            if (invalid == new Countdown(BombPhase.Armed, 103))
                Is(Send(t with { Tick = 102, Bomb = invalid }), Outcome.Running, "observed");
            Is(Send(Break(t with { Tick = invalid == new Countdown(BombPhase.Armed, 103) ? 103 : 102, Bomb = invalid })),
                Outcome.Contested, "countdown-unconfirmed");
        }
        t = sim.Start();
        Begin();
        Is(Send(t with { Tick = 101, Bomb = new(BombPhase.Armed, 102) }), Outcome.Running, "observed");
        Is(Send(Break(t with { Tick = 102, Bomb = new(BombPhase.Defused, 102) })), Outcome.Contested, "countdown-unconfirmed");

        // A timely defuse cannot silently be reversed. The prior attempt's
        // bomb and snapshots must not leak into another one.
        t = sim.Start();
        Begin();
        Is(Send(t with { Tick = 101, Bomb = new(BombPhase.Armed, 103) }), Outcome.Running, "observed");
        Is(Send(t with { Tick = 102, Bomb = new(BombPhase.Defused, 103) }), Outcome.Running, "observed");
        Is(Send(t with { Tick = 103, Bomb = new(BombPhase.Detonated, 103) }), Outcome.Contested, "countdown-unconfirmed");
        sim.Current = t;
        Is(judge.Begin(), Outcome.Rejected, "spent-ticket");
        var fresh = sim.Start();
        Begin();
        Is(Send(Break(t with { Tick = 101 })), Outcome.Rejected, "invalid-session");
        sim.Current = fresh;
        Is(judge.Begin(), Outcome.Rejected, "spent-ticket");

        // Neither 50% nor a fixed duration is a trusted trigger.
        t = sim.Start();
        Begin();
        Is(Send(t with { Tick = 101, LargeHp = 19 }), Outcome.Running, "observed");
        Is(Send(Break(t with { Tick = 102 })), Outcome.Won, "large-first");
        t = sim.Start();
        Begin();
        Is(Send(t with { Tick = 101, Bomb = new(BombPhase.Armed, 108) }), Outcome.Running, "observed");
        Is(Send(Break(t with { Tick = 102, Bomb = new(BombPhase.Armed, 108) })), Outcome.Won, "large-first");
        t = sim.Start();
        var initialWin = t;
        Begin();
        Is(Send(t with { Tick = 101, Bomb = new(BombPhase.Armed, 103) }), Outcome.Running, "observed");
        t = t with { Tick = 102, Bomb = new(BombPhase.Defused, 103) };
        Is(Send(t), Outcome.Running, "observed");
        Is(Send(t with { Tick = 103 }), Outcome.Running, "observed");
        Is(Send(Break(t with { Tick = 104 })), Outcome.Won, "large-first");
        Shut();
        sim.Current = initialWin;
        Is(judge.Begin(), Outcome.Rejected, "spent-ticket");
        Console.WriteLine($"QB59 isolation PASS {count} assertions; no live play or reward.");
    }
}
