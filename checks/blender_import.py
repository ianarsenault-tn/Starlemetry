"""Run with a fresh Blender --background --factory-startup --python-exit-code 1.
Import each GLB in a fresh scene, check geometry, then discard that temporary scene.
"""
from pathlib import Path
import bpy,sys
assert bpy.app.background and not bpy.data.filepath and '--factory-startup' in sys.argv
root=Path(__file__).resolve().parents[1]
paths=sorted((root/'Models').rglob('*.glb'))
assert len(paths)==237
base=bpy.context.scene
faces=0
for i,path in enumerate(paths,1):
    temporary=bpy.data.scenes.new('Starlemetry import validation')
    bpy.context.window.scene=temporary
    assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(path))
    meshes=[o for o in temporary.objects if o.type=='MESH']
    assert len(meshes)==(1 if path.parent.name!='Models' else 2),path
    if len(meshes)==1:
        assert meshes[0].data.attributes.get('_LIGHT') is not None,path
        assert len(meshes[0].data.color_attributes),path
    for ob in meshes:
        assert ob.data.polygons and ob.data.materials and min(ob.dimensions)>.1,path
        faces+=len(ob.data.polygons)
    bpy.context.window.scene=base
    bpy.data.scenes.remove(temporary)
    bpy.data.orphans_purge(do_recursive=True)
print('PASS',len(paths),'glTF imports,',faces,'polygons in Blender',bpy.app.version_string,flush=True)
