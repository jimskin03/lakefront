"""Read-only delivery checks against the saved Blender artifact."""
import bpy, json
from pathlib import Path

root=Path(bpy.data.filepath).parent
main=bpy.data.scenes['01 - Full apartment']
slab=bpy.data.objects['Apartment structural slab']
assert abs(slab.dimensions.x-9.0)<.0001
assert abs(slab.dimensions.y-10.778)<.0001
assert main.unit_settings.system=='METRIC'
assert len(bpy.data.scenes)==3
doors=[o for o in main.objects if o.name.endswith('/ leaf')]
assert len(doors)==8
packed=[im.name for im in bpy.data.images if im.packed_file]
assert set(['floor plan.png','electrical.png','sanitary.png','cold water.png']).issubset(packed)
assert not any(o.name.startswith('temporary') for o in main.objects)
ceiling=bpy.data.objects['Living and rooms / ceiling']
assert ceiling.hide_get(view_layer=main.view_layers[0]) and not ceiling.hide_render
for sc in bpy.data.scenes:
    assert sc.camera and sc.camera.type=='CAMERA'
    assert sc.render.engine=='CYCLES'
report={
    'status':'PASS',
    'file':str(root/'Lakefront_Home.blend'),
    'overall_slab_dimensions_m':[round(slab.dimensions.x,3),round(slab.dimensions.y,3)],
    'main_scene_object_count':len(main.objects),
    'door_leaf_count':len(doors),
    'scenes':[s.name for s in bpy.data.scenes],
    'packed_reference_drawings':packed,
    'metric_units':True,
    'ceilings_visible_in_render_hidden_in_viewport':True,
    'no_temporary_boolean_cutters':True,
}
(root/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('DELIVERY_AUDIT',json.dumps(report),flush=True)
