using System.Numerics;
using System.Text.Json;
using Reimagined.Server;

internal static partial class Probe
{
    // Diagnostic only. Never move a player or widen the actual interaction radius.
    // Return the closest point on the planar face, or one of its three boundary edges.
    static Vector3 Closest(Vector3 point,Vector3 a,Vector3 b,Vector3 c)
    {
        var ab=b-a;
        var ac=c-a;
        var n=Vector3.Cross(ab,ac);
        var sq=n.LengthSquared();
        if(sq>1e-12f)
        {
            var p=point-Vector3.Dot(point-a,n)/sq*n;
            if(Vector3.Dot(n,Vector3.Cross(ab,p-a))>=0 &&
                Vector3.Dot(n,Vector3.Cross(c-b,p-b))>=0 &&
                Vector3.Dot(n,Vector3.Cross(a-c,p-c))>=0) return p;
        }
        Vector3 Segment(Vector3 begin,Vector3 end)
        {
            var edge=end-begin;
            var l=edge.LengthSquared();
            return l>1e-12f ? begin+Math.Clamp(Vector3.Dot(point-begin,edge)/l,0f,1f)*edge : begin;
        }
        var x=Segment(a,b);
        var y=Segment(b,c);
        var z=Segment(c,a);
        if(Vector3.DistanceSquared(y,point)<Vector3.DistanceSquared(x,point)) x=y;
        return Vector3.DistanceSquared(z,point)<Vector3.DistanceSquared(x,point) ? z : x;
    }

    static int Terrain(string stage, Row[] catalog, Row selected)
    {
        var site=selected.Steps[0].Sites.Single();
        var related=catalog.SelectMany(q=>q.Steps.Where(s=>s.Sites.Any(t=>t.Territory==site.Territory &&
            t.Instance==site.Instance && t.Actor==site.Actor && t.Point==site.Point)).Select(s=>new {q.Id,s.Seq})).ToArray();
        var territory=TerritoryCatalog.Load(Root).Map(site.Territory) ?? throw new InvalidDataException("territory-unavailable");
        var mover=territory.Collision.Mover;
        var world=mover.World;
        var verts=world.Pack.Vertices;
        var p=site.Point;
        float[] XYZ(Vector3 v)=>[v.X,v.Y,v.Z];
        Vector3 Vertex(int i)=>new(verts[i],verts[i+1],verts[i+2]);
        float solidDistance=float.MaxValue,floorDistance=float.MaxValue;
        int nSolid=0,nStandable=0;
        var nearest=Vector3.Zero;
        int triangle=-1;
        for(int t=0;t<world.TriangleCount;t++)
        {
            if(!world.IsSolid(t)) continue;
            int o=t*9;
            var hit=Closest(p,Vertex(o),Vertex(o+3),Vertex(o+6));
            float d=Vector3.DistanceSquared(hit,p);
            if(d<solidDistance) solidDistance=d;
            if(d<=36) ++nSolid;
            if(world.NormalY(t)<mover.Settings.MinStandNormalY || !world.Policy.MayStand(world.Pack.Materials[t])) continue;
            if(d<=36) ++nStandable;
            if(d<floorDistance) {floorDistance=d; nearest=hit; triangle=t;}
        }
        Require(triangle>=0,"no ground in territory");
        var arrival=FieldTerritory.Stand(territory.Collision,p);
        var report=new
        {
            schema=1,stage,release,modules,catalogHash,profileHash,mode="terrain",related,
            site.Territory,site.Actor,site.Instance,site.Position,triangles=world.TriangleCount,
            radius=6,solidInRange=nSolid,standableFacesInRange=nStandable,
            closestSolid=Math.Round(Math.Sqrt(solidDistance),4),closestFloor=Math.Round(Math.Sqrt(floorDistance),4),
            floorPosition=XYZ(nearest),triangle,mover.Settings.MinStandNormalY,
            closestPassesMover=mover.CanStandAt(nearest),
            directArrival=arrival.HasValue?XYZ(arrival.Value):null,
            directDistance=arrival.HasValue?Math.Round(Vector3.Distance(p,arrival.Value),4):(double?)null,
            enteredQuest=false
        };
        CheckModules(stage);
        WriteNew("terrain.json",report);
        Progress.WriteLine(JsonSerializer.Serialize(report,Wire));
        return 0;
    }
}
