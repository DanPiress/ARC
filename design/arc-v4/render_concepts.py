"""Design-exploration previews: proposed ARC materials and two lighting concepts, as single stills.

  blender --background --factory-startup --python design/arc-v4/render_concepts.py -- [shot ...]

Writes design/concepts/renders/<shot>.png. Renders on the CPU at preview quality (no full sequences, no GPU).
Material changes are applied in memory only; arc.blend is never saved.
"""
import math
import pathlib
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import render_lib as R  # noqa: E402

OUT = R.ROOT / "design" / "concepts" / "renders"
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
W, H, SPP = 1400, 934, 56


def cpu_cycles(scene, transparent=False):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = SPP
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.resolution_x = W
    scene.render.resolution_y = H
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = transparent
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"


def bsdf(name):
    return bpy.data.materials[name].node_tree.nodes["Principled BSDF"]


proposed_materials = R.proposed_materials  # shared with render_b.py, the concept B sequences


def floor(z, color, rough):
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, z))
    f = bpy.context.active_object
    m = bpy.data.materials.new("Floor")
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*R.srgb(color), 1)
    p.inputs["Roughness"].default_value = rough
    f.data.materials.append(m)
    return f


def light_studio_current(size):
    R.world_color(R.srgb("#b4b7bb"), 0.35)
    floor(-size.z / 2 - 0.03, "#9a9da2", 0.8)
    R.area_light("Key", 0.9, 55, (1, 1, 1), (-0.45, -0.5, 0.55))
    R.area_light("Fill", 1.2, 12, (1, 1, 1), (0.6, -0.4, 0.15))
    R.area_light("RimL", 0.25, 30, (1, 1, 1), (-0.5, 0.45, 0.25), size_y=1.0)
    R.area_light("RimR", 0.25, 30, (1, 1, 1), (0.5, 0.45, 0.25), size_y=1.0)
    R.area_light("Top", 1.0, 15, (1, 1, 1), (0, 0.1, 0.8))


def light_concept_a(size):
    """Studio precision: pale aluminium cyclorama, one big overhead softbox, two tall strip rims, a satin floor."""
    # A dim world so the bright backdrop doesn't wash every surface grey; the camera still sees it as a pale sweep.
    R.world_color(R.srgb("#dfe2e5"), 0.16)
    bg = bpy.context.scene.world.node_tree
    lp = bg.nodes.new("ShaderNodeLightPath")
    mix = bg.nodes.new("ShaderNodeMixShader")
    cam_bg = bg.nodes.new("ShaderNodeBackground")
    cam_bg.inputs["Color"].default_value = (*R.srgb("#e2e4e7"), 1)
    cam_bg.inputs["Strength"].default_value = 2.4
    out = bg.nodes["World Output"]
    old = out.inputs["Surface"].links[0].from_node
    bg.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    bg.links.new(old.outputs[0], mix.inputs[1])
    bg.links.new(cam_bg.outputs[0], mix.inputs[2])
    bg.links.new(mix.outputs[0], out.inputs["Surface"])
    # The floor bounces light and catches the shadow but is hidden from the camera, so there is no horizon line.
    f = floor(-size.z / 2 - 0.035, "#c9cdd1", 0.32)
    f.visible_camera = False
    # The dark product gets far less light than the backdrop, as in a real black-on-white product shoot.
    R.area_light("Softbox", 1.2, 26, (1.0, 0.985, 0.96), (-0.25, -0.2, 0.95), size_y=0.8)
    R.area_light("StripL", 0.08, 40, (0.94, 0.97, 1.0), (-0.62, 0.25, 0.3), size_y=1.4)
    R.area_light("StripR", 0.08, 40, (0.94, 0.97, 1.0), (0.62, 0.3, 0.3), size_y=1.4)
    R.area_light("Key", 0.5, 14, (1.0, 0.97, 0.93), (-0.55, -0.55, 0.3))
    # Negative fill: black flags either side, so the graphite keeps its depth and the edges read as lines.
    for x in (-0.9, 0.9):
        bpy.ops.mesh.primitive_plane_add(size=2.2, location=(x, -0.3, 0.1), rotation=(0, math.pi / 2, 0))
        flag = bpy.context.active_object
        fm = bpy.data.materials.new("Flag")
        fm.use_nodes = True
        fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.002, 0.002, 0.002, 1)
        fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
        flag.data.materials.append(fm)
        flag.visible_camera = False


def light_concept_b(size):
    """Night: near-black stage, cold blue strip rims behind, one warm low key, a polished dark floor."""
    R.world_color(R.srgb("#05070b"), 0.4)
    floor(-size.z / 2 - 0.035, "#0b0e13", 0.16)
    R.area_light("RimBlueL", 0.08, 55, (0.36, 0.55, 1.0), (-0.55, 0.45, 0.22), size_y=1.2)
    R.area_light("RimBlueR", 0.08, 55, (0.36, 0.55, 1.0), (0.55, 0.5, 0.22), size_y=1.2)
    R.area_light("KeyWarm", 0.7, 28, (1.0, 0.78, 0.6), (-0.55, -0.45, 0.28))
    R.area_light("TopSlit", 0.06, 16, (0.85, 0.9, 1.0), (0.05, 0.05, 0.8), size_y=0.9)
    # A tall card above and behind the camera, so the titanium spine mirrors a stripe of light and reads as metal.
    R.area_light("SpineCard", 0.05, 10, (0.9, 0.93, 1.0), (0.0, -0.75, 0.42), size_y=0.6)


VIEWS = {
    "threeq": dict(yaw=0.55, tilt=0.18, az=0.0, el=0.22, dist=0.62),
    "front": dict(yaw=0.12, tilt=0.08, az=0.0, el=0.12, dist=0.58),
}

SHOTS = {
    # name: (materials, lighting, finish, view)
    "00-current-studio-graphite": ("current", "current", "graphite", "threeq"),
    "01-proposed-studio-graphite": ("proposed", "current", "graphite", "threeq"),
    "02-conceptA-graphite": ("proposed", "a", "graphite", "threeq"),
    "03-conceptA-silver": ("proposed", "a", "silver", "front"),
    "04-conceptB-graphite": ("proposed", "b", "graphite", "threeq"),
    "05-conceptB-ember": ("proposed", "b", "ember", "front"),
    "06-detail-proposed": ("proposed", "b", "graphite", "detail"),
}

wanted = args or list(SHOTS)
for name in wanted:
    mats, light, finish, view = SHOTS[name]
    scene, pivot, size = R.open_model()
    R.set_finish(finish)
    if mats == "proposed":
        proposed_materials(finish)
    cpu_cycles(scene)
    {"current": light_studio_current, "a": light_concept_a, "b": light_concept_b}[light](size)
    cam = R.camera(lens=85)
    if view == "detail":
        pivot.rotation_euler = (0.3, 0, 0.15)
        bpy.context.view_layer.update()
        cam.data.lens = 100
        R.place_camera(cam, R.obj_centre("leftStick_cap"), 0.2, -0.35, 0.42)
    else:
        v = VIEWS[view]
        pivot.rotation_euler = (v["tilt"], 0, v["yaw"])
        bpy.context.view_layer.update()
        R.place_camera(cam, Vector((0, 0, 0)), v["dist"], v["az"], v["el"])
    R.render(OUT / f"{name}.png")
    print("RENDERED", name, flush=True)
