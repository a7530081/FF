using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Server;

public sealed record Ride(int Id,string Name,int SeatCount,bool Flight,int GroundSpeedTier,int UnlockQuestId,int IconId);
public sealed record RideBook(IReadOnlyList<Ride> Mounts,int FlightQuest,int CallCast100ms=10);
public sealed record FieldSpecies(string Name,string RouteId,JsonElement Model,string Source,IReadOnlyList<int> NativeLevelRange);
public sealed record FieldPractice(double X,double Z,FieldSpecies Enemy);
public sealed record MountCall(int MountId,long StartedAt,long CompletesAt);
public sealed record HuntingGround(int Id,string CityId,string Name,double HalfWidth,string RouteId,string Species,JsonElement Model,
    IReadOnlyList<FieldSpecies>? Encounters = null,string? HordeRouteId = null,FieldPractice? Practice=null);
public sealed record RiderView(string Id,string Name,string Job,string Weapon,double X,double Z,double Altitude,double Heading,
    int MountId,string? Driver,int Seat,bool Boarding,bool Moving,JumpSnapshot? Jump=null,double Height=.5,CharacterAppearance? Appearance=null,
    IReadOnlyDictionary<string,string>? Equipment=null,IReadOnlyDictionary<string,string>? WornAppearances=null,MountCall? MountCall=null);
public sealed record FieldTargetInfo(string Id,string Name,int MaxHealth) { public int Health => MaxHealth; }
public sealed record FieldTarget(int Index,double X,double Z,bool Available,int SpeciesIndex,FieldTargetInfo? Preview,bool ManualOnly=false);
public sealed record FieldPack(double X,double Z,double Radius);
public sealed record FieldGroupMember(string Id,string Name,string NativeModelPath,int NativeMaterialVariant,double ModelScale,double X,double Z,int MaxHealth)
{ public int Health => MaxHealth; }
public sealed record FieldGroup(string EncounterId,IReadOnlyList<FieldGroupMember> Members);
public sealed record FieldView(int ZoneId,IReadOnlyList<RiderView> People,IReadOnlyList<FieldTarget> Targets,bool FlightUnlocked,
    bool AutoBattle,int? Contact,FieldPack? Pack,FieldGroup? Group,FlightProgress FlightProgress,long SnapshotTick=0);
public sealed record FieldNavigation(int HalfWidth,bool[] Walkable,double[] Heights)
{
    public int Cell(double x,double z) => ((int)Math.Round(z)+HalfWidth)*(HalfWidth*2+1)+(int)Math.Round(x)+HalfWidth;
}

public sealed class FieldTravel
{
    private sealed class Visitor(Career c,int zone)
    {
        public string Id = c.CharacterId, Name = c.DisplayName, Job = c.SelectedJobId, Weapon = c.Equipment.GetValueOrDefault("weapon") ?? "";
        public CharacterAppearance Appearance = c.Appearance;
        public IReadOnlyDictionary<string,string> Equipment=c.Equipment, WornAppearances=c.WornAppearances;
        public int Zone = zone, Mount, Seat;
        public string? Driver;
        public double X,Z=3,Altitude,Heading,Dx,Dz,Dy;
        public long InputUntil;
        public long? JumpStartedAt;
        public MountCall? MountCall;
        public bool Boarding,InBattle;
        public int? LastContact;
    }
    private readonly Dictionary<string,Visitor> visitors = [];
    private readonly Dictionary<(int,int),long> respawn = [];
    private static readonly (double X,double Z)[] Points = [(0,-2),(7,5),(-7,-6)];
    private static readonly FieldPack Pack = new(-6,2,2.4);
    public const int HordeContact = -1;
    public IReadOnlyDictionary<int,HuntingGround> Zones { get; }
    public RideBook Book { get; }
    /// <summary>Wind-current progress (shared with the seamless field world).</summary>
    public FieldFlight Flight => flight;
    private readonly Dictionary<int,Ride> rides;
    private readonly string navigationRoot;
    private readonly Dictionary<string,FieldGroup> groups;
    private readonly Dictionary<string,FieldTargetInfo> singleEnemies;
    private readonly Dictionary<int,FieldNavigation> navigation = [];
    private readonly Dictionary<int,double[]> nativeCenters = [];
    private readonly FieldFlight flight;
    public FieldTravel(IReadOnlyList<HuntingGround> zones,RideBook book,string navigationRoot,IReadOnlyList<EncounterSet> fieldRoutes,FieldFlight flight)
    {
        Zones=zones.ToDictionary(z=>z.Id);
        Book=book;
        this.flight=flight;
        this.navigationRoot=navigationRoot;
        singleEnemies=fieldRoutes.Where(route=>route.SceneKey=="field-hunt" && route.Stages[0].Enemies.Count==1)
            .ToDictionary(route=>route.Dungeon.Id,route=>
            {
                var enemy=route.Stages[0].Enemies[0];
                return new FieldTargetInfo(enemy.Id,enemy.Name,enemy.MaxHealth);
            });
        // Preview the actual first-wave roster. Compress its formation to fit the field encounter footprint.
        groups=fieldRoutes.Where(route=>route.SceneKey=="field-horde").ToDictionary(route=>route.Dungeon.Id,route=>
        {
            var wave=route.Stages[0];
            var extent=wave.Enemies.Max(e=>Math.Sqrt(e.Position.X*e.Position.X+e.Position.Z*e.Position.Z));
            var scale=Pack.Radius/Math.Max(1,extent);
            return new FieldGroup(wave.Id,wave.Enemies.Select(e=>new FieldGroupMember(e.Id,e.Name,e.NativeModelPath,
                e.NativeMaterialVariant,e.ModelScale,Pack.X+e.Position.X*scale,Pack.Z+e.Position.Z*scale,e.MaxHealth)).ToArray());
        });
        rides=book.Mounts.ToDictionary(r=>r.Id);
        if (book.CallCast100ms<=0 || rides.Values.Any(r=>r.SeatCount is <1 or >8 || r.GroundSpeedTier is <0 or >1)
            || Zones.Values.Any(z=>z.HalfWidth is <8 or >100)) throw new InvalidDataException("Invalid travel data.");
    }
    private static RuleException Deny(string message) => new("field-unavailable",message);
    private Visitor Get(string id) => visitors.TryGetValue(id,out var v) ? v : throw Deny("請先到野外。");
    public bool Present(string id) => visitors.ContainsKey(id);
    public FieldView? View(Career career,long tick)
    {
        if (!visitors.TryGetValue(career.CharacterId,out var me) || me.InBattle) return null;
        me.Name=career.DisplayName;
        me.Appearance=career.Appearance;
        me.Job=career.SelectedJobId;
        me.Equipment=career.Equipment;
        me.WornAppearances=career.WornAppearances;
        me.Weapon=career.Equipment.GetValueOrDefault("weapon") ?? "";
        var progress=flight.Progress(career,me.Zone);
        var people=visitors.Values.Where(v=>v.Zone==me.Zone && !v.InBattle).Select(v=>
        {
            var driver=v.Driver is { } d ? Get(d) : v;
            return new RiderView(v.Id,v.Name,v.Job,v.Weapon,driver.X,driver.Z,driver.Altitude,driver.Heading,
                driver.Mount,v.Driver,v.Seat,v.Boarding,Math.Abs(driver.Dx)+Math.Abs(driver.Dz)+Math.Abs(driver.Dy)>.01,
                FootJump.At(driver.JumpStartedAt,tick,driver.Mount),v.Appearance.Height,v.Appearance,v.Equipment,v.WornAppearances,v.MountCall);
        }).ToArray();
        return new(me.Zone,people,Enumerable.Range(0,TargetCount(me.Zone)).Select(i=>
            {var p=TargetPoint(me.Zone,i);return new FieldTarget(i,p.X,p.Z,respawn.GetValueOrDefault((me.Zone,i))<=tick,SpeciesAt(me.Zone,i),
                singleEnemies.GetValueOrDefault(HuntRoute(me.Zone,i)),i==Points.Length);}).ToArray(),
            progress.Unlocked,career.AutoBattle,Contact(me,tick),Zones[me.Zone].HordeRouteId==null?null:Pack,
            Zones[me.Zone].HordeRouteId is { } route?groups.GetValueOrDefault(route):null,progress,tick);
    }
    public void Enter(Career c,int zone)
    {
        if (!Zones.TryGetValue(zone,out var region) || c.ActiveRunId!=null) throw Deny("此時無法進入野外。");
        if (region.CityId!=c.OriginTownId && !c.MainScenario.CompletedQuestIds.Contains(65781))
            throw Deny("完成三城使節的主線後即可前往其他起始地區。");
        if(!navigation.ContainsKey(zone))
        {
            var path=Path.Combine(navigationRoot,zone.ToString(),"navigation.json");
            if(!File.Exists(path)) throw Deny("這個野外區域的本機地形尚未就緒。");
            var nav=JsonSerializer.Deserialize<FieldNavigation>(File.ReadAllText(path),Program.JsonOptions);
            if(nav==null || nav.HalfWidth<region.HalfWidth || nav.Walkable.Length!=Math.Pow(nav.HalfWidth*2+1,2) ||
                nav.Heights.Length!=nav.Walkable.Length) throw Deny("此地形的可行走範圍無法讀取。");
            navigation.Add(zone,nav);
        }
        Leave(c.CharacterId);
        visitors[c.CharacterId]=new(c,zone);
    }

    /// <summary>World position of a ground aether current of a territory (null when unknown or quest-bound).</summary>
    public double[]? GroundCurrentPosition(int territoryId,int currentId) => flight.GroundCurrent(territoryId,currentId)?.Position;

    public void RequireGroundCurrent(Career career,int currentId)
    {
        var visitor=Get(career.CharacterId);
        var point=flight.GroundCurrent(visitor.Zone,currentId)?.Position;
        if(point==null || visitor.InBattle || visitor.Mount!=0 || visitor.Driver!=null || career.ActiveRunId!=null)
            throw Deny("請徒步靠近當地的風脈泉。");
        if(!nativeCenters.TryGetValue(visitor.Zone,out var center))
        {
            using var region=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(navigationRoot,visitor.Zone.ToString(),"region.json")));
            center=region.RootElement.GetProperty("center").Deserialize<double[]>();
            if(center is not {Length:3}) throw new InvalidDataException("Invalid native field center.");
            nativeCenters.Add(visitor.Zone,center);
        }
        var nav=navigation[visitor.Zone];
        var y=nav.Heights[nav.Cell(visitor.X,visitor.Z)];
        // A short 3D interaction radius is the local game's interaction rule.
        if(Math.Pow(center[0]+visitor.X-point[0],2)+Math.Pow(center[1]+y-point[1],2)+Math.Pow(center[2]+visitor.Z-point[2],2)>9)
            throw Deny("請再靠近風脈泉。");
    }
    public void Leave(string id)
    {
        if (!visitors.TryGetValue(id,out var v)) return;
        Release(v);
        visitors.Remove(id);
    }
    private void Release(Visitor v)
    {
        v.MountCall=null;
        if (v.Driver is { } driver && visitors.TryGetValue(driver,out var d)) {v.X=d.X;v.Z=d.Z;}
        foreach(var p in visitors.Values.Where(p=>p.Driver==v.Id)) {p.X=v.X;p.Z=v.Z;p.Driver=null;p.Seat=0;}
        v.Driver=null;v.Seat=0;v.Mount=0;v.Boarding=false;v.Altitude=0;v.Dx=v.Dy=v.Dz=0;v.JumpStartedAt=null;
    }

    public void Jump(Career career,long tick,bool automaticTakeoff)
    {
        var visitor=Get(career.CharacterId);
        if(visitor.InBattle || visitor.Driver!=null) throw Deny("目前無法控制跳躍。");
        if(visitor.Altitude>0) return;
        var airborne=FootJump.Airborne(visitor.JumpStartedAt,tick,visitor.Mount);
        if(visitor.Mount!=0 && (airborne || automaticTakeoff) && rides[visitor.Mount].Flight && flight.Progress(career,visitor.Zone).Unlocked)
        {
            var height=FootJump.At(visitor.JumpStartedAt,tick,visitor.Mount)?.Height??0;
            visitor.JumpStartedAt=null;
            visitor.Altitude=Math.Max(.2,height);
            return;
        }
        if(airborne) throw new RuleException("already-airborne","請先落地。");
        visitor.MountCall=null;
        visitor.JumpStartedAt=tick;
    }
    public void Command(Career c,string kind,JsonElement args,long tick)
    {
        // A movement input already in flight can arrive just after the encounter starts.
        if(kind=="field-move" && c.ActiveRunId!=null && visitors.TryGetValue(c.CharacterId,out var moving) && moving.InBattle) return;
        if(c.ActiveRunId!=null) throw Deny("請先結束戰鬥。");
        if(kind=="field-enter"){Enter(c,args.OptionalId("zoneId")??0);return;}
        var v=Get(c.CharacterId);
        switch(kind)
        {
            case "field-leave": Leave(v.Id); break;
            case "field-mount":
                if(v.Driver!=null || v.Altitude>0 || FootJump.Airborne(v.JumpStartedAt,tick,v.Mount) || !rides.TryGetValue(args.OptionalId("mountId")??0,out var ride)
                   || !c.MainScenario.CompletedQuestIds.Contains(ride.UnlockQuestId)) throw Deny("此坐騎尚未解鎖，或目前無法換乘。");
                if(v.MountCall is {} pending)
                {
                    if(pending.MountId!=ride.Id) throw Deny("正在召喚其他坐騎。");
                    break;
                }
                if(v.Mount==ride.Id) break;
                if(v.Mount!=0) Release(v);
                // Installed TC Action 4 has Cast100ms=10. Walking continues during summoning.
                v.MountCall=new(ride.Id,tick,tick+Book.CallCast100ms*6L); break;
            case "field-dismount":
                v.MountCall=null;
                var vehicle=v.Driver is { } driver?Get(driver):v;
                if(v.Mount==0 && v.Driver==null) break;
                if(FootJump.Airborne(vehicle.JumpStartedAt,tick,vehicle.Mount)) throw Deny("請先安全落地。");
                if(vehicle.Altitude>.01) throw Deny("請先安全降落。");
                Release(v);break;
            case "field-boarding":
                if(v.Mount==0 || rides[v.Mount].SeatCount<2) throw Deny("這個坐騎沒有乘客座位。");
                v.Boarding=args.Boolean("open");break;
            case "field-board":
                if(FootJump.Airborne(v.JumpStartedAt,tick)) throw Deny("請先落地再搭乘。");
                var d=Get(args.RequiredString("driverId"));
                if(FootJump.Airborne(d.JumpStartedAt,tick,d.Mount)) throw Deny("請等坐騎落地再搭乘。");
                if(d==v || d.Zone!=v.Zone || d.InBattle || d.Driver!=null || d.Mount==0 || !d.Boarding || d.Altitude>.01 ||
                   v.Driver!=null || v.Mount!=0 || Math.Pow(d.X-v.X,2)+Math.Pow(d.Z-v.Z,2)>25) throw Deny("請走近已開放共乘的坐騎。");
                var seats=visitors.Values.Where(p=>p.Driver==d.Id).Select(p=>p.Seat).ToHashSet();
                var seat=Enumerable.Range(1,rides[d.Mount].SeatCount-1).FirstOrDefault(s=>!seats.Contains(s));
                if(seat==0) throw Deny("座位已滿。");
                v.MountCall=null;v.Driver=d.Id;v.Seat=seat;v.Dx=v.Dy=v.Dz=0;break;
            case "field-move":
                if(v.Driver!=null) throw Deny("只有駕駛能控制移動。");
                var y=Math.Clamp(args.Number("y"),-1,1);
                if(y>0 && (v.Altitude<=0 || v.Mount==0 || !rides[v.Mount].Flight || !flight.Progress(c,v.Zone).Unlocked))
                    throw Deny("請先在可飛行的區域起飛。");
                v.Dx=Math.Clamp(args.Number("x"),-1,1);v.Dz=Math.Clamp(args.Number("z"),-1,1);v.Dy=y;
                v.InputUntil=tick+24;break;
            default: throw Deny("未知的野外操作。");
        }
    }
    public void Tick(long tick)
    {
        foreach(var v in visitors.Values)
        {
            if(v.Driver!=null || v.InBattle) continue;
            if(v.MountCall is {} call && tick>=call.CompletesAt)
            {
                v.Mount=call.MountId;
                v.MountCall=null;
            }
            if(tick>v.InputUntil){v.Dx=v.Dy=v.Dz=0;continue;}
            var ride=rides.GetValueOrDefault(v.Mount);
            var speed=ride is null?3.7:v.Altitude>.01?9.0:6.0+1.5*ride.GroundSpeedTier;
            var length=Math.Max(1,Math.Sqrt(v.Dx*v.Dx+v.Dz*v.Dz+v.Dy*v.Dy));
            var bound=Zones[v.Zone].HalfWidth;
            var nx=Math.Clamp(v.X+v.Dx/length*speed/60,-bound,bound);
            var nz=Math.Clamp(v.Z+v.Dz/length*speed/60,-bound,bound);
            var nav=navigation[v.Zone];
            var previous=nav.Cell(v.X,v.Z);
            var next=nav.Cell(nx,nz);
            if(v.Altitude>.1 || nav.Walkable[next] && Math.Abs(nav.Heights[next]-nav.Heights[previous])<=1.6)
            {v.X=nx;v.Z=nz;}
            var groundSafe=nav.Walkable[nav.Cell(v.X,v.Z)];
            v.Altitude=Math.Clamp(v.Altitude+v.Dy/length*5/60,groundSafe?0:.2,12);
            if(Math.Abs(v.Dx)+Math.Abs(v.Dz)>.01) v.Heading=Math.Atan2(v.Dx,v.Dz);
        }
    }
    public string Hunt(string id,int index,long tick)
    {
        var v=Get(id);
        if(index<0 || index>=TargetCount(v.Zone) || v.Driver!=null || v.Altitude>.01 || v.InBattle || index==Points.Length && v.Mount!=0
            || respawn.GetValueOrDefault((v.Zone,index))>tick) throw Deny("現在無法與這隻敵人交戰。");
        var p=TargetPoint(v.Zone,index);
        if(Math.Pow(v.X-p.X,2)+Math.Pow(v.Z-p.Z,2)>36) throw Deny("請靠近目標。");
        return HuntRoute(v.Zone,index);
    }
    private int TargetCount(int zone) => Points.Length+(Zones[zone].Practice is null?0:1);
    private (double X,double Z) TargetPoint(int zone,int index) => index==Points.Length && Zones[zone].Practice is {} practice
        ? (practice.X,practice.Z) : Points[index];
    private string HuntRoute(int zone,int index) => index==Points.Length && Zones[zone].Practice is {} practice ? practice.Enemy.RouteId :
        Zones[zone].Encounters is { Count:>0 } species ? species[SpeciesAt(zone,index)].RouteId : Zones[zone].RouteId;
    private int SpeciesAt(int zone,int index) => index % Math.Max(1,Zones[zone].Encounters?.Count ?? 0);
    private int? Contact(Visitor v,long tick)
    {
        if(v.InBattle || v.Driver!=null || v.Mount!=0 || v.Altitude>.01) return null;
        bool Near(double x,double z,double radius) => Math.Pow(v.X-x,2)+Math.Pow(v.Z-z,2)<=radius*radius;
        if(v.LastContact is {} previous)
        {
            var p=previous==HordeContact?(Pack.X,Pack.Z):TargetPoint(v.Zone,previous);
            if(Near(p.Item1,p.Item2,3.5)) return null;
            v.LastContact=null;
        }
        if(Zones[v.Zone].HordeRouteId!=null && Near(Pack.X,Pack.Z,Pack.Radius)) return HordeContact;
        for(int i=0;i<Points.Length;i++)
            if(Near(Points[i].X,Points[i].Z,2.15) && respawn.GetValueOrDefault((v.Zone,i))<=tick) return i;
        return null;
    }
    public int RequireContact(string id,long tick) => Contact(Get(id),tick) ?? throw Deny("請走近野怪。");
    public void StartHunt(string id,int index,long tick)
    {
        var v=Get(id); Release(v);v.InBattle=true;v.LastContact=index;respawn[(v.Zone,index)]=tick+60*45;
    }
    public string Horde(string id)
    {
        var v=Get(id);
        if(v.InBattle || v.Mount!=0 || v.Driver!=null || v.Altitude>.01 || Zones[v.Zone].HordeRouteId is not { } route)
            throw Deny("請在自己所在的野外徒步發起怪潮。");
        return route;
    }
    public void StartHorde(string id)
    {
        var v=Get(id);
        Release(v);
        v.LastContact=HordeContact;
        v.InBattle=true;
    }
    public void ReturnFromHorde(Career career,string route)
    {
        if(!Present(career.CharacterId) && Zones.Values.FirstOrDefault(z=>z.HordeRouteId==route) is {} region)
            Enter(career,region.Id);
    }
    public void FinishHunt(string id) { if(visitors.TryGetValue(id,out var v)) v.InBattle=false; }
}
