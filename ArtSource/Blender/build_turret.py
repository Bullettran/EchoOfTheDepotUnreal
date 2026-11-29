import bpy
import math
import json
import os
from mathutils import Vector

OUT_DIR = r"E:\projects\EchoOfTheDepot\ArtSource\Blender"
RENDER_PATH = r"E:\projects\EchoOfTheDepot\Saved\turret_preview.png"
BLEND_PATH = os.path.join(OUT_DIR, "AR07_Turret.blend")

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.materials, bpy.data.curves, bpy.data.meshes, bpy.data.cameras, bpy.data.lights):
    for block in list(datablocks):
        if block.users == 0:
            datablocks.remove(block)

scene = bpy.context.scene
model_collection = bpy.data.collections.new("AR07_TURRET")
stage_collection = bpy.data.collections.new("STAGE")
scene.collection.children.link(model_collection)
scene.collection.children.link(stage_collection)
root = bpy.data.objects.new("SM_AR07_Turret_ROOT", None)
model_collection.objects.link(root)
root["asset"] = "SM_AR07_Turret"
root["description"] = "Twin-barrel automated depot defence turret"
root["units"] = "meters"
root["forward"] = "-Y"
model_objects = []


def move_to_collection(obj, collection):
    for current in list(obj.users_collection):
        current.objects.unlink(obj)
    collection.objects.link(obj)


def material(name, color, metallic=0.0, roughness=0.5, noise=False, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    if emission:
        bsdf.inputs['Emission Color'].default_value = (*color, 1)
        bsdf.inputs['Emission Strength'].default_value = emission
    if noise:
        coords = nodes.new('ShaderNodeTexCoord')
        weather = nodes.new('ShaderNodeTexNoise')
        weather.inputs['Scale'].default_value = 8.5
        weather.inputs['Detail'].default_value = 4.0
        weather.inputs['Roughness'].default_value = 0.72
        links.new(coords.outputs['Object'], weather.inputs['Vector'])
        base_ramp = nodes.new('ShaderNodeValToRGB')
        base_ramp.color_ramp.elements[0].position = 0.18
        base_ramp.color_ramp.elements[0].color = (*(c * 0.60 for c in color), 1)
        base_ramp.color_ramp.elements[1].position = 0.72
        base_ramp.color_ramp.elements[1].color = (*(min(1, c * 1.12) for c in color), 1)
        links.new(weather.outputs['Fac'], base_ramp.inputs[0])
        rust_mask = nodes.new('ShaderNodeValToRGB')
        rust_mask.color_ramp.elements[0].position = 0.54
        rust_mask.color_ramp.elements[0].color = (0, 0, 0, 1)
        rust_mask.color_ramp.elements[1].position = 0.68
        rust_mask.color_ramp.elements[1].color = (0.88, 0.88, 0.88, 1)
        links.new(weather.outputs['Fac'], rust_mask.inputs[0])
        mix = nodes.new('ShaderNodeMixRGB')
        mix.blend_type = 'MIX'
        mix.inputs[2].default_value = (0.15, 0.047, 0.016, 1)
        links.new(rust_mask.outputs['Color'], mix.inputs[0])
        links.new(base_ramp.outputs['Color'], mix.inputs[1])
        links.new(mix.outputs[0], bsdf.inputs['Base Color'])
        micro = nodes.new('ShaderNodeTexNoise')
        micro.inputs['Scale'].default_value = 145.0
        micro.inputs['Detail'].default_value = 2.0
        links.new(coords.outputs['Object'], micro.inputs['Vector'])
        bump = nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.22
        bump.inputs['Distance'].default_value = 0.012
        links.new(micro.outputs['Fac'], bump.inputs['Height'])
        links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
        rough_map = nodes.new('ShaderNodeMapRange')
        rough_map.inputs['From Min'].default_value = 0.0
        rough_map.inputs['From Max'].default_value = 1.0
        rough_map.inputs['To Min'].default_value = max(0.15, roughness - 0.12)
        rough_map.inputs['To Max'].default_value = min(0.95, roughness + 0.16)
        links.new(weather.outputs['Fac'], rough_map.inputs['Value'])
        links.new(rough_map.outputs['Result'], bsdf.inputs['Roughness'])
    return mat


steel = material("M_AR07_Gunmetal", (0.055, 0.064, 0.065), 0.64, 0.50, True)
edge = material("M_AR07_EdgeSteel", (0.15, 0.17, 0.17), 0.78, 0.40, True)
black = material("M_AR07_Black", (0.012, 0.015, 0.015), 0.30, 0.58)
olive = material("M_AR07_OliveArmor", (0.095, 0.11, 0.085), 0.24, 0.64, True)
yellow = material("M_AR07_WarningOchre", (0.42, 0.27, 0.065), 0.22, 0.62, True)
brass = material("M_AR07_Brass", (0.30, 0.19, 0.065), 0.72, 0.42)
white = material("M_AR07_Stencil", (0.48, 0.51, 0.44), 0.05, 0.72)
glass = material("M_AR07_Optic", (0.015, 0.17, 0.20), 0.35, 0.20, False, 0.8)
red = material("M_AR07_StatusRed", (0.30, 0.018, 0.008), 0.1, 0.42, False, 0.7)
rust = material("M_AR07_RustDeposits", (0.12, 0.036, 0.012), 0.05, 0.88, True)
scratch = material("M_AR07_ExposedSteel", (0.20, 0.21, 0.19), 0.72, 0.50)


def finish(obj, name, mat, bevel=0.0, smooth=False):
    obj.name = name
    move_to_collection(obj, model_collection)
    obj.parent = root
    if mat:
        obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Edge bevel", 'BEVEL')
        mod.width = bevel * 0.55
        mod.segments = 3
        mod.harden_normals = True
        normal = obj.modifiers.new("Weighted normals", 'WEIGHTED_NORMAL')
        normal.keep_sharp = True
    if smooth and obj.type == 'MESH':
        for poly in obj.data.polygons:
            poly.use_smooth = True
    model_objects.append(obj)
    return obj


def cube(name, loc, size, mat, bevel=0.025, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, name, mat, bevel)


def cylinder(name, loc, radius, depth, mat, rot=(0, 0, 0), vertices=48, bevel=0.015):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc, rotation=rot)
    return finish(bpy.context.object, name, mat, bevel, True)


def torus(name, loc, major, minor, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=10, major_radius=major, minor_radius=minor, location=loc, rotation=rot)
    return finish(bpy.context.object, name, mat, 0, True)


def cone(name, loc, r1, r2, depth, mat, vertices=12):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=r1, radius2=r2, depth=depth, location=loc)
    return finish(bpy.context.object, name, mat, 0.025, False)


def cable(name, points, radius=0.028):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.resolution_u = 16
    curve.bevel_depth = radius
    curve.bevel_resolution = 3
    spline = curve.splines.new('BEZIER')
    spline.bezier_points.add(len(points) - 1)
    for point, co in zip(spline.bezier_points, points):
        point.co = co
        point.handle_left_type = 'AUTO'
        point.handle_right_type = 'AUTO'
    obj = bpy.data.objects.new(name, curve)
    model_collection.objects.link(obj)
    obj.parent = root
    curve.materials.append(black)
    model_objects.append(obj)
    return obj


def text(name, body, loc, size, mat, rot=(math.pi / 2, 0, 0)):
    curve = bpy.data.curves.new(name, 'FONT')
    curve.body = body
    curve.align_x = 'CENTER'
    curve.align_y = 'CENTER'
    curve.size = size
    curve.extrude = 0.001
    obj = bpy.data.objects.new(name, curve)
    obj.location = loc
    obj.rotation_euler = rot
    model_collection.objects.link(obj)
    obj.parent = root
    curve.materials.append(mat)
    model_objects.append(obj)
    return obj


# Bolted foundation and yaw mechanism.
cylinder("AR07_Base_AnchorPlate", (0, 0, 0.11), 0.88, 0.22, steel, vertices=16, bevel=0.035)
cylinder("AR07_Base_LowerRing", (0, 0, 0.27), 0.73, 0.14, black, vertices=64)
torus("AR07_Base_ArmorLip", (0, 0, 0.30), 0.70, 0.055, edge)
cylinder("AR07_Yaw_Collar", (0, 0, 0.47), 0.54, 0.28, olive, vertices=16, bevel=0.03)
cylinder("AR07_Yaw_Bearing", (0, 0, 0.63), 0.45, 0.10, edge, vertices=64)
for i in range(12):
    a = i * math.tau / 12
    cylinder(f"AR07_AnchorBolt_{i:02d}", (0.73 * math.cos(a), 0.73 * math.sin(a), 0.245), 0.055, 0.055, edge, vertices=6, bevel=0.005)
for i in range(16):
    a = i * math.tau / 16
    cube(f"AR07_YawTooth_{i:02d}", (0.50 * math.cos(a), 0.50 * math.sin(a), 0.46), (0.09, 0.09, 0.18), steel, 0.008, (0, 0, a))
cone("AR07_Pedestal", (0, 0.05, 0.89), 0.43, 0.34, 0.52, steel, 8)
cube("AR07_PedestalFrontPanel", (0, -0.36, 0.87), (0.46, 0.055, 0.27), olive, 0.025)
for x in (-0.16, 0.16):
    cylinder("AR07_PanelFastener_" + str(x), (x, -0.397, 0.89), 0.025, 0.02, edge, (math.pi / 2, 0, 0), 6, 0.003)

# Elevation yoke and armored receiver.
for side in (-1, 1):
    cube(f"AR07_YokeCheek_{side}", (side * 0.69, 0.08, 1.25), (0.24, 0.72, 0.78), olive, 0.055, (0, side * math.radians(-8), 0))
    cylinder(f"AR07_ElevationPivot_{side}", (side * 0.82, -0.02, 1.53), 0.24, 0.18, steel, (0, math.pi / 2, 0), 48, 0.02)
    cylinder(f"AR07_PivotCap_{side}", (side * 0.925, -0.02, 1.53), 0.13, 0.035, edge, (0, math.pi / 2, 0), 12, 0.008)

rings = [
    (1.24, 0.55, -0.48, 0.54),
    (1.76, 0.72, -0.72, 0.66),
    (2.04, 0.59, -0.47, 0.54),
]
verts = []
for z, half_w, front, rear in rings:
    verts.extend([(-half_w, front, z), (half_w, front, z), (half_w, rear, z), (-half_w, rear, z)])
faces = [(3, 2, 1, 0), (8, 9, 10, 11)]
for ring in range(2):
    for j in range(4):
        a = ring * 4 + j
        b = ring * 4 + (j + 1) % 4
        c = (ring + 1) * 4 + (j + 1) % 4
        d = (ring + 1) * 4 + j
        faces.append((a, b, c, d))
mesh = bpy.data.meshes.new("AR07_ReceiverMesh")
mesh.from_pydata(verts, [], faces)
mesh.update()
obj = bpy.data.objects.new("AR07_ArmoredReceiver", mesh)
model_collection.objects.link(obj)
finish(obj, "AR07_ArmoredReceiver", steel, 0.055)
cube("AR07_TopArmor", (0, 0.08, 2.055), (1.05, 0.86, 0.10), olive, 0.035)
cube("AR07_FrontIDPlate", (0, -0.605, 1.91), (0.58, 0.045, 0.21), black, 0.015)
text("AR07_IDStencil", "AR-07", (0, -0.632, 1.91), 0.14, white)
for side in (-1, 1):
    cube(f"AR07_SideArmor_{side}", (side * 0.69, 0.15, 1.69), (0.08, 0.76, 0.45), olive, 0.025, (0, side * math.radians(9), 0))
    for y in (-0.13, 0.39):
        cylinder(f"AR07_SideBolt_{side}_{y}", (side * 0.743, y, 1.73), 0.026, 0.018, edge, (0, math.pi / 2, 0), 6, 0.003)

# Long, narrow service barrels: functional proportions instead of toy-like stubs.
for index, x in enumerate((-0.29, 0.29), 1):
    z = 1.62
    cylinder(f"AR07_Barrel_{index}", (x, -2.03, z), 0.068, 2.90, edge, (math.pi / 2, 0, 0), 48, 0.006)
    cylinder(f"AR07_ReceiverSleeve_{index}", (x, -0.77, z), 0.15, 0.26, black, (math.pi / 2, 0, 0), 48, 0.012)
    cylinder(f"AR07_CoolingJacket_{index}", (x, -1.24, z), 0.115, 0.84, steel, (math.pi / 2, 0, 0), 32, 0.009)
    for j, y in enumerate((-0.88, -1.08, -1.28, -1.48, -1.68)):
        torus(f"AR07_CoolingRing_{index}_{j}", (x, y, z), 0.115, 0.014, edge, (math.pi / 2, 0, 0))
    for side in (-1, 1):
        for y in (-1.06, -1.34, -1.58):
            cube(f"AR07_JacketSlot_{index}_{side}_{y}", (x + side * 0.113, y, z), (0.010, 0.13, 0.052), black, 0.005)
    cylinder(f"AR07_MuzzleBrake_{index}", (x, -3.33, z), 0.132, 0.32, steel, (math.pi / 2, 0, 0), 16, 0.012)
    torus(f"AR07_MuzzleLip_{index}", (x, -3.495, z), 0.100, 0.025, edge, (math.pi / 2, 0, 0))
    cylinder(f"AR07_MuzzleDark_{index}", (x, -3.502, z), 0.078, 0.012, black, (math.pi / 2, 0, 0), 48, 0)
    for side in (-1, 1):
        cube(f"AR07_MuzzleSlot_{index}_{side}", (x + side * 0.13, -3.33, z), (0.012, 0.15, 0.060), black, 0.004)

# Ammunition box and segmented feed chute.
cube("AR07_AmmoBox", (-1.00, 0.22, 1.46), (0.47, 0.91, 0.62), olive, 0.045)
cube("AR07_AmmoLid", (-1.00, 0.22, 1.79), (0.51, 0.95, 0.09), steel, 0.022)
for y in (-0.08, 0.50):
    cube("AR07_AmmoLatch_" + str(y), (-1.25, y, 1.60), (0.035, 0.10, 0.22), edge, 0.008)
text("AR07_AmmoStencil", "12.7", (-1.246, 0.22, 1.45), 0.16, white, (math.pi / 2, 0, -math.pi / 2))
for i in range(10):
    t = i / 9
    x = -0.91 + 0.36 * t
    y = -0.22 - 0.12 * math.sin(t * math.pi)
    z = 1.44 + 0.09 * t
    cylinder(f"AR07_FeedRound_{i:02d}", (x, y, z), 0.045, 0.16, brass, (0, math.pi / 2, 0), 16, 0.005)
    if i < 9:
        cube(f"AR07_FeedLink_{i:02d}", (x + 0.018, y, z - 0.05), (0.07, 0.10, 0.035), black, 0.005)

# Compact salvaged sensor head, status lights, rear cabling and antenna.
cube("AR07_SensorHousing", (0.39, 0.12, 2.24), (0.42, 0.55, 0.28), steel, 0.040)
cube("AR07_SensorHood", (0.39, -0.17, 2.28), (0.47, 0.10, 0.20), olive, 0.020)
cylinder("AR07_MainOptic", (0.39, -0.185, 2.24), 0.105, 0.085, black, (math.pi / 2, 0, 0), 48, 0.009)
cylinder("AR07_OpticGlass", (0.39, -0.233, 2.24), 0.075, 0.014, glass, (math.pi / 2, 0, 0), 48, 0.004)
cylinder("AR07_Rangefinder", (0.57, -0.17, 2.23), 0.038, 0.055, red, (math.pi / 2, 0, 0), 32, 0.004)
cylinder("AR07_AntennaBase", (-0.42, 0.37, 2.16), 0.065, 0.14, black, vertices=32)
cylinder("AR07_Antenna", (-0.42, 0.37, 2.43), 0.012, 0.50, edge, vertices=16, bevel=0.002)
cylinder("AR07_StatusLED", (-0.28, -0.46, 2.09), 0.032, 0.025, red, vertices=24, bevel=0.004)
for i, x in enumerate((-0.30, 0.0, 0.30)):
    cable(f"AR07_RearCable_{i}", [(x, 0.64, 1.70), (x * 1.25, 0.86, 1.30), (x * 0.85, 0.61, 0.84), (x * 0.65, 0.42, 0.61)], 0.027)

# Small warning panel on the front of the base.
cube("AR07_WarningPlate", (0, -0.535, 0.47), (0.42, 0.025, 0.15), yellow, 0.008)
for x in (-0.14, 0.0, 0.14):
    cube("AR07_WarningStripe_" + str(x), (x, -0.551, 0.47), (0.055, 0.009, 0.15), black, 0.002, (0, math.radians(-22), 0))

# Lower and slightly narrow the foundation to remove the toy-like silhouette.
base_prefixes = (
    "AR07_Base_", "AR07_Yaw_", "AR07_AnchorBolt_", "AR07_YawTooth_",
    "AR07_Pedestal", "AR07_PanelFastener_", "AR07_Warning",
)
for obj in model_objects:
    if obj.name.startswith(base_prefixes):
        obj.location.x *= 0.85
        obj.location.y *= 0.85
        obj.location.z *= 0.86
        obj.scale.x *= 0.85
        obj.scale.y *= 0.85
        obj.scale.z *= 0.86

# Field repairs, paint chips and rust trails: the turret belongs to a sixty-year-old depot.
cube("AR07_FieldRepairPlate", (0.752, 0.18, 1.67), (0.035, 0.38, 0.26), rust, 0.009, (0, math.radians(9), 0))
for y in (0.035, 0.325):
    for z in (1.565, 1.775):
        cylinder(f"AR07_RepairBolt_{y}_{z}", (0.779, y, z), 0.018, 0.014, edge, (0, math.pi / 2, 0), 6, 0.002)
for index, (x, z, length) in enumerate(((-0.49, 1.73, 0.19), (0.48, 1.75, 0.15), (-0.43, 1.60, 0.12))):
    cube(f"AR07_FrontRustTrail_{index}", (x, -0.718, z), (0.016, 0.007, length), rust, 0.002, (math.radians(24.8), 0, 0))
for index, (x, y, length, angle) in enumerate((
    (-0.32, -0.12, 0.18, 0.35), (0.18, -0.24, 0.12, -0.50),
    (0.31, 0.12, 0.20, 0.70), (-0.12, 0.29, 0.15, -0.20),
    (-0.38, 0.24, 0.09, 0.90), (0.05, 0.02, 0.11, 0.15),
)):
    cube(f"AR07_TopScratch_{index}", (x, y, 2.106), (length, 0.006, 0.002), scratch, 0, (0, 0, angle))
cube("AR07_RearVentRecess", (0, 0.675, 1.60), (0.72, 0.035, 0.43), black, 0.010)
for index in range(6):
    cube(f"AR07_RearVentSlat_{index}", (0, 0.700, 1.425 + index * 0.07), (0.66, 0.032, 0.026), steel, 0.005)


def paint_chip(name, center, radius_a, radius_b, plane, mat, seed):
    vertices = []
    rotation = math.radians(24.8) if plane == 'FRONT' else 0.0
    for i in range(8):
        angle = i * math.tau / 8
        variation = 0.72 + 0.28 * (0.5 + 0.5 * math.sin(seed * 1.73 + i * 4.17))
        a = radius_a * math.cos(angle) * variation
        b = radius_b * math.sin(angle) * variation
        if plane == 'FRONT':
            local = Vector((a, 0, b))
            point = Vector(center) + Vector((local.x, local.z * math.sin(rotation), local.z * math.cos(rotation)))
        elif plane == 'SIDE':
            point = Vector(center) + Vector((0, a, b))
        else:
            point = Vector(center) + Vector((a, b, 0))
        vertices.append(point)
    chip_mesh = bpy.data.meshes.new(name + "Mesh")
    chip_mesh.from_pydata(vertices, [], [tuple(range(8))])
    chip_mesh.update()
    chip = bpy.data.objects.new(name, chip_mesh)
    model_collection.objects.link(chip)
    finish(chip, name, mat)


for index, (x, z, rx, rz) in enumerate((
    (-0.57, 1.79, 0.075, 0.035), (0.55, 1.84, 0.060, 0.040),
    (-0.43, 1.97, 0.085, 0.026), (0.36, 1.98, 0.065, 0.022),
    (-0.52, 1.64, 0.045, 0.025), (0.51, 1.67, 0.052, 0.032),
)):
    y = -0.48 + (z - 1.24) * (-0.24 / 0.52) if z <= 1.76 else -0.72 + (z - 1.76) * (0.25 / 0.28)
    paint_chip(f"AR07_FrontPaintChip_{index}", (x, y - 0.006, z), rx, rz, 'FRONT', rust if index % 2 == 0 else black, index + 2)
for index, (y, z, ry, rz) in enumerate((
    (-0.20, 1.08, 0.065, 0.028), (-0.22, 1.28, 0.050, 0.040),
    (-0.15, 1.47, 0.060, 0.025), (0.30, 1.05, 0.080, 0.025),
    (0.34, 1.36, 0.055, 0.035),
)):
    paint_chip(f"AR07_YokePaintChip_{index}", (0.815, y, z), ry, rz, 'SIDE', rust if index % 2 == 0 else scratch, index + 11)
for index, (x, y, rx, ry) in enumerate((
    (-0.43, -0.25, 0.07, 0.035), (0.38, -0.19, 0.06, 0.025),
    (-0.30, 0.35, 0.08, 0.030), (0.23, 0.30, 0.05, 0.035),
)):
    paint_chip(f"AR07_TopPaintChip_{index}", (x, y, 2.107), rx, ry, 'TOP', rust if index % 2 == 0 else black, index + 23)

# Studio stage, deliberately separate from the editable asset.
def stage_object(obj, name, mat=None):
    obj.name = name
    move_to_collection(obj, stage_collection)
    if mat:
        obj.data.materials.append(mat)
    return obj


ground_mat = material("M_Stage", (0.026, 0.033, 0.040), 0.15, 0.62)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.035))
stage_object(bpy.context.object, "STAGE_Ground", ground_mat)


def point_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def area_light(name, loc, energy, color, size, target):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = energy
    data.color = color
    data.shape = 'DISK'
    data.size = size
    obj = bpy.data.objects.new(name, data)
    stage_collection.objects.link(obj)
    obj.location = loc
    point_at(obj, target)
    return obj


area_light("STAGE_Key", (2.5, -4.5, 6.0), 1100, (1.0, 0.82, 0.62), 4.0, (0, -0.5, 1.1))
area_light("STAGE_Fill", (-4.0, -2.0, 3.2), 720, (0.55, 0.68, 0.88), 3.5, (0, -0.5, 1.2))
area_light("STAGE_Rim", (1.0, 3.5, 5.0), 1350, (0.70, 0.82, 0.92), 3.0, (0, 0, 1.3))
world = bpy.data.worlds.new("STAGE_World")
world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.025, 0.035, 0.05, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.25
scene.world = world

camera_data = bpy.data.cameras.new("STAGE_Camera")
camera = bpy.data.objects.new("STAGE_Camera", camera_data)
stage_collection.objects.link(camera)
camera.location = (5.3, -7.8, 3.9)
camera_data.lens = 56
point_at(camera, (0, -0.75, 1.25))
scene.camera = camera

scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1.0
scene.render.engine = 'CYCLES'
scene.cycles.samples = 40
scene.cycles.use_denoising = True
scene.render.resolution_x = 1100
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = RENDER_PATH
scene.render.film_transparent = False
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'

# Open the source file in a useful material-colored viewport.
bpy.ops.object.select_all(action='DESELECT')
root.select_set(True)
bpy.context.view_layer.objects.active = root
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.shading.type = 'SOLID'
            space.shading.color_type = 'MATERIAL'
            space.shading.show_cavity = True
            space.overlay.show_extras = False
            space.region_3d.view_location = (0, -0.6, 1.25)
            space.region_3d.view_distance = 7.2
            space.region_3d.view_rotation = camera.rotation_euler.to_quaternion()

points = []
for obj in model_objects:
    if obj.type == 'MESH':
        points.extend(obj.matrix_world @ Vector(corner) for corner in obj.bound_box)
minimum = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
maximum = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
validation = {
    "asset": root["asset"],
    "model_objects": len(model_objects),
    "mesh_objects": sum(obj.type == 'MESH' for obj in model_objects),
    "base_vertices": sum(len(obj.data.vertices) for obj in model_objects if obj.type == 'MESH'),
    "dimensions_m": [round(v, 3) for v in (maximum - minimum)],
    "blend": BLEND_PATH,
    "render": RENDER_PATH,
}
assert validation["model_objects"] > 80
assert validation["dimensions_m"][2] > 2.5
print("TURRET_VALIDATION " + json.dumps(validation), flush=True)

bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print("TURRET_COMPLETE", flush=True)
