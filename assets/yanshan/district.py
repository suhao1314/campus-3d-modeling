"""Quiet surroundings from an OpenStreetMap ways extract. All generated assets are packed."""
from pathlib import Path
import bpy as b,json,math,random
import numpy as np
from math import hypot,atan2,pi,sin,cos
from landmarks_core import LandmarkMesh as Mesh
from light import node,plug,op,mix,instance,norm,anim
N=2304
RADIUS=4620
base=Path(__file__).parent

def only_colour(o):
    for prop in ['hide_render','hide_viewport']:
        anim(o,prop,[(1,True),(120,True),(121,False),(1008,False)])

def land_and_roads(rows):
    # Three data layers on the actual terrain. Roads, land cover and water.
    data=np.zeros((N,N,4),dtype=np.float32)
    data[:,:,3]=1
    def grid(x,y):return (x/RADIUS+.5)*N,(y/RADIUS+.5)*N
    def fill(poly,n,v):
        pts=[grid(*p) for p in poly]
        if len(pts)<3:return
        if pts[0]!=pts[-1]:pts.append(pts[0])
        L=[[] for i in range(N)]
        low=N;high=0
        for (u,y),(p,b0) in zip(pts,pts[1:]):
            if y>b0:u,y,p,b0=p,b0,u,y
            a=max(0,math.ceil(y-.5))
            b1=min(N,math.ceil(b0-.5))
            if a>=b1:continue
            dx=(p-u)/(b0-y)
            low=min(low,a);high=max(high,b1)
            for yi in range(a,b1):L[yi].append(u+dx*(yi+.5-y))
        for yi in range(low,high):
            spans=sorted(L[yi])
            for i,j in zip(spans[::2],spans[1::2]):
                aa=max(0,math.ceil(i-.5));bb=min(N,math.ceil(j-.5))
                if aa<bb:data[yi,aa:bb,n]=v
    def segment(p,q,width,ch,value):
        x,y=grid(*p);a,b0=grid(*q)
        w=width*.5*N/RADIUS
        xmin=max(0,int(min(x,a)-w-2));xmax=min(N,math.ceil(max(x,a)+w+1))
        ymin=max(0,int(min(y,b0)-w-2));ymax=min(N,math.ceil(max(y,b0)+w+1))
        if xmax<=xmin or ymax<=ymin:return
        V,U=np.ogrid[ymin:ymax,xmin:xmax]
        V=V+.5-y;U=U+.5-x
        dx=a-x;dy=b0-y
        f=np.clip((U*dx+V*dy)/max(.0001,dx*dx+dy*dy),0.,1.)
        d=np.hypot(U-dx*f,V-dy*f)
        rect=data[ymin:ymax,xmin:xmax,ch]
        np.maximum(rect,value*np.clip(w+.5-d,0.,1.),out=rect)
    rnd=random.Random(5081)
    weights={'trunk':16,'primary':14,'secondary':11,'tertiary':8,'unclassified':6.2,'service':4.7,'residential':5.4}
    count=0
    for t,pts,wid in rows:
        kind=t.get('highway')
        use=t.get('landuse')
        nat=t.get('natural')
        lake=nat=='water' or 'water' in t
        if lake and pts[0]==pts[-1]:
            fill(pts,2,.98);count+=1
        if use or nat=='wood':
            if pts[0]!=pts[-1]:continue
            v= .94 if use=='forest' or nat=='wood' else rnd.uniform(.39,.71) if use in ('grass','farmland') else .09
            fill(pts,1,v)
        if 'waterway' in t or kind:
            for p,q in zip(pts,pts[1:]):
                if 'waterway' in t:
                    segment(p,q,10 if t['waterway']=='river' else 3.1,2,.99)
                else:
                    width=weights.get(kind,6.65)
                    segment(p,q,width+3.75,0,.24)
                    segment(p,q,width,0,.92 if width>=8 else .69)
    img=b.data.images.new('校外水系与道路 · OpenStreetMap',width=N,height=N,is_data=True,alpha=False)
    img.pixels.foreach_set(data.ravel())
    img.update()
    img.pack()
    print('DISTRICT WATER',count,flush=True)
    return img
def shader(img,mats,ctrl):
    for key in ['mountain','soil']:
        t=mats[key].node_tree
        src=next(n for n in t.nodes if n.type=='GROUP' and n.node_tree.name.startswith('02 '))
        world=node(t,'ShaderNodeNewGeometry',-1416,1217).outputs['Position']
        p=norm(t,'MULTIPLY',world,(1/RADIUS,1/RADIUS,0),-1216,1217)
        uv=norm(t,'ADD',p,(.5,.5,0),-1016,1217)
        tex=node(t,'ShaderNodeTexImage',-791,1241)
        tex.image=img
        tex.extension='CLIP'
        plug(t,tex,0,uv)
        bands=plug(t,node(t,'ShaderNodeSeparateXYZ',-475,1203),0,tex.outputs[0])
        way,cover,water=bands.outputs[:3]
        source=src.inputs[0].links[0].from_socket
        green=mix(t,cover,source,(.019,.063,.029,1),-163,948)
        wet=mix(t,water,green,(.027,.089,.129,1),48,948)
        grey=mix(t,way,wet,(.105,.114,.11,1),250,948)
        plug(t,src,0,grey)
        plug(t,src,2,.912)
        road=op(t,'POWER',way,2,-157,1485)
        dusk=instance(t,ctrl,-478,1611).outputs[1]
        fac=op(t,'MULTIPLY',road,dusk,53,1527)
        glow=mix(t,fac,(0,0,0,1),(.025,.015,.006,1),241,1538)
        plug(t,src,1,glow)

def build(g,collection,mats,ctrl):
    from landscape import polygon_contains,ring,surface,edges
    raw=json.loads((base/'work/geo/district.json').read_text())
    ways=[]
    for f in raw['elements']:
        t=f.get('tags',{})
        points=[(round((v['lon']-g['origin']['lon'])*100900,2),round((v['lat']-g['origin']['lat'])*110800,2)) for v in f.get('geometry',[]) if v]
        if len(points)<2:continue
        ways.append((t,points,'w'+str(f['id'])))
    mesh=b.data.objects['峰林 · 开放高程重建'].data
    elev=np.array([v.co.z for v in mesh.vertices]).reshape((201,201))
    def terrain(x,y):
        q=x/60+100;r=y/60+100
        i=int(min(199,max(0,q)));j=int(min(199,max(0,r)))
        u=q-i;v=r-j
        h=elev[j:j+2,i:i+2]
        return (1-max(u,v))*h[0,0]+max(0,u-v)*h[0,1]+min(u,v)*h[1,1]+max(0,v-u)*h[1,0]
    img=land_and_roads(ways)
    shader(img,mats,ctrl)
    m=Mesh();lamps=Mesh()
    ids={w['id'] for w in g['buildings'] if w['campus']}
    rnd=random.Random(30086)
    count=0;light_count=0
    for tags,points,wid in ways:
        road=tags.get('highway')
        if road in ('trunk','primary','secondary','tertiary','trunk_link','primary_link') and tags.get('tunnel')!='yes':
            for (x,y),(u,v) in zip(points,points[1:]):
                L=hypot(u-x,v-y)
                n=max(1,round(L/34))
                if L<9:continue
                for j in range(n):
                    t=(j+.5)/n
                    a=x+t*(u-x);c=y+t*(v-y)
                    if (-930<a<790 and -571<c<893) or hypot(a,c)>2260:continue
                    a+=6*(v-y)/L;c-=6*(u-x)/L
                    z=terrain(a,c)
                    lamps.cylinder(a,c,z-.43,.162,5.51,'metal',5)
                    lamps.box(a,c,z+4.96,.79,.78,.344,'outerlamp')
                    light_count+=1
        if not tags.get('building') or wid in ids or len(points)<4 or points[0]!=points[-1]:continue
        pts=ring(points)
        U,V=zip(*pts)
        x=sum(U)/len(U);y=sum(V)/len(V)
        if hypot(x,y)>2350 or max(U)-min(U)>276 or max(V)-min(V)>276 or polygon_contains(x,y,g['boundary']):continue
        # Avoid overlapping ways whose parent multipolygon is already in the campus mesh.
        if len(pts)<3:continue
        area=abs(sum(a*v-b*u for (a,b),(u,v) in zip(pts,pts[1:]+pts[:1]))*.5)
        if area<16:continue
        count+=1
        group=tags['building']
        guess=4 if group in ['school','college','university','apartments'] else 2 if area<505 else 3
        try:levels=int(float(tags.get('building:levels',guess)))
        except ValueError:levels=guess
        levels=max(1,min(11,levels))
        h0=terrain(x,y)
        top=h0+levels*3.23
        roof=rnd.choice(['outerroof','outerroof','outerwall','outerdark'])
        wall=rnd.choice(['outerwall','outerdark','outergrey'])
        surface(m,pts,top,roof)
        for a,b0,c,d,L,ux,uy in edges(pts):
            base_z=min(h0-4,terrain(a,b0)-.8,terrain(c,d)-.8)
            m.face([(a,b0,base_z),(c,d,base_z),(c,d,top),(a,b0,top)],wall)
            if L<6:continue
            def k(u,h):return a+u*ux+uy*.18,b0+u*uy-ux*.18,top-h
            for j in range(1,levels+1):
                if rnd.random()>.64:continue
                for i in range(1,int(L//5.5)+1):
                    if rnd.random()<.54:continue
                    u=(i-.5)*5.5
                    r=3.23*j-.913
                    m.face([k(u-1.11,r),k(u+1.11,r),k(u+1.11,r-1.24),k(u-1.11,r-1.24)],'outerlit' if (i+j)%3 else 'outerblue')
    for mesh,name in [(m,'雁山街区 · 周边建筑'),(lamps,'雁山街区 · 路灯')]:
        if not mesh.vertices:continue
        obj=mesh.add(name,(0,0,0),0,mats,collection)
        obj['来源']='© OpenStreetMap contributors · 蔓延至校园之外的道路与建筑，楼高和灯光为视觉估计'
        only_colour(obj)
    print('DISTRICT',count,'buildings',light_count,'street lights',flush=True)

