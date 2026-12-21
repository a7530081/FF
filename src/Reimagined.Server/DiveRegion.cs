using System.Numerics;
using Reimagined.Geometry;
using Reimagined.Combat;

namespace Reimagined.Server;

// Local survey bounds in the converted TC packs. A MapRange names a place.
// Neither that volume nor the projected water board proves a swimmable column.
internal sealed class DiveRegion
{
    internal static readonly DiveRegion Ruby = new(613, "e3f1", "bg/ex2/02_est_e3/fld/e3f1",
        0xbc0d, 0f, -20f, -210f);
    private static readonly DiveRegion Spring = new(957, "m5f1", "bg/ex4/02_mid_m5/fld/m5f1",
        0x40bc0d, 0f, -20.300f, -70f);
    private static readonly DiveRegion Island = new(813, "n4f1", "bg/ex3/01_nvt_n4/fld/n4f1",
        0xbc0d, -1.374393f, -21.974394f, -55f);

    internal static DiveRegion? Find(int territory) => territory switch
    {
        613 => Ruby,
        957 => Spring,
        813 => Island,
        _ => null
    };

    private readonly string bgName, bgPath;
    private readonly ulong surfaceMaterial;
    internal readonly float SurfaceY, DeepY, FloorLimit;
    internal readonly int Territory;

    private DiveRegion(int territory, string name, string path, ulong material, float surface, float deep, float floor)
    {
        Territory=territory;
        bgName=name;
        bgPath=path;
        surfaceMaterial=material;
        SurfaceY=surface;
        DeepY=deep;
        FloorLimit=floor;
    }

    internal bool Matches(TerritoryMap map) => map.Kind=="field" && map.TerritoryId==Territory &&
        map.BgName==bgName && map.BgPath==bgPath;

    // Project the marker's two horizontal axes onto XZ. Board Y is a
    // reference elevation, not a floor. The box heights are checked separately.
    private readonly struct Footprint
    {
        private readonly Vector2 centre, axis, half;
        internal Footprint(float x,float z,float halfX,float halfZ,float yaw)
        {
            centre=new(x,z);
            half=new(halfX,halfZ);
            axis=new(MathF.Cos(yaw),-MathF.Sin(yaw));
        }
        internal bool Contains(Vector3 p)
        {
            var d=new Vector2(p.X,p.Z)-centre;
            return MathF.Abs(Vector2.Dot(d,axis))<=half.X &&
                MathF.Abs(d.Y*axis.X-d.X*axis.Y)<=half.Y;
        }
    }

    // scene/markers.json: m5f1 8999576 and 8947128; n4f1 7989545 and 7993336.
    private static readonly Footprint SpringMap = new(156.0501f,160.295f,113f,75f,.2617994f);
    private static readonly Footprint SpringBoard = new(156.333f,158.4122f,100f,51.76127f,.26808208f);
    private static readonly Footprint IslandMap = new(-681.2518f,766.6641f,93.56805f,69.52438f,-.6224487f);
    private static readonly Footprint IslandBoard = new(-419.6654f,592.5906f,591.1654f,417.0906f,0f);
    private static readonly Footprint IslandSea = new(-566.0905f,759.994f,128.3501f,179.6907f,-.18717888f);

    internal bool Contains(Vector3 p)
    {
        if (this==Ruby)
        {
            // MapRange 7022435 around TC 6830086. Water board 6941341.
            float x=p.X+227.1765f, z=p.Z-206.726f;
            return x*x+z*z<=41.68636f*41.68636f && Math.Abs(p.Y+161.7693f)<=48.22922f;
        }
        // Local caps around 8952282..84 and 8260365..67, including the
        // surveyed offshore shaft at (-645,730). Keep the dry return NPCs
        // in these same MapRanges outside the underwater movement gate.
        if (!(p.Y>=FloorLimit && p.Y<=DeepY-1.9f)) return false;
        if (this==Spring)
            return p.X is >=146f and <=196f && p.Z is >=126f and <=149f &&
                MathF.Abs(p.Y+.2932014f)<=100f && SpringMap.Contains(p) && SpringBoard.Contains(p);
        // n4f1 7950477 and 7950474. Only extend the two approach lanes,
        // never the entire rectangle spanning both underwater contacts.
        static bool Lane(Vector3 point,Vector2 start,Vector2 end)
        {
            var offset=new Vector2(point.X,point.Z)-start;
            var edge=end-start;
            float t=Math.Clamp(Vector2.Dot(offset,edge)/edge.LengthSquared(),0f,1f);
            return (offset-t*edge).LengthSquared()<=16f;
        }
        return this==Island && ((p.X is >= -670f and <= -623f && p.Z is >=723f and <=760f) ||
            Lane(p,new(-628,750),new(-606.4553f,768.6754f)) ||
            Lane(p,new(-655.5f,741.25f),new(-687.8006f,729.3782f))) &&
            MathF.Abs(p.Y-27.72881f)<=83.74053f && IslandMap.Contains(p) && IslandBoard.Contains(p);
    }

    // TC 68020 only. Keep the measured underwater route separate from Contains:
    // a walk in either village must never require a diving session. The route's
    // projected footprint lies on water board 6941341 and inside MapRange 6972132.
    private static readonly Footprint RubyBoard = new(-153.4392f,0f,646.5608f,1000f,0f);
    internal static readonly Vector3 Lesson = new(306.7626f,-115.517f,-332.4265f); // 6841288
    private static readonly Vector3 Rise = new(Lesson.X,-78f,Lesson.Z);
    internal static readonly Vector3 UpperSea = new(19.73443f,-120.6992f,-180.5364f); // 7010179
    internal static readonly Vector3 LowerSea = new(46.56159f,-178.3859f,-172.2894f); // 6904135
    internal static readonly Vector3 SorobanSea = new(308.9224f,-103.0847f,-331.1247f); // 6903734
    internal static readonly Vector3 UpperDoor = new(-5.281f,-147.008f,-155.37f); // 7010177
    internal static readonly Vector3 SorobanDoor = new(322.373f,-117.657f,-313.739f); // 6903732

    internal bool ContainsLoan(Vector3 p)
    {
        // A local 12 m margin permits steering around the surveyed polyline.
        // Every step must still pass the live water, support and wall tests.
        if (this!=Ruby || !(p.Y>=FloorLimit && p.Y<=DeepY-1.9f) || !RubyBoard.Contains(p)) return false;
        static bool Near(Vector3 p,Vector3 a,Vector3 b)
        {
            var edge=b-a;
            float t=Math.Clamp(Vector3.Dot(p-a,edge)/edge.LengthSquared(),0f,1f);
            return Vector3.DistanceSquared(p,a+t*edge)<=12f*12f;
        }
        return Near(p,Lesson,Rise) || Near(p,Rise,UpperSea) || Near(p,UpperSea,UpperDoor) ||
            Near(p,UpperSea,LowerSea) || Near(p,Lesson,SorobanDoor) || Near(p,SorobanSea,SorobanDoor);
    }

    // Separate surveyed surface corridors. The island route goes east
    // through MapRange 7984363 before turning to the foot of the stairs.
    internal bool ContainsSurface(Vector3 p)
    {
        if (!(MathF.Abs(p.Y-SurfaceY)<=.001f)) return false;
        if (this==Spring)
            return p.X is >=146f and <=252f && p.Z is >=126f and <=152f &&
                SpringMap.Contains(p) && SpringBoard.Contains(p);
        return this==Island && IslandSea.Contains(p) && IslandBoard.Contains(p) &&
            ((p.X is >= -652f and <= -568f && p.Z is >=724f and <=742f) ||
             (p.X is >= -579f and <= -568f && p.Z is >=730f and <=806f));
    }

    // Measured ramp triangles m5f1 134650 and n4f1 62122. Requery the
    // actual height and standability before either direction of the step.
    internal bool Ramp(out Vector3 water,out Vector3 land)
    {
        if (this==Spring)
        {
            water=new(250.70f,SurfaceY,149.50f);
            land=new(250.92f,.191843f,150.41f);
            return true;
        }
        if (this==Island)
        {
            water=new(-573.87f,SurfaceY,804f);
            land=new(-574.64f,-1.295942f,804.73f);
            return true;
        }
        water=land=default;
        return false;
    }

    [Flags]
    internal enum Sheet { None=0, Top=1, Shallow=2, Deep=4, CoveredShallow=8, CoveredDeep=16 }

    internal Sheet Identify(ulong material,float y)
    {
        if (material==surfaceMaterial && MathF.Abs(y-SurfaceY)<.02f) return Sheet.Top;
        if (MathF.Abs(y-(SurfaceY-.6f))<.02f)
        {
            if (material==0xa06400) return Sheet.Shallow;
            if (this!=Ruby && material==0x606400) return Sheet.CoveredShallow;
        }
        if (MathF.Abs(y-DeepY)<.02f)
        {
            if (material==0x1202400) return Sheet.Deep;
            if (this==Island && material==0x2000) return Sheet.CoveredDeep;
        }
        return Sheet.None;
    }

    // On n4f1 the two pairs change together near X=-645, Z=737. Never
    // combine one half of an offshore pair with one half of the island pair.
    internal static bool Complete(Sheet found,bool opening)
    {
        const Sheet sea=Sheet.Top|Sheet.Shallow|Sheet.Deep;
        const Sheet island=Sheet.Top|Sheet.CoveredShallow|Sheet.CoveredDeep;
        return (found & sea)==sea || (!opening && (found & island)==island);
    }
}
