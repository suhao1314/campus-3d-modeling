"""Water, roads, sports grounds, generic massing, planting and mountain relief."""
import math, json, random
from pathlib import Path
from math import hypot, sin, cos, atan2, pi, tau, radians
import bpy as b
import detail
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from mathutils.noise import noise_vector
from landmarks_core import LandmarkMesh as Mesh
from light import anim

rng=random.Random(65246)
rand=rng.random
uniform=rng.uniform
pick=rng.choice
folder=Path(__file__).parent

def ring(p,ccw=True):
    pts=list(p)
    if pts[0]==pts[-1]:pts.pop()
    area=sum(x*y1-x1*y for (x,y),(x1,y1) in zip(pts,pts[1:]+pts[:1]))
    return pts if (area>0)==ccw else list(reversed(pts))

def edges(p):
    for (x0,y0),(x1,y1) in zip(p,p[1:]+p[:1]):
        d=hypot(x1-x0,y1-y0)
        if d>.001:yield x0,y0,x1,y1,d,(x1-x0)/d,(y1-y0)/d

def surface(m,p,z,col,holes=()):
    contours=[ring(p)]+[ring(h,False) for h in holes if len(h)>2]
    parts=[[Vector((x,y,z)) for x,y in a] for a in contours]
    pts=sum(parts,[])
    for face in tessellate_polygon(parts):
        m.face([pts[i] for i in face],col)

def polygon_contains(x,y,points):
    inside=False
    a,b0=points[-1]
    for c,d in points:
        if ((b0>y)!=(d>y)) and x<(a-c)*(y-d)/(b0-d)+c:inside=not inside
        a,b0=c,d
    return inside

def midbox(m,p1,p2,span,z,h,col):
    x,y=p1
    u,v=p2
    m.box((x+u)*.5,(y+v)*.5,z,hypot(u-x,v-y)+.01,span,h,col,atan2(v-y,u-x))

def lift(o,start,stop,distance,direction='drop'):
    x,y,z=o.location
    if direction=='drop':
        anim(o,'location',[(1,(x,y,z+distance)),(start,(x,y,z+distance)),(start+.65*(stop-start),(x,y,z+distance*.38)),(stop,(x,y,z)),(stop+2,(x,y,z+.17)),(stop+4,(x,y,z))])
    else:
        sc=o.scale.copy()
        anim(o,'scale',[(1,(sc.x,sc.y,.0004)),(start,(sc.x,sc.y,.0004)),(stop,(sc.x,sc.y,sc.z))])

def context_buildings(geo,mats,col):
    # Independent objects let the massing rise in a wave from the south.
    for block in geo['buildings']:
        if block.get('hero') or not block.get('campus'):continue
        x,y,h=block['x'],block['y'],block['h']
        if x>710 or y<-497:continue
        if block['kind']=='grandstand':h=8
        if x>17 and x<84 and y<-416:h=min(5.8,h)
        m=Mesh()
        outer=ring(block['footprint'])
        holes=[ring(hole,False) for hole in block.get('holes',[])]
        apartment=block['kind']=='apartments'
        brick=pick(['peach','brick','peach','salmon','dorm']) if not apartment else pick(['cream','dorm','peach'])
        court=block.get('name','').split('-')[0] in ('立信楼','博雅楼','致远楼','行知楼','萃华楼','清和楼','明理楼','文德楼','唯实楼','励新楼')
        if court:
            brick='plaster'
            h=min(23.86,max(20.3,h))
        n=max(1,int(round(h/3.38)))
        hs=h/n
        surface(m,outer,h,'roof',holes)
        for pts in [outer]+holes:
            for a,b0,c,d,L,ux,uy in edges(pts):
                if L<.09:continue
                def point(u,z,offset=.0):
                    return (a+u*ux+offset*uy,b0+u*uy-offset*ux,z)
                def panel(u,v,z,w,off,color):
                    m.face([point(u,z,off),point(v,z,off),point(v,w,off),point(u,w,off)],color)
                panel(0,L,.012,h,0,'cream' if L<4.2 else brick)
                panel(0,L,.04,1.08,.04,'stone')
                m.box((a+c)/2,(b0+d)/2,h-.04,L+.17,.46,.54,'cream',atan2(uy,ux))
                if L<3.6:continue
                if L>15 and not holes and not apartment:
                    m.box((a+c)/2,(b0+d)/2,h+.414,L+.236,.489,.108,'goldline',atan2(uy,ux))
                count=max(1,int(L/3.25))
                step=L/count
                gap=min(.71,step*.29) if not apartment else .38
                for j in range(n):
                    z=hs*j
                    if j>0:panel(0,L,z-.27,z+.084,.052,'cream')
                    if (j==n-1 or j==0) and L>12:
                        m.box((a+c)*.5,(b0+d)*.5,z+hs-.4,L+.09,.66,.23,'cream',atan2(uy,ux))
                    for i in range(count):
                        u=i*step+gap
                        v=(i+1)*step-gap
                        top=z+hs*.829
                        low=z+hs*.288
                        q=rand()
                        color='bgwarm' if q<.291 else 'bgcool' if q<.415 else 'lowglass'
                        panel(u-.093,v+.093,low-.088,top+.077,.091,'slate')
                        panel(u,v,low,top,.123,color)
                        if (j+i)%2==0:
                            panel((u+v)/2-.048,(u+v)/2+.048,low,top,.142,'metal')
                        if apartment:
                            panel(u-.175,v+.175,low-.32,low+.24,.152,'cream')
                if L>10:
                    for side in [.34,L-.34]:
                        m.box(*point(side,0,.135),.48,.46,h+.03,'brick' if court else 'cream',atan2(uy,ux))
                    if L>23:
                        for i in range(3,count,4):panel(i*step-.41,i*step+.41,0,h,.17,'brick' if court else 'cream')
        for _ in range(max(2,round(block['w']/12))):
            a=x+uniform(-.36,.36)*block['w']
            c=y+uniform(-.35,.35)*block['d']
            if polygon_contains(a,c,outer) and not any(polygon_contains(a,c,k) for k in holes):
                yaw=radians(block['theta'])
                m.box(a,c,h,3.54,2.1,1.18,'slab',yaw)
                m.box(a,c,h+1.153,3.87,2.31,.172,'cream',yaw)
                m.cylinder(a,c,h+1.336,.637,.125,'slate',8)
        # Separate each building by real storeys, with an independent cap.
        # Tall faces that cross a slab are cut in local space, preserving openings.
        levels=[Mesh() for _ in range(n+1)]
        def half(poly,z,up):
            out=[]
            for a,b0 in zip(poly[-1:]+poly[:-1],poly):
                aa=(a[2]>=z) if up else (a[2]<=z)
                bb=(b0[2]>=z) if up else (b0[2]<=z)
                if aa!=bb:
                    t=(z-a[2])/(b0[2]-a[2])
                    out.append((a[0]+(b0[0]-a[0])*t,a[1]+(b0[1]-a[1])*t,z))
                if bb:out.append(b0)
            return out
        for indices,kind in zip(m.faces,m.surfaces):
            poly=[m.vertices[j] for j in indices]
            lo=min(v[2] for v in poly)
            hi=max(v[2] for v in poly)
            if lo>=h-.062:
                levels[-1].face(poly,kind);continue
            u=max(0,min(n-1,int((lo+.00001)/hs)))
            v=max(u,min(n-1,int((hi-.00001)/hs)))
            for j in range(u,v+1):
                piece=half(poly,j*hs,True) if j>u else poly
                if j<v:piece=half(piece,(j+1)*hs,False)
                if len(piece)>=3:levels[j].face(piece,kind)
        name=block.get('name') or '组团建筑'
        dist=hypot(x*.84,y+390)
        start=min(81,max(16,round(10+dist*.081+uniform(-6,6))))
        for j,part in enumerate(levels):
            if not part.faces:continue
            if j<n:surface(part,outer,(j+1)*hs-.085,'slab',holes)
            part.vertices=[(a-x,c-y,z) for a,c,z in part.vertices]
            o=part.add(name+' · '+block['id']+' / '+('封顶' if j==n else str(j+1)+'F'),(x,y,0),0,mats,col)
            o['底图']=block['id']
            t=start+j*min(2.3,18/n)
            gap=12+j*1.6 if j<n else 32
            anim(o,'scale',[(1,(0,0,0)),(t,(0,0,0)),(t+3,(1,1,1))])
            anim(o,'location',[(1,(x,y,gap)),(t,(x,y,gap)),(t+7,(x,y,0)),(t+8,(x,y,.17)),(t+10,(x,y,0))])


def terrain(geo,mats,col):
    data=json.loads((folder/'terrain.json').read_text())
    rows=data['rows']
    mesh=b.data.meshes.new("雁山地形")
    points=[]
    faces=[]
    n=len(rows[0])
    for j,row in enumerate(rows):
        for i,z in enumerate(row):
            x=data['xmin']+data['step']*i
            y=data['ymin']+data['step']*j
            dist=hypot(x,y)
            k=min(1,max(0,(dist-1105)/1080))
            points.append((x,y,-.133+k*max(-2,z*1.95+6*noise_vector((x*.014,y*.014,.6))[0])))
            if i*j:
                a=len(points)-1
                faces.append((a-n-1,a-n,a,a-1))
    mesh.from_pydata(points,[],faces)
    mesh.materials.append(mats['mountain'])
    mesh.update()
    mesh.polygons.foreach_set('use_smooth',[True]*len(faces))
    o=b.data.objects.new('峰林 · 开放高程重建',mesh)
    col.objects.link(o)
    o['来源']=data['attribution']
    o['地形表现']='校内地坪找平，远景高差作约 1.95 倍艺术强化'
    m=Mesh()
    # The local DEM patch extends six kilometres from the campus origin. Restrained distant contour layers
    # soften that edge and echo the karst silhouettes seen behind the campus.
    for layer in range(2):
        N=840
        angles=[tau*i/N for i in range(N)]
        def profile(a):
            p=Vector((cos(a),sin(a),layer*1.3))
            return .51+.19*noise_vector(5*p)[0]+.35*noise_vector(16*p)[1]+.143*noise_vector(32*p)[2]+.051*noise_vector(71*p)[1]
        contour=[]
        values=[profile(a) for a in angles]
        for j,a in enumerate(angles):
            f=sum(values[(j+q)%N]*w for q,w in [(-2,.07),(-1,.19),(0,.48),(1,.19),(2,.07)])
            radius=4620+layer*980+343*sin(17*a)
            x,y=radius*cos(a),radius*sin(a)
            h=max(15,f**1.68*461+24+layer*136) if f>0 else 31
            contour.append(((x*.94,y*.94,-8),(x*.98,y*.98,h*.68),(x,y,h)))
        for i in range(N):
            j=(i+1)%N
            for k in (0,1):
                m.face([contour[i][k],contour[i][k+1],contour[j][k+1],contour[j][k]],'horizon' if layer==0 else 'far')
    ridges=m.add('群山远景',(0,0,0),0,mats,col)
    anim(ridges,'scale',[(1,(1,1,1)),(120,(1,1,1)),(121,(1,1,.57)),(260,(1,1,.57)),(261,(1,1,1)),(380,(1,1,1)),(381,(1,1,.58)),(440,(1,1,.58)),(441,(1,1,1))])
    m=Mesh()
    # A feathered base is restricted to the campus. Avoid the hard rectangle
    # normally left by a model on a large ground cube.
    surface(m,[(1150*cos(tau*i/128),1150*sin(tau*i/128)) for i in range(128)],-.086,'soil')
    surface(m,geo['boundary'],-.025,'ground')
    for land in geo['greenery']:
        if not land['campus']:continue
        surface(m,land['points'],-.019,'leaf1' if land['kind']=='forest' else 'green',land.get('holes',[]))
    for water in geo['water']:
        if not water['campus']:continue
        pts=water['points']
        surface(m,pts,.052,'water',water.get('holes',[]))
        for x,y,a,c,L,ux,uy in edges(pts):
            midbox(m,(x,y),(a,c),.61,.011,.182,'stone')
    for plaza in geo['plazas']:
        if not plaza['campus']:continue
        surface(m,plaza['points'],.046,'paving',plaza.get('holes',[]))
    m.add('校区边界、绿地、水面与广场',(0,0,0),0,mats,col)

def transport(geo,mats,col,point):
    internal=Mesh();external=Mesh()
    campus_lamps=Mesh();town_lamps=Mesh()
    roads=internal;lamps=campus_lamps
    paths=[]
    trees=[]
    def lamp(x,y,scale=1):
        lamps.cylinder(x,y,.035,.212*scale,.52*scale,'slate',6)
        lamps.cylinder(x,y,.38*scale,.074*scale,4.23*scale,'metal',6)
        lamps.cylinder(x,y,4.5*scale,.16*scale,.72*scale,'light',8)
        lamps.cylinder(x,y,5.215*scale,.291*scale,.114*scale,'brass',8)
        lamps.cylinder(x,y,5.319*scale,.134*scale,.15*scale,'dark',6)
    for way in geo['roads']:
        pts=way['points']
        width=way['width']
        main=width>4 and way['kind']!='pedestrian'
        outer=way['kind'] in ('primary','secondary','trunk')
        w=width*(1.16 if main else 1)
        if way['name']=='立德路':w=8.12
        if way['name']=='尚学路':w=8.98
        height=.081 if main else .049
        for j,((x,y),(a,c)) in enumerate(zip(pts,pts[1:])):
            L=hypot(a-x,c-y)
            if L<.01:continue
            u,v=(a-x)/L,(c-y)/L
            angle=atan2(v,u)
            local=polygon_contains((x+a)*.5,(y+c)*.5,geo['boundary'])
            roads=internal if local else external
            lamps=campus_lamps if local else town_lamps
            if way['bridge']=='yes' and way['kind']=='footway':
                detail.overpass(roads,x,y,a,c)
                continue
            paths.append((x,y,a,c,w))
            roads.box((x+a)/2,(y+c)/2,-.088,L+.23,w+.86,.106,'concrete',angle)
            roads.box((x+a)/2,(y+c)/2,-.001,L+.147,w,height,'road' if main else 'asphalt',angle)
            roads.cylinder(x,y,0,w/2,height-.002,'road' if main else 'asphalt',10)
            roads.cylinder(a,c,0,w/2,height-.002,'road' if main else 'asphalt',10)
            if not main:continue
            for sign in (-1,1):
                X=(a+x)/2+sign*v*(w/2-.34)
                Y=(y+c)/2-sign*u*(w/2-.34)
                roads.box(X,Y,height,L,.109,.019,'dash',angle)
                if L>18:
                    for k in range(int(L/12)):
                        k=(k+.5)*12
                        off=sign*(w/2+2.68)
                        trees.append((x+k*u+v*off,y+k*v-u*off,uniform(5.1,8.17)))
                    if outer or way['name']:
                        for k in range(int(L/26)):
                            k=(k+.5)*26
                            off=sign*(w/2+.63)
                            lx,ly=x+k*u+v*off,y+k*v-u*off
                            if not (-40<lx<18 and -417<ly<-287) and not (348<lx<688 and abs(ly-224-.231*(lx-596))<22) and not (118<lx<190 and 255<ly<349):
                                lamp(lx,ly,1.14)
                if L>33:
                    roads.box(X,Y,height+.01,L,.032,.03,'goldline',angle)
            for k in range(int(L/6.5)):
                l=(k+.5)*6.5
                roads.box(x+l*u,y+l*v,height,2.41,.138,.022,'dash',angle)
    from district import only_colour
    for m,label in [(external,'雁山街与外侧环路'),(town_lamps,'外围街灯')]:
        only_colour(m.add(label,(0,0,0),0,mats,col))
    roads=internal;lamps=campus_lamps
    # The promenade and parterre on the south axis.
    # Lide Road has a double carriageway up to Yulan Road, then a pedestrian forecourt.
    roads.box(-11.8,-166,.081,24,373,.041,'paving')
    roads.box(-11.85,-230,.115,7,253,.077,'green')
    roads.box(-11.54,-404,.096,27,94,.047,'road')
    roads.box(-11.54,-460,.074,24,21,.066,'road')
    for i in range(18):
        roads.box(-23.09+1.35*i,-427.8,.149,.71,4.35,.013,'white')
    for i in [-1,1]:
        roads.box(-11.83+i*8.01,-229,.122,7.53,253,.019,'road')
        for k in range(34):
            roads.box(-11.83+i*8.01,-351+k*7.39,.146,.119,3.669,.011,'dash')
    for y0,y1 in [(-354,-287.3),(-274.6,-105.9)]:
        roads.box(-11.85,.5*(y0+y1),.124,8.52,y1-y0,.122,'green')
        for i in [-1,1]:roads.box(-11.85+i*4.29,.5*(y0+y1),.113,.23,y1-y0,.209,'concrete')
        roads.box(-11.84,(y0+y1)/2,.244,.93,y1-y0,.009,'ground')
    for i in range(6):
        roads.box(-11.46,-91+i*17.84,.113,7.8,14,.32,'concrete')
        roads.box(-11.46,-91+i*17.84,.435,7.16,13.3,.12,'green')
    for dx in [-1,1]:
        for i in range(24):
            y=-360+16*i
            if i>=4 or dx==1 and i>1:lamp(-11.75+dx*11.4,y,1.36)
            if i%3==0:point('中轴灯晕',(-11.75+dx*11.4,y,5.83),(1,.365,.105),315,1.38)
        for i in range(31):
            y=-367+12.43*i
            trees.append((-11.92+15.84*dx,y,uniform(6.78,10.22)))
        roads.box(-11.9+dx*10.4,-182,.126,.238,371,.044,'goldline')
        roads.box(-12.89+dx*11.47,-401,.144,.158,75,.045,'dash')
        for i in range(8):
            roads.box(-12.91+dx*6.05,-432.4+7.86*i,.15,.18,4.5,.023,'dash')
    # East gate approach and illumination in the direction of Shangxue Road.
    site=geo['sites']['east_gate']
    angle=radians(13)
    for i in range(16):
        for side in [-1,1]:
            x=site['x']-cos(angle)*(i*13.4+16)-side*12.98*sin(angle)
            y=site['y']-sin(angle)*(i*13.4+16)+side*12.98*cos(angle)
            trees.append((x,y,uniform(7.7,10.3)))
            if i%2==0:
                x+=side*2.7*sin(angle)
                y-=side*2.7*cos(angle)
                lamp(x,y,1.36)
                point('尚学路灯晕',(x,y,5.7),(1,.409,.101),503,1.2)
                lamps.cylinder(x,y,4.28,.431,.719,'gate_red')
                for z in [4.127,4.88]:
                    lamps.cylinder(x,y,z,.317,.23,'gate_red')
                    lamps.cylinder(x,y,z+.046,.327,.072,'gold')
                lamps.cylinder(x,y,3.74,.073,.41,'gold',8)
                for j in range(10):
                    th=tau*j/10
                    lamps.cylinder(x+.415*cos(th),y+.415*sin(th),4.283,.017,.693,'red',4)
    X=site['x']-cos(angle)*72.32
    Y=site['y']-sin(angle)*72.32
    roads.box(X,Y,.102,259,20,.035,'road',angle)
    for j in [-1,1]:
        for k in range(38):
            v=-193+6.48*k
            roads.box(site['x']+cos(angle)*v-sin(angle)*j*4.8,site['y']+sin(angle)*v+cos(angle)*j*4.8,.143,3.51,.138,.012,'dash',angle)
    for side in (-1,1):
        v=10.36*side
        roads.box(X-sin(angle)*v,Y+cos(angle)*v,.142,259,.146,.039,'dash',angle)
        roads.box(X-sin(angle)*v*1.04,Y+cos(angle)*v*1.04,.111,259,.48,.125,'concrete',angle)
        for k in range(8):
            delta=side*(.644+1.26*k)
            roads.box(site['x']+cos(angle)*32.8-sin(angle)*delta,site['y']+sin(angle)*32.8+cos(angle)*delta,.168,4.67,.66,.018,'dash',angle)
    roads.add('东西轴线与校内道路',(0,0,0),0,mats,col)
    lights=lamps.add('步道灯与灯笼',(0,0,0),0,mats,col)
    lift(lights,68,101,0,'rise')
    return paths,trees

def courts(data,mats,col):
    courts=Mesh();offsite=Mesh()
    for c in data['pitches']:
        surfaces=courts if c['campus'] else offsite
        if c.get('hero') or c['id']=='w238936826':continue
        if c['y']<-504:continue
        kind=c['kind']
        soccer=kind=='soccer'
        track=kind=='athletics'
        z=.152 if soccer else .128
        surface(surfaces,c['points'],z,'turf' if soccer else 'track' if track else 'court' if kind in ['tennis','badminton'] else 'salmon',c.get('holes',[]))
        for pts in [c['points']]+c.get('holes',[]):
            for x,y,a,v,*_ in edges(pts):
                midbox(surfaces,(x,y),(a,v),.112,z,.023,'cream')
        if not track:
            x,y=c['x'],c['y']
            angle=radians(c['theta'])
            surfaces.box(x,y,z,.131,c['d'],.031,'cream',angle)
            r=c['d']*.123
            for i in range(20):
                pts=[(x+r*cos(tau*j/20),y+r*sin(tau*j/20)) for j in [i,i+1]]
                midbox(surfaces,*pts,.114,z,.04,'cream')
    courts.add('球场与分区线',(0,0,0),0,mats,col)
    from district import only_colour
    only_colour(offsite.add('周边场地 · 校外',(0,0,0),0,mats,col))


def prototype(kind,mats,near=False):
    # A deformed canopy, seven secondary crowns and bifurcating limbs.
    rng=random.Random(kind*359+15)
    leaves=['leaf1','leaf2','leaf2','leaf3','leaf3','leaf4']
    tree=Mesh()
    tree.cylinder(0,0,-.045,.018,.58,'bark',7)
    if near:tree.cylinder(0,0,0,.023,.24,'bark',9)
    def crown(a,c,z,r,rz,mat,m=8,n=5):
        phase=rng.random()*tau
        rings=[]
        for j in range(n+1):
            t=pi*(j/n-.5)
            level=[]
            for i in range(m):
                p=phase+tau*i/m+(j%2)*.24
                rr=r*max(.012,cos(t))*rng.uniform(.82,1.21)
                level.append((a+rr*cos(p),c+rr*sin(p),z+rz*sin(t)*rng.uniform(.88,1.1)))
            rings.append(level)
        for previous,nxt in zip(rings,rings[1:]):
            for i in range(m):
                k=(i+1)%m
                tri=[previous[i],previous[k],nxt[k],nxt[i]]
                tree.face(tri,mat)
    for i in range(7):
        a=tau*i/7
        r=rng.uniform(.124,.263)
        h=rng.uniform(.522,.755)
        end=(r*cos(a),r*sin(a),h)
        tree.beam((0,0,rng.uniform(.191,.33)),end,.023,'bark')
        crown(*end,rng.uniform(.14,.211),rng.uniform(.16,.274),leaves[kind],7,4)
        for j in range(8 if near else 3):
            p=a+j*2.39
            dr=rng.uniform(.09,.212)
            hh=h+rng.uniform(-.119,.185)
            limb=(end[0]+dr*cos(p),end[1]+dr*sin(p),hh)
            shade=leaves[kind] if rng.random()<.87 or kind==5 else ['leaf1','leaf2','leaf2','leaf2','leaf3'][kind]
            crown(*limb,rng.uniform(.078,.131),.124,shade,7 if near else 5,4 if near else 3)
            if near:
                tree.beam((end[0]*.69,end[1]*.69,end[2]-.1),limb,.009,'bark')
                for t in range(6):
                    angle=p+(t-3)*tau/5
                    pitch=(rng.random()-.45)*pi
                    cluster=(limb[0]+.118*cos(angle)*cos(pitch),limb[1]+.118*sin(angle)*cos(pitch),limb[2]+.129*sin(pitch))
                    rr=rng.uniform(.028,.062)
                    crown(*cluster,rr,rr*1.22,shade,4,3)
                    for _ in range(5):
                        o=Vector(cluster)+Vector((rng.uniform(-rr,rr),rng.uniform(-rr,rr),rng.uniform(-rr,rr)))
                        k=rng.random()*tau
                        U=Vector((.023*cos(k),.023*sin(k),rng.uniform(-.011,.023)))
                        V=Vector((-.012*sin(k),.012*cos(k),rng.uniform(-.009,.009)))
                        tree.face([o-U,o-V,o+U,o+V],shade)
    crown(.024,.031,.794,.232,.274,leaves[kind],10,6)
    mesh=b.data.meshes.new('树冠 %d'%kind)
    mesh.from_pydata(tree.vertices,[],tree.faces)
    for key in tree.material_keys:mesh.materials.append(mats[key])
    mesh.polygons.foreach_set('material_index',[tree.material_keys.index(k) for k in tree.surfaces])
    mesh.update()
    import bmesh
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.0001)
    for f in bm.faces:
        if tree.material_keys[f.material_index].startswith('leaf'):f.smooth=True
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return b.data.objects.new(('近景乔木 · ' if near else '远景乔木 · ')+str(kind),mesh)

def grove(points,proto,k,col,start):
    data=b.data.meshes.new('种植点 %02d'%k)
    data.from_pydata([(x,y,0) for x,y,h in points],[],[])
    heights=data.attributes.new('scale','FLOAT','POINT')
    heights.data.foreach_set('value',[h for x,y,h in points])
    obj=b.data.objects.new('行道树系 %02d'%k,data)
    col.objects.link(obj)
    group=b.data.node_groups.new('树木实例 %02d'%k,'GeometryNodeTree')
    group.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def n(typ,x,y):
        item=group.nodes.new(typ)
        item.location=(x,y)
        return item
    input_node=n('NodeGroupInput',-389,370)
    output=n('NodeGroupOutput',317,337)
    info=n('GeometryNodeObjectInfo',-487,57)
    info.inputs['Object'].default_value=proto
    info.inputs['As Instance'].default_value=True
    attr=n('GeometryNodeInputNamedAttribute',-496,-187)
    attr.data_type='FLOAT'
    attr.inputs['Name'].default_value='scale'
    inst=n('GeometryNodeInstanceOnPoints',16,297)
    links=group.links
    links.new(input_node.outputs[0],inst.inputs['Points'])
    links.new(info.outputs['Geometry'],inst.inputs['Instance'])
    links.new(attr.outputs['Attribute'],inst.inputs['Scale'])
    links.new(inst.outputs['Instances'],output.inputs[0])
    mod=obj.modifiers.new('乡土乔木','NODES')
    mod.node_group=group
    if k<18:
        # Clock-driven gust with different phases across tree instances
        clock=n('GeometryNodeInputSceneTime',-1010,-430)
        index=n('GeometryNodeInputIndex',-1010,-615)
        def fn(op,a,c,x,y):
            item=n('ShaderNodeMath',x,y)
            item.operation=op
            links.new(a,item.inputs[0])
            if isinstance(c,(float,int)):item.inputs[1].default_value=c
            else:links.new(c,item.inputs[1])
            return item.outputs[0]
        phase=fn('ADD',fn('MULTIPLY',clock.outputs['Seconds'],2.4+.12*(k%5),-820,-430),fn('MULTIPLY',index.outputs[0],.677,-820,-635),-646,-460)
        tilt=n('ShaderNodeCombineXYZ',-207,-450)
        links.new(fn('MULTIPLY',fn('SINE',phase,0,-485,-483),.034,-331,-482),tilt.inputs[1])
        links.new(fn('MULTIPLY',fn('COSINE',phase,0,-485,-686),.017,-331,-686),tilt.inputs[0])
        links.new(tilt.outputs[0],inst.inputs['Rotation'])
    if k>=18:
        from district import only_colour
        only_colour(obj)
    else:lift(obj,start,start+13,0,'rise')

def plants(geo,mats,col,paths,trees):
    space={}
    def cache(x,y):return int(x//18),int(y//18)
    def reserve(minx,miny,maxx,maxy,obj):
        for i in range(int(minx//18),int(maxx//18)+1):
            for j in range(int(miny//18),int(maxy//18)+1):
                space.setdefault((i,j),[]).append(obj)
    def addpoly(p):
        xs,ys=zip(*p)
        reserve(min(xs)-2,min(ys)-2,max(xs)+2,max(ys)+2,('poly',p))
    for block in geo['buildings']:
        if block.get('hero')=='south_gate':continue
        addpoly(block['footprint'])
    for k in ['plazas','water','pitches']:
        for block in geo[k]:addpoly(block['points'])
    for a,c,x,y,w in paths:
        w=w/2+2.35
        reserve(min(x,a)-w,min(y,c)-w,max(x,a)+w,max(y,c)+w,('road',(a,c,x-a,y-c,w)))
    hall=geo['sites']['alumni']
    theta=radians(hall['model_rotation'])
    ca,sa=cos(theta),sin(theta)
    def hallxy(u,v):
        return hall['x']+u*ca-v*sa,hall['y']+u*sa+v*ca
    def sightline(x,y):
        u=(x-hall['x'])*ca+(y-hall['y'])*sa
        v=-(x-hall['x'])*sa+(y-hall['y'])*ca
        return (-35<u<35 and -57<v<15) or (15<u<47 and -43<v<41)
    def clear(x,y,forced=False):
        if -535<y<52 and -34<x<10:return False
        if abs(x+13)<49 and -497<y<-367:return False
        if abs(x+11)<51 and -6<y<132:return False
        if sightline(x,y):return False
        if abs(x-275)<42 and 198<y<285:return False
        if abs(x-609)<35 and abs(y-224)<34:return False
        if 345<x<687 and abs(y-224-.231*(x-596))<12.54:return False
        if abs(x+309)<60 and abs(y-303)<95:return False
        if abs(x+325)<93 and abs(y-160)<58:return False
        for kind,p in space.get(cache(x,y),()):
            if kind=='road':
                if forced:continue
                a,c,dx,dy,w=p
                t=max(0,min(((x-a)*dx+(y-c)*dy)/max(.001,dx*dx+dy*dy),1))
                if hypot(x-a-t*dx,y-c-t*dy)<w:return False
            elif polygon_contains(x,y,p):return False
        return True
    clusters=[[] for i in range(24)]
    def plant(x,y,h):
        k=pick([0,1,1,2,2,3,4,0,1,1,0,4,5])
        near=(-44<x<19 and -484<y<94) or (405<x<646 and abs(y-224-.231*(x-596))<24) or (abs(x-hall['x'])<37 and abs(y-hall['y'])<37)
        outside=not polygon_contains(x,y,geo['boundary'])
        clusters[k+(18 if outside else 12 if near else 6 if x>0 else 0)].append((x,y,h))
    for x,y,h in trees:
        if clear(x,y,True):plant(x,y,h)
    # Near the plazas avoid blocking the sightlines on the route.
    for i in range(3900):
        x=uniform(-771,609);y=uniform(-410,771)
        if not polygon_contains(x,y,geo['boundary']) or not clear(x,y):continue
        if hypot(x-131,y-174)<57 or hypot(x+10,y-52)<98:continue
        if abs(x+62)<97 and -350<y<27:continue
        if -18<y<260 and -407<x<278 and rand()<.71:continue
        plant(x,y,uniform(4.5,12.7))
    for forest in geo['greenery']:
        if forest['kind']!='forest':continue
        pts=forest['points']
        xs,ys=zip(*pts)
        count=min(750,int((max(xs)-min(xs))*(max(ys)-min(ys))/73))
        for _ in range(count):
            x=uniform(min(xs),max(xs))
            y=uniform(min(ys),max(ys))
            if polygon_contains(x,y,pts) and clear(x,y):
                plant(x,y,uniform(5.2,12.24))
    # Stands of trees beyond the wall have no roots in the dark clay base.
    for _ in range(143):
        x,y=uniform(-1096,1035),uniform(-770,978)
        if polygon_contains(x,y,geo['boundary']):continue
        for j in range(27):
            x1,y1=rng.gauss(x,22),rng.gauss(y,21)
            if clear(x1,y1) and not polygon_contains(x1,y1,geo['boundary']):plant(x1,y1,uniform(8.7,17.4))
    # Clipped hedgerows bordering the gate and library, and deliberate open forecourts.
    for sign in (-1,1):
        for j in range(20):
            plant(-12.2+16.4*sign,-354+j*13.2,uniform(6,9.3))
        for i in range(7):
            plant(-10.9+24.8*sign,-7.2+i*6.28,uniform(4.8,6.16))
        for j in range(5):
            plant(-12.1+sign*uniform(36.8,42),-370+j*11.16,uniform(9,12.6))
        for i in range(6):
            plant(*hallxy(23.52*sign if sign<0 else -2+i*2.9,1+i*3.4 if sign<0 else 21.3),uniform(3.1,5.2))
        for i in range(14):
            plant(-12.4+sign*61.08,11.3+10.2*i,uniform(5.2,9))
    # Approach to Yifu Hall, with a clear view of the specimens and sign.
    for u,v,h in [(-38,-31,10),(-35.6,-28,8.4),(-31.9,-28,6.2),(-33,-39,6),(-41,-43,7.8),(2,-39,7.7),(11,-35.3,9),(16,-37,6.8),(18.2,-37.4,8.3),(-1.6,-35,5.4)]:
        site=geo['sites']['museum']
        a=radians(site['model_rotation'])
        plant(site['x']+u*cos(a)-v*sin(a),site['y']+u*sin(a)+v*cos(a),h)
    # Keep the new wing on the west side of the gate clear without changing the
    # seeded distribution of plantings elsewhere on the campus.
    for j in range(len(clusters)):
        clusters[j]=[(x,y,h) for x,y,h in clusters[j] if not ((-107<x<-24 and -407<y<-285) or (15<x<41 and -408<y<-376))]
    for j,(x,y) in enumerate([(-65,-411.61),(-72,-408.8),(-84,-407.1),(26,-370),(30,-365),(21,-363),(15,-364)]):
        plant(x,y,5.53+1.63*math.cos(j*2.45))
    prototypes=[prototype(k,mats) for k in range(6)]+[prototype(k,mats,True) for k in range(6)]
    for k,cluster in enumerate(clusters):
        if cluster:grove(cluster,prototypes[k%6+(6 if 12<=k<18 else 0)],k,col,52+2.7*k)
    print("Trees",sum(map(len,clusters)),flush=True)

def build(project,collection,mats,point):
    land=collection("08 山体与园林")
    terrain(project,mats,land)
    courts(project,mats,land)
    paths,trees=transport(project,mats,collection("09 道路和灯光"),point)
    context_buildings(project,mats,collection("10 校内楼群"))
    plants(project,mats,collection("11 林荫道"),paths,trees)

