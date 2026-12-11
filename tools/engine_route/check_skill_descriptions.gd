extends SceneTree

const Presentation = preload("res://AbilityPresentation.gd")
var failures: Array[String] = []

func expect(description: String, required: String, excluded: String = "") -> void:
    if not required in description or (not excluded.is_empty() and excluded in description):
        failures.append("Expected [%s] without [%s] in [%s]" % [required,excluded,description])

func _initialize() -> void:
    var presenter = Presentation.new()
    var file = ProjectSettings.globalize_path("res://../../data/jobs/blackmage-v31.json")
    var definitions: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
    for ability in definitions.abilities:
        presenter.catalog[ability.id] = ability
    var ice: Dictionary = presenter.catalog["thm.blizzard"]
    expect(presenter.describe(ice,0,1),"180","→")
    expect(presenter.describe(ice,2,1),"198 → 216")
    expect(presenter.describe(ice,2,1,false),"198","→")
    expect(presenter.describe(ice,3,1),"216","→")
    var flare: Dictionary = presenter.catalog["blm.flare"]
    expect(presenter.describe(flare,0,50),"職業等級 58 起")
    expect(presenter.describe(flare,1,58),"職業等級 100 起","職業等級 58 起")
    expect(presenter.describe(flare,1,100),"獲得 3 星極魂","職業等級 100 起")
    var manafont: Dictionary = presenter.catalog["blm.manafont"]
    expect(presenter.describe(manafont,1,83),"冷卻 120 秒")
    expect(presenter.describe(manafont,1,84),"冷卻 100 秒")
    var despair: Dictionary = presenter.catalog["blm.despair"]
    expect(presenter.describe(despair,1,99),"基礎詠唱 2.0 秒")
    expect(presenter.describe(despair,1,100),"瞬發","基礎詠唱")
    var addle: Dictionary = presenter.catalog["caster.addle"]
    expect(presenter.describe(addle,1,97),"持續 10 秒")
    expect(presenter.describe(addle,1,98),"持續 15 秒")
    var swift: Dictionary = presenter.catalog["caster.swiftcast"]
    expect(presenter.describe(swift,1,93),"冷卻 60 秒")
    expect(presenter.describe(swift,1,94),"冷卻 40 秒")
    for id in ["caster.sleep","caster.lucid_dreaming","caster.surecast"]:
        expect(presenter.describe(presenter.catalog[id],1,100),"持續")
    for filename in ["marauder-starter.json","job-promotions.json"]:
        var job_data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file.get_base_dir().path_join(filename)))
        for ability in job_data.abilities:
            presenter.catalog[ability.id] = ability
    var path_description = presenter.describe(presenter.catalog["war.storm_path"],1,30,false)
    expect(path_description,"接續%s時" % presenter.catalog["mrd.maim"].name,"接續重劈時")
    expect(path_description,"恢復自身 250 HP")
    for message in failures:
        push_error(message)
    print("Skill descriptions: %d failures" % failures.size())
    quit(0 if failures.is_empty() else 1)
