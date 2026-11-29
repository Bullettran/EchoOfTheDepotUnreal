import unreal
import os

OUTPUT = r"E:\projects\EchoOfTheDepot\ArtSource\Blender\Textures"
os.makedirs(OUTPUT, exist_ok=True)

ASSETS = [
    "/Game/UndergroundTunnel/Textures/Props/Railing/T_Railing01a_normal",
    "/Game/UndergroundTunnel/Textures/Props/Railing/T_Railing01a_ORM",
    "/Game/UndergroundTunnel/Textures/Props/Pipe/T_PipeSet01b_normal",
    "/Game/UndergroundTunnel/Textures/Props/Pipe/T_PipeSet01b_ORM",
]

exported = []
failed = []
for path in ASSETS:
    name = path.rsplit("/", 1)[-1]
    destination = os.path.join(OUTPUT, name + ".png")
    try:
        asset = unreal.EditorAssetLibrary.load_asset(path)
        if not asset:
            raise RuntimeError("Asset not found: " + path)
        task = unreal.AssetExportTask()
        task.object = asset
        task.exporter = unreal.TextureExporterPNG()
        task.filename = destination
        task.automated = True
        task.replace_identical = True
        result = unreal.Exporter.run_asset_export_task(task)
        if not result or not os.path.exists(destination):
            raise RuntimeError("Export returned false: " + path)
        exported.append(destination)
        print("EXPORTED " + destination)
    except Exception as exc:
        failed.append({"asset": path, "error": str(exc)})
        print("EXPORT_FAILED " + path + " :: " + str(exc))

print("TEXTURE_EXPORT_SUMMARY exported=%d failed=%d" % (len(exported), len(failed)))
if failed:
    raise RuntimeError("Some textures failed to export: " + str(failed))
