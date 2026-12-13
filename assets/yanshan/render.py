"""Blender 5.3 script. Render a verified image sequence, resuming after interruptions.

blender -b 雁山飞行·霞光_可编辑.blend --python-exit-code 1 -P render.py -- full 1-600
"""
from pathlib import Path
import bpy as b
import sys, time, os, struct, json

base=Path(__file__).resolve().parent
s=b.context.scene
args=sys.argv[sys.argv.index('--')+1:]
mode=args[0]
width,height,samples,ext={'ultra':(3840,2160,32,'png'),'full':(1920,1080,10,'png'),'cloud':(1920,1080,10,'png'),'pilot':(960,540,4,'jpg')}[mode]
output=base/'work'/mode
output.mkdir(exist_ok=True,parents=True)
frames=[]
for segment in args[1:]:
    if '-' in segment:
        start,stop=map(int,segment.split('-'))
        frames.extend(range(start,stop+1))
    else:frames.append(int(segment))
if not frames:frames=list(range(s.frame_start,s.frame_end+1))
def intact(p):
    if not p.exists() or p.stat().st_size<2048:return False
    if ext=='jpg':
        with p.open('rb') as f:
            f.seek(-2,2)
            return f.read(2)==b'\xff\xd9'
    with p.open('rb') as f:
        header=f.read(24)
        if header[:8]!=b'\x89PNG\r\n\x1a\n':return False
        if struct.unpack('>II',header[16:24])!=(width,height):return False
        f.seek(-8,2)
        return f.read(4)==b'IEND'

s.render.resolution_percentage=100
s.render.resolution_x=width
s.render.resolution_y=height
s.render.image_settings.file_format='JPEG' if ext=='jpg' else 'PNG'
s.render.image_settings.quality=93
s.render.image_settings.compression=11
s.render.use_sequencer=False
s.eevee.taa_render_samples=samples
s.render.image_settings.color_mode='RGB'
log=output/'camera.jsonl'
assert len(s.timeline_markers)==14
assert all(v.packed_file for v in b.data.fonts if v.name!='Bfont' and v.filepath and v.filepath!='<builtin>'),[v.name for v in b.data.fonts if not v.packed_file]
assert all(i.packed_file for i in b.data.images if i.name.startswith(('校内照明','校外水系')))
print('Rendering',width,'x',height,samples,'samples',len(frames),'frames',flush=True)
origin=time.monotonic()
count=0
for f in frames:
    assert s.frame_start<=f<=s.frame_end
    dest=output/f'{f:04}.{ext}'
    if intact(dest):continue
    tmp=output/('tmp_'+dest.name)
    s.frame_set(f)
    cam=s.camera
    assert cam==max((m for m in s.timeline_markers if m.frame<=f),key=lambda m:m.frame).camera
    s.render.filepath=str(tmp)
    b.ops.render.render(write_still=True)
    assert intact(tmp),f
    os.replace(tmp,dest)
    count+=1
    elapsed=time.monotonic()-origin
    with log.open('a') as h:
        h.write(json.dumps({'frame':f,'shot':cam.name,'x':cam.location.x,'y':cam.location.y,'z':cam.location.z,'lens':cam.data.lens,'exposure':s.view_settings.exposure,'elapsed':elapsed},ensure_ascii=False)+'\n')
    print(f'{f:04} | {cam.name} | {elapsed/count:.2f} s/frame | {dest.stat().st_size}',flush=True)
print('COMPLETE',count,round(time.monotonic()-origin,2),flush=True)
