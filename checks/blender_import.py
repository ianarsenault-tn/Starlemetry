"""Run with a fresh Blender --background --factory-startup --python-exit-code 1.
Import each destination GLB in a fresh scene, then discard that temporary scene.
Fleet holograms are glTF POINTS, validated and rendered in ship_models.py.
"""
from pathlib import Path
import bpy,sys
assert bpy.app.background and not bpy.data.filepath and '--factory-startup' in sys.argv
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'studio'))
from atmospheres import has_clouds
paths=sorted(p for p in (root/'Models').rglob('*.glb') if p.parent.name!='Fleet')
assert len(paths)==237
base=bpy.context.scene
faces=0
for i,path in enumerate(paths,1):
    temporary=bpy.data.scenes.new('Starlemetry import validation')
    bpy.context.window.scene=temporary
    assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(path))
    meshes=[o for o in temporary.objects if o.type=='MESH']
    world=path.parent.name=='Models'
    assert len(meshes)==1+int(world and has_clouds(path.stem.replace('-', ' '))),path
    if not world:
        assert meshes[0].data.attributes.get('_LIGHT') is not None,path
        assert len(meshes[0].data.color_attributes),path
    for ob in meshes:
        assert ob.data.polygons and ob.data.materials and min(ob.dimensions)>.1,path
        faces+=len(ob.data.polygons)
    bpy.context.window.scene=base
    bpy.data.scenes.remove(temporary)
    bpy.data.orphans_purge(do_recursive=True)
print('PASS',len(paths),'glTF imports,',faces,'polygons in Blender',bpy.app.version_string,flush=True)
