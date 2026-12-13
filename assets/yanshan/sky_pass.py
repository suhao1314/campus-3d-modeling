"""Blender overlay pass for the original panorama cut."""
import bpy as b, os, sys, json, time, struct
from pathlib import Path
from mathutils import Vector
from math import degrees, atan2, asin
s=b.context.scene
base=Path(__file__).resolve().parent
args=sys.argv[sys.argv.index('--')+1:]
out=base/'work'/args[0]
out.mkdir(parents=True,exist_ok=True)
hero=[m.camera for m in s.timeline_markers if m.frame==91][0]
for frame,shift in [(104,0.),(120,.152),(124,.152),(140,.102),(160,.0)]:
    hero.data.shift_y=shift
    hero.data.keyframe_insert(data_path="shift_y",frame=frame)
def orient(frame):
    s.frame_set(frame)
    cam=s.camera
    q=cam.matrix_world.to_quaternion()
    d=q @ Vector((0,0,-1))
    right=q @ Vector((1,0,0))
    return [frame,cam.data.lens,cam.data.shift_y,atan2(d.x,d.y),asin(d.z),asin(right.z)]
views=[orient(k) for k in range(1,601)]
assert views[119][1:]==views[120][1:], 'Lens, shift or rotation mismatch'
(out/'angles.json').write_text(json.dumps(views))
s.render.resolution_percentage=100
s.render.resolution_x=1920
s.render.resolution_y=1080
s.render.image_settings.file_format='PNG'
s.render.image_settings.compression=11
s.render.image_settings.color_mode='RGBA'
s.render.use_sequencer=False
s.eevee.taa_render_samples=10
sequence=[]
for part in args[1:]:
    a,*last=map(int,part.split('-'))
    sequence.extend(range(a,(last or [a])[0]+1))
start=time.monotonic()
for k in sequence:
    dest=out/f'{k:04d}.png'
    if dest.exists():
        with dest.open('rb') as check:
            h=check.read(24)
            if len(h)==24 and h[:8]==bytes.fromhex('89504e470d0a1a0a') and struct.unpack('>II',h[16:])==(1920,1080):
                check.seek(-8,2)
                if check.read(4)==b'IEND':continue
    s.frame_set(k)
    s.render.film_transparent=k>=121
    temp=out/('inprogress'+dest.name)
    s.render.filepath=str(temp)
    b.ops.render.render(write_still=True)
    assert temp.stat().st_size>10000
    os.replace(temp,dest)
    print(k,'rendered',round(time.monotonic()-start,1),flush=True)
