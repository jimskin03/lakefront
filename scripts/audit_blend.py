"""Read-only delivery checks against the saved Blender artifact."""
import bpy, json
from pathlib import Path

root = Path(bpy.data.filepath).parent
main = bpy.data.scenes['01 - Full apartment']
slab = bpy.data.objects['Apartment structural slab']
west = bpy.data.objects['West party wall']
east = bpy.data.objects['East party wall']
north = bpy.data.objects['North facade']
south = bpy.data.objects['Kitchen outer south wall']

# Wall centerline-to-centerline span vs. exact 9.000 x 10.778 m calibrated gridline ticks
grid_w = east.location.x - west.location.x
grid_d = north.location.y - south.location.y
assert abs(main['Gridline footprint width m'] - 9.0) < 0.001
assert abs(main['Gridline footprint depth m'] - 10.778) < 0.001
assert abs(grid_w - 9.0) < 0.035, f'Expected grid width ~9.0 m, got {grid_w}'
assert abs(grid_d - 10.778) < 0.035, f'Expected grid depth ~10.778 m, got {grid_d}'
assert main.unit_settings.system == 'METRIC'
assert len(bpy.data.scenes) == 3
doors = [o for o in main.objects if o.name.endswith('/ leaf')]
assert len(doors) == 8, f'Expected 8 doors, got {len(doors)}'
packed = sorted([im.name for im in bpy.data.images if im.packed_file])
assert {'floor plan.png', 'electrical.png', 'sanitary.png', 'cold water.png'}.issubset(packed)
assert not any(o.name.startswith('temporary') for o in main.objects)
ceiling = bpy.data.objects['Living and rooms / ceiling']
assert ceiling.hide_get(view_layer=main.view_layers[0]) and not ceiling.hide_render
for sc in bpy.data.scenes:
    assert sc.camera and sc.camera.type == 'CAMERA'
    assert sc.render.engine == 'CYCLES'

report = {
    'status': 'PASS',
    'file': str(root / 'Lakefront_Home.blend'),
    'gridline_dimensions_m': [round(grid_w, 4), round(grid_d, 4)],
    'outer_slab_dimensions_m': [round(slab.dimensions.x, 4), round(slab.dimensions.y, 4)],
    'main_scene_object_count': len(main.objects),
    'door_leaf_count': len(doors),
    'scenes': [s.name for s in bpy.data.scenes],
    'packed_reference_drawings': packed,
    'metric_units': True,
    'ceilings_visible_in_render_hidden_in_viewport': True,
    'no_temporary_boolean_cutters': True,
}
(root / 'validation.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('DELIVERY_AUDIT', json.dumps(report), flush=True)
