"""Blender background export of static ASSET_<id> collections in metre scenes."""
import bpy, json, re, sys, math
from pathlib import Path
from mathutils import Matrix

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
check(not out.is_relative_to(Path(__file__).resolve().parents[1]),'export outside Skill')
out.mkdir(parents=True,exist_ok=False)
scene=bpy.context.scene
check(abs(scene.unit_settings.scale_length-1)<1e-6,'use one Blender unit per metre')
assets=[]
for col in sorted(bpy.data.collections,key=lambda x:x.name):
    if not col.name.startswith('ASSET_'):continue
    key=col.name[6:]
    check(re.fullmatch('[a-z][a-z0-9_]{0,62}',key),col.name)
    objects=list(col.all_objects)
    roots=[o for o in objects if o.parent is None]
    check(len(roots)==1 and roots[0].type=='EMPTY' and roots[0].name=='pivot_'+key, 'single pivot_'+key+' required')
    pivot=roots[0]
    check(pivot.get('credit','').strip() and pivot.get('status') in ('estimated','verified'),'set pivot credit/status')
    pos=pivot.matrix_world.translation.copy()
    check(pivot.matrix_world==Matrix.Translation(pos),'only translate pivot')
    check(any(o.type=='MESH' for o in objects),'empty asset')
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        check(o.type in ('MESH','EMPTY') and not o.animation_data and not o.constraints and not o.instance_collection and
              (o==pivot or o.parent in objects) and o.visible_get() and not o.hide_render and not o.hide_select and
              (o.type!='MESH' or (not o.data.shape_keys and not o.data.animation_data and not o.modifiers)), 'bake static geometry and check visibility: '+o.name)
        o.select_set(True)
    check(set(bpy.context.selected_objects)==set(objects),'incorrect selection')
    bpy.context.view_layer.objects.active=pivot
    dst=out/(key+'.glb')
    try:
        pivot.matrix_world=Matrix.Identity(4)
        bpy.context.view_layer.update()
        result=bpy.ops.export_scene.gltf(filepath=str(dst),export_format='GLB',use_selection=True,
            export_animations=False,export_cameras=False,export_lights=False,export_yup=True)
        check('FINISHED' in result and dst.is_file(),'export failed '+key)
    finally:
        pivot.matrix_world=Matrix.Translation(pos)
        bpy.context.view_layer.update()
    assets.append(dict(id=key,source=dst.name,at=list(pos),credit=pivot['credit'],status=pivot['status']))
check(assets,'no ASSET_ collections in scene')
(out/'batch.json').write_text(json.dumps(dict(version=1,assets=assets,limits={}),indent=2,ensure_ascii=False),encoding='utf-8')
print('Exported',len(assets),'static models. Set measured limits in batch.json before building.')
