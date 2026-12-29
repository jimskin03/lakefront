"""Rebuild Lakefront from the supplied Type D2 raster plan and walkthrough.

Run: blender --background --factory-startup --python scripts/build_home.py
All distances are metres. Raster tracing is calibrated 1:1 to the 9000 x 10778 mm
dimension ticks on floor plan.png (wall centerline to wall centerline).
"""
import bpy, math, random, json, bmesh, sys
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from calibration import (
    GRID_W, GRID_D, HEIGHT, BATH_HEIGHT,
    TICK_X1, TICK_X2, TICK_Y1, TICK_Y2,
    SX, SY, ORIGIN_PX, ORIGIN_PY, FLOOR_TOP,
    X, Y, P, DOOR_SPECS,
)

RENDERS = ROOT / 'renders'
RENDERS.mkdir(exist_ok=True)
random.seed(19)

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for c in list(bpy.data.collections):
    if c.name != 'Collection':
        bpy.data.collections.remove(c)
scene = bpy.context.scene
scene.name = '01 - Full apartment'
COL = {}
for key in ['Structure', 'Floors', 'Skirting', 'Windows', 'Doors', 'Kitchen',
            'Bath 2', 'Master Bath', 'Services', 'Ceilings', 'Lighting', 'Cameras', 'References']:
    c = bpy.data.collections.new(key)
    scene.collection.children.link(c)
    COL[key] = c
if bpy.data.collections.get('Collection'):
    bpy.data.collections.remove(bpy.data.collections['Collection'])

def linear(hexstr):
    rgb = [int(hexstr[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb) + (1,)

def material(name, color, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = linear(color)
    m.use_nodes = True
    s = m.node_tree.nodes.get('Principled BSDF')
    s.inputs['Base Color'].default_value = linear(color)
    s.inputs['Roughness'].default_value = rough
    s.inputs['Metallic'].default_value = metal
    return m

M = {}
for name, color, rough, metal in [
    ('Wall', 'EAE8E2', 0.78, 0.0),
    ('Skirting', 'F0EEE9', 0.38, 0.0),
    ('Door', '7C807E', 0.45, 0.0),
    ('DoorFrame', '757977', 0.45, 0.0),
    ('Frame', '55585B', 0.34, 0.55),
    ('BathFrame', 'D5D8DA', 0.30, 0.45),
    ('Chrome', 'C4CACD', 0.16, 0.96),
    ('SinkDark', '2B2E30', 0.35, 0.35),
    ('Ceramic', 'F3F2EE', 0.14, 0.0),
    ('Counter', 'E3E1DA', 0.22, 0.0),
    ('Dark', '232728', 0.38, 0.0),
    ('PVC', 'DFE1DD', 0.34, 0.0),
    ('Grout', '8F8A80', 0.90, 0.0),
    ('Slab', 'A8A8A4', 0.88, 0.0),
    ('Terrace', 'AEACA3', 0.82, 0.0),
    ('Red', 'A31525', 0.30, 0.12),
    ('Label', '334844', 0.80, 0.0),
    ('Ground', 'E8E7E1', 0.87, 0.0),
    ('Louvre', '4B4F53', 0.40, 0.55),
    ('ACPlate', 'F4F4F1', 0.45, 0.0),
]:
    M[name] = material(name, color, rough, metal)

def stone(name, low, high, scale=7.0, rough=0.58, bump_strength=0.10):
    m = material(name, high, rough)
    n = m.node_tree.nodes; l = m.node_tree.links; bs = n.get('Principled BSDF')
    tex = n.new('ShaderNodeTexNoise')
    tex.inputs['Scale'].default_value = scale
    tex.inputs['Detail'].default_value = 3.5
    tc = n.new('ShaderNodeTexCoord')
    l.new(tc.outputs['Object'], tex.inputs['Vector'])
    ramp = n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = linear(low)
    ramp.color_ramp.elements[1].position = 0.84
    ramp.color_ramp.elements[1].color = linear(high)
    l.new(tex.outputs['Fac'], ramp.inputs[0])
    l.new(ramp.outputs[0], bs.inputs['Base Color'])
    bump = n.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = bump_strength
    bump.inputs['Distance'].default_value = 0.010
    l.new(tex.outputs['Fac'], bump.inputs['Height'])
    l.new(bump.outputs[0], bs.inputs['Normal'])
    return m

M['Tile'] = stone('Warm limestone porcelain', 'A79E90', 'C9C1B3', scale=6.0, rough=0.50, bump_strength=0.07)
M['Backsplash'] = stone('Kitchen beige-taupe tile', 'A89C8D', 'C3B7A7', scale=5.5, rough=0.38, bump_strength=0.05)
M['Bath tile'] = stone('Bathroom grey porcelain', '6E706C', '8C8E89', scale=6.5, rough=0.54, bump_strength=0.09)
M['Bath light'] = stone('Bathroom warm porcelain', '8E8C84', 'ADA99F', scale=6.5, rough=0.50, bump_strength=0.08)

def wood(name, colors, tint=1.0, vertical=False, rough=0.40):
    m = material(name, colors[2], rough)
    n = m.node_tree.nodes; l = m.node_tree.links; bs = n.get('Principled BSDF')
    tc = n.new('ShaderNodeTexCoord')
    scale = n.new('ShaderNodeVectorMath')
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = (26.0, 9.0, 1.05) if vertical else (22.0, 1.35, 3.0)
    l.new(tc.outputs['Generated' if vertical else 'Object'], scale.inputs[0])
    noise = n.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 2.2
    noise.inputs['Detail'].default_value = 4.5
    noise.inputs['Roughness'].default_value = 0.65
    l.new(scale.outputs[0], noise.inputs[0])
    ramp = n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
    positions = [0.14, 0.34, 0.52, 0.70, 0.86]
    for i, (pos, col) in enumerate(zip(positions, colors)):
        el = ramp.color_ramp.elements[0] if i == 0 else ramp.color_ramp.elements.new(pos)
        el.position = pos
        el.color = tuple(c * tint for c in linear(col)[:3]) + (1,)
    l.new(noise.outputs['Fac'], ramp.inputs[0])
    l.new(ramp.outputs[0], bs.inputs['Base Color'])
    bump = n.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.16
    bump.inputs['Distance'].default_value = 0.008
    l.new(noise.outputs['Fac'], bump.inputs['Height'])
    l.new(bump.outputs[0], bs.inputs['Normal'])
    return m

# Warm medium-taupe oak planks matching the walkthrough (00:10, 02:52)
OAK_COLORS = ['6A5E50', '8B7B68', 'A2927D', 'B2A28C', '958470']
WOODS = [wood('Oak plank tone %02d' % i, OAK_COLORS, 0.80 + i * 0.048, rough=0.40) for i in range(7)]

# Richer warm medium-brown vertical woodgrain laminate for kitchen cabinets (02:56)
CABINET_COLORS = ['4A3B2E', '63503F', '7A644E', '8C755D', '6C5744']
M['Cabinet'] = wood('Vertical oak kitchen veneer', CABINET_COLORS, 0.94, vertical=True, rough=0.38)

for name, frost in [('Glass', False), ('Frosted glass', True)]:
    m = material(name, 'E4EDF0', 0.28 if frost else 0.05)
    s = m.node_tree.nodes.get('Principled BSDF')
    s.inputs['Transmission Weight'].default_value = 1.0
    s.inputs['IOR'].default_value = 1.45
    M[name] = m

def put(o, name, col, mat=None, cut='clip'):
    o.name = name
    for c in list(o.users_collection):
        c.objects.unlink(o)
    COL[col].objects.link(o)
    if mat:
        o.data.materials.append(mat)
    o['cutaway'] = cut
    return o

def cube(name, loc, dim, mat, col='Structure', bevel=0.0, cut='clip'):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = put(bpy.context.object, name, col, mat, cut)
    o.dimensions = dim
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b = o.modifiers.new('Soft manufactured edges', 'BEVEL')
        b.width = bevel
        b.segments = 2
        b = o.modifiers.new('Corner normals', 'WEIGHTED_NORMAL')
    return o

def boxpx(name, x1, y1, x2, y2, z, h, mat, col='Structure', bevel=0.0, cut='clip'):
    return cube(name, ((X(x1) + X(x2)) / 2, (Y(y1) + Y(y2)) / 2, z + h / 2),
                (abs(x2 - x1) * SX, abs(y2 - y1) * SY, h), mat, col, bevel, cut)

def cyl(name, loc, r, depth, mat, col='Services', axis=(0, 0, 1), cut='clip', verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc)
    o = put(bpy.context.object, name, col, mat, cut)
    o.rotation_euler = Vector(axis).to_track_quat('Z', 'Y').to_euler()
    b = o.modifiers.new('Edge glints', 'BEVEL')
    b.width = min(r * 0.12, 0.005)
    b.segments = 2
    for f in o.data.polygons:
        f.use_smooth = True
    return o

def ellipsoid(name, loc, dim, mat, col, cut='clip'):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, location=loc)
    o = put(bpy.context.object, name, col, mat, cut)
    o.scale = tuple(d / 2 for d in dim)
    for f in o.data.polygons:
        f.use_smooth = True
    return o

def pipe(name, points, r, mat, col='Services', cut='clip'):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.resolution_u = 16
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    sp = cu.splines.new('POLY')
    sp.points.add(len(points) - 1)
    for p, co in zip(sp.points, points):
        p.co = (*co, 1)
    o = bpy.data.objects.new(name, cu)
    COL[col].objects.link(o)
    o.data.materials.append(mat)
    o['cutaway'] = cut
    return o

def prism(name, poly, z, h, mat, col, cut='keep'):
    vs = [(*p, z) for p in poly] + [(*p, z + h) for p in poly]
    n = len(poly)
    fs = [tuple(range(n - 1, -1, -1)), tuple(range(n, n * 2))] + [
        (i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)
    ]
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    COL[col].objects.link(o)
    o.data.materials.append(mat)
    o['cutaway'] = cut
    return o

def surface(name, pxpoly, mat, z=0.012):
    return prism(name, [(X(x), Y(y)) for x, y in pxpoly], z, 0.016, mat, 'Floors')

def floorgrid(name, rects, kind='oak', z_override=None):
    verts = []; faces = []; indices = []
    if kind == 'oak':
        mats = WOODS
        pw, pl, gap = 0.185, 1.22, 0.001
        z = FLOOR_TOP if z_override is None else z_override
    elif kind == 'tile':
        mats = [M['Tile']]
        pw, pl, gap = 0.60, 0.60, 0.0014
        z = FLOOR_TOP + 0.001 if z_override is None else z_override
    elif kind == 'bath':
        mats = [M['Bath tile']]
        pw, pl, gap = 0.30, 0.60, 0.0015
        z = FLOOR_TOP - 0.004 if z_override is None else z_override
    else:
        mats = [M['Slab']]
        pw, pl, gap = 2.0, 2.0, 0.0
        z = FLOOR_TOP - 0.005 if z_override is None else z_override
    for px1, py1, px2, py2 in rects:
        xmin, xmax = X(px1), X(px2)
        ymin, ymax = Y(py2), Y(py1)
        c = math.floor(xmin / pw)
        while c * pw < xmax:
            xx = max(xmin, c * pw); xe = min(xmax, (c + 1) * pw)
            shift = (c % 3) * pl / 3 if kind == 'oak' else 0
            r = math.floor((ymin - shift) / pl)
            while r * pl + shift < ymax:
                yy = max(ymin, r * pl + shift); ye = min(ymax, (r + 1) * pl + shift)
                if xe - xx > gap * 2 and ye - yy > gap * 2:
                    i = len(verts)
                    verts.extend([(xx + gap, yy + gap, z), (xe - gap, yy + gap, z),
                                  (xe - gap, ye - gap, z), (xx + gap, ye - gap, z)])
                    faces.append((i, i + 1, i + 2, i + 3))
                    indices.append(random.randrange(len(mats)))
                r += 1
            c += 1
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    COL['Floors'].objects.link(o)
    o['cutaway'] = 'keep'
    for m in mats:
        me.materials.append(m)
    for p, idx in zip(me.polygons, indices):
        p.material_index = idx
    return o

def wallpart(name, x1, y1, x2, y2, z, h, keep=False, skirting=True):
    o = boxpx(name, x1, y1, x2, y2, z, h, M['Wall'], bevel=0.004, cut='keep' if keep else 'clip')
    if skirting and z < 0.01:
        if x2 - x1 > y2 - y1:
            for yy in (y1 - 0.35, y2 + 0.35):
                boxpx(name + ' / skirting', x1, yy - 0.3, x2, yy + 0.3, FLOOR_TOP, 0.085, M['Skirting'], 'Skirting', 0.002)
        else:
            for xx in (x1 - 0.35, x2 + 0.35):
                boxpx(name + ' / skirting', xx - 0.3, y1, xx + 0.3, y2, FLOOR_TOP, 0.085, M['Skirting'], 'Skirting', 0.002)
    return o

OPENINGS = []
def wallh(name, x1, x2, py, t=7.0, holes=(), h=HEIGHT, keep=False, skirting=True):
    pos = x1
    for a, b, sill, head in sorted(holes):
        if a > pos:
            wallpart(name, pos, py - t / 2, a, py + t / 2, 0, h, keep, skirting)
        if sill:
            wallpart(name + ' / sill', a, py - t / 2, b, py + t / 2, 0, sill, keep, skirting)
        if head < h:
            wallpart(name + ' / lintel', a, py - t / 2, b, py + t / 2, head, h - head, keep, skirting=False)
        OPENINGS.append(dict(wall=name, axis='x', a=a, b=b, sill=sill, head=head))
        pos = b
    if pos < x2:
        wallpart(name, pos, py - t / 2, x2, py + t / 2, 0, h, keep, skirting)

def wallv(name, px, y1, y2, t=7.0, holes=(), h=HEIGHT, keep=False, skirting=True):
    pos = y1
    for a, b, sill, head in sorted(holes):
        if a > pos:
            wallpart(name, px - t / 2, pos, px + t / 2, a, 0, h, keep, skirting)
        if sill:
            wallpart(name + ' / sill', px - t / 2, a, px + t / 2, b, 0, sill, keep, skirting)
        if head < h:
            wallpart(name + ' / lintel', px - t / 2, a, px + t / 2, b, head, h - head, keep, skirting=False)
        OPENINGS.append(dict(wall=name, axis='y', a=a, b=b, sill=sill, head=head))
        pos = b
    if pos < y2:
        wallpart(name, px - t / 2, pos, px + t / 2, y2, 0, h, keep, skirting)

def window(name, axis, a, b, fixed, sill, head, cols=1, frost=False, keep=False, single_pane=False):
    along = (1, 0, 0) if axis == 'x' else (0, 1, 0)
    center = Vector(((X(a) + X(b)) / 2, Y(fixed), 0) if axis == 'x' else (X(fixed), (Y(a) + Y(b)) / 2, 0))
    width = abs((b - a) * (SX if axis == 'x' else SY))
    hh = head - sill
    cut = 'keep' if keep else 'clip'
    frame_mat = M['BathFrame'] if frost else M['Frame']

    def part(label, u, z, w, h, depth, mat):
        loc = center + Vector(along) * u
        loc.z = z
        dims = (w, depth, h) if axis == 'x' else (depth, w, h)
        return cube(name + ' / ' + label, loc, dims, mat, 'Windows', 0.002, cut)

    for u in (-width / 2 + 0.025, width / 2 - 0.025):
        part('outer jamb', u, (head + sill) / 2, 0.05, hh, 0.105, frame_mat)
    for z in (sill + 0.025, head - 0.025):
        part('outer rail', 0, z, width, 0.05, 0.105, frame_mat)

    has_transom = (not frost) and (not single_pane)
    split = sill + hh * 0.35
    if has_transom:
        part('fixed-light transom', 0, split, width, 0.042, 0.088, frame_mat)

    for i in range(cols):
        cw = (width - 0.10) / cols
        u = -width / 2 + 0.05 + cw * (i + 0.5)
        if i:
            part('mullion', u - cw / 2, (head + sill) / 2, 0.044, hh - 0.10, 0.09, frame_mat)
        ranges = [(sill + 0.05, head - 0.05)] if not has_transom else [
            (sill + 0.05, split - 0.021), (split + 0.021, head - 0.05)
        ]
        for z1, z2 in ranges:
            part('glazing', u, (z1 + z2) / 2, cw - 0.032, z2 - z1, 0.006,
                 M['Frosted glass' if frost else 'Glass'])

        if frost:
            # Frosted top-hung bathroom awning window with bottom-center chrome latch (02:08, 02:44)
            for du in (-cw / 2 + 0.018, cw / 2 - 0.018):
                part('awning stile', u + du, (head + sill) / 2, 0.020, hh - 0.10, 0.050, frame_mat)
            latch = part('awning latch', u, sill + 0.075, 0.034, 0.055, 0.032, M['Chrome'])
            if axis == 'x':
                latch.location.y += 0.052
            else:
                latch.location.x += 0.052
        else:
            z_bot = split if has_transom else sill + 0.05
            for du in (-cw / 2 + 0.018, cw / 2 - 0.018):
                part('sash stile', u + du, (head + z_bot) / 2, 0.022, head - z_bot - 0.04, 0.055, frame_mat)
            hz = (z_bot + 0.34) if has_transom else (sill + hh * 0.42)
            handle = part('casement handle', u + cw * 0.36, hz, 0.016, 0.11, 0.026, M['Chrome'])
            if axis == 'x':
                handle.location.y -= 0.068
            else:
                handle.location.x -= 0.068

def door(name, axis, a, b, fixed, hinge='end', angle=0, inward=1, height=2.15, entrance=False):
    w = abs(b - a) * (SX if axis == 'x' else SY)
    leaf_bottom = FLOOR_TOP + 0.005  # 5 mm undercut — no bright light leak
    leaf_h = height - 0.005
    p = Vector((X(a if hinge == 'start' else b), Y(fixed), leaf_bottom)
               if axis == 'x' else (X(fixed), Y(a if hinge == 'start' else b), leaf_bottom))
    direction = Vector((1 if hinge == 'start' else -1, 0, 0)) if axis == 'x' else Vector((0, -1 if hinge == 'start' else 1, 0))
    normal = Vector((0, 1, 0)) if axis == 'x' else Vector((1, 0, 0))
    d = direction * math.cos(math.radians(angle)) + normal * math.sin(math.radians(angle)) * inward
    rot = math.atan2(d.y, d.x)

    leaf = cube(name + ' / leaf', p + d * (w / 2) + Vector((0, 0, leaf_h / 2)),
                (w - 0.065, 0.040, leaf_h), M['Door'], 'Doors', 0.006)
    leaf.rotation_euler.z = rot
    leaf['estimated_open_angle_degrees'] = angle

    for q in (p, p + direction * w):
        cube(name + ' / jamb', Vector((q.x, q.y, FLOOR_TOP + height / 2)),
             (0.065, 0.155, height) if axis == 'x' else (0.155, 0.065, height), M['DoorFrame'], 'Doors', 0.003)
    mid = p + direction * (w / 2)
    cube(name + ' / head', Vector((mid.x, mid.y, FLOOR_TOP + height + 0.025)),
         (w + 0.065, 0.155, 0.065) if axis == 'x' else (0.155, w + 0.065, 0.065), M['DoorFrame'], 'Doors', 0.003)

    n = Vector((-d.y, d.x, 0))
    for sign in (-1, 1):
        hp = p + d * (w - 0.16) + n * 0.025 * sign
        hp.z = 1.00
        cyl(name + ' / rose', hp, 0.026, 0.012, M['Chrome'], 'Doors', n)
        if entrance:
            pipe(name + ' / lever',
                 [hp + n * 0.014 * sign, hp + n * 0.042 * sign, hp + n * 0.042 * sign - d * 0.115],
                 0.010, M['Chrome'], 'Doors')
            kp = Vector((hp.x, hp.y, 0.91))
            cyl(name + ' / keyhole escutcheon', kp, 0.024, 0.010, M['Chrome'], 'Doors', n)
        else:
            ellipsoid(name + ' / knob', hp + n * 0.026 * sign, (0.052, 0.052, 0.052), M['Chrome'], 'Doors')
    for z in (0.28, 1.08, 1.87):
        cyl(name + ' / hinge', Vector((p.x, p.y, z)), 0.010, 0.072, M['Chrome'], 'Doors')
    return leaf

# Outer structural outline aligned strictly to floor plan.png outer pixels:
# west=42, east=497, north=89, south=631.
# Gridline (centerline) ticks: west=46.5..east=493.5 (= 9.000 m), north=91.0..south=626.0 (= 10.778 m).
outline = [(42, 89), (497, 89), (497, 482), (347, 482), (347, 631), (133, 631), (133, 554), (42, 554)]
prism('Apartment structural slab', [(X(x), Y(y)) for x, y in outline], -0.21, 0.23, M['Slab'], 'Floors')
surface('Continuous substrate', outline, M['Grout'])
boxpx('Entrance landing - indicative', 42, 554, 133, 631, -0.17, 0.17, M['Terrace'], 'Floors', 0.01, 'keep')
boxpx('External air-conditioning ledge', 347, 482, 377, 622, -0.13, 0.14, M['Terrace'], 'Floors', 0.01, 'keep')

# Floors
floorgrid('Living and hallway / oak', [
    (50, 96, 175, 143),
    (50, 143, 199, 550),
    (175, 137, 199, 143),
    (199, 289, 398, 344),
    (294, 282, 334, 289),
    (294, 344, 334, 351),
    (398, 294, 406, 339),
], 'oak')
floorgrid('Bedroom 2 / oak', [(206, 143, 341, 282), (249, 96, 341, 143)], 'oak')
floorgrid('Master bedroom / oak', [(348, 96, 490, 282), (406, 282, 490, 344)], 'oak')
floorgrid('Bedroom 3 / oak', [(206, 351, 340, 475)], 'oak')
floorgrid('Kitchen / porcelain', [(141, 482, 273, 622), (141, 478, 199, 482)], 'tile')
floorgrid('Yard / porcelain', [(281, 482, 340, 622), (273, 533, 281, 574)], 'tile')
floorgrid('Bath 2 / porcelain', [(347, 351, 415, 475)], 'bath')
floorgrid('Master bath / porcelain', [(421, 351, 490, 475)], 'bath')
# North A/C compartment uses bare grey troweled cement screed (00:42)
floorgrid('North A-C compartment / cement screed', [(181, 96, 242, 137)], 'screed')
boxpx('A-C compartment upstand kerb', 181, 96, 242, 102, FLOOR_TOP - 0.005, 0.22, M['Slab'], 'Structure', 0.004, 'keep')
cube('A-C compartment floor drain', P(192, 108, FLOOR_TOP), (0.095, 0.095, 0.009), M['ACPlate'], 'Services', 0.003)

# Walls calibrated to floor plan.png measured thicknesses:
#   Exterior/party walls: 7.5-8 px (~150-160 mm)
#   Interior partitions: 7 px (~140 mm)
#   Bathroom dividing wall: 6 px (415..421, ~120 mm)
wallh('North facade', 42, 497, 92.5, 7.0,
      [(57, 167, 0.18, 2.52), (183, 240, 0.22, 2.66), (281, 319, 0.32, 2.48), (368, 436, 0.32, 2.50)],
      keep=True)
wallv('West party wall', 46.0, 89, 554, 8.0)
wallv('East party wall', 493.5, 89, 482, 7.5)
wallh('Entrance wall', 42, 137, 553.5, 7.5, [(55, 111, 0, 2.24)])
wallv('Kitchen entrance return', 137.0, 554, 631, 8.0)
# Kitchen south wall is full height; Yard south edge is a half-height concrete parapet (1.18 m, video 03:06-03:12)
wallh('Kitchen outer south wall', 133, 281, 626.5, 9.0)
boxpx('Yard south parapet wall', 281, 622, 347, 631, 0, 1.18, M['Slab'], 'Structure', 0.006, 'clip')
boxpx('Yard south parapet coping', 281, 621.2, 347, 631.8, 1.18, 0.04, M['Terrace'], 'Structure', 0.004, 'clip')
wallv('Yard outer east wall', 343.5, 482, 631, 7.5, skirting=False)
wallh('Bedrooms and bathrooms rear wall', 199, 497, 478.5, 7.5,
      [(299, 335, 0.90, 2.46), (350, 389, 1.77, 2.43), (426, 467, 1.77, 2.43)], skirting=False)
# Restore skirting only on Bedroom 3 inside face
boxpx('Bedroom 3 south wall skirting', 206, 474.2, 340, 475.0, FLOOR_TOP, 0.085, M['Skirting'], 'Skirting', 0.002)

wallh('A-C compartment enclosure', 174, 249, 139.5, 7.0, skirting=False)
wallv('A-C compartment bedroom edge', 245.0, 89, 143, 7.0, skirting=False)
boxpx('Bedroom 2 A-C wall skirting', 248.6, 96, 249.4, 143, FLOOR_TOP, 0.085, M['Skirting'], 'Skirting', 0.002)
boxpx('Living A-C south skirting', 174, 143.0, 249, 143.8, FLOOR_TOP, 0.085, M['Skirting'], 'Skirting', 0.002)
wallv('A-C compartment living edge', 177.5, 89, 140, 7.0, [(99, 134, 0, 2.20)], skirting=False)

wallv('Bedroom 2 west partition', 202.5, 143, 289, 7.0)
wallv('Bedroom 2 east partition', 344.5, 89, 289, 7.0)
wallh('Bedroom 2 hallway partition', 199, 348, 285.5, 7.0, [(294, 334, 0, 2.18)])
wallh('Master bedroom hallway partition', 348, 404, 285.5, 7.0)
wallv('Master bedroom entry', 402.0, 285, 347, 7.5, [(294, 339, 0, 2.18)])
wallh('Bedroom 3 hallway partition', 199, 347, 347.5, 7.0, [(294, 334, 0, 2.18)])
wallv('Bedroom 3 west partition', 202.5, 344, 482, 7.0)
wallv('Bedroom 3 east partition', 343.0, 344, 482, 7.0)
wallh('Bath 2 entry wall', 347, 418, 347.5, 7.0, [(353, 389, 0, 2.18)], skirting=False)
wallh('Master bath entry wall', 418, 497, 347.5, 7.0, [(426, 464, 0, 2.18)], skirting=False)
wallv('Bathroom dividing wall', 418.0, 344, 478, 6.0, skirting=False)
wallv('Yard kitchen partition', 277.0, 482, 626, 7.5, [(533, 574, 0, 2.18), (580, 616, 1.07, 2.43)], skirting=False)

# Boxed soil/service risers matching floor plan.png (Bath 2: 398..415, Master Bath: 472..490)
boxpx('Bath 2 boxed service riser', 398, 426, 415, 475, 0, BATH_HEIGHT, M['Wall'])
boxpx('Master bath boxed service riser', 472, 426, 490, 475, 0, BATH_HEIGHT, M['Wall'])

# Windows (no protruding sill shelf; single-pane for borrowed light & Bed 3 yard window)
window('Living / three-light facade window', 'x', 57, 167, 92.5, 0.18, 2.52, 3, keep=True)
window('Bedroom 2 / tall casement', 'x', 281, 319, 92.5, 0.32, 2.48, 1, keep=True)
window('Master / twin casement', 'x', 368, 436, 92.5, 0.32, 2.50, 2, keep=True)
window('Bedroom 3 / yard-facing window', 'x', 299, 335, 478.5, 0.90, 2.46, 1, single_pane=True)
window('Bath 2 / high frosted window', 'x', 350, 389, 478.5, 1.77, 2.43, 1, frost=True)
window('Master bath / high frosted window', 'x', 426, 467, 478.5, 1.77, 2.43, 1, frost=True)
window('Kitchen / yard borrowed light', 'y', 580, 616, 277.0, 1.07, 2.43, 1, single_pane=True)

# North A/C compartment dark angled vertical louvre blades + mid-height bracing bar + rainwater downpipe (00:40-00:46)
for lx in range(184, 239, 4):
    blade = boxpx('A-C facade vertical louvre', lx, 89.5, lx + 1.0, 95.8, 0.25, 2.40, M['Louvre'], 'Windows', 0.001, 'keep')
    blade.rotation_euler.z = math.radians(24)
boxpx('A-C louvre mid bracing bar', 183, 91.5, 240, 93.8, 1.38, 0.045, M['Louvre'], 'Windows', 0.002, 'keep')
cyl('A-C rainwater downpipe', P(234, 106, HEIGHT / 2), 0.070, HEIGHT - 0.05, M['PVC'], 'Services')
pipe('A-C ceiling drain branch',
     [P(234, 106, HEIGHT - 0.26), P(205, 106, HEIGHT - 0.26), P(194, 106, HEIGHT - 0.26), P(194, 106, HEIGHT - 0.36)],
     0.055, M['PVC'], 'Services')
cyl('A-C inspection cap', P(194, 106, HEIGHT - 0.37), 0.062, 0.04, M['PVC'], 'Services')
cyl('A-C pipe tee collar', P(234, 106, HEIGHT - 0.26), 0.082, 0.16, M['PVC'], 'Services')

# Doors (8 total, 5 mm undercut from FLOOR_TOP — zero light leak!)
for _spec in DOOR_SPECS:
    door(**_spec)

# Entrance door closer, threshold, floor door-stopper, distribution board & fire extinguisher (00:50, 02:54)
boxpx('Entrance threshold', 55, 550.5, 111, 557.5, 0.0, FLOOR_TOP + 0.005, M['Slab'], 'Doors', 0.002)
cube('Entrance door closer', P(71, 549.5, 2.13), (0.22, 0.055, 0.040), M['Chrome'], 'Doors', 0.006)
pipe('Door closer arm', [P(71, 549.0, 2.16), P(82, 545.2, 2.20), P(91, 550.0, 2.22)], 0.008, M['Chrome'], 'Doors')
cyl('Entrance floor door stopper', P(58, 535, FLOOR_TOP + 0.022), 0.016, 0.044, M['Chrome'], 'Doors')
boxpx('Electrical distribution board', 116, 548.2, 130, 552.4, 2.04, 0.40, M['Skirting'], 'Services', 0.006)
boxpx('Distribution board recessed cover', 117, 547.6, 129, 548.2, 2.08, 0.31, M['ACPlate'], 'Services', 0.004)
cyl('Fire extinguisher cylinder', P(122, 545.5, 1.04), 0.067, 0.36, M['Red'])
ellipsoid('Extinguisher shoulder', P(122, 545.5, 1.23), (0.133, 0.133, 0.080), M['Red'], 'Services')
cyl('Extinguisher neck', P(122, 545.5, 1.275), 0.023, 0.065, M['Chrome'])
cube('Extinguisher lever', P(122, 545.5, 1.32), (0.12, 0.024, 0.013), M['Dark'], 'Services', 0.004)
pipe('Extinguisher hose', [P(122, 545.5, 1.30), P(117, 544.5, 1.25), P(116, 544.5, 0.91)], 0.010, M['Dark'])
cube('Extinguisher label', P(122, 542.1, 1.04), (0.085, 0.006, 0.16), M['Skirting'], 'Services', 0.003)

# Kitchen base cabinets (02:54-03:00):
# Looking south from living room: LEFT = EAST (kx2, yard side), RIGHT = WEST (kx1).
#   i=4 (leftmost, sink): base door
#   i=3 (second from left): 3-drawer stack with recessed aluminum finger-pull channels
#   i=2, 1, 0 (right 3): base doors
kx1, kx2 = X(142), X(272)
ky = Y(622)
cw = kx2 - kx1
mod_w = cw / 5
cube('Kitchen cabinet carcass', ((kx1 + kx2) / 2, ky + 0.31, 0.455), (cw, 0.60, 0.75), M['Dark'], 'Kitchen', 0.005)
cube('Kitchen recessed plinth', ((kx1 + kx2) / 2, ky + 0.285, FLOOR_TOP + 0.055), (cw - 0.04, 0.49, 0.11), M['Frame'], 'Kitchen', 0.002)
for i in range(5):
    xx = kx1 + mod_w * (i + 0.5)
    if i == 3:
        for j in range(3):
            zc = 0.19 + j * 0.211 + 0.10
            cube('Kitchen / drawer %d' % (j + 1), (xx, ky + 0.62, zc),
                 (mod_w - 0.006, 0.021, 0.195), M['Cabinet'], 'Kitchen', 0.003)
            # Recessed aluminum finger-pull channel at top edge of each drawer
            cube('Kitchen / drawer channel %d' % (j + 1), (xx, ky + 0.614, zc + 0.097),
                 (mod_w - 0.010, 0.016, 0.014), M['Chrome'], 'Kitchen', 0.001)
    else:
        cube('Kitchen / base door %d' % (i + 1), (xx, ky + 0.62, 0.488),
             (mod_w - 0.006, 0.021, 0.664), M['Cabinet'], 'Kitchen', 0.003)
cube('Kitchen continuous finger rail', ((kx1 + kx2) / 2, ky + 0.619, 0.822), (cw, 0.018, 0.022), M['Chrome'], 'Kitchen', 0.001)

# Pale worktop with real cut-out for dark gunmetal/charcoal single-bowl sink
counter = cube('Kitchen pale solid worktop', ((kx1 + kx2) / 2, ky + 0.335, 0.87), (cw + 0.015, 0.67, 0.055), M['Counter'], 'Kitchen', 0.006)
cube('Kitchen rear worktop upstand', ((kx1 + kx2) / 2, ky + 0.016, 0.916), (cw + 0.010, 0.020, 0.040), M['Counter'], 'Kitchen', 0.003)
sinkx = kx1 + mod_w * 4.48  # Centered cleanly in leftmost (east, i=4) module near yard window
sinky = ky + 0.34
cutter = cube('temporary sink cutout', (sinkx, sinky, 0.88), (0.48, 0.40, 0.30), None, 'Kitchen', 0.025)
bpy.context.view_layer.objects.active = cutter
for mod in list(cutter.modifiers):
    bpy.ops.object.modifier_apply(modifier=mod.name)
bo = counter.modifiers.new('Actual sink opening', 'BOOLEAN')
bo.operation = 'DIFFERENCE'
bo.object = cutter
bpy.context.view_layer.objects.active = counter
bpy.ops.object.modifier_apply(modifier=bo.name)
bpy.data.objects.remove(cutter, do_unlink=True)

cube('Gunmetal sink bottom', (sinkx, sinky, 0.72), (0.45, 0.37, 0.025), M['SinkDark'], 'Kitchen', 0.015)
for xx in (-0.235, 0.235):
    cube('Gunmetal sink side', (sinkx + xx, sinky, 0.797), (0.012, 0.39, 0.155), M['SinkDark'], 'Kitchen', 0.005)
for yy in (-0.195, 0.195):
    cube('Gunmetal sink end', (sinkx, sinky + yy, 0.797), (0.48, 0.012, 0.155), M['SinkDark'], 'Kitchen', 0.005)
cyl('Sink drain', (sinkx, sinky, 0.738), 0.032, 0.008, M['Chrome'], 'Kitchen')

# Sleek chrome gooseneck mixer
points = [(sinkx, sinky - 0.235, 0.90), (sinkx, sinky - 0.235, 1.13)]
for i in range(17):
    a = math.pi - math.pi * i / 16
    points.append((sinkx, sinky - 0.125 + 0.11 * math.cos(a), 1.13 + 0.11 * math.sin(a)))
points.append((sinkx, sinky - 0.015, 1.07))
pipe('Kitchen gooseneck mixer', points, 0.011, M['Chrome'], 'Kitchen')
cyl('Kitchen mixer base', (sinkx, sinky - 0.235, 0.915), 0.025, 0.052, M['Chrome'], 'Kitchen')

def walltiles(name, axis, lo, hi, fixed, z1, z2, mat, col, tile_w=0.60, tile_h=0.30):
    u = lo
    while u < hi - 0.001:
        ue = min(hi, u + tile_w)
        zz = z1
        while zz < z2 - 0.001:
            ze = min(z2, zz + tile_h)
            dims = (ue - u - 0.002, 0.012, ze - zz - 0.002) if axis == 'x' else (0.012, ue - u - 0.002, ze - zz - 0.002)
            loc = ((u + ue) / 2, fixed, (zz + ze) / 2) if axis == 'x' else (fixed, (u + ue) / 2, (zz + ze) / 2)
            cube(name, loc, dims, mat, col, 0.001)
            zz = ze
        u = ue

# Subtle 300 x 600 mm warm beige-taupe satin backsplash tiles (02:56)
walltiles('Kitchen / backsplash tile', 'x', kx1, kx2, ky + 0.008, 0.935, 1.56, M['Backsplash'], 'Kitchen', 0.60, 0.30)

def basin(name, x, y, col):
    """Clean bmesh rectangular wall-hung ceramic basin (no boolean artifacts)."""
    w, d, h = 0.46, 0.52, 0.155
    t = 0.038  # rim thickness
    z_bot, z_top = 0.725, 0.725 + h
    z_floor = 0.755
    bm = bmesh.new()
    # Outer rectangle corners (x, y)
    ox0, ox1 = x - w / 2, x + w / 2
    oy0, oy1 = y - d / 2, y + d / 2
    # Inner bowl top corners (extra rear deck for pillar mixer)
    ix0, ix1 = ox0 + t, ox1 - 0.095
    iy0, iy1 = oy0 + t, oy1 - t
    # Inner bowl sloped floor corners
    bx0, bx1 = ix0 + 0.045, ix1 - 0.045
    by0, by1 = iy0 + 0.055, iy1 - 0.055

    def ring(x0, x1, y0, y1, z):
        return [bm.verts.new((x0, y0, z)), bm.verts.new((x1, y0, z)),
                bm.verts.new((x1, y1, z)), bm.verts.new((x0, y1, z))]

    outer_bot = ring(ox0, ox1, oy0, oy1, z_bot)
    outer_top = ring(ox0, ox1, oy0, oy1, z_top)
    inner_top = ring(ix0, ix1, iy0, iy1, z_top)
    inner_bot = ring(bx0, bx1, by0, by1, z_floor)

    # Bottom cap
    bm.faces.new(list(reversed(outer_bot)))
    # Outer side walls + top rim deck + inner sloped bowl walls
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([outer_bot[i], outer_bot[j], outer_top[j], outer_top[i]])
        bm.faces.new([outer_top[i], outer_top[j], inner_top[j], inner_top[i]])
        bm.faces.new([inner_top[i], inner_top[j], inner_bot[j], inner_bot[i]])
    # Inner bowl bottom
    bm.faces.new(inner_bot)

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(name + ' / ceramic basin')
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name + ' / ceramic basin', me)
    COL[col].objects.link(o)
    me.materials.append(M['Ceramic'])
    o['cutaway'] = 'clip'
    bev = o.modifiers.new('Soft ceramic edges', 'BEVEL')
    bev.width = 0.008
    bev.segments = 3
    for p in me.polygons:
        p.use_smooth = False

    # Drain waste, overflow, centered chrome pillar mixer, bottle trap
    cx_bowl = (bx0 + bx1) / 2
    cyl(name + ' / waste', (cx_bowl, y, z_floor + 0.003), 0.022, 0.006, M['Chrome'], col)
    cyl(name + ' / bottle trap', (x + 0.06, y, 0.56), 0.032, 0.21, M['Chrome'], col)
    pipe(name + ' / waste to wall', [(x + 0.06, y, 0.48), (x + 0.29, y, 0.48)], 0.020, M['Chrome'], col)
    cyl(name + ' / mixer', (x + 0.175, y, z_top + 0.075), 0.020, 0.15, M['Chrome'], col)
    cube(name + ' / mixer spout', (x + 0.11, y, z_top + 0.112), (0.15, 0.028, 0.024), M['Chrome'], col, 0.005)
    cube(name + ' / mixer lever', (x + 0.175, y, z_top + 0.162), (0.10, 0.020, 0.011), M['Chrome'], col, 0.003)

def toilet(name, x, y, col):
    """Close-coupled ceramic WC flush to slim plumbing ledge, with closed lid & bidet spray (02:12)."""
    vs = []; fs = []; segments = 48
    rings = [
        (0.08, 0.13, 0.14, 0.06),
        (0.16, 0.18, 0.145, 0.01),
        (0.30, 0.285, 0.175, -0.03),
        (0.40, 0.305, 0.185, -0.03),
        (0.42, 0.298, 0.182, -0.03),
        (0.42, 0.240, 0.135, -0.04),
        (0.32, 0.205, 0.112, -0.035),
        (0.24, 0.095, 0.075, -0.02),
    ]
    for z, rx, ry, cx in rings:
        for i in range(segments):
            a = 2 * math.pi * i / segments
            vs.append((x + cx + rx * math.cos(a), y + ry * math.sin(a), z))
    for j in range(len(rings) - 1):
        for i in range(segments):
            fs.append((j * segments + i, j * segments + (i + 1) % segments,
                       (j + 1) * segments + (i + 1) % segments, (j + 1) * segments + i))
    fs.append(tuple(range((len(rings) - 1) * segments, len(rings) * segments)))
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    me.update()
    o = bpy.data.objects.new(name + ' / bowl', me)
    COL[col].objects.link(o)
    me.materials.append(M['Ceramic'])
    o['cutaway'] = 'clip'
    for p in me.polygons:
        p.use_smooth = True

    # Slim rounded-corner cistern flush to plumbing ledge
    cube(name + ' / cistern', (x + 0.265, y, 0.625), (0.17, 0.355, 0.43), M['Ceramic'], col, 0.042)
    cube(name + ' / cistern lid', (x + 0.265, y, 0.850), (0.182, 0.368, 0.026), M['Ceramic'], col, 0.012)
    cyl(name + ' / dual flush', (x + 0.265, y, 0.867), 0.026, 0.008, M['Chrome'], col)

    # Proper layered white seat + closed lid
    seat = ellipsoid(name + ' / seat', (x - 0.032, y, 0.432), (0.58, 0.365, 0.028), M['Ceramic'], col)
    lid = ellipsoid(name + ' / lid', (x - 0.028, y, 0.452), (0.57, 0.358, 0.024), M['Ceramic'], col)
    seat['cutaway'] = 'clip'
    lid['cutaway'] = 'clip'

    # Wall-mounted chrome bidet spray + flexible hose between basin and toilet (02:12)
    cyl(name + ' / bidet holder', (x + 0.32, y + 0.26, 0.60), 0.022, 0.04, M['Chrome'], col, (-1, 0, 0))
    cyl(name + ' / bidet spray head', (x + 0.29, y + 0.26, 0.62), 0.014, 0.11, M['Chrome'], col, (0, 0, 1))
    pipe(name + ' / bidet hose',
         [(x + 0.31, y + 0.26, 0.56), (x + 0.26, y + 0.28, 0.26),
          (x + 0.21, y + 0.29, 0.16), (x + 0.19, y + 0.28, 0.34), (x + 0.29, y + 0.26, 0.56)],
         0.009, M['Chrome'], col)

def bathroom(col, xl, xr, door_a, door_b, window_a, window_b, riser_start):
    xmin, xmax = X(xl), X(xr)
    ynorth, ysouth = Y(351), Y(475)
    walltiles(col + ' / west wall tiles', 'y', ysouth, ynorth, xmin + 0.008, FLOOR_TOP, 2.52, M['Bath light'], col)
    walltiles(col + ' / east wall tiles', 'y', Y(426), ynorth, xmax - 0.008, FLOOR_TOP, 2.52, M['Bath tile'], col)
    walltiles(col + ' / north tiles left', 'x', xmin, X(door_a), ynorth - 0.008, FLOOR_TOP, 2.18, M['Bath light'], col)
    walltiles(col + ' / north tiles right', 'x', X(door_b), xmax, ynorth - 0.008, FLOOR_TOP, 2.18, M['Bath light'], col)
    walltiles(col + ' / north lintel tiles', 'x', xmin, xmax, ynorth - 0.008, 2.18, 2.52, M['Bath light'], col)
    walltiles(col + ' / south tiles below window', 'x', xmin, X(riser_start), ysouth + 0.008, FLOOR_TOP, 1.77, M['Bath light'], col)
    walltiles(col + ' / south tiles above window', 'x', xmin, X(riser_start), ysouth + 0.008, 2.43, 2.52, M['Bath light'], col)
    for a, b in [(xl, window_a), (window_b, riser_start)]:
        if b > a:
            walltiles(col + ' / window side tiles', 'x', X(a), X(b), ysouth + 0.008, 1.77, 2.43, M['Bath light'], col)
    walltiles(col + ' / riser side tiles', 'y', ysouth, Y(426), X(riser_start) - 0.008, FLOOR_TOP, 2.52, M['Bath tile'], col)
    walltiles(col + ' / riser end tiles', 'x', X(riser_start), xmax, Y(426) + 0.008, FLOOR_TOP, 2.52, M['Bath tile'], col)

    # Slim 0.13 m plumbing ledge matching floor plan.png & video (02:12, 02:38)
    ledge_d = 0.13
    ledge_h = 0.95
    cube(col + ' / concealed cistern ledge',
         (xmax - ledge_d / 2, (Y(426) + ynorth) / 2, FLOOR_TOP + ledge_h / 2),
         (ledge_d, ynorth - Y(426), ledge_h), M['Bath tile'], col, 0.003)
    cube(col + ' / ledge cap',
         (xmax - ledge_d / 2 - 0.01, (Y(426) + ynorth) / 2, FLOOR_TOP + ledge_h + 0.011),
         (ledge_d + 0.02, ynorth - Y(426), 0.022), M['Bath tile'], col, 0.003)

    # Wall-hung basin and close-coupled WC flush to slim ledge
    basin(col + ' basin', xmax - ledge_d - 0.24, Y(375), col)
    toilet(col + ' WC', xmax - ledge_d - 0.35, Y(406), col)

    # Concealed wall-mounted shower on riser face (02:08, 02:44) — no exposed vertical riser pipe!
    rx = X(riser_start) - 0.012
    ry = Y(452)
    cyl(col + ' / shower mixer plate', (rx, ry, 1.05), 0.068, 0.018, M['Chrome'], col, (-1, 0, 0))
    cyl(col + ' / shower mixer stem', (rx - 0.028, ry, 1.05), 0.022, 0.055, M['Chrome'], col, (-1, 0, 0))
    cube(col + ' / shower mixer handle', (rx - 0.058, ry, 1.05), (0.016, 0.11, 0.024), M['Chrome'], col, 0.004)
    # Wall-mounted curved shower arm + tilted chrome showerhead high on riser wall
    cyl(col + ' / shower arm flange', (rx, ry, 2.08), 0.032, 0.016, M['Chrome'], col, (-1, 0, 0))
    pipe(col + ' / shower arm',
         [(rx, ry, 2.08), (rx - 0.20, ry, 2.08), (rx - 0.30, ry, 2.03)],
         0.011, M['Chrome'], col)
    cyl(col + ' / showerhead', (rx - 0.32, ry, 1.99), 0.072, 0.020, M['Chrome'], col, (0.45, 0, 1))

    # Square chrome floor trap in shower corner beside riser (02:06, 02:46)
    fx, fy = xmin + 0.22, ysouth + 0.22
    cube(col + ' / shower floor drain', (fx, fy, FLOOR_TOP - 0.001), (0.10, 0.10, 0.008), M['Chrome'], col, 0.004)
    for i in range(5):
        cube(col + ' / drain slots', (fx - 0.03 + i * 0.015, fy, FLOOR_TOP + 0.004), (0.004, 0.068, 0.002), M['Dark'], col)
    cyl(col + ' / robe hook', (xmin + 0.035, ynorth - 0.30, 1.58), 0.024, 0.032, M['Chrome'], col, (1, 0, 0))

    # Ceiling access hatch outline (450 x 450 mm) above shower zone (02:42-02:44)
    hx, hy = (xmin + X(riser_start)) / 2, ysouth + 0.38
    for dx in (-0.225, 0.225):
        cube(col + ' / ceiling hatch edge', (hx + dx, hy, BATH_HEIGHT - 0.004), (0.008, 0.458, 0.008), M['Frame'], 'Ceilings', cut='omit')
    for dy in (-0.225, 0.225):
        cube(col + ' / ceiling hatch edge', (hx, hy + dy, BATH_HEIGHT - 0.004), (0.458, 0.008, 0.008), M['Frame'], 'Ceilings', cut='omit')

bathroom('Bath 2', 347, 415, 353, 389, 350, 389, 398)
bathroom('Master Bath', 421, 490, 426, 464, 426, 467, 472)

# Yard vertical white PVC soil/waste pipes (03:08-03:12), wall bibcock (03:16-03:24), floor trap, and exterior A/C ledge parapet
cyl('Yard PVC soil pipe 1', P(334, 616, HEIGHT / 2), 0.056, HEIGHT, M['PVC'], 'Services')
cyl('Yard PVC soil pipe 2', P(334, 608, HEIGHT / 2), 0.042, HEIGHT, M['PVC'], 'Services')
pipe('Yard bib tap', [P(284, 594, 0.98), P(289, 594, 0.98), P(290.5, 594, 0.93)], 0.015, M['Chrome'], 'Services')
cyl('Yard tap flange', P(281.5, 594, 0.98), 0.026, 0.012, M['Chrome'], 'Services', (1, 0, 0))
cube('Yard tap lever handle', P(287.5, 594, 1.02), (0.068, 0.014, 0.014), M['Chrome'], 'Services', 0.003)
cube('Yard floor trap', P(329, 495, FLOOR_TOP + 0.002), (0.11, 0.11, 0.010), M['Chrome'], 'Services', 0.003)
boxpx('A-C ledge parapet', 374, 482, 377, 622, 0.015, 1.10, M['Wall'], 'Structure', 0.005)
boxpx('A-C ledge south upstand', 347, 619, 377, 622, 0.015, 1.10, M['Wall'], 'Structure', 0.005)

# Electrical sockets, switches, high-level 15A AC sockets & FUTURE A/C PIPE wall plates (from electrical.png & video)
def _plate_basis(facing):
    if facing == '+x':
        return 'x', Vector((0, 1, 0)), Vector((1, 0, 0))
    if facing == '-x':
        return 'x', Vector((0, 1, 0)), Vector((-1, 0, 0))
    if facing == '+y':
        return 'y', Vector((1, 0, 0)), Vector((0, 1, 0))
    if facing == '-y':
        return 'y', Vector((1, 0, 0)), Vector((0, -1, 0))
    raise ValueError(f'Invalid facing: {facing}')

def _plate_dims(axis, width, depth, height):
    return (width, depth, height) if axis == 'y' else (depth, width, height)

def socket(name, px, py, z, facing='-y', double=False, ac_plate=False, wall_offset=0.0):
    axis, tangent, normal = _plate_basis(facing)
    w = 0.145 if double else 0.086
    d = 0.012
    h = 0.086
    p = Vector(P(px, py, z)) + normal * (wall_offset + d / 2)
    cube(name, p, _plate_dims(axis, w, d, h), M['ACPlate'], 'Services', 0.0025)
    if ac_plate:
        return
    for du in ([-0.036, 0.036] if double else [0.0]):
        for offset, zz in [(0.0, 0.016), (-0.013, -0.013), (0.013, -0.013)]:
            loc = p + tangent * (du + offset) + normal * (d / 2 + 0.0012) + Vector((0, 0, zz))
            cube(name + ' / socket slot', loc, _plate_dims(axis, 0.005, 0.0025, 0.011), M['Dark'], 'Services', 0.0005)

def switch_plate(name, px, py, z, facing='-y', gangs=1, isolator=False, paired_wh=False, width=None, wall_offset=0.0):
    axis, tangent, normal = _plate_basis(facing)
    w = width if width is not None else (0.132 if paired_wh else 0.086)
    d = 0.012
    h = 0.086
    p = Vector(P(px, py, z)) + normal * (wall_offset + d / 2)
    cube(name, p, _plate_dims(axis, w, d, h), M['ACPlate'], 'Services', 0.0025)
    front = p + normal * (d / 2)

    if paired_wh:
        # Left: compact bath light rocker; Right: 20A water heater isolator rocker + red neon strip
        left_c = front - tangent * (w * 0.24)
        right_c = front + tangent * (w * 0.21)
        cube(name + ' / light bezel', left_c + normal * 0.0012, _plate_dims(axis, 0.022, 0.002, 0.044), M['Dark'], 'Services', 0.0005)
        cube(name + ' / light rocker', left_c + normal * 0.0038, _plate_dims(axis, 0.018, 0.0055, 0.038), M['Skirting'], 'Services', 0.001)
        cube(name + ' / WH bezel', right_c + normal * 0.0012, _plate_dims(axis, 0.030, 0.002, 0.044), M['Dark'], 'Services', 0.0005)
        cube(name + ' / WH rocker', right_c + normal * 0.0038, _plate_dims(axis, 0.025, 0.006, 0.038), M['Skirting'], 'Services', 0.001)
        cube(name + ' / WH neon', right_c + normal * 0.0022 + Vector((0, 0, 0.029)), _plate_dims(axis, 0.022, 0.0035, 0.006), M['Red'], 'Services', 0.0005)
        return

    if isolator:
        # 20A AC / water heater double-pole isolator switch with red neon indicator
        cube(name + ' / bezel', front + normal * 0.0012, _plate_dims(axis, 0.032, 0.002, 0.044), M['Dark'], 'Services', 0.0005)
        cube(name + ' / rocker', front + normal * 0.0038, _plate_dims(axis, 0.026, 0.006, 0.038), M['Skirting'], 'Services', 0.001)
        cube(name + ' / neon', front + normal * 0.0022 + Vector((0, 0, 0.029)), _plate_dims(axis, 0.022, 0.0035, 0.006), M['Red'], 'Services', 0.0005)
        return

    # 1-, 2-, or 3-gang BS rocker switch plate (86 x 86 mm)
    span = min(w - 0.026, 0.056)
    gap = 0.004
    rw = (span - gap * (gangs - 1)) / gangs
    bezel_w = span + 0.006
    cube(name + ' / bezel', front + normal * 0.0012, _plate_dims(axis, bezel_w, 0.002, 0.044), M['Dark'], 'Services', 0.0005)
    for i in range(gangs):
        du = -span / 2 + rw * (i + 0.5) + gap * i
        rc = front + tangent * du + normal * 0.0038
        cube(name + f' / rocker {i + 1}', rc, _plate_dims(axis, rw, 0.0055, 0.038), M['Skirting'], 'Services', 0.001)

# 13A sockets & 15A AC power points (coordinates on exact inner wall faces, facing into room)
for label, x, y, z, facing, double, off in [
    ('Living low socket', 50.0, 224, 0.31, '+x', True, 0.0),
    ('Living TV outlet', 50.0, 282, 0.31, '+x', True, 0.0),
    ('Living east socket', 199.0, 200, 0.31, '-x', True, 0.0),
    ('Dining outlet', 50.0, 442, 0.31, '+x', True, 0.0),
    ('Bedroom 2 socket', 206.0, 190, 0.31, '+x', True, 0.0),
    ('Bedroom 2 socket north', 328, 96.0, 0.31, '-y', False, 0.0),
    ('Master socket', 489.75, 195, 0.31, '-x', True, 0.0),
    ('Bedroom 3 socket', 206.0, 409, 0.31, '+x', True, 0.0),
    ('Kitchen counter socket', 160, 622.0, 1.16, '+y', True, 0.014),  # flush on backsplash tiles
    ('Kitchen cooker hood socket', 208, 622.0, 1.98, '+y', False, 0.0),
    ('Yard washer point', 280.75, 522.0, 1.18, '+x', False, 0.0),
    # High-level 15A AC power sockets (01:18, 01:38, 02:26)
    ('Bedroom 2 AC power point', 274, 282.0, 2.38, '+y', False, 0.0),
    ('Bedroom 3 AC power point', 274, 351.0, 2.38, '-y', False, 0.0),
    ('Master AC power point', 405.75, 316, 2.38, '+x', False, 0.0),
]:
    socket(label, x, y, z, facing, double, wall_offset=off)

# Wall switches & 20A isolators calibrated directly to references/electrical.png (flush on inner wall faces)
for spec in [
    # Entrance: north face of Entrance wall (py=549.75), east of fire extinguisher (clear of x=125.33) & corner (133.0)
    dict(name='Entrance switches', px=128.5, py=549.75, z=1.22, facing='+y', gangs=3),
    # Living / Dining: west face of Bedroom 2 west partition (px=199.0), north of hallway opening (y=289)
    dict(name='Living switches', px=199.0, py=254.0, z=1.22, facing='-x', gangs=3),
    dict(name='Living AC isolator', px=199.0, py=265.9, z=1.22, facing='-x', isolator=True),
    # Hallway: west end of Bedroom 3 hallway partition, north face (py=344.0)
    dict(name='Hallway switch', px=208.5, py=344.0, z=1.22, facing='+y', gangs=1),
    # Bedroom 2: north face of Bedroom 2 hallway partition (py=282.0), west of door (294)
    dict(name='Bedroom 2 switches', px=275.5, py=282.0, z=1.22, facing='+y', gangs=2),
    dict(name='Bedroom 2 AC isolator', px=282.0, py=282.0, z=1.22, facing='+y', isolator=True),
    # Bedroom 3: south face of Bedroom 3 hallway partition (py=351.0), west of door (294)
    dict(name='Bedroom 3 AC isolator', px=269.6, py=351.0, z=1.22, facing='-y', isolator=True),
    dict(name='Bedroom 3 switches', px=277.5, py=351.0, z=1.22, facing='-y', gangs=2),
    # Master bedroom: north face of Master hallway partition (py=282.0)
    dict(name='Master switches', px=387.5, py=282.0, z=1.22, facing='+y', gangs=3),
    dict(name='Master AC isolator', px=395.5, py=282.0, z=1.22, facing='+y', isolator=True),
    # Bath 2: hallway (north) face of Bath 2 entry wall (py=344.0), between door jamb (390.6) & Master wall (398.25)
    dict(name='Bath 2 switches', px=394.4, py=344.0, z=1.22, facing='+y', paired_wh=True),
    # Master bath: Master vestibule (north) face of Master bath entry wall (py=344.0), west of door jamb (424.4)
    dict(name='Master bath switches', px=412.5, py=344.0, z=1.22, facing='+y', gangs=2),
    dict(name='Master bath WH isolator', px=417.8, py=344.0, z=1.22, facing='+y', isolator=True),
    # Yard light switch: Kitchen (west) face of Yard partition (px=273.25), pier between door jamb (575.6) & window (580.0)
    dict(name='Yard light switch', px=273.25, py=577.8, z=1.22, facing='-x', gangs=1, width=0.080),
]:
    switch_plate(**spec)

# "FUTURE A/C PIPE" wall access plates (01:08, 01:22, 01:38)
for name, x, y, z, facing in [
    ('Hallway FUTURE AC PIPE plate', 340, 344.0, 2.48, '+y'),
    ('Bedroom 2 FUTURE AC PIPE plate', 248.5, 130, 2.48, '+x'),
    ('Master FUTURE AC PIPE plate', 348.0, 144, 2.48, '+x'),
]:
    socket(name, x, y, z, facing, False, ac_plate=True)

# Ceiling PVC conduit drops & fan mounting hooks (from electrical.png & video 00:06, 00:54-00:56, 01:20, 01:48, 02:16)
for name, px, py, has_fan in [
    ('Living', 118, 224, True),
    ('Dining', 118, 404, False),
    ('Entrance', 88, 520, False),
    ('Bedroom 2', 272, 192, True),
    ('Bedroom 3', 272, 412, True),
    ('Master', 418, 198, True),
    ('Hall', 344, 316, False),
    ('Kitchen', 206, 552, False),
]:
    cyl(name + ' / ceiling rose', P(px, py, HEIGHT - 0.018), 0.058, 0.022, M['ACPlate'], 'Ceilings', cut='omit')
    pipe(name + ' / PVC conduit drop', [P(px, py, HEIGHT - 0.028), P(px + 0.8, py, HEIGHT - 0.22)], 0.010, M['PVC'], 'Ceilings', 'omit')
    if has_fan:
        pipe(name + ' / fan hook', [P(px - 2.5, py, HEIGHT - 0.01), P(px - 2.5, py, HEIGHT - 0.085), P(px - 1.2, py, HEIGHT - 0.095)], 0.006, M['Frame'], 'Ceilings', 'omit')

# Flat ceilings right up to the north facade (NO invented north window bulkheads!)
for name, rect, height in [
    ('Living and rooms', outline, HEIGHT),
    ('Bath 2', [(347, 351), (415, 351), (415, 475), (347, 475)], BATH_HEIGHT),
    ('Master bath', [(421, 351), (490, 351), (490, 475), (421, 475)], BATH_HEIGHT),
]:
    o = prism(name + ' / ceiling', [(X(x), Y(y)) for x, y in rect], height, 0.12, M['Wall'], 'Ceilings', cut='omit')

# Observed structural drop beams only:
boxpx('Entry ceiling downstand', 50, 540, 199, 554, 2.60, HEIGHT - 2.60, M['Wall'], 'Ceilings', 0.004, 'omit')
boxpx('Hallway entry drop lintel', 199, 286, 206, 348, 2.62, HEIGHT - 2.62, M['Wall'], 'Ceilings', 0.004, 'omit')
boxpx('Master entry vestibule ceiling drop beam', 348, 282, 490, 294, 2.55, HEIGHT - 2.55, M['Wall'], 'Ceilings', 0.004, 'omit')

def camera(name, loc, target, lens=24, ortho=None):
    ca = bpy.data.cameras.new(name)
    o = bpy.data.objects.new(name, ca)
    COL['Cameras'].objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()
    ca.lens = lens
    ca.clip_start = 0.05
    ca.clip_end = 300
    if ortho:
        ca.type = 'ORTHO'
        ca.ortho_scale = ortho
    return o

cams = {
    'living': camera('Living - towards facade', P(116, 526, 1.50), P(116, 94, 1.24), 22),
    'entrance': camera('Living - towards entrance', P(112, 136, 1.52), P(116, 550, 1.38), 24),
    'kitchen': camera('Kitchen - fitted base cabinets', P(185, 492, 1.50), P(212, 622, 0.98), 21),
    'master': camera('Master bedroom', P(474, 326, 1.52), P(395, 96, 1.34), 22),
    'bedroom2': camera('Bedroom 2', P(225, 265, 1.52), P(300, 98, 1.32), 21),
    'bedroom3': camera('Bedroom 3', P(222, 368, 1.52), P(315, 475, 1.35), 21),
    'bath': camera('Bath 2 - fittings', P(374, 356, 1.48), P(386, 452, 1.12), 18),
    'master_bath': camera('Master Bath - fittings', P(448, 356, 1.48), P(460, 452, 1.12), 18),
    'dollhouse': camera('Apartment - cutaway overview', (-10, -13, 21), (4.5, 5.2, 1.2), ortho=18.7),
    'plan': camera('Apartment - top plan', (4.58, 5.65, 24), (4.58, 5.65, 0), ortho=14.4),
}

def area(name, loc, target, power, size, color=(1, 1, 1), size_y=None):
    da = bpy.data.lights.new(name, 'AREA')
    da.energy = power
    da.shape = 'RECTANGLE'
    da.size = size
    da.size_y = size_y or size
    da.color = color
    o = bpy.data.objects.new(name, da)
    COL['Lighting'].objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()
    return o

world = bpy.data.worlds.new('Soft overcast daylight')
scene.world = world
world.use_nodes = True
area('Living window daylight', P(112, 74, 1.85), P(112, 335, 1.0), 380, 2.2, (0.86, 0.92, 1.0), 2.2)
area('Bedroom 2 window daylight', P(300, 78, 1.55), P(275, 240, 1.0), 160, 0.82, (0.86, 0.92, 1.0), 1.9)
area('Master window daylight', P(402, 78, 1.75), P(422, 245, 1.0), 270, 1.35, (0.86, 0.92, 1.0), 1.9)
area('Service court daylight', P(314, 650, 2.1), P(312, 535, 1.0), 180, 1.3, (0.90, 0.94, 1.0), 1.7)
area('Bedroom 3 borrowed daylight', P(317, 492, 1.85), P(275, 390, 1.0), 120, 0.72, (0.92, 0.96, 1.0), 1.3)
for name, px, py, power in [
    ('Living', 114, 298, 42), ('Kitchen', 210, 540, 52), ('Bedroom 2', 272, 218, 26),
    ('Bedroom 3', 276, 414, 30), ('Master', 419, 224, 32), ('Hall', 347, 314, 24),
    ('Bath 2', 376, 400, 38), ('Master bath', 452, 400, 38), ('Yard', 312, 550, 24),
]:
    h = BATH_HEIGHT - 0.10 if 'bath' in name.lower() else HEIGHT - 0.12
    area(name + ' / photographic bounce fill', P(px, py, h), P(px, py, 0), power, 0.85, (1.0, 0.96, 0.90))

def configure(sc, samples=64):
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 6
    sc.cycles.transparent_max_bounces = 8
    sc.render.resolution_x = 1500
    sc.render.resolution_y = 1100
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.exposure = 0.35
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.length_unit = 'METERS'
    sc.unit_settings.scale_length = 1.0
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
                    sc.cycles.device = 'GPU'
                    break
            except Exception:
                continue
    except Exception as exc:
        print('CPU fallback', exc)

configure(scene)
scene.camera = cams['living']

# Exact computed dimensions for validation & documentation
grid_w_m = X(TICK_X2) - X(TICK_X1)
grid_d_m = Y(TICK_Y1) - Y(TICK_Y2)
slab_w_m = X(497) - X(42)
slab_d_m = Y(89) - Y(631)

def room_dims(x1, y1, x2, y2):
    return [round(abs(X(x2) - X(x1)), 3), round(abs(Y(y1) - Y(y2)), 3)]

clear_rooms_m = {
    'living_dining_main': room_dims(50, 96, 199, 550),
    'bedroom_2': room_dims(206, 143, 341, 282),
    'master_bedroom_main': room_dims(348, 96, 490, 282),
    'bedroom_3': room_dims(206, 351, 340, 475),
    'kitchen': room_dims(141, 482, 273, 622),
    'yard': room_dims(281, 482, 340, 622),
    'bath_2': room_dims(347, 351, 415, 475),
    'master_bath': room_dims(421, 351, 490, 475),
}

scene['Gridline footprint width m'] = round(grid_w_m, 4)
scene['Gridline footprint depth m'] = round(grid_d_m, 4)
scene['Outer slab width m'] = round(slab_w_m, 4)
scene['Outer slab depth m'] = round(slab_d_m, 4)
scene['Ceiling height m - estimate'] = HEIGHT
scene['Bathroom ceiling height m - estimate'] = BATH_HEIGHT
scene['Basis'] = 'Type D2 floor plan (1:1 dimension-tick calibration) + 20250719_102411_1.mp4 walkthrough.'
scene['Source alignment'] = 'North means top of supplied drawing; compass orientation is unknown.'

# Pack the four original drawings into the blend.
for filename in ['floor plan.png', 'electrical.png', 'sanitary.png', 'cold water.png']:
    path = ROOT / 'references' / filename
    if path.exists():
        im = bpy.data.images.load(str(path), check_existing=True)
        im.use_fake_user = True
        if not im.packed_file:
            im.pack()
        if filename == 'floor plan.png':
            o = bpy.data.objects.new('SOURCE - dimensioned Type D2 plan', None)
            COL['References'].objects.link(o)
            o.empty_display_type = 'IMAGE'
            o.data = im
            o.empty_display_size = 675 * SY
            o.location = P(295, 337.5, -0.27)
            o.hide_render = True
            o['cutaway'] = 'omit'
COL['References'].hide_viewport = True
COL['References'].hide_render = True

bpy.context.view_layer.update()
assert abs(grid_w_m - 9.0) < 1e-6 and abs(grid_d_m - 10.778) < 1e-6
assert len([o for o in COL['Doors'].objects if o.name.endswith('/ leaf')]) == 8
assert all(o.dimensions.x > 0 and o.dimensions.y > 0 and o.dimensions.z > 0 for o in COL['Structure'].objects)

report = {
    'blender_version': bpy.app.version_string,
    'gridline_dimensions_m': [round(grid_w_m, 4), round(grid_d_m, 4)],
    'outer_slab_dimensions_m': [round(slab_w_m, 4), round(slab_d_m, 4)],
    'clear_room_dimensions_m': clear_rooms_m,
    'dimension_tick_pixels': {'x': [TICK_X1, TICK_X2], 'y': [TICK_Y1, TICK_Y2]},
    'ceiling_height_estimate_m': HEIGHT,
    'bathroom_ceiling_height_estimate_m': BATH_HEIGHT,
    'room_count': {'bedrooms': 3, 'bathrooms': 2, 'living_dining': 1, 'kitchen': 1, 'yard': 1},
    'door_count': 8,
    'window_count_excluding_louvres': 7,
    'full_scene_objects': len(scene.objects),
    'floor_outline_plan_pixels': outline,
    'raster_scale_m_per_pixel': [SX, SY],
    'openings': OPENINGS,
    'source_video': '20250719_102411_1.mp4',
    'walkthrough_improvements': [
        '1:1 calibration to 9000 x 10778 mm dimension ticks (wall centerlines)',
        'Removed 3 invented north window bulkheads; added Master entry drop beam & hallway lintel',
        'Yard south wall converted to 1.18 m half-height concrete parapet + PVC stacks + bibcock',
        'North A/C compartment: bare cement screed, upstand kerb, angled dark louvres, rainwater downpipe',
        'Doors: 5 mm undercut (no bottom light leak), matte grey door frames, entrance keyhole & stopper',
        'Windows: dark grey aluminum frames, no fake sill shelf, 0.35 transom split, single-pane borrowed lights',
        'Kitchen: left-to-right module order fixed (sink left, 3 drawers 2nd left), darker woodgrain, gunmetal sink, cooker-hood socket',
        'Bathrooms: concealed wall-mounted shower, 0.13 m slim ledge, clean bmesh basin, closed WC lid, bidet spray, ceiling access hatch',
        'Added high-level 15A AC sockets, FUTURE A/C PIPE wall plates, PVC ceiling conduit drops & fan hooks',
        'Fixed Bedroom 2 camera clipping; added Bedroom 3 and Master Bath cameras',
    ],
}
(ROOT / 'model_notes.json').write_text(json.dumps(report, indent=2), encoding='utf-8')

def cut_scene(name, keep_facade=True):
    print('BUILD_SECTION', name, flush=True)
    sc = bpy.data.scenes.new(name)
    sc.world = world
    configure(sc, 64)
    dest = {}
    for key in COL:
        if key in ['Ceilings', 'References']:
            continue
        c = bpy.data.collections.new(name + ' / ' + key)
        sc.collection.children.link(c)
        dest[key] = c
    dg = bpy.context.evaluated_depsgraph_get()
    for key, collection in COL.items():
        if key in ['Ceilings', 'References']:
            continue
        for o in list(collection.objects):
            mode = o.get('cutaway', 'keep')
            if key in ['Lighting', 'Cameras']:
                dest[key].objects.link(o)
                continue
            if mode == 'omit':
                continue
            if mode == 'keep' and (keep_facade or key not in ['Windows', 'Structure']):
                dest[key].objects.link(o)
                continue
            if o.type not in ['MESH', 'CURVE']:
                dest[key].objects.link(o)
                continue
            zs = [(o.matrix_world @ Vector(c)).z for c in o.bound_box]
            if max(zs) <= 1.12:
                dest[key].objects.link(o)
                continue
            if min(zs) >= 1.12:
                continue
            evaluated = o.evaluated_get(dg)
            me = bpy.data.meshes.new_from_object(evaluated)
            bm = bmesh.new()
            bm.from_mesh(me)
            bm.transform(o.matrix_world)
            result = bmesh.ops.bisect_plane(
                bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
                dist=0.00001, plane_co=(0, 0, 1.12), plane_no=(0, 0, 1),
                clear_outer=True, clear_inner=False
            )
            edges = [e for e in result['geom_cut'] if isinstance(e, bmesh.types.BMEdge) and e.is_boundary]
            if edges:
                try:
                    bmesh.ops.holes_fill(bm, edges=edges, sides=0)
                except Exception:
                    pass
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
            bm.to_mesh(me)
            bm.free()
            new = bpy.data.objects.new(o.name + ' / section', me)
            dest[key].objects.link(new)
    groundmesh = bpy.data.meshes.new(name + ' ground')
    groundmesh.from_pydata([(-100, -100, -0.27), (100, -100, -0.27), (100, 100, -0.27), (-100, 100, -0.27)], [], [(0, 1, 2, 3)])
    ground = bpy.data.objects.new('Presentation ground', groundmesh)
    sc.collection.objects.link(ground)
    groundmesh.materials.append(M['Ground'])
    da = bpy.data.lights.new(name + ' / overhead softbox', 'AREA')
    da.energy = 1650
    da.shape = 'DISK'
    da.size = 10
    light = bpy.data.objects.new(da.name, da)
    sc.collection.objects.link(light)
    light.location = (-2, 1, 12)
    light.rotation_euler = (Vector((4, 5, 0)) - light.location).to_track_quat('-Z', 'Y').to_euler()
    return sc

doll = cut_scene('02 - Cutaway overview', True)
doll.camera = cams['dollhouse']
plan = cut_scene('03 - Top plan', False)
plan.camera = cams['plan']
plan.render.resolution_x = 1300
plan.render.resolution_y = 1500

def label(sc, text, px, py, size=0.19, color=None):
    cu = bpy.data.curves.new(text, 'FONT')
    cu.body = text
    cu.size = size
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.space_line = 1.13
    cu.extrude = 0
    o = bpy.data.objects.new(text, cu)
    sc.collection.objects.link(o)
    o.location = P(px, py, 0.058)
    cu.materials.append(color or M['Label'])
    return o

for sc in [plan]:
    for text, px, py, size in [
        ('LIVING / DINING', 119, 358, 0.21),
        ('BEDROOM 2', 272, 212, 0.20),
        ('MASTER\nBEDROOM', 423, 217, 0.22),
        ('BEDROOM 3', 267, 423, 0.20),
        ('KITCHEN', 210, 547, 0.18),
        ('YARD', 310, 548, 0.16),
        ('BATH 2', 366, 430, 0.13),
        ('MASTER\nBATH', 443, 435, 0.13),
    ]:
        label(sc, text, px, py, size)
label(plan, 'LAKEFRONT', 270, 38, 0.34)
label(plan, 'TYPE D2  /  THREE BEDROOM APARTMENT', 270, 56, 0.13)
label(plan, '9.000 m', 270, 76, 0.15)
label(plan, '1:1 gridline scale from supplied plan  /  Finishes & fixtures matched to walkthrough', 270, 668, 0.105)

note = '''LAKEFRONT / TYPE D2 APARTMENT (1:1 RECALIBRATED)

01 - Full apartment: full-height editable model with cameras for living,
entrance, kitchen, bedroom 2, bedroom 3, master bedroom, bath 2 & master bath.
Ceilings are hidden in the viewport for navigation and visible in renders.
02 - Cutaway overview: derived presentation scene cut at 1.12 m (north facade retained).
03 - Top plan: derived overhead presentation scene with dimension lines aligned
to the 9.000 m x 10.778 m architectural wall-centerline grid.
'''
txt = bpy.data.texts.new('READ ME - model and accuracy')
txt.write(note)
for o in COL['Ceilings'].objects:
    o.hide_set(True, view_layer=scene.view_layers[0])

sys.path.insert(0, str(ROOT / 'scripts'))
from visual_settings import apply as apply_visual_settings
apply_visual_settings()
bpy.context.window.scene = doll
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type == 'VIEW_3D':
            a.spaces.active.clip_end = 250
            a.spaces.active.region_3d.view_perspective = 'PERSP'
            a.spaces.active.region_3d.view_location = (4.5, 5.2, 0.65)
            a.spaces.active.region_3d.view_distance = 18
            a.spaces.active.region_3d.view_rotation = cams['dollhouse'].rotation_euler.to_quaternion()
            a.spaces.active.shading.type = 'MATERIAL'
            a.spaces.active.overlay.show_floor = False
            a.spaces.active.overlay.show_extras = False
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'Lakefront_Home.blend'))
print('LAKEFRONT_BUILD_OK', json.dumps({
    'objects': report['full_scene_objects'],
    'scenes': len(bpy.data.scenes),
    'gridline_m': report['gridline_dimensions_m'],
    'outer_slab_m': report['outer_slab_dimensions_m'],
    'path': bpy.data.filepath,
}), flush=True)

if '--preview' in sys.argv:
    doll.render.resolution_percentage = 60
    doll.cycles.samples = 24
    doll.render.filepath = str(RENDERS / 'cutaway_preview.png')
    bpy.ops.render.render(write_still=True, scene=doll.name)
    scene.render.resolution_percentage = 60
    scene.cycles.samples = 24
    scene.render.filepath = str(RENDERS / 'living_preview.png')
    scene.camera = cams['living']
    bpy.ops.render.render(write_still=True, scene=scene.name)
elif '--render' in sys.argv:
    for sc, cam, filename in [
        (doll, cams['dollhouse'], 'Lakefront_Cutaway.png'),
        (plan, cams['plan'], 'Lakefront_Plan.png'),
        (scene, cams['living'], 'Living_Room.png'),
        (scene, cams['entrance'], 'Living_to_Entrance.png'),
        (scene, cams['kitchen'], 'Kitchen.png'),
        (scene, cams['master'], 'Master_Bedroom.png'),
        (scene, cams['bedroom2'], 'Bedroom_2.png'),
        (scene, cams['bedroom3'], 'Bedroom_3.png'),
        (scene, cams['bath'], 'Bathroom.png'),
        (scene, cams['master_bath'], 'Master_Bath.png'),
    ]:
        sc.camera = cam
        sc.cycles.samples = 128
        sc.render.filepath = str(RENDERS / filename)
        bpy.ops.render.render(write_still=True, scene=sc.name)
print('LAKEFRONT_DONE', flush=True)
