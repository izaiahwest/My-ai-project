"""Blender (Cycles) scene for the box-art cover: the LEGO house in a suburban street.

blender -b -P tools/cover_scene.py -- <house.obj> <out.png> [samples]
"""
import math
import random
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OBJ, OUT = argv[0], argv[1]
SAMPLES = int(argv[2]) if len(argv) > 2 else 128
rnd = random.Random(42)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
S = 0.02  # 1 LDraw unit = 2 cm -> the LEGO house is life size (12.8 m wide)


# ----------------------------------------------------------------- materials
def mat(name, color, rough=0.5, spec=0.5, metal=0.0, bump=None, bump_scale=6.0, bump_str=0.15,
        transmission=0.0, ior=1.45, color2=None, noise_scale=8.0, bevel=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    bsdf.inputs["Metallic"].default_value = metal
    if transmission:
        bsdf.inputs["Transmission Weight"].default_value = transmission
        bsdf.inputs["IOR"].default_value = ior
    tex = nt.nodes.new("ShaderNodeTexCoord")
    if color2 is not None:
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 8
        nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[6].default_value = (*color, 1)
        mix.inputs[7].default_value = (*color2, 1)
        nt.links.new(noise.outputs["Fac"], mix.inputs[0])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    normal_out = None
    if bump:
        if bump == "noise":
            t = nt.nodes.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = bump_scale
            t.inputs["Detail"].default_value = 12
            h = t.outputs["Fac"]
        elif bump == "siding":   # horizontal lap siding
            t = nt.nodes.new("ShaderNodeTexWave"); t.wave_type = "BANDS"; t.bands_direction = "Z"
            t.inputs["Scale"].default_value = bump_scale
            h = t.outputs["Fac"]
        elif bump == "shingle":
            t = nt.nodes.new("ShaderNodeTexBrick"); t.inputs["Scale"].default_value = bump_scale
            t.inputs["Mortar Size"].default_value = 0.01
            h = t.outputs["Fac"]
        elif bump == "brick":
            t = nt.nodes.new("ShaderNodeTexBrick"); t.inputs["Scale"].default_value = bump_scale
            t.inputs["Mortar Size"].default_value = 0.02
            h = t.outputs["Fac"]
        nt.links.new(tex.outputs["Object"], t.inputs["Vector"])
        b = nt.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = bump_str
        nt.links.new(h, b.inputs["Height"])
        normal_out = b.outputs["Normal"]
    if bevel:
        bv = nt.nodes.new("ShaderNodeBevel"); bv.inputs["Radius"].default_value = bevel; bv.samples = 6
        if normal_out is not None:
            nt.links.new(normal_out, bv.inputs["Normal"])
        normal_out = bv.outputs["Normal"]
    if normal_out is not None:
        nt.links.new(normal_out, bsdf.inputs["Normal"])
    return m


def box(name, loc, size, material, rot_z=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=(0, 0, rot_z))
    o = bpy.context.object
    o.name = name
    o.scale = (size[0], size[1], size[2])
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(material)
    return o


def prism_roof(name, loc, w, d, h, overhang, material, rot_z=0.0, ridge_along_x=True):
    """Gable roof as a triangular prism."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    o = bpy.context.object
    me = o.data
    w2, d2 = w / 2 + overhang, d / 2 + overhang
    verts = [(-w2, -d2, 0), (w2, -d2, 0), (w2, d2, 0), (-w2, d2, 0), (-w2, 0, h), (w2, 0, h)] if ridge_along_x else \
            [(-w2, -d2, 0), (w2, -d2, 0), (w2, d2, 0), (-w2, d2, 0), (0, -d2, h), (0, d2, h)]
    faces = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)] if ridge_along_x else \
            [(0, 4, 5, 3), (1, 2, 5, 4), (0, 1, 4), (3, 5, 2), (0, 3, 2, 1)]
    me.clear_geometry()
    me.from_pydata(verts, [], faces)
    me.update()
    o.location = loc
    o.rotation_euler = (0, 0, rot_z)
    o.name = name
    o.data.materials.append(material)
    sol = o.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.12
    return o


# LEGO plastic: glossy, slightly rounded edges
LEGO = {}


def lego_mat(name, rgb):
    if name in LEGO:
        return LEGO[name]
    if name == "Trans_Clear":
        m = mat(name, (0.95, 0.97, 1.0), rough=0.02, transmission=1.0, ior=1.55, bevel=0.03)
    else:
        m = mat(name, rgb, rough=0.16, spec=0.6, bevel=0.11, bump="noise", bump_scale=400, bump_str=0.01)
    LEGO[name] = m
    return m


LEGO_RGB = {  # official-ish LEGO colors (linear)
    "Dark_Bluish_Grey": (0.13, 0.135, 0.13),
    "Light_Bluish_Grey": (0.36, 0.38, 0.39),
    "Medium_Nougat": (0.40, 0.20, 0.09),
    "Reddish_Brown": (0.22, 0.055, 0.025),
    "Tan": (0.77, 0.61, 0.34),
    "White": (0.88, 0.88, 0.88),
    "Trans_Clear": (1, 1, 1),
}

# ----------------------------------------------------------------- the LEGO house
bpy.ops.wm.obj_import(filepath=OBJ, forward_axis="Y", up_axis="Z")
house_objs = list(bpy.context.selected_objects)
for o in house_objs:
    o.scale = (S, S, S)
    o.location = (-320 * S, -200 * S, 0)
    for slot in o.material_slots:
        nm = slot.material.name.split(".")[0]
        slot.material = lego_mat(nm, LEGO_RGB.get(nm, (0.5, 0.5, 0.5)))
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.shade_smooth()
    if hasattr(o.data, "use_auto_smooth"):
        o.data.use_auto_smooth = True
        o.data.auto_smooth_angle = math.radians(35)
# house spans x -6.4..6.4, y -4..4 (front at y=-4), z 0..10.4

# ----------------------------------------------------------------- ground & street
grass = mat("grass", (0.05, 0.16, 0.03), rough=0.9, color2=(0.11, 0.24, 0.05), noise_scale=3, bump="noise",
            bump_scale=900, bump_str=0.5)
asphalt = mat("asphalt", (0.035, 0.035, 0.038), rough=0.85, color2=(0.07, 0.07, 0.075), noise_scale=40,
              bump="noise", bump_scale=300, bump_str=0.3)
concrete = mat("concrete", (0.42, 0.41, 0.39), rough=0.8, color2=(0.32, 0.31, 0.30), noise_scale=12,
               bump="noise", bump_scale=150, bump_str=0.1)
paint_y = mat("lane", (0.75, 0.55, 0.05), rough=0.6)
mulch = mat("mulch", (0.12, 0.05, 0.02), rough=0.95, bump="noise", bump_scale=200, bump_str=0.6)

box("ground", (0, 30, -0.05), (400, 200, 0.1), grass)
ROAD_Y = -16
box("road", (0, ROAD_Y, -0.02), (400, 10, 0.1), asphalt)
for x in range(-200, 200, 8):
    box(f"lane{x}", (x, ROAD_Y, 0.035), (4, 0.15, 0.01), paint_y)
box("curb_n", (0, ROAD_Y + 5.1, 0.05), (400, 0.25, 0.2), concrete)
box("curb_s", (0, ROAD_Y - 5.1, 0.05), (400, 0.25, 0.2), concrete)
box("walk_n", (0, ROAD_Y + 7.0, 0.02), (400, 1.6, 0.1), concrete)
box("walk_s", (0, ROAD_Y - 7.0, 0.02), (400, 1.6, 0.1), concrete)
box("driveway", (4.0, -8.5, 0.015), (4.2, 11, 0.06), concrete)          # to the LEGO garage
box("frontwalk", (-1.5, -6.3, 0.02), (1.2, 4.6, 0.06), concrete)
box("bed", (-3.6, -4.9, 0.03), (5.4, 1.4, 0.12), mulch)

# ----------------------------------------------------------------- foliage
leaf_mats = [mat(f"leaf{i}", c, rough=0.75, color2=c2, noise_scale=6, bump="noise", bump_scale=40, bump_str=0.8)
             for i, (c, c2) in enumerate([((0.04, 0.12, 0.02), (0.10, 0.22, 0.04)),
                                           ((0.06, 0.14, 0.03), (0.16, 0.24, 0.05)),
                                           ((0.20, 0.10, 0.02), (0.35, 0.18, 0.03))])]
bark = mat("bark", (0.06, 0.04, 0.03), rough=0.9, bump="noise", bump_scale=60, bump_str=0.6)


def blob(loc, r, material, squash=1.0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=r, location=loc)
    o = bpy.context.object
    o.scale = (1, 1, squash)
    tex = bpy.data.textures.new("n", "CLOUDS"); tex.noise_scale = r * 0.18; tex.noise_depth = 4
    dm = o.modifiers.new("d", "DISPLACE"); dm.texture = tex; dm.strength = r * 0.45
    o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return o


def tree(x, y, h, color=None):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.18 * h / 8, depth=h * 0.55, location=(x, y, h * 0.27))
    bpy.context.object.data.materials.append(bark)
    m = color if color is not None else rnd.choice(leaf_mats[:2])
    for _ in range(11):
        blob((x + rnd.uniform(-1, 1) * h * 0.17, y + rnd.uniform(-1, 1) * h * 0.17,
              h * rnd.uniform(0.55, 0.88)), h * rnd.uniform(0.11, 0.17), m, 0.85)


def shrub(x, y, r=0.6):
    blob((x, y, r * 0.6), r, rnd.choice(leaf_mats[:2]), 0.75)


for x in (-5.8, -4.4, -2.9):           # shrubs in front of the LEGO house
    shrub(x, -4.9, 0.55)
shrub(8.2, -4.7, 0.6)

# ----------------------------------------------------------------- neighbouring houses (normal houses)
SIDING = [(0.55, 0.52, 0.45), (0.30, 0.36, 0.42), (0.62, 0.60, 0.55), (0.42, 0.30, 0.22), (0.50, 0.48, 0.40)]
ROOFC = [(0.08, 0.08, 0.085), (0.14, 0.10, 0.08), (0.10, 0.11, 0.12)]
trim_m = mat("trim", (0.85, 0.85, 0.83), rough=0.5)
glass_m = mat("win", (0.02, 0.025, 0.03), rough=0.05, spec=1.0)
door_m = mat("door", (0.25, 0.05, 0.04), rough=0.4)
gdoor_m = mat("gdoor", (0.75, 0.75, 0.72), rough=0.5, bump="siding", bump_scale=4, bump_str=0.3)


def window(cx, cy, z, w, h, face):
    """face: -1 front (-y) or +1 back."""
    box("wt", (cx, cy + face * 0.03, z), (w + 0.2, 0.1, h + 0.2), trim_m)
    box("wg", (cx, cy + face * 0.09, z), (w, 0.06, h), glass_m)


def neighbour(cx, cy, w, d, stories, facing=-1, seed=0, yard_tree=True):
    r = random.Random(seed)
    wall_col = r.choice(SIDING)
    wall = mat(f"siding{seed}", wall_col, rough=0.7, bump="siding", bump_scale=9, bump_str=0.4)
    brick = mat(f"brick{seed}", (0.30, 0.12, 0.07), rough=0.85, bump="brick", bump_scale=6, bump_str=0.5,
                color2=(0.38, 0.16, 0.09), noise_scale=20)
    roofm = mat(f"roof{seed}", r.choice(ROOFC), rough=0.85, bump="shingle", bump_scale=5, bump_str=0.6)
    hgt = 3.0 * stories
    box("nb", (cx, cy, hgt / 2), (w, d, hgt), wall)
    if r.random() < 0.6:
        box("nbb", (cx, cy + facing * (d / 2 + 0.02), 1.4), (w, 0.08, 2.8), brick)
    prism_roof("nr", (cx, cy, hgt), w, d, d * 0.42, 0.45, roofm)
    fy = cy + facing * (d / 2 + 0.05)
    for s in range(stories):
        for k in range(3 if w > 9 else 2):
            wx = cx - w / 2 + (k + 0.7) * (w / (3.3 if w > 9 else 2.4))
            window(wx, fy, 1.5 + s * 3.0, 1.0, 1.4, facing)
    box("nd", (cx + w * 0.15, fy + facing * 0.06, 1.05), (1.0, 0.08, 2.1), door_m)
    # attached garage
    gx = cx + w / 2 + 3.2
    box("ng", (gx, cy + facing * 0.8, 1.5), (6.2, d - 1.6, 3.0), wall)
    prism_roof("ngr", (gx, cy + facing * 0.8, 3.0), 6.2, d - 1.6, 2.0, 0.3, roofm)
    box("ngd", (gx, cy + facing * (d / 2 - 0.8 + 0.05), 1.15), (4.8, 0.08, 2.3), gdoor_m)
    box("ndw", (gx, cy + facing * (d / 2 + 6), 0.015), (4.4, 10.5, 0.06), concrete)
    # yard tree + mailbox
    if yard_tree:
        tree(cx - w / 2 - 2.5 + r.uniform(-1, 1), cy + facing * (d / 2 + 4.5), r.uniform(7, 10))
    for kx in (-0.25, 0.25):
        shrub(cx + kx * w, cy + facing * (d / 2 + 0.7), 0.5)


# same side of the street (left and right of the LEGO house)
neighbour(-22, 0, 11, 9, 2, seed=1, yard_tree=False)
neighbour(23, 1, 10, 8.5, 2, seed=2)
neighbour(-46, 0.5, 12, 9, 2, seed=3)
neighbour(46, 0, 11, 9, 1, seed=4)
# across the street, facing us
for k, x in enumerate((-36, -12, 12, 36)):
    neighbour(x, ROAD_Y - 19, 11, 9, 2 if k % 2 else 1, facing=1, seed=10 + k)
# background trees behind the houses
for x in range(-70, 75, 7):
    tree(x + rnd.uniform(-2, 2), 16 + rnd.uniform(0, 8), rnd.uniform(9, 15),
         rnd.choice(leaf_mats))
# street trees along the sidewalk
for x in (-30, -14, 14, 30):
    tree(x, ROAD_Y + 8.6, rnd.uniform(6, 8))
# mailbox for the LEGO house
post = mat("post", (0.05, 0.05, 0.05), rough=0.6)
box("mbpost", (-7.6, -8.4, 0.55), (0.12, 0.12, 1.1), post)
box("mb", (-7.6, -8.4, 1.2), (0.3, 0.55, 0.3), post)

# ----------------------------------------------------------------- sky, sun, camera
world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
wn = world.node_tree
sky = wn.nodes.new("ShaderNodeTexSky"); sky.sky_type = "NISHITA"
sky.sun_elevation = math.radians(24); sky.sun_rotation = math.radians(215)
sky.air_density = 1.2; sky.dust_density = 1.5; sky.sun_disc = False
wn.links.new(sky.outputs["Color"], wn.nodes["Background"].inputs["Color"])
wn.nodes["Background"].inputs["Strength"].default_value = 0.32
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(66), 0, math.radians(-145)))
sun = bpy.context.object.data; sun.energy = 4.2; sun.angle = math.radians(1.5)
sun.color = (1.0, 0.93, 0.82)

cam_data = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam); scene.camera = cam
cam.location = (-17.5, -31.0, 7.2)
target = Vector((1.2, -0.8, 4.4))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
cam_data.lens = 50
cam_data.dof.use_dof = True
cam_data.dof.focus_distance = (target - cam.location).length
cam_data.dof.aperture_fstop = 1.6
cam_data.shift_x = -0.08
cam_data.shift_y = 0.06

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = False
try:
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
scene.cycles.max_bounces = 6
scene.render.resolution_x, scene.render.resolution_y = 1650, 1275
scene.view_settings.view_transform = "Filmic"
scene.view_settings.look = "Medium High Contrast"
scene.view_settings.exposure = -1.2
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("DONE", OUT)
