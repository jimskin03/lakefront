"""Export Lakefront_Home.blend (Scene 01 - Full apartment) to 1:1 glTF/GLB + metadata.json for Three.js.

Run: blender --background Lakefront_Home.blend --python scripts/export_glb.py
"""
import bpy
import json
import math
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
WEB_MODELS = ROOT / 'web' / 'public' / 'models'
WEB_DATA = ROOT / 'web' / 'public' / 'data'
WEB_MODELS.mkdir(parents=True, exist_ok=True)
WEB_DATA.mkdir(parents=True, exist_ok=True)

# Exact 1:1 gridline calibration constants (must match scripts/build_home.py)
GRID_W, GRID_D = 9.0, 10.778
TICK_X1, TICK_X2 = 46.5, 493.5
TICK_Y1, TICK_Y2 = 91.0, 626.0
SX = GRID_W / (TICK_X2 - TICK_X1)
SY = GRID_D / (TICK_Y2 - TICK_Y1)
ORIGIN_PX, ORIGIN_PY = 42.0, 631.0
FLOOR_TOP = 0.035

def X(px): return (px - ORIGIN_PX) * SX
def Y(py): return (ORIGIN_PY - py) * SY

def b2t(x, y, z):
    """Convert Blender Z-up (x, y, z) to Three.js Y-up (x, z, -y)."""
    return [round(float(x), 4), round(float(z), 4), round(float(-y), 4)]

def aabb_three(obj):
    pts = [b2t(*(obj.matrix_world @ Vector(c))) for c in obj.bound_box]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    zs = [p[2] for p in pts]
    return {
        'min': [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)],
        'max': [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)],
    }

# Door specifications matching build_home.py exactly
DOOR_SPECS = [
    dict(name='Entrance', axis='x', a=55, b=111, fixed=553.5, hinge='start', angle=0, inward=1),
    dict(name='Bedroom 2', axis='x', a=294, b=334, fixed=285.5, hinge='end', angle=76, inward=1),
    dict(name='Bedroom 3', axis='x', a=294, b=334, fixed=347.5, hinge='end', angle=76, inward=-1),
    dict(name='Master bedroom', axis='y', a=294, b=339, fixed=402.0, hinge='end', angle=77, inward=1),
    dict(name='Bath 2', axis='x', a=353, b=389, fixed=347.5, hinge='start', angle=72, inward=-1),
    dict(name='Master bath', axis='x', a=426, b=464, fixed=347.5, hinge='start', angle=72, inward=-1),
    dict(name='Yard', axis='y', a=533, b=574, fixed=277.0, hinge='end', angle=75, inward=1),
    dict(name='A-C compartment', axis='y', a=99, b=134, fixed=177.5, hinge='start', angle=0, inward=-1),
]

def main():
    scene = bpy.data.scenes['01 - Full apartment']
    bpy.context.window.scene = scene
    vl = scene.view_layers[0]

    skip_cols = {'References', 'Lighting', 'Cameras'}
    for col in scene.collection.children:
        if col.name in skip_cols:
            col.hide_viewport = True
            col.hide_render = True
        else:
            col.hide_viewport = False
            col.hide_render = False
            for o in col.objects:
                o.hide_set(False, view_layer=vl)
                o.hide_viewport = False
                o.hide_render = False

    # Tag every object with its collection name & convert CURVEs to MESHes in place (we do NOT save .blend)
    bpy.ops.object.select_all(action='DESELECT')
    obj_col_map = {}
    curve_objs = []
    for col in scene.collection.children:
        if col.name in skip_cols:
            continue
        for o in list(col.objects):
            o['lakefront_collection'] = col.name
            obj_col_map[o.name] = col.name
            if o.type == 'CURVE':
                curve_objs.append(o)

    if curve_objs:
        bpy.ops.object.select_all(action='DESELECT')
        for o in curve_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = curve_objs[0]
        bpy.ops.object.convert(target='MESH')
        for o in curve_objs:
            if o.name in obj_col_map:
                o['lakefront_collection'] = obj_col_map[o.name]

    bpy.context.view_layer.update()

    # Collect collision AABBs for walls, risers, parapets, kitchen carcass, and bathroom fixtures
    colliders = []
    for col_name in ('Structure', 'Kitchen', 'Bath 2', 'Master Bath'):
        col = bpy.data.collections.get(col_name)
        if not col:
            continue
        for o in col.objects:
            if o.type != 'MESH':
                continue
            n = o.name.lower()
            # Skip wall tiles, lintels above head height, backsplashes, thin trim, shower/drain details
            if any(k in n for k in ('wall tiles', 'tiles left', 'tiles right', 'lintel tiles',
                                    'tiles below', 'tiles above', 'side tiles', 'end tiles',
                                    'backsplash', 'drain', 'hook', 'shower', 'mixer', 'bottle',
                                    'waste', 'bidet', 'dual flush', 'ceiling hatch', 'skirting',
                                    'drawer channel', 'finger rail', 'upstand', 'sink ')):
                continue
            box = aabb_three(o)
            # Only collide with geometry spanning waist height (0.25 .. 1.55 m)
            if box['max'][1] < 0.25 or box['min'][1] > 1.55:
                continue
            # Ignore huge flat floor/ground planes just in case
            dx = box['max'][0] - box['min'][0]
            dz = box['max'][2] - box['min'][2]
            if dx > 0.01 and dz > 0.01:
                colliders.append({'name': o.name, 'collection': col_name, **box})

    # Add solid closed-leaf door metadata with exact Three.js Y-up hinge pivots
    doors_meta = []
    door_col = bpy.data.collections.get('Doors')
    door_obj_names = [o.name for o in door_col.objects if o.type == 'MESH'] if door_col else []
    for spec in DOOR_SPECS:
        name = spec['name']
        axis, a, b, fixed = spec['axis'], spec['a'], spec['b'], spec['fixed']
        hinge, angle, inward = spec['hinge'], spec['angle'], spec['inward']
        hx = X(a if hinge == 'start' else b) if axis == 'x' else X(fixed)
        hy = Y(fixed) if axis == 'x' else Y(a if hinge == 'start' else b)
        # In Blender Z-up, rot_delta = angle * inward * sign_dir around +Z.
        # Converting Blender rotation around +Z to Three.js rotation around +Y preserves sign!
        # Let's compute exact open yaw angle in radians relative to closed state.
        # Closed direction vector in Blender:
        if axis == 'x':
            dir_closed = (1 if hinge == 'start' else -1, 0)
            norm = (0, 1)
        else:
            dir_closed = (0, -1 if hinge == 'start' else 1)
            norm = (1, 0)
        # Positive CCW angle from dir_closed to norm: cross(dir_closed, norm)
        cross_z = dir_closed[0] * norm[1] - dir_closed[1] * norm[0]
        # Rotation delta in Blender around +Z = cross_z * inward * angle_rad
        # In Three.js Y-up, +Y is Blender +Z, so rotation.y matches rotation.z!
        sign = 1 if cross_z > 0 else -1
        initial_yaw = sign * inward * math.radians(angle)
        max_open_yaw = sign * inward * math.radians(82)

        # Match movable parts belonging to this door leaf (leaf, rose, lever, knob, keyhole)
        prefix = name + ' / '
        movable = [
            oname for oname in door_obj_names
            if oname.startswith(prefix) and any(
                part in oname for part in ('/ leaf', '/ rose', '/ lever', '/ knob', '/ keyhole')
            )
        ]
        width_m = abs(b - a) * (SX if axis == 'x' else SY)
        doors_meta.append({
            'name': name,
            'hinge': b2t(hx, hy, FLOOR_TOP),
            'axis': axis,
            'width_m': round(width_m, 4),
            'initial_open_deg': angle,
            'initial_yaw_rad': round(initial_yaw, 5),
            'closed_yaw_rad': 0.0,
            'open_yaw_rad': round(max_open_yaw, 5),
            'parts': movable,
        })

    # Room bounds in Three.js Y-up (converted from exact calibrated pixel rects)
    def room_box(px1, py1, px2, py2, h):
        x1, x2 = sorted([X(px1), X(px2)])
        z1, z2 = sorted([-Y(py1), -Y(py2)])
        return {'min': [round(x1, 4), FLOOR_TOP, round(z1, 4)], 'max': [round(x2, 4), h, round(z2, 4)]}

    notes_path = ROOT / 'model_notes.json'
    notes = json.loads(notes_path.read_text(encoding='utf-8')) if notes_path.exists() else {}

    metadata = {
        'gridline_dimensions_m': [GRID_W, GRID_D],
        'outer_slab_dimensions_m': [round(X(497) - X(42), 4), round(Y(89) - Y(631), 4)],
        'ceiling_height_m': 2.95,
        'bath_ceiling_height_m': 2.55,
        'floor_top_y': FLOOR_TOP,
        'apartment_bounds': {
            'min': [round(X(42), 4), 0.0, round(-Y(89), 4)],
            'max': [round(X(497), 4), 2.95, round(-Y(631), 4)],
        },
        'outline_2d': [[round(X(px), 4), round(-Y(py), 4)] for px, py in [
            (42, 89), (497, 89), (497, 482), (347, 482), (347, 631), (133, 631), (133, 554), (42, 554)
        ]],
        'clear_room_dimensions_m': notes.get('clear_room_dimensions_m', {}),
        'rooms': {
            'living': {'label': 'Living / Dining', 'box': room_box(50, 96, 199, 550, 2.95), 'spawn': b2t(X(120), Y(485), 1.55), 'look': b2t(X(120), Y(120), 1.45)},
            'entrance': {'label': 'Entrance', 'box': room_box(50, 440, 145, 550, 2.95), 'spawn': b2t(X(102), Y(508), 1.55), 'look': b2t(X(102), Y(220), 1.45)},
            'kitchen': {'label': 'Kitchen', 'box': room_box(141, 482, 273, 622, 2.95), 'spawn': b2t(X(198), Y(505), 1.55), 'look': b2t(X(218), Y(620), 1.05)},
            'yard': {'label': 'Yard', 'box': room_box(281, 482, 340, 622, 2.95), 'spawn': b2t(X(308), Y(525), 1.55), 'look': b2t(X(312), Y(625), 1.15)},
            'hallway': {'label': 'Hallway', 'box': room_box(199, 289, 398, 344, 2.95), 'spawn': b2t(X(228), Y(317), 1.55), 'look': b2t(X(395), Y(317), 1.45)},
            'bedroom2': {'label': 'Bedroom 2', 'box': room_box(206, 143, 341, 282, 2.95), 'spawn': b2t(X(240), Y(252), 1.55), 'look': b2t(X(300), Y(100), 1.35)},
            'bedroom3': {'label': 'Bedroom 3', 'box': room_box(206, 351, 340, 475, 2.95), 'spawn': b2t(X(235), Y(385), 1.55), 'look': b2t(X(315), Y(475), 1.35)},
            'master': {'label': 'Master Bedroom', 'box': room_box(348, 96, 490, 282, 2.95), 'spawn': b2t(X(462), Y(310), 1.55), 'look': b2t(X(402), Y(100), 1.35)},
            'bath2': {'label': 'Bath 2', 'box': room_box(347, 351, 415, 475, 2.55), 'spawn': b2t(X(374), Y(368), 1.52), 'look': b2t(X(390), Y(455), 1.15)},
            'master_bath': {'label': 'Master Bath', 'box': room_box(421, 351, 490, 475, 2.55), 'spawn': b2t(X(448), Y(368), 1.52), 'look': b2t(X(464), Y(455), 1.15)},
        },
        'doors': doors_meta,
        'colliders': colliders,
    }

    meta_path = WEB_DATA / 'metadata.json'
    meta_path.write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    print(f'META_WRITTEN {meta_path} doors={len(doors_meta)} colliders={len(colliders)}', flush=True)

    # Select all mesh objects outside skip_cols and export GLB
    bpy.ops.object.select_all(action='DESELECT')
    exported = 0
    for col in scene.collection.children:
        if col.name in skip_cols:
            continue
        for o in col.objects:
            if o.type == 'MESH':
                o.select_set(True)
                exported += 1

    glb_path = WEB_MODELS / 'lakefront.glb'
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_extras=True,
        export_materials='EXPORT',
        export_texcoords=True,
        export_normals=True,
    )
    size_mb = glb_path.stat().st_size / (1024 * 1024)
    print(f'GLB_EXPORTED {glb_path} meshes={exported} size_mb={size_mb:.2f}', flush=True)

if __name__ == '__main__':
    main()
