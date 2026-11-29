"""Concept B (night cinematic) full sequences, rendered on the CPU with the proposed materials.

  blender --background --factory-startup --python design/arc-v4/render_b.py -- <mode> [option] [from to] [samples]

Modes
  journey [desktop|phone|both] [from to]   the scroll journey under the existing blue set -> work/journey-b/<device>/
  turntable [finish|all] [from to]         night-lit configurator turn, transparent        -> work/spin-b/<finish>/
  test                                     a few timed frames of each               -> design/concepts/renders/b-test/

Frames that already exist are skipped, so an interrupted run resumes where it stopped. Nothing in public/ is written.
"""
import math
import pathlib
import sys
import time

import bpy
from mathutils import Vector

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render_lib as R  # noqa: E402

# Import render_scene for its shots, chamber and frame plan without running any of its modes.
_argv = sys.argv
sys.argv = ['render_scene', '--', 'none']
import render_scene as RS  # noqa: E402
sys.argv = _argv

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['test']
MODE = ARGS[0]
OPT = ARGS[1] if len(ARGS) > 1 else None
RANGE = (int(ARGS[2]), int(ARGS[3])) if len(ARGS) > 3 else None
SAMPLES = int(ARGS[4]) if len(ARGS) > 4 else None

JOURNEY_OUT = R.ROOT / 'work' / 'journey-b'
SPIN_OUT = R.ROOT / 'work' / 'spin-b'
TEST_OUT = R.ROOT / 'design' / 'concepts' / 'renders' / 'b-test'

# ---------------------------------------------------------------- CPU only, proposed materials

_orig_set_finish = R.set_finish


def set_finish_proposed(name):
    _orig_set_finish(name)
    R.proposed_materials(name)


R.set_finish = set_finish_proposed


def force_cpu(scene):
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'NONE'
    scene.cycles.device = 'CPU'
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.denoising_use_gpu = False


_orig_render = R.render
TIMES = []


def render_cpu(path):
    force_cpu(bpy.context.scene)
    t = time.time()
    _orig_render(path)
    TIMES.append(time.time() - t)
    print(f'FRAME {pathlib.Path(path).name} {TIMES[-1]:.1f}s', flush=True)


R.render = render_cpu

# ---------------------------------------------------------------- journey


def run_journey(devices, rng, samples):
    RS.SEQ_OUT = JOURNEY_OUT
    RS.FORCE = rng  # with a range, only those frames; existing PNGs in it are re-rendered
    RS.SEQ_SAMPLES = samples or 96
    RS.run_sequence(devices)


# ---------------------------------------------------------------- night turntable

# Camera as in the shipped turntable; the rims are kept (rim 1) because the night look is built on them.
STAGE = dict(RS.STAGE, rim=1.0)


def night_stage():
    scene, pivot, size = R.open_model()
    rig = RS.link(bpy.data.objects.new('LightRig', None))
    lights = {}
    for name, sz, sy, power, color, loc in (
        # Warm low key from the front left, as in the concept B stills.
        ('Key', 0.35, None, 11, (1.0, 0.82, 0.66), (-0.3, -0.38, 0.28)),
        # Very low cool fill so the shadow side keeps a shape.
        ('Fill', 0.5, None, 1.4, (0.8, 0.88, 1.0), (0.4, -0.3, 0.02)),
        # Cobalt strip rims well behind the product, so they graze the silhouette; set beside it, they flooded
        # whichever side of the shell turned towards them.
        ('RimL', 0.03, 0.4, 2.2, R.srgb('#4a82ff'), (-0.2, 0.46, 0.1)),
        ('RimR', 0.03, 0.4, 2.2, R.srgb('#4a82ff'), (0.22, 0.44, 0.08)),
        # A thin slit overhead and a tall card behind the camera, so the titanium spine mirrors a stripe.
        ('Top', 0.04, 0.35, 2.4, (0.86, 0.9, 1.0), (0.02, 0.04, 0.4)),
        ('Card', 0.035, 0.3, 2.2, (0.9, 0.93, 1.0), (0.0, -0.45, 0.24)),
    ):
        ob = R.area_light(name, sz, power, color, loc, size_y=sy)
        ob.parent = rig
        lights[name] = (ob, power)
    R.world_color(R.srgb('#05070b'), 0.3)
    scene.view_settings.exposure = -0.2
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, RS.FLOOR_Z + 0.02))
    bpy.context.active_object.is_shadow_catcher = True
    cam = R.camera(lens=60)
    return scene, pivot, cam, rig, lights


def stage_cycles(scene, samples):
    R.cycles(scene, *RS.TURN_SIZE, samples=samples or 96, transparent=True)
    scene.cycles.seed = 0
    scene.render.image_settings.file_format = 'WEBP'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.quality = 88


def run_turntable(finishes, rng, samples, out_root=SPIN_OUT, frames=None):
    scene, pivot, cam, rig, lights = night_stage()
    stage_cycles(scene, samples)
    for fin in finishes:
        R.set_finish(fin)
        for f in frames if frames is not None else range(RS.TURN_FRAMES):
            if rng and not rng[0] <= f <= rng[1]:
                continue
            out = out_root / fin / f'{f:02d}.webp'
            if rng is None and frames is None and out.exists():
                continue
            s = dict(STAGE, yaw=RS.TURN_START + f / RS.TURN_FRAMES * math.tau, focus_t=0.0)
            RS.apply_shot(s, scene, pivot, cam, rig, lights, *RS.TURN_SIZE)
            R.render(out)


# ---------------------------------------------------------------- test


def run_test():
    run_turntable(['graphite'], None, None, TEST_OUT / 'spin', frames=[0, 24, 48, 72])
    turn_times = list(TIMES)
    # The journey needs a fresh scene: render its first chapter frame on each device.
    import json
    plan = json.loads(RS.PLAN.read_text())
    scene, pivot, cam, rig, lights = RS.setup_cinematic()
    R.cycles(scene, 1920, 1200, samples=96)
    scene.cycles.seed = 0
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    for dev in ('desktop', 'phone'):
        keys = RS.DESKTOP if dev == 'desktop' else RS.PHONE
        w, h = RS.SIZES[dev]
        f = 96
        RS.apply_shot(RS.shot_at_progress(keys, plan[dev]['progress'][f]), scene, pivot, cam, rig, lights, w, h)
        R.render(TEST_OUT / 'journey' / f'{dev}-{f:03d}.png')
    print('TURN_TIMES', [round(t, 1) for t in turn_times], flush=True)
    print('JOURNEY_TIMES', [round(t, 1) for t in TIMES[len(turn_times):]], flush=True)


if MODE == 'journey':
    run_journey(['desktop', 'phone'] if OPT in (None, 'both') else [OPT], RANGE, SAMPLES)
elif MODE == 'turntable':
    run_turntable(list(R.FINISHES) if OPT in (None, 'all') else [OPT], RANGE, SAMPLES)
elif MODE == 'test':
    run_test()
elif MODE == 'spintest':
    run_turntable([OPT or 'graphite'], None, None, TEST_OUT / 'spin', frames=[0, 24, 48, 72])
