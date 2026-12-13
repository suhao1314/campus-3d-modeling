"""Camera blocking, assembly cues and screen positions for the end map."""
from pathlib import Path
import math, json, bisect
import bpy as b
from mathutils import Vector, Quaternion
from bpy_extras.object_utils import world_to_camera_view
from landscape import lift
from light import anim

# (frame, local eye in metres, local aim, full-frame lens in mm, clockwise bank)
# World axes are true east (X) and north (Y). Buildings face their local -Y direction.
shots=[
('01  构筑 · 南门',None,[
(1,(-56,-462,13),(-13,-395,7),34,-3),
(19,(-26,-469,11),(-13,-395,9),32,-1),
(37,(3,-475,12),(-13,-395,7),34,1),
(50,(26,-494,31),(-12,-385,6),34,2.4),
(66,(81,-616,137),(-14,-266,2),33,3.8),
(89,(303,-856,443),(-54,-40,10),29.74,1.4),
(120,(143,-1241,804),(77,-37,10),26.48,.19),
(121,(143,-1241,804),(77,-37,10),26.48,.19),
(142,(96,-1081,645),(23,-58,7),28.7,-1.3),
(156,(14,-807,374),(-30,-214,0),30,-3.6)]),
('02  穿过南门','south_gate',[
(157,(1.8,-114,21),(0,0,6.6),35,1.3),
(173,(-2,-78,9.3),(0,0,7.8),32,.2),
(186,(-2,-45,6.5),(0,9,7.7),25,-1.6),
(197,(-.87,-18,5.2),(0,44,6.2),23,-1.1),
(208,(.8,27,5.1),(1,130,6.1),24,.6),
(220,(1.1,129,7.1),(2,306,11),28,1.3),
(232,(2.3,273,10.6),(2.6,467,16),34,.5),
(246,(2.3,359,13.3),(2.7,461,15),38,0),
(258,(2.6,383,13.5),(2.4,453,14.4),35,-.3)]),
('03  双天井 · 图书馆','library',[
(259,(60,-108,59),(0,-5,16),34,2.5),
(277,(36,-105,49),(0,-8,15.8),32,1.7),
(302,(0,-103,27.8),(0,-20,14),32,0),
(322,(-24,-92,17),(.5,-27,13.7),30,-1.6),
(336,(-34,-80,10),(0,-31,13),29,-2.8)]),
('04  逸夫楼 · 地质博物馆','museum',[
(337,(23,-94,44),(-8,-9,11.3),35,-3),
(355,(8,-89,35),(-12,-14,11.6),37,-2),
(379,(-14,-81,19.5),(-15.65,-19,12.4),36,-.4),
(402,(-24,-68,11.6),(-17.88,-22,10.49),38,1.4),
(421,(-28,-57,7.15),(-17.94,-21.6,9.20),38,2.6),
(432,(-29.5,-49,5.3),(-17.94,-20.4,9.44),37,2.9)]),
('05  地形纹 · 校友之家','alumni',[
(433,(-27.6,-40,5.7),(-1.16,-4,4.71),36,1.5),
(453,(-18.3,-45,7.35),(-.7,-4,4.61),37,.8),
(479,(2,-50,10.67),(.3,-4,4.3),38,0),
(500,(22,-44,14.4),(.77,-3,4.65),38,-1.2),
(517,(35,-34,19.1),(1,-2.6,4.47),39,-1.8),
(528,(42.2,-26,24),(.2,-1.86,3.71),38,-2.7)]),
('06  悬挑屋盖 · 新体育馆','gym',[
(529,(101,-103,82),(5,-4,12),26,-2.4),
(554,(75,-117,54),(3,-22,12.6),29,-1.1),
(577,(40,-127,40),(1,-41,11.8),30,.6),
(598,(12,-113,23),(0,-56,12.6),26,1),
(613,(-8,-109,14),(0,-60,12.75),25,1.6),
(624,(-29,-107,10),(-1,-60,13),25,3.8)]),
('07  灯亮 · 田径场','track',[
(625,(6,-58,5),(-28,-8,7.2),28,-3.2),
(644,(14,-36,7),(-39,1,7.4),28,-1.4),
(666,(35,-20,14),(-41,4,7.3),30,0),
(689,(75,-20,39),(-22,3,5.2),29,2.2),
(713,(128,-42,84),(-11,1,3.1),27,2),
(731,(158,-79,122),(-14,4,3.8),29,.6),
(744,(224,-133,209),(-12,10,5),30,0)]),
('08  夜航 · 雁山全景',None,[
(745,(452,-720,696),(-46,35,8),24.7,1.25),
(761,(362,-855,788),(-42,52,9),25.5,.69),
(785,(232,-978,884),(-46,61,10),27.2,0),
(831,(41,-1022,920),(-45,64,11),27.7,-.24),
(864,(-107,-1027,899),(-33,65,12),28.05,-.56)]),
('09  尚学路 · 向外穿过东门','east_gate',[
(865,(-4.3,180,18.3),(-3.2,5,4.5),41,-2.4),
(880,(-5.3,110,9.3),(-3,6,5.25),36,-.9),
(897,(-5.96,56,6.84),(-3.561,-1,4.954),32,.25),
(912,(-6.42,21,4.25),(-4.34,-10,4.398),26,1.1),
(929,(-6.06,-11,4.65),(-5.382,-69,5),24,1.9)]),
('10  回望 · 东门','east_gate',[
(930,(-2.37,-12.1,2.666),(.49,.12,1.97),44,-.75),
(946,(-4.69,-23.41,4.781),(1.54,.53,3.23),34,-1.3),
(966,(-4.49,-39.519,7.166),(1.03,1.18,4.39),37,-.71),
(986,(2.84,-62.2,13.07),(-.51,8.52,5.69),39,.02),
(1008,(14.55,-98,31.25),(0,36,7.37),40,1.2)])]

source=shots
def recut(idx,start,end,roll=1.0):
    title,key,path=source[idx]
    return (title,key,[(round(start+(end-start)*(f-path[0][0])/(path[-1][0]-path[0][0])),eye,aim,lens,bank*roll) for f,eye,aim,lens,bank in path])
shots=[
('01  落柱 · 南门',None,[(1,(-54,-433,8),(-13,-395,7),26,-9),(13,(-21,-457,8),(-12,-395,8),30,-.8),(24,(20,-466,20),(-11,-390,6),30,5)]),
('02  铺开 · 校舍群',None,[(25,(265,-478,193),(23,-212,11),30,9),(43,(115,-473,221),(-3,-137,14),28,2),(60,(-183,-432,267),(7,22,4),24,-7)]),
('03  合拢 · 天井','library',[(61,(-115,-82,65),(0,0,19),28,-6),(76,(-43,-115,47),(0,-11,23),28,1),(90,(42,-133,41),(0,-7,14),30,6)]),
('04  振翅 · 峰林之上',None,[(91,(432,-640,631),(19,31,9),27,7),(103,(286,-712,462),(10,22,18),25,4),(115,(90,-732,232),(28,34,81),24,1),(120,(43,-707,186),(24,49,82),24,0),(121,(43,-707,186),(24,49,82),24,0),(135,(-34,-633,142),(5,47,63),26,-1),(149,(-92,-580,103),(-19,22,53),29,-4),(160,(-110,-504,58),(-17,-177,27),25,-8)]),
recut(1,161,220,3.8),recut(2,221,260,2.7),recut(3,261,300,2.27),recut(4,301,340,2.96),recut(5,341,380,2.5),
('10  同行 · 直道','track',[(381,(-32,-26,1.02),(-39,-6,2.3),33,-3),(391,(-33,-13,1.86),(-41,1,2.54),29,0),(400,(-30,4,4.6),(-45,10,4.52),25,5)]),
recut(6,401,440,2.5),recut(7,441,500),recut(8,501,540,2.6),recut(9,541,600,1.89)]


def curve(rows,frame):
    # Shape-preserving Hermite interpolation: no overshoot on tight fly-throughs.
    times=[r[0] for r in rows]
    if frame<=times[0]:return rows[0][1:]
    if frame>=times[-1]:return rows[-1][1:]
    j=bisect.bisect_right(times,frame)-1
    delta=times[j+1]-times[j]
    t=(frame-times[j])/delta
    def sample(k):
        def slope(j):
            return (rows[j+1][k]-rows[j][k])/(times[j+1]-times[j])
        def tangent(j):
            if j==0:return slope(0)
            if j==len(rows)-1:return slope(j-1)
            lo,hi=slope(j-1),slope(j)
            if lo*hi<=0:return 0
            return 2*lo*hi/(lo+hi)
        return (1-t)**2*((1+2*t)*rows[j][k]+t*delta*tangent(j))+t*t*((3-2*t)*rows[j+1][k]+(t-1)*delta*tangent(j+1))
    return [sample(k) for k in range(1,len(rows[0]))]

def camera_rig(scene,collection,position):
    cameras=[]
    for name,key,points in shots:
        data=b.data.cameras.new(name)
        camera=b.data.objects.new(name,data)
        collection.objects.link(camera)
        camera.rotation_mode='QUATERNION'
        data.clip_start=.35
        data.clip_end=16000
        data.display_size=4
        data.passepartout_alpha=1
        data.show_passepartout=True
        data.sensor_width=36
        data.dof.use_dof=key is not None
        data.dof.aperture_fstop=1.9 if key in ['alumni','museum','library','east_gate'] else 2.8
        data.dof.aperture_blades=9
        start=points[0][0]
        end=points[-1][0]
        camera['镜头范围']="%d – %d"%(start,end)
        scene.timeline_markers.new(name,frame=start).camera=camera
        cameras.append(camera)
        rows=[(f,*eye,*target,lens,roll) for f,eye,target,lens,roll in points]
        prev=None
        frames=sorted(set(list(range(start,end+1,3))+[p[0] for p in points]))
        for f in frames:
            c=curve(rows,f)
            eye=c[:3];target=c[3:6]
            if key:
                eye=position(key,eye)
                target=position(key,target)
            direction=Vector(target)-Vector(eye)
            q=direction.to_track_quat('-Z','Y') @ Quaternion((0,0,1),math.radians(c[-1]))
            if prev is not None and prev.dot(q)<0:q.negate()
            prev=q.copy()
            camera.location=eye
            camera.rotation_quaternion=q
            camera.keyframe_insert(data_path='location',frame=f)
            camera.keyframe_insert(data_path='rotation_quaternion',frame=f)
            data.lens=c[6]
            data.keyframe_insert(data_path="lens",frame=f)
            data.dof.focus_distance=direction.length
            data.dof.keyframe_insert(data_path='focus_distance',frame=f)
    scene.camera=cameras[0]
    scene.frame_set(1)
    return cameras

def assemble(heroes):
    # Floors, piers, the two overhanging roofs, then the title on the lintel.
    # The piers arrive from the centre out, each staying on its construction line.
    dates=[(1,9,0)]+[(1+i*.7,6+i*.8,37+1.7*i) for i in range(8)]
    dates+=[(4,13,0),(6,15,32),(8,17,37),(10,19,44),(14,21,0),(8,17,37)]
    assert len(dates)==len(heroes['south_gate'])==15
    for o,(start,end,d) in zip(heroes['south_gate'],dates):
        lift(o,start,end,d,'rise' if d==0 else 'drop')
    for key,date,delay in [('library',56,3.7),('museum',47,4),('alumni',51,6),('gym',68,5),('track',75,4),('east_gate',77,4)]:
        for i,o in enumerate(heroes[key]):
            if o.type=='FONT':
                loc=o.location.copy()
                last=date+(sum(x.type=='MESH' for x in heroes[key])-1)*delay+15
                anim(o,'location',[(1,(loc.x,loc.y,-3.5)),(last-8,(loc.x,loc.y,-3.5)),(last,(loc.x,loc.y,loc.z))])
            else:
                start=date+delay*i
                if (key=='library' and i>=3) or ('屋' in o.name or '顶' in o.name or '棚' in o.name):
                    lift(o,start,start+13,9+1.6*i)
                    anim(o,'scale',[(1,(0,0,0)),(start,(0,0,0)),(start+5,tuple(o.scale))])
                else:lift(o,start,start+13,0,'rise')

def pin_positions(scene,sites,position,path):
    screen={}
    for f in range(441,501):
        scene.frame_set(f)
        points={}
        for key,d in sites.items():
            off={'museum':(-18,-16,26),'track':(-49,4,19),'gym':(0,-29,30),'library':(0,-21,34)}.get(key,(0,0,d['h']+2))
            xyz=position(key,off)
            coords=world_to_camera_view(scene,scene.camera,Vector(xyz))
            points[key]=[round(1920*coords[0],3),round(1080*(1-coords[1]),3)]
        screen[f]=points
    path.write_text(json.dumps(screen,ensure_ascii=False))
    scene.frame_set(1)

