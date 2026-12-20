using System.Numerics;
using Reimagined.Geometry;
using Reimagined.Combat;
using Sheet = Reimagined.Server.DiveRegion.Sheet;

namespace Reimagined.Server;

internal static class RubyDiveVolume
{
    internal const int Territory = 613;

    private static DiveRegion? Region(TerritoryMap map) =>
        DiveRegion.Find(map.TerritoryId) is { } region && region.Matches(map) ? region : null;

    internal static bool Map(TerritoryMap map) => Region(map)!=null;
    internal static bool InScope(int territory,Vector3 point) => DiveRegion.Find(territory)?.Contains(point)==true;
    internal static float GetSurface(int territory) => DiveRegion.Find(territory)?.SurfaceY ?? float.NaN;

    // A deep movement may pass beneath the island. A transition to the
    // surface also requires a clear shaft through the offshore sheets.
    private enum Probe { Dive, Surface, Opening }

    private static bool WaterColumn(CollisionWorld world,DiveRegion region,Vector3 p,Probe probe)
    {
        if (!world.InsideGrid(p.X,p.Z) ||
            !(probe==Probe.Surface ? region.ContainsSurface(p) : region.Contains(p))) return false;
        int x=(int)MathF.Floor((p.X-world.OriginX)/world.CellSize);
        int z=(int)MathF.Floor((p.Z-world.OriginZ)/world.CellSize);
        var found=Sheet.None;
        foreach(int t in world.CellTriangles(x,z))
        {
            if (!world.IsSolid(t) || !world.HeightAt(t,p.X,p.Z,out float y)) continue;
            var sheet=region.Identify(world.Pack.Materials[t],y);
            if (sheet==Sheet.None) continue;
            if (region!=DiveRegion.Ruby && !FacesWater(world.NormalY(t),sheet)) continue;
            found|=sheet;
        }
        if (probe==Probe.Surface)
            return (found & Sheet.Top)!=0 && (found & (Sheet.Shallow|Sheet.CoveredShallow))!=0;
        return DiveRegion.Complete(found,probe==Probe.Opening) &&
            !world.Raycast(new(p.X,region.DeepY-.1f,p.Z),p+Vector3.UnitY*.05f,out _,out _);
    }

    private static bool FacesWater(float y,Sheet sheet) =>
        sheet is Sheet.Deep or Sheet.CoveredDeep ? y<=-.999f : y>=.999f;

    internal static bool Clearance(TerritoryMap map,Vector3 from,Vector3 to) =>
        CheckMove(map,from,to,Probe.Dive);

    internal static bool SurfaceClearance(TerritoryMap map,Vector3 from,Vector3 to) =>
        CheckMove(map,from,to,Probe.Surface);

    private static bool CheckMove(TerritoryMap map,Vector3 from,Vector3 to,Probe probe)
    {
        if (Region(map) is not { } region) return false;
        bool surface=probe==Probe.Surface;
        if (surface ? !region.ContainsSurface(from) || !region.ContainsSurface(to) :
                      !region.Contains(from) || !region.Contains(to)) return false;
        var collision=map.Collision;
        var world=collision.World;
        var body=collision.Mover.Settings;
        int steps=Math.Max(1,(int)Math.Ceiling(Vector3.Distance(from,to)/body.MaxSubstep));
        if (steps>8) return false;
        for(int i=0;i<=steps;i++)
        {
            var p=Vector3.Lerp(from,to,(float)i/steps);
            if (!SampleBody(world,region,p,probe,body.Radius,surface ? 0f : body.LipHeight)) return false;
            if (!surface && !world.TryGetGround(p.X,p.Z,p.Y+.02f,region.FloorLimit,body.MinStandNormalY,out _,out _))
                return false;
        }
        // The swimmer cannot climb a bank using the ordinary foot lip.
        return SweptBodyClear(collision,from,to,body.Radius,surface ? .02f : body.LipHeight);
    }

    private static bool SampleBody(CollisionWorld world,DiveRegion region,Vector3 p,Probe probe,float radius,float lip)
    {
        if (!WaterColumn(world,region,p,probe)) return false;
        for(int side=0;side<8;side++)
        {
            var angle=side*MathF.PI*.25f;
            var edge=p+new Vector3(MathF.Cos(angle)*radius,lip,MathF.Sin(angle)*radius);
            if (!WaterColumn(world,region,edge,probe)) return false;
        }
        return true;
    }

    // The caller supplies the deep endpoint, in either direction. Sweep
    // a full metre on each side all the way to head height above the water.
    internal static bool HasOpenColumn(TerritoryMap map,Vector3 point)
    {
        if (Region(map) is not { } region || !Clearance(map,point,point)) return false;
        var top=new Vector3(point.X,region.SurfaceY,point.Z);
        var collision=map.Collision;
        var body=collision.Mover.Settings;
        float radius=MathF.Max(1f,body.Radius);
        return SurfaceClearance(map,top,top) &&
            SampleBody(collision.World,region,point,Probe.Opening,radius,body.LipHeight) &&
            SweptBodyClear(collision,point,top,radius,body.LipHeight,region);
    }

    internal static bool TryShore(TerritoryMap map,Vector3 swimmer,out Vector3 feet) =>
        RampStep(map,swimmer,false,out feet);

    internal static bool TrySwim(TerritoryMap map,Vector3 feet,out Vector3 swimmer) =>
        RampStep(map,feet,true,out swimmer);

    private static bool RampStep(TerritoryMap map,Vector3 start,bool enterWater,out Vector3 destination)
    {
        destination=default;
        if (Region(map) is not { } region || !region.Ramp(out var wet,out var dry) ||
            !(Vector3.DistanceSquared(start,enterWater ? dry : wet)<=.2f*.2f)) return false;
        var swimmer=enterWater ? wet : start;
        var feet=enterWater ? start : dry;
        var collision=map.Collision;
        var world=collision.World;
        var mover=collision.Mover;
        var body=mover.Settings;
        if (!SurfaceClearance(map,swimmer,wet) || !world.TryGetGround(feet.X,feet.Z,feet.Y+.02f,feet.Y-.02f,
            body.MinStandNormalY,out float h,out int triangle) || world.Pack.Materials[triangle]!=0x7004 ||
            !(h>region.SurfaceY+.02f && h<=region.SurfaceY+body.StepHeight)) return false;
        // Measure the reverse step from the actor's actual feet. Only the
        // outbound landing is projected onto the live ramp triangle.
        if (!enterWater) feet.Y=h;
        if (!(Vector3.DistanceSquared(feet,swimmer)<=1.2f*1.2f) ||
            !mover.CanStandAt(feet) || !mover.CanStandAt(swimmer) ||
            !SweptBodyClear(collision,swimmer,feet,body.Radius,body.StepHeight)) return false;
        destination=enterWater ? swimmer : feet;
        return true;
    }

    // Only the vertical transition may cross a reviewed horizontal sheet.
    // Check all three vertices so an inclined obstacle sharing a material
    // cannot disappear from the sweep. Other movement sees every solid face.
    private static bool CrossingSheet(CollisionWorld world,DiveRegion region,int t)
    {
        var v=world.Pack.Vertices;
        var material=world.Pack.Materials[t];
        var sheet=region.Identify(material,v[t*9+1]);
        return (sheet is Sheet.Top or Sheet.Shallow or Sheet.Deep) && FacesWater(world.NormalY(t),sheet) &&
            region.Identify(material,v[t*9+4])==sheet && region.Identify(material,v[t*9+7])==sheet;
    }

    // Continuous collision, including narrow obstacles between the shaft
    // samples. A swept axis-aligned box conservatively encloses the mover
    // above its usual foot lip. Intersect all separating-axis time intervals.
    private static bool SweptBodyClear(TerritoryCollision collision,Vector3 from,Vector3 to,
        float radius,float lip,DiveRegion? opening=null)
    {
        var world=collision.World;
        var settings=collision.Mover.Settings;
        var half=new Vector3(radius,(settings.Height-lip)*.5f,radius);
        var centre=from+Vector3.UnitY*(lip+half.Y);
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
            if (!world.IsSolid(t) || (opening!=null && CrossingSheet(world,opening,t))) continue;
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
