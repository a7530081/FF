extends Node3D

const CARD_SHADER = preload("SpellCard.gdshader")
const PALETTES = {
    "fire": [Color("ff582c"), Color("fff1ad")],
    "ice": [Color("24beff"), Color("d7fbff")],
    "thunder": [Color("9f70ff"), Color("f0daff")],
    "poison": [Color("85d746"), Color("c7ec93")],
}

var phase: String
var element: String
var age: float
var lifetime: float
var origin: Vector3
var destination: Vector3
var tracked_actor: Node3D
var cards: Array[MeshInstance3D] = []
var pieces: Array[MeshInstance3D] = []
var piece_material: StandardMaterial3D
var light: OmniLight3D

func setup(kind: String, school: String, start: Vector3, end: Vector3, seconds: float,
        initial_age: float, textures: Dictionary, quad: QuadMesh, shard: CylinderMesh) -> void:
    phase = kind
    element = school
    origin = start
    destination = end
    age = initial_age
    lifetime = seconds
    var palette: Array = PALETTES[element]
    _card(textures.glow, quad)
    _card(textures.detail, quad)
    var particle_count = 10 if phase == "impact" else 6
    for index in range(particle_count):
        _card(textures.spark, quad)
    if (phase == "impact" and element != "poison") or (phase == "release" and element != "fire"):
        piece_material = StandardMaterial3D.new()
        piece_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
        piece_material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
        piece_material.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
        for index in range(7 if phase == "impact" else 4):
            var piece = MeshInstance3D.new()
            piece.mesh = shard
            piece.material_override = piece_material
            piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
            add_child(piece)
            pieces.append(piece)
    if phase == "impact":
        light = OmniLight3D.new()
        light.light_color = palette[0]
        light.omni_range = 4.0
        add_child(light)
    draw_frame()

func _card(source: Dictionary, quad: QuadMesh) -> void:
    var material = ShaderMaterial.new()
    material.shader = CARD_SHADER
    material.set_shader_parameter("sprite_map", source.texture)
    material.set_shader_parameter("alpha_mask", source.mask)
    var mesh = MeshInstance3D.new()
    mesh.mesh = quad
    mesh.material_override = material
    mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    # The billboard is expanded in the vertex shader.
    mesh.extra_cull_margin = 3.0
    add_child(mesh)
    cards.append(mesh)

func _draw_card(index: int, offset: Vector3, size: Vector2, color: Color, opacity: float, angle: float = 0.0) -> void:
    var card = cards[index]
    card.position = offset
    var material = card.material_override as ShaderMaterial
    material.set_shader_parameter("card_size", size)
    material.set_shader_parameter("angle", angle)
    material.set_shader_parameter("tint", Color(color.r, color.g, color.b, clampf(opacity, 0.0, 1.0)))

func draw_frame() -> void:
    var fraction = clampf(age / lifetime, 0.0, 1.0)
    var palette: Array = PALETTES[element]
    var color: Color = palette[0]
    var hot: Color = palette[1]
    match phase:
        "charge":
            var lift = 0.48 + 0.25 * fraction
            var orbit = lerpf(0.9, 0.45, fraction)
            var pulse = 0.78 + 0.22 * sin(age * 13.0)
            position = tracked_actor.position + Vector3.UP * 0.8 if is_instance_valid(tracked_actor) else origin
            _draw_card(0, Vector3.UP * lift, Vector2.ONE * (1.2 + fraction * 0.65), color, 0.7 * pulse)
            _draw_card(1, Vector3.UP * lift, Vector2.ONE * 0.64, hot, 0.75, age * 1.6)
            for index in range(2, cards.size()):
                var angle = float(index - 2) * TAU / float(cards.size() - 2) + age * 5.0
                var point = Vector3(cos(angle) * orbit, lift + sin(angle * 2.0) * 0.26, sin(angle) * orbit)
                _draw_card(index, point, Vector2.ONE * 0.29, hot, pulse, -angle)
        "release":
            position = _flight_point(fraction)
            var tail = origin - destination
            _draw_card(0, Vector3.ZERO, Vector2.ONE * 1.38, color, 0.95)
            _draw_card(1, Vector3.ZERO, Vector2.ONE * 0.75, hot, 1.0, age * 8.0)
            for index in range(2, cards.size()):
                var lag = float(index - 1) * 0.065
                var offset = _flight_point(maxf(fraction - lag, 0.0)) - position
                offset.y += sin(age * 15.0 + index) * lag
                _draw_card(index, offset, Vector2.ONE * (0.88 - lag), color.lerp(hot, 0.4), 0.9 - lag, float(index))
            if not pieces.is_empty():
                piece_material.albedo_color = Color(hot.r, hot.g, hot.b, 0.85)
                for index in range(pieces.size()):
                    var first = _flight_point(maxf(fraction - 0.07 * (index + 1), 0.0)) - position
                    var second = _flight_point(maxf(fraction - 0.07 * index, 0.0)) - position
                    if element == "thunder":
                        first.y += sin(index * 2.4 + age * 21.0) * 0.35
                        second.y += sin((index - 1) * 2.4 + age * 21.0) * 0.35
                    elif tail.length_squared() < 0.001:
                        first.y += 0.2
                    _draw_piece(index, first, second, 0.16 if element == "ice" else 0.065)
        "impact":
            position = destination
            var spread = 1.0 - pow(1.0 - fraction, 3.0)
            var fade = pow(1.0 - fraction, 1.25)
            var bloom = 2.6 if element == "fire" else 1.9
            _draw_card(0, Vector3.ZERO, Vector2.ONE * (bloom + 2.5 * spread), color, minf(1.0, fade * 1.3))
            var main_scale = Vector2(1.7,2.2) if element == "fire" else Vector2.ONE
            _draw_card(1, Vector3.UP * spread * 0.38, main_scale * (1.0 + 1.35 * spread), hot, fade, age * 1.7)
            light.light_energy = 3.0 * fade * fade
            for index in range(2, cards.size()):
                var angle = float(index) * 2.399963
                var point = Vector3(cos(angle), 0.35 + 0.16 * (index % 5), sin(angle)) * (0.3 + 1.7 * spread)
                _draw_card(index, point, Vector2.ONE * lerpf(0.61, 0.31, spread), color.lerp(hot, 0.56), fade, angle + age * 3.0)
            if pieces.is_empty(): return
            if element == "thunder":
                _draw_strike(hot,fade)
                return
            piece_material.albedo_color = Color(hot.r, hot.g, hot.b, fade * 0.78)
            for index in range(pieces.size()):
                var angle = index * TAU / pieces.size()
                var direction = Vector3(cos(angle), 0.35 + (index % 3) * 0.38, sin(angle))
                var tip = direction * (0.45 + 1.35 * spread)
                var root_point = tip * 0.64
                _draw_piece(index, root_point, tip, (0.23 if element == "ice" else 0.075) * sqrt(fade))

func _draw_strike(color: Color,fade: float) -> void:
    var bolt_fade = fade * clampf(1.0-age*2.7,0.0,1.0)
    piece_material.albedo_color = Color(color.r,color.g,color.b,bolt_fade)
    var from = Vector3.ZERO
    for index in range(pieces.size()):
        var step = float(index+1)
        var to = Vector3(sin(step*2.8+age*18.0)*0.36,step*0.59,cos(step*2.3)*0.24)
        _draw_piece(index,from,to,0.13 * sqrt(bolt_fade))
        from = to

func _flight_point(fraction: float) -> Vector3:
    return origin.lerp(destination, fraction) + Vector3.UP * sin(fraction * PI) * (0.9 if element == "fire" else 0.38)

func _draw_piece(index: int, first: Vector3, last: Vector3, width: float) -> void:
    var direction = last - first
    var piece = pieces[index]
    piece.visible = direction.length_squared() > 0.0001
    if not piece.visible: return
    var axis = direction.normalized()
    var side = Vector3.FORWARD.cross(axis).normalized() if absf(axis.z) < 0.95 else Vector3.RIGHT.cross(axis).normalized()
    var basis = Basis(side * width, direction, side.cross(axis) * width)
    piece.transform = Transform3D(basis, (first + last) * 0.5)
