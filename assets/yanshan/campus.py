"""Rebuild the editable Yanshan film in Blender 5.3 using the local project assets."""
from pathlib import Path
import math,sys,os,json,random
from math import sin,cos,pi,radians
import bpy as b
from mathutils import Vector, Euler
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder))
import landmarks_core as core
import landmarks_sports as sports
import light

b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.name='桂林理工大学 · 雁山'
s.render.engine='BLENDER_EEVEE'
s.frame_start=1
s.render.fps=24
s.frame_end=600
s.render.resolution_x=1920
s.render.resolution_y=1080
s.render.resolution_percentage=100
s.render.film_transparent=False
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=11
s.render.filepath='//frames/ys_'
s.render.use_motion_blur=True
s.render.motion_blur_shutter=.255
s.eevee.taa_render_samples=32
s.eevee.taa_samples=8
s.eevee.shadow_ray_count=2
s.eevee.shadow_step_count=8
s.eevee.use_fast_gi=True
s.eevee.fast_gi_method='AMBIENT_OCCLUSION_ONLY'
s.eevee.fast_gi_distance=4.2
s.eevee.fast_gi_quality=.37
s.eevee.fast_gi_ray_count=2
s.eevee.fast_gi_step_count=6
s.eevee.shadow_pool_size='1536'
s.eevee.motion_blur_steps=1
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
light.anim(s.view_settings,'exposure',[(1,-.12),(120,-.12),(121,.042),(160,-.055),(161,.13),(260,.11),(301,.0),(341,.05),(380,.035),(381,-.305),(440,-.13),(441,.47),(500,.49),(501,.085),(600,.04)])
def collection(name):
    c=b.data.collections.new(name)
    s.collection.children.link(c)
    return c

project=json.loads((folder/'geography.json').read_text())
sites=project['sites']
azimuth={k:v['model_rotation'] for k,v in sites.items()}
def position(key,p):
    site=sites[key]
    a=radians(azimuth[key])
    u,v,z=p
    return (site['x']+cos(a)*u-sin(a)*v,site['y']+sin(a)*u+cos(a)*v,z)
def hero():
    result={}
    for site in project['site_order']:
        key={'south_gate':'south','east_gate':'east'}.get(site,site)
        creator=core if key in ['south','east','library','museum'] else sports
        result[site]=creator.build_landmark(key,position(site,(0,0,.065)),radians(azimuth[site]),mats)
    return result

ctrl,common=light.setup()
mats=light.materials(ctrl,common)
light.atmosphere(s,ctrl)
light.finish(s)
equipment=collection('00 摄影与灯光')
point=light.lighting(s,equipment)
heroes=hero()
amber=(1,.376,.098)
ice=(.247,.622,1)
for key,x,y,z,power,color in [
        ('south_gate',13,-13,6,830,amber),('library',18,-42,8,1980,amber),
        ('museum',9,-29,5,770,ice),('alumni',7,-11,3.8,275,amber),
        ('gym',21,-68,12,4350,amber),('gym',32,-55,19,2670,ice),
        ('track',39,-49,21,27000,(.76,.858,1)),('track',38,51,21,27000,(.75,.83,1)),
        ('east_gate',9,-7,4.35,521,amber)]:
    for side in (-1,1):
        point(sites[key]['name']+' · 照明',position(key,(side*x-(17.95 if key=='museum' else 0.),y,z)),color,power,2.24)
point('题名石',position('east_gate',(-2.51,-4.95,2.78)),amber,687,1.31)
for i in range(6):
    point("西看台灯光",position('track',(-51.8,-41+i*17.24,12.41)),(1,.551,.212),2925,3.54)
for x in [-31,31]:
    point("场地灯光",position('track',(x,1,26)),(.75,.885,1),21400,7.0)
for i in range(7):
    point("挑檐灯光",position('gym',(-32.8+i*10.8,-64.7,20.72)),(1,.534,.211),905,2.31)
for d in (-1,1):
    for i in range(5):
        point("东路灯光",position('east_gate',(d*10.39,11.31+i*25.8,5.47)),(1,.416,.128),1197,2.14)
    point("校友之家",position('alumni',(d*9,-11.7,3.94)),(1,.496,.188),336,1.32)
    point("门厅灯光",position('library',(d*7,-34.24,21.56)),(1,.545,.251),1977,2.96)
    point("东门",position('east_gate',(11.13,d*5.7,7.694)),(1,.632,.325),1211,2.44)
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
brief='quick' in args
if not brief:
    import landscape
    landscape.build(project,collection,mats,point)
    import annex
    annex.build(collection('15 南门西侧院楼与连廊'),mats)
    import courtyard
    courtyard.plazas(project,collection('12 广场与景观照明'),mats,point,position,azimuth)
    courtyard.light_field(project,mats,ctrl)
    courtyard.drafting(collection('13 制图线稿'),mats,position,project)
    import district
    district.build(project,collection('14 雁山街区'),mats,ctrl)
if brief:
    base=core.LandmarkMesh()
    base.box(0,0,-1,9000,9000,1,'ground')
    base.add('地坪',(0,0,0),0,mats,equipment)
if brief or 'survey' in args:
    camdata=b.data.cameras.new('拍摄')
    cam=b.data.objects.new('拍摄',camdata)
    equipment.objects.link(cam)
    camdata.clip_end=16000
    s.camera=cam
    s.render.use_motion_blur=False
    s.render.resolution_percentage=50
    s.eevee.taa_render_samples=5
    for key,f,p,target,lens in [
        ('alumni',479,(18,-48,13),(0,-2,4),38),
        ('gym',588,(60,-134,34),(0,-39,12),38),
        ('track',689,(81,-56,46),(-32,0,6),35),
        ('south_gate',166,(-24,-62,9),(0,0,6),30),
        ('library',300,(47,-132,34),(0,-16,16),34),
        ('museum',378,(-16,-83,18),(-10,-21,12),35),
        ('east_gate',978,(-18,-45,10),(0,0,5),33)]:
        s.frame_set(f)
        cam.location=position(key,p)
        cam.rotation_euler=(Vector(position(key,target))-cam.location).to_track_quat('-Z','Y').to_euler()
        camdata.lens=lens
        s.render.filepath=str(folder/(('work/quick_' if brief else 'work/test_')+key+'.jpg'))
        s.render.image_settings.file_format='JPEG'
        s.render.image_settings.quality=93
        b.ops.render.render(write_still=True)


if not brief and 'survey' not in args:
    import director
    director.assemble(heroes)
    import life
    life.build(collection('16 校园 · 步行、跑步、车流'),mats,position,azimuth)
    cameras=director.camera_rig(s,equipment,position)
    s['出处']='© OpenStreetMap contributors · https://www.openstreetmap.org/copyright   |   Terrain Tiles · https://registry.opendata.aws/terrain-tiles/'
    s['镜头']='南门入 → 图书馆 → 地质博物馆 → 校友之家 → 新体育馆 → 田径场 → 东门出'
    s['定位']='雁山校区 · 实拍与校园地图辅助建模。出入口和校友之家为估放。'
    s['快速定位']='第 120 帧为白模，第 121 帧为相同构图的落日全彩。第 470 帧为校园夜景。'
    s.frame_set(1)
    if 'save' in args:
        director.pin_positions(s,sites,position,folder/'screen.json')
        wav=folder/'追风.wav'
        if wav.exists():
            editor=s.sequence_editor_create()
            strip=editor.strips.new_sound('追风 · 原创配乐',str(wav),channel=1,frame_start=1)
            if not strip.sound.packed_file:strip.sound.pack()
            s.render.use_sequencer=False
            s.sync_mode='AUDIO_SYNC'
        b.context.preferences.filepaths.save_version=0
        s.frame_set(1)
        for screen in b.data.screens:
            for area in screen.areas:
                if area.type=='VIEW_3D':
                    v=area.spaces.active
                    v.clip_end=16000
                    v.clip_start=.35
                    v.region_3d.view_perspective='CAMERA'
                    v.region_3d.view_camera_zoom=7
                    v.overlay.show_overlays=False
                    v.shading.color_type='MATERIAL'
        b.ops.wm.save_as_mainfile(filepath=str(folder/'霞光.blend'),compress=True)
    if 'check' in args or 'detail' in args:
        check='check' in args
        if check:
            s.render.resolution_percentage=42
            s.eevee.taa_render_samples=4
            s.render.use_motion_blur=False
        s.render.image_settings.file_format='JPEG'
        s.render.image_settings.quality=96
        for f in [int(v) for v in args if v.isdigit()]:
            s.frame_set(f)
            print("FRAME",f,s.camera.name,flush=True)
            s.render.filepath=str(folder/('work/'+('t' if check else 'd')+str(f)+'.jpg'))
            b.ops.render.render(write_still=True)
