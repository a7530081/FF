extends SceneTree

const Effects = preload("res://SpellEffects.gd")
var fx = Effects.new()
var camera = Camera3D.new()
var people = {"caster":Node3D.new(),"ally":Node3D.new()}
var captures: Array = []
var out_dir: String
var passed = true

func build_stage(project: String) -> Image:
    out_dir = project+"/evidence/client"
    var stage = Node3D.new()
    root.add_child(stage)
    var environment_node = WorldEnvironment.new()
    var environment = Environment.new()
    environment.background_mode = Environment.BG_COLOR
    environment.background_color = Color("101626")
    environment_node.environment = environment
    stage.add_child(environment_node)
    stage.add_child(camera)
    camera.position = Vector3(0,2.65,6.8)
    camera.look_at(Vector3(0,1.0,0))
    camera.current = true
    for actor in people.values(): stage.add_child(actor)
    people.caster.position.x = -1.8
    people.ally.position.x = 1.8
    stage.add_child(fx)
    fx.configure(project)
    fx.set_process(false)
    await RenderingServer.frame_post_draw
    return root.get_texture().get_image()

func capture(baseline: Image, school: String, phase: String, expected_x: float) -> void:
    await process_frame
    await RenderingServer.frame_post_draw
    var shot = root.get_texture().get_image()
    var center = camera.unproject_position(Vector3(expected_x,1.15,0))
    center *= Vector2(shot.get_size())/root.get_visible_rect().size
    var count = 0
    var central = 0
    for y in range(0,shot.get_height(),2):
        for x in range(0,shot.get_width(),2):
            var d = shot.get_pixel(x,y)-baseline.get_pixel(x,y)
            if maxf(absf(d.r),maxf(absf(d.g),absf(d.b))) < 0.035: continue
            count += 1
            if Vector2(x,y).distance_to(center) < shot.get_height()*0.27: central += 1
    var valid = count>=12 and central>=count*0.5
    passed = passed and valid
    var sample = {"school":school,"phase":phase,"visibleSamples":count,"nearAnchor":central,"passed":valid}
    if phase == "impact" or (school == "tomahawk" and phase == "release"):
        var file = "spell-"+school+"-"+phase+".png"
        shot.save_png(out_dir+"/"+file)
        sample["image"] = file
    captures.append(sample)
