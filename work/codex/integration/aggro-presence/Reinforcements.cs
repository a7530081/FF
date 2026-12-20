using System.Collections;
using System.Numerics;
using System.Reflection;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Server;

internal static class Reinforcements
{
    private const string Flag = "OF_SASTASHA_PRESENCE";
    private static readonly long[] First = [3988325, 3981887, 3981888];
    private static readonly long[] Second = [4035056, 3978797, 3988324];
    private static readonly long[] Dogs = [3988322, 4087814, 4087815, 3988323];
    private static readonly long[] Guards = [3978761, 3978770, 4064937, 4064938];
    private const long Denn = 3978771;
    private static string Key(long id) => $"m1036.{id}";

    private static void Need(bool ok, string message)
    {
        if (!ok) throw new InvalidDataException(message);
    }

    // Check the source relation independently of the behaviour test. The shared
    // ambient loader does not expose linkRaw; do not infer groups from names.
    private static void CheckSource(string file)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(file));
        var rows = doc.RootElement.GetProperty("ambient").EnumerateArray()
            .SelectMany(g => g.GetProperty("points").EnumerateArray())
            .Where(p => p.TryGetProperty("linkRaw", out _)).ToArray();
        foreach (var (group, ids) in new[] { (151, First), (180, Second), (181, Dogs), (210, Guards.Append(Denn).ToArray()) })
        {
            var selected = rows.Where(p => p.GetProperty("linkRaw").GetProperty("linkGroup").GetInt32() == group).ToArray();
            Need(selected.Select(p => p.GetProperty("instanceId").GetInt64()).Order().SequenceEqual(ids.Order()), "group " + group);
            foreach (var row in selected)
            {
                var link = row.GetProperty("linkRaw");
                Need(link.GetProperty("linkRange").GetInt32() == 50 &&
                    link.GetProperty("linkCountLimit").GetInt32() == ids.Length - 1 &&
                    row.GetProperty("nonpopRaw").GetInt32() == 1, "link values " + group);
            }
        }
    }

    public static void Check(string root, string file, RunService runs, Career career, FieldWorlds fields, List<FieldSpawn> spawns, Action<string> selectSeed)
    {
        CheckSource(file);
        using var data = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root, "data/original-client/duties/director-4.json")));
        long[] held = data.RootElement.GetProperty("held").EnumerateArray().Select(p => p.GetInt64()).Union(Guards).ToArray();
        string player = career.CharacterId;
        long tick = 10;
        fields.Leave(player, "test-next", tick);
        runs.SetFieldCompanions(new Operation("no-helpers", career.OwnerId, player), false);
        career = runs.SetAutoBattle(new Operation("observe-only", career.OwnerId, player), false).Career;
        const BindingFlags Flags = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
        CombatWorld combat = null!;
        Vector3 Home(long layout) => spawns.Single(f => f.InstanceId == layout).Home;
        void Start(Vector3 feet, string? mode = "1", long exclude = -1)
        {
            Environment.SetEnvironmentVariable(Flag, mode);
            fields.HeldPlacements[1036] = held.Where(i => i != exclude).ToHashSet();
            fields.EnterAt(career, 1036, feet, 0, ++tick);
            combat = (CombatWorld)typeof(FieldWorlds).GetMethod("WorldOf", Flags)!.Invoke(fields, [player])!;
            Need(combat.ActorIds.Count == 1, "isolated observer");
        }
        // Synthetic thresholds only. Actual joining, targeting, walking, enemy
        // actions, death processing and reward accounting use production methods.
        void Health(long layout, int hp, bool advance = true)
        {
            var enemies = (IDictionary)typeof(CombatWorld).GetField("enemies", Flags)!.GetValue(combat)!;
            var mob = enemies[Key(layout)]!;
            mob.GetType().GetProperty("Health", Flags)!.SetValue(mob, hp);
            if (advance) fields.Tick(++tick);
        }
        void Release(long[] layouts) =>
            Need(fields.ReleasePlacements(player, layouts, ++tick) == layouts.Length, "release " + layouts[0]);
        void Pull(long layout) => Need(fields.EngageFar(player, Key(layout), ++tick), "pull " + layout);
        bool Hidden(long layout) => fields.DirectorMobs(player).Single(m => m.InstanceId == layout).Held;
        bool Fighting(long layout) => combat.EnemyTarget(Key(layout)) == player;
        int Credit(long layout) => fields.KillEvents.Count(e => e.MonsterId == Key(layout));
        void ProofOfHit(long[] ids, int seconds)
        {
            // Hold a non-attacking observer alive against the percentage-damage
            // kit. This checks reach and outgoing hits, not party balance.
            combat.SetAutoCast(player, false);
            combat.SetAutoPilot(player, false);
            var before = combat.LastEventSequence;
            var hits = new Dictionary<long, double>();
            var events = new List<CombatEvent>();
            for (var t = 1; t <= seconds * CombatWorld.TicksPerSecond; t++)
            {
                if (t % CombatWorld.TicksPerSecond == 1) combat.RestoreHealthFromItem(player, 10000);
                fields.Tick(++tick);
                combat.EventsSince(before, events);
                before = combat.LastEventSequence;
                Need(!events.Any(e => e.Kind == "actor-downed"), "observer down during reach test");
                foreach (var ev in events.Where(e => e.Kind == "enemy-hit" && e.TargetId == player && e.Amount > 0))
                    foreach (long id in ids)
                        if (ev.ActorId == Key(id)) hits.TryAdd(id, (double)t / CombatWorld.TicksPerSecond);
                if (hits.Count == ids.Length) break;
            }
            foreach (long id in ids)
            {
                if (hits.ContainsKey(id)) continue;
                var row = fields.DirectorMobs(player).Single(m => m.InstanceId == id);
                combat.TryGetActor(player, out var feet, out var hp, out _);
                Console.WriteLine($"no hit {id} {row.Position} engaged={row.Engaged} held={row.Held} dead={row.Dead} player={feet} hp={hp} {combat.EnemyNavDebug(Key(id))}");
            }
            Need(ids.All(hits.ContainsKey), "reinforcement failed to hit");
            Console.WriteLine("PASS enemy hits (seconds from release) " +
                string.Join(" ", ids.Select(i => $"{i}={hits[i]:F2}")));
        }

        // Team recognition must be independent of merely selecting an actor.
        // Crossing visual aggro is checked separately from attacking a peer.
        void SelectOnly(long id)
        {
            var args = JsonSerializer.SerializeToElement(new { targetId = Key(id) });
            Need(fields.Command(career, new Operation("pick-" + tick, career.OwnerId, player),
                "territory-target", args, tick, out _) && combat.EnemyCount == 0, "selection started a fight");
        }
        foreach (var (pull, peer) in new[] { (3981883L, 3981886L), (4056170L, 4056171L) })
        {
            foreach (var (mode, exclude) in new (string?, long)[] { (null, -1), ("1", Denn), ("1", -1) })
            {
                Start(Home(pull), mode, exclude);
                SelectOnly(pull);
                fields.Tick(++tick);
                bool linked = mode == "1" && exclude == -1;
                Need(Fighting(pull) && Fighting(peer) == linked, $"natural pull {pull} mode {mode} omit {exclude}");
                if (linked) ProofOfHit([pull, peer], 15);
            }
        }
        Start(Home(4106638));
        Release([3981878]);
        Pull(4106638);
        Need(!Fighting(3981878), "mixed held party 160");
        var collision = fields.Territories[1036].Map.Collision;
        var eye = Vector3.UnitY * 1.4f;
        void MovePeer(long id, Vector3 location)
        {
            var local = ((IDictionary)typeof(FieldWorlds).GetField("sessions", Flags)!.GetValue(fields)!)[player]!;
            var actor = ((IDictionary)local.GetType().GetField("ById", Flags)!.GetValue(local)!)[Key(id)]!;
            actor.GetType().GetField("Position", Flags)!.SetValue(actor, location);
        }
        // Test a displaced peer on actual nearby terrain. The same pull in front
        // of an unobstructed ally has already led to two real hits above.
        var origin = Home(3981883);
        void NoLink(Vector3 to, string reason)
        {
            Start(origin);
            MovePeer(3981886, to);
            Pull(3981883);
            Need(Fighting(3981883) && !Fighting(3981886), reason);
            Console.WriteLine($"PASS {reason} origin {origin} peer {to}");
        }
        NoLink(Home(First[0]), "outside 50m");
        Vector3? blocked = null, differentHeight = null;
        for (var radius = 2; radius < 38 && (blocked is null || differentHeight is null); radius++)
        for (int step = 0; step < 48; step++)
        {
            float a = MathF.Tau * step / 48;
            var near = origin + new Vector3(radius * MathF.Cos(a), 0, radius * MathF.Sin(a));
            if (!collision.World.TryGetGround(near.X, near.Z, origin.Y + 18, origin.Y - 18,
                collision.Mover.Settings.MinStandNormalY, out var y, out _)) continue;
            near.Y = y;
            if (!collision.Mover.CanStandAt(near)) continue;
            if (Math.Abs(y - origin.Y) > FieldWorlds.EngageVerticalLimit) differentHeight ??= near;
            else if (!collision.World.HasLineOfSight(near + eye, origin + eye)) blocked ??= near;
        }
        Need(blocked.HasValue && differentHeight.HasValue, $"missing negative controls {blocked} {differentHeight}");
        NoLink(blocked!.Value, "blocked sight");
        NoLink(differentHeight!.Value, "height difference");
        var seen = new List<string>();
        using var roster = JsonDocument.Parse(File.ReadAllBytes(file));
        foreach (var party in roster.RootElement.GetProperty("ambient").EnumerateArray()
            .SelectMany(g => g.GetProperty("points").EnumerateArray())
            .GroupBy(p => p.GetProperty("linkRaw").GetProperty("linkGroup").GetInt32())
            .Where(g => g.Key is 150 or 153 or 156 or 158 or 159 or 161 or 162 or 163 or 164 or >= 200 and <= 204))
        {
            var members = party.Select(p => p.GetProperty("instanceId").GetInt64()).ToArray();
            // At the exact home of one member, 153 and 163 have clear
            // eye-level sight but a blocked approach. Retain that negative
            // control, then use a verified open standing point nearby.
            var starter = party.Key switch { 201 => 3978783L, 203 => 3978792L, _ => members[0] };
            var stand = Home(starter);
            if (party.Key is 153 or 163)
            {
                long blockedPeer = party.Key == 153 ? 3981860 : 4056188;
                var from = Home(blockedPeer);
                Need(collision.World.HasLineOfSight(from + eye, stand + eye) &&
                    collision.Mover.Move(from, stand - from).Blocked, "expected low obstacle " + party.Key);
                Start(stand);
                Pull(starter);
                Need(!Fighting(blockedPeer), "recruited through low obstacle " + party.Key);
                stand = party.Key == 153 ? new(-91.085266f, 15.600006f, 129.31096f) : new(-161.4156f, 16.148207f, 92.8511f);
                Need(collision.Mover.CanStandAt(stand), "invalid patrol test point");
            }
            Start(stand);
            Pull(starter);
            Need(members.All(Fighting) && combat.EnemyCount == members.Length, "wrong linked roster " + party.Key);
            ProofOfHit(members, 20);
            seen.Add($"{party.Key}={members.Length}");
        }
        Need(seen.Count == 14, "missing patrols");
        Console.WriteLine("PASS local patrols " + string.Join(" ", seen));
        Console.WriteLine("PASS natural calls, selection, disabled profile, held exception and isolated peer attacks");

        foreach (var (mode, omit) in new (string?, long)[] { (null, -1), ("true", -1), ("1", Guards[2]) })
        {
            Start(Home(Second[0]), mode, omit);
            Release(Second);
            Pull(Second[0]);
            Need(!Fighting(Second[1]) && !Fighting(Second[2]), "opt-out or incomplete held");
            Need(fields.ReleaseSastashaGuards(player, Guards, tick) == 0, "wrong setup");
        }
        Start(Home(First[0]));
        Release([First[1]]);
        Pull(First[1]);
        Need(Hidden(First[0]) && Hidden(First[2]), "link must not reveal other actors");
        Start(Home(First[0]));
        Release(First);
        // Move one idle peer to another grounded room without changing its link.
        var session = ((IDictionary)typeof(FieldWorlds).GetField("sessions", Flags)!.GetValue(fields)!)[player]!;
        var far = ((IDictionary)session.GetType().GetField("ById", Flags)!.GetValue(session)!)[Key(First[2])]!;
        far.GetType().GetField("Position", Flags)!.SetValue(far, Home(Second[0]));
        Pull(First[0]);
        Need(Fighting(First[1]) && !Fighting(First[2]), "out-of-range peer");
        Start(Home(First[0]));
        Release(First);
        Release(Second);
        Pull(First[2]);
        Need(First.All(Fighting) && !Second.Any(Fighting), "group 151 isolation");
        Console.WriteLine("PASS four data groups, option off, incomplete held, hidden peers and first group");

        var captain = Second[0];
        int half = spawns.Single(m => m.InstanceId == captain).Template.MaxHealth / 2;
        foreach (var stand in new[] { Home(captain), new Vector3(-179.207f, 6.191f, 246.013f) })
        {
            Start(stand);
            Release(Second);
            Need(fields.ReleasePlacements(player, Dogs, ++tick) == 0 && Dogs.All(Hidden), "no call on idle");
            Pull(captain);
            Need(Second.All(Fighting) && First.All(Hidden) && Dogs.All(Hidden), "group 180 isolation");
            combat.SetTarget(player, Key(captain));
            Health(captain, half + 1);
            Need(fields.ReleasePlacements(player, Dogs, ++tick) == 0 && Dogs.All(Hidden), "above threshold");
            Health(captain, half);
            Need(fields.ReleasePlacements(player, Dogs.Take(3), ++tick) == 0 &&
                fields.ReleasePlacements(player, Dogs.Append(Denn), ++tick) == 0 &&
                fields.ReleasePlacements(player, Dogs.Append(Guards[1]), ++tick) == 0 &&
                Hidden(Denn) && Dogs.All(Hidden), "reject partial and mixed releases");
            Release(Dogs);
            Need(Dogs.All(Fighting) && fields.ReleasePlacements(player, Dogs, ++tick) == 0, "call once");
            Need(Dogs.All(id => fields.DirectorMobs(player).Single(m => m.InstanceId == id).Position == Home(id)), "real origins");
            Need(combat.TargetOf(player) == Key(captain), "forced target");
            ProofOfHit(Dogs, 30);
            Need(Dogs.All(Fighting), "sustained pursuit");
            if (stand == Home(captain))
                Need(fields.DisengageUnreachable(player, Key(captain), ++tick), "withdraw captain");
            else
            {
                Health(Dogs[0], 0, advance: false);
                Health(captain, 0);
                Need(Credit(captain) == 1 && fields.ReleasePlacements(player, Dogs, ++tick) == 0, "late hounds");
            }
            Need(Dogs.All(Hidden) && Dogs.All(d => Credit(d) == 0 && !Fighting(d)), "withdraw dogs");
        }
        Console.WriteLine("PASS second group and hound threshold, origins, actual pursuit, cleanup");

        var at = new Vector3(-318.643f, 5.577f, 310.304f); // standing position from local trial
        int Wave(params long[] selected) => fields.ReleaseSastashaGuards(player, selected, ++tick);
        // Keep both leaders fighting. A single unreachable actor must not
        // return as a passive ambient spawn or consume the next pool wave.
        Start(Home(captain));
        Release(Second);
        Pull(captain);
        Health(captain, half);
        Release(Dogs);
        Need(fields.DisengageUnreachable(player, Key(Dogs[0]), ++tick), "release single dog");
        for (var step = 0; step < 90; step++) fields.Tick(++tick);
        bool dogGone = Hidden(Dogs[0]) && !Fighting(Dogs[0]) && Credit(Dogs[0]) == 0;
        Need(Fighting(captain) && Dogs.Skip(1).All(Fighting), "one dog reset other actors");
        foreach (var id in Dogs.Skip(1))
            Need(fields.DisengageUnreachable(player, Key(id), ++tick), "withdraw remaining dog");
        var duplicatePack = fields.ReleasePlacements(player, Dogs, ++tick);
        Need(Dogs.All(Hidden) && duplicatePack == 0 && Fighting(captain), "repeat after all hounds withdrew");
        Need(fields.DisengageUnreachable(player, Key(captain), ++tick), "reset after all hounds withdrew");
        for (int i = 0; i < 20 * CombatWorld.TicksPerSecond && !Fighting(captain); i++)
        {
            fields.Tick(++tick);
            fields.EngageFar(player, Key(captain), tick);
        }
        Need(Fighting(captain), "captain could not re-engage");
        Health(captain, half);
        Release(Dogs);
        Need(Dogs.All(Fighting) && Dogs.Sum(Credit) == 0, "new attempt after withdrawal");

        Start(at);
        Release([Denn]);
        Pull(Denn);
        Need(Wave(Guards[0], Guards[1], Guards[2]) == 3, "initial wave");
        Need(fields.DisengageUnreachable(player, Key(Guards[0]), ++tick), "release single guard");
        // Synthetic out-of-bounds position on a real distant floor. Let the
        // existing per-tick leash check remove the actor, not the test helper.
        var occupied = ((IDictionary)typeof(CombatWorld).GetField("enemies", Flags)!.GetValue(combat)!)[Key(Guards[1])]!;
        var distant = Home(captain);
        occupied.GetType().GetProperty("Position", Flags)!.SetValue(occupied, new CombatPoint(distant.X, distant.Z, distant.Y));
        for (var step = 0; step < 90; step++) fields.Tick(++tick);
        bool guardsGone = Hidden(Guards[0]) && Hidden(Guards[1]) && Guards.Sum(Credit) == 0;
        Need(Fighting(Denn) && Fighting(Guards[2]) && Hidden(Guards[3]), "pool neighbours changed");
        var rejoined = Wave(Guards[0], Guards[1], Guards[2]);
        Need(dogGone && duplicatePack == 0 && guardsGone && rejoined == 2,
            $"straggler dogHeld={dogGone} extraDogs={duplicatePack} guardsHeld={guardsGone} rejoined={rejoined}");
        Need(Wave(Guards[0], Guards[1]) == 0 && Guards.Take(3).All(Fighting), "recalled twice");
        ProofOfHit([Guards[0], Guards[1]], 20);
        Console.WriteLine("PASS unreachable and leashed adds, no extra dog pack, guard recall on next wave");

        Start(at);
        Release([Denn]);
        Need(Wave(Guards) == 0 && fields.ReleasePlacements(player, Guards, tick) == 0 && Guards.All(Hidden), "dormant guards");
        Pull(Denn);
        Need(Wave(Guards[0], captain) == 0 && Guards.All(Hidden), "reject mixed ids");
        Need(Wave(Guards[0], Guards[0]) == 1 && Wave(Guards[0]) == 0 && Guards.Skip(1).All(Hidden), "subset once");
        Health(Guards[0], 0);
        Need(Credit(Guards[0]) == 1 && Wave(Guards) == 4 && Guards.All(Fighting), "repeat after prior kill");
        ProofOfHit(Guards, 30);
        Health(Guards[0], 0);
        Need(Credit(Guards[0]) == 1, "duplicate reward");
        combat.SetHealthForTestAid(player, 0);
        fields.Tick(++tick);
        Need(fields.DutyWipes.Count == 1 && fields.RestartDutyParty(player, at, 0, ++tick), "party wipe");
        Need(Guards.All(Hidden) && !Guards.Any(Fighting) && Wave(Guards) == 0, "stale after reset");
        for (int i = 0; i < 20 * CombatWorld.TicksPerSecond && !Fighting(Denn); i++)
        {
            fields.Tick(++tick);
            fields.EngageFar(player, Key(Denn), tick);
        }
        Need(Fighting(Denn) && Wave(Guards) == 4 && Wave(Guards) == 0, "retry");
        // A simultaneous hit must not turn the withdrawn snapshot row into
        // a second death or a spurious reward after the boss is resolved.
        Health(Guards[3], 0, advance: false);
        Health(Denn, 0);
        Need(Credit(Denn) == 1 && Guards.All(Hidden) && Guards.Sum(Credit) == 1 &&
            !Guards.Any(Fighting) && Wave(Guards) == 0, "no additions or rewards after clear");
        Console.WriteLine("PASS guard subset, duplicate, rearm, one credit per site, reset and clear");

        // Probe every normal, immediately present placement from open ground.
        // No player target, attack, relative movement injection, or companion.
        // The first server tick also includes the ordinary link-group rules.
        var notices = typeof(FieldWorlds).GetMethod("Notices", Flags)!;
        var naturalRows = roster.RootElement.GetProperty("ambient").EnumerateArray()
            .SelectMany(g => g.GetProperty("points").EnumerateArray())
            .Where(p => p.GetProperty("nonpopRaw").GetInt32()==0 &&
                p.GetProperty("aggroRaw").GetProperty("activeType").GetInt32()==0)
            .Select(p => (Id:p.GetProperty("instanceId").GetInt64(),
                Sense:p.GetProperty("aggroRaw").GetProperty("sense")[0].GetInt32(),
                Group:p.GetProperty("linkRaw").GetProperty("linkGroup").GetInt32()))
            .OrderBy(r=>r.Id).ToArray();
        Need(naturalRows.Length==59 && naturalRows.Select(r=>r.Id).Distinct().Count()==59 &&
            !held.Intersect(naturalRows.Select(r=>r.Id)).Any(), "review ordinary population");

        Vector3? OpenFloor(FieldSpawn mob, float r, int angle)
        {
            double facing = mob.Facing + angle * Math.PI / 180;
            var delta = new Vector3((float)Math.Sin(facing), 0, (float)Math.Cos(facing)) * r;
            var a = mob.Home;
            if (FieldTerritory.Stand(collision, a + delta, 2, 3) is not {} b ||
                Math.Abs(b.X - a.X - delta.X) > .01f || Math.Abs(b.Z - a.Z - delta.Z) > .01f ||
                !collision.World.HasLineOfSight(a + eye, b + eye)) return null;
            var reach = collision.Mover.Move(a, b - a);
            if (reach.Blocked || reach.Dropped || !reach.Grounded || Vector3.Distance(reach.Position, b) > .45f)
                return null;
            return b;
        }

        (Vector3? Feet, string Mode) Approach(FieldSpawn mob)
        {
            // Search the ordinary alert volume first. If the starting facing has
            // no open route, measure short-range perception as a separate case.
            var side = Enumerable.Range(0, 37).SelectMany(i => i == 0 || i == 36 ? new[] {i*5} : new[] {i*5, -i*5}).ToArray();
            double radius = (mob.Aggro == "vision" ? mob.SightRange : mob.HearingRange) *
                FieldWorlds.DetectionScale(19, mob.Level, fields.LevelSync[1036]);
            foreach (float r in new[] {5.5f,4f,3f,2.3f,1.75f,6.5f,6f,5f,4.5f,3.75f,3.5f,3.25f,2.75f,2.5f,2f,1.6f,1.4f,1.2f,1f})
            foreach (int angle in side)
            {
                if (r > radius || (mob.Aggro == "vision" && r > 1.5 && Math.Abs(angle) > FieldWorlds.VisionHalfAngleDegrees)) continue;
                if (OpenFloor(mob, r, angle) is {} b)
                    return (b, r <= 1.5 ? "contact" : "range");
            }
            return (null, "blocked");
        }

        (object Local, object Monster) Observe(long id, Vector3 feet, string? mode = "1")
        {
            Start(feet, mode);
            var local = ((IDictionary)typeof(FieldWorlds).GetField("sessions", Flags)!.GetValue(fields)!)[player]!;
            var monster = ((IDictionary)local.GetType().GetField("ById", Flags)!.GetValue(local)!)[Key(id)]!;
            local.GetType().GetField("Level", Flags)!.SetValue(local, 19);
            local.GetType().GetField("LevelReadAt", Flags)!.SetValue(local, local.GetType().GetField("Ticks", Flags)!.GetValue(local));
            Need(fields.LevelSync[1036] == 18 && combat.EnemyCount == 0 && !Hidden(id), "initial state " + id);
            return (local, monster);
        }
        int noticed=0, triggered=0, attacks=0, contact=0;
        var failed=new List<string>();
        var activeGroups = new HashSet<int>();
        foreach (var row in naturalRows)
        {
            var id=row.Id;
            var spawn=spawns.SingleOrDefault(f=>f.InstanceId==id);
            if (spawn is null) { failed.Add($"missing {id}"); continue; }
            Need((row.Sense,spawn.Aggro) is (1,"vision") or (2,"hearing") or (3,"presence"),
                "unexpected sensor "+id);
            var test=Approach(spawn);
            if (test.Feet is not {} probePoint) { failed.Add($"no clear approach {id} {spawn.Home}"); continue; }
            if (test.Mode=="contact") contact++;
            var (local, monster) = Observe(id, probePoint);
            bool direct=(bool)notices.Invoke(fields,[local,monster,tick+1])!;
            fields.Tick(++tick);
            bool attacked=Fighting(id);
            if (direct) noticed++;
            if (attacked) triggered++;
            Console.WriteLine($"approach {id} group={row.Group} level={spawn.Level} {spawn.Aggro} mode={test.Mode} at={probePoint} direct={direct} engaged={attacked}");
            if (!direct || !attacked) { failed.Add($"notice {id} {direct}/{attacked}"); continue; }
            try
            {
                ProofOfHit([id],20);
                attacks++;
                if (row.Group is 150 or 153 or 156 or 158 or 159 or 161 or 162 or 163 or 164 or >=200 and <=204)
                    activeGroups.Add(row.Group);
            }
            catch (InvalidDataException e) { failed.Add($"attack {id} {e.Message}"); }
        }
        foreach(var issue in failed) Console.WriteLine("OPEN "+issue);
        Console.WriteLine($"Natural approach: {naturalRows.Length} rows {noticed} own sensing {triggered} engaged {attacks} inflicted damage, covering {activeGroups.Count} linked groups, {contact} near-contact");
        Need(failed.Count==0 && activeGroups.Count==14 && attacks==59 && contact<=4,
            $"review approach results: {failed.Count} unresolved and {contact} near-contact");

        // These are reproducible patrol directions, not samples of the rate
        // of detection. Use the same observer position before and after a turn.
        void CheckTurn(long id, int angle, int seed, string? mode = "1")
        {
            var spawn = spawns.Single(f => f.InstanceId == id);
            Need(spawn.Aggro == "vision" && spawn.WanderRange > 0, "patrol " + id);
            var feet = OpenFloor(spawn, 3, angle) ?? throw new InvalidDataException("patrol floor " + id);
            selectSeed($"{id:x6}{(angle+180):x3}3{seed:x2}");
            var (local, monster) = Observe(id, feet, mode);
            bool Seen() => (bool)notices.Invoke(fields, [local, monster, tick])!;
            Vector3 Position() => (Vector3)monster.GetType().GetField("Position", Flags)!.GetValue(monster)!;
            Need(!Seen(), "inside initial cone " + id);
            fields.Tick(++tick); // Choose a roam goal. No movement yet.
            var from = Position();
            Need(!Fighting(id) && !Seen() && from == spawn.Home, "early alert " + id);
            fields.Tick(++tick);
            var now = Position();
            var range = new Vector2(now.X - feet.X, now.Z - feet.Z).Length();
            Need(Vector3.DistanceSquared(from, now) > .000001f && range is > 2.9f and < 3.1f &&
                 Seen() && Fighting(id), "no alert after a step " + id);
            Console.WriteLine($"PASS patrol turn {id} seed={seed} angle={angle} range={range:F2}m assist={mode == "1"}");
            ProofOfHit([id], 20);
        }

        // In group 156 the dog reaches the sight patrol first via Assist.
        // Confirm that both hit. Then isolate the turn by disabling Assist
        // for one new session on the already loaded territory.
        var paired = spawns.Single(f => f.InstanceId == 4106354);
        var sideFeet = OpenFloor(paired, 3, 120) ?? throw new InvalidDataException("pair floor");
        selectSeed("000000f56001");
        var (pairSession, lookout) = Observe(4106354, sideFeet);
        var pairMobs = (IDictionary)pairSession.GetType().GetField("ById", Flags)!.GetValue(pairSession)!;
        var dog = pairMobs[Key(4106641)]!;
        bool Detects(object member) => (bool)notices.Invoke(fields, [pairSession, member, tick + 1])!;
        Need(!Detects(lookout) && Detects(dog), "expected the dog to notice first");
        fields.Tick(++tick);
        Need(!Detects(lookout) && Fighting(4106354) && Fighting(4106641), "missing group response");
        Console.WriteLine("PASS patrol pair 4106641 noticed, 4106354 assisted at 3m");
        ProofOfHit([4106354, 4106641], 20);

        CheckTurn(3978783, 60, 1);
        CheckTurn(3978792, 90, 5);
        CheckTurn(4056188, 90, 11);
        CheckTurn(4106354, 120, 2, null);
    }
}
