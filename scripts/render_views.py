"""Render selected views from the generated blend without rebuilding it.

blender --background Lakefront_Home.blend --python scripts/render_views.py
Optional: -- --only kitchen --quick
"""
import bpy, sys
from pathlib import Path

root=Path(bpy.data.filepath).parent
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
only=args[args.index('--only')+1] if '--only' in args else None
quick='--quick' in args
views=[
    ('cutaway','02 - Cutaway overview','Apartment - cutaway overview','Lakefront_Cutaway.png'),
    ('plan','03 - Top plan','Apartment - top plan','Lakefront_Plan.png'),
    ('living','01 - Full apartment','Living - towards facade','Living_Room.png'),
    ('entrance','01 - Full apartment','Living - towards entrance','Living_to_Entrance.png'),
    ('kitchen','01 - Full apartment','Kitchen - fitted base cabinets','Kitchen.png'),
    ('master','01 - Full apartment','Master bedroom','Master_Bedroom.png'),
    ('bedroom2','01 - Full apartment','Bedroom 2','Bedroom_2.png'),
    ('bath','01 - Full apartment','Bath 2 - fittings','Bathroom.png'),
]
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
except Exception:pass
for key,scene_name,camera_name,filename in views:
    if only and key!=only:continue
    scene=bpy.data.scenes[scene_name];bpy.context.window.scene=scene
    scene.camera=bpy.data.objects[camera_name]
    scene.cycles.samples=24 if quick else 96
    scene.render.resolution_percentage=55 if quick else 100
    scene.render.filepath=str(root/'renders'/filename)
    print('RENDER_START',key,flush=True)
    bpy.ops.render.render(write_still=True,scene=scene.name)
    print('RENDER_DONE',key,flush=True)
