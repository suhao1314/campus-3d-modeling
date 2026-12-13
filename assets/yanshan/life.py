"""Pedestrian, runner and traffic choreography in the local coordinate system of each landmark."""
import bpy as b, random
from math import *
from mathutils import Vector
from landmarks_core import LandmarkMesh as Mesh
from light import anim

def person(t,run,shirt,gender):
    m=Mesh()
    def oval(p,r,c):
        rows=[]
        for i in range(7):
            a=pi*(i/6-.5)
            rows.append([(p[0]+r[0]*max(.01,cos(a))*cos(j*tau/10),p[1]+r[1]*max(.01,cos(a))*sin(j*tau/10),p[2]+r[2]*sin(a)) for j in range(10)])
        for a,b0 in zip(rows,rows[1:]):
            for j in range(10):m.face([a[j-1],a[j],b0[j],b0[j-1]],c)
    def tube(a,d,r,r2,c):
        y=(Vector(d)-Vector(a)).normalized()
        u=y.cross(Vector((1,0,0))).normalized()
        v=y.cross(u)
        ring=[u*cos(tau*j/9)+v*sin(tau*j/9) for j in range(9)]
        p=[Vector(a)+r*x for x in ring]
        q=[Vector(d)+r2*x for x in ring]
        for j in range(9):m.face([p[j-1],p[j],q[j],q[j-1]],c)
        m.face(p[::-1],c);m.face(q,c)
    pants='dark' if gender else 'panel'
    skin='peach'
    swing=sin(t*tau)
    hip=.886+(.081 if run else .029)*swing*swing
    lean=.125 if run else .02
    oval((0,0,hip+.012),(.17,.126,.135),pants)
    tube((0,0,hip),(0,lean,hip+.468),.171,.187,shirt)
    oval((0,lean,hip+.447),(.222,.137,.116),shirt)
    oval((0,lean+.031,hip+.582),(.067,.07,.111),skin)
    oval((0,lean+.062,hip+.711),(.113,.123,.149),skin)
    oval((0,lean+.029,hip+.774),(.12,.133,.103),'dark')
    if gender:oval((0,lean-.091,hip+.664),(.057,.066,.148),'dark')
    if not run:
        oval((0,lean-.171,hip+.278),(.159,.102,.231),'slate' if gender else 'wood')
        for s in (-1,1):tube((s*.128,lean-.034,hip+.53),(s*.126,lean+.119,hip+.17),.025,.022,'dark')
    for s in (-1,1):
        angle=tau*(t+.5*(s>0))
        w=cos(angle)
        rear=max(0,-sin(angle))
        fy=(.416 if run else .323)*w-(.12 if run else 0)*rear
        fz=.087+(.417 if run else .143)*rear**1.74
        hz=hip-.027
        L=hypot(fy,hz-fz)
        bend=sqrt(max(.002,.438**2-L*L/4))
        knee=(s*.098,fy*.5+(hz-fz)*bend/L,(hz+fz)*.5+fy*bend/L)
        ankle=(s*.107,fy,fz)
        tube((s*.092,0,hz),knee,.099,.068,pants)
        oval(knee,(.068,.068,.07),skin if run else pants)
        tube(knee,ankle,.067,.039,skin if run else pants)
        oval((s*.107,fy+.052,fz-.026),(.066,.141,.058),'white')
        elbow=(s*.245,lean-w*(.221 if run else .14)-.035,hip+.187+.041*w*w)
        hand=(s*.214,elbow[1]+(.246 if run else .065)-w*.124,elbow[2]+(.038-.158*w if run else -.235+.033*w*w))
        tube((s*.17,lean,hip+.453),elbow,.072,.054,shirt)
        tube(elbow,hand,.051,.035,skin)
        oval(hand,(.045,.055,.061),skin)
    return m

def car(c):
    m=Mesh()
    m.box(0,0,.255,1.79,4.27,.53,c)
    m.box(0,0,.171,1.71,4.15,.187,'dark')
    m.box(0,-.17,.732,1.706,2.77,.163,c)
    p=[(-.861,-1.7,.78),(.861,-1.7,.78),(.861,1.36,.78),(-.861,1.36,.78)]
    q=[(-.71,-1.09,1.414),(.71,-1.09,1.414),(.71,.61,1.414),(-.71,.61,1.414)]
    m.face(q,c)
    for j in range(4):
        m.face([p[j-1],p[j],q[j],q[j-1]],'lowglass')
        m.beam(p[j],q[j],.084,c)
    for s in (-1,1):
        m.box(s*.66,2.15,.491,.393,.063,.151,'flood')
        m.box(s*.648,-2.154,.484,.465,.058,.191,'rose')
        m.beam((s*.876,-.23,.77),(s*.723,-.23,1.44),.079,'metal')
        m.box(s*.96,.838,.893,.222,.168,.126,c)
        for y in (-1.432,1.431):
            for r,x,d,mat in [(.328,.843,.215,'dark'),(.202,.951,.026,'alloy')]:
                rings=[[(s*x+side*d/2,y+r*cos(j*tau/12),.331+r*sin(j*tau/12)) for j in range(12)] for side in (-1,1)]
                m.face(rings[0][::-1],mat);m.face(rings[1],mat)
                for j in range(12):m.face([rings[0][j-1],rings[0][j],rings[1][j],rings[1][j-1]],mat)
    return m

def build(col,mats,position,azimuth):
    R=random.Random(198721)
    people={}
    def walk(k,x,y,z,f,dx,dy,num,start,end,run=False,auto=False):
        if auto:
            obj=car(['white','panel','salmon','steel','white'][num%5]).add('路上 · '+k,(0,0,0),0,mats,col)
        else:
            key=(run,num%6)
            if key not in people:
                samples=[person(j/10,run,['white','running','mint','gold','gate_red','cream'][key[1]],num%2) for j in range(11)]
                obj=samples[0].add('慢跑' if run else '步行',(0,0,0),0,mats,col)
                for poly in obj.data.polygons:poly.use_smooth=True
                for j,mesh in enumerate(samples):
                    sk=obj.shape_key_add(name='步态 %02d'%j,from_mix=False)
                    sk.data.foreach_set('co',[v for p in mesh.vertices for v in p])
                keys=obj.data.shape_keys
                keys.use_relative=False
                cycle=16 if run else 24
                # Linear phase wraps once per gait cycle.
                driver=keys.driver_add('eval_time').driver
                driver.expression='((frame+%d)%%%d)*100.0/%d'%(num*7,cycle,cycle)
                people[key]=obj
            else:
                obj=people[key].copy()
                obj.animation_data_clear()
                col.objects.link(obj)
        obj.rotation_euler.z=radians(azimuth[k])+atan2(-dx,dy)
        scale=1 if auto else R.uniform(.94,1.051)
        def loc(frame):
            t=(frame-f)/24
            return position(k,(x+t*dx,y+t*dy,z))
        anim(obj,'location',[(a,loc(a)) for a in range(start,end+6,5)]+[(end,loc(end))])
        anim(obj,'scale',[(start,(0,0,0)),(start+4,(scale,)*3),(end-4,(scale,)*3),(end,(0,0,0))])
    for s in (-1,1):
        for j in range(8):
            walk('south_gate',s*(9.2+1.23*(j%2)),-32+j*3.55,.208,12,0,s*(1.15+.09*(j%3)),j+int(s),-5,226)
        for j in range(12):
            walk('south_gate',s*(12.67+j%2),78+j*17,.14,151,0,1.27*s,j,25,229)
        for j,y in enumerate([-13,68,124,186,238]):
            walk('south_gate',s*6.55,y+12*s,.183,142,0,s*(5.2+.22*j),j+int(s),-4,225,auto=True)
        for j in range(4):
            walk('east_gate',s*6.7,30+31*j+s*7,.184,556,0,s*(5.73+.2*j),j,444,610,auto=True)
        for j in range(10):
            walk('east_gate',s*11.57,5+j*7.44,.14,550,0,1.31*s,j,440,607)
    for j in range(13):
        walk('library',-22+j*3.3,-61.8+j%3,.151,169,(-1)**(j//2)*1.24,0,j,61,267)
    for j in range(6):
        walk('library',-12+4.4*j,-38+j%2,3.713,241,1.24*(-1)**j,0,j,197,269)
        walk('museum',-24+2.06*j,-32.3+j%2*2,.21,278,.94*(-1)**j,0,j,243,310)
        walk('alumni',-9+3.09*j,-10.07+.69*(j%2),.984,321,1.17*(-1)**j,0,j,290,351)
        walk('gym',-14+4.53*j,-86+j%2*2,.119,362,1.39*(-1)**j,0,j,320,391)
    for j in range(18):
        x=(-1 if j<12 else 1)*(37.22+1.222*(j%6))
        walk('track',x,(-12,10,19)[j//6]+(1.9,-1.7,3.3,-4.2,5.1,.2)[j%6]+1.07*sin(2.8*j),.263,391,0,(-1 if x<0 else 1)*(3.07+.131*(j%6)),j,336,457,True)
    for f in (18,175,243,390):
        b.context.scene.frame_set(f)
        visible=[o for o in col.objects if o.scale.z>.85]
        print('walk-test',f,len(visible),[(o.name,tuple(round(q,2) for q in o.location),round(o.dimensions.z,2)) for o in visible[:3]])
    b.context.scene.frame_set(1)
    print('Moving campus',len(col.objects),flush=True)
