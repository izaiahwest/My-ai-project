"""Blender (Cycles) box-art scene v3 for the detailed LEGO house (projects/lego-house-2).

v3 (his feedback: v2 looked like a video game): the model is shown at its REAL toy size
(1 LDraw unit = 0.4 mm, about 45 x 29 cm), sitting on the driveway of a real-size street and shot
close like a product photo: plastic highlights, rounded edges, visible seams, shallow depth of field so
the neighborhood (houses, trees, sky) is a soft blurred backdrop.


The LEGO model is shown life size (1 stud = 1 foot) on a sunny suburban street, like the
neighborhood in his street photo: real-looking lawn (3D grass blades), leafy trees, evergreen
behind the house, neighbor houses, sidewalk, curb, mailbox, soft sky with clouds,
shallow depth of field.

blender -b -P tools/cover_scene3.py -- <house.obj> <out.png> [samples] [res_percent]
"""
import math
import random
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OBJ, OUT = argv[0], argv[1]
SAMPLES = int(argv[2]) if len(argv) > 2 else 128
RES = int(argv[3]) if len(argv) > 3 else 100
rnd = random.Random(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
S = 0.3048 / 20          # 1 LDraw unit; 1 stud (20 LDU) = 1 foot -> house is life size


# ----------------------------------------------------------------- materials
def mat(name, color, rough=0.5, spec=0.5, bump=None, bump_scale=6.0, bump_str=0.15, color2=None,
        noise_scale=8.0, transmission=0.0, ior=1.45, coords="Object", per_instance=None, translucent=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = spec
    if transmission:
        bsdf.inputs["Transmission Weight"].default_value = transmission
        bsdf.inputs["IOR"].default_value = ior
    if translucent:
        bsdf.inputs["Subsurface Weight"].default_value = translucent
        bsdf.inputs["Subsurface Radius"].default_value = (0.05, 0.08, 0.02)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    if per_instance is not None:          # colour varies per instance (grass blade / leaf cluster)
        oi = nt.nodes.new("ShaderNodeObjectInfo")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        cr = ramp.color_ramp
        cr.elements[0].color = (*per_instance[0], 1)
        cr.elements[1].color = (*per_instance[-1], 1)
        for t, c in zip((0.5,), per_instance[1:-1]):
            e = cr.elements.new(t); e.color = (*c, 1)
        nt.links.new(oi.outputs["Random"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    elif color2 is not None:
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 10
        nt.links.new(tex.outputs[coords], noise.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs[6].default_value = (*color, 1)
        mix.inputs[7].default_value = (*color2, 1)
        nt.links.new(noise.outputs["Fac"], mix.inputs[0])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    if bump:
        if bump == "noise":
            t = nt.nodes.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = bump_scale
            t.inputs["Detail"].default_value = 12
            h = t.outputs["Fac"]
        elif bump == "siding":
            t = nt.nodes.new("ShaderNodeTexWave"); t.wave_type = "BANDS"; t.bands_direction = "Z"
            t.wave_profile = "SAW"; t.inputs["Scale"].default_value = bump_scale
            h = t.outputs["Fac"]
        elif bump in ("brick", "shingle"):
            t = nt.nodes.new("ShaderNodeTexBrick"); t.inputs["Scale"].default_value = bump_scale
            t.inputs["Mortar Size"].default_value = 0.015 if bump == "brick" else 0.006
            if bump == "shingle":
                t.inputs["Row Height"].default_value = 0.25; t.inputs["Brick Width"].default_value = 0.8
            h = t.outputs["Fac"]
        nt.links.new(tex.outputs[coords], t.inputs["Vector"])
        b = nt.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = bump_str
        nt.links.new(h, b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def box(name, loc, size, material, rot_z=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=(0, 0, rot_z))
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(material)
    return o


def cyl(loc, r, h, material, verts=16, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=h, location=loc)
    o = bpy.context.object
    o.data.materials.append(material)
    return o


def prism_roof(loc, w, d, h, over, material, rot_z=0.0, along_x=True, hip=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    me = o.data
    w2, d2 = w / 2 + over, d / 2 + over
    if along_x:
        verts = [(-w2, -d2, 0), (w2, -d2, 0), (w2, d2, 0), (-w2, d2, 0), (-w2 + hip, 0, h), (w2 - hip, 0, h)]
        faces = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]
    else:
        verts = [(-w2, -d2, 0), (w2, -d2, 0), (w2, d2, 0), (-w2, d2, 0), (0, -d2 + hip, h), (0, d2 - hip, h)]
        faces = [(0, 4, 5, 3), (1, 2, 5, 4), (0, 1, 4), (3, 5, 2), (0, 3, 2, 1)]
    me.clear_geometry(); me.from_pydata(verts, [], faces); me.update()
    o.location = loc; o.rotation_euler = (0, 0, rot_z)
    o.data.materials.append(material)
    o.modifiers.new("t", "SOLIDIFY").thickness = 0.15
    return o


# ----------------------------------------------------------------- scatter (geometry nodes)
def scatter(surface, instance, density, smin, smax, seed=0, upright=False, hide_surface=True, max_tilt=0.35):
    ng = bpy.data.node_groups.new(f"scatter_{surface.name}", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n = ng.nodes
    gi, go = n.new("NodeGroupInput"), n.new("NodeGroupOutput")
    dist = n.new("GeometryNodeDistributePointsOnFaces")
    dist.inputs["Density"].default_value = density
    dist.inputs["Seed"].default_value = seed
    oi = n.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = instance
    inst = n.new("GeometryNodeInstanceOnPoints")
    rs = n.new("FunctionNodeRandomValue"); rs.data_type = "FLOAT"
    rs.inputs[2].default_value, rs.inputs[3].default_value = smin, smax
    rs.inputs["Seed"].default_value = seed + 1
    rr = n.new("FunctionNodeRandomValue"); rr.data_type = "FLOAT_VECTOR"
    rr.inputs[0].default_value = (-max_tilt, -max_tilt, 0) if upright else (-3.2, -3.2, -3.2)
    rr.inputs[1].default_value = (max_tilt, max_tilt, 6.3) if upright else (3.2, 3.2, 3.2)
    rr.inputs["Seed"].default_value = seed + 2
    L = ng.links.new
    L(gi.outputs[0], dist.inputs["Mesh"])
    L(dist.outputs["Points"], inst.inputs["Points"])
    L(oi.outputs["Geometry"], inst.inputs["Instance"])
    L(rs.outputs[1], inst.inputs["Scale"])
    L(rr.outputs[0], inst.inputs["Rotation"])
    if hide_surface:
        L(inst.outputs["Instances"], go.inputs[0])
    else:
        j = n.new("GeometryNodeJoinGeometry")
        L(gi.outputs[0], j.inputs[0]); L(inst.outputs["Instances"], j.inputs[0])
        L(j.outputs[0], go.inputs[0])
    mod = surface.modifiers.new("scatter", "NODES"); mod.node_group = ng
    return surface


PROTO = bpy.data.collections.new("protos")       # prototype meshes, not rendered themselves
scene.collection.children.link(PROTO)
PROTO.hide_render = True


def proto(o):
    for c in o.users_collection:
        c.objects.unlink(o)
    PROTO.objects.link(o)
    o.location = (0, 0, 0)
    return o


# ----------------------------------------------------------------- LEGO plastic
def lego_mat(name, rgb):
    m = bpy.data.materials.new("LEGO_" + name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    if name.startswith("Trans"):
        bsdf.inputs["Base Color"].default_value = (*rgb, 1)
        bsdf.inputs["Roughness"].default_value = 0.03
        bsdf.inputs["Transmission Weight"].default_value = 1.0
        bsdf.inputs["IOR"].default_value = 1.58
    else:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1)
        bsdf.inputs["Roughness"].default_value = 0.2
        bsdf.inputs["Specular IOR Level"].default_value = 0.6
        bsdf.inputs["Coat Weight"].default_value = 0.15
        bsdf.inputs["Coat Roughness"].default_value = 0.08
        bsdf.inputs["Subsurface Weight"].default_value = 0.04 if name != "Black" else 0.0
        bsdf.inputs["Subsurface Radius"].default_value = (0.01, 0.01, 0.01)
    # rounded edges + faint mould texture
    bv = nt.nodes.new("ShaderNodeBevel"); bv.inputs["Radius"].default_value = 0.00035; bv.samples = 8
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9000
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.015
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bv.inputs["Normal"])
    nt.links.new(bv.outputs["Normal"], bsdf.inputs["Normal"])
    return m


LEGO_RGB = {  # linear-space approximations of the LEGO colours
    "Black": (0.012, 0.014, 0.017),
    "Light_Bluish_Grey": (0.33, 0.36, 0.38),
    "Medium_Nougat": (0.40, 0.19, 0.085),
    "White": (0.86, 0.86, 0.85),
    "Trans_Clear": (0.96, 0.98, 1.0),
    "Trans_Black": (0.12, 0.10, 0.08),
}

bpy.ops.wm.obj_import(filepath=OBJ, forward_axis="Y", up_axis="Z")
house_objs = list(bpy.context.selected_objects)
for o in house_objs:
    o.scale = (S, S, S)
    o.location = (-560 * S, -340 * S, 0)
    for slot in o.material_slots:
        nm = slot.material.name.split(".")[0]
        slot.material = lego_mat(nm, LEGO_RGB.get(nm, (0.5, 0.5, 0.5)))
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.shade_smooth()
    if hasattr(o.data, "use_auto_smooth"):
        o.data.use_auto_smooth = True
        o.data.auto_smooth_angle = math.radians(30)
HW, HD = 560 * S, 340 * S              # half width / depth: house spans x -8.5..8.5, y -5.2..5.2
FRONT = -HD


def hx(i):  # stud column -> scene x
    return (i * 20 + 10 - 560) * S


# ----------------------------------------------------------------- ground, street, yard
soil = mat("soil", (0.05, 0.11, 0.02), rough=0.95, color2=(0.09, 0.15, 0.03), noise_scale=0.6, bump="noise",
           bump_scale=60, bump_str=0.4)
asphalt = mat("asphalt", (0.03, 0.03, 0.032), rough=0.88, color2=(0.06, 0.06, 0.062), noise_scale=1.5,
              bump="noise", bump_scale=200, bump_str=0.35)
concrete = mat("concrete", (0.40, 0.39, 0.37), rough=0.9, color2=(0.30, 0.295, 0.28), noise_scale=14,
               bump="noise", bump_scale=1400, bump_str=0.35)
joint = mat("joint", (0.12, 0.12, 0.11), rough=0.9)
mulch = mat("mulch", (0.09, 0.035, 0.015), rough=0.95, color2=(0.05, 0.02, 0.01), noise_scale=30, bump="noise",
            bump_scale=300, bump_str=0.8)

ROAD_Y = FRONT - 12.5                 # front yard ~ 30 ft, then sidewalk and street
TOY = 0.0004                          # real LEGO: 1 LDraw unit = 0.4 mm
TOY_C = Vector((-3.8, ROAD_Y + 4.75, 0.07))   # on the sidewalk in front of the lot
CAM_POS = TOY_C + Vector((-0.46, -0.97, 0.17))
CAM_XY = (CAM_POS.x, CAM_POS.y)
box("ground", (0, 20, -0.06), (500, 300, 0.1), soil)
box("road", (0, ROAD_Y - 2.0, -0.03), (500, 10, 0.1), asphalt)
for side, yy in ((1, ROAD_Y + 3.0), (-1, ROAD_Y - 7.0)):
    box("curb", (0, yy, 0.06), (500, 0.18, 0.16), concrete)
    wy = yy + side * 1.6
    box("walk", (0, wy, 0.03), (500, 1.5, 0.08), concrete)
    for x in range(-150, 151, 2):     # sidewalk expansion joints every ~5 ft
        box("j", (x * 0.76, wy, 0.0705), (0.008, 1.5, 0.002), joint)
DRIVE_X0, DRIVE_X1 = hx(35) - 0.2, hx(52) + 0.2
box("driveway", ((DRIVE_X0 + DRIVE_X1) / 2, (FRONT + ROAD_Y + 3.0) / 2, 0.02),
    (DRIVE_X1 - DRIVE_X0, FRONT - ROAD_Y - 3.0 + 0.2, 0.06), concrete)
for yy in (FRONT - 3.5, FRONT - 7.5):
    box("dj", ((DRIVE_X0 + DRIVE_X1) / 2, yy, 0.055), (DRIVE_X1 - DRIVE_X0, 0.025, 0.01), joint)
# front walk: porch -> driveway (L-shaped, like most houses on his street)
box("fw1", (hx(19), FRONT - 1.6, 0.05), (1.2, 3.2, 0.06), concrete)
box("fw2", ((hx(19) + DRIVE_X0) / 2, FRONT - 2.9, 0.025), (DRIVE_X0 - hx(19) + 0.6, 1.2, 0.06), concrete)
# mulch bed along the front with shrubs (as in his photo)
box("bed1", (hx(7), FRONT - 1.0, 0.03), (hx(13) - hx(0) + 1.8, 1.9, 0.1), mulch)
box("bed2", ((hx(22) + hx(34)) / 2, FRONT - 1.0, 0.03), (hx(34) - hx(22), 1.9, 0.1), mulch)

# grass blades on the lawn (instances)
bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.006, radius2=0.0, depth=0.11, location=(0, 0, 0.055))
blade = proto(bpy.context.object)
bpy.ops.object.transform_apply(location=True)
grass_m = mat("grass", (0.03, 0.10, 0.01), rough=0.55, spec=0.35, translucent=0.15,
              per_instance=[(0.025, 0.09, 0.008), (0.06, 0.16, 0.02), (0.10, 0.20, 0.03)])
blade.data.materials.append(grass_m)


def lawn(x0, x1, y0, y1, density=900):
    bpy.ops.mesh.primitive_plane_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, 0.0))
    p = bpy.context.object
    p.scale = (x1 - x0, y1 - y0, 1)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.subdivide(number_cuts=int(max(x1 - x0, y1 - y0) / 2))
    bpy.ops.object.mode_set(mode="OBJECT")
    scatter(p, blade, density, 0.7, 1.5, seed=rnd.randint(0, 999), upright=True, max_tilt=0.45)


# front lawns (ours + neighbours), the strip between sidewalk and curb, and the yards across
lawn(-45, DRIVE_X0, ROAD_Y + 4.4, FRONT - 2.0, 1100)
lawn(DRIVE_X1, 45, ROAD_Y + 4.4, FRONT + 2, 1100)
lawn(-45, hx(-1), FRONT - 2.0, FRONT + 6, 900)
lawn(-45, 45, ROAD_Y + 3.1, ROAD_Y + 0.8 + 3.0 - 0.1, 900)

# ----------------------------------------------------------------- foliage
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.16)
leaf = proto(bpy.context.object)
leaf_green = mat("leaves", (0.03, 0.09, 0.015), rough=0.6, translucent=0.1,
                 per_instance=[(0.02, 0.07, 0.01), (0.05, 0.13, 0.02), (0.10, 0.18, 0.03)])
leaf_fall = mat("leaves_fall", (0.3, 0.12, 0.02), rough=0.6, translucent=0.1,
                per_instance=[(0.25, 0.08, 0.01), (0.45, 0.20, 0.02), (0.30, 0.25, 0.04)])
leaf.data.materials.append(leaf_green)
leaf2 = proto(leaf.copy()); leaf2.data = leaf.data.copy(); leaf2.data.materials[0] = leaf_fall
bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.25, radius2=0.0, depth=0.5)
needle = proto(bpy.context.object)
needle.data.materials.append(mat("pine", (0.012, 0.04, 0.015), rough=0.7,
                                 per_instance=[(0.01, 0.03, 0.01), (0.02, 0.06, 0.02), (0.03, 0.07, 0.025)]))
bark = mat("bark", (0.05, 0.035, 0.025), rough=0.95, bump="noise", bump_scale=40, bump_str=0.7)


def canopy(loc, r, squash, inst, density):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=loc)
    o = bpy.context.object
    o.scale = (1, 1, squash)
    tex = bpy.data.textures.new("c", "CLOUDS"); tex.noise_scale = r * 0.35
    d = o.modifiers.new("d", "DISPLACE"); d.texture = tex; d.strength = r * 0.35
    bpy.ops.object.modifier_apply(modifier="d")
    scatter(o, inst, density, 0.7, 1.4, seed=rnd.randint(0, 999))


def tree(x, y, h, fall=False, density=55):
    if math.hypot(x - CAM_XY[0], y - CAM_XY[1]) < h * 0.45 + 2.5:     # never in front of the lens
        return
    trunk_h = h * 0.45
    cyl((x, y, trunk_h / 2), 0.035 * h, trunk_h, bark, 10, r2=0.022 * h)
    for _ in range(4):                       # main branches
        a = rnd.uniform(0, 6.28)
        L = h * 0.3
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.018 * h, radius2=0.006 * h, depth=L,
                                        location=(x + math.cos(a) * L * 0.3, y + math.sin(a) * L * 0.3,
                                                  trunk_h + L * 0.3),
                                        rotation=(math.radians(rnd.uniform(35, 55)), 0, a + math.pi / 2))
        bpy.context.object.data.materials.append(bark)
    inst = leaf2 if fall else leaf
    for _ in range(7):
        rr = h * rnd.uniform(0.17, 0.25)
        canopy((x + rnd.uniform(-1, 1) * h * 0.2, y + rnd.uniform(-1, 1) * h * 0.2, h * rnd.uniform(0.6, 0.85)),
               rr, 0.8, inst, density)


def evergreen(x, y, h):
    cyl((x, y, h * 0.1), 0.03 * h, h * 0.2, bark, 8)
    for k in range(6):
        z = h * (0.18 + k * 0.13)
        rad = h * 0.3 * (1 - k / 6.5)
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=rad, radius2=rad * 0.3, depth=h * 0.22,
                                        location=(x, y, z))
        o = bpy.context.object
        scatter(o, needle, 40, 0.6, 1.3, seed=rnd.randint(0, 999))


def shrub(x, y, r=0.7, density=160):
    canopy((x, y, r * 0.55), r, 0.7, leaf, density)


# shrubs in front of the LEGO house (like his photo)
for x in (hx(2), hx(6), hx(10)):
    shrub(x, FRONT - 1.0, 0.75)
for x in (hx(25), hx(29)):
    shrub(x, FRONT - 1.0, 0.6)
# big evergreen behind the house on the right (as in his photo) + yard trees
evergreen(HW + 3.0, HD + 6.0, 16)
evergreen(HW - 4.0, HD + 9.0, 14)
tree(-HW - 5.5, HD + 4.0, 13)
tree(HW + 9.0, FRONT - 6.5, 9, fall=True)

# ----------------------------------------------------------------- neighbour houses
SIDING = [(0.50, 0.50, 0.47), (0.36, 0.40, 0.44), (0.60, 0.57, 0.48), (0.55, 0.53, 0.50), (0.40, 0.36, 0.30)]
ROOFC = [(0.045, 0.045, 0.05), (0.09, 0.07, 0.06), (0.07, 0.075, 0.08)]
trim_m = mat("trim", (0.82, 0.82, 0.80), rough=0.45)
glass_m = mat("win", (0.015, 0.02, 0.025), rough=0.03, spec=1.0)
blind_m = mat("blind", (0.6, 0.58, 0.52), rough=0.8, bump="siding", bump_scale=60, bump_str=0.2)
door_cols = [(0.02, 0.02, 0.02), (0.25, 0.04, 0.03), (0.04, 0.08, 0.16)]


def window(cx, cy, z, w, h, face, axis="x"):
    if axis == "x":
        box("wt", (cx, cy + face * 0.04, z), (w + 0.22, 0.08, h + 0.22), trim_m)
        box("wb", (cx, cy + face * 0.07, z + h * 0.18), (w, 0.04, h * 0.6), blind_m)
        box("wg", (cx, cy + face * 0.09, z), (w, 0.03, h), glass_m)
        box("wm", (cx, cy + face * 0.11, z), (w, 0.03, 0.06), trim_m)
    else:
        box("wt", (cx + face * 0.04, cy, z), (0.08, w + 0.22, h + 0.22), trim_m)
        box("wg", (cx + face * 0.09, cy, z), (0.03, w, h), glass_m)


def neighbour(cx, cy, w, d, stories, facing=-1, seed=0, garage_side=1, brick_front=None, yard_tree=True):
    r = random.Random(seed)
    wall = mat(f"siding{seed}", r.choice(SIDING), rough=0.7, bump="siding", bump_scale=14, bump_str=0.35,
               coords="Object")
    brick = mat(f"brick{seed}", (0.30, 0.11, 0.06), rough=0.85, bump="brick", bump_scale=9, bump_str=0.6,
                color2=(0.40, 0.17, 0.09), noise_scale=25)
    roofm = mat(f"roof{seed}", r.choice(ROOFC), rough=0.9, bump="shingle", bump_scale=7, bump_str=0.5,
                color2=(0.03, 0.03, 0.035), noise_scale=4)
    hgt = 2.9 * stories
    box("nb", (cx, cy, hgt / 2), (w, d, hgt), wall)
    fy = cy + facing * (d / 2)
    if brick_front if brick_front is not None else r.random() < 0.6:
        box("nbb", (cx, fy + facing * 0.03, 1.45 if stories > 1 else hgt / 2),
            (w + 0.06, 0.06, 2.9 if stories > 1 else hgt), brick)
    pitch = r.uniform(0.38, 0.5)
    prism_roof((cx, cy, hgt), w, d, d * pitch, 0.4, roofm)
    # gutters + fascia
    for s in (-1, 1):
        box("fa", (cx, cy + s * (d / 2 + 0.4), hgt), (w + 0.8, 0.06, 0.22), trim_m)
    if r.random() < 0.5:       # chimney
        box("ch", (cx - w * 0.3, cy, hgt + d * pitch * 0.6), (0.9, 0.9, d * pitch * 1.4), brick)
    for s in range(stories):
        n_w = 3 if w > 9 else 2
        for k in range(n_w):
            wx = cx - w / 2 + (k + 0.65) * (w / (n_w + 0.3))
            window(wx, fy, 1.6 + s * 2.9, 1.0, 1.45, facing)
    box("nd", (cx + w * 0.12, fy + facing * 0.05, 1.05), (0.95, 0.08, 2.1), mat(f"d{seed}", r.choice(door_cols), 0.35))
    box("ndt", (cx + w * 0.12, fy + facing * 0.03, 1.1), (1.25, 0.06, 2.35), trim_m)
    # side windows (both sides)
    for s in range(stories):
        for side in (-1, 1):
            for off in (-d * 0.22, d * 0.22):
                window(cx + side * w / 2, cy + off, 1.6 + s * 2.9, 1.0, 1.4, side, axis="y")
    # attached garage with panelled door
    gx = cx + garage_side * (w / 2 + 3.1)
    gd = d - 1.2
    gy = cy + facing * 0.6
    box("ng", (gx, gy, 1.45), (6.2, gd, 2.9), wall)
    prism_roof((gx, gy, 2.9), 6.2, gd, 1.9, 0.35, roofm)
    gfy = gy + facing * gd / 2
    box("ngt", (gx, gfy + facing * 0.03, 1.15), (5.2, 0.06, 2.45), trim_m)
    gm = mat(f"gd{seed}", (0.78, 0.78, 0.75) if r.random() < 0.7 else (0.20, 0.10, 0.05), rough=0.5,
             bump="brick", bump_scale=2.2, bump_str=0.5)
    box("ngd", (gx, gfy + facing * 0.07, 1.08), (4.9, 0.06, 2.2), gm)
    box("ndw", (gx, gfy + facing * 5.5, 0.02), (5.0, 11.0, 0.06), concrete)
    for kx in (-0.3, 0.0, 0.3):
        shrub(cx + kx * w, fy + facing * 0.9, r.uniform(0.45, 0.7), density=120)
    if yard_tree and r.random() < 0.7:
        tree(cx - garage_side * (w / 2 - 1) + r.uniform(-1, 1), fy + facing * r.uniform(5, 7), r.uniform(8, 11),
             fall=r.random() < 0.35, density=40)


# a real house on the lot behind the model
neighbour(-4.0, 9.0, 14, 10, 2, seed=5, brick_front=True, yard_tree=False)
# same side of the street: left and right of the LEGO house
neighbour(-HW - 13.5, 0.8, 11, 9.5, 2, seed=1, garage_side=-1, yard_tree=False)
neighbour(HW + 15.0, 1.5, 10, 9, 1, seed=2, garage_side=1)
neighbour(-HW - 41, 0.5, 12, 9.5, 2, seed=3, garage_side=-1)
neighbour(HW + 40, 1.0, 11, 9, 2, seed=4)
# across the street, facing us
for k, x in enumerate((-40, -16, 8, 32)):
    neighbour(x, ROAD_Y - 22, 11, 9, 2 if k % 2 == 0 else 1, facing=1, seed=10 + k, garage_side=1 if k % 2 else -1)
# the next street over: houses behind the back yards, seen between the trees
for k, x in enumerate((-52, -30, -6, 20, 44)):
    neighbour(x, HD + 26, 11, 9, 2, facing=1, seed=30 + k, yard_tree=False)
# tree line behind everything
for x in range(-80, 85, 9):
    if abs(x) < 14:
        continue
    tree(x + rnd.uniform(-3, 3), HD + 14 + rnd.uniform(0, 10), rnd.uniform(12, 17), fall=rnd.random() < 0.25,
         density=30)
for x in (-60, -45, 28, 50, 66):
    evergreen(x + rnd.uniform(-2, 2), HD + 20 + rnd.uniform(0, 6), rnd.uniform(13, 18))

# street furniture: mailbox for the LEGO house, fire hydrant
post = mat("post", (0.03, 0.03, 0.03), rough=0.5)
box("mbpost", (DRIVE_X0 - 0.9, ROAD_Y + 3.6, 0.6), (0.1, 0.1, 1.2), post)
box("mb", (DRIVE_X0 - 0.9, ROAD_Y + 3.6, 1.25), (0.26, 0.5, 0.26), post)
red = mat("hydrant", (0.45, 0.02, 0.01), rough=0.4)
cyl((-HW - 4, ROAD_Y + 3.6, 0.35), 0.13, 0.7, red)
cyl((-HW - 4, ROAD_Y + 3.6, 0.75), 0.1, 0.12, red)

# ----------------------------------------------------------------- sky with soft clouds, sun
world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
wn = world.node_tree
sky = wn.nodes.new("ShaderNodeTexSky"); sky.sky_type = "NISHITA"
sky.sun_elevation = math.radians(38); sky.sun_rotation = math.radians(200)
sky.air_density = 1.0; sky.dust_density = 0.8; sky.ozone_density = 1.2; sky.sun_disc = False
tc = wn.nodes.new("ShaderNodeTexCoord")
sep = wn.nodes.new("ShaderNodeSeparateXYZ")
wn.links.new(tc.outputs["Generated"], sep.inputs[0])
cl = wn.nodes.new("ShaderNodeTexNoise"); cl.inputs["Scale"].default_value = 3.0
cl.inputs["Detail"].default_value = 8; cl.inputs["Roughness"].default_value = 0.6
mp = wn.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 3.5)
wn.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); wn.links.new(mp.outputs["Vector"], cl.inputs["Vector"])
ramp = wn.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.55; ramp.color_ramp.elements[1].position = 0.75
wn.links.new(cl.outputs["Fac"], ramp.inputs["Fac"])
band = wn.nodes.new("ShaderNodeMapRange")   # clouds only above the horizon
band.inputs["From Min"].default_value = 0.02; band.inputs["From Max"].default_value = 0.25
wn.links.new(sep.outputs["Z"], band.inputs["Value"])
mul = wn.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
wn.links.new(ramp.outputs["Color"], mul.inputs[0]); wn.links.new(band.outputs["Result"], mul.inputs[1])
mixc = wn.nodes.new("ShaderNodeMix"); mixc.data_type = "RGBA"
wn.links.new(mul.outputs[0], mixc.inputs[0])
wn.links.new(sky.outputs["Color"], mixc.inputs[6])
mixc.inputs[7].default_value = (6.0, 6.0, 6.2, 1)
wn.links.new(mixc.outputs[2], wn.nodes["Background"].inputs["Color"])
wn.nodes["Background"].inputs["Strength"].default_value = 0.27
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(52), 0, math.radians(-150)))
sun = bpy.context.object.data; sun.energy = 5.2; sun.angle = math.radians(1.2)
sun.color = (1.0, 0.95, 0.86)

# ----------------------------------------------------------------- the toy model on the driveway
for o in house_objs:
    o.scale = (TOY, TOY, TOY)
    o.location = (TOY_C.x - 560 * TOY, TOY_C.y - 340 * TOY, TOY_C.z)
# soft product-photo fill light from the camera side
bpy.ops.object.light_add(type="AREA", location=CAM_POS + Vector((-0.4, -0.1, 0.5)))
fill = bpy.context.object
fill.data.energy = 18; fill.data.size = 0.8; fill.data.color = (1.0, 0.97, 0.92)
fill.rotation_euler = (TOY_C + Vector((0, 0, 0.1)) - fill.location).to_track_quat("-Z", "Y").to_euler()

# ----------------------------------------------------------------- camera: close-up like a box-art photo
cam_data = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam); scene.camera = cam
cam.location = CAM_POS
target = TOY_C + Vector((0.03, 0.03, 0.16))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
cam_data.lens = 50
cam_data.sensor_width = 36
cam_data.clip_start = 0.01
cam_data.shift_x = -0.02
cam_data.shift_y = -0.02
cam_data.dof.use_dof = True
cam_data.dof.focus_distance = (TOY_C + Vector((-0.12, -0.14, 0.1)) - cam.location).length
cam_data.dof.aperture_fstop = 8.0

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 3
scene.cycles.transmission_bounces = 6
scene.cycles.sample_clamp_indirect = 8.0
scene.render.resolution_x, scene.render.resolution_y = 1650, 1275
scene.render.resolution_percentage = RES
scene.view_settings.view_transform = "Filmic"
scene.view_settings.look = "Medium High Contrast"
scene.view_settings.exposure = -1.0
# three passes, blended in tools/compose_cover.py:
#  bg  : model hidden from the camera (still casts its shadow), very shallow focus -> creamy background
#  fg  : everything sharp
#  mist: distance from the camera, decides where fg (near) or bg (far) is used
base = OUT[:-4]
for o in house_objs:
    o.visible_camera = False
    o.visible_glossy = False
cam_data.dof.use_dof = True
cam_data.dof.aperture_fstop = 1.4
pct = scene.render.resolution_percentage
scene.render.resolution_percentage = max(25, pct // 2)      # soft anyway: half size is enough
scene.render.filepath = base + "_bg.png"
bpy.ops.render.render(write_still=True)
scene.render.resolution_percentage = pct
for o in house_objs:
    o.visible_camera = True
    o.visible_glossy = True
cam_data.dof.use_dof = False
scene.render.filepath = base + "_fg.png"
bpy.ops.render.render(write_still=True)
# mist pass
vl = scene.view_layers[0]
vl.use_pass_mist = True
world.mist_settings.start = 0.3
world.mist_settings.depth = 6.0
world.mist_settings.falloff = "LINEAR"
scene.use_nodes = True
ct = scene.node_tree
for n in list(ct.nodes):
    ct.nodes.remove(n)
rl = ct.nodes.new("CompositorNodeRLayers")
comp = ct.nodes.new("CompositorNodeComposite")
ct.links.new(rl.outputs["Mist"], comp.inputs["Image"])
scene.cycles.samples = 8
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = 0
scene.render.filepath = base + "_mist.png"
bpy.ops.render.render(write_still=True)
print("DONE", OUT)
