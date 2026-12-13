import bpy as b, json, os
from pathlib import Path
from mathutils import Vector
s=b.context.scene
c=b.data.collections
movers=c['16 校园 · 步行、跑步、车流'].objects
buildings=c['10 校内楼群'].objects
counts={k:sum(o.name.startswith(k) for o in movers) for k in ('步行','慢跑','路上')}
print(counts, len(buildings),len(set(o['底图'] for o in buildings)))
for item in b.data.images:
    if item.source in ('FILE','GENERATED') and item.size[0]>0:print(item.name,item.size[:],bool(item.packed_file))
for item in b.data.fonts:
    if item.filepath and item.filepath!='<builtin>':assert item.packed_file
assert len([i for i in b.data.images if i.packed_file])>=3
assert s.frame_end==600 and s.render.fps==24 and len(s.timeline_markers)==14
assert list(s.sequence_editor.strips)[0].sound.packed_file
data={}
for f in (12,30,50,78,105,120,121,170,175,381,382,390,391,415,580):
    s.frame_set(f)
    b.context.view_layer.update()
    o=next(x for x in movers if x.name.startswith('慢跑'))
    data[f]={'floors':sum(x.scale.z>.95 for x in buildings),'pedestrians':sum(x.scale.z>.85 for x in movers if not x.name.startswith('路上')),'vehicles':sum(x.scale.z>.85 for x in movers if x.name.startswith('路上')),'gait':o.data.shape_keys.eval_time,'pos':tuple(o.location),'camera':list(s.camera.location)+list(s.camera.rotation_quaternion)+[s.camera.data.lens]}
print('stages',[(f,d['floors']) for f,d in data.items() if f<122])
print('motion',[(f,d['gait'],d['pos']) for f,d in data.items() if 380<f<=391])
assert data[120]['camera']==data[121]['camera']
assert data[30]['floors']<data[50]['floors']<data[78]['floors']<data[120]['floors']==len(buildings)
assert data[390]['gait']!=data[391]['gait'] and data[390]['pos']!=data[391]['pos']
assert data[12]['pedestrians'] and data[12]['vehicles'] and data[175]['vehicles']
print('PASSED')
