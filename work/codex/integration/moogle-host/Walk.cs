using System.Numerics;
using Reimagined.Combat;
using Reimagined.Server;

public static partial class MoogleProbe
{
    static void Walk(string guard)
    {
        var map=fields.Territories[152];
        Vector3 start=Stops[3].Point,end=Stops[4].Point;
        // Detour via two warning areas and the walkable side of layout 4515586.
        // These are navigation goals only. No area event is submitted while walking.
        Vector3[] goals=[new(-327.7344f,13.9661f,67.70895f),new(-243.7446f,13,16.37794f),
            new(-257.1334f,11.4459f,-10.2899f),end];
        var initial=fields.MoogleEscortStatus(actor,guard);
        Must(initial is {Alive:true,Arrived:false,Position:not null},"premature arrival");
        Vector3 previous=initial.Position!.Value,walk=start;
        int ticks=0,hops=0,at=0;
        bool waiting=false;
        double traveled=0,gap=0,maxDelta=0;
        void Sample(Vector3 point)
        {
            Position(point);
            // The first instant inside the contact radius should still be too early for the following guard.
            if(!waiting && Vector3.Distance(point,end)<6 && Vector3.Distance(previous,end)>6 &&
                host.StudyPlayerFeet() is {} self && Vector3.Distance(self,end)<6 && !Get<bool>(receiver,"moogleAtTarget"))
            {
                Rejected(4,"leader arrived first",expected:"escort-waiting");
                Record(new{waitingTick=ticks,leaderMeters=Vector3.Distance(self,end),guardMeters=Vector3.Distance(previous,end)});
                waiting=true;
            }
            for(int i=0;i<3;i++)
            {
                host.Tick();
                ++ticks;
                Drain();
                var observed=fields.MoogleEscortStatus(actor,guard);
                if(!observed.Alive || observed.Position is not {} p)
                    throw new InvalidDataException($"lost guard tick {ticks} near {point}, last {previous}");
                var delta=Vector2.Distance(new(previous.X,previous.Z),new(p.X,p.Z));
                if(delta>.251 || Math.Abs(previous.Y-p.Y)>2.01)
                    throw new InvalidDataException($"guard displaced without walking at {ticks}");
                maxDelta=Math.Max(delta,maxDelta);
                gap=Math.Max(gap,Vector3.Distance(point,p));
                traveled+=Vector3.Distance(previous,p);
                previous=p;
                bool seen=Get<bool>(receiver,"moogleAtTarget");
                if(seen && !observed.Arrived)throw new InvalidDataException("host credited an unobserved arrival");
                if(seen && at==0)at=ticks;
            }
        }
        foreach(var target in goals)
        {
            var goal=FieldTerritory.Stand(map.Map.Collision,target,1,8)??target;
            for(int pass=0;pass<12 && Vector3.Distance(walk,goal)>1.5;pass++)
            {
                var path=new List<Vector3>();
                var result=fields.FindWalkPathToward(actor,walk,goal,path);
                if(result==PcbCombatGeometry.TowardResult.Pending)
                {
                    map.Regions.WaitIdle(TimeSpan.FromSeconds(60));
                    path.Clear();
                    result=fields.FindWalkPathToward(actor,walk,goal,path);
                }
                Must(result is PcbCombatGeometry.TowardResult.Partial or PcbCombatGeometry.TowardResult.Full,
                    $"route {result} from {walk} toward {goal}");
                if(result==PcbCombatGeometry.TowardResult.Full)path.Add(goal);
                foreach(var v in path)
                {
                    var last=walk;
                    int n=Math.Max(1,(int)Math.Ceiling(Vector3.Distance(last,v)/.30));
                    for(int i=1;i<=n;i++)Sample(walk=Vector3.Lerp(last,v,i/(float)n));
                }
                Must(Zone==152 && Step==4 && host.StudyPlayerFeet() is {} here && Vector3.Distance(here,walk)<1,
                    $"host lost route at {walk}");
                Status.WriteLine($"Leg {++hops} {result} tick {ticks}, guard traveled {traveled:F1}m, maximum gap {gap:F1}m");
            }
            Must(Vector3.Distance(walk,goal)<=1.5,"unreached navigation target "+goal);
        }
        for(int i=0;i<60;i++)Sample(walk);
        var final=fields.MoogleEscortStatus(actor,guard);
        Must(final is {Alive:true,Arrived:true} && at>0 && Get<bool>(receiver,"moogleAtTarget") &&
            Step==4 && fields.MoogleEscortView(actor)?.Id==guard && traveled>Vector3.Distance(start,end)-6 && gap<=25,
            "contact must require observed arrival and the original living escort");
        Record(new{guard,waiting,placement=4515258,nameId=2358,arrivedTick=at,ticks,hops,guardMeters=Math.Round(traveled,2),
            maxGap=Math.Round(gap,3),maxPlanarStep=Math.Round(maxDelta,4),seqBeforeContact=Step});
    }
}
