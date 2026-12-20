using System.Numerics;
using Reimagined.Combat;
using Reimagined.Runs;
using Receipt = Reimagined.Runs.BattleStageReceipt;

namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    private static RuleException ArchonRequired() =>
        new("quest-battle-5060", "此戰鬥只接受本次單人試驗的合法入場與戰果。");

    /// <summary>The host has validated the marker interaction and left territory 140.
    /// Claim an attempt before the field run begins. Failed starts cannot return a verdict.</summary>
    public void StartArchon(Career career, StoryQuestBattle def, TerritoryMap host, TownLocation launch, long tick,
        Func<bool>? expired = null)
    {
        if (sessions.ContainsKey(career.CharacterId) || LevelSync.GetValueOrDefault(1049) != 50 ||
            host is not { TerritoryId: 140, Kind: "field", BgName: "w1f1" } || launch.TerritoryId != 140 ||
            !(Vector3.DistanceSquared(new((float)launch.X, (float)launch.Y, (float)launch.Z),
                new(-662.24f, 62.3475f, -805.4759f)) <= 36) ||
            !runs.ArchonEntryReady(new("archon-entry", career.OwnerId, career.CharacterId)) ||
            !ArchonRun.Valid(def) || !QuestBattleGrounded(host, def))
            throw ArchonRequired();

        // Freeze the roster. A delayed wave cannot be changed by the caller after admission.
        def = def with
        {
            Waves = def.Waves.Select(w => w with { Members = w.Members.ToArray() }).ToArray(),
            Enemies = def.Enemies.ToArray(), Allies = []
        };
        var attempt = new ArchonRun(runs, career, def, expired);
        StartQuestBattleInstance(career, def, host, launch, tick, false, attempt);
    }

    /// <summary>Single-use transfer to the host immediately before Leave. Replay only
    /// after Leave. No deferred verdict is keyed by owner, save or character name.</summary>
    public Receipt? TakeArchonVictory(string characterId) =>
        sessions.TryGetValue(characterId, out var s) && s.Battle is { Outcome: "won", Reported: true, Archon: { } trial }
            ? trial.Take(s) : null;

    private sealed class ArchonRun
    {
        internal const string ReturnId = "qb5060.return";
        private const string Checkpoint = "archon-bound-local-v1";
        // Local adaptation, not a verified retail timeline. The return actor must first reach
        // 1 HP in real combat. Hold for half a second, then restore 55% and apply a removable
        // bind. Normal pursuit stays on, so a melee player can still reach a chasing enemy.
        private const int RecoveryPercent = 55, BindSeconds = 60;
        private const int HoldTicks = CombatWorld.TicksPerSecond / 2, SurvivalTicks = CombatWorld.TicksPerSecond;

        internal static EnemyDefinition Combatant(StoryBattleEnemy e, EnemyDefinition template) => template with
        {
            ExperienceReward = 0, IsBoss = e.Boss,
            // Local solo rule. The normal monster auto-attack percentage is applied
            // through the existing level, HP and mitigation pipeline. Four concurrent
            // officers share 1.5 times that pressure. Telegraph and pursuit are unchanged.
            Attacks = [template.Attacks![0] with
            {
                Damage = 0, DamagePercent = MonsterSkillTable.AutoPercent * (e.Boss ? 1 : 1.5 / 4)
            }],
            Phases = e.Param == "return" ? [new EnemyPhaseDefinition(Checkpoint, 1.5 / template.MaxHealth, [])] : null
        };

        // The local candidate reuses one historical boss site and four officer sites.
        // A placement is not a death, and a reused Level row is not the same field actor.
        internal static bool Valid(StoryQuestBattle def)
        {
            if (def is not { QuestId: 70057, QuestBattleId: 5060, TerritoryTypeId: 1049, HostBg: "w1f1",
                Level: 49, Enemies.Count: 6, Allies.Count: 0, ProtectedAllyLevelRow: 0, WinParams: ["NO_ORDINARY_VICTORY"],
                Waves: [{ Wave: 1, Members: ["opening"] }, { Wave: 2, Members: ["a","b","c","d"] },
                    { Wave: 3, Members: ["return"] }] }) return false;
            bool Matches(string param, int wave, int row, bool boss = false) =>
                def.Enemies.Any(e => e.Param == param && e.Wave == wave && e.Boss == boss && e.LevelId == row &&
                    e.BNpcBaseId == (boss ? 1439 : 1872) && e.BNpcNameId == (boss ? 2160 : 2159));
            return Matches("opening", 1, 4267191, true) && Matches("return", 3, 4267191, true) &&
                Matches("a", 2, 4267201) && Matches("b", 2, 4267202) &&
                Matches("c", 2, 4267203) && Matches("d", 2, 4267204);
        }

        private sealed class Member(Monster monster, Receipt.Actor actor)
        {
            public readonly Monster Monster = monster;
            public readonly Receipt.Actor Actor = actor;
            public int Health = monster.Health;
            public int Units = 100;
            public bool Defeated, Removed;
        }

        private readonly Receipt.Snapshot snapshot;
        private readonly Receipt ledger;
        private readonly Receipt.Actors actors;
        private readonly List<CombatEvent> events = [];
        private readonly Dictionary<string, Member> members = new(StringComparer.Ordinal);
        private Session? live;
        private Func<bool>? expired;
        private long cursor, serial, resumeAt = -1, endAt = -1;
        private bool cancelled, transferred, bound, attached;
        internal bool Ready { get; private set; }

        internal ArchonRun(RunService service, Career career, StoryQuestBattle def, Func<bool>? expired)
        {
            this.expired = expired;
            // Receipt generations start at one. A fresh field placement starts at zero.
            Receipt.Actor Id(string param) => new((uint)def.Enemies.Single(e => e.Param == param).LevelId, 1);
            actors = new(new(5060, 1), Id("opening"), Id("a"), Id("b"), Id("c"), Id("d"));
            var ticket = new Receipt.Ticket(140, 2002252, 4301817, actors);
            snapshot = new(ticket, career.OwnerId, career.CharacterId, 1049, 5060, true);
            ledger = Receipt.Begin5060(service, Inspect, enabled: true) ?? throw ArchonRequired();
        }

        internal void Attach(Session s) { live = s; cursor = s.World.LastEventSequence; attached = true; }

        private bool Alive(Session s) =>
            ReferenceEquals(live, s) && s.Owner == snapshot.Owner && s.Id == snapshot.Character &&
            s.Battle is { Instance: true } b && ReferenceEquals(b.Archon, this) &&
            s.Territory.Map.TerritoryId == snapshot.Arena && s.Companions.Count == 0 && s.World.ActorIds.Count == 1 &&
            s.World.TryGetActor(s.Id, out _, out int hp, out _) && hp > 0;

        // The initial callback happens before Start creates a run. After transfer only the
        // checked snapshot remains. Replay revalidates the current attempt in the store.
        private Receipt.Snapshot? Inspect() =>
            !cancelled && (!attached || transferred || live is { } s && Alive(s)) ? snapshot : null;

        internal void Cancel() { cancelled = true; live = null; Ready = false; }

        internal Receipt? Take(Session s)
        {
            if (transferred || !Ready || cancelled) return null;
            if (!Alive(s) || !ReadEvents(s) || !Consistent(s) || members.Count != 6 || s.World.EnemyCount != 0)
            {
                Cancel();
                return null;
            }
            transferred = true;
            live = null;
            members.Clear();
            events.Clear();
            return ledger;
        }

        private bool Push(Receipt.Actor actor, Receipt.Kind kind, int before = 0, int after = 0) =>
            ledger.Observe(new(snapshot.Ticket.Id, ++serial, actor, kind, before, after)) ==
                (kind == Receipt.Kind.EndConfirmed ? Receipt.Status.Ready : Receipt.Status.Accepted);

        private bool Spawn(FieldWorlds fields, Session s, QuestBattleRun b, long tick)
        {
            var wave = b.Def.Waves[b.Wave];
            fields.SpawnWave(s, b, wave, tick);
            foreach (var param in wave.Members)
            {
                var site = b.Def.Enemies.Single(e => e.Param == param);
                if (fields.BattleMonster(s, param) is not { State: MonsterState.Engaged, Generation: 0 } m ||
                    m.Spawn.InstanceId != site.LevelId || m.Spawn.BNpcBaseId != site.BNpcBaseId ||
                    m.Spawn.BNpcNameId != site.BNpcNameId || m.Health != m.Spawn.Template.MaxHealth ||
                    !members.TryAdd(m.Spawn.Id, new(m, new((uint)site.LevelId, 1)))) return false;
            }
            // Drain precisely the new spawns. Replacements at any other time fail closed.
            s.World.EventsSince(cursor, events);
            if (events.Count != wave.Members.Count) return false;
            for (int i = 0; i < events.Count; i++)
            {
                var change = events[i];
                if (change.Sequence != ++cursor || change.Kind is not (FieldJoinedEvent or FieldEngagedEvent) ||
                    change.ActorId != "world" || change.TargetId != "qb5060." + wave.Members[i]) return false;
            }
            return Consistent(s) && (b.Wave != 3 || s.World.ReserveLastHealth(s.Id, s.RunId, ReturnId, Checkpoint));
        }

        private bool Consistent(Session s)
        {
            if (s.QuestMonsters.Count != members.Count) return false;
            int alive = 0;
            foreach (var (key, member) in members)
            {
                var m = member.Monster;
                if (!ReferenceEquals(m, s.QuestMonsters.GetValueOrDefault(key)) ||
                    !ReferenceEquals(m, s.ById.GetValueOrDefault(key)) || m.Generation + 1 != member.Actor.Generation ||
                    m.Health != member.Health || member.Defeated != member.Removed) return false;
                bool present = s.World.TryGetEnemy(key, out _, out var hp, out _);
                if (member.Removed)
                {
                    if (present || m.Health != 0 || m.State != MonsterState.Dead || s.Engaged.Contains(m)) return false;
                    continue;
                }
                if (!present || hp <= 0 || hp != member.Health || m.State != MonsterState.Engaged || !s.Engaged.Contains(m))
                    return false;
                alive++;
            }
            return alive == s.World.EnemyCount && alive == s.Engaged.Count;
        }

        // Damage events can include overkill, and several hits may land in one tick.
        // Track exact HP even when the hundred-unit receipt does not change.
        private bool Hit(Member target, int damage)
        {
            if (target.Health <= 0 || damage < 0) return false;
            target.Health = Math.Max(0, target.Health - damage);
            if (target.Health == 0 || bound) return true;
            int full = target.Monster.Spawn.Template.MaxHealth;
            int next = (int)((100L * target.Health + full - 1) / full);
            if (next == target.Units) return true;
            // Only the last positive-to-zero observation is sent for each officer.
            if (target.Actor == actors.Boss && !Push(target.Actor, Receipt.Kind.Health, target.Units, next)) return false;
            target.Units = next;
            return true;
        }

        private bool ReadEvents(Session s)
        {
            var world = s.World;
            world.EventsSince(cursor, events);
            foreach (var ev in events)
            {
                if (ev.Sequence != ++cursor) return false;
                switch (ev.Kind)
                {
                    case "actor-added" or "actor-removed" or "actor-downed" or "enemy-spawned" or "enemy-spawn-rejected"
                        or FieldEngagedEvent or FieldJoinedEvent:
                        return false;
                    case "damage":
                        if (ev.ActorId != s.Id || ev.TargetId == null || !members.TryGetValue(ev.TargetId, out var hit) ||
                            !Hit(hit, ev.Amount)) return false;
                        if (ev.Amount > 0) s.Battle!.LastDamageAt = world.Tick;
                        break;
                    case "enemy-defeated":
                        if (ev.ActorId != s.Id || ev.TargetId == null || !members.TryGetValue(ev.TargetId, out var dead) ||
                            dead.Health != 0 || dead.Defeated || ev.TargetId == ReturnId && !bound) return false;
                        dead.Defeated = true;
                        break;
                    case "enemy-removed":
                        if (ev.ActorId != "world" || ev.Detail != "defeated" || ev.TargetId == null ||
                            !members.TryGetValue(ev.TargetId, out var gone) || !gone.Defeated || gone.Removed ||
                            !Push(gone.Actor, Receipt.Kind.Health, gone.Units, 0)) return false;
                        gone.Removed = true;
                        break;
                    case "enemy-phase-resumed":
                        // Resume() consumes the one valid resume synchronously.
                        return false;
                    case "enemy-phase":
                        if (ev.ActorId != ReturnId || ev.AbilityId != Checkpoint || ev.Amount != 1 ||
                            !members.TryGetValue(ReturnId, out var boss) || boss.Health != 1 || boss.Units != 1 ||
                            resumeAt >= 0 || bound || !Push(actors.Director, Receipt.Kind.TransitionStarted)) return false;
                        resumeAt = world.Tick + HoldTicks;
                        break;
                }
            }
            return cursor == world.LastEventSequence;
        }

        private bool Resume(Session s)
        {
            if (!s.World.ResumeLastHealth(s.Id, s.RunId, ReturnId, Checkpoint, RecoveryPercent, BindSeconds, out int hp))
                return false;
            s.World.EventsSince(cursor, events);
            foreach (var ev in events)
            {
                if (ev.Sequence != ++cursor) return false;
                if (ev.Kind == "status-prevented" && ev.TargetId == s.Id && ev.Detail == "bind") continue;
                if (ev.Kind != "enemy-phase-resumed" || ev.ActorId != ReturnId || ev.TargetId != s.Id ||
                    ev.AbilityId != Checkpoint || ev.Amount != hp || ev.Sequence != s.World.LastEventSequence) return false;
            }
            if (events.Count == 0 || events[^1].Kind != "enemy-phase-resumed") return false;
            var boss = members[ReturnId];
            boss.Health = boss.Monster.Health = hp;
            // The resumed pool is live HP. The ledger reserves its last normalized
            // point until the confirmed death, regardless of this pool's size.
            if (!Consistent(s) || !Push(actors.Director, Receipt.Kind.TransitionConfirmed)) return false;
            bound = true;
            resumeAt = -1;
            return true;
        }

        internal void Step(FieldWorlds fields, Session s, QuestBattleRun b, long tick)
        {
            void Reject(string reason, string outcome = "lost")
            {
                b.OutcomeReason = "qb5060:" + reason;
                fields.Finish(s, b, outcome, tick);
            }
            if (cancelled || transferred || !Alive(s)) { Reject("actor"); return; }
            var world = s.World;
            if (!ReadEvents(s) || !Consistent(s)) { Reject("combat-trace"); return; }
            if (world.EnemyCount == 0)
            {
                if (b.Wave < 3)
                {
                    if (!Spawn(fields, s, b, tick)) Reject("spawn");
                    return;
                }
                if (!bound || members.Count != 6) { Reject("missing-stage"); return; }
                if (endAt < 0) endAt = world.Tick + SurvivalTicks;
                if (world.Tick < endAt) return;
                // The host checks its deadline after field ticks. Check its same clock
                // at the only winning edge, so an exact tie cannot overrule a timeout.
                // The ordinary three-second exit delay is outside the fight.
                if (expired?.Invoke() == true) { Reject("time-limit", "timeout"); return; }
                expired = null;
                if (!Push(actors.Director, Receipt.Kind.EndConfirmed)) { Reject("survival"); return; }
                Ready = true;
                fields.Finish(s, b, "won", tick);
                return;
            }
            if (resumeAt >= 0 && world.Tick >= resumeAt && !Resume(s)) { Reject("transition"); return; }
            world.TryGetActor(s.Id, out _, out var hp, out _);
            if (b.LastPartyHealth > hp) b.LastDamageAt = world.Tick;
            b.LastPartyHealth = hp;
            if (world.Tick - b.LastDamageAt >= QuestBattleStalemateSeconds * CombatWorld.TicksPerSecond)
                Reject("stalemate", "stalemate");
        }
    }
}
