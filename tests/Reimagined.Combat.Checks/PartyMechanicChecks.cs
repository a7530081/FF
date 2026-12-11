using Reimagined.Combat;
using Reimagined.Runs;

internal static class PartyMechanicChecks
{
    public static void Register(SkillCatalog catalog, Action<string,Action> check)
    {
        const string west = "west", east = "east";
        PartyObligation Tower(string id, double x, int[]? banned = null, int min = 3, int max = 4) =>
            new(id,"tower",3,min,max,Origin:new(x,0),FrozenExcludedSlots:banned,FailurePartyDamage:100);
        EncounterDefinition Stage(params PartyObligation[] circles) =>
            new("test","test",[new("enemy","test",new(0,0),100000,Attacks:[])],
                PartyMechanicWaves:[new(1,180,circles)]);
        CombatWorld World(EncounterDefinition stage, IReadOnlyList<CombatPoint> starts, int humans=1, ICombatGeometry? geometry=null)
        {
            var world = new CombatWorld(catalog,stage,geometry);
            for (var i=0; i<starts.Count; i++)
            {
                var run = new RunState {Id="run-"+i, CharacterId="actor-"+i, JobId="THM",BuildId="thm.foundation",
                    PermanentLevelAtEntry=1, AbilityQuestsAtEntry = catalog.Abilities.Select(a => a.RequiredQuestId).Where(q => q > 0).ToHashSet()};
                world.AddActor("p"+i,run,starts[i],i>=humans);
                world.SetAutoCast("p"+i,false);
            }
            return world;
        }
        void Require(bool condition,string message)
        {
            if (!condition) throw new InvalidOperationException(message);
        }
        CombatEvent[] Outcomes(CombatWorld world) => world.Snapshot().Events.Where(e=>e.Kind=="party-mechanic-resolved").ToArray();
        var twoTowers = Stage(Tower(west,-5,[0,1]),Tower(east,5,[0,1]));
        var starts = new CombatPoint[]{new(0,3),new(0,2),new(-2,3),new(2,3),new(-3,2),new(3,2),new(-1,3),new(1,3)};

        check("party_two_simultaneous_towers_autopilot_physically_arrives_and_preserves_human",()=>
        {
            var world=World(twoTowers,starts);
            world.Advance();
            var initial=world.Snapshot().PartyMechanics!;
            Require(initial.All(o=>o.PlanStatus=="assigned" && o.AssignedActorIds.Length==3 &&
                o.ExcludedActorIds.SequenceEqual(["p0","p1"])), "Frozen exclusions or tower plan mismatch.");
            Require(initial.SelectMany(o=>o.AssignedActorIds).Distinct().Count()==6, "Duplicate reservation.");
            world.Advance(12);
            var later=world.Snapshot().PartyMechanics!;
            Require(initial.Zip(later).All(pair=>pair.First.AssignedActorIds.SequenceEqual(pair.Second.AssignedActorIds)),
                "Assignments oscillate.");
            world.Advance(168);
            var result=Outcomes(world);
            Require(result.Length==2 && result.All(e=>e.Amount==3 && e.Detail=="success"),"Missing real 3 + 3.");
            var snapshot=world.Snapshot();
            Require(snapshot.Actors.First(a=>a.Id=="p0").Position==starts[0],"Replaced player input.");
            foreach(var e in snapshot.Events.Where(e=>e.Kind=="party-mechanic-participant"))
                Require(snapshot.Actors.First(a=>a.Id==e.TargetId).Position.Distance(new(e.AbilityId==west?-5:5,0))<=3,
                    "Counted a reservation without a body.");
            Require(snapshot.PartyMechanics!.Count==0,"Expired circle still active.");
        });

        check("party_five_legal_members_preserve_three_person_floor_and_damage",()=>
        {
            var world=World(twoTowers,starts);
            world.Advance();
            world.RemoveActor("p7");
            world.Advance(18);
            Require(world.Snapshot().PartyMechanics!.Any(o=>o.PlanStatus=="infeasible"),"Missing deficit.");
            world.Advance(162);
            var result=Outcomes(world);
            Require(result.Sum(e=>e.Amount)==5 && result.Count(e=>e.Detail=="underfilled")==1,"Five accepted as six.");
            Require(world.Snapshot().Events.Count(e=>e.Kind=="party-mechanic-failure-hit" && e.Amount==100)==7,
                "Failure damage population changed.");
        });

        check("party_stack_follows_person_and_counts_authoritative_positions_at_boundary",()=>
        {
            var world=World(Stage(new PartyObligation("stack","stack",3,2,2,AnchorSlot:0,SharedDamage:300)),
                [new(0,0),new(3,0),new(6,0)],3);
            world.Advance(); world.SetMoveInput("p0",1,0); world.Advance(40); world.SetMoveInput("p0",0,0);
            Require(world.Snapshot().PartyMechanics![0].Origin!.Value.Distance(new(3,0))<.00001,"Mark stationary.");
            world.Advance(140);
            var result=Outcomes(world).Single();
            Require(result.Amount==3 && result.Detail=="overfilled","Exact circle edge or overfill ignored.");
            Require(world.Snapshot().Actors.All(a=>a.Health==900),"Shared damage denominator incorrect.");
        });

        check("party_unreachable_assignment_and_replaced_anchor_fail_without_moving_players",()=>
        {
            var wall=new ClosedGate();
            var world=World(Stage(Tower(west,-5,min:2,max:2)),[new(-5,0),new(5,0)],1,wall);
            world.Advance();
            Require(world.Snapshot().PartyMechanics![0].PlanStatus=="infeasible","Assigned unreachable NPC.");
            world.Advance(180);
            Require(Outcomes(world).Single() is {Detail:"underfilled",Amount:1},"Counted across wall.");
            world.SpawnEncounter(Stage(new PartyObligation("stack","stack",5,1,8,AnchorSlot:0)));
            world.Advance(); world.RemoveActor("p0"); world.Advance(180);
            Require(Outcomes(world).Last().Detail=="anchor-unavailable","Missing anchor was silently reassigned.");
        });

        check("party_simultaneous_soaks_use_one_frame_then_dead_members_leave_the_next_count",()=>
        {
            var fatal=Tower(west,-5,min:1,max:3) with {FailurePartyDamage=2000};
            var eastTower=Tower(east,5,min:3,max:3);
            var stage=Stage(fatal,eastTower) with {PartyMechanicWaves=[
                new(1,3,[fatal,eastTower]),new(6,2,[eastTower with {Id="next-east"}])]};
            var world=World(stage,[new(5,0),new(5,1),new(5,-1)],3);
            world.Advance(8);
            var result=Outcomes(world);
            Require(result.Length==3 && result[0].Detail=="underfilled" && result[1] is {Detail:"success",Amount:3} &&
                result[2] is {Detail:"underfilled",Amount:0}, "Simultaneous damage changed the already sampled roster.");
            Require(world.Snapshot().Actors.All(a=>a.Health==0),"Fixture did not down the party.");
        });

        check("party_all_eight_humans_contribute_only_from_their_observed_spots",()=>
        {
            var positions=new CombatPoint[]{new(-5,0),new(5,0),new(-6,0),new(-4,0),new(-5,1),new(4,0),new(6,0),new(5,1)};
            var world=World(twoTowers,positions,8);
            world.Advance(181);
            var snapshot=world.Snapshot();
            Require(Outcomes(world).All(e=>e.Detail=="success" && e.Amount==3),"Excluded humans counted inside towers.");
            Require(snapshot.Actors.All(a=>!a.AutoPilot && a.Position==positions[int.Parse(a.Id[1..])]),
                "Human movement was overridden.");
        });

        check("party_overlapping_towers_do_not_count_the_same_player_twice",()=>
        {
            var world=World(Stage(Tower(west,-1,min:1,max:2),Tower(east,1,min:1,max:2)),[new(0,0)],1);
            world.Advance(181);
            Require(Outcomes(world).All(e=>e.Detail=="overlap" && e.Amount==0),"Same body counted in multiple towers.");
        });
    }

    private sealed class ClosedGate : ICombatGeometry
    {
        public bool CanStand(CombatPoint p)=>p.IsFinite;
        public bool HasLineOfSight(CombatPoint a,CombatPoint b)=>(a.X<0)==(b.X<0);
    }
}
