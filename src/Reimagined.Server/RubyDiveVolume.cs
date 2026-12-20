using System.Numerics;
using Reimagined.Geometry;
using Reimagined.Combat;

namespace Reimagined.Server;

// Local scope, not a claim about the complete water volumes of the Ruby Sea.
// The reviewed e3f1 terrain pack pins the markers and PCB. MapRange 7022435
// limits this pilot horizontally and vertically. It is a place name, not
// evidence that any given point inside it is in water.
internal static class RubyDiveVolume
{
    internal const int Territory = 613;
    internal static bool Map(TerritoryMap map) => map.TerritoryId==Territory && map.Kind=="field" &&
        map.BgPath=="bg/ex2/02_est_e3/fld/e3f1" && map.BgName=="e3f1";

    internal static bool InScope(Vector3 p)
    {
        float x=p.X+227.1765f, z=p.Z-206.726f;
        return x*x+z*z<=41.68636f*41.68636f && Math.Abs(p.Y+161.7693f)<=48.22922f;
    }

    // At the TC 6830086 placement an upward column crosses these three
    // original PCB sheets. Their material meanings in other areas are not
    // assumed. Missing, hidden or different sheets are outside this pilot.
    // The LVD_WaterRange_01 board 6941341 also covers this column (Y -1.6).
    private static bool WaterColumn(CollisionWorld world,Vector3 p)
    {
        if (!world.InsideGrid(p.X,p.Z) || !InScope(p)) return false;
        int x=(int)MathF.Floor((p.X-world.OriginX)/world.CellSize);
        int z=(int)MathF.Floor((p.Z-world.OriginZ)/world.CellSize);
        int layers=0;
        foreach(int t in world.CellTriangles(x,z))
        {
            if (!world.IsSolid(t) || !world.HeightAt(t,p.X,p.Z,out float y)) continue;
            layers |= world.Pack.Materials[t] switch {
                0xbc0d when Math.Abs(y)<.02f => 1,
                0xa06400 when Math.Abs(y+.6f)<.02f => 2,
                0x1202400 when Math.Abs(y+20f)<.02f => 4,
                _ => 0
            };
        }
        return layers==7 && !world.Raycast(new(p.X,-20.1f,p.Z),p+Vector3.UnitY*.05f,out _,out _);
    }

    internal static bool Clearance(TerritoryCollision collision, Vector3 from,Vector3 to)
    {
        if (!InScope(from) || !InScope(to)) return false;
        var world=collision.World;
        var body=collision.Mover.Settings;
        // No floor snap. Require a real unobstructed shaft at the centre and
        // on every side of the body, with an actual floor below each sample.
        int steps=Math.Max(1,(int)Math.Ceiling(Vector3.Distance(from,to)/body.MaxSubstep));
        if (steps>8) return false;
        for(int i=0;i<=steps;i++)
        {
            var p=Vector3.Lerp(from,to,(float)i/steps);
            if (!WaterColumn(world,p) ||
                !world.TryGetGround(p.X,p.Z,p.Y+.02f,-210f,body.MinStandNormalY,out _,out _)) return false;
            for(int side=0;side<8;side++)
            {
                var angle=side*MathF.PI*.25f;
                var edge=p+new Vector3(MathF.Cos(angle)*body.Radius,body.LipHeight,MathF.Sin(angle)*body.Radius);
                if (!WaterColumn(world,edge)) return false;
            }
        }
        return SweptBodyClear(collision,from,to);
    }

    // Continuous collision, including narrow obstacles between the shaft
    // samples. A swept axis-aligned box conservatively encloses the mover
    // above its usual foot lip. Intersect all separating-axis time intervals.
    private static bool SweptBodyClear(TerritoryCollision collision,Vector3 from,Vector3 to)
    {
        var world=collision.World;
        var settings=collision.Mover.Settings;
        var half=new Vector3(settings.Radius,(settings.Height-settings.LipHeight)*.5f,settings.Radius);
        var centre=from+Vector3.UnitY*(settings.LipHeight+half.Y);
        var delta=to-from;
        var min=Vector3.Min(centre,centre+delta)-half;
        var max=Vector3.Max(centre,centre+delta)+half;
        world.CellRange(min.X,min.Z,max.X,max.Z,out var x0,out var z0,out var x1,out var z1);
        var v=world.Pack.Vertices;
        Vector3 At(int j) => new(v[j],v[j+1],v[j+2]);
        for(int z=z0;z<=z1;z++)
        for(int x=x0;x<=x1;x++)
        foreach(int t in world.CellTriangles(x,z))
        {
            if (!world.IsSolid(t)) continue;
            var a=At(t*9)-centre;
            var b=At(t*9+3)-centre;
            var c=At(t*9+6)-centre;
            float start=0, end=1;
            bool Overlap(Vector3 axis)
            {
                if (axis.LengthSquared()<1e-12f) return true;
                float r=Vector3.Dot(half,Vector3.Abs(axis)), speed=Vector3.Dot(delta,axis);
                float pa=Vector3.Dot(a,axis), pb=Vector3.Dot(b,axis), pc=Vector3.Dot(c,axis);
                float lo=MathF.Min(pa,MathF.Min(pb,pc))-r, hi=MathF.Max(pa,MathF.Max(pb,pc))+r;
                if (Math.Abs(speed)<1e-9f) return lo<=0 && hi>=0;
                float enter=lo/speed, exit=hi/speed;
                start=MathF.Max(start,MathF.Min(enter,exit));
                end=MathF.Min(end,MathF.Max(enter,exit));
                return start<=end;
            }
            bool Edge(Vector3 e) => Overlap(Vector3.Cross(e,Vector3.UnitX)) &&
                Overlap(Vector3.Cross(e,Vector3.UnitY)) && Overlap(Vector3.Cross(e,Vector3.UnitZ));
            if (Overlap(Vector3.UnitY) && Overlap(Vector3.UnitX) && Overlap(Vector3.UnitZ) &&
                Overlap(Vector3.Cross(b-a,c-a)) && Edge(b-a) && Edge(c-b) && Edge(a-c)) return false;
        }
        return true;
    }
}
