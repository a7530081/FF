extends RefCounted

# Geometry for the AVFX particle types that are not a camera quad or an embedded model:
# Polyline, Line, Laser, Disc, Decal and DecalRing. Counts, widths, lengths, radii, angles
# and colours are read from the particle's source Data block. The source file does not
# describe how the game turns those numbers into vertices, so the following are inferred:
#   Polyline  a ribbon through the positions the particle held over its last `Len` frames,
#             begin = newest point, turned towards the camera.
#   Line      a one-pixel segment of `Len` along the particle's local +Z.
#   Laser     two crossed strips of `Len` x `Wdt` along the particle's local +Z.
#   Disc      a flat ring in local XZ; `R` is the outer radius and `W` the ring width inwards
#             (83 of 94 library discs use R = W = 1, the rest W <= R). The plane follows from the data:
#             discs on a world rotation base carry no rotation (ground rings), discs on a camera
#             rotation base carry X = 90 degrees, which only faces the viewer if the ring starts in XZ.
#   Decal     a flat panel on the ground plane under its bind point, not projected on terrain.
#   DecalRing a flat ring of outer diameter 1 and width `WID` of the radius.
const Skill = preload("NativeSkillVisual.gd")
const SHAPES = [3,4,6,10,11,12]
const UNTEXTURED = [3,6,12]

static func scalar(curves: Dictionary,tag: String,frame: float,fallback: float) -> float:
    return Skill._channel(curves.get(tag,[]),frame,2,fallback)

static func colour(curves: Dictionary,tag: String,frame: float) -> Color:
    var c: Dictionary=curves.get(tag,{})
    var rgb: Array=c.get("RGB",[])
    var out=Color(Skill._channel(rgb,frame,0,1),Skill._channel(rgb,frame,1,1),Skill._channel(rgb,frame,2,1),Skill._channel(c.get("A",[]),frame,2,1))
    out.r*=Skill._channel(c.get("SclR",[]),frame,2,1)
    out.g*=Skill._channel(c.get("SclG",[]),frame,2,1)
    out.b*=Skill._channel(c.get("SclB",[]),frame,2,1)
    out.a*=Skill._channel(c.get("SclA",[]),frame,2,1)
    var bright=Skill._channel(c.get("Bri",[]),frame,2,1)
    return Color(out.r*bright,out.g*bright,out.b*bright,out.a)

static func three(begin,centre,end,f: float):
    return lerp(begin,centre,f*2.0) if f<0.5 else lerp(centre,end,(f-0.5)*2.0)

# points: newest first, in the mesh node's local space. eye: camera position in the same space.
static func ribbon(mesh: ImmediateMesh,points: PackedVector3Array,eye: Vector3,width: float,widths: Vector3,colours: Array) -> bool:
    mesh.clear_surfaces()
    var count=points.size()
    if count<2 or points[0].distance_to(points[count-1])<0.001: return false
    mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
    var side=Vector3.RIGHT
    for i in count:
        var f=float(i)/float(count-1)
        var along=points[mini(i+1,count-1)]-points[maxi(i-1,0)]
        var turned=along.cross(eye-points[i])
        if turned.length_squared()>0.0000001: side=turned.normalized()
        var half=width*float(three(widths.x,widths.y,widths.z,f))*0.5
        var tint: Color=three(colours[0],colours[1],colours[2],f)
        mesh.surface_set_color(tint)
        mesh.surface_set_uv(Vector2(f,0))
        mesh.surface_add_vertex(points[i]-side*half)
        mesh.surface_set_color(tint)
        mesh.surface_set_uv(Vector2(f,1))
        mesh.surface_add_vertex(points[i]+side*half)
    mesh.surface_end()
    return true

static func line(mesh: ImmediateMesh,length: float,begin: Color,end: Color) -> bool:
    mesh.clear_surfaces()
    if absf(length)<0.0001: return false
    mesh.surface_begin(Mesh.PRIMITIVE_LINES)
    mesh.surface_set_color(begin)
    mesh.surface_set_uv(Vector2(0,0.5))
    mesh.surface_add_vertex(Vector3.ZERO)
    mesh.surface_set_color(end)
    mesh.surface_set_uv(Vector2(1,0.5))
    mesh.surface_add_vertex(Vector3(0,0,length))
    mesh.surface_end()
    return true

static func laser(mesh: ImmediateMesh,length: float,width: float) -> bool:
    mesh.clear_surfaces()
    if absf(length)<0.0001 or absf(width)<0.0001: return false
    mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
    for side in [Vector3.RIGHT,Vector3.UP]:
        var half: Vector3=side*width*0.5
        var corners=[[-half,Vector2(0,0)],[half,Vector2(0,1)],[half+Vector3(0,0,length),Vector2(1,1)],
            [-half,Vector2(0,0)],[half+Vector3(0,0,length),Vector2(1,1)],[-half+Vector3(0,0,length),Vector2(1,0)]]
        for corner in corners:
            mesh.surface_set_color(Color.WHITE)
            mesh.surface_set_uv(corner[1])
            mesh.surface_add_vertex(corner[0])
    mesh.surface_end()
    return true

# A flat ring in XZ. Radii and widths run from the start of the sweep to its end.
static func ring(mesh: ImmediateMesh,segments: int,angle: float,radius: Vector2,width: Vector2,inner: Color,outer: Color) -> bool:
    mesh.clear_surfaces()
    segments=clampi(segments,3,96)
    if absf(angle)<0.0001: return false
    mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
    for i in segments+1:
        var f=float(i)/float(segments)
        var reach=lerpf(radius.x,radius.y,f)
        var hole=maxf(reach-lerpf(width.x,width.y,f),0.0)
        var around=Vector3(sin(angle*f),0,cos(angle*f))
        mesh.surface_set_color(inner)
        mesh.surface_set_uv(Vector2(0,f))
        mesh.surface_add_vertex(around*hole)
        mesh.surface_set_color(outer)
        mesh.surface_set_uv(Vector2(1,f))
        mesh.surface_add_vertex(around*reach)
    mesh.surface_end()
    return true

static func panel(mesh: ImmediateMesh) -> void:
    mesh.clear_surfaces()
    mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
    for corner in [Vector2(0,0),Vector2(1,0),Vector2(1,1),Vector2(0,0),Vector2(1,1),Vector2(0,1)]:
        mesh.surface_set_color(Color.WHITE)
        mesh.surface_set_uv(corner)
        mesh.surface_add_vertex(Vector3(corner.x-0.5,0,corner.y-0.5))
    mesh.surface_end()
