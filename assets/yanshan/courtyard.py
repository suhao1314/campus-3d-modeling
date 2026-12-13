"""Architectural lighting, footpaths and ground-level detail in site coordinates."""
import math, random
import bpy as b
import numpy as np
from math import sin,cos,pi,tau,atan2,hypot
from mathutils import Vector
from landmarks_core import LandmarkMesh as Mesh
from landscape import edges, lift, midbox, ring, surface, polygon_contains
from light import node, instance, plug, mix, op, norm, noise

def light_field(geo,mats,ctrl):
    # Four procedural channels in metres: tungsten pools, contact shadow, cool
    # circulation and alpha. This remains entirely internal to the blend file.
    samples=2304
    window=1800.
    gain=samples/window
    values=np.zeros((samples,samples,4),dtype='float32')
    values[:,:,3]=1
    def mark(x,y,r,channel,intensity):
        x=x*gain+samples*.5
        y=y*gain+samples*.5
        r*=gain
        a,c=max(0,int(x-r)),min(samples,math.ceil(x+r+1))
        d,e=max(0,int(y-r)),min(samples,math.ceil(y+r+1))
        if a>=c or d>=e:return
        ix=(np.arange(a,c,dtype='float32')+.5-x)/r
        iy=(np.arange(d,e,dtype='float32')+.5-y)/r
        k=np.maximum(0.,1.-(ix*ix)[None,:]-(iy*iy)[:,None])
        values[d:e,a:c,channel]+=intensity*k*k*k
    def line(x,y,u,v,radius,chan,strength,spacing=0):
        N=int(hypot(u-x,v-y)/(spacing or radius*.39))
        N=max(1,N)
        for t in range(N):
            q=(t+.5)/N
            mark(x+(u-x)*q,y+(v-y)*q,radius,chan,strength)
    for way in geo['roads']:
        pts=way['points']
        width=way['width']
        if width<=3:continue
        for (x,y),(a,c) in zip(pts,pts[1:]):
            L=hypot(a-x,c-y)
            if L<.2:continue
            R=width*.53+3.45
            line(x,y,a,c,R,0,.13 if width>5 else .072)
            if L<18:continue
            for sign in (-1,1):
                u=(a-x)/L
                v=(c-y)/L
                if way['name'] or width>=7:
                    for k in range(int(L/26)):
                        off=sign*(width*.58+.7)
                        X,Y=x+(k+.5)*26*u+v*off,y+(k+.5)*26*v-u*off
                        if 382<X<653 and abs(Y-224-.231*(X-596))<17:continue
                        mark(X,Y,11,0,1.43)
                        mark(X,Y,3.8,0,.91)
        if way['kind'] in ('primary','secondary','trunk'):
            for (x,y),(u,v) in zip(pts,pts[1:]):line(x,y,u,v,13,2,.22)
    for block in geo['buildings']:
        for pts in [block['footprint']]+block.get('holes',[]):
            for x,y,a,c,L,ux,uy in edges(pts):
                if L<1:continue
                line(x,y,a,c,6,1,.26)
                if L>=9:
                    line(x+uy*2,y-ux*2,a+uy*2,c-ux*2,9.5,0,.105)
    east=geo['sites']['east_gate']
    for i in range(8):
        for side in (-1,1):
            t=math.radians(13)
            v=i*26.8+16
            mark(east['x']-v*cos(t)-side*10*sin(t),east['y']-v*sin(t)+side*10*cos(t),14,0,.91)
    for i in range(24):
        y=-360+16*i
        for side in (-1,1):
            mark(-11.75+side*11.4,y,13.3,0,2.17)
            mark(-11.75+side*11.4,y,4.52,0,.65)
    # Lamps, planting and the forecourt.
    for obj in b.data.objects:
        if not obj.name.startswith('行道树系 '):continue
        for v in obj.data.vertices:
            x,y,z=v.co
            mark(x,y,6.11,1,.386)
    for water in geo['water']:
        for x,y,a,c,L,ux,uy in edges(water['points']):
            if L<=2:continue
            line(x,y,a,c,4,2,.52)
    for x,y in [(-11,-378),(-10,5),(-11,44),(198,309),(-308,232),(-309,377)]:
        mark(x,y,31,0,1.03)
    for sign in [-1,1]:
        for y in (-348,-188,-81,-29):
            mark(-12+sign*7,y,21,2,.57)
    for s in geo['sites'].values():
        mark(s['x'],s['y'],68,2,.475)
    values[:,:,1]=np.minimum(.92,values[:,:,1])
    values[:,:,0]=np.minimum(1.,values[:,:,0]/3.)
    values[:,:,2]=np.minimum(1.,values[:,:,2]/2.)
    img=b.data.images.new('校内照明 · 1.8 km',width=samples,height=samples,alpha=False,float_buffer=False,is_data=True)
    img.pixels.foreach_set(values.ravel())
    img.update()
    img.pack()
    tree=b.data.node_groups.new('03 · 路灯亮度与树下暗部','ShaderNodeTree')
    for s,typ,io in [('颜色','NodeSocketColor','INPUT'),('地表色','NodeSocketColor','OUTPUT'),('照明','NodeSocketColor','OUTPUT')]:
        tree.interface.new_socket(name=s,in_out=io,socket_type=typ)
    source=node(tree,'NodeGroupInput',-543,444)
    earth=node(tree,'ShaderNodeNewGeometry',-1532,232).outputs['Position']
    coords=norm(tree,'MULTIPLY',earth,(1/window,1/window,0),-1324,244)
    uv=norm(tree,'ADD',coords,(.5,.5,0),-1114,232)
    tex=node(tree,'ShaderNodeTexImage',-902,224)
    tex.image=img
    tex.extension='CLIP'
    plug(tree,tex,'Vector',uv)
    channels=plug(tree,node(tree,'ShaderNodeSeparateXYZ',-584,225),0,tex.outputs[0])
    amber,occ,blue=channels.outputs[:3]
    night=instance(tree,ctrl,-556,-211).outputs[1]
    result=mix(tree,occ,source.outputs[0],(.012,.017,.024,1),-259,458)
    r=op(tree,'MULTIPLY',amber,night,-314,183)
    g=op(tree,'MULTIPLY',blue,night,-324,-127)
    emission=mix(tree,r,(0,0,0,1),(.311,.137,.027,1),-92,132)
    emission=mix(tree,g,emission,(.019,.111,.154,1),128,122,'ADD')
    output=node(tree,'NodeGroupOutput',406,364)
    plug(tree,output,0,result)
    plug(tree,output,1,emission)
    for key in ['ground','green','road','asphalt','paving','water','turf','walk','pool','soil','track','border','court']:
        m=mats[key]
        t=m.node_tree
        gr=next(n for n in t.nodes if n.type=='GROUP' and n.node_tree.name.startswith('02 '))
        group=instance(t,tree,298,58)
        group.label='步行道与林荫'
        current=gr.inputs[0]
        if current.is_linked:plug(t,group,0,current.links[0].from_socket)
        else:plug(t,group,0,current.default_value)
        plug(t,gr,0,group.outputs[0])
        if gr.inputs[1].is_linked:
            glow=mix(t,.38,gr.inputs[1].links[0].from_socket,group.outputs[1],323,-47,'ADD')
        else:glow=group.outputs[1]
        plug(t,gr,1,glow)

def plazas(geo,c,mats,point,position,azimuth):
    # Dedicated details are kept separate from the architectural mesh.
    rng=random.Random(13717)
    m=Mesh()
    a=Mesh()
    d=Mesh()
    g=Mesh()
    h=Mesh()
    def garden(m,x,y,z,w,l,amount):
        m.box(x,y,z,w,l,.253,'stone')
        m.box(x,y,z+.25,w-.098,l-.098,.429,'hedge')
        for _ in range(amount):
            X=x+rng.uniform(-.478,.478)*w
            Y=y+rng.uniform(-.48,.48)*l
            m.cylinder(X,Y,z+.35,rng.uniform(.09,.255),rng.uniform(.22,.534),rng.choice(['leaf2','leaf3','leaf1']),7)
    def groundLamp(m,x,y,z):
        m.cylinder(x,y,z,.127,.434,'slate',8)
        m.cylinder(x,y,z+.428,.13,.203,'light',8)
        m.cylinder(x,y,z+.631,.143,.032,'metal',8)
    def bench(m,x,y,z,theta):
        cs,sn=cos(theta),sin(theta)
        for t in [-.79,.79]:
            m.box(x+t*cs,y+t*sn,z,.132,.467,.401,'slate',theta)
        for j in [-1,0,1]:
            m.box(x-.179*j*sn,y+.179*j*cs,z+.38,2.17,.146,.094,'wood',theta)
        m.box(x-.24*sn,y+.24*cs,z+.687,2.16,.045,.216,'wood',theta)
        for dx in [-.83,.83]:
            m.box(x+dx*cs-.21*sn,y+dx*sn+.21*cs,z+.422,.091,.092,.387,'slate',theta)
    for i in range(30):
        for side in (-1,1):
            m.box(-11.85+side*7.7,-98+i*4.06,.124,7.99,.024,.014,'stone')
    for side in [-1,1]:
        for j in range(11):
            y=-342+j*20.85
            if j in (0,10):garden(m,-11.85+side*3.23,y,.222,.561,14.61,21)
            groundLamp(m,-11.85+side*3.839,y+7.86,.22)
            if j%2==1:bench(m,-11.85+side*12.98,y+1.94,.131,side*pi/2)
        for k in range(6):
            y=-91+k*17.84
            m.box(-11.46+side*3.69,y,.441,.112,13.27,.152,'cream')
            m.box(-11.46+side*3.54,y,.548,.112,13.27,.052,'hedge')
            bench(m,-11.46+side*4.63,y,.136,side*pi*.5)
            m.box(-11.46+side*2.983,y,.547,.63,12.673,.514,'hedge')
            m.box(-11.46+side*2.998,y,1.06,.617,12.66,.15,'leaf3')
            for n in range(3):
                m.box(-11.46+side*1.51,y+5.73*n-5.73,.544,2.935,.662,.557,'hedge')
                m.box(-11.46+side*1.51,y+5.73*n-5.73,1.1,2.947,.65,.108,'leaf3')
        for i in range(9):
            b0=-384+3.2*i
            m.box(-12.92+side*11.66,b0,.153,.245,3.24,.19,'cream')
            m.box(-12.92+side*10.87,b0,.149,.143,3.23,.032,'dash')
        for j in range(5):
            garden(m,-12.88+side*(21.9+j*2.1),-412.31,.064,1.86,5,21)
        for k in range(5):
            groundLamp(m,-12.8+side*(15.6+4.35*k),-410.7,.091)
        # Library forecourt.
        for j in range(5):
            x=-10.64+side*(11.7+j*3.44)
            groundLamp(m,x,19.5,.128)
        for j in range(3):
            garden(m,-11.49+side*(28+4.1*j),30+j*4.23,.086,3.81,10.6,58)
            garden(m,-11.28+side*(17.31+5.33*j),10.65,.07,4.19,7.64,49)
            bench(m,-10.96+side*(15.87+5.33*j),16.7,.094,pi)
        for k in range(8):
            m.box(-11.38+side*36.16,25+k*2.16,.14,.121,.81,.19,'goldline')
        # Small path lights on the museum forecourt.
        for j in range(7):
            groundLamp(d,-10.9+side*16.1,-43.1+j*2.55,.09)
        x=-31.3 if side<0 else 8.52
        garden(d,x,-37.4,.061,4.7,8.97,49)
        for i in range(3):
            garden(a,side*16.6,-15.65-i*1.41,.054,5.73,1.31,24)
        for n in range(5):
            groundLamp(a,side*13.39,-20.4+n*1.29,.069)
        for j in range(6):
            garden(g,side*23.87,-73+j*1.71,.19,7.07,1.41,26)
            groundLamp(g,side*19.07,-76.3+j*2.29,.22)
        garden(g,side*37.94,-42,.202,2.1,34,132)
        for j in range(14):
            groundLamp(g,side*35.6,-59+j*7.12,.231)
        for i in range(4):
            garden(h,side*15.61,10.6+i*5.7,.054,3.4,5.1,37)
    for x in [-2.818,2.818]:
        groundLamp(h,x,-1.583,.178)
    for j in (-4,-3,3,4):
        x=-11.48+j*1.87
        m.box(x,-352,.182,.101,1.6,.02,'dash')
    for j in range(15):
        d.box(-11,-28.61-j*1.1,.048,31,.026,.076,'stone')
    d.box(-11,-34.9,-.07,31,15.2,.17,'paving')
    m.box(-11.46,15.92,-.031,63.02,16.76,.148,'paving')
    for j in range(29):
        m.box(-40+j*2,15.42,.117,.037,16.42,.019,'stone')
    m.box(-12.31,-365,.082,25,24,.04,'road')
    for i in range(13):
        m.box(-12.31+1.72*i-10.32,-361.25,.126,.783,2.91,.033,'dash')
    d.vertices=[(x-7.15,y+2.55,z) for x,y,z in d.vertices]
    a.vertices=[(x*.9375,y*.95,z) for x,y,z in a.vertices]
    for mesh,name,site in [(m,'中轴 · 林荫广场与休息椅',None),(a,'校友之家 · 入口花池','alumni'),
            (d,'逸夫楼 · 标本前庭','museum'),(g,'体育馆 · 园路灯','gym'),(h,'东门 · 绿化带','east_gate')]:
        loc=position(site,(0,0,.01)) if site else (0,0,0)
        obj=mesh.add(name,loc,math.radians(azimuth[site]) if site else 0,mats,c)
        lift(obj,52,84,0,'rise')


def drafting(c,mats,position,geo):
    # The clay prologue is on a graphite drafting surface. Guide lines are
    # actual 3D strokes with a world scale, removed when the stonework lands.
    from light import anim
    def emission(name,c):
        material=b.data.materials.new(name)
        material.use_nodes=True
        t=material.node_tree
        t.nodes.clear()
        e=node(t,'ShaderNodeEmission',0,0)
        plug(t,e,0,(*c,1))
        plug(t,node(t,'ShaderNodeOutputMaterial',239,0),0,e.outputs[0])
        return material
    drawing={'brass':emission('测线 · 金',(.975,.481,.105)),'chalk':emission('测线 · 银',(.68,.788,.88)),'draft':emission('图纸 · 浅灰',(.167,.222,.282))}
    center=position('south_gate',(0,0,.22))
    def vanish(obj,frame):
        anim(obj,'hide_render',[(1,False),(frame-1,False),(frame,True)])
        anim(obj,'hide_viewport',[(1,False),(frame-1,False),(frame,True)])
    # Survey marks on the graphite ground pick up the actual campus boundary.
    pad=Mesh()
    for i in range(-20,21):
        coord=100*i
        w=.357 if i%5==0 else .19
        pad.box(coord,0,-.071,w,4400,.012,'draft')
        pad.box(0,coord,-.068,4400,w,.012,'draft')
        for k in range(-8,9):
            if i%2:continue
            pad.box(coord,200*k,-.045,11.4,.673,.015,'chalk')
            pad.box(coord,200*k,-.047,.673,11.4,.015,'chalk')
    for x,y,a,v,L,ux,uy in edges(geo['boundary']):
        if L>1:
            midbox(pad,(x,y),(a,v),.921,.271,.075,'brass')
    for x,y in geo['boundary'][::2]:
        pad.cylinder(x,y,.23,1.825,.144,'chalk',9)
    p=pad.add('校界与百米方格',(0,0,0),0,drawing,c)
    vanish(p,121)
    grid=Mesh()
    for i in range(-65,66):
        major=i%5==0
        w=.077 if major else .026
        grid.box(-13+10*i,-138,.189,w,840,.011,'draft')
        grid.box(0,-201+10*i,.191,1380,w,.011,'draft')
    for i in range(47):
        grid.box(0,7.23*i,.209,4.32,.128,.018,'chalk')
    for x in [-35,35]:
        for y in [-12,12]:
            grid.cylinder(x,y,.132,.231,.128,'brass')
            grid.box(x,y,.249,2.77,.079,.031,'chalk')
            grid.box(x,y,.252,.079,2.77,.031,'chalk')
    for side in (-1,1):
        for j in range(2):
            x=side*(13.9+j*19.7)
            grid.box(x,0,.207,.097,42,.028,'brass')
        grid.box(0,side*10.51,.207,92,.079,.05,'brass')
    g=grid.add('绘图台 · 轴线',center,0,drawing,c)
    g.scale=(.856,.864,1)
    vanish(g,69)
    for k in range(3):
        part=Mesh()
        if k==0:
            # Thin lines mark the final footprint, while the actual piers fall into place.
            for x in [-31,-25,-19,-13.76,13.76,19,25,31]:
                for y in (-7.66,6.65):
                    part.box(x,y,0,.046,.046,16.9,'brass')
                part.box(x,0,10.64,.043,24,.054,'chalk')
        if k==1:
            for z,w,d in [(10.74,63.9,17.4),(13.82,67.17,20.87)]:
                for side in [-1,1]:
                    part.box(0,d*.5*side,z,w+.14,.053,.052,'chalk')
                    part.box(side*w*.5,0,z,.052,d,.053,'chalk')
                for i in range(18):
                    part.box((i-8.5)*3.65,0,z,.021,d,.029,'draft')
        if k==2:
            for side in (-1,1):
                for i in range(21):
                    part.box(side*(42+.256*(i%5==0)),0,i*.8,1.52 if i%5==0 else .7,.123,.052,'chalk')
                part.box(side*42,0,0,.094,.094,16.58,'brass')
        p=part.add('门楼 · 施工线 %d'%(k+1),center,0,drawing,c)
        p.scale=(.856,.864,1.091)
        vanish(p,[20,31,43][k])
