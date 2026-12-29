"""Repeatable presentation refinements, also applied by build_home.py."""
import bpy, math
from pathlib import Path
from mathutils import Vector

# 1:1 gridline calibration constants (must match build_home.py)
GRID_W, GRID_D = 9.0, 10.778
TICK_X1, TICK_X2 = 46.5, 493.5
TICK_Y1, TICK_Y2 = 91.0, 626.0
SX = GRID_W / (TICK_X2 - TICK_X1)
SY = GRID_D / (TICK_Y2 - TICK_Y1)
ORIGIN_PX, ORIGIN_PY = 42.0, 631.0

def X(px): return (px - ORIGIN_PX) * SX
def Y(py): return (ORIGIN_PY - py) * SY

def apply():
    full = bpy.data.scenes['01 - Full apartment']
    root = Path(__file__).resolve().parents[1]
    for filename in ['floor plan.png', 'electrical.png', 'sanitary.png', 'cold water.png']:
        im = bpy.data.images.get(filename)
        ref_path = root / 'references' / filename
        if im is None and ref_path.exists():
            im = bpy.data.images.load(str(ref_path), check_existing=True)
        if im is not None:
            im.use_fake_user = True
            if not im.packed_file and ref_path.exists():
                im.pack()

    # Physical sky illumination + neutral uninterrupted exterior background
    world = full.world
    n = world.node_tree.nodes
    l = world.node_tree.links
    n.clear()
    out = n.new('ShaderNodeOutputWorld')
    sky = n.new('ShaderNodeTexSky')
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_elevation = math.radians(43)
    sky.sun_rotation = math.radians(150)
    sky.altitude = 0.03
    bg = n.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = 0.34
    l.new(sky.outputs[0], bg.inputs[0])
    visible = n.new('ShaderNodeBackground')
    visible.inputs['Color'].default_value = (0.74, 0.80, 0.86, 1)
    visible.inputs['Strength'].default_value = 1.65
    rays = n.new('ShaderNodeLightPath')
    maximum = n.new('ShaderNodeMath')
    maximum.operation = 'MAXIMUM'
    l.new(rays.outputs['Is Camera Ray'], maximum.inputs[0])
    l.new(rays.outputs['Is Transmission Ray'], maximum.inputs[1])
    mix = n.new('ShaderNodeMixShader')
    l.new(maximum.outputs[0], mix.inputs[0])
    l.new(bg.outputs[0], mix.inputs[1])
    l.new(visible.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs[0])

    studio = bpy.data.worlds.get('Cutaway studio environment') or bpy.data.worlds.new('Cutaway studio environment')
    studio.use_nodes = True
    studio.node_tree.nodes.get('Background').inputs['Color'].default_value = (0.60, 0.65, 0.71, 1)
    studio.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0.35
    for name in ['02 - Cutaway overview', '03 - Top plan']:
        sc = bpy.data.scenes[name]
        sc.world = studio
        sc.view_settings.exposure = 0.38
        for o in sc.objects:
            if o.type == 'LIGHT' and 'overhead softbox' in o.name:
                o.data.energy = 1650
    full.view_settings.exposure = 0.36

    # Keep oak plank tones warm medium-taupe matching walkthrough (fixed assignments, no drift)
    oak_colors = ['6A5E50', '8B7B68', 'A2927D', 'B2A28C', '958470']
    def linear(h):
        rgb = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
        return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]
    for i in range(7):
        mat = bpy.data.materials.get('Oak plank tone %02d' % i)
        if mat:
            ramp = next(nd for nd in mat.node_tree.nodes if nd.type == 'VALTORGB')
            for el, col in zip(ramp.color_ramp.elements, oak_colors):
                el.color = tuple(c * (0.80 + i * 0.048) for c in linear(col)) + (1,)

    # Camera refinements aligned to calibrated 1:1 coordinates
    cam = bpy.data.objects.get('Living - towards facade')
    if cam:
        cam.rotation_euler = (Vector((X(116), Y(94), 1.24)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    hero = bpy.data.objects.get('Apartment - cutaway overview')
    if hero:
        hero.data.ortho_scale = 18.8
        hero.rotation_euler = (Vector((4.55, 5.3, 1.2)) - hero.location).to_track_quat('-Z', 'Y').to_euler()
    bath = bpy.data.objects.get('Bath 2 - fittings')
    if bath:
        bath.location = (X(374), Y(356), 1.48)
        target = Vector((X(386), Y(452), 1.12))
        bath.rotation_euler = (target - bath.location).to_track_quat('-Z', 'Y').to_euler()
    mbath = bpy.data.objects.get('Master Bath - fittings')
    if mbath:
        mbath.location = (X(448), Y(356), 1.48)
        target = Vector((X(460), Y(452), 1.12))
        mbath.rotation_euler = (target - mbath.location).to_track_quat('-Z', 'Y').to_euler()

    plan = bpy.data.scenes['03 - Top plan']
    doll = bpy.data.scenes['02 - Cutaway overview']
    for ob in list(doll.collection.objects):
        if ob.type == 'FONT':
            doll.collection.objects.unlink(ob)

    # Align plan dimension lines and labels to the exact 9.000 m x 10.778 m gridline ticks!
    x1, x2 = X(TICK_X1), X(TICK_X2)  # exact 9.000 m span
    y1, y2 = Y(TICK_Y2), Y(TICK_Y1)  # exact 10.778 m span (y1 south, y2 north)
    top_line_y = Y(89) + 0.22
    right_line_x = X(497) + 0.28

    lbl_w = bpy.data.objects.get('9.000 m')
    if lbl_w:
        lbl_w.location = ((x1 + x2) / 2, top_line_y + 0.16, 0.058)
    for old_name in ('Plan depth dimension', 'Plan dimension lines'):
        old_ob = bpy.data.objects.get(old_name)
        if old_ob:
            bpy.data.objects.remove(old_ob, do_unlink=True)

    cu = bpy.data.curves.new('Plan depth dimension', 'FONT')
    cu.body = '10.778 m'
    cu.size = 0.15
    cu.align_x = 'CENTER'
    ob = bpy.data.objects.new('Plan depth dimension', cu)
    plan.collection.objects.link(ob)
    ob.location = (right_line_x + 0.18, (y1 + y2) / 2, -0.25)
    ob.rotation_euler.z = math.pi / 2
    cu.materials.append(bpy.data.materials['Label'])

    cu = bpy.data.curves.new('Plan dimension lines', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = 0.006
    cu.bevel_resolution = 1
    lines = [
        [(x1, top_line_y), (x2, top_line_y)],
        [(x1, Y(89) + 0.03), (x1, top_line_y + 0.08)],
        [(x2, Y(89) + 0.03), (x2, top_line_y + 0.08)],
        [(right_line_x, y1), (right_line_x, y2)],
        [(X(497) + 0.03, y2), (right_line_x + 0.08, y2)],
        [(X(347) + 0.03, y1), (right_line_x + 0.08, y1)],
    ]
    for tx, ty in [(x1, top_line_y), (x2, top_line_y), (right_line_x, y1), (right_line_x, y2)]:
        lines.append([(tx - 0.065, ty - 0.065), (tx + 0.065, ty + 0.065)])
    for coords in lines:
        sp = cu.splines.new('POLY')
        sp.points.add(len(coords) - 1)
        for p, (px, py) in zip(sp.points, coords):
            p.co = (px, py, -0.25, 1)
    ob = bpy.data.objects.new('Plan dimension lines', cu)
    plan.collection.objects.link(ob)
    cu.materials.append(bpy.data.materials['Label'])

if __name__ == '__main__':
    apply()
    bpy.context.window.scene = bpy.data.scenes['02 - Cutaway overview']
    bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
    print('VISUAL_SETTINGS_SAVED', flush=True)
