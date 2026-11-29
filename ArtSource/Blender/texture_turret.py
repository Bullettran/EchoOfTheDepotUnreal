import bpy
import os
import json

OUT_DIR = r"E:\projects\EchoOfTheDepot\ArtSource\Blender"
TEXTURE_DIR = os.path.join(OUT_DIR, "Textures")
BLEND_PATH = os.path.join(OUT_DIR, "AR07_Turret_PBR.blend")
FBX_PATH = os.path.join(OUT_DIR, "AR07_Turret.fbx")
RENDER_PATH = r"E:\projects\EchoOfTheDepot\Saved\turret_preview.png"

scene = bpy.context.scene
collection = bpy.data.collections.get("AR07_TURRET")
root = bpy.data.objects.get("SM_AR07_Turret_ROOT")
if not collection or not root:
    raise RuntimeError("AR07 source collection/root was not found")
model_objects = list(collection.all_objects)

SETS = {
    "M_AR07_Gunmetal": {
        "group": "railing",
        "base": "T_Railing01a_albedo.png",
        "normal": "T_Railing01a_normal.png",
        "orm": "T_Railing01a_ORM.png",
        "tint": (0.32, 0.40, 0.46, 1),
        "viewport": (0.09, 0.11, 0.12, 1),
    },
    "M_AR07_OliveArmor": {
        "group": "railing",
        "base": "T_Railing01a_albedo.png",
        "normal": "T_Railing01a_normal.png",
        "orm": "T_Railing01a_ORM.png",
        "tint": (0.28, 0.36, 0.22, 1),
        "viewport": (0.11, 0.13, 0.085, 1),
    },
    "M_AR07_EdgeSteel": {
        "group": "pipe",
        "base": "T_PipeSet01b_albedo.png",
        "normal": "T_PipeSet01b_normal.png",
        "orm": "T_PipeSet01b_ORM.png",
        "tint": (0.36, 0.42, 0.46, 1),
        "viewport": (0.16, 0.18, 0.18, 1),
    },
    "M_AR07_WarningOchre": {
        "group": "warning",
        "base": "T_VentilationPipe01a_albedo.png",
        "normal": "T_VentilationPipe01a_normal.png",
        "orm": "T_VentilationPipe01a_ORM.png",
        "tint": (0.72, 0.64, 0.46, 1),
        "viewport": (0.42, 0.28, 0.06, 1),
    },
}

REGIONS = {
    "railing": [
        (0.035, 0.035, 0.215, 0.29),
        (0.035, 0.345, 0.215, 0.60),
        (0.035, 0.655, 0.215, 0.95),
        (0.260, 0.035, 0.465, 0.29),
        (0.260, 0.345, 0.465, 0.60),
        (0.260, 0.655, 0.465, 0.95),
    ],
    "pipe": [
        (0.025, 0.025, 0.225, 0.975),
        (0.265, 0.025, 0.465, 0.975),
    ],
    "warning": [
        (0.025, 0.72, 0.60, 0.975),
    ],
}

image_cache = {}


def load_image(filename, non_color=False):
    key = (filename, non_color)
    if key in image_cache:
        return image_cache[key]
    path = os.path.join(TEXTURE_DIR, filename)
    if not os.path.exists(path):
        raise RuntimeError("Missing texture: " + path)
    image = bpy.data.images.load(path, check_existing=True)
    if non_color:
        image.colorspace_settings.name = 'Non-Color'
    else:
        image.colorspace_settings.name = 'sRGB'
    image.pack()
    image.filepath = "//Textures/" + filename
    image_cache[key] = image
    return image


def build_pbr(mat, settings):
    mat.use_nodes = True
    mat.diffuse_color = settings["viewport"]
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    output = nodes.new('ShaderNodeOutputMaterial')
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

    base = nodes.new('ShaderNodeTexImage')
    base.name = 'PBR_BaseColor'
    base.image = load_image(settings["base"])
    base.extension = 'REPEAT'
    tint = nodes.new('ShaderNodeMixRGB')
    tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = 1.0
    tint.inputs[2].default_value = settings["tint"]
    links.new(base.outputs['Color'], tint.inputs[1])

    orm = nodes.new('ShaderNodeTexImage')
    orm.name = 'PBR_ORM'
    orm.image = load_image(settings["orm"], True)
    orm.extension = 'REPEAT'
    separate = nodes.new('ShaderNodeSeparateColor')
    links.new(orm.outputs['Color'], separate.inputs['Color'])
    ao = nodes.new('ShaderNodeMixRGB')
    ao.blend_type = 'MULTIPLY'
    ao.inputs[0].default_value = 1.0
    links.new(tint.outputs[0], ao.inputs[1])
    links.new(separate.outputs['Red'], ao.inputs[2])
    links.new(ao.outputs[0], bsdf.inputs['Base Color'])
    roughness = nodes.new('ShaderNodeMapRange')
    roughness.inputs['From Min'].default_value = 0.0
    roughness.inputs['From Max'].default_value = 1.0
    roughness.inputs['To Min'].default_value = 0.32
    roughness.inputs['To Max'].default_value = 0.85
    links.new(separate.outputs['Green'], roughness.inputs['Value'])
    links.new(roughness.outputs['Result'], bsdf.inputs['Roughness'])
    links.new(separate.outputs['Blue'], bsdf.inputs['Metallic'])

    normal = nodes.new('ShaderNodeTexImage')
    normal.name = 'PBR_Normal'
    normal.image = load_image(settings["normal"], True)
    normal.extension = 'REPEAT'
    normal_map = nodes.new('ShaderNodeNormalMap')
    normal_map.inputs['Strength'].default_value = 0.85
    links.new(normal.outputs['Color'], normal_map.inputs['Color'])
    links.new(normal_map.outputs['Normal'], bsdf.inputs['Normal'])
    mat["texture_source"] = "UndergroundTunnel"
    mat["pbr_set"] = settings["group"]


for material_name, settings in SETS.items():
    material = bpy.data.materials.get(material_name)
    if not material:
        raise RuntimeError("Source material not found: " + material_name)
    build_pbr(material, settings)

pbr_materials = {name: bpy.data.materials[name] for name in SETS}
textured_objects = []
for obj in model_objects:
    if obj.type != 'MESH':
        continue
    group = None
    for slot in obj.material_slots:
        if slot.material and slot.material.name in SETS:
            group = SETS[slot.material.name]["group"]
            break
    if not group:
        continue
    if not obj.data.uv_layers:
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15192, island_margin=0.02)
        bpy.ops.object.mode_set(mode='OBJECT')
    uv = obj.data.uv_layers.active.data
    min_u = min(item.uv.x for item in uv)
    max_u = max(item.uv.x for item in uv)
    min_v = min(item.uv.y for item in uv)
    max_v = max(item.uv.y for item in uv)
    span_u = max(max_u - min_u, 0.00001)
    span_v = max(max_v - min_v, 0.00001)
    regions = REGIONS[group]
    index = sum(ord(char) for char in obj.name) % len(regions)
    left, bottom, right, top = regions[index]
    for item in uv:
        u = (item.uv.x - min_u) / span_u
        v = (item.uv.y - min_v) / span_v
        item.uv.x = left + u * (right - left)
        item.uv.y = bottom + v * (top - bottom)
    obj["uv_layout"] = group + "_atlas_region_" + str(index)
    textured_objects.append(obj)

# Export a separate mesh copy of cables and text while keeping the source editable.
export_objects = [obj for obj in model_objects if obj.type == 'MESH'] + [root]
temporary = []
for obj in model_objects:
    if obj.type not in {'CURVE', 'FONT'}:
        continue
    duplicate = obj.copy()
    if obj.data:
        duplicate.data = obj.data.copy()
    collection.objects.link(duplicate)
    duplicate.parent = root
    bpy.ops.object.select_all(action='DESELECT')
    duplicate.select_set(True)
    bpy.context.view_layer.objects.active = duplicate
    bpy.ops.object.convert(target='MESH')
    converted = bpy.context.object
    temporary.append(converted)
    export_objects.append(converted)

bpy.ops.object.select_all(action='DESELECT')
for obj in export_objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = root
bpy.ops.export_scene.fbx(
    filepath=FBX_PATH,
    use_selection=True,
    object_types={'EMPTY', 'MESH'},
    axis_forward='-Z',
    axis_up='Y',
    apply_scale_options='FBX_SCALE_UNITS',
    use_mesh_modifiers=True,
    mesh_smooth_type='FACE',
    path_mode='RELATIVE',
)
for obj in temporary:
    bpy.data.objects.remove(obj, do_unlink=True)

root["textures"] = "UndergroundTunnel PBR: Railing01a, PipeSet01b, VentilationPipe01a"
root["fbx_export"] = "AR07_Turret.fbx; source textures in ArtSource/Blender/Textures"
scene.render.filepath = RENDER_PATH
scene.cycles.samples = 48
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.shading.type = 'MATERIAL'
            space.shading.use_scene_world = True
            space.shading.use_scene_lights = True

bpy.ops.object.select_all(action='DESELECT')
root.select_set(True)
bpy.context.view_layer.objects.active = root
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

validation = {
    "textured_meshes": len(textured_objects),
    "packed_images": len({image.name for image in image_cache.values() if image.packed_file}),
    "uv_assigned": sum(bool(obj.data.uv_layers) for obj in textured_objects),
    "fbx_bytes": os.path.getsize(FBX_PATH) if os.path.exists(FBX_PATH) else 0,
    "blend": BLEND_PATH,
    "render": RENDER_PATH,
}
assert validation["textured_meshes"] > 80
assert validation["packed_images"] >= 9
assert validation["uv_assigned"] == validation["textured_meshes"]
assert validation["fbx_bytes"] > 10000
print("TURRET_PBR_VALIDATION " + json.dumps(validation), flush=True)
print("TURRET_PBR_COMPLETE", flush=True)
