"""Blender background script. Build an independent, editable metric massing test."""
import bpy as b, sys, json, math
from mathutils import Vector
from pathlib import Path
src,dst=map(lambda x:Path(x).resolve(),sys.argv[sys.argv.index('--')+1:])
if dst.exists() or dst.suffix!='.blend':raise ValueError('Choose a new .blend output')
data=json.loads(src.read_text(encoding="utf-8"))
lon0,lat0=data['origin']
def xy(site):
    if 'xy' in site:return site['xy']
    lon,lat=site['lonlat']
    return (math.radians(lon-lon0)*6378137*math.cos(math.radians(lat0)),math.radians(lat-lat0)*6378137)
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.name=data['name']
s.render.fps=data.get('fps',24)
s.unit_settings.system='METRIC'
s.render.resolution_x,s.render.resolution_y=1920,1080
s.render.resolution_percentage=100
s.render.engine='BLENDER_EEVEE'
s.view_settings.view_transform='AgX'
cut=data['reveal']
rows=data['camera']
times=[a[0] for a in rows]
assert times==sorted(set(times)) and times[0]==1
assert rows[times.index(cut-1)][1:]==rows[times.index(cut)][1:]
s.frame_end=times[-1]
s.timeline_markers.new('白模',frame=cut-1)
s.timeline_markers.new('材质',frame=cut)
ids=set()
walls=[]
for site in data['sites']:
    key=site['id']
    assert key and key not in ids and site['source'].strip() and site['status'] in {'estimated','verified'}
    ids.add(key)
    root=b.data.objects.new(key+' '+site['label'],None)
    root.location=(*xy(site),site.get('base',0))
    root.rotation_euler.z=math.radians(site['rotation'])
    root['evidence']=site['source']
    root['status']=site['status']
    s.collection.objects.link(root)
    mat=b.data.materials.new(key)
    mat.use_nodes=True
    color=mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color']
    for f,rgb in [(cut-1,[.78]*3),(cut,site.get('color',[.48,.29,.14]))]:
        color.default_value=(*rgb,1)
        color.keyframe_insert(data_path='default_value',frame=f)
    for name,x,y,z,w,d,h in site['parts']:
        assert min(w,d,h)>0
        b.ops.mesh.primitive_cube_add(size=1)
        o=b.context.object
        o.name=key+' '+name
        o.parent=root
        o.scale=(w,d,h)
        o.location=(x,y,z+h/2)
        o.data.materials.append(mat)
        walls.append(o)
b.ops.object.light_add(type='SUN',rotation=(.45,-.75,-.3))
b.context.object.data.energy=3
b.ops.object.camera_add()
cam=s.camera=b.context.object
cam.data.clip_end=5000
cam.rotation_mode='QUATERNION'
prev=None
for a,z in zip(rows,rows[1:]):
    for f in range(a[0],z[0]+1):
        u=(f-a[0])/(z[0]-a[0])
        v=[x+u*(y-x) for x,y in zip(a[1:],z[1:])]
        cam.location=v[:3]
        delta=Vector(v[3:6])-cam.location
        assert delta.length>0 and v[6]>0
        q=delta.to_track_quat('-Z','Y')
        if prev and prev.dot(q)<0:q.negate()
        prev=q.copy()
        cam.rotation_quaternion=q
        cam.data.lens=v[6]
        for prop in ['location','rotation_quaternion']:cam.keyframe_insert(data_path=prop,frame=f)
        cam.data.keyframe_insert(data_path='lens',frame=f)
b.context.view_layer.update()
for f in range(1,s.frame_end+1):
    s.frame_set(f)
    for o in walls:
        p=o.matrix_world.inverted() @ cam.matrix_world.translation
        if all(abs(a)<.5+.25/abs(k) for a,k in zip(p,o.scale)):
            raise ValueError(f'camera clearance < 0.25 m at {f}: {o.name}')
s.frame_set(cut)
b.ops.wm.save_as_mainfile(filepath=str(dst))
print('PASS',len(ids),'sites',len(walls),'boxes',s.frame_end,'frames')
