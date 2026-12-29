"""Render selected views from the generated blend without rebuilding it.

blender --background Lakefront_Home.blend --python scripts/render_views.py
Optional: -- --only kitchen --quick --samples 128
"""
import bpy, sys
from pathlib import Path

root = Path(bpy.data.filepath).parent
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
only = args[args.index('--only') + 1] if '--only' in args else None
quick = '--quick' in args
samples = int(args[args.index('--samples') + 1]) if '--samples' in args else (24 if quick else 128)

views = [
    ('cutaway', '02 - Cutaway overview', 'Apartment - cutaway overview', 'Lakefront_Cutaway.png'),
    ('plan', '03 - Top plan', 'Apartment - top plan', 'Lakefront_Plan.png'),
    ('living', '01 - Full apartment', 'Living - towards facade', 'Living_Room.png'),
    ('entrance', '01 - Full apartment', 'Living - towards entrance', 'Living_to_Entrance.png'),
    ('kitchen', '01 - Full apartment', 'Kitchen - fitted base cabinets', 'Kitchen.png'),
    ('master', '01 - Full apartment', 'Master bedroom', 'Master_Bedroom.png'),
    ('bedroom2', '01 - Full apartment', 'Bedroom 2', 'Bedroom_2.png'),
    ('bedroom3', '01 - Full apartment', 'Bedroom 3', 'Bedroom_3.png'),
    ('bath', '01 - Full apartment', 'Bath 2 - fittings', 'Bathroom.png'),
    ('master_bath', '01 - Full apartment', 'Master Bath - fittings', 'Master_Bath.png'),
]

device_mode = 'CPU'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for dev_type in ('OPTIX', 'CUDA'):
        try:
            prefs.compute_device_type = dev_type
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == dev_type]
            if gpus:
                for d in prefs.devices:
                    d.use = (d.type == dev_type)
                device_mode = 'GPU'
                print(f'CYCLES_DEVICE {dev_type}: {[d.name for d in gpus]}', flush=True)
                break
        except Exception as e:
            print(f'CYCLES_SKIP {dev_type}: {e}', flush=True)
except Exception as e:
    print(f'CYCLES_PREFS_ERR: {e}', flush=True)

if device_mode == 'CPU':
    print('CYCLES_DEVICE CPU', flush=True)

(root / 'renders').mkdir(exist_ok=True)
for key, scene_name, camera_name, filename in views:
    if only and key != only:
        continue
    scene = bpy.data.scenes[scene_name]
    bpy.context.window.scene = scene
    scene.camera = bpy.data.objects[camera_name]
    scene.cycles.device = device_mode
    scene.cycles.samples = samples
    scene.render.resolution_percentage = 55 if quick else 100
    scene.render.filepath = str(root / 'renders' / filename)
    print(f'RENDER_START {key} samples={samples} device={device_mode}', flush=True)
    bpy.ops.render.render(write_still=True, scene=scene.name)
    print(f'RENDER_DONE {key}', flush=True)
